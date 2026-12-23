"""Frozen reverse study. No fitting or parameter updates."""
import json
import numpy as np
import pandas as pd
from phase10 import LOCK, FILE, REPORT, MANIFEST, FEATURES, KEY, sha, targets, retrieve, verify

OUT = REPORT/"phase11"
SITES = ("Seoul","Daegu")
MODELS = ["A0","A","B","C","D"]
PAIRS = ["B-C","D-C","A-C"]

def periods(d):
    yield "all",d
    for y,g in d.groupby("year"):
        yield str(y),g


def groups(d):
    yield "all",d
    yield from d.groupby("season")
    yield "rapid",d[d.rapid]
    yield "other",d[~d.rapid]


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
            by_city.loc["South Korea"] = by_city.mean()
            for area in [*SITES,"South Korea"]:
                r = by_city.loc[area]
                s = g if area=="South Korea" else g[g.site==area]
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
    yearly = scores[(scores.period!="all")&(scores.area=="South Korea")]
    yearly.groupby(["group","model"])[["mae","rmse","bias"]].mean().to_csv(OUT/"equal_year.csv")
    print(scores.query("period=='all' and group=='all' and area=='South Korea'").round(4).to_string(index=False))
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
    for group,comparisons in [("all",PAIRS)]:
        g = d if group=="all" else d[d.season==group]
        points = gains[(gains.period=="all")&(gains.area=="South Korea")&(gains.group==group)].set_index("contrast")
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
    verify()
    rec = json.loads(LOCK.read_bytes())["directions"]["South Korea"]
    models = {r:retrieve(FILE.parent/"phase09"/v["file"],v["sha256"],400)
              for r,v in rec["models"].items()}
    print("Lock and saved Korean models verified",flush=True)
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
        out["model_set"] = "KR11"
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
    negatives = test.set_index(KEY)[MODELS].stack().rename("prediction")
    negatives.index.names = [*KEY,"model"]
    negatives[negatives<0].to_csv(OUT/"negative_predictions.csv")

    (OUT/"run.json").write_text(json.dumps(dict(model_set="KR11",lock=sha(LOCK),record=rec,
        predictions=sha(file),hours=len(test)),indent=2))
    intervals(test,summary(test))


if __name__=="__main__":
    main()
