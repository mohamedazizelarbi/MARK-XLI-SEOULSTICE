from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1]/"reports/matching"


def test_matching_windows():
    for y in range(2019,2023):
        g = pd.read_csv(OUT/f"matches_{y}.csv.gz",parse_dates=["source_time","time"])
        assert not g.duplicated(["source","source_time"]).any()
        assert not g.duplicated(["local","time"]).any()
        assert g.time.dt.year.eq(y-1).all()
        assert g.source_time.dt.year.between(2015,y-2).all()
        assert g.distance.mean()<g.filter(regex="random").mean().min()
        assert set(g.source)=={"Seoul","Daegu"} and set(g.local)=={"Tunis","Tozeur"}


def test_matching_scores():
    d = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"])
    assert len(d)==48802 and not d.duplicated(["site","target_utc"]).any()
    rows = pd.read_csv(OUT/"scores.csv")
    years = d.target_utc.dt.year
    for (period,season),scores in rows.groupby(["period","season"]):
        mask = years<=2022 if period=="2019-22" else years>=2023 if period=="2023-24" else years==int(period)
        if season=="spring":
            mask = mask & d.target_utc.dt.month.between(3,5)
        models = d.columns.drop(["site","target_utc","label"])
        values = []
        for _,city in d[mask].groupby("site"):
            err = city[models].values-city.label.values[:,None]
            values.append(np.stack([np.abs(err).mean(0),np.sqrt((err**2).mean(0))],axis=1))
        means = pd.DataFrame(np.mean(values,axis=0),index=models)
        means.loc["random_mean"] = means.loc[means.index.str.startswith("random")].mean()
        assert scores.hours.eq(mask.sum()).all()
        np.testing.assert_allclose(means.loc[scores.model],scores[["mae","rmse"]],atol=1e-10,rtol=0)
