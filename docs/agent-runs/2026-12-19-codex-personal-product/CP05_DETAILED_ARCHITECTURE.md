# CP05 — Local Library Creation and Incremental Indexing Architecture

**Status:** Detailed design authorized by VIP-RUL-400. This is a design proposal only. CP05 production implementation, actual folder access/indexing, image-model execution, archive access and release activation remain pending separate authority.

## Goal and acceptance boundary

A personal user can create a named local library from a chosen folder, build and resume a useful local video index, then search the same library from Desktop or MCP. Creating a library is ordinary product operation: it must not require scientific study receipts, Gate/pilot admission, hardware signatures, recurring approvals, artificial lifetime query/session quotas, sudo or network connectivity. Existing evidence integrity, immutable sources, safe cancellation, provenance and source-native timing remain mandatory.

Acceptance requires: (1) a native folder picker and durable permission on Desktop; (2) stable library identity decoupled from current path; (3) deterministic, resumable inventory and source revision tracking; (4) incremental reuse without silently reusing incompatible derived assets; (5) bounded cancellable jobs with truthful progress; (6) atomic immutable generation publication and recovery; (7) Desktop/MCP visibility of the same library through a shared local core; and (8) tests for path relocation, source mutation, interruption, duplicate/match handling, concurrent clients, corruption and safe shutdown. Real model quality/throughput qualification is separately CP08.

## Six-cycle design record

1. **User/product intent:** turn the admitted sample-library candidate into a convenient general personal discovery app. The key missing path is user-selected-folder acquisition through resumable indexing; search over an already prepared snapshot exists. No archive execution or scientific outcome is implied.
2. **Current evidence and constraints:** `index-local` accepts a local source and index root; `index-multi` reads a manifest and has synthetic-only restrictions; `source-select` records locators without inspecting media. Personal Local snapshots verify/publish existing member artifacts and search existing generations. Desktop has a status-oriented Index Manager and text setting for an inventory root, but no picker was found. Inspected MCP tools are read-only and server manifests are startup inputs. Reuse these modules and preserve source-native PTS/timebase and assertion-level evidence types.
3. **Alternatives:** (A) extend current one-shot CLI and require users to compose paths/manifests manually — reject as the primary product flow because it does not supply convenient library lifecycle/progress/recovery; keep CLI as an operator/debug interface. (B) put scanning/indexing logic in Swift Desktop and add a separate MCP path — reject because the clients would diverge in validation, job state and provenance. (C) one shared local Python core with a Desktop folder authorization and thin MCP library/job/search operations — recommend; it fits current module ownership and keeps consistent source/index contracts. (D) invent a new indexing/vector engine or add remote/cloud fallback — reject absent measured retrieval need and contrary to local-first/offline scope.
4. **Contract proposal:** Desktop creates a library record, obtains a scoped root permission, and sends a typed `CreateLibrary` request to the core. The core assigns stable `library_id`, stores a bookmark/permission reference in user-scoped config, inventories supported files into an immutable source manifest, then creates a durable `IndexJob`. A job plans work by source revision and compatible artifact profile, reuses exact compatible artifacts, creates new per-source results in staging, records per-item checkpoints, and atomically publishes a new immutable library generation only when the manifest and every included artifact/reference verify; excluded occurrences have explicit status and reason. Search pins one published generation for each request. MCP lists/selects the same library and may submit/cancel an indexing job only through the same core and permission authority; it does not receive arbitrary filesystem access from query arguments. Existing MCP read-only contract must be explicitly extended in a later implementation package.
5. **Failure/recovery review:** source files may be renamed, moved, modified, removed, unreadable, cloud-placeholder-only or concurrently changed; folders may be revoked; the app may terminate at any point; a worker may fail mid-video; a generation may be incomplete/corrupt; clients may disagree about active library or runtime release. Never delete/alter source media or drop a source because of duplicate matches. Persist job journal and source identity before work; resume only after revalidating source revision and compatible profile. Treat missing/revoked permission as deferred, not removed. A partial/corrupt artifact set is never visible as published. Per-file unavailable/unsupported items may appear in a fresh partial-coverage generation only if the root was successfully revalidated and deterministically inventoried; all included references must verify and excluded expected occurrences must carry explicit reasons. If the root itself is unavailable/revoked or inventory completeness uncertain, defer fresh publication and retain the last generation. Per-file unavailable/unsupported items may be represented in a fresh partial-coverage generation only when the selected root was successfully revalidated and deterministically inventoried; every included reference must verify and every excluded expected occurrence must have an explicit reason. If the root itself is unavailable/revoked or inventory completeness is uncertain, do not publish a fresh coverage claim: keep the last verified generation searchable and report deferred inventory. If atomic publish/permission validation cannot be proven, retain last good generation and expose an actionable state.
6. **Decision and qualification:** use existing index/search and immutable snapshot primitives where their contracts fit; add an orchestration layer only after CP04 model ownership/IPC contracts settle. A successful synthetic design test does not qualify real model quality, full archive scale, native picker UX, security-scoped bookmark expiry behavior or MPS. Keep those explicit acceptance gates.

