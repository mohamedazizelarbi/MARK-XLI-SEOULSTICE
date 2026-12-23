"""Independent checks for matched training budgets and error intervals."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from ensembles import ARMS, OUT, SEEDS, KEY, load, END, train_sets


def test_equal_budgets():
    dev = load(END)
    ledger = pd.read_csv(OUT/"members.csv").set_index(["arm","seed"])
    assert len(ledger)==36 and ledger.rows.eq(14224).all()
    jobs = list(train_sets(dev))
    assert len(jobs)==36
    for seed in SEEDS:
        samples = {}
        for arm,s,idx,all_rows in jobs:
            if seed!=s:
                continue
            g = dev.iloc[idx]
            samples[arm] = g.target_utc.dt.month.value_counts().sort_index()
            assert set(g.site)==({"Seoul","Daegu"} if arm=="mixed" else {"Tunis","Tozeur"})
            assert set(g.target_utc.dt.year)==({2021} if arm=="one" else set(range(2015,2021)))
            assert len(idx)==6096 and len(all_rows)==14224
            assert len(np.unique(all_rows))==ledger.at[(arm,seed),"unique_rows"]
            assert dev.iloc[all_rows].target_utc.max().year==2021
        for sample in samples.values():
            pd.testing.assert_series_equal(sample,samples["one"])


def test_ensembles():
    d = pd.read_csv(OUT/"paired.csv.gz")
    phase = pd.read_csv(OUT.parent/"phase10/predictions.csv")
    pd.testing.assert_frame_equal(d[KEY],phase[KEY])
    np.testing.assert_array_equal(d.label,phase.observed)
    assert len(d)==16272 and not d.duplicated(KEY).any()
    scores = pd.read_csv(OUT/"scores.csv").query("period=='both'").set_index("model")
    for arm in ARMS:
        member = d[[f"{arm}_{s}" for s in SEEDS]]
        assert len(member.T.drop_duplicates())==12
        np.testing.assert_allclose(member.values.mean(1),d[arm],atol=1e-10,rtol=0)
        err = d[arm]-d.label
        np.testing.assert_allclose([err.abs().groupby(d.site).mean().mean(),
            np.sqrt(err.pow(2).groupby(d.site).mean()).mean()],scores.loc[arm,["mae","rmse"]].astype(float))
    assert abs((d.record-d.label).abs().groupby(d.site).mean().mean()-22.63431564520615)<1e-10


def test_bootstrap():
    d = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"])
    err = d[ARMS+["record","full_local"]].sub(d.label,axis=0).abs()
    for b,results in pd.read_csv(OUT/"intervals.csv").groupby("days"):
        starts = np.random.default_rng(42).choice(732-b,size=(2000,int(np.ceil(731/b))))
        ids = np.concatenate([start[:,None]+np.arange(b) for start in starts.T],axis=1)[:,:731]
        for r in results.itertuples():
            delta = err[r.baseline]-err[r.candidate]
            reps = []
            for site,g in delta.groupby(d.site):
                daily = g.groupby(d.target_utc.dt.date)
                reps.append(daily.sum().values[ids].sum(1)/daily.size().values[ids].sum(1))
            np.testing.assert_allclose(np.percentile(np.mean(reps,axis=0),[2.5,97.5]),
                                       [r.lower,r.upper],rtol=0,atol=1e-10)
