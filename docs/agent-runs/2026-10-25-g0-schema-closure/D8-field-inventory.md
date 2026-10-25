# D8 field inventory and matrix-synchronization dispositions

Lane: `d8-analyst` (read-only analyst). Base: `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2`
(branch `implementation/g0-schema-media-closure-20261025`, PR #173). Worktree:
`.worktrees/g0-schema-media-closure-20261025`.

Purpose: give the D8 docs writer a decision-grade inventory of what the spec §9.2
matrix says, what the closed schemas enforce, and what the producer actually
writes, then resolve every D8 target discrepancy with the narrowest disposition.
This memo **decides nothing by itself**; it records dispositions derivable from
existing authority and isolates the few items that need a Lead decision record
(`D8-representation-identity-decision.md`).

## 0. Method, evidence class, and non-claims

- Every claim below is from a targeted read or command in this worktree. Commands
  actually run: `python3`/`PYTHONPATH=src ../../.venv-gate0/bin/python` schema
  dumps and registry↔schema comparison; static AST/regex extraction of
  `run_manifest` root keys; `Draft202012Validator` against
  `tests/gate0/fixtures/semantic-closure/`; `grep`/`sed` reads listed per claim.
- `NOT_OBSERVED` marks absent evidence. `VERIFIED` is used **only** where a
  command was run and its output is quoted.
- Nothing here reopens Owner Q1=A, Q2=A, Q3=A or D9=B
  (`docs/agent-runs/2026-10-25-g0-schema-closure/D1-D8-decision-memo.md:425-430`).
- State is pinned to the snapshots in §0.1 (S1 clean PR head, S2 dirty working
  tree with the in-flight D8 lane). The memo's `a2e9886e0`/`6ef7d11b1`
  observations are historical and are re-checked at S1 before being used.
- Important existing finding reproduced: `tests/gate0/fixtures/semantic-closure/`
  was a **stale pre-envelope fixture set** at S1 (flat records, `sample_id`/`event_id`/
  `value` keys) failing the then-current 13 schemas on every JSON artifact
  (`source_manifest.json` 1 error, `discovery_authorizations.jsonl` 6,
  `policy_decisions.jsonl` 12, `split_manifest.json` 2, `queries.jsonl` 6,
  `gold_events.jsonl` 6, `window_judgments.jsonl` 6, `window_sample_manifest.jsonl`
  12, `run_manifest.json` 50, `ranked_candidates.jsonl` 6,
  `runtime_and_failure_ledger.json` 1, `metrics.json` 3). It is **not** producer
  output and must not be cited as evidence about producer behavior.

### 0.1 Snapshot provenance (read this before using line numbers)

Two snapshot states are mixed in this memo, deliberately and labelled:

- **S1 — PR head, clean:** `7b0a49a4ff493a2dda5f9a7d521125c76776c4f2`, observed
  before any concurrent edits. §1 and §2 line numbers for
  `src/gate0/execution.py` and `src/gate0/contracts/validator.py` are **S1**
  numbers unless tagged otherwise.
- **S2 — S1 + the in-flight D8 implementation lane (dirty working tree):**
  observed while writing this memo. `git status --porcelain` showed modified
  `schemas/gate0/{ranked_candidates,run_manifest,registry}.json`,
  `src/gate0/{contracts/validator,execution}.py`,
  `tests/gate0/{unit/test_ranking,unit/test_schema_ranked_candidates,unit/test_schema_run_manifest,unit/test_schemas}.py`,
  three `tests/gate0/fixtures/semantic-closure/*` files, plus untracked
  `docs/agent-runs/2026-10-25-g0-schema-closure/D8-representation-identity-decision.md`.
  That decision record is **`ADOPTED`** by the Lead as contract-owner and
  supersedes several pre-decision dispositions in §2 (reconciled in §6).

S1→S2 line drift in `src/gate0/execution.py` (function names are stable; use them
to relocate): `_sample_records` 299, `_window_evidence` 326 (unchanged);
`_metadata_rankings` 421, `_semantic_rankings` 463 (was 467),
`_append_stage` 557 (was 565), `_arm_registry` 593 (new), `_stage_prepare` 609
(was 601), `_decision` 679 (was 666), `_stage_inventory` 690 (was 677),
`_stage_split` 752 (was 739), `_stage_label` 768 (was 755), `_stage_preflight`
785 (was 772), `_stage_extract` 818 (was 805), `_stage_embed` 837 (was 824),
`_stage_rank` 868 (was 855), `_stage_evaluate` 904 (was 893), `_stage_report`
1020 (was 996), `_publish_artifact_envelopes` 1101 (was 1077).
In S2 the ranked-candidate payload no longer contains the duplicate coordinates
(decision §D8-3), so S1 citations at `execution.py:459`/`:525` describe the
**pre-decision** producer only.

## 1. Per-artifact inventory (13 artifacts, 17 record types)

Legend: `R` required / `O` optional as marked in the §9.2 matrix. "Schema optional"
lists schema properties beyond the required set. "Wrapper" = container shape;
every JSONL record and every `records[]` item carries the 5-field record envelope
(`record_id`, `record_type`, `record_schema_version`, `record_digest`, `payload`).
§9.2 rows: `docs/implementation-spec-v1.1.md:311-329` (header `:311`, normative
sentence `:306-307`, enum rule `:331-335`).

| # | Artifact / record type | §9.2 matrix row (line) | Matrix fields R/O | Schema payload required (`schemas/gate0/*`) | Schema optional beyond matrix | Producer actually emits (file:line) | Wrapper |
|---|---|---|---|---|---|---|---|
| 1 | `source_manifest.json` — `occurrence_revision` | `:313` | occurrence_id S R, revision_id S R, content_id S R, locator S R, custody O, byte_count I R, digest_algorithm S R, content_digest S R, stream_refs A R, probe_ref S R, discovery_authorization_id S R, source_status E R, relation_ids A R | 12 = all non-custody matrix fields (`source_manifest.json#/$defs/record/payload`) | `custody` | `src/gate0/inventory.py:105` payload literal; record built `src/gate0/inventory.py:52-56`, `:106` | JSON **document** `{"records":[…],"revision_ids":[…]}` (`src/gate0/stages/inventory.py:25`); schema root required `["records"]`, `revision_ids` optional |
| 1b | `source_manifest.json` — `relation` | `:316` | relation_id S R, left_revision_id S R, right_revision_id S R, relation_kind E R, method S R, confidence O, uncertainty O, producer_attempt_id S R, review_status E R, relation_component_id S R, relation_inventory_digest S R | **none** — `record_type` is `const "occurrence_revision"` (`schemas/gate0/source_manifest.json#/$defs/record`) | — | **not emitted anywhere** (`grep relation` in `src/gate0` finds only `relation_ids` pass-through `src/gate0/inventory.py:21,105` and split-component math `src/gate0/split.py:10-78`) | n/a |
| 2 | `discovery_authorizations.jsonl` — `discovery_authorization` | `:314` | discovery_authorization_id S R, occurrence_scope A R, locator_scope A R, authority S R, custody O, purpose S R, operations E[] R, expires_at S R, decision E R, decision_digest S R | 10 = matrix non-O **plus** `policy_decision_id` (`schemas/gate0/discovery_authorizations.json#/properties/payload`) | `custody` | `src/gate0/inventory.py:107` (auth_payload), `:111` sorted JSONL | JSONL record envelope |
| 3 | `policy_decisions.jsonl` — `policy_decision` | `:315` | policy_decision_id S R, revision_scope A R, purpose S R, sensitivity_consent E R, allowed_artifact_types A R, provider_model_boundary O, retention_class E R, expires_at S R, revocation_ref O, egress_manifest_digest S R, decision E R, effective_at_use B R | 10 = matrix non-O (`schemas/gate0/policy_decisions.json#/properties/payload`) | `provider_model_boundary`, `revocation_ref` | `src/gate0/execution.py:666-674` (`_decision`), records appended `:704-707`; inventory writes its own `src/gate0/stages/inventory.py:21` | JSONL record envelope |
| 4 | `split_manifest.json` — `split_allocation` | `:317` | split_version S R, relation_component_id S R, allocation E R, frozen_at S R, relation_inventory_digest S R, leakage_status E R | 6 = exact (`schemas/gate0/split_manifest.json#/$defs/record/payload`) | — | `src/gate0/split.py:48-53`; document assembled `src/gate0/execution.py:746-748` | JSON document `{"records":[…]}` |
| 5 | `queries.jsonl` — `query` | `:318` | query_id S R, text S R, family E R, presence E R, split E R, query_version S R, query_version_digest S R | 7 = exact (`schemas/gate0/queries.json`) | — | `src/gate0/labels.py:41-42` | JSONL record envelope |
| 6 | `gold_events.jsonl` — `gold_event` | `:319` | assertion_id S R, interval_id S R, query_id S R, revision_id S R, reviewer_id S R, grade E R, uncertainty O, rationale S R, label_version S R, review_status E R, adjudication_ref O | **20** (`schemas/gate0/gold_events.json#/properties/payload`) = matrix 11 + merged typed-interval fields `evidence_class, stream_index, time_domain, origin, start, end, time_base, endpoint_semantics, precision, producer_attempt_id, refinement_eligibility` | `uncertainty`, `adjudication_ref` | `src/gate0/labels.py:121-124` emits the **merged** record | JSONL record envelope, `record_type` `const "gold_event"` (no `typed_interval` branch) |
| 7 | `window_judgments.jsonl` — `window_judgment` | `:320` | judgment_id S R, assertion_id S R, query_id S R, window_id S R, arm_id S R, reviewer_id S R, grade E R, ambiguity E R, review_status E R, adjudication_ref O | 9 = matrix non-O (`schemas/gate0/window_judgments.json`) | `adjudication_ref` | `src/gate0/execution.py:893-942` (judgment rows; `adjudication_ref` not emitted — optional) | JSONL record envelope |
| 8 | `window_sample_manifest.jsonl` — `sample_target` | `:322` | target_id S R, window_id S R, interval_id S R, tick I R, target_offset R R, selected_frame_id O, raw_pts O, normalized_pts O, decoder_ordinal O, presentation_order O, pts_status E R, coverage_status E R, duplicate_reason O | 7 = matrix non-O (`#/$defs/sample_target_payload`) | matrix 6 optionals **plus** §9.2-unlisted `mapping_ref`, `stream_index`, `dts_ticks`, `frame_index`, `source_frame_identity` | `src/gate0/temporal.py:90-101` (`SampleTarget.to_dict`), `src/gate0/execution.py:299-304` (`_record("sample_target", row.to_dict(), row.target_id)`) | JSONL record envelope; `record_type` enum `["sample_target","typed_interval"]` (`allOf` if/then binding) |
| 8b | `window_sample_manifest.jsonl` — `typed_interval` | `:321` | interval_id S R, revision_id S R, stream_index I R, time_domain E R, origin R R, start R R, end R R, endpoint_semantics E R, time_base R R, mapping_ref O, precision E R, producer_attempt_id S R, refinement_eligibility E R | 12 (`#/$defs/typed_interval_payload`) | `mapping_ref` | **no producer emission** — only tests reference it (`tests/gate0/unit/test_schema_window_samples.py`); technical-window evidence is instead duplicated into `run_manifest.windows` (`src/gate0/execution.py:326-343` → `:816`) | schema branch exists, unused |
| 9 | `run_manifest.json` — document root | n/a (not a matrix row) | — | 18 root keys (`schemas/gate0/run_manifest.json#/required`): schema_version, run_id, gate_owner_id, source_revision_ids, config_digest, dependency_lock_digest, policy_decision_ids, thresholds, runtime, sandbox, invocations, blinding, stage_transitions, attempts, artifact_envelopes, representations, repeat_comparisons, status | 38 documented optional root properties (see §B-g) | `src/gate0/execution.py:621-671` (prepare; S2), plus later assignments (S1 numbers) `:708-731, :747-748, :762-765, :796-797, :814-816, :837-848, :877-885, :934-937, :1016-1035` — 55 root keys emitted in S2 including the new `arms` | single JSON document (not a `records[]` wrapper); nested `attempts`/`invocations`/`representations` arrays are document members, **not** envelope-bearing records |
| 9b | `run_manifest.json` — `attempt` | `:323` | attempt_id S R, run_id S R, stage E R, idempotency_key S R, input_digest S R, config_digest S R, policy_decision_id O, started_at S R, ended_at O, exit_code I R, stage_status E R, output_artifact_refs A R, retry_of O, failure_refs A R | 12 (`#/$defs/attempt/required`) — incl. `tool_environment_digest`, **not in matrix** | `ended_at`, `policy_decision_id`, `retry_of` | `src/gate0/execution.py:565-583` (`_append_stage`) | nested document member |
| 9c | `run_manifest.json` — `invocation` | `:324` | invocation_id S R, attempt_id S R, requested_model O, resolved_model O, processor_digest O, runtime_digest S R, provider_status E R, output_ref O | 4 = matrix non-O (`#/$defs/invocation/required`) | `requested_model`, `resolved_model`, `processor_digest`, `output_ref` | `src/gate0/execution.py:842-848` | nested document member |
| 9d | `run_manifest.json` — `space/representation` | `:325` | space_id S R, representation_id S R, revision_id S R, window_id S R, sampling_manifest_digest S R, model_identity O, processor_digest S R, preprocessing_digest S R, pooling E R, dimension I R, dtype E R, normalization E R, metric E R, vector_digest O, generation_attempt_id S R | 15 = matrix non-O **plus** `model_identity` (matrix O) and `representation_status` (**not in matrix**) | `vector_digest`, `failure_reason`, `vector_digest_algorithm`, `vector_encoding`, `vector_length`, `accumulation_order` | `src/gate0/semantic.py:120-145` (record), projected `src/gate0/execution.py:369-403`, written `:837` | nested document member |
| 10 | `ranked_candidates.jsonl` — `ranked_candidate` | `:326` | candidate_id S R, query_id S R, representation_id S R, score O, score_status E R, rank O, tie_key O, coverage_status E R, gold_accessed B R | 8 = matrix non-O **plus** `arm_id`, `window_id` (`#/$defs/payload/required`) | `score`, `rank`, `tie_key`, `interval_ref`, and §9.2-unlisted `revision_id`, `start`, `end`, `mapping_ref`, `origin`, `time_base`, `input_artifact_refs` | `src/gate0/execution.py:421-464` (`_metadata_rankings`; payload `:442-460`, `input_artifact_refs` `:459`) and `:467-531` (`_semantic_rankings`; payload `:508-526`, `input_artifact_refs` `:525`) | JSONL record envelope. **S2:** all seven duplicates + `interval_ref` removed and `representation_id` made optional (decision §D8-2/§D8-3); 7 required, 11 properties |
| 11 | `runtime_and_failure_ledger.json` — `failure/control event` | `:327` | event_id S R, event_type E R, attempt_id S R, affected_refs A R, reason E R, before_status O, after_status O, authority O, occurred_at S R, idempotency_key O, membership_digest O, payload_ref O | 6 = matrix non-O (`#/$defs/event/required`) | matrix 6 optionals **plus** §9.2-unlisted `policy_decision_id`, `tool_identity`, `destination`, `protocol`, `attempted_bytes`, `transmitted_bytes`, `payload`, `decision`, `outcome` | `src/gate0/execution.py:772-802` (`_stage_preflight` sentinel events); closed in `src/gate0/execution.py:120-141` (ledger publish) | JSON document `{"schema_version":…,"events":[…]}` |
| 12 | `metrics.json` — `metric` | `:328` | metric_id S R, query_version_digest S R, gold_version_digest S R, judgment_version_digest S R, ranking_digest S R, baseline_digest S R, population_id S R, numerator I R, denominator I R, calculation_version S R, benchmark_status E R, validity E R | 12 = exact (`#/$defs/metric/required`); `metric_id` uses the dot grammar `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$`, `maxLength 128` | — | `src/gate0/evaluation.py:252-268` (13 dotted ids), written `src/gate0/execution.py:893-942` via `_metrics_payload` `:534-536` | JSON document `{"schema_version":"gate0.metrics.v1","metrics":[…]}` |
| 13 | `gate_decision.md` — `gate decision` | `:329` | run_id S R, benchmark_status E R, gate_decision E R, stop_reason E R, metrics_digest S R, threshold_digest S R, authority S R, reviewers A R, decided_at S R | 9 = exact, in prose only (`schemas/gate0/gate_decision.md`, not machine-readable JSON) | — | `src/gate0/execution.py:1005-1021` (`render_gate_decision`), written `:1010` | UTF-8 LF Markdown; the 9 logical fields live in the document body |

### Per-artifact delta list (compact)

1. `source_manifest.json`: `relation` record type mandated by `docs/implementation-spec-v1.1.md:316` and §3 `:92` has **no schema branch and no producer** → **D8-06**; `records`/`revision_ids` wrapper keys are not named in frozen text → **D8-08**.
2. `discovery_authorizations.jsonl`: matrix row omits the schema-required `policy_decision_id` → **D8-20**.
3. `policy_decisions.jsonl`: matrix and schema agree (both optionals optional) → no delta.
4. `split_manifest.json`: fields agree; document wrapper semantics unstated → **D8-08**; §3 canonical-ownership paragraph never names `split_allocation`'s owner → **D8-04**.
5. `queries.jsonl`: no delta; ownership paragraph also silent → **D8-04** (cosmetic).
6. `gold_events.jsonl`: schema is a single **merged** record (20 required fields) while §3 `:93-95` makes semantic typed intervals separate records in this file and §9.2 `:319`/`:321` split the two → **D8-05**, **D8-22**.
7. `window_judgments.jsonl`: no delta; ownership paragraph silent → **D8-04** (cosmetic).
8. `window_sample_manifest.jsonl`: `sample_target` carries 5 §9.2-unlisted identity fields (schema allows, matrix prohibits) → **D8-01**; `typed_interval` branch exists but no producer emits it and technical-window evidence is duplicated into `run_manifest.windows` → **D8-02**, **D8-05**, **D8-07**.
9. `run_manifest.json`: 18 required keys match matrix-adjacent authority (`docs/plan…2026-09-12:462-486` per memo) but matrix has no document row; matrix omissions for `attempt.tool_environment_digest` and representation fields → **D8-17**, **D8-18**; `model_identity` R-vs-O → **D8-19**; optional root documentation → **D8-14**; `arms` → **D8-15**.
10. `ranked_candidates.jsonl`: at S1 7 §9.2-unlisted coordinates emitted + optional
    `interval_ref`; matrix lacks `arm_id`/`window_id` → **D8-11**, **D8-12**;
    `representation_id` required vs Q1=A → **D8-13**. **S2:** decision §D8-2/§D8-3
    applied in schema+producer; matrix text still pending.
11. `runtime_and_failure_ledger.json`: 9 §9.2-unlisted fields, 7 of them mandated by §7 `:240-244` → **D8-03**; `reason` matrix `E` vs schema `string` → **D8-16**.
12. `metrics.json`: fields agree; matrix has no `metric_id` grammar → **D8-21**; stale registry entry → **D8-23**.
13. `gate_decision.md`: fields agree; registry lists 9 fields but the schema is prose and **no test compares them** → **D8-23**.

## 2. Target discrepancy resolutions (a–g)

Each item: observed spec text → observed schema/producer → authority → narrowest
disposition → rejected alternative → classification. Every matrix/schema change is
a **frozen-contract amendment** and cites the **adopted** decision record
`docs/agent-runs/2026-10-25-g0-schema-closure/D8-representation-identity-decision.md`.

### D8-01 — (a) source-native PTS/DTS/frame-index/`selected_frame_id` placement

- Spec: `docs/implementation-spec-v1.1.md:156-161` — *"Select the first decoded
  frame … Record decoder ordinal, presentation order, raw and normalized PTS,
  DTS/frame index when available, source-frame identity, time base, and reason."*
- Spec: `:322` — `sample_target` row lists only `selected_frame_id O, raw_pts O,
  normalized_pts O, decoder_ordinal O, presentation_order O, pts_status E,
  coverage_status E, duplicate_reason O`; no `stream_index`, `mapping_ref`,
  `dts_ticks`, `frame_index`, `source_frame_identity`. `:306-307` — *"The
  following matrix is normative. Fields not listed are prohibited."*
- Schema (already allows them, all optional): `schemas/gate0/window_sample_manifest.json#/$defs/sample_target_payload`
  properties include `stream_index` (integer≥0), `mapping_ref` (`#/$defs/id`),
  `dts_ticks` (integer), `frame_index` (integer≥0), `source_frame_identity`
  (`#/$defs/id`).
- Producer emits them: `src/gate0/temporal.py:90-101` (conditional block appends
  any non-`None` of `selected_frame_id, decoder_ordinal, presentation_order,
  duplicate_reason, mapping_ref, stream_index, dts_ticks, frame_index,
  source_frame_identity`); written `src/gate0/execution.py:299-304`.
- Authority: §5 `:145-167` requires the evidence; §3 `:93-95` makes target
  intervals canonical in this file; §5 `:157` requires *declared stream/time
  base*; §9.3 `:347-348` requires *"mapping_ref and origin/time-base evidence
  required in the sample manifest"* (matching needs it).
- **Disposition (DOCS-ONLY):** §5 wins for sample_target identity evidence; the
  matrix row is incomplete, not the schema. Matrix row `:322` becomes
  `sample_target`: previous fields **+** `stream_index I O, mapping_ref O O,
  dts_ticks I O, frame_index I O, source_frame_identity O O` (keeping §9.2
  `S/I/R/B/E/A/O` suffixes; `dts_ticks` is signed in practice, so record it as
  `dts_ticks I O` with a footnote "signed DTS tick; schema permits any integer",
  or amend the suffix list with `Z` = signed integer — pick `Z` and add `Z` to
  `:307-309`). Add one normative sentence to §5 after `:161`: *"These identity fields
  are present exactly when a source frame was selected for the target; absence is
  explained by `coverage_status` and `duplicate_reason`, never by silent
  omission."* No schema or producer change.
- Rejected: move identity into `typed_interval` as an optional nested object —
  requires the unemitted `typed_interval` producer (`D8-05`) plus schema changes,
  and §5 attaches the identity to the selected target, not to the 4 s window.
  Rejected as larger and less faithful.
- Classification: **DOCS-ONLY** (matrix row delta; no code change).

### D8-02 — (a2) technical-window origin/time-base evidence and `run_manifest.windows` duplication

- Spec: §3 `:93-95` — technical windows and target intervals are *"canonical
  records in `window_sample_manifest.jsonl`"*; `:98-99` — *"No logical record is
  duplicated as an independent object in another file."* §9.3 `:347-348` requires
  mapping/origin/time-base evidence **in the sample manifest**.
- Producer: technical-window evidence is built as `manifest["windows"]`
  (`src/gate0/execution.py:326-343` → `:816`), i.e. inside `run_manifest.json`,
  while `window_sample_manifest.jsonl` records carry only per-target rows and the
  `typed_interval` branch is never emitted. Schema allows both
  (`schemas/gate0/run_manifest.json#/properties/windows` optional;
  `window_sample_manifest.json#/$defs/typed_interval_payload` unused).
- Authority: §3 `:89-101` (canonical owner + no duplication) and the D2 plan row
  `docs/superpowers/plans/2026-10-25-g0-schema-closure-and-generated-media-boundary.md:37`
  — *"Closed union of `sample_target` and `typed_interval` with exact rational
  time-base and stable origin"*.
- **Disposition (DOCS-ONLY for D8 text; implementation change owned by D2):** D8
  states that `window_sample_manifest.jsonl` is the canonical owner of
  `typed_interval` (technical windows) **and** that §9.3's "sample manifest"
  means the union of `typed_interval` + `sample_target` records in that file; the
  producer must emit one `typed_interval` per technical window and stop writing
  `run_manifest.windows`. Q3=A kept `windows` as an optional documented property,
  so the schema is not blocking; removal is a D2/D8-owned producer change, not a
  re-opening of Q3. Matrix change: none (row `:321` is already correct); D8 adds
  the ownership sentence.
- Rejected: declare `run_manifest.windows` canonical — contradicts §3 `:93-95`
  and duplicates the record; rejected.
- Classification: **DOCS-ONLY** (D8 text). The producer/schema execution is a
  separate **CODE-CHANGE** already tracked as memo D2 (not new work here).

### D8-03 — (b) runtime-failure-ledger decision/outcome/egress fields

- Spec §7 `:240-244` — *"An attempted call records destination, protocol,
  attempted bytes, decision, tool/attempt, timestamp, and outcome as
  `EGRESS_BLOCKED`, with no payload and zero bytes."*
- Spec §9.2 `:327` — failure/control event row lists only `event_id, event_type,
  attempt_id, affected_refs, reason, before_status, after_status, authority,
  occurred_at, idempotency_key, membership_digest, payload_ref`; `:307` prohibits
  unlisted fields.
- Schema at HEAD already encodes §7: `schemas/gate0/runtime_and_failure_ledger.json#/$defs/event`
  is `additionalProperties:false` with optional `policy_decision_id`,
  `tool_identity`, `destination`, `protocol`, `attempted_bytes`,
  `transmitted_bytes`, `payload`, `decision`, `outcome`, **and** an `allOf`
  conditional for `event_type == "EGRESS_BLOCKED"` whose `then.required` is
  exactly `[policy_decision_id, tool_identity, destination, protocol,
  attempted_bytes, transmitted_bytes, payload, decision, outcome]`
  (verified by JSON dump), with `transmitted_bytes` const 0 and `payload` null.
  Test coverage: `tests/gate0/unit/test_schemas.py` egress test.
- Producer: `src/gate0/execution.py:772-802` writes `attempted_bytes: 1`,
  `transmitted_bytes: 0`, `payload: None`, `event_type: "EGRESS_BLOCKED"`,
  `reason: "child network denied"`.
- Authority: §7 `:240-244` is normative prose in the same frozen spec; §9.2
  `:307` is the general prohibition. The two conflict; §7 is the egress-specific
  rule and the schema already chose §7.
- **Disposition (DOCS-ONLY):** §7 wins; matrix row `:327` gains
  `destination S O, protocol E O, attempted_bytes I O, transmitted_bytes I O,
  tool_identity O O, decision E O, outcome E O, payload O O,
  policy_decision_id S O`; and a matrix footnote (after `:329`) states:
  *"For `event_type = EGRESS_BLOCKED`, `destination, protocol, attempted_bytes,
  transmitted_bytes, payload, decision, outcome, tool_identity, policy_decision_id`
  are required, `transmitted_bytes` MUST be 0, and `payload` MUST be null."*
  No schema/producer change.
- Rejected: delete `decision`/`outcome` from the producer/§7 to satisfy the matrix
  — destroys the mandated negative-egress evidence; rejected.
- Classification: **DOCS-ONLY** (matrix row text; the matrix change is recorded in the
  adopted decision record).

### D8-04 — (c1) record-type → canonical-file ownership column

- Spec §3 `:89-101` names canonical owners for attempts/invocations,
  source relations, semantic typed intervals, technical windows/target intervals,
  claim-bearing assertion envelopes, space/representation descriptors, and
  invalidation/rollback/tombstones — but **not** for `split_allocation`,
  `query`, `gold_event`, `window_judgment`, `ranked_candidate`, `metric`,
  `gate decision`, `policy_decision`, `discovery_authorization`. Those are
  inferable only from §3 `:75-87` artifact-owner rows.
- Spec §9.2 `:311-329` defines record types with **no file binding at all**.
- Implementation reality: every record type has exactly one file (table in §1).
- **Disposition (DOCS-ONLY):** add a "Canonical owner" column to the §9.2 matrix
  (or an equivalent closed `record_type → artifact` table immediately after
  `:311`) listing: occurrence/revision→`source_manifest.json`,
  relation→`source_manifest.json`, discovery_authorization→
  `discovery_authorizations.jsonl`, policy_decision→`policy_decisions.jsonl`,
  split_allocation→`split_manifest.json`, query→`queries.jsonl`,
  gold_event→`gold_events.jsonl`, typed_interval→`gold_events.jsonl` **and**
  `window_sample_manifest.jsonl`, window_judgment→`window_judgments.jsonl`,
  sample_target→`window_sample_manifest.jsonl`, attempt→`run_manifest.json`,
  invocation→`run_manifest.json`, space/representation→`run_manifest.json`,
  ranked_candidate→`ranked_candidates.jsonl`, failure/control event→
  `runtime_and_failure_ledger.json`, metric→`metrics.json`,
  gate decision→`gate_decision.md`. Also extend §3 `:89-101` with the missing
  sentence *"Split allocations, queries, gold events, window judgments, ranked
  candidates, metrics, and gate decisions are canonical only in their own named
  artifacts."*
- Rejected: leaving ownership derivable from §3 `:75-87` — §9.2 says it is the
  implementation contract and a matrix row without a file cannot be validated.
- Classification: **DOCS-ONLY**.

### D8-05 — (c2) the two-place record-type unions per file

- Spec: §9.2 defines `typed_interval` once (`:321`) but §3 `:93-95` assigns
  **semantic** typed intervals to `gold_events.jsonl` and **technical**
  typed intervals to `window_sample_manifest.jsonl`; §9.2 `:319` `gold_event` and
  `:322` `sample_target` are the second record type in each file. The union is
  never stated per file.
- Implementation: `window_sample_manifest.json` already declares
  `record_type enum ["sample_target","typed_interval"]` with an `allOf`
  if/then payload binding (verified); `gold_events.json` declares
  `record_type const "gold_event"` and merges the interval fields into the gold
  payload (`schemas/gate0/gold_events.json`; producer `src/gate0/labels.py:121`).
- Authority: §3 `:89-101` (record types are not extra files, one canonical
  owner each), §9.2 `:306-307`, plan D2 `:37` and D3 `:38`.
- **Disposition (DOCS-ONLY + one CODE-CHANGE):** D8 adds to §9.1/§9.2: *"`gold_events.jsonl`
  is the closed union `{gold_event, typed_interval}`; `window_sample_manifest.jsonl`
  is the closed union `{sample_target, typed_interval}`; `source_manifest.json`
  is the closed union `{occurrence_revision, relation}`; no other record type may
  appear in those files."* The `gold_events.jsonl` union (splitting the merged
  record) is a schema+producer change owned by D3/D8 sequencing → **CODE-CHANGE**
  (not docs), and must not be claimed closed by D8 text alone.
- Rejected: leave `gold_event` merged and drop the `typed_interval` row from
  §9.2 — contradicts §3 `:93-95` and the plan D3 row; rejected.
- Classification: **DOCS-ONLY** (union text) **+ CODE-CHANGE** (gold_events union,
  pending).

### D8-06 — (c3) `relation` record type unimplemented

- Spec §9.2 `:316` defines `relation`; §3 `:92` — *"typed source relations are
  canonical records in `source_manifest.json`"*; §3 `:96-99` — no duplicated
  logical record; §9.2 `:314`/`:317` reference `relation_component_id` and
  `relation_inventory_digest`.
- Implementation: `schemas/gate0/source_manifest.json#/$defs/record`
  `record_type const "occurrence_revision"` — a `relation` record would be
  rejected; `src/gate0/inventory.py:105` only passes `relation_ids` through;
  `src/gate0/split.py:10-78` consumes relation edges as an input but never
  persists them.
- **Disposition:** this is a genuine implementation gap against §3+§9.2, not a
  spec ambiguity. D8 must **document the gap as open** in a short "Not closed by
  D8" box and the fix is **CODE-CHANGE** (schema union branch + producer
  emission from the corpus relation edges), sequenced with the D2/D3 union work —
  the edit is a frozen-contract amendment, so it needs the decision record.
  D8 must not silently delete the `relation` matrix row.
