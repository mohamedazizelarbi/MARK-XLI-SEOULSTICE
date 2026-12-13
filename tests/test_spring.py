"""Check spring diagnostics directly against archived hours and forecasts."""
from pathlib import Path
import json
import hashlib
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"reports/spring"


def test_spring_contributions():
    base = pd.read_csv(OUT.parent/"seasonal_transfer/all.csv").set_index("season")
    for col in ["motion","prior","sun","cover","hour","direction","cover_motion","bins"]:
        groups = pd.read_csv(OUT/f"{col}.csv").groupby("season")
        np.testing.assert_allclose(groups.share.sum(),1)
        np.testing.assert_allclose(groups.contribution.sum().sort_index(),(base.full-base.hybrid).sort_index())
        assert groups.hours.sum().sum()==48784
    assert pd.read_csv(OUT/"mix.csv").hours_other.min()>0


def test_stable_cloud_replay():
    pairs = pd.read_csv(OUT.parent/"seasonal_transfer/paired.csv.gz",parse_dates=["target_utc"])
    meta = pd.read_csv(OUT/"cloud_sources.csv")
    assert len(meta)==12 and meta.hours.sum()==105168
    records = []
    for r in meta.itertuples():
        raw = (ROOT/f"data/recheck/seasonal_cloud/{r.site}-{r.year}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r.sha256
        cloud = json.loads(raw)["properties"]["parameter"]["CLOUD_AMT"]
        g = pairs[(pairs.site==r.site)&(pairs.year==r.year)&(pairs.season=="Spring")]
        cur = g.target_utc.dt.strftime("%Y%m%d%H").map(cloud)
        prev = (g.target_utc-pd.Timedelta(hours=1)).dt.strftime("%Y%m%d%H").map(cloud)
        assert cur.between(0,100).all() and prev.between(0,100).all()
        mask = (cur>80)&((cur-prev).abs()<10)
        gain = (g.full-g.observed).abs()-(g.hybrid-g.observed).abs()
        records.append([r.year,r.site,mask.sum(),gain[mask].sum()/len(g)])
    df = pd.DataFrame(records,columns=["year","site","hours","contribution"])
    assert df.hours.sum()==2745
    assert df.contribution.mean().round(3)==.706
    print(df.groupby("year").contribution.mean())
