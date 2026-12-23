"""Independent checks against the archived grid and paired test forecasts."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"reports/phase11"
KEY = ["site","target_utc"]
NAMES = "A0 A B C D".split()


def forecasts():
    file = OUT/"predictions.csv"
    record = json.loads((OUT/"run.json").read_bytes())
    assert hashlib.sha256(file.read_bytes()).hexdigest()==record["predictions"]
    assert set(["A","A0",*record["record"]["models"]])==set(NAMES)
    return pd.read_csv(file,parse_dates=["target_utc"],keep_default_na=False)


def test_test_keys_and_lags():
    d = forecasts()
    assert len(d)==16285 and not d.duplicated(KEY).any()
    assert np.isfinite(d[NAMES].values).all()
    assert set(d.year)=={2023,2024}
    assert set(d.site)=={"Seoul","Daegu"}
    assert d.quality_flags.eq("").all()
    assert (d[NAMES]<0).sum().sum()==len(pd.read_csv(OUT/"negative_predictions.csv"))==2
    grid = pd.read_parquet(ROOT/"data/processed/hourly.parquet",
        filters=[("site","in",["Seoul","Daegu"]),("year",">=",2022)])
    for site,g in d.groupby("site"):
        src = grid[grid.site==site].set_index("start_utc").sort_index()
        target = src[src.eligible & src.year.ge(2023)]
        assert g.set_index("target_utc").index.equals(target.index)
        np.testing.assert_array_equal(g.observed,target.ghi_w_m2)
        np.testing.assert_array_equal(g.A0,src.loc[target.index-pd.Timedelta(hours=1),"ghi_w_m2"])
        np.testing.assert_allclose(g.A,np.where(g.previous_clear<20,g.A0,
                                   g.A0*g.target_clear/g.previous_clear),rtol=1e-12)
        threshold = {"Seoul":180.32,"Daegu":180.53499999999997}[site]
        np.testing.assert_array_equal(g.rapid,(g.observed-g.A0).abs()>=threshold)
    seasons = np.array("DJF MAM JJA SON".split())
    np.testing.assert_array_equal(d.season,seasons[d.target_utc.dt.tz_convert("Asia/Seoul").dt.month%12//3])


def test_scores():
    d = forecasts()
    scores = pd.read_csv(OUT/"scores.csv")
    for (period,group),records in scores.groupby(["period","group"]):
        if group=="all":
            part=d
        elif group in ("rapid","other"):
            part=d[d.rapid==(group=="rapid")]
        else:
            part=d[d.season==group]
        if period!="all":
            part = part[part.year==int(period)]
        city = []
        for area in ["Seoul","Daegu","South Korea"]:
            subset = part if area=="South Korea" else part[part.site==area]
            saved = records[records.area==area].set_index("model").loc[NAMES]
            assert saved.n.eq(len(subset)).all()
            if area!="South Korea":
                err = subset[NAMES].values-subset.observed.values[:,None]
                city.append(np.column_stack([np.abs(err).mean(0),np.sqrt((err**2).mean(0)),err.mean(0)]))
            expected = np.mean(city,axis=0) if area=="South Korea" else city[-1]
            np.testing.assert_allclose(saved[["mae","rmse","bias"]],expected,atol=1e-10,rtol=0)


def test_intervals_from_paired_daily_differences():
    d = forecasts()
    intervals = pd.read_csv(OUT/"intervals.csv")
    assert len(intervals)==6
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
