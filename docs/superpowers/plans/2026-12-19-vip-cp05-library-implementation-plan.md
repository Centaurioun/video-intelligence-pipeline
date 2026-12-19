# CP05 Local Library Implementation Plan (Planning Only)

**Authority:** VIP-RUL-401 authorizes executable implementation planning. This file grants no production implementation; each source-writing package requires a subsequent Principal Architect release. No real media, image model/MPS, archive access, network provider, package download, persistent service or installation is included.

## Frozen contracts to implement

See [CP05 detailed architecture](../../agent-runs/2026-12-19-codex-personal-product/CP05_DETAILED_ARCHITECTURE.md), especially VIP-RUL-401 amendments CP05-F01–F05. Required identities are `library_id`, `occurrence_id`, `content_id`, `source_revision_id`, plus artifact-specific processing identity. Preserve multiple occurrences of identical content. Reverify source revision before processing and before accepting an artifact. Permit publication of structurally verified partial coverage with exact per-item reasons, while never publishing incomplete/corrupt generations. Reuse artifacts by dependency graph. Reconcile persisted jobs with live CP04 execution ownership after restart; `RUNNING` alone proves no worker is alive. MCP cannot add filesystem roots.

## Dependency order and exit criteria

### CP05-A — Registry and stable library identity

- Add schema-versioned transactional registry and stable library IDs; metadata rename must not change library/index identity.
- Add single-writer/concurrency and corruption handling without silent reset.
- TDD: failing tests for creation, rename, duplicate names/IDs, lock contention, crash transaction, migration, malformed/corrupt store.
- Exit when targeted tests and migration/integrity checks pass; no folder permission in A.

### CP05-B — Inventory and source identity

- Deterministically enumerate selected root under an injected root capability; define symlink, hidden, unsupported and inaccessible behavior.
- Represent occurrences separately from digest-based content and content revision.
- TDD with generated temp files: duplicate bytes at distinct paths, rename/relocation, changed bytes at same path, unavailable root, permission loss, symlink escape, digest mismatch and file mutation between discovery/decode/accept.
- Exit when each outcome preserves source bytes and emits explicit occurrence/revision transitions.

### CP05-C — Durable job state and recovery

- Implement job lifecycle (`QUEUED`, `RUNNING`, `CANCELLING`, `INTERRUPTED`, terminal states), checkpoints, execution identity and typed errors.
- Compare transactional SQLite registry/job state against append-only journal option; do not add a service.
- TDD fault injection at every transition; distinguish completed, abandoned, uncertain in-flight; resume only revalidated work; cancellation keeps valid artifacts; progress derives from completed units.
- Exit when restarts/corrupt state fail safely and no RUNNING record is treated as live ownership.

### CP05-D — Artifact compatibility and reuse

- Build per-artifact dependency keys from source revision, model/representation, preview settings and index schema.
- TDD unchanged reuse, move-only occurrence update, source edit invalidation, embedding change, preview-only change, schema migration and duplicate occurrence preservation.
- Exit with evidence that unrelated dependencies do not trigger full reprocessing and digest alone is not treated as sufficient compatibility.

### CP05-E — Index execution adapter

- Adapt existing generation/indexer code behind shared core, split work into bounded source/embedding units and schedule through the CP04 single resource owner.
- TDD fake decoder/embedder; cancellation, crash, queue full, fairness to interactive search, source mutation before/after derivation, no ambiguous replay.
- Exit only after CP04 IPC contract is frozen and no second model owner can be started.

### CP05-F — Partial coverage and atomic publication

- Build a staging generation; verify every included artifact and manifest; preserve per-item indexed/unavailable/unsupported/failed status; publish pointer atomically only after structural validation.
- TDD faults around artifact write, digest verification, pointer swap, concurrent publisher, old-generation read, corruption and partial coverage. Per-file partial coverage is publishable only with successfully revalidated root inventory, explicit excluded-occurrence reasons, and verification of all included references; unavailable/revoked root means defer fresh inventory and retain last generation.
- Exit when prior good generation stays readable after any injected failure and partial but valid coverage is searchable with honest counts.

