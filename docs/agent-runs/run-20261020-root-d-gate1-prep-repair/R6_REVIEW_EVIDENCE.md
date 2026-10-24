# R6 Review Evidence — Gate-1 contract-close candidate and r7 review corrections

**Run:** `run-20261020-root-d-gate1-prep-repair`
**Authorization:** Owner `G1-DOCS-CONTRACT-CLOSE` (Option A), bounded documentation/contract repair only.
**Reviewer route:** independent read-only subagents, DeepSeek-V4.1-Flash, reasoning Low. No writes, no network, no
models, no media, no providers, no secrets.
**Status:** r6 reviewed `ACCEPT_WITH_ISSUES` (two independent reviews); r7 delta review `PENDING`. No benchmark
document is accepted or adopted by this file. `G1-DOCS-ADOPT` is not ready. `B16` remains `BLOCKED_DO_NOT_RUN`.

## 1. Identities

| Generation | Commit | Tree | Benchmark-pack tree | Notes |
| --- | --- | --- | --- | --- |
| authorized base r5 | `2ec314d5e20fd37800da2c51822f47ce293ec29a` | `852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830` | `8501ddc2ea821e58d0d3b88d70e461a0c11c89c8` | frozen r5 candidate |
| predecessor (ledger close) | `338973ff3fd711c1d137c6003d748fb8a1468dc1` | `75ae541c50813c870d0d454a30b20d2d9f06fb8c` | `8501ddc2ea821e58d0d3b88d70e461a0c11c89c8` | audit base of the contract-close repair |
| r6 (reviewed) | `91a19397aadc1735add59c8624a703731c024540` | `9e1663e81d472f3456ac769cdefb508cd45541e3` | `48dd00a0407601fb4aa9345c68d73988fb8e96d8` | six docs + two scripts |
| r7 (current) | `b3321a3220831c671041442197e97353f117880a` | `06653f3785b7f8935590c24f88d5790bbc20be99` | `641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79` | B13:91 review corrections only |

## 2. Change shape (verified by git)

- `git diff --name-status 338973ff 91a19397` → exactly 8 modified paths, no adds/deletes: `B11_run-manifest.schema.json`,
  `B11_benchmark-run-manifest-template.yaml`, `B12_BENCHMARK_REPORT_TEMPLATE.md`, `B13_WINNER_DECISION_RULES.md`,
  `B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md`, `B15_BENCHMARK_AUDIT_CHECKLIST.md`,
  `attachments/validation/instance_test.py`, `attachments/validation/check_candidate_docs.py`.
- Six-document repair footprint: `git diff --numstat 338973ff 91a19397 -- docs/benchmarks/siglip-three-way` →
  **13 insertions + 9 deletions = 22 changed lines, net +4**. Full diff including the two scripts: 171 insertions /
  9 deletions.
- r7 commit `b3321a3220831c671041442197e97353f117880a` (parent `c6539ffad2fff16962cab0a896fd8d7312110068`, the r6 ledger commit) changes only
  `docs/benchmarks/siglip-three-way/B13_WINNER_DECISION_RULES.md` (+1/−1) within the benchmark pack; the r7 commit
  diff `git diff c6539ffad b3321a322` is exactly that one B13 line pair. The r6→r7 range
  `git diff 91a19397a b3321a322` additionally contains the authorized r6 ledger commit `c6539ffad` (five run-dir ledger
  files, no benchmarks).
- `B04`, `B07`, `B10`, `B16`, `B17` are byte-identical to `338973ff` (`git diff` empty; sha256 equal). `B11`, `B12`,
  `B14`, `B15` are byte-identical between r6 and r7.
- Ledger batch: `README.md`, `REVIEW_RECORD.md`, `REPAIR_RECEIPT.md`, `BQ_DISPOSITION_REGISTER.json`,
  `NEXT_AUTHORIZATION_PACKET.md`, this new `R6_REVIEW_EVIDENCE.md`. Nothing under `docs/benchmarks/**` changes in it.

## 3. Contract/pack review of r6 (independent read-only)

**Verdict:** `ACCEPT_WITH_ISSUES` — no BLOCKING, no MATERIAL. Reviewed candidate `91a19397` (tree `9e1663e8`, pack
`48dd00a0`) against predecessor `338973ff`.

