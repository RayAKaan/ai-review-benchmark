"""Run reviewers on cases, persist results as JSON, and support resume."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Iterable

from benchmark.cases import get_case
from benchmark.reviewers.base import BaseReviewer, ReviewResult, ReviewStatus
from benchmark.reviewers.demo import DemoReviewer


REVIEWERS: dict[str, type[BaseReviewer]] = {"demo": DemoReviewer}


def list_reviewers() -> list[str]:
    return list(REVIEWERS.keys())


def _load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8-sig") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        raise RuntimeError(f"Cannot read results file {path}: {exc}") from exc
    if not isinstance(data, list):
        raise RuntimeError(f"Results file {path} does not contain a JSON list")
    return data


def _save(path: Path, results: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    tmp.replace(path)


def _find_row_index(results: list[dict], reviewer: str, case_id: str) -> int | None:
    for i, r in enumerate(results):
        if r.get("reviewer") == reviewer and r.get("case_id") == case_id:
            return i
    return None


def _is_completed(row: dict) -> bool:
    return row.get("status") == ReviewStatus.COMPLETED.value


def run(
    reviewers: Iterable[str],
    cases: Iterable[str],
    out: str | Path = "reports/benchmark_run.json",
    resume: bool = True,
) -> list[dict]:
    """Run each reviewer on each case; persist and return result dicts."""
    unknown = [cid for cid in cases if get_case(cid) is None]
    if unknown:
        raise ValueError(f"Unknown case ids: {unknown}")

    case_list = [get_case(cid) for cid in cases]
    reviewer_names = list(reviewers)
    for rname in reviewer_names:
        if rname not in REVIEWERS:
            raise ValueError(f"Unknown reviewer: {rname}. Available: {list_reviewers()}")

    out_path = Path(out)
    results: list[dict] = _load(out_path) if resume else []
    instances = {rname: REVIEWERS[rname]() for rname in reviewer_names}

    for rname, reviewer in instances.items():
        for case in case_list:
            existing_index = _find_row_index(results, rname, case.case_id)
            if existing_index is not None and _is_completed(results[existing_index]):
                continue
            result: ReviewResult = reviewer.review(case)
            result_dict = result.to_dict()
            if existing_index is not None:
                results[existing_index] = result_dict
            else:
                results.append(result_dict)
            _save(out_path, results)

    _save(out_path, results)
    return results
