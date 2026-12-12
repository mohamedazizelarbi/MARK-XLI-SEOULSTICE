"""Phase 04. All source data stay immutable. UTC target rows include all hours."""
import hashlib
import json
import numpy as np
import pandas as pd
from pvlib.solarposition import get_solarposition

from collect import RAW, ROOT, GHI, SITES, MANIFEST, check, unique, url_for

REPORT = ROOT/"reports"
TABLE = ROOT/"data/processed/hourly.parquet"
H = pd.Timedelta(hours=1)
ZONES = dict(Tunis="Africa/Tunis", Tozeur="Africa/Tunis", Seoul="Asia/Seoul", Daegu="Asia/Seoul")


def read_year(site, year, manifest):
    raw = (RAW/site/f"{year}.json").read_bytes()
    meta = manifest[f"{site}/{year}"]
    details, issues = check(raw,site,year)
    if (meta["url"] != url_for(site,year) or any(meta.get(k)!=v for k,v in details.items())
            or details["messages"]):
        raise ValueError(f"Review archive for {site} {year}")
    obj = json.loads(raw,object_pairs_hook=unique)
    values = obj["properties"]["parameter"]
    idx = pd.date_range(f"{year}-01-01",f"{year+1}-01-01",freq="h",inclusive="left",tz="UTC")
    keys = idx.strftime("%Y%m%d%H")
    df = pd.DataFrame(values).reindex(keys)
    df["source_key"] = keys.where(keys.isin(values[GHI]),None)
    df["issue"] = pd.Series({k:r for _,_,k,f,r in issues if f==GHI},dtype="str").reindex(keys).fillna("")
    df["returned_lon"],df["returned_lat"],df["returned_z"] = obj["geometry"]["coordinates"]
    df.index = idx
    return df


def history_valid(series):
    if not series.index.equals(pd.date_range(series.index[0],series.index[-1],freq="h")):
        raise ValueError("Reindex before computing lags")
    return series.notna().shift(1,fill_value=False).rolling(3).sum().eq(3)


def quality(g, toa, sza, elevation):
    # Review indicators can use neighbouring values. Never pass them to a forecast model.
    positive = g.where(g>0)
    window = positive.rolling(3)
    flat = (window.max()-window.min()).le(1)
    return {
        "equal_positive": positive.eq(positive.shift()) | positive.eq(positive.shift(-1)),
        "flat_three": flat | flat.shift(-1,fill_value=False) | flat.shift(-2,fill_value=False),
        "above_toa": g.gt(toa),
        "zero_daylight": g.eq(0) & elevation.gt(5),
        "toa_conflict": g.notna() & toa.notna() & (g.gt(0)!=toa.gt(0)),
        "zenith_conflict": g.notna() & sza.notna() & (g.gt(0)!=sza.lt(90)),
        "diagnostic_missing": toa.isna() | sza.isna()
    }


