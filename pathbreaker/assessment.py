from pathbreaker.algorithms import (
    bfs,
    dijkstra,
    yen_k_shortest_paths
)


###### Network Security Assessment ######

def assess_network(graph, entry, target):

    # Convert weighted graph into unweighted graph
    unweighted_graph = {
        node: [neighbor for neighbor, cost in neighbors]
        for node, neighbors in graph.items()
    }

    # Calculate reachable hosts
    reachable = bfs(unweighted_graph, entry, verbose=False)

    total_hosts = len(graph)
    reachable_hosts = len(reachable)

    # Calculate network exposure
    exposure = (reachable_hosts / total_hosts) * 100

    # Calculate minimum attack effort
    cost, shortest_path = dijkstra(graph, entry, target)

    # Calculate alternative attack paths
    paths = yen_k_shortest_paths(graph, entry, target, k=3)

    # Return assessment results
    return {
        "total_hosts": total_hosts,
        "reachable_hosts": reachable_hosts,
        "exposure": exposure,
        "minimum_cost": cost,
        "shortest_path": shortest_path,
        "discovered_paths": len(paths),
        "target_reachable": cost != float("inf")
    }

###### Security Assessment Comparison ######

def compare_assessments(before, after):

    hosts_reduction = (
        before["reachable_hosts"] - after["reachable_hosts"]
    )

    exposure_reduction = (
        before["exposure"] - after["exposure"]
    )

    paths_reduction = (
        before["discovered_paths"] - after["discovered_paths"]
    )

    target_protected = (
        before["target_reachable"]
        and not after["target_reachable"]
    )

    return {
        "hosts_reduction": hosts_reduction,
        "exposure_reduction": exposure_reduction,
        "paths_reduction": paths_reduction,
        "target_protected": target_protected
    }
