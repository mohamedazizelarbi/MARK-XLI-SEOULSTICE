"""Phase 08. Fixed first-pass comparison on 2022. No selection or test-year access."""
import hashlib
import json
import platform
import subprocess
from importlib.metadata import version

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from xgboost import XGBRegressor

from features import FILE, FEATURES, KEY, COUNTRIES, REPORT, START, END, SHORT, model_inputs

ROOT = REPORT.parent
OUT = REPORT/"comparison"
MODELS = FILE.parent/"phase08"
BASE = REPORT/"baselines/validation.csv"
PARAMS = dict(objective="reg:squarederror",random_state=42,n_jobs=1,tree_method="hist",
              max_depth=3,learning_rate=0.05,n_estimators=200,subsample=1.0,colsample_bytree=1.0)
RIDGE = dict(alpha=1.0,solver="svd")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(frame, cols):
    scores = []
    for country,sites in COUNTRIES.items():
        for name in cols:
            values = []
            for site in sites:
                d = frame.loc[site]
                err = d[name].to_numpy(dtype=float)-d.observed.to_numpy()
                if not len(err) or not np.isfinite(err).all():
                    raise ValueError("Nonfinite or missing forecast")
                values.append([len(err),np.abs(err).mean(),np.sqrt(np.square(err).mean())])
                scores.append([country,site,name,*values[-1]])
            n,mae,rmse = np.mean(values,axis=0)
            scores.append([country,country,name,int(n*2),mae,rmse])
    return pd.DataFrame(scores,columns=["country","area","model","hours","mae","rmse"])


def fit(rows,ref,country,run,method):
    diagnostic = method=="ridge"
    x,y,v,truth,scaler = model_inputs(rows,country,run,scale=diagnostic)
    target = ref.loc[ref.index.get_level_values("site").isin(COUNTRIES[country])]
    if (not v.index.sort_values().equals(target.index) or
            x.index.get_level_values("target_utc").max()>=START):
        raise ValueError("Split differs from protocol")
    np.testing.assert_array_equal(truth.sort_index(),target.observed)
    learner = Ridge(**RIDGE) if diagnostic else XGBRegressor(**PARAMS)
    learner.fit(x,y)
    predictions = learner.predict(v).astype(float)
    if not np.isfinite(predictions).all():
        raise ValueError("Nonfinite predictions")
    stem = country.replace(" ","_")+"_"+run
    if diagnostic:
        path = MODELS/(stem+"_ridge.json")
        path.write_text(json.dumps(dict(features=FEATURES,mean=scaler.mean_.tolist(),
            scale=scaler.scale_.tolist(),coef=learner.coef_.tolist(),intercept=float(learner.intercept_))))
    else:
        path = MODELS/(stem+".ubj")
        learner.save_model(path)
    years = x.index.get_level_values("target_utc").year
    counts = x.groupby([x.index.get_level_values("site"),years]).size()
    record = dict(country=country,method=method,run=run,train=len(x),validation=len(v),
        by_site_year={f"{site}/{year}":int(n) for (site,year),n in counts.items()},
        artefact=path.name,sha256=sha(path),negative_predictions=int((predictions<0).sum()))
    return pd.Series(predictions,index=v.index),record


def main():
    rows = pd.read_parquet(FILE)
    ref = pd.read_csv(BASE,parse_dates=["target_utc"]).set_index(KEY).sort_index()
    dates = ref.index.get_level_values("target_utc")
    if (not ref.index.is_unique or dates.min()<START or dates.max()>=END
            or len(ref)!=16262 or not ref.eligible.all() or rows.target_utc.max()>=END):
        raise ValueError("Invalid development data")
    OUT.mkdir(exist_ok=True)
    MODELS.mkdir(exist_ok=True)
    sizes = {c:int((rows.site.isin(s)&(rows.target_utc<SHORT)).sum()) for c,s in COUNTRIES.items()}
    if max(sizes.values())>1.05*min(sizes.values()):
        raise ValueError("Monthly matched sensitivity required for changed archive")
    pred = ref[["observed","A0","A"]].copy()
    log = []
    for method in ("ridge","xgboost"):
        for run in "BCD":
            parts = []
            for country in COUNTRIES:
                p,record = fit(rows,ref,country,run,method)
                parts.append(p)
                log.append(record)
            combined = pd.concat(parts,verify_integrity=True).sort_index()
            if not combined.index.equals(ref.index):
                raise ValueError("Unpaired keys")
            pred[("ridge_" if method=="ridge" else "")+run] = combined
        print(method,"verified",len(pred),"matched hours per run",flush=True)
    scores = score(pred,list(pred.columns[1:]))
    wide = scores.pivot(index="area",columns="model",values="mae")
    changes = pd.DataFrame({name+"_minus_C":wide[name]-wide.C for name in ("B","D","A")})
    changes["relative_gain_pct"] = 100*changes.B_minus_C/wide.B
    for rec in log:
        name = ("ridge_" if rec["method"]=="ridge" else "")+rec["run"]
        selected = scores[(scores.country==rec["country"])&(scores.model==name)]
        rec["scores"] = selected[["area","mae","rmse"]].to_dict("records")
    pred.to_csv(OUT/"validation.csv")
    flags = pred.drop(columns=["observed","A0","A"]).stack().rename("prediction")
    flags.index.names = [*KEY,"model"]
    flags[flags<0].to_csv(OUT/"negative_predictions.csv")
    scores.to_csv(OUT/"scores.csv",index=False)
    changes.to_csv(OUT/"gains.csv")
    paths = [FILE,BASE,REPORT/"archive/manifest.json",REPORT/"features/counts.csv",
             *sorted((ROOT/"src").glob("*.py"))]
    source = json.loads((REPORT/"archive/manifest.json").read_bytes())
    metadata = dict(base_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
        input_and_code_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in paths},
        python=platform.python_version(),versions={p:version(p) for p in ("xgboost","scikit-learn","numpy","pandas","pvlib","pyarrow")},
        nasa_api=sorted({v["header"]["api"]["version"] for v in source.values()}),
        source_products=sorted({s for v in source.values() for s in v["header"]["sources"]}),
        validation_year=2022,features=FEATURES,added_rows=sizes,config=PARAMS,ridge=RIDGE,
        ridge_scaling="training-only StandardScaler",clipping=False,runs=log)
    (OUT/"runs.json").write_text(json.dumps(metadata,indent=2)+"\n",encoding="utf8")
    print(wide.round(4).to_string())
    print(changes.round(4).to_string())


if __name__=="__main__":
    main()
