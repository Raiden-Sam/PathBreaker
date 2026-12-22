"""Regression tests for PathBreaker's 300-seed V2 dataset and local model."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from pathbreaker.evaluate_v2 import FEATURES
from pathbreaker.explain_v2 import explain

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "asset_value", "patch_age_days", "in_degree", "out_degree", "centrality",
    "reachable", "entry_cost", "network_size", "zone", "highest_cvss",
    "exposed_service_count", "stored_admin_credentials",
}


@pytest.fixture(scope="module")
def data():
    path = ROOT / "data" / "training_data_v2.csv"
    assert path.is_file(), "Generate the V2 dataset before running these tests."
    return pd.read_csv(path)


@pytest.fixture(scope="module")
def bundle():
    # Load only the local artifact created by train_v2.
    path = ROOT / "models" / "priority_model_v2.joblib"
    assert path.is_file(), "Run python -m pathbreaker.train_v2 first."
    return joblib.load(path)


def test_training_feature_allowlist():
    # Excludes asset IDs, scenario IDs, labels and simulated outcomes.
    assert len(FEATURES) == 12
    assert set(FEATURES) == EXPECTED


def test_reference_seeds(data):
    assert set(data["scenario_seed"]) == set(range(42001, 42301))
    assert not data["scenario_seed"].isna().any()


def test_asset_keys(data):
    keys = ["scenario_seed", "host_id"]
    assert not data[keys].isna().any().any()
    assert not data.duplicated(keys).any()


def test_non_entry_counts(data):
    groups = data.groupby("scenario_seed")
    assert groups["network_size"].nunique().eq(1).all()
    assert groups.size().eq(groups["network_size"].first() - 1).all()


def test_label_distribution(data):
    # Snapshot of the reported V2 dataset. Review if the generator changes.
    assert len(data) == 3922
    assert data["label"].value_counts().to_dict() == {0: 3317, 1: 605}


def test_feature_values(data):
    assert not data[list(FEATURES)].isna().any().any()
    numeric = data[sorted(EXPECTED - {"zone"})].to_numpy(dtype=float)
    assert np.isfinite(numeric).all()
    assert data["highest_cvss"].between(0, 10).all()
    assert data["asset_value"].between(1, 10).all()
    assert data["reachable"].isin([0, 1]).all()
    assert data["stored_admin_credentials"].isin([0, 1]).all()
    assert data["zone"].str.strip().ne("").all()


def test_saved_model_metadata(data, bundle):
    assert bundle["version"] == "2.0"
    assert list(bundle["features"]) == list(FEATURES)
    assert bundle["training_records"] == len(data)
    assert bundle["scenario_count"] == data["scenario_seed"].nunique()


def test_model_probabilities(data, bundle):
    model = bundle["model"]
    assert set(model.classes_) == {0, 1}
    X = data[list(FEATURES)].sample(64, random_state=42)
    probs = model.predict_proba(X)
    assert probs.shape == (64, 2)
    assert np.isfinite(probs).all()
    assert ((probs >= 0) & (probs <= 1)).all()
    np.testing.assert_allclose(probs.sum(axis=1), 1, atol=1e-7)


def test_model_explanations(data, bundle):
    model = bundle["model"]
    X = data[list(FEATURES)].iloc[:3].copy()
    positive = list(model.classes_).index(1)
    expected = model.predict_proba(X)[:, positive]
    scores, contributions = explain(model, X)
    assert contributions.shape == X.shape
    np.testing.assert_allclose(scores, expected, atol=1e-7)
    np.testing.assert_allclose(expected.mean() + contributions.sum(axis=1),
                               expected, atol=1e-7)


def test_known_explanation():
    # An independent example catches wrong signs or swapped contributions.
    class LinearScore:
        classes_ = [0, 1]

        def predict_proba(self, X):
            p = 0.1 + 0.6 * X["a"] + 0.2 * X["b"]
            return np.column_stack([1 - p, p])

    X = pd.DataFrame({"a": [0, 1], "b": [1, 0], "constant": [5, 5]})
    scores, values = explain(LinearScore(), X)
    np.testing.assert_allclose(scores, [0.3, 0.7])
    np.testing.assert_allclose(values, [[-0.3, 0.1, 0], [0.3, -0.1, 0]], atol=1e-10)
