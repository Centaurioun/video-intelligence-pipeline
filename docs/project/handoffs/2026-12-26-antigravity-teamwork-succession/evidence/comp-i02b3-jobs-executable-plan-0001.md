# COMP-I02B3 — Durable personal-library job lifecycle packet

**Status:** executable plan; implementation and test execution held pending Architect release.  
**Authority:** RUL-019 authorized executable planning and requires an evidence-based B3/B4 split.  
**Cumulative parent:** I02B2 `d2f6325fd2c5f3ee973df50303998fc4d138fe7b`, tree `6b1aaabc3eb4c879f50817f356859f95aec7e15b`.  
**Contribution source:** exact RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47`, tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.

## Decision and objective

Implement and characterize the standalone durable job facts/state machine only. This packet does not index videos, invoke a model, publish a generation, reopen generation artifacts, mutate an operational library, or expose a public operation. It qualifies a private SQLite lifecycle component that B4 can later consume. The job database remains the sole owner of job state; video persistence/generation files are not written by this packet.

**Separation rationale:** `JobStore` has a self-contained transactional SQLite state machine and generated-fixture tests. Its only product dependency is accepted `LibraryId` validation. It has a `publication_guard(library_id)` primitive, but no B4 call is introduced here and no cross-store atomicity is claimed. The future publication operation may hold this SQLite guard while changing a filesystem pointer; that is an ordered recovery protocol across stores, not a single physical transaction. This limited B3 packet does not freeze pointer, rollback or publication semantics. It does not depend on source revision derivation or generation identity; its unit records use library ID and opaque unit/checkpoint references.

If exact-source review finds an undeclared generation, revision, publication, indexing or compatibility dependency in the module/test closure, stop and return the mismatch instead of expanding the edit set.

## Exact proposed edit set

Only these two new paths relative to parent:

| Path | Exact RC03 blob | Role |
|---|---|---|
| `src/vip_fvs/personal_library_jobs.py` | `de4c26350163ce9ee330ff3547a868d22ca42fe6` | Exact unchanged transfer |
| `tests/vip_fvs/unit/test_personal_library_jobs.py` | `f57c71cb27e3b6a8dc47f5818dd47760c0e09cc2` | Baseline generated-fixture characterization; three additional cases described below are proposed |

No production correction is proposed. Only the three described generated-fixture test additions are within the proposed edit scope. Any source change, other test change, dependency addition, or additional path requires a revised packet/release. Branch proposal: `codex/comp-i02b3-jobs-lifecycle`; isolated worktree proposal: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b3-jobs-lifecycle`, only if absent/unclaimed. One exclusive writer lease binds parent/tree and paths. Do not use shared checkout or mutate main/RC03.

## Contract and dependency closure

- Standard library: `contextlib`, `dataclasses`, `pathlib`, `re` (inside fingerprint validation), `sqlite3`, `uuid`, `typing.Protocol`.
- Project import: `vip_fvs.personal_library_registry.LibraryId` from accepted inherited I02A foundation.
- Test imports: `pytest`, `ExecutionObservation`, `JobError`, `JobStore`, `reconcile_interrupted_job`.
- Persistence is local SQLite only, schema version 1. New/empty DB creates the declared schema; nonempty unsupported/corrupt DB refuses rather than reinitializing it.
- Direct `transition()` graph: PREPARING → FAILED/CANCELLED/INTERRUPTED_UNCERTAIN; QUEUED → RUNNING/CANCELLED; RUNNING → CANCELLING/COMPLETE/FAILED/INTERRUPTED_UNCERTAIN; CANCELLING → FAILED/INTERRUPTED_UNCERTAIN; terminal states do not transition onward. Dedicated methods add PREPARING → QUEUED (`finish_preparation`) and PREPARING → COMPLETE (`complete_reuse`), CANCELLING → CANCELLED (`complete_cancellation`), and INTERRUPTED_UNCERTAIN → FAILED (`reconcile_interrupted` with exact owner/lifetime/lock-free evidence). `reconcile_interrupted_job` can move RUNNING/CANCELLING → INTERRUPTED_UNCERTAIN when live ownership is unconfirmed.
- Durable job facts do not prove process liveness. RUNNING is bound to exact `execution_id`; cancellation/reconciliation requires matching `ExecutionOwner.inspect` identity and controller observation. Missing, mismatched or ambiguous ownership must not be guessed.
- Checkpoints are opaque declared unit IDs/artifact references and do not attest video persistence or generation publication.
- `publication_guard` is only a SQLite concurrency barrier. B3 tests do not combine it with filesystem pointer writes.

