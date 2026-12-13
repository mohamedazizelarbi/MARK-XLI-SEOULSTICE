"""Phase 09. Select a shared setting per direction using 2022 only."""
import hashlib
from importlib.metadata import version
from itertools import product
import json
import platform
import subprocess

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from features import FILE, START, END, SHORT, KEY, FEATURES, COUNTRIES, REPORT, model_inputs
from train import ROOT, PARAMS, sha, score

OUT = REPORT/"freeze"
MODELS = FILE.parent/"phase09"
GRID = list(product((3,5),(200,400),(.05,.1)))
ORDER = ["mean_mae","depth","trees","rate"]


def digest(index):
    return hashlib.sha256(index.to_frame(index=False).to_csv(index=False,lineterminator="\n").encode()).hexdigest()


def choose(frame):
    return frame.sort_values(ORDER).iloc[0]


def tune(country,rows,reference):
    sites = COUNTRIES[country]
    ref = reference.loc[reference.index.get_level_values("site").isin(sites)]
    splits, masks, thresholds = {},{},{}
    for run in "BCD":
        x,y,v,t,_ = model_inputs(rows,country,run)
        pd.testing.assert_index_equal(v.index.sort_values(),ref.index)
        np.testing.assert_array_equal(t.sort_index(),ref.observed)
        if x.index.get_level_values(1).max()>=START or not x.index.is_unique:
            raise ValueError("Training boundary")
        splits[run] = x,y,v,t
        masks[run] = dict(train=len(y),validation=len(t),train_keys=digest(x.index),
                          validation_keys=digest(v.index.sort_values()))
        if run=="B":
            for site in sites:
                thresholds[site] = float(np.quantile((y.loc[site]-x.loc[site,"latest"]).abs(),.9,method="linear"))
    records,results = [],{}
    for depth,trees,rate in GRID:
        cfg = dict(PARAMS,max_depth=depth,n_estimators=trees,learning_rate=rate)
        record = dict(country=country,depth=depth,trees=trees,rate=rate)
        pred = ref[["observed","A0","A"]].copy()
        models = {}
        for run,(x,y,v,t) in splits.items():
            model = XGBRegressor(**cfg).fit(x,y)
            models[run] = model
            pred[run] = pd.Series(model.predict(v).astype(float),index=v.index)
            if cfg==PARAMS:
                np.testing.assert_array_equal(pred[run],ref[run])
            for site in sites:
                record[run+"_"+site] = (pred.loc[site,run]-pred.loc[site,"observed"]).abs().mean()
        if not np.isfinite(pred.values).all():
            raise ValueError("Nonfinite forecast")
        record["mean_mae"] = np.mean([record[r+"_"+s] for r in "BCD" for s in sites])
        records.append(record)
        results[depth,trees,rate] = cfg,pred,models
        print(country,depth,trees,rate,record["mean_mae"],flush=True)
    rank = pd.DataFrame(records).sort_values(ORDER)
    best = choose(rank)
    cfg,pred,models = results[best.depth,best.trees,best.rate]
    artefacts = {}
    for run,model in models.items():
        path = MODELS/(country.replace(" ","_")+"_"+run+".ubj")
        model.save_model(path)
        restored = XGBRegressor()
        restored.load_model(path)
        v = splits[run][2]
        np.testing.assert_array_equal(restored.predict(v),pred.loc[v.index,run])
        artefacts[run] = dict(file=path.name,sha256=sha(path),negative=int((pred[run]<0).sum()))
    return rank,pred,dict(config=cfg,mean_mae=float(best.mean_mae),models=artefacts,
                          masks=masks,rapid_change_w_m2=thresholds)


def main():
    OUT.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    sources = ["src","protocol.md","supplement.md","requirements.txt"]
    revision = subprocess.check_output(["git","log","-1","--format=%H","--",*sources],cwd=ROOT,text=True).strip()
    if subprocess.check_output(["git","status","--porcelain","--",*sources],cwd=ROOT):
        raise ValueError("Commit methods before selection")
    rows = pd.read_parquet(FILE,filters=[("target_utc","<",END)])
    ref = pd.read_csv(REPORT/"comparison/validation.csv",parse_dates=["target_utc"]).set_index(KEY).sort_index()
    previous = json.loads((REPORT/"comparison/runs.json").read_bytes())
    if (sha(FILE)!=previous["input_and_code_hashes"]["data/processed/features.parquet"]
            or len(rows)!=130152 or len(ref)!=16262 or not ref.index.is_unique
            or set(ref.index.get_level_values(1).year)!={2022}):
        raise ValueError("Unexpected development snapshot")
    pools = {c:int((rows.site.isin(s)&(rows.target_utc<SHORT)).sum()) for c,s in COUNTRIES.items()}
    if max(pools.values())>1.05*min(pools.values()):
        raise ValueError("Matched sampling needed")
    grid,parts,selected = [],[],{}
    for country in COUNTRIES:
        rank,pred,selected[country] = tune(country,rows,ref)
        grid.append(rank)
        parts.append(pred)
    paired = pd.concat(parts,verify_integrity=True).sort_index()
    pd.testing.assert_index_equal(paired.index,ref.index)
    pd.concat(grid).to_csv(OUT/"grid.csv",index=False)
    paired.to_csv(OUT/"validation.csv")
    scores = score(paired,["A0","A","B","C","D"])
    scores.to_csv(OUT/"scores.csv",index=False)
    flags = paired[list("BCD")].stack().rename("prediction")
    flags.index.names = [*KEY,"model"]
    flags[flags<0].to_csv(OUT/"negative_predictions.csv")
    files = [FILE,REPORT/"archive/manifest.json",REPORT/"coverage.csv",REPORT/"exclusions.csv",
             REPORT/"features/counts.csv",REPORT/"comparison/validation.csv",
             *(ROOT/p for p in sources[1:]),*sorted((ROOT/"src").glob("*.py")),*sorted(OUT.glob("*.csv"))]
    lock = dict(date="2026-12-13",code_revision=revision,python=platform.python_version(),
        versions={p:version(p) for p in previous["versions"]},features=FEATURES,
        rules=["protocol.md","supplement.md"],training_end_exclusive=str(START),validation_year=2022,
        refit=False,clipping=False,test_years=[2023,2024],test_scored=False,
        elevation_strictly_above=5,clear_sky_fallback_below=20,history_hours=3,
        primary="Tunisia equal-site MAE(B) minus MAE(C)",tie_order=ORDER,added_rows=pools,
        directions=selected,sha256={f.relative_to(ROOT).as_posix():sha(f) for f in files})
    (OUT/"lock.json").write_bytes((json.dumps(lock,indent=2,allow_nan=False)+"\n").encode())
    print(scores.pivot(index="area",columns="model",values="mae").round(4))


if __name__=="__main__":
    main()