- Rejected: delete the `relation` row from the matrix to match implementation —
  would erase a frozen record type and the leakage-control provenance chain;
  rejected.
- Classification: **CODE-CHANGE** (open; D8 only records it).

### D8-07 — (c4) duplicate technical-window record across files

- Spec §3 `:98-99` — *"No logical record is duplicated as an independent object
  in another file."*; §3 `:93-95` owner = `window_sample_manifest.jsonl`.
- Implementation: `src/gate0/execution.py:326-343` (`_window_evidence`) builds
  `{window_id, revision_id, window_index, start, end, mapping_ref, origin,
  time_base}` and `:816` writes it as `manifest["windows"]`; the same technical
  window is *not* emitted in the sample manifest as `typed_interval`.
- **Disposition (DOCS-ONLY record of a deferred code fix):** D8 documents that
  the canonical record is `typed_interval` in `window_sample_manifest.jsonl` and
  marks `run_manifest.windows` as a **deprecated optional projection** retained
  only by Q3=A (memo `:429`), with removal deferred to the D2 executor. No matrix
  change beyond D8-04/D8-05.
- Rejected: make `run_manifest.windows` canonical — contradicts §3; rejected.
- Classification: **DOCS-ONLY** (+ CODE-CHANGE tracked under D2).

### D8-08 — (d1) `records` / `revision_ids` document wrapper keys

