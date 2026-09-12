# Issue 11 — T01 schema/contract lane review

## Handoff identity

| Field | Value |
|---|---|
| Run/lane | `run-20260912-issue11` / `schema-contract` |
| Worktree/branch | `.worktrees/issue11/schema-contract` / `agent/run-20260912-issue11/schema-contract` |
| Base SHA | `a79df90cf12f6e448c1e30ee1eeb29684a37cdaf` |
| Mode | `REVIEW_ONLY`; memo-only write scope |
| Effective model | `gpt-5.6-luna` / `medium` (VERIFIED by task handoff) |
| Candidate reviewed | preserved `codex/issue9-gate0`, final contract commit `970a3ad` (schema follow-up `fa1c7e2`) |
| Runtime/test evidence | `NOT_OBSERVED` in this lane; candidate was not checked out or executed |

## Verdict

`T01_SCHEMA_CONTRACT_NEEDS_REMEDIATION`. The preserved candidate is a bootstrap
scaffold, not an implementation of the frozen 13-artifact contract. It has a
13-name registry, a small `ArtifactRef`/`ArtifactEnvelope` dataclass, basic
canonical JSON/ID/digest helpers, and a shallow record checker. It does not
provide the exact field matrix, closed nested schemas, artifact-envelope
binding, or executable cross-artifact FK/cardinality/purpose validation.
The candidate's `validate_artifact_set()` accepts caller-supplied policy-ID
lists instead of inspecting typed candidate artifacts and both discovery
envelopes; this is the previously identified vacuous FK defect and must not be
carried forward.

## Exact field-matrix gap matrix

Legend: **missing** = required contract surface absent; **wrong** = present
but contract shape/semantics are not the required ones; **partial** = a
shallow check exists but does not establish the contract.

