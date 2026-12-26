# COMP-I02B2 executable generation-validation planning packet

**Authority:** VIP-COMPLETION-RUL-017 (planning authorized; implementation held pending separate release)  
**Accepted cumulative proposed parent:** `6aaf7820802f4a2702795a3d8620455f5148736d` / tree `cd2967652b8f47d9d973a7c3d736f9f2a2cf649c`  
**Exact target main:** `3eed6239a395006409554325b6b256a6f59b1c26` / tree `4e1492ef1d7ee44b048013723706008e4e7f6776`  
**Exact RC03 source:** `24a2211ccfd5e75fc782b35914f704fd3ca90d47` / tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`  
**Mode:** executable planning plus independent read-only contract review; no source edit, test, media, model, index, or persistent-state operation is authorized here.

## Bounded objective and candidate edit set

Plan the smallest coherent generation identity and manifest-validation capability from these two exact RC03 paths:

- `src/vip_fvs/personal_library_generation.py` — blob `a1774f86c6cbc85b7ec21f0857168953ba7583fe`.
- `tests/vip_fvs/unit/test_personal_library_generation.py` — blob `e7267aaed63d3e42bfb38fd6fa9a701e713bf65d`.

Proposed future candidate branch: a unique isolated branch based on cumulative parent `6aaf7820802f4a2702795a3d8620455f5148736d`. The current branch/worktree does not exist and must be created only under a later implementation release with its own exclusive writer lease. Only the two paths above may be edited in that packet. Do not cherry-pick to or mutate canonical `main` or RC03.

This capability validates supplied canonical manifest bytes, their expected digest, bindings against a supplied immutable inventory snapshot, coverage partition/exclusions, and declared generated artifact bytes beneath a caller-supplied root. It validates state; it does not create a generation or artifact, run a job, compute a model embedding, index video, publish a generation, reopen a persisted index, or switch a pointer.

## Complete dependency closure for this slice

Source-level imports in the exact RC03 generation module:

- Python standard library (`dataclasses`, `hashlib`, `json`, `os`, `pathlib`, `re`, `stat`, `typing`, `uuid`).
- `gate0.canonical_json.canonical_bytes`, already present at exact main and RC03 as blob `8a640ff0e34093c12880a59b713d89cab4b24fd7`.
- Lazy runtime type imports from `vip_fvs.personal_library_inventory` (`InventoryEntry`, `InventoryIssue`, `InventorySnapshot`). In the cumulative candidate this resolves to the corrected I02B1 source blob `732570d58324eb5780a662cc0b15f4b0fca5da66`, with registry types from I02A blob `21f5bae94ffae50d86feb301cfdae0154309246c`.

No import dependency exists in this module on `personal_library_jobs`, indexing, `persistent_local_index`, `video_persistence`, model IPC/runtime, storage publication, or Desktop/MCP. They are not needed for this validator's unit-test closure and must not be added “for completeness.” Test helper imports and all run-time effects still need exact reinspection against the isolated cumulative candidate before any execution release.

## Identity-domain and manifest contract map

The RC03 module has no generation-ID derivation function. `generation_id`, `inventory_id`, and `inventory_revision_id` are validated as bounded opaque identifiers. The validator requires both inventory identifiers to equal `inventory.library_id`; both `inventory_revision_id` and `inventory_sha256` must equal the canonical SHA-256 of the full inventory snapshot. It does not derive a model/profile/semantic-space identity or policy/authority identity. Do not invent or attach those fields in this packet.

`inventory_snapshot_sha256` includes every entry's relative path, occurrence ID, content ID, source revision ID, size, mtime, digest and relocation candidate, plus every scan issue. Consequently, the corrected I02B1 occurrence-bound source revision IDs affect the complete inventory snapshot commitment. Identical content may share `content_id`; separate occurrences must retain separate source revision IDs.

The generation manifest schema is exactly `vip.personal-local.library-generation-manifest.v1`, with a closed set of top-level fields: `schema_id`, `generation_id`, `library_id`, `inventory_id`, `inventory_revision_id`, `inventory_sha256`, `inventory_state`, `coverage_state`, `included_occurrence_ids`, `excluded_occurrences`, and `artifacts`. Raw bytes must hash to the caller's expected digest and equal canonical serialization. Artifact references contain opaque artifact ID and kind, relative path, SHA-256 and byte count. The validated return type is constructible only through the validator and freezes canonical bytes and validated facts.

Coverage is an exact partition over inventory entry occurrences and deterministic occurrence identities derived from scan issues. COMPLETE requires no exclusions or inventory issues. PARTIAL requires explicit nonempty exclusions. Issue exclusions must carry the matching issue code. Artifact verification refuses unsafe paths/symlinks, hardlinked files, wrong type/size/digest, oversized data and metadata mutation during reading.

## Compatibility analysis and boundary

Existing discrimination present in the reviewed module is:

1. Manifest schema ID plus a closed top-level field set.
2. Canonical bytes plus externally supplied expected manifest SHA-256.
3. Canonical snapshot SHA-256 over all inventory records, including each occurrence-bound source revision ID.
4. Explicit inventory library identity equality and exact coverage partition.
5. Artifact byte count and digest under a no-symlink path walk.

There is **no explicit revision-derivation-version field** in this manifest schema. Do not add one just because versioning is conceptually attractive. The source does not derive source, generation, video-revision or semantic-space identities. It binds inventory digest and coverage occurrence IDs. RC03 `video_persistence.py` is a downstream consumer with its own video generation/revision domain; it is not required by this module and must remain outside this edit set.

A manifest whose recorded snapshot digest does not match the supplied corrected inventory must fail closed with `LIBRARY_GENERATION_INVENTORY_CONTENT_MISMATCH`. New synthetic manifests can be built from corrected synthetic inventories. A legacy manifest paired with its exact historical inventory snapshot may still validate under the current schema; this validator cannot claim that the historical source-revision derivation was occurrence-bound. Preserve historical receipts. Do not reinterpret IDs, translate them, rewrite manifests, regenerate generations, or reindex operational state. Actual legacy population remains `NOT_OBSERVED`. Before persistent generation publication/reopening, a later explicitly authorized compatibility packet must decide how to establish and persist historical incompatibility at the real boundary.

### Alternatives considered against the inspected source

| Alternative | Existing evidence | Planning disposition |
|---|---|---|
| A. Add an explicit source-revision derivation version to a manifest/state schema | The v1 manifest has a closed field set and no derivation-version field. Adding one changes the schema and does not help validate already-written v1 state. | Do not add a field in I02B2. Reconsider only if a later persistent boundary proves existing schema/IDs cannot distinguish the states. |
| B. Use existing schema, generation, or manifest identities | Manifest schema v1 discriminates manifest structure. Expected manifest SHA and full inventory snapshot SHA bind exact bytes/state. `generation_id` is opaque and has no derivation. These can detect a supplied snapshot mismatch but do not encode which source-revision formula produced an otherwise self-consistent historical snapshot. | Use existing exact digest checks for this bounded validator. Do not claim they are a complete historical derivation discriminator. |
| C. Construct new generation state with explicit incompatibility refusal | The validator already fails when manifest inventory digests do not match the supplied snapshot. Persistent publication/reopen code would need to decide what to do when it encounters established legacy/corrected binding mismatch. | Planning preference for a later boundary: fail closed on demonstrated mismatch; permit separately authorized new generation construction from a corrected snapshot, without translating old IDs. No persistence behavior is added here. |
| D. Explicit migration or regeneration | The population and durable references affected by old IDs are `NOT_OBSERVED`; no safe migration transaction has been inspected. | Retain as a later separately authorized option after population and all persisted consumers are observed. No migration, rewrite or reindex now. |

## Transfer/correction classification and regression plan

The two RC03 files are a proposed unchanged capability transfer, subject to independent static review. The I02B1 correction is already in the candidate parent and is not part of I02B2. No behavior change is currently proposed for the validator; do not manufacture a RED. First verify its existing behavior against new I02B1 inventory objects through characterization.

The exact RC03 test file has nine top-level tests covering:

1. Partial coverage only with verified inventory and explicit exclusions.
2. Unavailable/revoked inventory refusal.
3. Canonical/schema/digest/incomplete/corrupt/ambiguous manifest refusal.
4. Exact coverage partition over all verified inventory occurrences.
5. Inventory snapshot digest binding and uncertainty refusal.
6. Explicit exclusion of scan issues with matching reason codes.
7. Empty and all-excluded inventory state distinction.
8. Artifact byte digest verification and tamper detection.
9. Symlinked artifact-parent refusal.

A focused compatibility characterization should add the smallest test in the authorized test file: create two generated files under one selected temporary library root with identical bytes and explicitly equal nanosecond mtimes; scan with the corrected inventory module; assert equal content IDs and distinct occurrence-bound source revision IDs. Construct a second `InventorySnapshot` with the same library ID, occurrences and file facts but replace each source revision ID with the exact historical RC03 formula `rev_` + UUID5(library namespace, `sha256:size:mtime_ns`). Construct a fixture manifest from that legacy snapshot, then validate it against the corrected snapshot and assert the existing `LIBRARY_GENERATION_INVENTORY_CONTENT_MISMATCH`. Finally construct and validate a manifest from the corrected snapshot. Avoid claiming that a historical manifest is always invalid: a fully matched historical snapshot remains a distinct historical identity state. This is a cross-identity characterization, not automatic migration.

The exact approved test-design and final implementation scope remain subject to independent packet review. Any actual code/test write, fixture execution, dependency install, or broader selector requires the separate implementation/execution release.

## Execution effects and future controlled qualification

The source module itself performs no import-time filesystem operations. Calling `verify_generation_artifacts` opens and reads only paths explicitly supplied by a caller; tests create generated files and temp directories under pytest basetemp. Do not point it at a real library, existing index, archive, output directory or user file. Static inspection must confirm all test outputs are under a unique campaign-owned temporary root.

If later released, reuse the established Python 3.13.18 / pytest 8.3.3 environment and minimal `env -i`, candidate-local `src:experiments`, no bytecode/plugin autoload/pytest cache, CPU and wall bounds used in Q01-0002/I02B1. Record exact interpreter/module versions and imported paths, command, time, stdout/stderr, candidate before/after hashes and scratch root. Run only the inventory+generation focused file if the test imports remain within the inspected closure. No model, provider, archive, real media, persistent index, publication or service operation is included. These limits are a proposal for later authority, not permission now.

## Exclusive ownership and recovery

Current durable state lives in the isolated accepted candidate and this campaign directory. A later implementation release must bind a fresh isolated worktree/branch to exact parent `6aaf7820802f4a2702795a3d8620455f5148736d`, record a unique run/lane identity, exclusive two-path write set and lease, verify clean HEAD/tree before writing, and preserve the accepted parent. If the native thread binder is unavailable, report the observed blocker; do not fall back to shared checkout. If released work has a prerequisite/collection failure, preserve the attempt and resolve environment/import causes before classifying behavior. Any behavioral change must use test-first evidence. Never retry a released one-shot test without new authority.

## Downstream frontier (planning only)

- I02B3 jobs persistence/restart reconciliation and I02B4 generation publication/reopen may be mapped in parallel. Do not freeze separate implementation slices if atomic publication, job liveness and recovery require one larger transaction boundary.
- I02B5 indexing/runtime integration remains downstream; it may require added `video_persistence`, model/runtime and modified persistent-local-index contracts. Its closure is larger and not implied by this validator.
- Desktop/MCP are separate product surfaces and remain out of this slice.

## Acceptance and residual limits for a future released candidate

A later bounded candidate could be accepted only if exact path/blob review and focused tests establish: canonical manifest/digest behavior; complete and partial coverage; occurrence/revision digest binding under the corrected inventory contract; fail-closed mismatch for stale inventory-bound manifests; safe artifact verification; exact candidate lineage; unchanged accepted I02A/I02B1 blobs; generated-only effects. Acceptance would establish a bounded deterministic generation-manifest validation capability. It would not establish persistence compatibility, publication, indexing, runtime, real-media behavior, desktop/MCP product readiness, or operational state migration.

## Independent packet review requested

Read-only review the exact RC03 generation source/test identities, proposed parent and two-file edit set, dependency closure, all identity-domain distinctions (especially the absence of semantic-space/policy identity and source-revision version field), compatibility statements, generated-fixture assertions, execution effects, ownership/recovery plan and acceptance limits. Return ACCEPT or NEEDS_CORRECTION with concrete issues. Do not run tests or edit files.

Independent read-only review returned ACCEPT for the plan body and exact path/blob identities. The reviewer confirmed the dependency closure, identity distinctions, schema/compatibility description, fixture strategy, execution boundary, ownership/recovery and acceptance limits. Limitation: RUL-017 was observed in the live Architect conversation, but no separate ruling artifact existed in the campaign directory for the reviewer to compare verbatim. This packet records the observed binding requirements and does not claim an independent RUL-017 text comparison.

## Implementation release requested

**None in this packet.** This artifact prepares the I02B2 implementation release request required by RUL-017; code edits and test execution remain `NOT_AUTHORIZED_PENDING_SEPARATE_RELEASE`.
