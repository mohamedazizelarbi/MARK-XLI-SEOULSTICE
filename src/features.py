"""Phase 07. Development rows only, one row per eligible site and UTC target."""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from baselines import clear_sky, START, END, COUNTRIES
from clean import H, TABLE, REPORT, SITES, ZONES, history_valid

FEATURES = ["latest","previous","oldest","change","mean_3h","fraction","low_sun",
            "elevation","hour_sin","hour_cos","day_sin","day_cos"]
KEY = ["site","target_utc"]
FILE = TABLE.with_name("features.parquet")
OUT = REPORT/"features"
SHORT = pd.Timestamp("2021-01-01",tz="UTC")
FIRST = pd.Timestamp("2015-01-01",tz="UTC")


def predictors(site, g, sky, elevation):
    """One site on a complete UTC grid. Do not use current GHI even for filtering here."""
    idx = g.index
    if not (idx.equals(sky.index) and idx.equals(elevation.index) and str(idx.tz)=="UTC"):
        raise ValueError("Inputs must share the UTC grid")
    history_valid(g)  # Reject a compressed calendar before shifting.
    a,b,c = g.shift(1),g.shift(2),g.shift(3)
    clear = sky.shift(1)
    low = clear < 20
    fraction = (a/clear.where(~low)).mask(low,0)
    local = (idx+H/2).tz_convert(ZONES[site])
    hour = 2*np.pi*(local.hour+local.minute/60)/24
    day = 2*np.pi*(local.day_of_year-1)/np.where(local.is_leap_year,366,365)
    return pd.DataFrame(dict(latest=a,previous=b,oldest=c,change=a-b,mean_3h=(a+b+c)/3,
        fraction=fraction,low_sun=low.astype(int),elevation=elevation,
        hour_sin=np.sin(hour),hour_cos=np.cos(hour),day_sin=np.sin(day),day_cos=np.cos(day)),
        index=idx)


def site_rows(site, data):
    if not data.site.eq(site).all() or data.start_utc.duplicated().any():
        raise ValueError("Mixed sites or duplicate timestamps")
    idx = pd.date_range(FIRST,END,inclusive="left",freq="h")
    if not data.start_utc.isin(idx).all():
        raise ValueError("Development hours only")
    d = data.set_index("start_utc").reindex(idx)
    g = d.ghi_w_m2
    sky = pd.concat([clear_sky(site,idx[idx.year==year]) for year in range(2015,2023)])
    x = predictors(site,g,sky,d.midpoint_deg)
    valid = history_valid(g) & g.notna() & d.midpoint_deg.gt(5)
    if not valid.equals(d.eligible.fillna(False).astype(bool)):
        raise ValueError("Phase 04 eligibility mismatch")
    rows = x.loc[valid].copy()
    if not np.isfinite(rows.to_numpy()).all():
        raise ValueError("Nonfinite predictor on eligible hour")
    rows["label"] = g.loc[valid]
    rows["site"] = site
    return rows.rename_axis("target_utc").reset_index()


def split(data,country,run):
    """Apply each history restriction to both predictors and labels before any fit."""
    if run not in ("B","C","D") or country not in COUNTRIES:
        raise ValueError("Unknown comparison")
    u = data.target_utc
    if u.min()<FIRST or u.max()>=END or data.duplicated(KEY).any() or not data.site.isin(SITES).all():
        raise ValueError("Invalid development keys")
    home = data.site.isin(COUNTRIES[country])
    start = FIRST if run=="D" else SHORT
    mask = home & (u-3*H>=start) & (u<START)
    if run=="C":
        mask |= ~home & (u-3*H>=FIRST) & (u<SHORT)
    train = data.loc[mask].copy()
    validation = data.loc[home & (u>=START)].copy()
    if train.empty or validation.empty or train.target_utc.max()+H>validation.target_utc.min():
        raise ValueError("Split boundary failure")
    return train,validation


def model_inputs(data,country,run,*,scale=False):
    """Return only approved predictors, separate labels and a training-only scaler if requested."""
    train,valid = split(data,country,run)
    train,valid = train.set_index(KEY),valid.set_index(KEY)
    x,v = train[FEATURES].copy(),valid[FEATURES].copy()
    if not np.isfinite(x.values).all() or not np.isfinite(v.values).all():
        raise ValueError("No predictor imputation permitted")
    scaler = None
    if scale:
        scaler = StandardScaler().set_output(transform="pandas").fit(x)
        x,v = scaler.transform(x),scaler.transform(v)
    return x,train.label,v,valid.label,scaler


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    data = pd.read_parquet(TABLE,columns=["site","start_utc","ghi_w_m2","midpoint_deg","eligible"],
                           filters=[("year","<=",2022)])
    rows = pd.concat([site_rows(s,data[data.site==s]) for s in SITES],ignore_index=True)
    val = rows[rows.target_utc>=START].set_index(KEY).sort_index()
    ref = pd.read_csv(REPORT/"baselines/validation.csv",parse_dates=["target_utc"]).set_index(KEY).sort_index()
    if not val.index.equals(ref.index):
        raise ValueError("Baseline validation key mismatch")
    np.testing.assert_allclose(val[["latest","label","elevation"]],ref[["A0","observed","midpoint_deg"]],atol=1e-9)
    np.testing.assert_array_equal(val.low_sun,ref.fallback)
    np.testing.assert_allclose(val.fraction,np.where(ref.fallback,0,ref.A0/ref.previous_clear),atol=1e-9)
    counts = []
    for country in COUNTRIES:
        for run in ("B","C","D"):
            train,valid = split(rows,country,run)
            print(country,run,len(train),len(valid))
            for part,group in [("train",train),("validation",valid)]:
                for (s,y),d in group.groupby(["site",group.target_utc.dt.year]):
                    counts.append([country,run,part,s,y,len(d),d.target_utc.min(),d.target_utc.max()])
    pd.DataFrame(counts,columns=["country","run","split","site","year","hours","first_utc","last_utc"]
                 ).to_csv(OUT/"counts.csv",index=False)
    rows.to_parquet(FILE,index=False,compression="zstd")
    print("Unique development rows",len(rows),"validation",len(val),"features",len(FEATURES))
    print(val.loc[("Tunis",pd.Timestamp("2022-01-01 10:00Z"))].to_string())


if __name__=="__main__":
    main()
