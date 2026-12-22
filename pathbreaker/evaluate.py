
import random
from pathlib import Path

import pandas as pd
import joblib

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix
)

from pathbreaker.generator import generate_scenario
from pathbreaker.scenario import validate_scenario
from pathbreaker.features import extract_features
from pathbreaker.labels import generate_labels


def evaluate_models():

    root = Path(__file__).resolve().parent.parent

    rng = random.Random(2026)

    records = []

    # Generate 100 unseen synthetic scenarios
    for index in range(301, 401):

        scenario = generate_scenario(index, rng)

        validate_scenario(scenario)

        features = extract_features(scenario)
        labels = generate_labels(scenario)

        for record in features:

            record.update(labels[record["host_id"]])
            records.append(record)

    df = pd.DataFrame(records)

    y_test = df["label"]

    print("Unseen scenarios: 100")
    print(f"Testing asset records: {len(df)}")

    print("\nLabel Distribution:")
    print(y_test.value_counts().sort_index())

    # Compare both saved models
    for filename in [
        "priority_model.joblib",
        "priority_model_tuned.joblib"
    ]:

        bundle = joblib.load(
            root / "models" / filename
        )

        model = bundle["model"]

        X_test = df[bundle["features"]]

        if "threshold" in bundle:

            probabilities = model.predict_proba(
                X_test
            )[:, 1]

            predictions = (
                probabilities >= bundle["threshold"]
            ).astype(int)

        else:
            predictions = model.predict(X_test)

        print(f"\nModel: {filename}")

        print(
            f"Accuracy: "
            f"{accuracy_score(y_test, predictions):.4f}"
        )

        print(
            f"Balanced accuracy: "
            f"{balanced_accuracy_score(y_test, predictions):.4f}"
        )

        print("\nClassification Report:")

        print(classification_report(
            y_test,
            predictions,
            labels=[0, 1],
            target_names=["Normal", "High Priority"],
            zero_division=0
        ))

        print("Confusion Matrix:")
        print(confusion_matrix(
            y_test, predictions, labels=[0, 1]
        ))


if __name__ == "__main__":
    evaluate_models()