## Proposed modules and ownership

| Concern | Existing reusable surface | CP05 gap / proposed owner |
|---|---|---|
| Single video indexing | `src/vip_fvs/cli.py:index-local`, `_index_local_product` | Refactor behind a typed core callable only after contracts; CLI remains thin adapter |
| Multi-source identity | `source_adapter`, multi-source manifest and index code | Folder inventory and stable library registry that maps library ID to immutable manifests |
| Durable generation/indexing | `experiments/persistent_local_index` generation spec, provenance, SQLite/vector artifacts, locks, reuse/search | Promote appropriate lifecycle behind shared core; validate its source-revision and cancellation contracts before reuse |
| Personal library publication/search | `personal_local_library_snapshot.py`, artifacts, session and search modules | Connect library generations to an ordinary library lifecycle without scientific pilot admission |
| Desktop library surfaces | `LibraryWorkspaceViews.swift`; `VIPDesktopApp.swift` bridge | Native folder picker, library create/select, job progress/cancel/retry, diagnostics; use security-scoped bookmark and stop access on completion/shutdown |
| Desktop bridge | `BridgeContracts.swift` typed operation/argument validation | Add typed create/list/select/index/status/cancel operations only after core contract is frozen |
| MCP | `mcp_server.py`, `mcp_tools.py` current startup manifest and read-only tools | Add bounded library/job/search operations to same core; root selection remains explicit Desktop/user permission workflow, no path supplied by arbitrary query |
| Durable state | Existing manifest, run provenance, generation and locking conventions | User-scoped library registry and append-safe job journal; versioned schema/migration and corruption recovery |

The application may expose multiple libraries, but one selected library context must be explicit per request. Desktop and MCP need not share UI selection state; both address the same stable `library_id` and observe the core's current published generation. A single active model worker/resource owner remains CP04's responsibility. CP05 indexing requests queue through that boundary for model operations; indexing jobs do not create their own competing model loader.

## Seven-step ordinary workflow

1. **Create library:** user names it and selects a folder in Desktop. Validate a directory, persist a security-scoped bookmark, assign `library_id`; do not scan before explicit create action.
2. **Inventory:** deterministic walk of supported video types, stable relative locators, file identity/size/mtime hints and content digest policy; skip symlinks escaping selected root; record unreadable/unsupported/placeholder items as visible statuses. Never infer deletion from a transient absence.
3. **Plan:** compare inventory with the last published source manifest and compatible artifacts. Classify unchanged/reusable, changed/reprocess, new/process, missing/defer, and incompatible/rebuild. Keep source-native integer PTS plus rational timebase for derived moments. Duplicate identities are annotations for possible reuse; they never rewrite or exclude the source.
4. **Process:** use bounded resource-aware scheduling under CP04. Record per-video attempt, tool/model/profile/config identities and progress. Per-file work is idempotent; cooperative cancel occurs at safe boundaries; blocked native work uses CP04 worker termination and lock ownership contract. No automatic replay of an ambiguous in-flight operation without proving idempotence.
5. **Persist progress:** journal job state and completed compatible artifacts durably, checkpoint after each source unit, support interruption/resume, and retain failed item diagnostics. Revalidate source identity before resuming; if modified, schedule a new revision rather than overwriting old provenance.
6. **Publish:** verify artifact digests/references and source manifest, then atomically publish immutable generation pointer. Search continues to use previous generation until the new generation is complete; rollback means selecting the last verified generation, never mutating its contents.
7. **Discover:** Desktop and MCP query the same selected library generation through the shared core. Return source-attributed results with typed evidence and provenance; semantic/model timestamps remain approximate, source-native PTS/timebase stays authoritative for playback resolution. Preview/playback remains original source playback, not media export.

## Persistence and recovery contract

