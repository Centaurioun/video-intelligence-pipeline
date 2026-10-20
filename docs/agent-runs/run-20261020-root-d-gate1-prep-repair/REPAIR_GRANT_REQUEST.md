# ROOT D — Gate 1 Repair: Exact Docs-Only Grant Request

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
- `B15` gains/rewrites `C07`, `C07b`, `C08`, `C10`, `D11`, `D12`, `E06`, `E09`, `E10`, `E11`.
- `B10` moves to schema **v3** with the re-bound required field set; the three v2 pins
  (`B10:3,33`, `B09:249,260`, `B11:25,124`, `B16 H02`) are reconciled in the same patch.
- Identity: `sample_id` canonical; `hit_id == query_id + ":" + sample_id` (derived alias); `selected_stream` and
  `source_revision_or_digest` in result/judgment rows; cross-arm `sample_identity_table_digest`.
- Judgment join: pool depth = retrieval depth = 20; `JUDGED | NOT_JUDGABLE` only; no imputation; conflicting
  effective grades are `AUDIT_BLOCKED`.
- Frame identity: frozen extractor/stream/seek/pixel contract at **canonical decoded frame** level; per-arm
  preprocessing stays in each arm's `image_preprocessing_digest`.
- Metrics: single-estimator primary `nDCG@10` (`J_q_v1`) over all frozen queries; mode descriptive (histogram);
  `Success@5` + `nDCG@10` primary hierarchy.
- Digests: `sha256` + `vip-c14n-v1` (domain-separated, no floats, canonical JSON, projection rules).
- Envelope: fail-closed `ENVELOPE_EQUAL`; mismatch voids cost-based selection only.
- Freeze: `B16` receipt extended 1:1 to `B01`–`B13` with a mapping table; `B16` decision stays
  `BLOCKED_DO_NOT_RUN`.

---

## 5. Owner decisions that must accompany the grant

### 5.1 Grounded decisions (accepted-source rationale exists)

| ID | Decision | Grounding |
| --- | --- | --- |
| A1/A2 | 3 600 s duration floor, 36 000 s target, recorded feasibility reduction | `01-gates.md:45`; `12-adversarial-critic.md:404` |
| A3 | ≥10 source videos | `B01:15` + `B00:83` |
| A7 | ≥20 queries | `12-adversarial-critic.md:420,438` |
| A8 | ≥10 unique `analysis_cluster_id` | derived from query pairing |
| D1 | `hit_id` derived alias | derived; ID grammars exclude `:` |
| D2 | canonical-frame (not model-input) equality | `10_TARGET_MODEL_PROFILE_DESIGN.md:119-123` |
| D3 | no-imputation / every retrieved hit judged | `B09:108-125`; `B10` rank max 20; `B05:149` rescope |
| D5 | `B10` v2→v3 bump | `B09:42` substantive-change rule |
| E1 | ITT primary + COMPLETE_CASE secondary + `THREE_ARM_FULL` | `B07:248-258`; `01-gates.md:45` |
| G1 | `judgment_set_digest` name/computation | `B10:21` already requires it |
| I1 | `include_in_all_arms` true-only + ledgered exclusion | derived equal-input requirement |
| M1 | single-estimator `J_q_v1` primary nDCG | `B07:103-130`; `B09:121-125` |
| T1 | 1:1 `B16` receipt + mapping table | `B16` purpose; `B08`/`B13` freeze requirements |
| V1 | fail-closed envelope voids cost selection only | `01-gates.md:45`; `B13:104-107` |
| B1 | quantified guardrail formulas | `B13:53-57,220` |
| O1 | provisional operating envelope field set | `01-gates.md:45` |
| X1 | minor consistency fixes | no numeric decision |

### 5.2 `NO_ACCEPTED_BASELINE — OWNER DECISION REQUIRED`

| ID | Decision | Proposed value (not frozen) |
| --- | --- | --- |
| A4 | samples per source | 8 |
| A5 | max single-source share | 25 % |
| A6 | total sample floor/target | 80 / 240–480 |
| A9 | stratum minima/maxima | TR≥10, EN≥10, category≥2, D3≥3, category≤25 %, Q9+Q10≤30 %, tier≤60 %, language 40–60 % |
| H1 | held-out floor | ≥20 % samples and ≥2 sources; duplicate-group non-straddle |
| E2 | coverage floor forcing conflict | 95 % |
| M1b | nDCG estimator choice | homogeneous `J_q_v1` (recommended) vs per-mode weighted |
| B2 | index-build fallback trigger | 2 h |
| DG1 | digest algorithm/canonicalization | sha256 + `vip-c14n-v1` |
| NF1/N1 | frame digest bytes + canonical resolution cap | raw RGB24 at frozen canonical width/height |
| N2 | `selected_stream` value domain | frozen selector string |
| N3 | `source_revision_or_digest` at freeze | real hash required |
| V2 | envelope strictness / allowed host pairing | exact equality unless owner declares a pairing rule |
| B1b | "material"/"severe" guardrail wording | quantified against frozen bands |

**Rule:** if the Owner defers any 5.2 item, the document must record `OWNER_DECISION_PENDING` for that field — never
a silently chosen number. No sample size or threshold is frozen by this packet.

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

- this repair as the accepted design input (schema v3, `J_q_v1` metrics, identity model, digest spec);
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
