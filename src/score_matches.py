import numpy as np
import pandas as pd
from match_hours import OUT, NAMES, RAND, SITES


def main():
    d = pd.read_csv(OUT/"paired.csv.gz",parse_dates=["target_utc"])
    err = d[NAMES].sub(d.label,axis=0)
    year = d.target_utc.dt.year
    spring = d.target_utc.dt.month.isin([3,4,5])
    rows = []
    for name,mask in [("2019-22",year<=2022),("2023-24",year>=2023),*((str(y),year==y) for y in range(2019,2025))]:
        for period,use in [("annual",mask),("spring",mask&spring)]:
            g = err[use]
            mae = g.abs().groupby(d.site).mean()
            rmse = np.sqrt(g.pow(2).groupby(d.site).mean()).mean()
            for model in NAMES+["random_mean"]:
                cols = RAND if model=="random_mean" else [model]
                scores = mae[cols].mean(axis=1)
                rows.append([name,period,model,len(g),*scores.loc[list(SITES)],scores.mean(),rmse[cols].mean(),
                             scores.mean()-mae.matched.mean(),(d.loc[use,cols]<0).sum().mean()])
    result = pd.DataFrame(rows,columns="period season model hours Tunis Tozeur mae rmse gain_matched negatives".split())
    result.to_csv(OUT/"scores.csv",index=False)
    print(result[~result.model.isin(RAND)&result.period.str.contains("-")].round(4).to_string(index=False))
    intervals = []
    for block in [7,14]:
        rng = np.random.default_rng(42)
        starts = rng.integers(0,732-block,(2000,(730+block)//block))
        idx = (starts[:,:,None]+np.arange(block)).reshape(2000,-1)[:,:731]
        samples = []
        for site in SITES:
            g = err[(year>=2023)&(d.site==site)].abs()
            gain = g[["local","pooled"]].assign(random_mean=g[RAND].mean(axis=1)).sub(g.matched,axis=0)
            gain["pooled_minus_random_mean"] = g.pooled-g[RAND].mean(axis=1)
            grouped = gain.groupby(d.target_utc.dt.date)
            assert len(grouped)==731
            samples.append(grouped.sum().values[idx].sum(1)/grouped.size().values[idx].sum(1)[:,None])
        for col,limits in zip(gain.columns,np.quantile(np.mean(samples,axis=0),[.025,.975],axis=0).T):
            intervals.append([block,col,*limits])
    frame = pd.DataFrame(intervals,columns=["block","reference","low","high"])
    frame.to_csv(OUT/"intervals.csv",index=False)
    print(frame)


if __name__=="__main__":
    main()
