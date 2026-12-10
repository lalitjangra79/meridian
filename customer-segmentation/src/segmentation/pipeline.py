"""Run the whole analysis and write the artefacts.

    python -m segmentation                       # generate data if missing, then run
    python -m segmentation --data my.csv         # use your own extract
    python -m segmentation --k 5 --out reports   # fix k instead of selecting it
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from .cluster import choose_k, compare_algorithms, fit_algorithms, fit_kmeans, sweep_k
from .config import (
    ARCHETYPE_CSV,
    DASHBOARD_FILENAME,
    RANDOM_STATE,
    RAW_CSV,
    REPORT_FILENAME,
    REPORTS_DIR,
)
from .dashboard import build_dashboard
from .dataset import load_truth, write_dataset
from .evaluate import adjusted_rand, cluster_stability
from .features import build_feature_set
from .profile import build_profile, headline, name_segments, z_scores
from .report import build_figures, render_report


@dataclass
class SegmentationResult:
    summary: dict
    profile: pd.DataFrame
    sweep: pd.DataFrame
    comparison: pd.DataFrame
    paths: dict[str, Path] = field(default_factory=dict)
    labels: np.ndarray | None = None
    audit: dict[str, int] = field(default_factory=dict)


def _resolve_input(data_path: str | Path | None) -> tuple[Path, str]:
    if data_path is not None:
        return Path(data_path), Path(data_path).name
    if not RAW_CSV.exists():
        write_dataset()
    return RAW_CSV, "synthetic retail base (generated)"


def run_pipeline(
    data_path: str | Path | None = None,
    out_dir: str | Path = REPORTS_DIR,
    k: int | None = None,
    seed: int = RANDOM_STATE,
    with_truth: bool = True,
) -> SegmentationResult:
    """Execute the full analysis and write every artefact under ``out_dir``."""
    source, source_name = _resolve_input(data_path)
    out = Path(out_dir)
    (out / "figures").mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(source)
    features = build_feature_set(raw)
    X = features.matrix

    sweep = sweep_k(X, k_min=3, k_max=min(8, len(X) - 1), seed=seed)
    chosen_k = int(k) if k else choose_k(sweep)

    labels_by_algorithm = fit_algorithms(X, chosen_k, seed)
    model = fit_kmeans(X, chosen_k, seed)
    labels = model.labels_

    truth = load_truth(ARCHETYPE_CSV) if with_truth and source == RAW_CSV else None
    truth_labels = None
    if truth is not None:
        merged = features.frame[["customer_id"]].merge(truth, on="customer_id", how="left")
        codes, uniques = pd.factorize(merged["archetype"].fillna("unknown"))
        truth_labels = codes if len(uniques) > 1 else None

    comparison = compare_algorithms(X, chosen_k, labels_by_algorithm, truth_labels)
    stability = cluster_stability(X, chosen_k, rounds=10, seed=seed)

    profile = name_segments(build_profile(features.engineered, features.frame, labels), features.engineered)
    z = z_scores(profile, features.engineered)

    pca = PCA(n_components=2, random_state=seed).fit(X)
    coords = pca.transform(X)

    figures = build_figures(
        sweep=sweep,
        chosen_k=chosen_k,
        coords=coords,
        explained=(float(pca.explained_variance_ratio_[0]), float(pca.explained_variance_ratio_[1])),
        labels=labels,
        engineered=features.engineered,
        profile=profile,
        z=z,
        directory=out / "figures",
    )

    heads = headline(profile)
    metrics: dict[str, float | str | int] = {
        "customers": int(len(X)),
        "features": features.n_features,
        "n_segments": int(len(profile)),
        "chosen_k": chosen_k,
        "silhouette": float(comparison.loc[comparison["algorithm"] == "K-Means", "silhouette"].iloc[0]),
        "davies_bouldin": float(comparison.loc[comparison["algorithm"] == "K-Means", "davies_bouldin"].iloc[0]),
        "stability": stability["mean_ari"],
        "stability_p10": stability["p10_ari"],
        "ari": adjusted_rand(truth_labels, labels),
        "pca_variance": float(pca.explained_variance_ratio_.sum()),
        "seed": seed,
        "source": source_name,
        **{key: value for key, value in heads.items()},
    }

    segments = features.frame[["customer_id", "age", "gender", "region", "channel"]].copy()
    segments["segment_id"] = labels
    segments = segments.merge(profile[["segment_id", "segment"]], on="segment_id", how="left")
    segments = pd.concat([segments, features.engineered.round(2)], axis=1)
    segments = segments[
        ["customer_id", "segment", "segment_id", "age", "gender", "region", "channel", *features.names]
    ]

    paths = {
        "report": out / REPORT_FILENAME,
        "dashboard": out / DASHBOARD_FILENAME,
        "segments": out / "segments.csv",
        "profile": out / "segment_profile.csv",
        "sweep": out / "k_sweep.csv",
        "comparison": out / "algorithm_comparison.csv",
        "metrics": out / "metrics.json",
        **{f"fig:{key}": value for key, value in figures.items()},
    }

    segments.to_csv(paths["segments"], index=False)
    paths["dashboard"] = build_dashboard(paths["segments"], out)
    profile.to_csv(paths["profile"], index=False)
    sweep.round(4).to_csv(paths["sweep"], index=False)
    comparison.round(4).to_csv(paths["comparison"], index=False)
    payload = dict(metrics)
    payload["audit"] = features.report
    payload["generated_at"] = date.today().isoformat()
    paths["metrics"].write_text(json.dumps(payload, indent=2), encoding="utf-8")

    benchmark_note = (
        "The data is synthetic and generated from six known archetypes, so the ARI columns are a "
        "validation check, not evidence about a real market. On your own extract the archetype file "
        "is absent and those columns read as —."
    )
    if truth is None:
        benchmark_note = (
            "You supplied your own data, so there is no ground truth: the ARI columns read as — and "
            "the segments rest on internal validity plus bootstrap stability."
        )

    report_html = render_report(
        profile=profile,
        sweep=sweep,
        comparison=comparison,
        audit=features.report,
        metrics=metrics,
        figures=figures,
        z=z,
        seed=seed,
        generated_at=date.today().strftime("%d %B %Y"),
        source_name=source_name,
        benchmark_note=benchmark_note,
    )
    paths["report"].write_text(report_html, encoding="utf-8")

    summary = {
        "customers": metrics["customers"],
        "segments": metrics["n_segments"],
        "silhouette": round(float(metrics["silhouette"]), 3),
        "stability": round(float(metrics["stability"]), 3),
        "ari": round(float(metrics["ari"]), 3),
        "top_revenue_segment": metrics["top_revenue_segment"],
        "report": str(paths["report"]),
        "dashboard": str(paths["dashboard"]),
    }
    return SegmentationResult(
        summary=summary,
        profile=profile,
        sweep=sweep,
        comparison=comparison,
        paths=paths,
        labels=labels,
        audit=features.report,
    )
