"""Shared constants: paths, feature lists, plot palette."""

from __future__ import annotations

from pathlib import Path

RANDOM_STATE = 7
N_CUSTOMERS = 2400

# Output file names. Both reports cross-link, so they are defined once.
REPORT_FILENAME = "segmentation_report.html"
DASHBOARD_FILENAME = "dashboard.html"

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
RAW_CSV = DATA_DIR / "raw" / "customers.csv"
ARCHETYPE_CSV = DATA_DIR / "raw" / "archetypes.csv"
REPORTS_DIR = PROJECT_ROOT / "reports"

# Columns that must be numeric before any modelling happens.
RAW_NUMERIC = [
    "age",
    "tenure_months",
    "recency_days",
    "orders",
    "aov",
    "discount_share",
    "return_rate",
    "sessions_per_order",
    "support_tickets",
]

RAW_CATEGORICAL = ["gender", "region", "channel"]

# Engineered features fed to the clustering algorithms, in report order.
CLUSTER_FEATURES = [
    "recency_days",
    "orders",
    "monetary",
    "aov",
    "discount_share",
    "return_rate",
    "tenure_months",
    "orders_per_month",
    "support_tickets",
    "sessions_per_order",
]

# Features that get a log1p transform before scaling (right-skewed spend/volume).
LOG_FEATURES = ["monetary", "aov"]

# Segment colours, assigned in order of cluster size (largest first).
SEGMENT_PALETTE = [
    "#2f6f6b",
    "#c2703d",
    "#5b6bab",
    "#8c5a8f",
    "#b08a2e",
    "#4d7d4a",
    "#a4544b",
    "#6d6a63",
]

PLOT_STYLE = {
    "figure.dpi": 170,
    "savefig.dpi": 170,
    "font.size": 9,
    "font.family": "DejaVu Sans",
    "axes.facecolor": "white",
    "figure.facecolor": "white",
    "axes.edgecolor": "#d9d5cc",
    "axes.labelcolor": "#3a3833",
    "axes.titleweight": "bold",
    "axes.titlesize": 10.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#efebe3",
    "grid.linewidth": 0.8,
    "text.color": "#24231f",
    "xtick.color": "#6b675f",
    "ytick.color": "#6b675f",
    "legend.frameon": False,
}
