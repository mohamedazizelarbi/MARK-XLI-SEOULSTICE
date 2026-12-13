"""Final exploratory transfer grid. Selection has no 2022 rows."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from features import FEATURES, FIRST, FILE, H, KEY, REPORT, START, SITES as ALL
from scarcity import SITES
from train import PARAMS, sha

OUT = REPORT/"controlled"
P = (25,50,75,100,125,150)
K = (1,3,6,12)


def hashes():
    return {path.name:sha(path) for path in
            [FILE, OUT/"design.md", OUT/"ranking.csv", OUT/"fold_scores.csv",
             *(Path(__file__).with_name(f+".py") for f in
               ("controlled","train","features","scarcity","validation_margins"))]}


def load(end):
    data = pd.read_parquet(FILE,filters=[("target_utc","<",end)])
    u = data.target_utc
    if (u.min()<FIRST or u.max()>=end or data.duplicated(KEY).any()
            or set(data.site)!=set(ALL) or not np.isfinite(data[FEATURES+["label"]]).all().all()):
        raise ValueError("Invalid inputs")
    return data


def fold(data,start,m):
    u = data.target_utc
    home = data.site.isin(SITES)
    cutoff = start-pd.DateOffset(years=1)
    kr = data[~home & (u-3*H>=FIRST) & (u<cutoff)]
    tn = data[home & (u-3*H>=start-pd.DateOffset(months=m)) & (u<start)]
    val = data[home & (u>=start) & (u<start+pd.DateOffset(years=1))]
    return kr,tn,val.set_index(KEY).sort_index()


def fit(d,n,prior=None,w=None):
    model = XGBRegressor(**{**PARAMS,"n_estimators":n})
    model.fit(d[FEATURES],d.label,xgb_model=prior,sample_weight=w)
    trees = model.get_booster().get_dump()
    if len(trees)!=n+(prior.num_boosted_rounds() if prior else 0):
        raise ValueError("Tree count")
    if prior and trees[:len(trees)-n]!=prior.get_dump():
        raise ValueError("Pretraining trees changed")
    return model


def weighted(kr,tn,m,k):
    if not k:
        return tn,None
    pool = pd.concat([tn,kr]).sort_index()
    home = pool.site.isin(SITES)
    weights = len(pool)*np.where(home,m/len(tn),k/len(kr))/(m+k)
    np.testing.assert_allclose([weights.mean(),weights[~home].sum()/len(pool)],[1,k/(m+k)])
    return pool,weights


def run(kr,tn,val,m,settings):
    for p in sorted({a for a,b in settings.values()}):
        prior = fit(kr,p).get_booster() if p else None
        raw = prior.save_raw() if p else None
        for name,(a,k) in settings.items():
            if a!=p:
                continue
            rows,w = weighted(kr,tn,m,k)
            model = fit(rows,200-p,prior,w)
            pred = model.predict(val[FEATURES]).astype(float)
            if not np.isfinite(pred).all() or (p and raw!=prior.save_raw()):
                raise ValueError("Invalid forecast or changed prior")
            yield name,model,pred


def select():
    data = load(START)
    grid = {(p,k):(p,k) for p in (0,*P) for k in (0,*K) if p or k}
    records = []
    for year in (2019,2020,2021):
        kr,tn,val = fold(data,START.replace(year=year),12)
        for (p,k),_,pred in run(kr,tn,val,12,grid):
            family = "hybrid" if p and k else "pretrain" if p else "adaptive"
            err = (val.label-pred).abs()
            for site in SITES:
                e = err.loc[site]
                records.append([family,p,k,year,site,len(kr),len(tn),len(e),e.mean()])
        print(year,len(kr),len(tn),len(val),flush=True)
    scores = pd.DataFrame(records,columns="family p k year site korean local valid mae".split())
    scores.to_csv(OUT/"fold_scores.csv",index=False)
    rank = scores.groupby(["family","p","k"],as_index=False).mae.mean().sort_values(["mae","p","k"])
    rank.to_csv(OUT/"ranking.csv",index=False)
    chosen = {r.family:[r.p,r.k] for r in rank.drop_duplicates("family").itertuples()}
    print(chosen)
    (OUT/"selection.json").write_text(json.dumps(dict(chosen=chosen,hashes=hashes(),params=PARAMS),indent=2)+"\n")


if __name__=="__main__":
    select()
