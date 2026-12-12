"""Verify POWER's hourly clock for the four Phase 02 pilot months only."""
import argparse
from datetime import timedelta
import hashlib
import json
from urllib.request import urlopen

import numpy as np
import pandas as pd
from pvlib.solarposition import get_solarposition

from pilot import CACHE, OUT, PARAM, unique

SITES = {"Seoul": (37.5665, 126.9780, "Asia/Seoul"),
         "Tunis": (36.8065, 10.1815, "Africa/Tunis")}
UNITS = {PARAM: "Wh/m^2", "TOA_SW_DWN": "Wh/m^2", "SZA": "Degrees"}


def read_response(raw, index, lat, lon, fields):
    obj = json.loads(raw, object_pairs_hook=unique)
    h = obj["header"]
    x, y, *_ = obj["geometry"]["coordinates"]
    if (h["time_standard"] != "UTC" or h["fill_value"] != -999
            or h["start"] != index[0].strftime("%Y%m%d")
            or h["end"] != index[-1].strftime("%Y%m%d")
            or h["sources"] != ["SYN1DEG"] or obj["messages"]
            or abs(x-lon) > .001 or abs(y-lat) > .001):
        raise ValueError("Check source, dates, coordinates, fill and messages")
    keys = index.strftime("%Y%m%d%H")
    frame = pd.DataFrame(index=index)
    for field in fields:
        series = obj["properties"]["parameter"][field]
        if obj["parameters"][field]["units"] != UNITS[field] or set(series) != set(keys):
            raise ValueError(f"Unexpected units or hourly calendar for {field}")
        frame[field] = [series[k] for k in keys]
    if not np.isfinite(frame.values).all() or (frame.values < 0).any():
        raise ValueError("Missing, invalid or negative pilot data")
    if "SZA" in frame and frame.SZA.max() > 180:
        raise ValueError("Invalid zenith")
    return frame


def solar(index, lat, lon):
    # One extra hour for the end-labelled alternative. Midpoints of one-minute cells.
    grid = pd.date_range(index[0]-timedelta(hours=1)+timedelta(seconds=30),
                         periods=(len(index)+1)*60, freq="min")
    return get_solarposition(grid, lat, lon, altitude=0, method="nrel_numpy").elevation


def compare(frame, angles, mid):
    # Compare against the effective zenith implied by the mean positive cosine.
    measured = np.cos(np.deg2rad(frame.SZA.to_numpy()))
    cosines = np.maximum(0, np.sin(np.deg2rad(angles.to_numpy())))
    rows = []
    for label, lead in [("start", 0), ("centre", 30), ("end", 60)]:
        bins = cosines[60-lead:60-lead+60*len(frame)].reshape(-1, 60)
        model = bins.mean(axis=1)
        rows.append(dict(label=label, cosine_mae=np.abs(model-measured).mean(),
                         start_zero_midpoint_above_5=int(((frame[PARAM] == 0) & (mid > 5)).sum()),
                         daylight_cosine_mae=np.abs(model-measured)[frame.SZA < 90].mean(),
                         positive_fully_dark=int(((frame[PARAM] > 0) & (model == 0)).sum())))
    return rows


def analyse(frame, angles, zone, mid):
    local = frame.tz_convert(zone)
    sun = angles.iloc[60:].tz_convert(zone)
    output = []
    for day, group in local.groupby(local.index.date):
        if len(group) != 24:
            continue
        elev = sun.loc[str(day)]
        above = elev[elev > 0]
        light = group[group[PARAM] > 0]
        for edge, instant, key in [("rise", above.index[0], light.index[0]),
                                   ("set", above.index[-1], light.index[-1])]:
            hour = instant.floor("h")
            row = group.loc[hour]
            samples = elev.loc[hour:hour+timedelta(minutes=59,seconds=59)]
            output.append(dict(edge=edge, geometric_local=instant.isoformat(),
                               positive_hour_local=key.isoformat(), match=hour == key,
                               daylight_minutes=int((samples > 0).sum()),
                               midpoint_deg=mid.loc[hour],
                               ghi=row[PARAM], toa=row.TOA_SW_DWN, sza=row.SZA))
    return output


def main(fetch):
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    scores, edges, manifest = [], [], []
    for site, (lat, lon, zone) in SITES.items():
        for month in ("01", "07"):
            sample = f"{site}-2021{month}"
            index = pd.date_range(f"2021-{month}-01", periods=744, freq="h", tz="UTC")
            for prefix, fields in [("", [PARAM]), ("clock-", list(UNITS))]:
                url = ("https://power.larc.nasa.gov/api/temporal/hourly/point?"
                       f"parameters={','.join(fields)}&community=RE&longitude={lon:.4f}"
                       f"&latitude={lat:.4f}&start=2021{month}01&end=2021{month}31"
                       "&format=JSON&time-standard=UTC")
                path = CACHE / f"{prefix}{sample}.json"
                if fetch and not path.exists():
                    with urlopen(url, timeout=90) as response:
                        raw = response.read()
                    read_response(raw, index, lat, lon, fields)
                    path.write_bytes(raw)
                raw = path.read_bytes()
                frame = read_response(raw, index, lat, lon, fields)
                manifest.append(dict(file=path.name, hours=len(frame),
                                     sha256=hashlib.sha256(raw).hexdigest(), url=url))
                if not prefix:
                    original = frame[PARAM]
            if not original.equals(frame[PARAM]):
                raise ValueError(f"GHI changed between requests for {sample}")
            angles = solar(index, lat, lon)
            mid = pd.Series(get_solarposition(index + timedelta(minutes=30), lat, lon,
                            altitude=0, method="nrel_numpy").elevation.to_numpy(), index=index)
            for record in compare(frame, angles, mid):
                scores.append(dict(sample=sample, **record,
                    ghi_toa_disagree=int(((original > 0) != (frame.TOA_SW_DWN > 0)).sum()),
                    ghi_sza_disagree=int(((original > 0) != (frame.SZA < 90)).sum())))
            edges.extend(dict(sample=sample, **r) for r in analyse(frame, angles, zone, mid))
    for filename, records in [("clock_scores", scores), ("clock_edges", edges),
                              ("pilot_sources", manifest)]:
        table = pd.DataFrame(records)
        table.to_csv(OUT / f"{filename}.csv", index=False, float_format="%.8f")
        if filename == "clock_scores":
            print(table.to_string(index=False))
        if filename == "clock_edges":
            print(table.groupby(["sample", "edge"]).match.agg(["sum", "size"]))
            print(table[~table.match].groupby(["sample","edge"])[
                ["daylight_minutes","midpoint_deg","ghi","toa","sza"]].agg(["min","max"]).to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true", help="Request missing pilot files")
    main(parser.parse_args().fetch)
