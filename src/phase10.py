"""Phase 10. Frozen Tunisian test forecasts. No selection or holdout fitting."""
import json
from importlib.metadata import version

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from baselines import predict
from clean import MANIFEST, TABLE, clean_site
from controlled import fit, fold, load
from features import (END, FEATURES, FILE, FIRST, H, KEY, REPORT, SHORT, START,
                      ZONES, clear_sky, predictors, split)
from scarcity import SITES
from train import ROOT, sha

OUT = REPORT/"phase10"
LOCK = REPORT/"freeze/lock.json"
MODELS = ["A0","A","B","C","D","L","F","P","H","L3","H3","T3"]
STOP = pd.Timestamp("2025-01-01",tz="UTC")


def verify():
    if sha(LOCK)!="d4f413eb2042194f5eabc7077f97a0cab744cfc2056c18b725e0cb08261b323e":
        raise ValueError("Phase 09 lock changed")
    lock = json.loads(LOCK.read_bytes())
    for f,digest in lock["sha256"].items():
        if sha(ROOT/f)!=digest:
            raise ValueError(f"Frozen input changed {f}")
    for name,v in lock["versions"].items():
        if version(name)!=v:
            raise ValueError(name)
    if FEATURES!=lock["features"]:
        raise ValueError("Feature order")
    return lock["directions"]["Tunisia"]


def retrieve(path,digest,n):
    if sha(path)!=digest:
        raise ValueError(path)
    model = XGBRegressor()
    model.load_model(path)
    if model.get_booster().num_boosted_rounds()!=n or model.get_booster().feature_names!=FEATURES:
        raise ValueError("Model mismatch")
    return model


def learners(rec):
    models,ids = {},{}
    for name,info in rec["models"].items():
        path = FILE.parent/"phase09"/info["file"]
        models[name] = retrieve(path,info["sha256"],400)
        ids[name] = sha(path)
    checks = REPORT/"controlled/checksums.json"
    if sha(checks)!="d3ea64e752b90c5aa8119923091529cf23219c50b0cdfd6dc704c93ee1619947":
        raise ValueError("Changed supplementary snapshot")
    hashes = json.loads(checks.read_bytes())
    for name,label in dict(L="12_local",P="12_pretrain",H="12_hybrid",L3="3_local",H3="3_hybrid").items():
        key = f"data/processed/controlled/{label}.ubj"
        models[name] = retrieve(ROOT/key,hashes[key],200)
        ids[name] = hashes[key]
    log = json.loads((REPORT/"comparison/runs.json").read_bytes())
    original = next(r for r in log["runs"] if r["artefact"]=="Tunisia_D.ubj")
    models["F"] = retrieve(FILE.parent/"phase08/Tunisia_D.ubj",original["sha256"],200)
    ids["F"] = original["sha256"]

    # T3 uses two Tunisian pools. Assign mass by training period, never by country.
    dev = load(END)
    kr,q,_ = fold(dev,START,3)
    full,val = split(dev,"Tunisia","D")
    old = full[(full.target_utc-3*H>=FIRST)&(full.target_utc<SHORT)]
    if (len(kr),len(q),len(old))!=(48828,1744,48802) or q.target_utc.max()>=START:
        raise ValueError("Quarter or source window changed")
    pool = pd.concat([q,old]).sort_index()
    mask = pool.target_utc<SHORT
    weights = len(pool)*.5/np.where(mask,len(old),len(q))
    np.testing.assert_allclose([weights.mean(),weights[mask].sum()/len(pool)],[1,.5])
    prior = fit(old,25).get_booster()
    control = fit(pool,175,prior,weights)
    folder = FILE.parent/"phase10"
    folder.mkdir(exist_ok=True)
    path = folder/"T3.ubj"
    if path.exists():
        models["T3"] = retrieve(path,sha(path),200)
        if models["T3"].get_booster().save_raw()!=control.get_booster().save_raw():
            raise ValueError("T3 changed")
    else:
        control.save_model(path)
        models["T3"] = retrieve(path,sha(path),200)
    np.testing.assert_array_equal(models["T3"].predict(val[FEATURES]),control.predict(val[FEATURES]))
    ids["T3"] = sha(path)
    # Check the supplementary models against the saved validation predictions.
    ref = pd.read_csv(REPORT/"controlled/paired.csv",parse_dates=["target_utc"])
    for name,label in dict(L="local",P="pretrain",H="hybrid",L3="local",H3="hybrid",F="seven_year").items():
        refv = ref[ref.months==(3 if name.endswith("3") else 12)].set_index(KEY)
        np.testing.assert_array_equal(models[name].predict(val[FEATURES]),refv.loc[val.set_index(KEY).index,label])
    return models,ids


