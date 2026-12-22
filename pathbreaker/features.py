
from pathlib import Path

from pathbreaker.scenario import (
    load_scenario,
    build_weighted_graph
)

from pathbreaker.algorithms import (
    dijkstra,
    brandes_betweenness_centrality
)


def extract_features(scenario):

    graph = build_weighted_graph(scenario)
    entry = scenario["entry"]

    centrality = brandes_betweenness_centrality(graph)

    in_degrees = {node: 0 for node in graph}

    for neighbors in graph.values():
        for neighbor, cost in neighbors:
            in_degrees[neighbor] += 1

    features = []

    for node in scenario["nodes"]:

        host_id = node["id"]

        # Entry point is already compromised
        if host_id == entry:
            continue

        cost, path = dijkstra(graph, entry, host_id)

        reachable = cost != float("inf")

        features.append({
            "scenario_name": scenario["name"],
            "host_id": host_id,
            "asset_value": node["value"],
            "patch_age_days": node["patch_age_days"],
            "in_degree": in_degrees[host_id],
            "out_degree": len(graph[host_id]),
            "centrality": centrality[host_id],
            "reachable": int(reachable),
            "entry_cost": cost if reachable else -1,
            "network_size": len(graph)
        })

    return features


if __name__ == "__main__":

    path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )

    scenario = load_scenario(path)

    features = extract_features(scenario)

    for host in features:
        print(host)

    print(f"\nExtracted {len(features)} asset records.")


