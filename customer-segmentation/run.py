"""Convenience launcher: ``python run.py [--k 5]``.

Equivalent to ``PYTHONPATH=src python -m segmentation``, but works on Windows
without setting the environment variable first.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from segmentation.__main__ import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
