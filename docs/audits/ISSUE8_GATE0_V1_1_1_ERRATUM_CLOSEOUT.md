# Issue #8 — Gate-0 v1.1.1 erratum and plan closeout

## Scope and authority

This record covers only GitHub Issue #8 in `Centaurioun/video-intelligence-pipeline`:
the narrow discovery-authorization/policy erratum and the five residual Issue
#7 plan blockers. It authorizes no implementation execution, production code,
tests, fixtures, schemas, real media, model downloads, provider requests,
cloud egress, or later gates. Issue #7 remains historical evidence.

Start synchronization completed with a non-destructive fetch and fast-forward:

- pre-fetch local SHA: `e8994ba5c28f492e93d3762267940a6e553ccd50`
- fetched `origin/main`: `018bf7f4fbeb450dc8d49e0366eeb56c0bddc56c`
- synchronized base: `018bf7f4fbeb450dc8d49e0366eeb56c0bddc56c`
- pre-existing untracked paths preserved: `.agents/`, `video-intelligence-pipeline-prompt.md`
- run-ledger checkpoint: `585b635084a624d278444d87f37466ac46512e95`

## Canonical remediation

Added `docs/implementation-spec-v1.1.1-erratum.md` as the narrow normative
overlay and updated `docs/INDEX.md` and
`docs/plans/2026-09-12-gate0-implementation.md`. The remediation closes the
five Issue #7 blockers by making the following single-valued:

1. `policy_decisions.jsonl` is the sole serialized owner of every
   `PolicyDecision`; discovery authorization rows contain only scalar IDs.
2. One T02 discovery decision covers the complete ordered multi-revision
   inventory scope; both discovery envelopes and every authorization row use
   that ID, with cross-file FK validation before atomic publication.
3. `PolicyUseContext` carries a closed purpose and uses the identity
   operation-to-purpose map; discovery cannot authorize processing, cache, or
   projection reads.
4. T08 has an exact `evaluate --review-input <path>` invocation and denial/error
   behavior; repeat has exact mode, predecessor, and frozen-digest bindings.
5. T08 owns `metrics.json`; its `report` substage alone publishes
   `gate_decision.md` under the named Gate-0 study-owner authority.

The remediation is documentation-only and does not add a stage, capability,
artifact, runtime dependency, or implementation file.

## Parallel review/certification evidence

The required 12 review lanes were attempted concurrently with explicit
`gpt-5.6-luna` / `medium` settings and isolated project-worktree targets. The
Codex child harness rejected every dispatch with
`create_thread received invalid arguments`, including a minimal explicitly
pinned request. Under `AGENTS.md` and `SUBAGENT_LANE_PROTOCOL.md`, an unpinned
or non-isolated substitute is prohibited. Consequently no Issue #8 child was
spawned, no child memo or child verdict is claimed, and the planned lanes are
recorded as `BLOCKED_HARNESS_UNAVAILABLE` in the durable ledger.

The required three fresh post-remediation certification lanes were likewise
not spawned because the same explicit-pinning harness condition remained. This
is `NOT_OBSERVED`, not a certification pass. The bounded convergence budget
was not converted into a serial self-review loop.

## Static verification boundary

The repository currently contains no Gate-0 implementation verifier or runtime
test tree; those are explicitly prohibited in this task. Static checks for this
closeout include the tracked-file/scope review, exact artifact-count and
owner-language searches, stale embedded-decision/reference searches, CLI and
purpose-contract searches, secret audit, and `bash scripts/verify-workspace.sh`.
Runtime policy enforcement, schema execution, fixture execution, media,
network isolation, and model feasibility remain `NOT_OBSERVED`.

## Disposition

The documentation remediation is present, but Issue #8 cannot be certified
READY under its own mandatory parallel fresh-certification requirement while
the child harness rejects explicitly pinned Luna Medium lanes. No further
review/patch loop is authorized or attempted in this run.

## Verdict

`GATE0_V1_1_1_ERRATUM_AND_PLAN_NEEDS_WORK`

Repository synchronization state is reported separately after the end-of-turn
fetch/push gate. The final documentation receipt commit is
`8a81cb4` (full SHA recorded by the final verification), and local `main` and
`origin/main` were observed equal after a non-force push. Pushed-state
verification passed. Final repository state: `SYNCED`.
