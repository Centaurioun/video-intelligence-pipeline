# H3-C03 Empty Multi-Source Snapshot Contract Design

## Decision

**Status: `C03_EMPTY_SNAPSHOT_DESIGN_READY`**

The current source-manifest contract cannot represent a valid empty snapshot. The smallest contract-safe addition is a distinct, closed-schema `EmptyMultiSourceSnapshot` variant in the snapshot type accepted by C03. It represents a *completed, authoritative enumeration of a named source scope that returned zero entries*. It is not an empty `MultiSourceManifest` constructed by omission or by an incomplete scan.

The variant carries a stable snapshot revision/ID and an immutable provenance reference to the completed enumeration and its governing discovery-policy decision. Its canonical document and digest include those values. The existing populated-manifest form remains unchanged in shape and meaning; a discriminated serialization union prevents a zero-entry object from being confused with a missing or malformed populated manifest.

Index `generation_id` and `space_id` remain separate projection identity supplied by the caller from the already-selected generation context. They are not source snapshot identity and are not invented or obtained by opening/creating a generation solely to make an empty reconciliation result non-null. Removal-only and empty-to-empty reconciliation return the caller-bound generation/space IDs and do no indexing. An absent or mismatched generation context fails closed.

## Goals and constraints

- Permit deterministic reconciliation from a populated prior snapshot to an authoritative empty current snapshot, including removal of every prior locator.
- Preserve exact locator equality (`str(Path)` as represented by the existing manifest API); do not resolve, canonicalize, or infer locator equivalence.
- Preserve prior/current entry revision, content, digest, and provenance evidence in planned operations. Empty current state has no source-entry revision; its snapshot-level revision and provenance are explicit.
- Keep manifest bytes deterministic and closed-schema. The manifest digest covers the variant discriminator, snapshot identity, source-scope identity, completeness assertion, provenance references, and entries for the populated form. It excludes the outer digest field itself.
- Bind reconciliation and restart state to both exact previous/current snapshot digests and the existing generation/space identity.
- Preserve source bytes and paths. Reconciliation removes only stored locator associations through the existing C03/B02 operation; it never deletes, rewrites, or canonicalizes a source.
- Preserve idempotency across process restart. Reapplying an exact previous/current pair to the same generation and space converges without new vector rows or repeated lifecycle transitions.
- Do not turn a manifest or an empty-snapshot attestation into source-use or deletion authorization.

## Current contract evidence

- `SourceManifestEntry` is frozen and includes logical `revision_id`, `content_id`, `Path` locator, SHA-256, stream-selection, inventory digest, policy reference, custody, and optional inventory-artifact identity in `src/vip_fvs/source_adapter.py`.
- `MultiSourceManifest` currently requires a non-empty tuple, unique revision IDs and exact `str(source_path)` locators, and UTF-8 canonical ordering by revision then locator.
- `build_multi_source_manifest(())` and `load_multi_source_manifest` with an empty entries array both reject empty snapshots. Canonical bytes use UTF-8 JSON, `ensure_ascii=False`, sorted keys, and compact separators. The SHA-256 is over the canonical `{entries, schema_version}` body, not the outer `manifest_digest` field. The loader also requires the raw file to equal the canonical serialization.
- `gate0.inventory.build_inventory` also rejects an empty occurrence set, and its entry-level policy/provenance model has no completed-empty-enumeration record. Therefore simply loosening `MultiSourceManifest` validation would leave the source of the empty assertion unbound.
- `index_multi_source_manifest` iterates entries to obtain `generation_id` and `space_id` from the stable engine result. With no entries, that call path cannot supply these fields and should not be invoked just to create an index generation.
- `real_source_service.prepare_real_source` is a per-source preparation/retrieval path. No current production caller of `index_multi_source_manifest` or manifest reconciliation exists in `real_source_service`; current integration tests call the multi-source indexer directly. A future thin service/CLI entry point must pass explicit snapshot and generation context rather than inventing either.
- The persistence layer reopens a generation by `GenerationSpec` and verifies its generation/space identity. Location removal uses the exact stored path key and does not open or mutate source media. Existing tests cover low-level removal and vector-tail recovery, but not C03 multi-source replay across restart.
- The prebuild audit at `docs/agent-runs/run-20261004-h3-c03-prebuild-lifecycle-audit/audit.md` already identifies empty-current behavior as unspecified/unrepresentable and does not authorize C03 BUILD.

