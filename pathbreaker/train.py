
from pathlib import Path

import pandas as pd
import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.dummy import DummyClassifier

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix
)


FEATURES = [
    "asset_value",
    "patch_age_days",
    "in_degree",
    "out_degree",
    "centrality",
    "reachable",
    "entry_cost",
    "network_size"
]


def train_model():

    root = Path(__file__).resolve().parent.parent

    dataset_path = root / "data" / "training_data.csv"

    df = pd.read_csv(dataset_path)

    # Separate features, labels and scenario groups
    X = df[FEATURES]
    y = df["label"]
    groups = df["scenario_name"]

    # Split by network scenario
    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=0.20,
        random_state=42
    )

    train_indices, test_indices = next(
        splitter.split(X, y, groups)
    )

    X_train = X.iloc[train_indices]
    X_test = X.iloc[test_indices]

    y_train = y.iloc[train_indices]
    y_test = y.iloc[test_indices]

    print(f"Training records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    print(
        f"Training scenarios: "
        f"{groups.iloc[train_indices].nunique()}"
    )

    print(
        f"Testing scenarios: "
        f"{groups.iloc[test_indices].nunique()}"
    )

    # Create the Random Forest model
    model = RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    # Train the model
    model.fit(X_train, y_train)

    # Generate predictions
    threshold = 0.40

    probabilities = model.predict_proba(X_test)[:, 1]

    predictions = (probabilities >= threshold).astype(int)

    # Evaluate the model
    print("\nModel Evaluation:")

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

    # Compare against a simple baseline
    baseline = DummyClassifier(
        strategy="most_frequent"
    )

    baseline.fit(X_train, y_train)

    baseline_predictions = baseline.predict(X_test)

    print(
        f"\nBaseline accuracy: "
        f"{accuracy_score(y_test, baseline_predictions):.4f}"
    )

    # Save the trained model
    models_dir = root / "models"
    models_dir.mkdir(exist_ok=True)

    model_path = models_dir / "priority_model_tuned.joblib"

    joblib.dump({
       "model": model,
       "features": FEATURES,
       "threshold": threshold
    }, model_path)

    print(f"\nModel saved to: {model_path}")


if __name__ == "__main__":
    train_model()

