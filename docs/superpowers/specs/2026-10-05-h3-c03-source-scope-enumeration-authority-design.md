# H3-C03 Source-Scope Enumeration Authority Design

**Status:** `C03_ENUMERATION_AUTHORITY_DESIGN_READY`
**Scope:** upstream producer/verifier and scope-policy contract required before C03 may construct either scoped snapshot variant. This document is design only; it does not implement product code, schemas, a Frozen Core, Atlas data, or a controller.

## 1. Decision

C03 snapshot construction requires one resolver-verified, durable `CompletedEnumerationReceipt` for the exact tuple `(source_scope_id, scope_definition_digest, source_view_ref, source_view_digest, snapshot_revision_id, entry_set_digest)`. The same proof path serves `SCOPED_POPULATED` and `EMPTY`. For a populated snapshot, `entry_set_digest` must equal the existing canonical `MultiSourceManifest.manifest_digest`; for EMPTY it must equal the fixed canonical zero-entry commitment in the accepted C03 empty-snapshot design. `MultiSourceManifest(entries=())` remains invalid.

The smallest acceptable trust arrangement is local and deployment-bound: a composition-root-owned verifier resolves immutable records from a trusted local provenance/policy store; an immutable, repository-governed registry identifies accepted producer implementations/configurations and policy issuers; and the deployed application pins the exact registry digest. Receipt and enumeration artifact bytes may be stored by content address, but their digests prove byte integrity only. Trusted store provenance plus the pinned registry establishes the local issuer/producer authority within the threat boundary below. This design does not claim cryptographic non-forgeability against an actor who can alter the trusted application release, registry pin, or trusted store.

`MultiSourceSnapshotService` owns the verifier/resolver. A request supplies only a durable receipt reference plus snapshot/manifest input. It cannot provide a resolver, registry, verifier result, issuer assertion, clock, or trusted boolean. Snapshot construction fails closed until the upstream producer, trusted store, registry pin, and scope-policy authority are actually available and accepted.

## 2. Intent, boundaries, and inputs

The accepted empty-snapshot design refuses to infer successful complete enumeration from an empty list, caller boolean, bare artifact digest, or revision-scoped `PolicyDecision`. This design adds only the upstream proof contract needed for both accepted C03 variants.

Inputs treated as governing design evidence:

| Input | Observed identity/status |
|---|---|
| C03 core named by the task | `h3-c03-core-v1.0.2`, SHA-256 `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c` (identity supplied by the task; exact bytes are not present in this checkout and remain `NOT_OBSERVED`) |
| Accepted empty-snapshot design | branch `codex/h3-c03-empty-manifest-snapshot-design-20261004`, HEAD `262bbe556ab60fafb8b269a59c65666fccf83df9`; status `C03_EMPTY_SNAPSHOT_DESIGN_READY` |
| Shared authority reference | `2b4f098fc9d6870f83f8ec1f8f92ef2061f6bd41` (H3-E02 reconciliation receipt; it does not itself define enumeration trust) |
| Checked-out earlier C03 core evidence | the accepted design's audit records v1.0.0 at `4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02`; not substituted for the task-supplied v1.0.2 |

No C03 core or Atlas file is changed. The missing exact v1.0.2 bytes are recorded, not silently reconciled. That delta must be checked before a successor core/contract preparation task relies on core wording.

## 3. Current-authority inventory

Classifications below concern suitability for proving complete enumeration of an exact named source scope. A mechanism may remain valid in its original narrower context.