## Candidate characterization

The exact RC03 test blob contains 12 top-level test functions: transactional transition/checkpoint/reopen; immutable declared units; invalid transition refusal; restart reconciliation with and without a matching live owner; cancellation and preservation of verified checkpoints; corruption refusal; failed in-flight checkpoint progress; complete-only-after-all-checkpoints; and undeclared-unit refusal. It does not exercise `begin_preparation`, `finish_preparation`, `complete_reuse`, or `publication_guard`; it contains no concurrency test. These omissions are covered by the three proposed synthetic test additions below, with no production-code change:

1. preparation ownership and fingerprint validation, including valid PREPARING → QUEUED and mismatched/invalid refusal;
2. `complete_reuse` from the active PREPARING record, with exact generated unit/reference checkpoint persistence and COMPLETE state;
3. `publication_guard` rejects unresolved generated jobs and permits entry for a resolved generated job. This is only a method-level state gate; it does not claim cross-connection serialization or filesystem pointer atomicity.

Do not freeze a collected/pass count from the top-level test-function count. Record actual collected, passed, failed and skipped cases from the one authorized run.

This is characterization of exact transferred behavior. Do not manufacture a RED. Do not alter tests or implementation to weaken a failing invariant. A test collection/environment error is not behavioral RED. A behavior failure is preserved and stops the one-attempt lane; no retry without new release.

## Proposed execution envelope after release

- Existing interpreter `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python` (Python 3.13.18) and installed pytest 8.3.3; no installation or dependency synchronization.
- One attempt, one file only: `tests/vip_fvs/unit/test_personal_library_jobs.py`.
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `PYTHONNOUSERSITE=1`, `PYTHONDONTWRITEBYTECODE=1`, candidate `src` only on `PYTHONPATH` (the test imports only `vip_fvs.personal_library_jobs` and its `LibraryId` dependency); no pytest cache; unique basetemp under campaign directory.
- Existing 115-second timeout plus 5-second escalation and a guarded 60-second per-process CPU limit. Effective CPU enforcement is not independently proven. No network, model, provider, media, production DB, index, application or service use is permitted by this plan.
- Memory and scratch ceilings are planning/monitoring only. Do not claim network isolation or hard resource limits without direct evidence.
- Before execution, review exact candidate/source/test blobs and fixture temp paths. Build one executable wrapper whose exact argv array is both serialized into the command record and executed. Preserve wrapper bytes/hash, exact args, UTC start/end, stdout/stderr hashes, exit code, candidate HEAD/tree and clean status. This corrects the prior manual command-record rendering weakness. Do not rerun an accepted result.

## Acceptance and downstream contract

- Candidate parent/tree and only the two approved paths match; production blob exact; original RC03 test content unchanged apart from the three authorized generated-fixture additions; clean immutable local commit; inherited I02A/I02B2 files unchanged; `git diff --check` clean.
- One file run passes all collected tests; independent candidate-and-receipt review ACCEPTs actual counts, identity, scope and evidence limitations.
- Maximum claim: `MAIN_DERIVED_I02B3_JOB_STORE_CHARACTERIZATION = PASS` and `I02B3_BOUNDED_JOB_STORE_CAPABILITY = QUALIFIED`. This does not qualify untested cross-connection locking or any end-to-end publication behavior.
- No claim of indexing, generation publication, pointer atomicity, persistent recovery across video+job stores, compatible legacy state, MCP/desktop operation, real media, or product readiness.
- B4 remains separate and downstream. It must consume `JobStore`'s publication guard under its own packet and specify cross-store crash recovery/CAS/pointer rules. B4 must establish source-revision compatibility before admitting persistent generation state, per the separately designed compatibility boundary. No B3 result waives that requirement.
- No push, PR, merge, canonical-main mutation, RC03 mutation, migration, operational state access or Gate promotion.

## Requested Architect disposition

Release this exact two-file I02B3 implementation and one focused generated-fixture test-file attempt as a standalone lifecycle capability, or identify corrections. Confirm that the B3/B4 separation is acceptable on the stated boundary. Keep B4 publication/reopen implementation held. Review the attached compatibility design separately; no compatibility code is requested here.