- Spec: §9.1 `:285-292` describes the **file** artifact envelope (owned by
  `run_manifest.json`) and says *"A JSONL record additionally has record_id,
  record_type, record_schema_version, record_digest, and payload fields"*.
  §9.2 `:306-307` has no document-level row. The keys `records` and
  `revision_ids` appear **nowhere** in frozen text (`NOT_FOUND`; memo §5.5).
- Implementation: `src/gate0/stages/inventory.py:25` writes
  `{"records": […], "revision_ids": […]}`; `src/gate0/execution.py:746-748` writes
  `{"records": […]}` for split; schemas `source_manifest.json` (root required
  `["records"]`, optional `revision_ids`) and `split_manifest.json` (root required
  `["records"]`). Registry `required_payload_fields` already describes inner
  record payloads (`schemas/gate0/registry.json:19-33`).
- **Disposition (DOCS-ONLY):** §9.1 gains: *"A JSON artifact whose canonical
  content is a record collection is a closed object `{"records": [<record>…]}`;
  `source_manifest.json` additionally carries `"revision_ids": [<id>…]`, the
  bytewise-sorted unique revision index of its occurrence records. Each item of
  `records` carries the record envelope of §9.1:289. `run_manifest.json` is not a
  record collection; its nested objects are typed document members."*
  Also state the invariant that `revision_ids` equals the set of occurrence
  payload `revision_id` values. No schema/producer change.
