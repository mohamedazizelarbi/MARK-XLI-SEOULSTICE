import sys
import json
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"src"))
from clean import TABLE, REPORT, RAW, GHI, history_valid, H


@pytest.fixture(scope="module")
def data():
    return pd.read_parquet(TABLE)


def test_all_values_and_clocks(data):
    assert len(data)==350688 and not data.duplicated(["site","start_utc"]).any()
    assert (data.end_utc-data.start_utc==H).all()
    assert (pd.to_datetime(data.local_start,utc=True)==data.start_utc).all()
    assert (data.start_utc.dt.strftime("%Y%m%d%H")==data.source_key).all()
    for (site,y),group in data.groupby(["site","year"]):
        raw=json.loads((RAW/site/f"{y}.json").read_bytes())["properties"]["parameter"][GHI]
        assert dict(zip(group.source_key,group.raw_wh_m2))==raw
        assert group.ghi_w_m2.equals(group.raw_wh_m2)


def test_history(data):
    for _,d in data.groupby("site"):
        assert d.start_utc.diff().dropna().eq(H).all()
        assert d.history_ok.tolist()==[False]*3+[True]*(len(d)-3)
        assert (d.eligible==(d.history_ok & (d.midpoint_deg>5))).all()
        assert (d.short_eligible==(d.eligible & (d.year==2021) &
                (d.start_utc>=pd.Timestamp("2021-01-01 03:00Z")))).all()


def test_gap():
    d=pd.Series(range(8),index=pd.date_range("2015-01-01",periods=8,freq="h"))
    with pytest.raises(ValueError):
        history_valid(d.drop(d.index[3]))
    d.iloc[3]=float("nan")
    assert history_valid(d).tolist()==[False,False,False,True,False,False,False,True]


def test_reports(data):
    c=pd.read_csv(REPORT/"coverage.csv")
    assert len(c)==40 and (c.expected==c.excluded+c.eligible).all()
    assert c.eligible.tolist()==data.groupby(["site","year"],sort=False).eligible.sum().tolist()
    for name,mask in [("suspicious",data.quality_flags.ne("")),
                      ("exclusions",~data.eligible | data.short_boundary)]:
        log=pd.read_csv(REPORT/f"{name}.csv",dtype={"source_key":str})
        assert list(zip(log.site,log.source_key))==list(zip(data.site[mask],data.source_key[mask]))
    assert (log.scope.eq("B_and_local_C_only")).sum()==6
    assert log.reason.notna().all()
    assert c.flagged.sum()==17
