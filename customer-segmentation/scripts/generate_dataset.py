"""Generate the checked-in synthetic dataset.

    python scripts/generate_dataset.py --n 2400 --seed 7
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from segmentation.config import N_CUSTOMERS, RANDOM_STATE  # noqa: E402
from segmentation.dataset import write_dataset  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=N_CUSTOMERS)
    parser.add_argument("--seed", type=int, default=RANDOM_STATE)
    args = parser.parse_args()

    customers, truth = write_dataset(n=args.n, seed=args.seed)
    print(f"customers  {customers}")
    print(f"archetypes {truth}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
