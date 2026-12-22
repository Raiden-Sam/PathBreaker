import json
import pytest
from pathbreaker import cli


@pytest.fixture
def sample(tmp_path):
    data = {
        "name": "Toy graph", "entry": "A",
        "nodes": [dict(id=h, zone="Office", services=["HTTP"], patch_age_days=1,
                       value=3) for h in "ABCD"],
        "edges": [dict(source=u, target=v, technique="service_exploitation", cost=c)
                  for u, v, c in [("A","B",2), ("B","C",1), ("A","C",5)]],
    }
    file = tmp_path / "toy graph.json"
    file.write_text(json.dumps(data), encoding="utf-8")
    return str(file)


def test_validate_file(sample, capsys):
    assert cli.main(["validate", sample]) == 0
    assert "4 hosts | 3 connections" in capsys.readouterr().out


def test_other_target(sample, capsys):
    assert cli.main(["analyze", "--scenario", sample, "--target", "C"]) == 0
    out = capsys.readouterr().out
    assert "A -> B -> C" in out and "Minimum cost: 3" in out
    assert "Minimum connections to remove: 2" in out
    assert "Path 2 (cost 5): A -> C" in out
    assert "Betweenness centrality:" in out


@pytest.mark.parametrize("options,expected", [
    ([], "Specify --target"),
    (["--target", "X"], "Unknown target"),
    (["--target", "B", "--patch", "X"], "Unknown patch"),
    (["--target", "C", "--rotate", "X"], "Unknown rotate"),
])
def test_bad_selection(sample, options, expected, capsys):
    assert cli.main(["simulate", sample, *options]) == 1
    assert expected in capsys.readouterr().err


def test_isolated(sample, capsys):
    assert cli.main(["analyze", sample, "--target", "D"]) == 0
    assert "D is unreachable" in capsys.readouterr().out


def test_same_host(sample, capsys):
    assert cli.main(["simulate", sample, "--target", "A"]) == 0
    out = capsys.readouterr().out
    assert "Minimum cost: 0" in out and "No edge cut" in out


def test_custom_simulation(sample, capsys):
    assert cli.main(["simulate", sample, "--target", "C", "--patch", "B"]) == 0
    out = capsys.readouterr().out
    assert "Patch B" in out and "C is unreachable" in out
    assert "app01" not in out and "ad01" not in out


def test_office_defaults(capsys):
    assert cli.main(["simulate"]) == 0
    out = capsys.readouterr().out
    for expected in ["Original office", "Patch app01", "Rotate ad01", "Combined",
                     "Minimum cut", "db01 is unreachable"]:
        assert expected in out
