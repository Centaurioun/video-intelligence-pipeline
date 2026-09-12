# Issue #9 recovery — T01 test-oracles lane memo

## Preflight tuple

| Field | Observed |
|---|---|
| Run/lane | `run-20260912-issue9-recovery` / `t01-test-oracles` |
| Branch/worktree | `agent/run-20260912-issue9-recovery/t01-test-oracles` / `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/issue10-recovery/t01-test-oracles` |
| Base SHA | `594fa1930fee995d5449a23af3f5461b8d0edcd4` |
| Model/reasoning | VERIFIED `gpt-5.6-luna` / `medium` |
| Mode | REVIEW_ONLY; memo only; no code/schema/test edits |
| Authorities | recovery task; implementation plan T01; v1.1 §9; v1.1.1 erratum |
| Current surfaces | `NOT_OBSERVED`: `src/gate0/`, `schemas/gate0/`, `tests/gate0/` absent at base |
| Pytest evidence | `NOT_OBSERVED`; no pytest command in this review-only lane |
| Network/package activity | None |

## Literal RED/GREEN/REFACTOR gate

Authoritative scoped command: `python -m pytest tests/gate0/unit/test_identity.py tests/gate0/unit/test_canonical_json.py tests/gate0/unit/test_schemas.py -q`.
Authoritative verifier: `python scripts/verify-gate0.py --schemas --foreign-keys --artifact-count=13`.

| Phase | Required observation |
|---|---|
| RED | Before production behavior: intended assertion failures for identity, finite/order canonical JSON, field schema, unknown field, envelope/digest, FK, and 13-file count; not import/collection failure. |
| GREEN | Same command: every valid golden round-trips byte-identically; every invalid golden fails at stable error path/category. |
| REFACTOR | Shared helpers extracted only after GREEN; same command remains green, then verifier passes. |

The preserved Issue #9 T01 reviews report unavailable pytest and manual/compile
substitution. That is not RED/GREEN/REFACTOR evidence; current state remains
`NOT_OBSERVED`.

## Envelope, identity, canonical JSON, and digest oracles

Every JSONL record has exactly: `record_id`, `record_type`,
`record_schema_version`, `record_digest`, `payload`. Every file envelope has
exactly: `artifact_id`, `artifact_type`, `schema_version`, `digest_algorithm`,
`payload_digest`, `producer_attempt_id`, `input_artifact_refs`,
`policy_decision_id`, `retention_class`, `availability_status`, `created_at`.
`input_artifact_refs` contains typed objects exactly
`artifact_id/payload_digest/artifact_type`, not strings. Unknown/missing fields
fail; record type must be owned by its schema.

Canonical JSON is UTF-8 RFC-8785-style, lexicographic keys, no insignificant
whitespace, finite numbers only; JSONL is LF-terminated and bytewise sorted by
record ID. Record digest hashes canonical payload with itself omitted; file
digest hashes ordered canonical lines including LF and excludes envelope fields
and its own digest. SHA-256 and lowercase `[0-9a-f]{64}` are mandatory, with
payload binding. `schema_version` must equal the registered version and
`created_at` must be a valid canonical timestamp. Reject NaN/infinities,
noncanonical numbers, CRLF, wrong line order, wrong digest scope, and uppercase
or short digests. Markdown gate-decision digest covers exact UTF-8 LF text
after trailing-whitespace removal.

All IDs use one syntax: `[a-z0-9][a-z0-9_-]{0,127}`. Hyphens and repeated
underscores are legal; digest-shaped IDs are not a replacement. Arrays are
unique and bytewise sorted except explicitly ordered discovery scope.

## Complete field-level schema matrix

`R` fields are required. `O` fields are optional and omitted when unavailable;
null is accepted only where the closed shape explicitly allows it. Required
unavailable observations use `NOT_OBSERVED`, never arbitrary null. All fields
not listed are rejected.

