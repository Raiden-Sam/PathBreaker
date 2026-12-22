from pathlib import Path

import pandas as pd

import joblib

from pathbreaker.evaluate_v2 import (
    FEATURES,
    build_model
)


def train_final_model():

    root = Path(__file__).resolve().parent.parent

    dataset_path = (
        root / "data" / "training_data_v2.csv"
    )

    df = pd.read_csv(dataset_path)

    X = df[FEATURES]
    y = df["label"]

    if X.isna().any().any():
        raise ValueError("Missing feature values.")

    if set(y.unique()) != {0, 1}:
        raise ValueError("Invalid training labels.")

    print("\nTraining PathBreaker V2 Model...")

    print(f"Training records: {len(df)}")
    print(f"Features: {len(FEATURES)}")
    print(f"Scenarios: {df['scenario_seed'].nunique()}")

    # Reuse the evaluated model pipeline
    model = build_model()

    model.fit(X, y)

    # Save the complete pipeline
    models_dir = root / "models"

    models_dir.mkdir(exist_ok=True)

    model_path = models_dir / "priority_model_v2.joblib"

    joblib.dump(
        {
            "model": model,
            "features": FEATURES,
            "version": "2.0",
            "training_records": len(df),
            "scenario_count": df["scenario_seed"].nunique()
        },
        model_path
    )

    print("\nModel training completed successfully.")
    print(f"Model saved to: {model_path}")


if __name__ == "__main__":
    train_final_model()

