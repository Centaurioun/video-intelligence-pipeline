# ROOT D — Gate 1 Benchmark Preparation Repair (Option A)

**Run ID:** `run-20261020-root-d-gate1-prep-repair`
**Root:** `ACTIVE_ROOT=D` — Gate 1: Representation / Capability Benchmark
**Mission:** repair preparation methodology for `docs/benchmarks/siglip-three-way/B00`–`B17` (BQ-01, BQ-02, the 13 MATERIAL defects, digest canonicalization, identity bindings, primary metric protocol, truthful future `B16` freeze procedure).
**Model/route:** parent `deepseek-official/deepseek-flash` = **DeepSeek-V4.1-Flash**. All subagents forced to the same model with **Low** reasoning (no High/Max/Off).
**Write class:** two phases. **Phase 1 (r2, pre-grant):** design + exact grant request; zero edits to `B00`–`B17`. **Phase 2 (post-grant):** the Owner-authorized documentation-repair candidate was prepared (16 modified + 3 added benchmark docs; see §10). No source, test, schema, migration-governance, model, media, provider, benchmark, or Gate-promotion action at any time.

---

## 1. Base and ownership verification (run-start, Phase 1)

| Binding | Value | Evidence |
| --- | --- | --- |
| Branch | `root-d/gate1-representation-benchmark-20261020` | `git rev-parse --abbrev-ref HEAD` |
| HEAD at start | `8e264ab8f9ceb74f6bd0e2e572f85c3a0abccda9` | clean worktree |
| Worktree | `.worktrees/root-d/gate1-20261020` | `git status --porcelain` empty |
| Canonical `main` = `origin/main` | `bae340ae6588ee4a873aab6c61c90033cfc5f811` | fresh `git fetch --prune origin`, no advancement |
| Remote execution branch at run start | `origin/root-d/…` = `8e264ab8…` | synced at run start; later checkpoints advance it |
| Current checkpoint | see §9 digests / branch tip | `git log` |

**Exclusive writer check (advisory):** no branch tip's `docs/benchmarks/siglip-three-way/` tree differs from
`main`'s pack tree, so no other active lane carries an unmerged pack change. (Historical snapshot commits exist on
legacy refs, including pre-pack refs with empty trees; ancestry alone is not the basis of the claim.) Only ROOT D
has a branch for this path, and **any write to it remains blocked on the exact grant** (§2).

---

## 2. Authority determination — Phase 1 (pre-grant): documentation repair was NOT authorized

The repository requires a separate exact authorization for reversible benchmark-preparation work:
`docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md:271-273` — *"Reversible benchmark preparation may be
planned only when separately authorized."*

Searched for a current grant covering `docs/benchmarks/siglip-three-way/**`:

- `git grep "docs/benchmarks"` across `.orchestration/`, `docs/decisions/`, `docs/project/` on canonical `main` →
  **no grant record**;
- no "reversible benchmark preparation" authorization anywhere except the requirement itself and a historical
  four-gate activation checklist line (`docs/superpowers/plans/2026-09-13-deepseek-harness-four-gate-activation.md:48`);
- the `ADR-0002` preparation permission (`docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md:14-25`)
  authorizes **creating** preparation artifacts inside the (now complete) preparation project; it is not an
  amendment grant for canonically merged `FROZEN_DECISION` benchmark artifacts, and it does not override
  `project/02:271-273`;
- the only Gate-1 authority entry in the atlas is `AUTH-02 Real Gate-1 benchmark outcome and winner selection =
  BLOCKED_AUTHORITY` (not in active H0).

**Phase 1 ruling (historical):** `DOCUMENTATION_REPAIR_AUTHORITY = ABSENT`; the write was stopped and the exact narrow
grant was prepared. No sample size, threshold or band was frozen or silently chosen. **Phase 2:** the Owner grant was
received and the authorized candidate was prepared — see §10.

Mechanical note (not a substitute for authority): the repository's `SOURCE-AUTH` resolver governs
`src/**` only; `docs/**` edits are not mechanically gated, so this stop is a deliberate authority decision, not a
tool refusal.