- Store library registry, bookmarks, job journals and index generations in user-owned application support storage; no privileged paths or global daemon. Exact storage layout is an implementation-plan decision after runtime packaging (CP06) constraints are reconciled.
- Library ID is opaque/stable, not a hash of an absolute path. Root relocation requires user relink or bookmark resolution, then re-inventory; matching content does not silently move ownership.
- Source revision identity includes content digest and relevant stream/technical identity. Stat metadata is a fast change detector only, not definitive content identity when correctness requires a digest.
- Jobs have stable job ID and explicit queued/running/cancelling/interrupted/failed/published states, idempotency key, pinned release/profile, source manifest revision, checkpoints and typed errors. Job progress is observable but never grants authorization.
- Only one writer publishes a library generation at a time. Separate libraries may inventory concurrently subject to resource policy; model-heavy work obeys CP04's shared owner and lease rules.
- Source removal from a published library requires a stable re-inventory under valid root access and an explicit reconciliation policy. It does not delete source files or old generations automatically.
- On app crash, last published generation stays searchable. Interrupted work resumes only from durable verified checkpoints. Corrupt journal/artifact causes bounded refusal and recovery diagnostics, not silent reset.
- No cloud fallback. Offline operation remains the default; network is not needed for indexing absent a separately approved provider feature.

## Rejected choices

- Asking users to hand-author manifests, hashes or config records for ordinary library setup.
- Treating current allowed-root text entry as adequate UX or assuming arbitrary folder permission survives relaunch.
- Implementing independent Desktop and MCP indexing pipelines.
- Mutating source video, canonicalizing paths in a way that loses original locators, automatically deleting duplicates, or removing sources on transient access failure.
- Publishing partially built indexes or replacing the last good generation before integrity checks.
- A lifetime query/session/index quota; bounded queues, per-job cancellation and hardware/resource containment remain appropriate.
- Requiring pilot/scientific receipts for ordinary personal libraries.
- Adding a new database/vector system, cloud dependency, daemon, launch agent or model owner without measured need and separate authority.

## Proposed CP05 acceptance map for later implementation authority

- **Library UX:** create/rename/select/list; native folder selection; bookmark persistence/revoke/relink; clear empty, unsupported, denied and offline states.
- **Inventory integrity:** deterministic manifest; hidden files/symlinks policy; source immutability; digest and stream identity; duplicate/moved/renamed sources; add/change/remove/missing/permission-revoked distinction.
- **Incremental correctness:** unchanged source reuses only exact compatible artifacts; modified source creates new revision; model/config/index format change invalidates only dependent artifacts; provenance links all derived claims.
- **Durable job control:** progress events, pause/cancel, app/process interruption, restart/resume, worker crash, queue saturation, stale job, lease/resource containment, no accidental in-flight replay.
- **Atomicity:** staging isolation, digest verification, publish pointer atomicity, concurrent writer exclusion, previous-generation search during rebuild, rollback and corrupt-state recovery.
- **Cross-client contract:** Desktop and MCP see same library/generation; per-client disconnect does not kill shared work; MCP cannot invent arbitrary paths or bypass Desktop folder permission; API schemas validate bounded fields and release compatibility.
- **Search and evidence:** source-attributed query results, honest evidence labels, source-native PTS/timebase, immutable original playback, results remain stable across generation pinning.
- **Offline and operational:** no provider/network dependency, no sudo, no arbitrary lifetime cap, graceful shutdown and bounded errors, no temp-worktree runtime references.
- **Qualification:** synthetic fixtures first; representative local user-selected video evaluation and image-model/throughput validation only under a later explicit qualification package. Eight-video sample cannot claim archive-scale quality.

## Open decisions for implementation plan

1. Which existing persistent generation layer is stable enough to promote, and what compatibility adapters are needed?
2. Root bookmarks versus per-file bookmarks; how to handle volumes unavailable at startup without blocking search of an existing generation?
3. Whether inventory metadata uses SQLite registry or append-only manifest files; decide from crash-atomicity and migration evidence, not preference.
4. Exact progress granularity and whether UI supports pause in addition to cancellation.
5. How CP04's text-embedding IPC extends to batch indexing, without making MCP/Desktop operation order-dependent or allowing image/model concurrency.
6. Which source digest cadence yields acceptable scan latency while preserving revision certainty.
7. Which synthetic vs local-user acceptance gates belong in CP05 implementation versus CP08 qualification.

## Authority and limits

