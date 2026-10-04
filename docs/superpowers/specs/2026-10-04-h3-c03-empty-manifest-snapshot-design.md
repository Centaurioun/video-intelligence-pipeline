# H3-C03 Empty Multi-Source Snapshot Contract Design

## Decision

**Status: `C03_EMPTY_SNAPSHOT_DESIGN_READY`**

The current source-manifest contract cannot represent a valid empty snapshot, and its populated manifest does not identify the complete source scope it represents. The smallest contract-safe C03 boundary is a closed, discriminated source-snapshot envelope with two variants: a scoped populated snapshot wrapping the existing unchanged `MultiSourceManifest`, and a distinct EMPTY snapshot carrying no entry manifest. Both represent a *completed, authoritative enumeration of one named source scope*. The EMPTY variant carries a literal zero-entry result; it is not a populated manifest constructed by omission or an incomplete scan.

Both variants carry the same source-scope ID, stable snapshot revision/ID, and immutable provenance reference to a completed-enumeration artifact and its applicable discovery-policy decision. The artifact binds that scope and snapshot revision to the exact inner populated manifest digest, or to the canonical empty-set digest for EMPTY. The envelope digest includes the discriminator, scope, snapshot revision, artifact and policy references, and inner populated-manifest digest (when present). The existing populated `MultiSourceManifest` shape, bytes, and digest remain unchanged. A populated source manifest without this scope-bound envelope is legacy/unscoped and cannot authorize remove-all reconciliation.

Index `generation_id` and `space_id` remain separate projection identity supplied by the caller from the already-selected generation context. They are not source snapshot identity and are not invented or obtained by opening/creating a generation solely to make an empty reconciliation result non-null. Removal-only and empty-to-empty reconciliation return the caller-bound generation/space IDs and do no indexing. An absent or mismatched generation context fails closed.

## Goals and constraints

- Permit deterministic reconciliation from a populated prior snapshot to an authoritative empty current snapshot, including removal of every prior locator.
- Preserve exact locator equality (`str(Path)` as represented by the existing manifest API); do not resolve, canonicalize, or infer locator equivalence.
- Preserve prior/current entry revision, content, digest, and provenance evidence in planned operations. Empty current state has no source-entry revision; its snapshot-level revision and provenance are explicit.
- Keep both inner manifest bytes and outer snapshot-envelope bytes deterministic and closed-schema. Existing populated-manifest digest behavior stays unchanged. The new snapshot digest covers its variant discriminator, snapshot identity, source-scope identity, completed-enumeration provenance references, and inner manifest digest or explicit empty-set value; it excludes the outer digest field itself.
- Bind reconciliation and restart state to both exact previous/current snapshot digests and the existing generation/space identity.
- Preserve source bytes and paths. Reconciliation removes only stored locator associations through the existing C03/B02 operation; it never deletes, rewrites, or canonicalizes a source.
- Preserve idempotency across process restart. Reapplying an exact previous/current pair to the same generation and space converges without new vector rows or repeated lifecycle transitions.
- Do not turn a manifest or an empty-snapshot attestation into source-use or deletion authorization.

## Current contract evidence

- `SourceManifestEntry` is frozen and includes logical `revision_id`, `content_id`, `Path` locator, SHA-256, stream-selection, inventory digest, policy reference, custody, and optional inventory-artifact identity in `src/vip_fvs/source_adapter.py`.
- `MultiSourceManifest` currently requires a non-empty tuple, unique revision IDs and exact `str(source_path)` locators, and UTF-8 canonical ordering by revision then locator. It has no top-level source-scope/completeness field.
- `build_multi_source_manifest(())` and `load_multi_source_manifest` with an empty entries array both reject empty snapshots. Canonical bytes use UTF-8 JSON, `ensure_ascii=False`, sorted keys, and compact separators. The SHA-256 is over the canonical `{entries, schema_version}` body, not the outer `manifest_digest` field. The loader also requires the raw file to equal the canonical serialization.
- `gate0.inventory.build_inventory` also rejects an empty occurrence set, and its entry-level policy/provenance model has no completed-empty-enumeration record. Therefore simply loosening `MultiSourceManifest` validation would leave the source of the empty assertion unbound.
- Existing `ArtifactEnvelope`/record digests detect payload mismatch but do not authenticate an issuer by themselves. Existing `PolicyDecision` also requires a non-empty revision scope, so it cannot authorize a zero-revision source-scope enumeration. No current accepted source-scope enumeration receipt, scope-level policy decision, or verifier was found. These must be specified as an upstream prerequisite; a plain artifact ID/digest or caller boolean is not sufficient evidence.
- `index_multi_source_manifest` iterates entries to obtain `generation_id` and `space_id` from the stable engine result. With no entries, that call path cannot supply these fields and should not be invoked just to create an index generation.
- `real_source_service.prepare_real_source` is a per-source preparation/retrieval path. No current production caller of `index_multi_source_manifest` or manifest reconciliation exists in `real_source_service`; current integration tests call the multi-source indexer directly. A future thin service/CLI entry point must pass explicit snapshot and generation context rather than inventing either.
- The persistence layer reopens a generation by `GenerationSpec` and verifies its generation/space identity. Location removal uses the exact stored path key and does not open or mutate source media. Existing tests cover low-level removal and vector-tail recovery, but not C03 multi-source replay across restart.
- The prebuild audit at `docs/agent-runs/run-20261004-h3-c03-prebuild-lifecycle-audit/audit.md` already identifies empty-current behavior as unspecified/unrepresentable and does not authorize C03 BUILD.

