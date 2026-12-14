"""Supplementary POWER diagnostics only, 2023-24. No predictor use."""
import argparse
import hashlib
import json
from time import sleep
from urllib.request import urlopen

import pandas as pd
from collect import ROOT, RAW, SITES, GHI, save, unique

OUT = ROOT/"reports/phase10"
CACHE = ROOT/"data/recheck/seasonal_cloud"


def clouds(fetch=False):
    if hashlib.sha256((OUT/"predictions.csv").read_bytes()).hexdigest()!=json.loads((OUT/"run.json").read_bytes())["predictions"]:
        raise ValueError("Forecast export mismatch")
    frames,records = [],[]
    CACHE.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    for site in ("Tunis","Tozeur"):
        lat,lon = SITES[site]
        for y in range(2023,2025):
            url = ("https://power.larc.nasa.gov/api/temporal/hourly/point?"
                   f"parameters=CLOUD_AMT,{GHI}&community=RE&longitude={lon:.4f}&latitude={lat:.4f}"
                   f"&start={y}0101&end={y}1231&format=JSON&time-standard=UTC")
            path = CACHE/f"{site}-{y}.json"
            new = fetch and not path.exists()
            if new:
                sleep(1)
                with urlopen(url,timeout=60) as r:
                    raw = r.read()
                    stamp = r.headers["Date"]
            else:
                raw = path.read_bytes()
                stamp = path.with_suffix(".date").read_text()
            obj = json.loads(raw,object_pairs_hook=unique)
            h = obj["header"]
            x,z,_ = obj["geometry"]["coordinates"]
            data = obj["properties"]["parameter"]
            idx = pd.date_range(f"{y}-01-01",f"{y+1}-01-01",tz="UTC",freq="h",inclusive="left")
            keys = idx.strftime("%Y%m%d%H")
            original = json.loads((RAW/site/f"{y}.json").read_bytes())["properties"]["parameter"][GHI]
            if (h["time_standard"]!="UTC" or obj["messages"] or abs(x-lon)>.00101 or abs(z-lat)>.00101
                    or obj["parameters"]["CLOUD_AMT"]["units"]!="%" or obj["parameters"][GHI]["units"]!="Wh/m^2"
                    or set(data[GHI])!=set(keys) or data[GHI]!=original
                    or set(data["CLOUD_AMT"])!=set(keys)
                    or any(not 0<=v<=100 for v in data["CLOUD_AMT"].values())):
                raise ValueError(f"Cloud metadata, range, coverage or GHI mismatch {site} {y}")
            if new:
                save(path.with_suffix(".date"),stamp.encode())
                save(path,raw)
            records.append([site,y,len(idx),stamp,hashlib.sha256(raw).hexdigest(),url])
            c = pd.Series(data["CLOUD_AMT"]).loc[keys].to_numpy()
            frames.append(pd.DataFrame(dict(target_utc=idx,site=site,cloud=c)))
            print(site,y,len(idx),flush=True)
    pd.DataFrame(records,columns="site year hours server_date sha256 url".split()).to_csv(
        OUT/"cloud_sources.csv",index=False)
    return pd.concat(frames,ignore_index=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    clouds(parser.parse_args().fetch)
