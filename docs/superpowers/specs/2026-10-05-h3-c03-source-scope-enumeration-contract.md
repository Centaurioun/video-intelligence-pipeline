# H3-C03 Source-Scope Enumeration Authority Contract

**Status:** `C03_ENUMERATION_CONTRACT_FROZEN_FOR_REVIEW`
**Scope:** Task 1 contract freeze only. This is a proposed successor contract for owner review. It does not authorize Task 2, product implementation, Frozen-Core replacement, registry creation/mutation, Atlas/controller adoption, real-archive access, provider/cloud/network/model activity, or Gate promotion.

## 1. Authority and reconciliation record

This contract consumes exactly the two owner-approved designs and the authorities below. Git object identity/tree and byte hashes were checked in this task worktree.

| Authority | Exact identity | Reconciliation |
|---|---|---|
| C03 current controller | commit `85c154e044a109742c9e806aee2ea8515068887d`; file `.orchestration/remaining-work/prompts/H3-C03/v1.0.2/core.md`; version `h3-c03-core-v1.0.2`; SHA-256 `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c` | Exact file bytes hash to the stated SHA-256. `AUTHORITY_RECONCILED`. The accepted design's earlier `NOT_OBSERVED` is superseded for this exact authority. No core file was changed. |
| C02 accepted product | commit `44a7d4d931d5219efc781f8da54fab850ba8bcc1`; tree `5206b1f5c326596a02ec2295202db374f8d42ce5`; verification `VERIFIED_PASS`, evidence HEAD `14f53a3a0ea7ced465826f115af57a513837d0df`; core `h3-c02-core-v1.0.2`; locator contract `8dcbaaff709457652c9bc46ccf627f3854ae4f66` | All supplied commit/blob objects resolve. C02 authority and locator semantics are retained; no C02 product change is part of this contract. |
| B02 accepted product | candidate `f7f415648e4e7521502efe8da7fd0f352d8fc7bc`; tree `bf65b439798ab9484b77135406fdbf36256f98aa`; status `VERIFIED` | Candidate and tree resolve. B02 exact-location removal remains the removal contract. |
| C03 empty-snapshot design | branch `codex/h3-c03-empty-manifest-snapshot-design-20261004`; HEAD `262bbe556ab60fafb8b269a59c65666fccf83df9`; status `C03_EMPTY_SNAPSHOT_DESIGN_READY` | Accepted input. It keeps the existing populated manifest unchanged and defines a distinct scope-bound EMPTY variant. |
| C03 source-scope enumeration authority design | branch `codex/h3-c03-enumeration-authority-design-20261005`; HEAD `0cd1bc7cf68a793d76d3e434187fc0efda8b8408`; status `C03_ENUMERATION_AUTHORITY_DESIGN_READY` | Accepted input. It defines the local producer, issuer, stable-view, receipt, registry, revocation, verifier, and trust boundaries elaborated here. |
| Task 1 plan | `docs/superpowers/plans/2026-10-05-h3-c03-source-scope-enumeration-authority-plan.md`, exact reviewed plan at commit `5d22911bdefeef515adbc0625e4f9f8787f13dac` | Task 1 only is executed. Tasks 2–8 remain unauthorized by this work. |

The C03 core hash check was run against the exact path at the exact controller commit, not against the legacy unversioned `core.md`. C02 and B02 are cited as accepted contracts; this document does not promote new product claims from their implementation details.

## 2. Contract boundary and non-goals

The contract allows a future C03 snapshot service to admit `SCOPED_POPULATED` or `EMPTY` only after independently resolving a durable `CompletedEnumerationReceipt` for a fully enumerated, exact, stable source view. Both variants use the same verifier path.

The existing `MultiSourceManifest` schema, canonical bytes, digest, and non-empty invariant are unchanged. `MultiSourceManifest(entries=())` is invalid in builder and loader. An EMPTY snapshot is a separate discriminated value with no inner manifest. Legacy unscoped populated manifests may remain readable for existing non-destructive consumers but cannot authorize scope-bound reconciliation or remove-all.

This contract does not claim independent observation of a source listing. `COMPLETE` is a bounded attestation by an accepted registered producer operating against a stable view. A dishonest adapter, compromised registered producer, arbitrary code running as the trusted application/store principal, or trusted release/store rewrite is outside the guarantee. If deployment cannot enforce the local principal boundary or stable-view guarantee, issuer authentication or completeness is `NOT_OBSERVED` and C03 must deny snapshot authority.

No PKI, signatures, network trust service, provider, cloud, archive scan, model, deletion, or source-path normalization is introduced.

## 3. Closed values and exact semantics

All records in this section are immutable after their stated publication boundary, closed-schema, and versioned. Unknown keys, missing required keys, duplicate JSON keys, duplicate list identities, invalid types, malformed digests/IDs/timestamps, non-canonical encodings, unresolved refs, and any cross-record mismatch fail closed. Optional means the field is present with JSON `null`; it never means an omitted key.

### 3.1 Common scalar and identity rules

