"""Run python -m pathbreaker.evaluate_v2 from the project root."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
FEATURES = [
    "asset_value", "patch_age_days", "in_degree", "out_degree",
    "centrality", "reachable", "entry_cost", "network_size",
    "zone", "highest_cvss", "exposed_service_count", "stored_admin_credentials"
]


def precision_at_5(frame, score):
    """Expected precision under uniform tie-breaking at the fifth position."""
    if len(frame) < 5:
        raise ValueError("Precision@5 needs at least five candidate assets.")
    cutoff = frame[score].nlargest(5).iloc[-1]
    above = frame[score] > cutoff
    tied = frame[score] == cutoff
    hits = frame.loc[above, "label"].sum()
    hits += (5 - above.sum()) * frame.loc[tied, "label"].mean()
    return hits / 5


def build_model():
    # Fit zone encoding only on the training scenarios of each fold.
    encoder = ColumnTransformer(
        [("zone", OneHotEncoder(handle_unknown="ignore"), ["zone"])],
        remainder="passthrough"
    )
    return make_pipeline(encoder, RandomForestClassifier(
        n_estimators=200, class_weight="balanced", random_state=42, n_jobs=-1
    ))


def evaluate(df):
    groups = df["scenario_seed"]
    X = df[FEATURES]
    y = df["label"]
    if df[FEATURES + ["scenario_seed", "host_id", "label"]].isna().any().any():
        raise ValueError("Missing input fields, labels or identifiers.")
    if df.duplicated(["scenario_seed", "host_id"]).any():
        raise ValueError("Duplicate asset within a scenario.")
    if not y.isin([0, 1]).all() or not df["highest_cvss"].between(0, 10).all():
        raise ValueError("Invalid label or CVSS score.")
    if groups.nunique() < 5 or groups.value_counts().min() < 5:
        raise ValueError("Need at least five scenarios with five or more assets each.")

    rows = []
    folds = GroupKFold(n_splits=5)
    for fold, (train, test) in enumerate(folds.split(X, y, groups), 1):
        if set(groups.iloc[train]) & set(groups.iloc[test]):
            raise RuntimeError("Scenario overlap between training and test.")
        if y.iloc[train].nunique() != 2:
            raise ValueError("A training fold is missing a label class.")
        model = build_model()
        model.fit(X.iloc[train], y.iloc[train])
        held = df.iloc[test].copy()
        held["ml_score"] = model.predict_proba(X.iloc[test])[:, 1]

        for seed, assets in held.groupby("scenario_seed"):
            positives = int(assets["label"].sum())
            rows.append({
                "scenario_seed": int(seed), "fold": fold,
                "assets": len(assets), "positives": positives,
                "ml": precision_at_5(assets, "ml_score"),
                "cvss": precision_at_5(assets, "highest_cvss"),
                "ceiling": min(positives, 5) / 5,
            })

    results = pd.DataFrame(rows)
    if len(results) != groups.nunique() or results.scenario_seed.duplicated().any():
        raise RuntimeError("Expected exactly one result per scenario.")
    if (results[["ml", "cvss"]].max(axis=1) > results.ceiling + 1e-10).any():
        raise RuntimeError("Score exceeds the possible maximum.")
    return results


def main():
    df = pd.read_csv(ROOT / "data" / "training_data_v2.csv")
    results = evaluate(df)
    print("Precision@5 by held-out fold")
    print(results.groupby("fold").agg(
        scenarios=("scenario_seed", "size"), ML=("ml", "mean"),
        CVSS=("cvss", "mean"), ceiling=("ceiling", "mean")
    ).round(4).to_string())
    print(f"\nScenarios evaluated: {len(results)}")
    print(f"No positive labels: {(results.positives == 0).sum()}")
    print(f"ML Precision@5: {results.ml.mean():.2%}")
    print(f"CVSS Precision@5: {results.cvss.mean():.2%}")
    print(f"Difference: {100 * (results.ml - results.cvss).mean():+.2f} percentage points")
    print(f"Best possible mean Precision@5: {results.ceiling.mean():.2%}")
    output = ROOT / "reports" / "precision_at_5_v2.csv"
    output.parent.mkdir(exist_ok=True)
    results.to_csv(output, index=False)
    print("Saved", output)


if __name__ == "__main__":
    main()
