
import json

from pathbreaker.algorithms import (
    bfs,
    dijkstra,
    yen_k_shortest_paths,
    brandes_betweenness_centrality,
    minimum_cut
)


from pathbreaker.remediation import ( 
    remove_connection,
    apply_remediations,
    patch_host,
    rotate_credentials
)

from pathbreaker.assessment import(
     assess_network,
     compare_assessments
)

from pathbreaker.scenario import (
    build_weighted_graph,
    validate_scenario
)

from pathbreaker.prediction import predict_priorities

from pathbreaker.labels import generate_labels


# Load the scenario
with open("scenarios/office.json", "r") as file:
    scenario = json.load(file)


# Validate the scenario
validate_scenario(scenario)

print("Scenario validation: PASSED\n")


# Build the graph from the scenario edges
graph = {}
weighted_graph = {}

for node in scenario["nodes"]:
    weighted_graph[node["id"]] = []

for node in scenario["nodes"]:
    graph[node["id"]] = []

for edge in scenario["edges"]:
    graph[edge["source"]].append(edge["target"])

    weighted_graph[edge["source"]].append(
    (edge["target"], edge["cost"])
)


# Get the starting point
entry = scenario["entry"]


# Run BFS
print("Reachable nodes:")
result = bfs(graph, entry)

print("\nFinal result:")
print(result)

print("\nDijkstra Results:")

cost, path = dijkstra(
    weighted_graph,
    entry,
    "db01"
)

print("Shortest path:", path)
print("Total cost:", cost)

print("\nAlternative Paths:")

paths = yen_k_shortest_paths(weighted_graph, entry, "db01", k=3)

for index, result in enumerate(paths, start=1):
    print(f"Path {index}: {' -> '.join(result['path'])}")
    print(f"Cost: {result['cost']}")

print("\nBetweenness Centrality Results:")

centrality = brandes_betweenness_centrality(weighted_graph)

ranked_nodes = sorted(
    centrality.items(),
    key=lambda item: item[1],
    reverse=True
)

for node, score in ranked_nodes:
    print(f"{node}: {score:.4f}")


print("\nMinimum Cut Results:")

cut_value, cut_edges = minimum_cut(
    weighted_graph,
    entry,
    "db01"
)

print(f"Minimum connections to remove: {cut_value}")

print("Recommended connections to remove:")

for source, destination in cut_edges:
    print(f"{source} -> {destination}")


print("\nRemediation Simulation:")

print("Removing connection: app01 -> db01")

modified_graph = remove_connection(
    weighted_graph,
    "app01",
    "db01"
)

before_cost, before_path = dijkstra(
    weighted_graph, entry, "db01"
)

after_cost, after_path = dijkstra(
    modified_graph, entry, "db01"
)

print("\nBefore Remediation:")
print(f"Shortest path: {before_path}")
print(f"Total cost: {before_cost}")

print("\nAfter Remediation:")
print(f"Shortest path: {after_path}")
print(f"Total cost: {after_cost}")

###### Automatic Remediation Simulation ######

print("\nAutomatic Remediation Simulation:")

remediated_graph = apply_remediations(
    weighted_graph,
    cut_edges
)

final_cost, final_path = dijkstra(
    remediated_graph,
    entry,
    "db01"
)

print("Applied remediations:")

for source, destination in cut_edges:
    print(f"Removed: {source} -> {destination}")

print(f"\nShortest path: {final_path}")
print(f"Total cost: {final_cost}")

if final_cost == float("inf"):
    print("Target status: Unreachable")
else:
    print("Target status: Reachable")

###### Security Assessment Report ######

print("\nSecurity Assessment Report:")

before_assessment = assess_network(
    weighted_graph,
    entry,
    "db01"
)

after_assessment = assess_network(
    remediated_graph,
    entry,
    "db01"
)

print("\nBefore Remediation:")

for metric, value in before_assessment.items():
    print(f"{metric}: {value}")

print("\nAfter Remediation:")

for metric, value in after_assessment.items():
    print(f"{metric}: {value}")


###### Security Improvement Summary ######

print("\nSecurity Improvement Summary:")

improvements = compare_assessments(
    before_assessment,
    after_assessment
)

for metric, value in improvements.items():
    print(f"{metric}: {value}")


###### Service Patching Simulation ######

print("\nService Patching Simulation:")

patched_scenario = patch_host(scenario, "app01")

patched_graph = build_weighted_graph(patched_scenario)

patched_assessment = assess_network(
    patched_graph,
    entry,
    "db01"
)

print("\nAssessment After Patching app01:")

for metric, value in patched_assessment.items():
    print(f"{metric}: {value}")

patch_improvements = compare_assessments(
    before_assessment,
    patched_assessment
)

print("\nPatching Improvement Summary:")

for metric, value in patch_improvements.items():
    print(f"{metric}: {value}")


###### Credential Rotation Simulation ######

print("\nCredential Rotation Simulation:")

rotated_scenario = rotate_credentials(scenario, "ad01")

rotated_graph = build_weighted_graph(rotated_scenario)

rotated_assessment = assess_network(
    rotated_graph,
    entry,
    "db01"
)

print("\nAssessment After Rotating ad01 Credentials:")

for metric, value in rotated_assessment.items():
    print(f"{metric}: {value}")

rotation_improvements = compare_assessments(
    before_assessment,
    rotated_assessment
)

print("\nCredential Rotation Improvement Summary:")

for metric, value in rotation_improvements.items():
    print(f"{metric}: {value}")


###### Combined Remediation Simulation ######

print("\nCombined Remediation Simulation:")

# Apply service patching
combined_scenario = patch_host(scenario, "app01")

# Apply credential rotation to the patched scenario
combined_scenario = rotate_credentials(
    combined_scenario,
    "ad01"
)

# Rebuild the graph
combined_graph = build_weighted_graph(combined_scenario)

# Assess the modified network
combined_assessment = assess_network(
    combined_graph,
    entry,
    "db01"
)

print("\nAssessment After Combined Remediation:")

for metric, value in combined_assessment.items():
    print(f"{metric}: {value}")

combined_improvements = compare_assessments(
    before_assessment,
    combined_assessment
)

print("\nCombined Remediation Improvement Summary:")

for metric, value in combined_improvements.items():
    print(f"{metric}: {value}")


###### ML Asset Prioritization ######

print("\nML Asset Prioritization:")

predictions = predict_priorities(scenario)

# Exact simulation results for comparison
actual_labels = generate_labels(scenario)

for result in predictions:

    host = result["host_id"]
    actual = actual_labels[host]

    print(
        f"{host} | "
        f"Priority: {result['priority']} | "
        f"ML Score: {result['priority_score']:.2%} | "
        f"Simulated Impact: {actual['impact_score']:.2f}%"
    )