"""Turn cluster indices into segments a business can act on.

Two steps, and both are deliberately explicit:

1. **Profile** — mean of every engineered feature per cluster, with revenue
   share so the money is visible next to the counts.
2. **Name** — match each segment's z-score fingerprint against a library of
   persona prototypes with an optimal (Hungarian) assignment. Each persona is
   used at most once, so k segments always get k distinct, best-fitting names.

A threshold tree was the obvious alternative and it was worse in practice: two
clusters can both cross the "recent and frequent" threshold, which produces a
duplicate name and hides the difference between them. Matching picks the
globally cheapest labelling instead.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from .config import CLUSTER_FEATURES

PROFILE_COLUMNS = [
    "recency_days",
    "orders",
    "monetary",
    "aov",
    "discount_share",
    "return_rate",
    "tenure_months",
    "orders_per_month",
    "support_tickets",
    "sessions_per_order",
]

# Dimensions used for matching, and how much each one should influence the name.
MATCH_WEIGHTS = {
    "recency_days": 1.2,
    "orders": 1.0,
    "monetary": 1.2,
    "aov": 1.0,
    "discount_share": 1.2,
    "tenure_months": 0.6,
    "support_tickets": 0.5,
}


@dataclass(frozen=True)
class Persona:
    """A named buying behaviour, its expected fingerprint and its playbook."""

    name: str
    fingerprint: dict[str, float]
    goal: str
    actions: str
    risk: str

    def vector(self) -> np.ndarray:
        return np.array([self.fingerprint[column] for column in MATCH_WEIGHTS], dtype=float)


PERSONAS: tuple[Persona, ...] = (
    Persona(
        name="Champions",
        fingerprint={
            "recency_days": -1.3,
            "orders": 1.2,
            "monetary": 1.4,
            "aov": 0.9,
            "discount_share": -0.5,
            "tenure_months": 0.5,
            "support_tickets": -0.2,
        },
        goal="Protect revenue and turn advocacy into acquisition",
        actions="Early access to launches, a named account contact, referral credit, "
        "no discounting (they already pay full price).",
        risk="Low — but a silent service failure here costs the most per customer.",
    ),
    Persona(
        name="Loyal regulars",
        fingerprint={
            "recency_days": -0.3,
            "orders": 0.4,
            "monetary": 0.3,
            "aov": 0.1,
            "discount_share": -0.1,
            "tenure_months": 0.3,
            "support_tickets": 0.0,
        },
        goal="Grow basket size and frequency",
        actions="Bundles and replenishment reminders, a loyalty tier with a spend threshold, "
        "category cross-sell based on their history.",
        risk="Medium — habit-driven, so a competitor's cheaper bundle can move them.",
    ),
    Persona(
        name="New & promising",
        fingerprint={
            "recency_days": -0.7,
            "orders": -0.6,
            "monetary": -0.6,
            "aov": 0.0,
            "discount_share": 0.2,
            "tenure_months": -1.3,
            "support_tickets": -0.3,
        },
        goal="Convert the second purchase into a habit",
        actions="Onboarding sequence, a first-repeat incentive with a deadline, "
        "review request after delivery, keep paid acquisition focused here.",
        risk="High — one bad first delivery is often the last.",
    ),
    Persona(
        name="At-risk high value",
        fingerprint={
            "recency_days": 1.2,
            "orders": 0.2,
            "monetary": 0.4,
            "aov": 0.4,
            "discount_share": -0.2,
            "tenure_months": 0.4,
            "support_tickets": 0.9,
        },
        goal="Win back before the relationship lapses",
        actions="Personal outreach with a real reason to return, service recovery for open "
        "tickets, a win-back offer sized to their historic basket — not a blanket discount.",
        risk="High — highest historic spend per head in the base.",
    ),
    Persona(
        name="Hibernating",
        fingerprint={
            "recency_days": 1.5,
            "orders": -0.8,
            "monetary": -0.9,
            "aov": -0.6,
            "discount_share": 0.2,
            "tenure_months": -0.1,
            "support_tickets": -0.1,
        },
        goal="Decide: reactivate cheaply or stop paying to reach them",
        actions="One low-cost reactivation wave, then suppress from paid media and email; "
        "keep only the seasonal catalogue.",
        risk="Medium — little revenue at stake, but real marketing cost.",
    ),
    Persona(
        name="Discount seekers",
        fingerprint={
            "recency_days": 0.0,
            "orders": -0.1,
            "monetary": -0.6,
            "aov": -0.9,
            "discount_share": 1.7,
            "tenure_months": -0.5,
            "support_tickets": 0.2,
        },
        goal="Lift margin per order, not order count",
        actions="Shift from sitewide codes to threshold offers, test full-price exclusives, "
        "and cap returns abuse on the worst offenders.",
        risk="High margin risk — they buy the discount, not the product.",
    ),
    Persona(
        name="High-ticket occasional",
        fingerprint={
            "recency_days": -0.2,
            "orders": -0.7,
            "monetary": 0.1,
            "aov": 1.5,
            "discount_share": -0.6,
            "tenure_months": 0.0,
            "support_tickets": 0.0,
        },
        goal="Make the big purchases repeatable",
        actions="Consultative selling, extended warranty and service plans, private previews "
        "of premium lines instead of sitewide promotions.",
        risk="Medium — few, large orders, so one lost customer is visible in revenue.",
    ),
    Persona(
        name="Steady mid-value",
        fingerprint={
            "recency_days": 0.1,
            "orders": 0.1,
            "monetary": 0.0,
            "aov": 0.0,
            "discount_share": 0.0,
            "tenure_months": 0.1,
            "support_tickets": 0.1,
        },
        goal="Find the one behaviour worth nudging",
        actions="Test one offer on a holdout before spending on the whole group; check "
        "category mix for a cheaper growth lever than discounting.",
        risk="Unknown — the profile is close to the base average.",
    ),
)


def build_profile(engineered: pd.DataFrame, frame: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """Per-segment statistics, ordered by size (largest first)."""
    working = engineered.copy()
    working["segment_id"] = labels
    working["age"] = frame["age"].to_numpy()
    working["monetary"] = frame["monetary"].to_numpy()

    grouped = working.groupby("segment_id")
    profile = grouped[PROFILE_COLUMNS].mean()
    profile.insert(0, "customers", grouped.size())
    profile.insert(1, "share_pct", profile["customers"] / len(working) * 100.0)
    profile["revenue_share_pct"] = grouped["monetary"].sum() / working["monetary"].sum() * 100.0
    profile["revenue"] = grouped["monetary"].sum()
    profile["avg_age"] = grouped["age"].mean()

    profile = profile.sort_values("customers", ascending=False)
    return profile.round(3)


def z_scores(profile: pd.DataFrame, engineered: pd.DataFrame) -> pd.DataFrame:
    """Segment means expressed in base-wide standard deviations."""
    means = engineered.mean()
    stds = engineered.std(ddof=0).replace(0, np.nan)
    return ((profile[CLUSTER_FEATURES] - means) / stds).round(2)


def match_personas(z: pd.DataFrame) -> list[Persona]:
    """Optimal one-to-one assignment of personas to segments by fingerprint distance."""
    dimensions = list(MATCH_WEIGHTS)
    weights = np.array([MATCH_WEIGHTS[column] for column in dimensions])
    segment_vectors = z[dimensions].to_numpy(dtype=float)

    cost = np.zeros((len(segment_vectors), len(PERSONAS)))
    for index, persona in enumerate(PERSONAS):
        cost[:, index] = (((segment_vectors - persona.vector()) ** 2) * weights).sum(axis=1)

    rows, columns = linear_sum_assignment(cost)
    assigned: list[Persona | None] = [None] * len(segment_vectors)
    for row, column in zip(rows, columns, strict=True):
        assigned[row] = PERSONAS[column]

    # Only reachable when k exceeds the persona library.
    fallback = Persona(
        name="Unnamed segment",
        fingerprint={column: 0.0 for column in dimensions},
        goal="Inspect this group manually",
        actions="No prototype fits well; profile it on category and channel before acting.",
        risk="Unknown.",
    )
    return [persona or fallback for persona in assigned]


def name_segments(profile: pd.DataFrame, engineered: pd.DataFrame) -> pd.DataFrame:
    """Attach persona name, playbook and the match distance to every segment."""
    z = z_scores(profile, engineered)
    personas = match_personas(z)

    profile = profile.copy()
    profile.insert(0, "segment", [persona.name for persona in personas])
    profile.insert(1, "segment_id", profile.index)
    profile["goal"] = [persona.goal for persona in personas]
    profile["actions"] = [persona.actions for persona in personas]
    profile["risk"] = [persona.risk for persona in personas]

    seen: dict[str, int] = {}
    unique_names: list[str] = []
    for name in profile["segment"]:
        seen[name] = seen.get(name, 0) + 1
        unique_names.append(name if seen[name] == 1 else f"{name} {chr(64 + seen[name])}")
    profile["segment"] = unique_names

    return profile.reset_index(drop=True)


def headline(profile: pd.DataFrame) -> dict[str, float | str]:
    """The three numbers a stakeholder asks for first."""
    top_revenue = profile.sort_values("revenue_share_pct", ascending=False).iloc[0]
    top_size = profile.sort_values("customers", ascending=False).iloc[0]
    return {
        "largest_segment": str(top_size["segment"]),
        "largest_share": float(top_size["share_pct"]),
        "top_revenue_segment": str(top_revenue["segment"]),
        "top_revenue_share": float(top_revenue["revenue_share_pct"]),
        "customers": int(profile["customers"].sum()),
        "avg_monetary": float(
            (profile["monetary"] * profile["customers"]).sum() / profile["customers"].sum()
        ),
    }
