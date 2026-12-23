"""Compare average single-model errors and separately pooled predictions."""
import json
import numpy as np
import pandas as pd
from proportion import OUT,KEY,SITES,RATIOS


def main():
    chosen = json.loads((OUT/"selection.json").read_text())["rule"]
    p = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"]).set_index(KEY)
    truth = p.pop("label")
    dates = p.index.get_level_values(1)
    errors = {}
    summary = []
    for rule in [*map(str,RATIOS),"legacy"]:
        block = p.filter(regex="^"+rule.replace(".","[.]")+"_")
        for mode,b in [("individual",block),("ensemble",block.mean(axis=1).to_frame())]:
            e = b.sub(truth,axis=0)
            col = rule if mode=="individual" else "ensemble_"+rule
            errors[col] = e.abs().mean(axis=1)
            for period,mask in [("both",dates.year>=2023),("2023",dates.year==2023),("2024",dates.year==2024),("spring",dates.month.isin([3,4,5]))]:
                g = e[mask]
                mae = g.abs().groupby(level=0).mean()
                rmse = np.sqrt(g.pow(2).groupby(level=0).mean())
                summary.append([rule,mode,period,len(g),*mae.loc[list(SITES)].mean(axis=1),mae.values.mean(),rmse.values.mean()])
    s = pd.DataFrame(summary,columns="rule mode period hours Tunis Tozeur mae rmse".split())
    s.to_csv(OUT/"summary.csv",index=False)
    print(s[s.rule.isin([chosen,"1","legacy"])].round(5).to_string(index=False))
    err = pd.DataFrame(errors)
    rows = []
    for length in (7,14):
        rng = np.random.default_rng(42)
        starts = rng.integers(0,732-length,(2000,(730+length)//length))
        ids = (starts[:,:,None]+np.arange(length)).reshape(2000,-1)[:,:731]
        w = np.array([np.bincount(row,minlength=731) for row in ids],dtype=float)
        draws = []
        for site in SITES:
            g = err.loc[site]
            days = g.groupby(g.index.normalize())
            assert len(days)==731
            draws.append((w@days.sum().values)/(w@days.size().values)[:,None])
        sample = pd.DataFrame(np.mean(draws,axis=0),columns=err.columns)
        point = err.groupby(level=0).mean().mean()
        for candidate in (chosen,"ensemble_"+chosen):
            for baseline in ("legacy","1","all","0","ensemble_1"):
                if baseline==candidate:
                    continue
                ci = np.quantile(sample[baseline]-sample[candidate],[.025,.975])
                rows.append([length,baseline,candidate,point[baseline]-point[candidate],*ci])
    df = pd.DataFrame(rows,columns="days baseline candidate gain low high".split())
    df.to_csv(OUT/"intervals.csv",index=False)
    print(df.round(5).to_string(index=False))


if __name__=="__main__":
    main()
