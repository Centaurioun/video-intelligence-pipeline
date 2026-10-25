# Independent fix verification — G-12 receipt/report reconciliation (commit 2)

- **Lane:** adversarial independent verification, read-only toward the repository; this memo is the only file written.
- **Worktree:** `.worktrees/g2-receipt-reconciliation-20261025`, branch `docs/g2-receipt-reconciliation-20261025`.
- **Reviewed commit:** `8c9b79f01e8a00e2eb007305d2c85bbc97665d20`; first commit `038ec0f396d1b0ddce079163e830b7195583645c`; base `078fd6f4b25cc1f684b16e249700e241b79cbe1c`.
- **Prior review memo:** `docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/lanes/independent-review.md` (7 findings; conclusions not trusted).
- **Question:** did commit 2 resolve those findings without regression?

## Verdict

**APPROVE_WITH_FINDINGS.** 0 blockers for opening the PR; 1 finding is not actually fixed (its new citation is still false), 2 were fixed only in part. No value error, no immutable-evidence edit, no product change, no test regression. Recommend a one-paragraph wording fix before merge; opening the PR (without merge) is safe.

## Scope check — PASS

```
$ git diff 038ec0f39..8c9b79f01 --name-status
M  .../G2_12_RECEIPT_REPORT_RECONCILIATION.md
A  .../lanes/independent-review.md
M  .../report-values.json
M  .../gate2-reliability-execution-report.md
M  tests/gate2/integration/test_report_receipt_reconciliation.py

$ git diff 078fd6f4b..8c9b79f01 --name-status -- \
    docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/ docs/project/ src/ scripts/
(empty)
```

No evidence, WBS, `src/`, `scripts/`, or other product path modified/deleted. `git status --porcelain` clean.

## Per-finding disposition

### Finding 1 (false root-cause command) — **OPEN / not fixed**

The new sentence at `G2_12_RECEIPT_REPORT_RECONCILIATION.md:79-81` claims the command is empty. Observed:

```
$ git log --all -S '187.3550' -- '*evidence*'
commit 73f2af2bbb18afb41f02377f0e72af9049a759d8
    docs(gate2): add G2.1.3 representative workload profile and measurement-readiness packet
...
```

The pathspec `*evidence*` matches `docs/agent-runs/2026-10-25-g2-1-3-representative-workload-profile/lanes/evidence-inventory.md`, committed at `73f2af2bb`, which quotes `187.3550` (line 283). So the cited command is **not** empty and the record is internally contradictory: the very next sentence names `73f2af2bb`. A corrected pathspec does behave as intended:

```
$ git log --all -S '187.3550' -- '*/evidence/*'       # empty
$ git log --all -S '187.3550' -- '*/evidence/*.raw.json'  # empty
$ git log --all -S '187.3550' --oneline
8c9b79f01, 038ec0f39, 73f2af2bb, 53d8a3c1d
```

Second claim ("survives in repository text only at `53d8a3c1d`, `73f2af2bb`, and this reconciliation record") is also literally false: `grep -rln '187\.3550'` at HEAD finds 11 tracked documents plus the test (e.g. `G2_1_3_GAP_REGISTER.md`, `G2_1_3_REPRESENTATIVE_WORKLOAD_PROFILE.md`, `README.md`, `SIX_CYCLE_REFINEMENT.md`, `latines/evidence-inventory.md`, `lanes/independent-verification.md`, `lanes/independent-recompute.md`, `lanes/independent-review.md`, the superseded report table, and the test). The load-bearing substance — **no committed carrier contains the value** — is true (narrow pathspecs empty; direct grep of `evidence/` empty). The fix must say "no committed carrier", not "the command is empty", and must not enumerate exhaustively.

### Finding 2 (non-existent `decision.json`) — **RESOLVED**

`grep -rn 'decision\.json'` in record/report/test returns only the new record line `... (no separate decision.json file exists; the block is embedded in each receipt)`. No existing-file citation remains; the report banner now says `receipt.json → decision`. Digest recomputes:

```
run-v2 / run-v2-confirmation:  disposition_digest claimed = b80c9ec5f3214abc28fa1f5ea84a8fcb6135abec05e0a54fa06770d60dc87859
digest_json(decision minus disposition_digest and decision_scope) = b80c9ec5…7859  MATCH
```

Both receipts carry the same `decision` block and same digest. (`decision_scope` is a receipt-level annotation added outside the digested `DecisionResult.to_dict()` document, which is legitimate.)

### Finding 3 (stale test count) — **RESOLVED**

All occurrences of `829`/`837` in the record/report/JSON were inspected: `829` now appears only as the historical/pre-G-12 count (`M-27`, `M-32`, record §6.5, report:63 "pre-G-12 suite", report:282, `report-values.json:148 prior_gate2_passed`) and `837` as current (record §8, report:285, JSON:149). No statement claims 829 is the current suite. Residual nit: the M-27 truth cell still says only "829 passed" without restating 837, but its scope is the historical row it adjudicates.

### Finding 4 (prose numbers unguarded) — **RESOLVED**

Imported the test module and called `_check_report` on the pristine report and on each held-out mutation:

```
PRISTINE problems: 0 []
'168.5×'->'999.9×'      occurrences=1 problems=1
'3,463×'->'9,999×'      occurrences=1 problems=1
'2,615×'->'8,888×'      occurrences=1 problems=1
'4,718,592'->'9,999,999' occurrences=1 problems=1  (missing '4,718,592 B ≈ 4.5 MiB')
'128 KiB'->'999 KiB'    occurrences=1 problems=1
'837 passed'->'9999 passed' occurrences=1 problems=1
```

Each mutation is rejected via a required-claim assertion. (The guard is literal-string based; numbers outside the required list remain unchecked, but every number listed in the finding is now covered.)

### Finding 5 (`_recompute` trusted the derived block) — **RESOLVED (acceptable residual)**

`_recompute` now reads raw carriers: `fixture_generation_wall_time`, `stage_execution_wall_time`, `restart_recovery_wall_time`, `peak_rss_bytes`, `disk_space_growth_bytes`; builds the latency aggregate from per-repetition `stage_latency_ms` summaries; recomputes stage throughput (`24 / busy_s`) and write throughput (`1,572,864 / busy_s`) from carrier stage times; and asserts the receipt's own derived block equals the carrier recompute. Verified `values == _recompute()` → `True`; e.g. run-v2 peak `42,532,864`, throughput `[2770.68, 4106.66, 4168.78]`, latency median-of-medians `0.210167`, confirmation peak `44,433,408`.

Residual inputs still taken from the receipt, not a raw carrier: `rss_before_bytes` (from `derived_observations`; no carrier exists), `disk.allocated_bytes` / `disk.files` (used only for display), `integrity.*` counts, and `receipt_digest`. Also `peak_rss_bytes` and `disk_space_growth_bytes` use carrier row `[0]` only — safe today because the peak carrier has exactly one row and all three disk rows are identical, but repetitions 2–3 of the disk carrier are not asserted equal. This residual reliance is acceptable for a report↔carrier check: these are receipt-recorded primitives rather than the narrative derived statistics the finding named, and receipt bytes are manifest-bound.

### Finding 6 / nit (field conflation; banner) — **PARTIALLY RESOLVED**

Field mapping fixed: `stage_execution_wall_time_ms` is now `column(stage_ms)` from the `stage_execution_wall_time` carrier, with an explicit equality assertion against `stage_busy_wall_time_ms`. The erratum banner now lists §3B table, §3B derived bullets, §4 final column, §4 payload ratio/fixture-cost/bound margin, §3A preview scope, §5 regression count, §10 artifact bytes. Compared with record §6's eight corrections, the banner still omits **§5's RED-phase evidence-class caveat** (§6 item 5, second half) and **§2's "by construction" / `base_sha` clarification** (§6 item 8). No value impact.

### Finding 9 (superseded tables verbatim) — **PARTIALLY**

- §4 superseded table: all 7 original rows present verbatim (0 missing).
- §3B superseded table: all **values** preserved, but the table is **not verbatim**. The original `53d8a3c1d` table had `Metric | Unit | run-v2 | confirmation | Bound`; the preserved copy drops the `Unit` and `Bound` columns and retitles headers (`Metric | run-v2 values as originally reported | confirmation values as originally reported`). 5 of the 9 original rows therefore fail an exact-string comparison. The record's §6.2 claim that "the complete original §3B table is preserved immediately below" overstates it; the test only asserts 4 preserved §3B rows. Values are correct; structure/history is abridged.

## Test and integrity evidence

```
$ PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts \
    /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
    -m pytest tests/gate2 -q -p no:cacheprovider
837 passed in 18.50s

$ ... -m pytest tests/gate2/integration/test_report_receipt_reconciliation.py -q -p no:cacheprovider
8 passed in 0.03s
```

`grep -c '^def test_'` on the file = **8**; `test_report_values_match_receipts_and_carriers` asserts `prior_gate2_passed 829`, `new_reconciliation_tests 8`, `current_gate2_passed 837`, and `current == prior + new`. JSON `tests` block matches the assertion.

Sanity: `BUNDLE_MANIFEST.json` **28/28** sha256 + byte counts verify; receipt sha256 are `f5943dab…d5fe` (run-v2) and `527651b2…dc68` (confirmation), matching the record; the record's 35-row matrix and `NOT_OBSERVED`/non-promotion language are intact.

## Residual issues (none blocking)

1. Record:79-81 — replace the false "command is empty" sentence with "no committed carrier contains the value (`git log --all -S … -- '*/evidence/*'` empty)" and drop the exhaustive "only at" enumeration.
2. Record §6.2 / report preserved §3B — either restore the full 5-column table verbatim or say "values preserved; unit/bound columns summarized".
3. Banner — add the §5 RED-phase caveat and §2 identity-digest clarification to match record §6.
4. M-27 truth cell could say "829 pre-G-12 / 837 current".

## PR safety

Opening the PR **without merging is safe**: the change is documentation plus one integrity test; no immutable evidence, WBS, `src/`, or product file is touched; the full Gate-2 suite is green at 837. The three residual issues above are documentation-accuracy polish and should be fixed in a small follow-up commit before merge, not treated as merge blockers for opening the PR.