| Artifact/record | Required payload fields | Optional fields | Negative golden categories |
|---|---|---|---|
| source_manifest / occurrence-revision | occurrence_id, revision_id, content_id, locator, byte_count integer >=0, digest_algorithm, content_digest, stream_refs array, probe_ref, discovery_authorization_id, source_status enum, relation_ids array | custody | missing/bad ID; negative/string count; bad digest/status; scalar array; unknown |
| discovery_authorizations / discovery-authorization | discovery_authorization_id, occurrence_scope array, locator_scope array, authority, purpose, operations enum array, expires_at, decision enum, decision_digest, scalar policy_decision_id | custody; never embedded PolicyDecision | missing/unknown FK; embedded decision; bad operation/time/digest; unknown |
| policy_decisions / policy-decision | policy_decision_id, ordered revision_scope array, purpose, sensitivity_consent enum, allowed_artifact_types array, retention_class enum, expires_at, egress_manifest_digest, decision enum, effective_at_use boolean | provider_model_boundary, nullable revocation_ref | bad purpose/decision/retention; wrong types; nonboolean; bad time/digest; unknown |
| split_manifest / split-allocation | split_version, relation_component_id, allocation enum, frozen_at, relation_inventory_digest, leakage_status enum | none | bad enum/digest/time; unknown |
| queries / query | query_id, text, family enum, presence enum, split enum, query_version, query_version_digest | none | wrong text/enum/digest; unknown |
| gold_events / gold-event | assertion_id, interval_id, query_id, revision_id, reviewer_id, grade enum, rationale, label_version, review_status enum | uncertainty, adjudication_ref | bad grade/FK/status; missing reviewer/rationale; unknown |
| window_judgments / window-judgment | judgment_id, assertion_id, query_id, window_id, arm_id, reviewer_id, grade enum, ambiguity enum, review_status enum | adjudication_ref | bad enum/FK; missing reviewer; unknown |
| window_sample_manifest / typed-interval | interval_id, revision_id, stream_index integer >=0, time_domain enum, exact rational origin/start/end/time_base, endpoint_semantics enum, precision enum, producer_attempt_id, refinement_eligibility enum | mapping_ref | float rational; end < start; bad domain/time; unknown |
| window_sample_manifest / sample-target | target_id, window_id, interval_id, tick integer, exact rational target_offset, pts_status enum, coverage_status enum | selected_frame_id, raw_pts, normalized_pts, decoder_ordinal, presentation_order, duplicate_reason, mapping_ref | bad tick/rational/status; mapping iff normalized PTS; unknown |
| run_manifest / attempt | attempt_id, run_id, stage enum, idempotency_key, input_digest, config_digest, started_at, exit_code integer, stage_status enum, output_artifact_refs array, failure_refs array | policy_decision_id, ended_at, retry_of | bad status/time; ended before start; untyped ref; bad digest; unknown |
| ranked_candidates / ranked-candidate | candidate_id, query_id, representation_id, score_status enum, coverage_status enum, gold_accessed boolean | score, rank, tie_key | nonfinite score; noninteger rank; bad enum/boolean; unknown |
| runtime_and_failure_ledger / failure-control event | event_id, event_type enum FAILURE/RETRY/EGRESS_BLOCKED/INVALIDATION/ROLLBACK/TOMBSTONE/SECRET_SCAN, attempt_id, affected_refs array, reason enum, occurred_at | before_status, after_status, authority, idempotency_key, membership_digest, payload_ref | bad event/reason/time; untyped refs; bad membership digest; unknown |
| metrics / metric | metric_id, query_version_digest, gold_version_digest, judgment_version_digest, ranking_digest, baseline_digest, population_id, numerator integer >=0, denominator integer >=0, calculation_version, benchmark_status enum, validity enum | none | bad count/lineage/status; unknown |
| gate_decision / gate-decision | run_id, benchmark_status enum, gate_decision exactly PASS/FAIL/INVALID_PROTOCOL/NOT_RUN, stop_reason enum, metrics_digest, threshold_digest, authority, reviewers array, decided_at | none | unapproved value; bad digest/time; missing reviewer; whitespace/CRLF/metadata; unknown |

