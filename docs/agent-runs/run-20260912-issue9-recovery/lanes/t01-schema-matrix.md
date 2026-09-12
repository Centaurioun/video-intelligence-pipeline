# T01 schema matrix — Issue #9 recovery

## Identity and preflight

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue10-recovery/t01-schema-matrix
branch=agent/run-20260912-issue9-recovery/t01-schema-matrix
base_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
head_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue9-recovery/lanes/t01-schema-matrix.md
```

Run: `run-20260912-issue9-recovery`; lane: `t01-schema-matrix`.
Effective model: `gpt-5.6-luna`; reasoning: `medium` (Luna Medium).
No canonical implementation files were changed.

## Authority and global rules

The contract is the combination of `docs/implementation-spec-v1.1.md`, the
narrow overlay `docs/implementation-spec-v1.1.1-erratum.md`, and the
field-complete handoff in `docs/plans/2026-09-12-gate0-implementation.md`.
The overlay wins only for policy ownership/cardinality/scope/purpose, CLI, and
gate-decision wording. The plan's normative handoff supersedes shorthand where
it names a required implementation field.

There are exactly 13 result artifacts. `config/gate0/default.json` is a
control input and `schemas/gate0/config.json` is not a result artifact. The
registry must have exactly one closed entry for each result filename and each
entry points to exactly one schema file. Unknown object fields are rejected at
every nesting level; no alternate aliases or open extensions are accepted.

All IDs use the one opaque syntax: lowercase ASCII
`[a-z0-9][a-z0-9_-]{0,127}`. All digest fields are lowercase `[0-9a-f]{64}`
and use SHA-256 unless a field explicitly names another algorithm (the
algorithm field is still required). Required fields are non-null. Optional
fields are omitted when unavailable unless the owning row explicitly permits
`null`; null never means zero, absent, or `NOT_OBSERVED`. JSON finite-number
rules reject NaN, positive/negative infinity, and non-finite numeric values;
integer fields are JSON integers, not numeric strings. Arrays are unique and
bytewise sorted where they represent IDs/refs; record JSONL is ordered by
`record_id` bytewise.

Every artifact has one logical `ArtifactEnvelope` in the canonical
`run_manifest.json` owner (it is not an undocumented payload header or
sidecar): required fields are `artifact_id`, `artifact_type`, `schema_version`,
`digest_algorithm`, `payload_digest`, `producer_attempt_id`,
`input_artifact_refs`, `policy_decision_id`, `retention_class`,
`availability_status`, and `created_at`. `ArtifactRef` is exactly
`{artifact_id, payload_digest, artifact_type}`. The artifact payload digest is
SHA-256 over the ordered canonical payload bytes (for JSONL, canonical lines
including LF bytes; for `gate_decision.md`, exact UTF-8 LF bytes with trailing
whitespace removed); envelope fields are excluded. JSON objects use
RFC-8785-style canonical UTF-8 bytes. A JSONL line additionally requires
`record_id`, `record_type`, `record_schema_version`, `record_digest`, and
`payload`; `record_digest` hashes the canonical payload with `record_digest`
omitted. Every timestamp is an RFC-3339-style serialized string with an
explicit timezone/offset and valid calendar/time components; `created_at`,
`started_at`, `ended_at`, `event_time`, and other `*_at` fields must parse and
must obey the owning temporal ordering rules. Schema versions are non-empty
strings and must equal the registry/declared schema version; a missing,
unknown, or mismatched version is invalid.

## Artifact-to-record matrix

The following is the complete field-level contract. `R` means required and
non-null; `O` means optional and omitted when unavailable; `N` means an
explicit nullable field allowed by the contract. Fields not shown are
prohibited. Every JSONL record also has the JSONL record envelope above, and
all artifacts have the logical artifact envelope above.

| Result artifact | Canonical payload records and exact fields | Enums / finite-number and conditional rules |
|---|---|---|
| `source_manifest.json` | `occurrence_revision`: R `occurrence_id:S`, `revision_id:S`, `content_id:S`, `locator:S`, `byte_count:I>=0`, `digest_algorithm:S`, `content_digest:S`, `stream_refs:A`, `probe_ref:S`, `discovery_authorization_id:S`, `source_status:E`, `relation_ids:A`; O `custody:O`. The owning source payload also contains the typed source relations (`relation`) and their typed intervals/probe evidence as the canonical embedded records; no independent relation artifact exists. | `source_status` is the declared source-preservation/inclusion status and must not be conflated with stage/provider/assertion status. `byte_count` is finite non-negative integer. `stream_refs`, `relation_ids` are unique sorted IDs. Every revision joins occurrence/content and the discovery decision; locator is not identity. |
| `discovery_authorizations.jsonl` | `discovery_authorization`: R `discovery_authorization_id:S`, `occurrence_scope:A`, `locator_scope:A`, `authority:S`, `purpose:S`, `operations:E[]`, `expires_at:S`, `decision:E`, `decision_digest:D`; O `custody:O`, and required scalar `policy_decision_id:S` under v1.1.1. No embedded/copy `PolicyDecision` object is permitted. | `operations` are only `DISCOVER`, `HASH`, `PROBE`; discovery purpose is `DISCOVER`; `decision` is `ALLOW|DENY|EXPIRED|REVOKED`. Arrays are unique bytewise sorted. `policy_decision_id` must be the one T02 discovery decision for the attempt. |
| `policy_decisions.jsonl` | `policy_decision`: R `policy_decision_id:S`, `revision_scope:A`, `purpose:E`, `sensitivity_consent:E`, `allowed_artifact_types:A`, `retention_class:E`, `expires_at:S`, `egress_manifest_digest:D`, `decision:E`, `effective_at_use:B`; O `provider_model_boundary:S`, `revocation_ref:S` (nullable only here: `S|N`). | `purpose` is closed: `DISCOVER|HASH|PROBE|PROCESS|CACHE_READ|PROJECTION_READ` in the record contract, with HASH/PROBE discovery suboperations mapping to purpose `DISCOVER` under the erratum. `decision` is `ALLOW|DENY|EXPIRED|REVOKED`; retention is `SOURCE_REFERENCE|DERIVED_REPLAYABLE|DERIVED_RESTRICTED|AUDIT_MINIMUM|TOMBSTONE`. `revision_scope` is a unique ordered ID tuple. `effective_at_use` is boolean, never inferred from expiry. |
| `split_manifest.json` | `split_allocation`: R `split_version:S`, `relation_component_id:S`, `allocation:E`, `frozen_at:S`, `relation_inventory_digest:D`, `leakage_status:E`. The frozen relation-component inventory and allocation are the payload; no duplicate relation object is emitted. | `allocation` is the declared development/evaluation allocation enum (`DEVELOPMENT|EVALUATION`); `leakage_status` is the declared leakage outcome (`VALID|INVALID`). `frozen_at` parses as timestamp. Components are unique and cannot cross splits. |
| `queries.jsonl` | `query`: R `query_id:S`, `text:S`, `family:E`, `presence:E`, `split:E`, `query_version:S`, `query_version_digest:D`. | `family` is the four positive families (`APPEARANCE|VISIBLE_ACTION|INTERACTION|SCENE_COMPOSITION_CAMERA_MOVEMENT`) with the declared absent/development handling; `presence` is `POSITIVE|ABSENT`; `split` is `DEVELOPMENT|EVALUATION`. Text is unchanged and non-empty. Required population is 24 positive + 8 absent evaluation queries and 8 development queries. |
| `gold_events.jsonl` | `gold_event`: R `assertion_id:S`, `interval_id:S`, `query_id:S`, `revision_id:S`, `reviewer_id:S`, `grade:E`, `rationale:S`, `label_version:S`, `review_status:E`; O `uncertainty:O`, `adjudication_ref:S`. The typed interval envelope is canonical in this claim-bearing record. | `grade` is `0|1|2`; `review_status` is `UNREVIEWED|ACCEPTED|REJECTED|AMBIGUOUS`; uncertainty is an exact finite interval/value object when supplied. Assertion evidence class is one of `MEASURED|MATCHED|VISUALLY_OBSERVED|AUDIO_OBSERVED|EDITORIAL_INFERENCE`; labels are semantic and ranking cannot read this artifact. |
| `window_judgments.jsonl` | `window_judgment`: R `judgment_id:S`, `assertion_id:S`, `query_id:S`, `window_id:S`, `arm_id:S`, `reviewer_id:S`, `grade:E`, `ambiguity:E`, `review_status:E`; O `adjudication_ref:S`. The assertion/evidence envelope is in the claim-bearing record. | `grade` is the declared judgment grade `0|1|2`; `ambiguity` is the closed declared ambiguity enum (`NONE|UNCERTAIN|AMBIGUOUS`); review status is `UNREVIEWED|ACCEPTED|REJECTED|AMBIGUOUS`. This is post-ranking blinded input, not gold truth; one-reviewer runs are exploratory only. |
| `window_sample_manifest.jsonl` | Canonical `sample_target` wire row: R `target_id:S`, `window_id:S`, `interval_id:S`, `tick:I>=0`, `target_offset: R={numerator:I, denominator:I>0}`, `pts_status:E`, `coverage_status:E`; O `raw_pts:O={ticks:I, time_base_num:I, time_base_den:I>0}`, `normalized_pts:O={numerator:I, denominator:I>0}`, `selected_frame_id:S`, `decoder_ordinal:I>=0`, `presentation_order:I>=0`, `duplicate_reason:S`, conditional `mapping_ref:S`. | `pts_status` is `VALID|MISSING|NON_MONOTONE|DISCONTINUOUS|OUT_OF_RANGE|WRONG_STREAM|AMBIGUOUS`; `coverage_status` is `PLANNED|SELECTED|FAILED|OMITTED|QUARANTINED|EMPTY`. `mapping_ref` is required iff `normalized_pts` is present and is absent otherwise; no null/empty-string substitute. Rational objects are reduced exact integers; no float selection. Every planned target has exactly one terminal disposition. |
| `run_manifest.json` | Closed top level: R `schema_version:S`, `run_id:S`, `gate_owner_id:S`, `source_revision_ids:A`, `config_digest:D`, `dependency_lock_digest:D`, `policy_decision_ids:A`, `thresholds:O`, `runtime:O`, `sandbox:O`, `invocations:A`, `blinding:O`, `stage_transitions:A`, `attempts:A`, `artifact_envelopes:A`, `representations:A`, `repeat_comparisons:A`, `status:E`; O/N `stop_reason:S|N`. `Thresholds`: six non-negative integer numerator/denominator pairs (`semantic_hit_at_10_num/den`, `paired_lift_num/den`, `family_hit_at_10_num/den`). `RuntimeIdentity`: R `python_version`, `os_release_digest`, `runtime_executable_digest`, `dependency_lock_digest`, `config_digest`, `blas_thread_control_digest`, `tool_environment_digest` (all S/D as applicable). `InvocationRecord`: R `invocation_id:S`, `attempt_id:S`, `runtime_digest:D`, `provider_status:E`; O/N `requested_model:S|N`, `resolved_model:S|N`, `processor_digest:D|N`, `output_ref:ArtifactRef|N`. `AttemptRecord`: R `attempt_id:S`, `run_id:S`, `stage:E`, `idempotency_key:S`, `input_digest:D`, `config_digest:D`, `started_at:S`, `exit_code:I`, `stage_status:E`, `output_artifact_refs:A`, `failure_refs:A`, `tool_environment_digest:D`; O/N `policy_decision_id:S|N`, `ended_at:S|N`, `retry_of:S|N`. `StageTransitionRecord`: R `transition_id:S`, `run_id:S`, `attempt_id:S`, `stage:E`, `from_status:E`, `to_status:E`, `input_digest:D`, `config_digest:D`, `event_time:S`, `failure_event_ids:A`; O/N `policy_decision_id:S|N`. `SandboxAttestation`: R `bwrap_path:S`, `bwrap_version:S`, `bwrap_digest:D`, `interpreter_path:S`, `interpreter_version:S`, `interpreter_digest:D`, `read_only_mounts:A`, `writable_mounts:A`, `clearenv:B`, `net_unshared:B`, `argv_digest:D`, `mount_policy_digest:D`, `child_network_sentinel:B`. `BlindingBinding`: R `mapping_version:S`, `blind_mapping_digest:D`, `token_map:A` of `{blind_arm_token:S, arm_id:S}`, `reviewer_count:I>0`, `reviewer_visible_fields:A`, `reviewer_hidden_fields:A`, `access_scope:E`. `RepeatComparisonRecord`: R `comparison_id:S`, `attempt_id:S`, `mode:E`, `expected_input_digest:D`, `observed_input_digest:D`, `equal:B`, `evidence_state:S`, `source_revision_ids:A`, `metrics_digest:D`, `created_at:S`; O/N `first_difference:S|N`. `RepresentationRecord`: see below. | Status namespaces are closed: stage `PLANNED|RUNNING|SUCCEEDED|PARTIAL|FAILED|CANCELLED|BLOCKED`; provider `SUCCESS|PARTIAL|FAILED|UNSUPPORTED|ESCALATED`; benchmark `PLANNED|VALID|INVALID_PROTOCOL|PASS|FAIL|NOT_RUN`; availability `AVAILABLE|QUARANTINED|CLEANUP_PENDING|CLEANED|TOMBSTONED`; `access_scope=T08_only`; repeat mode `frozen-index|full-pipeline`. All digest strings lowercase 64-hex. `stop_reason` is nullable only because a successful run may have none. |
| `ranked_candidates.jsonl` | `ranked_candidate`: R `candidate_id:S`, `query_id:S`, `representation_id:S`, `score_status:E`, `coverage_status:E`, `gold_accessed:B`; O/N `score:R|N`, `rank:I>=1|N`, `tie_key:O`. | `score_status` is the declared finite-score status (`FINITE|FAILED|NON_FINITE|ZERO_VECTOR|EMPTY`); `coverage_status` uses `PLANNED|SELECTED|FAILED|OMITTED|QUARANTINED|EMPTY`. A rank-eligible row has finite score and rank; failed/non-finite rows have status and no primary score/rank. `gold_accessed` must be false. Total ordering uses finite score, revision ID, reduced rational window start, window ID, candidate ID; collisions are invalid. |
| `runtime_and_failure_ledger.json` | `failure/control event`: R `event_id:S`, `event_type:E`, `attempt_id:S`, `affected_refs:A`, `reason:E`, `occurred_at:S`; O/N `before_status:S|N`, `after_status:S|N`, `authority:S|N`, `idempotency_key:S|N`, `membership_digest:D|N`, `payload_ref:ArtifactRef|N`. The ledger also owns target accounting, egress, invalidation, rollback, tombstone, retry, and secret-scan records as this same closed event family. | `event_type` is `FAILURE|RETRY|EGRESS_BLOCKED|INVALIDATION|ROLLBACK|TOMBSTONE|SECRET_SCAN`. Numeric byte/count/resource values, where present in the event payload, are finite non-negative integers; `EGRESS_BLOCKED` requires `transmitted_bytes=0` and no payload. Invalidation membership is a closed bytewise-sorted artifact-ID set with digest SHA-256 of LF-joined IDs. Tombstones are non-searchable and contain no raw payload/pixels/query text/credentials/unauthorized locator. |
| `metrics.json` | `metric`: R `metric_id:S`, `query_version_digest:D`, `gold_version_digest:D`, `judgment_version_digest:D`, `ranking_digest:D`, `baseline_digest:D`, `population_id:S`, `numerator:I>=0`, `denominator:I>0`, `calculation_version:S`, `benchmark_status:E`, `validity:E`; arm/population-specific fields are part of the closed metric record, not open extras. | `benchmark_status` is `PLANNED|VALID|INVALID_PROTOCOL|PASS|FAIL|NOT_RUN`; `validity` is the declared validity outcome (`VALID|INVALID_PROTOCOL|NOT_RUN`). Numerator <= denominator for binary metrics. Required IDs/formulas: `hit_at_10.metadata`, `hit_at_10.semantic` over `evaluation_positive_24`, denominator 24; `paired_lift.semantic_minus_metadata` denominator 24; family metrics use six-query family population; absent diagnostics use `evaluation_absent_8` and never alter the primary denominator. |
| `gate_decision.md` | UTF-8 LF Markdown payload with the logical gate-decision record: R `run_id:S`, `benchmark_status:E`, `gate_decision:E`, `stop_reason:E`, `metrics_digest:D`, `threshold_digest:D`, `authority:S`, `reviewers:A`, `decided_at:S`. No other fields/sections may be treated as schema fields. | `gate_decision` is exactly `PASS|FAIL|INVALID_PROTOCOL|NOT_RUN`; benchmark status is the closed namespace above. `report` is the sole publisher and T08 owns metrics. Authority must equal `config.gate0.default.json.policy.gate_owner_id` and copied run-manifest `gate_owner_id`. Digest covers exact normalized UTF-8 LF bytes. |

### Representation subrecord (required inside `run_manifest.json`)

`RepresentationRecord` is closed and has R `space_id:S`,
`representation_id:S`, `revision_id:S`, `window_id:S`,
`sampling_manifest_digest:D`, `model_identity:S` (or declared
`NOT_OBSERVED` value where the model is unavailable), `processor_digest:D`,
`preprocessing_digest:D`, `pooling:E`, `dimension:I>0`, `dtype:E`,
`normalization:E`, `metric:E`, `generation_attempt_id:S`,
`representation_status:E`, and `failure_reason:S` only when failed. A
rank-eligible record additionally requires `vector_digest:D`,
`vector_digest_algorithm=SHA-256`, `vector_encoding=float64_le_row_major`,
`vector_length:I>0`, and `accumulation_order:E`; failed/zero/non-finite records
must omit `vector_digest` and require `representation_status` plus
`failure_reason`. `ranked_candidates.representation_id` is its sole join; no
vector sidecar or independent digest reference is allowed. Vector digest is
SHA-256 over exact little-endian IEEE-754 float64 row-major bytes, not JSON.

## Validation conclusions and unresolved limits

1. The complete machine-checkable T01 contract is closed at the field and
   nesting level above. The JSON Schema files are necessary but not sufficient:
   cross-file FK, cardinality, digest scope, policy purpose, target
   conservation, and status-precedence checks belong in the executable
   validator/verifier.
2. v1.1.1 changes the discovery graph decisively: one discovery
   `PolicyDecision` per T02 attempt covers the complete ordered revision tuple;
   every authorization row and both discovery artifact envelopes reference
   that one ID; no row-level decisions and no embedded duplicated decision.
3. Spec text leaves a few enum spellings for source status, ambiguity,
   score-status, pooling/dtype/normalization/metric, and some detailed
   failure reasons to the future closed registry. Implementations must choose
   one registry spelling and reject all others; they must not widen the
   contract or silently accept aliases. This is a contract-definition gap to
   resolve in the main-agent T01 matrix before schema files are written, not a
   reason to infer permissive values.
4. Runtime observations, actual Python/pytest availability, fixture behavior,
   and implementation presence are `NOT_OBSERVED` by this review lane.

## Evidence commands

- `sed -n '1,260p' docs/implementation-spec-v1.1.md`
- `sed -n '1,260p' docs/implementation-spec-v1.1.1-erratum.md`
- `sed -n '1,300p' docs/architecture/CANONICAL_CONTRACTS.md`
- `sed -n '1,180p' docs/audits/ISSUE9_RECOVERY_AND_T01_UNBLOCK_TASK.md`
- `sed -n '1,220p' docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`
- `sed -n '1,960p' docs/plans/2026-09-12-gate0-implementation.md`

## Verdict

`COMPLETE_REVIEW_ONLY`: the field-level matrix, global null/finite/unknown
rules, artifact envelopes, and plan-authorized representation/sample/run
record extensions are persisted here. No implementation or test claim is made.
