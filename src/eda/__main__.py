"""CLI: ``python -m eda [--sources sales purchases] [--steps quality trend] [--max-rows N]``."""
from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from .config import SOURCES, RunConfig
from .pipeline import STEPS, run


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # console Windows cp1252 không in được tiếng Việt
    ap = argparse.ArgumentParser(prog="eda", description="EDA trên CSV gốc theo quy trình đã chốt")
    ap.add_argument("--raw-dir", type=Path)
    ap.add_argument("--out-tables", type=Path)
    ap.add_argument("--out-figures", type=Path)
    ap.add_argument("--out-pdf", type=Path)
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--sources", nargs="+", choices=list(SOURCES), default=list(SOURCES))
    ap.add_argument("--steps", nargs="+", choices=STEPS, default=list(STEPS))
    ap.add_argument("--sample-rows", type=int)
    ap.add_argument("--batch-rows", type=int)
    ap.add_argument("--max-rows", type=int, help="chỉ đọc N dòng đầu mỗi nguồn (chạy thử)")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    cfg = RunConfig(sources=tuple(a.sources))
    over = {"raw_dir": a.raw_dir, "table_dir": a.out_tables, "figure_dir": a.out_figures, "pdf_dir": a.out_pdf,
            "sample_rows": a.sample_rows, "batch_rows": a.batch_rows, "max_rows": a.max_rows, "seed": a.seed}
    cfg = replace(cfg, **{k: v for k, v in over.items() if v is not None})
    run(cfg, tuple(a.steps), pdf=not a.no_pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