Every row requires a checked-in valid golden and the listed negative cases;
JSON Schema alone is insufficient for nested types/enums/finite numbers,
optional/null rules, record ownership, and unknown-field rejection.

## Cross-file FK/cardinality/purpose matrix (v1.1.1)

Validation must inspect candidate payloads and both discovery envelopes before
atomic publication. An empty refs map or ad-hoc list comparison is insufficient.

| Case | Golden fixture | Expected |
|---|---|---|
| CF-01 | One ALLOW/DISCOVER decision, exact allowed types `(source_manifest, discovery_authorization)`, one revision; one row and both envelopes share scalar ID | VALID |
| CF-02 | One ALLOW/DISCOVER decision covers multiple ordered revisions including excluded-after-probe; scope matches source manifest exactly | VALID |
| CF-03 | Per-row decision set / one decision per source row | INVALID_PROTOCOL: one decision per T02 attempt |
| CF-04/05 | Missing or unknown policy FK in row/envelope | INVALID_PROTOCOL before publication |
| CF-06 | Duplicate decision owner/record | INVALID_PROTOCOL |
| CF-07 | Scope membership or order differs from source-manifest tuple | INVALID_PROTOCOL |
| CF-08 | Purpose PROCESS/CACHE_READ/PROJECTION_READ | INVALID_PROTOCOL |
| CF-09 | DENY/EXPIRED/REVOKED or expired-at-use | INVALID_PROTOCOL/fail closed |
| CF-10 | Allowed types missing/extra/not exact | INVALID_PROTOCOL |
| CF-11 | Authorization embeds/copies PolicyDecision | INVALID_PROTOCOL |
| CF-12 | Discovery rows/envelopes use different scalar IDs | INVALID_PROTOCOL |
| CF-13/14/15 | Discovery decision presented to PROCESS/CACHE_READ/PROJECTION_READ | REJECT purpose mismatch |
| CF-16 | Distinct decision with matching non-discovery purpose | VALID only for that purpose |
| CF-17 | HASH/PROBE context under discovery decision | VALID after mapping to DISCOVER |
| CF-18/19 | Unresolved ref or resolved ref with wrong payload digest | INVALID_PROTOCOL |
| CF-20 | Duplicate IDs/refs or unsorted arrays | INVALID_PROTOCOL |

Invalid cases must prove no discovery artifact is published. `policy_decisions`
is the sole owner of every PolicyDecision; authorization rows contain only the
scalar FK. Discovery never authorizes PROCESS, CACHE_READ, or PROJECTION_READ.

## Registry/count/digest oracles

The registry must contain exactly these 13 runtime files: `source_manifest.json`,
`discovery_authorizations.jsonl`, `policy_decisions.jsonl`, `split_manifest.json`,
`queries.jsonl`, `gold_events.jsonl`, `window_judgments.jsonl`,
`window_sample_manifest.jsonl`, `run_manifest.json`, `ranked_candidates.jsonl`,
`runtime_and_failure_ledger.json`, `metrics.json`, and `gate_decision.md`.
Missing, duplicate, renamed, or fourteenth file fails `--artifact-count=13`;
T00 config is not counted. Valid round trips are byte-identical; payload
mutation changes its bound digest; envelope-only mutation cannot change it.

## Disposition

This is a review-only contract map, not implementation acceptance. At base
`594fa1930fee995d5449a23af3f5461b8d0edcd4`, implementation, fixtures, pytest,
and verifier output are `NOT_OBSERVED`. T01 cannot be unblocked until the
exact RED→GREEN→REFACTOR sequence, all field-level/cross-file goldens, and
fresh verifier output are durable on canonical main.