The audit input identifies task-supplied `h3-c03-core-v1.0.2` SHA-256 `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c`. At the supplied audit base, the checked-in prompt/atlas instead identify v1.0.0 with SHA-256 `4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02`. This design does not claim to reconcile that separate consumed-core delta.

## Proposed snapshot contract

Define a read-only common snapshot protocol for C03 planning and a closed union:

```text
MultiSourceSnapshot = ScopedPopulatedSnapshot | EmptyMultiSourceSnapshot
```

`ScopedPopulatedSnapshot` wraps an existing `MultiSourceManifest` without changing its serialized bytes or digest. `EmptyMultiSourceSnapshot` is a separate frozen value with, at minimum:

- a distinct schema/variant discriminator;
- an opaque `snapshot_revision_id` (logical source-set observation identity, never a content digest);
- a `source_scope_id` identifying exactly which source collection was enumerated;
- a provenance reference to an immutable completed-enumeration artifact and applicable scope-level `ENUMERATE_SOURCE_SCOPE` decision;
- artifact content that asserts completion and binds `source_scope_id`, `snapshot_revision_id`, and the exact entry-set digest (for a populated snapshot, the inner manifest digest; for EMPTY, the canonical empty-set digest);
- `entries = ()` as a literal empty set;
- `snapshot_digest`, SHA-256 over canonical bytes of the complete variant body, including all fields above.

The EMPTY `entry_set_digest` is the SHA-256 of the existing canonical manifest-body encoding for exactly `{"entries":[],"schema_version":"vip_fvs.multi_source_manifest.v1"}` (UTF-8, sorted keys, compact separators). This digest is a set commitment only; it does not make that body a valid `MultiSourceManifest` or bypass the populated builder/loader non-empty invariant.

Snapshot construction, loading, and reconciliation are exposed through one application-owned `MultiSourceSnapshotService` provisioned by the composition root. It owns a private trusted evidence resolver selected from the accepted local provenance/policy stores. Public service methods accept receipt references and snapshot inputs, but no request, caller, CLI argument, or plugin may supply or replace the resolver. No public low-level constructor, loader, or reconciliation planner accepts a resolver or a caller-created `VerifiedSourceScopeEnumeration`; any internal planner is reachable only after the service resolves and verifies durable evidence. The service does no filesystem discovery and does not synthesize a policy decision. Until an upstream producer can supply an authenticated artifact for the exact scope/revision/entry-set digest, neither scoped variant can be constructed. The service loader validates the union with duplicate-key rejection, canonical-byte equality, closed fields, artifact binding, durable evidence resolution, and digest checks. The existing populated-manifest builder/loader retain their non-empty invariant; callers must not pass an empty iterable.

The only public C03 reconciliation API is `MultiSourceSnapshotService`; no public low-level planner or lifecycle function may bypass it. The service re-resolves and verifies evidence for both scoped variants before invoking a private deterministic planner, including EMPTY-to-EMPTY replay. Before planning any operation, it requires equal `source_scope_id` values and valid completion evidence on both sides; a scope mismatch fails before removal. Bare/legacy populated manifests cannot be paired with EMPTY. The private planner does not itself establish trust from snapshot fields or caller-created verification values. It does not infer entry identity from digest or path. An EMPTY current snapshot yields REMOVED for every prior exact locator, ordered by UTF-8 bytes of the exact stored locator string; EMPTY-to-EMPTY yields no operations. Same-locator change classification and add/change-before-remove ordering remain as currently specified for populated snapshots.

### Producer verification and trust boundary

The upstream prerequisite must define a closed `SourceScopeEnumerationReceipt` payload containing `source_scope_id`, `snapshot_revision_id`, `enumeration_status=COMPLETE`, the exact populated `manifest_digest` or canonical empty-set digest, `scope_decision_ref`, and the registered local enumerator/attempt identity. A failed, partial, interrupted, or unclassified attempt cannot issue a completed receipt. Its `ArtifactEnvelope` binds the canonical receipt payload and producer attempt; the durable attempt record binds the exact input scope and output digest and names an enumerator implementation/configuration digest present in the accepted local producer registry. The verifier resolves the registry from the trusted repository contract, not from the receipt itself.