- Rejected: rename to a top-level array — breaks the per-record digest canonical
  form and the producer; rejected.
- Classification: **DOCS-ONLY**.

### D8-09 — (d2) envelope scope: JSONL-only vs every record

- Spec §9.1 `:289` scopes the record envelope to JSONL records; §9.2 `:307`
  says *"Every record also has the record envelope."* Implementation gives the
  envelope to JSONL records **and** to `records[]` items of the two JSON
  documents (`src/gate0/inventory.py:52-56`, `src/gate0/split.py:48-53`), but
  `run_manifest.json` nested objects (attempt/invocation/representation) carry
  typed IDs, not `record_id`/`record_digest` (`schemas/gate0/run_manifest.json#/$defs/attempt`).
- **Disposition (DOCS-ONLY):** keep §9.2's "every record" rule, and define
  "record" precisely: *"a record is an independently canonicalized JSONL line or a
  `records[]` item of a multi-record JSON document; the run manifest's nested
  arrays (`attempts`, `invocations`, `representations`, `artifact_envelopes`,
  `stage_transitions`, `repeat_comparisons`) are typed document members, not
  records, and are identified by their own IDs."* This removes the §9.1/§9.2
  conflict without changing schema or producer.
- Rejected: add `record_id`/`record_digest` to manifest nested objects —
  schema+producer+digest churn with no provenance gain (the manifest's own
  envelope covers it); rejected.
- Classification: **DOCS-ONLY**.

### D8-10 — (e) casing convention drift

- Spec §2 `:53-61` defines status namespaces in UPPER_SNAKE (`PLANNED`,
  `RUNNING`, `SUCCEEDED`, …), and §9.2 `:331-335` repeats uppercase
  `coverage_status`, `pts_status`, `event_type` values.
- Canonical contracts display lowercase aliases: `docs/architecture/CANONICAL_CONTRACTS.md:88-97`
  (typed interval envelope) — `time_domain = semantic_seconds | technical_window |
  matched_offset | source_pts | source_frame | proxy_time | timeline_time |
  rendered_output`; §3 status model also lowercase (`:71-86`).
- Implementation: schema enums are UPPER_SNAKE — `time_domain`
  `SEMANTIC_SECONDS`, `TECHNICAL_WINDOW`, `MATCHED_OFFSET`, `SOURCE_PTS`,
  `SOURCE_FRAME`, `PROXY_TIME`, `TIMELINE_TIME`, `RENDERED_OUTPUT`
  (`schemas/gate0/gold_events.json#/properties/payload/properties/time_domain`);
  `coverage_status` `PLANNED/SELECTED/FAILED/OMITTED/QUARANTINED/EMPTY`;
  `pts_status` `VALID/MISSING/…`; `review_status` `UNREVIEWED/ACCEPTED/REJECTED/AMBIGUOUS`;
  `event_type` `FAILURE/RETRY/EGRESS_BLOCKED/INVALIDATION/ROLLBACK/TOMBSTONE/SECRET_SCAN`.
  The producer's wire mapping already converts internal tokens to those canonical
  uppercase values (`src/gate0/temporal.py:153-160`; task-7 verification records
  the 28+5 word-change round-trip `da1a425e2`, `1b542454c`).
- **Disposition (DOCS-ONLY):** state in §2 that **uppercase snake case is the
  normative serialized spelling** and that lowercase forms in
  `CANONICAL_CONTRACTS.md` are human-readable aliases that MUST NOT be serialized;
  add the same one-line note to `CANONICAL_CONTRACTS.md` §3/§4. Field **names**
  remain lowercase snake case (`time_domain`, `coverage_status`); only enum
  **values** are uppercase. No schema or producer change (verified: no schema
  drift).
- Rejected: lowercase the schemas/producer — renames frozen wire values, forces
  golden regeneration, and contradicts §2/§9.2; rejected.
- Classification: **DOCS-ONLY**.

### D8-11 — (f) ranked_candidate §9.2-unlisted duplicate coordinates — exact removal list

- Spec §9.2 `:326` — `ranked_candidate` row = `candidate_id S, query_id S,
  representation_id S, score O, score_status E, rank O, tie_key O,
  coverage_status E, gold_accessed B`; `:306-307` prohibits anything else. §3
  `:96-99` prohibits a record being duplicated as an independent object; the
  technical interval is canonical in `window_sample_manifest.jsonl`/`gold_events.jsonl`.
- Schema at HEAD emits/allows the duplicates:
  `schemas/gate0/ranked_candidates.json#/$defs/payload/properties` contains
  `revision_id, start, end, mapping_ref, origin, time_base, input_artifact_refs,
  interval_ref`; `additionalProperties:false`; required set is
  `candidate_id, query_id, arm_id, representation_id, window_id, score_status,
  coverage_status, gold_accessed` (owner-approved F2 split).
- Producer writes all of them:
  `src/gate0/execution.py:442-460` (metadata arm) — `revision_id` `:443`,
  `start`/`end` `:449-450`, `mapping_ref` `:456`, `origin` `:457`,
  `time_base` `:458`, `input_artifact_refs` `:459`;
  `src/gate0/execution.py:508-526` (semantic arm) — line numbers shift by the
  same block (`:515-516`, `:522-525`), `input_artifact_refs` `:525`.
- **Exact removal list (schema `properties` and producer payload dicts):**
  `revision_id`, `start`, `end`, `mapping_ref`, `origin`, `time_base`,
  `input_artifact_refs` — **seven** fields — **plus** the unlisted optional
  `interval_ref` (decision §D8-3). All eight are removed from both producer
  branches and from `#/$defs/payload/properties`. **Keep** `candidate_id`,
  `query_id`, `arm_id`, `window_id`, `representation_id` (conditional),
  `score O`, `score_status`, `rank O`, `tie_key O`, `coverage_status`,
  `gold_accessed`.
