# G-12 — Gate-2 Narrative Report / Digest-Bound Carrier Reconciliation

- **Gap:** `G2_1_3_GAP_REGISTER.md` line 23, G-12 (`CAVEAT`, blocks "Evidence citation accuracy")
- **Instance:** `VIP-WBS-G2-G12-RECEIPT-REPORT-RECONCILIATION-20261025`
- **Date:** 2026-10-25 (Europe/Istanbul)
- **Branch:** `docs/g2-receipt-reconciliation-20261025`
- **Base:** pinned `main` `078fd6f4b25cc1f684b16e249700e241b79cbe1c`
- **Reconciled report:** `docs/agent-runs/2026-10-25-gate2-reliability-execution/gate2-reliability-execution-report.md`
- **Evidence (immutable, unmodified):** `docs/agent-runs/2026-10-25-gate2-reliability-execution/evidence/`
- **Status:** `G12_CORRECTED_AND_VERIFIED — NOT_A_PROMOTION`

This document is the durable reconciliation record for G-12. It reports what the frozen
Gate-2 evidence actually contains, why the narrative report disagreed with it, every
discrepancy found (inside and outside §3B/§4), the correction now applied to the report,
the reproducible check that prevents recurrence, and the WBS/state text that a
WBS-owning controller should apply. The narrative report itself was amended in place
with an erratum banner and preserved superseded-value tables; the raw carriers, the
receipts, `BUNDLE_MANIFEST.json`, the preregistrations, and the decision block embedded in
each receipt were
not modified.

## 1. Authority and scope

Authority: `AGENTS.md` (evidence classes, `NOT_OBSERVED` discipline, provenance,
non-promotion, no stale-number citation), `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`
(G2.1.3 checkbox and G-12 note), `docs/project/STATE_MAINTENANCE_PROTOCOL.md` (independent
reconciliation updates state only after verification), `G2_1_3_GAP_REGISTER.md` (G-12
definition and its stated closure evidence), and the source report/audit named in the Goal.

In scope: numerical statements, derived throughput/latency statistics, medians, units,
rounding, and explanatory conclusions of the source report, reconciled against the
original frozen Gate-2 measurement evidence. Out of scope and untouched: real archive,
provider, model, production, Gate promotion, Owner backup, immutable carriers, canonical
WBS file. All measurements remain **local synthetic apparatus observations on one host**
— they are never archive, representative-workload, or production measurements, and this
reconciliation does not promote them.

## 2. Verified evidence base

Every number below is traceable to one of these primary artifacts.

| Artifact | Verified property |
| --- | --- |
| `evidence/BUNDLE_MANIFEST.json` | schema `gate2.synthetic-run-evidence-manifest.v1`; 28 file entries (14 per bundle); recomputed **28/28 sha256 + byte counts match** |
| `evidence/run-v2/receipt.json` | sha256 `f5943dab17ffe03fe054c54117fea3d56ef5b9e5d9feb67a3887678b85a6d5fe`; `receipt_digest` `c88f241e6589c19b9c1440d648d4651b00fc7747b810e638db734747fb9e0ef3` |
| `evidence/run-v2-confirmation/receipt.json` | sha256 `527651b2af7b87668afc382eb96f39e8f4a86430931460c5a3460597c8e7dc68`; `receipt_digest` `58c86367bb31ac0adf4b61d7d38d8b46463868d88bc7984c45f53434f5b857b0` |
| `evidence/*/preregistration.json` | sha256 `340ea19e08a0bcd8961d36b4e4815d30d9bf53a4f0fd3925dfa600ed2176b1c7` (both); `recorded_before_observations: true` |
| `evidence/*/evidence/*.raw.json` | nine carriers per run; per-carrier sha256 bound in the manifest and row-bound in the receipt |
| `evidence/*/repetitions/rep-*/journal.jsonl` | 48 records each (24 stage applications × start+complete); 6,399 B; sha256 `1256bbf76220d07202b8287795fa719601169c95d6362a1350e57eef9de3063a` for all six journals |
| `evidence/*/receipt.json` → `decision` | disposition `BR-1`; `mechanism_adopted: false`; decision digest `b80c9ec5f3214abc28fa1f5ea84a8fcb6135abec05e0a54fa06770d60dc87859` (no separate `decision.json` file exists; the block is embedded in each receipt) |
| identity digests (both receipts/manifest) | config `a2e3e050…283fb`, workload `ccb38bfd…abcf7`, fixture `b5a83917…fe4b`, fault schedule `db283f36…548e` — identical across both runs, as the report claims |
| source binding (both receipts) | `head_sha 4453430a9be0edd21d89ccaa389bd662f48219f6`, `head_tree 2a7423d5b6…`, `merge_base_origin_main fe2e5352a2…`, `worktree_clean true`, `expect_head_enforced true`, `source_file_count 10`, `source_digest a20ffdbb61…` |