The policy layer must add a typed scope-level decision for `ENUMERATE_SOURCE_SCOPE`, because the existing `PolicyDecision.revision_scope` is non-empty and revision-based. A verifier resolves the receipt, `ArtifactEnvelope`, producer attempt, producer-registry entry, and scope decision from their durable records; checks closed schemas and canonical payload digests; verifies the envelope payload/attempt bindings; requires the attempt's terminal state to be `COMPLETE`; checks the registered implementation/configuration digest and exact scope, snapshot revision, entry-set digest, and decision references; and re-evaluates an effective, unexpired, unrevoked `ALLOW` for that exact scope and enumeration purpose from the accepted policy-decision authority. Integrity digests alone do not establish issuer authority.

The service's public construction methods accept a durable `receipt_ref` and invoke the private verifier internally; they do not accept a `VerifiedSourceScopeEnumeration` argument or resolver from callers. The private verifier result is checked against the wrapped populated manifest or EMPTY sentinel before emitting a snapshot envelope. Before planning/applying any operation, the same service re-resolves and verifies both snapshots' durable evidence and requires equal scope, so a deserialized or caller-assembled snapshot object is not itself proof. `VerifiedSourceScopeEnumeration` is a typed internal result, not serialized as an authorization token; the durable receipt and policy records are resolved again on load/restart and reconciliation. The evidence resolver is selected by the application composition root and cannot be supplied through a request-level API. The verifier and policy extension do not currently exist and require a separately authorized upstream contract/task. Until they do, the EMPTY representation is designed but cannot be constructed by production code.

## Identity, serialization, and restart rules

1. Snapshot digest is a content-and-provenance digest. Snapshot revision/provenance makes repeated observations of the same entries, including two empty observations, distinguishable.
2. Source `revision_id` remains per-entry identity. `snapshot_revision_id` is a separate logical identifier for the source-set observation; it is never substituted for a missing source revision.
3. Both sides of reconciliation carry verified attestations to the same source scope and their own exact entry-set digest. Equal caller-supplied strings alone are insufficient; producer artifacts must bind the fields.
4. `generation_id` and `space_id` are projection/run identity. The reconciliation caller supplies them from the selected existing `GenerationSpec` (or equivalent accepted context); the result returns those exact values. No index is opened or created just to manufacture them.
5. A remove-all operation must preflight the existing selected generation/space before invoking B02 exact-key removal. If the generation or identity is absent/mismatched, fail before planning/applying removals. The B02 call must not be used as an implicit generation creator for an empty snapshot.
6. The C04 journal key binds exact previous/current snapshot digests plus generation/space. Operation IDs use the deterministic C03 plan. A crash after a removal but before journal completion replays the pending exact-key removal; the low-level `removed=false` replay is an accepted idempotent outcome.
7. Manifest format versioning must be explicit. Keep existing populated `MultiSourceManifest` schema/digest rules; add a scoped populated envelope and a distinct EMPTY variant. Legacy unscoped populated snapshots remain readable by existing callers but are refused for destructive reconciliation until an accepted producer attestation binds them to a scope.

## Alternatives considered

| Option | Assessment |
| --- | --- |
| A. Permit `entries=()` in the existing manifest | Not sufficient alone: the existing content-only empty body has one digest for every empty observation, carries no scope/completeness/provenance, and the builder cannot derive it from current non-empty Gate-0 inventory records. Could be reconsidered if a separately accepted envelope supplies all required snapshot identity and provenance and the schema discriminates valid empty from incomplete input. |
| B. Add an explicit EMPTY variant and scope-bind both variants | **Recommended.** Makes intent closed and machine-checkable, lets omission/malformed populated manifests continue to fail, and prevents cross-scope removal by requiring verified scope/completeness evidence on both snapshots. It preserves populated manifest bytes/digests via a wrapper. Costs the envelope type, an explicit constructor/loader path, producer evidence, and consumers that accept the union. |
| C. Add a tombstone/end-of-generation record | Rejected for this task. A per-entry tombstone is the wrong cardinality for an empty set; an end marker mutates source-history semantics and risks conflating source snapshot closure with vector-generation lifecycle. A generation-end tombstone may be appropriate only if the product later needs append-only historical snapshot events or signed lifecycle closure. |
| D. Reuse another repository empty convention | None found in the relevant source inventory, manifest, or persistent-index contracts. Gate-0 inventory itself rejects an empty occurrence set. Generic run manifests and index manifests serve different identity domains and cannot safely stand in for a completed source-scope snapshot. |

## Consequences and scope boundaries

