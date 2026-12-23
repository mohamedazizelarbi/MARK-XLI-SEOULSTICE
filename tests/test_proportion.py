"""Checks independent of the reported ranking and score aggregation."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from proportion import OUT, KEY, END, START, batches, fold, load, fingerprint


def test_mixtures():
    lock = json.loads((OUT/"selection.json").read_text())
    assert fingerprint()==lock["hashes"]
    dev = pd.read_csv(OUT/"development.csv")
    assert len(dev)==224 and set(dev.fold)=={2019,2020,2021,2022}
    assert dev.groupby("rule").mae.mean().idxmin()==lock["rule"]
    k,t,_ = fold(load(END),START,12)
    assert len(t)==8128 and len(k)==48828 and k.target_utc.max().year==2020
    for rule,seed,idx in batches(k,t,2022,range(200,212),False):
        if rule=="0" or rule=="0.125":
            prev=set()
        assert len(idx)==len(set(idx)) and prev.issubset(idx)
        assert len(idx)==(len(k) if rule=="all" else round(float(rule)*len(t)))
        prev=set(idx)


def test_predictions():
    p = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"]).set_index(KEY)
    assert len(p)==16272 and p.index.is_unique
    assert set(p.index.get_level_values(1).year)=={2023,2024}
    assert set(p.index.get_level_values(0))=={"Tunis","Tozeur"}
    scores = pd.read_csv(OUT/"scores.csv")
    assert len(scores)==115 and scores.seed.nunique()==17
    for row in scores.itertuples():
        err = p[f"{row.rule}_{row.seed}"]-p.label
        e = [err.loc[site].values for site in ("Tunis","Tozeur")]
        mae = [np.mean(abs(x)) for x in e]
        rmse = np.mean([np.sqrt(np.mean(x*x)) for x in e])
        np.testing.assert_allclose([*mae,np.mean(mae),rmse],[row.Tunis,row.Tozeur,row.mae,row.rmse],rtol=0,atol=1e-10)
    assert abs(scores.query("rule=='legacy'").mae.mean()-23.348711251982884)<1e-10
