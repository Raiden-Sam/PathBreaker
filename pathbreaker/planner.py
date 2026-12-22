from copy import deepcopy

from pathbreaker.risk import calculate_network_risk

from pathbreaker.remediation import (
    patch_host,
    rotate_credentials
)


def apply_fix(scenario, fix):

    if fix["type"] == "patch":
        return patch_host(scenario, fix["host"])

    if fix["type"] == "rotate":
        return rotate_credentials(scenario, fix["host"])

    if fix["type"] == "block":

        modified = deepcopy(scenario)

        modified["edges"] = [
            edge for edge in modified["edges"]
            if not (
                edge["source"] == fix["source"]
                and edge["target"] == fix["target"]
            )
        ]

        return modified

    raise ValueError("Unknown remediation type.")


def greedy_planner(scenario, fixes, budget):

    if budget < 0:
        raise ValueError("Budget cannot be negative.")

    if any(fix["cost"] <= 0 for fix in fixes):
        raise ValueError("Fix costs must be positive.")

    current = deepcopy(scenario)

    remaining_budget = budget
    available_fixes = list(fixes)
    selected_fixes = []

    initial = calculate_network_risk(current)

    while remaining_budget > 0:

        current_risk = calculate_network_risk(
            current
        )["total_risk"]

        best_fix = None
        best_efficiency = 0
        best_scenario = None
        best_reduction = 0

        for fix in available_fixes:

            if fix["cost"] > remaining_budget:
                continue

            candidate = apply_fix(current, fix)

            new_risk = calculate_network_risk(
                candidate
            )["total_risk"]

            reduction = current_risk - new_risk

            efficiency = reduction / fix["cost"]

            if efficiency > best_efficiency:

                best_efficiency = efficiency
                best_fix = fix
                best_scenario = candidate
                best_reduction = reduction

        if best_fix is None:
            break

        current = best_scenario

        remaining_budget -= best_fix["cost"]

        selected_fixes.append({
            "name": best_fix["name"],
            "cost": best_fix["cost"],
            "risk_reduction": best_reduction,
            "efficiency": best_efficiency
        })

        available_fixes.remove(best_fix)

    final = calculate_network_risk(current)

    return {
        "initial_risk": initial["total_risk"],
        "final_risk": final["total_risk"],
        "initial_value": initial["reachable_value"],
        "final_value": final["reachable_value"],
        "selected_fixes": selected_fixes,
        "budget_used": budget - remaining_budget,
        "remaining_budget": remaining_budget,
        "modified_scenario": current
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

    fixes = [
        {
            "name": "Patch app01",
            "type": "patch",
            "host": "app01",
            "cost": 2
        },
        {
            "name": "Rotate ad01 credentials",
            "type": "rotate",
            "host": "ad01",
            "cost": 1
        },
        {
            "name": "Block jump01 -> db01",
            "type": "block",
            "source": "jump01",
            "target": "db01",
            "cost": 1
        }
    ]

    result = greedy_planner(
        scenario,
        fixes,
        budget=3
    )

    print("\nGreedy Remediation Planner:")

    for fix in result["selected_fixes"]:

        print(f"\nFix: {fix['name']}")
        print(f"Cost: {fix['cost']}")
        print(f"Risk reduction: {fix['risk_reduction']:.4f}")
        print(f"Efficiency: {fix['efficiency']:.4f}")

    print("\nFinal Results:")

    print(f"Initial risk: {result['initial_risk']:.4f}")
    print(f"Final risk: {result['final_risk']:.4f}")
    print(f"Initial reachable value: {result['initial_value']}")
    print(f"Final reachable value: {result['final_value']}")
    print(f"Budget used: {result['budget_used']}")
    print(f"Remaining budget: {result['remaining_budget']}")

