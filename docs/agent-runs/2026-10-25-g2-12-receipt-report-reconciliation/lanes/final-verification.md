# Final independent verification — G-12 receipt/report reconciliation (commit 3)

- **Lane:** final independent verification, read-only toward the repository; this memo is the only file written.
- **Worktree:** `.worktrees/g2-receipt-reconciliation-20261025`, branch `docs/g2-receipt-reconciliation-20261025`.
- **Reviewed commit:** `40ae83fe7a99d979f6d6d70a2f86177b08b2a113`; prior `8c9b79f01e8a00e2eb007305d2c85bbc97665d20` and `038ec0f396d1b0ddce079163e830b7195583645c`; base `078fd6f4b25cc1f684b16e249700e241b79cbe1c`.
- **Prior memos:** `lanes/independent-review.md` (7 findings) and `lanes/fix-verification.md` (4 residuals).
- **Question:** are the prior lane's residual findings resolved by commit 3, without regression?

## Verdict

**APPROVE_WITH_FINDINGS.** 0 blockers. All six residual checks are substantively **RESOLVED**; two minor documentation-precision nits remain (non-blocking). No value error, no immutable-evidence edit, no product change, no test regression. Opening the PR **without merging is safe**.

## Item 1 — scope of the delta — RESOLVED

```
$ git diff 8c9b79f01..40ae83fe7 --name-status
M  docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/G2_12_RECEIPT_REPORT_RECONCILIATION.md
A  docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/lanes/fix-verification.md
M  docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md
M  tests/gate2/integration/test_report_receipt_reconciliation.py
```

Exactly the report, the reconciliation record, the test, and the fix-verification memo. No evidence, WBS, `src/`, `scripts/`, or other product path. `git status --porcelain` clean before writing this memo.

## Item 2 — verbatim preservation of the superseded §3B table — RESOLVED

Extracted the 9-row × 5-column table from `git show 53d8a3c1d:docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md` (rows 99–107) and compared to the "Original (superseded) §3B values" table at `gate2-reliability-execution-report.md:146-154`:

```
byte-identical: True
diff: IDENTICAL (9 rows x 5 cols)
```

All nine rows and all five columns (`Metric | Unit | run-v2 values (median) | confirmation values (median) | Bound`) match byte-for-byte, including the `×3`, thousands separators, and the parenthesised medians. No differing row.

## Item 3 — provenance sentence and command — RESOLVED (nit F1)

The record now cites `git log --all -S '187.3550' -- '*/evidence/*'` (`G2_12_RECEIPT_REPORT_RECONCILIATION.md:78`). Exact run:

```
$ git log --all -S '187.3550' -- '*/evidence/*'
(empty; exit 0)

$ grep -rn "187.3550\|185.3045\|186.3842" docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/
(no output; grep exit 1)

$ find docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/ -type f | wc -l
29        # 28 manifest files + BUNDLE_MANIFEST.json
```

The load-bearing claim is true: **no committed carrier or evidence file contains the literal**; it is never committed measurement evidence. The earlier false pathspec `'*evidence*'` is gone.

Minor **F1 (non-blocking):** the accompanying sentence (`:78-82`) still reads "The literal survives **only** in documents that quote the stale report — the `53d8a3c1d` report and commit message, the later independent-audit memo at `73f2af2bb`, the preserved superseded table in the corrected report, and this reconciliation record — never as committed measurement evidence." That four-item list is not exhaustive: the literal also survives in the six `G2_1_3` packet documents added at `73f2af2bb` (`G2_1_3_GAP_REGISTER.md`, `G2_1_3_REPRESENTATIVE_WORKLOAD_PROFILE.md`, `README.md`, `SIX_CYCLE_REFINEMENT.md`, `lanes/evidence-inventory.md`, `lanes/independent-verification.md`), in the three lane memos here, and in the test (`test_report_receipt_reconciliation.py:406,596,623`). Also, `73f2af2bb` is a seven-file packet, not a single "independent-audit memo". The category ("documents that quote the stale report") is accurate; the enumerated list looks exhaustive but is not. No false claim about *evidence status* is made.

## Item 4 — erratum banner enumeration — RESOLVED (nit F2)

`gate2-reliability-execution-report.md:20-24` now reads:

```
> **ERRATUM — G-12 (2026-10-25).** The §3B measured-value table, the §3B
> derived bullets, the final column of the §4 table, the §4 payload ratio,
> fixture-cost range and bound margin, the §3A preview-invocation fixture-digest
> scope, the §5 RED-phase evidence-class caveat and regression count, the §2
> identity-digest "by construction" scope, and the §10 artifact-payload bytes were
> transcribed from an invocation whose bundle was never committed.
```

Both required additions are present: the **§5 RED-phase evidence-class caveat** (with its regression count) and the **§2 identity-digest "by construction" scope**, alongside the earlier items. Spot-checks of the banner's factual claims:

- `BUNDLE_MANIFEST.json` carries `14 + 14 = 28` files; the bundle test verifies all 28 (`test_evidence_manifest_still_verifies` green).
- `receipt.json → decision` digest: `b80c9ec5f3214abc28fa1f5ea84a8fcb6135abec05e0a54fa06770d60dc87859`, matching the banner and both receipts.
- No evidence file changed in `8c9b79f01..40ae83fe7` (`git diff --name-only -- .../evidence/` empty), so "Evidence files, receipts, preregistrations … were not modified" holds.
- §2's "by construction" scope is accurate: `src/gate2/runner.py:551` `_configuration()` contains only schema/generator/executor/dimensions/seed/interruption/fault-rule keys, no `base_sha`; the earlier `WorkloadSpec.config_digest` did embed it, as stated.

Minor **F2 (non-blocking):** the banner's blanket "were transcribed from an invocation whose bundle was never committed … corrected in place below from the committed … carriers" is causal shorthand that is imprecise for three listed items: the §5 RED-phase caveat is process narration (not a transcription), the §2 "by construction" scope is a clarification, and the §4 payload ratio / §10 artifact bytes are arithmetic derived from payload sizes. The record's §6 gives the correct per-item mechanism. No value claimed by the banner is false.

## Item 5 — test coverage and negative efficacy — RESOLVED

`expected_preserved_3b` (`test_report_receipt_reconciliation.py:402-464`) now enumerates all **9** rows, each as a 5-element list (`metric`, `Unit`, run-v2, confirmation, `Bound`), with `assert len(preserved_3b) == 9`. `_table_rows` (`:223-238`) scopes by `start_marker="\nOriginal (superseded) §3B values"` so it parses the preserved table (not the corrected one), and the parse yields exactly `9` rows × `5` columns. The corrected-table parse still uses `text.index(header)` and finds the corrected table first.

```
$ ... -m pytest tests/gate2/integration/test_report_receipt_reconciliation.py -q -p no:cacheprovider
8 passed in 0.05s

$ PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts \
    /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate2 -q -p no:cacheprovider
837 passed in 21.23s
```

In-memory mutation proof (imported the module and called `_check_report`):

```
PRISTINE problems: 0 []
PRESERVED-3B mutation occurrences=1 problems=1
    preserved §3B row fixture_generation_wall_time: [..., '999.99', ...] != [..., '187.3550, 185.3045, 186.3842 (186.38)', ...]
CORRECTED-3B mutation occurrences=1 problems=1
    §3B row fixture_generation_wall_time: [..., '999.99', ...] != [..., '178.02525, 173.118959, 174.831208 (174.83)', ...]
PARSED preserved rows: 9 cols: [5]
```

A mutated preserved row and a mutated corrected row each produce a problem; the pristine report yields none.

## Item 6 — no report value changed between commit 2 and commit 3 — RESOLVED

`git diff 8c9b79f01..40ae83fe7 -- gate2-reliability-execution-report.md` contains exactly two hunks: the erratum banner (wording) and the preserved §3B table (structure: 3 columns → the full 5-column original). Section-extraction hashes are identical across the two commits:

```
corrected_3B      identical: True   sha d8c1e937616ac9c3
corrected_4       identical: True   sha 8793abbec12a5188
derived_bullets   identical: True   sha 85428f93872beb7e
```

The only numeric additions are the `Unit`/`Bound` cells restored into the *superseded* table (`ms`, `bytes`, `30000`, `200,000,000`, `8,000,000`, `0`, `24`), which were already present in the original `53d8a3c1d` table and are historical, not corrected, values. Corrected §3B, §4, and every derived number are byte-identical.

## Test and integrity evidence

- Reconciliation file: **8 passed**.
- Full Gate-2 suite: **837 passed**.
- `BUNDLE_MANIFEST.json`: **28/28** files verify (test green).
- `git log --all -S '187.3550' -- '*/evidence/*'`: empty; evidence-tree grep: empty.
- No evidence/WBS/src/scripts path in the reviewed delta.

## Residual issues (none blocking)

1. **F1** — record `:78-82`: the "only …" enumeration of where the literal survives is not exhaustive (G2_1_3 packet docs, lane memos, test). Consider "e.g." / "among other quotation sites", or drop "only".
2. **F2** — report banner `:20-24`: the blanket "transcribed from an invocation whose bundle was never committed" over-generalises the §5 RED-phase caveat, the §2 scope clarification, and the §4/§10 arithmetic. No value impact; the record §6 carries the accurate per-item mechanism.

## PR safety

Opening the PR **without merging is safe**: the change is documentation plus one integrity test; no immutable evidence, WBS, `src/`, `scripts/`, or product file is touched; the full Gate-2 suite is green at 837, the reconciliation file at 8; the superseded §3B table is now byte-verbatim. The two residual nits are documentation-precision polish for a later commit, not merge blockers for opening the PR.

---

*One file written: this memo. No commit, no push reported.*