---

## 3. Repair inventory — exact surface

18 artifacts, 3 380 lines. Current states (per-file headers, measured):

| Artifact | Lines | Blob (HEAD, 12) | Declared state | Repair needed |
| --- | --- | --- | --- | --- |
| `B00_BENCHMARK_CHARTER.md` | 209 | `0a861595c9ee` | `FROZEN_DECISION` + `INFERRED_DESIGN` + `REVERIFY_AT_V1_COMPLETION` + `NOT_AUTHORIZED_FOR_EXECUTION` | yes (arm/adequacy refs) |
| `B01_CORPUS_SELECTION_AND_FREEZE_PROTOCOL.md` | 232 | `01c493f0e1ee` | `INFERRED_DESIGN` + … | yes (adequacy, held-out) |
| `B02_corpus-manifest-template.yaml` | 75 | `11b15d485999` | `template_state: TEMPLATE`, `execution_authorized: false` | yes (digest algorithm, adequacy fields) |
| `B03_QUERY_TAXONOMY.md` | 256 | `65351fc90495` | `INFERRED_DESIGN` + … | yes (query-count/balance freeze report) |
| `B04_query-set-template.csv` | 4 | `5a61cc29621b` | rows `DRAFT` | **no change** — template only; adequacy/balance enforced in `B03` + `B16` §J |
| `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md` | 211 | `3a8226ddf7e0` | `INFERRED_DESIGN` + … | yes (final-grade flag, join rules) |
| `B06_relevance-judgment-template.csv` | 2 | `94a8384b5a41` | template row | yes (`sample_id`, final-grade) |
| `B07_METRICS_AND_STATISTICAL_PROTOCOL.md` | 294 | `88c8246508c0` | `INFERRED_DESIGN` + … | yes (primary metric mode, N_common) |
| `B08_PERFORMANCE_AND_RESOURCE_PROTOCOL.md` | 230 | `239b37ac3d07` | `INFERRED_DESIGN` + … | yes (fail-closed envelope) |
| `B09_BENCHMARK_EXECUTION_PROTOCOL.md` | 279 | `9acc0ac8674a` | `INFERRED_DESIGN` + … | yes (identity bindings, frame extraction) |
| `B10_result-schema.json` | 483 | `6ca0dfff1b91` | JSON Schema v2 | yes (sample identity, dimension, metrics modes, reporting) |
| `B11_benchmark-run-manifest-template.yaml` | 136 | `da2b6f6cf6b6` | `TEMPLATE`, `execution_authorized: false` | yes (judgment digest, envelope, canonicalization) |
| `B12_BENCHMARK_REPORT_TEMPLATE.md` | 263 | `86aec0280bc1` | `TEMPLATE` | yes (reporting fields, duplicate block) |
| `B13_WINNER_DECISION_RULES.md` | 275 | `789e64b92f3c` | `INFERRED_DESIGN` + … | yes (operating envelope, band definitions) |
| `B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md` | 122 | `e3591f58e143` | `TEMPLATE` | yes (held-out leakage, cross-arm identity mismatch, frame-extraction drift entries) |
| `B15_BENCHMARK_AUDIT_CHECKLIST.md` | 163 | `983a272a2178` | `TEMPLATE` | yes (digest names, cross-arm equality, determinism item) |
| `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` | 144 | `db5c35673a26` | `TEMPLATE` | yes (1:1 coverage, receipt fields, adequacy) |
| `B17_sample-plan-template.csv` | 2 | `f47143a4921f` | row `DRAFT` | **no change** — columns frozen; `include_in_all_arms` semantics enforced in `B02`/`B09`/`B16`; frame identity moves to new `B17a` |

`docs/migrations/siglip2-post-completion/**` is **out of scope** for this Goal and remains untouched; its stale
`REVERIFY_AT_V1_COMPLETION` facts are tracked in the prior run's findings (G1-F09) and belong to the V2 migration
program, not this repair.

---

## 4. Repair design (read-only preparation)