| Artifact | Candidate state | Required remediation / owner suggestion |
|---|---|---|
| `source_manifest.json` | **wrong/partial**. `PAYLOAD_FIELDS` has occurrence/revision scalar fields only; the JSON Schema is only a generic record envelope. No typed source relations, stream/probe evidence shape, custody/preservation state, source-status registry, relation joins, or discovery-decision scope check. | T01 schema/types owner: closed occurrence/revision + embedded relation/interval/probe shapes; inventory/FK validator: occurrence→revision→content and authorization joins, ordered revision tuple. |
| `discovery_authorizations.jsonl` | **missing/wrong**. Candidate required fields omit v1.1.1 scalar `policy_decision_id`; no prohibition on embedded `PolicyDecision`; operations/purpose/decision constraints are not schema-enforced. | T01 schema owner: add exact row shape and reject embedded decision. FK/policy validator: one discovery decision per T02 attempt, all rows same scalar ID, exact scope/allowed types, fail-closed publication. |
| `policy_decisions.jsonl` | **partial**. Required names are listed, but no closed purpose mapping, sensitivity/consent enum, ordered revision scope, effective-at-use semantics, expiry/revocation use check, or exact allowed artifact type rule. `revocation_ref`/`provider_model_boundary` are absent from the payload allowlist. | T01 schema/types owner: closed `PolicyDecision` and `PolicyUseContext`; FK/purpose validator: `DISCOVER/HASH/PROBE→DISCOVER` and strict PROCESS/CACHE_READ/PROJECTION_READ separation. |
| `split_manifest.json` | **partial**. Six names are required but there is no relation-component inventory payload, frozen allocation uniqueness, transitive component rule, or post-freeze crossing invalidation. | Schema owner: closed component/allocation records; FK validator: relation inventory digest, one allocation per component, no component crossing splits. |
| `queries.jsonl` | **partial**. Names are checked only by allowlist; family/presence/split enums, unchanged non-empty text, query digest/version, and 24+8+8 population cardinalities are absent. | Schema owner: closed query record/enums; evaluation validator: population counts and frozen version/digest. |
| `gold_events.jsonl` | **partial**. Candidate omits typed interval/stream/time domain, evidence envelope, uncertainty, adjudication semantics, and assertion status/supersession/review links. No two-reviewer or label-version checks. | Schema/types owner: assertion + typed interval envelope; labels validator: revision/query/interval joins, two-reviewer/adjudication rules, ranking isolation. |
| `window_judgments.jsonl` | **partial**. Candidate allowlist omits assertion envelope fields and does not enforce `ambiguity`/review-status enums, arm blinding, interval binding, or reviewer cardinality. | Schema/types owner: judgment/assertion shape; evaluation validator: post-ranking blinded input and one-reviewer exploratory-only rule. |
| `window_sample_manifest.jsonl` | **wrong**. Candidate treats only a flat sample-target shape as required and omits the canonical wire conditionals (`raw_pts`, `normalized_pts`, `selected_frame_id`, ordinal/order, duplicate reason, `mapping_ref` iff normalized PTS). No typed technical-window interval record, exact reduced rationals, or target terminal-disposition conservation. | Schema/identity owner: exact rational/interval/sample-target shapes; temporal/FK validator: mapping conditional, PTS/time-base rules, attempt/window/revision joins and conservation. |
| `run_manifest.json` | **missing/wrong**. Candidate allowlist is only seven top-level fields; absent schema-closed runtime identity, sandbox attestation, invocations, attempts, transitions, blinding, representations, repeat comparisons, artifact envelopes, thresholds, stop reason/status namespaces. | T01 types/schema owner: closed nested records; identity/digest validator: runtime/config/lock/tool digests and immutable attempt/retry links. |
| `ranked_candidates.jsonl` | **wrong**. Candidate requires `rank` and `score` directly, while the contract requires `score_status`, `coverage_status`, `gold_accessed`, conditional finite score/rank, tie key, and representation-only join. It does not reject gold access or enforce total-order collision rules. | Schema owner: conditional ranked-candidate shape; ranking validator: finite/status conditional and representation/query lineage plus deterministic total ordering. |
| `runtime_and_failure_ledger.json` | **wrong**. Candidate expects `event_status`, not the contract's `reason` and typed event family. No affected refs, byte accounting, invalidation membership digest, rollback/tombstone privacy, retry equivalence, target accounting, or egress zero-byte semantics. | Schema/types owner: closed event family; failure/retention validator: closure, membership digest, rollback state machine, tombstone restrictions and EGRESS_BLOCKED fields. |
| `metrics.json` | **wrong**. Candidate expects `metric_type` and `status`, not the required five input digests, calculation version, validity, benchmark namespace, population-specific formulas and denominators. | Schema owner: closed metric record; evaluation validator: exact 24-positive/family/absent populations, numerator bounds, lineage digests and decision precedence. |
| `gate_decision.md` | **wrong**. Candidate models Markdown as a JSON record and only requires three fields. Missing exact four decision values, benchmark status, stop reason, threshold digest, authority/reviewer list, timestamp and exact normalized-byte digest semantics; no T08 sole-publisher/gate-owner check. | Schema/report owner: Markdown parser/serializer or equivalent closed validator; report validator: T08 metrics input, owner equality, precedence, exact-byte digest. |

## Shared contract/identity findings

1. `schemas/gate0/*.json` (except config) are generic record envelopes with an
   unconstrained `payload` object. Their `additionalProperties:false` only
   closes the outer envelope; it does not close payloads or nested objects.
   The Python `PAYLOAD_FIELDS` allowlist is both incomplete and inconsistent
   with the normative matrix (for example ranked candidates and metrics), so
   it cannot substitute for the schemas.
2. `ArtifactEnvelope` has the right 11 field names and typed `ArtifactRef`, but
   `create()` invents defaults (`1970...`, generated attempt/policy IDs) and
   does not validate schema/version, timestamp, digest algorithm, payload
   binding, policy ownership, or input-reference digest resolution. Envelope
   digest scope is not distinguished from record/file payload digest scope.
