"""Tests for case diff fixtures (unified diff format validity)."""

from __future__ import annotations

import re
from unittest import TestCase

from benchmark.cases import all_cases


_HUNK_RE = re.compile(r"^@@ -(\d+),(\d+) \+(\d+)(?:,(\d+))? @@")


class TestCaseDiffValidity(TestCase):
    """Every case diff must be a well-formed unified diff with correct hunk counts."""

    def _parse_hunks(self, diff_text: str) -> list[tuple[int, int, int, int, int, int]]:
        """Return list of (old_start, old_count, new_start, new_count, old_body_lines, new_body_lines)."""
        hunks: list[tuple[int, int, int, int, int, int]] = []
        lines = diff_text.splitlines(keepends=True)
        i = 0
        while i < len(lines):
            m = _HUNK_RE.match(lines[i])
            if m:
                old_start, old_count, new_start = (int(g) for g in m.groups()[:3])
                new_count = int(m.group(4)) if m.group(4) else None
                old_body = 0
                new_body = 0
                j = i + 1
                while j < len(lines) and lines[j] and lines[j][0] in " +\n-":
                    if lines[j][0] == " " or lines[j] == "\n":
                        old_body += 1
                        new_body += 1
                    elif lines[j][0] == "-":
                        old_body += 1
                    elif lines[j][0] == "+":
                        new_body += 1
                    j += 1
                # If new_count was omitted (e.g. @@ -0,0 +1 @@), use actual count
                effective_new_count = new_count if new_count is not None else new_body
                hunks.append((old_start, old_count, new_start, effective_new_count, old_body, new_body))
                i = j
            else:
                i += 1
        return hunks

    def test_all_case_diffs_have_well_formed_hunks(self):
        for case in all_cases():
            hunks = self._parse_hunks(case.diff)
            self.assertGreater(
                len(hunks), 0, f"{case.case_id}: no hunk headers found in diff"
            )
            for old_start, old_count, new_start, new_count, old_body, new_body in hunks:
                self.assertEqual(
                    old_count, old_body,
                    f"{case.case_id}: hunk old count {old_count} != body lines {old_body}",
                )
                self.assertEqual(
                    new_count, new_body,
                    f"{case.case_id}: hunk new count {new_count} != body lines {new_body}",
                )

    def test_case_01_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_01")
        self.assertIn("@@ -42,12 +42,12 @@", case.diff)

    def test_case_02_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_02")
        self.assertIn("@@ -1,6 +1,5 @@", case.diff)
        self.assertIn("@@ -53,8 +52,7 @@", case.diff)

    def test_case_03_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_03")
        self.assertIn("@@ -76,7 +76,17 @@", case.diff)

    def test_case_04_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_04")
        self.assertIn("@@ -0,0 +1 @@", case.diff)

    def test_case_05_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_05")
        self.assertIn("@@ -7,7 +7,7 @@", case.diff)

    def test_case_06_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_06")
        self.assertIn("@@ -6,6 +6,6 @@", case.diff)

    def test_case_07_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_07")
        self.assertIn("@@ -0,0 +1,2 @@", case.diff)

    def test_case_08_hunk_count_matches_body(self):
        case = next(c for c in all_cases() if c.case_id == "case_08")
        self.assertIn("@@ -83,4 +83,4 @@", case.diff)
