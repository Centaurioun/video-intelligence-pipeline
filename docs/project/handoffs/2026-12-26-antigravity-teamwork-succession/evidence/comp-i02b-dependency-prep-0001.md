# COMP-I02B — Generation/publication dependency preparation

**Campaign:** VIP-AUTONOMOUS-PRODUCT-COMPLETION-01  
**Authority:** VIP-COMPLETION-RUL-010  
**Mode:** read-only dependency mapping; no source modifications or tests.

## Exact source

RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47` / tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.

Key dependency identities from this exact commit:

- `src/vip_fvs/personal_library_registry.py` — blob `21f5bae94ffae50d86feb301cfdae0154309246c` (I02A candidate).
- `src/vip_fvs/personal_library_inventory.py` — blob `c089edb19ecfac76fee9d1351b2fcd38340fa29f`.
- `src/vip_fvs/personal_library_generation.py` — blob `a1774f86c6cbc85b7ec21f0857168953ba7583fe`; generation-manifest validation imports `gate0.canonical_json.canonical_bytes` and lazily imports personal inventory types.
- `src/vip_fvs/personal_library_jobs.py` — blob `de4c26350163ce9ee330ff3547a868d22ca42fe6`; job persistence imports `LibraryId` and distinguishes durable job facts from live execution ownership.
- `src/vip_fvs/personal_library_publication.py` — blob `87e7d5fd9150eb429d8b7c923c38f09d284f706d`; publication imports registry `LibraryId`, inventory types/scanner, generation validation, indexing references, `persistent_local_index` storage/persistence APIs, and Gate-0 canonical JSON.
- `src/vip_fvs/personal_library_indexing.py` — blob `c98ed87891ef02152858b3d33b83ee86f612d376`; required by publication and holds preparation/index execution orchestration.

The full file/blob list for generation/publication modules must be captured by a later focused packet before implementation. No source or test execution was performed here.

## Dependency finding

I02A’s registry module is dependency-light and owns metadata/opaque ID types. Publication cannot be transferred as a coherent next step by adding a single adjacent file: its declared imports cross the inventory scanner, generation contract, index execution/reference machinery, and the mature `persistent_local_index` subsystem. Generation contract validation also consumes inventory record types. Durable jobs introduce another SQLite state domain and execution-liveness distinction. These are material transaction, source-integrity, and lifecycle boundaries.

Do not enlarge I02A to these modules solely to reduce step count. Keep I02B read-only and map exact candidate lineages/tests for generation, publication, restart/reopen and failure paths against the frozen registry foundation. A subsequent I02B implementation packet must establish whether the smallest useful closure is the complete inventory→generation→publication/reopen slice or whether an existing main subsystem can be reused through a narrow adapter. It must preserve Gate-0 authority behavior in its own scope while retaining the distinct personal-library admission scope established by RUL-010.

## Current disposition

`I02B_READ_ONLY_PREPARATION_ACTIVE; IMPLEMENTATION_NOT_AUTHORIZED`. The current findings support keeping I02A limited to the metadata registry and typed identity domains, subject to independent review. I02B must consume I02A’s exact identity semantics but may continue read-only preparation concurrently. It does not authorize source edits, tests, runtime, Desktop/MCP, library access, models/providers, integration, or Gate changes.
