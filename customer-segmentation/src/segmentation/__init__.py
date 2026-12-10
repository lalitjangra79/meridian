"""Unsupervised customer segmentation.

The package is deliberately small and linear:

    dataset  -> a reproducible synthetic customer base (or your own CSV)
    features -> cleaning, winsorising, log transforms, scaling
    cluster  -> k selection, K-Means / GMM / Ward / DBSCAN
    evaluate -> internal validity metrics and ARI against known archetypes
    profile  -> segment statistics, persona names, recommended actions
    report   -> matplotlib figures and a self-contained HTML report
    pipeline -> runs all of the above and writes the artefacts
"""

from .pipeline import run_pipeline

__all__ = ["run_pipeline"]
