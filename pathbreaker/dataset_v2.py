import csv

from pathlib import Path
from collections import Counter

from pathbreaker.scenario import load_scenario
from pathbreaker.features_v2 import extract_enhanced_features
from pathbreaker.labels import generate_labels


def build_enhanced_dataset():

    root = Path(__file__).resolve().parent.parent

    input_dir = root / "scenarios" / "generated_v2"
    output_dir = root / "data"

    output_dir.mkdir(parents=True, exist_ok=True)

    scenario_files = sorted(
        input_dir.glob("scenario_*.json")
    )

    if not scenario_files:
        raise ValueError("No enhanced scenarios found.")

    records = []
    seeds = set()

    for file_path in scenario_files:

        scenario = load_scenario(file_path)

        seed = scenario["seed"]

        if seed in seeds:
            raise ValueError(f"Duplicate seed: {seed}")

        seeds.add(seed)

        # Extract enhanced features
        features = extract_enhanced_features(scenario)

        # Generate simulation-based labels
        labels = generate_labels(scenario)

        # Combine features and labels
        for record in features:

            host_id = record["host_id"]

            record.update(labels[host_id])

            records.append(record)

    if not records:
        raise ValueError("No asset records extracted.")

    # Save the enhanced dataset
    output_file = output_dir / "training_data_v2.csv"

    with open(
        output_file,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(records[0].keys())
        )

        writer.writeheader()
        writer.writerows(records)

    # Calculate label distribution
    distribution = Counter(
        record["label"] for record in records
    )

    # Calculate average synthetic CVSS score
    average_cvss = sum(
        record["highest_cvss"]
        for record in records
    ) / len(records)

    # Display dataset statistics
    print("\nEnhanced Dataset Summary:")

    print(f"Scenarios processed: {len(scenario_files)}")
    print(f"Unique seeds: {len(seeds)}")
    print(f"Total asset records: {len(records)}")
    print(f"Total columns: {len(records[0])}")
    print(f"Average CVSS: {average_cvss:.2f}")

    print("\nLabel Distribution:")

    for label in [0, 1]:

        count = distribution[label]
        percentage = count / len(records) * 100

        print(
            f"Label {label}: "
            f"{count} ({percentage:.2f}%)"
        )

    print("\nZone Distribution:")

    zones = Counter(
        record["zone"] for record in records
    )

    for zone, count in sorted(zones.items()):
        print(f"{zone}: {count}")

    print(f"\nDataset saved to: {output_file}")


if __name__ == "__main__":
    build_enhanced_dataset()

