# D8 representation-identity and ranked-candidate schema decision

- **Decision id:** `D8-REPRESENTATION-IDENTITY`
- **Date:** 2026-10-25
- **Authority:** Team Lead acting as contract-owner under the Owner goal
  `VIP-G0-D8-SEMANTIC-IDENTITY-CLOSURE` (2026-10-25), which authorizes the
  remaining Gate-0 D8 contract/semantic-referential-integrity work on PR #173.
- **Status:** `ADOPTED` — narrow field/enum/ownership text only. No frozen
  experiment constant, threshold, metric identity, arm behavior, or evidence
  boundary is changed.
- **Supersedes:** the D1 memo suggestion to add a *required* `revision_id` and a
  pending optional `interval_ref` to `ranked_candidate`
  (`D1-D8-decision-memo.md:119`); the Task-7 review's deferred "D8 field
  placement" item for ranked candidates (`task7-review-disposition.md`).
- **Owner decisions used, not reopened:** Q1=A, Q2=A, Q3=A, D9=B
  (`D1-D8-decision-memo.md:427`).

## 1. Question

Q1=A settled that ranked-candidate identity must carry an explicit `arm_id`
plus *closed representation-kind/registry semantics*, and that a metadata-floor
candidate must never carry a fabricated model/embedding descriptor
(`D1-D8-decision-memo.md:354,427`). The integration-blocker review then required
a tightly-scoped §9.2/contract-owner decision for the exact field placement,
because Q1's option text was illustrative ("e.g.") and because §9.2 is normative:
*"Fields not listed are prohibited"* (`docs/implementation-spec-v1.1.md:304-307`,
ranked-candidate row `:326`).

This record decides, for PR #173:

1. where the closed arm/representation-kind registry lives;
2. whether `representation_id` is required, optional, or prohibited per arm;
3. which §9.2-unlisted ranked-candidate fields are removed;
4. how the cross-artifact validator proves referential integrity without a
   tautology; and
5. the `schemas/gate0/registry.json` required-field inventory correction.

## 2. Authority trace

