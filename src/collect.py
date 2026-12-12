"""Serial NASA POWER archive collector. Offline verification unless --fetch is set."""
import argparse
import calendar
import csv
import hashlib
import json
import math
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
REPORT = ROOT / "reports/archive"
MANIFEST = REPORT / "manifest.json"
SITES = {"Tunis": (36.8065, 10.1815), "Tozeur": (33.9197, 8.1335),
         "Seoul": (37.5665, 126.9780), "Daegu": (35.8714, 128.6014)}
GHI = "ALLSKY_SFC_SW_DWN"
UNITS = {GHI:"Wh/m^2", "TOA_SW_DWN":"Wh/m^2", "SZA":"Degrees"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def unique(pairs):
    result = dict(pairs)
    if len(pairs) != len(result):
        raise ValueError("duplicate JSON key")
    return result


def url_for(site, year):
    lat, lon = SITES[site]
    return ("https://power.larc.nasa.gov/api/temporal/hourly/point?"
            f"parameters={','.join(UNITS)}&community=RE&longitude={lon:.4f}&latitude={lat:.4f}"
            f"&start={year}0101&end={year}1231&format=JSON&time-standard=UTC")


def check(raw, site, year):
    obj = json.loads(raw, object_pairs_hook=unique)
    header = obj["header"]
    lon, lat, *_ = obj["geometry"]["coordinates"]
    if (header["time_standard"] != "UTC" or header["fill_value"] != -999
            or header["start"] != f"{year}0101" or header["end"] != f"{year}1231"
            or abs(lat-SITES[site][0]) > .00101 or abs(lon-SITES[site][1]) > .00101
            or not header["sources"]):
        raise ValueError(f"metadata mismatch {header} {lon} {lat}")
    n = (365 + calendar.isleap(year))*24
    keys = {(datetime(year,1,1)+timedelta(hours=i)).strftime("%Y%m%d%H") for i in range(n)}
    data = obj["properties"]["parameter"]
    issues = []
    counts = {}
    for field, unit in UNITS.items():
        values = data[field]
        if obj["parameters"][field]["units"] != unit or set(values)-keys or not values:
            raise ValueError(f"unexpected units, empty or off-calendar data for {field}")
        for k in sorted(keys):
            v = values.get(k)
            reason = None
            if k not in values:
                reason = "absent"
            elif v is None:
                reason = "null"
            elif v == header["fill_value"]:
                reason = "fill"
            elif type(v) not in (int, float) or not math.isfinite(v) or v < 0 or (field=="SZA" and v>180):
                reason = "invalid"
            if reason:
                issues.append((site, year, k, field, reason))
        counts[field] = dict(present=len(values), valid=n-sum(i[3]==field for i in issues))
    details = dict(expected=n, counts=counts, header=header, geometry=obj["geometry"],
                   messages=obj.get("messages", []), units=UNITS, sha256=hashlib.sha256(raw).hexdigest())
    return details, issues


def save(path, content):
    temp = path.with_suffix(path.suffix+".part")
    temp.write_bytes(content)
    temp.replace(path)


def write_csv(name, rows):
    with (REPORT/name).open("w", newline="", encoding="utf8") as f:
        csv.writer(f).writerows(rows)


def run(fetch):
    REPORT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    issues, summary = [], [["site","year","expected","present","valid","missing_or_invalid"]]
    failed = 0
    for site in SITES:
        for year in range(2015,2025):
            key = f"{site}/{year}"
            url = url_for(site, year)
            path = RAW/site/f"{year}.json"
            previous = manifest.get(key, {})
            try:
                if path.exists():
                    raw = path.read_bytes()
                    if previous.get("url") != url or hashlib.sha256(raw).hexdigest() != previous.get("sha256"):
                        raise ValueError("untracked or changed cache, review before replacement")
                    details, gaps = check(raw, site, year)
                    if any(previous.get(k) != v for k,v in details.items()):
                        raise ValueError("manifest mismatch")
                    action = "verified cache"
                else:
                    if not fetch:
                        raise FileNotFoundError(path)
                    for attempt in range(5):
                        time.sleep(1)
                        try:
                            with urlopen(url, timeout=90) as response:
                                raw = response.read()
                                date = response.headers.get("Date")
                            retrieved = now()
                            details, gaps = check(raw, site, year)
                            break
                        except Exception as e:
                            with (REPORT/"errors.jsonl").open("a") as log:
                                log.write(json.dumps(dict(utc=now(), key=key, attempt=attempt+1,
                                                          error=str(e)))+"\n")
                            if attempt == 4 or (isinstance(e, HTTPError) and e.code not in (408,429,500,502,503,504)):
                                raise
                            delay = int(e.headers.get("Retry-After","0")) if isinstance(e,HTTPError) and e.headers.get("Retry-After","").isdigit() else 0
                            time.sleep(max(delay, 2**(attempt+1)))
                    path.parent.mkdir(parents=True, exist_ok=True)
                    save(path, raw)
                    manifest[key] = dict(url=url, retrieved_utc=retrieved, server_date=date,
                                         status="review" if gaps or details["messages"] else "complete", **details)
                    action = "downloaded"
                issues.extend(gaps)
                c = details["counts"][GHI]
                summary.append([site,year,details["expected"],c["present"],c["valid"],details["expected"]-c["valid"]])
                print(key, action, c["valid"], "issues", len(gaps),flush=True)
            except Exception as e:
                failed += 1
                print(key, "ERROR", str(e), flush=True)
                if fetch and not path.exists():
                    manifest[key] = dict(url=url, status="failed", utc=now(), error=str(e))
            if fetch:
                save(MANIFEST,json.dumps(manifest, indent=2).encode())
            if failed >= 2 and len(summary)==1:
                break
        if failed >= 2 and len(summary)==1:
            break
    if failed:
        raise SystemExit("Incomplete verification")
    write_csv("coverage.csv",summary)
    write_csv("issues.csv",[["site","year","utc_key","field","reason"],*issues])
    print("Scheduled, present, valid, unavailable:", [sum(r[i] for r in summary[1:]) for i in range(2,6)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true")
    run(parser.parse_args().fetch)
