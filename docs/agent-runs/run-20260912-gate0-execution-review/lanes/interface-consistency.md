# Interface-Consistency Execution Review

## Identity and scope

- Run: `run-20260912-gate0-execution-review`
- Lane: `interface-consistency`
- Task: audit task-card interfaces, normative handoff fields, names/signatures/types, artifact ownership, dependency ordering, and undefined or contradictory references.
- Model/reasoning: `gpt-5.6-luna`, medium.
- Repository root: `/Users/yusuf/.codex/worktrees/18d5/video-intelligence-pipeline`
- Worktree: `/Users/yusuf/.codex/worktrees/18d5/video-intelligence-pipeline`
- Branch state: detached HEAD (not `main`); isolated worktree.
- Expected/base SHA: `d99249c5e386b2c84014e1b7164b0e6661054648`
- Allowed write path: this memo only.
- Review mode: `REVIEW_ONLY`; no production code, tests, fixtures, schemas, media, providers, model downloads, or network activity.

## Files and evidence inspected

- GitHub issue #7 body (`gh issue view 7 --json number,title,body,state,url`).
- `AGENTS.md` (provided repository guidance; isolation, no implementation, and lane rules).
- `docs/INDEX.md`.
- `/Users/yusuf/.agents/skills/orchestrate/SKILL.md` (repository-requested orchestrator reading).
- `/Users/yusuf/.codex/skills/implementation-planning/SKILL.md` (current discoverable planning skill; no installed `superpowers:writing-plans` file was found in the searched skill roots).
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`.
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`.
- `docs/implementation-spec-v1.1.md`.
- `docs/plans/2026-09-12-gate0-implementation.md`.
- `docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md` and `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md` (presence and plan context; normative details were cross-checked against the spec/plan).
- `docs/agent-runs/run-20260912-gate0-plan/ledger.md` and all prior planning lane memos; especially `lanes/decomposition.md`, which records the unresolved implementation decisions that this review must re-audit.

## Verdict

`GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK` for interface consistency. The plan has a coherent high-level dependency order and a stable 13-artifact inventory, but a fresh implementer still has to invent load-bearing Python APIs, schema-file boundaries, CLI invocation/options, run-directory layout, and several cross-task data contracts. This fails the issue's stated test: an implementation agent can execute portions of the plan while choosing incompatible interfaces that a second competent implementer would also reasonably choose.

## Findings

### IC-01 — task cards do not provide exact code paths or callable interfaces (P1, blocking)

Evidence:

- The plan's ownership table names broad areas such as `src/gate0/cli.py`, `src/gate0/stages/`, `src/gate0/contracts/`, and `src/gate0/adapters/decoder.py` (`docs/plans/2026-09-12-gate0-implementation.md:30-44`), but the T00–T11 cards do not assign exact create/modify code paths per card or define function/class signatures.
- T05 only says “decoder adapter consumes the declared presentation sequence” and “decoder/PTS seam remains injectable” (`.../2026-09-12-gate0-implementation.md:84-86`); T06 similarly says embedding/filesystem/policy seams are explicit (`:90-92`); T09 says artifact-store/clock/policy seams are isolated (`:108-110`). No protocol defines method names, argument/return types, exception/error-result shape, or ownership of stage context.
- The prior decomposition memo explicitly identified this as unresolved: exact decoder/PTS, embedding, filesystem/artifact-store, clock, policy, and egress signatures were required before execution (`docs/agent-runs/run-20260912-gate0-plan/lanes/decomposition.md:187-192`). The canonical plan does not resolve it.

Impact: two implementations can both satisfy the prose while producing incompatible adapters and stage composition. “Injectable” is not an interface. T05 cannot be independently implemented against T02/T04 outputs, and T06/T09/T10 cannot reliably consume one another without inventing APIs.

Required disposition: add a normative interface annex or task-card subsections with exact protocols/types for decoder frames and PTS, embedding, filesystem/artifact store, clock, policy decision, egress, artifact publication, stage result, and failure/control event. Give each producer/consumer one canonical symbol and path. If the plan intentionally leaves a seam implementation-selected, define a typed boundary and permitted fake behavior rather than leaving the protocol open.

### IC-02 — CLI invocation, option names, run layout, and stage I/O are not single-valued (P1, blocking)

Evidence:

- The spec defines command names and required option categories (`docs/implementation-spec-v1.1.md:31-46`), but neither it nor the plan specifies the canonical executable/module invocation, exact option names, option types/defaults, stdout/stderr event serialization, or run/output directory hierarchy.
- The plan says the supported launcher is `scripts/gate0-run.sh` and names `bwrap` behavior (`docs/plans/2026-09-12-gate0-implementation.md:22`), but does not state the command that the launcher invokes or how the required `run`, config, input-root, output-root, and run-id values are passed through it. The only concrete commands in the matrix are pytest/verifier commands (`:153-166`).
- The prior decomposition memo records the same unresolved decisions: CLI packaging/entry point and canonical artifact output layout (`docs/agent-runs/run-20260912-gate0-plan/lanes/decomposition.md:193-194`).
- T11 requires verifying legal CLI order and all 13 outputs (`docs/plans/2026-09-12-gate0-implementation.md:118-122`) without defining the stage input/output contract that its integration test must invoke.

Impact: a worker can choose `python -m gate0`, a console entry point, or both; choose different flag spellings and path nesting; and still claim compliance. Repeat/idempotency behavior (“return prior output”) cannot be tested consistently without a canonical run layout and return/event contract.

Required disposition: specify one canonical invocation and exact option grammar, exit/stderr/stdout contract, run directory layout, stage input artifact refs and output refs, and the launcher-to-CLI handoff. Add those paths to T00/T10/T11 cards and their owned tests.

### IC-03 — schema ownership is named, but schema files and validator boundary are undefined (P1, blocking)

Evidence:

- T01 requires “13-artifact contracts” and schema validation (`docs/plans/2026-09-12-gate0-implementation.md:58-62`), while the ownership table only gives the directory `schemas/gate0/` (`:34`). It does not name one schema file per artifact/record type, a registry file, or the exact custom-validation boundary for foreign keys, digest scopes, and cross-file cardinality.
- The specification's normative field matrix says fields not listed are prohibited and requires cross-record constraints (`docs/implementation-spec-v1.1.md:304-338`), but the plan does not map those record types to schema paths or state which checks are JSON Schema versus Python/custom verifier checks.
- The previous decomposition memo records both schema-file naming and validator technology as unresolved (`docs/agent-runs/run-20260912-gate0-plan/lanes/decomposition.md:191-192`).

Impact: T01 and every downstream task can produce structurally different schemas or put required constraints in different layers. T11's “exact schemas/digests” check has no single expected schema inventory.

Required disposition: name the exact schema/registry files, record-type-to-file mapping, validator entry point, and which constraints are schema-level versus cross-artifact checks. Make the verifier consume the same declared registry.

### IC-04 — normative handoff fields are incomplete relative to the field matrix (P1)

Evidence:

- The plan labels lines 170–178 as the single-valued downstream handoff, but only gives two detailed bullets: runtime/config digests and sample mapping/vector fields (`docs/plans/2026-09-12-gate0-implementation.md:170-178`). It does not provide equivalent exact handoffs for IDs, status namespaces, stage/attempt/invocation envelopes, policy decisions, query/label joins, ranking tuple field types, metrics, or rollback/failure events.
- The spec's matrix requires these producer/consumer fields, including `attempt`, `invocation`, `space/representation`, `ranked_candidate`, `failure/control event`, `metric`, and gate-decision records (`docs/implementation-spec-v1.1.md:311-329`). The task cards refer to them only by prose, e.g. T08 “exact numerators/denominators” and T10 “vector-digest/replay oracle” (`docs/plans/2026-09-12-gate0-implementation.md:102-116`).
- The plan says every task must have exact ownership and dependencies (`.../2026-09-12-gate0-implementation.md:182-184`), but this does not substitute for exact producer/consumer field contracts.

Impact: downstream workers must infer how `attempt_id`, `producer_attempt_id`, `generation_attempt_id`, `input_artifact_refs`, `payload_digest`, status projections, and failure refs connect. This is precisely the kind of missing interface that permits materially incompatible systems.

Required disposition: add a producer/consumer table keyed by task and record type, with exact field names, types/enums, required/optional/nullability rules, FK/digest semantics, and stage ownership. Include the missing report/decision and rollback event interfaces.

### IC-05 — sample-target representation is structurally ambiguous between spec and plan (P1)

Evidence:

- The spec's field matrix defines `sample_target` with object-valued/typed fields `raw_pts`, `normalized_pts`, `target_offset`, and `mapping_ref` (`docs/implementation-spec-v1.1.md:321-323`).
- The plan's handoff instead requires flat fields `raw_pts_ticks`, `origin_pts_ticks`, `time_base_num`, `time_base_den`, `normalized_pts_num`, `normalized_pts_den`, `target_num`, `target_den`, and `mapping_ref` (`docs/plans/2026-09-12-gate0-implementation.md:174-175`).
- The plan states fields below are single-valued and that fields not listed in the matrix are prohibited only indirectly through the spec (`docs/plans/2026-09-12-gate0-implementation.md:170-178`; `docs/implementation-spec-v1.1.md:304-309`). It does not explicitly declare whether the flat fields replace, populate, or coexist with the normative object fields.

Impact: T05's sampling writer and T08's typed mapping consumer can choose incompatible JSON shapes while both satisfying portions of the documents. This is a direct schema/interface contradiction, not merely a naming preference.

Required disposition: choose one canonical record shape, revise the other document or add an explicit supersession clause, then update the T05 oracle and T08 matching contract with the exact JSON path/type.

### IC-06 — metric/report interfaces remain under-specified (P1)

Evidence:

- T08 requires “query-macro grade-2 Hit@10,” “six-query family results,” “paired lift,” absent-query diagnostics, coverage, and secondary diagnostics (`docs/plans/2026-09-12-gate0-implementation.md:100-104`) but gives no formulas, record shapes, or exact names for these outputs.
- The spec requires numerator/denominator, family results, paired difference, and diagnostics (`docs/implementation-spec-v1.1.md:183-205`) and defines a metric record with `numerator`, `denominator`, `calculation_version`, `benchmark_status`, and `validity` (`:328-329`), but does not define how multiple metrics/families/arms are represented or the formula for paired difference/secondary diagnostics.
- The earlier decomposition memo explicitly flags primary/secondary metric formulas as unresolved and instructs the plan either to specify them or keep unsupported diagnostics `NOT_OBSERVED` (`docs/agent-runs/run-20260912-gate0-plan/lanes/decomposition.md:201-204`). The plan neither supplies those formulas nor marks the unsupported items `NOT_OBSERVED`.

Impact: T08, T10, and T11 can disagree on denominators, pairing keys, metric IDs, and whether a missing diagnostic is absent, zero, or `NOT_OBSERVED`; gate-decision precedence can then vary.

Required disposition: define metric IDs/population keys, formulas and denominators, per-query/per-family representation, missing-data status, and the exact `metrics.json` → `gate_decision.md` interface. Alternatively explicitly constrain the implementation to the metrics whose formulas are fully specified and mark all others `NOT_OBSERVED`.

### IC-07 — fixture catalog is inconsistent across normative surfaces (P2)

Evidence:

- The plan requires seven stable fixture IDs, including `boundary_end` (`docs/plans/2026-09-12-gate0-implementation.md:124-126`).
- The specification's later fixture contract lists six IDs and omits `boundary_end` (`docs/implementation-spec-v1.1.md:400-404`), while its acceptance text separately requires endpoint/boundary coverage (`:250-264`).
- T05's matrix names a “boundary” catalog but does not resolve whether `boundary_end` is mandatory or merely a case within another fixture (`docs/plans/2026-09-12-gate0-implementation.md:160`).

Impact: implementers and the verifier can disagree on the required fixture inventory and acceptance count. This is lower severity because the behavioral requirement is clear, but the named artifact interface is not.

Required disposition: explicitly supersede the six-ID list with the seven-ID list (or merge `boundary_end` into a named fixture), and make the verifier's expected set single-valued.

### IC-08 — `prepare` ownership and stage dependency are implicit (P2)

Evidence:

- The spec's CLI has a distinct `prepare` stage before `inventory` (`docs/implementation-spec-v1.1.md:33-37`).
- T02 says “Implement `prepare` and `inventory`” as one card (`docs/plans/2026-09-12-gate0-implementation.md:64-68`), but the ownership table assigns legal stage order/options to `src/gate0/stages/` and inventory/policy to `src/gate0/inventory.py`, `src/gate0/policy.py` (`:32-35`). No exact owner/output boundary says what `prepare` publishes, how `inventory` consumes it, or whether `prepare` has an independently sealed attempt/artifact.
- The 13-file inventory has no obvious `prepare`-specific artifact; discovery authorizations are owned by inventory/policy (`docs/plans/2026-09-12-gate0-implementation.md:26`, `docs/implementation-spec-v1.1.md:63-87`).