| Mechanism | Classification | Current evidence and boundary |
|---|---|---|
| `ArtifactEnvelope` and `ArtifactRef` | `REUSABLE_WITH_EXTENSION` | `src/gate0/contracts/types.py` supplies useful closed-envelope and digest patterns. `binds()` proves payload-byte agreement, not who issued the envelope or whether the attempt ran. The actual Gate-0 type is not reusable as-is: its artifact-type/schema registry is closed and it requires a revision-policy ID. Define a small C03-specific `EnumerationArtifactEnvelope`/`EnumerationArtifactRef` using the same canonical digest convention; do not widen Gate-0 merely to host this contract. |
| `PolicyDecision` / `require_allow` | `INCOMPATIBLE` | `src/gate0/policy.py` requires a non-empty `revision_scope`, has no `ENUMERATE_SOURCE_SCOPE` purpose or scope identity, and takes the decision object at the check boundary. It cannot authorize an empty revision set and cannot be relabeled as scope policy. Its exact revision semantics remain valid for Gate-0. |
| Provenance resolver/store | `NOT_OBSERVED` | No current trusted local store/resolver for C03 enumeration receipts, source-scope decisions, or terminal enumeration attempts was found. Gate-3 resolver helpers accept caller-supplied mappings/callables and are not a service-owned trust boundary. |
| Immutable receipt patterns | `REUSABLE_WITH_EXTENSION` | `src/vip_fvs/real_receipt.py` and `real_preview_receipt.py` provide closed records, canonical serialization, digest sealing, and fresh readback. `src/gate3/receipt.py` consumes persisted evidence and explicitly describes structural content-addressing rather than cryptographic non-forgeability. These are useful format/readback patterns, not issuer authentication or scope-completion authority. |
| Issuer/producer registries | `NOT_OBSERVED` | No current C03-capable registry binds an issuer to scope-policy authority or a producer to an accepted implementation/configuration digest. Gate-3 hard-coded producer identifiers are purpose-specific and do not establish local source-scope trust. |
| Configuration digests | `REUSABLE_WITH_EXTENSION` | `src/vip_fvs/local_preview.py` and Gate-3 evidence bind tool/config descriptions by digest. A digest identifies bytes only. It needs a pinned registry entry that says which implementation and exact configuration digest are accepted. |
| Effective-at-use / revocation | `REUSABLE_WITH_EXTENSION` | Gate-0 checks `effective_at_use`, expiry, and absence of a `revocation_ref`, but it does not resolve a scope decision or revocation authority for this use. The nullable-ref check is insufficient as a revocation store. Other local authorization records with `revoked: bool` are caller/data fields, not a trusted revocation lookup. |
| Source inventory builders | `INCOMPATIBLE` | `src/gate0/inventory.py` and `src/vip_fvs/source_adapter.py` build per-revision inventory-backed entries; Gate-0 requires revision evidence and the multi-source manifest requires at least one entry. Neither proves that every member of a named source scope was enumerated. |
| Real-source preparation | `INCOMPATIBLE` | `src/vip_fvs/real_source_service.py` prepares/probes a selected individual source. It does not enumerate a named multi-source scope or produce scope-completion evidence. |
| `MultiSourceManifest` builder/loader | `REUSABLE_WITH_EXTENSION` | `src/vip_fvs/source_adapter.py` deterministically binds a non-empty ordered entry set and rejects empty input. Preserve its body, bytes, digest, and non-empty invariant; use its exact digest as the populated `entry_set_digest`. |
| Current Gate-0 inventory/discovery authorization | `INCOMPATIBLE` | Current implementation remains valid for its revision-level Gate-0 contract, but it is not a source-scope completion receipt and cannot prove a named scope was completely enumerated. |
| Historical Gate-0 design/plan language | `HISTORICAL_ONLY` | Earlier planning documents cannot be promoted by implication into this new C03 scope-enumeration authority. They remain evidence about Gate-0, not authority for this contract. |
| C03 scope snapshot service/verifier | `NOT_OBSERVED` | The accepted design specifies a future service boundary; no current runtime implementation may be treated as satisfying it. |

The distinction `HISTORICAL_ONLY` is about using older Gate-0 planning text as authority for this new C03 scope. It does not deprecate the current Gate-0 implementation.

## 4. Contract objects

All records are closed-schema, immutable after durable publication, canonically serialized, versioned, and addressed by stable reference plus SHA-256 digest. Unknown fields, duplicate keys, non-canonical bytes, malformed IDs/digests/timestamps, unresolved refs, and digest disagreement reject. A serialized `COMPLETE` label is never sufficient by itself.

### 4.1 `CompletedEnumerationAttempt`

Required closed fields:

| Field | Semantics |
|---|---|
| `attempt_id` | Globally unique immutable identity for one enumeration attempt; never recycled across retries. |
| `source_scope_id` | Exact opaque named scope identity resolved by the trusted scope adapter. No path normalization, revision substitution, or wildcard expansion occurs in the verifier. |
| `scope_definition_digest` | Digest of the exact immutable scope definition/version (root, membership rules, and relevant inclusion/exclusion semantics). A mutable name alone is not a stable scope. |
| `source_view_ref`, `source_view_digest` | Paired reference and digest for the immutable point-in-time source view enumerated. The source adapter must provide a snapshot token/generation or equivalent stable view, and the producer must enumerate only that view. |
| `snapshot_revision_id` | Stable identity for this captured enumeration result; distinct from any source revision ID and from index generation/space IDs. |
| `entry_set_digest` | SHA-256 of the exact canonical populated manifest body or the accepted canonical empty-set commitment. |
| `entry_count` | Non-negative count emitted by the trusted enumeration run. `0` is valid only with terminal `COMPLETE` and the exact EMPTY commitment; count is corroborating output, not independent proof of completeness. |
| `producer_id` | Stable identifier resolved in the pinned producer registry. |
| `configuration_digest` | Digest of the complete behavior-affecting enumeration configuration described in §7. |
| `terminal_state` | One of `COMPLETE`, `PARTIAL`, `FAILED`, `CANCELLED`. `RUNNING` is not a terminal attempt and is never accepted for snapshot construction. |
| `started_at`, `finished_at` | Trusted producer timestamps. `finished_at` is required for any terminal state and must not precede `started_at`. |
| `enumeration_artifact_ref`, `enumeration_artifact_digest` | Paired reference and digest for the persisted canonical result evidence. It may identify the entry-set result payload; it must not be only a caller's manifest claim. |
| `failure_refs` | Canonically ordered immutable refs to failure/omission diagnostics. Empty is permitted for COMPLETE but is not how COMPLETE is inferred; non-empty fatal/unresolved omissions forbid COMPLETE. |

