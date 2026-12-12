"""Structural checks only. Run collect.py offline first to validate raw hashes."""
import json
import hashlib

import numpy as np
import pandas as pd
from pvlib.solarposition import get_solarposition

from collect import SITES, GHI, RAW, ROOT, MANIFEST, UNITS, write_csv, unique


def audit():
    manifest = json.loads(MANIFEST.read_text())
    if set(manifest) != {f"{site}/{y}" for site in SITES for y in range(2015,2025)}:
        raise ValueError("Archive inventory mismatch")
    rows = [["site","year","hours","pilot_ghi_keys","pilot_differences","ghi_toa_mismatch",
             "ghi_sza_mismatch","zero_above_5deg","start_mae","centre_mae","end_mae","start_best"]]
    flags = [["site","year","utc_key","flag"]]
    for site, (lat, lon) in SITES.items():
        for year in range(2015,2025):
            raw = (RAW/site/f"{year}.json").read_bytes()
            rec = manifest[f"{site}/{year}"]
            if hashlib.sha256(raw).hexdigest() != rec["sha256"]:
                raise ValueError("Checksum mismatch")
            values = json.loads(raw, object_pairs_hook=unique)["properties"]["parameter"]
            idx = pd.date_range(f"{year}-01-01", f"{year+1}-01-01", freq="h", inclusive="left", tz="UTC")
            keys = idx.strftime("%Y%m%d%H")
            df = pd.DataFrame(values).reindex(keys).replace(-999, np.nan)
            ghi, toa, sza = (df[field].to_numpy(dtype=float) for field in UNITS)
            compared = differences = 0
            if year == 2021 and site in ("Tunis","Seoul"):
                for m in ("01","07"):
                    pilot = ROOT/"data/pilot"/f"{site}-2021{m}.json"
                    original = json.loads(pilot.read_bytes(),object_pairs_hook=unique)["properties"]["parameter"][GHI]
                    for k,v in original.items():
                        compared += 1
                        if values[GHI].get(k) != v:
                            differences += 1
                            flags.append([site,year,k,"pilot_mismatch"])
            grid = pd.date_range(idx[0]-pd.Timedelta(minutes=57,seconds=30),
                                 periods=(len(idx)+1)*12, freq="5min")
            elev = get_solarposition(grid,lat,lon,altitude=0,method="nrel_numpy").elevation.to_numpy()
            cosine = np.maximum(0, np.sin(np.deg2rad(elev)))
            mae = []
            for start in (12,6,0):
                estimated = cosine[start:start+len(idx)*12].reshape(-1,12).mean(axis=1)
                mae.append(float(np.nanmean(np.abs(estimated-np.cos(np.deg2rad(sza))))))
            mid = get_solarposition(idx+pd.Timedelta(minutes=30),lat,lon,altitude=0).elevation.to_numpy()
            checks = {"ghi_toa_mismatch": np.isfinite(ghi+toa) & ((ghi>0)!=(toa>0)),
                      "ghi_sza_mismatch": np.isfinite(ghi+sza) & ((ghi>0)!=(sza<90)),
                      "zero_above_5deg": (ghi==0) & (mid>5)}
            for label, mask in checks.items():
                flags.extend([site,year,k,label] for k in keys[mask])
            rows.append([site,year,len(idx),compared,differences,*[int(x.sum()) for x in checks.values()],
                         *[round(x,8) for x in mae],mae[0]<min(mae[1:])])
        print(site,"audited",flush=True)
    write_csv("timing.csv",rows)
    write_csv("flags.csv",flags)
    print("Pilot comparisons, differences, TOA/SZA disagreements, daylight zeros:",
          [sum(r[i] for r in rows[1:]) for i in range(3,8)])
    print("Start preferred:",sum(r[-1] for r in rows[1:]))


if __name__ == "__main__":
    audit()
