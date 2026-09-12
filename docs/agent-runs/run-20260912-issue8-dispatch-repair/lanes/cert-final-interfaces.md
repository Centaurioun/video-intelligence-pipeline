# Issue #8 final certification — interfaces

## Preflight and identity

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `cert-final-interfaces`
- task: certify sole policy ownership, T02 atomic publication, scalar FK/cardinality, and stale-plan closure
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-final-interfaces`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-final-interfaces`
- branch: `agent/run-20260912-issue8-dispatch-repair/cert-final-interfaces`
- base_sha: `5e09a6256c95b3280fa2124c087a3d834238f027`
- head_sha: `5e09a6256c95b3280fa2124c087a3d834238f027`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/cert-final-interfaces.md`
- effective_model: `gpt-5.6-luna`
- reasoning_effort: `medium`

Preflight passed: the assigned worktree is isolated, the branch is not
`main`, the starting HEAD equals the expected base, and the worktree was clean
before this memo was created.

## Scope and evidence

Reviewed:

- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md`
- `docs/INDEX.md`, `AGENTS.md`, and the current run ledger

The erratum states that `policy_decisions.jsonl` is the sole serialized owner
of every `PolicyDecision`, including discovery decisions; authorization rows
carry only scalar `policy_decision_id` values. The plan's artifact-owner map,
normalized interfaces, and T02 card consistently preserve that ownership. T04
may append distinct processing-purpose rows but never owns or reserializes the
discovery decision.

The T02 interface now explicitly places the new discovery row in the sole
`policy_decisions.jsonl` owner inside the atomic publication set before either
`source_manifest.json` or `discovery_authorizations.jsonl` is published. It
also states exactly one discovery decision per T02 attempt, complete ordered
revision scope, and the shared ID on every authorization row and both artifact
envelopes. The normative erratum independently requires same-candidate-payload
FK validation before publication and fail-closed behavior for missing,
unknown, duplicated, out-of-scope, expired, revoked, or differently scoped
references.

Targeted stale-plan searches found no live contradictory embedded decision,
per-row decision, or T04-owner wording. The remaining `policy.json` mentions
are explicitly test-only golden input and are not a runtime control path or
persisted artifact. The closeout's mention of the prior T04-owner blocker is
historical remediation evidence, not a current ownership instruction.

## Checks

Ran targeted `git grep` searches for embedded decision aliases, duplicate
policy owners, T02 atomic publication, scalar FK/cardinality, and stale
`policy.json`/T04 references. Ran `bash scripts/verify-workspace.sh`; the
documentation-relevant checks passed. Its expected lane/environment failures
were: local branch is not `main`, reference-pack source/map integrity, and
absent prototype `.env.local`. No implementation, runtime, schema, fixture,
media, provider, or model execution was performed.

## Verdict

`READY` — final static interface certification passes for the requested Issue
#8 surfaces. Runtime enforcement and implementation behavior remain
`NOT_OBSERVED` by authorization.

Candidate files changed: this memo only.
