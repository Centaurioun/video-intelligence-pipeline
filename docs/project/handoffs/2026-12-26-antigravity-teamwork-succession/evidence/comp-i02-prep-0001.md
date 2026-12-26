# COMP-I02-PREP — Next justified convergence contribution

**Campaign:** VIP-AUTONOMOUS-PRODUCT-COMPLETION-01  
**Ruling:** VIP-COMPLETION-RUL-009  
**Mode:** read-only capability comparison and packet readiness; no source changes or tests.

## Frozen comparison bases

- Main target: `3eed6239a395006409554325b6b256a6f59b1c26` / tree `4e1492ef1d7ee44b048013723706008e4e7f6776`.
- RC03 source candidate: `24a2211ccfd5e75fc782b35914f704fd3ca90d47` / tree `3f1c7ba818cb37867ff4d153a2f0643fa822a26c`.
- RC03 Q06 only qualified static wire/fixture contracts (4/4 generated unit checks); it does not qualify runtime behavior. Earlier RC03 product evidence accepts bounded collection save/retrieval and original-source playback on an earlier candidate, while cold-restart durability and correlated independent MCP retrieval remain unverified (campaign checkpoint `q03_disposition`; RC03 evidence is also summarized in `docs/agent-runs/vip-rc03/LEDGER.md`).

## Candidate contribution

**Main-based capability integration:** selectively integrate RC03's local personal-library generation/publication and durable, generation-bound source-reference capability into main, then connect the first bounded retrieval/save/reopen journey. Candidate source files include `src/vip_fvs/personal_library_registry.py`, `personal_library_generation.py`, `personal_library_publication.py`, `collections.py`, and `mcp_server.py`, with the corresponding source-attribution contracts. The comparison `git diff --name-status main..RC03 -- src/vip_fvs apps/macos/VIPDesktop` shows these personal-library, collections, MCP, and Desktop paths are absent from main. The product design requires a visual library, collections, and an independent MCP surface (`2026-12-01-vip-ai-first-mcp-retrieval-design.md`, §§1, 7–8).

This is a **capability integration** candidate, not a behavioral defect claim. No RED test is appropriate. If released later, qualification should characterize the exact RC03 source behavior and assert target-main acceptance for the bounded generated user journey, including exact occurrence/revision/generation identity, stale-reference refusal, and no source mutation. Authentic media, native app behavior, provider/model use, and Gate promotion remain out of scope absent separate authority.

## Readiness disposition

`NOT_RELEASE_READY — DEPENDS_ON_AUTHORITY_AND_IDENTITY_RECONCILIATION`.

The first coherent boundary necessarily decides how personal `InventoryRoot` admission, occurrence/revision identity, generation digest, durable reference, and source playback authority map to main's typed `DiscoverScope` and policy model. This is the exact unresolved shared-contract ownership and caller-context dependency recorded in `l02-first-slice-plan-0001.md` and left undecided by RUL-009. Treating generation/publication or saved references as a standalone port would silently decide authority and shared identity ownership. Omitting the reference path would leave no meaningful user-visible capability journey. Therefore no independent I02 implementation packet is safe to release yet.

## Next packet route after the dependency clears

Use the **capability integration** route if the Architect confirms a personal-local authority boundary or specifies the required shared-grant context. Bind a narrow main-based worktree to the exact base and exclusive paths; first freeze the shared source/reference/generation contract, then add the RC03 capability with characterization and target acceptance. Do not use a bug-fix RED unless a separate concrete incompatibility is demonstrated.

If the Architect wants a different first contribution independent of personal authority, request a focused candidate direction (e.g. a main-compatible visual/reference layer) rather than broad discovery. No such independent contribution is evidenced by this pass.
