"""Leakage, split, calendar and raw-source checks for Phase 07."""
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from features import (predictors,split,site_rows,FEATURES,KEY,FILE,FIRST,SHORT,START,
                      END,H,SITES,COUNTRIES,REPORT,model_inputs)
from collect import RAW,MANIFEST,GHI


@pytest.fixture(scope="module")
def rows():
    return pd.read_parquet(FILE)


def test_future_invariance():
    # Isolated synthetic inputs for boundary tests only.
    idx=pd.date_range("2021-12-31 21:00",periods=9,freq="h",tz="UTC")
    g=pd.Series(range(1,10),index=idx,dtype=float)
    sky=pd.Series([0,0,19.99,20,100,200,300,400,500],index=idx)
    angle=pd.Series(18.,index=idx)
    base=predictors("Tunis",g,sky,angle)
    assert list(base)==FEATURES and len(FEATURES)==12
    assert base.iloc[3].fraction==0 and base.iloc[3].low_sun==1
    assert base.iloc[4].fraction==4/20 and base.iloc[4].low_sun==0
    for i in range(3,len(idx)):
        altered=g.copy()
        altered.iloc[i:]=1000
        pd.testing.assert_frame_equal(base.iloc[:i+1],predictors("Tunis",altered,sky,angle).iloc[:i+1])
    gap=g.copy()
    gap.iloc[4]=np.nan
    missing=predictors("Tunis",gap,sky,angle)
    assert missing.mean_3h.iloc[5:8].isna().all() and missing.mean_3h.iloc[8]==7
    with pytest.raises(ValueError):
        predictors("Tunis",g.drop(idx[4]),sky.drop(idx[4]),angle.drop(idx[4]))


def test_calendar_and_site_guards():
    idx=pd.date_range("2020-12-31 12:00",periods=6,freq="h",tz="UTC")
    x=pd.Series(50.,index=idx)
    korea=predictors("Seoul",x,x,x)
    assert korea.day_sin.iloc[2]==pytest.approx(math.sin(2*math.pi*365/366))
    assert korea.day_sin.iloc[3]==0 and korea.day_cos.iloc[3]==1
    assert korea.hour_sin.iloc[3]==pytest.approx(math.sin(math.pi/24))
    with pytest.raises(ValueError,match="Mixed"):
        site_rows("Seoul",pd.DataFrame({"site":["Seoul","Tunis"],"start_utc":idx[:2]}))
    with pytest.raises(ValueError,match="Development"):
        site_rows("Seoul",pd.DataFrame({"site":["Seoul"],"start_utc":[END]}))


def test_raw_lags_labels_and_coverage(rows):
    assert rows.target_utc.max()<END and len(rows)==130152 and not rows.duplicated(KEY).any()
    assert np.isfinite(rows[FEATURES+["label"]]).all().all()
    assert rows.elevation.gt(5).all()
    manifest=json.loads(MANIFEST.read_bytes())
    for site,d in rows.groupby("site"):
        source={}
        for y in range(2015,2023):
            raw=(RAW/site/f"{y}.json").read_bytes()
            assert hashlib.sha256(raw).hexdigest()==manifest[f"{site}/{y}"]["sha256"]
            source.update(json.loads(raw)["properties"]["parameter"][GHI])
        values=pd.Series(source)
        values.index=pd.to_datetime(values.index,format="%Y%m%d%H",utc=True)
        for offset,col in enumerate(["label","latest","previous","oldest"]):
            np.testing.assert_array_equal(d[col],values.loc[d.target_utc-offset*H])
    np.testing.assert_allclose(rows.change,rows.latest-rows.previous)
    np.testing.assert_allclose(rows.mean_3h,rows[["latest","previous","oldest"]].mean(axis=1))
    valid=rows[rows.target_utc>=START].set_index(KEY).sort_index()
    ref=pd.read_csv(REPORT/"baselines/validation.csv",parse_dates=["target_utc"]).set_index(KEY).sort_index()
    assert valid.index.equals(ref.index) and len(valid)==16262
    np.testing.assert_array_equal(valid.low_sun,ref.fallback)
    np.testing.assert_allclose(valid.fraction,np.where(ref.fallback,0,ref.A0/ref.previous_clear))


@pytest.mark.parametrize("country",list(COUNTRIES))
def test_split_restrictions(rows,country):
    local=set(COUNTRIES[country])
    b,v=split(rows,country,"B")
    c,vc=split(rows,country,"C")
    d,vd=split(rows,country,"D")
    pd.testing.assert_frame_equal(v,vc)
    pd.testing.assert_frame_equal(v,vd)
    assert set(v.site)==local and v.target_utc.between(START,END,inclusive="left").all()
    pd.testing.assert_frame_equal(c[c.site.isin(local)],b)
    foreign=c[~c.site.isin(local)]
    assert set(foreign.site)==set(SITES)-local and foreign.target_utc.max()<SHORT
    assert set(b.site)==set(d.site)==local
    assert (b.target_utc-3*H>=SHORT).all()
    for part in (b,c,d):
        assert (part.target_utc-3*H>=FIRST).all() and part.target_utc.max()+H<=START
    boundary=d[(d.target_utc>=SHORT)&(d.target_utc<SHORT+3*H)]
    assert len(boundary)==(6 if country=="South Korea" else 0)
    assert set(b.index)==set(d[d.target_utc>=SHORT+3*H].index)
    assert len(foreign)==len(rows[(~rows.site.isin(local))&(rows.target_utc<SHORT)])
    bad=rows.iloc[:1].copy()
    bad["target_utc"]=END
    with pytest.raises(ValueError):
        split(bad,country,"B")


def test_worked_tunis_example(rows):
    u=pd.Timestamp("2022-01-01 10:00Z")
    row=rows[(rows.site=="Tunis")&(rows.target_utc==u)].iloc[0]
    expected=[365.12,253.68,114.78,111.44,733.58/3,365.12/370.06059683300026,
              0,28.92504002075794,math.sin(2*math.pi*11.5/24),math.cos(2*math.pi*11.5/24),0,1]
    np.testing.assert_allclose(row[FEATURES].to_numpy(dtype=float),expected,atol=1e-10)
    assert row.label==419.60


def test_train_only_scaling(rows):
    altered=rows.copy()
    altered.loc[altered.target_utc>=START,"latest"]+=900
    for country in COUNTRIES:
        for run in ("B","C","D"):
            x,y,v,truth,_=model_inputs(rows,country,run)
            xs,ys,vs,_,scaler=model_inputs(altered,country,run,scale=True)
            assert list(xs)==list(vs)==FEATURES and x.index.equals(y.index)
            assert v.index.equals(truth.index) and ys.equals(y)
            assert scaler.n_samples_seen_==len(x)
            np.testing.assert_allclose(scaler.mean_,x.mean(),atol=1e-10)
            np.testing.assert_allclose(xs.mean(),0,atol=1e-10)
            assert vs.latest.mean()>1
