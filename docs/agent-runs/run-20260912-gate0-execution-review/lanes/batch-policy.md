# Gate-0 execution-review lane memo — batch-policy

## Lane envelope and mandatory preflight

- Run/lane: `run-20260912-gate0-execution-review/batch-policy`
- Review mode: `REVIEW_ONLY`
- Model/reasoning: `gpt-5.6-luna`, medium
- Allowed write path: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/batch-policy.md` only
- `pwd`: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-policy`
- `git rev-parse --show-toplevel`: `/Users/yusuf/Repos/video-intelligence-pipeline-batch-policy`
- `git branch --show-current`: `agent/run-20260912-gate0-execution-review/batch-policy`
- `git rev-parse HEAD`: `eb1a23f8be60435ca8c57ca108c6661b42d4effc`
- `git status --short`: empty (clean before memo creation)
- Expected/base SHA: `eb1a23f8be60435ca8c57ca108c6661b42d4effc`

Isolation, branch, base, model, and write-scope conditions passed. No
production code, implementation artifact, fixture, schema, media, model,
provider, or network state was changed.

## Read scope and evidence boundary

Read `AGENTS.md`, `docs/INDEX.md`,
`docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`,
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/implementation-spec-v1.1.md`, `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/architecture/ASTRA_DECISION_REGISTER.md`,
`docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md`,
`docs/audits/ISSUE7_GATE0_EXECUTION_REVIEW.md`, the current execution-review
ledger, and the prior policy/process/interface/red-team lane evidence.

This memo does not repeat the completed six-cycle review or the already
dispositioned FRT findings. Runtime enforcement, bwrap behavior, real corpus,
model feasibility, FFmpeg behavior, performance, provider/network behavior,
and future test results remain `NOT_OBSERVED`.

## Readiness questions

1. Could two competent implementation agents still produce materially
   incompatible Gate-0 policy/security behavior? **Yes.** The policy and
   egress signatures below leave required authorization inputs and event
   provenance to implementation choice.
2. Could a task still require inventing an interface, oracle, command, or
   architecture decision? **Yes.** T04 must invent the authorization context
   and egress-event field population needed to satisfy the normative spec.

## Findings

### BP-01 — P1: executable policy authorization signature cannot enforce the required boundary

Evidence: the shared typed boundary defines
`require_allow(decision: PolicyDecision, revision_id: str, purpose: str) -> None`
(`docs/plans/2026-09-12-gate0-implementation.md:264`). The same plan says
preflight must enforce effective ALLOW at every stage boundary and governed
cache/projection read (`:103-107`), while the full `PolicyDecision` shape
contains `allowed_artifact_types`, `provider_model_boundary`,
`retention_class`, `expires_at`, `revocation_ref`,
`egress_manifest_digest`, and `effective_at_use` (`:319-325`). The signature
has no operation/read-vs-write context, requested artifact type, model/provider
identity, retention class, cache/projection identifier, observation time/clock,
or expected egress-policy digest. It therefore cannot, as a closed interface,
prove that discovery-only authorization is not being reused for processing or
that expiry/revocation/artifact/provider/retention/egress constraints were
revalidated for each use. The task-card sentence “Discovery authorization
alone never permits processing/cache reads” (`:709-711`) is an invariant, not
an interface or exact oracle.

This is a new residual contract gap after the earlier type-closure remediation:
the `PolicyDecision` fields are now listed, but the callable that must enforce
them is still under-parameterized.

Bounded correction: replace `require_allow` with one canonical, typed check
that accepts the revision, operation (`DISCOVER|HASH|PROBE|PROCESS|CACHE_READ|
PROJECTION_READ`), requested artifact type, model/provider boundary, retention
class, current clock value, and expected egress-manifest digest (or accepts a
typed `PolicyUseContext` containing exactly those fields). Require the
discovery authorization and effective processing decision as separate inputs;
assert both in the T02/T04 oracle for missing, expired, revoked,
purpose-mismatched, artifact-mismatched, and digest-mismatched cases. Make the
same check the only path for stage-boundary and cache/projection reads. No new
artifact or capability is required.

### BP-02 — P1: egress event interface omits normative provenance and outcome fields

Evidence: the plan’s exact egress interface is
`EgressGuard.request(destination: str, protocol: str, attempted_bytes: int) ->
EgressDecision`, with `EgressDecision` limited to decision, destination,
protocol, attempted/transmitted bytes, event ID, and `payload: None`
(`docs/plans/2026-09-12-gate0-implementation.md:265`). The normative security
contract requires every blocked attempt to record destination, protocol,
attempted bytes, decision, tool/attempt, timestamp, and outcome
(`docs/implementation-spec-v1.1.md:240-248`). The plan’s T04 prose likewise
requires policy-bound effective decisions and event publication (`:103-107`),
but the callable has no `AttemptContext`, policy decision/egress digest,
timestamp/clock, tool identity, or outcome parameter/return field. Two
implementers can consequently emit events that both satisfy the listed shape
but cannot be joined to the sealed attempt or demonstrate which policy was
enforced; a blocked DNS/proxy event may also lack the required outcome.

Bounded correction: make `EgressGuard.request` consume a typed
`EgressRequestContext` containing run/attempt ID, policy-decision ID and
egress-manifest digest, tool identity, destination, protocol, attempted bytes,
and clock; define `EgressDecision` with the normative timestamp, outcome,
attempt/tool references, decision, byte accounting, redacted destination and
`payload=None`. Require `transmitted_bytes=0` for DENY/BLOCKED and a single
T04 golden for DNS, proxy, provider, and loopback attempts, including event
join/provenance and redaction. Keep the existing bwrap boundary and no-fallback
rule unchanged.

## Positive controls and non-findings

- The plan remains planning-only, local-only, provider-neutral, source-
  preserving, and bounded to 13 runtime artifacts.
- The sole config path, retention classes, rollback state sequence, no-egress
  launcher, exact stage order, typed artifact envelope, and explicit
  `NOT_OBSERVED` discipline are present at plan level.
- Prior six-cycle and FRT findings were not reissued here: task-surface
  authority, metrics/type closure, bwrap runtime mounts/attestation, fixture
  cardinality, and policy-golden ownership are treated as already remediated
  evidence in this lane.
- No runtime or enforcement claim was made; all such evidence is
  `NOT_OBSERVED`.

## Checks run

- Lane preflight commands: `pwd`, `git rev-parse --show-toplevel`,
  `git branch --show-current`, `git rev-parse HEAD`, `git status --short`.
- Targeted `rg`/`nl` reads over the governing plan, implementation spec,
  authority documents, Issue #7 audit/ledger, and prior lane memos.
- No tests, media, model, provider, network, implementation, or verifier
  runtime was executed.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` for this policy/security lane. BP-01
and BP-02 are bounded documentation/interface corrections required before
implementation execution approval. They do not reopen the architecture or
authorize implementation.

## Commit evidence

- Candidate changed path: this memo only.
- Memo commit: recorded in the compact handoff after commit.
- Candidate HEAD: recorded in the compact handoff after commit.


