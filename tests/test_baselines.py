"""Rebuild the 2022 scores from annual POWER JSON and lower-level pvlib calls."""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pvlib import atmosphere, clearsky, irradiance, solarposition

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from collect import RAW, MANIFEST, SITES, GHI
from example_cloud import CACHE, OUT, EXAMPLES
from baselines import predict, window, END, H, ZONES


def test_threshold_gaps_and_leakage():
    # Artificial test vectors only. They never enter any scores.
    idx = pd.date_range("2021-12-31 21:00",periods=9,freq="h",tz="UTC")
    g = pd.Series([1.,2.,10.,30.,40.,50.,60.,70.,80.],index=idx)
    s = pd.Series([0.,0.,19.99,20.,50.,0.,0.,0.,0.],index=idx)
    first = predict(g,s)
    assert first.iloc[:3].A.isna().all()
    assert first.iloc[3].fallback and first.iloc[3].A==10
    assert not first.iloc[4].fallback and first.iloc[4].A==75
    assert first.iloc[5].A==0 and first.iloc[6].A==50
    changed = g.copy()
    changed.iloc[4:] = 900
    pd.testing.assert_frame_equal(first.iloc[:5],predict(changed,s).iloc[:5])
    changed.iloc[3] = np.nan
    assert predict(changed,s).iloc[4:7].A.isna().all()
    with pytest.raises(ValueError):
        predict(g.drop(idx[4]),s.drop(idx[4]))
    with pytest.raises(ValueError):
        window("Tunis",END,END+H)


def physics(lat,lon):
    grid = pd.date_range("2021-12-31 23:02:30","2022-12-31 23:57:30",freq="5min",tz="UTC")
    pressure = atmosphere.alt2pres(0)
    pos = solarposition.spa_python(grid,lat,lon,altitude=0,pressure=pressure,temperature=12)
    zen = pos.apparent_zenith
    air = atmosphere.get_absolute_airmass(atmosphere.get_relative_airmass(zen),pressure)
    turbidity = clearsky.lookup_linke_turbidity(grid,lat,lon)
    clear = clearsky.ineichen(zen,air,turbidity,altitude=0,
                              dni_extra=irradiance.get_extra_radiation(grid)).ghi
    assert clear.notna().all() and clear.resample("h").size().eq(12).all()
    return clear.resample("h").mean()


def test_full_validation_replay():
    v = pd.read_csv(OUT/"validation.csv",parse_dates=["target_utc"])
    scores = pd.read_csv(OUT/"scores.csv",index_col="area")
    manifest = json.loads(MANIFEST.read_bytes())
    assert len(v)==16262 and set(v.site)==set(SITES) and v.eligible.all()
    assert not v.duplicated(["site","target_utc"]).any()
    for site,(lat,lon) in SITES.items():
        src = {}
        for year in (2021,2022):
            raw = (RAW/site/f"{year}.json").read_bytes()
            assert hashlib.sha256(raw).hexdigest()==manifest[f"{site}/{year}"]["sha256"]
            src.update(json.loads(raw)["properties"]["parameter"][GHI])
        times = pd.date_range("2022-01-01",periods=8760,freq="h",tz="UTC")
        angles = solarposition.spa_python(times+H/2,lat,lon,altitude=0).elevation.to_numpy()
        frame = v[v.site==site].set_index("target_utc")
        assert frame.index.equals(times[angles>5])
        np.testing.assert_allclose(frame.midpoint_deg,angles[angles>5],atol=1e-8)
        sky = physics(lat,lon)
        np.testing.assert_allclose(frame.target_clear,sky.loc[frame.index],atol=1e-8)
        np.testing.assert_allclose(frame.previous_clear,sky.loc[frame.index-H],atol=1e-8)
        error = {"A0":[],"A":[]}
        for u,row in frame.iterrows():
            actual,a0,g2,g3 = [src[(u-i*H).strftime("%Y%m%d%H")] for i in range(4)]
            assert all(math.isfinite(x) and x>=0 for x in (actual,a0,g2,g3))
            assert actual==row.observed and a0==row.A0
            low = sky[u-H]<20
            smart = a0 if low else (a0/sky[u-H])*sky[u]
            assert row.fallback==low and math.isclose(row.A,smart,abs_tol=1e-8)
            error["A0"].append(a0-actual)
            error["A"].append(smart-actual)
        assert scores.loc[site,"hours"]==len(frame)
        assert scores.loc[site,"fallback_hours"]==frame.fallback.sum()
        for name,errors in error.items():
            mae = math.fsum(map(abs,errors))/len(errors)
            rmse = math.sqrt(math.fsum(x*x for x in errors)/len(errors))
            assert scores.loc[site,name+"_mae"]==pytest.approx(mae,abs=1e-8)
            assert scores.loc[site,name+"_rmse"]==pytest.approx(rmse,abs=1e-8)
    for country,x,y in [("Tunisia","Tunis","Tozeur"),("South Korea","Seoul","Daegu")]:
        for col in ("A0_mae","A_mae","A0_rmse","A_rmse","hours","fallback_hours"):
            total = scores.loc[x,col]+scores.loc[y,col]
            assert scores.loc[country,col]==pytest.approx(total if "hours" in col else total/2)
    np.testing.assert_allclose(scores.reduction_pct,100*(scores.A0_mae-scores.A_mae)/scores.A0_mae)


def test_example_evidence():
    ex = pd.read_csv(OUT/"examples.csv",parse_dates=["target_utc"])
    chosen = pd.read_csv(EXAMPLES)
    cloud = pd.read_csv(OUT/"cloud_sources.csv")
    assert len(ex)==288 and len(cloud)==len(chosen)==12
    assert np.isfinite(ex[["A0","A","observed"]]).all().all()
    for r in chosen.itertuples():
        d = ex[(ex.site==r.site)&(ex.local_day==r.date)]
        assert len(d)==24 and d.hour.tolist()==list(range(24))
        assert d.target_utc.dt.tz_convert(ZONES[r.site]).dt.strftime("%Y-%m-%d").eq(r.date).all()
        assert d.edge.eq("rise").sum()==d.edge.eq("set").sum()==1
        assert d.loc[d.edge=="rise","fallback"].all()
        raw = (CACHE/f"{r.site}-{r.date}.json").read_bytes()
        rec = cloud[(cloud.site==r.site)&(cloud.local_day==r.date)].iloc[0]
        assert rec.sha256==hashlib.sha256(raw).hexdigest()
        values = json.loads(raw)["properties"]["parameter"]
        for row in d.itertuples():
            k = row.target_utc.strftime("%Y%m%d%H")
            assert row.cloud_pct==values["CLOUD_AMT"][k] and row.observed==values[GHI][k]
            assert row.A0==values[GHI][(row.target_utc-H).strftime("%Y%m%d%H")]
    assert ex.partial_cloud.equals(ex.cloud_pct.between(25,75)&ex.eligible)
    assert ex.partial_cloud.sum()==52
