from copy import deepcopy


###### Remove Connection ######

def remove_connection(graph, source, destination):
    modified_graph = deepcopy(graph)

    modified_graph[source] = [
        (neighbor, cost)
        for neighbor, cost in modified_graph[source]
        if neighbor != destination
    ]

    return modified_graph

###### Multiple Remediations ######

def apply_remediations(graph, connections):
    modified_graph = deepcopy(graph)

    for source, destination in connections:
        modified_graph = remove_connection(
            modified_graph,
            source,
            destination
        )

    return modified_graph


###### Service Patching ######

def patch_host(scenario, host_id):
    modified_scenario = deepcopy(scenario)

    # Find the host and reset its patch age
    for node in modified_scenario["nodes"]:
        if node["id"] == host_id:
            node["patch_age_days"] = 0
            break
    else:
        raise ValueError(f"Host not found: {host_id}")

    # Remove simulated service exploitation edges
    modified_scenario["edges"] = [
        edge for edge in modified_scenario["edges"]
        if not (
            edge["target"] == host_id
            and edge["technique"] == "service_exploitation"
        )
    ]

    return modified_scenario


###### Credential Rotation ######

def rotate_credentials(scenario, host_id):
    modified_scenario = deepcopy(scenario)

    # Verify that the host exists
    if not any(
        node["id"] == host_id
        for node in modified_scenario["nodes"]
    ):
        raise ValueError(f"Host not found: {host_id}")

    # Remove simulated credential reuse edges
    modified_scenario["edges"] = [
        edge for edge in modified_scenario["edges"]
        if not (
            edge["target"] == host_id
            and edge["technique"] == "credential_reuse"
        )
    ]

    return modified_scenario