`BQ_DISPOSITION_REGISTER.json` holds all 16 dispositions (2 BLOCKING, 13 MATERIAL, 1 MINOR), the proposed path
manifest, the reconciled predicate-ID allocation, the validation plan and 32 Owner decision items.
`REPAIR_GRANT_REQUEST.md` holds the exact narrow grant, the decision tables, and the follow-on synthetic grant.

Merged design in one paragraph per area:

- **Adequacy (BQ-01/BQ-03/BQ-05/BQ-12):** `B01` gains A1–A10 adequacy rules (3 600 s floor / 36 000 s target with
  recorded feasibility; ≥10 sources; ≥20 queries; ≥10 clusters; per-stratum minima and balance maxima), a
  source-disjointness/held-out declaration (`prior_use_registry`, `heldout_pool`, duplicate-group non-straddle),
  an `ITT_FROZEN_DENOM` primary estimand that makes `N_common_*` a function of frozen inputs, and `B16` §J J01–J12
  to freeze them fail-closed.
- **Identity and joins (BQ-02/BQ-09/BQ-10/BQ-13):** `sample_id` is canonical; `hit_id == query_id + ":" + sample_id`
  is a derived alias; `selected_stream`/`source_revision_or_digest` join the result and judgment rows; cross-arm
  equality is asserted by `sample_identity_table_digest`; the judgment join is fully specified (pool depth =
  retrieval depth = 20, `JUDGED|NOT_JUDGABLE`, no imputation, conflicting grades block); frame identity is frozen at
  canonical decoded-frame level with a new `B17a` sibling artifact.
- **Metrics and provenance (BQ-04/BQ-06/BQ-07/BQ-08/BQ-11/BQ-14/BQ-15/BQ-16):** one-estimator primary `nDCG@10`
  (`J_q_v1`) over all frozen queries with descriptive mode histogram; `sha256` + `vip-c14n-v1` domain-separated
  canonical digests with no floats and stdlib-only projections; fail-closed `ENVELOPE_EQUAL`; provisional operating
  envelope in the decision; `B16` extended 1:1 to `B01`–`B13` with a mapping table; minor drift fixes.

Worker proposals collided on `B16`/`B15` predicate IDs; the Lead reconciled them into one allocation table
(`predicate_id_allocation`) — notably worker C's deferred-freeze `J01–J03` became `K01–K03`, because §J is used by
the adequacy set.

---

## 5. Worker evidence (DeepSeek-V4.1-Flash / Low only)

| Worker | Scope | Returned | Contribution |
| --- | --- | --- | --- |
| W-A | adequacy, sample/query design | yes | A1–A10 adequacy rules, held-out declaration, ITT estimand, B16 J01–J12 |
| W-B | identity, judgment joins | yes | canonical `sample_id`, `hit_id` alias, join procedure, `B17a`, frame contract, `include_in_all_arms` |
| W-C | metrics, digest, provenance, B16 | yes | `J_q_v1` primary nDCG, envelope gate, operating envelope, `vip-c14n-v1` spec, B16 1:1, minor fixes |

Lead corrections applied before admission:

1. **Worker C's base claim was wrong.** It stated `B00–B17` do not exist at `bae340ae6`; the Lead verified all 18
   files exist there with **blob-identical** content to `8e264ab8`. All citations remain valid; the erroneous claim
   was not propagated.
