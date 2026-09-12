# Gate-0 execution-review lane memo: spec coverage and tests

## Lane envelope

- Run/lane: `run-20260912-gate0-execution-review/spec-coverage-tests`
- Governing issue: GitHub issue #7 (execution review of the Gate-0 plan)
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Worktree: `/Users/yusuf/.codex/worktrees/0ae2/video-intelligence-pipeline`
- Branch state: detached `HEAD`; this is an isolated child worktree, not `main`
- Base/HEAD SHA: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Allowed write path: this memo only (`docs/agent-runs/run-20260912-gate0-execution-review/lanes/spec-coverage-tests.md`)
- Write mode: review-only; no canonical plan, production code, tests, fixtures, schemas, or protocols changed

## Authority and evidence boundary

I read `AGENTS.md`, `docs/INDEX.md`, the main-agent and subagent protocols,
`docs/implementation-spec-v1.1.md`,
`docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`,
`docs/plans/2026-09-12-gate0-implementation.md`, the available current
`implementation-planning` skill, the prior TDD/fixture lane memo,
`docs/audits/luna-review/cycle6-testability.md`, the current planning ledger,
and the final red-team-5 memo. The repository-local
`.agents/skills/video-intel-orchestrator/SKILL.md` referenced by the task was
not present in this isolated checkout; this limitation is recorded rather than
inferred around.

The review is static/documentary only. No implementation, test runner, FFmpeg,
media, model, provider, network, or verifier command was run. Runtime fixture
behavior, decoder behavior, schema enforcement, CLI behavior, bwrap behavior,
retention, rollback, repeatability, and resource feasibility remain
`NOT_OBSERVED`.

## Start-of-lane identity evidence

Commands run before substantive review:

```text
pwd
git rev-parse --show-toplevel
git branch --show-current
git rev-parse HEAD
git status --short --branch
git log -1 --oneline
```

Observed:

```text
/Users/yusuf/.codex/worktrees/0ae2/video-intelligence-pipeline
/Users/yusuf/.codex/worktrees/0ae2/video-intelligence-pipeline
(detached HEAD)
d99249c5e386b2c84014e1b7164b0e6661054648
## HEAD (no branch)
d99249c docs: finalize planning ledger SHA
```

The exact expected base matched. The lane is not `main`, and the only planned
write is the unique memo path above.

## Coverage map

The plan has a coherent T00–T11 dependency sequence and gives every task a
focused pytest path plus a verifier command (`docs/plans/2026-09-12-gate0-implementation.md:48-168`).
It also carries the important v1.1 handoff corrections: 13 result files and a
sole control input (`:17-19,60`), relative rational PTS predicates and the
two-window nonzero-origin oracle (`:84-86,174-178`), target-slot aggregation
(`:84-86,110`), and the run-manifest vector digest/representation join
(`:114,176`). These are implementation-planning requirements, not executed
evidence.

The following gaps remain between the specification obligations and the exact
task-to-test handoff.

## Findings

### F-01 — P1: fixture and oracle paths are not executable-file precise

The plan’s ownership table names `tests/gate0/fixtures/` and
`tests/gate0/oracles/` only as directories (`:42`), while the fixture section
lists IDs and fields (`:124-126`). The task matrix then uses generic labels
such as “VFR catalog”, “13-file/unknown-field oracle”, and “denominator/
precedence oracle” (`:155-165`). It does not assign concrete catalog, golden,
fake-seam, and media-smoke paths to owners. The specification requires a
checked-in catalog with stable IDs, expected rows/failures, and generation/hash
method (`docs/implementation-spec-v1.1.md:250-264,400-404`), and the planning
contract asks for exact fixture/oracle paths.

Why it matters: two competent implementation agents can create different
fixture layouts or derive expected values from the implementation itself while
both claiming to satisfy the matrix.

