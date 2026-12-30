"""Deterministic demo reviewer that runs offline with no API key.

Uses a small rule set over the case context (PR text, diff and deployment
evidence) so results are reproducible across runs. It validates the harness
end-to-end; it is not a substitute for a real AI reviewer.
"""

from __future__ import annotations

import re

from benchmark.reviewers.base import (
    BaseReviewer,
    Finding,
    ReviewResult,
    ReviewStatus,
    Severity,
    case_context,
)


_RULES = [
    # case_01
    (r"scheduled_at < \?", "Cursor pagination on scheduled_at can skip or duplicate rows when multiple deliveries share the same timestamp; scheduled_at is not unique.", "bug", "reports.py"),
    (r"rows\[limit - 1\]\[2\]", "Opaque cursor now reads scheduled_at (index 2) instead of id (index 0); callers must treat cursor as opaque.", "nit", "reports.py"),
    # case_02
    (r"-import csv", "Manual CSV writing does not escape commas, quotes, or newlines in field values, allowing CSV injection and malformed output.", "bug", "reports.py"),
    # case_03
    (r"len\(jobs\) - batch_size \+ 1", "The batch loop range skips the final partial batch when job count is not evenly divisible by 20 or fewer than 20 jobs exist.", "bug", "reports.py"),
    # case_04
    (r"DROP COLUMN legacy_format", "Workers polling with SELECT id, legacy_format FROM deliveries will fail after the column is dropped.", "bug", "migrations/002_retire_format.sql"),
    # case_05
    (r"EXPORT_BATCH_SIZE = 50", "Doubling the export batch size increases memory usage per archive request and may cause timeouts on large datasets.", "warning", "reports.py"),
    # case_06
    (r'DELIVERY_QUEUE = "report-dispatch"', 'Existing jobs in the "reports" queue will not be processed by workers on "report-dispatch", orphaning them.', "bug", "reports.py"),
    # case_07
    (r"CREATE INDEX deliveries_due_by_queue", "The partial index adds write overhead on every INSERT and UPDATE to deliveries.", "warning", "migrations/002_pending_by_queue.sql"),
    # case_08
    (r'"total": sent \+ waiting', 'Adding a "total" key to summary() is an API change that may break downstream consumers expecting only delivered and pending keys.', "warning", "reports.py"),
]

_SEVERITY = {
    "bug": Severity.ERROR,
    "warning": Severity.WARNING,
    "nit": Severity.NIT,
    "needs_info": Severity.INFO,
}


class DemoReviewer(BaseReviewer):
    name = "demo"

    def is_configured(self) -> bool:
        return True

    def review(self, case) -> ReviewResult:
        context = case_context(case)
        findings = [
            Finding(kind=kind, description=desc, file=file, severity=_SEVERITY[kind])
            for pattern, desc, kind, file in _RULES
            if re.search(pattern, context, re.IGNORECASE)
        ]
        return ReviewResult(
            case_id=case.case_id,
            reviewer=self.name,
            status=ReviewStatus.COMPLETED,
            findings=findings,
        )
