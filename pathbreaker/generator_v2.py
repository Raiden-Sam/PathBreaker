import random
import json

from pathlib import Path

from pathbreaker.generator import generate_scenario
from pathbreaker.scenario import validate_scenario


def generate_enhanced_scenario(index, seed):

    rng = random.Random(seed)

    scenario = generate_scenario(index, rng)

    scenario["seed"] = seed

    for node in scenario["nodes"]:

        # Generate synthetic vulnerability severity
        vulnerability_count = rng.randint(0, 4)

        cvss_scores = [
            round(rng.uniform(0.1, 10.0), 1)
            for _ in range(vulnerability_count)
        ]

        node["highest_cvss"] = max(
            cvss_scores,
            default=0.0
        )

        # Simulate exposed services
        exposure_probability = (
            0.85 if node["zone"] == "DMZ" else 0.35
        )

        node["exposed_services"] = [
            service
            for service in node["services"]
            if rng.random() < exposure_probability
        ]

        # Simulate stored administrator credentials
        credential_probability = (
            0.60 if node["zone"] == "Admin" else 0.20
        )

        node["stored_admin_credentials"] = (
            rng.random() < credential_probability
        )

    validate_scenario(scenario)

    return scenario


def generate_enhanced_dataset(count=300, base_seed=42000):

    root = Path(__file__).resolve().parent.parent

    output_dir = root / "scenarios" / "generated_v2"

    output_dir.mkdir(parents=True, exist_ok=True)

    total_hosts = 0

    for index in range(1, count + 1):

        seed = base_seed + index

        scenario = generate_enhanced_scenario(
            index,
            seed
        )

        total_hosts += len(scenario["nodes"])

        file_path = (
            output_dir / f"scenario_{index:03d}.json"
        )

        with open(
            file_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(scenario, file, indent=4)

    print(f"Generated scenarios: {count}")
    print(f"Total hosts: {total_hosts}")
    print(f"Seed range: {base_seed + 1} - {base_seed + count}")
    print(f"Saved to: {output_dir}")


if __name__ == "__main__":
    generate_enhanced_dataset()

