# Issue #7 Gate-0 execution-review lane memo: batch-runtime

## Preflight and write boundary

- Run/lane: `run-20260912-gate0-execution-review/batch-runtime`
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-runtime`
- `pwd`: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-runtime`
- `git rev-parse --show-toplevel`: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-runtime`
- `git branch --show-current`: `agent/run-20260912-gate0-execution-review/batch-runtime`
- Expected frozen base SHA: `eb1a23f8be60435ca8c57ca108c6661b42d4effc`
- Observed starting `git rev-parse HEAD`: `eb1a23f8be60435ca8c57ca108c6661b42d4effc`
- Observed starting `git status --short`: empty
- Model/reasoning: `gpt-5.6-luna` / `medium`
- Write mode: `REVIEW_ONLY`
- Allowed write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/batch-runtime.md`

Isolation, branch, base, clean-tree, and write-boundary checks passed. No
production, implementation, schema, test, fixture, or plan file was modified.

## Review scope and evidence

Read `AGENTS.md`, `docs/INDEX.md`, the main-agent and subagent lane protocols,
the integrated plan, `docs/implementation-spec-v1.1.md`,
`docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/architecture/ASTRA_DECISION_REGISTER.md`, the architecture decision
package, Issue #7's audit/ledger, and the prior temporal/spec/FRT2/FRT3 lane
memos. This is a fresh review of the post-FRT3 plan state; completed six-cycle
findings and already-remediated FRT findings are not repeated.

Commands were read-only targeted `sed`/`nl`/`rg` inspections of the above
documents plus the initial Git identity/status checks. No runtime, FFmpeg,
model, media, network, or verifier execution was performed; those states remain
`NOT_OBSERVED`.

## Readiness questions

### 1. Could two competent implementers still produce materially incompatible systems?

Yes, for retry/replay identity. The plan's `AttemptRecord` and idempotency key
bind `run_id`, stage, input digest, and config digest, while
`RuntimeIdentity` records Python/OS/runtime/lock/config/BLAS controls. They do
not bind the FFmpeg/ffprobe executable/version digests or a closed tool/runtime
environment digest, although FFmpeg/ffprobe are normative runtime components and
the governing specification requires unchanged retries to have the same
input/config/tool/environment digests. Two workers can therefore treat attempts
as the same retry under different decoder/probe binaries or tool environments;
their selected PTS/coverage or downstream artifacts can differ without the
retry gate detecting the environment change.

### 2. Does any task still require inventing an interface, test oracle, command, or architecture decision?

Yes. T09/T10 still leave the tool/environment identity boundary open. The plan
names `runtime_digest` on `InvocationRecord` but does not define its contents,
producer, inclusion in `AttemptRecord`/retry equivalence, or whether it covers
FFmpeg and ffprobe. It also omits those tool digests from the closed
`RuntimeIdentity` shape. A worker must invent that boundary to implement the
governing unchanged-retry rule and a reproducible batch runtime.

## Findings

### BR-01 — P1 — Retry/idempotency identity omits required decoder/probe tool environment

Evidence:

- The governing implementation specification requires unchanged retry to mean
  the same input/config/tool/environment digests, target set, and error class
  (`docs/implementation-spec-v1.1.md:207-214`).
- The plan's closed `AttemptRecord` contains only `input_digest` and
  `config_digest`; its idempotency key is exactly
  `run_id+stage+input_digest+config_digest`
  (`docs/plans/2026-09-12-gate0-implementation.md:480-508`).
- The plan's closed `RuntimeIdentity` contains Python, OS, runtime executable,
  dependency lock, config, and BLAS/thread-control digests, but no FFmpeg or
  ffprobe identity (`docs/plans/2026-09-12-gate0-implementation.md:471-480`).
- FFmpeg/ffprobe are part of the declared runtime/temporal adapter
  (`docs/plans/2026-09-12-gate0-implementation.md:9,354,537-556`), so this is
  not merely host metadata.

Impact: an unchanged transient retry can be accepted after a decoder/probe
binary, version, or relevant tool environment changes. That violates the
specification's retry equivalence contract and makes a replay receipt unable to
explain a changed temporal result. This is a runtime/lifecycle/reproducibility
blocker, not a stylistic omission.

Bounded correction: freeze one named `tool_environment_digest` definition and
producer in the shared contract. It must cover the resolved FFmpeg and ffprobe
paths, version bytes, executable digests, and any other runtime inputs that can
change decoder/probe behavior. Add the digest to the closed runtime/attempt
identity used by T09, include it in the canonical idempotency/retry-equivalence
inputs, and require the replay projection/verifier to compare it or explicitly
classify it as an allowed non-identity field. Extend the T09/T10 golden cases
with an otherwise unchanged retry whose tool digest changes; expected result is
new-attempt/new-run handling or a repeatability failure, never unchanged retry.
Do not leave `InvocationRecord.runtime_digest` as an implementation-defined
escape hatch.

### BR-02 — P2 — Empty/failed-ranking metric semantics contradict the governing contract

Evidence:

- The governing Gate-0 experiment contract says an empty/failed ranking counts
  zero for the primary 24-query Hit@10 denominator
  (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:110-117`).
- The governing implementation specification repeats that a positive query's
  primary metric is over exactly 24 positive IDs and distinguishes a positive
  query without a grade-2 event from an empty/failed ranking
  (`docs/implementation-spec-v1.1.md:183-194`).
- The integrated plan instead says: “Empty/failed rankings are explicit status
  rows and do not become zero-hit positive labels” while fixing numerator as
  `sum(hit_q)` over denominator 24
  (`docs/plans/2026-09-12-gate0-implementation.md:576-594`).

Impact: an implementer cannot determine whether a failed ranking contributes
`hit_q=0` to the fixed positive denominator, is excluded while the denominator
remains 24, or invalidates the run. Those choices change Hit@10 and gate
decision results, and can make a resource failure look unlike the specified
valid negative evidence.

Bounded correction: align the plan and T08 oracle with the governing rule:
retain an explicit failed/empty status row and assign `hit_q=0` for each affected
positive query in the fixed 24-query denominator; keep “positive query with no
grade-2 gold event” as a separate non-ranking condition; preserve the existing
invalid-protocol precedence for unaccounted coverage or identity/policy errors.
Add one golden case asserting the failed-ranking row, numerator zero for that
query, denominator 24, and the resulting valid-negative decision. If the plan
intends a different estimand, it must first issue a versioned specification
change rather than silently superseding the governing contract.

## Positive controls and limitations

The post-FRT3 plan has materially closed the prior bwrap attestation rule,
field-level typed boundaries, policy-golden ownership, exact stage order,
target-slot temporal aggregation, equal-PTS ordering, fresh-process replay
requirement, and 13-artifact layout. The review does not reopen those items.

Runtime behavior, actual bwrap enforcement, FFmpeg/ffprobe behavior, model
feasibility, resource limits, and verifier execution remain `NOT_OBSERVED`.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` — BR-01 is a P1 runtime/retry/replay
identity blocker; BR-02 is a P2 metric/oracle contradiction. The plan is not
ready for a clean final execution-review PASS until both bounded corrections are
integrated and independently rechecked.

## Candidate changes

None. Only this unique review memo is authorized and changed.