RUL-401 accepted this architecture with amendments and authorized executable planning. The implementation plan is [here](../../superpowers/plans/2026-12-19-vip-cp05-library-implementation-plan.md). RUL-400 authorized detailed design only. No code, tests, installation, folder permission grant, media scan, index build, model/provider call or archive use is authorized by this document. Implementation requires a later explicit Architect ruling and test plan. CP04's integrated prototype and topology packet remains independently active.

## VIP-RUL-401 binding amendments

### Folder permission and cross-process access (CP05-F01)

Do not assume that a security-scoped bookmark resolved by Swift conveys authority to an independently launched Python core or MCP process. The inspected Desktop project sources contained no entitlement/plist configuration matching app sandbox, but distribution signing, notarization and shipped packaging were not inspected; therefore sandbox mode and actual filesystem propagation are `NOT_OBSERVED`. The implementation plan must first inspect current packaging/distribution assumptions. Preferred baseline is ordinary user-level filesystem access if the shipped app is nonsandboxed and that matches product intent. Use security-scoped bookmarks only if sandbox/distribution requires them and validate access in each process boundary. Desktop-mediated file access is fallback if permission cannot safely cross the boundary. A privileged helper is rejected. MCP cannot add arbitrary filesystem scope by path argument.

### Identity contract (CP05-F02)

Model four separate IDs: stable user `library_id`; per-library `occurrence_id` for each original location/membership (preserves duplicates and locations); verified `content_id` derived from content digest; and `source_revision_id` for a particular content/stream-relevant revision. A rename/relocation may retain `content_id` and reusable compatible artifacts while updating occurrence location; it must not collapse two distinct occurrences. Same path with changed bytes must create a new revision and never silently reuse old derivations. Artifact identity also includes the exact representation, processing profile and dependency identity.

### Source mutation boundary (CP05-F03)

Inventory fingerprint is provisional until the processing adapter verifies source revision before processing and again before accepting each completed derived artifact. Use stable file identity, opened-handle metadata and content digest checks appropriate to the existing decoder/indexer contract; metadata alone is not proof of unchanged content. A changed source invalidates that attempt's claim, preserves previous verified generation and schedules a new revision. Ambiguous in-flight attempts are not silently replayed.

### Partial coverage with atomic integrity (CP05-F04)

Distinguish structurally incomplete/corrupt generation from a structurally complete generation that covers only a verified subset of the current library. The former cannot publish. The latter may publish when its manifest accurately records indexed occurrences plus explicit `TEMPORARILY_UNAVAILABLE`, `UNSUPPORTED`, `FAILED` or other bounded per-item outcomes and coverage counts. Search can use verified indexed items while the UI exposes omissions. Transient absence never deletes an occurrence/source record. Publication remains atomic and the previous generation remains intact until verification and pointer swap.

### Dependency-aware reuse (CP05-F05)

Use artifact-specific identities rather than one coarse compatibility flag: library rename changes registry metadata; verified file relocation changes occurrence/location metadata; content change invalidates that source's dependent artifacts; embedding model/representation change invalidates dependent embeddings/retrieval structures; preview configuration change invalidates only dependent previews; schema change requires the affected index migration/rebuild. Confirm this dependency graph against actual modules before implementation. The generation metadata uses both content identity and processing identity; digest alone is insufficient.

### Durable job state and shared model boundary

A persisted `RUNNING` row is not proof a process survived restart. Reconcile old execution identity against live CP04 ownership and durable checkpoints, then transition to `INTERRUPTED_UNCERTAIN` when execution cannot be proven. Persisted job/execution IDs and PID metadata alone never establish that a prior worker is dead or safely signalable. Reconcile through live CP04 owner/Guardian authenticated ownership and resource-lock state. If identity remains uncertain, mark `INTERRUPTED_UNCERTAIN`, do not replay work or admit conflicting ownership, and expose a diagnostic; never infer death from timeout alone. Checkpoints bind source revision, processing profile and complete artifact IDs. Resume only proven completed work; uncertain in-flight work requires source revalidation. Cancellation preserves valid reusable artifacts and never silently resets corrupted state. Progress is counted from completed units. Existing SQLite is preferred candidate for transactional library registry/job state; immutable manifests and generated artifacts remain in generation storage. Compare with append-only journal for crash behavior before freezing schema; do not add a database service.

Search and indexing use the same CP04 model-resource owner. Index work is bounded into embedding batches so interactive search can interleave under simple starvation-free fairness; no second model-loader or complex priority system. CP04's current model-free text-only prototype scope is unchanged.

