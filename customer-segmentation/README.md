# Customer segmentation — an unsupervised machine-learning project

Segmenting a retail customer base into groups a business can actually act on,
with no labels anywhere in the model. Recency, frequency, spend, discount
reliance, returns, tenure and service friction go in; named segments, a
per-customer assignment and a written playbook come out.

Everything is reproducible from one command, and the whole analysis — figures,
tables and personas — is compiled into a single offline HTML report.

**Live demo:** <https://reports-lime-three.vercel.app> — the explorer opens at the
root; the written report is at `/segmentation_report`. Both are the same static
files as in `reports/`, hosted on Vercel.

```
2,395 customers · 10 behavioural features · 6 segments
silhouette 0.392 · bootstrap stability 0.995 · archetype recovery 0.929
Champions: 12% of customers → 46% of revenue
```

## Quickstart

```sh
python -m venv .venv                 # skip if you already have one
.venv/Scripts/python.exe -m pip install -r requirements.txt   # POSIX: .venv/bin/python

python run.py                        # generates the data if needed, then runs everything
```

Open `reports/segmentation_report.html` for the written analysis, or
`reports/dashboard.html` for the interactive explorer (segment filter, KPIs and a
recency-vs-spend map — a single file, no server).

The two files link to each other with plain relative links (`href="dashboard.html"`,
`href="segmentation_report.html"`), so **open them from the folder** — double-click,
or `start reports\segmentation_report.html`. They work over `file://` because both
files sit side by side.

> Some viewers serve a single file at a time (an embedded preview panel, a
> single-file viewer, a chat attachment). Cross-file links land on "Not found"
there, because the neighbouring file is not being served — that is the viewer,
> not the report. To browse both with working links, serve the folder:
>
> ```sh
> cd customer-segmentation/reports
> python -m http.server 8766 --bind 127.0.0.1   # then open http://127.0.0.1:8766/dashboard.html
> ```

```sh
python run.py --k 5                  # fix the number of segments
python run.py --data my_extract.csv  # use your own data
python run.py --generate --n 10000   # a bigger synthetic base
python run.py --no-benchmark         # ignore the known archetypes (a true blind run)
python -m pytest                     # 23 tests
```

If you prefer module syntax, `PYTHONPATH=src python -m segmentation` is the same
thing (on Windows PowerShell: `$env:PYTHONPATH="src"`).

## What it does

| Step | Module | Detail |
| --- | --- | --- |
| Generate / load | `dataset.py` | 2,400 customers from six latent archetypes with behavioural drift, then deliberately dirtied |
| Clean | `features.py` | de-duplicate, drop impossible rows, median-impute, winsorise at 1st/99th percentile |
| Engineer | `features.py` | recency, frequency, monetary, basket size, discount share, return rate, tenure, order cadence, tickets, browsing effort per order |
| Transform | `features.py` | `log1p` on money, then z-score |
| Select k | `cluster.py` | sweep k = 3…8, silhouette + Davies-Bouldin + Calinski-Harabasz, reject k whose smallest segment is under 2% |
| Compare models | `cluster.py` | K-Means, Gaussian mixture, Ward hierarchical, DBSCAN |
| Validate | `evaluate.py` | bootstrap stability (mean ARI over resamples) and, on the synthetic base, ARI against the generating archetypes |
| Profile & name | `profile.py` | segment means as z-scores, matched one-to-one to a persona library |
| Report | `report.py` | five matplotlib figures and a self-contained HTML file |

## Results

| Segment | Customers | Share | Revenue share | Recency | Orders | Monetary | Avg basket | Discounted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Champions | 287 | 12.0% | **46.0%** | 26 d | 28.0 | $4,758 | $172 | 12% |
| At-risk high value | 397 | 16.6% | 24.2% | 147 d | 13.4 | $1,811 | $135 | 18% |
| Loyal regulars | 547 | 22.8% | 21.2% | 36 d | 12.1 | $1,152 | $96 | 21% |
| Hibernating | 510 | 21.3% | 3.2% | 261 d | 3.3 | $185 | $56 | 30% |
| Discount seekers | 272 | 11.4% | 3.1% | 57 d | 8.0 | $337 | $43 | 53% |
| New & promising | 382 | 16.0% | 2.3% | 26 d | 2.2 | $182 | $88 | 24% |

