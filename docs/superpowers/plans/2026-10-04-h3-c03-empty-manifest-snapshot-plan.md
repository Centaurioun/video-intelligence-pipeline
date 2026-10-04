# H3-C03 Empty Multi-Source Snapshot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` after the successor C03 contract is authorized. This plan is design output only; it does not authorize implementation.

**Goal:** Add a provenance-bound EMPTY snapshot variant so C03 can deterministically reconcile a complete zero-entry current source snapshot, including remove-all and restart replay.

**Architecture:** Keep the existing populated `MultiSourceManifest` invariant and digest contract. Add a closed source-snapshot envelope with scoped populated and explicit EMPTY variants. Both variants carry producer evidence binding their source scope, snapshot revision, completion, policy, and exact entry-set digest; this prevents cross-scope remove-all. C03 receives an already selected generation/space context from its caller, and C04 binds both envelope snapshot digests and that context in its existing file-backed journal.

**Tech Stack:** Python frozen dataclasses, canonical UTF-8 JSON/SHA-256, pytest, existing SQLite/vector storage and restart/recovery APIs.

**Spec:** `docs/superpowers/specs/2026-10-04-h3-c03-empty-manifest-snapshot-design.md`

## Global Constraints

- Do not treat a manifest as authorization to use or delete sources.
- Preserve exact locator equality and do not resolve or canonicalize locators.
- Preserve source media and historical vector bytes; removal changes only the exact stored locator association and applicable active metadata.
- Do not create or open an index generation merely to populate result identity for an empty input.
- Bind both populated and empty snapshots to a complete named source scope, stable snapshot revision, and immutable enumeration/policy provenance that proves the exact entry-set digest.
- Require previous/current source scopes to match before planning or applying any operation; refuse legacy unscoped populated snapshots for remove-all.
- Preserve populated manifest serialization and digest behavior; do not make `MultiSourceManifest(entries=())` valid.
- Preserve idempotent previous/current reconciliation across restart and bind it to exact manifest digests, generation ID, and space ID.
- Do not modify a C03 Frozen Core, Atlas authority, or upstream producer contract without separate explicit authorization.
- No protected/archive media, model/provider access, source mutation, index-generation migration, or Gate promotion.

## Review Focus

- Empty must be a completed enumeration rather than a missing/failed scan: reject incomplete or unprovenanced evidence in the EMPTY builder and loader.
- The previous populated set must be proven to belong to the same scope: equal strings asserted by the caller do not establish this; require producer artifacts bound to each exact entry-set digest.
- Empty snapshot identity must not be confused with a source revision or semantic generation: use separate types/fields and validate their domains.
- Caller-supplied generation/space must be checked against the existing index before removal: no hidden generation creation on empty inputs.
- A changed locator spelling remains a distinct key: test exact locator strings through planning, removal, and journal replay.
- Restart after a removal side effect and before journal completion must converge: use exact-key idempotent removal and verify vector/database invariants after reopen.

## Future implementation preconditions

Do not start this plan until an owner-authorized successor C03 contract exists and the exact current C03 core, C02 candidate, and B02 removal contract have been reconciled. The supplied task identity names C03 v1.0.2 (`b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c`), while the audited checked-in core at the requested base is v1.0.0. The accepted empty-snapshot design must be incorporated into the authorized contract and dependency fingerprints first.

The implementation also requires an accepted upstream producer/verifier contract for both variants, plus passing upstream verifier tests. Its closed `CompletedEnumerationAttempt` record contains `attempt_id`, `source_scope_id`, `entry_set_digest`, `producer_id`, `configuration_digest`, and terminal `state`; its `ScopePolicyDecision` contains `decision_id`, `source_scope_id`, `purpose=ENUMERATE_SOURCE_SCOPE`, `decision`, `effective_at_use`, `expires_at`, `revocation_ref`, and the registered issuer reference. The receipt binds the scope, snapshot revision, `enumeration_status=COMPLETE`, exact entry-set digest, scope-decision reference, and attempt ID. The verifier resolves the durable receipt, digest-bound `ArtifactEnvelope`, terminal COMPLETE attempt, registry-accepted producer/configuration digest, and effective/unrevoked scope-level ALLOW decision. The current revision-based `PolicyDecision` cannot authorize an empty scope, and current artifact digests do not authenticate their issuer. If this upstream contract does not exist, stop before constructing either scoped snapshot; C03 must not fabricate the evidence. Legacy unscoped populated manifests remain usable by existing C02 callers but cannot be reconciled with EMPTY until an authorized producer/verifier supplies a valid scope binding.