MCP planning authority: list libraries, inspect library status, search selected library and inspect indexing progress are read-only; requesting index or canceling a job for an existing authorized library is conditional on explicit shared-core contract; add-root by ordinary MCP arguments and source deletion are prohibited. Core enforces scope; UI checks alone are insufficient.

## VIP-RUL-401 executable implementation plan (planning authority only)

This is a dependency-ordered implementation plan, not an implementation grant. The main Architect must separately release one or more build packages before source changes. For each behavior, first add a failing deterministic synthetic test, implement the smallest core change, run targeted test and relevant regression, then independent feature review and exact-candidate verification. No real media, MPS/model or package download is in scope.

| Package | Deliverable / exclusive surface proposal | Dependencies | Verification strategy |
|---|---|---|---|
| CP05-A | Library registry, stable `library_id`, schema version/migration, per-library writer lock, metadata-only rename; new `personal_library_registry.py` and isolated tests | CP02 runtime path | TDD SQLite transaction/corruption/migration/lock fixtures; no filesystem root access |
| CP05-B | Deterministic inventory, `occurrence_id`/`content_id`/`source_revision_id`, revision checks, duplicate/relocation model; new `personal_library_inventory.py` | A | Generated temp files: same bytes/different path, rename, same path changed, symlink escape, permission/missing distinctions, mutation between hashing and processing; source immutability |
| CP05-C | Job state, execution identity, checkpoint journal, cancellation/restart reconciliation; new `personal_library_jobs.py` | A | State-machine TDD for crash at every transition, uncertain in-flight refusal, actual-completion progress, cancellation retaining completed artifacts, corruption fail-closed |
| CP05-D | Artifact dependency graph and reuse planner; adapter around persistent local index generation spec/indexer | B | Synthetic manifests prove precise invalidation per content/model/preview/schema changes; match does not collapse occurrence |
| CP05-E | Index execution adapter over existing indexer, bounded units sent through CP04 resource owner | CP04 contract + B/C/D | Fake decoder/embedder integration; one owner, bounded batch, interactive fairness, queue-full/cancel/disconnect, source revision pre/post checks |
| CP05-F | Verified partial-coverage generation and atomic publication; manifest/pointer adapter | C/D/E | Fault injection before/after artifacts and pointer swap; old generation remains searchable; partial coverage counts and reasons; corrupt generation never published |
| CP05-G | Desktop native library workflow: create/select, permission acquisition, job progress/cancel/retry, diagnostics; dedicated Swift bridge/UI files | A–F contracts and CP05-F01 packaging decision | Swift unit/UI tests with generated fixtures; relaunch permission/relink where packaging allows; accessibility and clear denial/offline/partial states |
| CP05-H | MCP list/status/search and conditional index/cancel existing-library operations, no arbitrary root argument | Shared core contract and G-independent operation schemas | Tool-schema validation, scope denial, same generation as Desktop, client disconnect does not cancel shared work, request limits |
| CP05-I | Integrated synthetic qualification and receipts | A–H | Generated temporary files/fake decoder and embedder only; full lifecycle integration plus immutable source/index/provenance audit. Real/user media, model/MPS or provider qualification requires separate authority. |

Potential safe early packages after release: CP05-A contracts/tests, CP05-B identity model using synthetic temporary files, and CP05-C state machine are independent of CP04 production wiring, but E uses its shared-resource contract. UI and MCP operation schemas should wait for the shared API contract. Execution requires exclusive path ownership, worktree/base binding, and the task-level release; package rows are not grants.

Open plan gates: confirm shipped app sandbox/distribution; verify exact current persistent-index invalidation behavior before selecting adapter; define digest cadence and opened-file race defenses; decide exact partial-coverage semantics and user acknowledgement; select SQLite vs append-only journal based on crash tests; bind MCP job-request/cancel authority to user product expectation; reconcile MCP and Desktop view of active library without hidden mutable global selection.


## Independent review response (VIP-RUL-401 design review)

A read-only independent review found no blocking contradiction against RUL-400/401. It identified and this amendment resolves: partial publication versus unavailable-root handling; restart reconciliation when live ownership is uncertain; and CP05-I synthetic-only scope. Sandbox/distribution configuration, bookmark semantics and cross-process permission propagation remain explicitly `NOT_OBSERVED` and are first-plan gates. Review did not execute fixtures or inspect packaging.
