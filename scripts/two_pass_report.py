#!/usr/bin/env python3
"""Convenience wrapper for the two-pass judge report workflow."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rag_context_compressor.cli.two_pass_report import main


if __name__ == "__main__":
    raise SystemExit(main())
