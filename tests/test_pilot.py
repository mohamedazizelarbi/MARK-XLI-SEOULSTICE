"""Offline regression checks for the saved NASA samples and timing decision."""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import verify_clock as clock


@pytest.fixture(scope="module")
def replay(tmp_path_factory):
    output = tmp_path_factory.mktemp("pilot")
    saved = clock.OUT
    try:
        clock.OUT = output
        clock.main(False)
    finally:
        clock.OUT = saved
    return output


def test_sources(replay):
    sources = pd.read_csv(replay / "pilot_sources.csv")
    assert len(sources) == sources.file.nunique() == 8
    assert (sources.hours == 744).all()
    for row in sources.itertuples():
        assert hashlib.sha256((clock.CACHE / row.file).read_bytes()).hexdigest() == row.sha256
    assert sources.equals(pd.read_csv(clock.OUT / "pilot_sources.csv"))


def test_clock(replay):
    scores = pd.read_csv(replay / "clock_scores.csv")
    assert len(scores) == 12
    assert (scores[["ghi_toa_disagree", "ghi_sza_disagree", "start_zero_midpoint_above_5"]] == 0).all().all()
    for col in ["cosine_mae", "daylight_cosine_mae"]:
        wide = scores.pivot(index="sample", columns="label", values=col)
        assert (wide.start < wide.centre).all() and (wide.centre < wide.end).all()
    assert scores.groupby("label").positive_fully_dark.sum().to_dict() == {
        "start": 0, "centre": 38, "end": 90}


def test_partial_hours(replay):
    edges = pd.read_csv(replay / "clock_edges.csv")
    assert len(edges) == 240
    assert (edges.groupby(["sample", "edge"]).size() == 30).all()
    misses = edges[~edges.match]
    assert len(misses) == 44
    assert (misses[["ghi", "toa"]] == 0).all().all()
    assert (misses.sza == 90).all() and (misses.midpoint_deg < 0).all()


def test_plots():
    for site in clock.SITES:
        for month in ("01", "07"):
            with Image.open(clock.OUT / f"{site}-2021{month}.png") as im:
                im.verify()


@pytest.mark.parametrize("fault", ["gap", "fill", "timezone", "units"])
def test_reject_bad_input(fault):
    obj = json.loads((clock.CACHE / "Seoul-202101.json").read_bytes())
    values = obj["properties"]["parameter"][clock.PARAM]
    if fault == "gap":
        values.pop("2021010100")
    elif fault == "fill":
        values["2021010100"] = -999
    elif fault == "timezone":
        obj["header"]["time_standard"] = "LST"
    else:
        obj["parameters"][clock.PARAM]["units"] = "kWh/m^2"
    with pytest.raises(ValueError):
        clock.read_response(json.dumps(obj), pd.date_range("2021-01-01", periods=744,
                            freq="h", tz="UTC"), 37.5665, 126.9780, [clock.PARAM])