## Files and responsibilities

- Modify `src/vip_fvs/source_adapter.py`: immutable scoped-populated and EMPTY snapshot types, union type, explicit builders, save/load/canonical digest support; retain current populated manifest behavior.
- Create `tests/vip_fvs/unit/test_empty_multi_source_snapshot.py`: both variants' serialization, scope/provenance binding, canonicalization, and compatibility oracles.
- Create `src/vip_fvs/multi_source_lifecycle.py`: deterministic plan/apply over the union and explicit generation/space context.
- Create `tests/vip_fvs/integration/test_multi_source_lifecycle.py`: C03 operation planning and exact remove-all behavior.
- Create `src/vip_fvs/multi_source_recovery.py`: implement journal validation for EMPTY on either side and bind its exact digest plus generation/space.
- Create `tests/vip_fvs/integration/test_multi_source_recovery.py`: restart/replay coverage with empty current and empty-to-empty pairs.
- Inspect `src/vip_fvs/real_source_service.py` and `src/vip_fvs/cli.py`: change a caller only if the authorized user-facing invocation is explicitly in the successor contract. The current service prepares one source and has no multi-source-manifest caller.
- Update only the explicitly authorized contract registry/receipt after implementation acceptance; do not edit Frozen Core or Atlas files under this plan without the separate approval described above.

## Interfaces

The authorized successor contract should settle exact names before implementation. This plan assumes the following shape:

```python
@dataclass(frozen=True)
class ScopedPopulatedSnapshot:
    snapshot_revision_id: str
    source_scope_id: str
    enumeration_artifact_id: str
    enumeration_artifact_digest: str
    scope_decision_ref: str
    manifest: MultiSourceManifest
    snapshot_digest: str

@dataclass(frozen=True)
class EmptyMultiSourceSnapshot:
    snapshot_revision_id: str
    source_scope_id: str
    enumeration_artifact_id: str
    enumeration_artifact_digest: str
    scope_decision_ref: str
    snapshot_digest: str

MultiSourceSnapshot = ScopedPopulatedSnapshot | EmptyMultiSourceSnapshot

@dataclass(frozen=True)
class VerifiedSourceScopeEnumeration:
    source_scope_id: str
    snapshot_revision_id: str
    entry_set_digest: str
    enumeration_artifact_id: str
    enumeration_artifact_digest: str
    scope_decision_ref: str
    producer_attempt_id: str

class MultiSourceSnapshotService:
    # Provisioned once by the application composition root. Its constructor
    # and resolver are private to that root; request handlers cannot replace it.
    def build_scoped_populated(
        self, *, manifest: MultiSourceManifest,
        receipt_ref: str, now: str,
    ) -> ScopedPopulatedSnapshot: ...

    def build_empty(
        self, *, receipt_ref: str, now: str,
    ) -> EmptyMultiSourceSnapshot: ...

    def load(self, snapshot_ref: str, *, now: str) -> MultiSourceSnapshot: ...

    def plan_reconciliation(
        self, previous: MultiSourceSnapshot, current: MultiSourceSnapshot,
        *, generation_id: str, space_id: str, now: str,
    ) -> MultiSourceReconciliationPlan: ...

    def reconcile(
        self, previous: MultiSourceSnapshot, current: MultiSourceSnapshot,
        *, generation_id: str, space_id: str, now: str,
    ) -> MultiSourceReconciliationResult: ...
```