### CP05-G — Desktop library management UI

- First inspect shipped app sandbox/entitlements/distribution. Prefer ordinary user-level access if nonsandboxed; use scoped bookmarks only if actually required and verify cross-process propagation; Desktop-mediated reads are fallback; no privileged helper.
- Add native folder selection, library create/list/select, status/progress/cancel/retry/relink and readable diagnostics using typed shared-core bridge.
- TDD Swift model/bridge behavior with generated files; UI acceptance includes permission loss, offline/removable volume, partial coverage and accessibility.
- Exit without altering source files or requiring manual path/hash construction.

### CP05-H — MCP shared-library operations

- Read operations: list/status/search selected library/progress. Conditionally add job request/cancel for existing authorized library only. Never accept arbitrary root as a normal tool argument or delete source.
- TDD schema validation, release mismatch, scope denial, same generation as Desktop, idempotency and disconnect behavior.
- Exit when core, not UI alone, enforces filesystem scope and MCP cannot widen it.

### CP05-I — Integrated synthetic qualification

- Test the full create → inventory → plan → process → checkpoint/resume → partial/complete publish → search workflow using generated temp files and fake processing only across Desktop/MCP shared-core contracts. Real user/protected media, model/MPS and provider execution are excluded pending separate authority.
- Verify exact source identity/revisions, immutable source bytes, generation manifest/pointer integrity, job state, cancellation, recovery and no temp-worktree runtime dependency.
- Exit with a durable evidence receipt and explicit untested real-media/model qualification gates. Sample library evidence is not archive-scale qualification.

## Worktree/path ownership proposal (not assignments)

Exclusive candidate areas: A/C registry+jobs; B/D inventory+reuse; E/F execution+publication; G Swift UI/bridge; H MCP schemas/tools; I integration artifacts. These boundaries need contract fingerprint review before dispatch. No parallel source writers on one path. Default every package READ_ONLY until exact task grant, worktree, branch and base SHA are verified.

## Candidate independent foundation release before CP04 production

For the next Architect ruling, the only source-writing foundation that can proceed without a frozen CP04 IPC implementation is **CP05-A registry schema and identity contracts**, restricted to a new isolated library-registry module and its generated temporary-SQLite tests. It must not start indexing, open user folders, change existing index schemas, or claim live job ownership. Identity types remain `library_id`, `occurrence_id`, `content_id`, `source_revision_id`, and artifact processing identity.

An independent **CP05-G0 read-only packaging and filesystem-authority audit** can inspect the shipped app target, entitlements, signing/distribution configuration, process launch path and current bridge without source changes or folder access. It should return exact observed files/settings and mark runtime permission propagation NOT_OBSERVED. This investigation resolves the CP05-F01 planning gate and has no overlap with CP05-A's writer paths.

CP05-B depends on A and the G0 permission findings; CP05-C may implement pure journal states only after explicit package release but must leave live process ownership as an injected interface until CP04 is frozen. CP05-D depends on B. CP05-E/F/G/H remain downstream of the CP04 resource contract and shared core. CP05-I remains generated-only. This section proposes eligible tasks; it does not release them.

## Required implementation discipline after release

For behavior changes, TDD with a real failing synthetic test before source changes; import/collection failure is environment, not behavioral RED. Use systematic debugging on unexpected failures. Verify source immutable/digest and provenance. Feature-level independent review before integration. Record exact interpreter/tool versions and generated evidence. No production operation or Owner activation under this plan.

## Planning methodology note

The repository/host catalog did not expose a Superpowers Writing Plans skill or install, so no unavailable skill instructions were invented. The plan applies the repository's TDD, exclusive worktree, verification and six-cycle rules directly; the design includes six explicit refinement cycles and records this limitation.


## Independent review disposition

The read-only CP05 review found no blocking contradiction and identified three substantive clarifications; all were applied to this plan and architecture. Unverified boundaries remain sandbox/distribution, bookmark and cross-process filesystem permission behavior. No fixtures were executed by the reviewer.
