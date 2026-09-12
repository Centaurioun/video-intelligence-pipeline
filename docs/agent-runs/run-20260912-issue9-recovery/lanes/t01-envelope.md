# T01 envelope lane memo

Run/lane: `run-20260912-issue9-recovery` / `t01-envelope`  
Mode: `REVIEW_ONLY` (no production, schema, fixture, or test edits)  
Effective child model: `gpt-5.6-luna`, reasoning `medium`  
Base SHA: `594fa1930fee995d5449a23af3f5461b8d0edcd4`

## Preflight tuple

`run_id=run-20260912-issue9-recovery`; `lane_id=t01-envelope`; `branch=agent/run-20260912-issue9-recovery/t01-envelope`; `base_sha=594fa1930fee995d5449a23af3f5461b8d0edcd4`; `mode=REVIEW_ONLY`; `write_scope=docs/agent-runs/run-20260912-issue9-recovery/lanes/t01-envelope.md`; `network=not used`; `candidate_write_paths=none`.

The worktree was clean at the base before this memo was created. No recovery, cleanup, branch deletion, reset, reflog expiration, object pruning, or pre-existing untracked-file deletion was performed.

## Authority read

The envelope contract below is derived from:

- `docs/implementation-spec-v1.1.md`, §§9.1–9.2 (normative serialization, envelope, digest, ID, and field matrix), especially lines 281–329.
- `docs/implementation-spec-v1.1.1-erratum.md`, authority/serialization and cardinality/scope sections (the sole `policy_decisions.jsonl` owner and scalar discovery FK).
- `docs/plans/2026-09-12-gate0-implementation.md`, authority precedence and shared typed boundaries, especially the `ArtifactEnvelope`/`ArtifactRef` shapes and T01 card.
- `docs/architecture/CANONICAL_CONTRACTS.md`, identity and evidence-envelope invariants.

The v1.1.1 overlay controls discovery-policy ownership and directly dependent FK behavior; it does not change the general envelope serialization rules.

## Canonical ArtifactEnvelope contract

`ArtifactEnvelope` is a canonical record owned by `run_manifest.json`. It is not a hidden header, sidecar, or undocumented payload prefix. The exact closed field set is:

```text
artifact_id: opaque ID
artifact_type: registered artifact type
schema_version: registered schema version for artifact_type
digest_algorithm: SHA-256
payload_digest: lowercase 64-hex SHA-256 digest
producer_attempt_id: opaque attempt ID
input_artifact_refs: ordered array of ArtifactRef objects
policy_decision_id: opaque policy-decision ID
retention_class: registered retention enum
availability_status: registered artifact-availability enum
created_at: valid creation timestamp
```

No additional envelope fields are allowed; all listed fields are required. `input_artifact_refs` is not an array of strings: each item is a typed `ArtifactRef` containing exactly `artifact_id`, `payload_digest`, and `artifact_type`. The plan's cross-task shape is `tuple[ArtifactRef, ...]` in memory, serialized as a canonical JSON array.

For every immutable referenced artifact, the reference carries both opaque ID and referenced `payload_digest`; a path/filename/provider/UI ID is only a locator and never identity. Envelope policy references are scalar IDs and must resolve before publication. For T02's two discovery artifacts, both envelopes carry the one T02-created discovery `policy_decision_id`; no embedded or duplicated `PolicyDecision` object and no sentinel/exception is permitted.

Envelope validation must therefore reject:

1. missing, extra, or wrongly typed fields;
2. non-registered `artifact_type` or `schema_version`;
3. any digest algorithm other than SHA-256;
4. an uppercase, non-hex, wrong-length, or payload-mismatching `payload_digest`;
5. invalid opaque IDs in `artifact_id`, `producer_attempt_id`, `policy_decision_id`, or nested refs;
6. malformed nested refs, duplicate refs where the owning array contract requires uniqueness, or unsorted/non-canonical arrays;
7. invalid `retention_class`, `availability_status`, or `created_at`;
8. an unresolved/mismatched policy FK or envelope payload binding.

The payload binding is semantic, not merely shape validation: for a supplied payload, compute the artifact's declared file digest using the file-specific scope below and require equality to `payload_digest` before publication.

## ArtifactRef contract

The exact closed object is:

```json
{"artifact_id":"<opaque-id>","payload_digest":"<lowercase-64-hex>","artifact_type":"<registered-artifact-type>"}
```

