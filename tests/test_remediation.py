
import pytest

from copy import deepcopy
from pathlib import Path

from pathbreaker.scenario import (
    load_scenario,
    build_weighted_graph
)

from pathbreaker.remediation import (
    remove_connection,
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


def test_remove_connection(scenario):
    graph = build_weighted_graph(scenario)

    modified = remove_connection(graph, "app01", "db01")

    assert ("db01", 2) not in modified["app01"]


def test_original_graph_unchanged(scenario):
    graph = build_weighted_graph(scenario)
    original = deepcopy(graph)

    remove_connection(graph, "app01", "db01")

    assert graph == original


def test_apply_multiple_remediations(scenario):
    graph = build_weighted_graph(scenario)

    modified = apply_remediations(
        graph,
        [
            ("app01", "db01"),
            ("jump01", "db01")
        ]
    )

    assert ("db01", 2) not in modified["app01"]
    assert ("db01", 1) not in modified["jump01"]


def test_patch_host(scenario):
    patched = patch_host(scenario, "app01")

    host = next(
        node for node in patched["nodes"]
        if node["id"] == "app01"
    )

    assert host["patch_age_days"] == 0

    assert not any(
        edge["target"] == "app01"
        and edge["technique"] == "service_exploitation"
        for edge in patched["edges"]
    )


def test_patch_preserves_original(scenario):
    original = deepcopy(scenario)

    patch_host(scenario, "app01")

    assert scenario == original


def test_rotate_credentials(scenario):
    rotated = rotate_credentials(scenario, "ad01")

    assert len(rotated["edges"]) == len(scenario["edges"]) - 1

    assert not any(
        edge["target"] == "ad01"
        and edge["technique"] == "credential_reuse"
        for edge in rotated["edges"]
    )


def test_rotation_preserves_original(scenario):
    original = deepcopy(scenario)

    rotate_credentials(scenario, "ad01")

    assert scenario == original


def test_invalid_patch_host(scenario):
    with pytest.raises(ValueError, match="Host not found"):
        patch_host(scenario, "unknown_host")


def test_invalid_rotation_host(scenario):
    with pytest.raises(ValueError, match="Host not found"):
        rotate_credentials(scenario, "unknown_host")