The audit input identifies task-supplied `h3-c03-core-v1.0.2` SHA-256 `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c`. At the supplied audit base, the checked-in prompt/atlas instead identify v1.0.0 with SHA-256 `4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02`. This design does not claim to reconcile that separate consumed-core delta.

## Proposed snapshot contract

Define a read-only common snapshot protocol for C03 planning and a closed union:

```text
MultiSourceSnapshot = PopulatedMultiSourceManifest | EmptyMultiSourceSnapshot
```

`PopulatedMultiSourceManifest` preserves the current per-entry contract. `EmptyMultiSourceSnapshot` is a separate frozen value with, at minimum:

- a distinct schema/variant discriminator;
- an opaque `snapshot_revision_id` (logical snapshot identity, never a content digest);
- a `source_scope_id` identifying exactly which source collection was enumerated;
- `enumeration_complete = true`, asserted by the trusted snapshot producer only after the scope was completely enumerated;
- a provenance reference to the immutable completed-enumeration artifact/digest and its applicable discovery-policy decision;
- `entries = ()` as a literal empty set;
- `manifest_digest`, SHA-256 over canonical bytes of the complete variant body, including all fields above.

The empty-snapshot builder requires these values explicitly and validates their closed schema, digest formats, and binding. It performs no filesystem discovery and does not synthesize a policy decision. Until an upstream producer can supply an authenticated completed-enumeration artifact for an empty scope, it cannot construct this variant. `load` validates it with the same duplicate-key rejection, canonical-byte equality, and digest checks as the populated form. The populated builder/loader retain their existing non-empty invariant; callers must choose the explicit empty constructor rather than passing an empty iterable.

The common C03 plan/reconciliation API accepts the union as either previous or current input, including EMPTY-to-EMPTY replay. It does not infer entry identity from digest or path. An EMPTY current snapshot yields REMOVED for every prior exact locator, in deterministic order; EMPTY-to-EMPTY yields no operations. Same-locator change classification and add/change-before-remove ordering remain as currently specified for populated snapshots.

## Identity, serialization, and restart rules

1. Snapshot digest is a content-and-provenance digest. The empty snapshot ID/provenance makes two separately produced completed-empty observations distinguishable even though both contain zero entries.
2. Source `revision_id` remains per-entry identity. `snapshot_revision_id` is a separate logical identifier for the source-set observation; it is never substituted for a missing source revision.
3. `generation_id` and `space_id` are projection/run identity. The reconciliation caller supplies them from the selected `GenerationSpec` (or equivalent accepted context); the result returns those exact values. No index is opened or created just to manufacture them.
4. A remove-all operation must bind to the already selected generation and space, then remove each prior exact stored locator association. Empty snapshot production alone cannot trigger deletion.
5. The C04 journal key continues to include exact previous/current manifest digests plus generation/space. Operation IDs use the deterministic C03 plan. A crash after a removal but before journal completion replays the pending exact-key removal; the low-level `removed=false` replay is an accepted idempotent outcome.
6. Manifest format versioning must be explicit. Because the populated form remains unchanged, retain its current schema/digest rules; use a distinct empty-variant schema/domain tag. If implementation instead chooses a single versioned union envelope, every populated digest change requires an explicit migration and compatibility plan.

## Alternatives considered

| Option | Assessment |
| --- | --- |
| A. Permit `entries=()` in the existing manifest | Not sufficient alone: the existing content-only empty body has one digest for every empty observation, carries no scope/completeness/provenance, and the builder cannot derive it from current non-empty Gate-0 inventory records. Could be reconsidered if a separately accepted envelope supplies all required snapshot identity and provenance and the schema discriminates valid empty from incomplete input. |
| B. Add an explicit EMPTY snapshot variant | **Recommended.** Makes intent closed and machine-checkable, lets omission/malformed populated manifests continue to fail, binds the empty fact to an observation and provenance, and leaves existing populated entry identity intact. Costs a union type, an explicit constructor/loader path, and consumers that accept the union. |
| C. Add a tombstone/end-of-generation record | Rejected for this task. A per-entry tombstone is the wrong cardinality for an empty set; an end marker mutates source-history semantics and risks conflating source snapshot closure with vector-generation lifecycle. A generation-end tombstone may be appropriate only if the product later needs append-only historical snapshot events or signed lifecycle closure. |
| D. Reuse another repository empty convention | None found in the relevant source inventory, manifest, or persistent-index contracts. Gate-0 inventory itself rejects an empty occurrence set. Generic run manifests and index manifests serve different identity domains and cannot safely stand in for a completed source-scope snapshot. |

