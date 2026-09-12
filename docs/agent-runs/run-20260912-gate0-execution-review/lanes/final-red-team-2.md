# Issue #7 Gate-0 second fresh final red-team review

## Lane identity and preflight

```text
repository_root=/Users/yusuf/.codex/worktrees/a51b/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/a51b/video-intelligence-pipeline
branch=detached-state (git rev-parse --abbrev-ref HEAD: HEAD)
base_sha=f006efc5466004f022a760cda412edd03e4f1dee
head_sha=f006efc5466004f022a760cda412edd03e4f1dee
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team-2.md
```

The assigned base and HEAD match exactly. The worktree was clean before this
memo. No canonical plan, production source, test, fixture, schema, media,
model, provider, or network state was changed by this lane.

## Authority and review scope

Read: `AGENTS.md`, `docs/INDEX.md`, the current `writing-plans` skill,
`docs/research/pre-astra/08-orchestration.md`,
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`,
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`,
`docs/implementation-spec-v1.1.md`,
`docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/audits/ISSUE7_GATE0_EXECUTION_REVIEW.md`, the execution-review ledger,
all six preceding lane memos, and the first fresh red-team memo. The local
Issue #7 execution-review record and delegation envelope supplied the issue
scope; the remote issue body/comments were not independently retrieved in this
review, so that remote state remains `NOT_OBSERVED`.

This is a static plan review only. Runtime decoder behavior, FFmpeg behavior,
bwrap enforcement, model feasibility, performance, thermal/resource limits,
real-archive state, and future test results remain `NOT_OBSERVED`.

## Questions and verdict

1. **Could two competent implementation agents still produce materially
   incompatible Gate-0 systems? Yes, in the residual areas below.** The
   Section 8 handoff is substantially stronger and closes the original FR-01,
   FR-02, and FR-05 at the prose level, but the sandbox command and cross-task
   type/golden ownership are not fully executable as written.
2. **Could a task still require inventing an interface, oracle, command, or
   architecture decision? Yes.** T04 must invent the runtime mount/launcher
   contract needed to make its literal command runnable; T04/T09 must invent
   the authoritative location and schema for their named `policy.json` golden;
   and several shared return types still require invention.

Overall verdict: `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`.

This is bounded documentation hardening, not an architecture reopening and
not implementation approval.

## Findings

### FRT2-01 — P1: the literal bwrap command is not runnable under its own filesystem policy

Evidence: the Section 8 launcher contract at
`docs/plans/2026-09-12-gate0-implementation.md:288-301` uses
`--clearenv`, mounts only `REPO_ROOT`, `INPUT_ROOT`, `OUTPUT_ROOT`, `/dev`,
and `/proc`, then invokes `python -m gate0.cli` with `PATH=/usr/bin:/bin`.
It does not mount the Python executable or its runtime/library directories
(`/usr`, `/bin`, or an explicitly resolved interpreter path) into the new
root. It also does not state whether the interpreter is a repository-local
runtime or a host binary. A literal bubblewrap namespace normally cannot
resolve the command or its standard-library/shared-library dependencies from
the listed mounts.

Two implementers must therefore choose incompatible additions: bind host
runtime trees, copy a runtime into the repository, use a resolved absolute
interpreter with additional library mounts, or change the command. Each choice
changes the filesystem/attestation digest and the security boundary. The
current T04 oracle cannot distinguish an intended runtime mount policy from an
invented one.

Required disposition: freeze one supported runtime strategy. State the exact
interpreter path and every read-only runtime/library mount (or a checked-in,
digest-pinned self-contained runtime), the allowed dynamic-loader/config
paths, and the corresponding mount-policy/argv attestation. Add the same
runtime-resolution assertion to the T04 launcher test and retain exit 20 for
unavailable or mismatched runtime prerequisites. Do not silently bind a broad
host root or use a fallback.

### FRT2-02 — P1: the claimed closed typed-boundary set still has undefined exact shapes