Machine-readable carrier-authoritative values are in
`docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/report-values.json`
(schema `gate2.report-reconciliation-values.v1`), generated directly from the two
receipts. `tests/gate2/integration/test_report_receipt_reconciliation.py` recomputes
those values from the carriers/receipts, compares them with that file, and compares the
report's corrected tables against them.

## 3. Root-cause analysis (systematic debugging)

**Phase 1 — evidence.** The report's §3B table and §4 final column disagree with the
committed carriers. The disagreement is not a transcription typo: an entire consistent
statistical profile (three repetitions per metric, two runs, medians, throughputs, RSS
pair, latency aggregate) is wrong together.

**Phase 2 — pattern.** Git history shows three distinct evidence generations:

| Generation | Where it exists | Signature value (fixture, run-v2) |
| --- | --- | --- |
| A | committed carriers at `214833828` | `168.0605, 174.087208, 168.042792` |
| B | **report text and commit message only** at `53d8a3c1d` | `187.3550, 185.3045, 186.3842` |
| C | committed carriers at `53d8a3c1d` and at `4453430a9` | `178.02525, 173.118959, 174.831208` |

Commit `53d8a3c1d` ("rebind executed synthetic evidence to the current code head")
regenerated both bundles at `4453430a9` and rewrote the report's numeric tables from an
**earlier invocation whose bundle was never committed**. `git log --all -S '187.3550'
-- '*/evidence/*'` is empty, and a direct search of the committed evidence tree finds
nothing: no committed carrier contains the report's values. The literal survives only in
documents that quote the stale report — the `53d8a3c1d` report and commit message, the
later independent-audit memo at `73f2af2bb`, the preserved superseded table in the
corrected report, and this reconciliation record — never as committed measurement
evidence. The commit message repeated the same stale profile, so the defect propagated
into the headline evidence narrative as well.

**Phase 3 — hypothesis.** The report's numbers were produced from a run instance other
than the one whose bundle was committed, and no automated check compared report values
to the carrier/receipt values. Contributing factors: (a) the regenerated report kept
hand-written numeric tables; (b) the same rebind updated the §1 test count and D1 head
reference but missed §5's test count and every derived statistic; (c) §3A still claimed
"private preview invocations" of the fixture digest, which the bundle cannot support.

**Phase 4 — fix, then prove.** Correct the report from the carriers; preserve the wrong
values in an explicit superseded table; add a deterministic report↔receipt check with
negative validations; record this reconciliation. No evidence file was changed and no
product behavior changed — the reconciliation is documentation plus a test.

## 4. Complete discrepancy matrix

Classification: **T** transcription (reported value not present in the committed
evidence), **A** arithmetic/derivation error, **C** correctness/precision or count error,
**E** evidence-class overreach (claim not verifiable from the committed bundle),
**OK** verified correct.

The "truth" column cites the exact artifact: `R` = receipt (both runs unless named),
`C` = raw carrier, `J` = journal, `M` = manifest, and the derived formula in §5.