All three fields are required; unknown fields are rejected. `artifact_id` and `artifact_type` are strings and `payload_digest` is a lowercase ASCII 64-hex SHA-256 string. The referenced artifact ID/type/digest must resolve consistently in the candidate artifact set; an ID alone is not sufficient for an immutable FK. Arrays of refs are canonical ordered arrays (and, where the record field is plural, unique and bytewise sorted by the contract's canonical ordering).

## JSONL record-envelope contract

Each JSONL physical line is one canonical object with this exact outer field set:

```text
record_id: opaque ID
record_type: registered record type for this artifact
record_schema_version: registered version for record_type/artifact
record_digest: lowercase 64-hex SHA-256 digest
payload: artifact-specific closed object
```

The payload object is not generic. Its fields, required/optional/null rules, types, enums, finite-number constraints, and unknown-field rejection come from the Section 9.2 row for that artifact record. `record_type` must match the owning artifact's registered record type; a policy record cannot be labelled as a source record merely because its outer envelope is valid.

For each record, canonicalize the record object with `record_digest` omitted and hash that canonical object to obtain `record_digest`. The phrase “payload with record_digest omitted” means the record's canonical object (including its `record_id`, `record_type`, `record_schema_version`, and `payload`) with only the digest field removed; it does not permit hashing an arbitrary payload fragment. The exact interpretation must be implemented consistently and golden-tested.

JSON is UTF-8 RFC-8785-style canonical JSON: lexicographic object keys, no insignificant whitespace, and finite numbers only. JSONL is LF-terminated, one canonical object per line, with lines ordered by `record_id` bytewise. No blank lines, CRLF, non-UTF-8 bytes, NaN, or Infinity are valid.

The file-level `payload_digest` is SHA-256 over the ordered canonical JSONL lines including each LF byte. The artifact-envelope fields and the `payload_digest` itself are excluded from this file payload digest. Thus a line's `record_digest` binds the individual record, while the file `payload_digest` binds the exact ordered JSONL payload. Reordering lines, changing whitespace, changing LF termination, or changing any record changes the file digest.

`gate_decision.md` is the non-JSONL exception: UTF-8 LF text with trailing whitespace removed, and its digest covers exactly those bytes.

## Digest and finite-number rules

- The only declared digest algorithm is SHA-256.
- Every declared digest is exactly 64 lowercase hexadecimal ASCII characters (`[0-9a-f]{64}`).
- Digests are byte digests in the explicitly stated scope; they are not IDs and do not establish ownership, consent, lineage, or canonical-source preference.
- All JSON numeric values must be finite. Reject NaN, positive/negative Infinity, and any non-finite value nested in payloads, arrays, or objects. Integer fields remain integers and non-negative integer (`I`) fields may not be negative; finite-number acceptance does not widen integer fields to arbitrary real values.
- A digest must be recomputed and compared to the declared value whenever the relevant payload is available. A valid-looking digest string without matching bytes is invalid.

## Opaque-ID rules

One authoritative syntax applies to all opaque IDs, including artifact, record, attempt, policy, and record-specific IDs:

```regex
^[a-z0-9][a-z0-9_-]{0,127}$
```

This is lowercase ASCII, length 1–128, first character alphanumeric, remaining characters lowercase alphanumeric/underscore/hyphen. Uppercase, empty, whitespace, path separators, punctuation outside `_`/`-`, Unicode lookalikes, and IDs longer than 128 are rejected. A digest-shaped suffix is not required; e.g. `revision_a-b` and `run_1_extra` are valid. Schemas and identity helpers must use this same rule; a stricter digest-shaped ID regex would contradict the normative contract.

## Timestamp and schema-version validation

The normative sources make `created_at` a required string and explicitly require executable validation, but do not publish a literal timestamp grammar (RFC 3339 profile, timezone requirement, precision, or canonicalization rule). Likewise, they require a registered `schema_version` and schema-version validation but do not provide a committed registry or literal version values in the current canonical tree. Therefore:

- `created_at` must be non-empty and accepted only by the single timestamp parser frozen by the implementation's registered contract; malformed, impossible, or non-canonical values must fail closed. Do not silently accept arbitrary strings, local-time ambiguity, or `NOT_OBSERVED` for this required creation field.
- `schema_version` and `record_schema_version` must be exact registered values for the selected artifact/record, not arbitrary non-empty strings; mismatched versions fail closed.
- The missing literal grammar/registry is `NOT_OBSERVED` in the current authority set and is a T01 acceptance blocker unless the implementation records a bounded contract ruling and tests it consistently. Inventing a version or timestamp format as if it were already normative would be unsupported scope expansion.

## Discovery-envelope implications from v1.1.1

For one T02 inventory attempt:

1. There is exactly one discovery `PolicyDecision` row in the sole `policy_decisions.jsonl` owner.
2. Its `revision_scope` is the complete ordered tuple of every revision ID in `source_manifest.json`, including excluded-after-probe revisions; an empty inventory is invalid protocol.
3. Its `purpose` is `DISCOVER`, `decision` is `ALLOW`, and `allowed_artifact_types` is exactly `("source_manifest", "discovery_authorization")`.
4. Every discovery authorization row has only its scalar `policy_decision_id`, and every row references that same decision ID.
5. Both discovery artifact envelopes carry that same scalar ID. The authorization row does not embed/copy a decision object, and the decision owner does not serialize a second discovery decision.
6. Before atomic publication, validate same-candidate-payload existence, uniqueness, exact ordered scope, purpose, decision, allowed artifact types, expiry/revocation, and envelope/row FK equality. Missing, unknown, duplicated/per-row, out-of-scope, expired, revoked, processing-purpose, or differently scoped references fail closed and publish no discovery artifact.
7. `HASH` and `PROBE` map to discovery purpose for T02. A discovery decision never authorizes `PROCESS`, `CACHE_READ`, or `PROJECTION_READ`; each requires its own matching decision purpose.

## Golden oracle matrix for this lane

| Case | Expected result | Contract reason |
|---|---|---|
| Minimal valid ArtifactEnvelope with registered type/version and matching payload | PASS | Closed envelope and digest binding |
| Missing one envelope field | FAIL | All 12 fields required |
| Extra envelope key | FAIL | Unknown-field rejection |
| `input_artifact_refs` item is a string | FAIL | ArtifactRef is a 3-field typed object |
| Ref missing digest/type or has extra key | FAIL | Closed ArtifactRef |
| Uppercase/non-hex/63- or 65-char digest | FAIL | Lowercase exactly 64-hex |
| Declared digest does not match canonical bytes | FAIL | Payload binding |
| `digest_algorithm != SHA-256` | FAIL | Only algorithm declared |
| NaN/Infinity nested in payload | FAIL | Finite-number-only JSON |
| Invalid artifact availability/retention enum | FAIL | Namespaced registered enums |
| `created_at` malformed/impossible/unregistered parser form | FAIL | Required validated timestamp; exact parser must be frozen |
| Unregistered `schema_version` or record schema version | FAIL | Exact registry match |
| Valid `revision_a-b` / `run_1_extra` ID | PASS | One normative opaque-ID regex |
| Uppercase/empty/path-separated/129-char ID | FAIL | Opaque-ID syntax |
| Valid JSONL line with exact five outer fields and typed payload | PASS | Record-envelope contract |
| Generic `{}` payload for any artifact | FAIL | Artifact-specific field-level schema |
| `record_type` does not match owner artifact | FAIL | Registered type join |
| Record digest changed without payload change | FAIL | Digest recomputation |
| JSONL CRLF, blank line, non-canonical whitespace, or unsorted IDs | FAIL | Canonical LF/ordering contract |
| Reordered otherwise-valid JSONL lines | FAIL | File digest covers ordered lines |
| File digest excludes envelope fields and its own payload_digest | PASS | File digest scope |
| One discovery decision covering one revision | PASS | Valid erratum cardinality |
| One discovery decision covering multiple revisions | PASS | Valid erratum cardinality |
| One decision per authorization row | FAIL | Exactly one decision per T02 attempt |
| Missing/unknown/duplicate authorization FK | FAIL | Same-candidate scalar FK required |
| Discovery decision scope differs from ordered source-manifest revision tuple | FAIL | Exact scope |
| Discovery decision purpose/decision/allowed types wrong | FAIL | `DISCOVER`/`ALLOW`/exact two types |
| Expired or revoked discovery decision | FAIL | Fail-closed publication |
| Embedded/copied PolicyDecision in authorization row | FAIL | Sole policy owner; scalar FK only |
| Discovery decision presented to PROCESS/CACHE_READ/PROJECTION_READ | FAIL | Purpose separation |

## Disposition / handoff

Status: `COMPLETE` for the requested read-only derivation. No production implementation was inspected as authoritative and no code was changed. The parent integrator must carry the two `NOT_OBSERVED` contract gaps (literal timestamp grammar and registered schema-version values) as explicit blockers/rulings; do not report envelope acceptance solely from shape checks or from a generic payload schema.

Compact handoff: `status=COMPLETE`; `lane=t01-envelope`; `branch=agent/run-20260912-issue9-recovery/t01-envelope`; `base=head=594fa1930fee995d5449a23af3f5461b8d0edcd4` before memo commit; `memo=docs/agent-runs/run-20260912-issue9-recovery/lanes/t01-envelope.md`; `changed_paths=1 memo`; `verdict=DERIVED_WITH_TWO_EXPLICIT_CONTRACT_GAPS`; `blockers=timestamp grammar and literal schema-version registry are absent from current normative files`; `next=parent verifies/integrates memo and records disposition`.
