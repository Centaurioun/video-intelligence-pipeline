# COMP-I02B3 / I02B4 transaction-boundary map

**Authority:** VIP-COMPLETION-RUL-017 permits parallel read-only dependency preparation; no code/tests authorized.  
**Exact RC03:** `24a2211ccfd5e75fc782b35914f704fd3ca90d47` / tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.  
**Exact main:** `3eed6239a395006409554325b6b256a6f59b1c26` / tree `4e1492ef1d7ee44b048013723706008e4e7f6776`.  
**Cumulative proposed foundation:** `6aaf7820802f4a2702795a3d8620455f5148736d`, isolated and qualified, not integrated.

## Exact RC03 candidates and focused suites

| Area | Source / blob | Test / blob | Observed scope |
|---|---|---|---|
| Jobs | `src/vip_fvs/personal_library_jobs.py` / `de4c26350163ce9ee330ff3547a868d22ca42fe6` | `tests/vip_fvs/unit/test_personal_library_jobs.py` / `f57c71cb27e3b6a8dc47f5818dd47760c0e09cc2` | 13 top-level cases: transitions, checkpoints, exact execution ownership, cancellation, corruption and interruption reconciliation |
| Index orchestration | `src/vip_fvs/personal_library_indexing.py` / `c98ed87891ef02152858b3d33b83ee86f612d376` | `tests/vip_fvs/unit/test_personal_library_indexing.py` / `25e0e9cba3c35b7a8a5b7e34229b1d786ead980a` | 10 top-level cases spanning model owner, job checkpoints, recovery, sealing, publication, search and concurrency |
| Publication/reopen/search | `src/vip_fvs/personal_library_publication.py` / `87e7d5fd9150eb429d8b7c923c38f09d284f706d` | `tests/vip_fvs/unit/test_personal_library_publication_rcs.py` / `55385479eea709fee881013642bbf199a1e58d82` | 8 top-level cases, mostly cache/query/file identity; not full transaction coverage by itself |
| Source-native video persistence | `experiments/persistent_local_index/video_persistence.py` / `24284c679c202aea7b9219bd197e4ea2a169362c` | `experiments/persistent_local_index/tests/test_video_persistence_signed_pts.py` / `52f62e82a3db4e9827e8aad3636f478dff1f5238` | persistent manifests/seals, ordered occurrence bindings, signed PTS and admitted read path; this is RC03-added infrastructure |

Generation validation itself is separately planned in I02B2; the exact source/test blobs are in `comp-i02b2-generation-validation-plan-0001.md`.

## Observed durability and ownership boundaries

### Jobs

`JobStore` owns a SQLite database with transactional state transitions/checkpoints. `JobRecord` facts do not prove a process is alive. RUNNING ownership is tied to `execution_id`; `ExecutionOwner.inspect` must confirm exact job/execution IDs and controller lifetime for cancellation or interruption reconciliation. Reconciliation to FAILED requires lock-free confirmation, exact identity, owner observation and store integrity checks. `publication_guard(library_id)` holds a SQLite `BEGIN IMMEDIATE` transaction while checking that no PREPARING/RUNNING/CANCELLING/INTERRUPTED_UNCERTAIN job remains for that library.

These semantics make jobs both a durable state machine and a concurrency barrier around publication. Checkpoint rows refer to video persistence manifest/window facts; they are not standalone artifact verification.

### Indexing and video persistence

`execute_video_index_job` validates inventory/job/declared-window bindings, verifies source revision/stat, recovers the video persistence log, checks job checkpoint references against committed window records, then obtains vectors from the injected client, verifies source state again, appends source-bound video windows and records job checkpoints. On resume, already committed windows can restore a missing job checkpoint. Before finalization it re-verifies each source member and asks video persistence to finalize/seal. `finish_video_index_job` independently confirms live ownership, validates each declared occurrence/source revision against inventory, verifies source files before and after finalization, and only then marks the durable job COMPLETE.