The authorized sequence is: (1) resolve an immutable scope definition and acquire its source-side point-in-time view token without enumerating members; (2) obtain the scope policy decision for that exact scope definition and view; (3) enumerate only that immutable view; and (4) publish the result/attempt and receipt. The trusted producer emits `COMPLETE` only after the configured scope adapter resolves the exact `scope_definition_digest` to an immutable `source_view_ref`/`source_view_digest`, reports normal exhaustion of that view, all members of that view have been validated and included, and the canonical result has been durably written and digest-read back. The view must be a source-side snapshot/version or an equivalent adapter guarantee that relevant membership cannot change during enumeration. Pre/post hashes of a mutable directory name alone are not equivalent unless the adapter contract proves they cover all membership mutations. No missing error, empty output buffer, timeout, iterator end without an explicit normal-exhaustion signal, or absent record implies `COMPLETE`. If the source cannot provide a stable complete view, completeness is `NOT_OBSERVED`; the attempt is `PARTIAL` or `FAILED` and no receipt is issued. A retry is a new `attempt_id`; partial/failed attempt records are retained but cannot be upgraded or overwritten into COMPLETE. Only a new full run can produce a successful result.

The attempt is immutable once terminal. The trusted store enforces create-once by ID and rejects a second payload for the same ID. Any transition events before terminal are separate append-only events; they cannot rewrite the terminal record. A receipt binds only the terminal `COMPLETE` attempt.

### 4.1.1 `CompletedEnumerationArtifact`