| ID | Report location | Reported | Truth (source) | Class | Disposition |
| --- | --- | --- | --- | --- | --- |
| M-01 | §3B line 99, run-v2 fixture | 187.3550, 185.3045, 186.3842 (186.38) | 178.02525, 173.118959, 174.831208 (median 174.831208) — C/R | T | corrected |
| M-02 | §3B line 99, confirmation fixture | 181.5020, 181.5604, 177.8449 (181.50) | 173.872375, 170.37925, 172.724417 (median 172.724417) — C/R | T | corrected |
| M-03 | §3B line 100, run-v2 stage execution | 8.0790, 6.2807, 7.0960 (7.096) | 8.662125, 5.844167, 5.757084 (median 5.844167) — C/R | T | corrected |
| M-04 | §3B line 100, confirmation stage execution | 6.7047, 6.0439, 6.0935 (6.094) | 6.122415, 5.615254, 5.444832 (median 5.615254) — C/R | T | corrected |
| M-05 | §3B line 101, run-v2 restart recovery | 9.3874, 6.0862, 11.3645 (9.387) | 11.472125, 5.746333, 10.42075 (median 10.42075) — C/R | T | corrected |
| M-06 | §3B line 101, confirmation restart recovery | 8.5380, 6.0218, 10.9440 (8.538) | 8.461917, 5.449, 10.253209 (median 8.461917) — C/R | T | corrected |
| M-07 | §3B line 102, run-v2 peak RSS | 42,762,240 | 42,532,864 — C/R | T | corrected |
| M-08 | §3B line 102, confirmation peak RSS | 42,352,640 | 44,433,408 — C/R | T | corrected |
| M-09 | §3B line 103, disk growth | 1,579,263 ×3 / 1,579,263 ×3 | 1,579,263 apparent (1,581,056 allocated, 25 files) per repetition — C/R | OK | retitled apparent/allocated |
| M-10 | §3B line 104, integrity mismatches | 0, 0, 0 | 0, 0, 0; 72 artifacts verified, 144 journal records — R | OK | unchanged |
| M-11 | §3B line 105, duplicate writes | 0, 0, 0 | 0, 0, 0 — R | OK | unchanged |
| M-12 | §3B line 106, idempotent replays | 1, 1, 1 (bound 24) | 1, 1, 1; total 3; bound 24 = 6 jobs × 4 stages — R | OK | unchanged |
| M-13 | §3B line 107, repeatability | 0 | 0 — R | OK | unchanged |
| M-14 | §3B line 112, stage throughput | 2,971 / 3,821 / 3,382 stages·s⁻¹ | 2,770.682713537383 / 4,106.658827511261 / 4,168.777110078644 stages·s⁻¹ (confirmation 3,920.02 / 4,274.07 / 4,407.85) — R | T | corrected + confirmation added |
| M-15 | §3B line 113, artifact write throughput | 194.7 / 250.4 / 221.7 MB·s⁻¹ | 181,579,462.31 / 269,133,992.92 / 273,204,976.69 B·s⁻¹ = 181.58 / 269.13 / 273.20 MB·s⁻¹ at MB = 10⁶ B (confirmation 256.90 / 280.11 / 288.87 MB·s⁻¹) — R | T | corrected; byte basis stated |
| M-16 | §3B line 114, stage latency (all reps) | n = 75, min ≈ 0.46 ms, median ≈ 0.24 ms, max ≈ 0.92 ms | n = 75, min 0.044917 ms, median 0.210167 ms, max 2.93025 ms (confirmation n = 75, 0.045875 / 0.215041 / 0.654708) — R | T | corrected; aggregation semantics stated |
| M-17 | §3B line 115, RSS before | 42,647,552 | 42,401,792 — C/R | T | corrected |
| M-18 | §3B line 115, RSS growth | ≈ 112 KiB | 131,072 B = 128 KiB (confirmation 114,688 B = 112 KiB) — R | T/A | corrected; 112 KiB reattributed to confirmation |
| M-19 | §3B line 116, disk decomposition | + 6,399 B journal "(3 × 48 fsynced records)" | 6,399 B is **one repetition's** journal (48 records); the metric is measured per repetition; the three journals are separate 6,399 B files — C/J | A | corrected |
| M-20 | §4 line 152, final fixture | 186.38 / 181.50 | 174.83 / 172.72 (medians) — R | T | corrected |
| M-21 | §4 line 153, final restart recovery | 9.387 / 8.538 | 10.42 / 8.46 (medians) — R | T | corrected |
| M-22 | §4 line 156, final peak RSS | 42,762,240 / 42,352,640 | 42,532,864 / 44,433,408 — R | T | corrected |
| M-23 | §4 line 156, final throughput | "3.0–3.8 k stages/s; 195–250 MB/s" | 2,770.68–4,168.78 stages·s⁻¹; 181.58–273.20 MB·s⁻¹ (run-v2) and 3,920.02–4,407.85; 256.90–288.87 (confirmation) — R | T | corrected |
| M-24 | §4 line 161, payload ratio | "≈ 819× more payload" | 1,572,864 B / 768 B = **2,048×** (768 B = 4 jobs × 3 stages × 64 B, from G-13) | A | corrected |
| M-25 | §4 line 163, fixture cost | "~181–186 ms" | 170.379–178.025 ms observed; medians 172.72 / 174.83 ms — C/R | T | corrected |
| M-26 | §4 line 164, bound margin | ">160× margin" | 30,000 / 178.02525 = 168.52× for fixture generation; bounds still met by >160× (stage 30,000/8.662 = 3,463×; restart 2,615×) — derived | C | corrected to >168× |
| M-27 | §5 line 194, test count | "828 passed (815 pre-existing + 13 new)" | 829 passed at that commit; 815 pre-existing + **14** new (7 + 7 test functions); 837 after this reconciliation test was added — `pytest tests/gate2 -q` and AST count | C | corrected |
| M-28 | §10 line 286, artifact bytes | "72 × 64 KiB per run ≈ 1.5 MiB" | 72 writes × 65,536 B = 4,718,592 B = 4.5 MiB **in total across three repetitions**; 1.5 MiB per repetition — derived | A | corrected |
| M-29 | §3A line 90, fixture-digest stability | "…private preview invocations, and both committed runs" | Committed bundle supports only the three repetitions per run and equality across the two committed runs; the preview invocations are not committed and are `NOT_OBSERVED` in this bundle — E | E | claim scoped to committed evidence |
| M-30 | §5 line 194, TDD RED | "failed 7/7 with `NotImplementedError`" | No committed RED artifact; `git show 4e77c9da4^:src/gate2/runner.py` → path absent from `4e77c9da4^`; the string exists only in report prose. RED is historical narration, not independently verifiable from git — E | E | evidence-class caveat added |
| M-31 | §2 lines 62–64, identity digests | stable "by construction" because config contains workload semantics only | Correct for the v2 runner: `gate2.runner._configuration()` contains schema/generator/executor/dimensions/seed/interruption/fault rules and **no** `base_sha`. The earlier baseline lane's `WorkloadSpec.config_digest` did embed `base_sha`, so "by construction" must be read as v2-runner-specific | C | clarified |
| M-32 | §1 line 42 / line 41 | "829 passed" / "7 passed" | 829 passed (verified) / 7 tests in `test_synthetic_run_execution.py` | OK | unchanged |
| M-33 | §1 lines 22–35, commands and frozen workload | as printed | Receipts' `workload`, `config_id`, `seed`, `fault_schedule`, bounds, repetitions all match | OK | unchanged |
| M-34 | §2 host/runtime, §4 historical + baseline rows, §5 D1 | as printed | Host memo and baseline memo agree; historical metrics-003 values `0.135/0.101041` (median 0.1180205), `1.097417/1.026208` (median 1.0618125), duplicate `1.0/1.0`, peak `NOT_OBSERVED` re-read from `.orchestration/remaining-work/runs/H3-F03/measurement/metrics-003/` | OK | unchanged |
| M-35 | Header, evidence-at-head claim | "recorded at head 4453430a9 with worktree clean" | Receipt `source_binding` head_sha matches; `worktree_clean true`; `expect_head_enforced true` | OK | unchanged |

