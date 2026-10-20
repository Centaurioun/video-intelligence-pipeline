# ROOT D — Gate 1 Repair: Exact Docs-Only Grant Request

> **Status update (r3):** this grant was **received**; the authorized documentation-repair candidate was prepared
> under the exact write scope. This file is preserved as the request record, not as an outstanding request.

**Run:** `run-20261020-root-d-gate1-prep-repair`
**Base:** canonical `main` = `origin/main` = `bae340ae6588ee4a873aab6c61c90033cfc5f811`; execution branch
`root-d/gate1-representation-benchmark-20261020` @ `8e264ab8f9ceb74f6bd0e2e572f85c3a0abccda9`
**Request:** one exact Owner authorization to apply the `BQ` repair register to
`docs/benchmarks/siglip-three-way/**` — documentation only, no execution.

---

## 1. Why a grant is required (and why nothing was written)

`docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md:271-273` — *"Reversible benchmark preparation may be
planned only when separately authorized."* No grant record covering `docs/benchmarks/siglip-three-way/**` exists in
`.orchestration/`, `docs/decisions/` or `docs/project/` (verified by `git grep` on canonical `main`), and the
`ADR-0002` preparation permission (`docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md:14-25`)
covers *creating* artifacts inside the completed preparation project, not amending merged `FROZEN_DECISION`
benchmark artifacts.

**Therefore this run wrote no benchmark file.** The complete repair design, its validation, and this grant request
are prepared instead. The Goal's fallback ("prepare the complete narrow grant and stop that write") is what was
executed.

---

## 2. Exact binding fields requested

| Field | Required value |
| --- | --- |
| Grant ID / record path | new owner-recorded authority file |
| Task ID | `G1-PREP-REPAIR-01` |
| Accepted design | this run's `BQ_DISPOSITION_REGISTER.json` (sha256 recorded in the repair receipt) + `REPAIR_GRANT_REQUEST.md` |
| Base | exact `BASE_SHA` (successor of `bae340ae6…`) |
| Branch / worktree | isolated `root-d/...` branch and worktree; no canonical `main` write |
| Allowed paths | `docs/benchmarks/siglip-three-way/**` only (16 modifications + 3 additions; `B04` template and `B17` columns frozen, §3) |
| Forbidden paths | all `src/**`, `schemas/**`, `tests/**`, `scripts/**`, `docs/migrations/**`, `docs/decisions/**`, `docs/project/**`, `.orchestration/**`, admin refs, canonical `main` |
| Allowed operations | documentation edits; local Markdown/YAML/JSON/CSV validation; stdlib-only digest self-tests |
| Forbidden operations | any execution; model/tokenizer/processor/checkpoint access or download; inference/MPS; network/provider/cloud; real or protected media; benchmark run; winner selection; Gate promotion; PR publication |
| Package-state rule | `B16` must remain `BLOCKED_DO_NOT_RUN`; no `FROZEN_AND_READY_FOR_AUTHORIZED_EXECUTION` may be claimed |
| Independent review | required on the exact candidate tree before the repaired package is called `REPAIRED_PROPOSED` |
| Expiry / supersession | expires when `main` moves past the bound base or a successor grant supersedes it |

---

## 3. Exact proposed changed-path manifest

**Modify (16):** `B00`, `B01`, `B02`, `B03`, `B05`, `B06`, `B07`, `B08`, `B09`, `B10`, `B11`, `B12`, `B13`, `B14`,
`B15`, `B16`.
**Add (3):** `B17a_frame-extraction-manifest-template.csv` (frame identity sibling; keeps `B17` columns stable),
`B18_DIGEST_CANONICALIZATION.md` (digest/canonicalization contract), `B11_run-manifest.schema.json` (machine-readable
schema so `B15 D07` stops validating a schema-less template).
**Unchanged:** `B17_sample-plan-template.csv` (columns frozen; only row values may be populated under a later corpus
freeze) and `B04_query-set-template.csv` (template only; adequacy/balance enforced in `B03` + `B16` §J).
**Nothing outside `docs/benchmarks/siglip-three-way/**` may change.**

