"""Zero-dependency IFRS 9 Stage 1/2/3 Multi-Scenario Expected Credit Loss (ECL) + LM Studio."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class LoanExposure:
    loan_id: str
    ead: float  # Exposure at Default ($)
    pd_12m_origination: float  # 12M PD at origination
    pd_12m_current: float  # Current 12M PD
    lgd: float  # Loss Given Default in (0, 1]
    remaining_years: int
    eir: float  # Effective Interest Rate for discounting
    days_past_due: int = 0


@dataclass(frozen=True)
class LoanECLResult:
    loan_id: str
    stage: int  # 1 (12M), 2 (Lifetime SICR), 3 (Default/Impaired)
    ead: float
    ecl_base: float
    ecl_upside: float
    ecl_downside: float
    weighted_ecl: float
    coverage_ratio: float


@dataclass(frozen=True)
class PortfolioECLSummary:
    total_ead: float
    total_ecl: float
    overall_coverage_ratio: float
    ecl_by_stage: Dict[int, float]
    ead_by_stage: Dict[int, float]
    loans: List[LoanECLResult]


def _assign_stage(loan: LoanExposure) -> int:
    """IFRS 9 staging: Stage 3 if >=90 DPD or PD>=100%; Stage 2 if >=30 DPD or PD doubled (SICR); else Stage 1."""
    if loan.days_past_due >= 90 or loan.pd_12m_current >= 0.999:
        return 3
    if loan.days_past_due >= 30 or loan.pd_12m_current >= 2.0 * max(loan.pd_12m_origination, 1e-6):
        return 2
    return 1


def _single_scenario_ecl(loan: LoanExposure, stage: int, pd_mult: float, lgd_mult: float) -> float:
    lgd_eff = min(1.0, max(0.0, loan.lgd * lgd_mult))
    if stage == 3:
        return loan.ead * lgd_eff
    pd_yr = min(0.999, max(0.0, loan.pd_12m_current * pd_mult))
    horizon = 1 if stage == 1 else max(1, loan.remaining_years)
    surv = 1.0
    ecl = 0.0
    for yr in range(1, horizon + 1):
        # Simple linear amortization of EAD over remaining life
        ead_t = loan.ead * (1.0 - (yr - 1) / max(1, loan.remaining_years))
        marginal_pd = surv * pd_yr
        df = 1.0 / ((1.0 + loan.eir) ** yr)
        ecl += marginal_pd * lgd_eff * ead_t * df
        surv *= 1.0 - pd_yr
    return ecl


def compute_portfolio_ecl(
    loans: Sequence[LoanExposure],
    weights: Tuple[float, float, float] = (0.50, 0.20, 0.30),  # Base, Upside, Downside
) -> PortfolioECLSummary:
    """Compute IFRS 9 multi-scenario probability-weighted Expected Credit Loss across Stage 1/2/3."""
    if not loans:
        raise ValueError("loans must be non-empty")
    if abs(sum(weights) - 1.0) > 1e-6:
        raise ValueError("Scenario weights must sum to 1.0")

    w_base, w_up, w_dn = weights
    results: List[LoanECLResult] = []
    ecl_by_stage: Dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0}
    ead_by_stage: Dict[int, float] = {1: 0.0, 2: 0.0, 3: 0.0}

    for loan in loans:
        if loan.ead < 0.0 or not (0.0 <= loan.lgd <= 1.0) or loan.remaining_years <= 0:
            raise ValueError(f"Invalid parameters on loan {loan.loan_id}")
        st = _assign_stage(loan)
        e_base = _single_scenario_ecl(loan, st, pd_mult=1.0, lgd_mult=1.0)
        e_up = _single_scenario_ecl(loan, st, pd_mult=0.75, lgd_mult=0.90)
        e_dn = _single_scenario_ecl(loan, st, pd_mult=1.55, lgd_mult=1.15)
        w_ecl = w_base * e_base + w_up * e_up + w_dn * e_dn
        cov = w_ecl / loan.ead if loan.ead > 0 else 0.0
        ecl_by_stage[st] += w_ecl
        ead_by_stage[st] += loan.ead
        results.append(
            LoanECLResult(
                loan_id=loan.loan_id,
                stage=st,
                ead=loan.ead,
                ecl_base=e_base,
                ecl_upside=e_up,
                ecl_downside=e_dn,
                weighted_ecl=w_ecl,
                coverage_ratio=cov,
            )
        )

    tot_ead = sum(r.ead for r in results)
    tot_ecl = sum(r.weighted_ecl for r in results)
    return PortfolioECLSummary(
        total_ead=tot_ead,
        total_ecl=tot_ecl,
        overall_coverage_ratio=(tot_ecl / tot_ead) if tot_ead > 0 else 0.0,
        ecl_by_stage=ecl_by_stage,
        ead_by_stage=ead_by_stage,
        loans=results,
    )


def query_lm_studio_ecl_memo(
    summary: PortfolioECLSummary,
    base_url: str = "http://localhost:1234/v1",
    model: str = "local-model",
    timeout: float = 8.0,
) -> Tuple[str, str]:
    """Query local LM Studio for an IFRS 9 Audit Committee provision memo; falls back offline."""
    fallback = (
        f"Offline Deterministic IFRS 9 Audit Memo: Total portfolio EAD=${summary.total_ead:,.0f} carries "
        f"probability-weighted ECL=${summary.total_ecl:,.0f} ({summary.overall_coverage_ratio*100:.2f}% coverage). "
        f"Stage breakdown — Stage 1: ${summary.ecl_by_stage[1]:,.0f}, Stage 2 (SICR): ${summary.ecl_by_stage[2]:,.0f}, "
        f"Stage 3 (Impaired): ${summary.ecl_by_stage[3]:,.0f}."
    )
    prompt = (
        f"You are a Bank Chief Risk Officer preparing an IFRS 9 Audit Committee brief. Summarize in 3 sentences: "
        f"TotalEAD=${summary.total_ead:,.0f}, TotalECL=${summary.total_ecl:,.0f}, Coverage={summary.overall_coverage_ratio*100:.2f}%, "
        f"ECLByStage={summary.ecl_by_stage}."
    )
    payload = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.2, "max_tokens": 180}
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data["choices"][0]["message"]["content"].strip()
            if text:
                return text, "lm_studio_live"
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, OSError):
        pass
    return fallback, "offline_fallback"


def demo_loan_book() -> List[LoanExposure]:
    return [
        LoanExposure("LN-101", ead=500_000, pd_12m_origination=0.010, pd_12m_current=0.011, lgd=0.35, remaining_years=5, eir=0.055, days_past_due=0),
        LoanExposure("LN-102", ead=350_000, pd_12m_origination=0.015, pd_12m_current=0.014, lgd=0.40, remaining_years=4, eir=0.060, days_past_due=0),
        LoanExposure("LN-103", ead=420_000, pd_12m_origination=0.018, pd_12m_current=0.055, lgd=0.45, remaining_years=5, eir=0.065, days_past_due=42),
        LoanExposure("LN-104", ead=180_000, pd_12m_origination=0.025, pd_12m_current=1.000, lgd=0.55, remaining_years=3, eir=0.070, days_past_due=115),
    ]
