# L02 first integration slice plan (planning only)

## Purpose

Prepare the first selective convergence slice under provisional direction C. This plan is not implementation authorization. No main or RC03 source changes, branch changes, tests, app launches or product integration are included.

## Exact source and target

- Source capability lineage: RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47`, tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.
- Integration destination/base: canonical main `3eed6239a395006409554325b6b256a6f59b1c26`, tree `4e1492ef1d7ee44b048013723706008e4e7f6776`.
- Both snapshots are read-only references. Exact target branch/worktree/base binding must be freshly established under later packet authority.

## Candidate slice

Source identity and reference-context adapter mapping: establish how an RC03 personal library/reference binds to main's source occurrence/revision, authority decision, semantic-space and generation identity. Do not move UI or MCP transport in this first slice. Do not create a second authority owner.

Likely files to map before any future release:

- Main: `src/vip_fvs/source_authority/contracts.py`, `macos_identity.py`, `macos_protocol.py`, `src/vip_fvs/source_adapter.py`.
- RC03: `src/vip_fvs/personal_library_registry.py`, `personal_library_generation.py`, `personal_library_publication.py`, `video_reference_context.py`.
- This is a planning inventory only; no exact edit set is approved until a focused contract diff and owner review establishes the shared owner and compatibility.

## Shared contract ownership

Main's source-authority/policy decision remains the single authority for whether a source revision may be discovered or played. RC03 may provide admitted personal-library identity and generation/reference bindings, but it must not mint or override an authorization decision. The eventual adapter must preserve closed-schema validation, source immutability, explicit source revision/occurrence identity, evidence class and PTS/timebase domains, and fail-closed refusal on missing, stale, mismatched or revoked authority.

## Existing behavior to preserve

- Main: source authorization and fail-closed checks, immutable source semantics, assertion-level evidence classes and typed temporal provenance.
- RC03: personal library/generation identity, digest/registry validation, generation-bound references, source playback authorization and stale-reference rejection.
- No semantic timestamp is promoted to frame-accurate timing. No source or stored index is mutated as an integration side effect.

## Expected conflicts / unresolved contract questions

- Whether RC03 library/reference IDs map one-to-one to main occurrence/revision and semantic-space IDs.
- Whether generation manifest digests are the same identity domain as main generation attestations.
- Which service owns durable admission, policy lookup, registry updates and revocation.
- Whether main's policy envelope can express RC03 personal-library admission and the MCP disclosure/refusal requirements without widening access.
- Whether relative PTS, source PTS and stream-start PTS have identical field semantics across consumers.

All are `NOT_OBSERVED` pending source-level schema mapping; no conflict or compatibility is asserted yet.

## Focused verification required if separately authorized

- Static schema/owner mapping: closed fields, foreign-key identity, digest boundaries, occurrence/revision and generation binding.
- Positive generated case: authorized source reference resolves to exactly the intended generation.
- Deny/failure cases: missing/revoked/stale authority, wrong source revision, wrong generation digest, malformed or unknown fields, unavailable source, stale registry snapshot.
- Assert no writes to source media, existing indexes or unrelated state; assert no network/provider/model path.
- Then a separate generated journey check across save/reopen and MCP can prove behavior only within its explicitly tested scope. Native and real-source qualification requires distinct authority and evidence.

## Dependencies and restrictions

Depends on Architect approval of L01, an exact clean isolated worktree, exclusive path ownership, and a reviewed schema diff. Main and RC03 remain unmodified until a separate bounded implementation packet is released. F23 is parked. No real media, model/provider calls, installation, app/MCP launch, security probes, Gate promotion, or canonical integration is authorized by this plan.

## Review, recovery and rollback

Require independent review of the proposed shared contract and deny cases before implementation. Preserve both original refs and all evidence. If implementation is later released, keep it in an isolated execution branch and revert only the isolated slice if identity, authority, refusal, immutability or provenance behavior changes. Canonical main remains the rollback point; RC03 evidence/ref remains preserved.
