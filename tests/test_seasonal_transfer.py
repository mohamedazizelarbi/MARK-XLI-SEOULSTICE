"""Check seasonal tables separately from the model replay."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"reports/seasonal_transfer"
KEY = ["site","target_utc"]


def test_seasonal_coverage_and_scores():
    df = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"])
    orig = pd.read_parquet(ROOT/"data/processed/features.parquet",columns=KEY+["label"])
    orig = orig[orig.site.isin(["Tunis","Tozeur"]) & orig.target_utc.dt.year.between(2017,2022)]
    assert len(df)==48784 and not df.duplicated(KEY).any()
    np.testing.assert_array_equal(df.set_index(KEY).sort_index().observed,
                                  orig.set_index(KEY).sort_index().label)
    stamp = df.target_utc.dt.tz_convert("Africa/Tunis")
    assert (stamp.dt.year==df.year).all()
    calendar = "Winter Winter Spring Spring Spring Summer Summer Summer Autumn Autumn Autumn Winter".split()
    assert (stamp.dt.month.map(dict(enumerate(calendar,1)))==df.season).all()
    cols = ["local","full","pretrain","transfer","hybrid","adaptive"]
    assert np.isfinite(df[cols]).all().all()
    assert (df[cols]<0).sum().sum()==9
    for key,file,n in [("month","months",72),("season","seasons",24)]:
        table = pd.read_csv(OUT/f"{file}.csv").set_index(["year",key])
        assert len(table)==n
        for idx,g in df.assign(month=stamp.dt.month).groupby(["year",key]):
            errors = [np.abs(city[cols].values-city.observed.values[:,None]).mean(axis=0)
                      for _,city in g.groupby("site")]
            assert len(errors)==2
            np.testing.assert_allclose(table.loc[idx,cols],np.mean(errors,axis=0),rtol=0,atol=1e-10)


def test_seasonal_spring_contrasts():
    seasons = pd.read_csv(OUT/"seasons.csv").query("season=='Spring'")
    months = pd.read_csv(OUT/"months.csv").query("3<=month<=5")
    cities = pd.read_csv(OUT/"cities.csv").query("season=='Spring'")
    assert cities.hours.sum()==13304
    assert (cities.hybrid<cities.local).sum()==12
    assert (cities.hybrid<cities.full).sum()==11
    assert (months.hybrid<months.full).sum()==18
    assert (seasons.hybrid<seasons.full).sum()==6
    assert (seasons.full-seasons.hybrid).mean().round(3)==0.778
    rmse = pd.read_csv(OUT/"city_rmse.csv").query("season=='Spring'").groupby("year").mean(numeric_only=True)
    assert (rmse.hybrid<rmse.full).sum()==3
