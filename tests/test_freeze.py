"""Independent replay of the frozen development results."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from freeze import OUT, MODELS, ROOT, FILE, COUNTRIES, FEATURES, KEY, END, choose, sha
from features import split


def test_grid_and_freeze():
    lock = json.loads((OUT/"lock.json").read_bytes())
    assert lock["features"]==FEATURES and not lock["test_scored"]
    for f,h in lock["sha256"].items():
        assert sha(ROOT/f)==h, f
    grid = pd.read_csv(OUT/"grid.csv")
    assert len(grid)==16
    for country,sites in COUNTRIES.items():
        g = grid[grid.country==country]
        assert set(zip(g.depth,g.trees,g.rate))=={(d,t,r) for d in (3,5) for t in (200,400) for r in (.05,.1)}
        cols = [r+"_"+s for s in sites for r in "BCD"]
        np.testing.assert_allclose(g[cols].mean(axis=1),g.mean_mae,atol=1e-12,rtol=0)
        best = min((row.mean_mae,row.depth,row.trees,row.rate) for row in g.itertuples())
        rec = lock["directions"][country]
        cfg = rec["config"]
        assert best[1:]==(cfg["max_depth"],cfg["n_estimators"],cfg["learning_rate"])
        assert abs(best[0]-rec["mean_mae"])<1e-12
        tied = choose(g.assign(mean_mae=1).iloc[::-1])
        assert (tied.depth,tied.trees,tied.rate)==(3,200,.05)


def test_reload_and_rescore():
    lock = json.loads((OUT/"lock.json").read_bytes())
    rows = pd.read_parquet(FILE,filters=[("target_utc","<",END)])
    paired = pd.read_csv(OUT/"validation.csv",parse_dates=["target_utc"]).set_index(KEY)
    saved = pd.read_csv(OUT/"scores.csv").set_index(["area","model"])
    grid = pd.read_csv(OUT/"grid.csv")
    assert len(paired)==16262 and paired.index.is_unique
    assert set(paired.index.get_level_values(1).year)=={2022}
    for country,sites in COUNTRIES.items():
        rec = lock["directions"][country]
        winner = grid[grid.country==country].iloc[0]
        for r in "BCD":
            train,v = split(rows,country,r)
            assert train.target_utc.max().year==2021
            assert len(train)==rec["masks"][r]["train"]
            if r=="B":
                for site in sites:
                    s = train[train.site==site]
                    assert abs((s.label-s.latest).abs().quantile(.9)-rec["rapid_change_w_m2"][site])<1e-10
            info = rec["models"][r]
            path = MODELS/info["file"]
            assert sha(path)==info["sha256"]
            model = XGBRegressor()
            model.load_model(path)
            assert model.get_booster().num_boosted_rounds()==rec["config"]["n_estimators"]
            v = v.set_index(KEY)
            pred = model.predict(v[FEATURES])
            np.testing.assert_array_equal(paired.loc[v.index,r],pred)
            np.testing.assert_array_equal(paired.loc[v.index,"observed"],v.label)
            assert (pred<0).sum()==info["negative"]
            for site in sites:
                g = paired.loc[site]
                err = g[r]-g.observed
                assert abs(err.abs().mean()-winner[r+"_"+site])<1e-10
                np.testing.assert_allclose(saved.loc[(site,r),["mae","rmse"]].astype(float),
                                           [err.abs().mean(),np.sqrt((err**2).mean())])