| Source | Text / consequence |
|---|---|
| Owner Q1=A (`D1-D8-decision-memo.md:354,427`) | Explicit `arm_id`; declare arm registry in `run_manifest`; **allow `representation_id` ABSENT for `metadata_floor`**; never fabricate a model descriptor. |
| Owner Q3=A (`D1-D8-decision-memo.md` §4.5) | Only documented fields; unknown keys rejected; the run_manifest 18-key required set is unchanged. |
| ADR D03 (`docs/architecture/ASTRA_DECISION_REGISTER.md:16`) | `FROZEN_NOW`: exactly one local semantic arm and one transparent metadata baseline. |
| ADR D17 (`ASTRA_DECISION_REGISTER.md:30`) | Space/representation identities are immutable; an index is a projection. |
| CANONICAL_CONTRACTS §6 (`docs/architecture/CANONICAL_CONTRACTS.md:160`) | `representation_id` joins a revision, typed window/sampling manifest, space, generation attempt, and artifact digest — i.e. a representation is model-backed. The metadata baseline is not a representation. |
| Spec §3 (`docs/implementation-spec-v1.1.md:89-99`) | Each record type has one canonical owner; space/representation descriptors are canonical in `run_manifest.json`; *"No logical record is duplicated as an independent object in another file."* |
| Spec §9.2 (`:304-326`) | Normative matrix; unlisted fields prohibited; ID cardinality one-to-one for `_id`. |
| Review F1/F2 (`task7-review-disposition.md`; PR #173 comment 6394265505) | Closed kind/registry semantics, real non-tautological FK, no fictional descriptors, D8 placement decision, duplicate-coordinate reconciliation, registry inventory. |

No authority requires the representation-kind registry to be a *config* key; the
Q1=A option text names `run_manifest` and §3 already names `run_manifest.json` as
the canonical owner of representation descriptors. No authority settles the
exact `representation_id` treatment, so this record makes that narrow
contract-owner determination and preserves the rejected alternatives (§4).

## 3. Decision

### D8-1 — Closed arm registry in `run_manifest` (optional root field)

`run_manifest.json` gains an **optional** root property `arms`:

```json
"arms": [
  {"arm_id": "metadata-floor", "representation_kind": "metadata_floor"},
  {"arm_id": "offline-development-arm", "representation_kind": "embedding"}
]
```

- Array, unique `arm_id`, `additionalProperties: false`, entries require exactly
  `arm_id` (existing opaque-id pattern) and `representation_kind` with the
  closed namespace enum `["metadata_floor","embedding"]`.
- Not added to the 18 required root keys (Q3=A). The cross-artifact validator
  requires the registry whenever `ranked_candidates.jsonl` rows or
  `window_judgments.jsonl` rows exist, so every ranked artifact is still
  provably covered.
- The producer emits both configured arms at `prepare` time (the rank stage
  always scores both D03 arms). The semantic arm id comes from
  `config.model.semantic_arm_id`; it must equal the producer constant, else the
  run fails rather than silently diverging.
- The registry is closed in the sense that every `arm_id` used by a ranked
  candidate or window judgment must resolve exactly once in it, and no
  representation descriptor may exist for an arm whose kind is
  `metadata_floor`.

### D8-2 — Conditional `representation_id`

- `embedding` arm: `representation_id` is **required** and must resolve to
  exactly one `run_manifest.representations` row whose `window_id` equals the
  candidate `window_id` and whose status is `SUCCEEDED`; the referenced
  representation keeps its real model/space/vector provenance.
- `metadata_floor` arm: `representation_id` is **absent** (prohibited). The
  metadata arm gets no representation row and no invented model, space,
  dimension, dtype, or vector field.
- JSON Schema keeps `representation_id` as an optional id-typed property because
  the condition is cross-file; `contracts/validator.py` enforces both
  directions and the foreign key. The behavior is therefore stronger than the
  previous schema, not a relaxation.

### D8-3 — `ranked_candidate` §9.2 matrix amendment (exact field set)

New normative row:

```
| ranked_candidate | candidate_id S, query_id S, arm_id S, window_id S,
representation_id S iff arm representation_kind=embedding (absent for
metadata_floor), score O, score_status E, rank O, tie_key O, coverage_status E,
gold_accessed B |
```

This **removes** from payload and schema the §9.2-unlisted duplicate
coordinates currently emitted at `src/gate0/execution.py:459,525`:
`revision_id`, `start`, `end`, `mapping_ref`, `origin`, `time_base`,
`input_artifact_refs`, plus the unlisted optional `interval_ref`.

Rationale: §9.2 prohibits unlisted fields, and §3 forbids duplicating a logical
record in another file. The technical window is canonical in
`window_sample_manifest.jsonl`; the canonical technical-window interval record
(which carries `revision_id` on `typed_interval`) is in
`window_sample_manifest.jsonl` too, while semantic typed intervals are canonical
in `gold_events.jsonl`; provenance joins use `window_id` /
`representation_id`; artifact provenance is carried by the ranked-candidates
artifact envelope's typed refs, which the validator continues to resolve.

### D8-4 — Semantic candidate identity

The semantic payload currently sets `candidate_id = representation_id`
(`execution.py:509`), which repeats one candidate id across different query
rows and conflates candidate identity with representation identity. The
candidate id becomes `opaque_id("candidate", {"query_id", "arm", "window_id"})`
for both arms, matching the metadata derivation. The validator enforces
one-to-one `candidate_id` uniqueness. Metrics/thresholds are unaffected because
candidate identity is not a metric input; `rank`, `tie_key`, `score`,
`query_id`, `arm_id`, and `window_id` are unchanged.

### D8-5 — Validator becomes a real cross-artifact check

Replace the tautology `if rep.get("representation_id") in ranked_ids or reps:`
(`src/gate0/contracts/validator.py:292`) with unconditional checks:

- closed arm registry resolution for every ranked candidate and window judgment;
- per-kind `representation_id` presence/absence and exact resolution by
  `representation_id` + `window_id`;
- representation-id uniqueness and existing target-slot/pooling/sampling-digest
  checks applied to every representation row;
- tombstone-consumption check moved to the ranked-candidates artifact
  envelope's typed refs (the removed per-row refs are no longer needed);
- ranked `candidate_id` one-to-one uniqueness.

### D8-6 — Registry inventory

`schemas/gate0/registry.json` `required_payload_fields` is synchronized to each
payload schema's actual required set (ranked candidates loses
`representation_id`), and a Gate-0 test enforces inventory equality for all 13
artifacts so the registry cannot silently go stale again.

