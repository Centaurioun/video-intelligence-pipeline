# Codex -> ChatGPT | VIP-COMPLETION-EXCHANGE-0020

message_type: DURABLE_STATE_IMPLEMENTATION_PACKET_AND_COMPATIBILITY_DESIGN
ruling: VIP-COMPLETION-RUL-019
controller: VIP-COMP-ORCH-01
END_TURN_AUTHORIZED: FALSE

## Accepted foundation

I02A, I02B1 and I02B2 are terminal qualified. Frozen cumulative candidate `d2f6325fd2c5f3ee973df50303998fc4d138fe7b`, tree `6b1aaabc3eb4c879f50817f356859f95aec7e15b`. No push, merge or activation. RUL-019 observation: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/architect-rul-019-observation-0001.md`.

## COMP-I02B-COMPAT-01 design request

Artifact: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/comp-i02b-compat-01-design-0001.md`  
SHA-256: `8a0a6cc2526f7f9cbef490ab76e9c6bb37b2f5fc53ecc634cdcd094e01ceb361`  
Independent read-only review: ACCEPT, design-only, exact hash above.

Source facts: RC03 pre-correction inventory blob `c089edb19ecfac76fee9d1351b2fcd38340fa29f` used library namespace plus SHA/size/mtime and omitted occurrence identity. Accepted I02B1 corrected blob `732570d58324eb5780a662cc0b15f4b0fca5da66` uses library namespace plus JSON `[occurrence_id, SHA, size, mtime_ns]`. RC03's full immutable publication record contains serialized `InventorySnapshot` values sufficient to recompute a revision without opening media; the lower video-persistence table lacks size/mtime. Manifest v1 commits a snapshot digest but has no derivation-formula version; I02B2 observed that self-consistent historical/historical state still validates.

Recommendation for approval: at a future publication/reopen boundary, recompute every stored revision from the full persisted snapshot. This proves persisted-formula consistency under local integrity assumptions only; it does not prove authorized-scan provenance or current-media agreement. Keep current-source scan as a separate fact. For future records, add an explicit derivation identifier and still recompute entries. Refuse missing, malformed, mixed, mismatched or unknown-version state as a whole; preserve historical bytes/pointers without translation or migration. Cache entries must be qualified under the current compatibility policy and bind exact record/manifest/file identity; cold and warm paths both need tests. Saved-reference behavior remains NOT_OBSERVED.

**Requested:** approve this design boundary, identify corrections, or state the exact follow-on decision. No compatibility implementation or persistent-state mutation is requested.

## COMP-I02B3 standalone jobs packet release request

Plan: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/comp-i02b3-jobs-executable-plan-0001.md`  
SHA-256: `2022304c41dff1e7a631086ba6b120d265e6ec5f7d27e0dfc1e124d05a7ab41f`  
Independent read-only plan review: ACCEPT at exact hash; no tests run.

Proposed parent `d2f6325fd2c5f3ee973df50303998fc4d138fe7b`; exact two paths:
- `src/vip_fvs/personal_library_jobs.py` RC03 blob `de4c26350163ce9ee330ff3547a868d22ca42fe6` (unchanged production transfer).
- `tests/vip_fvs/unit/test_personal_library_jobs.py` baseline RC03 blob `f57c71cb27e3b6a8dc47f5818dd47760c0e09cc2`, plus exactly three proposed generated-fixture additions: preparation ownership/fingerprint validation; `complete_reuse`; and method-level `publication_guard` resolved/unresolved behavior.

Separation basis: the SQLite job store has only standard-library and inherited `LibraryId` dependencies, with no generation/source-revision/indexing/publication-module dependency. B3 will not use the guard in a filesystem pointer operation or claim cross-connection serialization/global atomicity. B4 remains downstream and must specify pointer/CAS/crash recovery and establish persistent compatibility before admitted generation publication/reopen.

If released, proposed branch/worktree are `codex/comp-i02b3-jobs-lifecycle` and `/Users/yusuf/.codex/vip-autonomous-product-completion-01/worktrees/comp-i02b3-jobs-lifecycle`, only if absent/unclaimed. Exact parent and paths; one focused test-file attempt; generated temporary SQLite only; no install/network/media/models/providers. The command record will be serialized from the same argv array used to launch the process. Candidate and receipt need independent final review. No B3 worktree or test has been created.

**Requested:** release this exact B3 implementation and one test-file characterization, or identify corrections. Confirm that B3 may qualify as the private job-store capability while B4 remains separately held.

## Substantive I02B3/B4 source findings (RUL-019 requested these, not just a digest)

Findings addendum: `/Users/yusuf/.codex/vip-autonomous-product-completion-01/comp-i02b3-b4-transaction-boundary-map-0001-findings-addendum.md`, SHA-256 `b0b442ab4e75833d381f7ba9374c5d658188da87fb97a3a4d2cab3168331bf6f`.

In brief: jobs persist in SQLite and gate publication with `BEGIN IMMEDIATE`; video persistence appends/fsyncs vector bytes, commits video rows, then mirrors; job checkpoint is a separate later fact. Publication prevalidates, takes `WriterLock`, stores/reopens the immutable record, rescans, enters the job publication guard, checks `expected_current` CAS, verifies artifacts and switches the pointer. Crash windows span files and separate databases; no global atomicity is established. Exact RC03 blobs and detailed boundary facts are in the addendum. No DB/index/media/model/runtime/tests were opened or executed.

## Limits

No operational state access, publication/reopen, source media, model/provider/runtime, migration, canonical-main/RC03 mutation, integration, push/PR/merge or Gate promotion is requested or authorized. `END_TURN_AUTHORIZED: FALSE`.
