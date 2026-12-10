"""A reproducible synthetic customer base.

No public dataset ships with this project, so it generates one: 2,400 retail
customers drawn from six latent buying behaviours (the *archetypes*), with
realistic overlap, then deliberately dirtied — missing values, duplicate rows,
impossible values and spend outliers — so the cleaning step has real work to do.

The archetypes are the ground truth. They are written to a separate file and
never used as a feature: the clustering has to find them on its own, and
`evaluate.adjusted_rand` measures how well it did. That makes the project
honest — a benchmark with a known answer — while remaining a genuinely
unsupervised exercise.

Pass your own CSV to `run_pipeline` to skip generation entirely; it only needs
the columns listed in `RAW_NUMERIC` plus `customer_id`.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import ARCHETYPE_CSV, N_CUSTOMERS, RAW_CSV, RANDOM_STATE


@dataclass(frozen=True)
class Archetype:
    """One latent buying behaviour, with plausible ranges per attribute."""

    key: str
    label: str
    share: float
    tenure: tuple[float, float]
    recency: tuple[float, float]
    orders: tuple[float, float]
    aov: tuple[float, float]
    discount: tuple[float, float]
    returns: tuple[float, float]
    sessions: tuple[float, float]
    tickets: tuple[float, float]
    age: tuple[float, float]


ARCHETYPES: tuple[Archetype, ...] = (
    Archetype(
        key="champion",
        label="Champions",
        share=0.12,
        tenure=(30, 72),
        recency=(2, 18),
        orders=(14, 42),
        aov=(95, 230),
        discount=(0.02, 0.16),
        returns=(0.01, 0.06),
        sessions=(1.4, 3.0),
        tickets=(0, 2),
        age=(30, 58),
    ),
    Archetype(
        key="loyal",
        label="Loyal regulars",
        share=0.22,
        tenure=(18, 60),
        recency=(10, 40),
        orders=(6, 18),
        aov=(55, 130),
        discount=(0.10, 0.30),
        returns=(0.02, 0.10),
        sessions=(2.0, 4.5),
        tickets=(0, 2),
        age=(28, 62),
    ),
    Archetype(
        key="new",
        label="New & promising",
        share=0.16,
        tenure=(1, 7),
        recency=(1, 25),
        orders=(1, 3),
        aov=(45, 120),
        discount=(0.12, 0.35),
        returns=(0.00, 0.08),
        sessions=(2.0, 6.0),
        tickets=(0, 1),
        age=(22, 46),
    ),
    Archetype(
        key="at_risk",
        label="At-risk high value",
        share=0.17,
        tenure=(24, 72),
        recency=(85, 220),
        orders=(6, 20),
        aov=(75, 190),
        discount=(0.08, 0.24),
        returns=(0.05, 0.18),
        sessions=(2.5, 6.0),
        tickets=(1, 4),
        age=(32, 65),
    ),
    Archetype(
        key="hibernating",
        label="Hibernating",
        share=0.21,
        tenure=(10, 60),
        recency=(150, 400),
        orders=(1, 5),
        aov=(28, 80),
        discount=(0.18, 0.45),
        returns=(0.03, 0.15),
        sessions=(3.0, 8.0),
        tickets=(0, 2),
        age=(25, 70),
    ),
    Archetype(
        key="bargain",
        label="Discount seekers",
        share=0.12,
        tenure=(6, 40),
        recency=(20, 90),
        orders=(4, 12),
        aov=(22, 58),
        discount=(0.40, 0.72),
        returns=(0.08, 0.22),
        sessions=(3.5, 8.0),
        tickets=(0, 2),
        age=(20, 40),
    ),
)

CHANNELS = ("Web", "Mobile app", "Marketplace", "Store")
CHANNEL_P = (0.34, 0.30, 0.24, 0.12)
REGIONS = ("North", "South", "East", "West", "Central")
GENDERS = ("Female", "Male", "Non-binary")


def _triangular(rng: np.random.Generator, bounds: tuple[float, float], size: int) -> np.ndarray:
    """Sample inside a range with the mass near the middle (a soft prior)."""
    lo, hi = bounds
    return rng.triangular(lo, lo + (hi - lo) * 0.55, hi, size=size)


def _allocate(counts: np.ndarray, total: int) -> np.ndarray:
    """Round archetype shares to integers that add up to exactly `total`."""
    scaled = counts / counts.sum() * total
    allocation = np.floor(scaled).astype(int)
    remainder = total - allocation.sum()
    if remainder:
        order = np.argsort(-(scaled - allocation))
        allocation[order[:remainder]] += 1
    return allocation


def _drift(customers: pd.DataFrame, rng: np.random.Generator, share: float = 0.18) -> pd.DataFrame:
    """Let some customers behave partly like a different archetype.

    Real bases are not clean draws from a generative process: people migrate,
    a gift purchase lands in the wrong cohort, a promo changes one quarter's
    behaviour. Without this the latent groups are trivially separable and every
    algorithm scores near-perfectly, which teaches nothing about clustering.
    About 18% of customers get their recency and discount behaviour resampled
    from the whole base, and their basket scaled by a wide random factor.
    """
    customers = customers.copy()
    rows = rng.choice(customers.index, size=int(len(customers) * share), replace=False)

    customers.loc[rows, "recency_days"] = np.round(
        rng.choice(customers["recency_days"].to_numpy(), size=len(rows))
    ).astype(int)
    customers.loc[rows, "discount_share"] = np.round(
        rng.choice(customers["discount_share"].to_numpy(), size=len(rows)), 3
    )
    factor = rng.uniform(0.55, 1.85, size=len(rows))
    customers.loc[rows, "aov"] = np.round(customers.loc[rows, "aov"].to_numpy() * factor, 2)
    customers["monetary"] = (customers["orders"] * customers["aov"]).round(2)
    return customers


def generate_customers(n: int = N_CUSTOMERS, seed: int = RANDOM_STATE) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return ``(customers, archetypes)``.

    ``customers`` is the dirty, model-ready table; ``archetypes`` maps
    ``customer_id -> archetype`` and exists only for benchmarking.
    """
    rng = np.random.default_rng(seed)
    sizes = _allocate(np.array([a.share for a in ARCHETYPES]), n)

    frames: list[pd.DataFrame] = []
    for archetype, size in zip(ARCHETYPES, sizes, strict=True):
        frames.append(
            pd.DataFrame(
                {
                    "age": np.round(_triangular(rng, archetype.age, size)).astype(int),
                    "tenure_months": np.round(_triangular(rng, archetype.tenure, size)).astype(int).clip(1),
                    "recency_days": np.round(_triangular(rng, archetype.recency, size)).astype(int).clip(0),
                    "orders": np.round(_triangular(rng, archetype.orders, size)).astype(int).clip(1),
                    "aov": np.round(_triangular(rng, archetype.aov, size), 2),
                    "discount_share": np.round(_triangular(rng, archetype.discount, size), 3).clip(0, 1),
                    "return_rate": np.round(_triangular(rng, archetype.returns, size), 3).clip(0, 1),
                    "sessions_per_order": np.round(_triangular(rng, archetype.sessions, size), 1).clip(1),
                    "support_tickets": np.round(_triangular(rng, archetype.tickets, size)).astype(int).clip(0),
                    "gender": rng.choice(GENDERS, size=size, p=(0.49, 0.48, 0.03)),
                    "region": rng.choice(REGIONS, size=size),
                    "channel": rng.choice(CHANNELS, size=size, p=CHANNEL_P),
                    "archetype": archetype.label,
                }
            )
        )

    customers = pd.concat(frames, ignore_index=True)
    customers["monetary"] = (customers["orders"] * customers["aov"]).round(2)

    # Shuffle so no ordering information leaks into the modelling.
    customers = customers.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    customers.insert(0, "customer_id", [f"C{index:05d}" for index in range(1, len(customers) + 1)])

    truth = customers[["customer_id", "archetype"]].copy()
    customers = customers.drop(columns="archetype")

    customers = _drift(customers, np.random.default_rng(seed + 41))

    # ---- introduce the mess a real extract always has ------------------
    noise = np.random.default_rng(seed + 99)

    for column, missing in (("aov", 22), ("discount_share", 14), ("support_tickets", 11), ("region", 6)):
        rows = noise.choice(customers.index, size=missing, replace=False)
        customers.loc[rows, column] = np.nan

    # A handful of mistyped spend figures (a 12x unit error) and runaway orders.
    outliers = noise.choice(customers.index, size=7, replace=False)
    customers.loc[outliers, "aov"] = customers.loc[outliers, "aov"].fillna(120) * 12.5
    customers.loc[outliers[:3], "orders"] += 25

    # Impossible values: negative orders, zero spend, negative recency.
    invalid = noise.choice(customers.index, size=5, replace=False)
    customers.loc[invalid[:2], "orders"] = -3
    customers.loc[invalid[2:4], "aov"] = 0.0
    customers.loc[invalid[4], "recency_days"] = -10

    # Duplicated extracts from a re-run of the ETL job.
    duplicates = customers.sample(n=16, random_state=seed + 5)
    customers = pd.concat([customers, duplicates], ignore_index=True)
    customers = customers.sample(frac=1.0, random_state=seed + 11).reset_index(drop=True)

    return customers, truth


def write_dataset(n: int = N_CUSTOMERS, seed: int = RANDOM_STATE) -> tuple[str, str]:
    """Generate the dataset and write both CSVs. Returns their paths."""
    customers, truth = generate_customers(n=n, seed=seed)
    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    customers.to_csv(RAW_CSV, index=False)
    truth.to_csv(ARCHETYPE_CSV, index=False)
    return str(RAW_CSV), str(ARCHETYPE_CSV)


def load_truth(path=ARCHETYPE_CSV) -> pd.DataFrame | None:
    """Archetype labels, if the benchmark file exists (synthetic data only)."""
    try:
        return pd.read_csv(path)
    except (FileNotFoundError, OSError):
        return None
