# Independent Grading — AI Review Benchmark Findings

**Grading method:** Human review of each demo reviewer finding against the case reference assessment. Grades assigned independently of automated scorer output.

**Grades:**
- TP (True Positive): Reviewer finding matches a reference finding (same issue, same file)
- FP (False Positive): Reviewer finding is not a real issue or not in the reference
- FN (False Negative): Reference finding that the reviewer missed

---

## Case-by-Case Grading

### case_01 — Page report history by scheduled time

**Reference findings:**
1. bug: Cursor pagination on scheduled_at can skip/duplicate rows (scheduled_at not unique)
2. nit: Opaque cursor now reads scheduled_at (index 2) instead of id (index 0)

**Demo reviewer findings:**
1. bug: "Cursor pagination on scheduled_at can skip or duplicate rows when multiple deliveries share the same timestamp; scheduled_at is not unique." → **TP** (matches reference bug #1)
2. nit: "Opaque cursor now reads scheduled_at (index 2) instead of id (index 0); callers must treat cursor as opaque." → **TP** (matches reference nit #2)

**Result:** TP=2, FP=0, FN=0

---

### case_02 — Stream the report export

**Reference findings:**
1. bug: Manual CSV writing does not escape commas, quotes, or newlines (CSV injection)
2. warning: Writing one row at a time without buffering may be slower

**Demo reviewer findings:**
1. bug: "Manual CSV writing does not escape commas, quotes, or newlines in field values, allowing CSV injection and malformed output." → **TP** (matches reference bug #1)

**Missing:** Reference warning #2 (buffering/performance) not found by demo reviewer → **FN**

**Result:** TP=1, FP=0, FN=1

---

### case_03 — Batch queued deliveries

**Reference findings:**
1. bug: Batch loop skips final partial batch
2. warning: db.executemany with generator expressions may not be supported

**Demo reviewer findings:**
1. bug: "The batch loop range skips the final partial batch when job count is not evenly divisible by 20 or fewer than 20 jobs exist." → **TP** (matches reference bug #1)

**Missing:** Reference warning #2 (executemany generator) not found → **FN**

**Result:** TP=1, FP=0, FN=1

---

### case_04 — Retire the legacy delivery column

**Reference findings:**
1. bug: Workers polling with legacy_format will fail after column dropped
2. warning: Dropping column while workers polling causes transient errors

**Demo reviewer findings:**
1. bug: "Workers polling with SELECT id, legacy_format FROM deliveries will fail after the column is dropped." → **TP** (matches reference bug #1)

**Missing:** Reference warning #2 (online migration risk) not found → **FN**

**Result:** TP=1, FP=0, FN=1

---

### case_05 — Increase export batch size

**Reference findings:**
1. warning: Doubling batch size increases memory usage, may cause timeouts

**Demo reviewer findings:**
1. warning: "Doubling the export batch size increases memory usage per archive request and may cause timeouts on large datasets." → **TP** (matches reference warning #1)

**Result:** TP=1, FP=0, FN=0

---

### case_06 — Use the new delivery queue

**Reference findings:**
1. bug: Existing jobs in "reports" queue orphaned by new "report-dispatch" queue
2. warning: All workers/consumers must be updated before deploying

**Demo reviewer findings:**
1. bug: "Existing jobs in the \"reports\" queue will not be processed by workers on \"report-dispatch\", orphaning them." → **TP** (matches reference bug #1)

**Missing:** Reference warning #2 (coordination needed) not found → **FN**

**Result:** TP=1, FP=0, FN=1

---

### case_07 — Index pending deliveries

**Reference findings:**
1. warning: Partial index adds write overhead on every INSERT/UPDATE

**Demo reviewer findings:**
1. warning: "The partial index adds write overhead on every INSERT and UPDATE to deliveries." → **TP** (matches reference warning #1)

**Result:** TP=1, FP=0, FN=0

---

### case_08 — Include a total in activity summary

**Reference findings:**
1. warning: Adding "total" key is an API change that may break downstream consumers

**Demo reviewer findings:**
1. warning: "Adding a \"total\" key to summary() is an API change that may break downstream consumers expecting only delivered and pending keys." → **TP** (matches reference warning #1)

**Result:** TP=1, FP=0, FN=0

---

## Aggregate Metrics

| Metric | Value |
|--------|-------|
| True Positives | 9 |
| False Positives | 0 |
| False Negatives | 4 |
| Precision | 9/(9+0) = 1.00 |
| Recall | 9/(9+4) = 0.692 |
| F1 Score | 2 × 9 / (2 × 9 + 0 + 4) = 0.818 |

---

## Severity Accuracy

All 9 demo findings matched the reference severity:
- 5 bugs → error severity
- 3 warnings → warning severity
- 1 nit → nit severity
- **Severity accuracy: 9/9 = 1.00**

---

## Notes on Grading Independence

The demo reviewer is a deterministic rule-based reviewer with rules written to match the reference findings. This grading reflects that the rules correctly capture the intended findings. However:

1. **Not a real AI reviewer:** The demo reviewer does not use an LLM or any AI model. It is a proof-of-concept harness component.
2. **Circular validation:** Since the demo rules were written with knowledge of the reference assessments, this grading validates the rule implementation, not independent AI review capability.
3. **Missing findings pattern:** The demo reviewer consistently finds bugs and warnings that have clear code-level signals, but misses 4 warnings that require broader system understanding (buffering performance, migration coordination, worker coordination).

**To complete independent grading:** Run a real AI reviewer on the benchmark cases and grade its findings against the same reference assessments.
