import sys
from pathlib import Path
import pandas as pd
import pytest
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from explore import training, OUT, SITES, ZONES


def test_training_and_statistics():
    d=training()
    assert set(d.year)==set(range(2015,2022)) and len(d)==4*2557*24
    stats=pd.read_csv(OUT/"statistics.csv")
    profile=pd.read_csv(OUT/"profiles.csv")
    assert len(profile)==4*4*24 and profile["size"].sum()==len(d)
    for site,g in d.groupby("site"):
        light=g[g.daylight]
        s=stats[(stats.area==site)&(stats.season=="All")].set_index("metric")
        assert s.loc["ghi_w_m2","n"]==len(light)
        assert s.loc["ghi_w_m2","mean"]==pytest.approx(light.ghi_w_m2.mean())
        delta=g.ghi_w_m2.diff()[g.daylight].dropna()
        assert s.loc["change","p90"]==pytest.approx(delta.quantile(.9))
        local=g.start_utc.dt.tz_convert(ZONES[site])
        expected=g.groupby(local.dt.hour).ghi_w_m2.mean()
        p=profile[profile.site==site]
        actual=(p["mean"]*p["size"]).groupby(p.hour).sum()/p.groupby("hour")["size"].sum()
        assert actual.tolist()==pytest.approx(expected.tolist())


def test_examples():
    daily=pd.read_csv(OUT/"daily_scores.csv")
    ex=pd.read_csv(OUT/"examples.csv")
    assert len(ex)==12 and set(ex.site)==set(SITES)
    assert daily.candidate.sum()==10224
    for row in ex.itertuples():
        scores=daily[(daily.site==row.site)&daily.candidate].set_index("date").score
        assert row.score==scores.loc[row.date]
        distance=(scores-scores.quantile(row.quantile)).abs()
        assert distance.loc[row.date]<=distance.min()+2e-8
    for name in ("profiles","examples","distributions"):
        with Image.open(OUT/f"{name}.png") as im:
            im.verify()


def test_periods():
    windows=pd.read_csv(OUT/"windows.csv",dtype={"window":str})
    assert len(windows)==16 and set(windows.window)=={"2021","2015-2020"}
    assert (windows.pairs>0).all() and (windows.p90>=windows["median"]).all()
    stats=pd.read_csv(OUT/"statistics.csv")
    for country,g in windows.groupby("country"):
        s=stats[(stats.area==country)&(stats.season=="All")&(stats.metric=="variability")]
        assert 0<=s.n.iloc[0]-g.pairs.sum()<=2
