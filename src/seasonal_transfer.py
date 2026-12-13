"""Fixed-setting seasonal replay. Never call selection or read reserved years."""
import json
import numpy as np
import pandas as pd

from controlled import (OUT as SOURCE, REPORT, START, FIRST, H, SITES, KEY,
                        FEATURES, PARAMS, hashes, sha, load, fold, run, fit)
from features import END, ZONES

OUT = REPORT/"seasonal_transfer"
SETTINGS = dict(local=[0,0],transfer=[100,0],pretrain=[25,0],adaptive=[0,3],hybrid=[25,3])
MODELS = [*SETTINGS,"full"]
SEASONS = ["Winter","Spring","Summer","Autumn"]


def replay():
    lock = json.loads((SOURCE/"selection.json").read_text())
    checks = json.loads((SOURCE/"checksums.json").read_text())
    for name in ["selection.json","paired.csv"]:
        if sha(SOURCE/name)!=checks["reports/controlled/"+name]:
            raise ValueError("Reference changed")
    if (lock["hashes"]!=hashes() or lock["params"]!=PARAMS or
            lock["chosen"]!={k:SETTINGS[k] for k in ("pretrain","adaptive","hybrid")}):
        raise ValueError("Frozen configuration changed")
    data = load(END)
    old = pd.read_csv(SOURCE/"fold_scores.csv")
    ref = pd.read_csv(SOURCE/"paired.csv",parse_dates=["target_utc"])
    ref = ref[ref.months==12].set_index(KEY).sort_index().rename(columns={"seven_year":"full"})
    for y in range(2017,2023):
        start = START.replace(year=y)
        kr,tn,v = fold(data,start,12)
        full = data[data.site.isin(SITES)&(data.target_utc-3*H>=FIRST)&(data.target_utc<start)]
        if (kr.target_utc.max().year>=y-1 or tn.target_utc.max()>=start or
                tn.target_utc.min()-3*H<start-pd.DateOffset(years=1) or
                full.target_utc.max()>=start or set(v.index.get_level_values(1).year)!={y}):
            raise ValueError("Time boundary")
        out = v[["label"]].rename(columns={"label":"observed"})
        for name,_,pred in run(kr,tn,v,12,SETTINGS):
            out[name] = pred
            if 2019<=y<=2021 and name!="local":
                p,k = SETTINGS[name]
                saved = old[(old.year==y)&(old.p==p)&(old.k==k)].set_index("site")
                mae = (out.observed-out[name]).abs().groupby(level=0).mean()
                np.testing.assert_allclose(mae,saved.loc[mae.index,"mae"],rtol=0,atol=1e-11)
        out["full"] = fit(full,200).predict(v[FEATURES]).astype(float)
        if y==2022:
            pd.testing.assert_index_equal(ref.index,out.index)
            np.testing.assert_array_equal(ref[out.columns],out)
        if not np.isfinite(out).all().all():
            raise ValueError("Missing value")
        times = out.index.get_level_values(1)
        local = (times+H/2).tz_convert(ZONES["Tunis"])
        if not (local.year==y).all() or ZONES["Tunis"]!=ZONES["Tozeur"]:
            raise ValueError("Local calendar mismatch")
        season = np.array(SEASONS)[local.month%12//3]
        print(y,len(kr),len(tn),len(full),len(out),flush=True)
        yield out.reset_index().assign(year=y,season=season)


def summarise(d):
    errors = d[MODELS].sub(d.observed,axis=0)
    month = (d.target_utc+H/2).dt.tz_convert(ZONES["Tunis"]).dt.month.rename("month")
    monthly = errors.abs().groupby([d.year,month,d.site]).mean()
    monthly.groupby(level=[0,1]).mean().to_csv(OUT/"months.csv")
    d.loc[d[MODELS].lt(0).any(axis=1)].to_csv(OUT/"negative_forecasts.csv",index=False)
    keys = [d.year,d.season,d.site]
    city = errors.abs().groupby(keys).mean()
    city["hours"] = errors.groupby(keys).size()
    city["full_years"] = city.index.get_level_values(0)-2015
    city.to_csv(OUT/"cities.csv")
    (errors**2).groupby(keys).mean().pow(.5).to_csv(OUT/"city_rmse.csv")
    annual = city[MODELS].groupby(level=[0,1]).mean()
    annual.to_csv(OUT/"seasons.csv")
    for period,years in [("all",range(2017,2023)),("earlier",range(2017,2019)),
                         ("original",range(2019,2023))]:
        a = annual.loc[annual.index.get_level_values(0).isin(years)]
        a.groupby(level=1).mean().loc[SEASONS].to_csv(OUT/f"{period}.csv")
    gains = []
    for season in SEASONS:
        a = annual.xs(season,level=1)
        for ref in ("local","full"):
            for name in ("transfer","pretrain","adaptive","hybrid"):
                delta = a[ref]-a[name]
                loo = (delta.sum()-delta)/(len(delta)-1)
                gains.append([season,ref,name,delta.mean(),(delta>0).sum(),delta.min(),
                              delta.max(),loo.min(),loo.max()])
    pd.DataFrame(gains,columns="season baseline model gain wins min max omit_min omit_max".split()
                 ).to_csv(OUT/"gains.csv",index=False)


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    pairs = pd.concat(replay(),ignore_index=True)
    pairs.to_csv(OUT/"paired.csv.gz",index=False,compression=dict(method="gzip",mtime=0))
    summarise(pairs)
