
from pathlib import Path

import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score
)

from pathbreaker.train import FEATURES


def tune_model():

    root = Path(__file__).resolve().parent.parent

    df = pd.read_csv(
        root / "data" / "training_data.csv"
    )

    # Preserve the original test scenarios
    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.20,
        random_state=42
    )

    train_indices, test_indices = next(
        splitter.split(
            df,
            df["label"],
            df["scenario_name"]
        )
    )

    training_data = df.iloc[train_indices]

    # Split training scenarios into training and validation
    validation_splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.25,
        random_state=7
    )

    fit_indices, val_indices = next(
        validation_splitter.split(
            training_data,
            training_data["label"],
            training_data["scenario_name"]
        )
    )

    fit_data = training_data.iloc[fit_indices]
    val_data = training_data.iloc[val_indices]

    X_train = fit_data[FEATURES]
    y_train = fit_data["label"]

    X_val = val_data[FEATURES]
    y_val = val_data["label"]

    model = RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_val)[:, 1]

    best_threshold = 0.5
    best_f1 = -1

    print("Threshold Evaluation:\n")

    for threshold in [
        0.20, 0.25, 0.30, 0.35,
        0.40, 0.45, 0.50, 0.55,
        0.60, 0.65, 0.70
    ]:

        predictions = (
            probabilities >= threshold
        ).astype(int)

        precision = precision_score(
            y_val, predictions, zero_division=0
        )

        recall = recall_score(
            y_val, predictions, zero_division=0
        )

        f1 = f1_score(
            y_val, predictions, zero_division=0
        )

        print(
            f"Threshold: {threshold:.2f} | "
            f"Precision: {precision:.4f} | "
            f"Recall: {recall:.4f} | "
            f"F1: {f1:.4f}"
        )

        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold

    print(f"\nBest threshold: {best_threshold:.2f}")
    print(f"Best validation F1: {best_f1:.4f}")


if __name__ == "__main__":
    tune_model()

