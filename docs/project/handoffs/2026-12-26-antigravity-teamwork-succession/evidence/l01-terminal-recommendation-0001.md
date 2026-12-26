# L01 terminal recommendation (design only)

Snapshot: canonical main `3eed6239a395006409554325b6b256a6f59b1c26` / tree `4e1492ef1d7ee44b048013723706008e4e7f6776`; RC03 `24a2211ccfd5e75fc782b35914f704fd3ca90d47` / tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`. Neither lineage is mutated by this record.

## Recommendation

Adopt direction C: RC03 is the recommended product-bearing engineering foundation for personal-library generation/publication/registry/reference, user-facing retrieval/MCP, desktop presentation/playback, and its source-temporal mapping. Canonical main remains the required integration destination and rollback point. This is a lineage and planning decision only; it does not authorize integration, qualification, code mutation, publication, or release.

## Contribution inventory

Every item below is mandatory to the requested source-attributed discovery and reusable-reference journey. “Mandatory” means the capability/contract must be present in the eventual product; it does not imply the exact RC03 implementation should be copied unchanged.

| Capability | Current main contribution | RC03 contribution | Contract/evidence disposition |
|---|---|---|---|
| Source identity and authority | `src/vip_fvs/source_authority/{contracts,macos_identity,macos_protocol}.py`, `source_adapter.py` | `personal_library_registry.py`, `video_reference_context.py`, personal library admission | Both need to bind source occurrence/revision and generation to authorized access. Exact envelope/owner compatibility is `NOT_OBSERVED`; no conflict is established. |
| Generation and durable publication | `multi_source_index.py`, lifecycle and semantic index | `personal_library_generation.py`, `personal_library_publication.py`, `personal_library_registry.py`, snapshot/collection persistence | Reusable references need a sealed, identifiable generation and stable resolution after reopen. Backend store reopen evidence exists; same-reference cold-restart UI journey is `NOT_OBSERVED`. |
| Retrieval, reference resolution, MCP | `multi_source_retrieval.py`, `retrieval_adapter.py`, `semantic_index.py`, `cli_multi_source.py`, and `local_semantic.py` | personal library search/transport, `video_retrieval`/serving, MCP server/tools | Preserve generation-bound candidate identity and refusal semantics. RUL-563 verifies list/status for existing libraries, not an independent retrieval resolving the same saved reference. |
| Desktop presentation and playback | No matching native desktop product surface identified on main | `PersonalLibraryManagement`, `PersonalLocalDiscoveryModel`, `PlaybackController`, `MediaPresentationContracts` | Required to complete the user journey. RC03 installed Desktop behavior and original-source playback were witnessed in later RC03 evidence; exact-candidate runtime and full Figma parity remain `NOT_ESTABLISHED`. |
| Temporal mapping | `real_source_service.py`, `source_adapter.py`, typed source PTS/timebase contracts | `personal_delivery.py`, `source_playback_policy.py`, Swift `PlaybackController`; additive `source_pts` / `stream_start_pts` while retaining `relative_pts` | Source PTS and rational timebase stay authoritative. Consumer compatibility and native exact seek/VFR behavior are `NOT_OBSERVED`; semantic time is not frame-accuracy evidence. |

Optional contributions: none are asserted. The available inventory covers the five journey domains above, not every component in either lineage. Other components are `NOT_ASSESSED`, not silently optional. Deferred cutting, montage, edit-plan, NLE, export/render and output-QC work remains parked by current product scope.

## Security-boundary comparison

Main has established fail-closed source-authority/policy and source-identity contracts, immutable-source requirements, assertion evidence classes, and typed PTS/timebase provenance. RC03 adds security-sensitive personal-library admission/registry and generation/reference integrity, source-playback authorization, MCP serving and refusal/privacy behavior. These are distinct trust boundaries, not evidence of a defect or incompatibility. Exact envelope, authorization, refusal, disclosure, and stale-reference equivalence between lineages is `NOT_OBSERVED`. Preserve all main fail-closed checks and source/evidence invariants; preserve RC03's generation-bound reference validation, playback authorization, MCP refusal/privacy boundary, and stale-state handling. Do not substitute or remove either side until each control is mapped to an explicit shared contract and its deny/failure behavior is verified.

## Smallest coherent convergence sequence

1. Map source identity, authorization envelope and `video_reference_context` ownership; prove allow/deny and identity mismatch behavior.
2. Map generation sealing, publication, registry and reference-store atomicity; prove reopen/recovery preserves generation and reference identity.
3. Map retrieval/reference resolution and MCP authorization/refusal/disclosure; prove the same saved semantic identity is returned to an ordinary client and denied cases fail closed.
4. Map the desktop presentation/playback consumer to the shared contracts; prove stale-state and source-unavailable handling.
5. Map temporal coordinates at the playback boundary; prove source PTS/timebase conversion, stream-start offsets, VFR cases and no false frame-accuracy claims.

For each slice, require exact schema/contract mapping, focused positive and deny/failure tests, and a generated journey check. Native or real-source qualification remains a separate authorization/evidence gate.

## Rejected alternatives and recovery

- Main-only rebuild: rejected as the initial foundation because the reviewed snapshot has no corresponding native desktop journey surface; reconsider if a bounded main implementation proves substantially smaller and safer than adapting RC03 contracts.
- RC03 as canonical integration destination: rejected because main is the canonical destination and its existing authority contracts must remain load-bearing.
- Whole-branch merge: rejected because it obscures contract ownership and fails to isolate authority, persistence, MCP and temporal risk; reconsider only after all mappings and slice evidence are complete.

Preserve both refs and all existing evidence. Rollback/base is exact main SHA/tree above. Abandon a slice and restore the pre-slice integration state if source authority weakens, generation/reference integrity changes, MCP refusal/privacy fails, stale state is served, or temporal guards weaken. Reconsider direction C if a mapped seam demonstrates incompatible authority/state ownership or materially duplicated state.

## Q03 actionable disposition

| Journey requirement | Implementation classification from inspected artifacts | Evidence gap / next action |
|---|---|---|
| Save a discovery reference | Exists on RC03: `personal_delivery.py` contains collection reference add/list/seek methods and generation-bound reference construction; `collections` store is opened from durable `collections.sqlite3`. Main has adjacent generation/retrieval foundations but no matching personal desktop/collection surface identified. | Save/retrieve behavior was accepted in RUL-560 for a bounded earlier RC03 candidate, not the exact 24a runtime. Map contracts for integration; do not call it missing. |
| Cold restart and reopen same reference | Persistence implementation is present on RC03; backend reopen evidence is separate. | Same-reference cold-restart desktop journey is `NOT_OBSERVED` (RUL-560/RUL-541). This is qualification evidence still needed, not proof of missing code. |
| Independent MCP retrieval of matching semantic identity | MCP server/tools, personal search/transport and reference resolution exist on RC03. | RUL-563 only lists/statuses existing libraries; no independent MCP semantic retrieval correlated to the saved reference is recorded. This is an unqualified behavior and shared-contract mapping gap, not established missing implementation. |
| Original-source playback and seeking | RC03 `personal_delivery.py`, `source_playback_policy.py` and `PlaybackController` implement the path; later RUL-562 witnessed playback. | Exact seek, VFR/PTS conversion, and behavior for the 24a candidate remain unqualified. The installed witness is from a later source commit, so it does not qualify the exact candidate. No implementation absence established. |
| Current candidate runtime behavior | Source exists in exact 24a; Q06 covered only static wire fixtures. | Native runtime, same-reference cold restart, independent matching MCP retrieval, exact seek and full design parity are `NOT_ESTABLISHED` for this candidate. |

Confirmed genuinely missing implementation gaps: none from current evidence. Confirmed integration gaps: shared contract ownership/mapping is required before any selective convergence; the exact implementation edits are not yet known. Remaining qualification gaps are the same-reference cold restart, independently correlated MCP retrieval, native seek/temporal behavior and exact-candidate runtime. No real media, model/provider, app execution, source mutation or integration was performed for this analysis.
