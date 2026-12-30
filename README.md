# AI Review Benchmark

A small, reproducible harness for comparing AI pull-request reviewers on the
same eight official cases and scoring their findings against Proofline's
reference assessments. Built for the Proofline Software Engineering Intern
(Developer Tools) application, following the official specification at
https://github.com/prooflinedev/ai-review-benchmarks.

## What it does

1. Loads eight official review cases (`benchmark/cases/case_01`..`case_08`),
   each with a PR title, description, unified diff against the `reports.py`
   baseline, and a pre-decided reference assessment.
2. Passes the same context (PR text, diff, and deployment evidence where
   supplied) to each configured reviewer through one common interface.
3. Persists findings as JSON with straightforward resume support.
4. Scores findings with one-to-one matching against the reference and reports
   TP, FP, FN, precision, recall, F1 and severity accuracy.
5. Prints a coverage table and a scoring report.

## Architecture

```
benchmark/
  cases.py                 Case loader (title, body, diff, reference, evidence)
  cases/case_01..08/       Official cases (title.txt, body.md, change.patch,
                           reference.json; evidence.md on cases 04 and 06)
  reports.py               Baseline report service (from official starter)
  migrations/001_initial.sql  Baseline schema (from official starter)
  reviewers/
    base.py                BaseReviewer, Finding, ReviewResult, case_context,
                           parse_findings_json
    demo.py                Deterministic demo reviewer (offline, no API key)
  runner.py                Executes reviewers, persists JSON, simple resume
  scorer.py                One-to-one matching -> TP/FP/FN and metrics
  report.py                Coverage table + scoring report
run_benchmark.py           CLI: run / report / list
reports/
  demo_official_cases.json Committed demo run (8 results)
  independent_grading.md   Manual cross-check of the demo findings
  coderabbit/pr01_remote_review.jsonl  Genuine CodeRabbit PR-level review
tests/                     Regression tests
```

Only the Python standard library is required (`requirements.txt` has no
external packages). No cloud infrastructure is bundled.

## How to run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pytest tests/ -v

python run_benchmark.py list
python run_benchmark.py run --reviewer demo --cases case_01 case_02 case_03 case_04 case_05 case_06 case_07 case_08 --out reports/demo_official_cases.json --no-resume
python run_benchmark.py report --in reports/demo_official_cases.json
```

`run` persists after every reviewer–case pair; re-running without
`--no-resume` skips already-completed pairs and retries non-completed ones.

## How scoring works

Each finding is matched to at most one unmatched reference finding (one-to-one),
and each unmatched reference finding is a false negative:

1. Same file **and** same line is decisive (when both line numbers exist).
2. If a line number is missing on either side, matching requires the same file
   plus at least two shared meaningful keywords. A missing line number alone
   never counts as a match.
3. If a file name is missing on one side, at least two shared keywords are
   required.

From the assignment:
- **TP** = matched bug/warning/nit findings; **FP** = unmatched findings;
  **FN** = unmatched reference findings.
- **Precision** = TP / (TP + FP); **Recall** = TP / (TP + FN);
  **F1** = 2TP / (2TP + FP + FN).
- **Severity accuracy** = matched findings whose severity matches the
  reference kind (`bug`→error, `warning`→warning, `nit`→nit) / TP.

Unparseable reviewer responses are recorded as `error`, never as `completed`
with zero findings. Unknown case IDs and reviewer names raise `ValueError`.

## Actual experimental results

The deterministic demo reviewer completed all eight official cases:

| Metric | Value |
|--------|-------|
| Cases completed | 8 / 8 |
| TP | 9 |
| FP | 0 |
| FN | 4 |
| Precision | 1.00 |
| Recall | 0.692 |
| F1 | 0.818 |
| Severity accuracy | 1.00 |

Full per-case breakdown and the manual cross-check are in `RESULTS.md`.
Genuine repository-level PR reviews (Proofline and CodeRabbit on PR #1) are
recorded in `REMEDIATION_REPORT.md` and kept **separate** from these per-case
demo results — the two datasets are not combined into one comparison.

## Limitations

- The demo reviewer is rule-based and deterministic; it validates the harness
  end-to-end and is not a claim of AI review quality. Its rules were written
  with knowledge of the reference assessments (circular validation).
- Matching uses file/line plus keyword overlap, so a legitimate finding
  phrased differently can be scored as a false positive or false negative.
- No real provider has completed per-case benchmark runs; that requires API
  credentials or per-case PRs. Proofline and CodeRabbit reviewed the project
  repository at PR level, not case by case.

## Adding another reviewer

1. Create `benchmark/reviewers/<provider>.py` subclassing `BaseReviewer` and
   implement `review(case) -> ReviewResult`.
2. Use `case_context(case)` so the reviewer receives PR text, diff and
   deployment evidence uniformly.
3. Validate any structured response with `parse_findings_json()`; on a
   malformed response return `status=ReviewStatus.ERROR`.
4. Register the class in `REVIEWERS` in `benchmark/runner.py`.

## Test suite

43 tests cover case diff validity, runner persistence/resume/validation,
one-to-one matching, missing line numbers, TP/FP/FN and derived metrics,
severity accuracy, and malformed response parsing. Run with
`python -m pytest tests/ -v`.
