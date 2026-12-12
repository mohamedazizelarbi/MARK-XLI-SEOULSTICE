"""Offline by default. --fetch retrieves missing pilot files only. Requires Pillow."""
import argparse
import csv
import hashlib
import json
from datetime import datetime, timedelta
from math import sin, cos, asin, radians, degrees, pi, isfinite
from pathlib import Path
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/pilot"
OUT = ROOT / "reports/pilot"
PARAM = "ALLSKY_SFC_SW_DWN"
H = timedelta(hours=1)
M = timedelta(minutes=1)


def elevation(t, lat, lon):
    # NOAA fractional-year approximation. Naive times here are UTC in 2021.
    g = 2*pi/365*(t.timetuple().tm_yday-1+(t.hour+t.minute/60-12)/24)
    eq = 229.18*(.000075+.001868*cos(g)-.032077*sin(g)-.014615*cos(2*g)-.040849*sin(2*g))
    dec = (.006918-.399912*cos(g)+.070257*sin(g)-.006758*cos(2*g)
           +.000907*sin(2*g)-.002697*cos(3*g)+.00148*sin(3*g))
    angle = radians((60*t.hour+t.minute+eq)/4+lon-180)
    p = radians(lat)
    return degrees(asin(sin(p)*sin(dec)+cos(p)*cos(dec)*cos(angle)))


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return d


def plot(name, start, offset, ghi, sun):
    im = Image.new("RGB", (1320, 550), "white")
    d = ImageDraw.Draw(im)
    ink, blue, orange = "#19324a", "#137786", "#bd5100"

    def label(x, y, s, size=18, color=ink, anchor="lm"):
        try:
            font = ImageFont.truetype("arial.ttf", size)
        except OSError:
            font = ImageFont.load_default(size=size)
        d.text((x, y), s, color, font, anchor=anchor)

    label(80, 38, f"{name.split('-')[0]}   /   10–12 {start:%B %Y}   ·   Local time (UTC+{offset})", 29)
    label(80, 85, "Hourly mean GHI (W/m²)", 20, blue)
    label(80, 330, "Solar elevation (degrees)", 20, orange)
    for i in range(0, 73, 6):
        x = 80+16*i
        d.line((x, 112, x, 470), "#b8cbd4" if i%24 == 0 else "#e4ebee")
        label(x, 490, f"{i%24:02}:00", 16, anchor="mm")
    for y, v in [(112,1000),(202,500),(292,0),(350,80),(410,0),(470,-80)]:
        d.line((80,y,1232,y), "#9bb0be" if not v else "#e4ebee")
        label(68,y,str(v),16,anchor="rm")
    for i in range(72):
        x = 80+16*i
        v = ghi[start+i*H]
        if v:
            d.rectangle((x,292-.18*v,x+14,292), blue)
    d.line([(80+i/60*16,410-.75*sun[start+i*M]) for i in range(0,4321,5)],orange,3)
    label(80,525,"Bars span the hour starting at each POWER key. The curve uses approximate geometric elevation.",16)
    im.save(OUT / (name+".png"))


def pilot(site, lat, lon, offset, month, fetch, edges):
    first = datetime(2021, month, 1)
    name = f"{site}-{first:%Y%m}"
    url = ("https://power.larc.nasa.gov/api/temporal/hourly/point?"
           f"parameters={PARAM}&community=RE&longitude={lon:.4f}&latitude={lat:.4f}"
           f"&start={first:%Y%m}01&end={first:%Y%m}31&format=JSON&time-standard=UTC")
    path = CACHE / (name+".json")
    if fetch and not path.exists():
        with urlopen(url, timeout=90) as r:
            path.write_bytes(r.read())
    raw = path.read_bytes()
    obj = json.loads(raw, object_pairs_hook=unique)
    h = obj["header"]
    assert h["time_standard"] == "UTC" and h["fill_value"] == -999
    assert obj["parameters"][PARAM]["units"] == "Wh/m^2"
    data = obj["properties"]["parameter"][PARAM]
    hours = [first+i*H for i in range(744)]
    assert set(data) == {t.strftime("%Y%m%d%H") for t in hours}
    ghi = {t:data[t.strftime("%Y%m%d%H")] for t in hours}
    assert all(isfinite(v) and v >= 0 and v != h["fill_value"] for v in ghi.values())
    print(name, len(ghi), h, obj["geometry"], obj["messages"])
    sun = {first+i*M:elevation(first+i*M,lat,lon) for i in range(744*60)}
    plot(name, first+(216-offset)*H, offset, ghi, sun)
    for shift in [0,30,60]:
        for threshold in [0,1]:
            for horizon in [0,-.833]:
                hits = [0,0]
                for day in range(2,32):
                    midnight = first+((day-1)*24-offset)*H
                    light = [i for i in range(1440) if sun[midnight+i*M] > horizon]
                    positive = [i for i in range(24) if ghi[midnight+i*H] > threshold]
                    if shift == threshold == horizon == 0:
                        weights = [ghi[midnight+i*H] for i in range(24)]
                        center = sum((60*i+30)*v for i,v in enumerate(weights))/sum(weights)
                        edges.append([name, day, min(light), max(light), min(positive)*60,
                                      (max(positive)+1)*60, min(positive)*60-min(light),
                                      max(light)-(max(positive)+1)*60,
                                      round(center-(min(light)+max(light))/2,2)])
                    for j, (k, event) in enumerate([(min(positive),min(light)),(max(positive),max(light))]):
                        hits[j] += 60*k-shift <= event < 60*k-shift+60
                yield [name,shift,threshold,horizon,*hits,len(ghi),hashlib.sha256(raw).hexdigest(),url]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true")
    args = parser.parse_args()
    for folder in (CACHE, OUT):
        folder.mkdir(parents=True,exist_ok=True)
    rows = []
    edges = []
    for location in [("Tunis",36.8065,10.1815,1),("Seoul",37.5665,126.9780,9)]:
        for m in [1,7]:
            rows.extend(pilot(*location,m,args.fetch,edges))
    with (OUT/"edges.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow("sample day first_light_min last_light_min positive_start_min positive_end_min morning_gap evening_gap centroid_minus_noon_min".split())
        writer.writerows(edges)
    overview = Image.new("RGB",(1056,440))
    for i,name in enumerate(["Seoul-202101","Seoul-202107","Tunis-202101","Tunis-202107"]):
        with Image.open(OUT/(name+".png")) as panel:
            overview.paste(panel.resize((528,220)),(i%2*528,i//2*220))
    overview.save(OUT/"overview.png")
    with (OUT/"alignment.csv").open("w",newline="") as f:
        writer = csv.writer(f)
        writer.writerow("sample minutes_before_key ghi_above elevation_above rise_hits_30 set_hits_30 valid sha256 url".split())
        writer.writerows(rows)