| ID | Severity | Location | Finding | Status |
| --- | --- | --- | --- | --- |
| C-m1 | MINOR | `B13_WINNER_DECISION_RULES.md:91` | cites a nonexistent `B07` §Recall/Irrelevant; real headings are `B07:84 "## Recall@K"`, `B07:108 "### Recall@5 / Recall@10"`, `B07:170 "## Irrelevant-Result Burden"` | repaired in r7 |
| C-m2 | MINOR | `B13_WINNER_DECISION_RULES.md:91` | "with their eligible query counts" attaches an eligible-subset/count notion to `Irrelevant@5`, but `B07:174` defines `Irrelevant@K = count(grade 0 in top K)/K` (fixed denominator) and `B12:106` requires eligible counts only for Recall | repaired in r7 |
| C-m3 | MINOR | `attachments/validation/README_VALIDATION.md:22-25,:35` | expected-output list not updated for the new B11 RED/GREEN check; reproducibility-doc drift only | residual — outside the Owner's literal write set ("the two validation scripts") |

**Reviewer's independently re-implemented falsification matrix** (in-memory manifests, no writes):

| `estimand_plan` | predecessor `338973ff` | r6 `91a19397` |
| --- | --- | --- |
| `THREE_ARM_FULL` | INVALID (2 enum errors) | VALID |
| `REDUCED_TWO_ARM` | VALID | VALID |
| `ITT_FROZEN_DENOM` | VALID | INVALID (2 enum errors) |
| `BOGUS_SCOPE` | INVALID | INVALID |
| empty string | INVALID | INVALID |
| missing field | INVALID (required) | INVALID (required) |

Both schemas are meta-valid under JSON Schema 2020-12. RED is genuinely against the predecessor blob
(`instance_test.py` executes `git show 338973ff:<B11 path>`; predecessor blob sha256 `23ec3593…` vs candidate
`346700d6…`; RED error path exactly `['benchmark','estimand_plan']`). The reviewer confirmed the B11 schema diff is
exactly two value substitutions (`"ITT_FROZEN_DENOM"` → `"THREE_ARM_FULL"`, lines 373 and 1346), the template line
39 → `<THREE_ARM_FULL_OR_REDUCED_TWO_ARM>`, `B07:23` primary-estimand wording unchanged, `ITT_FROZEN_DENOM` now
appearing only in `B07`, no `frame_extraction_digest` left in the pack, `B14:124`/`B15:77` using B10's actual
`judgment_status`/`judgment_join_status` enums with no `MISSING`, and the B15 receipt mirror fields present in the
B11 template/schema.

Preserved-byte-identity hashes verified by that review: `B04 cdba24fc…`, `B07 825aafff…`, `B10 e22147b6…`,
`B16 258bc738…`, `B17 f47b0427…`.

## 4. Ledger-integrity review of r6 (independent read-only)

**Verdict:** `ACCEPT_WITH_ISSUES` for the ledger as an honest, traceable record (not acceptance of the benchmark
contract). 2 MATERIAL + 4 MINOR, no BLOCKING.

| ID | Severity | Finding | Correction |
| --- | --- | --- | --- |
| L-M1 | MATERIAL | `R6_REVIEW_EVIDENCE.md` cited as existing but absent at HEAD | this file created |
| L-M2 | MATERIAL | register `docs_candidate` canonical identity still named r5 while README §11/REVIEW_RECORD named r6 | `docs_candidate` now names r7; r5 and r6 preserved in `superseded_candidates` |
| L-m3 | MINOR | "Twelve/12 changed lines" | corrected to 13 insertions + 9 deletions = 22 changed lines, net +4 |
| L-m4 | MINOR | fifth-MINOR repair commit attributed to `0897b2c7`/`338973ff` | corrected: note present at `0897b2c7:REVIEW_RECORD.md:61`, replaced in `d1a0a3930`; identity of the fifth item marked `NOT_ENUMERATED_IN_PRESERVED_EVIDENCE` |
| L-m5 | MINOR | receipt overstated what `check_candidate_docs.py` asserts (exact changed-path set) | wording corrected; exact set verified by git instead |
| L-m6 | MINOR | chronological-RED wording overstated | corrected: in-session observation before the edit + structurally reproducible RED against the predecessor blob |

