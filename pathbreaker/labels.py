
from pathlib import Path

from pathbreaker.algorithms import bfs
from pathbreaker.scenario import load_scenario


def generate_labels(scenario, threshold=15):

    graph = {
        node["id"]: []
        for node in scenario["nodes"]
    }

    values = {
        node["id"]: node["value"]
        for node in scenario["nodes"]
    }

    for edge in scenario["edges"]:
        graph[edge["source"]].append(edge["target"])

    entry = scenario["entry"]

    # Calculate baseline reachable asset value
    reachable = bfs(graph, entry, verbose=False)

    before_value = sum(
        values[node]
        for node in reachable
        if node != entry
    )

    labels = {}

    for host in graph:

        if host == entry:
            continue

        # Simulate isolating the selected host
        modified_graph = {
            node: [
                neighbor
                for neighbor in neighbors
                if neighbor != host
            ]
            for node, neighbors in graph.items()
            if node != host
        }

        after_reachable = bfs(
            modified_graph,
            entry,
            verbose=False
        )

        after_value = sum(
            values[node]
            for node in after_reachable
            if node != entry
        )

        if before_value > 0:
            impact = (
                (before_value - after_value)
                / before_value
            ) * 100
        else:
            impact = 0.0

        labels[host] = {
            "impact_score": impact,
            "label": int(impact >= threshold)
        }

    return labels


if __name__ == "__main__":

    path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )

    scenario = load_scenario(path)
    labels = generate_labels(scenario)

    for host, result in labels.items():
        print(
            f"{host}: "
            f"Impact = {result['impact_score']:.2f}%, "
            f"Label = {result['label']}"
        )

