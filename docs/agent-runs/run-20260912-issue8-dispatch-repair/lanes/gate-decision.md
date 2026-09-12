# Issue #8 review lane — T08 metrics and gate-decision ownership

## Preflight

```text
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-gate-decision
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-gate-decision
branch=agent/run-20260912-issue8-dispatch-repair/gate-decision
base_sha=13204e2b1bbca8e284dc148d344bb98f3fc5d3fe
head_sha=13204e2b1bbca8e284dc148d344bb98f3fc5d3fe
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/gate-decision.md
```

Preflight passed: this is the assigned isolated lane, it is not `main`, and
the observed starting SHA equals the expected base SHA. No pre-existing
working-tree changes were observed.

## Scope and model

- run: `run-20260912-issue8-dispatch-repair`
- lane: `gate-decision`
- task: review T08 `metrics.json` ownership and report-only publication of
  `gate_decision.md` under named study-owner authority
- model/reasoning: `gpt-5.6-luna` / `medium`
- read scope: `docs/implementation-spec-v1.1.md`,
  `docs/implementation-spec-v1.1.1-erratum.md`,
  `docs/plans/2026-09-12-gate0-implementation.md`,
  `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`, and the Issue #8 ledger
- write scope: this lane memo only

## Evidence reviewed

1. The v1.1 artifact table assigns `metrics.json` to evaluation and
   `gate_decision.md` to the gate owner; the gate-decision field matrix
   requires `run_id`, `benchmark_status`, `gate_decision`, `stop_reason`,
   `metrics_digest`, `threshold_digest`, `authority`, `reviewers`, and
   `decided_at` (`docs/implementation-spec-v1.1.md:71-90, 329`).
2. The v1.1.1 erratum makes the operational ownership single-valued: T08 owns
   evaluation and `metrics.json`; the `report` substage is the sole publisher
   of `gate_decision.md`; the named Gate-0 study owner in the run manifest is
   the decision authority; and reviewers, ranker, policy, and repeat may not
   publish or mutate the file (`docs/implementation-spec-v1.1.1-erratum.md:110-118`).
3. The T08 plan card repeats the same boundary, including
   `output_artifact_refs=(metrics.json, gate_decision.md)`, report-only writing,
   the four-value decision namespace, and report inputs consisting of the
   metrics digest, run validity/status, reviewer digest, policy/preflight
   status, and repeat status (`docs/plans/2026-09-12-gate0-implementation.md:827-877`).
4. The plan's exact artifact-owner mapping also assigns `metrics.json` and
   `gate_decision.md` to evaluation/report and prohibits independently
   persisted duplicate logical records (`docs/plans/2026-09-12-gate0-implementation.md:47-53`).
5. The normative `run_manifest` required-field row contains no named study
   owner / gate-authority field; its listed fields cover attempts, invocation,
   status, and provenance but not an owner identity (`docs/implementation-spec-v1.1.md:83,
   311-329`). The plan's closed config has `policy_authority`, but that is a
   policy authority and is not defined as the Gate-0 study owner
   (`docs/plans/2026-09-12-gate0-implementation.md:374-385`). The plan's
   `ReportPayload` likewise contains only `metric_rows_digest` and
   `gate_decision_status`, not an authority binding (`docs/plans/2026-09-12-gate0-implementation.md:421-425`).

## Findings

### GD-01 — P1: named study-owner authority is referenced but not serialized/bound

The erratum correctly resolves *which stage* may publish the decision and
forbids other stages from mutating it. However, it says the authority is the
named Gate-0 study owner “recorded in the run manifest” without adding that
field (or an equivalent typed owner record) to the normative run-manifest
schema/field matrix. The only nearby authority field is
`config.policy.policy_authority`, which has a different purpose and is not
defined as the study owner. Consequently, an implementation can satisfy the
report-only and four-value rules while choosing an arbitrary `authority` value
in `gate_decision.md`; there is no normative FK/equality check from the
decision's `authority` to a named owner in `run_manifest.json`, nor a required
owner/actor authorization or signature operation.

This is a contract gap, not an implementation observation. The narrow fix is
to add one canonical, typed Gate-0 study-owner identity/authority field to the
existing `run_manifest.json` contract (or explicitly define the existing
`authority` field as that owner and bind its source), require
`gate_decision.authority` to equal it, and add the T08/report oracle for
missing, mismatched, or unauthorized authority. Keep policy authority
separate. Do not add an artifact or a new stage.

**Disposition:** retain as a blocking Issue #8 residual unless the main agent
has another normative file that defines the missing owner binding. The
report-only publisher rule itself is otherwise closed.

### GD-02 — P2: report input/validation boundary should name the authority check

The erratum enumerates report inputs but does not explicitly list the study
owner identity/authority as a validated input, and the T08 test checklist
does not name an authority-binding or unauthorized-publisher case. This is a
downstream expression of GD-01. Once the owner field is made normative, add
the exact report validation and negative oracle to the T08 row; no separate
stage is needed.

## Checks run

```text
git status --short --branch                 # clean assigned branch
git rev-parse HEAD                          # 13204e2b1bbca8e284dc148d344bb98f3fc5d3fe
rg -n "study owner|gate authority|authority|ReportPayload|run_manifest" \
  docs/implementation-spec-v1.1.md \
  docs/implementation-spec-v1.1.1-erratum.md \
  docs/plans/2026-09-12-gate0-implementation.md \
  docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md
```

No runtime or implementation checks were run; implementation and tests are
outside this review lane's authority and are not present/authorized for this
Issue #8 documentation task.

## Changed paths and verdict

Changed paths before memo: none. This memo is the only lane-owned change.

**Verdict: NEEDS_WORK** — report-only publication and T08 `metrics.json`
ownership are closed, but the named study-owner authority is not yet a
normatively serialized and validated run-manifest binding.

Candidate head SHA and memo commit SHA are recorded after committing this
memo.
