# Results — AI Review Benchmark

This report covers the **eight-case benchmark run** only. Repository-level PR
reviews (Proofline and CodeRabbit on PR #1) are recorded separately in
`REMEDIATION_REPORT.md` and are never combined with these results.

## Reproducing the run

```powershell
python run_benchmark.py run --reviewer demo --cases case_01 case_02 case_03 case_04 case_05 case_06 case_07 case_08 --out reports/demo_official_cases.json --no-resume
python run_benchmark.py report --in reports/demo_official_cases.json
```

Committed evidence: `reports/demo_official_cases.json` (8 results).
Manual cross-check: `reports/independent_grading.md`.

## Coverage

All 8 official cases completed with the offline `demo` reviewer. No real
provider has completed per-case runs.

## Scoring (automated, one-to-one matching)

| Case | Reference findings | TP | FP | FN | Precision | Recall | F1 | Severity acc. |
|------|--------------------|----|----|----|-----------|--------|----|---------------|
| case_01 | 2 | 2 | 0 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |
| case_02 | 2 | 1 | 0 | 1 | 1.00 | 0.50 | 0.67 | 1.00 |
| case_03 | 2 | 1 | 0 | 1 | 1.00 | 0.50 | 0.67 | 1.00 |
| case_04 | 2 | 1 | 0 | 1 | 1.00 | 0.50 | 0.67 | 1.00 |
| case_05 | 1 | 1 | 0 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |
| case_06 | 2 | 1 | 0 | 1 | 1.00 | 0.50 | 0.67 | 1.00 |
| case_07 | 1 | 1 | 0 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |
| case_08 | 1 | 1 | 0 | 0 | 1.00 | 1.00 | 1.00 | 1.00 |
| **Overall** | **13** | **9** | **0** | **4** | **1.00** | **0.692** | **0.818** | **1.00** |

The four false negatives are system-level warnings the rule-based demo
reviewer does not detect: buffering/performance (case_02), `executemany`
generator support (case_03), online-migration coordination (case_04), and
worker/consumer coordination (case_06).

## Manual cross-check

`reports/independent_grading.md` grades each demo finding and each missed
reference finding by hand, independently of the automated scorer. It agrees
with the automated results: TP=9, FP=0, FN=4, precision=1.00, recall=0.692,
F1=0.818, severity accuracy=1.00.

## Honest limitations

1. **Circular validation:** the demo rules were written with knowledge of the
   reference assessments; this validates the harness, not independent AI
   review capability.
2. **Matching heuristic:** file/line plus keyword overlap may misgrade a
   legitimately phrased finding; borderline calls need a human second reader.
3. **No per-case real-provider runs:** Proofline and CodeRabbit reviewed the
   repository at PR level (see `REMEDIATION_REPORT.md`), not the eight cases.
4. **Datasets are not comparable:** per-case demo metrics and PR-level review
   findings measure different things and are never combined into one ranking.
