# ROOT D — Gate 1 Benchmark Preparation Repair (Option A)

**Run ID:** `run-20261020-root-d-gate1-prep-repair`
**Root:** `ACTIVE_ROOT=D` — Gate 1: Representation / Capability Benchmark
**Mission:** repair preparation methodology for `docs/benchmarks/siglip-three-way/B00`–`B17` (BQ-01, BQ-02, the 13 MATERIAL defects, digest canonicalization, identity bindings, primary metric protocol, truthful future `B16` freeze procedure).
**Model/route:** parent `deepseek-official/deepseek-flash` = **DeepSeek-V4.1-Flash**. All subagents forced to the same model with **Low** reasoning (no High/Max/Off).
**Write class:** two phases. **Phase 1 (r2, pre-grant):** design + exact grant request; zero edits to `B00`–`B17`. **Phase 2 (post-grant):** the Owner-authorized documentation-repair candidate was prepared (16 modified + 3 added benchmark docs; see §10). No source, test, schema, migration-governance, model, media, provider, benchmark, or Gate-promotion action at any time.

---

## 1. Base and ownership verification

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

## 2. Authority determination — documentation repair is NOT authorized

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

**Ruling:** `DOCUMENTATION_REPAIR_AUTHORITY = ABSENT`. Per the Goal instruction, the write is **stopped** and the
complete narrow grant is prepared (`REPAIR_GRANT_REQUEST.md`). All independent read-only preparation is completed
instead. No sample size, threshold or band was frozen or silently chosen.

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

- Files changed in this run: **only** this run's ledger/grant artifacts under `docs/agent-runs/run-20261020-root-d-gate1-prep-repair/`.
- `git diff --stat -- docs/benchmarks docs/migrations docs/decisions src schemas tests scripts` = **empty**.
- No model/tokenizer/processor/checkpoint access; no provider/cloud/network inference; no media; no benchmark
  execution; no winner; no maturity or Gate change; no canonical-`main` write.

---

## 7. Updated / frozen status of B00–B17

- **Unchanged.** No artifact was modified; `git diff --stat -- docs/benchmarks` is empty.
- **Execution state:** every artifact keeps `NOT_AUTHORIZED_FOR_EXECUTION`; `B16` decision remains
  `BLOCKED_DO_NOT_RUN`; package state stays `COMPLETE_BUT_NOT_READY_FOR_FUTURE_EXECUTION`.
- **Post-repair target state (only after the grant and independent review):** `REPAIRED_PROPOSED` +
  `NOT_AUTHORIZED_FOR_EXECUTION`, with `B16` still `BLOCKED_DO_NOT_RUN` until real corpus/query/model prerequisites
  exist.

---

## 8. Next actions (historical, pre-grant)

1. Owner records the exact docs-only grant (`REPAIR_GRANT_REQUEST.md`) and answers the 32 decision items — the only
   blocker to the write.
2. After grant: apply the register's edits, run the validation plan (grant §6), obtain independent review of the
   exact candidate, then record the repair receipt and `REPAIRED_PROPOSED` state.
3. Gate-1 synthetic implementation (Option B) remains separately gated and now has this repair as an input; it also
   needs a source-authorization amendment because `current-write-root=NONE`.

---

## 8.1 Independent review and r2 disposition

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

Validation is reproducible via `attachments/validation/README_VALIDATION.md` (Python 3.14.7, jsonschema 4.26.0).

---

## 9. Deliverable digests (sha256, revision r3)

| Artifact | sha256 |
| --- | --- |
| `BQ_DISPOSITION_REGISTER.json` | `f9ed5ea2163f87d8cd71af29eeeb358294c554106e166e6d92113188a47e7954` |
| `REPAIR_GRANT_REQUEST.md` | `389850507903f662397daa04063343ad69aba29e6cec5fa608401cce6bbba1e1` |
| `attachments/B10_result-schema.v3.proposal.json` | `cad485c6b4579e6a900aaa3ac37d1b0399afc4a3b8aae31c06e5c50de55f92b4` |
| `attachments/validation/README_VALIDATION.md` | see file (commands and expected outputs) |

Revision r3 supersedes r2 (`231509e7…`, `097a15e5…`, `4f69d605…`) and r1 (`f5e9a628…`, `638837bc…`, `5e510e90…`). The r3 delta closes the four residual r2 review findings and the four new defects listed in `BQ_DISPOSITION_REGISTER.json → independent_review.r2_review`. The documentation candidate is `bec21c64ee31ee9b3a6c5f24f807768fcb8e2271` / tree `49c6c17c4df1686d81943ff1c3c3eeeb230140dc`.

---

## 10. Owner-authorized documentation-repair candidate

**Authorization:** Owner grant to prepare the Gate-1 benchmark documentation-repair candidate (not benchmark
execution, not empirical threshold adoption, not a final freeze).

**Candidate:** commit `bec21c64ee31ee9b3a6c5f24f807768fcb8e2271` / tree
`49c6c17c4df1686d81943ff1c3c3eeeb230140dc` (documentation candidate); evidence-only commits follow without changing
any file under `docs/benchmarks/siglip-three-way/`.
**Branch/worktree:** `root-d/gate1-repair-candidate-20261020` (fresh isolated successor of the authorized r2 base
`0b312e8e3`), pushed to origin and synced.

**Changed paths:** 16 modified (`B00,B01,B02,B03,B05,B06,B07,B08,B09,B10,B11,B12,B13,B14,B15,B16`), 3 added
(`B17a_frame-extraction-manifest-template.csv`, `B18_DIGEST_CANONICALIZATION.md`,
`B11_run-manifest.schema.json`); `B04` and `B17` byte-identical to base; no path outside the authorized scope.

**Decision application:** 17 grounded decisions applied directly; 15 provisional decisions written as
`PROVISIONAL_DESIGN` + `OWNER_DECISION_PENDING` with the exact future validation event (`B16` pre-execution freeze
after real corpus/model evidence). No provisional number is presented as measured evidence; any pending field
forces `B16 = BLOCKED_DO_NOT_RUN`.

**Validation actually executed** (project `.venv`, Python 3.14.7, jsonschema 4.26.0): B10 v3 delta audit PASS;
positive v3 instance + negative controls PASS; `vip-c14n-v1` self-tests PASS; identity/join fixture PASS; candidate
structural verification PASS; B10/B11 schemas draft 2020-12 meta-valid; B11 template-vs-schema PASS; B02/B11 YAML
parse PASS; CSV widths PASS (12/25/13/11); `git diff --check` clean; scoped secret scan clean; B04/B17 unchanged.

**Status:** `REPAIRED_PROPOSED`; `B16` remains `BLOCKED_DO_NOT_RUN`; independent review of the exact candidate is
recorded in `REVIEW_RECORD.md` once returned. See `REPAIR_RECEIPT.md` and `NEXT_AUTHORIZATION_PACKET.md`.
