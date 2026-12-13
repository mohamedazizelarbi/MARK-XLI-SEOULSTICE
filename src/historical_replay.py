"""Exploratory historical replay. Run from the project root. No reserved years."""
from pathlib import Path
import pandas as pd,numpy as np
from scarcity import fit,FEATURES,FILE,H,SITES,KEY
data=pd.read_parquet(FILE)
assert data.target_utc.max()<pd.Timestamp('2023-01-01',tz='UTC')
u=data.target_utc
home=data.site.isin(SITES)
records=[]
for year in [2019,2020,2021,2022]:
    stamp=lambda y:pd.Timestamp(f"{y}-01-01",tz="UTC")
    val=data[home&(u>=stamp(year))&(u<stamp(year+1))]
    hist=(u-3*H>=stamp(year-4))&(u<stamp(year-1))
    kr=data[hist&~home]
    tn=data[hist&home]
    prior=fit(kr,100).get_booster()
    for months in [1,3,6,12]:
        start=stamp(year)-pd.DateOffset(months=months)
        local=data[home&(u-3*H>=start)&(u<stamp(year))]
        assert max(local.target_utc.max(),kr.target_utc.max(),tn.target_utc.max())<val.target_utc.min()
        row=[year,months,len(local),len(kr),len(tn),len(val)]
        for frame,rounds,init in [(local,200,None),(pd.concat([local,kr]).sort_index(),200,None),(local,100,prior),(pd.concat([local,tn]).sort_index(),200,None)]:
            p=fit(frame,rounds,init).predict(val[FEATURES]).astype(float)
            assert np.isfinite(p).all()
            err=(val.label-p).abs()
            row.append(err.groupby(val.site).mean().mean())
        records.append(row)
d=pd.DataFrame(records,columns='year months n k t valid local pooled transfer oldlocal'.split())
print(d.round(3).to_string(index=False))
for c in ['pooled','transfer','oldlocal']:
    d['win_'+c]=d[c]<d.local
print(d.groupby('months').mean().round(3).to_string())
out=Path(__file__).resolve().parents[1]/"reports/scarcity"
out.mkdir(parents=True,exist_ok=True)
d.to_csv(out/"historical_replay.csv",index=False)
