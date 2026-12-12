"""Offline checks for the NASA archive, including deliberately corrupted in-memory copies."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import collect


def test_leap_and_ordinary_year():
    for year,n in [(2015,8760),(2016,8784)]:
        raw = (collect.RAW/"Tunis"/f"{year}.json").read_bytes()
        details, issues = collect.check(raw,"Tunis",year)
        assert details["expected"] == n
        assert details["counts"][collect.GHI]["valid"] + sum(x[3]==collect.GHI for x in issues) == n


def test_missing_classification():
    obj = json.loads((collect.RAW/"Tunis/2015.json").read_bytes())
    values = obj["properties"]["parameter"][collect.GHI]
    del values["2015010100"]
    values["2015010101"] = -999
    values["2015010102"] = None
    values["2015010103"] = -1
    _, issues = collect.check(json.dumps(obj).encode(),"Tunis",2015)
    assert [x[-1] for x in issues[:4]] == ["absent","fill","null","invalid"]


def test_duplicate_rejection():
    with pytest.raises(ValueError,match="duplicate"):
        collect.check(b'{"a":0,"a":1}',"Tunis",2015)


def test_wrong_site():
    with pytest.raises(ValueError, match="metadata mismatch"):
        collect.check((collect.RAW/"Tunis/2015.json").read_bytes(),"Seoul",2015)


def test_manifest():
    records = json.loads(collect.MANIFEST.read_bytes())
    assert len(records)==40
    for site in collect.SITES:
        items = [records[f"{site}/{year}"] for year in range(2015,2025)]
        assert sum(r["expected"] for r in items) == 87672
        assert all(r["status"] in ("complete","review") for r in items)
        assert all(r["retrieved_utc"] and r["sha256"] for r in items)
