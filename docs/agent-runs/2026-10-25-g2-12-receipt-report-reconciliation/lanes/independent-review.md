# Independent review — G-12 receipt/report reconciliation

- **Lane:** independent adversarial review (read-only toward the repository; this memo is the only file written).
- **Worktree:** `.worktrees/g2-receipt-reconciliation-20261025`, branch `docs/g2-receipt-reconciliation-20261025`.
- **Reviewed commit:** `038ec0f396d1b0ddce079163e830b7195583645c`; **base:** `078fd6f4b25cc1f684b16e249700e241b79cbe1c`.
- **Date:** 2026-10-25.
- **Question:** does the commit actually repair G-12 — report values agreeing with the digest-bound carriers — without touching immutable evidence, the canonical WBS, or product code, and with a test that fails on a wrong report or edited evidence?

## Verdict

**APPROVE_WITH_FINDINGS** — 0 blockers, 0 major, 5 minor, 2 nit.

The load-bearing claim survives adversarial recomputation: every corrected report value I recomputed from the raw carriers/receipts matches the report and `report-values.json`; no immutable evidence file, WBS line, or `src/` file changed; the new test does fail on a reverted table cell and on a tampered carrier copy. The findings are documentation-provenance and test-coverage issues, not value errors.

## 1. Commit scope — no immutable or product file changed

```
$ git show --stat 038ec0f39
 docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/G2_12_RECEIPT_REPORT_RECONCILIATION.md | 268 +++
 docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/lanes/independent-recompute.md        | 227 +-
 docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/report-values.json                   | 163 +++
 docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md        | 257 +-
 tests/gate2/integration/test_report_receipt_reconciliation.py                                       | 537 +++
 5 files changed, 1317 insertions(+), 135 deletions(-)
```

`git diff 078fd6f4b..038ec0f39 --name-status` lists exactly those five paths. Consequences verified directly:

- `git diff 078fd6f4b..038ec0f39 -- docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/ docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md src/` returns **empty**.
- `git ls-tree -r 038ec0f39 ...evidence/` matches the base tree; all 28 manifest entries still verify (see §2).
- No `src/`, `scripts/`, config, or product behaviour change is in the diff.
- `git status --short` shows only this memo as untracked; no other working-tree edits.

## 2. Independent recompute from carriers — all corrected values reconcile

I did not reuse the receipt's derived prose. For each run I read the nine `evidence/*.raw.json` carriers, `receipt.json` `measurements`/`repetitions`, recomputed medians, throughputs, disk/journal decomposition, and latency aggregate, then compared all three sources (carrier → receipt → `report-values.json` → report table).

| Quantity | run-v2 (recomputed) | run-v2-confirmation (recomputed) | Report / `report-values.json` |
| --- | --- | --- | --- |
| fixture generation (ms) | 178.02525, 173.118959, 174.831208; median 174.831208 | 173.872375, 170.37925, 172.724417; median 172.724417 | identical; 174.83 / 172.72 |
| stage execution (ms) | 8.662125, 5.844167, 5.757084; median 5.844167 | 6.122415, 5.615254, 5.444832; median 5.615254 | identical; 5.84 / 5.62 |
| restart recovery (ms) | 11.472125, 5.746333, 10.42075; median 10.42075 | 8.461917, 5.449, 10.253209; median 8.461917 | identical; 10.42 / 8.46 |
| peak RSS (B) | 42,532,864 | 44,433,408 | identical |
| RSS before / growth (B) | 42,401,792 / 131,072 | 44,318,720 / 114,688 | identical; 128 KiB / 112 KiB |
| disk apparent / allocated / files | 1,579,263 / 1,581,056 / 25 | 1,579,263 / 1,581,056 / 25 | identical |
| journal bytes / records | 6,399 ×3 reps, 48 records each | same | identical |
| stage throughput (stages·s⁻¹) | 2,770.68, 4,106.66, 4,168.78 (= 24/busy s) | 3,920.02, 4,274.07, 4,407.85 | identical |
| artifact write throughput (B·s⁻¹) | 181,579,462.31, 269,133,992.92, 273,204,976.69 | 256,902,545.81, 280,105,583.83, 288,872,824.73 | identical; MB/s at 10⁶ = 181.58/269.13/273.20 and 256.90/280.11/288.87 |
| stage latency (n=75) | min 0.044917, median 0.210167, max 2.93025 | min 0.045875, median 0.215041, max 0.654708 | identical |

Arithmetic identities re-derived independently:

- Median of the three per-repetition medians: run-v2 `median(0.236167, 0.205916, 0.210167) = 0.210167`; confirmation `median(0.216417, 0.215041, 0.205333) = 0.215041`. **Not** a pooled 75-sample median; the report now says so explicitly (report:171-176).
- Throughput formula: `24 / (busy_ms/1000)` reproduces all six stage values; `1,572,864 / (busy_ms/1000)` reproduces all six write values.
- Disk decomposition: `1,572,864 + 6,399 = 1,579,263` apparent; 24 artifacts + 1 journal = 25 files; `1,572,864 / 65,536 = 24`.
- Payload ratio: `1,572,864 / 768 = 2,048` exactly (superseded `≈819×`).
- Total artifact bytes: `72 × 64 KiB = 4,718,592 B = 4.5 MiB`; 1.5 MiB per repetition.
- Bound margins: fixture `30,000/178.02525 = 168.51×`; stage `3,463.4×`; restart `2,615.0×`; bounds themselves match `preregistration.json` (`peak_rss_bytes 200,000,000`, disk `8,000,000`, timing `30,000`, replays `24`, mismatches/duplicates `0`).
- Evidence integrity: all 28 `BUNDLE_MANIFEST.json` sha256 + byte counts match; both receipt sha256 match the record; all six journals are 6,399 B / 48 lines with identical sha256; both preregistrations are byte-identical (`340ea19e…`); the two receipt carrier-row sets are 23 + 23 = **46** rows.

**No mismatch found between carriers, receipts, `report-values.json`, and the corrected report tables.**

## 3. Report audit — superseded values preserved, history not retro-changed

- The superseded §3B table (report:135-149) is byte-for-byte the table at `53d8a3c1d` (checked with `git show 53d8a3c1d:…report.md`): `187.3550`, `8.0790`, `9.3874`, `42,762,240`, `42,352,640`, etc. are retained, labelled "not from the committed carriers; do not quote".
- The superseded §4 column (report:224-237) retains `186.38/181.50`, `1,299/1,137`, `42,762,240`, `≈819×`, `2,971/3,821/3,382`, `194.7/250.4/221.7`.
- The §4 "historical" and "baseline" columns are unchanged from the pre-commit report; only the final (new-run) column changed. The baseline lane memo was not edited. No corrected number retro-changes A/B evidence.
- §10's `72 × 64 KiB = 4,718,592 B ≈ 4.5 MiB` and §5's `829 passed (815 pre-existing + 14 new)` are consistent with the record matrix (M-27, M-33).
- Every other quantitative claim I could locate is traceable: workload identity (report:110-112) to `preregistration`/workload config; host table (report:95-107) to the committed `lanes/host-and-real-v1-prerequisites.md` (not to a digest-bound carrier, but to committed evidence); test counts to the actual suite (see finding 3).

## 4. Test efficacy

Command from the task, run verbatim:

```
$ PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python \
    -m pytest tests/gate2/integration/test_report_receipt_reconciliation.py -q -p no:cacheprovider
8 passed
```

Full Gate-2 suite:

```
$ … -m pytest tests/gate2 -q -p no:cacheprovider
837 passed
```

`837 − 8 = 829`, i.e. the prior suite count in the report is exactly the suite without this commit's new test file (815 pre-existing + 7 + 7 = 829). (Whole-`tests/` run is not a meaningful denominator: 3 pre-existing `tests/gate1` collection errors for missing optional dependencies.)

**Mutation demonstrations without touching tracked files:**

1. Imported the module and called `_check_report` in memory:
   - clean report → `[]`;
   - one table cell reverted to the superseded profile (`187.3550, 185.3045, 186.3842`) → `1` problem, `§3B row fixture_generation_wall_time: … != …`.
2. Copied the evidence tree to `/tmp`, appended one byte to `run-v2/evidence/peak_rss_bytes.raw.json`, called `_verify_manifest` → `AssertionError: byte count drift for run-v2/evidence/peak_rss_bytes.raw.json: 83 != 82`.
3. Reverting prose only (`168.5×` → `999.9×`) → `0` problems: prose numbers are **not** guarded (finding 4).

So the test does catch wrong table values and edited evidence, but not every numeric claim in the document.

## 5. Reconciliation-record factual audit

- Discrepancy matrix: rows **M-01 … M-35** present and contiguous, exactly as claimed; the test independently re-reads the record and requires all 35 (test:483).
- Manifest: **28/28** sha256 + bytes verified; receipt carrier rows **46/46** (23 per run) — both claims correct.
- Superseded values appear in **no** committed carrier: `grep -rl '187.3550\|42,762,240\|194.7\|2,971' evidence/` → none; `git log --all -S … -- evidence/` → empty. The *substance* of the root-cause claim (an uncommitted invocation) is correct.
- Proposed WBS/state edits were **not** applied: the WBS still says G-12 PENDING/PARTIALLY_CORRECTED (lines 9, 185) and the gap register row G-12 still reads `CAVEAT`; the diff does not touch either.
- However, the record's literal command-result sentence and artifact table contain three inaccuracies (findings 1–3).

