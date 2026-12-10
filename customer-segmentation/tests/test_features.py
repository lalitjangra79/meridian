"""Cleaning and preprocessing must be idempotent, finite and audit-friendly."""

from __future__ import annotations

import numpy as np

from segmentation.dataset import generate_customers
from segmentation.features import build_feature_set, clean_customers


def _fixture():
    customers, _ = generate_customers(n=700, seed=21)
    return customers


def test_cleaning_removes_duplicates_and_invalid_rows():
    raw = _fixture()
    clean, audit = clean_customers(raw)

    assert audit["rows_in"] == len(raw)
    assert audit["duplicate_rows"] > 0
    assert audit["invalid_rows"] > 0
    assert audit["rows_out"] == len(clean) == audit["rows_in"] - audit["duplicate_rows"] - audit["invalid_rows"]
    assert clean["customer_id"].is_unique
    assert (clean["orders"] > 0).all()
    assert (clean["aov"] > 0).all()
    assert (clean["recency_days"] >= 0).all()


def test_no_missing_values_after_cleaning():
    clean, _ = clean_customers(_fixture())
    assert not clean.select_dtypes(include="number").isna().any().any()
    assert not clean[["gender", "region", "channel"]].isna().any().any()


def test_winsorising_caps_outliers():
    clean, _ = clean_customers(_fixture())
    assert clean["aov"].max() < 2600


def test_feature_matrix_is_finite_and_standardised():
    features = build_feature_set(_fixture())
    X = features.matrix

    assert X.shape == (features.n_rows, features.n_features)
    assert np.isfinite(X).all()
    assert np.allclose(X.mean(axis=0), 0.0, atol=1e-8)
    assert np.allclose(X.std(axis=0), 1.0, atol=1e-8)
    assert features.names == list(features.engineered.columns)
    assert (features.engineered["orders_per_month"] > 0).all()


def test_missing_required_column_is_rejected():
    raw = _fixture().drop(columns=["aov"])
    try:
        clean_customers(raw)
    except ValueError as error:
        assert "aov" in str(error)
    else:  # pragma: no cover
        raise AssertionError("expected a ValueError for a missing required column")
