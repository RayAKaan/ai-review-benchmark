"""Coverage table and scoring report generator."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from benchmark.runner import _load
from benchmark.scorer import score_results


def coverage_table(results: list[dict], reviewers: Iterable[str], case_ids: Iterable[str]) -> str:
    reviewers = list(reviewers)
    case_ids = list(case_ids)
    statuses = {(r["reviewer"], r["case_id"]): r.get("status") for r in results}

    lines = ["Provider-by-case coverage", "=" * 46]
    header = "".rjust(16) + "".join(f"  {cid:>14}" for cid in case_ids)
    lines.append(header)
    lines.append("-" * len(header))
    for rv in reviewers:
        row = rv.rjust(16)
        for cid in case_ids:
            cell = statuses.get((rv, cid), "unattempted")
            row += f"  {cell:>14}"
        lines.append(row)
    return "\n".join(lines) + "\n"


def scoring_report(results: list[dict]) -> str:
    case_scores, reviewer_scores = score_results(results)
    cols = f"{'reviewer':<14} {'cases':>5} {'TP':>4} {'FP':>4} {'FN':>4} {'prec':>6} {'recall':>6} {'F1':>6} {'sev':>6}"
    lines = ["Scoring vs Proofline reference assessment", "=" * 46, "", "Per-reviewer:", "  " + cols, "  " + "-" * (len(cols) + 2)]
    for rs in reviewer_scores:
        lines.append(
            f"  {rs.reviewer:<14} {rs.cases_scored:>5} {rs.tp:>4} {rs.fp:>4} {rs.fn:>4} "
            f"{rs.precision:>6.2f} {rs.recall:>6.2f} {rs.f1:>6.2f} {rs.severity_accuracy:>6.2f}"
        )

    lines += ["", "Per-case detail:", "  " + cols, "  " + "-" * (len(cols) + 2)]
    for cs in sorted(case_scores, key=lambda s: (s.case_id, s.reviewer)):
        lines.append(
            f"  {cs.case_id:<14} {1:>5} {cs.tp:>4} {cs.fp:>4} {cs.fn:>4} "
            f"{cs.precision:>6.2f} {cs.recall:>6.2f} {cs.f1:>6.2f} {cs.severity_accuracy:>6.2f}"
        )

    tp = sum(rs.tp for rs in reviewer_scores)
    fp = sum(rs.fp for rs in reviewer_scores)
    fn = sum(rs.fn for rs in reviewer_scores)
    sc = sum(rs.severity_correct for rs in reviewer_scores)
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    sev = sc / tp if tp else 0.0
    lines += [
        "", "Overall:",
        f"  TP={tp} FP={fp} FN={fn} precision={prec:.2f} recall={rec:.2f} F1={f1:.2f} severity_accuracy={sev:.2f}",
        "",
        "Limitation: Matching uses file/line plus keyword overlap; findings phrased",
        "differently may be missed. See RESULTS.md for the manual cross-check.",
    ]
    return "\n".join(lines) + "\n"


def generate_report(results_path: str | Path) -> dict:
    results = _load(Path(results_path))
    reviewers = sorted({r["reviewer"] for r in results})
    case_ids = sorted({r["case_id"] for r in results})
    return {
        "coverage": coverage_table(results, reviewers, case_ids),
        "scoring": scoring_report(results),
        "n_results": len(results),
        "reviewers": reviewers,
        "case_ids": case_ids,
    }
