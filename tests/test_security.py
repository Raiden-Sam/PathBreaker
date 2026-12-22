"""PathBreaker local input and HTML regression checks."""
import json

import pytest
from jsonschema.exceptions import ValidationError

from pathbreaker import scenario as sc
from pathbreaker.dashboard import render


@pytest.fixture
def sample():
    return dict(name="Demo", entry="A", edges=[], nodes=[
        dict(id="A", zone="Office", services=["HTTP"], value=3, patch_age_days=1)
    ])


def test_bom_file(tmp_path, sample):
    file = tmp_path / "office.json"
    file.write_text(json.dumps(sample), encoding="utf-8-sig")
    assert sc.validate_scenario(sc.load_scenario(file))


def test_duplicate_json_key(tmp_path):
    file = tmp_path / "duplicate.json"
    file.write_text('{"item":{"cost":1,"cost":2}}', encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        sc.load_scenario(file)


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity", "1e999"])
def test_invalid_number(tmp_path, number):
    file = tmp_path / "number.json"
    file.write_text(number, encoding="utf-8")
    with pytest.raises(ValueError, match="finite"):
        sc.load_scenario(file)


def test_file_size(tmp_path):
    file = tmp_path / "large.json"
    file.write_bytes(b" " * sc.MAX_BYTES + b"{}")
    with pytest.raises(ValueError, match="exceeds"):
        sc.load_scenario(file)


@pytest.mark.parametrize("key,limit", [("nodes", sc.MAX_HOSTS), ("edges", sc.MAX_EDGES)])
def test_graph_limits(sample, key, limit):
    sample[key] = [{}] * (limit + 1)
    with pytest.raises(ValueError, match="Too many"):
        sc.validate_scenario(sample)


def test_service_limit(sample):
    sample["nodes"][0]["services"] = ["HTTP"] * (sc.MAX_SERVICES + 1)
    with pytest.raises(ValueError, match="Too many"):
        sc.validate_scenario(sample)


def test_service_inventory(sample):
    sample["nodes"][0]["exposed_services"] = ["Unknown"]
    with pytest.raises(ValueError, match="inventory"):
        sc.validate_scenario(sample)


def test_control_character(sample):
    sample["name"] = "Demo\x1b"
    with pytest.raises(ValueError, match="invalid characters"):
        sc.validate_scenario(sample)


def test_unknown_property(sample):
    sample["unexpected"] = "extra"
    with pytest.raises(ValidationError):
        sc.validate_scenario(sample)


def test_html_round_trip():
    data = {"name": "Office </script> & __VIS__ __DATA__ مكتب"}
    html = render(data)
    payload = html.split('id="scenario-data">', 1)[1].split("</script>", 1)[0]
    assert "<" not in payload
    assert json.loads(payload) == data


def test_nonfinite_report():
    with pytest.raises(ValueError):
        render({"score": float("nan")})
