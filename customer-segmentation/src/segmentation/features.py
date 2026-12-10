"""Cleaning and feature preparation.

The order matters and is the part of the project worth defending:

1. de-duplicate the extract on ``customer_id``;
2. coerce numeric columns and drop rows with impossible values;
3. impute the remaining gaps with medians (robust to the spend outliers);
4. winsorise spend and orders at the 1st / 99th percentile, because a handful
   of unit-error rows would otherwise dominate every distance in the model;
5. engineer behavioural ratios (value, cadence, friction);
6. ``log1p`` the right-skewed money columns, then standardise.

Raw Euclidean distance on unscaled monetary values is the classic mistake in
this kind of project: spend alone would decide every cluster boundary.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .config import CLUSTER_FEATURES, LOG_FEATURES, RAW_CATEGORICAL, RAW_NUMERIC


@dataclass
class FeatureSet:
    """Model matrix plus everything needed to read it back."""

    matrix: np.ndarray
    engineered: pd.DataFrame
    frame: pd.DataFrame          # cleaned customer table (rows aligned with matrix)
    scaler: StandardScaler
    names: list[str]
    report: dict[str, int]

    @property
    def n_rows(self) -> int:
        return len(self.matrix)

    @property
    def n_features(self) -> int:
        return len(self.names)


def _normalise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame.columns = [
        str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in frame.columns
    ]
    return frame


def clean_customers(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Return the cleaned table and an audit trail of what was removed."""
    frame = _normalise_columns(raw)
    report: dict[str, int] = {"rows_in": int(len(frame))}

    if "customer_id" not in frame.columns:
        raise ValueError("input needs a customer_id column")

    before = len(frame)
    frame = frame.drop_duplicates(subset="customer_id", keep="first")
    report["duplicate_rows"] = int(before - len(frame))

    for column in RAW_NUMERIC:
        if column not in frame.columns:
            raise ValueError(f"input is missing required column: {column}")
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    if "monetary" not in frame.columns:
        frame["monetary"] = frame["orders"] * frame["aov"]
    frame["monetary"] = pd.to_numeric(frame["monetary"], errors="coerce")

    valid = (
        (frame["orders"].fillna(1) > 0)
        & (frame["aov"].fillna(1) > 0)
        & (frame["recency_days"].fillna(0) >= 0)
        & (frame["tenure_months"].fillna(1) > 0)
        & (frame["age"].fillna(35).between(16, 105))
    )
    frame = frame[valid]
    report["invalid_rows"] = int(before - report["duplicate_rows"] - len(frame))

    missing = frame[RAW_NUMERIC].isna().sum()
    report["imputed_values"] = int(missing.sum())
    frame[RAW_NUMERIC] = frame[RAW_NUMERIC].fillna(frame[RAW_NUMERIC].median())

    for column in RAW_CATEGORICAL:
        if column not in frame.columns:
            frame[column] = "Unknown"
        frame[column] = frame[column].fillna("Unknown").astype(str)

    for column in ("aov", "orders", "monetary"):
        lower, upper = frame[column].quantile([0.01, 0.99])
        clipped = int(((frame[column] < lower) | (frame[column] > upper)).sum())
        frame[column] = frame[column].clip(lower, upper)
        report[f"{column}_clipped"] = clipped

    frame = frame.reset_index(drop=True)
    report["rows_out"] = int(len(frame))
    return frame, report


def engineer_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Add the ratios the segments are actually made of."""
    engineered = pd.DataFrame(index=frame.index)
    tenure = frame["tenure_months"].clip(lower=1)

    engineered["recency_days"] = frame["recency_days"]
    engineered["orders"] = frame["orders"]
    engineered["monetary"] = frame["monetary"]
    engineered["aov"] = frame["aov"]
    engineered["discount_share"] = frame["discount_share"].clip(0, 1)
    engineered["return_rate"] = frame["return_rate"].clip(0, 1)
    engineered["tenure_months"] = frame["tenure_months"]
    engineered["orders_per_month"] = frame["orders"] / tenure
    engineered["support_tickets"] = frame["support_tickets"]
    engineered["sessions_per_order"] = frame["sessions_per_order"].clip(lower=1)

    return engineered[CLUSTER_FEATURES]


def build_feature_set(raw: pd.DataFrame) -> FeatureSet:
    """Clean, engineer, transform and scale in one pass."""
    frame, audit = clean_customers(raw)
    engineered = engineer_features(frame)

    transformed = engineered.copy()
    for column in LOG_FEATURES:
        transformed[column] = np.log1p(transformed[column])

    scaler = StandardScaler()
    matrix = scaler.fit_transform(transformed.to_numpy(dtype=float))

    return FeatureSet(
        matrix=matrix,
        engineered=engineered,
        frame=frame,
        scaler=scaler,
        names=list(engineered.columns),
        report=audit,
    )