Evidence: Section 8 calls the table at `:240-257` the only cross-task symbol
set, but the following clarification at `:259-281` still leaves
`PublishedArtifact`, `EgressDecision`, and `RepresentationRecord` without a
complete exact field shape and canonical owner/path. `ArtifactEnvelope` is
defined only by reference to Section 9.1; `StageResult[Payload]` leaves the
payload/type and failure-reference element shapes generic; and
`PolicyDecision` is given one shape in the table and then receives additional
fields in a subsequent paragraph. T04/T06/T10 task cards consume these
symbols, so a worker must decide whether the additional policy fields are
always present, conditionally present, or only serialized in some artifacts.

This is not merely stylistic: artifact publication, egress denial, rankability
status, and policy revalidation depend on these fields and their null/omission
rules. Two implementations can both satisfy the prose while producing
incompatible record payloads or different validator behavior.

Required disposition: either define each symbol with a canonical path, all
fields/types/enums, required-vs-optional rules, serialization owner, and
producer/consumer list, or remove the Python type claims and make the artifact
schemas plus named record IDs the only cross-task contract. Add a static
symbol-closure check that flags every cross-task type used by a task card but
absent from the declared boundary map.

### FRT2-03 — P2: policy golden ownership conflicts with the exact fixture/golden map

Evidence: T04 declares golden `policy.json` at
`docs/plans/2026-09-12-gate0-implementation.md:419-423`, and T09 declares
both `lifecycle.json` and `policy.json` at `:501-504`. However, the exact
test-only map at `:349-356` lists the complete golden set and omits `policy.json`
(and the T04/T09 cards do not give an exact path for either policy golden).
The plan also correctly states at `:44` that there is no second `policy.json`
control path, so a worker cannot infer whether this is a test golden,
`config/gate0/default.json` projection, or an illegal runtime artifact.

Two workers can consequently create different test files, duplicate policy
goldens, or accidentally introduce a second control input while both claiming
to follow the plan. This also weakens the exact-one-plan/fixture-cardinality
and no-extra-artifact checks.

Required disposition: assign one exact test-only path and owner for policy
golden data, include it in the canonical fixture map if it is required, state
that it is not a runtime control/artifact, and make T04/T09 point to that same
path. If policy behavior is fully covered by the existing config/lifecycle
goldens, remove `policy.json` from both task cards. Extend T11’s catalog/path
assertion to reject duplicate or second-control policy files.

## Remediation status and positive controls

- FR-01 is closed at plan level: Section 3 is explicitly background and
  Section 8 plus the matrix are the executable handoff.
- FR-02 is materially improved: metric IDs, populations, formulas,
  denominators, absent-query handling, and decision thresholds are now named.
  The remaining issue is typed/schema closure, not a reopened estimand choice.
- FR-03 is only partially closed; FRT2-02 remains.
- FR-04 is only partially closed; FRT2-01 remains.
- FR-05 is closed at plan level: the seven-entry test catalog and six-entry
  v1.1 minimum are explicitly distinguished and asserted in T05/T11.

The review also confirms the intended scope boundary, `NOT_OBSERVED` usage,
13-artifact ownership, rational PTS/origin mapping, target-slot aggregation,
vector-digest contract, no-provider/no-later-gate boundary, source
preservation, and exact-one normative plan statement are present in the
integrated plan. These are static controls, not runtime verification.

## Compact handoff envelope

```text
STATUS: COMPLETE
LANE: final-red-team-2
BASE_SHA: f006efc5466004f022a760cda412edd03e4f1dee
HEAD_SHA: f006efc5466004f022a760cda412edd03e4f1dee (before memo commit)
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team-2.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
FINDINGS: FRT2-01 P1; FRT2-02 P1; FRT2-03 P2
BLOCKERS: runnable bwrap runtime policy; closed typed-boundary shapes; policy-golden ownership/path
CHANGED_PATHS: memo only
RUNTIME_EVIDENCE: NOT_OBSERVED
```
