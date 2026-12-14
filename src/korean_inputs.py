"""Exploratory Korean observations at issue time. Development years only."""
import numpy as np
import pandas as pd
from xgboost import XGBRegressor
from features import FEATURES, FILE, TABLE, END, H, REPORT, KEY
from train import PARAMS

OUT = REPORT/"korean_inputs"
LAGS = {"recent":1,"clock":8,"recent_week":169,"clock_week":176}
HOME = ["Tunis","Tozeur"]


def main():
    OUT.mkdir(exist_ok=True)
    r = pd.read_parquet(TABLE,columns=["site","start_utc","ghi_w_m2","midpoint_deg"],
                        filters=[("year","<=",2022),("year",">=",2016),("site","in",["Seoul","Daegu"])])
    if r.start_utc.max()>=END or r.duplicated(["site","start_utc"]).any():
        raise ValueError("Korean archive bounds")
    k = r.pivot(index="start_utc",columns="site",values="ghi_w_m2")
    sun = r.pivot(index="start_utc",columns="site",values="midpoint_deg")
    d = pd.read_parquet(FILE,filters=[("target_utc","<",END),("site","in",HOME)])
    if d.target_utc.max()>=END or d.duplicated(KEY).any():
        raise ValueError("Local archive bounds")
    settings = dict(PARAMS,max_depth=5,n_estimators=400)
    pairs = []
    for year in range(2019,2023):
        start = pd.Timestamp(f"{year}-01-01",tz="UTC")
        cutoff = start-pd.DateOffset(years=1)
        t = d.target_utc
        # Keep local lags inside the training year. Korean controls can use earlier history.
        frame = d[(t-3*H>=cutoff)&(t<start+pd.DateOffset(years=1))].copy()
        train = frame.target_utc<start
        out = frame.loc[~train,KEY+["label"]].copy()
        for name,h in dict(local=None,**LAGS).items():
            cols = FEATURES.copy()
            if h:
                keys = frame.target_utc-h*H
                if not ((keys+H)<=frame.target_utc).all():
                    raise ValueError("Future Korean input")
                signal = k.reindex(keys)
                elev = sun.reindex(keys)
                if not np.isfinite(signal).all().all() or not np.isfinite(elev).all().all():
                    raise ValueError("Unmatched Korean inputs")
                frame[["Daegu","Seoul"]] = signal[["Daegu","Seoul"]].values
                cols += ["Daegu","Seoul"]
                out[name+"_day"] = (elev>5).any(axis=1).values[~train.values]
            model = XGBRegressor(**settings).fit(frame.loc[train,cols],frame.loc[train,"label"])
            out[name] = model.predict(frame.loc[~train,cols]).astype(float)
        pairs.append(out)
    p = pd.concat(pairs,ignore_index=True)
    ref = pd.read_csv(REPORT/"freeze/validation.csv",parse_dates=["target_utc"])
    ref = ref[ref.site.isin(HOME)].set_index(KEY).sort_index()
    v = p[p.target_utc.dt.year==2022].set_index(KEY).sort_index()
    pd.testing.assert_index_equal(v.index,ref.index)
    np.testing.assert_array_equal(v[["label","local"]],ref[["observed","B"]])
    models = ["local",*LAGS]
    if len(p)!=32530 or not np.isfinite(p[models]).all().all():
        raise ValueError("Invalid outputs")
    p.to_csv(OUT/"paired.csv.gz",index=False,compression={"method":"gzip","mtime":0})
    records = []
    for year,g in [("all",p),*p.groupby(p.target_utc.dt.year)]:
        for group,part in [("all",g),("recent_daylight",g[g.recent_day]),("clock_daylight",g[g.clock_day])]:
            err = part[models].sub(part.label,axis=0)
            mae = err.abs().groupby(part.site).mean()
            rmse = np.sqrt(err.pow(2).groupby(part.site).mean())
            for model in models:
                records.append([year,group,model,len(part),*mae.loc[HOME,model],mae[model].mean(),
                                rmse[model].mean(),mae.local.mean()-mae[model].mean(),int((part[model]<0).sum())])
    results = pd.DataFrame(records,columns="year group model n Tunis Tozeur mae rmse gain negative".split())
    results.to_csv(OUT/"scores.csv",index=False)
    gains = []
    errors = p[models].sub(p.label,axis=0).abs()
    for length in (7,14):
        rng = np.random.default_rng(42)
        samples = []
        for site in HOME:
            e = errors[p.site==site]
            days = e.groupby(p.loc[e.index,"target_utc"].dt.date)
            counts = days.size().values
            if len(counts)!=1461:
                raise ValueError("Incomplete replay")
            if not samples:
                starts = rng.integers(0,1462-length,(2000,(1460+length)//length))
                ids = (starts[:,:,None]+np.arange(length)).reshape(2000,-1)[:,:1461]
                w = np.array([np.bincount(seq,minlength=1461) for seq in ids],dtype=float)
            samples.append((w@days.sum().values)/(w@counts)[:,None])
        draws = pd.DataFrame(np.mean(samples,axis=0),columns=models)
        for name in ("recent","clock"):
            for baseline in ("local",name+"_week"):
                gains.append([length,baseline,name,*np.quantile(draws[baseline]-draws[name],[.025,.975])])
    pd.DataFrame(gains,columns="days baseline model lower upper".split()).to_csv(OUT/"intervals.csv",index=False)
    print(results[results.group.eq("all")|results.year.eq("all")].round(4).to_string(index=False))


if __name__=="__main__":
    main()
