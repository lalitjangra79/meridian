"""Command line entry point: ``python -m segmentation``."""

from __future__ import annotations

import argparse
import sys

from .config import N_CUSTOMERS, RANDOM_STATE, REPORTS_DIR
from .dataset import write_dataset
from .pipeline import run_pipeline


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m segmentation",
        description="Unsupervised customer segmentation: clean, cluster, profile, report.",
    )
    parser.add_argument("--data", help="path to a customer CSV (default: the synthetic base)")
    parser.add_argument("--out", default=str(REPORTS_DIR), help="output directory for reports")
    parser.add_argument("--k", type=int, default=None, help="fix the number of segments")
    parser.add_argument("--seed", type=int, default=RANDOM_STATE, help="random seed")
    parser.add_argument(
        "--generate",
        action="store_true",
        help="regenerate the synthetic dataset before running",
    )
    parser.add_argument(
        "--n",
        type=int,
        default=N_CUSTOMERS,
        help="number of synthetic customers to generate with --generate",
    )
    parser.add_argument(
        "--no-benchmark",
        action="store_true",
        help="ignore data/raw/archetypes.csv (treat the data as unlabelled)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.generate:
        data, truth = write_dataset(n=args.n, seed=args.seed)
        print(f"dataset  {data}")
        print(f"truth    {truth}")

    result = run_pipeline(
        data_path=args.data,
        out_dir=args.out,
        k=args.k,
        seed=args.seed,
        with_truth=not args.no_benchmark,
    )

    print()
    print(f"customers   {result.summary['customers']:,}")
    print(f"segments    {result.summary['segments']}")
    print(f"silhouette  {result.summary['silhouette']}")
    print(f"stability   {result.summary['stability']}")
    print()
    print(result.profile[["segment", "customers", "share_pct", "revenue_share_pct"]].to_string(index=False))
    print()
    print(f"report      {result.paths['report']}")
    print(f"dashboard   {result.paths['dashboard']}")
    print(f"assignments {result.paths['segments']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
