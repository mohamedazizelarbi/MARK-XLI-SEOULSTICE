"""Evaluate the frozen settings on previously explored 2022 validation hours."""
import json

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from controlled import FILE, FEATURES, KEY, OUT, PARAMS, REPORT, SITES, START, fold, hashes, load, run, sha
from features import END
from scarcity import REFERENCE, intervals

MODELS = FILE.parent/"controlled"
PAIRS = REPORT/"scarcity/paired.csv"


def read(path):
    return pd.read_csv(path,parse_dates=["target_utc"]).set_index(KEY).sort_index()


def main():
    frozen = OUT/"selection.json"
    lock = json.loads(frozen.read_text())
    if lock["hashes"]!=hashes() or lock["params"]!=PARAMS:
        raise ValueError("Selection inputs changed")
    settings = dict(local=[0,0],transfer=[100,0],**lock["chosen"])
    data = load(END)
    old = read(PAIRS)
    ref = read(REFERENCE)
    ref = ref[ref.index.get_level_values("site").isin(SITES)]
    MODELS.mkdir(exist_ok=True)
    scores,limits,paired = [],[],[]
    for m in (12,1,3,6):
        kr,tn,v = fold(data,START,m)
        prev = old[old.months==m]
        if (len(kr)!=48828 or len(v)!=8128 or not v.index.equals(prev.index)
                or not v.index.equals(ref.index)):
            raise ValueError("Different sample")
        out = v[["label"]].rename(columns={"label":"observed"})
        for frame in (ref,prev):
            np.testing.assert_array_equal(frame.observed,v.label)
        for name,model,pred in run(kr,tn,v,m,settings):
            path = MODELS/f"{m}_{name}.ubj"
            model.save_model(path)
            copy = XGBRegressor()
            copy.load_model(path)
            np.testing.assert_array_equal(copy.predict(v[FEATURES]),pred)
            out[name] = pred
        np.testing.assert_array_equal(out[["local","transfer"]],prev[["local","transfer"]])
        if m==12:
            np.testing.assert_array_equal(out.local,ref.B)
        out["seven_year"] = ref.D
        out["smart"] = ref.A
        paired.append(out.assign(months=m).reset_index())
        errors = out.drop(columns="observed").sub(v.label,axis=0)
        mae = errors.abs().groupby(level=0).mean()
        rmse = np.sqrt(errors.pow(2).groupby(level=0).mean())
        for name in errors:
            score = mae[name].mean()
            scores.append([m,len(tn),name,*mae.loc[list(SITES),name],score,
                           *rmse.loc[list(SITES),name],rmse[name].mean(),
                           mae.transfer.mean()-score,mae.local.mean()-score,int((out[name]<0).sum())])
        for name in lock["chosen"]:
            for baseline in ("transfer","local"):
                ci = intervals(out[["observed"]].assign(local=out[baseline],transfer=out[name]))
                for block,(lo,hi) in ci.items():
                    limits.append([m,name,baseline,block,lo,hi])
    pd.concat(paired).to_csv(OUT/"paired.csv",index=False)
    pd.DataFrame(limits,columns="months model baseline days lower upper".split()).to_csv(
        OUT/"intervals.csv",index=False)
    table = pd.DataFrame(scores,columns=("months local_n model Tunis Tozeur mae Tunis_rmse "
                        "Tozeur_rmse rmse gain_transfer gain_local negatives").split())
    table.to_csv(OUT/"scores.csv",index=False)
    print(table.head(7).to_string(index=False))
    files = [frozen,REFERENCE,PAIRS,OUT/"paired.csv",OUT/"scores.csv",OUT/"intervals.csv",
             *(MODELS/f"{m}_{name}.ubj" for m in (12,1,3,6) for name in settings)]
    (OUT/"checksums.json").write_text(json.dumps(
        {str(f.relative_to(REPORT.parent).as_posix()):sha(f) for f in files},indent=2)+"\n")


if __name__=="__main__":
    main()