Recommended disposition: **OPEN / plan clarification required**. Add an exact
test-owned path contract, for example `tests/gate0/fixtures/catalog.json`,
`tests/gate0/fixtures/README.md`, `tests/gate0/fixtures/golden/*.json`,
`tests/gate0/fixtures/fakes/`, and one named path under
`tests/gate0/fixtures/media/`. Assign catalog/hash validation to T01 or T05,
temporal goldens to T05, ranking goldens to T07, lifecycle goldens to T09/T10,
and the complete catalog/no-extra-artifact assertion to T11. State that golden
values are independently authored/generated and not produced by the function
under test.

### F-02 — P1: the normative CLI matrix is not fully mapped to an owned test

The specification defines eight CLI/state cases plus output-channel semantics:
missing option, illegal predecessor, changed digest, same terminal digest,
interruption, one retry, second failure, repeat, and machine-readable stderr
versus human stdout (`docs/implementation-spec-v1.1.md:406-413`). The plan
describes these behaviors across T04/T09/T10 (`:78-80,106-116`) but the sole
matrix assigns T10 only `test_cli_repeatability.py` and `test_verifier.py`,
without listing the cases or requiring stdout/stderr assertions (`:165`). T09
owns retention/failure tests, not the lifecycle state-machine checks.

Why it matters: a later implementation can satisfy the named repeatability
test while omitting usage exit 40, illegal-predecessor exit 20, interruption
projection, second-failure behavior, or the one-event stderr contract.

Recommended disposition: **OPEN / plan clarification required**. Make
`tests/gate0/integration/test_cli_repeatability.py` explicitly table-driven
for every v1.1 CLI row and stdout/stderr rule, with the expected exit class and
durable artifact/event assertion per case. If lifecycle tests are split into a
separate file, name it and assign it exclusively in the matrix. Add the same
case list to T10’s RED/GREEN acceptance text and require the verifier to check
the stage/exit matrix rather than only replay behavior.

### F-03 — P2: query cardinality and family cardinality are stated but not
owned by the matrix

T03 correctly states 32 evaluation queries (24 positive, eight absent) plus
eight development queries (`docs/plans/2026-09-12-gate0-implementation.md:70-74`).
T08 states the 24-positive denominator and six-query family results (`:100-104`),
but the T03 matrix row says only “leakage/blinding oracle” and the T08 row says
only “denominator/precedence oracle” (`:158,163`). Neither row explicitly
requires assertions for the 32+8 cardinalities, six-family membership and
denominators, or the eight absent-query diagnostic population. The spec makes
the 32 evaluation plus eight development split normative
(`docs/implementation-spec-v1.1.md:11-14,79`).

Recommended disposition: **OPEN / targeted matrix clarification**. Add a
query/label golden oracle to T03 with exact counts, positive-family allocation,
absent-query count, development/evaluation split, and version digest; add the
absent-query and six-family denominator assertions to T08. Keep this separate
from the fixed primary 24-query denominator so absent and empty rankings cannot
be conflated.

### F-04 — P2: schema negative-case coverage is under-specified in T01

T01 requires wrong ID/status/type/digest/foreign-key and extra-artifact
fixtures (`docs/plans/2026-09-12-gate0-implementation.md:58-62`), and the
matrix names `test_schemas.py` plus a 13-file/unknown-field oracle
(`:156`). The v1.1 schema contract is broader: all 13 files, namespaced enums,
typed intervals, nullability, canonical JSON/JSONL and digest scope, sorted
arrays, foreign keys, and unknown-field rejection are normative
(`docs/implementation-spec-v1.1.md:257-264,283-338`). The plan does not say
that `test_schemas.py` must contain at least one valid and one negative record
for every required record type/invariant, nor does it assign stable error
class/path assertions.

Recommended disposition: **OPEN / targeted matrix clarification**. Require a
valid and negative fixture for each of the 13 artifact schemas (including
`gate_decision.md`), plus explicit tests for each status namespace, null policy,
digest scope, unknown fields, and cross-file joins. Stable error class/path
checks should be part of T01’s RED/GREEN acceptance and the schema verifier
command.

### F-05 — P2: target-slot aggregation needs an explicit numeric oracle

