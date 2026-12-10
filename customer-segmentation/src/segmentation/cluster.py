"""Model selection and the four clustering algorithms.

K-Means is the production model: it is fast, stable, and its centroids can be
read as a segment profile. The others exist because a segmentation project
should show that the choice was justified:

* Gaussian mixture — same k, soft boundaries, allows elliptical segments;
* Ward agglomerative — builds the hierarchy, no centroid assumption;
* DBSCAN — density based, needs no k at all, and finds the noise the others
  are forced to absorb into a segment.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture
from sklearn.neighbors import NearestNeighbors

from .config import RANDOM_STATE


def _silhouette(X: np.ndarray, labels: np.ndarray, seed: int) -> float:
    unique = np.unique(labels)
    if len(unique) < 2 or len(unique) >= len(X):
        return float("nan")
    sample = min(len(X), 2000)
    return float(
        silhouette_score(X, labels, sample_size=sample, random_state=seed)
    )


def sweep_k(
    X: np.ndarray,
    k_min: int = 3,
    k_max: int = 8,
    seed: int = RANDOM_STATE,
) -> pd.DataFrame:
    """Fit K-Means for every k and record elbow + internal validity metrics.

    ``min_size_pct`` is the smallest segment's share of the base. It is what
    stops silhouette from rewarding a k that buys separation by peeling off a
    five-customer cluster nobody can market to.
    """
    rows = []
    for k in range(k_min, k_max + 1):
        model = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
        sizes = np.bincount(model.labels_) / len(X) * 100.0
        rows.append(
            {
                "k": k,
                "inertia": float(model.inertia_),
                "min_size_pct": float(sizes.min()),
                "silhouette": _silhouette(X, model.labels_, seed),
                "davies_bouldin": float(davies_bouldin_score(X, model.labels_)),
                "calinski_harabasz": float(calinski_harabasz_score(X, model.labels_)),
            }
        )
    return pd.DataFrame(rows)


def choose_k(sweep: pd.DataFrame, min_size_pct: float = 2.0) -> int:
    """Largest silhouette among k values whose smallest segment is usable.

    A segment under ``min_size_pct`` of the base cannot carry its own strategy,
    so those k values are excluded before ranking. Ties break toward the
    smaller, simpler k.
    """
    usable = sweep[sweep["min_size_pct"] >= min_size_pct]
    candidates = usable if len(usable) else sweep
    ranked = candidates.sort_values(["silhouette", "k"], ascending=[False, True])
    return int(ranked.iloc[0]["k"])


def fit_kmeans(X: np.ndarray, k: int, seed: int = RANDOM_STATE) -> KMeans:
    return KMeans(n_clusters=k, n_init=25, random_state=seed).fit(X)


def fit_algorithms(X: np.ndarray, k: int, seed: int = RANDOM_STATE) -> dict[str, np.ndarray]:
    """Labels from every algorithm compared in the report."""
    labels: dict[str, np.ndarray] = {}
    labels["K-Means"] = fit_kmeans(X, k, seed).labels_

    gmm = GaussianMixture(n_components=k, covariance_type="full", n_init=5, random_state=seed).fit(X)
    labels["Gaussian mixture"] = gmm.predict(X)

    ward = AgglomerativeClustering(n_clusters=k, linkage="ward").fit(X)
    labels["Ward hierarchical"] = ward.labels_

    labels["DBSCAN"] = fit_dbscan(X)

    return labels


def fit_dbscan(X: np.ndarray, min_samples: int | None = None) -> np.ndarray:
    """DBSCAN with eps read off the k-distance curve (no hand-picked magic).

    ``eps`` is the 72nd percentile of each point's distance to its
    ``min_samples``-th neighbour. A higher percentile on this matrix makes eps
    large enough that DBSCAN collapses everything into one cluster; a strict
    knee rule swings the other way and calls 99% of the base noise. 0.72 was
    checked against both failure modes on the generated base.
    """
    min_samples = min_samples or max(10, 2 * X.shape[1])
    neighbours = NearestNeighbors(n_neighbors=min_samples).fit(X)
    distances, _ = neighbours.kneighbors(X)
    eps = float(np.quantile(distances[:, -1], 0.72))
    return DBSCAN(eps=eps, min_samples=min_samples).fit_predict(X)


def compare_algorithms(
    X: np.ndarray,
    k: int,
    labels: dict[str, np.ndarray],
    truth: np.ndarray | None = None,
) -> pd.DataFrame:
    """Score each algorithm on the same footing."""
    from .evaluate import adjusted_rand

    rows = []
    for name, assigned in labels.items():
        valid = assigned[assigned != -1]
        noise = float((assigned == -1).mean() * 100.0)
        if len(np.unique(valid)) >= 2:
            sub_X = X[assigned != -1]
            silhouette = _silhouette(sub_X, valid, RANDOM_STATE)
            db = float(davies_bouldin_score(sub_X, valid))
            ch = float(calinski_harabasz_score(sub_X, valid))
        else:
            silhouette = db = ch = float("nan")
        rows.append(
            {
                "algorithm": name,
                "clusters": int(len(np.unique(valid))),
                "noise_pct": noise,
                "silhouette": silhouette,
                "davies_bouldin": db,
                "calinski_harabasz": ch,
                "ari": adjusted_rand(truth, assigned) if truth is not None else float("nan"),
            }
        )
    return pd.DataFrame(rows)