2. **Predicate-ID collisions** (A's `J01–J12` vs C's `J01–J03`; B's `H08–H10` vs C's `H08–H11`; B's `B08`/`C08`/
   `D11` vs C's) were resolved in the register's allocation table.
3. **nDCG approach conflict** (mode-homogeneous denominator vs single-estimator `J_q` over all queries) resolved in
   favour of the single-estimator design because `B09:121-125` freezes the pooled union *before* metrics, which makes
   `J_q` arm-independent; the alternative is preserved as an Owner decision (`M1b`).

**Lead validation actually executed (no benchmark file touched):**

- Proposed `B10` v3 schema built in `/tmp` and **meta-validated** as JSON Schema draft 2020-12
  (`attachments/B10_result-schema.v3.proposal.json`, 35 top-level required fields, 19 quality, 27 operational,
  13 hit).
- Candidate→dimension binding tests: `VIP_V2_SO400M@768` **rejected**, `VIP_V2_BASE@1152` **rejected**,
  `VIP_V2_BASE@768` **accepted**.
- `vip-c14n-v1` prototype self-tests **PASS**: insertion-order independence, domain separation, float rejection,
  non-string-key rejection, 6-decimal string rule, Markdown projection normalization, CSV projection ordering.
- Join/identity rules exercised on a **synthetic fixture** in `/tmp` (not committed): alias errors 0, unresolved
  samples 0, conflicting effective grades 0, unjudged retrieved hits 0; `sample_identity_table_digest`
  order-normalized and reproducible; `judgment_set_digest` reproducible; negative alias and float controls
  rejected.
- `B16` coverage map validated: 14/14 source documents mapped, no unknown predicate IDs.

---

## 6. No-write attestation

**Phase 1 (r2, pre-grant):** only this run's ledger/grant artifacts changed; `git diff --stat -- docs/benchmarks`
was empty. **Phase 2 (post-grant, current):** the Owner-authorized documentation-repair candidate changed exactly the
16 modified + 3 added benchmark documents listed in §10; `B04`/`B17` remain byte-identical to the authorized base and
no path outside `docs/benchmarks/siglip-three-way/**` + this run directory changed. **Phase 3 (r6,
`G1-DOCS-CONTRACT-CLOSE`):** exactly six benchmark documents changed (`B11` schema, `B11` template, `B12`, `B13`,
`B14`, `B15`) plus two validation scripts in this run directory; `B04`, `B07`, `B10`, `B16`, `B17` remain
byte-identical to `338973ff…` (verified by `check_candidate_docs.py`). At no point was any model,
tokenizer, processor, checkpoint, media, network, provider, corpus, benchmark run, winner or Gate promotion touched.

## 7. Updated / frozen status of B00–B17

**Phase 1 (before the grant):** every artifact was unchanged with `NOT_AUTHORIZED_FOR_EXECUTION`, `B16` decision
`BLOCKED_DO_NOT_RUN`, package `COMPLETE_BUT_NOT_READY_FOR_FUTURE_EXECUTION`.

**Phase 2 (current candidate):** the package is `REPAIRED_PROPOSED` — see §10, `REPAIR_RECEIPT.md` and
`REVIEW_RECORD.md`. Every artifact keeps `NOT_AUTHORIZED_FOR_EXECUTION`; the 15 provisional decisions remain
`OWNER_DECISION_PENDING`; `B16` remains `BLOCKED_DO_NOT_RUN` (decision box recorded). No execution is authorized.

## 8. Next actions (historical, pre-grant)

1. Owner records the exact docs-only grant (`REPAIR_GRANT_REQUEST.md`) and answers the 32 decision items — the only
   blocker to the write.
2. After grant: apply the register's edits, run the validation plan (grant §6), obtain independent review of the
   exact candidate, then record the repair receipt and `REPAIRED_PROPOSED` state.
3. Gate-1 synthetic implementation (Option B) remains separately gated and now has this repair as an input; it also
   needs a source-authorization amendment because `current-write-root=NONE`.

---

## 8.1 Independent review history (r1 packet findings)

**Reviewer:** independent read-only worker, DeepSeek-V4.1-Flash / Low, snapshot commit `e9251c91c`.
**Verdict:** `ACCEPT_WITH_ISSUES` — 0 BLOCKING, 8 MATERIAL, 7 MINOR; no execution/model/Gate/canonical-main claim
found; authority stop judged correct.

All issues were adjudicated in the register's `independent_review.issues` field:

| # | Severity | Issue | Disposition |
| --- | --- | --- | --- |
| 1 | MATERIAL | proposal `schema_version` stayed `const: 2` | **FIXED** — `const: 3`; v2 rejected, positive v3 instance validated |
| 2 | MATERIAL | `J01–J12` opaque; `J11/J12/H08` unmapped | **FIXED** — J predicates enumerated; coverage map extended (incl. `F11`) |
| 3 | MATERIAL | `M1` presented as grounded | **FIXED** — estimator choice is an explicit Owner decision |
| 4 | MATERIAL | grant tables did not carry all 32 decision IDs | **FIXED** — grant §5 is one 32-row table keyed to register IDs |
| 5 | MATERIAL | two sample-plan digests collapsed | **FIXED** — both kept with distinct definitions |
| 6 | MATERIAL | envelope vocabulary drift; no B16 envelope predicate | **FIXED** — B10 v3 names; B16 `F11` added |
| 7 | MATERIAL | new digests lacked dispositions/domains | **FIXED** — domains added; BQ-13 identity set extended |
| 8 | MATERIAL | 9-field identity tuple not enumerated | **FIXED** — tuple + domain + derivation rule stated |
| 9 | MINOR | `B10:21` citation | **FIXED** — `B10:22` |
| 10 | MINOR | ownership/sync wording stale/overstrong | **FIXED** — restated advisory + run-start |
| 11 | MINOR | `B14` missing from target lists | **ALREADY FIXED BEFORE SNAPSHOT** — re-verified present |
| 12 | MINOR | `B15 C08` repurposed; `C07b` grammar | **FIXED** — `C08` preserved; `C11`/`C12` added |
| 13 | MINOR | non-nullable metrics vs null+reason rule | **FIXED** — nullable + `unmeasured_fields` |
| 14 | MINOR | validation claims not reproducible | **FIXED** — scripts committed under `attachments/validation/` with commands/versions |
| 15 | MINOR | "three v2 pins" listed four locations | **FIXED** — wording corrected |

Validation is reproducible via `attachments/validation/README_VALIDATION.md` (Python 3.14.7, jsonschema 4.26.0). Full chronological review history for the packet and the r3/r4/r5 documentation candidates is in `REVIEW_RECORD.md`; r5 reviewer evidence is in `R5_REVIEW_EVIDENCE.md`.

---

## 9. Deliverable digests (sha256, ledger revision G1-DOCS-LEDGER-CLOSE)

| Artifact | sha256 |
| --- | --- |
| `BQ_DISPOSITION_REGISTER.json` | `355755c06a75b623b2f85a0fc195e91a0249b404d21bd0c12295aa38e67acb29` |
| `REPAIR_GRANT_REQUEST.md` | `5f3bba6c9c6f911c2572a8413bfb623c94c7e1564ca64215de7239e21bb5ee00` |
| `attachments/B10_result-schema.v3.proposal.json` | `e22147b6eff772db356e02855dbf3422e675b7a819ce262b1995c5ddfbac8b41` |
| `REPAIR_RECEIPT.md` | `7f26bf59a257e3c24494d372b9033835220a585ff700dbb52512a7c4351eaf6b` |
| `REVIEW_RECORD.md` | `20bfcb8142a5cdf3f31af26e326bba20fa6170db22f146cc39453f5361af5fcc` |
| `R5_REVIEW_EVIDENCE.md` | `e0d40400d401f4e42a748c2fd23d32ab17e685e3b91780669ec277840c5e8bf0` |
| `NEXT_AUTHORIZATION_PACKET.md` | `9edc2d4d641ce41de07d32021d61f0f469088f8f5d6142254db337c08df630db` |

Frozen r5 documentation candidate: `2ec314d5e20fd37800da2c51822f47ce293ec29a` / tree `852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830` (pack `8501ddc2ea821e58d0d3b88d70e461a0c11c89c8`). Superseded r4 `c5f25f2b…`, r3 `bec21c64e…` preserved. Review state is recorded in §10 and `R5_REVIEW_EVIDENCE.md`: two independent r5 reviews, both `ACCEPT_WITH_ISSUES`; one MATERIAL open (`R5-M1`); `ACCEPT_WITH_LIMITS` is not supportable; `G1-DOCS-ADOPT` is not ready. Independent verification of this evidence-only ledger-close commit: ACCEPT. No benchmark document was modified.

For the `G1-DOCS-CONTRACT-CLOSE` r6 revision, file digests are recorded in `R6_REVIEW_EVIDENCE.md` (computed from the
r6 ledger commit, which follows the frozen candidate); the table above is preserved as the historical
`G1-DOCS-LEDGER-CLOSE` revision evidence.

---

## 10. Frozen r5 documentation candidate and review status

**Candidate (r5, frozen):** `2ec314d5e20fd37800da2c51822f47ce293ec29a` / tree
`852fbdb5bd5a18b98a0ec8bef67ef00ffaf54830`; **benchmark-pack tree**
`8501ddc2ea821e58d0d3b88d70e461a0c11c89c8` (21 files). Authorized base `0b312e8e325fa66614a80f64aa7c0a4cf5aa0824`.
Superseded candidates preserved: r4 `c5f25f2b…` (pack `93a7eedc…`), r3 `bec21c64e…` (pack `c4f60927…`).

**Change shape:** exactly 16 modified + 3 added benchmark docs. `B04_query-set-template.csv` (`5a61cc29…`) and
`B17_sample-plan-template.csv` (`f47143a4…`) are byte-identical to the authorized base.

**Review state:** two independent Low-reasoning reviews of the r5 candidate, both `ACCEPT_WITH_ISSUES`
(`R5_REVIEW_EVIDENCE.md`). The durable review confirms scope, change shape, ledger-only final fixes and the full
script suite as PASS, but records one **MATERIAL** finding — `R5-M1`: the `B11_run-manifest.schema.json`
`estimand_plan` enum (and the matching template placeholder) omit the documented default `THREE_ARM_FULL` required by
`B13`/`B12`/`B16` and BQ-05, so BQ-05 is not closed end-to-end — plus four MINOR naming/mirror findings.

**Consequence:** `ACCEPT_WITH_LIMITS` is not supportable as-is. `G1-DOCS-ADOPT` is not ready for Owner review. The
next step is either a new bounded docs-repair grant for R5-M1 and the four MINOR findings (smallest change: add
`THREE_ARM_FULL` to both enums and the placeholder), or an explicit Owner acceptance of the deviation.

**Unchanged by this ledger close:** no file under `docs/benchmarks/siglip-three-way/` was modified; pack tree remains
`8501ddc2ea821e58d0d3b88d70e461a0c11c89c8`. The 15 provisional Owner decisions remain pending and `B16` remains
`BLOCKED_DO_NOT_RUN`. No execution, model, media, provider, winner, Gate-promotion or canonical-main action.

---

## 11. G1-DOCS-CONTRACT-CLOSE — reviewed r6 candidate + r7 review-correction candidate

**Authorization:** Owner `G1-DOCS-CONTRACT-CLOSE` (Option A) — bounded docs/contract repair of exactly `R5-M1` and
`R5-m1`…`R5-m4`; no source, benchmark execution, model, media, provider, winner, threshold or Gate action.

**Current candidate (r7):** `b3321a3220831c671041442197e97353f117880a` / tree
`06653f3785b7f8935590c24f88d5790bbc20be99`; **benchmark-pack tree** `641ed5b10af61c8cdf0c6316ecc5bd575a3b1b79`.
**Reviewed predecessor candidate (r6):** `91a19397aadc1735add59c8624a703731c024540` / tree `9e1663e81d472f3456ac769cdefb508cd45541e3`;
**pack tree** `48dd00a0407601fb4aa9345c68d73988fb8e96d8`; predecessor `338973ff3fd711c1d137c6003d748fb8a1468dc1` (pack tree `8501ddc2…`).

**Change shape:** r6 changed exactly six benchmark documents (`B11_run-manifest.schema.json`,
`B11_benchmark-run-manifest-template.yaml`, `B12_BENCHMARK_REPORT_TEMPLATE.md`, `B13_WINNER_DECISION_RULES.md`,
`B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md`, `B15_BENCHMARK_AUDIT_CHECKLIST.md`) plus two run-dir validation scripts.
Within those six documents the repair is **13 insertions + 9 deletions = 22 changed lines, net +4** (the complete
`338973ff3fd711c1d137c6003d748fb8a1468dc1… → 91a19397aadc1735add59c8624a703731c024540…` diff is 171 insertions / 9 deletions including the two scripts). r7 changes one line pair in
`B13_WINNER_DECISION_RULES.md` (1 insertion, 1 deletion). `B04`, `B07`, `B10`, `B16`, `B17` are byte-identical to
`338973ff3fd711c1d137c6003d748fb8a1468dc1…`; `B11`, `B12`, `B14`, `B15` are byte-identical between r6 and r7.

**Repair:** `estimand_plan` is now a scope-only enum `THREE_ARM_FULL|REDUCED_TWO_ARM` in both B11 schema locations
and the template placeholder; the `B07` primary estimand identity `ITT_FROZEN_DENOM` is untouched. `B12`/`B13`
use `frame_extraction_manifest_digest`; `B14`/`B15` use B10-defined `judgment_status` + `judgment_join_status` and
no undefined `MISSING`; `B13` secondary list names `Recall@5/10`/`Irrelevant@5` and (r7) cites the real `B07`
`§Recall@K` / `§Irrelevant-Result Burden` headings with the fixed-denominator wording for `Irrelevant@5`; `B15`
receipt mirrors `sampling_policy_digest`, `selected_stream_policy_digest`, `run_manifest_template_version`.

**Test evidence:** RED was observed in-session on the unmodified predecessor worktree before the schema edit
(documented default `THREE_ARM_FULL` rejected) and is re-proved structurally against the predecessor blob by the
committed fixture; GREEN on r6/r7; all five validation scripts PASS. Details: `REPAIR_RECEIPT.md` §7.2.

**Review state:** r6 received two independent read-only reviews, both `ACCEPT_WITH_ISSUES`:
- contract/pack review — no BLOCKING/MATERIAL; 3 MINOR: two in `B13:91` (repaired in r7) and one durable
  `README_VALIDATION.md` staleness note outside the Owner's literal write set (recorded residual, not repaired);
- ledger-integrity review — 2 MATERIAL (missing `R6_REVIEW_EVIDENCE.md`; stale register `docs_candidate`) + 4 MINOR
  (line count; fifth-MINOR provenance; script-coverage wording; chronological-RED wording), all corrected in the
  ledger commit that follows r7.
The r7 delta review returned `ACCEPT_WITH_ISSUES` — the `B13:91` delta is contract-clean; one MATERIAL evidence-text
defect and three MINOR ledger inconsistencies were repaired in the following ledger commit (`R6_REVIEW_EVIDENCE.md`
§5). r7 therefore remains `REPAIRED_PROPOSED_REVIEW_OPEN`, not accepted, and `G1-DOCS-ADOPT` is not ready; the
package is ready for the Owner's adoption decision. The 15 provisional Owner decisions are unchanged; `B16` remains
`BLOCKED_DO_NOT_RUN`.

---

## 12. R5 docs-stream repair candidate (r8)

**Source inputs:** PR #123 head `9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159`; independent R5 review
`40e8c1cfc6da8f0fa83d9dfc44caebb3025863be`
(`docs/agent-runs/2026-10-24-deepseek-pr-convergence/R5/{DECISION_MATRIX.json,FINAL_REPORT.md,evidence/A_methodology_review.md}`),
which dispositioned the pack `ADOPT_AS_NON_AUTHORITATIVE_DESIGN_REFERENCE_WITH_REPAIRS`.

**Candidate (r8):** `f9a9ed278ff19f38a065e40ce8df86a84397f1dc` / tree `1ad277e63e5b40b746612c33bcb912e788ade680`; **benchmark-pack tree** `4989e01755a76e742ea5635bfa2088d2aec9903d`, on branch
`implementation/deepseek-pr-closure-20261024-gate1-docs`, based on `origin/main`
`17edacbe64983ae284f09a8386377200bf538ec3`. Content source PR #123 head
`9fabe2d58c7fbd8c083d50d42d51d9eebcf4b159` (not an ancestor of this branch; merge-base `bae340ae`); the
pack content was applied to rebased commits (`944e1aba9` → `ce5febd94`). This r8 commit carries the
adversarial-review remediation (D-1..D-7). The ledger commit that follows r8 records this section.

**r8 artifact digests (sha256, from the r8 candidate commit):**

| Artifact | sha256 |
| --- | --- |
| `attachments/validation/check_candidate_docs.py` | `837dba368d4698e15c708410fcd815f4905086b66de8e3308395dba5d8ab63d4` |
| `B05_RELEVANCE_AND_ANNOTATION_GUIDE.md` | `c48900aa53475a0941f33ccd6f39b3bcd26571a19ccc114a6aae4417799a96e2` |
| `B07_METRICS_AND_STATISTICAL_PROTOCOL.md` | `5236752a059a9e4a4d5f4480ab809b407cb584f42a5352f1d1bdb329482371fc` |
| `B12_BENCHMARK_REPORT_TEMPLATE.md` | `2145e9b67d5b4dd84d5b2bac32e88182990599ad105d5319d1303d4ccf6a8cd9` |
| `B13_WINNER_DECISION_RULES.md` | `8e1cd0f83bad46cfb0874509b518e8d3432f022eed171fd78d4025bcfeb60185` |
| `B14_FAILURE_MODES_AND_BIAS_CHECKLIST.md` | `5ae1f573466b482011230d1519c0a593907919ce329507060e37b08f1188f732` |
| `B15_BENCHMARK_AUDIT_CHECKLIST.md` | `7f3e7c6271cbb85eab5f46ca3073b904ae3128207f77cc3dac5f4718b3fd11ec` |
| `B16_PRE_EXECUTION_FREEZE_CHECKLIST.md` | `412f61ec4021897cf7d98ddf52a64c63c5400a636865135b7a921087e00be553` |

The delivery README digest is not self-referential here; per-document digests above are the binding
values at the r8 candidate commit.

**Repair scope (documentation stream only):** twelve benchmark documents —
`B00`, `B01`, `B02`, `B03`, `B05`, `B07`, `B12`, `B13`, `B14`, `B15`, `B16`, `B18` — plus
`attachments/validation/check_candidate_docs.py` (assertions extended, never weakened) and ledger files
`README.md`, `REPAIR_RECEIPT.md`, `REVIEW_RECORD.md`, `BQ_DISPOSITION_REGISTER.json` and
`docs/agent-runs/run-20261020-root-d-gate1-frontier/gate1-frontier-state.json`. `B10` remains
byte-identical to predecessor `338973ff3…`; `B04`/`B17` remain byte-identical to the r2 base. The
full finding-by-finding mapping is in
`docs/agent-runs/2026-10-24-deepseek-gate1-implementation-delivery/README.md` §2.

**Applied repairs:** M-01, M-02, M-03, M-04, M-05, M-09, S-01, S-02, S-03, S-04, S-05, the B18
implementation reconciliation, and the estimand distinctness cross-reference. `M-08` and `M-13` are
recorded `WITHDRAWN_BY_R5` and not repaired. `M-06` stays an Owner decision with its `B02` placeholder
open; `M-07` stays `PROVISIONAL_DESIGN`.

**Validation:** all five scripts exit 0 from the r8 worktree root
(`build_b10_v3.py`, `instance_test.py`, `c14n_check.py`, `join_check.py`,
`check_candidate_docs.py`); the `check_candidate_docs.py` expected output is unchanged in text but its
assertions now also require the repaired content and the `B10`-only preserved-blob set.

**State:** `REPAIRED_PROPOSED` / `INFERRED_DESIGN`; every repaired document keeps
`NOT_AUTHORIZED_FOR_EXECUTION`; `B16` remains `BLOCKED_DO_NOT_RUN`; the fifteen provisional Owner
decisions remain pending in the consolidated `B16` table; no benchmark execution, no model/media/provider
access, no winner, no Gate-1 promotion, no canonical-main merge and no PR.
