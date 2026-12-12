import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest
from xgboost import XGBRegressor

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from train import BASE, OUT, MODELS, FILE, FEATURES, KEY, COUNTRIES, sha, REPORT


def read(path):
    return pd.read_csv(path,parse_dates=["target_utc"]).set_index(KEY).sort_index()


def test_paired_scores():
    v = read(OUT/"validation.csv")
    base = read(BASE)
    assert len(v)==16262 and v.index.is_unique
    pd.testing.assert_frame_equal(v[["observed","A0","A"]],base[["observed","A0","A"]])
    assert np.isfinite(v.to_numpy()).all()
    summary = pd.read_csv(OUT/"scores.csv").set_index(["area","model"])
    gains = pd.read_csv(OUT/"gains.csv").set_index("area")
    assert len(summary)==48
    for country,sites in COUNTRIES.items():
        for model in v.columns.drop("observed"):
            mae,rmse = [],[]
            for site in sites:
                s = v.loc[site]
                e = [float(a)-float(b) for a,b in zip(s[model],s.observed)]
                mae.append(math.fsum(map(abs,e))/len(e))
                rmse.append(math.sqrt(math.fsum(x*x for x in e)/len(e)))
                row = summary.loc[(site,model)]
                assert row.hours==len(e)
                assert row.mae==pytest.approx(mae[-1],abs=1e-9)
                assert row.rmse==pytest.approx(rmse[-1],abs=1e-9)
            overall = summary.loc[(country,model)]
            assert overall.mae==pytest.approx(sum(mae)/2,abs=1e-9)
            assert overall.rmse==pytest.approx(sum(rmse)/2,abs=1e-9)
        for area in [*sites,country]:
            m = summary.loc[area].mae
            for run in ("B","D","A"):
                assert gains.loc[area,run+"_minus_C"]==pytest.approx(m[run]-m["C"])
            assert gains.loc[area,"relative_gain_pct"]==pytest.approx(100*(m.B-m.C)/m.B)


def test_saved_models_and_inputs():
    log = json.loads((OUT/"runs.json").read_text())
    frame = pd.read_parquet(FILE)
    ref = read(OUT/"validation.csv")
    counts = pd.read_csv(REPORT/"features/counts.csv")
    assert log["features"]==FEATURES and len(log["runs"])==12
    for rec in log["runs"]:
        country,run = rec["country"],rec["run"]
        expected = counts.query("country==@country and run==@run and split=='train'")
        assert rec["by_site_year"]=={f"{r.site}/{r.year}":r.hours for r in expected.itertuples()}
        assert rec["train"]==expected.hours.sum()
        d = frame[frame.site.isin(COUNTRIES[country]) & frame.target_utc.dt.year.eq(2022)].set_index(KEY)
        assert rec["validation"]==len(d)
        path = MODELS/rec["artefact"]
        assert sha(path)==rec["sha256"]
        x = d[FEATURES]
        if rec["method"]=="ridge":
            ridge = json.loads(path.read_text())
            assert ridge["features"]==FEATURES
            p = ((x.to_numpy()-ridge["mean"])/ridge["scale"]) @ ridge["coef"] + ridge["intercept"]
            col = "ridge_"+run
        else:
            model = XGBRegressor(n_jobs=1)
            model.load_model(path)
            assert model.get_booster().feature_names==FEATURES
            assert model.get_booster().num_boosted_rounds()==200
            p = model.predict(x)
            col = run
        np.testing.assert_allclose(p,ref.loc[d.index,col],rtol=0,atol=1e-8)
        assert (p<0).sum()==rec["negative_predictions"]


def test_negative_ledger():
    v=read(OUT/"validation.csv")
    log=pd.read_csv(OUT/"negative_predictions.csv",parse_dates=["target_utc"])
    expected=v.drop(columns=["observed","A0","A"]).stack()
    actual=log.set_index(KEY+["model"]).prediction
    assert actual.index.tolist()==expected[expected<0].index.tolist()
    np.testing.assert_allclose(actual,expected[expected<0])


def test_validation_margins():
    from validation_margins import draw_days
    summary = pd.read_csv(OUT/"validation_margins.csv")
    gains = pd.read_csv(OUT/"gains.csv").set_index("area")
    assert len(summary)==20
    for length in (7,14):
        ids = draw_days(length)
        assert ids.shape==(2000,365) and ids.min()==0 and ids.max()==364
        assert (np.diff(ids[:,:length],axis=1)==1).all()
        for country in COUNTRIES:
            pair = summary[(summary.country==country)&(summary.block_days==length)&
                           (summary.reference=="B")&(summary.candidate=="C")].iloc[0]
            assert pair.gain_w_m2==pytest.approx(gains.loc[country,"B_minus_C"])
            assert pair.gain_percent==pytest.approx(gains.loc[country,"relative_gain_pct"])
            assert pair.lower_w_m2 < pair.upper_w_m2