The reviewer's own claim audit independently VERIFIED: ledger-commit shape, r6 identity/tree/pack tree, six-doc +
two-script diff with no adds/deletes, byte-identity of `B04/B07/B10/B16/B17`, all five scripts exit 0, clean
`git diff --check`, no new field/schema version/estimator/threshold, register v3 JSON with closed findings and empty
open lists, 16 dispositions / 15 provisional decisions unchanged, `R5_REVIEW_EVIDENCE.md` byte-identical
(`e0d40400…`), `B16` `BLOCKED_DO_NOT_RUN` box state, and no execution/Gate/winner/PR claim. It marked the historical
chronology and the fifth-MINOR identity UNVERIFIABLE (now recorded as such) rather than false.

## 5. r7 delta review

**State:** `COMPLETED_ACCEPT_WITH_ISSUES`.

An independent read-only review ran after this evidence file and the corrected ledger were committed. Reviewed
identity: r7 commit `b3321a3220831c671041442197e97353f117880a`, tree `06653f3785b7f8935590c24f88d5790bbc20be99`, pack
tree `641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`, worktree HEAD `ee8e9b931e80d294c42f3b09e057a204f4151efd`.

- Contract delta verdict: **CLEAN**. The r7 commit diff (`git diff c6539ffad2fff16962cab0a896fd8d7312110068 b3321a322`)
  is exactly one line pair at `B13:91`. The new line cites `B07` sections that exist (`B07:84 "## Recall@K"`,
  `B07:108 "### Recall@5 / Recall@10"`, `B07:170 "## Irrelevant-Result Burden"`), states `Irrelevant@5` as a
  fixed-denominator share of grade-0 results in the top 5 (`B07:174`), attaches eligible query counts only to
  `Recall@5/10` (`B12:106`), and changes no winner hierarchy, primary rule, number, band or threshold.
- Finding 1 — **MATERIAL** (evidence text, repaired in the following ledger commit): this file's §2 previously stated
  the r6→r7 benchmark comparison under the range `91a19397a..b3321a322`, which also contains the authorized r6
  ledger commit `c6539ffad` (five run-dir ledger files, no benchmark changes). The B13-only claim is true for the
  actual r7 commit range `c6539ffad..b3321a32`; §2 now states both facts.
- Findings 2–4 — **MINOR** (repaired): `REPAIR_RECEIPT.md` called r5 the "immediate predecessor" of r6 (actual:
  predecessor ledger-close commit `338973ff`, pack audit base r5); the register's
  `superseded_candidates[91a19397].reason` described r7 instead of the supersession; the `REVIEW_RECORD.md` title
  still named the r5 candidate.
- Residual limitation unchanged: `attachments/validation/README_VALIDATION.md` expected-output list is stale and lies
  outside the Owner's literal write set (two validation scripts only).
- No finding identified unauthorized paths, execution, model/media/provider activity, or any acceptance claim. The
  r7 pack is `REPAIRED_PROPOSED_REVIEW_OPEN`; `G1-DOCS-ADOPT` is not ready and still requires the Owner.

## 6. Validation run for this evidence batch

All five scripts run from the worktree with `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`
(Python 3.14.7, jsonschema 4.26.0):

| Script | Result |
| --- | --- |
| `instance_test.py` | PASS (RED predecessor `True`; GREEN `True []`; enum locations 2/2 scope-only; placeholder agrees; undocumented scope rejected; TEMPLATE manifest accepted) |
| `check_candidate_docs.py` | PASS |
| `build_b10_v3.py` | PASS |
| `c14n_check.py` | ALL vip-c14n-v1 SELFTESTS PASS |
| `join_check.py` | PASS |

`git diff --check` clean. No tracked file outside the authorized ledger set is modified by this batch.

## 7. Residual findings and limits

- `C-m3` `README_VALIDATION.md` staleness remains unrepaired (outside the literal script write set). It is a
  reproducibility-doc drift only; all scripts still pass and commands are listed in `REPAIR_RECEIPT.md` §4.
- r7 delta review not yet recorded; `G1-DOCS-ADOPT` remains not ready.
- No access to the original r5 durable reviewer transcript, so the fifth MINOR's exact identity cannot be adjudicated
  from preserved evidence; it is recorded as such, not invented.
- Reviewers did not verify benchmark-contract correctness beyond the enumerated findings, BQ disposition semantics
  beyond JSON equality, or remote/push state (read-only, offline).
- No model, tokenizer, processor, checkpoint, media, network, provider, corpus, benchmark run, winner or Gate action
  occurred. The hard stop before authentic V2 SigLIP2 Base validation remains in force.