`TrustedEnumerationEvidenceResolver` is an upstream-owned application capability with these methods: `load_receipt(receipt_ref) -> (closed_payload, ArtifactEnvelope)`, `load_attempt(attempt_id) -> CompletedEnumerationAttempt`, `load_scope_decision(decision_ref) -> ScopePolicyDecision`, and `is_registered_producer(producer_id, configuration_digest) -> bool`. The composition root provisions one `MultiSourceSnapshotService` with the accepted local provenance/policy stores and private resolver; request handlers, callers, CLI arguments, and plugins have no resolver parameter or low-level planner/constructor entry point. The only public C03 reconciliation API is this service: `plan_reconciliation` is a read-only preview, and `reconcile` is the sole operation that verifies evidence, plans, applies exact removals, and coordinates journal recovery/replay. `multi_source_lifecycle.py` and `multi_source_recovery.py` contain private helpers only; callers cannot invoke their planner, apply loop, or journal replay directly. The private pure planner is callable only after service verification; it must not treat snapshot fields or caller-created verification values as proof. This is the trust boundary: a caller may not replace the resolver or pass a resolver result as proof. The service's build methods resolve the receipt and invoke `verify_source_scope_enumeration` internally, then check `entry_set_digest` against the populated inner manifest digest or fixed canonical empty-set digest. They do not accept a `VerifiedSourceScopeEnumeration` supplied by a caller: that dataclass is technically constructible in Python and is not an authorization boundary. The verifier checks the receipt's closed schema and canonical digest, exact `ArtifactEnvelope.binds(receipt_payload)`, agreement between envelope and completed attempt IDs, attempt input scope/output entry-set digest and terminal `COMPLETE` state, exact registered enumerator/configuration identity, and the scope decision's trusted authority, ID, scope, purpose, status, expiry, and revocation. `ScopePolicyDecision` is a new typed scope-level policy record; do not pass the existing non-empty revision-scoped `PolicyDecision` for EMPTY. The service loader resolves evidence again. Its reconciliation method re-resolves both snapshots immediately before calling the private planner/apply/recovery functions, verifies exact snapshot-to-evidence binding and equal scope, and rejects caller-assembled or stale values before any operation. The verifier, trusted resolver, and service provisioning are upstream prerequisites, not functions C03 may stub with caller-provided values. Each serialized envelope body includes a schema discriminator and canonical `snapshot_digest`; the generation/space context is run identity and does not enter the source snapshot digest.

The EMPTY entry-set commitment uses the existing manifest schema with exactly zero entry objects, but remains invalid as a standalone `MultiSourceManifest`:

```python
EMPTY_ENTRY_SET_DIGEST = hashlib.sha256(
    _canonical_manifest_bytes({
        "entries": [],
        "schema_version": "vip_fvs.multi_source_manifest.v1",
    })
).hexdigest()
```

The envelope digest body has this fixed shape (the union tag is `POPULATED` or `EMPTY`; omit `inner_manifest_digest` for EMPTY and include the fixed empty-set digest as `entry_set_digest`):

```python
entry_set_digest = manifest.manifest_digest if manifest else EMPTY_ENTRY_SET_DIGEST
if verified.entry_set_digest != entry_set_digest:
    raise ValueError("ENTRY_SET_DIGEST_MISMATCH")
body = {
    "schema_version": "vip_fvs.source_scope_snapshot.v1",
    "variant": "EMPTY" if isinstance(snapshot, EmptyMultiSourceSnapshot) else "POPULATED",
    "snapshot_revision_id": verified.snapshot_revision_id,
    "source_scope_id": verified.source_scope_id,
    "enumeration_artifact_id": verified.enumeration_artifact_id,
    "enumeration_artifact_digest": verified.enumeration_artifact_digest,
    "scope_decision_ref": verified.scope_decision_ref,
    "entry_set_digest": entry_set_digest,
}
if manifest is not None:
    body["inner_manifest_digest"] = manifest.manifest_digest
snapshot_digest = hashlib.sha256(_canonical_snapshot_bytes(body)).hexdigest()
```

`_canonical_snapshot_bytes` uses the same existing serializer settings as `_canonical_manifest_bytes`: `json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")`.

### Task 1: Add the explicit EMPTY snapshot value and serializer

**Files:**
- Modify: `src/vip_fvs/source_adapter.py`
- Create: `tests/vip_fvs/unit/test_empty_multi_source_snapshot.py`

**Interfaces:**
- Consumes: a durable receipt reference verified through the application-owned `MultiSourceSnapshotService` and (for POPULATED) an unchanged `MultiSourceManifest`.
- Produces: `ScopedPopulatedSnapshot`, `EmptyMultiSourceSnapshot`, `MultiSourceSnapshot`, evidence-only builders, and round-trip save/load support.

