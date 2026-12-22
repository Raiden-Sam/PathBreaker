from pathbreaker.algorithms import dijkstra
from pathbreaker.scenario import build_weighted_graph


def calculate_path_risk(asset_value, path_cost):

    if path_cost < 0:
        raise ValueError("Path cost cannot be negative.")

    if not 1 <= asset_value <= 10:
        raise ValueError("Asset value must be between 1 and 10.")

    if path_cost == float("inf"):
        return 0.0

    return asset_value / (1 + path_cost)


def calculate_network_risk(scenario):

    graph = build_weighted_graph(scenario)

    entry = scenario["entry"]

    total_risk = 0.0
    reachable_value = 0
    asset_risks = {}

    for node in scenario["nodes"]:

        host_id = node["id"]

        if host_id == entry:
            continue

        cost, path = dijkstra(
            graph,
            entry,
            host_id
        )

        risk = calculate_path_risk(
            node["value"],
            cost
        )

        if cost != float("inf"):
            reachable_value += node["value"]

        asset_risks[host_id] = {
            "asset_value": node["value"],
            "minimum_cost": cost,
            "risk_score": risk,
            "path": path
        }

        total_risk += risk

    return {
        "total_risk": total_risk,
        "reachable_value": reachable_value,
        "asset_risks": asset_risks
    }

if __name__ == "__main__":

    from pathlib import Path
    from pathbreaker.scenario import (
        load_scenario,
        validate_scenario
    )

    path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )

    scenario = load_scenario(path)
    validate_scenario(scenario)

    result = calculate_network_risk(scenario)

    print("\nNetwork Risk Assessment:")

    for host, data in result["asset_risks"].items():

        print(
            f"{host} | "
            f"Value: {data['asset_value']} | "
            f"Cost: {data['minimum_cost']} | "
            f"Risk: {data['risk_score']:.4f}"
        )

    print(
        f"\nTotal network risk: "
        f"{result['total_risk']:.4f}"
    )

    print(
        f"Reachable asset value: "
        f"{result['reachable_value']}"
    )

    