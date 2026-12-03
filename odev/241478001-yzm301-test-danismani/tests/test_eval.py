# -*- coding: utf-8 -*-
"""`eval.py` birim testleri — ölçümün kendisi de test edilir."""

import sys
import unittest
from pathlib import Path

SUBMISSION = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SUBMISSION))
sys.path.insert(0, str(SUBMISSION / "src"))

from eval import percentile, render_report, run_eval  # noqa: E402


def _case(**over) -> dict:
    base = {
        "id": "T01", "type": "normal", "topic": None, "query": "sınır değer analizi",
        "expected_clip": "KE02", "expected_category": "evet", "expected_fallback": False,
    }
    base.update(over)
    return base


class TestPercentile(unittest.TestCase):
    def test_p95_uses_sorted_index(self):
        self.assertEqual(percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.95), 10)

    def test_sorts_before_indexing(self):
        self.assertEqual(percentile([10, 1, 5, 3, 2, 9, 8, 7, 6, 4], 0.95), 10)

    def test_empty_list_is_zero(self):
        self.assertEqual(percentile([], 0.95), 0.0)

    def test_index_never_exceeds_bounds(self):
        self.assertEqual(percentile([7], 0.95), 7)
        self.assertEqual(percentile([1, 2], 1.0), 2)

    def test_median_of_odd_length(self):
        self.assertEqual(percentile([1, 2, 3], 0.5), 2)


class TestRunEval(unittest.TestCase):
    def test_invalid_clip_rate_counts_unknown_ids(self):
        # route asla katalog disi ID dondurmez, dolayisiyla oran 0 olmali
        summary = run_eval([_case(expected_clip="NOPE")], use_llm=False)
        self.assertEqual(summary["invalid_clip_rate"], 0.0)

    def test_mismatch_is_recorded_as_failure(self):
        summary = run_eval([_case(expected_clip="NOPE")], use_llm=False)
        self.assertEqual(len(summary["failures"]), 1)
        self.assertEqual(summary["failures"][0]["expected_clip"], "NOPE")
        self.assertEqual(summary["top1_accuracy"], 0.0)

    def test_match_is_not_recorded_as_failure(self):
        summary = run_eval([_case()], use_llm=False)
        self.assertEqual(summary["failures"], [])
        self.assertEqual(summary["top1_accuracy"], 100.0)

    def test_by_type_buckets_each_type(self):
        summary = run_eval(
            [_case(id="T1", type="normal"), _case(id="T2", type="boundary")],
            use_llm=False,
        )
        self.assertEqual(set(summary["by_type"]), {"normal", "boundary"})
        self.assertEqual(summary["by_type"]["normal"]["total"], 1)

    def test_adversarial_fallback_accuracy_is_zero_without_adversarial_cases(self):
        summary = run_eval([_case()], use_llm=False)
        self.assertEqual(summary["adversarial_fallback_accuracy"], 0.0)

    def test_latency_is_recorded(self):
        summary = run_eval([_case()], use_llm=False)
        self.assertGreaterEqual(summary["mean_latency_ms"], 0.0)
        self.assertGreaterEqual(summary["p95_latency_ms"], 0.0)


class TestRenderReportLimits(unittest.TestCase):
    """§5 "Ölçümün sınırları" bölümü ölçümden türemeli, elle yazılmamalı.

    Bu test bir ajan hatasını kilitler: bölüm "Altın set 28 vakadır" diye
    SABIT yazılmıştı, set ise 37 vakaydı. Rapor, kendi başlığında "elle
    yazılmaz" diye övünürken içinde elle yazılmış yanlış bir sayı taşıyordu.
    """

    def test_case_count_comes_from_the_summary(self):
        summary = run_eval([_case(id="T1"), _case(id="T2"), _case(id="T3")],
                           use_llm=False)
        self.assertIn(f"**Altın set {summary['total']} vakadır.**",
                      render_report(summary))

    def test_per_case_sensitivity_is_derived_not_fixed(self):
        # 3 vakada tek vaka yuzdeyi 33,3 puan oynatir; 37 vakada 2,7.
        summary = run_eval([_case(id="T1"), _case(id="T2"), _case(id="T3")],
                           use_llm=False)
        report = render_report(summary)
        self.assertIn("~%33,3", report)
        self.assertNotIn("~%3,6", report)


if __name__ == "__main__":
    unittest.main()
