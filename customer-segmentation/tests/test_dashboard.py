"""The dashboard is a real artefact: self-contained, filterable, and always built."""

from __future__ import annotations

import pandas as pd

from segmentation.config import SEGMENT_PALETTE
from segmentation.dashboard import _payload, build_dashboard


def _frame(rows=120):
    indices = range(rows)
    return pd.DataFrame(
        {
            "customer_id": [f"C{index:05d}" for index in indices],
            "segment": ["Champions" if index % 3 == 0 else "Hibernating" for index in indices],
            "segment_id": [0 if index % 3 == 0 else 1 for index in indices],
            "age": [30 + index % 20 for index in indices],
            "gender": ["Female"] * rows,
            "region": ["North"] * rows,
            "channel": ["Web"] * rows,
            "recency_days": [(index * 3) % 200 for index in indices],
            "orders": [1 + index % 9 for index in indices],
            "monetary": [100.0 + index * 12.5 for index in indices],
            "aov": [60.0 + index for index in indices],
            "discount_share": [0.1] * rows,
            "return_rate": [0.02] * rows,
            "tenure_months": [4 + index % 24 for index in indices],
            "orders_per_month": [0.4] * rows,
            "support_tickets": [index % 3 for index in indices],
            "sessions_per_order": [2.5] * rows,
        }
    )


def _fixture(path, rows=120):
    _frame(rows).to_csv(path, index=False)
    return path


def test_dashboard_is_self_contained(tmp_path):
    csv = _fixture(tmp_path / "segments.csv")
    page = build_dashboard(csv, tmp_path)

    html = page.read_text(encoding="utf-8")
    assert page.name == "dashboard.html"
    assert html.startswith("<!doctype html>")
    assert len(html) > 30_000  # the template alone is ~24 KB, before any rows
    assert '"points"' in html
    assert 'href="segmentation_report.html"' in html
    assert "http://" not in html
    assert "https://" not in html
    assert "<script src" not in html
    assert "Champions" in html and "Hibernating" in html
    assert '"regions"' in html and '"channels"' in html
    assert 'id="regions"' in html and 'id="channels"' in html
    assert 'data-reg="' in html and 'data-ch="' in html


def test_payload_carries_region_and_channel_dimensions():
    frame = _frame(4)
    frame["region"] = ["North", "North", "South", "West"]
    frame["channel"] = ["Web", "Store", "Web", "Store"]

    payload = _payload(frame)
    regions = {item["name"]: item["count"] for item in payload["regions"]}
    channels = {item["name"]: item["count"] for item in payload["channels"]}

    assert regions == {"North": 2, "South": 1, "West": 1}
    assert channels == {"Web": 2, "Store": 2}
    # the per-row keys the browser filters on must agree with the dimension lists
    assert {point["reg"] for point in payload["points"]} == set(regions)
    assert {point["ch"] for point in payload["points"]} == set(channels)


def test_dashboard_embeds_every_customer(tmp_path):
    csv = _fixture(tmp_path / "segments.csv", rows=80)
    page = build_dashboard(csv, tmp_path)
    html = page.read_text(encoding="utf-8")

    assert html.count('"i":"C') == 80
    assert f'"{SEGMENT_PALETTE[0]}"' in html


def test_dashboard_requires_assignments(tmp_path):
    try:
        build_dashboard(tmp_path / "missing.csv", tmp_path)
    except FileNotFoundError as error:
        assert "no segment assignments" in str(error)
    else:  # pragma: no cover
        raise AssertionError("expected FileNotFoundError for a missing CSV")