3. `validate_envelope()` checks ID shape only for three fields, accepts any
   64-character payload digest (uppercase/non-hex included), does not parse
   timestamps, does not validate `schema_version`, does not bind the envelope
   digest to the payload, and does not reject duplicate/unsorted refs.
4. `identity.py` has the desired broad lowercase opaque-ID regex, but
   `validate_opaque_id()` does not reject digest-shaped IDs, and callers do not
   consistently apply the single syntax to all IDs. `digest_bytes()` is
   correct SHA-256 lowercase output; `digest_json()` uses the helper's trailing
   LF representation, which must be made explicit per payload/JSONL/Markdown
   digest scope. No JSONL record/file digest or Markdown exact-byte digest
   helper exists.
5. `canonical_json.py` rejects non-finite floats and sorts keys, but it is not
   RFC-8785 complete (notably number normalization is delegated to Python
   `json.dumps`), always appends LF, does not reject noncanonical input/CRLF,
   and `canonical_jsonl()` does not sort/validate record IDs or bind a file
   digest over ordered canonical lines.
6. `validate_record()` validates a record digest against `payload`, but it does
   not verify record schema version against the registry, enforce the registry
   record type, validate all nested types/enums/finite values, or distinguish
   optional omission from permitted null. It also does not validate the
   artifact-level envelope/ref relationship.
7. `validate_artifact_set(filenames, refs)` is not an artifact-set validator:
   it accepts only names and an ad-hoc mapping of policy IDs. It cannot inspect
   source revisions, authorization rows, policy records, envelope IDs/digests,
   relation components, interval/representation joins, metric/gate lineage,
   or publication atomicity. Its positive test would pass without any typed
   `PolicyDecision` record.
8. The registry has 13 names, but its required-field metadata repeats the
   incomplete allowlist and does not register per-artifact schema versions,
   owner/record types, envelope/digest scope, or closed nested definitions.
   The verifier only checks filenames/schema-file existence and a synthetic
   policy-ID list; it does not validate candidate artifacts or execute FK,
   cardinality, scope, purpose, digest, or unknown-field goldens.

## Implementation ownership suggestions

Keep one main-agent integration owner for shared `types.py`, schema registry,
and validator API. Suggested non-overlapping ownership:

* **Schema/type lane:** `schemas/gate0/*`, registry, `contracts/types.py` —
  exact 13 field matrices, nested closed objects, status/evidence/time enums,
  optional/null rules, record/artifact envelopes, and representation records.
* **Identity/canonical lane:** `identity.py`, `canonical_json.py` — one ID
  regex, lowercase SHA-256 checks, RFC-8785-style bytes, timestamp parsing,
  JSONL ordering and digest scopes, and exact Markdown digest normalization.
* **Cross-artifact validator lane:** `contracts/validator.py` — typed artifact
  set input (not caller ID lists), all FKs/digest bindings, discovery one-ID
  cardinality and exact revision scope, purpose mapping, and fail-closed
  publication result.
* **Golden/verifier lane:** `tests/gate0/unit/test_identity.py`,
  `test_canonical_json.py`, `test_schemas.py`, FK/purpose fixtures, and
  `scripts/verify-gate0.py` — RED→GREEN evidence for every field family,
  unknown fields, digest mutation, all v1.1.1 cardinality cases, exact 13
  count, and no-fourteenth-artifact rule.

Do not integrate the preserved candidate wholesale: its generic schemas and
ad-hoc FK API encode the defects that caused the Issue #9 rejection. Start from
the contract/matrix and retain only the useful helper concepts after tests
establish the required closed behavior.

## Evidence boundary

This is a read-only contract review. No candidate files were copied, executed,
or modified in this lane. No pytest/verifier result is claimed; implementation,
fixtures, and runtime behavior remain `NOT_OBSERVED` until the exact Issue 11
environment and T01 RED→GREEN→REFACTOR sequence are run.