## Consequences and scope boundaries

### Contract delta

Required before C03 BUILD: approve a new empty-snapshot variant, provenance/completeness fields and producer binding, a deterministic digest domain, a C03 input/result rule for empty operations, and C04 replay binding. This is a consumed contract change. The implementation must be tied to a separately authorized successor Frozen Core / atlas reconciliation. This task does not create that successor.

### Schema impact

Add a new closed serialized variant and frozen dataclass/protocol in `source_adapter.py`; preserve the populated schema unchanged. Add canonical builder/load/save validation for the EMPTY variant. Update C03 plan/result annotations to consume the union and expose exact snapshot digests plus caller-bound generation/space identity. Do not make generic `MultiSourceManifest(entries=())` valid.

### Caller impact

- Empty snapshot producers must supply exact `source_scope_id`, stable snapshot revision, completed-enumeration provenance, and policy reference.
- C03 callers must pass an already selected and identity-verified generation/space context even when there are zero current entries.
- `real_source_service` stays out of source discovery and has no current manifest caller; if a future authorized caller is added, it passes the context explicitly and does not turn per-source preparation into a collection scanner.
- C02's single-entry index API is not called for an empty set. B02 exact location removal is called only for planned prior locators.

### Recovery impact

C04 must accept the EMPTY variant in either side of a snapshot pair and bind the canonical empty digest, the other snapshot digest, generation ID, and space ID. It must reopen/validate the same existing generation and replay incomplete exact-locator removals idempotently. Empty-to-empty resume completes with no source/index operations and no vector or generation mutation. Empty current without valid provenance or generation context fails closed before any removal.

### Source-safety impact

“Remove all” means remove every prior stored association from the selected index projection. It never means delete source media, erase historical vector bytes, or rewrite source paths. A complete-empty attestation is evidence that a named source scope was enumerated; it is not an authorization to inspect, index, delete, or otherwise process source bytes.

## Rejected alternatives and reconsideration triggers

- Do not infer EMPTY from absent manifest file, parse failure, interrupted scan, empty directory after a failed enumeration, or an empty optional parameter. Reconsider only when the producer provides an authenticated completed-scope attestation.
- Do not encode generation or semantic-space IDs as source snapshot revision. Reconsider only if a future approved architecture explicitly makes a source snapshot generation index-specific; current contracts keep source occurrence/revision and projection identity distinct.
- Do not issue one tombstone per removed source as the representation of an empty set. Reconsider if a later append-only event log needs historical deletion events independent of snapshot replacement.
- Do not add an `end_of_generation` marker to the existing persistent-index manifest. Reconsider only for an independently specified generation lifecycle state machine.
- Do not widen the existing populated manifest to accept empty entries without the scope, complete-enumeration provenance, and discriminant described here.
- Reconsider the separate-variant choice if a repository-approved versioned manifest envelope emerges that supplies equivalent closed-schema identity and provenance without changing populated digest semantics.

## Verification obligations for the future implementation

- Canonical EMPTY bytes are byte-for-byte deterministic and digest-bound; duplicate keys, missing fields, false/incomplete enumeration, malformed provenance, digest mismatch, non-canonical bytes, and ambiguous schema variants fail closed.
- Building an empty variant requires explicit provenance inputs and does not read source paths or enumerate the filesystem.
- `load` round-trips the same EMPTY value; same empty entry set but different snapshot revision/provenance produces a different digest.
- Populated serialization/digests and `build_multi_source_manifest(())` rejection remain unchanged.
- Previous-populated/current-empty yields all prior exact locators as ordered REMOVED operations, preserving prior entry identities; repeated same pair is idempotent.
- Previous-empty/current-empty produces an empty plan, with no engine indexing, source I/O, vector/SQLite mutation, or generation creation.
- Empty current with absent/wrong generation or space context, invalid provenance, or incomplete enumeration performs no removals.
- Close and reopen between remove-all apply and replay; verify identical snapshot digests and generation/space, no extra rows/vector bytes, no source mutation, no path normalization, and no repeated effective transition.

## Non-goals

This design does not implement the variant, amend C03's Frozen Core/atlas, run protected or real-source enumeration, modify source media, authorize deletion, change the index generation lifecycle, implement the C03 journal, or promote any Gate.
