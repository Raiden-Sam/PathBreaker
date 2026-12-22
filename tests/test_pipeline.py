"""Extended checks for PathBreaker's fictional office project."""
import csv
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def office():
    from pathbreaker.scenario import load_scenario
    return load_scenario(ROOT / "scenarios" / "office.json")


def test_reproducible_generator():
    from pathbreaker.generator import generate_scenario
    assert generate_scenario(1, random.Random(42)) == generate_scenario(1, random.Random(42))


def test_generated_scenarios_are_valid():
    from pathbreaker.generator import generate_scenario
    from pathbreaker.scenario import validate_scenario
    rng = random.Random(7)
    for index in range(10):
        scenario = generate_scenario(index, rng)
        assert 8 <= len(scenario["nodes"]) <= 20
        assert validate_scenario(scenario)


def test_one_row_per_non_entry_host(office):
    from pathbreaker.features import extract_features
    expected = {n["id"] for n in office["nodes"]} - {office["entry"]}
    rows = extract_features(office)
    assert len(rows) == len(expected)
    assert {r["host_id"] for r in rows} == expected


def test_database_features(office):
    from pathbreaker.features import extract_features
    db = next(r for r in extract_features(office) if r["host_id"] == "db01")
    assert (db["in_degree"], db["out_degree"]) == (2, 0)
    assert (db["reachable"], db["entry_cost"]) == (1, 5)
    assert db["centrality"] == 0


def test_unreachable_features(office):
    from pathbreaker.features import extract_features
    office["edges"] = []
    rows = extract_features(office)
    assert rows and all((r["reachable"], r["entry_cost"]) == (0, -1) for r in rows)


def test_office_labels(office):
    from pathbreaker.labels import generate_labels
    labels = generate_labels(office)
    assert labels["vpn01"]["impact_score"] == pytest.approx(100 * 35 / 52)
    assert {k for k, v in labels.items() if v["label"]} == {
        "vpn01", "ws01", "ad01", "jump01", "db01"
    }


def test_no_reachable_assets(office):
    from pathbreaker.labels import generate_labels
    office["edges"] = []
    labels = generate_labels(office)
    assert len(labels) == 7
    assert all(v == {"impact_score": 0, "label": 0} for v in labels.values())


def test_training_feature_allowlist():
    from pathbreaker.train import FEATURES
    assert len(FEATURES) == 8
    assert set(FEATURES) == {
        "asset_value", "patch_age_days", "in_degree", "out_degree",
        "centrality", "reachable", "entry_cost", "network_size"
    }


def test_csv_matches_generated_assets():
    from pathbreaker.train import FEATURES
    files = list((ROOT / "scenarios" / "generated").glob("scenario_*.json"))
    assert files, "Generate the scenarios first"
    expected = set()
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        for node in data["nodes"]:
            if node["id"] != data["entry"]:
                expected.add((data["name"], node["id"]))
    with (ROOT / "data" / "training_data.csv").open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len(expected)
    assert {(r["scenario_name"], r["host_id"]) for r in rows} == expected
    for row in rows:
        assert all(row[key].strip() for key in FEATURES)
        impact = float(row["impact_score"])
        assert 0 <= impact <= 100
        assert int(row["label"]) == int(impact >= 15)


def test_prediction_ranking(office):
    from pathbreaker.prediction import predict_priorities
    results = predict_priorities(office)
    assert len(results) == 7
    assert {r["host_id"] for r in results} == {n["id"] for n in office["nodes"]} - {office["entry"]}
    scores = [r["priority_score"] for r in results]
    assert scores == sorted(scores, reverse=True)
    for row in results:
        score = row["priority_score"]
        assert 0 <= score <= 1
        assert row["priority"] == ("HIGH" if score >= 0.40 else "NORMAL")


@pytest.mark.parametrize("command,expected", [
    ("validate", ["PASSED", "8 hosts", "8 connections"]),
    ("analyze", ["Reachable hosts: 8/8", "Minimum cost: 5"]),
    ("simulate", ["Combined", "Exposure: 37.5%", "Minimum cut", "db01 is unreachable"]),
    ("predict", ["Asset priorities", "ad01", "db01"]),
])
def test_cli(command, expected, monkeypatch, capsys):
    from pathbreaker import cli
    monkeypatch.setattr(sys, "argv", ["cli.py", command])
    assert cli.main() == 0
    output = capsys.readouterr().out
    for text in expected:
        assert text in output


def test_dashboard_export(tmp_path, monkeypatch):
    from pathbreaker import cli
    # OFFICE already points to the real input. Redirect only the report output.
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["cli.py", "dashboard", "--no-open"])
    assert cli.main() == 0
    html = (tmp_path / "reports" / "dashboard.html").read_text(encoding="utf-8")
    for text in ("PathBreaker", "web01", "db01", "Combined", "Minimum cut"):
        assert text in html
    assert "__DATA__" not in html and "__VIS__" not in html
