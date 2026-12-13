"""Independent checks of the exploratory transfer analysis."""
import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from controlled import FIRST, H, KEY, OUT, REPORT, SITES, START, fold, hashes, load, sha, weighted
from features import END


def test_controlled_selection():
    lock = json.loads((OUT/"selection.json").read_text())
    assert hashes()==lock["hashes"]
    scores = pd.read_csv(OUT/"fold_scores.csv")
    assert len(scores)==204
    assert set(scores.year)=={2019,2020,2021}
    assert set(scores.site)==set(SITES)
    assert not scores.duplicated(["p","k","year","site"]).any()
    for family,n in [("adaptive",4),("pretrain",6),("hybrid",24)]:
        groups = scores[scores.family==family].groupby(["p","k"])
        assert len(groups)==n and groups.size().eq(6).all()
        winner = min((math.fsum(g.mae)/6,p,k) for (p,k),g in groups)
        assert list(winner[1:])==lock["chosen"][family]


def test_controlled_timing():
    for year in range(2019,2023):
        start = START.replace(year=year)
        data = load(START if year<2022 else END)
        for m in ([1,3,6,12] if year==2022 else [12]):
            kr,tn,val = fold(data,start,m)
            assert set(kr.site)=={"Seoul","Daegu"} and set(tn.site)==set(SITES)
            assert kr.target_utc.min()-3*H>=FIRST
            assert kr.target_utc.max().year<year-1
            assert tn.target_utc.min()-3*H>=start-pd.DateOffset(months=m)
            assert tn.target_utc.max()+H<=start
            assert set(val.index.get_level_values("target_utc").year)=={year}
            for k in (1,3,6,12):
                pool,w = weighted(kr,tn,m,k)
                home = pool.site.isin(SITES)
                assert np.all(w>0)
                assert math.isclose(sum(w[home])/sum(w[~home]),m/k)


def test_controlled_replay():
    for name,h in json.loads((OUT/"checksums.json").read_text()).items():
        assert sha(REPORT.parent/name)==h
    scores = pd.read_csv(OUT/"scores.csv")
    pairs = pd.read_csv(OUT/"paired.csv",parse_dates=["target_utc"])
    assert len(pairs)==4*8128 and pairs.target_utc.dt.year.eq(2022).all()
    assert not pairs.duplicated(["months",*KEY]).any()
    assert len(scores)==28
    for row in scores.itertuples():
        subset = pairs[pairs.months==row.months]
        assert subset.site.value_counts().to_dict()=={"Tunis":4051,"Tozeur":4077}
        assert (subset[row.model]<0).sum()==row.negatives
        mae,rmse = [],[]
        for site in SITES:
            part = subset[subset.site==site]
            err = [a-b for a,b in zip(part[row.model],part.observed)]
            mae.append(math.fsum(map(abs,err))/len(err))
            rmse.append(math.sqrt(math.fsum(x*x for x in err)/len(err)))
        np.testing.assert_allclose([*mae,*rmse,sum(mae)/2,sum(rmse)/2],
            [row.Tunis,row.Tozeur,row.Tunis_rmse,row.Tozeur_rmse,row.mae,row.rmse],
            rtol=0,atol=1e-11)
