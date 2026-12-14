"""Independent checks against the archived grid and paired test forecasts."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"reports/phase10"
KEY = ["site","target_utc"]
NAMES = "A0 A B C D L F P H L3 H3 T3".split()


def forecasts():
    file = OUT/"predictions.csv"
    record = json.loads((OUT/"run.json").read_bytes())
    assert hashlib.sha256(file.read_bytes()).hexdigest()==record["predictions"]
    assert set(record["models"])==set(NAMES)
    return pd.read_csv(file,parse_dates=["target_utc"],keep_default_na=False)


def test_test_keys_and_lags():
    d = forecasts()
    assert len(d)==16272 and not d.duplicated(KEY).any()
    assert np.isfinite(d[NAMES].values).all()
    assert set(d.year)=={2023,2024}
    assert set(d.site)=={"Tunis","Tozeur"}
    assert d.quality_flags.eq("").all()
    assert (d[NAMES]<0).sum().sum()==len(pd.read_csv(OUT/"negative_predictions.csv"))==8
    grid = pd.read_parquet(ROOT/"data/processed/hourly.parquet",
        filters=[("site","in",["Tunis","Tozeur"]),("year",">=",2022)])
    for site,g in d.groupby("site"):
        src = grid[grid.site==site].set_index("start_utc").sort_index()
        target = src[src.eligible & src.year.ge(2023)]
        assert g.set_index("target_utc").index.equals(target.index)
        np.testing.assert_array_equal(g.observed,target.ghi_w_m2)
        np.testing.assert_array_equal(g.A0,src.loc[target.index-pd.Timedelta(hours=1),"ghi_w_m2"])
        np.testing.assert_allclose(g.A,np.where(g.previous_clear<20,g.A0,
                                   g.A0*g.target_clear/g.previous_clear),rtol=1e-12)
        threshold = {"Tunis":187.47400000000002,"Tozeur":203.312}[site]
        np.testing.assert_array_equal(g.rapid,(g.observed-g.A0).abs()>=threshold)
    seasons = np.array("DJF MAM JJA SON".split())
    np.testing.assert_array_equal(d.season,seasons[d.target_utc.dt.tz_convert("Africa/Tunis").dt.month%12//3])


def test_metrics_and_cloud_ledger():
    d = forecasts()
    keys = pd.read_csv(OUT/"spring_keys.csv",parse_dates=["target_utc"])
    assert len(keys)==4436
    for r in pd.read_csv(OUT/"cloud_sources.csv").itertuples():
        raw = (ROOT/f"data/recheck/seasonal_cloud/{r.site}-{r.year}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r.sha256
        clouds = json.loads(raw)["properties"]["parameter"]["CLOUD_AMT"]
        sub = keys[(keys.site==r.site)&(keys.target_utc.dt.year==r.year)]
        cur = sub.target_utc.dt.strftime("%Y%m%d%H").map(clouds)
        prev = (sub.target_utc-pd.Timedelta(hours=1)).dt.strftime("%Y%m%d%H").map(clouds)
        np.testing.assert_array_equal(sub.cloud,cur)
        np.testing.assert_allclose(sub.motion,(cur-prev).abs())
    d = d.merge(keys.drop(columns="prior_dim"),on=KEY,how="left",validate="1:1")
    masks = {"all":d.year>0,"rapid":d.rapid,"other":~d.rapid,
             "prior_dim":(d.season=="MAM")&(d.previous_clear>=20)&(d.A0<.5*d.previous_clear),
             "steady_heavy":(d.cloud>80)&(d.motion<10),"large_change":d.motion>=30}
    scores = pd.read_csv(OUT/"scores.csv")
    for (period,group),records in scores.groupby(["period","group"]):
        part = d[masks.get(group,d.season==group)]
        if period!="all":
            part = part[part.year==int(period)]
        city = []
        for area in ["Tunis","Tozeur","Tunisia"]:
            subset = part if area=="Tunisia" else part[part.site==area]
            saved = records[records.area==area].set_index("model").loc[NAMES]
            assert saved.n.eq(len(subset)).all()
            if area!="Tunisia":
                err = subset[NAMES].values-subset.observed.values[:,None]
                city.append(np.column_stack([np.abs(err).mean(0),np.sqrt((err**2).mean(0)),err.mean(0)]))
            expected = np.mean(city,axis=0) if area=="Tunisia" else city[-1]
            np.testing.assert_allclose(saved[["mae","rmse","bias"]],expected,atol=1e-10,rtol=0)


def test_intervals_from_paired_daily_differences():
    d = forecasts()
    intervals = pd.read_csv(OUT/"intervals.csv")
    assert len(intervals)==28
    for (group,block),part in intervals.groupby(["group","days"]):
        spring = group=="MAM"
        rng = np.random.default_rng(42)
        n = 92 if spring else 731
        ids = []
        for offset in ([0,92] if spring else [0]):
            starts = rng.choice(n-block+1,size=(2000,int(np.ceil(n/block))))
            ids.append(np.stack([np.arange(b) + starts[:,i,None] for i,b in
                                 enumerate([block]*starts.shape[1])],axis=1).reshape(2000,-1)[:,:n]+offset)
        ids = np.hstack(ids)
        samples = []
        for site,g in (d[d.season=="MAM"] if spring else d).groupby("site"):
            err = g[NAMES].sub(g.observed,axis=0).abs()
            diff = pd.DataFrame({p:err[a]-err[b] for p in part.contrast for a,b in [p.split("-")]})
            days = diff.groupby(g.target_utc.dt.date)
            counts = days.size().values[ids].sum(1)
            totals = days.sum()
            samples.append([totals[p].values[ids].sum(1)/counts for p in part.contrast])
        limits = np.percentile(np.mean(samples,axis=0),[2.5,97.5],axis=1).T
        np.testing.assert_allclose(part[["lower","upper"]],limits,rtol=0,atol=1e-10)
