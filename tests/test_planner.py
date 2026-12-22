import pytest

from pathlib import Path
from copy import deepcopy

from pathbreaker.scenario import load_scenario

from pathbreaker.risk import (
    calculate_path_risk,
    calculate_network_risk
)

from pathbreaker.planner import (
    greedy_planner,
    apply_fix
)


@pytest.fixture
def scenario():

    path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )

    return load_scenario(path)


@pytest.fixture
def fixes():

    return [
        {
            "name": "Patch app01",
            "type": "patch",
            "host": "app01",
            "cost": 2
        },
        {
            "name": "Rotate ad01 credentials",
            "type": "rotate",
            "host": "ad01",
            "cost": 1
        },
        {
            "name": "Block jump01 -> db01",
            "type": "block",
            "source": "jump01",
            "target": "db01",
            "cost": 1
        }
    ]


###### Risk Calculation Tests ######

def test_path_risk():
    assert calculate_path_risk(10, 5) == pytest.approx(10 / 6)


def test_unreachable_risk():
    assert calculate_path_risk(10, float("inf")) == 0


def test_negative_path_cost():
    with pytest.raises(ValueError):
        calculate_path_risk(10, -1)


def test_invalid_asset_value():
    with pytest.raises(ValueError):
        calculate_path_risk(11, 5)


def test_network_risk(scenario):

    result = calculate_network_risk(scenario)

    assert result["total_risk"] == pytest.approx(
        8.8666666667
    )

    assert result["reachable_value"] == 52


###### Greedy Planner Tests ######

def test_zero_budget(scenario, fixes):

    result = greedy_planner(scenario, fixes, 0)

    assert result["selected_fixes"] == []
    assert result["budget_used"] == 0
    assert result["initial_risk"] == result["final_risk"]


def test_negative_budget(scenario, fixes):

    with pytest.raises(ValueError):
        greedy_planner(scenario, fixes, -1)


def test_invalid_fix_cost(scenario, fixes):

    fixes[0]["cost"] = 0

    with pytest.raises(ValueError):
        greedy_planner(scenario, fixes, 3)


def test_budget_constraint(scenario, fixes):

    for budget in range(6):

        result = greedy_planner(scenario, fixes, budget)

        assert result["budget_used"] <= budget
        assert result["remaining_budget"] >= 0

        assert (
            result["budget_used"]
            + result["remaining_budget"]
        ) == budget


def test_greedy_selection(scenario, fixes):

    result = greedy_planner(scenario, fixes, 3)

    selected = result["selected_fixes"]

    assert len(selected) == 2
    assert selected[0]["name"] == "Rotate ad01 credentials"
    assert selected[1]["name"] == "Patch app01"


def test_risk_reduction(scenario, fixes):

    result = greedy_planner(scenario, fixes, 3)

    assert result["final_risk"] < result["initial_risk"]
    assert result["final_risk"] == pytest.approx(2.6)
    assert result["final_value"] == 9


def test_planner_preserves_original(scenario, fixes):

    original = deepcopy(scenario)

    greedy_planner(scenario, fixes, 3)

    assert scenario == original


def test_unknown_fix(scenario):

    with pytest.raises(ValueError):
        apply_fix(scenario, {"type": "unknown"})

    