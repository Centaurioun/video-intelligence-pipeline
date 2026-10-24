# Codex Next Goal — Root-H Design Approval to Authorized Implementation Preflight

> **Superseded by normalized handoff (2026-10-24).** This document is preserved as historical planning evidence. Its identities and instructions are superseded by [`NORMALIZATION_2026-10-24.md`](NORMALIZATION_2026-10-24.md) and the append-only normalization notes in the source documents. Do not execute it as current authority without re-verifying SHAs, grants and the trust tip; it is not a current implementation grant.

**Context:** This document is the next-session entry point for Codex. The Owner explicitly approved the *Root-H mutation admission design direction*, including ignored `src/` coverage and honest separation of non-`src/` ownership. **The Owner did not separately activate an implementation trust grant or approve a merge.**

## Read in order

1. `AGENTS.md`, `docs/INDEX.md`, all four `docs/project/` bootstrap/handoff files, latest governing root/portfolio protocols.
2. `docs/research/2026-10-23/boost-convergence/EVIDENCE_AND_DECISIONS.md`
3. `docs/research/2026-10-23/boost-convergence/ROOT_H_MUTATION_ADMISSION_ERRATUM_PROPOSAL.md`
4. `docs/research/2026-10-23/boost-convergence/OWNER_ROOT_H_DESIGN_APPROVAL.md`
5. `docs/superpowers/plans/2026-10-23-root-h-mutation-admission-implementation-plan.md`
6. `docs/research/2026-10-23/boost-convergence/IMPLEMENTATION_SEQUENCE.md`

## Required workflow

- Verify fresh GitHub main/PR #128/admin bootstrap refs and local worktree/dirty states. Last verified 2026-10-23: main `17edacbe64983ae284f09a8386377200bf538ec3`; bootstrap `27dc1d18252e3c38f2fe0b232f4095ea49d05695`; PR #128 `152a89bc2b3f11b5d0350c42dffee5e2795f6d3c`. These are starting points, NOT timeless constants.
- Superpowers `writing-plans` has produced the Owner-approved-design implementation plan above. Independently self-review the plan against the current frozen specification before execution; refine only within the approved design and without rewriting historical specs.
- Begin with **Task 0 read-only preflight**. Do NOT treat the published planning-branch documents as an active Root-H current-write grant. Acquire and independently verify an exact prospective current-write authorization for both implementation paths through the established serialized Portfolio Admin procedure before editing either file.
- Resolve immutable mutation base selection without inference: manifest slots may carry `base_sha`, `root_base_sha`, etc. If the exact authoritative field/lineage cannot be derived from governing records, stop at a crisp Owner design question rather than choosing a convenient base.
- Ensure the approved verifier lineage preserves the verified dependency-admission and ordinal-test fixes from PR #128 where required. PR #128 itself still has two independent Gate2 schema/runtime acceptance blockers; do not auto-adopt or merge it wholesale.
- When and only when source-write admission is genuinely positive, follow the plan using `using-git-worktrees`, `systematic-debugging`, `test-driven-development`, `requesting-code-review`, `receiving-code-review`, `verification-before-completion`. Work in an isolated, clean non-main lane. Test actual changes including ignored `src/` paths, preserve legacy `SOURCE-AUTH` and all unrelated verifier failures, and publish only an authorized candidate.
- Never use absolute success language for unverified artifacts. Preserve source media, local dirty checkout, all recovery patches, other PRs and existing root ledger without destructive cleanup.
- Don't start F02, Gate1 B17, Gate3 CTTS or PR #128 two-issue repair until the appropriate independent current-write authorizations exist. They remain next dependent work packages after the mutation gate certification.

## Six-cycle review before final response

1. Correctness of remote/local refs and actual Root-H admission.
2. Completeness of exact task packet and test coverage.
3. Preservation of design/frozen-spec and non-`src/` scope boundary.
4. Dependency-safe small frontiers, no redundant worker fan-out.
5. Adversarial tests, security, clean worktree and remote readback.
6. Durable Git handoff of immutable SHAs and blocked/ready dispositions.

**Final output:** Turkish, verifiable CP state, exact SHAs, tests with exit codes, reviews, changed paths, and smallest next authorized action. No main merge or Gate promotion.

**Stop condition:** If no valid implementation grant, perform Task 0 read-only, draft a minimal exact-scope grant application without activating it, and return `BLOCKED_BY_AUTHORITY`; do not touch implementation paths.
