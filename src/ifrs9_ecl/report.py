"""Warm editorial HTML + SVG report for IFRS 9 ECL Credit Loss Engine."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .engine import PortfolioECLSummary


def _stage_svg(summary: PortfolioECLSummary) -> str:
    items = [
        ("Stage 1 (12M)", summary.ecl_by_stage[1], "#15803d"),
        ("Stage 2 (Lifetime)", summary.ecl_by_stage[2], "#ea580c"),
        ("Stage 3 (Impaired)", summary.ecl_by_stage[3], "#991b1b"),
    ]
    w, h = 720, 44 + len(items) * 44
    max_v = max((v for _, v, _ in items), default=1.0) or 1.0
    bars = []
    for idx, (lbl, v, col) in enumerate(items):
        y = 20 + idx * 44
        bw = (v / max_v) * 410
        bars.append(
            f'<text x="16" y="{y + 18}" font-size="13" fill="#3d2b1f" font-weight="700">{lbl}</text>'
            f'<rect x="175" y="{y + 4}" width="{max(8.0, bw):.1f}" height="22" rx="6" fill="{col}"/>'
            f'<text x="{183 + max(8.0, bw):.1f}" y="{y + 19}" font-size="12" fill="#7c2d12" font-weight="700">${v:,.0f}</text>'
        )
    return f'<svg viewBox="0 0 {w} {h}" width="100%" xmlns="http://www.w3.org/2000/svg"><rect width="{w}" height="{h}" rx="12" fill="#fffcf8" stroke="#efd8c2"/>{"".join(bars)}</svg>'


def generate_html_report(
    summary: PortfolioECLSummary,
    memo: str,
    mode: str,
    output_path: Optional[Path] = None,
) -> str:
    rows = "".join(
        f"<tr><td><strong>{r.loan_id}</strong></td><td>Stage {r.stage}</td><td>${r.ead:,.0f}</td>"
        f"<td>${r.ecl_base:,.0f}</td><td>${r.ecl_downside:,.0f}</td><td><strong>${r.weighted_ecl:,.0f}</strong></td><td>{r.coverage_ratio*100:.2f}%</td></tr>"
        for r in summary.loans
    )
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><title>IFRS 9 Expected Credit Loss (ECL) Report</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:linear-gradient(135deg,#fdfaf5,#fff4e6,#fae8d0);color:#3d2b1f;margin:0;padding:32px;}}
.wrap{{max-width:960px;margin:0 auto;background:#fffcf8;border:1px solid #efd8c2;border-radius:18px;padding:32px;}}
h1{{color:#7c2d12;margin-top:0;}} h2{{color:#9a3412;border-bottom:1px solid #efd8c2;padding-bottom:6px;}}
.kpis{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:18px 0;}}
.kpi{{background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;padding:14px;}}
.kpi .lbl{{font-size:12px;color:#7c2d12;text-transform:uppercase;}} .kpi .val{{font-size:21px;font-weight:700;color:#c2410c;margin-top:4px;}}
.memo{{background:#fef3c7;border-left:4px solid #c2410c;padding:14px 18px;border-radius:8px;margin:16px 0;}}
table{{width:100%;border-collapse:collapse;margin-top:12px;}} th,td{{padding:9px 12px;border-bottom:1px solid #f3e2cf;text-align:left;}} th{{background:#fff4e6;color:#7c2d12;}}
</style></head><body><div class="wrap">
<h1>IFRS 9 Expected Credit Loss (Stage 1/2/3) Provision Report</h1>
<div class="kpis">
  <div class="kpi"><div class="lbl">Total Portfolio EAD</div><div class="val">${summary.total_ead:,.0f}</div></div>
  <div class="kpi"><div class="lbl">Weighted ECL Allowance</div><div class="val">${summary.total_ecl:,.0f}</div></div>
  <div class="kpi"><div class="lbl">Coverage Ratio</div><div class="val">{summary.overall_coverage_ratio * 100:.2f}%</div></div>
</div>
<div class="memo"><strong>Audit Committee Memo ({mode}):</strong><br>{memo}</div>
<h2>ECL Allowance by IFRS 9 Stage</h2>
{_stage_svg(summary)}
<h2>Loan-Level Multi-Scenario ECL Schedule</h2>
<table><thead><tr><th>Loan</th><th>Stage</th><th>EAD</th><th>Base ECL</th><th>Downside ECL</th><th>Weighted ECL</th><th>Coverage</th></tr></thead>
<tbody>{rows}</tbody></table>
</div></body></html>"""
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html, encoding="utf-8")
    return html