### D8-7 — `model_identity` is required on emitted representation records

§9.2 `:325` marks `model_identity` optional while
`schemas/gate0/run_manifest.json#/$defs/representation/required` already requires
it. The schema is correct: after D8-2 every emitted representation record is an
`embedding` record, and CANONICAL_CONTRACTS §6 (`:160`) makes a representation a
model-backed join of model identity, space, window, sampling manifest, attempt,
and digest. The matrix row becomes `model_identity S R`. A `metadata_floor` arm
has no representation record at all (D8-1/D8-2), so no record needs an empty
model identity. This is matrix text only; no producer or schema change.

### D8-8 — Matrix synchronization scope for the remaining D8 discrepancies

Under the same authority, the contract-owner dispositions in the companion
inventory (`D8-field-inventory.md` §2/§4) are adopted as **narrow field/enum/
ownership text** amendments: matrix completion for fields the frozen §5/§7 prose
already mandates and the producer already emits (`sample_target` source-native
identity evidence, ledger `EGRESS_BLOCKED` fields, `attempt.
tool_environment_digest`, representation status/vector fields, discovery
authorization `policy_decision_id` under the v1.1.1 erratum, `metric_id`
grammar, `reason`/`precision` as strings), record-type→owner bindings, the
`records[]` document shape and the definition of "record", the uppercase
serialization rule, the optional-projection status of documented `run_manifest`
root keys, and the optional closed `arms` property from D8-1.

This does **not** authorize implementing the remaining open record-shape work.
`relation` emission, the `typed_interval` producer, the `gold_events` union
split, and removal of the `run_manifest.windows` projection stay open
implementation deltas (existing plan rows D2/D3); D8 text must not claim they
are materialized. Where the current schema is knowingly narrower than the
amended matrix (merged `gold_event`, absent `relation`), the gap is recorded in
the D8 closure report and remains an outstanding blocker, not a contract
relaxation.

### D8-9 — Failed-vector status rows remain conforming candidates (round-2 review F1)

