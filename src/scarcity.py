"""Exploratory transfer experiment. Restrict inputs to the Phase 07 development table."""
import json
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from features import FILE, FEATURES, KEY, START, SHORT, H, REPORT, split
from train import PARAMS, sha
from validation_margins import draw_days

OUT = REPORT/"scarcity"
SITES = ("Tunis","Tozeur")
LENGTHS = (1,3,6,12)
REFERENCE = REPORT/"comparison/validation.csv"


def windows(local,months):
    for offset in range(13-months):
        begin = SHORT+pd.DateOffset(months=offset)
        end = begin+pd.DateOffset(months=months)
        choose = (local.target_utc-3*H>=begin)&(local.target_utc<end)
        yield begin,end,local[choose]


def fit(d,n,source=None,weights=None):
    m = XGBRegressor(**{**PARAMS,"n_estimators":n})
    m.fit(d[FEATURES],d.label,xgb_model=source,sample_weight=weights)
    if m.get_booster().num_boosted_rounds()!=n+(100 if source is not None else 0):
        raise ValueError("Unexpected tree count")
    return m


def forecasts(d,korea,prior,valid):
    pooled = pd.concat([d,korea]).sort_index()
    weights = len(pooled)/2/np.where(pooled.site.isin(SITES),len(d),len(korea))
    out = valid[["observed","A"]].rename(columns={"A":"smart"}).copy()
    for name,model in [("local",fit(d,200)),("local100",fit(d,100)),
                       ("transfer",fit(d,100,source=prior)),("pooled",fit(pooled,200)),
                       ("balanced",fit(pooled,200,weights=weights))]:
        out[name] = model.predict(valid[FEATURES]).astype(float)
    if not np.isfinite(out.values).all():
        raise ValueError("Invalid prediction")
    return out


def intervals(out):
    gain = (out.local-out.observed).abs()-(out.transfer-out.observed).abs()
    results = {}
    for length in (7,14):
        ids = draw_days(length)
        samples = []
        for site in SITES:
            v = gain.loc[site]
            stats = v.groupby(v.index.day_of_year).agg(["sum","size"])
            if len(stats)!=365:
                raise ValueError("Incomplete daily coverage")
            samples.append(stats["sum"].to_numpy()[ids].sum(axis=1) /
                           stats["size"].to_numpy()[ids].sum(axis=1))
        results[length] = np.quantile(np.mean(samples,axis=0),[.025,.975])
    return results


def main():
    OUT.mkdir(exist_ok=True)
    data = pd.read_parquet(FILE)
    local,val = split(data,"Tunisia","B")
    full,_ = split(data,"Tunisia","C")
    korea = full[~full.site.isin(SITES)]
    if len(korea)!=48828 or korea.target_utc.max()>=SHORT:
        raise ValueError("Unexpected overseas history")
    val = val.set_index(KEY).sort_index()
    ref = pd.read_csv(REFERENCE,parse_dates=["target_utc"]).set_index(KEY).sort_index()
    ref = ref[ref.index.get_level_values("site").isin(SITES)]
    if not ref.index.equals(val.index) or len(val)!=8128:
        raise ValueError("Validation keys differ")
    np.testing.assert_array_equal(ref.observed,val.label)
    val = val.join(ref[["observed","A"]])
    prior = fit(korea,100).get_booster()
    original = prior.save_raw()
    records,paired,ci = [],[],[]
    for months in LENGTHS:
        for begin,end,d in windows(local,months):
            out = forecasts(d,korea,prior,val)
            if prior.save_raw()!=original:
                raise ValueError("Source model mutated")
            if months==12:
                np.testing.assert_allclose(out[["local","pooled"]],ref[["B","C"]],rtol=0,atol=1e-9)
            err = out.drop(columns="observed").sub(out.observed,axis=0)
            mae = err.abs().groupby(level=0).mean()
            rmse = np.sqrt(err.pow(2).groupby(level=0).mean())
            for model in err.columns:
                score = mae[model].mean()
                gain = mae.local.mean()-score
                records.append([months,begin.date(),end.date(),end==START,len(d),model,
                                mae.at["Tunis",model],mae.at["Tozeur",model],score,rmse[model].mean(),
                                gain,100*gain/mae.local.mean(),int((out[model]<0).sum())])
            if end==START:
                paired.append(out.assign(months=months).reset_index())
                for length,(lo,hi) in intervals(out).items():
                    ci.append([months,length,lo,hi])
        print("Completed months",months,flush=True)
    scores = pd.DataFrame(records,columns="months start end_exclusive final_window local_n model Tunis Tozeur mae rmse gain pct negatives".split())
    scores.to_csv(OUT/"windows.csv",index=False)
    pd.concat(paired).to_csv(OUT/"paired.csv",index=False)
    limits=pd.DataFrame(ci,columns=["months","block_days","lower","upper"])
    limits.to_csv(OUT/"intervals.csv",index=False)
    log=dict(settings=PARAMS,source_rows=len(korea),validation_rows=len(val),features=FEATURES,
             hashes={p.name:sha(p) for p in (FILE,REFERENCE,OUT/"design.md",OUT.parent.parent/"src/scarcity.py")})
    (OUT/"run.json").write_text(json.dumps(log,indent=2)+"\n",encoding="utf8")
    print(scores[scores.final_window].drop(columns=["start","end_exclusive","final_window"]).round(3).to_string(index=False))
    print(limits.round(3).to_string(index=False))
    print(scores[scores.model=="transfer"].groupby("months").gain.agg(["min","mean","max",lambda x:(x>0).sum()]))


if __name__=="__main__":
    main()
