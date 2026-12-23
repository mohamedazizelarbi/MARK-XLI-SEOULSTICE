"""Training mixture experiment. Run selection before evaluation."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from controlled import load, fold
from phase10 import targets, verify, MANIFEST, START, END, FEATURES, KEY, REPORT, SITES, sha

OUT = REPORT/"proportion"
RATIOS = [0,.125,.25,.5,.75,1,1.25,1.5,2,3,"all"]


def allocation(k,t,y):
    ledger = REPORT/f"matching/matches_{y}.csv.gz"
    d = pd.read_csv(ledger,parse_dates=["source_time","time"])
    assert len(d)==len(t) and d.time.dt.year.eq(y-1).all()
    groups = k.groupby([k.site,k.target_utc.dt.year,k.target_utc.dt.month]).groups
    counts = d.groupby([d.source,d.source_time.dt.year,d.source_time.dt.month]).size()
    base = np.array([counts.get(key,0) for key in groups])
    cap = np.array([len(g) for g in groups.values()])
    assert base.sum()==len(t) and (base<=cap).all()
    weights = {}
    prev = np.zeros(len(cap),dtype=int)
    for ratio in RATIOS:
        n = len(k) if ratio=="all" else min(round(ratio*len(t)),len(k))
        quota = base*n/len(t)
        take = np.maximum(prev,np.minimum(cap,np.floor(quota).astype(int)))
        while take.sum()<n:
            valid = np.where(take<cap)[0]
            order = valid[np.argsort((take-quota)[valid],kind="stable")]
            take[order[:n-take.sum()]]+=1
        assert take.sum()==n and (take<=cap).all() and (take>=prev).all()
        if ratio==1:
            np.testing.assert_array_equal(take,base)
        weights[str(ratio)] = prev = take
    return list(groups.values()),weights


def batches(k,t,y,seeds,legacy):
    groups,weights = allocation(k,t,y)
    for seed in seeds:
        rng = np.random.default_rng(seed)
        perm = [rng.permutation(g) for g in groups]
        for rule,sizes in weights.items():
            if seed!=seeds[0] and rule in ("0","all"):
                continue
            idx = np.concatenate([p[:n] for p,n in zip(perm,sizes)])
            yield rule,seed,idx
    if legacy:
        for seed in range(42,47):
            rng = np.random.default_rng(seed)
            yield "legacy",seed,np.concatenate([rng.choice(g,n,replace=False) for g,n in zip(groups,weights["1"])])


def run(dev,y,seeds,cfg,test=None):
    k,t,v = fold(dev,START.replace(year=y),12)
    if test is not None:
        v = test
    assert t.target_utc.min().year==y-1 and t.target_utc.max().year<y and k.target_utc.max().year<y-1
    train = pd.concat([k,t]).sort_index()
    xx,yy = train[FEATURES].to_numpy(),train.label.to_numpy()
    vx = v[FEATURES].to_numpy()
    truth = v.label.to_numpy()
    ids = train.index
    sites = v.index.get_level_values("site")
    def one(job):
        rule,seed,idx = job
        assert len(np.unique(idx))==len(idx) and np.isin(idx,k.index).all()
        pos = np.sort(ids.get_indexer(np.concatenate([idx,t.index])))
        assert pos.min()>=0
        m = XGBRegressor(**cfg).fit(xx[pos],yy[pos])
        p = m.predict(vx).astype(float)
        assert np.isfinite(p).all()
        e = p-truth
        mae = [np.abs(e[sites==s]).mean() for s in SITES]
        rmse = [np.sqrt(np.mean(e[sites==s]**2)) for s in SITES]
        return [y,rule,seed,len(t),len(idx),len(p),*mae,np.mean(mae),np.mean(rmse),int((p<0).sum())],p
    records = []
    predictions = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        for row,p in pool.map(one,batches(k,t,y,seeds,test is not None)):
            records.append(row)
            predictions[f"{row[1]}_{row[2]}"] = p
    print("Completed",y,len(records),flush=True)
    return pd.DataFrame(records,columns="fold rule seed local korea hours Tunis Tozeur mae rmse negatives".split()),pd.DataFrame(predictions,index=v.index)


def fingerprint():
    paths = [OUT/"design.md",OUT/"ranking.csv",OUT/"development.csv",Path(__file__),
             *(REPORT/f"matching/matches_{y}.csv.gz" for y in range(2019,2023))]
    return {f.name:sha(f) for f in paths}


def select(dev,cfg):
    scores = pd.concat([run(dev,y,range(100,106),cfg)[0] for y in range(2019,2023)])
    scores.to_csv(OUT/"development.csv",index=False)
    rank = scores.groupby(["rule","fold"])[["mae","korea"]].mean().groupby(level=0).mean().sort_values(["mae","korea"])
    rank.to_csv(OUT/"ranking.csv")
    print(rank)
    (OUT/"selection.json").write_text(json.dumps(dict(rule=rank.index[0],hashes=fingerprint()),indent=2))


def evaluate(dev,cfg):
    lock = json.loads((OUT/"selection.json").read_text())
    assert lock["hashes"]==fingerprint()
    manifest = json.loads(MANIFEST.read_bytes())
    parts = []
    for site in SITES:
        obs,x = targets(site,manifest)
        parts.append(x.assign(site=site,label=obs.observed).rename_axis("target_utc").reset_index().set_index(KEY))
    test = pd.concat(parts)
    rows,p = run(dev,2022,range(200,212),cfg,test)
    ref = pd.read_csv(REPORT/"matching/paired.csv.gz",parse_dates=["target_utc"]).set_index(KEY).loc[p.index]
    assert len(ref)==16272 and p.index.is_unique
    np.testing.assert_array_equal(test.label,ref.label)
    for a,b in [("0_200","local"),("all_200","pooled")]+[(f"legacy_{i}",f"random{i}") for i in range(42,47)]:
        np.testing.assert_array_equal(p[a],ref[b])
    assert abs(rows[rows.rule=="legacy"].mae.mean()-23.348711251982884)<1e-10
    rows.to_csv(OUT/"scores.csv",index=False)
    p.assign(label=test.label).to_csv(OUT/"paired.csv.gz",compression={"method":"gzip","mtime":0})
    print(rows.groupby("rule").mae.agg(["mean","std","min","max"]).sort_values("mean"))


if __name__=="__main__":
    {"select":select,"evaluate":evaluate}[sys.argv[1]](load(END),verify()["config"])
