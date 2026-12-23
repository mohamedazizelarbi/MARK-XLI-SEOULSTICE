"""Post-test exploratory matching. No Korean test years."""
import json
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from xgboost import XGBRegressor
from controlled import load, fold
from phase10 import targets, verify, MANIFEST, END, START, H, FEATURES, KEY, REPORT, SITES
from match_cloud import OUT, clouds

RAND = [f"random{i}" for i in range(42,47)]
NAMES = ["local","pooled","matched",*RAND]


def vectors(d,c):
    def lag(i):
        keys = pd.MultiIndex.from_arrays([d.site,d.target_utc-i*H])
        return c.loc[keys].values
    a = lag(1)
    return np.column_stack([a,a-lag(2),d.fraction,d.low_sun,d.elevation])


def select(t,k,c):
    a,b = vectors(t,c),vectors(k,c)
    mean,std = a.mean(0),a.std(0)
    a,b = (a-mean)/std,(b-mean)/std
    tree = cKDTree(b)
    dist,idx = tree.query(a,16)
    used = np.zeros(len(k),bool)
    picks = np.empty(len(t),int)
    for i in np.random.default_rng(42).permutation(len(t)):
        candidates = idx[i]
        while used[candidates].all():
            candidates = tree.query(a[i],min(len(k),2*len(candidates)))[1]
        j = candidates[~used[candidates]][0]
        used[j] = True
        picks[i] = j
    matched = k.iloc[picks]
    if not matched.index.is_unique or len(matched)!=len(t):
        raise ValueError("Invalid match")
    ledger = pd.DataFrame(dict(local=t.site.values,time=t.target_utc.values,source=matched.site.values,
                          source_time=matched.target_utc.values,distance=np.linalg.norm(a-b[picks],axis=1)))
    subsets = {"matched":matched}
    groups = k.groupby([k.site,k.target_utc.dt.year,k.target_utc.dt.month]).groups
    for seed,name in enumerate(RAND,42):
        rng = np.random.default_rng(seed)
        shuffled = matched.copy()
        indices = shuffled.index.to_numpy(copy=True)
        for rows in groups.values():
            pos = np.flatnonzero(matched.index.isin(rows))
            indices[pos] = rng.choice(rows,len(pos),replace=False)
        subsets[name] = k.loc[indices]
        assert len(np.unique(indices))==len(t)
        np.testing.assert_array_equal(k.loc[indices].site,matched.site)
        np.testing.assert_array_equal(k.loc[indices].target_utc.dt.strftime("%Y%m"),matched.target_utc.dt.strftime("%Y%m"))
        ledger[name] = np.linalg.norm(a-b[k.index.get_indexer(indices)],axis=1)
    return subsets,ledger


def replay():
    cfg = verify()["config"]
    c = clouds().set_index(KEY).cloud
    dev = load(END)
    parts = []
    for y in range(2019,2023):
        k,t,v = fold(dev,START.replace(year=y),12)
        subsets,ledger = select(t,k,c)
        ledger.to_csv(OUT/f"matches_{y}.csv.gz",index=False,compression={"method":"gzip","mtime":0})
        if y==2022:
            manifest = json.loads(MANIFEST.read_bytes())
            extra = []
            for site in SITES:
                obs,x = targets(site,manifest)
                extra.append(x.assign(site=site,label=obs.observed).rename_axis("target_utc").reset_index().set_index(KEY))
            v = pd.concat([v,*extra],verify_integrity=True)
        out = v[["label"]].copy()
        for name,source in dict(local=k.iloc[:0],pooled=k,**subsets).items():
            train = pd.concat([t,source]).sort_index()
            assert train.target_utc.max()<v.index.get_level_values(1).min()
            model = XGBRegressor(**cfg).fit(train[FEATURES],train.label)
            out[name] = model.predict(v[FEATURES]).astype(float)
        parts.append(out)
        print(y,len(k),len(t),flush=True)
    p = pd.concat(parts,verify_integrity=True).sort_index()
    for f in ("freeze/validation.csv","phase10/predictions.csv"):
        r = pd.read_csv(REPORT/f,parse_dates=["target_utc"])
        r = r[r.site.isin(SITES)].set_index(KEY)
        np.testing.assert_array_equal(p.loc[r.index,["label","local","pooled"]],r[["observed","B","C"]])
    assert len(p)==48802 and np.isfinite(p.values).all()
    p.to_csv(OUT/"paired.csv.gz",compression={"method":"gzip","mtime":0})


if __name__=="__main__":
    replay()