The plan freezes aggregation over target slots and preserves unique-frame
occupancy as a diagnostic (`docs/plans/2026-09-12-gate0-implementation.md:84-86,110`),
but the T05 matrix names only temporal catalog cases and “target-conservation”
(`:160`). It does not explicitly require a golden vector/result demonstrating
that repeated selection of one frame contributes once per valid target slot,
while unique-frame occupancy is reported separately. The specification makes
this distinction normative (`docs/implementation-spec-v1.1.md:145-168`), and a
mere target-row count cannot detect incorrect unique-frame pooling.

Recommended disposition: **OPEN / targeted matrix clarification**. Add a
repeated-frame pooling golden to `tests/gate0/fixtures/golden/` and an assertion
in `tests/gate0/media/test_sampler.py` (or a named unit test) for pooled values,
slot count, unique-frame count, and duplicate reason. Require T05’s verifier
check to inspect both projections.

### F-06 — P2: retention-policy field completeness is not directly test-owned

T09 text requires all five retention classes and their owner/authority,
start/expiry, readers, post-expiry fields, cleanup, and rebuildability
(`docs/plans/2026-09-12-gate0-implementation.md:106-110`). However, its matrix
names only `test_failure_retention.py`, `test_rollback.py`, and a generic
cleanup/tombstone/closure oracle (`:164`). It does not explicitly require one
valid and one invalid policy fixture per retention class, nor the forbidden
post-expiry read assertions for source, derived, audit, and tombstone records.
The v1.1 contract makes these retention assignments and post-expiry fields
normative (`docs/implementation-spec-v1.1.md:373-381`).

Recommended disposition: **OPEN / targeted matrix clarification**. Name a
policy golden fixture and require T09 tests to validate all five classes,
mandatory fields, expiry transitions, permitted readers/fields, cleanup action,
rebuildability, and blocked reads when cleanup is `CLEANUP_PENDING`.

## Claims exceeding static evidence

No material overclaim was found in the current plan. It repeatedly labels the
work implementation-planning only and says runtime, model, corpus, performance,
decoder, and enforcement results are `NOT_OBSERVED` (`docs/plans/2026-09-12-gate0-implementation.md:3,11,140,182-184`). The future tense in
T02/T05/T11 is appropriate for an implementation handoff. The exact verifier
commands are planned checks, not claimed results.

## Overall verdict

**GATE0_IMPLEMENTATION_PLAN_NEEDS_TARGETED_COVERAGE_CLARIFICATION**

The plan is otherwise suitable for execution review: task dependencies,
provider-neutral scope, the 13-file boundary, rational temporal handoff,
vector digest join, target conservation, no-egress obligations, and explicit
`NOT_OBSERVED` discipline are clear. The six findings above are documentation
gaps, not requests for new architecture or Gate-0 capability. Resolve F-01 and
F-02 before declaring the plan executable by independent implementation agents;
F-03 through F-06 can be closed by exact matrix/oracle wording in the same
revision.

## Compact handoff envelope

- status: `REVIEW_COMPLETE`
- lane: `spec-coverage-tests`
- branch/worktree: detached `HEAD` in `/Users/yusuf/.codex/worktrees/0ae2/video-intelligence-pipeline`
- base/head before commit: `d99249c5e386b2c84014e1b7164b0e6661054648`
- memo: `docs/agent-runs/run-20260912-gate0-execution-review/lanes/spec-coverage-tests.md`
- verdict: `GATE0_IMPLEMENTATION_PLAN_NEEDS_TARGETED_COVERAGE_CLARIFICATION`
- findings: `F-01/F-02 P1`; `F-03/F-04/F-05/F-06 P2`
- blockers: no runtime blocker; plan handoff needs targeted coverage/path clarification
- changed paths: memo only
- commands: identity checks and targeted `rg`/`sed`/`nl` review; no runtime/media/network/provider commands
- next action: main agent verifies this memo and records `INTEGRATED`, `REJECTED`, or `PARKED` before cleanup