## 6. Non-promotion and `NOT_OBSERVED`

- `receipt.decision`: `disposition BR-1`, `gate_promotion: false`, `production_eligible: false`, `mechanism_adopted: false`, `mechanism_eligible: false`.
- Receipt and record both keep the six `NOT_OBSERVED` scopes (archive reliability, archive scale, protected media, provider/model behaviour, production performance, storage-hardware flush); the new test asserts the bundle's `NOT_OBSERVED` set.
- No archive/provider/model/production/Gate-promotion claim is added; the erratum banner and record §1/§9 say so explicitly. The change is documentation + one test.

## Findings

1. **minor — false command output in the root-cause section.** `G2_12_RECEIPT_REPORT_RECONCILIATION.md:77-78` says "`git log --all -S '187.3550'` returns only `53d8a3c1d`". Observed: `53d8a3c1d`, `73f2af2bb` (6 occurrences in the G2.1.3 evidence-inventory memo, already on `main`), and `038ec0f39` itself. The load-bearing part ("no committed carrier contains the values") is true (`git log -S … -- evidence/` empty; `grep` in the evidence tree empty). Fix the sentence to scope it to carriers or list all three commits.
2. **minor — cites a non-existent decision artifact.** `G2_12_RECEIPT_REPORT_RECONCILIATION.md:49` lists `evidence/*/decision.json` and verifies "digest `b80c9ec5…`"; `gate2-reliability-execution-report.md:33` says "the frozen decision … were not modified". No `decision.json` exists anywhere under `evidence/` (`find evidence -name '*decision*'` → empty). The disposition/digest are embedded in `receipt.json → decision` (verified `b80c9ec5…` there). Point at the receipt field instead.
3. **minor — verification count is stale relative to the committed suite.** `gate2-reliability-execution-report.md:61,280` and `G2_12_RECEIPT_REPORT_RECONCILIATION.md:224` present `pytest tests/gate2 -q → 829 passed` as verification evidence. Observed on the reviewed commit: **837 passed** (829 excluding the new file, which is the honest historical number). `report-values.json:147` hard-codes `gate2_total_passed: 829` and the test asserts only the arithmetic 815+14, so the count is never re-derived. Say "829 before this commit; 837 after".
4. **minor — the report check does not guard prose numbers.** `tests/gate2/integration/test_report_receipt_reconciliation.py:413-434` checks a handful of required/forbidden substrings plus the §3B/§4 tables. Demonstrated mutation `168.5×` → `999.9×` yields `0` problems, as would changing `3,463×`, `2,615×`, "4.5 MiB" (only the literal `4.5 MiB` is required, its arithmetic is not), or the host-table figures. Add numeric assertions (e.g. recompute the margins) or explicitly state the prose is not machine-checked.
5. **minor — `_recompute` trusts the receipt's derived block.** `tests/gate2/integration/test_report_receipt_reconciliation.py:109-160` recomputes timings/disk from `repetitions`, but takes `peak_rss_bytes`, `rss_before_bytes`, `stage_throughput_*`, `artifact_write_throughput_*`, and `stage_latency_ms_all` from `receipt["derived_observations"]` rather than from the raw carriers/per-repetition latency arrays. Manifest hashes prove nothing was edited, but a receipt whose derived block disagreed with its own carrier rows would still reconcile. Current evidence is internally consistent, so this is a coverage gap, not a live error; the docstring's "straight from receipts/carriers" is stronger than the code.
6. **nit — semantic field conflation.** `tests/gate2/integration/test_report_receipt_reconciliation.py:128` maps `stage_execution_wall_time_ms` to `column("stage_busy_wall_time_ms")`. The two fields are equal in both receipts today, but they are distinct measurements; using the carrier/measurement field would make the check match its name.
7. **nit — banner under-enumerates the corrections.** `gate2-reliability-execution-report.md:19-21` lists "the §3B table, the derived bullets, the final column of the §4 table, and three incidental arithmetic statements", while the record's §6 lists eight edits including the §5 test-count change (M-27) and the §3A preview-scope caveat (M-30). No value impact; a reader relying on the banner alone would miss two edits.

## Disposition

Do not block. The reconciliation is numerically correct and the immutable-evidence, WBS, and product-code constraints hold. Findings 1–3 are documentation accuracy defects inside the new record/report and should be fixed in a small follow-up documentation commit (no evidence or code change); findings 4–5 should either be closed by tightening the test or by narrowing its stated guarantee; 6–7 are optional polish. Re-run `pytest tests/gate2 -q` after any test edit and expect 837 (or 838+).