This creates a cross-store recovery protocol: video window writes append vector bytes and fsync, then commit the matching SQLite rows, then update a separate committed mirror. Video recovery can truncate an aligned uncommitted vector tail to committed bytes. The separate SQLite job checkpoint is recorded after the video append/commit returns; resume recovery reconciles committed window fingerprints and can restore a missing job checkpoint. Model IPC/runtime and source-native PTS are load-bearing dependencies. Do not implement indexing by transferring only `personal_library_indexing.py`.

### Publication and reopen

`publish` first rejects an output directory inside the source root, requires no unresolved job, and checks job library/state/checkpoint references against the sealed video identity. It structurally validates the generation before acquiring `WriterLock`. While holding that writer lock, it stores a canonical generation record with immutable digest and fsync/rename behavior, reopens the stored record, and rescans the selected source root to reject changed inventory. It then enters `jobs.publication_guard`, compares the `current` pointer to caller-provided `expected_current` (CAS/stale-publication check), verifies all declared artifacts, and switches the pointer.

`reopen` structurally verifies the pointer, immutable record, manifest, seal, DB/vector commitments and artifacts; its docstring expressly says it must not infer job state from the pointer. `completed_generation_with_inventory` separately reopens and then checks the job is COMPLETE and checkpoint references match. Thus publication artifacts/records and current pointer are filesystem state; job liveness/completion remains SQLite state. A crash can leave an immutable unreferenced record before pointer switch, or a switched pointer with independently durable job facts; existing locking and verification do not make all files plus SQLite one physical transaction. The required recovery behavior must be tested as a protocol, not described as global atomicity.

## Dependency drift from main

The exact-main checkout lacks `video_persistence.py` and RC03 personal model client/IPC/runtime modules. RC03 also modifies `persistent_local_index` storage, indexer, search, media, embedding and related contracts. Publication imports `persistent_local_index.storage.WriterLock`, the added video-persistence validator/path APIs, and private indexing references. Indexing imports shared personal model execution contracts and source-native persistence. Copying jobs/publication alone does not yield an executable end-to-end slice. A future product-visible indexing/publication packet must either reconcile and explicitly include/adapt this closure, or stay within pure deterministic validator scope.

I02B2 can remain a pure manifest/inventory validator because it does not import these subsystems. No implementation should bind a deterministic manifest helper to a live job DB or current pointer without an explicit later packet.

## Planning recommendation and open questions

1. Keep I02B2 as the two-path manifest validator plus synthetic test scope from its independently reviewed plan.
2. Prepare I02B3/I02B4 together for design: identify whether job transitions/checkpoints and pointer publication can be split safely, or require a larger bounded transaction/recovery candidate. Current source evidence suggests a shared recovery and publication guard boundary; no implementation split is frozen.
3. Map failure points in observed order: publisher `WriterLock` acquisition; immutable record write; record validation/reopen; source rescan mismatch; SQLite `publication_guard` begin; stale current pointer/CAS mismatch; artifact verification; pointer switch; SQLite guard commit; process interruption between video window append/commit and job checkpoint; owner ambiguity during cancellation/restart.
4. Keep runtime/model invocation, real source media, operational persistent indexes, saved refs, desktop/MCP and migration out until exact compatibility and execution authorities exist.
5. Before any future tests, inspect only test helpers and the incremental imports introduced by that candidate. Reuse generated fixtures; never open populated user state.

## Preparation limits

All findings above are source-derived from exact Git object `24a2211…`; no RC03 checkout mutation, jobs DB open, index open, source media, model/runtime execution or test run occurred. Existing persisted-state population and actual desktop/MCP consumers remain `NOT_OBSERVED`. This map grants no implementation, migration, publication, indexing, push or integration authority.

Independent source review returned NEEDS_CORRECTION on the failure-point ordering, description of video persistence as append-only, and the placement of `WriterLock` in the publication sequence. The descriptions above were corrected to match exact source order and recoverable tail-truncation behavior. Final review of this revised blob is pending.