Impact: one worker may implement `prepare` as a no-op/validation stage and another as a persisted discovery authorization writer, changing idempotency, stage accounting, and prerequisite projection.

Required disposition: define `prepare`'s exact inputs, outputs (including whether it only creates a run/attempt record), owner module, and test; define T02's consumption boundary.

## Positive consistency checks

- The 13 result filenames are repeated consistently between plan T01 and the spec inventory; the plan explicitly excludes config as a fourteenth result artifact (`docs/plans/2026-09-12-gate0-implementation.md:58-62`).
- The high-level dependency order T00→T11 is acyclic and broadly aligns with the CLI/dataflow: contracts/config precede inventory, split/labels and preflight precede extraction, representations precede ranking, and ranking precedes evaluation/repeatability (`docs/plans/2026-09-12-gate0-implementation.md:48-120`).
- The plan explicitly freezes target-slot aggregation, presentation-order timing, the sole `representation_id` join, and the no-vector-sidecar rule (`docs/plans/2026-09-12-gate0-implementation.md:20-24`, `:84-116`), reducing several earlier ambiguities.
- The matrix gives each T00–T11 card named test paths and literal verifier commands (`docs/plans/2026-09-12-gate0-implementation.md:151-166`), although code paths and cross-task API contracts remain absent.

## Checks run and observed results

1. `pwd; git rev-parse --show-toplevel; git worktree list --porcelain; git branch --show-current; git rev-parse HEAD; git status --short --branch` — confirmed isolated worktree, detached/non-main branch state, clean tree, and exact base `d99249c5e386b2c84014e1b7164b0e6661054648`.
2. `gh issue view 7 --json number,title,body,state,url` — issue mission and review contract observed.
3. `find /Users/yusuf/.agents/skills /Users/yusuf/.codex/skills -path '*/writing-plans/SKILL.md' -o -path '*/implementation-planning/SKILL.md'` — no installed `superpowers:writing-plans` file found in searched roots; current discoverable fallback was `/Users/yusuf/.codex/skills/implementation-planning/SKILL.md`.
4. `rg`/`nl` targeted searches over plan, spec, protocols, ledger, and all prior lane memos — findings above reproduced with exact line references.
5. No media, models, provider calls, cloud egress, implementation commands, or tests were run.

## NOT_OBSERVED / blockers

- Runtime Python APIs, schema files, CLI entry point, run layout, and actual artifact records are not present at this planning-only base; compatibility cannot be runtime-verified.
- Current `origin/main` was not fetched from this child lane because the child contract restricted the review to repository inspection and the exact supplied synchronized base; canonical start/end sync is main-agent-owned. This lane therefore makes no canonical sync claim.
- No implementation approval is inferred; issue and spec both retain planning-only boundaries.

## Recommended disposition

Keep the high-level task graph and artifact inventory, but do not approve execution until IC-01 through IC-06 are resolved in the canonical plan/spec handoff. Resolve IC-07 and IC-08 in the same pass to prevent verifier and stage-accounting drift. Then rerun a fresh cross-task type/signature review and explicitly test the two implementer-compatibility questions from issue #7.

## Compact handoff envelope

STATUS: COMPLETE
RUN/LANE: run-20260912-gate0-execution-review/interface-consistency
BRANCH: detached HEAD (isolated worktree; no branch ref)
BASE_SHA: d99249c5e386b2c84014e1b7164b0e6661054648
HEAD_SHA: 019334da4b730637b8f722f26cd94db49db7e842 (content commit; final closure commit is reported in handoff)
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/interface-consistency.md
MEMO_COMMIT: 019334da4b730637b8f722f26cd94db49db7e842 (content commit; final closure commit is reported in handoff)
CHANGED_PATHS: docs/agent-runs/run-20260912-gate0-execution-review/lanes/interface-consistency.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK; exact cross-task APIs, CLI/layout, schema registry, metric interfaces, and one sample-target shape remain unresolved.
BLOCKERS: Canonical plan/spec revision required before implementation execution approval.
DETAILS_PERSISTED: YES
