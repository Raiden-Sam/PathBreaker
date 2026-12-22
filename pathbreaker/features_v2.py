from pathlib import Path

from pathbreaker.features import extract_features
from pathbreaker.scenario import (
    load_scenario,
    validate_scenario
)


def extract_enhanced_features(scenario):

    validate_scenario(scenario)

    # Extract the original eight features
    records = extract_features(scenario)

    # Create a host lookup dictionary
    nodes = {
        node["id"]: node
        for node in scenario["nodes"]
    }

    for record in records:

        host_id = record["host_id"]
        node = nodes[host_id]

        # Additional ML features
        record["zone"] = node["zone"]

        record["highest_cvss"] = node["highest_cvss"]

        record["exposed_service_count"] = len(
            node["exposed_services"]
        )

        record["stored_admin_credentials"] = int(
            node["stored_admin_credentials"]
        )

        # Metadata for reproducibility
        record["scenario_seed"] = scenario["seed"]

    return records


if __name__ == "__main__":

    root = Path(__file__).resolve().parent.parent

    scenario_path = (
        root
        / "scenarios"
        / "generated_v2"
        / "scenario_001.json"
    )

    scenario = load_scenario(scenario_path)

    features = extract_enhanced_features(scenario)

    print("\nEnhanced Feature Extraction:")

    for record in features:

        print(f"\nHost: {record['host_id']}")

        for key, value in record.items():
            print(f"  {key}: {value}")

    print(f"\nTotal extracted records: {len(features)}")