- [ ] **Step 1: Write focused failing tests** for canonical round trip of both variants, distinct digests for distinct snapshot revisions/provenance, explicit EMPTY discriminator, service-verified evidence binding to the exact inner digest, cross-scope rejection, and rejection of wrong/mismatched durable evidence. Also assert request callers cannot substitute the resolver, only the service is exposed as reconciliation API, a caller-created snapshot or `VerifiedSourceScopeEnumeration` cannot bypass service verification, the populated builder still rejects `()`, and a populated manifest's existing bytes/digest remain unchanged.
- [ ] **Step 2: Run the new tests** with `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/unit/test_empty_multi_source_snapshot.py`. Confirm failure is behavioral, not collection/environment.
- [ ] **Step 3: Implement the frozen envelope types and closed serialization** in `source_adapter.py` behind `MultiSourceSnapshotService`. Reuse the existing canonical UTF-8 JSON settings and duplicate-key/canonical-file checks. Resolve durable receipt evidence through the service-owned resolver at each builder/load boundary; never accept caller-created resolver or verifier-result instances as proof. Require distinct POPULATED/EMPTY variant tags, bind the verified entry-set digest to the exact inner manifest/empty-set digest, include all scope/provenance identity in envelope digest input, and never read/enumerate source paths.
- [ ] **Step 4: Run the focused tests** and the existing `tests/vip_fvs/unit/test_source_adapter.py`; verify old populated manifest bytes and digests remain byte-identical.
- [ ] **Step 5: Review source ownership and compatibility** against the exact authorized upstream evidence producer. If provenance can only be fabricated by the builder, stop and return the producer contract delta rather than weakening validation.

### Task 2: Plan and apply populated-to-empty reconciliation

**Files:**
- Create: `src/vip_fvs/multi_source_lifecycle.py`
- Create: `tests/vip_fvs/integration/test_multi_source_lifecycle.py`
- Read-only: `src/vip_fvs/multi_source_index.py`, `experiments/persistent_local_index/indexer.py`, `experiments/persistent_local_index/storage.py`

**Interfaces:**
- Consumes: `MultiSourceSnapshot`; an already selected, existing generation/space context; the accepted C02 index operation; the accepted B02 exact-key removal operation.
- Produces: immutable plan/result values through `MultiSourceSnapshotService.plan_reconciliation` and `.reconcile`, with previous/current snapshot digests, exact matched source scope, exact caller generation/space, deterministic per-locator operations, and explicit dispositions.

- [ ] **Step 1: Add RED oracles** for same-scope populated-to-empty planning and cross-scope refusal. The same-scope plan orders each prior exact locator as REMOVED, carries its revision/content/digest/provenance, and preserves both envelope digests, scope, and caller generation/space. A different-scope pair must fail before any operation is planned.
- [ ] **Step 2: Run the focused test** `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_lifecycle.py::test_populated_to_empty_plans_every_exact_locator_removal`. Confirm it fails because the union plan/apply surface is absent.
- [ ] **Step 3: Implement a private pure deterministic planner** reachable only through `MultiSourceSnapshotService` after it has re-resolved and verified durable evidence for both inputs. The private planner requires equal source-scope IDs, but does not treat snapshot fields or caller-created verification values as proof. EMPTY-to-EMPTY returns no operations. Same-scope populated-to-EMPTY returns one REMOVED operation per prior exact locator, ordered by the repository's frozen UTF-8 operation key. Refuse bare legacy populated manifests. Do not infer changes from paths or digest identity and do not touch persistent state while planning.

The EMPTY branch of the pure planner follows this shape:

```python
if previous.source_scope_id != current.source_scope_id:
    raise ValueError("SOURCE_SCOPE_MISMATCH")
if isinstance(current, EmptyMultiSourceSnapshot):
    prior_entries = () if isinstance(previous, EmptyMultiSourceSnapshot) else previous.manifest.entries
    removals = tuple(
        Removal(entry=entry)
        for entry in sorted(prior_entries, key=lambda e: str(e.source_path).encode("utf-8"))
    )
    return MultiSourceReconciliationPlan(
        previous_snapshot_digest=previous.snapshot_digest,
        current_snapshot_digest=current.snapshot_digest,
        source_scope_id=current.source_scope_id,
        generation_id=generation_id,
        space_id=space_id,
        removals=removals,
    )
```
- [ ] **Step 4: Add a RED apply test** with a synthetic accepted removal adapter; assert the selected existing generation is identity-checked before the first removal, no index call occurs for EMPTY, every prior association is removed, and no source path is opened, rewritten, normalized, or deleted.
- [ ] **Step 5: Implement the narrow apply loop** that uses only exact B02 removal. Require same-scope proof plus pre-existing matching generation/space; refuse absent/mismatched context before any operation and never use removal as a way to create a generation for EMPTY.
- [ ] **Step 6: Verify remove-all state** by checking all old exact location rows absent, last-reference object/sample visibility deactivated, historical rows/vector bytes unchanged, and generation/space unchanged. Add EMPTY-to-EMPTY zero-call/no-mutation assertions.
- [ ] **Step 7: Run** `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_lifecycle.py tests/vip_fvs/integration/test_multi_source_indexing.py experiments/persistent_local_index/tests/test_source_lifecycle.py`.

