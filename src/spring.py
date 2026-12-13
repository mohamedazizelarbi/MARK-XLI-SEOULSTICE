"""Retrospective diagnosis of saved predictions only."""
import numpy as np
import pandas as pd
from spring_cloud import OUT, clouds
from features import FILE, END, KEY, clear_sky, H

METRICS = ["observed","cloud","movement","ramp","smart","full","hybrid","local","gain","shift","bias_full","bias_hybrid"]


def inputs():
    c = clouds()
    c["delta"] = c.groupby("site").cloud.diff()
    c["sky"] = np.nan
    for (_,year),g in c.groupby(["site",c.target_utc.dt.year]):
        c.loc[g.index,"sky"] = clear_sky(g.site.iloc[0],pd.DatetimeIndex(g.target_utc)).values
    f = pd.read_parquet(FILE,filters=[("target_utc","<",END)])
    p = pd.read_csv(OUT.parent/"seasonal_transfer/paired.csv.gz",parse_dates=["target_utc"])
    d = p.merge(c,on=KEY,validate="1:1").merge(f,on=KEY,validate="1:1")
    if len(d)!=48784 or d.target_utc.max()>=END or d.isna().any().any():
        raise ValueError("Incomplete overlap")
    np.testing.assert_array_equal(d.observed,d.label)
    d["smart"] = np.where(d.low_sun==1,d.latest,d.sky*d.fraction)
    d["movement"] = d.delta.abs()
    d["ramp"] = (d.observed-d.latest).abs()
    d["shift"] = d.hybrid-d.full
    for name in ("hybrid","full","local","smart"):
        d["bias_"+name] = d[name]-d.observed
        d[name] = d["bias_"+name].abs()
    d["gain"] = d.full-d.hybrid
    d["weight"] = 1/(12*d.groupby(["year","season","site"]).gain.transform("size"))
    d["cover"] = np.select([d.cloud<20,d.cloud<=80],["low","mid"],"high")
    d["motion"] = np.select([d.movement<10,d.movement<30],["small","medium"],"large")
    d["direction"] = np.select([d.delta<=-10,d.delta>=10],["clearing","increasing"],"stable")
    d["sun"] = np.select([d.elevation<20,d.elevation<45],["low","mid"],"high")
    d["prior"] = np.select([d.low_sun==1,d.fraction<.5,d.fraction<.85],["weak","dim","mixed"],"bright")
    d["hour"] = (d.target_utc+H/2).dt.tz_convert("Africa/Tunis").dt.hour
    return d


def describe(d,cols):
    rows = []
    for key,g in d.groupby(["season",*cols]):
        w = g.weight
        rows.append([*key,len(g),w.sum(),w@g.gain,*np.average(g[METRICS],axis=0,weights=w)])
    return pd.DataFrame(rows,columns=["season",*cols,"hours","share","contribution",*METRICS])


def bootstrap(d):
    rows = []
    for block in (7,14):
        rng = np.random.default_rng(42)
        samples = []
        for y,g in d.groupby("year"):
            idx = (rng.integers(0,93-block,(2000,(91+block)//block))[:,:,None]
                   +np.arange(block)).reshape(2000,-1)[:,:92]
            for site,h in g.groupby("site"):
                daily = h.groupby(h.target_utc.dt.date)
                counts = daily.size().values
                if len(counts)!=92:
                    raise ValueError("Missing spring day")
                sums = daily[["full","local","smart","hybrid"]].sum().values
                samples.append(sums[idx].sum(axis=1)/counts[idx].sum(axis=1)[:,None])
        means = np.mean(samples,axis=0)
        for i,name in enumerate(["full","local","smart"]):
            rows.append([block,name,*np.quantile(means[:,i]-means[:,3],[.025,.975])])
    pd.DataFrame(rows,columns=["days","baseline","lo","hi"]).to_csv(OUT/"intervals.csv",index=False)


def main():
    d = inputs()
    for col in ("cover","motion","sun","direction","prior","hour","site","year"):
        describe(d,[col]).to_csv(OUT/f"{col}.csv",index=False)
    for col in ("cover","motion","prior"):
        describe(d,["year",col]).to_csv(OUT/f"annual_{col}.csv",index=False)
    describe(d,["cover","motion"]).to_csv(OUT/"cover_motion.csv",index=False)
    seasons = describe(d,[])
    seasons.to_csv(OUT/"seasons.csv",index=False)
    print(seasons.round(3).to_string(index=False))
    dims = ["cover","motion","sun"]
    bins = describe(d,dims)
    bins.to_csv(OUT/"bins.csv",index=False)
    spring = bins[bins.season=="Spring"].set_index(dims)
    other = bins[bins.season!="Spring"].groupby(dims)[["hours","share","contribution"]].sum()
    other["other_gain"] = other.contribution/other.share
    mix = spring.join(other[["hours","other_gain"]].rename(columns={"hours":"hours_other"}))
    mix["expected"] = mix.share*mix.other_gain
    mix.to_csv(OUT/"mix.csv")
    print("supported share, expected gain",mix.loc[mix.other_gain.notna(),"share"].sum(),mix.expected.sum())
    bootstrap(d[d.season=="Spring"])


if __name__=="__main__":
    main()