def clean_site(site, manifest):
    df = pd.concat([read_year(site,y,manifest) for y in range(2015,2025)],verify_integrity=True)
    idx = df.index
    lat,lon = SITES[site]
    df["site"],df["latitude"],df["longitude"],df["zone"] = site,lat,lon,ZONES[site]
    df["start_utc"],df["end_utc"] = idx,idx+H
    df["local_start"] = idx.tz_convert(ZONES[site]).strftime("%Y-%m-%dT%H:%M:%S%z")
    df["year"] = idx.year
    df["raw_wh_m2"] = df.pop(GHI)
    g = df["ghi_w_m2"] = df.raw_wh_m2.where(df.issue.eq(""))
    toa = df.pop("TOA_SW_DWN").replace(-999,np.nan)
    sza = df.pop("SZA").replace(-999,np.nan)
    elev = get_solarposition(idx+H/2,lat,lon,altitude=0,method="nrel_numpy").elevation
    df["midpoint_deg"] = elev.to_numpy()
    flags = df.issue.copy()
    for name,mask in quality(g,toa,sza,df.midpoint_deg).items():
        flags.loc[mask] = flags.loc[mask]+"|"+name
    df["quality_flags"] = flags.str.strip("|")
    df["daylight"] = df.midpoint_deg.gt(5)
    df["history_ok"] = history_valid(g)
    df["eligible"] = df.daylight & df.history_ok & g.notna()
    df["short_boundary"] = (idx.year==2021) & (idx<pd.Timestamp("2021-01-01 03:00",tz="UTC"))
    df["short_eligible"] = df.eligible & df.year.eq(2021) & ~df.short_boundary
    df["split"] = np.select([idx.year<2022,idx.year==2022],["train","validation"],default="test")
    df["reason"] = np.select([g.isna(),~df.daylight,~df.history_ok],
                             ["invalid_target","midpoint_at_or_below_5","incomplete_history"],default="")
    df["history_detail"] = np.where(idx<idx[0]+3*H,"archive_start",
                                    np.where(~df.history_ok,"gap_in_prior_three",""))
    review = df.loc[df.quality_flags.ne(""),["site","start_utc","source_key","local_start","raw_wh_m2",
                    "quality_flags","eligible","reason"]].copy()
    review["previous_ghi"] = g.shift(1).loc[review.index]
    review["next_ghi"] = g.shift(-1).loc[review.index]
    review["toa_wh_m2"] = toa.loc[review.index]
    review["sza_deg"] = sza.loc[review.index]
    review["action"] = np.where(g.loc[review.index].isna(),"unavailable","retain")
    return df, review


def main():
    manifest = json.loads(MANIFEST.read_bytes(),object_pairs_hook=unique)
    frames, reviews = zip(*(clean_site(s,manifest) for s in SITES))
    df = pd.concat(frames,ignore_index=True)
    review = pd.concat(reviews,ignore_index=True)
    if len(review)!=df.quality_flags.ne("").sum():
        raise ValueError("Flag count mismatch")
    if len(df)!=350688 or df.duplicated(["site","start_utc"]).any():
        raise ValueError("Archive key reconciliation failed")
    rows = []
    for (site,y),d in df.groupby(["site","year"],sort=False):
        count = d.reason.value_counts()
        n = int(d.eligible.sum())
        boundary = int((d.short_boundary & d.eligible).sum())
        rows.append(dict(site=site,year=y,expected=len(d),present=d.source_key.count(),
            absent=d.source_key.isna().sum(),missing=d.ghi_w_m2.isna().sum(),duplicate=0,
            valid=d.ghi_w_m2.count(),zeros=d.ghi_w_m2.eq(0).sum(),flagged=d.quality_flags.ne("").sum(),
            invalid_target=count.get("invalid_target",0),low_sun=count.get("midpoint_at_or_below_5",0),
            incomplete_history=count.get("incomplete_history",0),excluded=len(d)-n,eligible=n,
            short_extra_exclusions=boundary,short_eligible=n-boundary if y==2021 else None))
    cov = pd.DataFrame(rows)
    cov["short_eligible"] = cov.short_eligible.astype("Int64")
    if not (cov.invalid_target+cov.low_sun+cov.incomplete_history+cov.eligible==cov.expected).all():
        raise ValueError("Unreconciled reasons")
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(TABLE,index=False,compression="zstd")
    cov.to_csv(REPORT/"coverage.csv",index=False)
    review.to_csv(REPORT/"suspicious.csv",index=False)
    extra = df.short_boundary & df.eligible
    log = df.loc[~df.eligible | extra,["site","start_utc","source_key","local_start","split","midpoint_deg",
                                      "reason","history_detail","issue","quality_flags"]].copy()
    log.loc[extra,"reason"] = "short_history_before_2021"
    log["scope"] = np.where(extra.loc[log.index],"B_and_local_C_only","all_applicable")
    log.to_csv(REPORT/"exclusions.csv",index=False)
    print(cov.groupby("site").sum().drop(columns="year").to_string())
    print(df.groupby(["site","split"]).eligible.sum().unstack())
    print(review.quality_flags.value_counts(),log.reason.value_counts(),sep="\n")
    print("Parquet SHA256",hashlib.sha256(TABLE.read_bytes()).hexdigest())


if __name__=="__main__":
    main()
