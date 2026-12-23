"""Three matched training budgets. Fixed forecasts, no tuning or Korean test data."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from proportion import (allocation, fingerprint, load, fold, targets, MANIFEST, END,
                        START, KEY, FEATURES, REPORT, SITES, verify, sha)

OUT = REPORT/"ensembles"
ARMS = ["one","mixed","seven"]
SEEDS = range(300,312)
RECORD = 22.63431564520615


def train_sets(dev):
    kr,tn,_ = fold(dev,START,12)
    older = dev[dev.site.isin(SITES)&(dev.target_utc.dt.year<=2020)]
    assert (len(tn),len(kr),len(older))==(8128,48828,48802)
    groups,allocation_counts = allocation(kr,tn,2022)
    quota = kr.loc[np.concatenate([g[:n] for g,n in zip(groups,allocation_counts["0.75"])])]
    def months(g):
        return g.groupby([g.target_utc.dt.year,g.target_utc.dt.month]).groups
    pools = [months(a) for a in (tn,kr,older)]
    counts = months(quota)
    for seed in SEEDS:
        rng = np.random.default_rng(seed)
        draws = [[],[],[]]
        for (y,m),indices in counts.items():
            u = rng.random(len(indices))
            for i,pool in enumerate(pools):
                rows = pool[(2021 if i==0 else y,m)]
                draws[i].extend(rows.to_numpy()[(len(rows)*u).astype(int)])
        for arm,extra in zip(ARMS,draws):
            assert len(extra)==6096
            yield arm,seed,np.array(extra),np.sort(np.r_[tn.index.values,extra])


def main():
    cfg = verify()["config"]
    assert json.loads((REPORT/"proportion/selection.json").read_text())["hashes"]==fingerprint()
    dev = load(END)
    assert dev.index.equals(pd.RangeIndex(len(dev)))
    manifest = json.loads(MANIFEST.read_bytes())
    frames = []
    for site in SITES:
        obs,x = targets(site,manifest)
        frames.append(x.assign(site=site,label=obs.observed).rename_axis("target_utc").reset_index().set_index(KEY))
    test = pd.concat(frames)
    old = pd.read_csv(REPORT/"proportion/paired.csv.gz",parse_dates=["target_utc"]).set_index(KEY)
    phase = pd.read_csv(REPORT/"phase10/predictions.csv",parse_dates=["target_utc"]).set_index(KEY)
    assert len(test)==16272 and test.index.is_unique
    for ref,col in [(old,"label"),(phase,"observed")]:
        pd.testing.assert_index_equal(test.index,ref.index)
        np.testing.assert_array_equal(test.label,ref[col])
    result = test[["label"]].copy()
    result["record"] = old[[f"0.75_{i}" for i in range(200,212)]].mean(axis=1)
    assert abs((result.record-result.label).abs().groupby(level=0).mean().mean()-RECORD)<1e-10
    result["full_local"] = phase.D
    jobs = list(train_sets(dev))
    xx,yy,v = dev[FEATURES].to_numpy(),dev.label.to_numpy(),test[FEATURES].to_numpy()
    def fit(job):
        arm,seed,extra,idx = job
        assert len(idx)==14224 and dev.target_utc.iloc[idx].max()<START
        model = XGBRegressor(**cfg).fit(xx[idx],yy[idx])
        assert model.get_booster().num_boosted_rounds()==400
        pred = model.predict(v).astype(float)
        assert np.isfinite(pred).all()
        e = pd.Series(pred,index=test.index)-test.label
        return pred,[arm,seed,len(idx),len(np.unique(idx)),len(np.unique(extra)),
                     hashlib.sha256(idx.astype("<i8").tobytes()).hexdigest(),
                     e.abs().groupby(level=0).mean().mean(),
                     np.sqrt(e.pow(2).groupby(level=0).mean()).mean(),int((pred<0).sum())]
    logs = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        for pred,row in pool.map(fit,jobs):
            result[f"{row[0]}_{row[1]}"] = pred
            logs.append(row)
    for a in ARMS:
        parts = result[[f"{a}_{seed}" for seed in SEEDS]]
        assert len(parts.T.drop_duplicates())==12
        result[a] = parts.mean(axis=1)
    log = pd.DataFrame(logs,columns="arm seed rows unique_rows unique_extra index_hash mae rmse negatives".split())
    log.to_csv(OUT/"members.csv",index=False)
    result.to_csv(OUT/"paired.csv.gz",compression={"method":"gzip","mtime":0})
    files = [Path(__file__),OUT/"design.md",OUT/"paired.csv.gz",OUT/"members.csv",REPORT/"proportion/paired.csv.gz"]
    (OUT/"run.json").write_text(json.dumps(dict(config=cfg,hashes={str(p.relative_to(REPORT.parent).as_posix()):sha(p) for p in files}),indent=2))
    print(log.groupby("arm").mean(numeric_only=True))
    print(result[[*ARMS,"record","full_local"]].sub(test.label,axis=0).abs().groupby(level=0).mean().mean())


if __name__=="__main__":
    main()
