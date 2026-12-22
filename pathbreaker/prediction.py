
from pathlib import Path

import pandas as pd
import joblib

from pathbreaker.features import extract_features
from pathbreaker.scenario import validate_scenario


def predict_priorities(scenario):

    validate_scenario(scenario)

    root = Path(__file__).resolve().parent.parent

    model_path = (
        root / "models" / "priority_model_tuned.joblib"
    )

    bundle = joblib.load(model_path)

    model = bundle["model"]
    feature_names = bundle["features"]
    threshold = bundle["threshold"]

    # Extract features from the new scenario
    records = extract_features(scenario)

    if not records:
        return []

    df = pd.DataFrame(records)

    X = df[feature_names]

    # Predict high-priority scores
    probabilities = model.predict_proba(X)[:, 1]

    results = []

    for record, probability in zip(
        records, probabilities
    ):

        priority = (
            "HIGH"
            if probability >= threshold
            else "NORMAL"
        )

        results.append({
            "host_id": record["host_id"],
            "priority": priority,
            "priority_score": float(probability)
        })

    # Rank assets from highest to lowest score
    results.sort(
        key=lambda item: item["priority_score"],
        reverse=True
    )

    return results