- **Join replacement (required before deletion, else the metric path breaks):**
  `candidate.window_id` → the `typed_interval` record in
  `window_sample_manifest.jsonl`'s `typed_interval` record (carries `revision_id`, `origin`, `start`, `end`,
  `time_base`, `mapping_ref`) and/or the `sample_target` row; `interval_ref`
  pins the interval when a window has more than one; provenance comes from the
  **artifact envelope** `input_artifact_refs` of `ranked_candidates.jsonl`
  (`src/gate0/execution.py:1077-1127`; the unit test already records this intent:
  ``tests/gate0/unit/test_schema_ranked_candidates.py:141`` — *"``input_artifact_refs``
  moves to the artifact envelope."*).
- **Downstream readers that break (grep-verified):**
  1. `src/gate0/evaluation.py:195-222` `_intersects(candidate, gold)` — requires
     `candidate["mapping_ref"]`, `origin`, `time_base`, `start`, `end`; raises
     `ValueError("candidate mapping/origin/time-base evidence is required")` /
     `"… is invalid protocol"`. Must be re-pointed at the resolved
     `typed_interval`/`sample_target` record (suggestion: `_intersects(candidate,
     interval, gold)`), preserving the exact-rational comparison and the
     §9.3 `:347-348` requirement that missing mapping evidence is `INVALID_PROTOCOL`,
     not zero.
  2. `src/gate0/evaluation.py:243-250` — candidate↔gold revision match uses
     `gold.get("revision_id", candidate.get("revision_id"))` and `candidate["rank"]`;
     after removal the revision must come from the interval record. `rank` stays.
  3. `src/gate0/contracts/validator.py:287` — `ranked_ids` is built from
     `row.get("input_artifact_refs", [])` on ranked rows (tombstone check); after
     removal the set is empty and the check silently stops working. Replace with
     the `ranked_candidates.jsonl` artifact envelope's `input_artifact_refs`
     (also narrows the F1 tautology at `src/gate0/contracts/validator.py:292`,
     `if rep.get("representation_id") in ranked_ids or reps:`).
  4. Tests that build the old shape and must be updated with the producer:
     `tests/gate0/unit/test_metrics_decision.py:97,119,130` (fixture candidates
     with `revision_id/start/end/mapping_ref/origin/time_base`),
     `tests/gate0/unit/test_schema_ranked_candidates.py:47-48,155-159` (optional
     duplicate surface), any integration test asserting the ranked payload keys
     (grep `ranked_candidates` in `tests/gate0/integration/`).
- **Replacement as applied at S2 (observed diff, not test-verified):** the payload
  fields are gone from the producer; `_stage_evaluate` instead **enriches** each
  candidate dict from `manifest["windows"]` before matching
  (`+candidate["revision_id"] = window["revision_id"]`, `+candidate["mapping_ref"] =
  `window["mapping_ref"]` in the S2 diff of `src/gate0/execution.py`), so
  `src/gate0/evaluation.py:195-222` still receives mapping evidence and its
  `INVALID_PROTOCOL` guard still fires when the projection is absent. **Residual
  issue for D8 text:** the enrichment source is the `run_manifest.windows`
  projection (the D8-07 duplicate), not the canonical
  `window_sample_manifest.jsonl` `sample_target`/`typed_interval` record. §3 `:93-95`
  makes the sample manifest the owner; the docs writer should state the join as
  `candidate.window_id → window_sample_manifest.jsonl`, and the integrator should
  prefer that source (or record the projection dependency as accepted residual).
- Rejected: keep the fields as optional "provenance" (current F2 state) —
  violates §9.2 `:306-307` and duplicates the canonical interval record, and the
  matrix cannot list them without becoming a second interval definition;
  rejected. Rejected: move the interval coordinates into `tie_key`/free-form —
  destroys exact-rational matching; rejected.
- Classification: **SETTLED by `D8-REPRESENTATION-IDENTITY` §D8-3** (contract-owner decision, `ADOPTED`); the implementation is **CODE-CHANGE** in flight (producer + schema + `evaluation.py` + `validator.py` + tests).
  `src/gate0/contracts/validator.py` + tests); needs the decision record.

### D8-12 — (f2) `arm_id` / `window_id` missing from the matrix row; `interval_ref` is **removed**, not added

- Spec §9.2 `:326` has no `arm_id` or `window_id`.
- Schema at S1 required `arm_id`, `window_id`
  (`schemas/gate0/ranked_candidates.json#/$defs/payload/required`) and allowed an
  unlisted optional `interval_ref`; the producer emitted both ids
  (`src/gate0/execution.py:445-446, :511-514`). At S2 `interval_ref` is gone.
- Authority: Owner **Q1=A** (`D1-D8-decision-memo.md:427`) — explicit `arm_id`
  plus required `window_id`; plan D1
  `docs/superpowers/plans/2026-10-25-g0-schema-media-closure-and-generated-media-boundary.md:36`
  — *"Add exact `arm_id`, `window_id`, optional `interval_ref`; use the governing
  record schema version, not an invented duplicate interval"*; §3 `:96-99` (one
  canonical logical record) and §9.3 `:342-358` (window/revision joins).
- **Disposition (SETTLED by `D8-REPRESENTATION-IDENTITY` §D8-3; matrix edit is DOCS-ONLY):** row
  `:326` becomes
  `candidate_id S R, query_id S R, arm_id S R, window_id S R, representation_id S O†,
  score O, score_status E R, rank O, tie_key O, coverage_status E R,
  gold_accessed B R`
  with footnote `†` per D8-13. `interval_ref` is **not** added: the adopted decision §D8-3
  removes it (superseding the plan:36 "optional `interval_ref`" suggestion, because §9.2
  prohibits unlisted fields and `window_id` already pins the canonical interval).
- Rejected: drop `arm_id`/`window_id` because the matrix omits them — directly
  contradicts Q1=A and the accepted F2 schema split; rejected.
- Classification: **DOCS-ONLY**.

### D8-13 — (f3) `representation_id` required vs the metadata arm — **SETTLED, was LEAD-DECISION**

- Spec §9.2 `:326` makes `representation_id` **required**; Owner **Q1=A**
  (`D1-D8-decision-memo.md:427`) requires *"closed representation-kind/registry
  semantics; never fabricate a model descriptor for the metadata baseline"* and
  says `representation_id` may be `ABSENT` for `metadata_floor`.
- Implementation: schema requires it; producer **synthesizes**
  `opaque_id("representation", {"arm": METADATA_ARM, "window_id": window_id})`
  for the metadata arm (`src/gate0/execution.py:446`; `METADATA_ARM =
  "metadata-floor"`), with **no matching record** in
  `run_manifest.representations`; the cross-file check is tautological
  (`src/gate0/contracts/validator.py:292`). This is exactly review finding F1
  (`task7-review-disposition.md`) and memo §4.5 Q1.
- There is also no arm registry in config: `config/gate0/default.json` has no
  `arms` key (`NOT_OBSERVED`); arms are module constants
  (`src/gate0/execution.py:76-77`).
- **Disposition (SETTLED by `D8-REPRESENTATION-IDENTITY` §D8-1/§D8-2/§D8-5,
  `ADOPTED`):** Q1=A already decided the semantics; the adopted decision record
  the D8 decision record must fix the mechanics:
  1. matrix `:326`: `representation_id S O†` with footnote *"required when the
     candidate's arm has `representation_kind = embedding`; absent for
     `metadata_floor`"*;
  2. `run_manifest` gains the optional closed `arms` property (D8-15) so the
     representation kind is declared data, not a convention;
  3. `src/gate0/contracts/validator.py:292` becomes non-tautological: every
     candidate whose arm is `embedding` must resolve its `representation_id` into
     `run_manifest.representations`, and every `metadata_floor` candidate must
     have no `representation_id`;
  4. producer stops synthesizing the metadata `representation_id`.
  The adopted record fixes all four mechanics. Status at S2: schema, producer and
  validator changes are in the working tree (ranked payload `representation_id`
  now optional, `arms` added, validator rewritten); the §9.2 matrix text is still
  pending in `docs/implementation-spec-v1.1.md`. D8 must cite the decision record
  and must **not** claim full Q1=A closure until the lane's tests are run by the
  integrator (`NOT_OBSERVED` in this lane: no test suite was executed).
- Rejected: fabricate a metadata representation descriptor to satisfy the
  required column — explicitly forbidden by Q1=A and plan `:29`
  (*"no fabricated embedding model descriptor or misleading representation
  class"*); rejected. Rejected: keep required `representation_id` for both arms —
  preserves F1; rejected.
- Classification: **SETTLED — `D8-REPRESENTATION-IDENTITY` §D8-1/§D8-2/§D8-5**
  (contract-owner decision `ADOPTED`; code follow-through = CODE-CHANGE in the D8 lane).
  follow-through; the decision is derivable, but the Lead must record it).

### D8-14 — (g) run_manifest root-field inventory

- Spec §3 `:83` scopes the run manifest to *"Frozen inputs/config/policies,
  thresholds, attempts, invocations, stage transitions, artifact digests, status
  projection, stop reason"*; the closed record is the 2026-09-12 implementation
  plan `:462-486` (cited in memo D5e).
- Schema at S2: root `required` = the 18 keys listed in §1 row 9;
  root `properties` = 56 keys (55 at S1 + `arms`), `additionalProperties:false`.
- Producer (command-checked static extraction): emits **55** root keys at S2
  (54 at S1 + the decision's `arms`). The set difference *producer keys − schema
  properties* is **empty** → the closed schema accepts every producer key (this
  supersedes the memo's "36 additional-property errors", which described the
  pre-Task-5 baseline). Documented optional key **not** emitted: **only**
  `stop_reason` (S2 check: schema `properties − emitted == ["stop_reason"]`).
  Properties emitted only conditionally (media corpora) —
  `media_measurements`, `media_tools`, `media_measurement_origin`
  (`src/gate0/execution.py:720-731`).
- Keys emitted that duplicate canonical owners (Q3=A keeps them optional; D8 must
  label them **projections**, not authority): `windows` (D8-07), `target_counts`
  (target accounting canonical in the ledger per memo Q3 table),
  `metric_snapshot` (metrics.json), `run_decision` (status + stop_reason +
  gate_decision.md), `baseline_digest`/`gold_version_digest`/`query_version_digest`/
  `model_processor_digest`/`judgments_digest` (in envelopes/metrics records),
  `frozen_input`/`frozen_input_digests`/`replay_comparison` (repeat projection),
  `evidence_class`/`evidence_class_boundary` (assertion-level per `AGENTS.md` §6 —
  not run-level; retained only by Q3=A).
- **Disposition (DOCS-ONLY):** §9.1 gains a documented optional-property list for
  `run_manifest.json` with each key's one-line meaning and an explicit
  "projection/duplicate — not the canonical owner" tag for the list above; §3
  `:83` scope sentence is extended with *"documented optional projections MUST NOT
  be read as the canonical owner of another artifact's record."* The Q3=A
  description (`D1-D8-decision-memo.md:429`) is cited so no key is removed in this
  wave. Any future trimming is a separate decision (Lead), not part of D8.
- Rejected: prune the ~28 duplicate keys now — explicitly not authorized by
  Q3=A (`memo:429`) and would rewrite `src/gate0/repeat.py:70-85` and CLI
  consumers; rejected.
- Classification: **DOCS-ONLY** (documentation of optional closed properties).

### D8-15 — (g2) new `arms` registry property — **SETTLED by `D8-REPRESENTATION-IDENTITY` §D8-1**

- Authority: Owner **Q1=A** (`D1-D8-decision-memo.md:427`, option table `:354`) —
  *"declare arm registry in `run_manifest` (e.g. `arms: [{arm_id,
  representation_kind: "metadata_floor"|"embedding", space_id?}]`)"*; D03
  (`docs/architecture/ASTRA_DECISION_REGISTER.md:16`) — *"Gate 0 uses one local
  semantic arm and one transparent metadata baseline"*, `FROZEN_NOW`; D17
  (`:30`) — *"Vector compatibility uses immutable space and representation
  identities"*.
- The owner option text used *"e.g."*, so the **adopted** shape is the narrower
  decided one (decision `D8-representation-identity-decision.md` §D8-1) — no
  `space_id`, because space identity already lives on the representation record
  and adding it to the arm registry would duplicate a canonical §6 join:

  ```json
  "arms": [
    {"arm_id": "metadata-floor", "representation_kind": "metadata_floor"},
    {"arm_id": "offline-development-arm", "representation_kind": "embedding"}
  ]
  ```

  Closed object: **exactly** required `arm_id` + `representation_kind`
  (enum `["metadata_floor","embedding"]`), `additionalProperties: false`,
  unique `arm_id`, and exactly the two D03 arms at Gate 0.
- Schema reality at S2: `schemas/gate0/run_manifest.json` now has
  `properties.arms` (`type: array`, `minItems: 1`, `uniqueItems: true`,
  `items: $ref #/$defs/arm`), root `required` still 18 keys; producer emits
  `"arms": _arm_registry(config)` at `prepare` (`src/gate0/execution.py:671`,
  helper `_arm_registry` `:593`); validator enforces registry coverage for
  ranked rows and window judgments.
