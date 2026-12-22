
import pytest

from pathbreaker.algorithms import (
    bfs,
    dijkstra,
    k_shortest_paths,
    betweenness_centrality,
    minimum_cut,
    yen_k_shortest_paths,
    brandes_betweenness_centrality
)


@pytest.fixture
def graph():
    return {
        "A": [("B", 2), ("C", 5)],
        "B": [("C", 1)],
        "C": [],
        "D": []
    }


def test_bfs(graph):
    unweighted = {
        node: [neighbor for neighbor, cost in neighbors]
        for node, neighbors in graph.items()
    }

    assert bfs(unweighted, "A") == {"A", "B", "C"}


def test_bfs_isolated_node():
    graph = {"A": [], "B": []}

    assert bfs(graph, "A") == {"A"}


def test_bfs_cycle():
    graph = {
        "A": ["B"],
        "B": ["C"],
        "C": ["A"]
    }

    assert bfs(graph, "A") == {"A", "B", "C"}


def test_dijkstra(graph):
    cost, path = dijkstra(graph, "A", "C")

    assert cost == 3
    assert path == ["A", "B", "C"]


def test_dijkstra_unreachable(graph):
    cost, path = dijkstra(graph, "A", "D")

    assert cost == float("inf")
    assert path == []


def test_dijkstra_same_node(graph):
    cost, path = dijkstra(graph, "A", "A")

    assert cost == 0
    assert path == ["A"]


def test_k_shortest_paths(graph):
    results = k_shortest_paths(graph, "A", "C", k=3)

    assert len(results) == 2
    assert results[0]["cost"] == 3
    assert results[1]["cost"] == 5
    assert results[0]["path"] == ["A", "B", "C"]
    assert results[1]["path"] == ["A", "C"]


def test_betweenness_centrality(graph):
    scores = betweenness_centrality(graph)

    assert scores["B"] == pytest.approx(1 / 6)
    assert scores["A"] == 0
    assert scores["C"] == 0
    assert scores["D"] == 0


def test_minimum_cut(graph):
    cut_value, cut_edges = minimum_cut(graph, "A", "C")

    assert cut_value == 2
    assert len(cut_edges) == 2


###### Custom Yen's Algorithm Tests ######

def test_yen_against_networkx(graph):
    expected = k_shortest_paths(graph, "A", "C", k=3)
    actual = yen_k_shortest_paths(graph, "A", "C", k=3)

    assert actual == expected


def test_yen_single_path(graph):
    results = yen_k_shortest_paths(graph, "A", "C", k=1)

    assert len(results) == 1
    assert results[0]["cost"] == 3
    assert results[0]["path"] == ["A", "B", "C"]


def test_yen_unreachable(graph):
    results = yen_k_shortest_paths(graph, "A", "D", k=3)

    assert results == []


def test_yen_same_node(graph):
    results = yen_k_shortest_paths(graph, "A", "A", k=3)

    assert results == [{"path": ["A"], "cost": 0}]


def test_yen_cycle():
    graph = {
        "A": [("B", 1), ("C", 5)],
        "B": [("A", 1), ("C", 2)],
        "C": []
    }

    results = yen_k_shortest_paths(graph, "A", "C", k=5)

    assert len(results) == 2

    for result in results:
        path = result["path"]
        assert len(path) == len(set(path))


def test_yen_multiple_paths():
    graph = {
        "A": [("B", 1), ("C", 2), ("D", 10)],
        "B": [("C", 1), ("D", 4)],
        "C": [("D", 2)],
        "D": []
    }

    expected = k_shortest_paths(graph, "A", "D", k=5)
    actual = yen_k_shortest_paths(graph, "A", "D", k=5)

    assert [p["cost"] for p in actual] == [
        p["cost"] for p in expected
    ]

    assert {
        tuple(p["path"]) for p in actual
    } == {
        tuple(p["path"]) for p in expected
    }


def test_yen_zero_k(graph):
    assert yen_k_shortest_paths(graph, "A", "C", k=0) == []



###### Custom Brandes' Algorithm Tests ######

def test_brandes_against_networkx(graph):
    expected = betweenness_centrality(graph)
    actual = brandes_betweenness_centrality(graph)

    assert actual == pytest.approx(expected)


def test_brandes_equal_cost_paths():
    graph = {
        "A": [("B", 1), ("C", 1)],
        "B": [("D", 1)],
        "C": [("D", 1)],
        "D": []
    }

    expected = betweenness_centrality(graph)
    actual = brandes_betweenness_centrality(graph)

    assert actual == pytest.approx(expected)
    assert actual["B"] == pytest.approx(actual["C"])


def test_brandes_isolated_nodes():
    graph = {
        "A": [],
        "B": [],
        "C": []
    }

    result = brandes_betweenness_centrality(graph)

    assert result == {
        "A": 0.0,
        "B": 0.0,
        "C": 0.0
    }


def test_brandes_cycle():
    graph = {
        "A": [("B", 1)],
        "B": [("C", 1)],
        "C": [("A", 1)]
    }

    expected = betweenness_centrality(graph)
    actual = brandes_betweenness_centrality(graph)

    assert actual == pytest.approx(expected)


def test_brandes_single_node():
    graph = {"A": []}

    assert brandes_betweenness_centrality(graph) == {
        "A": 0.0
    }


def test_brandes_weighted_paths():
    graph = {
        "A": [("B", 1), ("C", 10)],
        "B": [("C", 1)],
        "C": []
    }

    result = brandes_betweenness_centrality(graph)

    assert result["B"] == pytest.approx(0.5)
    assert result["A"] == 0.0
    assert result["C"] == 0.0

