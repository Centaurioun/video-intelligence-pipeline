# C03 Shared-Authority Reconciliation — Workspace-Preflight Amendment Self-Review

**Date:** 2026-10-06
**Status:** READY_FOR_OWNER_RE-REVIEW

## Planning discovery

The approved design uses exact blob projection for C03-DCM1 and explicitly forbids a dependency-branch merge.

Current `workspace_preflight()` independently requires every `dependency_heads` commit to be an ancestor of the worktree HEAD.

That condition would reject the intended C03 projection even after packet-level materialized-base authentication succeeds.

## Amendment

The spec now authorizes one additional tooling path:

`scripts/preflight-remaining-work-launch.py`

The allowed behavior change is narrow:

- packet-level materialized-base authentication remains mandatory;
- workspace HEAD must still descend from exact overlay `base_sha`;
- only an already-authenticated materialized projection may satisfy dependency materialization without raw dependency-commit ancestry;
- ordinary/non-materialized tasks retain the old ancestry check;
- historical E02 behavior remains passing.

## Safety review

PASS.

Verified explicitly: packet authentication is mandatory, workspace HEAD still must descend from exact overlay base_sha, ordinary/non-materialized ancestry checks remain unchanged, and historical E02 behavior remains covered.

The exception cannot be reached by an unauthenticated overlay.

The amendment does not change C03 product scope, dependency identities, DCM1 manifest, contract transition scope, owner decision A, or C04/C05 gating.

## Recommendation

Approve the amended written spec again, then resume implementation-plan drafting.