No further numeric claims were found in the report outside this matrix: §1 commands,
§2 host facts, §3A workload arithmetic, §5 defect list D1–D5, §7 decision, §8 WBS
recommendations and §11 next actions contain no additional carrier-bound numbers. §5's
regression count and the TDD narration were the only §5 numeric/evidence items.

## 5. Derivation, units and rounding (authoritative)

All formulas are from `src/gate2/runner.py`; the test recomputes them independently
rather than trusting the receipt's derived block.

- **Median** of a timing metric = `statistics.median` of the three per-repetition values.
- **Stage execution per repetition** `busy_ms` = Σ stage latencies (24 applications);
  `stage_throughput` = 24 / (busy_ms / 1000) stages·s⁻¹; `byte_throughput` =
  1,572,864 B / (busy_ms / 1000) B·s⁻¹ (payload per repetition, not per run).
- **Stage latency aggregate** (`derived_observations.stage_latency_ms_all`): `n` = Σ per-rep
  n (= 75); `min` = min of per-rep minima; `max` = max of per-rep maxima; `median` =
  `statistics.median` **of the three per-repetition medians** — it is not a pooled
  75-sample median. The report's original "median ≈ 0.24" appears to be a pooled-style
  number; the carrier-authoritative value is 0.210167 ms.
