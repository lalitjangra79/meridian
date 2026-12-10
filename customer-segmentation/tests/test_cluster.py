"""Model selection and clustering behaviour on the synthetic benchmark."""

from __future__ import annotations

import numpy as np
import pandas as pd

from segmentation.cluster import choose_k, compare_algorithms, fit_algorithms, fit_kmeans, sweep_k
from segmentation.dataset import generate_customers
from segmentation.evaluate import adjusted_rand, cluster_stability
from segmentation.features import build_feature_set


def _fixture(n=900, seed=4):
    customers, truth = generate_customers(n=n, seed=seed)
    features = build_feature_set(customers)
    joined = features.frame[["customer_id"]].merge(truth, on="customer_id", how="left")
    codes, _ = pd.factorize(joined["archetype"].fillna("unknown"))
    return features, codes


def test_sweep_covers_requested_range():
    features, _ = _fixture(n=600)
    sweep = sweep_k(features.matrix, k_min=3, k_max=6)

    assert list(sweep["k"]) == [3, 4, 5, 6]
    assert sweep["silhouette"].between(-1, 1).all()
    assert (sweep["inertia"].diff().dropna() < 0).all()
    chosen = choose_k(sweep)
    assert chosen in {3, 4, 5, 6}
    assert sweep.loc[sweep["k"] == chosen, "min_size_pct"].iloc[0] >= 2.0


def test_kmeans_assigns_every_customer():
    features, _ = _fixture(n=600)
    labels = fit_kmeans(features.matrix, 5).labels_

    assert len(labels) == features.n_rows
    assert len(np.unique(labels)) == 5


def test_clustering_recovers_known_archetypes():
    features, truth = _fixture(n=1200)
    labels = fit_kmeans(features.matrix, 6).labels_
    score = adjusted_rand(truth, labels)
    assert score > 0.55, f"K-Means should recover the generating archetypes, got ARI={score:.2f}"


def test_algorithm_comparison_covers_all_four():
    features, _ = _fixture(n=700)
    labels = fit_algorithms(features.matrix, 5)
    table = compare_algorithms(features.matrix, 5, labels)

    assert set(table["algorithm"]) == {"K-Means", "Gaussian mixture", "Ward hierarchical", "DBSCAN"}
    assert table["noise_pct"].between(0, 100).all()
    kmeans_row = table[table["algorithm"] == "K-Means"].iloc[0]
    assert kmeans_row["clusters"] == 5
    assert 0.1 < kmeans_row["silhouette"] < 1.0


def test_stability_is_reported():
    features, _ = _fixture(n=700)
    result = cluster_stability(features.matrix, 5, rounds=4)
    assert result["rounds"] == 4
    assert 0.0 <= result["mean_ari"] <= 1.0
