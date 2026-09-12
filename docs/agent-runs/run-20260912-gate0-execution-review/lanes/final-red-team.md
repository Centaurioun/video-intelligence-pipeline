# Issue #7 Gate-0 final fresh red-team review

## Lane identity and preflight

```text
repository_root=/Users/yusuf/.codex/worktrees/252b/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/252b/video-intelligence-pipeline
branch=detached-state
base_sha=91601dd6b543ddacc7ac3f5891c9de951174431
head_sha=91601dd6b543ddacc7ac3f5891c9de951174431
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team.md
```

The lane is isolated, detached at the assigned base, clean before this memo,
and the assigned memo was absent before writing. No canonical file, source,
test, fixture, schema, media, model, provider, or network state was changed.

## Authority and review scope

Reviewed the GitHub issue #7 body, `AGENTS.md`, `docs/INDEX.md`, the current
`writing-plans` skill at
`/Users/yusuf/.codex/plugins/cache/openai-curated-remote/superpowers/6.3.0/skills/writing-plans/SKILL.md`,
the repository implementation-planning skill, the orchestrator guidance,
`MAIN_AGENT_SYNC_PROTOCOL.md`, `SUBAGENT_LANE_PROTOCOL.md`,
`implementation-spec-v1.1.md`, `GATE0_SPEC_NORMALIZATION_REVIEW.md`, the
canonical plan, the issue audit, the execution-review ledger, and all six
integrated execution-review lane memos. The prior plan/run records were treated
as evidence, not as instructions to weaken this fresh review.

Static document evidence is the review boundary. Current runtime behavior,
FFmpeg/decoder behavior, bwrap enforcement, model feasibility, performance,
thermal limits, real archive state, and actual future test results remain
`NOT_OBSERVED`.

## Questions and verdict

1. **Could two competent implementation agents produce materially incompatible
   Gate-0 systems? Yes.** The duplicate task surfaces and under-specified
   metrics/launcher/type boundaries leave multiple plausible implementations.
2. **Could a task execute without inventing an interface, test oracle, command,
   or architecture decision? Yes.** T03/T04/T08/T10 and their downstream
   consumers still require invention in the cases below.

Overall verdict: `GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK`.

This is a bounded documentation normalization issue, not an architecture
reopening and not implementation approval.

## Findings

### FR-01 — P1: two overlapping T00–T11 task surfaces remain normative-looking

Evidence: the original prose task cards are at
`docs/plans/2026-09-12-gate0-implementation.md:67-141`; the plan then says
that section 8 is a “single execution-worker handoff addendum” at
`:226-232`, followed by a second T00–T11 task set at `:286-477`.

The first cards have different granularity, file ownership, checks, and in
some cases different detail from the normalized cards. A fresh worker can
reasonably start at section 3, follow its prose/check instructions, and never
apply the section-8 task contract; another can follow the second T00–T11 set.
The “addendum” label does not explicitly state that the second cards supersede
the first cards for every task, nor does it identify the first cards as
non-normative context.

Required disposition: make one task surface normative. Preferred bounded fix:
state immediately before section 3 that its prose is background only and that
section 8 plus its matrix are the sole executable task contract, or remove the
duplicate task cards while preserving their traceability in the audit. Add a
static no-duplicate-plan/task-surface check. Until then, materially
incompatible worker paths remain possible.

### FR-02 — P1: metric/report semantics are still not executable enough

Evidence: T08 says only “query-macro grade-2 Hit@10”, “six-query family
results”, and “paired lift” at `:119-123`; its normalized card repeats
“explicit numerator/denominator/population IDs” and “specified metric formulas”
without defining them at `:412-425`. The shared handoff does not define metric
IDs, population IDs, per-query paired-indicator rules, family metric records,
absent-query status, or the exact `metrics.json` to `gate_decision.md` mapping.
The specification requires those fields and semantics at
`docs/implementation-spec-v1.1.md:185-203` and its metric/gate schema rows at
`:328-329`.

Two competent workers can therefore disagree about whether paired lift is a
count difference or a macro mean, which candidate universe is paired, how an
empty/failed ranking is represented, whether absent queries enter a diagnostic
denominator, and which metric IDs drive each threshold. The T08 oracle cannot
be written without making those choices.

Required disposition: add exact metric IDs, population IDs, formulas,
denominators, per-query/family record shape, absent/empty/failed statuses, and
the deterministic decision projection mapping. Make the T08 matrix oracle
assert those exact values. Do not infer them during implementation.

### FR-03 — P1: the claimed closed typed-boundary set contains undefined and
incomplete symbols

Evidence: section 8 says the table is the “only cross-task symbols” at
`:234-237`, but T02 produces `StageResult[InventoryPayload]` at `:322-324`,
while `InventoryPayload` is absent from the table. T06 produces
`RepresentationRecord` at `:387-389`, but no shape or canonical path for that
type appears in the table. The table itself uses `AttemptContext`,
`ArtifactEnvelope`, `PublishedArtifact`, `RevisionRef`, `DecodedFrame`,
`EmbeddingInput`, `EmbeddingResult`, `ArtifactRef`, `ReplayProjection`, and
`ReplayComparison` without defining their required fields or ownership.
`PolicyDecision` also omits specification-required fields such as
`sensitivity_consent`, `provider_model_boundary`, `revocation_ref`, and
`egress_manifest_digest` from its listed shape, despite the normative field
matrix at `docs/implementation-spec-v1.1.md:315`.