### Task 3: Bind empty snapshots to restart journal replay

**Files:**
- Create: `src/vip_fvs/multi_source_recovery.py`
- Create or modify: `tests/vip_fvs/integration/test_multi_source_recovery.py`
- Read-only: `experiments/persistent_local_index/storage.py`

**Interfaces:**
- Consumes: closed scoped `MultiSourceSnapshot` union, exact C03 plan, same source scope, existing generation/space identity.
- Produces: canonical journal records bound to previous/current snapshot digests, same source scope, and generation/space, with existing stable operation-ID and atomic-write rules retained.

- [ ] **Step 1: Write failing journal tests** for same-scope populated-to-empty and empty-to-empty pairs, including refusal for cross-scope pairs, legacy unscoped prior state, changed snapshot revision/provenance, generation mismatch, or space mismatch.
- [ ] **Step 2: Run each new test** and record the expected behavioral failure before changing recovery code.
- [ ] **Step 3: Implement journal input validation** to accept both scoped variants and use their canonical snapshot digests. Preserve closed fields, deterministic bytes, operation IDs, temp-write/fsync/replace behavior, and the existing SQLite-authoritative vector-tail check.

The journal identity retains all domains separately:

```python
journal_identity = {
    "previous_snapshot_digest": previous.snapshot_digest,
    "current_snapshot_digest": current.snapshot_digest,
    "source_scope_id": current.source_scope_id,
    "generation_id": generation_id,
    "space_id": space_id,
}
```
- [ ] **Step 4: Inject a crash after one exact removal commits but before its COMPLETE journal write.** Close all handles, reopen the same generation/space, resume the unchanged pair, and assert pending removal replay reports an idempotent no-op without changing locations, rows, vectors, or lifecycle state.
- [ ] **Step 5: Run** `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_recovery.py tests/vip_fvs/integration/test_multi_source_lifecycle.py experiments/persistent_local_index/tests/test_source_lifecycle.py experiments/persistent_local_index/tests/test_storage.py`.

### Task 4: Confirm caller boundary and produce accepted contract evidence

**Files:**
- Read-only unless explicitly authorized: `src/vip_fvs/real_source_service.py`, `src/vip_fvs/cli.py`
- Contract registry/receipt: only exact paths named in the successor task authority.

**Interfaces:**
- Consumes: accepted C03 successor core, accepted C02/B02 dependency heads, and upstream empty-snapshot provenance contract.
- Produces: no implicit source-discovery caller. If an authorized CLI caller exists, it must pass the EMPTY snapshot and selected generation/space context explicitly.

- [ ] **Step 1: Search all callers** of `build_multi_source_manifest`, `load_multi_source_manifest`, `index_multi_source_manifest`, and `plan_multi_source_reconciliation`. Confirm the existing real-source service remains per-source unless the successor contract adds a specific caller.
- [ ] **Step 2: Add or update only the explicitly authorized caller test.** Reject caller changes that discover source directories, assume an empty failure is authoritative, derive snapshot identity from generation identity, or create a new index generation for an empty input.
- [ ] **Step 3: Run focused tests and static checks** named by the successor contract, then `git diff --check`. Record exact commands and outputs in the accepted run receipt.
- [ ] **Step 4: Verify schema fixtures and docs** agree on the same discriminator, field set, canonical digest body, exact locator ordering, and recovery key before marking the successor candidate ready.

## Completion gates

- The owner has separately authorized an exact C03 successor contract and any upstream producer contract changes.
- Focused tests prove valid EMPTY construction, populated compatibility, deterministic remove-all planning, fail-closed preconditions, no source mutation, and process-restart idempotency.
- The current and previous snapshot digests, matched source scope, and generation/space are stable through journal close/reopen.
- Cross-scope snapshots and legacy unscoped prior manifests fail closed before any removal.
- No code opens/creates a generation solely for an empty input or routes empty state through a per-source indexer.
- The exact accepted branch/candidate and dependency fingerprints are recorded; no canonical-main merge is implied.
