
import pytest

from pathlib import Path

from pathbreaker.scenario import (
    load_scenario,
    build_weighted_graph
)

from pathbreaker.assessment import (
    assess_network,
    compare_assessments
)

from pathbreaker.remediation import (
    apply_remediations,
    patch_host,
    rotate_credentials
)


@pytest.fixture
def scenario():
    path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )
    return load_scenario(path)


def test_original_assessment(scenario):
    graph = build_weighted_graph(scenario)

    result = assess_network(graph, "web01", "db01")

    assert result["total_hosts"] == 8
    assert result["reachable_hosts"] == 8
    assert result["exposure"] == 100.0
    assert result["minimum_cost"] == 5
    assert result["discovered_paths"] == 2
    assert result["target_reachable"] is True


def test_unreachable_target(scenario):
    graph = build_weighted_graph(scenario)

    modified = apply_remediations(
        graph,
        [
            ("app01", "db01"),
            ("jump01", "db01")
        ]
    )

    result = assess_network(modified, "web01", "db01")

    assert result["reachable_hosts"] == 7
    assert result["exposure"] == 87.5
    assert result["minimum_cost"] == float("inf")
    assert result["shortest_path"] == []
    assert result["discovered_paths"] == 0
    assert result["target_reachable"] is False


def test_combined_remediation(scenario):
    modified = patch_host(scenario, "app01")
    modified = rotate_credentials(modified, "ad01")

    graph = build_weighted_graph(modified)

    result = assess_network(graph, "web01", "db01")

    assert result["reachable_hosts"] == 3
    assert result["exposure"] == 37.5
    assert result["discovered_paths"] == 0
    assert result["target_reachable"] is False


def test_assessment_comparison(scenario):
    original_graph = build_weighted_graph(scenario)

    modified = patch_host(scenario, "app01")
    modified = rotate_credentials(modified, "ad01")

    modified_graph = build_weighted_graph(modified)

    before = assess_network(original_graph, "web01", "db01")
    after = assess_network(modified_graph, "web01", "db01")

    improvements = compare_assessments(before, after)

    assert improvements["hosts_reduction"] == 5
    assert improvements["exposure_reduction"] == 62.5
    assert improvements["paths_reduction"] == 2
    assert improvements["target_protected"] is True


def test_unchanged_assessment(scenario):
    graph = build_weighted_graph(scenario)

    assessment = assess_network(graph, "web01", "db01")

    improvements = compare_assessments(
        assessment,
        assessment
    )

    assert improvements["hosts_reduction"] == 0
    assert improvements["exposure_reduction"] == 0
    assert improvements["paths_reduction"] == 0
    assert improvements["target_protected"] is False