def targets(site,manifest):
    raw,_ = clean_site(site,manifest)
    idx = pd.date_range(END-3*H,STOP,freq="h",inclusive="left")
    d = raw.loc[idx]
    cols = ["start_utc","ghi_w_m2","midpoint_deg","eligible","quality_flags","reason"]
    stored = pd.read_parquet(TABLE,columns=cols,filters=[("site","=",site),("start_utc",">=",idx[0])])
    pd.testing.assert_frame_equal(stored.reset_index(drop=True),d[cols].reset_index(drop=True),check_exact=True)
    sky = pd.concat([clear_sky(site,idx[idx.year==y]) for y in (2022,2023,2024)])
    g = d.ghi_w_m2
    x = predictors(site,g,sky,d.midpoint_deg)
    b = predict(g,sky)
    use = d.eligible & (idx>=END)
    if not np.array_equal(d.eligible.iloc[3:],(g.notna()&d.midpoint_deg.gt(5)&x.latest.notna()&
                          x.previous.notna()&x.oldest.notna()).iloc[3:]):
        raise ValueError("Eligibility mismatch")
    out = b.loc[use].copy()
    out["observed"] = g[use]
    out["quality_flags"] = d.loc[use,"quality_flags"]
    out["site"] = site
    out["year"] = out.index.year
    local = (out.index+H/2).tz_convert(ZONES[site])
    out["season"] = np.array(["DJF","MAM","JJA","SON"])[local.month%12//3]
    out["prior_dim"] = (~out.fallback)&(out.A0<.5*out.previous_clear)
    return out,x.loc[use,FEATURES]


def main():
    rec = verify()
    models,ids = learners(rec)
    print("Frozen inputs and models verified",flush=True)
    manifest = json.loads(MANIFEST.read_bytes())
    frames = []
    for site in SITES:
        out,x = targets(site,manifest)
        if not np.isfinite(x.values).all():
            raise ValueError("Feature gap")
        for name,model in models.items():
            out[name] = model.predict(x).astype(float)
        if not np.isfinite(out[MODELS+["observed"]].values).all():
            raise ValueError("Missing prediction")
        out["rapid"] = (out.observed-out.A0).abs()>=rec["rapid_change_w_m2"][site]
        out["model_set"] = "TN10"
        frames.append(out.rename_axis("target_utc").reset_index())
    test = pd.concat(frames,ignore_index=True)
    cov = pd.read_csv(REPORT/"coverage.csv")
    cov = cov[cov.site.isin(SITES)&cov.year.isin([2023,2024])]
    if test.duplicated(KEY).any() or test.groupby(["site","year"]).size().to_dict()!=cov.set_index(["site","year"]).eligible.to_dict():
        raise ValueError("Test keys")
    OUT.mkdir(exist_ok=True)
    cov.to_csv(OUT/"coverage.csv",index=False)
    file = OUT/"predictions.csv"
    content = test.to_csv(index=False,lineterminator="\n").encode()
    if file.exists() and file.read_bytes()!=content:
        raise ValueError("Forecasts differ from initial test export")
    file.write_bytes(content)
    ids.update(A0="ordinary persistence",A="smart persistence")
    record = dict(model_set="TN10",models=ids,lock=sha(LOCK),predictions=sha(file),hours=len(test))
    (OUT/"run.json").write_bytes((json.dumps(record,indent=2)+"\n").encode())
    neg = test.set_index(KEY)[MODELS].stack().rename("prediction")
    neg.index.names = [*KEY,"model"]
    neg[neg<0].to_csv(OUT/"negative_predictions.csv")
    print(record["hours"],record["predictions"])


if __name__=="__main__":
    main()
