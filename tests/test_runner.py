"""Tests for the AI Review Benchmark runner (persistence, recovery, retry)."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest import TestCase

from benchmark.runner import _load, _save, _find_row_index, _is_completed, run
from benchmark.reviewers.base import ReviewResult, ReviewStatus, Finding
from benchmark.reviewers.demo import DemoReviewer
from benchmark.cases import all_cases


class TestLoadSave(TestCase):
    """_load / _save behaviour including error handling."""

    def test_load_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "missing.json"
            self.assertEqual(_load(path), [])

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.json"
            data = [{"case_id": "c1", "reviewer": "demo", "status": "completed"}]
            _save(path, data)
            self.assertEqual(_load(path), data)

    def test_load_malformed_json_raises(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "bad.json"
            path.write_text("{not valid json", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                _load(path)

    def test_load_non_list_json_raises(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "notlist.json"
            path.write_text('{"key": "value"}', encoding="utf-8")
            with self.assertRaises(RuntimeError):
                _load(path)

    def test_load_io_error_raises(self):
        with tempfile.TemporaryDirectory() as d:
            dir_path = Path(d) / "is_a_dir"
            dir_path.mkdir()
            with self.assertRaises(RuntimeError):
                _load(dir_path)


class TestAlreadyDoneReplacement(TestCase):
    """_find_row_index / _is_completed replace _already_done with status awareness."""

    def test_find_row_index_returns_none_when_absent(self):
        results = [{"reviewer": "demo", "case_id": "c1", "status": "completed"}]
        self.assertIsNone(_find_row_index(results, "demo", "c2"))

    def test_find_row_index_returns_index_when_present(self):
        results = [
            {"reviewer": "demo", "case_id": "c1", "status": "completed"},
            {"reviewer": "proofline", "case_id": "c1", "status": "skipped"},
        ]
        self.assertEqual(_find_row_index(results, "proofline", "c1"), 1)

    def test_is_completed_true_for_completed(self):
        self.assertTrue(_is_completed({"status": ReviewStatus.COMPLETED.value}))

    def test_is_completed_false_for_skipped(self):
        self.assertFalse(_is_completed({"status": ReviewStatus.SKIPPED.value}))

    def test_is_completed_false_for_error(self):
        self.assertFalse(_is_completed({"status": ReviewStatus.ERROR.value}))


class TestPersistenceAndRecovery(TestCase):
    """Results persist after every pair; resume skips completed, retries non-completed."""

    def _make_result(self, case_id, reviewer, status):
        return ReviewResult(
            case_id=case_id,
            reviewer=reviewer,
            status=status,
            findings=[Finding(kind="bug", description="test")],
        ).to_dict()

    def test_resume_skips_completed_pairs(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.json"
            pre_seeded = [self._make_result("case_01", "demo", ReviewStatus.COMPLETED)]
            _save(path, pre_seeded)

            results = run(
                reviewers=["demo"],
                cases=["case_01", "case_02"],
                out=str(path),
                resume=True,
            )

            # case_01 should NOT be re-run (already completed) -> 2 results total
            by_case = {r["case_id"]: r for r in results}
            self.assertEqual(len(results), 2)
            self.assertIn("case_01", by_case)
            self.assertIn("case_02", by_case)
            self.assertEqual(by_case["case_01"]["status"], ReviewStatus.COMPLETED.value)

    def test_resume_retries_skipped_pair(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.json"
            pre_seeded = [self._make_result("case_01", "demo", ReviewStatus.SKIPPED)]
            _save(path, pre_seeded)

            results = run(
                reviewers=["demo"],
                cases=["case_01"],
                out=str(path),
                resume=True,
            )

            by_case = {r["case_id"]: r for r in results}
            self.assertEqual(len(results), 1)
            self.assertEqual(by_case["case_01"]["status"], ReviewStatus.COMPLETED.value)

    def test_no_duplicate_rows_on_retry(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.json"
            pre_seeded = [self._make_result("case_01", "demo", ReviewStatus.ERROR)]
            _save(path, pre_seeded)

            results = run(
                reviewers=["demo"],
                cases=["case_01"],
                out=str(path),
                resume=True,
            )

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["status"], ReviewStatus.COMPLETED.value)


class TestRunEndToEnd(TestCase):
    """Full run completes all cases with the demo reviewer."""

    def test_demo_reviewer_completes_all_cases(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.json"
            results = run(
                reviewers=["demo"],
                cases=[c.case_id for c in all_cases()],
                out=str(path),
                resume=False,
            )
            self.assertEqual(len(results), 8)
            for r in results:
                self.assertEqual(r["status"], ReviewStatus.COMPLETED.value)
                self.assertEqual(r["reviewer"], "demo")

    def test_persisted_file_matches_returned_results(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "results.json"
            results = run(
                reviewers=["demo"],
                cases=["case_01"],
                out=str(path),
                resume=False,
            )
            disk = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(disk, results)

    def test_unknown_case_id_raises_value_error(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "case_99"):
                run(reviewers=["demo"], cases=["case_01", "case_99"], out=str(Path(d) / "r.json"))

    def test_unknown_reviewer_raises_value_error(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "bogus"):
                run(reviewers=["bogus"], cases=["case_01"], out=str(Path(d) / "r.json"))


class TestEvidenceContext(TestCase):
    def test_evidence_included_when_present(self):
        from benchmark.reviewers.base import case_context

        c4 = all_cases()[3]
        self.assertIsNotNone(c4.evidence)
        self.assertIn(c4.evidence.strip(), case_context(c4))
        c1 = all_cases()[0]
        self.assertIsNone(c1.evidence)
        self.assertNotIn("Deployment evidence:", case_context(c1))
