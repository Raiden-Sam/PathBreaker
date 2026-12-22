
import csv

from pathlib import Path
from collections import Counter

from pathbreaker.scenario import (
    load_scenario,
    validate_scenario
)

from pathbreaker.features import extract_features
from pathbreaker.labels import generate_labels


def build_dataset():

    root = Path(__file__).resolve().parent.parent

    input_dir = root / "scenarios" / "generated"
    output_dir = root / "data"

    output_dir.mkdir(parents=True, exist_ok=True)

    scenario_files = sorted(
        input_dir.glob("scenario_*.json")
    )

    if not scenario_files:
        raise ValueError("No generated scenarios found.")

    records = []

    for file_path in scenario_files:

        scenario = load_scenario(file_path)
        validate_scenario(scenario)

        features = extract_features(scenario)
        labels = generate_labels(scenario)

        for record in features:

            host_id = record["host_id"]

            record.update(labels[host_id])

            records.append(record)

    # Save the combined dataset
    output_file = output_dir / "training_data.csv"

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

    print(f"Scenarios processed: {len(scenario_files)}")
    print(f"Total asset records: {len(records)}")

    print("\nLabel Distribution:")

    for label in [0, 1]:

        count = distribution[label]
        percentage = count / len(records) * 100

        print(f"Label {label}: {count} ({percentage:.2f}%)")

    print(f"\nDataset saved to: {output_file}")


if __name__ == "__main__":
    build_dataset()

