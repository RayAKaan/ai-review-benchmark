"""Tests for the scorer: one-to-one matching, TP/FP/FN and derived metrics."""

from __future__ import annotations

from unittest import TestCase

from benchmark.cases import ReferenceFinding, get_case
from benchmark.reviewers.base import parse_findings_json
from benchmark.scorer import _overlap, match_findings, score_results


def finding(desc, file="reports.py", line=None, kind="bug", severity="error"):
    return {"description": desc, "file": file, "line": line, "kind": kind, "severity": severity}


class TestOverlap(TestCase):
    def test_single_shared_keyword_is_not_enough(self):
        self.assertEqual(_overlap("scheduled_at cursor changed", "session.clear() after redirect"), 0)

    def test_two_shared_keywords(self):
        self.assertGreaterEqual(_overlap("cursor pagination skip duplicate", "cursor pagination skip row"), 2)

    def test_stopwords_ignored(self):
        self.assertEqual(_overlap("the and for with", "this that code file"), 0)


class TestMatchFindings(TestCase):
    def test_same_file_and_line_is_decisive(self):
        ref = [ReferenceFinding("bug", "unrelated description but same location", "reports.py", 42)]
        m = match_findings([finding("totally different text", line=42)], ref)
        self.assertEqual((m.tp, m.fp, m.fn), (1, 0, 0))

    def test_different_line_is_false_positive(self):
        ref = [ReferenceFinding("bug", "cursor pagination skips rows", "reports.py", 42)]
        m = match_findings([finding("cursor pagination skips rows", line=99)], ref)
        self.assertEqual((m.tp, m.fp, m.fn), (0, 1, 1))

    def test_missing_line_requires_semantic_overlap(self):
        ref = [ReferenceFinding("bug", "cursor pagination skips duplicate rows", "reports.py", None)]
        good = match_findings([finding("cursor pagination skips duplicate rows")], ref)
        self.assertEqual((good.tp, good.fp, good.fn), (1, 0, 0))
        bad = match_findings([finding("login redirect target changed")], ref)
        self.assertEqual((bad.tp, bad.fp, bad.fn), (0, 1, 1))

    def test_one_to_one_prevents_double_counting(self):
        ref = [ReferenceFinding("bug", "cursor pagination skips duplicate rows", "reports.py", None)]
        f = finding("cursor pagination skips duplicate rows")
        m = match_findings([f, dict(f)], ref)
        self.assertEqual((m.tp, m.fp, m.fn), (1, 1, 0))

    def test_unmatched_reference_is_false_negative(self):
        ref = [
            ReferenceFinding("bug", "cursor pagination skips duplicate rows", "reports.py", None),
            ReferenceFinding("warning", "buffering performance may be slower", "reports.py", None),
        ]
        m = match_findings([finding("cursor pagination skips duplicate rows")], ref)
        self.assertEqual((m.tp, m.fp, m.fn), (1, 0, 1))

    def test_severity_accuracy(self):
        ref = [
            ReferenceFinding("bug", "cursor pagination skips duplicate rows", "reports.py", None),
            ReferenceFinding("warning", "buffering performance may be slower", "reports.py", None),
        ]
        correct = match_findings([
            finding("cursor pagination skips duplicate rows", severity="error"),
            finding("buffering performance may be slower", kind="warning", severity="warning"),
        ], ref)
        self.assertEqual(correct.severity_correct, 2)
        wrong = match_findings([
            finding("cursor pagination skips duplicate rows", severity="info"),
        ], ref)
        self.assertEqual(wrong.severity_correct, 0)

    def test_needs_info_matches_only_needs_info(self):
        ref = [ReferenceFinding("needs_info", "depends on deployment snapshot", "reports.py", None)]
        m = match_findings([finding("depends on deployment snapshot", kind="needs_info", severity="info")], ref)
        self.assertEqual((m.tp, m.fp, m.fn, m.needs_info), (0, 0, 0, 1))


class TestScoreResults(TestCase):
    def test_metrics_reproduce_independent_grading(self):
        import json
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        results = json.loads((root / "reports" / "demo_official_cases.json").read_text(encoding="utf-8-sig"))
        case_scores, reviewer_scores = score_results(results)
        self.assertEqual(len(case_scores), 8)
        rs = reviewer_scores[0]
        self.assertEqual((rs.tp, rs.fp, rs.fn), (9, 0, 4))
        self.assertEqual((rs.precision, rs.recall, rs.f1, rs.severity_accuracy), (1.0, 0.692, 0.818, 1.0))

    def test_skipped_and_error_are_not_scored(self):
        results = [
            {"case_id": "case_01", "reviewer": "demo", "status": "skipped", "findings": []},
            {"case_id": "case_01", "reviewer": "demo", "status": "error", "findings": []},
        ]
        self.assertEqual(score_results(results), ([], []))


class TestParseFindingsJson(TestCase):
    def test_valid_payload(self):
        parsed = parse_findings_json('[{"kind":"bug","description":"x","severity":"error"}]')
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].severity.value, "error")

    def test_malformed_json_raises(self):
        with self.assertRaises(ValueError):
            parse_findings_json("not json")

    def test_non_list_raises(self):
        with self.assertRaises(ValueError):
            parse_findings_json('{"description":"x"}')

    def test_invalid_line_raises(self):
        with self.assertRaises(ValueError):
            parse_findings_json('[{"description":"x","line":"42"}]')