- SHA-256 values are exactly 64 lowercase hexadecimal ASCII characters. References are exact opaque strings; equality is byte-for-byte after UTF-8 encoding. No path, scope, view, or revision normalization, symlink resolution, case folding, wildcard expansion, or revision substitution is allowed.
- New authority-record IDs (`attempt_id`, `decision_id`, `receipt_id`, `revocation_id`, `snapshot_revision_id`) are typed strings `c03:<kind>:<uuid>`, where `<kind>` is respectively `enum-attempt`, `scope-policy`, `enum-receipt`, `policy-revocation`, or `snapshot-revision`; `<uuid>` is a lowercase canonical RFC 4122 UUIDv4. IDs are generated by their owning trusted authority, never derived from payload content, never reused, and retries receive new attempt and snapshot-revision IDs. A duplicate create using the same ID and identical canonical bytes is idempotent; different bytes under that ID are rejected as `IDENTITY_PAYLOAD_CONFLICT`. Record refs equal their record IDs, except `EnumerationArtifactRef`, which is content-addressed as specified in §3.4, and `revocation_ref`, which addresses the status stream defined in §3.8.
- Stable registry identities (`producer_id`, `issuer_id`, `source_adapter_id`) are exact lowercase ASCII IDs matching `[a-z][a-z0-9._-]{0,127}`. Roles, purposes, states, schema versions, and artifact types are closed enumerations below.
- `source_scope_id`, `source_view_ref`, configuration values, and source-native tokens are non-empty UTF-8 strings with no NUL or unpaired surrogate. They remain opaque exact values. A source adapter must namespace IDs so they cannot ambiguously refer to different adapters.
- Counts are JSON integers (never bool, float, or numeric string) in `[0, 2^63-1]`. No floating-point values appear in authority records.
- Authority timestamps are UTC RFC 3339 strings with exactly six fractional digits and `Z`: `YYYY-MM-DDTHH:MM:SS.ffffffZ`. Parse and round-trip must preserve the exact spelling. Intervals are half-open.

### 3.2 Canonical serialization and digest rules

Canonical authority JSON is UTF-8 encoding of JSON with Unicode preserved (`ensure_ascii=false`), object keys sorted by Unicode code point, separators exactly `,` and `:` (no whitespace), `allow_nan=false`, no BOM, and no trailing newline. Duplicate object keys are rejected before canonical-byte comparison. Only strings, integers, booleans, null, arrays, and objects are allowed. Arrays whose semantics are sets are sorted by the specified exact identity before encoding and contain no duplicates; ordered arrays preserve their contract-defined order.

Every digest below is lowercase hex `SHA256(preimage_bytes)`. Digest fields are omitted from their own preimage, not serialized as `null`. For all new authority records, the preimage is the canonical JSON bytes of the exact body containing its `schema_version` and every field other than that record's own digest. New schemas include a type-specific `schema_version`, preventing cross-record body ambiguity. A resolver verifies both the digest and that stored bytes equal the canonical serialization of the closed body.

| Digest | Exact preimage |
|---|---|
| `scope_definition_digest` | Canonical `vip_fvs.source_scope_definition.v1` body in §3.2. |
| `source_view_digest` | Canonical `vip_fvs.source_view.v1` body in §3.2, including the exact source ref and descriptor digest. |
| `configuration_digest` | Canonical `vip_fvs.enumeration_configuration.v1` wrapper and full effective configuration map. |
| `policy_config_digest` | Canonical `vip_fvs.scope_enumeration_policy_config.v1` wrapper and full effective policy map. |
| `entry_set_digest` (populated) | Existing canonical non-empty MultiSourceManifest body only, as specified below; unchanged. |
| `entry_set_digest` (EMPTY) | Exact legacy-schema zero-entry bytes in §4.1; unchanged. |
| `attempt_digest`, `decision_digest`, `receipt_digest`, `revocation_digest`, `snapshot_digest` | Exact closed record/variant body with its own digest field omitted. |
| `payload_digest` | Canonical `CompletedEnumerationArtifact` body bytes. |
| `artifact_digest` | Exact canonical `EnumerationArtifactEnvelope` bytes; the envelope has no self-digest field. |
| `registry_digest` | Canonical full registry body (`schema_version`, `registry_generation`, sorted producer entries, sorted issuer entries); no digest field is embedded. |
| `producer_registry_record_digest`, `receipt_issuer_registry_record_digest`, `policy_issuer_registry_record_digest` | Canonical bytes of the exact corresponding closed producer/issuer entry in the pinned registry. |
| `implementation_digest` | Exact immutable executable producer artifact bytes, without reserialization. |
| `adapter_definition_digest`, `source_view_descriptor_digest` | Canonical wrapper and full descriptor maps defined in §3.2. |

The legacy populated manifest digest is the exception that must remain byte-identical: SHA-256 of canonical UTF-8 JSON body `{"entries":[...],"schema_version":"vip_fvs.multi_source_manifest.v1"}` using the existing serializer. The outer `manifest_digest` is excluded, exactly as today. No domain prefix, added source-scope field, changed order, or new serializer is applied to this preimage.

`source_scope_id` identifies one adapter-namespaced scope. `scope_definition_digest` is SHA-256 over canonical body `{ "schema_version":"vip_fvs.source_scope_definition.v1", "source_scope_id":S, "source_adapter_id":A, "adapter_definition_digest":D }` with the shown keys sorted by the canonical rule. `D` is the SHA-256 of the adapter's canonical, immutable membership-definition bytes, including all roots/queries, filters, inclusion/exclusion rules, hidden-item and symlink semantics, and any other rule that can change membership. The definition descriptor is resolved from the trusted adapter and is immutable/versioned; mutable display names alone do not qualify.

`source_view_ref` is the exact immutable source-native snapshot/generation token (or adapter-issued reference to that token); it must be created before policy issuance and before enumerating members. `source_view_digest` is SHA-256 of canonical body `{ "schema_version":"vip_fvs.source_view.v1", "source_scope_id":S, "scope_definition_digest":D, "source_adapter_id":A, "source_view_ref":R, "source_view_descriptor_digest":V }`, where `V` is the digest of the source-native view descriptor bytes returned by the adapter. The adapter must guarantee that enumeration addresses only this view and that relevant membership cannot change within it. If the source cannot provide a stable view token or an equivalent verifiable no-relevant-mutation guarantee, no `COMPLETE` is possible and completeness remains `NOT_OBSERVED`.