Required disposition: either define every cross-task type with exact fields,
path, serialization/status rules, and producer/consumer ownership, or reduce
the handoff to the already-defined artifact/schema records and remove undefined
Python-type claims. Extend the type-consistency check to fail on any symbol
used outside the declared boundary table.

### FR-04 — P1: the bwrap launcher command and filesystem policy are not
single-valued

Evidence: the plan freezes a bwrap requirement and read-only policy in the
implementation-boundary decisions at `:50-51`, but the executable contract is
only “`scripts/gate0-run.sh` wraps this invocation inside the required bwrap
boundary” at `:249-250`. No exact bwrap argv, executable resolution rule,
mount/read-only/output layout, environment allowlist, child command handoff,
attestation format, or synthetic sentinel protocol is specified. T04 merely
asks for a “required bwrap launcher/egress seam” at `:347-361`.

Two workers can satisfy the prose with materially different namespace/mount
and output-write behavior, including different interpretations of “explicit
read-only workspace/output policy.” A verifier cannot prove the same boundary
without inventing the command and attestation oracle.

Required disposition: specify the literal launcher interface (argv, exact
mount and write paths, environment and file-descriptor policy, bwrap version
attestation, failure/exit event, and child-DNS/proxy sentinel), and assign one
owned T04/T10 oracle to each. If a platform is unsupported, specify the exact
fail-closed result; do not create a fallback.

### FR-05 — P2: fixture cardinality is described as intentional but not made
machine-checkable across all normative surfaces

Evidence: the specification’s fixture list contains six IDs at
`docs/implementation-spec-v1.1.md:275-278`; the normalized plan adds
`boundary_end` and describes “the six v1.1 fixture IDs plus this seventh
test-only case” at `:264-270`, while the separate catalog prose at `:143-145`
lists seven IDs but does not state the catalog cardinality/schema assertion.
The extra endpoint oracle is reasonable, but a worker can omit it, treat it as
one of the six required fixtures, or make it media-backed without violating
the current prose.

Required disposition: declare the exact seven-ID catalog as the plan-owned
test contract, mark `boundary_end` as an additional test-only oracle, and add
an exact catalog cardinality/role assertion to T05/T11. Preserve the
specification’s six-ID minimum and do not silently change its architecture.

## Positive controls confirmed

- The 13-artifact inventory, sole canonical control path, source-preserving
  rule, no-provider/no-later-gate boundary, exact rational sampling rule,
  target-slot pooling choice, vector digest scope, and repeatability identity
  comparison are present in the integrated plan.
- The equal-PTS wording, fresh-process replay, and policy/provenance themes
  previously identified by the six lanes were incorporated at the prose level.
- The current process protocol records the required child preflight tuple and
  blocks wrong branch/worktree/base before substantive evidence; this review
  lane complied with that gate.

## Checks performed

- `git status --short --branch`, `git rev-parse HEAD`, and branch/worktree
  preflight: PASS; exact assigned base observed.
- `gh issue view 7 --json number,title,body,state,url,comments`: PASS; issue
  body confirmed planning-only scope and the two compatibility questions.
- Read-only document scans of the plan, spec, audit, ledger, six integrated
  memos, and current writing-plans contract: PASS.
- `bash -n scripts/verify-workspace.sh`: PASS.
- Presence checks for future Gate-0 runtime files (`scripts/verify-gate0.py`,
  `scripts/gate0-run.sh`, config, lock): ABSENT as expected in a planning-only
  state; this is not runtime failure evidence.
- No implementation, test, fixture, schema, media, model, provider, or
  network execution was performed.

## NOT_OBSERVED items and blockers

- Future implementation behavior, all test/verifier results, bwrap availability
  and enforcement, FFmpeg/PTS behavior, local embedding feasibility, model
  licensing, real corpus/reviewer readiness, performance, thermal/resource
  limits, and provider/network behavior are `NOT_OBSERVED`.
- The current remote branch synchronization/final push receipt is not asserted
  from this child lane; the main-agent end-of-turn sync protocol remains the
  authority for that state.
- The five findings above are documentation-level blockers to a final READY
  verdict. They do not authorize implementation or justify architecture drift.

## Compact handoff envelope

```text
RUN/LANE: run-20260912-gate0-execution-review/final-red-team
STATUS: HANDOFF_READY
BRANCH: detached-state @ 91601dd6b543ddacc7ac3f5891c9de951174431
MEMO: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team.md
CHANGED_PATHS: docs/agent-runs/run-20260912-gate0-execution-review/lanes/final-red-team.md
VERDICT: GATE0_IMPLEMENTATION_PLAN_NEEDS_WORK
FINDINGS: FR-01 P1; FR-02 P1; FR-03 P1; FR-04 P1; FR-05 P2
BLOCKERS: one normative task surface; exact metric/type/launcher/fixture contracts
RUNTIME_EVIDENCE: NOT_OBSERVED
```