---

## 4. Required content of the repair (from the register)

Every `BQ` disposition in `BQ_DISPOSITION_REGISTER.json` must be applied, with the single predicate-ID allocation
table in that register used verbatim (workers' competing IDs were reconciled by the Lead):

- `B16` gains **§J J01–J12** (adequacy, balance, disjointness, denominator/band freeze), **§K K01–K03** (deferred
  post-annotation freeze), and the `B08`, `B09`, `B10`, `C07`, `C08`, `D08`, `D09`, `E08`, `E09`, `F02`, `F09`, `F10`,
  `G08`–`G12`, `H08`–`H13` predicates.
- `B15` rewrites `C07`, keeps `C08` unchanged, and adds `C10`, `C11`, `C12`, `D11`, `D12`, `E09`, `E10`, `E11` (plus the `E06` strengthening).
- `B10` moves to schema **v3** with the re-bound required field set; the **v2 pins** (`B10:3,33`, `B09:249,260`, `B11:25,124`, `B16 H02`) are reconciled in the same patch.
- Identity: `sample_id` canonical; `hit_id == query_id + ":" + sample_id` (derived alias); `selected_stream` and
  `source_revision_or_digest` in result/judgment rows; cross-arm `sample_identity_table_digest`.
- Judgment join: pool depth = retrieval depth = 20; `JUDGED | NOT_JUDGABLE` only; no imputation; conflicting
  effective grades are `AUDIT_BLOCKED`.
- Frame identity: frozen extractor/stream/seek/pixel contract at **canonical decoded frame** level; per-arm
  preprocessing stays in each arm's `image_preprocessing_digest`.
- Metrics: primary hierarchy `{Success@5, nDCG@10}`; the nDCG estimator is **`OWNER_DECISION_PENDING`** — the
  single-estimator `J_q_v1` design is the recommended option, not an accepted requirement; mode is descriptive
  (histogram) and no aggregate may mix estimators.
- Digests: `sha256` + `vip-c14n-v1` (domain-separated, no floats, canonical JSON, projection rules).
- Envelope: fail-closed `ENVELOPE_EQUAL`; mismatch voids cost-based selection only.
- Freeze: `B16` receipt extended 1:1 to `B01`–`B13` with a mapping table; `B16` decision stays
  `BLOCKED_DO_NOT_RUN`.

---

## 5. Owner decisions required (all 32 register items)

The authoritative list is the register's `owner_decisions` (32 rows: **17 grounded, 15 `NO_ACCEPTED_BASELINE`**).
**Nothing is frozen by this packet.** If the Owner defers any row, the document must record
`OWNER_DECISION_PENDING` for that field rather than a silently chosen value.

| # | Register / decision ID | Decision | Status | Grounding / rationale |
| --- | --- | --- | --- | --- |
| 1 | BQ-01 / A1 | 3600 s floor / 36000 s target + feasibility recording | GROUNDED | 01-gates.md:45; 12-adversarial-critic.md:404 |
| 2 | BQ-01 / A4 | 8 samples per source | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE (derived) |
| 3 | BQ-01 / A5 | 25% max source share | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | derived from B01:189-195 — NO_ACCEPTED_BASELINE (derived value; not accepted) |
| 4 | BQ-01 / A6 | 80 floor / 240-480 target total samples | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | derived — NO_ACCEPTED_BASELINE (derived value; not accepted) |
| 5 | BQ-01 / A7 | 20 minimum queries | GROUNDED | 12-adversarial-critic.md:420,438 |
| 6 | BQ-01 / A9 | adopt stratum/balance minima; note TR>=10 coarsens Turkish guardrail to 0.10 | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | B03; partially NO_ACCEPTED_BASELINE |
| 7 | BQ-01 / J | adopt B16 J01-J12 | GROUNDED | derived from B01-B13 |
| 8 | BQ-02 / D1 | accept derived hit_id alias | GROUNDED | derived; B04/B17 ID grammars exclude ':' |
| 9 | BQ-02 / D2 | canonical-decoded-frame equality, not model-input equality | GROUNDED | 10_TARGET_MODEL_PROFILE_DESIGN.md:119-123 |
| 10 | BQ-02 / D3 | every retrieved hit must be judged (pool depth = retrieval depth 20); NOT_JUDGABLE excluded from N_common, never imputed 0 | GROUNDED | B09:108-125; B10 rank max 20; B05:149 re-scoped |
| 11 | BQ-02 / D5 | authorize B10 v2->v3 bump + reconcile all v2 pins (B10:3,33; B09:249,260; B11:25,124; B16 H02) | GROUNDED | B09:42 |
| 12 | BQ-02 / N1 | frame_pixel_digest = SHA-256 over raw RGB24 at frozen canonical width/height | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE |
| 13 | BQ-02 / N2 | selected_stream value domain (frozen selector string) | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE |
| 14 | BQ-02 / N3 | source_revision_or_digest must be a real hash at freeze | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE; B17:2/B02:52 template today |
| 15 | BQ-03 / H1 | adopt 20%/2-source held-out floor + duplicate-group non-straddle ban | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE; derived from source-disjoint gate requirement |
| 16 | BQ-04 / O1 | adopt envelope field set in B13/B12 | GROUNDED | 01-gates.md:45 requires a chosen provisional operating envelope |
| 17 | BQ-05 / E1 | adopt ITT primary + COMPLETE_CASE secondary + THREE_ARM_FULL default | GROUNDED | B07:248-258; 01-gates.md:45 |
| 18 | BQ-05 / E2 | coverage floor forcing QUALITY_CONFLICTED (proposed 95%) | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE |
| 19 | BQ-06 / G1 | adopt judgment_set_digest naming/computation rule | GROUNDED | B10:22 already requires judgment_set_digest (line 21 is query_set_digest) |
| 20 | BQ-07 / DG1 | adopt sha256 + vip-c14n-v1 + domain table + no-float rule + projection rules | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE for the algorithm choice; required for reproducible equality |
| 21 | BQ-08 / V1 | adopt fail-closed equal-envelope gate; mismatch voids cost-based selection only | GROUNDED | 01-gates.md:45; B13:104-107 |
| 22 | BQ-08 / V2 | envelope strictness: is exact machine_identifier/OS-build equality required, or an allowed pairing rule? | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE |
| 23 | BQ-09 / F1 | adopt canonical-frame digest + B17a sibling artifact | GROUNDED | 15_SEMANTIC_SPACE_INDEX_STRATEGY.md:97; differing arm input geometry |
| 24 | BQ-09 / NF1 | frame digest bytes + canonical resolution cap | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE |
| 25 | BQ-10 / I1 | adopt true-only + ledgered exclusion rule | GROUNDED | derived from equal-input requirement |
| 26 | BQ-11 / M1 | primary nDCG estimator choice: single-estimator J_q_v1 over all frozen queries (design recommendation) vs per-mode weighted means - OWNER MUST CHOOSE | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE for the choice; both estimators grounded in B07/B09 |
| 27 | BQ-12 / B1 | adopt quantified guardrail formulas (D3/stability derived) | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | B13:53-57,220; NO_ACCEPTED_BASELINE for D3/stability |
| 28 | BQ-12 / B2 | 2-hour index-build fallback trigger (B08:66) quantification | `NO_ACCEPTED_BASELINE` — OWNER MUST CHOOSE | NO_ACCEPTED_BASELINE |
| 29 | BQ-13 / BID1 | adopt complete identity binding set + ordering | GROUNDED | B10/B11/B15 already require most; B09 is the gap |
| 30 | BQ-14 / R1 | adopt added reporting fields | GROUNDED | B07:274-286; B08 measurement sections |
| 31 | BQ-15 / T1 | adopt 1:1 B16 extension + mapping table | GROUNDED | B16 purpose; B08/B13 freeze requirements |
| 32 | BQ-16 / X1 | adopt minor consistency fixes | GROUNDED | internal consistency; no numeric decision |

Note on nDCG (row `BQ-11 / M1`): single-estimator `J_q_v1` is the **Lead's recommended option**, not an accepted
requirement; the Owner must choose it or per-mode weighted means before the primary metric is frozen.

---

## 6. Validation to run after the grant (deterministic, local, non-executing)

1. **Document consistency:** every `BQ`/predicate ID referenced exactly once; no duplicate `Summarize` block; no
   dangling `B##_…` cross-references; `B16`↔`B01–B13` mapping has no unmapped item.
2. **JSON contracts:** `B10` v3 meta-validates as JSON Schema draft 2020-12; a synthetic instance validates;
   negative tests reject `VIP_V2_SO400M` at 768 and `VIP_V2_BASE` at 1152; `B11_run-manifest.schema.json` validates
   the `B11` template instance.
3. **CSV contracts:** `B04/B06/B17` header column counts consistent; a synthetic `B06` row joins exactly one `B17`
   row via `(query_id, sample_id)`; `hit_id` alias verified; zero unjoined retrieved hits in the fixture.
4. **Digest contracts:** `vip-c14n-v1` self-tests — insertion-order independence, domain separation, float
   rejection, non-string-key rejection, 6-decimal string rule, Markdown projection normalization, CSV projection
   ordering.
5. **No-execution assertion:** no model/media/network; `B16` decision remains `BLOCKED_DO_NOT_RUN`.

Lead pre-validated items 2 and 4 against a prototype during this run (see the register's `lead_validation`); the
prototype lives outside the repository and is not a deliverable.

---

## 7. Outputs the grant must produce

1. Repaired `B00`–`B17` + `B17a` + `B18` + `B11_run-manifest.schema.json`.
2. A repair receipt under `docs/agent-runs/` listing every `BQ` disposition, the decision table outcome (approved /
   amended / deferred), validation command outputs, and the `B16` mapping table.
3. Package state label `REPAIRED_PROPOSED` with `NOT_AUTHORIZED_FOR_EXECUTION`; `B16` remains
   `BLOCKED_DO_NOT_RUN`.
4. Independent-review disposition of the exact candidate tree.

---

## 8. Next Gate-1 synthetic implementation grant (needed after this repair)

The repair does **not** unblock implementation. The next required grant remains the model-free three-arm
protocol slice (prior packet: `docs/agent-runs/run-20261020-root-d-gate1-frontier/OWNER_DECISION_PACKET.md`,
Option B). It additionally requires:

- this repair as the design input (schema v3, identity model, digest spec; the nDCG estimator remains an
  Owner decision and is not part of the synthetic slice's acceptance claim);
- a **source-authorization normalization amendment** plus a registered root/slot with a validated task packet and
  positive current witness — today `SOURCE-AUTH current-write-root=NONE`, so any new `src/gate1/**` file would be
  `UNAUTHORIZED`;
- exact allowed paths (`src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**`, `scripts/verify-gate1.py`,
  `requirements/gate1.lock`), TDD RED→GREEN evidence, determinism/rebuildability, 10-artifact closure integrity;
- the same hard-stop exclusions: no model/tokenizer/processor/checkpoint, no inference/MPS, no network/provider,
  no media, no benchmark winner, no Gate promotion, no canonical-`main` write.

---

## 9. Explicit non-authorizations

This request grants nothing. It does not authorize source, tests, schemas, migrations, canonical `main`, PRs, Gate
promotion, model/media/provider activity, or authentic V2 Base validation. The hard stop before authentic V2 Base
validation remains in force.