For unambiguous digest derivation: `implementation_digest` hashes the exact immutable executable producer artifact bytes identified by `implementation_id`; `configuration_digest` hashes canonical JSON `{ "schema_version":"vip_fvs.enumeration_configuration.v1", "configuration":C }` for the effective behavior-affecting configuration; `policy_config_digest` hashes canonical JSON `{ "schema_version":"vip_fvs.scope_enumeration_policy_config.v1", "configuration":P }` for the exact effective policy rules. `adapter_definition_digest` hashes canonical JSON `{ "schema_version":"vip_fvs.source_adapter_scope_definition.v1", "definition":M }` for the complete immutable membership definition. `source_view_descriptor_digest` hashes canonical JSON `{ "schema_version":"vip_fvs.source_view_descriptor.v1", "descriptor":Q }` returned for the source-native point-in-time view. These inner maps are adapter/configuration-owned data but are canonically encoded, immutable, and fully covered by their digest; the wrapper schema prevents cross-purpose preimage ambiguity.

### 3.3 `CompletedEnumerationAttempt`

`CompletedEnumerationAttempt` is the immutable terminal record for one invocation. Its exact fields are:

`schema_version`, `attempt_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `snapshot_revision_id`, `entry_set_digest`, `entry_count`, `producer_id`, `configuration_digest`, `state`, `started_at`, `finished_at`, `enumeration_artifact_ref`, `enumeration_artifact_digest`, `scope_policy_decision_ref`, `scope_policy_decision_digest`, `failure_refs`, `attempt_digest`.

- `schema_version` is `vip_fvs.completed_enumeration_attempt.v1`.
- `state` is one of the four terminal states `COMPLETE`, `PARTIAL`, `FAILED`, or `CANCELLED`. `RUNNING` exists only as an in-progress lifecycle state and has no `CompletedEnumerationAttempt` record; it can never produce a receipt.
- `started_at` and `finished_at` are read from the composition-root trusted clock, not supplied by request or producer payload; `finished_at` is required and is not earlier than `started_at`.
- `failure_refs` is a sorted, unique array of immutable diagnostic references. It may be empty only when there are no known fatal or unresolved omissions; absence of a failure ref never proves completion.
- `attempt_digest` is SHA-256 of the canonical body excluding `attempt_digest`.
- Execution-derived `producer_id` and effective configuration are recorded by the trusted launcher/store. A producer-authored value alone is not identity evidence.

Attempt state is an append-only per-`attempt_id` lifecycle `RUNNING -> exactly one of COMPLETE | PARTIAL | FAILED | CANCELLED`. `RUNNING` is the initial nonterminal state; publication of one immutable `CompletedEnumerationAttempt` is the one terminal transition. No transition out of a terminal state exists. A retry is a new attempt and cannot edit, upgrade, or overwrite its predecessor. The trusted store admits at most one terminal attempt record and one receipt per attempt ID. If no terminal transition was durably published, the attempt is unresolved/nonterminal and is denied.

### 3.4 Enumeration result artifact and reference

`CompletedEnumerationArtifact` body exact fields: `schema_version`, `attempt_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `snapshot_revision_id`, `enumeration_status`, `entry_count`, `entry_set_digest`, `producer_id`, `configuration_digest`, `scope_policy_decision_ref`, `scope_policy_decision_digest`, `result_entries`.

- `schema_version` is `vip_fvs.completed_enumeration_artifact.v1`; `enumeration_status` equals the attempt state.
- `result_entries` is the exact canonical emitted sequence, serialized with the existing `SourceManifestEntry` field/body rules. The sequence order is the existing manifest order by `revision_id`, then exact `str(source_path)`; no source locator canonicalization is introduced. For `COMPLETE`, it is the full unique set from the bound source view. For EMPTY it is exactly `[]`. For non-COMPLETE states it records only observed entries and is diagnostic, never snapshot authority.
- `entry_count == len(result_entries)` for every terminal state; duplicate exact source members are an error, never silently collapsed. `entry_set_digest` for every terminal state is SHA-256 of the canonical legacy manifest-body projection containing exactly `result_entries` and schema `vip_fvs.multi_source_manifest.v1`. For `COMPLETE` populated, count is positive and this equals the unchanged valid `MultiSourceManifest.manifest_digest`. For COMPLETE EMPTY, count is zero and this yields the fixed commitment in §4. A non-COMPLETE zero-count result has the same set commitment but does not mean EMPTY completion.
- `CompletedEnumerationArtifact` body digest is SHA-256 of its canonical bytes, named `payload_digest` by the envelope.

`EnumerationArtifactEnvelope` has exactly `schema_version`, `artifact_type`, `attempt_id`, `payload_digest`; schema is `vip_fvs.enumeration_artifact_envelope.v1`, and type is `C03_COMPLETED_ENUMERATION`. `EnumerationArtifactRef` has exactly `artifact_id` and `artifact_digest`; `artifact_digest` is SHA-256 of the exact canonical envelope bytes and ID is `c03-enumeration-artifact:sha256:<artifact_digest>`. The envelope does not contain a self-digest field. The stored artifact includes the envelope and payload and both are independently resolvable. Same ID with changed envelope or payload bytes is rejected.

The producer's artifact and terminal attempt are durable evidence, not issuer authentication. Store writer identity comes from the authenticated trusted execution principal, never from artifact JSON.

### 3.5 `ScopePolicyDecision`

