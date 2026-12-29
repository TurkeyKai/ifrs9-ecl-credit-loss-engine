"""CLI for IFRS 9 Expected Credit Loss (ECL) Engine + LM Studio."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Optional, Sequence

from .engine import compute_portfolio_ecl, demo_loan_book, query_lm_studio_ecl_memo
from .report import generate_html_report


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="IFRS 9 Stage 1/2/3 Expected Credit Loss Engine + LM Studio")
    parser.add_argument("--lm-studio", action="store_true")
    parser.add_argument("--lm-studio-url", default="http://localhost:1234/v1")
    parser.add_argument("--model", default="local-model")
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    summary = compute_portfolio_ecl(demo_loan_book())
    if args.lm_studio:
        memo, mode = query_lm_studio_ecl_memo(summary, base_url=args.lm_studio_url, model=args.model)
    else:
        memo, mode = query_lm_studio_ecl_memo(summary, base_url="http://127.0.0.1:1/offline", timeout=0.05)

    print(f"=== IFRS 9 ECL Engine | EAD=${summary.total_ead:,.0f} | Weighted ECL=${summary.total_ecl:,.0f} ({summary.overall_coverage_ratio*100:.2f}%) ===")
    for r in summary.loans:
        print(f"  {r.loan_id} | Stage {r.stage} | EAD=${r.ead:9,.0f} | Weighted ECL=${r.weighted_ecl:8,.0f} ({r.coverage_ratio*100:5.2f}%)")
    print(f"  Memo [{mode}]: {memo}")
    if args.report is not None:
        generate_html_report(summary, memo, mode, output_path=args.report)
        print(f"Saved HTML report to {args.report}")
    return 0