- **Can it stay outside the 18 required keys under Q3=A? YES.** Q3=A
  (`memo:429`) keeps the required set unchanged and requires documented
  non-mandated keys to be **optional** closed properties; `arms` is mandated by
  Q1=A, not by the 18-key transaction surface, so it lands as an optional closed
  property and **no `gate0.run_manifest.v2` bump is needed** (the D5f bump is
  only for a new **required** root key — memo `:269`).
- **Disposition:** D8 documents `arms` as an optional closed root property using
  the *decided* shape above (do **not** copy the illustrative `space_id` form
  from the Q1=A option text), with the D03/Q1=A citations and the
  "outside the 18 required keys" note.
- Classification: **SETTLED — decision §D8-1, `ADOPTED`.** D8 text is DOCS-ONLY;
  schema/producer/validator work is the CODE-CHANGE lane (already in flight at
  S2, test verification `NOT_OBSERVED` here).

### D8-16 — matrix `E` suffixes with no namespace (`reason`, `precision`)

- Spec §9.2 `:327` marks `reason` as `E`; `:321` marks `precision` as `E`; the
  enum rule `:331-335` says *"Required enum values are the namespaces in Section 2
  plus coverage_status…, pts_status…, and failure event_type…"*. Neither `reason`
  nor `precision` has a Section-2 namespace → the matrix demands an enum that does
  not exist (`NOT_FOUND`).
- Implementation: `reason` is `{"type":"string"}` and producer writes
  `"child network denied"` (`src/gate0/execution.py:772-802`);
  `precision` is `{"type":"string"}` and producer writes
  `"semantic-interval"`/`"frame"` (`src/gate0/labels.py:121`,
  `src/gate0/temporal.py`).
- **Disposition (DOCS-ONLY):** change `reason E` → `reason S` and `precision E` →
  `precision S` in §9.2 `:327`/`:321`, and add to §5/§7 that `precision` is a
  free-text precision descriptor whose vocabulary is declared by the producing
  stage (no closed namespace in Gate 0). No schema change.
- Rejected: invent a namespace now — would need new frozen enum values with no
  producer consumer; rejected.
- Classification: **DOCS-ONLY**.

### D8-17 — matrix omits `attempt.tool_environment_digest`

- Spec `:323` has no `tool_environment_digest`; schema requires it
  (`schemas/gate0/run_manifest.json#/$defs/attempt/required`) and producer writes
  it via `_append_stage` (`src/gate0/execution.py:565-583`,
  `runtime["tool_environment_digest"]` `:570`).
- Authority: §3 `:83` (run manifest names tool/runtime observations);
  `CANONICAL_CONTRACTS.md:149-160` (run manifest names tool/runtime observations);
  schema and producer already agree.
- **Disposition (DOCS-ONLY):** add `tool_environment_digest S R` to row `:323`.
- Classification: **DOCS-ONLY**.

### D8-18 — matrix omissions in `space/representation`

- Spec `:325` has neither `representation_status` (schema **required**) nor
  `vector_digest_algorithm`, `vector_encoding`, `vector_length`,
  `accumulation_order`, `failure_reason` (schema optional). Schema:
  `schemas/gate0/run_manifest.json#/$defs/representation/required` +
  `properties`. Producer: `src/gate0/semantic.py:120-145` (pooling
  `MEAN_TARGET_SLOTS`, dtype `float64`, normalization `L2`, metric `COSINE`,
  `representation_status` `SUCCEEDED`/`ZERO_VECTOR`/`NON_FINITE`,
  `accumulation_order "target_tick_ascending_serial"`), projected
  `src/gate0/execution.py:369-403`.
- Authority: memo D5b (`:239`) — the coherent implementation vocabulary is the
  de-facto contract; `CANONICAL_CONTRACTS.md:149-167` (space/representation
  descriptor fields incl. pooling/dimension/dtype/normalization/metric and
  digest); D17 (`ASTRA_DECISION_REGISTER.md:30`).
- **Disposition (DOCS-ONLY):** extend row `:325` with
  `representation_status E R, failure_reason O, vector_digest_algorithm O,
  vector_encoding O, vector_length I O, accumulation_order E O`, and add the
  frozen vocabulary note (D5b values) after `:325`. No schema change (the schema
  is what D5 closed).
- Rejected: delete the extra schema properties to match the matrix — would drop
  provenance the D5 code and tests already depend on; rejected.
- Classification: **DOCS-ONLY**.

### D8-19 — `model_identity` optional in matrix, required in schema

- Spec `:325` `model_identity O`; schema
  `run_manifest.json#/$defs/representation/required` includes `model_identity`;
  producer writes it for the semantic arm only. Q1=A forbids a fabricated model
  descriptor for the metadata arm.
- **Disposition (LEAD-DECISION):** the matrix row describes a *record class* while
  Gate 0 only emits `embedding` representation records. Recommended resolution in
  the decision record: change matrix `model_identity O` → `model_identity R` and
  state that a `metadata_floor` arm is declared in `arms` (D8-15) and **has no
  representation record**; therefore every emitted representation record is an
  embedding record and must name its model identity. Alternative (schema
  `model_identity` → optional) is weaker provenance; rejected. This is derivable
  from Q1=A + D17 + `CANONICAL_CONTRACTS.md:149-160`, but the frozen `O`→`R`
  change needs the Lead's decision record.
- Classification: **LEAD-DECISION** (matrix amendment only; no producer change —
  the producer already emits it).

### D8-20 — matrix omits `discovery_authorization.policy_decision_id`

- Spec `:314` — discovery_authorization row ends at `decision E,
  decision_digest S`; schema requires `policy_decision_id`
  (`schemas/gate0/discovery_authorizations.json#/properties/payload/required`);
  producer writes it (`src/gate0/inventory.py:107`).
- Authority: `AGENTS.md` §14 narrow v1.1.1 erratum — explicitly authorized *"to
  resolve the discovery-authorization / policy-decision envelope contradiction and
  directly dependent schema/ownership wording"*; §3 `:76` row requires each
  discovery attempt to reference its authorization; the two-authorization model in
  `CANONICAL_CONTRACTS.md:115-140`.
- **Disposition (DOCS-ONLY):** add `policy_decision_id S R` to row `:314`. This is
  the one matrix edit directly covered by the existing erratum.
- Classification: **DOCS-ONLY**.

### D8-21 — matrix has no `metric_id` grammar

- Spec `:328` — `metric_id S`; implementation narrows to the dot grammar
  `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$` with `maxLength 128`, local to
  `#/$defs/metric/properties/metric_id` (`schemas/gate0/metrics.json`), because
  the frozen T08 identities are dotted (`docs/plans/2026-09-12-gate0-implementation.md:623-632`,
  plan D7 `:42`). The producer must not rename them
  (`src/gate0/evaluation.py:252-268`, verified 13 ids).
- **Disposition (DOCS-ONLY):** append to row `:328`: *"`metric_id` uses the T08
  dotted identity grammar `^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$`, max length 128;
  the generic opaque-ID grammar of §9.1 does not apply to this field."* No schema
  change.
- Classification: **DOCS-ONLY**.

### D8-22 — `gold_event` merged record vs the D3 split

- Spec `:319` (gold_event, 11 fields) + `:321` (typed_interval) + §3 `:93-95`
  (semantic typed intervals canonical in `gold_events.jsonl`) require two record
  types; the schema has one `record_type const "gold_event"` with the interval
  fields merged (20 required), and the producer emits the merged record
  (`src/gate0/labels.py:121-124`; `evidence_class, stream_index, time_domain,
  origin, start, end, time_base, endpoint_semantics, precision,
  producer_attempt_id, refinement_eligibility` are §9.2-unlisted on the
  gold_event row).
- **Disposition (DOCS-ONLY for the matrix text; CODE-CHANGE pending D3):** D8
  records the split as *decided in principle* by §3 `:93-95` + plan D3 `:38` and
  adds the union note (D8-05); the schema/producer split stays **CODE-CHANGE**
  sequenced after the D8 decision record (memo D3 `:184` already flags this).
  D8 must not claim `gold_events.jsonl` is closed before the split lands.
- Classification: **DOCS-ONLY** (union text) **+ CODE-CHANGE** (pending D3).

### D8-23 — registry `required_payload_fields` inventory drift (see §5)

- Spec §3 `:79` requires *"each file has one owner, one schema version, and a
  content digest"*; the registry is the machine inventory of that surface.