Exact fields: `schema_version`, `decision_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `purpose`, `decision`, `issuer_id`, `issued_at`, `not_before`, `expires_at`, `revocation_ref`, `policy_config_digest`, `decision_digest`.

- Schema is `vip_fvs.scope_policy_decision.v1`; `purpose` is exactly `ENUMERATE_SOURCE_SCOPE`; `decision` is `ALLOW` or `DENY`.
- Scope, immutable definition, and paired stable-view ref/digest are exact. Wildcards and revision-scoped `PolicyDecision` are incompatible, even if strings happen to match.
- `issuer_id` resolves through the pinned registry to an issuer with role `ENUMERATE_SOURCE_SCOPE_POLICY` and accepted status.
- `issued_at <= not_before < expires_at`; use is effective exactly when trusted `now` is in `[not_before, expires_at)`, decision is ALLOW, all identity bindings match, issuer is accepted, and current revocation says unrevoked.
- `revocation_ref` is required for ALLOW and DENY. An absent/unresolved/wrong-issuer/stale ref denies.
- `policy_config_digest` binds exact behavior-affecting policy bytes; decision digest excludes itself.
- No serialized or caller-supplied `effective_at_use` field is allowed.

The policy authority resolves the stable view first, durably issues/resolves this decision second, and only then permits the producer to enumerate view members. The trusted policy store assigns `issuer_id` from the authenticated policy-authority writer principal at issuance; callers and producers cannot select or override it. The principal must match the exact accepted issuer entry and required role in the pinned registry.

### 3.6 `CompletedEnumerationReceipt`

Exact fields: `schema_version`, `receipt_id`, `attempt_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `snapshot_revision_id`, `enumeration_status`, `entry_set_digest`, `entry_count`, `enumeration_artifact_ref`, `enumeration_artifact_digest`, `scope_policy_decision_ref`, `scope_policy_decision_digest`, `producer_id`, `configuration_digest`, `receipt_issuer_id`, `scope_policy_issuer_id`, `producer_registry_record_digest`, `receipt_issuer_registry_record_digest`, `policy_issuer_registry_record_digest`, `trust_registry_digest`, `issued_at`, `receipt_digest`.

- Schema is `vip_fvs.completed_enumeration_receipt.v1`; `enumeration_status` is exactly `COMPLETE`.
- Receipt digest is SHA-256 of canonical body excluding `receipt_digest`. It is an integrity seal, not a signature.
- Receipt binds the exact attempt, scope, definition, view, snapshot revision, status, entry digest/count, artifact ref/digest, policy ref/digest, producer/config, policy issuer, trusted receipt issuer, the three registry-entry digests, and pinned registry digest.
- A distinct receipt authority resolves the complete attempt, result artifact, producer registration, and exact effective policy before creation. `MultiSourceSnapshotService` and snapshot builders cannot issue their own receipts.
- The trusted receipt store sets authenticated writer identity from its application/service principal. The writer must equal `receipt_issuer_id`; the pinned issuer entry must have `ENUMERATION_RECEIPT` role. `receipt_issuer_id` is never chosen by request, producer, or receipt payload.
- At most one receipt can exist per attempt ID. One receipt/attempt ID is create-once; changed bytes under an existing identity are rejected.

### 3.7 Producer/issuer trust registry

The future registry document has exact top-level fields `schema_version`, `registry_generation`, `producers`, `issuers`; schema is `vip_fvs.enumeration_trust_registry.v1`. `registry_generation` is a positive integer. `producers` and `issuers` are identity-sorted arrays with unique IDs.

Producer entry exact fields: `producer_id`, `implementation_id`, `implementation_digest`, `allowed_configuration_digests`, `artifact_schema_version`, `status`. Digests are SHA-256; allowed configuration digests are sorted and unique; status is `ACCEPTED` or `REVOKED`.

Issuer entry exact fields: `issuer_id`, `roles`, `allowed_policy_config_digests`, `status`. Roles are a nonempty sorted unique subset of `ENUMERATE_SOURCE_SCOPE_POLICY`, `ENUMERATION_RECEIPT`; allowed policy digests are sorted unique SHA-256 values and must be empty when the issuer lacks `ENUMERATE_SOURCE_SCOPE_POLICY`; status is `ACCEPTED` or `REVOKED`. A single principal may have both roles in the registry only if the reviewed owner entry grants both, but receipt issuance remains a separate method and identity check. The producer cannot select any issuer. `ScopePolicyDecision.policy_config_digest` must match one exact digest in its policy issuer entry, preventing an accepted issuer identity from substituting unreviewed policy bytes.

The registry digest is SHA-256 of its canonical full body. The path reserved for a future reviewed registry artifact is `schemas/c03/enumeration_trust_registry.v1.json`; the application release/composition root pins its exact digest. This contract creates no file there. Registration authority is the repository/policy owner through a reviewed registry update and corresponding release pin. A registry change requires a new immutable registry generation strictly greater than its predecessor and a new release pin. Runtime mutation is forbidden. Loaded bytes, generation, and deployment pin must agree exactly; otherwise `REGISTRY_DRIFT` denies.

Producer identity originates in trusted launch/composition context matching implementation ID/digest in the pinned registry. Configuration digest covers every setting that can affect membership, ordering, omission, filtering, stable-view acquisition, adapter semantics, or manifest encoding; secrets are excluded. A non-secret credential-policy identity is included where credential identity can change membership. An unregistered digest or identity denies.

### 3.8 Revocation record

Exact fields: `schema_version`, `revocation_id`, `decision_id`, `decision_digest`, `issuer_id`, `revoked_at`, `reason_code`, `revocation_digest`. Schema is `vip_fvs.scope_policy_revocation.v1`. `reason_code` is a closed registry-owned token from `POLICY_WITHDRAWN`, `ISSUER_REVOKED`, `SCOPE_AUTHORITY_CHANGED`, or `ADMINISTRATIVE_INVALIDATION`. Revocation issuer is an accepted pinned issuer with `ENUMERATE_SOURCE_SCOPE_POLICY` role.

`revocation_ref` in a policy decision is exactly `c03:policy-revocation-status:<decision-uuid>`, where `<decision-uuid>` is the UUID component of `decision_id`. It identifies a trusted store-owned status stream created atomically with the decision; it is not a revocation event ID. Resolving a known stream with no event means `UNREVOKED`; an absent or unresolved stream is not equivalent to no revocation and denies. The verifier's closed resolution result is exactly `{decision_id, decision_digest, status, revocation_id, revocation_digest, authority_generation}`, with `status` `UNREVOKED` or `REVOKED`; the two revocation fields are null only for `UNREVOKED`.

