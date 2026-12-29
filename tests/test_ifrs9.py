"""Unit tests for ifrs9_ecl."""

from __future__ import annotations

import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from ifrs9_ecl import LoanExposure, compute_portfolio_ecl, demo_loan_book, generate_html_report, query_lm_studio_ecl_memo


class _MockHTTPResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_MockHTTPResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None


class TestIFRS9ECL(unittest.TestCase):
    def test_staging_rules_stage1_stage2_stage3(self) -> None:
        summary = compute_portfolio_ecl(demo_loan_book())
        stages = [r.stage for r in summary.loans]
        self.assertEqual(stages, [1, 1, 2, 3])

    def test_downside_ecl_exceeds_base_and_upside(self) -> None:
        summary = compute_portfolio_ecl(demo_loan_book())
        for r in summary.loans:
            self.assertGreaterEqual(r.ecl_downside, r.ecl_base)
            self.assertGreaterEqual(r.ecl_base, r.ecl_upside)

    def test_stage_totals_reconcile_to_portfolio_totals(self) -> None:
        summary = compute_portfolio_ecl(demo_loan_book())
        self.assertAlmostEqual(sum(summary.ecl_by_stage.values()), summary.total_ecl, places=6)
        self.assertAlmostEqual(sum(summary.ead_by_stage.values()), summary.total_ead, places=6)

    def test_lm_studio_live_mock_and_offline_fallback(self) -> None:
        summary = compute_portfolio_ecl(demo_loan_book())
        mock_resp = _MockHTTPResponse({"choices": [{"message": {"content": "Stage 2 SICR migration drives 40% of ECL."}}]})
        with patch("urllib.request.urlopen", return_value=mock_resp):
            memo, mode = query_lm_studio_ecl_memo(summary)
        self.assertEqual(mode, "lm_studio_live")
        self.assertIn("SICR", memo)

        with patch("urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
            fb, mode_fb = query_lm_studio_ecl_memo(summary)
        self.assertEqual(mode_fb, "offline_fallback")
        self.assertIn("Offline Deterministic", fb)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            compute_portfolio_ecl([])
        with self.assertRaises(ValueError):
            compute_portfolio_ecl(demo_loan_book(), weights=(0.5, 0.5, 0.5))

    def test_warm_svg_html_report_generation(self) -> None:
        summary = compute_portfolio_ecl(demo_loan_book())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "ecl.html"
            doc = generate_html_report(summary, "Audit memo", "offline_fallback", output_path=out)
            self.assertTrue(out.exists())
            self.assertIn("<svg", doc)
            self.assertIn("IFRS 9 Expected Credit Loss", doc)


if __name__ == "__main__":
    unittest.main()
