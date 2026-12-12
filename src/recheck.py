"""Compare flagged days against separate GHI-only POWER responses."""
import sys
import json
import hashlib
from urllib.request import urlopen
import pandas as pd
from collect import GHI, RAW, ROOT, url_for, unique, save, write_csv, now

folder = ROOT/"data/recheck"
folder.mkdir(exist_ok=True)
rows = [["site","utc_day","flagged","hours_compared","different","url","sha256","server_date"]]
d = pd.read_csv(ROOT/"reports/suspicious.csv",dtype={"source_key":str})
for (site,day),group in d.groupby(["site",d.source_key.str[:8]]):
    if int(day[:4]) > 2021:
        raise ValueError("Only training flags allowed")
    year = day[:4]
    url = url_for(site,year).replace(",TOA_SW_DWN,SZA","").replace(year+"0101",day).replace(year+"1231",day)
    path = folder/f"{site}-{day}.json"
    if not path.exists() and "--fetch" in sys.argv:
        with urlopen(url,timeout=60) as r:
            raw = r.read()
            stamp = r.headers.get("Date") or now()
        save(path.with_suffix(".date"),stamp.encode())
        save(path,raw)
    raw = path.read_bytes()
    obj = json.loads(raw,object_pairs_hook=unique)
    series = obj["properties"]["parameter"][GHI]
    source = json.loads((RAW/site/f"{year}.json").read_bytes())["properties"]["parameter"][GHI]
    if (set(series)!={day+f"{h:02}" for h in range(24)} or obj["header"]["time_standard"]!="UTC"
            or obj["parameters"][GHI]["units"]!="Wh/m^2" or obj["messages"]):
        raise ValueError(day)
    diff = sum(v!=source[k] for k,v in series.items())
    rows.append([site,day,len(group),len(series),diff,url,hashlib.sha256(raw).hexdigest(),
                 path.with_suffix(".date").read_text()])
    print(site,day,len(group),diff)
write_csv("rechecks.csv",rows)
if any(r[4] for r in rows[1:]):
    raise ValueError("Investigate POWER revision")
