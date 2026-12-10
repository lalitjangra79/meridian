"""A single-file interactive dashboard over ``reports/segments.csv``.

No server, no CDN, no build step: the CSV is embedded as JSON and the charts are
plain SVG driven by vanilla JavaScript, so double-clicking the file works
offline and next to the static report.

    from segmentation.dashboard import build_dashboard
    build_dashboard("reports/segments.csv", "reports")

Features: multi-select segment, region and channel filters, recency-vs-spend
scatter with hover details, and KPIs plus a per-segment table recomputed for
whatever is selected.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from .config import DASHBOARD_FILENAME, REPORT_FILENAME, SEGMENT_PALETTE


def _value_counts(series: pd.Series) -> list[dict]:
    """Distinct values with their base counts, most common first."""
    counts = series.astype(str).value_counts()
    return [{"name": str(name), "count": int(count)} for name, count in counts.items()]


def _payload(segments: pd.DataFrame) -> dict:
    """Compact rows: short keys keep the embedded JSON small."""
    frame = segments.copy()
    points = [
        {
            "i": str(row.customer_id),
            "s": int(row.segment_id),
            "r": int(row.recency_days),
            "o": int(row.orders),
            "m": round(float(row.monetary), 2),
            "a": round(float(row.aov), 2),
            "d": round(float(row.discount_share), 3),
            "rt": round(float(row.return_rate), 3),
            "t": int(row.tenure_months),
            "k": int(row.support_tickets),
            "sp": round(float(row.sessions_per_order), 2),
            "age": int(row.age),
            "g": str(row.gender),
            "reg": str(row.region),
            "ch": str(row.channel),
        }
        for row in frame.itertuples(index=False)
    ]

    ordered = (
        frame.groupby(["segment_id", "segment"]).size().reset_index(name="count")
        .sort_values("segment_id")
    )
    segment_rows = [
        {
            "sid": int(row.segment_id),
            "name": str(row.segment),
            "count": int(row.count),
            "color": SEGMENT_PALETTE[int(row.segment_id) % len(SEGMENT_PALETTE)],
        }
        for row in ordered.itertuples(index=False)
    ]

    return {
        "points": points,
        "segments": segment_rows,
        "regions": _value_counts(frame["region"]),
        "channels": _value_counts(frame["channel"]),
        "base_count": len(points),
        "source": "reports/segments.csv",
        "generated": date.today().strftime("%d %B %Y"),
        "features": 10,
    }


def build_dashboard(
    segments_csv: str | Path = "reports/segments.csv",
    out_dir: str | Path = "reports",
    filename: str = DASHBOARD_FILENAME,
) -> Path:
    """Render the dashboard from the segment assignments and return its path."""
    source = Path(segments_csv)
    if not source.exists():
        raise FileNotFoundError(f"no segment assignments at {source}; run the pipeline first")

    payload = _payload(pd.read_csv(source))
    destination = Path(out_dir) / filename
    destination.parent.mkdir(parents=True, exist_ok=True)

    serialized = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    page = (
        TEMPLATE.replace("__PAYLOAD__", serialized)
        .replace("__CUSTOMERS__", f"{payload['base_count']:,}")
        .replace("__SEGMENTS__", str(len(payload["segments"])))
        .replace("__GENERATED__", payload["generated"])
        .replace("__REPORT__", REPORT_FILENAME)
    )
    destination.write_text(page, encoding="utf-8")
    return destination


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Segment explorer · customer segmentation</title>
<style>
:root {
  --ink: #211f1b; --soft: #55514a; --muted: #827c71;
  --paper: #f6f2ea; --card: #fffdf8; --line: #e2dcd0; --accent: #2f6f6b; --warm: #c2703d;
}
* { box-sizing: border-box; }
html, body { margin: 0; }
body {
  background: var(--paper); color: var(--ink);
  font: 15px/1.6 "Segoe UI", Inter, system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.wrap { max-width: 1080px; margin: 0 auto; padding: 0 26px 90px; }
header { padding: 54px 0 26px; border-bottom: 1px solid var(--line); margin-bottom: 30px; }
.eyebrow {
  font: 500 12px/1 ui-monospace, "Cascadia Mono", Consolas, monospace;
  letter-spacing: .18em; text-transform: uppercase; color: var(--warm); margin-bottom: 16px;
}
h1 {
  font-family: "Iowan Old Style", "Palatino Linotype", Georgia, serif;
  font-size: clamp(30px, 4.4vw, 46px); line-height: 1.06; letter-spacing: -.02em;
  font-weight: 500; margin: 0 0 14px;
}
.dek { color: var(--soft); max-width: 68ch; margin: 0; }
.meta { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 22px; }
.meta span, .meta a {
  font: 500 12px/1 ui-monospace, Consolas, monospace; padding: 7px 11px; border-radius: 999px;
  background: var(--card); border: 1px solid var(--line); color: var(--soft);
  text-decoration: none;
}
.meta a { color: var(--accent); border-color: #bfd3d0; background: #f0f6f4; }
.meta a:hover { background: #e4efec; border-color: #a9c8c4; }
section { margin: 0 0 38px; }
h2 {
  font-family: "Iowan Old Style", Georgia, serif; font-size: 22px; font-weight: 500;
  margin: 0 0 4px; letter-spacing: -.01em;
}
h2 .num {
  display: block; font: 500 11px/1 ui-monospace, Consolas, monospace; color: var(--muted);
  letter-spacing: .12em; margin-bottom: 9px;
}
.lede { color: var(--soft); font-size: 14px; margin: 0 0 16px; max-width: 78ch; }
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(152px, 1fr)); gap: 11px; }
.kpi { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 15px 17px; }
.kpi .label {
  font: 500 10.5px/1.3 ui-monospace, Consolas, monospace; text-transform: uppercase;
  letter-spacing: .1em; color: var(--muted);
}
.kpi .value {
  font-family: "Iowan Old Style", Georgia, serif; font-size: 27px; line-height: 1.15;
  margin-top: 7px; font-variant-numeric: tabular-nums;
}
.kpi .note { font-size: 11.5px; color: var(--muted); margin-top: 3px; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.filter-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: flex-start; margin-bottom: 9px; }
.filter-row .filters { flex: 1; min-width: 200px; }
.filter-label {
  font: 500 10.5px/1 ui-monospace, Consolas, monospace; text-transform: uppercase;
  letter-spacing: .1em; color: var(--muted); min-width: 58px; padding-top: 10px;
}
.chip {
  display: inline-flex; align-items: center; gap: 8px; cursor: pointer;
  font: 500 13px/1 "Segoe UI", system-ui, sans-serif; padding: 9px 13px; border-radius: 999px;
  background: var(--card); border: 1px solid var(--line); color: var(--muted);
  transition: color .12s, border-color .12s, background .12s;
}
.chip:hover { border-color: #c9c2b3; color: var(--soft); }
.chip.on { color: var(--ink); background: #fff; border-color: #cfc8b9; box-shadow: 0 1px 2px rgba(40,35,28,.06); }
.chip .dot { width: 10px; height: 10px; border-radius: 50%; opacity: .3; }
.chip.on .dot { opacity: 1; }
.chip b { font-weight: 600; color: var(--muted); font-variant-numeric: tabular-nums; }
.chip.on b { color: var(--soft); }
.chip:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.ghost {
  font: 500 12.5px/1 "Segoe UI", system-ui, sans-serif; cursor: pointer; color: var(--soft);
  background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 9px 10px;
}
.ghost:hover { border-color: var(--line); background: var(--card); }
.hint { font-size: 12px; color: var(--muted); margin-left: auto; font-variant-numeric: tabular-nums; }
.panel { background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 12px 6px 6px; }
#scatter { display: block; width: 100%; height: auto; }
#scatter circle { transition: r .08s ease-out, fill-opacity .08s ease-out; }
.empty {
  font-size: 14px; color: var(--muted); text-align: center; padding: 40px 20px;
}
.table-wrap { border: 1px solid var(--line); border-radius: 14px; overflow: hidden; background: var(--card); }
table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
th {
  text-align: right; padding: 12px; background: #faf7f0; border-bottom: 1px solid var(--line);
  font: 500 10.5px/1.3 ui-monospace, Consolas, monospace; text-transform: uppercase;
  letter-spacing: .08em; color: var(--muted); white-space: nowrap;
}
th:first-child, td:first-child { text-align: left; }
td { padding: 10px 12px; text-align: right; border-bottom: 1px solid #efeae1; font-variant-numeric: tabular-nums; }
tbody tr:last-child td { border-bottom: 0; }
tr.total td { background: #faf7f0; font-weight: 600; border-top: 1px solid var(--line); }
.seg { display: inline-flex; align-items: center; gap: 9px; font-weight: 600; white-space: nowrap; }
.seg i { width: 9px; height: 9px; border-radius: 3px; display: inline-block; }
.tip {
  position: fixed; top: 0; left: 0; z-index: 20; pointer-events: none;
  background: #26231e; color: #f7f3ea; border-radius: 10px; padding: 11px 13px;
  font-size: 12px; line-height: 1.5; box-shadow: 0 10px 26px rgba(30,26,20,.28);
  max-width: 260px;
}
.tip .who { font-weight: 600; margin-bottom: 6px; }
.tip dl { display: grid; grid-template-columns: auto auto; gap: 2px 12px; margin: 0; }
.tip dt { color: #b8b1a3; }
.tip dd { margin: 0; text-align: right; font-variant-numeric: tabular-nums; }
footer { border-top: 1px solid var(--line); padding-top: 20px; color: var(--muted); font-size: 12.5px; }
footer a { color: var(--accent); }
code { font: 12.5px ui-monospace, Consolas, monospace; background: #ece7dd; padding: 1px 5px; border-radius: 4px; }
@media (max-width: 720px) { .wrap { padding: 0 16px 64px; } .hint { margin-left: 0; } }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="eyebrow">Unsupervised segmentation · explorer</div>
    <h1>Segment explorer</h1>
    <p class="dek">
      Filter the customer base by segment, region and channel, and watch the KPIs, the
      recency-vs-spend map and the per-segment table respond. Every number is recomputed
      from the assignments in <code>reports/segments.csv</code>; nothing here phones home.
    </p>
    <div class="meta">
      <span>__CUSTOMERS__ customers</span>
      <span>__SEGMENTS__ segments</span>
      <span>source · segments.csv</span>
      <span>generated __GENERATED__</span>
      <a href="__REPORT__">full written report →</a>
    </div>
  </header>

  <section>
    <h2><span class="num">01 — Selection</span>Narrow the customer base</h2>
    <p class="lede">
      Three independent filters — a customer must match all of them. Filter values
      combine with AND, chips inside one row combine with OR.
    </p>
    <div class="filter-row">
      <span class="filter-label">Segment</span>
      <div class="filters" id="chips"></div>
    </div>
    <div class="filter-row">
      <span class="filter-label">Region</span>
      <div class="filters" id="regions"></div>
    </div>
    <div class="filter-row">
      <span class="filter-label">Channel</span>
      <div class="filters" id="channels"></div>
    </div>
    <div class="filters" style="margin-top:12px">
      <button class="ghost" id="all">Select all</button>
      <button class="ghost" id="none">Clear</button>
      <span class="hint" id="selection-note"></span>
    </div>
  </section>

  <section>
    <h2><span class="num">02 — KPIs</span>What the selection is worth</h2>
    <div class="kpis" id="kpis"></div>
  </section>

  <section>
    <h2><span class="num">03 — Map</span>Recency against lifetime spend</h2>
    <p class="lede">
      One dot per customer; colour is the segment. Hover a dot for that customer's detail.
      Upper-left is recent and high value — the group worth protecting.
    </p>
    <div class="panel"><svg id="scatter" viewBox="0 0 980 540" role="img"
      aria-label="Scatter plot of recency against lifetime spend, coloured by segment"></svg></div>
  </section>

  <section>
    <h2><span class="num">04 — Per-segment</span>Side by side</h2>
    <div id="table"></div>
  </section>

  <footer>
    Built from <code>reports/segments.csv</code> by <code>python run.py</code> · open this file
    directly, no server needed. The written analysis is in
    <a href="__REPORT__">the segmentation report →</a>
  </footer>
</div>
<div class="tip" id="tip" hidden></div>

<script>
const DATA = __PAYLOAD__;

const $ = (selector) => document.querySelector(selector);
const segmentState = new Set(DATA.segments.map((segment) => segment.sid));
const regionState = new Set(DATA.regions.map((region) => region.name));
const channelState = new Set(DATA.channels.map((channel) => channel.name));
const colourOf = new Map(DATA.segments.map((segment) => [segment.sid, segment.color]));
const nameOf = new Map(DATA.segments.map((segment) => [segment.sid, segment.name]));
const byId = new Map(DATA.points.map((point) => [point.i, point]));
const baseCount = DATA.points.length;
const totalRevenue = DATA.points.reduce((sum, point) => sum + point.m, 0);

const money = (value) => "$" + Math.round(value).toLocaleString("en-US");
const num = (value, digits = 0) =>
  value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const pct = (value, digits = 1) => num(value, digits) + "%";
const esc = (value) =>
  String(value).replace(/[&<>"']/g, (character) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]));

function matches(point) {
  return segmentState.has(point.s) && regionState.has(point.reg) && channelState.has(point.ch);
}

function selectedRows() {
  return DATA.points.filter(matches);
}

function aggregate(list) {
  const n = list.length;
  if (!n) return { n: 0, revenue: 0, recency: 0, orders: 0, basket: 0, discount: 0, tenure: 0 };
  const revenue = list.reduce((sum, point) => sum + point.m, 0);
  const orders = list.reduce((sum, point) => sum + point.o, 0);
  return {
    n,
    revenue,
    recency: list.reduce((sum, point) => sum + point.r, 0) / n,
    orders: orders / n,
    basket: revenue / Math.max(orders, 1),
    discount: list.reduce((sum, point) => sum + point.d, 0) / n,
    tenure: list.reduce((sum, point) => sum + point.t, 0) / n,
  };
}

/* ---------------- filter chips ---------------- */
function chip({ on, label, count, attrs, colour }) {
  return `<button class="chip${on ? " on" : ""}" ${attrs} aria-pressed="${on}">${
    colour ? `<span class="dot" style="background:${colour}"></span>` : ""
  }${esc(label)} <b>${num(count)}</b></button>`;
}

function renderFilters() {
  $("#chips").innerHTML = DATA.segments
    .map((segment) =>
      chip({
        on: segmentState.has(segment.sid),
        label: segment.name,
        count: segment.count,
        attrs: `data-sid="${segment.sid}"`,
        colour: segment.color,
      }),
    )
    .join("");
  $("#regions").innerHTML = DATA.regions
    .map((region) =>
      chip({
        on: regionState.has(region.name),
        label: region.name,
        count: region.count,
        attrs: `data-reg="${esc(region.name)}"`,
      }),
    )
    .join("");
  $("#channels").innerHTML = DATA.channels
    .map((channel) =>
      chip({
        on: channelState.has(channel.name),
        label: channel.name,
        count: channel.count,
        attrs: `data-ch="${esc(channel.name)}"`,
      }),
    )
    .join("");
}

/* ---------------- KPI cards ---------------- */
function renderKpis(list) {
  const stats = aggregate(list);
  const cards = [
    ["Customers", num(stats.n), pct((stats.n / baseCount) * 100) + " of base"],
    ["Revenue", money(stats.revenue), pct(totalRevenue ? (stats.revenue / totalRevenue) * 100 : 0) + " of total"],
    ["Avg lifetime spend", money(stats.n ? stats.revenue / stats.n : 0), "per customer"],
    ["Avg recency", num(stats.recency) + " d", "since last order"],
    ["Avg orders", num(stats.orders, 1), "per customer"],
    ["Avg discount", pct(stats.discount * 100), "of order value"],
  ];
  $("#kpis").innerHTML = cards
    .map(
      ([label, value, note]) =>
        `<div class="kpi"><div class="label">${label}</div>
         <div class="value">${value}</div><div class="note">${note}</div></div>`,
    )
    .join("");
}

/* ---------------- scatter ---------------- */
const W = 980;
const H = 540;
const M = { top: 26, right: 26, bottom: 58, left: 76 };
const recencyMax = Math.max(...DATA.points.map((point) => point.r)) * 1.04;
const spendValues = DATA.points.map((point) => point.m);
const spendMin = Math.min(...spendValues) * 0.85;
const spendMax = Math.max(...spendValues) * 1.15;
const logMin = Math.log10(spendMin);
const logMax = Math.log10(spendMax);

const scaleX = (value) => M.left + (value / recencyMax) * (W - M.left - M.right);
const scaleY = (value) => {
  const clamped = Math.max(value, spendMin);
  const ratio = (Math.log10(clamped) - logMin) / (logMax - logMin);
  return H - M.bottom - ratio * (H - M.top - M.bottom);
};

function renderScatter(list) {
  const axisColour = "#d9d5cc";
  const gridColour = "#efebe3";
  const labelColour = "#6b675f";
  const yTicks = [50, 100, 200, 300, 500, 1000, 2000, 3000, 5000, 10000, 20000].filter(
    (tick) => tick >= spendMin && tick <= spendMax,
  );
  const xTicks = [];
  for (let tick = 0; tick <= recencyMax; tick += 50) xTicks.push(tick);

  let markup = "";
  markup += yTicks
    .map(
      (tick) =>
        `<line x1="${M.left}" x2="${W - M.right}" y1="${scaleY(tick)}" y2="${scaleY(tick)}"
          stroke="${gridColour}" />`,
    )
    .join("");
  markup += xTicks
    .map(
      (tick) =>
        `<line x1="${scaleX(tick)}" x2="${scaleX(tick)}" y1="${M.top}" y2="${H - M.bottom}"
          stroke="${gridColour}" />`,
    )
    .join("");
  markup += `<line x1="${M.left}" x2="${W - M.right}" y1="${H - M.bottom}" y2="${H - M.bottom}" stroke="${axisColour}" />
    <line x1="${M.left}" x2="${M.left}" y1="${M.top}" y2="${H - M.bottom}" stroke="${axisColour}" />`;

  markup += yTicks
    .map(
      (tick) =>
        `<text x="${M.left - 10}" y="${scaleY(tick) + 3.5}" text-anchor="end"
          fill="${labelColour}" font-size="11">${num(tick)}</text>`,
    )
    .join("");
  markup += xTicks
    .map(
      (tick) =>
        `<text x="${scaleX(tick)}" y="${H - M.bottom + 22}" text-anchor="middle"
          fill="${labelColour}" font-size="11">${tick}</text>`,
    )
    .join("");

  markup += `<text x="${(W - M.right + M.left) / 2}" y="${H - 12}" text-anchor="middle"
      fill="#3a3833" font-size="12">recency — days since last order</text>
    <text x="20" y="${(H - M.bottom + M.top) / 2}" text-anchor="middle" fill="#3a3833"
      font-size="12" transform="rotate(-90 20 ${(H - M.bottom + M.top) / 2})">
      lifetime spend (log scale)</text>`;

  markup += list
    .map(
      (point) =>
        `<circle cx="${scaleX(point.r).toFixed(1)}" cy="${scaleY(point.m).toFixed(1)}" r="2.6"
          fill="${colourOf.get(point.s)}" fill-opacity="0.55" data-i="${esc(point.i)}" />`,
    )
    .join("");

  $("#scatter").innerHTML = markup;
}

/* ---------------- per-segment table ---------------- */
function renderTable(list) {
  const host = $("#table");
  if (!list.length) {
    host.innerHTML = `<div class="panel"><p class="empty">Nothing matches these filters — widen the selection above.</p></div>`;
    return;
  }

  const groups = DATA.segments
    .filter((segment) => segmentState.has(segment.sid))
    .map((segment) => ({
      segment,
      stats: aggregate(list.filter((point) => point.s === segment.sid)),
    }))
    .filter((group) => group.stats.n > 0)
    .sort((a, b) => b.stats.revenue - a.stats.revenue);

  const total = aggregate(list);
  const row = (label, colour, stats) => `
    <tr>
      <td><span class="seg">${colour ? `<i style="background:${colour}"></i>` : ""}${label}</span></td>
      <td>${num(stats.n)}</td>
      <td>${pct((stats.n / baseCount) * 100)}</td>
      <td>${money(stats.revenue)}</td>
      <td>${pct(totalRevenue ? (stats.revenue / totalRevenue) * 100 : 0)}</td>
      <td>${num(stats.recency)} d</td>
      <td>${num(stats.orders, 1)}</td>
      <td>${money(stats.basket)}</td>
      <td>${pct(stats.discount * 100)}</td>
      <td>${num(stats.tenure, 0)}</td>
    </tr>`;

  host.innerHTML = `
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Segment</th><th>Customers</th><th>% base</th><th>Revenue</th>
            <th>Rev share</th><th>Recency</th><th>Orders</th><th>Avg basket</th>
            <th>Discounted</th><th>Tenure</th>
          </tr>
        </thead>
        <tbody>
          ${groups.map((group) => row(esc(group.segment.name), group.segment.color, group.stats)).join("")}
          <tr class="total">
            <td><span class="seg">Selection total</span></td>
            <td>${num(total.n)}</td>
            <td>${pct((total.n / baseCount) * 100)}</td>
            <td>${money(total.revenue)}</td>
            <td>${pct(totalRevenue ? (total.revenue / totalRevenue) * 100 : 0)}</td>
            <td>${num(total.recency)} d</td>
            <td>${num(total.orders, 1)}</td>
            <td>${money(total.basket)}</td>
            <td>${pct(total.discount * 100)}</td>
            <td>${num(total.tenure, 0)}</td>
          </tr>
        </tbody>
      </table>
    </div>`;
}

/* ---------------- interaction ---------------- */
function toggleIn(set, value) {
  if (set.has(value)) set.delete(value);
  else set.add(value);
  render();
}

function filterSummary(list) {
  const describe = (on, all, noun) =>
    on === all ? `all ${noun}s` : `${on} of ${all} ${noun}s`;
  return (
    `${num(list.length)} of ${num(baseCount)} customers · ` +
    `${describe(segmentState.size, DATA.segments.length, "segment")} · ` +
    `${describe(regionState.size, DATA.regions.length, "region")} · ` +
    `${describe(channelState.size, DATA.channels.length, "channel")}`
  );
}

function render() {
  const list = selectedRows();
  renderFilters();
  renderKpis(list);
  renderScatter(list);
  renderTable(list);
  $("#selection-note").textContent = filterSummary(list);
}

$("#chips").addEventListener("click", (event) => {
  const chip = event.target.closest("button[data-sid]");
  if (chip) toggleIn(segmentState, Number(chip.dataset.sid));
});
$("#regions").addEventListener("click", (event) => {
  const chip = event.target.closest("button[data-reg]");
  if (chip) toggleIn(regionState, chip.dataset.reg);
});
$("#channels").addEventListener("click", (event) => {
  const chip = event.target.closest("button[data-ch]");
  if (chip) toggleIn(channelState, chip.dataset.ch);
});
$("#all").addEventListener("click", () => {
  DATA.segments.forEach((segment) => segmentState.add(segment.sid));
  DATA.regions.forEach((region) => regionState.add(region.name));
  DATA.channels.forEach((channel) => channelState.add(channel.name));
  render();
});
$("#none").addEventListener("click", () => {
  segmentState.clear();
  regionState.clear();
  channelState.clear();
  render();
});

/* hover detail */
const svg = $("#scatter");
const tip = $("#tip");

function placeTip(event) {
  const pad = 16;
  const box = tip.getBoundingClientRect();
  let x = event.clientX + pad;
  let y = event.clientY + pad;
  if (x + box.width > window.innerWidth - 8) x = event.clientX - box.width - pad;
  if (y + box.height > window.innerHeight - 8) y = event.clientY - box.height - pad;
  tip.style.transform = `translate(${Math.max(8, x)}px, ${Math.max(8, y)}px)`;
}

svg.addEventListener("pointerover", (event) => {
  const dot = event.target.closest("circle[data-i]");
  if (!dot) return;
  dot.setAttribute("r", "5.4");
  dot.setAttribute("fill-opacity", "1");
  const point = byId.get(dot.dataset.i);
  if (!point) return;
  tip.innerHTML = `<div class="who">${esc(point.i)} · ${esc(nameOf.get(point.s))}</div>
    <dl>
      <dt>Recency</dt><dd>${point.r} d</dd>
      <dt>Orders</dt><dd>${point.o}</dd>
      <dt>Lifetime spend</dt><dd>${money(point.m)}</dd>
      <dt>Avg basket</dt><dd>${money(point.a)}</dd>
      <dt>Discounted</dt><dd>${pct(point.d * 100, 0)}</dd>
      <dt>Tenure</dt><dd>${point.t} mo</dd>
      <dt>Channel</dt><dd>${esc(point.ch)}</dd>
      <dt>Region</dt><dd>${esc(point.reg)}</dd>
    </dl>`;
  tip.hidden = false;
  placeTip(event);
});

svg.addEventListener("pointermove", (event) => {
  if (!tip.hidden) placeTip(event);
});

svg.addEventListener("pointerout", (event) => {
  const dot = event.target.closest("circle[data-i]");
  if (!dot) return;
  dot.setAttribute("r", "2.6");
  dot.setAttribute("fill-opacity", "0.55");
  tip.hidden = true;
});

render();
</script>
</body>
</html>
"""
