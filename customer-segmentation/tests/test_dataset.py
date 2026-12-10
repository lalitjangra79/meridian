"""The generator must be deterministic and produce a realistically messy table."""

from __future__ import annotations

import numpy as np
import pandas as pd

from segmentation.config import RAW_NUMERIC
from segmentation.dataset import ARCHETYPES, generate_customers


def test_shapes_and_columns():
    customers, truth = generate_customers(n=600, seed=3)

    assert len(customers) >= 600
    assert {"customer_id", "monetary", *RAW_NUMERIC} <= set(customers.columns)
    # The extract carries duplicated rows on purpose, but only 600 real ids.
    assert customers["customer_id"].nunique() == 600
    assert len(truth) >= 600
    assert set(truth.columns) == {"customer_id", "archetype"}


def test_deterministic():
    first, first_truth = generate_customers(n=300, seed=11)
    second, second_truth = generate_customers(n=300, seed=11)
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(first_truth, second_truth)

    other, _ = generate_customers(n=300, seed=12)
    assert not first["aov"].equals(other["aov"])


def test_archetype_mix_and_monetary():
    customers, _ = generate_customers(n=1200, seed=5)
    clean = customers[(customers["orders"] > 0) & (customers["aov"] > 0)].drop_duplicates("customer_id")

    assert np.isclose(np.sum([a.share for a in ARCHETYPES]), 1.0)
    assert clean["monetary"].min() > 0
    assert clean["monetary"].median() > 0


def test_injected_mess_is_present():
    customers, _ = generate_customers(n=900, seed=7)

    assert customers.isna().any().any(), "generator should inject missing values"
    assert customers["customer_id"].duplicated().any(), "generator should inject duplicate rows"
    assert (customers["orders"] < 0).any(), "generator should inject impossible orders"
    assert customers["aov"].max() > 1000, "generator should inject spend outliers"