- **RSS** = `getrusage(RUSAGE_SELF).ru_maxrss` in bytes on macOS; `rss_before` is captured
  once after preregistration and before the repetition loop (line 743), so it includes the
  in-memory fixture; `derived_observations.peak_rss_bytes` is the maximum across
  repetitions; growth = peak − before.
- **Disk** = `os.stat` apparent `st_size` summed over the repetition directory (plus
  `st_blocks × 512` allocated); report as apparent bytes with allocated bytes noted.
- **Units:** ms, bytes, stages·s⁻¹, B·s⁻¹. MB is **10⁶ bytes** (not MiB) and this is stated
  in the corrected report; MiB is 2²⁰ bytes. Raw timings are printed at up to 10 decimal
  places with trailing zeros stripped (carrier precision); medians to 2 decimals; byte
  counts with thousands separators; throughputs to 2 decimals.
- **Payload ratio** 1,572,864 / 768 = 2,048; **artifact bytes** 72 × 65,536 = 4,718,592 B
  = 4.5 MiB total, 1.5 MiB per repetition.
- **Bound margins** (all bounds met): fixture 30,000/178.02525 = 168.52×; stage
  30,000/8.662125 = 3,463.4×; restart 30,000/11.472125 = 2,615.0×; peak
  200,000,000/44,433,408 = 4.50×; disk 8,000,000/1,579,263 = 5.07×; counters at bounds.

## 6. Corrections applied to the report

1. Added an erratum banner at the top of the report naming G-12, the carrier-authoritative
   sources, this reconciliation record, and the new test, and stating that superseded
   values remain visible below and must not be quoted.
2. §3B: corrected the four timing rows, the peak-RSS row, added confirmation throughputs,
   and added unit/aggregation notes. The complete original §3B table, including its
   `Unit` and `Bound` columns, is preserved verbatim immediately below the corrected
   table, labelled "original (superseded) values — not from the committed carriers; do
   not quote".
3. §3B derived bullets: corrected stage throughput, write throughput (with B·s⁻¹ basis),
   latency aggregate (with median-of-medians semantics), RSS before/peak/growth, and the
   journal decomposition (one 6,399 B journal per repetition, 48 records).
4. §4: corrected the final column (fixture, restart, peak RSS, throughput), the payload
   ratio 819× → 2,048×, the fixture-cost range, and the bound margin; the original §4
   table is preserved as a labelled superseded table.
5. §5: test count 828/13-new → 829/14-new; added the evidence-class caveat that the
   RED-phase narration is not independently verifiable from committed git history.
6. §10: 72 × 64 KiB = 4.5 MiB total, 1.5 MiB per repetition.
7. §3A: scoped the fixture-digest stability claim to the committed runs and repetitions;
   the preview-invocation claim is marked unverifiable/`NOT_OBSERVED`.
8. §2: clarified that "by construction" for identity-digest stability refers to the v2
   runner configuration, which contains no `base_sha` (the earlier baseline lane's
   `config_digest` did embed `base_sha`).

No historical assertion was deleted: every superseded value appears verbatim in this
document's matrix and in the report's preserved tables, and the audit that first reported
the discrepancy (`lanes/independent-verification.md`, C2/D-1) is untouched.

## 7. Reproducible report-to-receipt check

New test: `tests/gate2/integration/test_report_receipt_reconciliation.py`.

- Recomputes the carrier-authoritative values directly from
  `evidence/run-v2/receipt.json`, `evidence/run-v2-confirmation/receipt.json`, and the raw
  carriers, and requires equality with `report-values.json`.
- Re-verifies `BUNDLE_MANIFEST.json` (28/28 sha256 and byte counts) and the two receipt
  sha256 rows, so the check fails if evidence is ever edited.