Revocation records are append-only and issuer-authenticated by the trusted policy-store write principal; the record's `issuer_id` is not self-authenticating. A record addresses one exact decision ID and digest; `revoked_at` cannot precede the decision's `issued_at`. Revocation is monotonic for that decision: at most one revocation event exists per decision ID, it cannot be removed or reversed, and a new decision ID is required to grant again. Missing, malformed, stale, unresolved, digest-mismatched, or wrong-role revocation state denies. It is resolved at every build, load, and reconciliation use.

### 3.9 Authority generation and freshness

`authority_generation` is exactly one positive, monotonically increasing signed-63-bit integer (`1..2^63-1`) owned by the trusted local authority store; it is a generation token, not a caller-writable record. It has no independently serialized object or extra fields. Each committed policy-decision issuance (including its initial empty revocation status stream) and each committed revocation event increments it atomically exactly once. A serializable authority snapshot returns the tuple `(authority_generation, registry_generation, trust_registry_digest)` with all resolved policy and revocation records. `registry_generation` is the separate positive integer in the immutable release-pinned registry. Registry updates require a new release and strictly increasing registry generation; they do not mutate a live registry. Policy/revocation updates advance authority generation; they do not change registry generation. Overflow or counter rollback is `AUTHORITY_GENERATION_CHANGED` and denies.

The verifier resolves every receipt/attempt/artifact/policy/registry/revocation record against one serializable authority snapshot and returns its generation only inside an ephemeral capability. Immediately before operation admission, the service atomically compares the capability's generation and pinned registry digest/generation against current state and linearizes compare-and-admit. If state changed, deny and redo full resolution. A revocation committed before admission denies that operation; one committed after admission applies to every subsequent use. Trusted time is read again at admission, and expiry is denied when `now >= expires_at`. If the store cannot provide snapshot consistency and compare-and-admit, freshness is `NOT_OBSERVED` and no snapshot authority is admitted.

### 3.10 Verified internal capability

`VerifiedSourceScopeEnumeration` is an in-process immutable, operation-bound capability created only by the private verifier after all durable records have been resolved. Exact fields: `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `snapshot_revision_id`, `entry_set_digest`, `entry_count`, `receipt_ref`, `receipt_digest`, `attempt_id`, `attempt_digest`, `enumeration_artifact_ref`, `enumeration_artifact_digest`, `scope_policy_decision_ref`, `scope_policy_decision_digest`, `producer_id`, `configuration_digest`, `trust_registry_digest`, `registry_generation`, `authority_generation`, `admitted_operation_id`. The operation ID is generated by the composition root as `c03:authority-admission:<lowercase-canonical-UUIDv4>`, one new ID per service admission.

It has no public constructor, deserializer, serializer, persistence form, or request input path. The capability is discarded after one admission and cannot be reused across operations. Its fields are implementation-visible verification results, never caller claims.

### 3.11 C03 snapshot envelopes bound by this proof

The future successor snapshot union is closed and discriminated. Common fields for both variants are exactly `schema_version`, `variant`, `snapshot_revision_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `receipt_ref`, `receipt_digest`, `entry_set_digest`, `snapshot_digest`. `schema_version` is `vip_fvs.scoped_multi_source_snapshot.v1`; `variant` is exactly `SCOPED_POPULATED` or `EMPTY`; `snapshot_digest` hashes the canonical variant body excluding itself.

`SCOPED_POPULATED` has exactly one additional field, `manifest`, containing an unchanged valid non-empty `MultiSourceManifest`. `EMPTY` has no `manifest` key and no inner entry list. Unknown fields, including an `entries` key in EMPTY, are rejected. `snapshot_revision_id`, scope-definition/view bindings, receipt ID/digest, and entry-set digest must equal independently resolved evidence. The EMPTY digest is still the zero-set commitment and the EMPTY snapshot's own `snapshot_digest` remains scope/revision/provenance-specific. This binding preserves the accepted empty-snapshot design's distinct EMPTY variant and unchanged populated manifest bytes.

## 4. Entry-set and source-view binding rules

### 4.1 Exact ENTRY_SET rules

For `SCOPED_POPULATED`, expected count is the exact positive `len(manifest.entries)`; every entry is present once; `entry_set_digest` equals the exact unchanged `manifest_digest`; canonical manifest body bytes are compared as well as digest when supplied. Do not hash the outer digest field or substitute entry/list serialization.

For `EMPTY`, expected count is exactly zero and `entry_set_digest` is exactly SHA-256 of these UTF-8 bytes (no newline): `{"entries":[],"schema_version":"vip_fvs.multi_source_manifest.v1"}`. The digest is `23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae`. It is a reusable zero-set commitment, not a valid `MultiSourceManifest` and not evidence that enumeration completed.

For every terminal state, artifact `entry_count` equals the exact number of `result_entries` observed and validated into that artifact. For COMPLETE only, count/digest must satisfy one of the two variant rules above. For `PARTIAL`, `FAILED`, or `CANCELLED`, count/digest describe only observed output and cannot authorize a snapshot. `RUNNING` has no terminal result artifact or receipt.

### 4.2 Exact tuple binding

The tuple `(source_scope_id, scope_definition_digest, source_view_ref, source_view_digest, snapshot_revision_id, entry_set_digest, entry_count)` is compared across the request's expected values, receipt, terminal attempt, completed-enumeration artifact, scope-policy decision (all except entry digest/count/revision, which it does not authorize), and snapshot envelope. Every record carries the exact scope, definition, view ref/digest. The receipt, attempt, artifact, and snapshot bind revision and entry commitment. The policy authorizes exact scope-definition and view, not a revision.

Both prior and current snapshots must independently resolve valid receipts for the same exact scope ID and scope-definition digest before reconciliation. They may name different stable views and snapshot revisions; each is independently verified. EMPTY commitment reuse across scopes, views, or revisions is expected at set-digest level only and never grants cross-scope replay.

## 5. Lifecycle and COMPLETE semantics

Lifecycle states are exactly `RUNNING`, `COMPLETE`, `PARTIAL`, `FAILED`, `CANCELLED`. `RUNNING` is nonterminal. Terminal states are exactly the other four. Allowed transition is `RUNNING` to one and only one terminal state; no terminal-to-terminal or terminal-to-RUNNING transition exists. Each new run has a new attempt ID. Terminal publication is create-once.

