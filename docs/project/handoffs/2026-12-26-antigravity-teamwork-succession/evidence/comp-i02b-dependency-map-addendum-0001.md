# COMP-I02B exact dependency map addendum

**Mode:** read-only source and Git-object inspection; no tests, media, model/provider activity, or source writes.
**Exact RC03 source:** `24a2211ccfd5e75fc782b35914f704fd3ca90d47` (tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`).
**Exact target main:** `3eed6239a395006409554325b6b256a6f59b1c26` (tree `4e1492ef1d7ee44b048013723706008e4e7f6776`).

## Core personal-library lineage (RC03 blobs)

| Component | Blob | Main relation | Focused characterization path (blob) |
|---|---|---|---|
| Registry (I02A) | `21f5bae94ffae50d86feb301cfdae0154309246c` | Added by candidate `e1f41b04…` | `tests/vip_fvs/unit/test_personal_library_registry.py` `cf1b474e1d42e6e9ba034dd4252494c8389415d4` |
| Inventory/source revision | `c089edb19ecfac76fee9d1351b2fcd38340fa29f` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_inventory.py` `1334948d3eea03aac2ff8d6ab587d923163d9d3a` |
| Generation manifest/validation | `a1774f86c6cbc85b7ec21f0857168953ba7583fe` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_generation.py` `e7267aaed63d3e42bfb38fd6fa9a701e713bf65d` |
| Durable jobs/recovery | `de4c26350163ce9ee330ff3547a868d22ca42fe6` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_jobs.py` `f57c71cb27e3b6a8dc47f5818dd47760c0e09cc2` |
| Index execution | `c98ed87891ef02152858b3d33b83ee86f612d376` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_indexing.py` `25e0e9cba3c35b7a8a5b7e34229b1d786ead980a` |
| Atomic publication/reopen/search | `87e7d5fd9150eb429d8b7c923c38f09d284f706d` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_publication_rcs.py` `55385479eea709fee881013642bbf199a1e58d82` |
| Management facade | `d8714d276e40770fda372421068e7f97922e5008` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_management.py` `137c6cf2b09bc479282b5474e6ec6438ca694738` |
| Reuse/compatibility | `37abbb1814be1ab6a7f386b83ac40b53bfebaf76` | Absent at exact main | `tests/vip_fvs/unit/test_personal_library_reuse.py` `643e1528dcb1ea6abc4b2707a1c55218be560102` |
| Delivery orchestration | `cb7a461b6dc1e9ef72c5af81625866bd23b85f81` | Absent at exact main | `tests/vip_fvs/unit/test_personal_delivery_recovery.py` `8df59b676210b7e46b5f9ac5385d436bbff735a2` |

Synthetic end-to-end coverage exists at `tests/vip_fvs/integration/test_personal_library_generated.py`, blob `9b1ab8ed4ad00d51b814860c290bca6835d39627`. This is only a source reference; it was not executed and must not be interpreted as real-media qualification.

## Import/dependency boundary

- Inventory imports typed `LibraryId`, `ContentId`, `OccurrenceId`, and `SourceRevisionId` from the I02A registry. It scans an explicitly selected root, computes content/revision identity, and verifies source metadata.
- Generation imports `gate0.canonical_json.canonical_bytes` (present on both bases) and lazily imports inventory structures. It validates canonical generation manifests and bound artifacts; it is not itself the model inference engine.
- Jobs imports `LibraryId` from the registry, persists job facts, and separates durable state from live execution ownership.
- Indexing imports inventory and jobs, plus `vip_fvs.eg2_runtime`, `personal_model_ipc`, `personal_model_client`, NumPy, and `persistent_local_index.video_persistence` APIs.
- Publication imports generation, indexing references, inventory, registry, `gate0.canonical_json`, `persistent_local_index.storage`, and `persistent_local_index.video_persistence`. `reopen` reloads a completed published generation and validates bound artifacts. `publish` switches current generation only after validation.
- Management imports publication and registry. Delivery orchestration imports inventory/jobs/management/indexing/publication plus personal model and production modules.

Exact main and RC03 share `src/gate0/canonical_json.py` blob `8a640ff0e34093c12880a59b713d89cab4b24fd7`. `src/vip_fvs/eg2_runtime.py` blob `0bb2d73752bf819fba8240cd80b41c11723b2d8f`, `personal_model_client.py` blob `592ae6c5bf82ea49821b223445ae6ee390301b45`, and `personal_model_ipc.py` blob `02fefbefa94f6621297a83684aba7a2cfcacfdfc` are absent on main and added in RC03. Main has `experiments/persistent_local_index/storage.py` blob `37935b295bc17c167ff1e6fd78936c491c06b80a`; RC03 changed it to `3129b9372065abbd08ec46d702d12d8d2c0dd78a`. Main has no `experiments/persistent_local_index/video_persistence.py`. That latter file is RC03 blob `24284c679c202aea7b9219bd197e4ea2a169362c` and its focused suite `experiments/persistent_local_index/tests/test_video_persistence_signed_pts.py` is blob `52f62e82a3db4e9827e8aad3636f478dff1f5238`.

The RC03 persistent-local-index foundation is not a simple unchanged dependency: against exact main, `cli.py`, `embedding.py`, `generation_provenance.py`, `indexer.py`, `local_model.py`, `media.py`, `search.py`, `siglip2_native.py`, and `storage.py` are modified. Several test files are changed or removed; the signed video-persistence implementation and test are additions. This changes the viable closure: publication/indexing cannot be copied as a small self-contained group onto main without either the new source-native video persistence layer and new runtime/model contracts or a specifically designed adapter to main's existing contracts.

## Candidate next slice and open decisions

A generation/publication/reopen implementation is a real dependency closure, not one adjacent file. A plausible first core closure is inventory + generation + jobs + indexing + publication, their focused tests, `video_persistence.py` and its signed-PTS test, and required runtime/model support (`eg2_runtime.py`, `personal_model_ipc.py`, `personal_model_client.py`). Delivery and UI/MCP wiring are separable and should remain out of this core packet until their needed behavior is explicitly scoped. This closure is materially larger than I02A and crosses source-PTS, persistence, model-execution and storage contracts; implementation remains unauthorized under RUL-010/RUL-012.

Before a later release packet, reconcile modified `experiments/persistent_local_index` contracts against exact main, establish whether those changes are required or adapt the personal-library modules to main contracts, identify all tests for publication recovery/failure and reopening, and preserve separate personal-library admission authority. Do not run local or provider model execution or access a real library during this mapping.

## Characterization themes and reopening/failure coverage

Read-only signatures in exact RC03 tests show these relevant boundaries:

- Inventory (`test_personal_library_inventory.py`, 16 top-level tests): duplicate occurrence vs shared content; rename/relocation ambiguity; byte changes at stable paths; symlink escape/refusal; unavailable roots; source mutation without modifying media; selected-root binding; digest cache and hardlinks.
- Generation (`test_personal_library_generation.py`, 9 top-level tests): coverage partition and explicit exclusions; unavailable/revoked inventory; canonical manifest fail-closed validation; snapshot digest binding; generated artifact digest and symlink tampering.
- Jobs (`test_personal_library_jobs.py`, 13 top-level tests): transactional transitions/checkpoints, live-owner restart reconciliation, verified cancellation, corruption refusal, progress invariants and exact identity on interrupted-job recovery.
- Indexing (`test_personal_library_indexing.py`, 10 top-level tests): cancellation after owner response, refusing unverified work, one attempt per live binding, generation sealing, publication recovery/unresolved execution, seal/artifact corruption refusal, post-switch interruption, concurrent publish/failure and native-time/source-window checks.
- Publication module reopening is directly exercised by `test_personal_library_indexing.py` and the generated integration fixture. The RCS publication unit file has 8 top-level tests, mostly query validation, file identity/symlink checks, cache immutability and matrix/search tolerance; it does not alone cover the full reopen transaction.
- Reuse (`test_personal_library_reuse.py`, 15 top-level tests): content vs occurrence identity, source/profile/sampling invalidation, missing or digest-mismatched artifacts and deterministic explained decisions.
- The generated integration file has 3 top-level synthetic lifecycle tests, including simultaneous cold Desktop/MCP construction and interrupted-window replay refusal. It must remain classified as synthetic generated-media evidence.
- Signed source-native PTS persistence (`test_video_persistence_signed_pts.py`) has one top-level test covering signed PTS round-trip in the new persistence layer; this is not broad coverage of the RC03 modifications to PLI storage, search, media and indexer.

A bounded follow-on could separately establish the inventory + generation-contract + job persistence foundation over I02A, since those modules depend on the registry types and main's canonical JSON contract without importing the added video-persistence/model-runtime modules. That would still be dormant internal infrastructure and not complete generation, local indexing, publication, reopen or user-facing discovery. A product-visible end-to-end slice must resolve the much larger `video_persistence`/runtime/PLI contract closure first. No I02B implementation is authorized by this mapping.
