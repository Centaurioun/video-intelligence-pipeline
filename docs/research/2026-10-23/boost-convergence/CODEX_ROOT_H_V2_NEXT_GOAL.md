# CODEX NEXT GOAL — Root-H v2 Authorized Implementation Preparation

> **Superseded by normalized handoff (2026-10-24).** This document is preserved as historical planning evidence. Its identities and instructions are superseded by [`NORMALIZATION_2026-10-24.md`](NORMALIZATION_2026-10-24.md) and the append-only normalization notes in the source documents. Do not execute it as current authority without re-verifying SHAs, grants and the trust tip; it is not a current implementation grant.

Repository: https://github.com/Centaurioun/video-intelligence-pipeline

The Owner has explicitly RATIFIED the Root-H v2 design incorporating BOTH `CANONICAL_REF_SNAPSHOT` and `ACCEPTED_DEPENDENCY_SNAPSHOT`, with a separate trusted `ACCEPTED_AS_MUTATION_BASE` requirement for the latter.

**This is design ratification, NOT an active Root-H current-write grant or authorization to merge PRs.**

Read in order:
1. Canonical `AGENTS.md`, the four `docs/project/` handoff files, and frozen Root-H specifications on latest GitHub main.
2. `docs/research/2026-10-23/boost-convergence/ROOT_H_V2_MUTATION_BASE_SUCCESSOR_DESIGN_PROPOSAL.md`
3. `docs/research/2026-10-23/boost-convergence/OWNER_ROOT_H_V2_DESIGN_APPROVAL.md`
4. `docs/superpowers/plans/2026-10-23-root-h-mutation-base-v2-successor-implementation-plan.md`

Current observed identities to REVERIFY:
- canonical main `17edacbe64983ae284f09a8386377200bf538ec3`
- fixed bootstrap trust `68d72be4375608952c3a4e0da16ab27a73053b2c`
- PR #130 mutation-gate code `a7f7236705835a0477cc03c355ba5f839c23be57`
- PR #128 separate Gate2 candidate `152a89bc2b3f11b5d0350c42dffee5e2795f6d3c`

## Mission

Start with Task 0, the **governed execution preflight**. Determine the smallest legitimate source/admin grants for the two exact verifier implementation files and the new versioned schema/observation/acceptance records. Preserve original dirty Mac worktrees and every past trust record.

Resolve the verifier implementation base without silently merging PR #128. Check that PR #130 already contains `dependency_authorized` and the dynamic ordinal test; preserve them in any successor.

Use Superpowers trigger-based workflows: approved design → writing-plans is already complete; isolated implementation → using-git-worktrees; unexpected failure → systematic-debugging; change → TDD; completion → independent review and verification-before-completion; six-cycle refinement for handoff.

If **all actual current-write/admin authorities are independently positive**, execute bounded plan tasks in dependency order using an exclusive verifier/test writer and serialized admin writer. No broad multi-Gate campaign. Reverify each changed path and native writer identity.

If authorization is missing, **do not repeat an empty preflight-only cycle**: within the already-authorized serialized admin procedure, prepare and activate the *minimum task-specific prospective grant only if your current Owner/admin mandate actually permits doing so*. If administrative activation is not authorized, preserve proposed exact records in a safe, approved scratch location and return the one precise outstanding Owner/admin permission. Do not manufacture grants or adapt the verifier to bypass Root-H.

Preserve v1 byte-for-byte; select v2 only with exact version/schema path and trusted observation. Do not accept open PRs or provider checks as `ACCEPTED_AS_MUTATION_BASE` decisions. Both snapshot types must fail closed on mismatched exact commit/tree/issuer/consumer scope and invalid lineage.

Retain old 19 legacy current-write packets as historical records; migrate none automatically. No general `src/**` grant or inferred authority to edit schema/admin files from a positive `src/` gate.

## Deliverable

Return a Turkish CP0–CP3 report containing:
- exact source/admin grant status, branch/head/tree, writer identities and granted paths;
- which steps were actually executed vs only planned;
- true RED/GREEN commands/results and full Root-H test counts, if implementation occurred;
- independent reviewer scope/disposition and exact remote readback;
- accepted-dependency issuer/record availability (NOT_OBSERVED when absent);
- full workspace-verifier exit as distinct from scoped tests;
- smallest next safe action, without asking the Owner to reapprove the already-ratified design.

Never merge main or PR #128/#130, upgrade Gate maturity, modify protected/archive media, call providers/models, or perform destructive Git maintenance. End with Six-Cycle Iterative Refinement.
