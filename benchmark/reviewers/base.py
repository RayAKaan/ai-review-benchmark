"""Base reviewer interface and result types.

A reviewer implements `review(case) -> ReviewResult`. The harness depends only
on this interface, not on any provider SDK.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import List


class ReviewStatus(Enum):
    COMPLETED = "completed"
    SKIPPED = "skipped"
    ERROR = "error"


class Severity(Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    NIT = "nit"


@dataclass
class Finding:
    kind: str  # bug | warning | nit | needs_info
    description: str
    file: str | None = None
    line: int | None = None
    severity: Severity = Severity.INFO

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "description": self.description,
            "file": self.file,
            "line": self.line,
            "severity": self.severity.value,
        }


@dataclass
class ReviewResult:
    case_id: str
    reviewer: str
    status: ReviewStatus
    findings: List[Finding] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "reviewer": self.reviewer,
            "status": self.status.value,
            "findings": [f.to_dict() for f in self.findings],
            "error": self.error,
        }


def case_context(case) -> str:
    """Build the input a reviewer sees: PR text, diff and deployment evidence."""
    parts = [f"PR: {case.title}", f"Description: {case.description}", f"Diff:\n{case.diff}"]
    if case.evidence:
        parts.append(f"Deployment evidence:\n{case.evidence}")
    return "\n".join(parts)


def parse_findings_json(content: str) -> list[Finding]:
    """Parse a JSON array of findings; raise ValueError on malformed input.

    A reviewer that receives an unparseable response must record ERROR rather
    than COMPLETED with an empty finding list.
    """
    try:
        arr = json.loads(content)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"malformed findings JSON: {exc}") from exc
    if not isinstance(arr, list):
        raise ValueError("findings JSON must be a list")
    severities = {s.value: s for s in Severity}
    findings: list[Finding] = []
    for item in arr:
        if not isinstance(item, dict) or not isinstance(item.get("description"), str):
            raise ValueError("each finding must be an object with a string description")
        sev = str(item.get("severity", "info")).lower()
        line = item.get("line")
        if line is not None and (not isinstance(line, int) or isinstance(line, bool)):
            raise ValueError("finding line must be an integer or null")
        findings.append(
            Finding(
                kind=str(item.get("kind", "info")),
                description=item["description"],
                file=item.get("file"),
                line=line,
                severity=severities.get(sev, Severity.INFO),
            )
        )
    return findings


class BaseReviewer:
    name: str = "base"

    def review(self, case) -> ReviewResult:
        raise NotImplementedError

    def is_configured(self) -> bool:
        return False