- Parses the report's **corrected** §3B and §4 tables and asserts every formatted cell
  equals the recomputed value (catches the original generation-B profile).
- Asserts the preserved "original (superseded) values" tables are present, so a future
  editor cannot silently erase the audit history.
- Negative validations: a copy of the report with one corrected cell reverted to the
  reported (generation-B) value must be rejected; a tampered manifest/file copy must be
  rejected.

## 8. Verification evidence

- `pytest tests/gate2 -q` → **837 passed** (829 before this change plus the 8 new
  reconciliation tests).
- `pytest tests/gate2/integration/test_report_receipt_reconciliation.py -q` → green.
- `pytest tests/gate2/integration/test_synthetic_run_execution.py -q` → **7 passed**.
- `pytest tests/gate2/integration/test_synthetic_run_evidence_bundle.py -q` → **7 passed**.
- Manifest re-verification: 28/28 files.
- `scripts/verify-workspace.sh` and the secret audit are run before push; results are
  recorded in the PR body, not restated here as immutable claims.

## 9. Non-promotion and `NOT_OBSERVED`

All reconciled values remain **local synthetic apparatus measurements on one macOS host,
one process, concurrency 1**, produced by the frozen synthetic workload
`gate2-synthetic-scale-v2`. They are not representative archive workloads, not
representative scale, not provider/model behavior, not production performance, and not
storage-hardware flush behavior. `NOT_OBSERVED` remains in force for exactly the six
scopes recorded in both receipts: archive reliability, archive scale, protected media,
provider/model behavior, production performance, and storage hardware flush beyond fsync.
The report's own limits section (§7) and the gap register's "not closed by this packet"
banner remain accurate.

## 10. Proposed WBS / state changes (exact text, NOT applied)

Per the Goal, the canonical WBS is **not** edited. A WBS-owning controller may apply the
following.

1. `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`, line 9 status block:
   replace the sentence "pre-existing Gate-2 narrative report versus digest-bound carrier
   mismatch (G-12) — do not quote stale report numbers; source receipts remain immutable"
   with: "G-12 closed 2026-10-25 by `docs/g2-receipt-reconciliation-20261025` (report
   corrected from committed carriers, superseded values preserved, reproducible
   report↔receipt test added); source receipts remain immutable and are the only
   quotable numbers."
2. Same file, G2.1.3 checkbox (line 185): keep `[x]` and keep the "NOT representative-real-
   workload acceptance" caveat; replace "report-to-receipt numeric mismatch G-12 is
   explicitly PENDING for independent correction" with "report-to-receipt numeric mismatch
   G-12 is CLOSED by the 2026-10-25 reconciliation record; the corrected report is
   CI-checked against the carriers."
3. `docs/agent-runs/2026-10-25-g2-1-3-representative-workload-profile/G2_1_3_GAP_REGISTER.md`,
   G-12 row: set status to `CLOSED` with closure evidence
   "docs/agent-runs/2026-10-25-g2-12-receipt-report-reconciliation/G2_12_RECEIPT_REPORT_RECONCILIATION.md
   + tests/gate2/integration/test_report_receipt_reconciliation.py (report generated from
   carriers, requirement R5)".
4. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`: record "bounded original Gate-2 report
   correction" as done, with the reconciliation record path and the PR number; do not
   claim any Gate promotion.
5. Do not mark G2.1.3 parent `[ ]` as `[x]` and do not move G2.2.1/G2.2.2/G2.2.3: the
   synthetic evidence is unchanged and representative-workload acceptance is still out of
   scope.

## 11. Open items

- G-13 (historical 4×3×64 B vs on-disk payload) remains recorded in the gap register; this
  reconciliation corrected the report's ratio to 2,048× but does not close G-13.
- D-2 in `lanes/independent-verification.md` (non-reproducible `grep -r` archive-inventory
  command citation) is out of G-12 scope but cheap to fix in a documentation cleanup.
- The TDD RED phase (M-30) remains unverifiable from committed history; if process
  evidence is required later, it needs a committed transcript, not a narrative claim.
- Any future re-run of the frozen workload produces new wall-clock values; the
  reconciliation test intentionally binds to the committed bundle, so a re-run requires a
  new bundle and a new receipt-bound report update — that is the intended guard.
