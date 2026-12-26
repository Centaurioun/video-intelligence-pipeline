# COMP-I02A — Personal-library identity and registry foundation

**Campaign:** VIP-AUTONOMOUS-PRODUCT-COMPLETION-01  
**Authority:** VIP-COMPLETION-RUL-010, COMP-D035 through COMP-D040  
**Status:** executable implementation planning only; the required focused independent review accepted this as a bounded foundation packet with caveats. Product source changes and test execution remain held pending a separate release.

## Objective and route

Transfer the existing RC03 personal-library opaque identity domains and metadata-only SQLite registry into an isolated main-derived candidate as the first dependency foundation for Discovery v1 convergence. This is a **capability integration**, not a behavioral correction. No RED is claimed or required. The first slice intentionally does not wire a public Desktop/MCP operation or source-reading path.

The approved product requires selected-folder library management and a shared local product core. RC03 already has a self-contained registry/identity module that main lacks. Main remains the eventual canonical target; the proposed implementation base is main. Preserve RC03 source and the exact main baseline.

## Exact sources and target

- Main target/base: `3eed6239a395006409554325b6b256a6f59b1c26`; tree `4e1492ef1d7ee44b048013723706008e4e7f6776`.
- RC03 source: `24a2211ccfd5e75fc782b35914f704fd3ca90d47`; tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.
- Exact RC03 source file: `src/vip_fvs/personal_library_registry.py`, blob `21f5bae94ffae50d86feb301cfdae0154309246c`.
- Exact RC03 characterization test: `tests/vip_fvs/unit/test_personal_library_registry.py`, blob `cf1b474e1d42e6e9ba034dd4252494c8389415d4`.
- Main contains neither target path. Main package `src/vip_fvs/__init__.py` exists (blob `e6834991e780599a49657dc53340d5b000daed5e`); no package-level export is proposed.
- Proposed candidate branch name (not created): `codex/comp-i02a-personal-library-identity-registry`.
- Proposed isolated worktree: to be freshly allocated and verified from exact main only after release; no path is assigned or created by this planning artifact.

## Exact edit set

1. Add `src/vip_fvs/personal_library_registry.py` from the exact RC03 blob, preserving behavior and comments unless the target's static compatibility review identifies a necessary adaptation. Any adaptation must be listed in a successor packet and must not change schema or authority semantics silently.
2. Add `tests/vip_fvs/unit/test_personal_library_registry.py` as the source-lineage characterization suite. It briefly changes process-global umask; later execution should avoid overlapping unrelated tests in a parallel test process. It covers distinct opaque ID domains, metadata create/rename, database privacy, serialized concurrent creates, exact schema validation/refusal, and transactional failure behavior.
3. Do not modify `src/vip_fvs/__init__.py`, main source authority, `source_adapter.py`, Gate-0 contracts, MCP/CLI/desktop/bridge paths, config, lockfiles, or dependencies.

## Dependency closure and identity mapping

`personal_library_registry.py` imports only Python standard-library modules: `dataclasses`, `os`, `re`, `sqlite3`, `stat`, `uuid`, and `pathlib`. Its only test-only dependency is the repository's existing `pytest` test environment; test imports are `os`, `sqlite3`, `stat`, `threading`, `pytest`, and the transferred module. The main package namespace already exists. No other RC03 source module is required for this metadata-only registry.

This transfer is dormant on main until follow-on components use it; it does not deliver user-facing library management or search by itself. The module owns five opaque string domains: `LibraryId` (`lib_…`), `OccurrenceId` (`occ_…`), `ContentId` (`cnt_…`), `SourceRevisionId` (`rev_…`), and `ArtifactProcessingId` (`proc_…`). The SQLite schema stores only library ID, display name, root path, and creation/update timestamps. It does not store authority grants, inventory contents, generations, or derived identity mappings. Preserve these IDs as their existing domains. Do not coerce them into `DiscoverScope`, `VerifiedGrant`, main `SourceOccurrence`, or main `SourceRevision`; those cross-lineage mappings belong to later explicit contract work.

