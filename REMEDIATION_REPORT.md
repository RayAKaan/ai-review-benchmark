# Remediation & Evidence Record

Genuine repository-level reviews of this project's PR #1, plus the fixes they
prompted. These are **PR-level reviews of the whole repository**, not benchmark
case runs; they are reported separately from `RESULTS.md`.

## Proofline review (PR #1)

- **Review ID:** `01a2c3a1-fc02-76a6-a1ae-098c87b20cd7`
- **Review URL:** https://proofline.sh/orgs/by-id/01a2c394-52dd-7660-a122-80e82ab5464d/reviews/01a2c3a1-fc02-76a6-a1ae-098c87b20cd7
- **Outcome:** COMPLETED; 5 findings (1 SERIOUS, 4 WARNING)
- **Raw evidence:** `proofline_review_01a2c3a1_evidence.json` (retained externally, not committed; no credentials)

| # | Severity | Finding | Resolution |
|---|----------|---------|------------|
| 1 | SERIOUS | `_load` returned `[]` on corrupt JSON / IO error, then overwrote results | Raises `RuntimeError`; returns `[]` only when file is absent |
| 2 | WARNING | `requirements.txt` referenced a non-existent package | Standard library only, no external dependencies |
| 3 | WARNING | Case diff hunk line counts did not match hunk bodies | All 8 case diffs corrected; verified by `tests/test_cases.py` |
| 4 | WARNING | Single shared keyword marked a finding "correct" | Matching now requires same file+line or ≥2 meaningful keywords |
| 5 | WARNING | Resume treated `skipped`/`error` rows as completed | Only `completed` rows skip; others are replaced in place |

All 5 findings were independently validated as genuine and remediated.

## CodeRabbit remote review (PR #1)

- **Command:** `coderabbit review --remote RayAKaan/ai-review-benchmark --base main --source-branch feature/ai-review-benchmark --agent`
- **Review URL:** https://github.com/RayAKaan/ai-review-benchmark/pull/1 (historical PR; raw findings preserved below)
- **Outcome:** Completed; 8 major-severity findings
- **Raw evidence:** `reports/coderabbit/pr01_remote_review.jsonl` (committed NDJSON)

| # | Area | Finding | Resolution in simplified design |
|---|------|---------|---------------------------------|
| 1 | `case_03/reference.json` | Answer key credits unsupported `executemany` warning | Reference left intact; counted as a missed finding in manual grading |
| 2 | `coderabbit.py` | Wrong API endpoint, auth and payload | Non-working adapter removed |
| 3 | `llm.py` | Ignored supplied deployment evidence | `case_context()` passes evidence uniformly |
| 4 | `scorer.py` | Two missing line numbers treated as decisive match | Missing lines require file + ≥2 keywords |
| 5 | `llm.py` | Unparseable response returned `[]` with `COMPLETED` | `parse_findings_json()` raises; caller records `ERROR` |
| 6 | `proofline.py` | Omitted deployment evidence | Non-working adapter removed |
| 7 | `scorer.py` | Missed reference findings never counted (no recall) | One-to-one assignment computes TP/FP/FN, precision, recall, F1 |
| 8 | `scorer.py` | Reviewer rankings could compare different case sets | Report scores completed pairs only; no cross-dataset ranking |

## Verification

- `python -m pytest tests/ -v` → 43 passed
- `python run_benchmark.py report --in reports/demo_official_cases.json` → TP=9, FP=0, FN=4, precision=1.00, recall=0.692, F1=0.818, severity accuracy=1.00

No API keys, tokens, credentials or personal recovery backups are present in
this repository.