- Observed at S1: `schemas/gate0/registry.json:19-33` listed 9 required fields for
  `run_manifest.json` (schema: 18), 8 for `ranked_candidates.jsonl` (schema: 8 at
  S1 — including `representation_id`), and no representation of the
  `window_sample_manifest.jsonl` union's second member. No Gate-0 test compared the
  registry to the schemas, so the drift was silent.
- **Disposition:** sync the registry to the schemas and add the equality test;
  both are **SETTLED and applied at S2** by decision §D8-6
  (`tests/gate0/unit/test_schemas.py:135`). `window_sample_manifest.jsonl`'s union
  remains a documentation choice: either a `record_type_payload_fields` mapping or
  a header note that union artifacts list only the primary record type — D8 should
  pick one and state it (§5 item 3, still open, DOCS-ONLY).
- Rejected: enforce only the required *count* — would let the two stale entries
  pass with the wrong field names; rejected.
- Classification: **SETTLED at S2** (decision §D8-6) for the two stale entries;
  **DOCS-ONLY** for the union-representation wording.

## 3. Authority verdicts

### Settled by existing authority (no new question needed)

| Item | Authority |
|---|---|
| Metadata vs semantic arm identity; `arm_id` required on candidates; no fabricated model descriptor | Owner Q1=A `D1-D8-decision-memo.md:427`; ASTRA D03 `ASTRA_DECISION_REGISTER.md:16`; plan `:29`, D1 `:36` |
| `arms` registry may be an **optional** run-manifest property | Owner Q3=A `memo:429` (18 required unchanged; documented non-mandated keys optional) + Q1=A `memo:427`, `:354` |
| Artifact-type domain = the 13 filenames; representation vocabulary upper-case; ledger egress fields required | plan D5 `:40`; memo D5a/D5b/D5c `:231-253`; schema/test already closed |
| Multi-record document shape (`records[]`) for source/split manifests | plan D6 `:41`; §3 `:89-99`; memo D6 `:273-303` (wrapper key name is `NOT_FOUND` but producer+registry already agree → confirm in D8, low risk) |
| Eight canonical time-domain values, UPPER_SNAKE serialization | §2 `:53-61`; §9.2 `:331-335`; plan D4 `:39`; producer `src/gate0/temporal.py:153-160` |
| `metric_id` dotted grammar; no producer rename | plan D7 `:42`; `docs/plans/2026-09-12-gate0-implementation.md:623-632`; schema closed after review F3 |
| `uncertainty` is an exact-rational `{start,end}` object | plan D3 `:38`; `schemas/gate0/gold_events.json`; memo D3 `:165-184` |
| Matrix sync scope = field/enum/ownership text only; no experiment constants may change | plan D8 `:43`; memo D8 `:325-332`; `AGENTS.md` §14 |
| Discovery authorization ↔ policy decision envelope (matrix adding `policy_decision_id`) | `AGENTS.md` §14 narrow v1.1.1 erratum; `CANONICAL_CONTRACTS.md:115-140` |
| Record-envelope-per-record (extended to `records[]` items) and run-manifest nested objects are not records | §9.1 `:285-292`, §9.2 `:307`; memo D6; implementation `src/gate0/contracts/types.py:18` |

### Genuinely `NOT_FOUND` / needing the Lead's decision record (no Owner question)

| Item | Why it is not an Owner question | Requested disposition |
|---|---|---|
| ~~`representation_id` conditional + `arms` cross-file enforcement (D8-13)~~ | **Now SETTLED** by the adopted `D8-REPRESENTATION-IDENTITY` §D8-1/§D8-2/§D8-5 — was never an Owner question | no Lead action left except verifying the lane's tests before D8 claims closure |
| `model_identity R` vs matrix `O` (D8-19) — still **open LEAD-DECISION** | Derivable from Q1=A + D17 + CANONICAL §6; schema already requires it for emitted records; representation records are now provably model-backed (decision §D8-2) | Lead decision record: matrix `O`→`R` with the "no metadata representation record" note |
| `reason`/`precision` matrix `E` with no namespace (D8-16) | No namespace exists anywhere; relaxing to `S` is the only non-inventive reading | Docs-only; no decision record beyond D8 itself |
| `records`/`revision_ids` key names (D8-08) | Frozen text never names them (`NOT_FOUND`); producer+registry+schemas already agree | Docs-only; D8 names them |
| `relation` record type + `typed_interval` emission + `run_manifest.windows` removal + `gold_events` split (D8-02, 05, 06, 07, 22) | Already recorded as open implementation deltas (memo D2/D3); D8 syncs text, the code change is separately owned | D8 records as open; CODE-CHANGE lane owns execution |
| Run-manifest optional-projection documentation/trimming (D8-14) | Q3=A preserves provenance; trimming is explicitly not authorized in this wave (`memo:429`) | Docs-only now; trimming = future Lead decision |

**Q1=A status at S2:** the pre-decision contradiction (a synthesized metadata
`representation_id` at `src/gate0/execution.py:446`, no `run_manifest.representations`
record, tautological validator check at `src/gate0/contracts/validator.py:292`) is
**addressed in the working tree** by decision §D8-2/§D8-5, not by D8 text alone.
Two caveats: (1) the lane's test suite was **not executed** by this read-only lane,
so the closure is `NOT_OBSERVED` pending the integrator's run; (2) the §9.2 matrix
row is still required before the spec can claim Q1=A is applied. No other §2 item
contradicts the recorded Owner answers.

## 4. D8 spec edit checklist (exact targets, old → new)

All edits below are **frozen-contract amendments** under the narrow erratum
authority (`AGENTS.md` §14) and must cite
`docs/agent-runs/2026-10-25-g0-schema-closure/D8-representation-identity-decision.md`.
No edit may change a frozen experiment constant (24+8 queries, 2 FPS target ticks,
4 s half-open windows, T08 metric formulas, thresholds, review isolation,
`benchmark_status`/`gate_decision = NOT_RUN` boundary).

| # | File:line target | Old text / field list | New text / field list | Class |
|---|---|---|---|---|
| E1 | `docs/implementation-spec-v1.1.md:307-309` (type suffixes) | `S string, I non-negative integer, R exact rational object, B boolean, E namespaced enum, A array, O object` | add `Z signed integer` (needed for `dts_ticks`) | DOCS |
| E2 | `:311` after matrix header | (no ownership column) | add column **Canonical owner** with the 17 mappings of D8-04 | DOCS |
| E3 | `:314` discovery_authorization | `…decision_digest S` | `…decision_digest S, policy_decision_id S R` | DOCS (erratum) |
| E4 | `:319` gold_event | `assertion_id S R, interval_id S R, query_id S R, revision_id S R, reviewer_id S R, grade E R, uncertainty O, rationale S R, label_version S R, review_status E R, adjudication_ref O` | unchanged fields **+** footnote: gold_event is the claim-bearing record; interval coordinates live in the co-located `typed_interval` record (D8-05/D8-22) | DOCS |
| E5 | `:321` typed_interval | `…precision E, producer_attempt_id S R, refinement_eligibility E` | `…precision S, producer_attempt_id S R, refinement_eligibility E`; add optional `source_frame_identity O, dts_ticks Z O, frame_index I O` **only if** D8-01 identity is moved here instead of `sample_target` (recommended: keep in `sample_target`, so **no** field change here) | DOCS (D8-01 variant note) |
| E6 | `:322` sample_target | `target_id S R, window_id S R, interval_id S R, tick I R, target_offset R R, selected_frame_id O, raw_pts O, normalized_pts O, decoder_ordinal O, presentation_order O, pts_status E R, coverage_status E R, duplicate_reason O` | add `stream_index I O, mapping_ref O O, dts_ticks Z O, frame_index I O, source_frame_identity O O` | DOCS (D8-01) |
| E7 | `:323` attempt | `…retry_of O, failure_refs A R` | add `tool_environment_digest S R` | DOCS (D8-17) |
| E8 | `:325` space/representation | `…model_identity O, …vector_digest O, generation_attempt_id S R` | `model_identity R`; add `representation_status E R, failure_reason O, vector_digest_algorithm O, vector_encoding O, vector_length I O, accumulation_order E O`; add vocabulary note (D5b values) | DOCS + LEAD (model R, D8-19) |
| E9 | `:326` ranked_candidate | `candidate_id S R, query_id S R, representation_id S R, score O, score_status E R, rank O, tie_key O, coverage_status E R, gold_accessed B R` | `candidate_id S R, query_id S R, arm_id S R, window_id S R, representation_id S O†, score O, score_status E R, rank O, tie_key O, coverage_status E R, gold_accessed B R`; footnote `†` = required iff the arm's `representation_kind = embedding`, absent for `metadata_floor`; **do not add** `interval_ref` or any of the seven removed duplicate coordinates (decision §D8-3) | DOCS (decision §D8-3, `ADOPTED`) |
| E10 | `:327` failure/control event | `…reason E R, before_status O, after_status O, authority O, occurred_at S R, idempotency_key O, membership_digest O, payload_ref O` | `reason S R`; add `policy_decision_id S O, destination S O, protocol E O, attempted_bytes I O, transmitted_bytes I O, tool_identity O O, decision E O, outcome E O, payload O O`; add the `EGRESS_BLOCKED` conditional footnote of D8-03 | DOCS (D8-03, D8-16) |
| E11 | `:328` metric | `…metric_id S R, …` | append the T08 grammar sentence of D8-21 | DOCS (D8-21) |
| E12 | after `:329` | (no prose) | add the record-type→file union sentence (D8-05) and the "run-manifest nested members are not records" sentence (D8-09) | DOCS |
| E13 | §9.1 `:285-292` | envelope described as JSONL-only | add the `records[]`/`revision_ids` document rule (D8-08) and the "record" definition (D8-09) | DOCS |
| E14 | §3 `:89-99` | ownership paragraph missing 7 record types | append the missing-owner sentence (D8-04) and the "documented optional projections are not canonical owners" sentence (D8-14) | DOCS |
| E15 | §5 after `:161` | (no sentence on identity presence) | add the D8-01 presence sentence and the `precision` free-descriptor note (D8-16) | DOCS |
| E16 | §7 after `:244` | egress prose | add "these fields are the `EGRESS_BLOCKED` conditional of §9.2:327" cross-reference (D8-03) | DOCS |
| E17 | §9.2 `:306-307` + `:331-335` | normative prohibition + enum rule | add: matrix is the implementation contract; uppercase serialization rule (D8-10); no new namespace invented for `reason`/`precision` | DOCS |
| E18 | `docs/architecture/CANONICAL_CONTRACTS.md:71-112` | lowercase display values | add one-line note: lowercase forms are display aliases, UPPER_SNAKE is serialized | DOCS |
| E19 | `docs/implementation-spec-v1.1.md` §9.2 (new normative note) + §9.1/§3 run-manifest scope | (no `arms` row) | add the optional closed root property `arms` — `[{arm_id S R, representation_kind E R}]`, enum `metadata_floor|embedding`, unique `arm_id`, `additionalProperties:false`, exactly the two D03 arms; cite Q1=A/D03 and state it stays **outside the 18 required keys** (Q3=A) with no `gate0.run_manifest.v2` bump; validator requires the registry whenever ranked/judgment rows exist | DOCS (decision §D8-1) + CODE-CHANGE follow-through |

