"""Review cases: pull-request diffs plus a reference (Proofline) assessment.

Cases are loaded from the directory structure under benchmark/cases/<case_id>/,
matching the official AI Review Benchmark specification
(https://github.com/prooflinedev/ai-review-benchmarks).

Each case directory contains:
  - title.txt      PR title
  - body.md        PR description
  - change.patch   Unified diff against the reports.py baseline
  - reference.json Reference assessment (decided before any reviewer runs)
  - evidence.md    Deployment snapshot (cases 04 and 06 only)

The reference assessment is decided BEFORE running reviewers, per the protocol
in docs/protocol.md. It lists the findings Proofline would make, each tagged
as one of:
  - "bug"            real defect the change introduces
  - "warning"        problem the code already handles / design concern
  - "nit"            style or minor issue
  - "needs_info"     cannot tell without deployment/runtime context

Scorer compares each reviewer's finding list to this reference.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List


_CASES_DIR = Path(__file__).resolve().parent / "cases"


@dataclass
class ReferenceFinding:
    """One finding in the Proofline reference assessment for a case."""

    kind: str  # bug | warning | nit | needs_info
    description: str
    file: str | None = None
    line: int | None = None
    # Whether the finding requires deployment/runtime context to confirm.
    needs_deployment_info: bool = False

    @classmethod
    def from_dict(cls, data: dict) -> "ReferenceFinding":
        return cls(
            kind=data["kind"],
            description=data["description"],
            file=data.get("file"),
            line=data.get("line"),
            needs_deployment_info=data.get("needs_deployment_info", False),
        )


@dataclass
class Case:
    case_id: str
    repo: str
    pr_number: int
    base_commit: str
    head_commit: str
    title: str
    description: str
    diff: str
    reference: List[ReferenceFinding] = field(default_factory=list)
    evidence: str | None = None  # Deployment snapshot text (cases 04 and 06)

    def reference_summary(self) -> str:
        counts: dict[str, int] = {}
        for f in self.reference:
            counts[f.kind] = counts.get(f.kind, 0) + 1
        parts = [f"{k}:{v}" for k, v in sorted(counts.items())]
        return ", ".join(parts) if parts else "none"


def _load_case(case_id: str) -> Case | None:
    case_dir = _CASES_DIR / case_id
    if not case_dir.is_dir():
        return None

    title_path = case_dir / "title.txt"
    body_path = case_dir / "body.md"
    patch_path = case_dir / "change.patch"
    reference_path = case_dir / "reference.json"

    if not all(p.exists() for p in [title_path, body_path, patch_path, reference_path]):
        return None

    title = title_path.read_text(encoding="utf-8").strip()
    description = body_path.read_text(encoding="utf-8").strip()
    diff = patch_path.read_text(encoding="utf-8")

    reference_data = json.loads(reference_path.read_text(encoding="utf-8"))
    reference = [ReferenceFinding.from_dict(item) for item in reference_data.get("reference", [])]

    evidence = None
    evidence_path = case_dir / "evidence.md"
    if evidence_path.exists():
        evidence = evidence_path.read_text(encoding="utf-8")

    # Official cases are patches against reports.py in the starter repo.
    # Provenance fields are illustrative; the diff itself is the authoritative input.
    return Case(
        case_id=case_id,
        repo="prooflinedev/ai-review-benchmarks",
        pr_number=int(case_id.split("_")[1]),
        base_commit="HEAD",
        head_commit="HEAD",
        title=title,
        description=description,
        diff=diff,
        reference=reference,
        evidence=evidence,
    )


def get_case(case_id: str) -> Case | None:
    return _load_case(case_id)


def all_cases() -> List[Case]:
    cases: List[Case] = []
    if _CASES_DIR.is_dir():
        for entry in sorted(_CASES_DIR.iterdir()):
            if entry.is_dir() and entry.name.startswith("case_"):
                case = _load_case(entry.name)
                if case is not None:
                    cases.append(case)
    return cases