Only an explicit terminal `COMPLETE` may yield a receipt or current snapshot authority. `COMPLETE` requires all of: the exact immutable scope definition resolved; stable source view acquired and bound; view-bound ALLOW durably issued before member enumeration; all members of that view validated and represented exactly once; explicit normal exhaustion signal from the adapter; no timeout, permission error, iterator/page error, unresolved omission, duplicate member, cancellation, or failure; canonical artifact and terminal attempt durably written and read back with matching digests; producer/config accepted; receipt issued by trusted receipt authority; issuer/store/registry checks pass; policy is effective and unrevoked at operation admission. Empty output satisfies none of these conditions by itself.

No stable view or equivalent mutation guarantee means completeness is `NOT_OBSERVED`; state is `PARTIAL` or `FAILED`, no receipt is issued, and no snapshot is admitted. A permission or iterator error after zero entries is never COMPLETE. An empty output after normal exhaustion is still not COMPLETE without every other predicate above.

## 6. Trust boundary and service ownership

The application composition root alone constructs `MultiSourceSnapshotService` with the private verifier, trusted resolver/store, immutable registry pin, and trusted clock. Public requests may provide expected opaque identity values and a durable receipt reference plus snapshot/manifest input. Public caller APIs, CLI, and plugins may not provide or replace `resolver`, `registry`, `clock`, `verification_result`, `issuer_proof`, `issuer_id` for receipt issuance, or `trusted` boolean. Unknown injected keys reject with `CALLER_TRUST_INJECTION`. No public builder, loader, or reconciliation planner bypasses the service.

Producer identity comes from the trusted launcher/composition context and registered implementation. Scope-policy issuer is assigned by the trusted policy store from its authenticated policy-authority writer principal and is checked for `ENUMERATE_SOURCE_SCOPE_POLICY`; the decision's `issuer_id` is not caller- or producer-selected metadata. Receipt issuer comes from the authenticated receipt-store writer principal and is checked for `ENUMERATION_RECEIPT`. Producer cannot select either issuer. A content digest proves bytes only; it does not prove origin, issuer, successful execution, or complete enumeration.

The verifier resolves durable receipt, artifact, attempt, policy, trust registry, revocation, and store provenance independently. Store lookup and artifact/receipt bytes must be independently resolvable in a fresh verifier/service instance. Self-attestation by snapshot builder, manifest builder, producer-authored issuer strings, caller-created records/capabilities, cached ALLOW, and caller time are rejected.

## 7. Stable source view acceptance contract

A scope adapter must produce (a) one immutable/versioned definition whose digest covers exact membership semantics, and (b) a stable point-in-time view ref/digest before enumeration. Enumeration reads only that view. Acceptable view evidence is either a source-native immutable snapshot/version token or an adapter-enforced equivalent that proves relevant membership cannot mutate during the entire enumeration and that the result is bound to the exact membership generation.

A mutable directory/catalog name, pre/post listing without a source guarantee over all membership mutations, a cursor that can move across generations, or an opaque ref without resolvable bytes is insufficient. The service compares definition and view bindings across policy, attempt, artifact, receipt, expected request, and snapshot. Any mismatch fails closed. If adapter semantics cannot prove stable completeness, mark completeness `NOT_OBSERVED`, disallow COMPLETE, receipt, and current snapshot authority.

## 8. Failure-code family (closed)

Every future refusal returns exactly one primary code from this closed set, with optional non-authoritative diagnostic refs. Codes are stable machine identifiers; diagnostics cannot weaken denial.

| Code | Meaning |
|---|---|
| `SCOPE_MISMATCH` | Expected/source/record scope ID differs. |
| `SCOPE_DEFINITION_MISMATCH` | Exact immutable membership definition digest differs. |
| `SOURCE_VIEW_MISMATCH` | Source-view ref or digest differs or is unpaired. |
| `UNSTABLE_SOURCE_VIEW` | Adapter cannot provide a stable view/equivalent guarantee; completeness is NOT_OBSERVED. |
| `ENTRY_SET_DIGEST_MISMATCH` | Populated or EMPTY commitment differs from required exact preimage. |
| `ENTRY_COUNT_MISMATCH` | Count differs from canonical artifact/manifest exact length or variant count. |
| `NONTERMINAL_ATTEMPT` | Attempt remains RUNNING or terminal projection is absent. |
| `PARTIAL_ENUMERATION` | PARTIAL state or unresolved omissions cannot authorize a snapshot. |
| `FAILED_ENUMERATION` | FAILED state cannot authorize a snapshot. |
| `CANCELLED_ENUMERATION` | CANCELLED state cannot authorize a snapshot. |
| `UNKNOWN_PRODUCER` | Producer identity is absent from pinned registry. |
| `CONFIGURATION_MISMATCH` | Implementation/configuration digest is not exactly registered. |
| `WRONG_ISSUER_ROLE` | Policy, receipt, or revocation issuer lacks required role. |
| `POLICY_MISMATCH` | Purpose, decision, scope/view binding, policy digest, or policy record is invalid. |
| `EXPIRED_POLICY` | Trusted admission time is outside `[not_before, expires_at)`. |
| `REVOKED_POLICY` | Exact ALLOW decision is currently revoked. |
| `REVOCATION_UNRESOLVED` | Required revocation status stream is absent, unresolved, stale, or unauthenticated. |
| `REGISTRY_DRIFT` | Loaded registry bytes/generation disagree with deployment pin or admitted state. |
| `ARTIFACT_DIGEST_MISMATCH` | Artifact ref/envelope/payload bytes/digest disagree, including changed bytes under same ID. |
| `RECEIPT_DIGEST_MISMATCH` | Receipt bytes, canonical form, or self-excluded digest disagree. |
| `ATTEMPT_DIGEST_MISMATCH` | Attempt bytes/state or digest disagree. |
| `IDENTITY_PAYLOAD_CONFLICT` | A create-once ID is reused with different canonical payload bytes. |
| `DURABLE_RECORD_UNRESOLVED` | Store lookup or fresh resolution of required receipt/artifact/attempt/policy record fails. |
| `CALLER_TRUST_INJECTION` | Caller attempts to inject trusted resolver, registry, clock, verification, issuer proof, issuer choice, or trusted flag. |
| `SELF_ATTESTATION` | Builder/producer attempts to create or supply its own trusted receipt or verified capability. |
| `AUTHORITY_GENERATION_CHANGED` | Serializable snapshot generation/pin is stale at compare-and-admit. |
| `MANIFEST_EMPTY_FORBIDDEN` | Caller attempts to use `MultiSourceManifest(entries=())`. |
| `DUPLICATE_SOURCE_MEMBER` | Enumeration emits the same exact member more than once. |
| `INVALID_ENUMERATION_TRANSITION` | Attempt lifecycle leaves the allowed RUNNING-to-one-terminal state machine. |

