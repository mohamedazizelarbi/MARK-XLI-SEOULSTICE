"""Paired test analysis for the original and supplementary contrasts."""
import json
import numpy as np
import pandas as pd
from phase10 import OUT, MODELS, SITES, KEY, sha
from phase10_cloud import clouds

PAIRS = ["B-C","D-C","A-C","L-P","F-P","L-H","P-H","F-H","A-H","L3-H3","T3-H3"]
SPRING = ["F-H","L-H","A-H"]


def periods(d):
    yield "all",d
    for y,g in d.groupby("year"):
        yield str(y),g


def groups(d):
    yield "all",d
    yield from d.groupby("season")
    yield "rapid",d[d.rapid]
    yield "other",d[~d.rapid]
    spring = d[d.season=="MAM"]
    yield "prior_dim",spring[spring.prior_dim]
    if "cloud" in d:
        yield "steady_heavy",spring[(spring.cloud>80)&(spring.motion<10)]
        yield "large_change",spring[spring.motion>=30]


def summary(d):
    scores,gains = [],[]
    for period,p in periods(d):
        for group,g in groups(p):
            err = g[MODELS].sub(g.observed,axis=0)
            by_city = pd.concat(dict(mae=err.abs().groupby(g.site).mean(),
                                     rmse=np.sqrt(err.pow(2).groupby(g.site).mean()),
                                     bias=err.groupby(g.site).mean()),axis=1)
            if set(by_city.index)!=set(SITES):
                raise ValueError(f"Empty site in {group}")
            by_city.loc["Tunisia"] = by_city.mean()
            for area in [*SITES,"Tunisia"]:
                r = by_city.loc[area]
                s = g if area=="Tunisia" else g[g.site==area]
                for model in MODELS:
                    scores.append([period,group,area,model,len(s),r.mae[model],r.rmse[model],
                                   r.bias[model],int((s[model]<0).sum())])
                for pair in PAIRS:
                    a,b = pair.split("-")
                    delta = r.mae[a]-r.mae[b]
                    gains.append([period,group,area,pair,len(s),delta,delta*100/r.mae[a]])
    scores = pd.DataFrame(scores,columns="period group area model n mae rmse bias negative".split())
    gains = pd.DataFrame(gains,columns="period group area contrast n gain pct".split())
    scores.to_csv(OUT/"scores.csv",index=False)
    gains.to_csv(OUT/"gains.csv",index=False)
    yearly = scores[(scores.period!="all")&(scores.area=="Tunisia")]
    yearly.groupby(["group","model"])[["mae","rmse","bias"]].mean().to_csv(OUT/"equal_year.csv")
    print(scores.query("period=='all' and group=='all' and area=='Tunisia'").round(4).to_string(index=False))
    return gains


def sampled(d,block,spring):
    rng = np.random.default_rng(42)
    draws = []
    for n in ([92,92] if spring else [731]):
        start = rng.integers(0,n-block+1,size=(2000,(n+block-1)//block))
        draws.append((start[:,:,None]+np.arange(block)).reshape(2000,-1)[:,:n])
    idx = np.concatenate([draws[0],draws[1]+92],axis=1) if spring else draws[0]
    # Day frequencies preserve multiplicity when blocks overlap.
    weights = np.array([np.bincount(row,minlength=idx.shape[1]) for row in idx],dtype=float)
    calendar = pd.date_range("2023-01-01","2024-12-31",tz="UTC")
    if spring:
        calendar = calendar[calendar.month.isin([3,4,5])]
    result = []
    for site in SITES:
        g = d[d.site==site]
        err = g[MODELS].sub(g.observed,axis=0).abs()
        by_day = err.groupby(g.target_utc.dt.normalize())
        counts = by_day.size()
        if not counts.index.equals(calendar):
            raise ValueError("Missing day or calendar misalignment")
        result.append((weights@by_day.sum().values)/(weights@counts.values)[:,None])
    return pd.DataFrame(np.mean(result,axis=0),columns=MODELS)


def intervals(d,gains):
    rows = []
    for group,comparisons in (("all",PAIRS),("MAM",SPRING)):
        g = d if group=="all" else d[d.season==group]
        points = gains[(gains.period=="all")&(gains.area=="Tunisia")&(gains.group==group)].set_index("contrast")
        for block in (7,14):
            draws = sampled(g,block,group=="MAM")
            for pair in comparisons:
                a,b = pair.split("-")
                lo,hi = np.quantile(draws[a]-draws[b],[.025,.975])
                decision = "benefit" if lo>0 else "harm" if hi<0 else "inconclusive"
                rows.append([group,pair,block,points.at[pair,"gain"],points.at[pair,"pct"],lo,hi,decision])
    frame = pd.DataFrame(rows,columns="group contrast days gain pct lower upper judgement".split())
    frame.to_csv(OUT/"intervals.csv",index=False)
    print(frame.round(4).to_string(index=False))


def main():
    path = OUT/"predictions.csv"
    if sha(path)!=json.loads((OUT/"run.json").read_bytes())["predictions"]:
        raise ValueError("Predictions changed")
    d = pd.read_csv(path,parse_dates=["target_utc"])
    if (OUT/"cloud_sources.csv").exists():
        c = clouds()
        c["motion"] = c.groupby("site").cloud.diff().abs()
        d = d.merge(c,on=KEY,how="left",validate="1:1")
        if d[["cloud","motion"]].isna().any().any():
            raise ValueError("Cloud mismatch")
        d.loc[d.season=="MAM",KEY+["cloud","motion","prior_dim"]].to_csv(OUT/"spring_keys.csv",index=False)
    else:
        print("Cloud diagnostic unavailable")
    intervals(d,summary(d))


if __name__=="__main__":
    main()
