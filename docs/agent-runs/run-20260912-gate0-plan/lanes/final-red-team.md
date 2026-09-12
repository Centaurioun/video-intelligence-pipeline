# Gate-0 final red-team review

## Lane envelope

- Run/lane: `run-20260912-gate0-plan/final-red-team`
- Question: Could two competent implementation agents follow the current plan and produce materially incompatible Gate-0 systems?
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch/worktree: `redteam/run-20260912-gate0-plan`, isolated local worktree
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Write mode: `REVIEW_ONLY`; only this memo is writable
- Authority: planning review only; no production implementation, tests, fixtures, media, provider calls, network operations, or model downloads

## Evidence boundary

Read in the requested scope: `AGENTS.md`, `docs/INDEX.md`,
`docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md` (the issue #6 contract),
`docs/implementation-spec-v1.1.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md`, the subagent lane
protocol, and all six preceding lane memos. No runtime evidence was created;
decoder behavior, model feasibility, egress enforcement, performance, and
artifact publication remain `NOT_OBSERVED`.

The current canonical checkout was observed equal to `origin/main` at the base
SHA before this isolated lane was created. Pre-existing dirty/untracked planning
state was preserved outside this lane.

## Findings

### F-01 — CRITICAL — Artifact authority is not single-valued

Locations: `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:90-104`,
`docs/implementation-spec-v1.1.md:63-104`,
`docs/plans/2026-09-12-gate0-implementation.md:18,25,59`.

The experiment contract’s required-artifact list contains 12 files and omits
`discovery_authorizations.jsonl`. The v1.1 specification and plan require 13
files and describe discovery authorizations as an additional pre-run control
artifact. The plan says it is governed by all three documents but never states
that v1.1 normatively supersedes the older experiment-contract inventory for
this point. One competent agent can implement 12 result files, while another
can reject that output as missing the mandated 13th file. This is a material
scope, CLI, schema, publication, and verifier incompatibility. Add an explicit
authority precedence ruling and update or annotate the stale artifact list
before implementation planning is considered ready.

### F-02 — CRITICAL — Repeated-frame aggregation contradicts the governing experiment contract

Locations: `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:74-80`,
`docs/plans/2026-09-12-gate0-implementation.md:20,85`,
`docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md:39-43`.

The experiment contract says to deduplicate repeated frames. The plan freezes
target-slot aggregation and explicitly says repeated selection of one frame is
not silently deduplicated. The six-cycle ledger records this as accepted, but
does not record a ruling that the plan’s choice supersedes the contract or a
new protocol version. The two choices change window vectors, duplicate
occupancy, ranking, Hit@10, and repeatability. A target-slot implementation
and a unique-frame implementation can both claim conformance to the current
document set. This must be resolved by an explicit normative amendment/version
and propagated to the artifact, metric, and fixture contracts.

### F-03 — HIGH — Configuration format, dependency/runtime lock, and control-artifact identity are ambiguous

Locations: `docs/plans/2026-09-12-gate0-implementation.md:16,40,53,59`,
`docs/implementation-spec-v1.1.md:101-106`.

T00 permits `profile.yaml` “or an equivalently canonical format,” while T01
calls the control input `config.json` and excludes it from the 13 result files.
The plan freezes only “Python 3.11+,” says package metadata may be added only if
already authorized, and provides no exact supported minor version, lockfile,
dependency set, canonical config filename, schema, or digest scope. Two agents
can therefore produce YAML and JSON control contracts with different numeric,
default, dependency, and digest behavior while both satisfying the prose. The
plan needs one exact control path/format, canonical serialization rules,
supported runtime/dependency lock, and an explicit input-versus-result digest
contract.

### F-04 — HIGH — Rational timing is required but target-to-stream conversion is not fully frozen in the plan

Locations: `docs/plans/2026-09-12-gate0-implementation.md:18,36,85`,
`docs/implementation-spec-v1.1.md:145-181,321,344-350`.

The plan correctly requires rational targets and cross-multiplication, but it
does not state the exact representation and rounding policy for a half-second
target that is not exactly representable in the selected stream time base. It
also does not require the exact `mapping_ref`, normalized-origin fields, or
the canonical rational encoding in the owning sampling record. The v1.1 annex
contains a deterministic stream-origin mapping, but the plan does not promote
that mapping and its failure behavior into T05’s executable contract. One agent
can compare exact rationals directly; another can round a target to a stream
tick before comparison; a third can use a float-derived normalized PTS. These
produce different boundary selections and candidate-to-gold matches on
non-unit/non-divisible time bases. T05 needs an exact formula, field list,
rounding prohibition/handling, and fixture oracle.

### F-05 — HIGH — Decoder/presentation ordering and equal-PTS resolution remain under-specified at the implementation seam

Locations: `docs/plans/2026-09-12-gate0-implementation.md:18,36,85`,
`docs/implementation-spec-v1.1.md:145-181,322`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md:74-80`.

The plan says the decoder’s declared presentation sequence is authoritative,
the default adapter does not reorder, and equal-PTS ambiguity is a failure, but
it does not define how the adapter obtains presentation order for B-frames,
whether decoder ordinal or presentation order wins when they disagree, or the
exact tie rule for equal PTS. The experiment contract’s “first decoded
presentation frame” wording permits a different interpretation. The required
fixture catalog also does not include a dedicated equal-PTS/B-frame oracle in
the plan’s list. Agents can select different frames for the same target and
still claim to follow the plan. Freeze the adapter ordering contract, equal-PTS
policy, selected stream rule, and fixture expectations before implementation.

### F-06 — HIGH — Numeric determinism is not sufficient for the claimed cross-run ranking/repeatability

Locations: `docs/plans/2026-09-12-gate0-implementation.md:95,113,151`,
`docs/implementation-spec-v1.1.md:121,174-181,200-205,325`.

The plan specifies exact local cosine and a total tuple, but not vector/scoring
dtype and precision, accumulation order, model evaluation mode, BLAS/thread
controls, or a canonical representation for the “normalized rational window
start” component of the tie key. The plan’s `normalized rational` phrase can
be implemented as a reduced numerator/denominator pair, integer stream ticks,
or a floating value. Different numeric controls can change finite scores and
near-tie order; different rational encodings can change tie order. T10 cannot
prove repeatability from hashes unless the plan also says where canonical
vector values/hashes are persisted and which numerical environment is part of
the frozen identity. Add these exact controls and serialization rules.

### F-07 — HIGH — The 13-file restriction conflicts with repeatability’s required vector evidence

Locations: `docs/plans/2026-09-12-gate0-implementation.md:18,25,45,95,113`,
`docs/implementation-spec-v1.1.md:83-85,101-123,200-205,325`.

The plan prohibits vector payloads and sidecar artifacts and assigns
`ranked_candidates.jsonl` only candidate/rank data, while T10 requires replay
comparison of “vector hashes or canonical values.” The representation schema
permits `vector_digest` but the plan never assigns its production, persistence,
digest scope, or whether canonical values may be embedded in one of the 13
files. An implementation that stores vector digests in ranked candidates and
one that keeps them only in memory both fit the prose, but only the former can
perform the required post-run replay after an artifact reload. Resolve the
owning record and exact digest/value policy; otherwise repeatability is not
implementable under the no-fourteenth-artifact rule.

### F-08 — HIGH — OS/container egress enforcement has no concrete launch/ownership contract

Locations: `docs/plans/2026-09-12-gate0-implementation.md:18,34,77,79,113,151`,
`docs/implementation-spec-v1.1.md:236-248`,
`docs/architecture/CANONICAL_CONTRACTS.md:115-143`.

The plan requires an OS/container deny-by-default boundary inherited by
children, DNS/proxy denial, and a defense-in-depth adapter, but assigns no
concrete launcher, supported execution environment, capability detection,
boundary digest, or failure mode beyond “preflight blocks.” A process-local
socket monkeypatch, an OS sandbox, and a container wrapper are materially
different guarantees and observations. The verifier command matrix contains
sentinels but no command that establishes or attests the external boundary.
Consequently one agent can ship a real deny boundary and another can ship only
an injectable guard while both satisfy the plan’s prose. Define the supported
boundary mechanism, child launch path, attestation/provenance fields, and
fail-closed behavior when unavailable.

### F-09 — HIGH — Retention, tombstone, and rollback inputs are delegated to policy without an executable field contract

Locations: `docs/plans/2026-09-12-gate0-implementation.md:22,105,109,151,164`,
`docs/implementation-spec-v1.1.md:216-245,365-381,387-397`.

The plan says expiry values, quarantine destination, and permitted post-expiry
fields are policy-supplied, but it does not map the five retention classes,
tombstone fields, expiry transition guards, cleanup failure behavior, or
dependency-closure membership digest to an owned schema/task. T09 names a state
machine but not the exact event payload or policy projection. Agents can retain
different locator/digest subsets, quarantine at different dependency points,
or treat cleanup failure as `CLEANED` versus `CLEANUP_PENDING` while appearing
to implement the same plan. Add the exact policy input schema and a table of
rollback/tombstone invariants and owner fields.

### F-10 — MEDIUM — TDD and verifier coverage is described at command level but not mapped to an exhaustive task/file matrix

Locations: `docs/plans/2026-09-12-gate0-implementation.md:31-42,51-121,127-151`,
`docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md:28-34,55-61`.

The plan names a few tests (`test_config.py`, `test_inventory.py`) and broad
commands, but does not assign each required behavior to an exact test file,
fixture/oracle, owner, and RED/GREEN command. It also references both a
`src/gate0/stages/` orchestration surface and single-file stage/artifact owners
without a complete shared-write matrix. The six-cycle ledger therefore
overstates completeness: a fresh agent can satisfy the listed commands with
thin coverage and still miss schema FKs, child inheritance, exact target
accounting, vector replay, or retention transitions. Add a task-by-task test
matrix and resolve overlapping write ownership before calling the plan ready.

## Cross-cutting assessment

The plan is substantially more disciplined than a basic implementation sketch:
it preserves planning-only authority, names the 13-file model, prohibits later
gates and cloud/provider use, includes failure/status precedence, requires
source immutability, and explicitly marks runtime evidence as `NOT_OBSERVED`.
Those strengths do not remove the incompatible choices above. The six-cycle
review’s `PASS_PENDING_FRESH_RED_TEAM` status was appropriate; it is not
evidence that the plan has passed this fresh review.

No evidence supports a production-readiness or execution-readiness claim. In
particular, no decoder, VFR, model, network boundary, retention transition,
artifact publication, or repeatability behavior was run.

## Verdict

`NEEDS_WORK`

The plan should not be handed to implementation agents until F-01 and F-02
receive explicit authority/version rulings and F-03 through F-09 are converted
into single-valued contracts with exact owners, schemas, and acceptance tests.
F-10 should be resolved in the same revision so that the final verifier cannot
be satisfied by static checks that omit the load-bearing behaviors.

## Re-assessment gate

Re-run a fresh red-team review after the authority conflicts, temporal mapping,
numeric/replay persistence, egress boundary, retention/rollback, and exhaustive
TDD ownership matrix are integrated. The re-review must remain planning-only
and must report runtime claims as `NOT_OBSERVED` until a separately authorized
implementation/execution session produces evidence.