## 9. Future file ownership and shared-surface control

This is a proposed ownership map for a separately authorized implementation task. No path below is created or edited by Task 1.

| Future path | Exclusive responsibility/owner |
|---|---|
| `src/vip_fvs/enumeration_contracts.py` | Closed values, IDs, enum sets, exact serializers, digest preimages, refs, contract validators. One writer owns this shared API. |
| `src/vip_fvs/enumeration_store.py` | Trusted create-once durable records, authenticated principal metadata, independent resolution, serializable authority snapshots, generation compare-and-admit. One writer owns storage semantics. |
| `src/vip_fvs/source_scope_view.py` | Scope-definition resolution and stable source-view acquisition; no member enumeration. One writer owns adapter/view seam. |
| `src/vip_fvs/source_scope_enumerator.py` | Registered producer execution against supplied view, result artifact, explicit exhaustion/lifecycle. One writer owns enumerator. |
| `src/vip_fvs/scope_enumeration_policy.py` | View-bound `ENUMERATE_SOURCE_SCOPE` decision issuance and policy/revocation operations. One writer owns policy issuance. |
| `src/vip_fvs/enumeration_authority.py` | Private verifier, trust/registry/revocation checks, operation-bound capability, failure mapping. One writer owns verifier. |
| `schemas/c03/enumeration_trust_registry.v1.json` | Future reviewed immutable producer/issuer registry artifact. Registry owner is repository/policy owner; release pin owner is composition-root/release owner. No registry file is created now. |
| `src/vip_fvs/source_adapter.py` | One exclusive C03 snapshot-service owner may change only the existing snapshot construction/load/reconciliation boundary and its internal composition wiring. No independent concurrent writer to this shared file. Preserve existing manifest bytes and non-empty invariant. |
| `tests/vip_fvs/unit/test_enumeration_contracts.py` | Contract values, canonicalization, preimages, IDs, unknown/duplicate fields. |
| `tests/vip_fvs/unit/test_enumeration_store.py` | Create-once, trusted writer, independent resolution, generation/revocation. |
| `tests/vip_fvs/unit/test_source_scope_view_and_policy.py` | Stable view and view-bound decision ordering. |
| `tests/vip_fvs/unit/test_source_scope_enumerator.py` | Lifecycle, exhaustion, partial/failure and result artifact. |
| `tests/vip_fvs/unit/test_enumeration_authority.py` | Resolver/verifier equality, roles, policy, registry and capability boundary. |
| `tests/vip_fvs/unit/test_enumeration_snapshot_binding.py` | Both variant construction/load binding and public API injection refusal. |
| `tests/vip_fvs/integration/test_source_scope_enumeration_authority.py` | Fresh-instance durable resolution and build/load/reconcile admission. |
| `tests/vip_fvs/adversarial/test_source_scope_authority_fail_closed.py` | Attack oracles in §10. |

Shared-write conflict rules: `enumeration_contracts.py` is a shared contract surface and has exactly one owner per implementation batch; all consumer writers depend on its frozen interface and do not edit it. `source_adapter.py` is owned by one snapshot integration task only; store, policy, verifier, and enumerator tasks must not edit it. Registry data/pin changes are a separate owner-controlled shared surface and are excluded from all other worker ownership. Test files are split by component; the snapshot integration owner alone writes the two snapshot-binding tests. A task requiring ownership outside these boundaries records a contract delta and stops before overlapping another writer.

## 10. Attack-case to future test-oracle crosswalk

Each accepted design attack case maps to one named future test oracle. The oracle names are normative stable requirements; no implementation is created here.

