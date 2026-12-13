"""Independent checks for the optional 2022 analysis."""
import json
import numpy as np
import pandas as pd
import pytest
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from scarcity import OUT,FILE,START,H,REFERENCE,KEY,LENGTHS,SITES,windows,split,sha


def test_scarcity_boundaries():
    d=pd.read_parquet(FILE)
    local,_=split(d,"Tunisia","B")
    report=pd.read_csv(OUT/"windows.csv")
    assert len(report)==180
    for months in LENGTHS:
        parts=list(windows(local,months))
        assert len(parts)==13-months and parts[-1][1]==START
        for begin,end,part in parts:
            assert part.target_utc.min()-3*H>=begin and part.target_utc.max()+H<=end<=START
            assert set(part.site)==set(SITES)
            rows=report[(report.months==months)&(report.start==str(begin.date()))]
            assert len(rows)==6 and rows.local_n.eq(len(part)).all()


def test_scarcity_metrics():
    paired=pd.read_csv(OUT/"paired.csv",parse_dates=["target_utc"])
    ref=pd.read_csv(REFERENCE,parse_dates=["target_utc"])
    ref=ref[ref.site.isin(SITES)].set_index(KEY).sort_index()
    scores=pd.read_csv(OUT/"windows.csv")
    assert len(paired)==4*8128 and paired.target_utc.dt.year.eq(2022).all()
    for months in LENGTHS:
        p=paired[paired.months==months].set_index(KEY).sort_index()
        assert p.index.equals(ref.index)
        np.testing.assert_array_equal(p[["observed","smart"]],ref[["observed","A"]])
        if months==12:
            np.testing.assert_allclose(p[["local","pooled"]],ref[["B","C"]],rtol=0,atol=1e-9)
        s=scores[(scores.months==months)&scores.final_window].set_index("model")
        for method,row in s.iterrows():
            diff = p[method]-p.observed
            mae = [np.mean(np.abs(diff.loc[site])) for site in SITES]
            rmse = [np.sqrt(np.mean(diff.loc[site]**2)) for site in SITES]
            np.testing.assert_allclose(mae,[row.Tunis,row.Tozeur])
            assert np.mean(mae)==pytest.approx(row.mae)
            assert np.mean(rmse)==pytest.approx(row.rmse)
            assert s.loc["local","mae"]-row.mae==pytest.approx(row.gain)
            assert (p[method]<0).sum()==row.negatives


def test_scarcity_intervals():
    log=json.loads((OUT/"run.json").read_text())
    assert sha(FILE)==log["hashes"][FILE.name] and sha(REFERENCE)==log["hashes"][REFERENCE.name]
    ci=pd.read_csv(OUT/"intervals.csv")
    assert len(ci)==8 and set(ci.block_days)=={7,14}
    assert ci.lower.lt(ci.upper).all()