`PersonalLibraryRegistry.create` and `update_metadata` are metadata operations. The registry module states that it never accesses library roots. Root admission remains owned by a higher-level personal-library caller. This module is not an authorization boundary: it does not check principals, and future callers must separately bind personal ownership and authorized library identity. Its database file checks do not establish parent-directory privacy, so callers must select a user-private state directory. The existing `update_metadata` input validation is less strict than `create`; do not silently change that behavior in this transfer. Importing this low-level module does not prove user consent, admit a root, or authorize arbitrary filesystem access. `allowed=None` semantics are not implemented or expanded by this slice.

## Preserved behavior and exclusions

Preserve RC03 schema version 1; strict schema fingerprint and stored-row validation; private regular-file ownership/mode checks; SQLite foreign-key and integrity checks; transactional create/update; closed typed ID domains; existing error/refusal codes; and metadata-only handling of paths.

Exclude root selection/admission UI, root scanning/hashing, personal source authority, Gate-0 grants, revocation, operation dispatch, inventory or generation state, publication/reopen, search, references/collections, MCP/desktop/CLI registration, model/provider behavior, application activation, runtime qualification, and Gate promotion. No public operation becomes reachable from this slice.

## Transfer method

Use a source-blob-verified selective file transfer from exact RC03 into an isolated clean main-derived worktree after release. Do not merge the RC03 branch or copy surrounding files. Verify the two incoming blobs against the recorded RC03 objects before editing/adding, then record target path hashes and the exact diff. Preserve both lineages and abandon the candidate non-destructively if compatibility requires a broader or authority-sensitive scope.

## Verification plan for a separately released candidate

- Characterization: run the transferred focused registry test module on the isolated candidate with the repo-compatible environment.
- Target acceptance: confirm the module imports from the target package, all five identity domains validate and reject cross-domain IDs, metadata state round-trips, and registry failures do not reset or mutate existing database contents.
- Static boundaries: `git diff --check`; confirm no changes outside the two exact paths; inspect imports for runtime/network/provider/model calls; confirm no new public package export or application operation.
- No behavioral RED is claimed. Do not run the focused test until an applicable execution release exists. Full F23 remains parked.

## Acceptance criteria

Accept the implementation candidate only if the exact two-file scope is preserved, focused characterization passes, target-side registry behavior matches RC03, no authority or filesystem access path is added, and the reviewer finds the slice a coherent reusable identity/registry foundation. Acceptance of implementation would not authorize integration/merge, runtime activation, tests beyond the later release, or product completion claims.

## Ownership and independent review

- Reviewer: `/root/q06_source_review`; disposition `ACCEPTABLE_AS_BOUNDED_FOUNDATION_PACKET` with limitations in `/Users/yusuf/.codex/vip-autonomous-product-completion-01/comp-i02a-independent-review-0001.md`.
- Candidate writer: unassigned until Architect implementation release.
- Candidate worktree and exact branch/base binding: unassigned; must be fresh, clean, isolated and verified before any write-capable action.
- Exclusive write scope: the two exact paths above only.
- Integration owner: Controller; no candidate writes to canonical main.
- RUL-010 requires one focused read-only independent review before returning I02A for release. Review questions: product necessity, dependency closure, preserved identity semantics, no public authorization bypass, main-based worktree suitability, verification proportionality, and useful foundation rather than dead code. Reviewers may inspect source and plan, but must not run tests or mutate source before release.

## Current restrictions

This is planning, not implementation release. Do not modify product source, execute tests, launch Desktop/MCP, access operational libraries or media, invoke models/providers, run security probes, integrate/merge, promote Gates, or alter the root checkout. Preserve Q06/F23 and the Q06 worktree discrepancy exactly as recorded.
