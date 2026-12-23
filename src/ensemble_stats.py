"""Phase 10 metric conventions for the exploratory ensembles."""
import pandas as pd
import numpy as np
from ensembles import ARMS, OUT, SITES, KEY

def main():
    p = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"]).set_index(KEY)
    models = [*ARMS,"record","full_local"]
    e = p[models].sub(p.label,axis=0)
    time = p.index.get_level_values(1)
    season = np.array(["winter","spring","summer","autumn"])[time.month%12//3]
    rows = []
    for group,mask in [("both",time.year>=2023),("2023",time.year==2023),("2024",time.year==2024),
                       *((s,season==s) for s in np.unique(season))]:
        g = e[mask]
        mae = g.abs().groupby(level=0).mean()
        rmse = np.sqrt(g.pow(2).groupby(level=0).mean())
        for m in models:
            rows.append([group,m,len(g),*mae.loc[list(SITES),m],mae[m].mean(),*rmse.loc[list(SITES),m],
                         rmse[m].mean(),int((p.loc[mask,m]<0).sum())])
    scores = pd.DataFrame(rows,columns="period model n Tunis Tozeur mae Tunis_rmse Tozeur_rmse rmse negatives".split())
    scores.to_csv(OUT/"scores.csv",index=False)
    print(scores.pivot(index="period",columns="model",values="mae").round(5))
    results = []
    point = e.abs().groupby(level=0).mean().mean()
    for b in (7,14):
        starts = np.random.default_rng(42).integers(0,732-b,(2000,(730+b)//b))
        ids = (starts[:,:,None]+np.arange(b)).reshape(2000,-1)[:,:731]
        w = np.array([np.bincount(x,minlength=731) for x in ids],float)
        sample = []
        for site in SITES:
            g = e.loc[site].abs()
            days = g.groupby(g.index.normalize())
            assert len(days)==731
            sample.append((w@days.sum().values)/(w@days.size().values)[:,None])
        draw = pd.DataFrame(np.mean(sample,axis=0),columns=models)
        for a,c in [("one","mixed"),("seven","mixed"),("one","seven"),
                    *(("record",m) for m in ARMS),*(("full_local",m) for m in ARMS)]:
            limits = np.quantile(draw[a]-draw[c],[.025,.975])
            results.append([a,c,b,point[a]-point[c],*limits])
    intervals = pd.DataFrame(results,columns="baseline candidate days gain lower upper".split())
    intervals.to_csv(OUT/"intervals.csv",index=False)
    print(intervals.round(5).to_string(index=False))

if __name__=="__main__":
    main()
