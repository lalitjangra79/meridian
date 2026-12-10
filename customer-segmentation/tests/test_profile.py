"""Segment profiles, persona matching and playbooks."""

from __future__ import annotations

from segmentation.cluster import fit_kmeans
from segmentation.dataset import generate_customers
from segmentation.features import build_feature_set
from segmentation.profile import (
    PERSONAS,
    build_profile,
    headline,
    match_personas,
    name_segments,
    z_scores,
)


def _fixture(n=800, k=5, seed=8):
    customers, _ = generate_customers(n=n, seed=seed)
    features = build_feature_set(customers)
    labels = fit_kmeans(features.matrix, k).labels_
    profile = name_segments(build_profile(features.engineered, features.frame, labels), features.engineered)
    return features, labels, profile


def test_profile_is_complete():
    features, labels, profile = _fixture()

    assert len(profile) == len(set(labels))
    assert profile["segment"].is_unique
    assert profile["customers"].sum() == features.n_rows
    assert abs(profile["share_pct"].sum() - 100.0) < 0.2
    assert abs(profile["revenue_share_pct"].sum() - 100.0) < 0.2
    assert (profile["actions"].str.len() > 20).all()
    assert profile["customers"].is_monotonic_decreasing


def test_personas_are_distinct_and_assigned_once():
    _, _, profile = _fixture(k=6)
    names = list(profile["segment"])
    assert len(set(names)) == 6
    assert len(names) <= len(PERSONAS)
    assert set(names) <= {persona.name for persona in PERSONAS}


def test_champions_are_the_highest_value_segment():
    _, _, profile = _fixture(k=6)
    champions = profile[profile["segment"] == "Champions"]
    assert len(champions) == 1
    row = champions.iloc[0]
    assert row["monetary"] >= profile["monetary"].max() - 1e-6
    assert row["revenue_share_pct"] > row["share_pct"]


def test_matching_uses_every_persona_at_most_once():
    features, _, _ = _fixture()
    z = z_scores(
        build_profile(
            features.engineered,
            features.frame,
            fit_kmeans(features.matrix, 5).labels_,
        ),
        features.engineered,
    )
    matched = match_personas(z)
    assert len(matched) == 5
    assert len({persona.name for persona in matched}) == 5


def test_z_scores_are_centred():
    features, _, profile = _fixture()
    z = z_scores(profile, features.engineered)
    assert list(z.columns) == list(features.engineered.columns)
    weighted = (z * profile["customers"].to_numpy()[:, None]).sum(axis=0) / features.n_rows
    assert weighted.abs().max() < 0.05


def test_headline_reports_real_numbers():
    features, _, profile = _fixture()
    summary = headline(profile)
    assert summary["customers"] == features.n_rows
    assert 0 < summary["top_revenue_share"] <= 100
    assert summary["largest_segment"] in set(profile["segment"])
