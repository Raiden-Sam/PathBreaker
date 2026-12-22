"""Run python -m pathbreaker.benchmark from the project root."""
import json
import math
import platform
from itertools import islice
from pathlib import Path
from statistics import median
from time import perf_counter_ns

import networkx as nx

from .algorithms import bfs, dijkstra, yen_k_shortest_paths, brandes_betweenness_centrality
from .scenario import build_weighted_graph, load_scenario, validate_scenario

ROOT = Path(__file__).resolve().parent.parent
ROUNDS = 6


def nx_one(graph, start, target):
    try:
        return nx.single_source_dijkstra(graph, start, target, weight="weight")
    except nx.NetworkXNoPath:
        return math.inf, []


def nx_three(graph, start, target):
    try:
        paths = nx.shortest_simple_paths(graph, start, target, weight="weight")
        return [{"path": path, "cost": nx.path_weight(graph, path, "weight")}
                for path in islice(paths, 3)]
    except nx.NetworkXNoPath:
        return []


def compare(name, actual, reference, graph, start, target):
    if name == "BFS":
        return actual == reference
    if name == "Brandes":
        return actual.keys() == reference.keys() and all(
            math.isclose(actual[v], reference[v], abs_tol=1e-10) for v in graph)
    if name == "Dijkstra":
        if not reference[1]:
            return actual == (math.inf, [])
        actual = [{"cost": actual[0], "path": actual[1]}]
        reference = [{"cost": reference[0], "path": reference[1]}]
    # Equal-cost routes may appear in a different order.
    if [r["cost"] for r in actual] != [r["cost"] for r in reference]:
        return False
    seen = set()
    for record in actual:
        path = record["path"]
        if not path or path[0] != start or path[-1] != target:
            return False
        if tuple(path) in seen or not nx.is_simple_path(graph, path):
            return False
        if nx.path_weight(graph, path, "weight") != record["cost"]:
            return False
        seen.add(tuple(path))
    return True


def measure(scenario, filename):
    weighted = build_weighted_graph(scenario)
    plain = {u: [v for v, _ in links] for u, links in weighted.items()}
    graph = nx.DiGraph()
    graph.add_nodes_from(weighted)
    graph.add_weighted_edges_from((u, v, w) for u in weighted for v, w in weighted[u])
    start = scenario["entry"]
    target = "db01" if filename == "office.json" else list(weighted)[-1]
    pairs = {
        "BFS": (lambda: bfs(plain, start, verbose=False),
                lambda: nx.descendants(graph, start) | {start}),
        "Dijkstra": (lambda: dijkstra(weighted, start, target),
                     lambda: nx_one(graph, start, target)),
        "Yen": (lambda: yen_k_shortest_paths(weighted, start, target, k=3),
                lambda: nx_three(graph, start, target)),
        "Brandes": (lambda: brandes_betweenness_centrality(weighted),
                    lambda: nx.betweenness_centrality(graph, weight="weight"))
    }
    row = dict(file=filename, nodes=len(graph), edges=graph.number_of_edges(),
               start=start, target=target, reachable=nx.has_path(graph, start, target))
    for name, functions in pairs.items():
        actual, reference = (fn() for fn in functions)
        if not compare(name, actual, reference, graph, start, target):
            raise ValueError(f"{filename}: {name} mismatch: {actual} vs {reference}")
        samples = [[], []]
        for i in range(ROUNDS):
            for j in ((0, 1) if i % 2 == 0 else (1, 0)):
                begin = perf_counter_ns()
                functions[j]()
                samples[j].append((perf_counter_ns() - begin) / 1000)
        row[name] = [median(times) for times in samples]
    return row


def main():
    directory = ROOT / "scenarios"
    files = [directory / "office.json", *sorted((directory / "generated").glob("scenario_*.json"))]
    results = []
    for path in files:
        scenario = load_scenario(path)
        validate_scenario(scenario)
        results.append(measure(scenario, path.name))
    print(f"All four checks passed on {len(results)} scenarios.")
    print(f"Reachable targets: {sum(r['reachable'] for r in results)}/{len(results)}")
    print("Median time in microseconds (lower is faster)")
    print(f"{'Algorithm':<14}{'Custom':>12}{'NetworkX':>12}")
    for name in ("BFS", "Dijkstra", "Yen", "Brandes"):
        a, b = [median(r[name][i] for r in results) for i in (0, 1)]
        print(f"{name:<14}{a:12.2f}{b:12.2f}")
    output = ROOT / "reports" / "benchmark.json"
    output.parent.mkdir(exist_ok=True)
    details = dict(python=platform.python_version(), networkx=nx.__version__,
                   rounds=ROUNDS, units="microseconds", order=["custom", "networkx"],
                   results=results)
    output.write_text(json.dumps(details, indent=2), encoding="utf-8")
    print("Saved", output)


if __name__ == "__main__":
    main()
