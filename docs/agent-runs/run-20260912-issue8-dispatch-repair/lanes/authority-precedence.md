# Issue #8 authority-precedence review

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `authority-precedence`
- branch: `agent/run-20260912-issue8-dispatch-repair/authority-precedence`
- base_sha: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- effective_model: `gpt-5.6-luna`
- effective_reasoning: `medium`
- mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/authority-precedence.md`

## Preflight

The worktree was clean at start, on the assigned branch, and at the expected
base SHA. `git fetch --prune origin` completed successfully and observed
`origin/main` at the same SHA (`13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`). No
production, specification, plan, or index file was changed by this lane.

## Authority chain reviewed

The current intended chain is clear in the Issue #8 task and the plan's
decision 0: the v1.1.1 erratum is a narrow overlay for discovery/policy
ownership, envelope cardinality/FK, purpose, CLI, and gate-decision wording;
v1.1 remains authoritative for unrelated Gate-0 behavior; and the normalized
13-file inventory remains current. The overlay itself states this at
`docs/implementation-spec-v1.1.1-erratum.md:10-30`, while the plan records it
at `docs/plans/2026-09-12-gate0-implementation.md:34-47`.

## Findings

### AP-01 — HIGH — plan front matter and authority paragraph omit the erratum

`docs/plans/2026-09-12-gate0-implementation.md:11` lists v1.1, the
normalization review, and architecture contracts as the plan's `Spec`, but does
not list the v1.1.1 overlay. More importantly, the opening authority sentence
at `:28` says implementation follows v1.1 and the architecture contracts, and
the separate overlay rule appears only later at `:38`. An executor following
the front matter or §1 can therefore miss the only current rule for policy
decision ownership and use the stale v1.1 shapes. This is a real authority
precedence discoverability defect, although plan §2 decision 0 resolves it for
a reader who reaches that point.

Recommended bounded fix: add the erratum to the `Spec` list and state in the
opening authority sentence that v1.1.1 controls the named narrow clauses. Keep
the existing v1.1 authority for all other behavior; do not broaden the overlay.

### AP-02 — HIGH — the historical planning-task governing order is stale if
used as a current execution handoff

`docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md:8-19` orders v1.1 directly
before the normalization review and never names the v1.1.1 overlay. This is the
Issue #6 planning contract and is correctly preserved as an audit artifact, but
it is phrased as an imperative governing order and remains easy to mistake for
the current plan's source order. `docs/INDEX.md:13-18` does include the overlay,
and `docs/audits/GATE0_V1_1_1_ERRATUM_TASK.md` explicitly governs Issue #8.

Recommended bounded fix: either mark the Issue #6 contract explicitly
historical/superseded for Issue #8, or add a short cross-reference saying that
Issue #8's v1.1.1 overlay supersedes it only for its named clauses. Do not
rewrite the historical order or alter its provenance.

### AP-03 — MEDIUM — v1.1 retains conflicting discovery-row prose without a
local supersession marker

The v1.1 artifact table says discovery authorization rows contain authority,
scope, custody, purpose, expiry, and decision (`docs/implementation-spec-v1.1.md:63-77`),
and §5 describes discovery authorization as a distinct authorization followed
by a later policy decision (`:95-105`). The overlay instead requires that
`policy_decisions.jsonl` solely serialize every `PolicyDecision`, that the
discovery row contain only scalar `policy_decision_id`, and that T02 create the
discovery-purpose decision before either discovery artifact
(`docs/implementation-spec-v1.1.1-erratum.md:17-30`). The overlay's global rule
does make the conflict formally resolvable, but a schema implementer reading
v1.1 locally can still select the superseded fields.

Recommended bounded fix: add a short non-normative supersession note beside the
v1.1 discovery table/§5, pointing to the overlay and stating that the overlay
controls these clauses. Do not duplicate the overlay's full schema in v1.1.

### AP-04 — MEDIUM — index approval wording is incomplete but not directly
contradictory

`docs/INDEX.md:60-64` says v1.1 has explicit approval for implementation
planning only, while the overlay is marked ready for separate explicit user
execution approval (`docs/implementation-spec-v1.1.1-erratum.md:3-8`). This is
compatible when read as separate approval boundaries, and the plan/closeout
correctly prohibit execution. However, the index does not say that the overlay
is a narrow execution-approval handoff or that overall Issue #8 closeout is
still `NEEDS_WORK`; a reader could incorrectly treat the index's v1.1 sentence
as the entire current status.

Recommended bounded fix: append one sentence distinguishing planning approval
for v1.1 from the separate execution approval required for the v1.1.1 overlay,
without claiming that approval exists.

## Non-findings and authority boundaries

- The overlay's statement that unrelated v1.1 clauses remain unchanged is
  consistent with the plan's decision 0 and does not authorize architecture
  redesign.
- The 12-file architecture-contract list versus normalized 13-file inventory
  is explicitly resolved by the plan and v1.1; this lane found no new inventory
  precedence issue.
- `docs/INDEX.md` has duplicate numeric item `7` at lines 15-16, but this is a
  navigation typo, not an authority contradiction; it may be fixed separately.
- No production implementation, schema, fixture, runtime, provider, or
  network behavior was inspected or inferred. Runtime enforcement remains
  `NOT_OBSERVED`.

## Verdict

`NEEDS_WORK` for authority-precedence closeout until AP-01 through AP-03 are
addressed (AP-04 is a recommended clarity fix). The defects are documentation
scope only and can be remediated without changing the v1.1.1 authorized
architecture boundary.

## Checks

- `git status --short --branch`
- `git rev-parse HEAD`
- `git fetch --prune origin`
- targeted `rg`, `sed`, and `nl` reads over `docs/INDEX.md`, v1.1, v1.1.1,
  the implementation plan, Issue #8 task/closeout, and historical planning
  task contracts