The concentration is the point: **12% of customers carry 46% of revenue**, while
the 37% that is Hibernating plus New & promising is worth 5.5%.

### Model selection

| k | Inertia | Smallest segment | Silhouette | Davies-Bouldin | Calinski-Harabasz |
| --- | --- | --- | --- | --- | --- |
| 3 | 12,702 | 16.6% | 0.336 | 1.104 | 1,059 |
| 4 | 10,440 | 16.3% | 0.337 | 1.135 | 1,031 |
| 5 | 8,592 | 11.6% | 0.367 | 1.084 | 1,068 |
| **6** | **6,938** | **11.4%** | **0.392** | **0.990** | **1,172** |
| 7 | 6,353 | 0.04% | 0.394 | 0.855 | 1,102 |
| 8 | 6,000 | 0.04% | 0.383 | 1.053 | 1,020 |

k = 7 has the marginally higher silhouette, and it earns it by peeling off a
**one-customer** cluster. The 2% floor exists so silhouette cannot win that way;
k = 6 is the largest silhouette among the usable candidates.

### Algorithm comparison (k = 6)

| Algorithm | Clusters | Noise | Silhouette | Davies-Bouldin | Calinski-Harabasz | ARI vs truth |
| --- | --- | --- | --- | --- | --- | --- |
| **K-Means** | 6 | 0% | **0.392** | 0.990 | **1,172** | **0.929** |
| Ward hierarchical | 6 | 0% | 0.374 | 1.000 | 1,099 | 0.895 |
| Gaussian mixture | 6 | 0% | 0.336 | 1.787 | 768 | 0.683 |
| DBSCAN | 4 | 12.2% | 0.397 | 0.860 | 1,070 | 0.488 |

K-Means wins on separation and recovery and is the model behind the segments.
DBSCAN finds four dense cores and calls 12% of the base noise rather than
inventing a fifth and sixth segment for customers who sit between them — a
useful sanity check, not the right tool for a fixed-size campaign plan.

Bootstrap stability: **mean ARI 0.995** across resamples (10th percentile
0.994), so the boundaries are a property of the base, not of one initialisation.

## How the data works

No public dataset is bundled, so `dataset.py` generates a reproducible one:
2,400 customers drawn from six latent archetypes (`champions`, `loyal`,
`new`, `at_risk`, `hibernating`, `bargain`), shuffled so row order carries no
signal. 18% of customers then get *behavioural drift* — recency and discount
behaviour resampled from the whole base, basket scaled by 0.55×–1.85× — because
real bases are not clean draws from a generative process and clean groups make
clustering look easier than it is.

The table is then dirtied the way a real extract is: 16 duplicated rows, 47
missing values, 5 impossible rows (negative orders, zero spend, negative
recency) and 7 spend outliers from a unit-entry error. The cleaning step's
audit trail appears in the report.

**The known archetypes are never used as features.** They live in
`data/raw/archetypes.csv`, are read only to compute ARI, and the column is
absent from the model matrix. `--no-benchmark` ignores the file entirely.

## Using your own data

Any CSV with `customer_id` plus the numeric columns in `RAW_NUMERIC`
(`src/segmentation/config.py`) works:

```sh
python run.py --data exports/customers_2026_q3.csv
```

Missing optional categorical columns (`gender`, `region`, `channel`) are
filled with `Unknown`; `monetary` is derived from `orders × aov` when absent.
Column names are normalised, so `Avg Basket` and `avg-basket` both become
`avg_basket` — rename yours to match the config list. With your own data the
ARI columns read `—`, since there is no ground truth.

## Project layout