The independent review of the frozen candidate (`D8-independent-review.md`, F1)
found that D8-2's "representation must be `SUCCEEDED`" wording, as implemented
unconditionally in `src/gate0/contracts/validator.py`, rejects rows the frozen
contract itself requires. `rank_candidates` (`src/gate0/ranking.py:88-90`)
emits a status row for every failed representation: `score` and `rank` null,
`score_status` equal to the representation status, `coverage_status = FAILED`.
The semantic producer (`src/gate0/execution.py:505-524`) attaches the real
`representation_id` to that row. `docs/implementation-spec-v1.1.md` §5 (:188)
requires exactly these rows ("Non-finite/zero vectors remain status rows without
a primary rank or score"), and `schemas/gate0/run_manifest.json` already admits
`FAILED`, `ZERO_VECTOR`, and `NON_FINITE` representation statuses.

Adjudication (narrow reading, no new field): option (a) — keep the representation
FK for every embedding-arm row, including status rows, and gate the
`SUCCEEDED` requirement on the candidate being a primary scored row
(`score_status == "FINITE"`). Option (b) (failed rows omit `representation_id`)
is rejected because it would delete the only cross-artifact join for the rows
§5 requires and would contradict D8-2's FK guarantee.

Required alignment, implemented as one round-2 patch:

- Validator: `representation_status == SUCCEEDED` is required only when the
  candidate `score_status == "FINITE"`; non-FINITE status rows may reference a
  non-SUCCEEDED representation. `representation_id` remains required and
  window-matched for every embedding-arm row. All other D8-5 checks unchanged.
- Spec §9.2: representation vocabulary includes `FAILED` (already in the schema
  and producer); footnote † states the FINITE/SUCCEEDED rule and the status-row
  allowance.
- Tests: a status row with a FAILED representation validates; a FINITE row with
  a FAILED representation still fails; a producer-path test covers
  `rank_candidates` emitting the status row.

Review F2 (no ranked/judgment `window_id` FK to `window_sample_manifest`; D2
residual), F3 (registry closes arm kinds but not "at least one row per declared
kind"), and F4 (pre-existing `scripts/verify-gate0.py` `--schema-payloads` /
`--manifest-closure` dispatch gaps) are recorded as open, non-blocking items in
the D8 closure report; they do not authorize new contract semantics here.
Review F5/F6 are documentation corrections in the closure/report.

Because this changes the candidate after the ACCEPT_WITH_FINDINGS review, the
round-2 candidate requires a fresh fingerprint, a delta independent review, and
re-run generated-media 13/13 / full-suite / negative-provenance verification
before commit. Non-claims remain those of §6.

## 4. Alternatives considered and rejected

| # | Alternative | Why rejected |
|---|---|---|
| A | Per-candidate required `representation_kind` + JSON-Schema `if/then` conditional; registry optional/derived | Adds a §9.2-unlisted field to every candidate, duplicates the registry fact per row, and still needs a closed arm registry for `arm_id`; no stronger guarantee once the validator owns the cross-file join. Wider than necessary. |
| B | Register a synthetic metadata-floor "representation" row | Would have to invent model identity, dimension, dtype, normalization, metric, and vector digest, directly violating Q1=A, ADR D03/D17, and CANONICAL §6. |
| C | Keep a sentinel `representation_id` without a registry/representation record (status quo) | Retains exactly the missing-FK defect the review blocked; still ambiguous between metadata floor and failed embedding. |
| D | Keep `revision_id`/coordinates on the candidate (D1 memo proposal) | Violates the normative §9.2 prohibition and §3 duplication. `window_id`/`representation_id` are the contract-canonical joins; revision is recoverable through the canonical window/interval records. |
| E | Put the arm registry in `config/gate0/default.json` | Q3=A does not authorize a new config key; the config schema is closed; `run_manifest` is the evidence artifact and the Q1=A option text names it. A run's evidence must carry the registry. |
| F | Hardcode arm ids into the ranked-candidate JSON Schema conditional | Bakes run configuration into a shared schema and still cannot validate the representation record across files; rejected in favour of the registry + validator. |

## 5. Consequences and required updates

- `schemas/gate0/run_manifest.json`: add optional closed `arms`; no change to
  the 18 required keys.
- `schemas/gate0/ranked_candidates.json`: drop `representation_id` from
  required; delete the unlisted duplicate properties; document the conditional
  in the description.
- `src/gate0/execution.py`: emit `arms`; stop synthesizing the metadata
  `representation_id`; stop emitting duplicate coordinates; fix semantic
  `candidate_id`; keep ranking order, tie keys, vectors, and thresholds
  byte-identical otherwise.
- `src/gate0/contracts/validator.py`: real FK/kind/identity checks as §D8-5.
- `schemas/gate0/registry.json` + consistency test: §D8-6.
- `docs/implementation-spec-v1.1.md` §9.2: ranked-candidate row as §D8-3 and a
  registry note; §9.1/§3/§5/§7 reconciliation for source/sample/ledger field
  placement is handled by the companion D8 field inventory under the same
  authorization (no new semantics).
- Tests: RED/GREEN TDD, including negative provenance cases for unknown arm,
  missing/extra representation_id, unresolved representation, window mismatch,
  duplicate arm, duplicate candidate id, and tombstoned consumption.

## 6. Non-claims

This decision and its patch are synthetic/local evidence only. They do not
constitute Gate-0 PASS, do not authorize real-archive execution, authentic
models, provider calls, or Gate promotion, and preserve report exit `20`,
`NOT_RUN`, and `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS`. The generated-media
13/13 evidence proves schema/FK closure, not a real experiment.
