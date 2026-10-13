# Independent launch-source review — VIP V2 fresh-thread control plane

## Candidate identity and scope

- Exact base: `5f94e14d36898d056b85220c81b8a6170048f076` (tree `75b31a0af5ddfeb1157ce2edca050a6a1404f756`).
- Reviewed candidate: `c90b7791b0b3868b4327b7871b3c2988bb46989e` (tree `028a0fec1919fed4ca8a83cd5b3cf671fcdebe7d`).
- Reviewed the base-to-candidate changes to the manifest, Goal template, controller entrypoint, orchestration guidance, and preparation receipt, along with the pinned prior review records.
- Read-only source review. No tests, runtime, network calls, or Git ref changes were performed. This memo is the only file written.

## Summary

The manifest pins the plan-register Git blob (`3b1360a9bf7e7d5715bb7772e34f9f577e1ee1d1`) alongside the DAG and architecture evidence. The Goal template fetches the named source ref, checks the pinned source commit is an ancestor of the fetched ref, verifies the DAG and plan-register blob IDs, reads both from that commit, and forbids copying/substituting them from `main` or another checkout. It also preserves the DAG's exact `REVISED_CANDIDATE_AWAITING_INDEPENDENT_REVIEW` status and explicitly separates the architecture report's `ACCEPT_WITH_LIMITS` from owner approval and DAG acceptance.

The preparation receipt accurately reconciles native thread `01a13342-a12c-7d03-be5e-f36829881cbc`: its completed first turn is correlated to the request, but its worktree is detached at the pinned base rather than the requested PR branch. It records the branch binding as failed and does not count this diagnostic as a worker.

**Disposition: REVISE.** The launch procedure does not verify the manifest-pinned architecture-design blob or the pinned architecture-review/acceptance-evidence blob. It therefore does not meet the requested all-input blob verification condition before relying on those records.

## Finding

### 🟡 Suggestion — Verify the design and architecture-review evidence blobs during source rehydration

`docs/goals/vipv2-portfolio-controller-goal-template.md:21-27` verifies ancestry plus the DAG and plan-register blob identities, and checks the DAG's recorded status. The manifest also pins `architecture_design_git_blob` (`076e965494475605bf674d6e4f9424c36ee61986`) and `architecture_review_evidence_git_blob` (`605e5463a4ae06c7edf69be9995b8bc4dbdef5b2`) at `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json:21-32`, but the launch procedure contains no corresponding `git rev-parse <commit>:<path>` comparisons or reads for those blobs. As a result, a fresh controller can verify the DAG/register while relying on unverified architecture or review evidence. Add checks against both manifest-pinned blob IDs (and read the pinned evidence at the verified commit), or explicitly narrow the launch contract to state those inputs are not consumed during rehydration.

## Other requested checks

- **Plan register pin:** exact blob ID appears in the manifest and is checked at the frozen source commit in the Goal procedure.
- **Source ancestry and no canonical copying:** source ref fetch and pinned-commit ancestry are explicit; same-named `main`/other-branch substitutions and copying into canonical paths are prohibited.
- **DAG state versus architecture report:** the DAG status remains exact and pending independent review; the owner-relayed architecture `ACCEPT_WITH_LIMITS` is not represented as owner approval or as changing the DAG status.
- **Native thread receipt:** completed thread and detached-at-base/requested-branch mismatch are distinguished correctly; no write lane or worker is inferred.

## Limits

This review checks the candidate's source-level statements and does not independently query thread inventory, remote refs, or the pinned source repository. It does not authorize dispatch, implementation, or canonical-main integration.
