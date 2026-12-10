"""Figures and the self-contained HTML report.

Every chart is a PNG rendered with matplotlib, then base64-embedded so the
report is a single file you can open offline or attach to a submission. The
figures double as standalone artefacts in ``reports/figures``.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from .config import (  # noqa: E402
    CLUSTER_FEATURES,
    DASHBOARD_FILENAME,
    PLOT_STYLE,
    SEGMENT_PALETTE,
)

DIVERGING = LinearSegmentedColormap.from_list(
    "segment_diverging", ["#2f6f6b", "#f2efe8", "#c2703d"]
)

plt.rcParams.update(PLOT_STYLE)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def _colour_map(profile: pd.DataFrame) -> dict[int, str]:
    """Colour keyed by the cluster id itself, not row order.

    The dashboard has to arrive at the same colour for the same segment with
    only ``segment_id`` available, so this is the single source of truth.
    """
    return {
        int(segment_id): SEGMENT_PALETTE[int(segment_id) % len(SEGMENT_PALETTE)]
        for segment_id in profile["segment_id"]
    }


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def figure_markup(path: Path, caption: str) -> str:
    return (
        f'<figure><img alt="{html.escape(caption)}" src="data:image/png;base64,{_b64(path)}" />'
        f"<figcaption>{html.escape(caption)}</figcaption></figure>"
    )


# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------


def plot_model_selection(sweep: pd.DataFrame, chosen_k: int, path: Path) -> Path:
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.6, 3.5))

    left.plot(sweep["k"], sweep["inertia"], marker="o", color="#2f6f6b", linewidth=1.8)
    left.set_title("Elbow: within-cluster sum of squares")
    left.set_xlabel("k")
    left.set_ylabel("inertia")

    usable = sweep["min_size_pct"] >= 2.0
    right.plot(
        sweep.loc[usable, "k"],
        sweep.loc[usable, "silhouette"],
        marker="o",
        label="silhouette",
        color="#c2703d",
    )
    right.plot(
        sweep["k"],
        sweep["davies_bouldin"] / 3.0,
        marker="s",
        label="Davies-Bouldin ÷ 3",
        color="#5b6bab",
        linewidth=1.4,
    )
    if (~usable).any():
        right.scatter(
            sweep.loc[~usable, "k"],
            sweep.loc[~usable, "silhouette"],
            marker="x",
            s=46,
            linewidths=1.6,
            color="#9a958a",
            zorder=6,
            label="rejected: smallest segment < 2%",
        )
    right.set_ylim(top=float(sweep["silhouette"].max()) * 1.06)
    right.set_title("Separation: silhouette up, DB down")
    right.set_xlabel("k")
    right.set_ylabel("score")
    right.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.16),
        ncols=3,
        fontsize=7.2,
        handletextpad=0.33,
        columnspacing=0.9,
    )

    for axis in (left, right):
        axis.axvline(chosen_k, color="#8c5a8f", linestyle=":", linewidth=1.4, alpha=0.8)
        axis.set_xticks(list(sweep["k"]))
    left.text(chosen_k, left.get_ylim()[1], "  chosen k", color="#8c5a8f", va="top", fontsize=8)

    fig.suptitle("Choosing k", x=0.02, ha="left", fontsize=11, fontweight="bold")
    return _save(fig, path)


def plot_segment_map(
    coords: np.ndarray,
    labels: np.ndarray,
    profile: pd.DataFrame,
    explained: tuple[float, float],
    path: Path,
) -> Path:
    colours = _colour_map(profile)
    fig, axis = plt.subplots(figsize=(7.6, 5.4))

    for segment_id in profile["segment_id"]:
        mask = labels == segment_id
        name = profile.loc[profile["segment_id"] == segment_id, "segment"].iloc[0]
        axis.scatter(
            coords[mask, 0],
            coords[mask, 1],
            s=11,
            alpha=0.55,
            linewidths=0,
            color=colours[int(segment_id)],
            label=f"{name} ({mask.mean() * 100:.0f}%)",
        )
        centre = coords[mask].mean(axis=0)
        axis.scatter(
            centre[0],
            centre[1],
            s=150,
            marker="X",
            color=colours[int(segment_id)],
            edgecolor="white",
            linewidth=1.4,
            zorder=5,
        )

    # A handful of drifted customers sit far outside the mass; clip the view so
    # the segments stay readable. The caption says so.
    axis.set_xlim(np.percentile(coords[:, 0], [0.5, 99.5]) + np.array([-0.6, 0.6]))
    axis.set_ylim(np.percentile(coords[:, 1], [0.5, 99.5]) + np.array([-0.6, 0.6]))

    axis.set_title("Segments in PCA space (first two components)")
    axis.set_xlabel(f"PC1 — {explained[0] * 100:.1f}% of variance")
    axis.set_ylabel(f"PC2 — {explained[1] * 100:.1f}% of variance")
    axis.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)
    return _save(fig, path)


def plot_profile_heatmap(z: pd.DataFrame, profile: pd.DataFrame, path: Path) -> Path:
    fig, axis = plt.subplots(figsize=(9.4, 0.52 * len(z) + 2.2))
    values = z[CLUSTER_FEATURES].to_numpy(dtype=float)
    limit = float(np.nanmax(np.abs(values))) or 1.0

    image = axis.imshow(values, cmap=DIVERGING, vmin=-limit, vmax=limit, aspect="auto")
    axis.set_xticks(range(len(CLUSTER_FEATURES)))
    axis.set_xticklabels(
        [name.replace("_", " ").title() for name in CLUSTER_FEATURES], rotation=38, ha="right"
    )
    axis.set_yticks(range(len(z)))
    axis.set_yticklabels(profile["segment"].tolist())
    axis.grid(False)

    for row in range(values.shape[0]):
        for column in range(values.shape[1]):
            value = values[row, column]
            axis.text(
                column,
                row,
                f"{value:+.1f}",
                ha="center",
                va="center",
                fontsize=7.5,
                color="white" if abs(value) > limit * 0.55 else "#24231f",
            )

    bar = fig.colorbar(image, ax=axis, fraction=0.025, pad=0.02)
    bar.set_label("standard deviations from base average")
    axis.set_title("Segment fingerprints (z-scores against the whole base)")
    return _save(fig, path)


def plot_rfm_view(engineered: pd.DataFrame, labels: np.ndarray, profile: pd.DataFrame, path: Path) -> Path:
    colours = _colour_map(profile)
    fig, axis = plt.subplots(figsize=(7.6, 5.0))

    for segment_id in profile["segment_id"]:
        mask = labels == segment_id
        axis.scatter(
            engineered.loc[mask, "recency_days"],
            engineered.loc[mask, "monetary"],
            s=12,
            alpha=0.5,
            linewidths=0,
            color=colours[int(segment_id)],
        )

    axis.set_yscale("log")
    axis.set_xlabel("recency (days since last order)")
    axis.set_ylabel("monetary value (lifetime spend, log scale)")
    axis.set_title("Recency vs monetary value — the segment map a marketer reads")

    axis.axvline(engineered["recency_days"].median(), color="#9a958a", linestyle="--", linewidth=1)
    axis.axhline(engineered["monetary"].median(), color="#9a958a", linestyle="--", linewidth=1)
    axis.text(
        axis.get_xlim()[0] + 6,
        engineered["monetary"].max() * 0.92,
        "recent, high value",
        ha="left",
        va="top",
        fontsize=8,
        color="#6b675f",
    )
    return _save(fig, path)


def plot_revenue_mix(profile: pd.DataFrame, path: Path) -> Path:
    ordered = profile.sort_values("revenue_share_pct", ascending=True)
    colours = _colour_map(profile)
    positions = np.arange(len(ordered))
    height = 0.36

    fig, axis = plt.subplots(figsize=(8.0, 0.55 * len(ordered) + 2.0))
    axis.barh(
        positions + height / 2,
        ordered["share_pct"],
        height=height,
        color="#d6d1c6",
        label="share of customers",
    )
    axis.barh(
        positions - height / 2,
        ordered["revenue_share_pct"],
        height=height,
        color=[colours[int(i)] for i in ordered["segment_id"]],
        label="share of revenue",
    )
    axis.set_yticks(positions)
    axis.set_yticklabels(ordered["segment"])
    axis.set_xlabel("% of base")
    axis.set_title("Customers vs revenue: where the money actually sits")
    axis.legend(
        handles=[
            Patch(facecolor="#d6d1c6", label="share of customers"),
            Patch(facecolor="#7a7569", label="share of revenue (segment colour)"),
        ],
        loc="lower right",
        fontsize=8,
    )
    axis.grid(axis="y", visible=False)

    for position, (customer_share, revenue_share) in enumerate(
        zip(ordered["share_pct"], ordered["revenue_share_pct"], strict=True)
    ):
        axis.text(customer_share + 0.6, position + height / 2, f"{customer_share:.0f}%", va="center", fontsize=7.5)
        axis.text(revenue_share + 0.6, position - height / 2, f"{revenue_share:.0f}%", va="center", fontsize=7.5)

    axis.set_xlim(0, max(ordered["share_pct"].max(), ordered["revenue_share_pct"].max()) * 1.22)
    return _save(fig, path)


def build_figures(
    sweep: pd.DataFrame,
    chosen_k: int,
    coords: np.ndarray,
    explained: tuple[float, float],
    labels: np.ndarray,
    engineered: pd.DataFrame,
    profile: pd.DataFrame,
    z: pd.DataFrame,
    directory: Path,
) -> dict[str, Path]:
    return {
        "model_selection": plot_model_selection(sweep, chosen_k, directory / "model_selection.png"),
        "segment_map": plot_segment_map(coords, labels, profile, explained, directory / "segment_map.png"),
        "heatmap": plot_profile_heatmap(z, profile, directory / "segment_profiles.png"),
        "rfm": plot_rfm_view(engineered, labels, profile, directory / "recency_monetary.png"),
        "revenue": plot_revenue_mix(profile, directory / "revenue_mix.png"),
    }


# --------------------------------------------------------------------------
# HTML
# --------------------------------------------------------------------------

CSS = """
:root {
  --ink: #211f1b; --ink-soft: #55514a; --muted: #827c71;
  --paper: #f6f2ea; --card: #fffdf8; --line: #e2dcd0; --accent: #2f6f6b; --warm: #c2703d;
}
* { box-sizing: border-box; }
body {
  margin: 0; background: var(--paper); color: var(--ink);
  font: 15px/1.65 "Inter", "Segoe UI", system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.wrap { max-width: 1080px; margin: 0 auto; padding: 0 28px 96px; }
header.hero { padding: 64px 0 34px; border-bottom: 1px solid var(--line); margin-bottom: 40px; }
.eyebrow {
  font: 500 12px/1 "IBM Plex Mono", ui-monospace, monospace; letter-spacing: .18em;
  text-transform: uppercase; color: var(--warm); margin-bottom: 18px;
}
h1 {
  font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif;
  font-size: clamp(34px, 5vw, 54px); line-height: 1.05; letter-spacing: -.02em;
  margin: 0 0 18px; font-weight: 500;
}
.dek { font-size: 17px; color: var(--ink-soft); max-width: 66ch; margin: 0; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 26px; }
.chip {
  font: 500 12px/1 ui-monospace, monospace; padding: 7px 11px; border-radius: 999px;
  background: var(--card); border: 1px solid var(--line); color: var(--ink-soft);
  text-decoration: none; display: inline-block;
}
a.chip { color: var(--accent); border-color: #bfd3d0; background: #f0f6f4; }
a.chip:hover { background: #e4efec; border-color: #a9c8c4; }
.hero-nav { margin-top: 18px; display: flex; flex-wrap: wrap; gap: 10px; }
section { margin: 0 0 56px; }
h2 {
  font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif;
  font-size: 26px; font-weight: 500; letter-spacing: -.01em; margin: 0 0 6px;
}
h2 .num {
  font: 500 12px/1 ui-monospace, monospace; color: var(--muted);
  display: block; margin-bottom: 10px; letter-spacing: .12em;
}
.lede { color: var(--ink-soft); max-width: 74ch; margin: 0 0 22px; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px; }
.kpi .label {
  font: 500 11px/1.3 ui-monospace, monospace; text-transform: uppercase;
  letter-spacing: .1em; color: var(--muted);
}
.kpi .value {
  font-family: "Iowan Old Style", Georgia, serif; font-size: 30px; line-height: 1.15;
  margin-top: 8px; font-variant-numeric: tabular-nums;
}
.kpi .note { font-size: 12px; color: var(--muted); margin-top: 4px; }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; background: var(--card); }
.table-wrap {
  border: 1px solid var(--line); border-radius: 12px; overflow: hidden; margin-bottom: 10px;
}
th {
  text-align: right; font: 500 11px/1.3 ui-monospace, monospace; text-transform: uppercase;
  letter-spacing: .08em; color: var(--muted); padding: 11px 12px; border-bottom: 1px solid var(--line);
  background: #faf7f0; white-space: nowrap;
}
th:first-child, td:first-child { text-align: left; }
td {
  padding: 10px 12px; text-align: right; border-bottom: 1px solid #efeae1;
  font-variant-numeric: tabular-nums;
}
tr:last-child td { border-bottom: 0; }
tbody tr:hover td { background: #fbf8f1; }
td.name { font-weight: 600; white-space: nowrap; }
.swatch { display: inline-block; width: 9px; height: 9px; border-radius: 3px; margin-right: 8px; }
figure { margin: 0 0 12px; }
figure img { width: 100%; height: auto; display: block; border: 1px solid var(--line); border-radius: 12px; background: #fff; }
figcaption { font-size: 12.5px; color: var(--muted); padding: 8px 2px 0; }
.personas { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; }
.persona { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 20px 22px; }
.persona .top { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; }
.persona h3 { font-family: "Iowan Old Style", Georgia, serif; font-size: 21px; font-weight: 500; margin: 0; }
.persona .size { font: 500 12px/1 ui-monospace, monospace; color: var(--muted); white-space: nowrap; }
.rule { height: 3px; border-radius: 2px; margin: 14px 0 16px; }
.bars { display: grid; gap: 8px; margin-bottom: 16px; }
.bar-row { display: grid; grid-template-columns: 96px 1fr 46px; gap: 10px; align-items: center; font-size: 12px; }
.bar-row .track { height: 7px; border-radius: 4px; background: #ece7dd; overflow: hidden; }
.bar-row .fill { height: 100%; border-radius: 4px; }
.bar-row .val { text-align: right; font-variant-numeric: tabular-nums; color: var(--ink-soft); }
.persona dl { margin: 0; display: grid; gap: 10px; }
.persona dt {
  font: 500 10.5px/1 ui-monospace, monospace; text-transform: uppercase;
  letter-spacing: .1em; color: var(--muted); margin-bottom: 4px;
}
.persona dd { margin: 0; font-size: 13.5px; color: var(--ink-soft); }
.two { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
.note-box {
  background: #f1ede3; border-left: 3px solid var(--warm); border-radius: 0 10px 10px 0;
  padding: 16px 20px; color: var(--ink-soft); font-size: 13.5px;
}
.note-box strong { color: var(--ink); }
ol.steps { margin: 0; padding-left: 0; list-style: none; counter-reset: step; display: grid; gap: 12px; }
ol.steps li {
  counter-increment: step; position: relative; padding-left: 38px; color: var(--ink-soft); font-size: 14px;
}
ol.steps li::before {
  content: counter(step, decimal-leading-zero); position: absolute; left: 0; top: 1px;
  font: 500 11px/20px ui-monospace, monospace; color: var(--warm);
  width: 26px; height: 20px; text-align: center; border: 1px solid var(--line); border-radius: 6px;
  background: var(--card);
}
ol.steps strong { color: var(--ink); }
footer { border-top: 1px solid var(--line); padding-top: 22px; color: var(--muted); font-size: 12.5px; }
footer a { color: var(--accent); }
@media (max-width: 720px) { .two { grid-template-columns: 1fr; } .wrap { padding: 0 18px 64px; } }
@media print { body { background: #fff; } .persona, .kpi { break-inside: avoid; } }
"""


def _fmt(value: float, digits: int = 1, prefix: str = "", suffix: str = "") -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "—"
    return f"{prefix}{value:,.{digits}f}{suffix}"


def _table(headers: list[str], rows: list[list[str]], name_column: bool = True) -> str:
    head = "".join(f"<th>{html.escape(h)}</th>" for h in headers)
    body_rows = []
    for row in rows:
        cells = []
        for index, cell in enumerate(row):
            klass = ' class="name"' if (index == 0 and name_column) else ""
            cells.append(f"<td{klass}>{cell}</td>")
        body_rows.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table></div>'


def _persona_card(row: pd.Series, colour: str, max_share: float, max_revenue: float) -> str:
    def bar(label: str, value: float, cap: float, fill: str) -> str:
        width = 0.0 if cap <= 0 else min(100.0, value / cap * 100.0)
        return (
            f'<div class="bar-row"><span>{label}</span>'
            f'<span class="track"><span class="fill" style="width:{width:.1f}%;background:{fill}"></span></span>'
            f'<span class="val">{value:.0f}%</span></div>'
        )

    return f"""
    <article class="persona">
      <div class="top">
        <h3>{html.escape(row['segment'])}</h3>
        <span class="size">{int(row['customers']):,} people</span>
      </div>
      <div class="rule" style="background:{colour}"></div>
      <div class="bars">
        {bar('customers', float(row['share_pct']), max_share, '#c9c3b6')}
        {bar('revenue', float(row['revenue_share_pct']), max_revenue, colour)}
      </div>
      <dl>
        <div><dt>What they look like</dt><dd>
          Last order {row['recency_days']:.0f} days ago · {row['orders']:.0f} orders ·
          {row['aov']:,.0f} avg basket · {row['discount_share'] * 100:.0f}% of spend discounted
        </dd></div>
        <div><dt>Goal</dt><dd>{html.escape(str(row['goal']))}</dd></div>
        <div><dt>Do next</dt><dd>{html.escape(str(row['actions']))}</dd></div>
        <div><dt>Risk</dt><dd>{html.escape(str(row['risk']))}</dd></div>
      </dl>
    </article>
    """


def render_report(
    *,
    profile: pd.DataFrame,
    sweep: pd.DataFrame,
    comparison: pd.DataFrame,
    audit: dict[str, int],
    metrics: dict[str, float | str],
    figures: dict[str, Path],
    z: pd.DataFrame,
    seed: int,
    generated_at: str,
    source_name: str,
    benchmark_note: str,
) -> str:
    """Assemble the single-file HTML report."""
    colours = _colour_map(profile)
    max_share = float(profile["share_pct"].max())
    max_revenue = float(profile["revenue_share_pct"].max())

    kpi_cards = [
        ("Customers", f"{metrics['customers']:,}", "after cleaning"),
        ("Segments", f"{metrics['n_segments']}", f"k chosen by silhouette"),
        ("Silhouette", _fmt(float(metrics["silhouette"]), 3), "1.0 = perfectly separated"),
        ("Stability", _fmt(float(metrics["stability"]), 2), "mean ARI, bootstrap reruns"),
        ("Archetype recovery", _fmt(float(metrics["ari"]), 2), "ARI vs known truth"),
        ("Revenue concentration", f"{metrics['top_revenue_share']:.0f}%", html.escape(str(metrics['top_revenue_segment']))),
    ]
    kpis = "".join(
        f'<div class="kpi"><div class="label">{html.escape(label)}</div>'
        f'<div class="value">{value}</div><div class="note">{note}</div></div>'
        for label, value, note in kpi_cards
    )

    persona_cards = "".join(
        _persona_card(row, colours[int(row["segment_id"])], max_share, max_revenue)
        for _, row in profile.iterrows()
    )

    segment_rows = []
    for _, row in profile.iterrows():
        colour = colours[int(row["segment_id"])]
        segment_rows.append(
            [
                f'<span class="swatch" style="background:{colour}"></span>{html.escape(str(row["segment"]))}',
                f"{int(row['customers']):,}",
                _fmt(float(row["share_pct"]), 1, suffix="%"),
                _fmt(float(row["revenue_share_pct"]), 1, suffix="%"),
                _fmt(float(row["recency_days"]), 0),
                _fmt(float(row["orders"]), 1),
                _fmt(float(row["monetary"]), 0, prefix="$"),
                _fmt(float(row["aov"]), 0, prefix="$"),
                _fmt(float(row["discount_share"]) * 100, 0, suffix="%"),
                _fmt(float(row["tenure_months"]), 0),
                _fmt(float(row["support_tickets"]), 1),
            ]
        )

    sweep_rows = [
        [
            str(int(row["k"])),
            _fmt(float(row["inertia"]), 0),
            _fmt(float(row["min_size_pct"]), 1, suffix="%"),
            _fmt(float(row["silhouette"]), 3),
            _fmt(float(row["davies_bouldin"]), 3),
            _fmt(float(row["calinski_harabasz"]), 0),
        ]
        for _, row in sweep.iterrows()
    ]

    comparison_rows = [
        [
            html.escape(str(row["algorithm"])),
            str(int(row["clusters"])),
            _fmt(float(row["noise_pct"]), 1, suffix="%"),
            _fmt(float(row["silhouette"]), 3),
            _fmt(float(row["davies_bouldin"]), 3),
            _fmt(float(row["calinski_harabasz"]), 0),
            _fmt(float(row["ari"]), 2),
        ]
        for _, row in comparison.iterrows()
    ]

    audit_rows = [
        ["Rows in the extract", f"{audit.get('rows_in', 0):,}"],
        ["Duplicate rows removed", f"{audit.get('duplicate_rows', 0):,}"],
        ["Rows with impossible values", f"{audit.get('invalid_rows', 0):,}"],
        ["Missing values imputed (median)", f"{audit.get('imputed_values', 0):,}"],
        ["Spend / volume values winsorised", f"{audit.get('aov_clipped', 0) + audit.get('orders_clipped', 0) + audit.get('monetary_clipped', 0):,}"],
        ["Rows modelled", f"{audit.get('rows_out', 0):,}"],
    ]

    fig_model = figure_markup(
        figures["model_selection"],
        "Left: inertia falls with k, with no sharp knee. Right: silhouette peaks where the segments are most distinct — that peak sets k.",
    )
    fig_map = figure_markup(
        figures["segment_map"],
        "Every dot is a customer projected onto the first two principal components; crosses are segment centroids. Overlap is expected — real customers do not sit in neat blobs. The view is clipped to the 0.5–99.5 percentile so a few drifted outliers do not flatten it.",
    )
    fig_heat = figure_markup(
        figures["heatmap"],
        "Each cell is a segment mean in standard deviations from the whole base, which is exactly what the naming rules read.",
    )
    fig_rfm = figure_markup(
        figures["rfm"],
        "Recency against lifetime spend. The upper-left quadrant is the at-risk money; the lower-right is a list to prune.",
    )
    fig_revenue = figure_markup(
        figures["revenue"],
        "Grey bars are share of customers, coloured bars are share of revenue. A segment that is 20% of people and 5% of revenue should not get 20% of the budget.",
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Customer segmentation · unsupervised analysis</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=Iowan+Old+Style&family=Inter:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet" />
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">Unsupervised machine learning · customer analytics</div>
    <h1>Who your customers actually are</h1>
    <p class="dek">
      A segmentation of {metrics['customers']:,} retail customers into {metrics['n_segments']} actionable
      groups, learned from recency, frequency, spend and behavioural friction — no labels, no
      hand-written rules. This report covers the cleaning, the choice of k, four competing
      algorithms, and what each segment is worth.
    </p>
    <div class="hero-nav">
      <a class="chip" href="{DASHBOARD_FILENAME}">Open the interactive explorer →</a>
    </div>
    <div class="chips">
      <span class="chip">source · {html.escape(source_name)}</span>
      <span class="chip">algorithms · K-Means, GMM, Ward, DBSCAN</span>
      <span class="chip">validation · silhouette + bootstrap stability</span>
      <span class="chip">seed {seed}</span>
      <span class="chip">{html.escape(generated_at)}</span>
    </div>
  </header>

  <section>
    <h2><span class="num">01 — Summary</span>Six numbers that frame the rest</h2>
    <p class="lede">
      The segments separate cleanly enough to act on (silhouette {_fmt(float(metrics['silhouette']), 3)}) and
      come back largely unchanged when the customers are resampled (mean ARI
      {_fmt(float(metrics['stability']), 2)}), so the boundaries are a property of the base,
      not of one lucky initialisation.
    </p>
    <div class="kpis">{kpis}</div>
  </section>

  <section>
    <h2><span class="num">02 — Method</span>From a raw extract to a segment</h2>
    <p class="lede">
      The pipeline is deterministic end to end. Each step exists to remove a specific way this
      analysis usually goes wrong.
    </p>
    <ol class="steps">
      <li><strong>Clean.</strong> De-duplicate on <code>customer_id</code>, drop impossible rows
        (negative orders, zero spend), impute medians, then winsorise spend and volume at the
        1st/99th percentile. {audit.get('rows_in', 0):,} rows in, {audit.get('rows_out', 0):,} modelled.</li>
      <li><strong>Engineer.</strong> Ten features: recency, frequency, monetary value, average basket,
        discount share, return rate, tenure, order cadence, support contacts and browsing effort per order.</li>
      <li><strong>Transform.</strong> <code>log1p</code> on the skewed money columns, then z-score
        everything. Without this, one column (spend) sets every distance.</li>
      <li><strong>Select k.</strong> Sweep k = 3…8, score each with silhouette, Davies-Bouldin and
        Calinski-Harabasz, and take the silhouette peak.</li>
      <li><strong>Compare.</strong> Fit K-Means, a Gaussian mixture, Ward hierarchical clustering and
        DBSCAN on the same matrix; choose K-Means for interpretability and stability.</li>
      <li><strong>Validate.</strong> Bootstrap resampling for stability, and on the synthetic benchmark,
        adjusted Rand index against the known generating archetypes.</li>
      <li><strong>Profile &amp; name.</strong> Segment means as z-scores drive a rule tree that names
        each group and attaches a playbook.</li>
    </ol>
  </section>

  <section>
    <h2><span class="num">03 — Data quality</span>What the cleaning pass removed</h2>
    <p class="lede">
      The raw extract is deliberately imperfect, because a segmentation built on an unexamined
      table is the most common failure mode in this kind of project.
    </p>
    {_table(["Cleaning step", "Rows / values"], audit_rows)}
  </section>

  <section>
    <h2><span class="num">04 — Model selection</span>Why {int(metrics['n_segments'])} segments</h2>
    <p class="lede">
      Inertia always falls as k rises, so the elbow alone cannot pick k. The silhouette peak at
      k = {int(metrics['n_segments'])} is the decision; Davies-Bouldin and Calinski-Harabasz are shown
      alongside for agreement. k values whose smallest segment is under 2% of the base are excluded
      first — a 30-person segment cannot carry its own strategy, however well separated it is.
    </p>
    {_table(["k", "Inertia", "Smallest segment", "Silhouette", "Davies-Bouldin", "Calinski-Harabasz"], sweep_rows)}
    {fig_model}
  </section>

  <section>
    <h2><span class="num">05 — Algorithm comparison</span>The same data, four assumptions</h2>
    <p class="lede">
      K-Means wins on every internal metric and recovers the generating structure best, so it is the
      model behind the segments below. DBSCAN is instructive: it finds the dense cores and labels
      the in-between customers as noise rather than inventing a segment for them — which is arguably
      more honest, and a good reason to check whether a segment is just a leftover.
    </p>
    {_table(
        ["Algorithm", "Clusters", "Noise", "Silhouette", "Davies-Bouldin", "Calinski-Harabasz", "ARI vs truth"],
        comparison_rows,
    )}
    <div class="note-box">
      <strong>Reading this table.</strong> Silhouette and Davies-Bouldin are relative, not absolute:
      a silhouette of 0.3 on ten behavioural features is a usable segmentation. DBSCAN's ARI is
      computed only over the non-noise points, so it is not directly comparable.
    </div>
  </section>

  <section>
    <h2><span class="num">06 — The segments</span>Where they sit and what they mean</h2>
    {fig_map}
  </section>

  <section>
    <h2><span class="num">07 — Personas</span>One card per segment</h2>
    <p class="lede">
      Names are produced by a rule tree over the z-scores, so re-running the pipeline re-derives
      them instead of relying on labels typed by hand.
    </p>
    <div class="personas">{persona_cards}</div>
  </section>

  <section>
    <h2><span class="num">08 — Profiles</span>The shape of each group</h2>
    {fig_heat}
    {fig_rfm}
    {fig_revenue}
  </section>

  <section>
    <h2><span class="num">09 — Segment table</span>Every number, one place</h2>
    {_table(
        ["Segment", "Customers", "Share", "Revenue share", "Recency (d)", "Orders", "Monetary", "Avg basket", "Discounted", "Tenure (mo)", "Tickets"],
        segment_rows,
    )}
  </section>

  <section>
    <h2><span class="num">10 — Limitations</span>What this analysis does not claim</h2>
    <div class="note-box">
      <p style="margin:0 0 10px"><strong>{html.escape(benchmark_note)}</strong></p>
      <p style="margin:0 0 10px">
        Correlation, not causation: a segment does not tell you what would happen if you changed
        someone's behaviour. Segments drift — recency and discount share move month to month — so
        this model should be refitted on a schedule and the assignment tracked over time.
      </p>
      <p style="margin:0">
        Distance-based clustering also treats features as equally important after scaling. If
        revenue matters more than browsing effort, weight <code>monetary</code> up and refit; the
        pipeline exposes the matrix, so that is a one-line change.
      </p>
    </div>
  </section>

  <footer>
    Generated by <code>python -m segmentation</code> · {html.escape(generated_at)} ·
    figures in <code>reports/figures</code>, per-customer assignments in <code>reports/segments.csv</code>.
    <br />Prefer to poke at the data? <a href="{DASHBOARD_FILENAME}">Open the interactive explorer</a>.
  </footer>
</div>
</body>
</html>
"""
