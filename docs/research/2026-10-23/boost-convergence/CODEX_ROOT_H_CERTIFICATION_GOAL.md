# CODEX GOAL — Root-H Scoped Certification and Safe Trust Deployment

> **Superseded by normalized handoff (2026-10-24).** This document is preserved as historical planning evidence. Its identities and instructions are superseded by [`NORMALIZATION_2026-10-24.md`](NORMALIZATION_2026-10-24.md) and the append-only normalization notes in the source documents. Do not execute it as current authority without re-verifying SHAs, grants and the trust tip; it is not a current implementation grant.

**Status:** The Owner has instructed proceeding with the proposed *certification/rollout* next step. This is **not** a blanket new current-write grant or canonical merge approval.

Repository: https://github.com/Centaurioun/video-intelligence-pipeline

Read in this order:
1. `AGENTS.md` and the four canonical `docs/project/` charter/handoff/orchestration/state-maintenance files.
2. Root-H frozen design, latest Owner approval and implementation plan (PR #129).
3. `docs/research/2026-10-23/boost-convergence/ROOT_H_CP3_CERTIFICATION_AND_ROLLOUT.md` — this is your **primary execution protocol**.
4. Existing local administrative/branch handoffs and exact published candidate.

Expected starting identities (REVERIFY; they are not timeless):
- main: `17edacbe64983ae284f09a8386377200bf538ec3`
- bootstrap trust: `68d72be4375608952c3a4e0da16ab27a73053b2c`
- mutation candidate: `c3ad024695338da120bbdd9afb5304b33a57e63a`
- mutation tree: `546dcf947e0a5cd31abb335ed92a69ae89298c3f`
- task-specific source/test diff only: `scripts/verify-workspace.sh` and `tests/scripts/test_verify_workspace_source_authorization.py`.

## Mission

**Certify the existing candidate and safely reconcile the local fixed bootstrap ref.** Do NOT start another coding sprint or repeat the eight Boost investigations. The immediate uncertainty is compatibility and rollout, not a missing idea for the parser.

Follow the full protocol above; important specifics:

- Use **Superpowers systematic-debugging** for unexpected failures, **verification-before-completion** for certification, and **receiving-code-review** for independent feedback; only use brainstorming/writing-plans if a *new architecture/policy revision* is genuinely necessary. Do not run test-driven changes to governed source paths without their own positive exact current-write grant.
- On Mac, first prove the local *fixed* bootstrap ref's SHA/owner/worktree state and whether it safely fast-forwards to the remote `68d72...` record. Fresh `git fetch` alone is not proof. If admin ownership or checked-out state blocks safe update, mark `LOCAL_TRUST_SYNC_BLOCKED` and continue genuinely independent synthetic/read-only checks.
- Distinguish the new exact root's current write permission for the **verifier scripts/tests** from the source mutation check's future authorizations for **`src/` changes**. Neither confers F02, Gate1, Gate3 or PR #128 write rights.
- Classify the candidate's hard-pinned `selected_at="2026-10-23"`, `VERIFIED_CANONICAL_MAIN_ONLY_NO_UNACCEPTED_PR` base policy, and refusal of legacy packet shapes. Do not make old roots pass by fabricating today's date or bypassing schema. Determine whether this is correctly *task-scoped only*, or if a separately approved general successor rule is required.
- Run a source-mutation test matrix including valid authorized historical edit, historical-but-ungranted edit, no-root no-change, no-root changed, wrong identity, missing/old schema, wrong/nonancestor base, transfer denial, ignored/untracked, rename/delete/hostile bytes, unrelated non-source changes, and future successor date/base. Capture actual command, environment, exit code, and trust SHA for every result.
- Keep the owner’s dirty primary checkout, local Gate3 patch, B17 candidate, other worktrees, GitHub PRs, administrative history and old candidate blobs unchanged; no force, hard reset, cleanup/prune, real-media/model/provider calls or production activity.
- Return exactly `CERTIFIED_SCOPED`, `CANDIDATE_VALID_BUT_ROLLOUT_BLOCKED`, `DESIGN_OR_IMPLEMENTATION_REPAIR_REQUIRED`, or `NOT_VERIFIED`, plus exact root causes and smallest next action. Never claim full workspace PASS when `bash scripts/verify-workspace.sh` exits 1.

If the candidate needs a **general reusable** mutation-base contract rather than its currently immutable task-specific schema, write an evidence-backed minimal *future schema-versioned design proposal*. Do not alter existing trust data or code through a shortcut.

## Final evidence report (Turkish)

Include: GitHub and local SHA/tree/ref comparison, fixed bootstrap sync result, all real test numbers and exit codes, compatibility matrix, independent review findings, any legacy-root impact, source-only vs non-source boundary, GitHub remote readback if and only if a separately authorized write occurred, and the smallest next authorized task.

End with six-cycle review (accuracy, completeness, architecture, cost, reliability, handoff). **This Goal ends at a natural scoped-certification checkpoint.**
