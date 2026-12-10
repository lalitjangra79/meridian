"""End-to-end: artefacts exist, the report is self-contained, and k can be forced."""

from __future__ import annotations

import json

import pandas as pd

from segmentation.config import RAW_CSV
from segmentation.dataset import write_dataset
from segmentation.pipeline import run_pipeline


def test_pipeline_writes_every_artefact(tmp_path):
    if not RAW_CSV.exists():
        write_dataset(n=1000)

    result = run_pipeline(out_dir=tmp_path, with_truth=True)

    for name in ("report", "segments", "profile", "sweep", "comparison", "metrics"):
        assert result.paths[name].exists(), name

    for figure in ("fig:model_selection", "fig:segment_map", "fig:heatmap", "fig:rfm", "fig:revenue"):
        assert result.paths[figure].exists(), figure
        assert result.paths[figure].stat().st_size > 5_000

    html = result.paths["report"].read_text(encoding="utf-8")
    assert html.startswith("<!doctype html>")
    assert "data:image/png;base64," in html
    assert "http://" not in html.split("<style>")[0]
    assert 'href="dashboard.html"' in html
    assert result.profile["segment"].nunique() == result.summary["segments"]

    dashboard_html = result.paths["dashboard"].read_text(encoding="utf-8")
    assert 'href="segmentation_report.html"' in dashboard_html

    metrics = json.loads(result.paths["metrics"].read_text(encoding="utf-8"))
    assert metrics["customers"] > 500
    assert metrics["audit"]["rows_out"] == metrics["customers"]


def test_forced_k_is_respected(tmp_path):
    if not RAW_CSV.exists():
        write_dataset(n=1000)

    result = run_pipeline(out_dir=tmp_path, k=4, with_truth=False)
    assert result.summary["segments"] == 4
    assignments = pd.read_csv(result.paths["segments"])
    assert len(assignments) > 500


def test_segment_assignments_match_customers(tmp_path):
    if not RAW_CSV.exists():
        write_dataset(n=1000)

    result = run_pipeline(out_dir=tmp_path)
    assignments = pd.read_csv(result.paths["segments"])
    assert len(assignments) == result.summary["customers"]
    assert assignments["customer_id"].is_unique
    assert assignments["segment"].notna().all()