Ordering constraint the docs writer must preserve: E4/E9/E10/E12 (matrix text)
land under the **adopted** decision record. By S2 the code follow-through for E9
(duplicate removal, conditional `representation_id`, semantic `candidate_id`,
validator FK, registry sync) is **in the working tree**; E6/E7/E8/E10 matrix
additions are still docs-only for fields the schema/producer already emit, and
E4/E12/E19 depend on the not-yet-emitted `typed_interval`/`relation` records
(D8-02/D8-05/D8-22). The matrix text must not claim the unimplemented D2 record
types exist.

## 5. Registry inventory (`schemas/gate0/registry.json`)

**Status: STALE at S1, CORRECTED at S2 by the D8 lane (decision §D8-6).** The
comparison below is the S1 observation that motivated the correction; keep it as
evidence, not as current state.

Command-checked S1 comparison of `required_payload_fields`
(`schemas/gate0/registry.json:19-33`) against each schema's payload required set at
HEAD `7b0a49a4`:

| Artifact | Registry count | Schema payload required count | Verdict |
|---|---|---|---|
| `source_manifest.json` | 12 | 12 (inner `$defs/record/payload`) | **MATCH** |
| `discovery_authorizations.jsonl` | 10 | 10 | **MATCH** |
| `policy_decisions.jsonl` | 10 | 10 | **MATCH** |
| `split_manifest.json` | 6 | 6 (inner `$defs/record/payload`) | **MATCH** |
| `queries.jsonl` | 7 | 7 | **MATCH** |
| `gold_events.jsonl` | 20 | 20 | **MATCH** at HEAD — but **will be wrong** after the D3/D8 union split (then: `gold_event` 11 + `typed_interval` 12) |
| `window_judgments.jsonl` | 9 | 9 | **MATCH** |
| `window_sample_manifest.jsonl` | 7 (`sample_target` set) | 7 (`#/$defs/sample_target_payload`); `typed_interval` branch has 12 | **PARTIAL** — registry does not represent the second union member |
| `run_manifest.json` | 9 | 18 | **STALE** — missing `thresholds`, `runtime`, `sandbox`, `invocations`, `blinding`, `stage_transitions`, `attempts`, `representations`, `repeat_comparisons` |
| `ranked_candidates.jsonl` | 6 | 8 | **STALE** — missing `arm_id`, `window_id` |
| `runtime_and_failure_ledger.json` | 6 (event set) | 6 (`#/$defs/event/required`) | **MATCH** |
| `metrics.json` | 12 (metric set) | 12 (`#/$defs/metric/required`) | **MATCH** |
| `gate_decision.md` | 9 | 9 (prose schema) | **MATCH** (but prose-only, no machine validator) |

Exact corrections (S1 finding; the D8 lane has since applied these to the working
tree — this lane did not edit `registry.json`):
`registry.json`):

1. **APPLIED at S2.** `run_manifest.json`: replace the 9-field list with
   `["schema_version","run_id","gate_owner_id","source_revision_ids","config_digest","dependency_lock_digest","policy_decision_ids","thresholds","runtime","sandbox","invocations","blinding","stage_transitions","attempts","artifact_envelopes","representations","repeat_comparisons","status"]`.
2. **APPLIED at S2** (7 required, `representation_id` moved out of required per
   decision §D8-2; no `interval_ref`). `ranked_candidates.jsonl`: replace with
   `["candidate_id","query_id","arm_id","window_id","score_status","coverage_status","gold_accessed"]`
   (`representation_id` is now conditional/optional per decision §D8-2, so it is
   not in the required inventory; the current format tracks required fields only).
3. `window_sample_manifest.jsonl`: either add a `record_type_payload_fields`
   mapping (`sample_target`: 7, `typed_interval`: 12) or document in the registry
   header that union artifacts list only the primary record type. **Recommend**
   the small format extension, since `gold_events.jsonl` will need the same shape
   after the D3 split.
4. `gold_events.jsonl`: leave as-is for this wave; correction is coupled to the
   D3 union (CODE-CHANGE).
5. `gate_decision.md`: consider adding `schemas/gate0/gate_decision.schema.json`
   (or a verifier check) so the 9 fields are machine-enforced; today the MD
   "schema" is prose.

**Test enforcement:** at S1 **none** — `tests/gate0/unit/test_schemas.py:11-16`
checked only `artifacts`/`schemas` membership, `:24-30` closed shapes, and
`tests/gate1/unit/test_schemas.py:47` compared only the **gate1** registry, so the
two stale Gate-0 entries were unenforced. **At S2 a Gate-0 test exists** —
`tests/gate0/unit/test_schemas.py:135`
`test_registry_required_payload_fields_match_the_closed_schemas`, which asserts
`set(registry["required_payload_fields"]) == set(ARTIFACT_FILENAMES)`, compares each
entry to the schema's actual payload required set, asserts `representation_id` is
absent from the ranked entry (`:154`) and that the run-manifest entry equals
`schema["required"]` (`:164`). This closes the registry-goes-stale gap; the test
run itself is `NOT_OBSERVED` in this lane.
## 6. Post-decision reconciliation (S2) — what changed after the adopted record

`D8-representation-identity-decision.md` (`ADOPTED`) settles the items this memo
had left as Lead-pending. Reconciled status:

| Memo item | Status at S2 |
|---|---|
| D8-11 ranked duplicate removal | **ADOPTED** (§D8-3). S2 schema: 7 required, 11 properties, duplicates + `interval_ref` gone; producer payloads trimmed. `evaluation._intersects` / validator tombstone join / fixture tests must be re-pointed (the lane's test updates exist; run `NOT_OBSERVED`). |
| D8-12 `arm_id`/`window_id` matrix row | **ADOPTED** (§D8-3) — matrix text still pending in the spec. `interval_ref` is **removed**, not added (supersedes plan:36 and the earlier draft of this memo). |
| D8-13 metadata `representation_id` | **SETTLED** (§D8-1/§D8-2/§D8-5): conditional per arm, no synthesized descriptor, non-tautological validator. |
| D8-15 `arms` registry | **SETTLED** (§D8-1): optional closed root property, exactly `arm_id` + `representation_kind`; **no `space_id`** (the Q1=A text was illustrative). |
| D8-4 **semantic `candidate_id`** (new item surfaced by the record) | `candidate_id = representation_id` in the semantic arm (`execution.py:509` S1) conflated candidate and representation identity; decision §D8-4 makes both arms use `opaque_id("candidate", {query_id, arm, window_id})` and requires one-to-one uniqueness. Added here because the field inventory must record it. |
| D8-5 validator | Tautology `if rep.get("representation_id") in ranked_ids or reps:` replaced by real arm-registry/kind/FK/uniqueness/tombstone-via-envelope checks. |
| D8-6 registry | Synced + Gate-0 equality test added (§5 above). |
| **Still open for the Lead** | `model_identity` matrix `O`→`R` (D8-19) — derivable but not covered by the adopted record. |
| **Still docs-only** | D8-01/02/03/05/06/07/08/09/10/14/16/17/18/20/21/22 matrix/scope wording (this memo's §2/§4). |

One precision note on the adopted record: §D8-3's rationale says the typed
interval owning `revision_id` "is canonical in `gold_events.jsonl`". Strictly,
§3 `:93-95` splits that: **semantic** typed intervals are canonical in
`gold_events.jsonl`, while **technical windows and target intervals** are
canonical in `window_sample_manifest.jsonl` (whose `$defs/typed_interval_payload`
carries `revision_id`). D8 text should say "the canonical window/interval record
in `window_sample_manifest.jsonl` (semantic intervals in `gold_events.jsonl`)"
so the docs writer does not make gold_events the owner of technical windows.

Concurrent-lane caveat: the S2 state was observed while another lane edited the
same worktree; line numbers in §1/§2 for `execution.py` and `validator.py` are S1
and have drifted. Use function names to relocate. This lane executed **no** tests
and made **no** source edits.


## 7. Non-claims and residual risk

- This memo is an inventory and disposition record. It does **not** apply any
  edit, does not prove the 13/13 closure, and does not claim Gate-0 PASS.
- The `gold_events`/`typed_interval` split, the `relation` record type, the
  `typed_interval` producer, the removal of `run_manifest.windows` remain **OPEN**
  code changes; the matrix must not claim they exist. The ranked-candidate field
  cleanup and the `arms`/conditional-`representation_id` work are **in the working
  tree at S2 but not verified by this lane** (no tests run).
- Residual dependency found at S2: ranked-candidate mapping evidence reaches
  `evaluation._intersects` via the `run_manifest.windows` **projection** rather than
  the canonical `window_sample_manifest.jsonl` record (see D8-11/§6); either the
  producer should resolve through the sample-manifest record or D8 must record the
  projection as an accepted residual (D8-07).
- D8 text must cite `docs/agent-runs/2026-10-25-g0-schema-closure/D8-representation-identity-decision.md`
  for every ranked-candidate/`arms`/registry amendment and must not restate
  `interval_ref` (removed) or a `space_id`-bearing `arms` entry (not adopted).
- Baseline test status and the 13/13 verifier result are reported in
  `docs/agent-runs/2026-10-25-g0-schema-closure/task7-final-verification.md`
  (750 passed; `--schema-payloads` 13/13; `report` rc 20 `NOT_RUN`); this memo did
  not re-run the suite, so it does not re-assert those numbers as re-VERIFIED.
- No real/protected archive media, model download, provider call, cloud egress,
  or Gate promotion was performed.
