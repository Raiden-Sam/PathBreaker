from hypothesis import given, settings
from hypothesis import strategies as st

from pathbreaker.algorithms import dijkstra
from pathbreaker.remediation import remove_connection


###### Random Graph Generator ######

@st.composite
def weighted_graphs(draw):

    node_count = draw(st.integers(min_value=2, max_value=10))

    nodes = [f"node{i}" for i in range(node_count)]

    graph = {node: [] for node in nodes}

    possible_edges = [
        (source, target)
        for source in nodes
        for target in nodes
        if source != target
    ]

    edges = draw(
        st.dictionaries(
            keys=st.sampled_from(possible_edges),
            values=st.integers(min_value=1, max_value=10),
            min_size=1,
            max_size=min(30, len(possible_edges))
        )
    )

    for (source, target), cost in edges.items():
        graph[source].append((target, cost))

    start = draw(st.sampled_from(nodes))

    target = draw(
        st.sampled_from([
            node for node in nodes if node != start
        ])
    )

    edge_to_remove = draw(st.sampled_from(list(edges)))

    return graph, start, target, edge_to_remove


###### Property 1: Non-negative shortest path costs ######

@given(weighted_graphs())
@settings(max_examples=200)
def test_non_negative_cost(data):

    graph, start, target, _ = data

    cost, path = dijkstra(graph, start, target)

    assert cost >= 0


###### Property 2: Removing an edge cannot reduce cost ######

@given(weighted_graphs())
@settings(max_examples=200)
def test_removing_edge_never_reduces_cost(data):

    graph, start, target, edge = data

    original_cost, _ = dijkstra(graph, start, target)

    modified_graph = remove_connection(
        graph,
        edge[0],
        edge[1]
    )

    modified_cost, _ = dijkstra(
        modified_graph,
        start,
        target
    )

    assert modified_cost >= original_cost