The result artifact is a separate closed C03 payload, addressed by `EnumerationArtifactRef` and sealed by `EnumerationArtifactEnvelope`. Its body binds `schema_version`, `attempt_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `snapshot_revision_id`, `enumeration_status`, `entry_count`, `entry_set_digest`, `producer_id`, `configuration_digest`, and `scope_policy_decision_ref` plus `scope_policy_decision_digest`. Its populated result is compared against the exact canonical `MultiSourceManifest` body supplied to C03; its EMPTY result has count zero and the fixed empty-set commitment. The envelope binds the body digest, artifact type/schema, and producer attempt ID. This payload is not a receipt and cannot attest issuer identity; the independent receipt authority resolves it against trusted attempt, policy, registry, and store records before issuing a receipt.

### 4.2 Entry-set digest rule

* **Populated:** `entry_set_digest` equals the exact `MultiSourceManifest.manifest_digest`, whose digest preimage is the existing canonical body `{"entries":[...],"schema_version":"vip_fvs.multi_source_manifest.v1"}`. Compare both digest and canonical body when available. Do not hash the outer manifest digest field, reserialize with different options, or substitute a related list.
* **EMPTY:** `entry_set_digest` equals SHA-256 of the exact UTF-8, sorted-key, compact JSON bytes for `{"entries":[],"schema_version":"vip_fvs.multi_source_manifest.v1"}` using the existing source-adapter canonical serializer settings. The digest is `23fccfd5c114e6dcfeab9c34bd8eb0dce61a2ca85cb300864ad4585edffea5ae`. This is a set commitment only. It does not construct or validate `MultiSourceManifest(entries=())`.
* The verifier checks that `entry_count == len(manifest.entries)` for populated, or `entry_count == 0` for EMPTY. It also checks the exact expected digest. Empty digest reuse across scopes is expected because it commits only to the zero-entry set; scope definition and source view are bound in the policy decision, attempt, and receipt, while snapshot revision is bound in the attempt and receipt. Reuse across another scope, view, or revision is rejected.
* A digest without canonical result bytes and the registered producer's terminal attempt is not evidence of enumeration.

### 4.3 `ScopePolicyDecision`

Required closed fields:

| Field | Semantics |
|---|---|
| `decision_id` | Unique immutable policy-record identity. |
| `source_scope_id` | One exact source scope. Wildcards and scope patterns are invalid in v1. |
| `scope_definition_digest` | Exact digest of the immutable scope definition/version being authorized. |
| `source_view_ref`, `source_view_digest` | Required paired identity for the immutable source view the decision permits the producer to enumerate. The policy authority issues/records the decision after the stable view is acquired but before member enumeration begins. |
| `purpose` | Exactly `ENUMERATE_SOURCE_SCOPE`. No revision ID is fabricated or inferred. |
| `decision` | `ALLOW` or `DENY`; only `ALLOW` can pass verification. Expired/revoked are computed use outcomes, not alternate grant values. |
| `issuer_ref` | Exact authority identity and registry-record digest resolved through the pinned trust registry. |
| `issued_at`, `not_before`, `expires_at` | Canonical timezone-bearing timestamps. At use, trusted clock time must be within `[not_before, expires_at)`. |
| `revocation_ref` | Required reference to the trusted append-only revocation authority/status record for this decision. A null or unresolved ref is a denial. |
| `policy_config_digest` | Digest of the exact policy rules/configuration that produced this decision. |
| `decision_digest` | Digest of canonical decision body excluding this digest field. |

`effective_at_use` is not trusted as a stored/caller-provided boolean. The verifier calculates effectiveness from `decision`, `not_before`, `expires_at`, the trusted clock, exact scope/definition/view/purpose match, accepted issuer, and current revocation state. Any redundant serialized boolean is ignored or rejected by the closed schema. Revision-scoped `PolicyDecision` cannot substitute, even if a revision happens to resemble a scope ID.

### 4.4 `CompletedEnumerationReceipt`

The durable receipt is an immutable record in a trusted receipt/provenance store and contains:

`receipt_id`, `attempt_id`, `source_scope_id`, `scope_definition_digest`, `source_view_ref`, `source_view_digest`, `snapshot_revision_id`, `enumeration_status=COMPLETE`, `entry_set_digest`, `entry_count`, `enumeration_artifact_ref`, `enumeration_artifact_digest`, `scope_policy_decision_ref`, `scope_policy_decision_digest`, `producer_id`, `configuration_digest`, `receipt_issuer_ref`, `scope_policy_issuer_ref`, `producer_registry_record_digest`, `receipt_issuer_registry_record_digest`, `policy_issuer_registry_record_digest`, `trust_registry_digest`, `issued_at`, and `receipt_digest`.

`receipt_digest` is SHA-256 over the canonical closed body excluding itself. It is an integrity seal, not an issuer signature. A receipt authority in the trusted application, separate from `MultiSourceSnapshotService`, creates the receipt only after resolving the terminal attempt, result artifact, producer registration, and scope decision. Authenticity comes from resolving the receipt through the trusted append-only receipt store, which records the trusted writer identity and forbids caller insertion or overwrite, then requiring that writer to equal `receipt_issuer_ref` and checking the receipt issuer, scope-policy issuer, producer, and all registry-record digests against the deployment-pinned trust registry. Artifact bytes are separately resolved and hashed. The C03-specific `EnumerationArtifactEnvelope` provides type/schema identity, producer-attempt binding, content digest, and typed refs; it is not issuer evidence.

The receipt binds the exact tuple `(attempt_id, source_scope_id, scope_definition_digest, source_view_ref, source_view_digest, snapshot_revision_id, COMPLETE, entry_set_digest, entry_count)`, the exact attempt artifact ref/digest, exact policy-decision ref/digest, producer/configuration identity, issuer identity, and registry evidence. It cannot be authored by `MultiSourceSnapshotService` or the snapshot builder. One receipt ID and one attempt ID are create-once. A receipt for another scope/view/revision/entry-set tuple is a different authorization and cannot be repurposed.

### 4.5 `VerifiedSourceScopeEnumeration`

The verifier returns a private, immutable, ephemeral internal capability containing only the verified scope and definition digest, source-view ref/digest, snapshot revision, entry-set digest/count, receipt/attempt/artifact/policy refs and digests, producer/configuration identity, and the trust-registry/policy-store generations used. It has no public deserializer, serializer, or caller-facing constructor. The verifier's module alone creates it using a private construction token; public service APIs never accept it as input. It is discarded after each construction/load/reconciliation check and must be re-resolved at use.

This is an in-process misuse barrier, not a cryptographic boundary against arbitrary code execution inside the trusted Python process. If plugins are not trusted to respect the service boundary, they must run out of process behind a request protocol that exposes only receipt references and values. The current task does not add a plugin runtime.

## 5. Registry, issuer, and configuration trust

Use one small versioned `EnumerationTrustRegistry`, with separate closed entries for:

1. **Producer identities:** `producer_id`, implementation identity/digest, allowed exact `configuration_digest` values, artifact/result schema version, and status (`ACCEPTED` or `REVOKED`).
2. **Issuer identities:** `issuer_id`, one or more exact roles (`ENUMERATE_SOURCE_SCOPE_POLICY`, `ENUMERATION_RECEIPT`), and status (`ACCEPTED` or `REVOKED`). The store's recorded writer identity must have the `ENUMERATION_RECEIPT` role; a scope decision issuer must have `ENUMERATE_SOURCE_SCOPE_POLICY`.

The registry is a local immutable policy/repository artifact. Registration authority is the repository/policy owner through a reviewed change to the tracked registry and deployment pin; runtime request callers, source enumerators, receipt builders, and plugins cannot register or alter entries. The application composition root pins the exact registry SHA-256 for the running release. The producer ID is derived by trusted launch/composition code from the executing registered implementation identity; it is never selected from a request or accepted solely from a producer-authored record. The producer cannot choose the receipt or policy issuer. A distinct receipt-authority method resolves the producer and policy identities, then writes through the trusted store under the receipt-authority principal. The store sets writer identity from its authenticated application/service context, not from receipt fields or arguments.

For this local application, the explicit trust root is the running reviewed application release and its composition root. In-scope attackers are untrusted request data, CLI/plugin arguments, and mutable artifact bytes. An actor able to execute arbitrary code as the trusted application principal, replace the application/release pin, or write the protected provenance/policy store is outside this trust boundary. The store's writer principal and write API must be enforced by the deployment (private store path/API accessible only to the trusted application context); a writer-name string supplied in JSON is never identity evidence. If the deployment cannot enforce this boundary, issuer authentication is `NOT_OBSERVED` and no receipt may be accepted.

The verifier loads the registry as immutable release state and reads policy/revocation records in one serializable authority-store snapshot with monotonic `authority_generation`. It records the generation used in the internal verified capability. Immediately before service admission of the verified snapshot/use, it performs an atomic compare-and-admit against the current generation and pinned release digest. A changed registry/policy/revocation generation denies and requires full re-resolution; it cannot reuse the old capability. Revocation and admission are serialized: a revocation committed before admission denies, while one committed after the linearized admission affects subsequent uses. The capability is operation-bound and cannot be replayed as a public token. If the store cannot provide serializable snapshot plus compare-and-admit, freshness is `NOT_OBSERVED` and the service denies. A registry update is a new reviewed release/pin, not in-place mutation during a running service.

`configuration_digest` is computed over the canonical configuration that can change membership, ordering, inclusion/exclusion, hidden-file handling, symlink handling, filters, pagination, scope-adapter identity/version, stable-view acquisition, and manifest encoding. Secrets and mutable credentials are not included; if credential identity changes enumeration semantics, a non-secret stable credential-policy identity must be represented. The producer registry accepts only explicitly registered digests. A configuration digest names configuration bytes; the pinned producer implementation entry supplies the accepted code identity. Both are required.

Issuer authenticity is intentionally local and bounded: the trusted receipt store's writer identity is bound to an accepted receipt-issuer entry, while each scope decision's issuer identity is bound to an accepted policy-issuer entry under the pinned registry. There is no public-key infrastructure or per-receipt signature in this design because current repository evidence shows a local pipeline and no key lifecycle. If the threat model must include a local actor able to rewrite the trusted store or deployed registry pin, this design is insufficient; that requires a separately authorized platform trust mechanism (for example, OS access controls or signed registry/receipts).

## 6. Independent verifier and service boundary

Internal verifier contract (names illustrative but normative in behavior):

```text
verify_source_scope_enumeration(
    receipt_ref,
    expected_source_scope_id,
    expected_scope_definition_digest,
    expected_source_view_ref,
    expected_source_view_digest,
    expected_snapshot_revision_id,
    expected_entry_set_digest,
    expected_entry_count,
) -> VerifiedSourceScopeEnumeration | VerificationDenied
```

The C03 builder request carries these expected identities as ordinary untrusted values. `build_empty` requires the expected scope ID, definition digest, view ref/digest, and snapshot revision ID because it has no manifest from which to derive them. `build_scoped_populated` also requires these values and derives only `expected_entry_set_digest` and count from its existing manifest. The trusted resolver compares every expected value to durable evidence; request values select what is being requested but do not prove it.

The verifier obtains time from its trusted clock and resolves all evidence itself. It performs this order within one serializable authority-store read snapshot and returns the snapshot's monotonic `authority_generation` in the internal capability:

1. Resolve the receipt reference from the trusted receipt store; verify create-once identity, trusted writer metadata equals `receipt_issuer_ref`, the receipt issuer has the `ENUMERATION_RECEIPT` role, canonical closed bytes, receipt digest, and pinned trust-registry digest.
2. Resolve and hash the completed-enumeration artifact bytes through `EnumerationArtifactRef`. Require the C03-specific envelope's exact type/schema, payload binding, artifact ref/digest agreement, all exact fields listed in §4.1.1, and producer-attempt binding. Same artifact ID with changed bytes is a hard integrity failure. Reuse canonical digest conventions only; do not widen Gate-0's artifact registry.
3. Resolve the immutable terminal attempt; require `COMPLETE`, matching attempt ID, exact scope and scope-definition digest, exact source-view ref/digest, snapshot revision, entry-set digest/count, artifact ref/digest, producer ID and configuration digest. No absent errors/default can produce completion.
4. Resolve the producer identity from trusted execution context plus the exact configuration entry in the pinned registry; require accepted implementation/configuration identity and non-revoked status.
5. Resolve the exact scope policy decision and its bytes; require decision digest, exact `source_scope_id`, `scope_definition_digest`, `source_view_ref`, and `source_view_digest`, exact purpose, `ALLOW`, accepted `scope_policy_issuer_ref` with role `ENUMERATE_SOURCE_SCOPE_POLICY`, exact policy-config digest and issuer registry entry. Resolve current revocation state; require not revoked. Calculate current effectiveness and expiry using trusted time. Require `[not_before, expires_at)` at use.
6. Compare every receipt, attempt, artifact, policy, registry, and caller-expected value for equality. Require exact expected scope, scope-definition digest, source-view ref/digest, revision, entry-set digest, and count. Return the private capability only after every check passes. Before the service admits that capability for build/load/reconciliation, atomically compare the pinned release and `authority_generation`; if either changed, deny and repeat the full resolution.

The service is constructed only by the application composition root with its private trusted resolver and clock. The public service has no `resolver`, `issuer_registry`, `producer_registry`, `verification_result`, or `trusted` request parameter. CLI and plugin entry points may pass a receipt reference and expected identity values only. There is no public low-level C03 builder/planner that bypasses service verification. The successor C03 snapshot envelope must carry `scope_definition_digest`, `source_view_ref`, and `source_view_digest` alongside its scope/revision and proof refs; this is an explicit contract delta to reconcile with the accepted empty-snapshot design before its implementation. For both variants, construction/loading re-resolves the receipt against the exact expected tuple carried by the request manifest or snapshot envelope and validates the exact manifest or empty commitment before admitting the outer snapshot envelope. Reconciliation re-resolves both sides and atomically admits the exact operation against the unchanged authority generation immediately before planning.

The caller may choose a receipt reference, but cannot choose what it proves: the receipt must match the exact requested scope, snapshot revision, manifest digest/empty commitment, and count, and the trusted policy must authorize the exact scope.

## 7. Revocation and freshness

Revocations are append-only, issuer-authenticated status records addressed by `revocation_ref`, stored/resolved through the trusted policy store. Revocation is monotonic for an issued decision: once revoked, it cannot be restored by editing that record; a new decision ID is required. Missing, malformed, unresolved, wrong-issuer, or stale revocation state fails closed. The verifier resolves revocation on each use; it does not cache ALLOW across snapshot build, load, or reconciliation. Registry/release identity, policy decisions, revocation records, and their monotonic generation are read as one serializable authority snapshot. Compare-and-admit is linearized against that generation immediately before use; if the generation changed after resolution, deny and re-resolve. A revocation committed before admission denies; after admission, it denies every subsequent use. Trusted current time is also re-read on each use. Expiry at the current instant is denied (`now >= expires_at`).

`effective_at_use=true` inside caller data, an artifact, receipt, or decision is never evidence. Revocation and expiry are evaluated after durable reference resolution and before any snapshot value is admitted.

## 8. Populated and EMPTY uniformity

Both variants require a valid `CompletedEnumerationReceipt`, `COMPLETE` terminal attempt, registered producer/configuration, and effective unrevoked scope `ALLOW`.

| Variant | Expected count | Expected `entry_set_digest` | Additional binding |
|---|---:|---|---|
| `SCOPED_POPULATED` | exact positive manifest entry count | exact unchanged `MultiSourceManifest.manifest_digest` | Compare canonical existing manifest body and digest; every emitted entry represented exactly once. |
| `EMPTY` | `0` | exact canonical empty-set commitment from §4.2 | No inner manifest object exists. Empty is an explicit COMPLETE enumeration result; it is never inferred from missing entries, `None`, failed preparation, or a failed/partial attempt. |

The outer snapshot envelope continues to bind its variant, source scope, snapshot revision, trusted evidence references, and `entry_set_digest`. The enumeration proof is upstream evidence. It does not alter the inner populated manifest bytes or relax the non-empty builder/loader.

## 9. Attack model

The verifier is designed against untrusted request callers, caller-controlled CLI/plugin arguments, caller-created Python record objects, mutable/untrusted artifact bytes, stale cached decisions, cross-scope/revision/view substitution, and accidental or malicious mismatch among individually well-formed records. The trusted boundary includes the application release/composition root, pinned registry digest, trusted resolver/policy/receipt store and its enforced writer principal, trusted clock, stable-view source adapter, and registered producer implementation. The verifier independently checks durable bindings and policy but does not independently observe the source listing; complete membership remains an assertion of the accepted producer against the bound stable source view. A compromised/incorrect registered producer or dishonest source-view adapter is outside this design's guarantees and requires separate independent enumeration evidence.

It does not defend against an attacker with authority to execute arbitrary code as the trusted application/store principal, replace the application code or pinned digest, alter trusted-store access control, compromise the registered producer while it runs, or subvert the source system so its snapshot token or scope adapter lies about membership. These are root-of-trust failures, not fixed by hashing more records. If those actors enter scope, the design must be reconsidered before implementation; do not describe SHA-256 alone as issuer authentication.

## 10. Fail-closed matrix

| Adversarial case | Required outcome |
|---|---|
| Caller-created `COMPLETE` attempt object with no trusted stored receipt | Reject; objects supplied in request are not resolved proof. |
| Forged or caller-inserted receipt | Reject because it is absent from trusted create-once receipt store or writer identity is not an accepted issuer. |
| Receipt payload digest mismatch / non-canonical or extra-field receipt | Reject before resolving snapshot. |
| Enumeration artifact digest mismatch, `ArtifactEnvelope.binds` failure, or same artifact ID with changed bytes | Reject; content-address collision/substitution is not accepted. |
| Wrong source scope in receipt, attempt, artifact, or scope decision | Reject exact string/opaque-ID mismatch. |
| Wrong snapshot revision | Reject; never substitute source revision or index generation/space identity. |
| Wrong `entry_set_digest` or count | Reject before snapshot construction. |
| `PARTIAL`, `FAILED`, `CANCELLED`, `RUNNING`, missing, or nonterminal attempt | Reject; no current snapshot authority. |
| Unknown or revoked producer | Reject via pinned producer registry. |
| Changed/unregistered configuration digest or implementation identity | Reject via exact producer registry match. |
| Unknown/wrong issuer or registry digest drift | Reject. |
| Expired or not-yet-effective ALLOW | Reject using trusted current time; caller-supplied time/boolean ignored. |
| Revoked ALLOW, missing/unresolved revocation ref, stale policy status | Reject after use-time revocation resolution. |
| `DENY` | Reject. |
| Revision-scoped `PolicyDecision` substituted for scope decision | Reject by type, purpose, schema, and absent exact scope-policy resolver record. |
| Populated manifest digest swapped while receipt is retained | Reject exact digest/body mismatch. |
| EMPTY proof reused for another scope or snapshot revision | Reject because receipt, attempt, policy and expected tuple bind exact scope/revision even though empty-set commitment itself is shared. |
| Source changes while scan is running, or source supplies no immutable view/version token | Reject/record completeness as `NOT_OBSERVED`; no COMPLETE receipt or snapshot authority. |
| Scope name reused after its membership definition changes | Reject unless exact `scope_definition_digest` matches policy, attempt, result artifact, receipt, and expected scope definition. |
| Source-view token/digest differs between scope policy, attempt, artifact, receipt, or snapshot envelope | Reject any mismatch; policy grant and snapshot proof are bound to one exact stable view. |
| Producer record selects a different accepted issuer or claims another producer identity | Reject; producer identity comes from trusted execution context and receipt issuer comes from store write principal, never request/producer record fields. |
| Forged writer metadata or arbitrary-code execution as trusted local principal | Forged metadata is rejected; arbitrary code execution with the trusted principal is explicitly out of scope and invalidates this trust model. |
| Registry/revocation changes after resolution but before service admission | Atomic generation compare-and-admit fails; discard capability and re-resolve, or deny. |
| Registry/revocation changes after admission | Current operation is linearized at admission; later uses must re-resolve and deny when revoked. This does not grant a reusable authorization token. |
| Resolver injection through service request, CLI, or plugin | API rejects unknown input; resolver exists only in composition-root-created service. |
| Caller-fabricated/serialized `VerifiedSourceScopeEnumeration` | Reject; verifier result is never a public service input and has no accepted deserializer. |
| Empty list caused by I/O failure, permissions, filter uncertainty, timeout, or iterator error | Producer emits `PARTIAL`/`FAILED`; it cannot emit `COMPLETE` or a receipt. |
| Scope wildcard or revision-ID substitution | Reject in v1; exact `source_scope_id` only, with no wildcard semantics. |

## 11. Rejected alternatives

| Alternative | Reason rejected |
|---|---|
| Empty list or non-empty manifest alone proves complete enumeration | It contains no trusted scope/exhaustion/completion evidence. |
| Caller boolean such as `complete=true` | Caller assertion is not producer execution evidence. |
| Bare SHA-256 or `ArtifactEnvelope` | Detects content change but does not authenticate the issuer or complete run. |
| Reuse revision-scoped `PolicyDecision` | Requires at least one revision and answers a different policy question. |
| Snapshot builder creates/signs its own receipt | Self-attestation collapses producer and verifier trust; builder has no independent authority. |
| Caller-supplied resolver, registry, clock, verifier result, or trusted flag | Allows trust-root substitution at the call boundary. |
| Cache an ALLOW result into the snapshot permanently | Revocation, expiry, or registry drift after construction must be observed at later use. |
| Treat empty digest as scope-specific | Canonical zero-entry set is correctly reusable; scope/revision authority is bound separately and checked exactly. |
| Add PKI, certificates, or a new network trust service | Not supported by current local-only repository evidence; adds a key lifecycle without a demonstrated need. |
| Use local content digests as cryptographic issuer signatures | Incorrect: digest integrity is not origin authentication. |
| Relax `MultiSourceManifest` to accept zero entries | Violates the accepted design and reintroduces empty-means-failure ambiguity. |

## 12. Contracts required before successor implementation

Owner approval of this design must precede preparation/approval of a successor C03 core or implementation contract. That successor contract must freeze, at minimum:

1. Closed schemas and canonical serializers for `CompletedEnumerationAttempt`, `ScopePolicyDecision`, `CompletedEnumerationReceipt`, trust-registry entries, and revocation records; the scope decision binds the exact source-view ref/digest.
2. Immutable scope-definition/version identity; stable source-view acquisition/reference semantics; adapter completion/exhaustion semantics; mutation-during-scan behavior; error/omission handling; attempt lifecycle; unique IDs; create-once immutability; and durable write/readback behavior.
3. Populated and EMPTY `entry_set_digest` and `entry_count` rules, exact existing manifest body compatibility, and the canonical empty-set preimage.
4. Local trust-registry owner/update process, deployment-pinned digest, producer code/config registration, policy and receipt issuer roles, trusted execution identity, protected store writer principal, registry drift behavior, and explicitly bounded threat model.
5. Trusted receipt/policy store API and trust boundary; authenticated writer identity, receipt and attempt resolution, artifact byte resolution, serializable authority generation, atomic compare-and-admit, and revocation resolution.
6. Verifier algorithm and failure codes, trusted clock semantics, no-caller-time policy, no resolver injection, and private verified-capability lifecycle.
7. C03 service API boundary and snapshot envelope fields (`scope_definition_digest`, `source_view_ref`, `source_view_digest`) for construction, load, and use-time re-verification of both snapshot variants; reconcile this delta with the accepted C03 design before any core update.
8. Focused adversarial verification for every row in §10, with no implementation until the owner approves the successor contract and any required core/dependency fingerprint updates.

The implementation scope should remain local-only. It must not authorize archive-wide execution, provider requests, new cloud egress, model downloads, Gate promotion, or product runtime orchestration beyond the explicitly approved scope enumerator.

## 13. Open limits and disposition

No current trusted local receipt/provenance store, scope policy resolver, source-scope producer registry, or accepted complete-enumeration producer was observed. This design is therefore a contract proposal, not proof that either C03 snapshot can currently be built. That absence is expected at this design stage and does not block specifying the contract. If the owner requires issuer authentication against a same-host actor who can rewrite the trusted application/store, pause successor preparation and obtain a separate trust-platform decision.

**Next action:** owner approval of this design before successor contract/core preparation.
