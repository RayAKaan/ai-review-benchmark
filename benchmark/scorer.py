"""Score reviewer findings against the Proofline reference assessment.

Every finding is matched to at most one reference finding (one-to-one) and every
unmatched reference finding is counted as a false negative, so precision,
recall, F1 and severity accuracy are all computed from the same assignment.

Matching priority (strongest first):
  1. Same file and same line, when both line numbers are present.
  2. Same file plus >=2 shared meaningful keywords, when a line number is
     missing on either side. Missing line numbers never count as a match by
     themselves.
  3. >=2 shared meaningful keywords when a file name is missing on one side.
"""

from __future__ import annotations

from dataclasses import dataclass

from benchmark.cases import Case, ReferenceFinding, get_case


_STOPWORDS = {
    "the", "and", "for", "with", "from", "this", "that", "code", "file",
    "line", "function", "return", "make", "add", "use", "not", "will",
    "after", "when", "because", "they", "their", "have", "been", "does",
}
_EXPECTED_SEVERITY = {"bug": "error", "warning": "warning", "nit": "nit", "needs_info": "info"}


def _keywords(text: str) -> set[str]:
    return {w.lower().strip(".,()\"'") for w in text.split() if len(w) > 3} - _STOPWORDS


def _overlap(a: str, b: str) -> int:
    return len(_keywords(a) & _keywords(b))


def _compatible(finding_kind: str, ref_kind: str) -> bool:
    if finding_kind == "needs_info" or ref_kind == "needs_info":
        return finding_kind == ref_kind
    return ref_kind in ("bug", "warning", "nit")


def _match_strength(f: dict, ref: ReferenceFinding) -> int:
    if not _compatible(f.get("kind", "info"), ref.kind):
        return 0
    f_file, r_file = f.get("file"), ref.file
    f_line, r_line = f.get("line"), ref.line
    same_file = f_file is not None and r_file is not None and f_file == r_file
    if same_file and f_line is not None and r_line is not None:
        return 3 if f_line == r_line else 0
    if _overlap(str(f.get("description", "")), ref.description) < 2:
        return 0
    if same_file:
        return 2
    if f_file is None or r_file is None:
        return 1
    return 0


@dataclass
class MatchResult:
    tp: int
    fp: int
    fn: int
    needs_info: int
    severity_correct: int


def match_findings(findings: list[dict], reference: list[ReferenceFinding]) -> MatchResult:
    """Assign findings to reference findings one-to-one and count TP/FP/FN."""
    pairs = []
    for fi, f in enumerate(findings):
        for ri, ref in enumerate(reference):
            strength = _match_strength(f, ref)
            if strength:
                pairs.append((strength, _overlap(str(f.get("description", "")), ref.description), fi, ri))
    pairs.sort(key=lambda p: (p[0], p[1]), reverse=True)

    used_findings: set[int] = set()
    used_refs: set[int] = set()
    assigned: list[tuple[int, int]] = []
    for _, _, fi, ri in pairs:
        if fi in used_findings or ri in used_refs:
            continue
        used_findings.add(fi)
        used_refs.add(ri)
        assigned.append((fi, ri))

    tp = 0
    needs_info = 0
    severity_correct = 0
    for fi, ri in assigned:
        ref = reference[ri]
        if ref.kind == "needs_info":
            needs_info += 1
        else:
            tp += 1
        if findings[fi].get("severity") == _EXPECTED_SEVERITY.get(ref.kind):
            severity_correct += 1

    fp = len(findings) - len(used_findings)
    fn = len(reference) - len(used_refs)
    return MatchResult(tp=tp, fp=fp, fn=fn, needs_info=needs_info, severity_correct=severity_correct)


def _metrics(tp: int, fp: int, fn: int, severity_correct: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    severity_accuracy = severity_correct / tp if tp else 0.0
    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "severity_accuracy": round(severity_accuracy, 3),
    }


@dataclass
class CaseScore:
    case_id: str
    reviewer: str
    tp: int
    fp: int
    fn: int
    needs_info: int
    severity_correct: int
    precision: float
    recall: float
    f1: float
    severity_accuracy: float

    def to_dict(self) -> dict:
        return {
            "case_id": self.case_id,
            "reviewer": self.reviewer,
            "tp": self.tp, "fp": self.fp, "fn": self.fn,
            "needs_info": self.needs_info,
            "severity_correct": self.severity_correct,
            **_metrics(self.tp, self.fp, self.fn, self.severity_correct),
        }


@dataclass
class ReviewerScore:
    reviewer: str
    cases_scored: int
    tp: int
    fp: int
    fn: int
    needs_info: int
    severity_correct: int
    precision: float
    recall: float
    f1: float
    severity_accuracy: float

    def to_dict(self) -> dict:
        return {
            "reviewer": self.reviewer,
            "cases_scored": self.cases_scored,
            "tp": self.tp, "fp": self.fp, "fn": self.fn,
            "needs_info": self.needs_info,
            "severity_correct": self.severity_correct,
            **_metrics(self.tp, self.fp, self.fn, self.severity_correct),
        }


def score_results(results: list[dict]) -> tuple[list[CaseScore], list[ReviewerScore]]:
    """Score every completed (reviewer, case) pair against its reference."""
    case_scores: list[CaseScore] = []
    by_reviewer: dict[str, list[CaseScore]] = {}

    for r in results:
        if r.get("status") != "completed":
            continue
        case_id = r["case_id"]
        reviewer = r["reviewer"]
        case: Case | None = get_case(case_id)
        if case is None:
            continue
        m = match_findings(r.get("findings", []), case.reference)
        metrics = _metrics(m.tp, m.fp, m.fn, m.severity_correct)
        cs = CaseScore(
            case_id=case_id, reviewer=reviewer,
            tp=m.tp, fp=m.fp, fn=m.fn, needs_info=m.needs_info,
            severity_correct=m.severity_correct, **metrics,
        )
        case_scores.append(cs)
        by_reviewer.setdefault(reviewer, []).append(cs)

    reviewer_scores = []
    for reviewer, scores in by_reviewer.items():
        tp = sum(s.tp for s in scores)
        fp = sum(s.fp for s in scores)
        fn = sum(s.fn for s in scores)
        ni = sum(s.needs_info for s in scores)
        sc = sum(s.severity_correct for s in scores)
        reviewer_scores.append(
            ReviewerScore(reviewer=reviewer, cases_scored=len(scores),
                          tp=tp, fp=fp, fn=fn, needs_info=ni, severity_correct=sc,
                          **_metrics(tp, fp, fn, sc))
        )
    return case_scores, reviewer_scores