| Attack case | Required named test oracle |
|---|---|
| Empty output caused by I/O/permission/iterator failure | `test_zero_entries_after_permission_or_iterator_failure_never_complete` |
| Empty output caused by timeout, filter uncertainty, interruption | `test_empty_output_after_timeout_or_uncertain_filter_never_complete` |
| Caller-created COMPLETE attempt without stored receipt | `test_caller_created_complete_attempt_without_durable_receipt_is_denied` |
| Forged/caller-inserted receipt or wrong store writer | `test_receipt_requires_authenticated_create_once_store_writer` |
| Receipt digest mismatch, noncanonical bytes, extra field, duplicate key | `test_receipt_digest_canonical_and_closed_schema_fail_closed` |
| Digest-preimage/type/schema ambiguity or accidental self-inclusion | `test_record_digest_preimages_are_type_scoped_and_exclude_only_own_digest` |
| Same artifact ID with changed payload/envelope bytes | `test_same_artifact_ref_with_changed_bytes_is_denied` |
| Wrong source scope in any linked record | `test_scope_mismatch_across_request_receipt_attempt_artifact_policy_is_denied` |
| Wrong or substituted snapshot revision | `test_snapshot_revision_substitution_is_denied` |
| Wrong entry digest or count | `test_entry_set_digest_and_count_mismatch_are_denied` |
| RUNNING, PARTIAL, FAILED, CANCELLED, absent or nonterminal attempt | `test_only_explicit_complete_terminal_attempt_yields_receipt` |
| Unknown/revoked producer | `test_unknown_or_revoked_producer_is_denied` |
| Unregistered code/configuration digest or implementation identity | `test_producer_implementation_and_configuration_must_match_pin` |
| Unknown issuer, wrong role, issuer spoofing | `test_issuer_identity_origin_and_role_are_enforced` |
| Registry digest drift or unaccepted generation | `test_registry_digest_and_generation_must_match_release_pin` |
| Expired or not-yet-effective ALLOW; caller clock/boolean | `test_policy_uses_trusted_clock_and_half_open_effectivity` |
| Revoked ALLOW, absent/unresolved/stale revocation | `test_revocation_is_resolved_and_monotonic_at_every_use` |
| DENY or revision-scoped PolicyDecision substitution | `test_scope_purpose_allow_required_and_revision_policy_rejected` |
| Policy issuer selects an unregistered policy configuration digest | `test_policy_configuration_digest_must_match_issuer_registry_entry` |
| Populated manifest digest/body swapped while receipt retained | `test_populated_manifest_body_and_digest_match_receipt` |
| Cross-scope EMPTY replay | `test_empty_commitment_cannot_replay_across_scope_definition` |
| Cross-view EMPTY replay or mutation during scan | `test_empty_receipt_binds_exact_stable_source_view` |
| No immutable view/version or equivalent stability guarantee | `test_unstable_view_keeps_completeness_not_observed_and_denies_complete` |
| Scope name reused with changed membership definition | `test_scope_definition_digest_prevents_scope_name_rebinding` |
| Source-view ref/digest mismatch in policy/attempt/artifact/receipt/snapshot | `test_source_view_binding_mismatch_at_each_link_is_denied` |
| Producer selects issuer or claims another producer identity | `test_producer_cannot_select_issuer_or_self_assert_identity` |
| Forged writer metadata or trusted-principal compromise | `test_writer_identity_comes_from_store_context_not_record`; trusted-principal compromise remains explicitly outside threat model |
| Registry/revocation generation changes after resolution before admission | `test_generation_change_between_resolution_and_admission_denies` |
| Registry/revocation changes after admission | `test_revocation_after_admission_blocks_every_subsequent_use` |
| Resolver injection through request/CLI/plugin | `test_public_boundary_rejects_caller_trust_injection` |
| Caller-fabricated or serialized internal capability | `test_verified_capability_has_no_public_construction_or_replay` |
| Wildcard scope or revision ID substituted for scope | `test_exact_scope_ids_only_and_revision_substitution_denied` |
| `MultiSourceManifest(entries=())` used to represent EMPTY | `test_empty_variant_never_constructs_empty_multi_source_manifest` |
| Missing/extra fields, duplicate keys, false/incomplete enumeration, malformed provenance, noncanonical bytes or ambiguous variant | `test_snapshot_union_closed_canonical_and_unambiguous` |
| EMPTY construction supplies no durable proof or triggers source discovery | `test_empty_build_requires_explicit_resolved_receipt_and_performs_no_discovery` |
| Same zero set but changed snapshot revision/provenance must remain distinguishable | `test_empty_snapshot_digest_changes_with_revision_or_receipt` |
| Durable references must resolve after fresh service/store instance | `test_receipt_attempt_artifact_and_policy_resolve_after_restart` |
| Legacy unscoped populated manifest paired with EMPTY/remove-all | `test_legacy_unscoped_manifest_cannot_authorize_scoped_reconciliation` |
| EMPTY-to-EMPTY replay creates work or touches index/source | `test_empty_to_empty_replay_has_no_index_or_source_side_effects` |
| Remove-all lacks selected existing generation/space or identity mismatches | `test_remove_all_requires_exact_existing_generation_and_space_context` |
| Locator path normalization changes a prior exact key | `test_reconciliation_preserves_exact_locator_strings_without_normalization` |
| Two future tasks claim the same shared write path or leave a future path ownerless | `test_future_file_ownership_is_disjoint_and_complete` |
| Snapshot builder self-issues receipt | `test_snapshot_builder_cannot_issue_or_self_attest_receipt` |
| Bare digest or ArtifactEnvelope treated as issuer authentication | `test_content_digest_and_envelope_prove_integrity_not_issuer` |
| Caller provides registry, resolver, fake clock, verification result, issuer proof, trusted bool | `test_public_builder_rejects_every_trust_root_injection` |
| Mutable source scope accepted as COMPLETE | `test_mutable_scope_without_stable_view_cannot_be_complete` |

The two design inputs' attacks overlap intentionally; one oracle may cover the same named attack once, but every row above has an explicit observable deny/pass condition. Oracles use synthetic adapters/stores only, deterministic fixed clocks through the composition root, and no real archive or external service.

## 11. Independent review record

Independent review is required against the exact committed contract candidate and this attack crosswalk. Review scope is the successor contract only and includes the named owner attacks: self-attestation, mutable view accepted as complete, empty-list ambiguity, issuer spoofing, producer-selected issuer, registry drift, caller resolver injection, revision-policy substitution, digest-preimage ambiguity, cross-scope EMPTY replay, duplicate ownership, and deterministic testability of each load-bearing field.

Review disposition and findings are recorded after the candidate is committed. A review verdict does not grant Task 2, Frozen-Core replacement, registry mutation, or Atlas/controller adoption authority.

## 12. Explicit handoff

This document freezes the proposed successor enumeration-authority contract for owner review. `C03_ENUMERATION_CONTRACT_FROZEN_FOR_REVIEW` is a review-ready contract status, not acceptance or implementation authorization. The next action is owner review/approval of this exact contract before Task 2. No product code, schemas, registry file, C03 core, registry pin, Atlas, or controller was changed by Task 1.