```
customer-segmentation/
├── run.py                       # launcher (no PYTHONPATH needed)
├── src/segmentation/
│   ├── config.py                # paths, feature lists, plot style
│   ├── dataset.py               # synthetic base + archetype ground truth
│   ├── features.py              # cleaning, engineering, transforms
│   ├── cluster.py               # k sweep, K-Means, GMM, Ward, DBSCAN
│   ├── evaluate.py              # stability + ARI
│   ├── profile.py               # profiles, persona matching, playbooks
│   ├── report.py                # figures + single-file HTML
│   ├── pipeline.py              # orchestration and artefacts
│   └── __main__.py              # CLI
├── data/raw/                    # customers.csv + archetypes.csv (generated)
├── reports/                     # report, CSVs, metrics.json, figures/
├── scripts/generate_dataset.py
└── tests/                       # 23 pytest tests
```

Artefacts written by a run:

| File | Contents |
| --- | --- |
| `reports/segmentation_report.html` | the whole analysis, images embedded |
| `reports/dashboard.html` | interactive explorer over `segments.csv`, data inlined |
| `reports/segments.csv` | one row per customer with segment, persona and features |
| `reports/segment_profile.csv` | per-segment statistics and playbook |
| `reports/k_sweep.csv` | the k-selection table |
| `reports/algorithm_comparison.csv` | the four-algorithm comparison |
| `reports/metrics.json` | headline metrics and the cleaning audit |
| `reports/figures/*.png` | the five figures on their own |

## Interactive dashboard

`reports/dashboard.html` is generated by the same run from `segments.csv`: the
rows are embedded as JSON, the chart is hand-written SVG and the JavaScript is
vanilla, so it works from `file://` with no server, no build step and no CDN.

- **Filters** — three chip rows: segment, region and channel. Combinations inside a
  row are OR, across rows they are AND (a customer must match all three); chips
  show full-base counts and the note under them says what is active, e.g.
  `1,909 of 2,395 customers · all segments · 5 of 6 regions · all channels`.
- **KPIs** — customers, revenue, average lifetime spend, recency, orders and
  discount, all recomputed for the current selection (never for the whole file).
- **RFM map** — recency against lifetime spend on a log axis, coloured by
  segment, with a hover card per customer (orders, basket, tenure, channel, region).
- **Per-segment table** — one row per selected segment plus a selection total,
  so the comparison and the aggregate stay consistent.

Everything is computed in the browser from the embedded rows; there is no
fetch, so the file also works when mailed or attached to a submission.

## Design decisions worth defending

- **Winsorise before modelling.** Three unit-error rows with a 12× basket would
  otherwise define a centroid and pull a "high value" segment toward a typo.
- **`log1p` then z-score.** Spend is right-skewed by an order of magnitude;
  unscaled, it decides every distance and clustering becomes a spend histogram.
- **Silhouette with a size floor.** Separation is necessary, not sufficient: a
  segment of 30 people cannot carry its own budget, so unusable k values are
  excluded before ranking.
- **Stability, not just validity.** Internal metrics reward tight blobs even
  when they depend on one seed. Bootstrap ARI answers "would I get this again?".
- **Personas by optimal matching.** A threshold tree produced duplicate names
  when two clusters both looked "recent and frequent"; the Hungarian assignment
  over z-score fingerprints always yields distinct, best-fitting names.
- **Honest validation.** On your own data there is no truth to compare against,
  and the report says so instead of implying the segments are correct.

## Limitations

The data is synthetic, so the numbers describe the generator, not a market. The
segments are descriptive, not causal: they do not estimate what happens if you
change someone's behaviour. Features are equally weighted after scaling — if
revenue should dominate, weight `monetary` in `build_feature_set` and refit.
Recency and discount share move month to month, so refit on a schedule and
track segment migration; `segments.csv` is the input for that.

## Tests

```sh
python -m pytest
```

23 tests: determinism and injected mess in the generator, cleaning audit
counts, finite/standardised matrices, k sweep and the 2% floor, all four
algorithms, archetype recovery (ARI > 0.55), profile completeness, persona
uniqueness, and end-to-end artefact generation including the embedded-image
report.
