# Gate 0 Wave 2 — contract-owner proposal: schema / producer reconciliation

Status: PROPOSAL ONLY — no schema or WBS file is modified by this branch. Produced by the Wave-2
Gate-0 implementation lane (instance `VIP-G0-MEASURED-DECODER-INTEGRATION`, base
`4144733cc3de04e928bff0c862693474a0a04c11`).

Authority read for this proposal: `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`
(next frontier: "G0 synthetic-container ffprobe/decoder integration and experiment schema
consistency"), `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`, `docs/plans/2026-09-12-gate0-implementation.md` §T08,
`docs/agent-runs/2026-10-25-four-gate-first-wave/gate0-diagnostic-execution.md` §5.

## 1. Observed baseline (measured, not asserted)

Running the checked-in executable synthetic path and validating each of the 13 artifact payloads with
`jsonschema` Draft 2020-12 shows the run is **verifier-green but schema-red**: 8 of 13 artifacts fail
their checked-in schemas while `scripts/verify-gate0.py --foreign-keys --manifest-closure
--artifact-count=13 --synthetic-only` exits 0. The reason is structural: before this branch the
verifier's `--schemas` flag only asserted that the registry lists the 13 artifact files and that each
schema file exists; no code applied JSON Schema to produced payloads. This branch adds
`--schema-payloads` (payload-vs-schema validation) and an integration test so the drift can no longer
be silent; the drift itself is classified below.

Failing artifacts under the current producer: `source_manifest.json`, `split_manifest.json`,
`policy_decisions.jsonl`, `window_sample_manifest.jsonl`, `run_manifest.json`,
`ranked_candidates.jsonl`, `runtime_and_failure_ledger.json`, `metrics.json`.
Passing: `discovery_authorizations.jsonl`, `queries.jsonl`, `gold_events.jsonl`,
`window_judgments.jsonl`; `gate_decision.md` has no machine schema.

## 2. Classification rule

- `(I)` = implementation defect: the approved contract already governs the field/value and the
  producer is wrong ⇒ fixed in `src/gate0/**` with TDD on this branch.
- `(C)` = contract-owner delta: the checked-in schema contradicts the approved contract, or a
  producer change would silently change a frozen identity ⇒ must be decided by the schema/contract
  owner (this document). **Nothing in this section is applied here.**
- `(D)` = owner decision with no clear contract winner (product semantics).

Frozen thresholds are untouched everywhere: `semantic_hit_at_10 20/24`, `paired_lift 5/24`,
`family_hit_at_10 3/6`, 4-second half-open windows, 2 FPS targets, 24 + 8 queries, and the T08 metric
identifiers are preserved exactly.

## 3. In-lane `(I)` fixes applied on this branch

| # | Fix | Files |
|---|-----|-------|
| 1 | `policy_decisions.jsonl` PROCESS `allowed_artifact_types` used artifact filenames instead of record types ⇒ emit record types `window_sample_manifest, ranked_candidate, window_judgment, metrics, gate_decision` | `src/gate0/execution.py` |
| 2 | gold-event uncertainty persisted as exact rational `{start:{numerator,denominator},end:{…}}` instead of being re-injected as float `{lower,upper}` at evaluate time | `src/gate0/labels.py` |
| 3 | semantic label `time_domain` default `NORMALIZED_PTS` → canonical `SEMANTIC_SECONDS`, unknown domain fails closed | `src/gate0/labels.py` |
| 4 | run-manifest `blinding.access_scope` missing ⇒ emit `"T08_only"` | `src/gate0/execution.py` |
| 5 | redundant ledger `timestamp` (canonical identity is `occurred_at`) ⇒ removed | `src/gate0/execution.py` |
| 6 | verifier had no payload-vs-schema check and `--schemas` was existence-only ⇒ add `--schema-payloads` (Draft 2020-12, local `#/` refs only, JSONL per record / JSON per document, exit 30 on failure) | `scripts/verify-gate0.py` |

`(I)` items **not** fixed here because they change a frozen identity or cross an approval boundary
are carried in §4/§5 instead.

## 4. Exact `(C)` deltas (proposed; JSON pointers relative to each schema file)

### D1 — `schemas/gate0/ranked_candidates.json` (candidate interval evidence + representation identity)

- `#/properties/payload/required`: add `"arm_id"`, `"window_id"`.
- `#/properties/payload/properties`: add `arm_id`, `window_id` (`$ref #/$defs/id`) and optional
  `interval_ref` (`$ref #/$defs/id`).
- `#/properties/record_schema_version/const`: `"gate0.ranked_candidate.v1"` → `"gate0.v1"`.
- Authority: spec §3:84 ("query/arm/window/representation"), §3:93-99 (technical windows are
  canonical records in `window_sample_manifest.jsonl`; no duplicated logical record), §9.2 closed
  matrix; `window_judgments.json` already requires `arm_id`, so the asymmetry is a schema omission.

### D2 — `schemas/gate0/window_sample_manifest.json` (typed interval + sampling status records)

- `#/properties/record_type/const` → `{"enum": ["sample_target", "typed_interval"]}`.
- `#/properties/payload` → `{"oneOf": [{"$ref": "#/$defs/sample_target_payload"},
  {"$ref": "#/$defs/typed_interval_payload"}]}` (move the current payload object to
  `$defs/sample_target_payload`).
- Add closed `$defs/typed_interval_payload` required exactly per spec §9.2:321: `interval_id,
  revision_id, stream_index, time_domain, origin, start, end, endpoint_semantics, time_base,
  precision, producer_attempt_id, refinement_eligibility`; optional `mapping_ref`. `origin/start/end/
  time_base` = `$defs/rational`; `endpoint_semantics` const `"HALF_OPEN"`; `time_domain` = canonical
  8-value enum (D4).
- `#/$defs/sample_target_payload/properties`: add optional `stream_index` (integer ≥ 0), `dts_ticks`
  (integer), `frame_index` (integer), `source_frame_identity` (`$ref #/$defs/id`).
- `#/$defs/sample_target_payload/properties/pts_status/enum`: add `"MIXED_TIME_BASE"`,
  `"MISSING_TIE_EVIDENCE"`, `"NO_COVERAGE"`; add `"MISSING"` (producer emits `MISSING_PTS` today —
  see §5).
- Authority: spec §3:93, §9.2:321, §5:147-163; CANONICAL §4:89-99.

### D3 — `schemas/gate0/gold_events.json` reviewer uncertainty (gold-label interval uncertainty)

- `#/properties/payload/properties/uncertainty` →
  ```json
  {"type":"object","additionalProperties":false,"required":["start","end"],
   "properties":{"start":{"$ref":"#/$defs/rational"},"end":{"$ref":"#/$defs/rational"}}}
  ```
  (keep optional; absent = unknown ⇒ evaluation must yield INVALID_PROTOCOL).
- Authority: CANONICAL §2:50-61 (uncertainty = known value | unknown), spec §9.3:349-352 ("explicit
  exact uncertainty `[u_start, u_end]`"), spec §5:147-151 (exact integer rationals, no binary float).

### D4 — `schemas/gate0/gold_events.json` `time_domain` enum

- `#/properties/payload/properties/time_domain/enum` →
  `["SEMANTIC_SECONDS","TECHNICAL_WINDOW","MATCHED_OFFSET","SOURCE_PTS","SOURCE_FRAME",
  "PROXY_TIME","TIMELINE_TIME","RENDERED_OUTPUT"]` (drop `NORMALIZED_PTS`).
- Authority: CANONICAL §4:91-112.

### D5 — `schemas/gate0/run_manifest.json` + `schemas/gate0/runtime_and_failure_ledger.json`
(artifact identity, representation vocabulary, blinding, egress evidence, provenance keys)

- `run_manifest.json#/$defs/envelope/properties/artifact_type` and
  `#/$defs/ref/properties/artifact_type` → enum of the 13 registered filenames; same fix in
  `runtime_and_failure_ledger.json#/$defs/ref/properties/artifact_type`.
  Authority: `src/gate0/contracts/types.py:ARTIFACT_TYPES`, §9.1 envelope rule.
- `run_manifest.json#/$defs/representation/properties`: `pooling` → `["MEAN_TARGET_SLOTS"]`,
  `normalization` → `["L2"]`, `metric` → `["COSINE"]`, `representation_status` →
  `["SUCCEEDED","FAILED","ZERO_VECTOR","NON_FINITE"]`. Authority: enforced
  `contracts/validator.py` line ~293 and `tests/gate0/unit/test_arms.py`; spec §5:176-178.
- `run_manifest.json#/properties/blinding`: add optional `reviewer_ids` (unique array of
  `$ref #/$defs/id`).
- `runtime_and_failure_ledger.json#/$defs/event/properties`: add
  `"decision": {"enum": ["ALLOW","DENY"]}` and
  `"outcome": {"enum": ["BLOCKED","TRANSMITTED","FAILED"]}`, and add both to the `EGRESS_BLOCKED`
  `then.required`. Authority: spec §5:242-244; §9.2's event row is stale and should be synced.
- `run_manifest.json#/properties` additions for authority-traceable provenance currently carried as
  extension projections — decide which become required: `frozen_input`, `frozen_input_digests`,
  `run_decision`, `threshold_digest`, `baseline_digest`, `gold_version_digest`, `query_version`,
  `query_version_digest`, `metrics_digest`, `ranking_digest`, `inventory_digest`,
  `judgments_digest`, `split_digest`, `split_version`, `sample_manifest_digest`,
  `representation_digests`, `model_processor_digest`, `spec_digest`, `label_version`,
  `label_isolation`, `stage_inputs`, `review_input`, `selected_streams`, `corpus_kind`,
  `synthetic_input`, `evidence_class`, `evidence_class_boundary`, `host_sandbox_observation`,
  `sandbox_observation_source`, `replay_comparison`, `media_measurements`, `media_tools`,
  `media_measurement_origin`. Alternative the owner may prefer: trim the producer to a smaller
  authority-required subset instead of widening the schema.
  Authority: spec §3:83, §6:38, §4.

### D6 — `schemas/gate0/source_manifest.json` and `schemas/gate0/split_manifest.json` (file documents)

- Move the current record schema to `$defs/record`; top level becomes a closed document:
  ```json
  {"type":"object","additionalProperties":false,"required":["records"],
   "properties":{"records":{"type":"array","minItems":1,"items":{"$ref":"#/$defs/record"}},
                 "revision_ids":{"type":"array","uniqueItems":true,"items":{"$ref":"#/$defs/id"}}}}
  ```
  (split manifest omits `revision_ids`).
- Authority: the producer writes multi-record documents; each inner record already validates; §9.1
  applies the record envelope to JSONL records and does not define these two file documents.

### D7 — `schemas/gate0/metrics.json` frozen T08 metric identifiers

- `#/$defs/metric/properties/metric_id` currently `$ref #/$defs/id`
  (`^[a-z0-9][a-z0-9_-]{0,127}$`), which cannot express the **frozen** identifiers
  `hit_at_10.metadata`, `hit_at_10.semantic`, `paired_lift.semantic_minus_metadata`,
  `family_hit_at_10.<arm>.<family_id>`, `absent_query_diagnostic.<arm>`.
- Proposal: give `metric_id` its own pattern that permits dots
  (`^[a-z0-9][a-z0-9_.-]{0,127}$`) or an explicit enum of the frozen ids. Do **not** rename the
  producer: `docs/plans/2026-09-12-gate0-implementation.md` §T08 ("T08 metric IDs and formulas are
  fixed") makes these identifiers contract, and `src/gate0/stages/report.py:20-21`,
  `tests/gate0/integration/test_synthetic_end_to_end.py:112-115`, and the T08 goldens all bind to
  them. Renaming would silently change a frozen external identity.

### D8 — spec §9.2 matrix sync (documentation delta)

Update the record matrix rows to match D1–D7: `gold_event` (+ typed interval fields, uncertainty
shape), `sample_target` (+ `stream_index, dts_ticks, frame_index, source_frame_identity` and the named
`pts_status` values), `ranked_candidate` (+ `arm_id, window_id, interval_ref`), failure/control event
(+ egress `decision`/`outcome`). Also resolve the literal contradiction "Fields not listed are
prohibited" against the typed-interval fields `gold_events` already requires.

## 5. Producer-side items the owner may also want routed to `(I)` later

These are real drift but change recorded status values or ids, so they are **not** applied on this
branch to avoid breaking frozen golden rows in the same change:

- `src/gate0/temporal.py`: `coverage_status SUCCEEDED → SELECTED`, `pts_status MISSING_PTS →
  MISSING` (spec §9.3:356-357), and a unique `interval_id` per revision+window instead of the
  constant `"interval_0"` (`temporal.py:93` default; all rows currently share it).
- `src/gate0/execution.py`: drop run-manifest duplicates now canonical elsewhere — `windows`,
  `metric_snapshot`, `target_counts` (authority: §3:83, §3:85, §4).
- `ranked_candidates` producer: after D1 lands, stop re-emitting the interval fields duplicated from
  the sample manifest.

## 6. `(D)` owner decisions

1. **Metadata-arm representation descriptor.** `metadata-floor` emits an opaque
   `representation_id` with no descriptor. Choose: (i) `arm_id` on the ranking record plus an
   explicit arm registry/`representation_kind`, or (ii) optional descriptor. `run_manifest`
   `$defs.representation` already carries the semantic-arm descriptor.
2. **`blinding.access_scope` value.** No authority text names it; this branch emits `"T08_only"` as
   the least-surprising reading of the T08 review-isolation wording. Owner should confirm or rename.
3. **`run_manifest` extension-key promotion.** See D5 last bullet: widen the schema or trim the
   producer.

## 7. What this branch does not claim

- No Gate-0 PASS and no schema change: the run decision remains `NOT_RUN` with
  `GENERATED_MEDIA_NOT_AUTHORIZED_CORPUS` / `SYNTHETIC_FIXTURE_NOT_AUTHORIZED_CORPUS`.
- Generated-media sampling is `MEASURED`; embeddings, labels and reviewers remain
  `SYNTHETIC_FIXTURE`; the real experiment result stays `NOT_OBSERVED`.
- No protected archive, model download, provider call, threshold change, or WBS edit.
