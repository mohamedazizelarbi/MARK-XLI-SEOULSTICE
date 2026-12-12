"""Supplementary POWER cloud amounts for visual checks only. Never a predictor."""
import argparse
import csv
import hashlib
import json
from datetime import date, timedelta
from time import sleep
from urllib.request import urlopen

from collect import ROOT, RAW, SITES, GHI, save, unique

EXAMPLES = ROOT/"reports/exploration/examples.csv"
CACHE = ROOT/"data/recheck/cloud"
OUT = ROOT/"reports/baselines"


def collect(fetch):
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    with EXAMPLES.open() as f:
        examples = list(csv.DictReader(f))
    for example in examples:
        site = example["site"]
        lat, lon = SITES[site]
        day = date.fromisoformat(example["date"])
        start = day - timedelta(days=1)
        if not 2015 <= start.year <= day.year <= 2021:
            raise ValueError("Only training examples permitted")
        url = ("https://power.larc.nasa.gov/api/temporal/hourly/point?"
               f"parameters=CLOUD_AMT,{GHI}&community=RE&longitude={lon:.4f}&latitude={lat:.4f}"
               f"&start={start:%Y%m%d}&end={day:%Y%m%d}&format=JSON&time-standard=UTC")
        path = CACHE/f"{site}-{day}.json"
        download = fetch and not path.exists()
        if download:
            sleep(1)
            with urlopen(url,timeout=90) as r:
                raw = r.read()
                stamp = r.headers["Date"]
        else:
            raw = path.read_bytes()
            stamp = path.with_suffix(".date").read_text()
        obj = json.loads(raw,object_pairs_hook=unique)
        h = obj["header"]
        x,y,_ = obj["geometry"]["coordinates"]
        data = obj["properties"]["parameter"]
        keys = {f"{d:%Y%m%d}{i:02}" for d in (start,day) for i in range(24)}
        if (h["time_standard"]!="UTC" or obj["messages"] or abs(x-lon)>.00101 or abs(y-lat)>.00101
                or obj["parameters"]["CLOUD_AMT"]["units"]!="%" or obj["parameters"][GHI]["units"]!="Wh/m^2"
                or set(data[GHI])!=keys or set(data["CLOUD_AMT"])!=keys
                or any(not 0<=v<=100 for v in data["CLOUD_AMT"].values())):
            raise ValueError(f"Check cloud retrieval {path.name}")
        for year in {start.year,day.year}:
            original = json.loads((RAW/site/f"{year}.json").read_bytes())["properties"]["parameter"][GHI]
            if any(v!=original[k] for k,v in data[GHI].items() if k.startswith(str(year))):
                raise ValueError("POWER GHI revision")
        if download:
            save(path.with_suffix(".date"),stamp.encode())
            save(path,raw)
        rows.append([site,day,stamp,h["api"]["version"],"+".join(h["sources"]),
                     len(keys),hashlib.sha256(raw).hexdigest(),url])
        print(site,day,len(keys),flush=True)
    with (OUT/"cloud_sources.csv").open("w",newline="") as f:
        w = csv.writer(f)
        w.writerow("site local_day server_date api sources matched_ghi sha256 url".split())
        w.writerows(rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    collect(parser.parse_args().fetch)
