# VIP07-R228 Independent Review

**Disposition:** NEEDS_WORK

## Candidate identity

- Project root / worktree: `/Users/yusuf/.codex/worktrees/7f07/video-intelligence-pipeline`
- Branch: detached HEAD (exact candidate commit verified)
- Inspected HEAD: `4fc6d5fa027a3e3250679f7bbf5c886f66598867`
- Inspected tree: `2d26388ad9a5d97e50914b8e7fbf744a0bc3e5c8`
- Review base: `11851d01a34fb3ec1c66594e0d51eaa46b798b16`
- Initial checkout status: clean

## Findings

### P1 — Signed query and asset ceilings are not enforced

`pilot_authority.py` requires positive `max_queries`, `max_assets`, and `max_runtime_seconds` values (lines 196–199), but no later path consumes these limits. `retrieve_pilot_video_windows()` accepts and can be called repeatedly for the same signed query; it does not track or enforce a query count. `validate_pilot_snapshot_scope()` checks that the set of indexed source hashes equals the signed allowlist, but does not compare its size with `max_assets` (lines 140–147). Thus an authority can be internally inconsistent (for example, an allowlist larger than `max_assets`) and its stated query/asset ceilings do not constrain operation. Add explicit limit consistency validation and run-scoped query/asset accounting before encoding or model construction; add rejection tests proving the loader/encoder is not reached after exhaustion. Runtime ceilings also need a defined enforcement point before they can be relied on.

Evidence: `src/vip_fvs/pilot_authority.py:196-212`; `src/vip_fvs/pilot_retrieval.py:140-147,150-207`; tests currently exercise one successful query and scope mismatches but no ceiling exhaustion (`tests/vip_fvs/integration/test_r228_pilot_readiness.py:165-268`).

## Review coverage

- Inspected the authority schema/signature/status verification, runtime identity and index scope checks, retrieval authentication/scope checks, changed implementation diff, R228 operational packet/implementation contract, and focused unit/integration test source.
- Checked candidate and tree identities and initial worktree cleanliness before reviewing.
- No tests or model/provider code were run. No model was loaded, no media was accessed, and no network/provider operation was performed.

## Explicitly untested / not qualified

This is a source review of a synthetic-only candidate. It does not establish production issuer/status integration, real/protected source permission, pilot-specific real-index admission/bootstrap, actual model/runtime behavior, host qualification, or real-pilot readiness. The operational packet itself records real-media execution as held and those authorities as not established.
