
import pytest

from pathlib import Path
from jsonschema import ValidationError
from pathbreaker.scenario import (
    load_scenario,
    validate_scenario
)


@pytest.fixture
def scenario():
    path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )
    return load_scenario(path)


def test_valid_scenario(scenario):
    assert validate_scenario(scenario) is True


def test_missing_field(scenario):
    del scenario["name"]

    with pytest.raises(ValidationError):
        validate_scenario(scenario)


def test_negative_cost(scenario):
    scenario["edges"][0]["cost"] = -5

    with pytest.raises(ValidationError):
        validate_scenario(scenario)


def test_duplicate_host(scenario):
    scenario["nodes"][1]["id"] = scenario["nodes"][0]["id"]

    with pytest.raises(ValueError, match="Duplicate host"):
        validate_scenario(scenario)


def test_invalid_entry(scenario):
    scenario["entry"] = "unknown_host"

    with pytest.raises(ValueError, match="Entry point"):
        validate_scenario(scenario)


def test_invalid_source(scenario):
    scenario["edges"][0]["source"] = "unknown_host"

    with pytest.raises(ValueError, match="Invalid source"):
        validate_scenario(scenario)


def test_invalid_target(scenario):
    scenario["edges"][0]["target"] = "unknown_host"

    with pytest.raises(ValueError, match="Invalid target"):
        validate_scenario(scenario)


def test_duplicate_edge(scenario):
    scenario["edges"].append(scenario["edges"][0].copy())

    with pytest.raises(ValueError, match="Duplicate connection"):
        validate_scenario(scenario)


def test_self_loop(scenario):
    scenario["edges"][0]["target"] = scenario["edges"][0]["source"]

    with pytest.raises(ValueError, match="Self-loop"):
        validate_scenario(scenario)

