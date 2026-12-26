# I02B3/B4 transaction-boundary findings supplied for RUL-019

**Relationship:** This addendum gives the substantive findings from the independently accepted map `comp-i02b3-b4-transaction-boundary-map-0001.md` (SHA-256 `d80d7f2d4b19e5e2fba4bb9f51e2b69884d375a630724530c5ea07938be0a4cc`). The accepted map is preserved unchanged; this addendum fixes no source code and grants no implementation authority.

## Source and candidate boundaries

All listed paths and blobs are from RC03 commit `24a2211ccfd5e75fc782b35914f704fd3ca90d47`:

- Jobs: `src/vip_fvs/personal_library_jobs.py` `de4c26350163ce9ee330ff3547a868d22ca42fe6`; test `tests/vip_fvs/unit/test_personal_library_jobs.py` `f57c71cb27e3b6a8dc47f5818dd47760c0e09cc2`.
- Index orchestration: `src/vip_fvs/personal_library_indexing.py` `c98ed87891ef02152858b3d33b83ee86f612d376`; test `tests/vip_fvs/unit/test_personal_library_indexing.py` `25e0e9cba3c35b7a8a5b7e34229b1d786ead980a`.
- Publication/reopen: `src/vip_fvs/personal_library_publication.py` `87e7d5fd9150eb429d8b7c923c38f09d284f706d`; test `tests/vip_fvs/unit/test_personal_library_publication_rcs.py` `55385479eea709fee881013642bbf199a1e58d82`.
- Video persistence: `experiments/persistent_local_index/video_persistence.py` `24284c679c202aea7b9219bd197e4ea2a169362c`; test `experiments/persistent_local_index/tests/test_video_persistence_signed_pts.py` `52f62e82a3db4e9827e8aad3636f478dff1f5238`.

## Observed transaction and recovery order

1. A durable `JobStore` owns SQLite state transitions and checkpoints. RUNNING is an `execution_id` claim; a record alone does not prove a process is alive. Cancellation/interruption reconciliation requires exact identity and `ExecutionOwner.inspect`; corrupt/ambiguous ownership is not safely inferred. `publication_guard(library_id)` uses `BEGIN IMMEDIATE` and refuses publication while PREPARING, RUNNING, CANCELLING, or INTERRUPTED_UNCERTAIN jobs remain.
2. Indexing validates job, inventory, occurrence/revision and declared-window bindings; recovers video persistence; checks checkpoints against committed windows; performs injected model work; rechecks source state; appends source-bound windows; and writes job checkpoints after the video append/commit returns. Resume can restore a missing job checkpoint from committed video-window fingerprints. Finalization rechecks source identity before and after sealing and requires confirmed live ownership before marking COMPLETE.
3. Video persistence writes vector bytes and fsyncs, commits matching SQLite rows, then updates a separate committed mirror. Recovery may truncate an aligned vector tail beyond committed bytes. Job checkpoints are a distinct fourth durability fact. Therefore no single SQLite transaction covers vector bytes, video rows/mirror, and job checkpoint.
4. Publication refuses output nested under source root and unresolved job state; checks job and sealed-video identity; validates generation structure; acquires `WriterLock`; stores and syncs an immutable canonical generation record; reopens it; rescans source inventory; enters SQLite `publication_guard`; compares `current` against `expected_current` (CAS); verifies artifacts; then switches the pointer. Reopen verifies pointer, record, manifest, seal, DB/vector commitments and artifacts. It does not infer job state from the pointer. Completion checks reopen separately and compare COMPLETE job/checkpoint facts.
5. Crash windows include: an immutable unreferenced record before pointer switch; pointer switch with job facts persisted separately; appended vector tail before SQLite commit; committed video windows without a job checkpoint; and ambiguous process ownership during cancellation or restart. Recovery must be specified at each boundary. Source explicitly does not provide one physical transaction across files and databases; global atomicity must not be claimed.

## Dependency and proposed decomposition

The exact main checkout lacks RC03 video persistence and personal model client/IPC/runtime modules. RC03 also changes persistent index storage/indexer/search/media/embedding contracts. Publication imports `WriterLock`, added video-persistence APIs, and indexing references; indexing imports model execution and persistence contracts. Copying jobs or publication alone cannot produce an end-to-end executable product slice. A future packet must either enumerate and reconcile the required closure or stay at a pure deterministic boundary.

**Recommendation for the next design/packet:** treat B3 and B4 as one design boundary until a smaller lifecycle-only candidate proves independently coherent. A jobs-only slice may be separable if it stays private/deterministic, owns no competing persistence, does not expose an incomplete public operation, does not claim successful publication, and does not freeze assumptions contradicted by publication/recovery. Its restart state must not depend on unresolved legacy revision compatibility. If those conditions fail, combine the implementation packet. No implementation split is frozen by this map.

## Evidence limits

These are source-derived findings at the pinned RC03 commit. No jobs DB, operational index, source media, model/runtime, tests, publication or migration was executed. Actual populated state and Desktop/MCP consumers are `NOT_OBSERVED`. The source-map review ACCEPTed the transaction ordering and recovery wording; that review did not run tests. RUL-019 authorized planning only.
