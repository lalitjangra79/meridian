"""Unsupervised validation.

Silhouette, Davies-Bouldin and Calinski-Harabasz say how well separated the
segments are *in feature space*. None of them says the segments mean anything.
Two extra checks are therefore included:

* stability — re-cluster bootstrap samples and measure mean ARI between runs;
* recovery — on the synthetic benchmark, ARI against the known archetypes.

A segmentation that scores well internally but is unstable is a story about
the seed, not about the customers.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

from .config import RANDOM_STATE


def adjusted_rand(truth: np.ndarray | pd.Series | None, labels: np.ndarray) -> float:
    if truth is None or len(truth) != len(labels):
        return float("nan")
    return float(adjusted_rand_score(np.asarray(truth), labels))


def cluster_stability(
    X: np.ndarray,
    k: int,
    rounds: int = 12,
    seed: int = RANDOM_STATE,
) -> dict[str, float]:
    """Mean pairwise ARI across bootstrap resamples of the customers."""
    rng = np.random.default_rng(seed)
    n = len(X)
    size = int(n * 0.8)
    scores: list[float] = []
    for _ in range(rounds):
        first = rng.choice(n, size=size, replace=False)
        second = rng.choice(n, size=size, replace=False)
        intersection = np.intersect1d(first, second)
        if len(intersection) < 50:
            continue
        a = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X[first])
        b = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X[second])
        # Map every customer to its segment index in each subsample.
        pos_a = {customer: i for i, customer in enumerate(first)}
        pos_b = {customer: i for i, customer in enumerate(second)}
        labels_a = np.array([a.labels_[pos_a[c]] for c in intersection])
        labels_b = np.array([b.labels_[pos_b[c]] for c in intersection])
        scores.append(adjusted_rand_score(labels_a, labels_b))

    return {
        "rounds": float(len(scores)),
        "mean_ari": float(np.mean(scores)) if scores else float("nan"),
        "p10_ari": float(np.percentile(scores, 10)) if scores else float("nan"),
    }


def summary_metrics(X: np.ndarray, labels: np.ndarray, seed: int = RANDOM_STATE) -> dict[str, float]:
    """Internal validity of the chosen partition."""
    return {
        "silhouette": float(silhouette_score(X, labels, random_state=seed)),
        "n_segments": int(len(np.unique(labels))),
    }