### Contract delta

Required before C03 BUILD: approve a scope-bound snapshot envelope for populated and empty observations, the explicit EMPTY variant, producer proof that binds source scope/completeness/revision to the exact entry-set digest, the deterministic digest domain, C03 same-scope input/result rules, legacy unscoped-snapshot refusal, and C04 replay binding. No accepted producer currently supplies this full proof for an empty set. This is a consumed contract change. The implementation must be tied to a separately authorized successor Frozen Core / atlas reconciliation. This task does not create that successor.

### Schema impact

Add closed source-snapshot envelope variants and frozen dataclasses/protocol in `source_adapter.py`; preserve the existing populated manifest schema and bytes unchanged. Add canonical construction/load/save validation for scoped populated and EMPTY snapshots. Update C03 plan/result annotations to consume only attested variants, require same scope before any removal, and expose exact snapshot digests plus caller-bound generation/space identity. Do not make generic `MultiSourceManifest(entries=())` valid.

### Caller impact

- Both populated and empty snapshot producers must supply exact `source_scope_id`, stable snapshot revision, complete-enumeration provenance bound to the exact entry-set digest, and a verified scope-decision reference.
- C03 callers must pass an already selected and identity-verified generation/space context even when there are zero current entries.
- `real_source_service` stays out of source discovery and has no current manifest caller; if a future authorized caller is added, it passes the context explicitly and does not turn per-source preparation into a collection scanner.
- C02's single-entry index API is not called for an empty set. B02 exact location removal is called only for planned prior locators.

### Recovery impact

C04 must accept either scoped variant on either side of a snapshot pair and bind the exact previous/current snapshot digests, equal scope, generation ID, and space ID. It must reopen/validate the same existing generation and replay incomplete exact-locator removals idempotently. Empty-to-empty resume completes with no source/index operations and no vector or generation mutation. Cross-scope pairs, legacy unscoped prior manifests, and EMPTY current without valid provenance or generation context fail closed before any removal.

### Source-safety impact

“Remove all” means remove every prior stored association from the selected index projection. It never means delete source media, erase historical vector bytes, or rewrite source paths. A complete-empty attestation is evidence that a named source scope was enumerated; it is not an authorization to inspect, index, delete, or otherwise process source bytes.

## Rejected alternatives and reconsideration triggers

- Do not infer EMPTY from absent manifest file, parse failure, interrupted scan, empty directory after a failed enumeration, or an empty optional parameter. Reconsider only when the producer provides an authenticated completed-scope attestation.
- Do not encode generation or semantic-space IDs as source snapshot revision. Reconsider only if a future approved architecture explicitly makes a source snapshot generation index-specific; current contracts keep source occurrence/revision and projection identity distinct.
- Do not issue one tombstone per removed source as the representation of an empty set. Reconsider if a later append-only event log needs historical deletion events independent of snapshot replacement.
- Do not add an `end_of_generation` marker to the existing persistent-index manifest. Reconsider only for an independently specified generation lifecycle state machine.
- Do not widen the existing populated manifest to accept empty entries. Keep its bytes stable and require a separate scope-bound envelope for both populated and empty snapshots.
- Reconsider the separate-variant choice if a repository-approved versioned manifest envelope emerges that supplies equivalent closed-schema identity and provenance without changing populated digest semantics.

## Verification obligations for the future implementation

- Canonical scoped populated and EMPTY bytes are byte-for-byte deterministic and digest-bound; duplicate keys, missing fields, false/incomplete enumeration, malformed provenance, mismatched bound entry-set digest, cross-scope pair, digest mismatch, non-canonical bytes, and ambiguous schema variants fail closed.
- Building an empty variant requires explicit provenance inputs and does not read source paths or enumerate the filesystem.
- `load` round-trips both scoped variants; same empty entry set but different snapshot revision/provenance produces a different snapshot digest.
- Populated serialization/digests and `build_multi_source_manifest(())` rejection remain unchanged.
- Same-scope previous-populated/current-empty yields all prior exact locators as ordered REMOVED operations, preserving prior entry identities; cross-scope or unscoped previous state fails before planning/apply; repeated same pair is idempotent.
- Previous-empty/current-empty produces an empty plan, with no engine indexing, source I/O, vector/SQLite mutation, or generation creation.
- Empty current with absent/wrong generation or space context, invalid provenance, or incomplete enumeration performs no removals.
- Close and reopen between remove-all apply and replay; verify identical snapshot digests and generation/space, no extra rows/vector bytes, no source mutation, no path normalization, and no repeated effective transition.

## Non-goals

This design does not implement the variant, amend C03's Frozen Core/atlas, run protected or real-source enumeration, modify source media, authorize deletion, change the index generation lifecycle, implement the C03 journal, or promote any Gate.
