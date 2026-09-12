# Gate-0 final red-team review after remediation

## Lane envelope

- Run/lane: `run-20260912-gate0-plan/final-red-team-2`
- Central question: could two competent implementation agents follow the current plan and produce materially incompatible Gate-0 systems?
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch/worktree: `redteam/gate0-final-2`, isolated local worktree `/tmp/gate0-redteam2.agn0iQ`
- Model/reasoning: `gpt-5.6-luna`, medium; no delegation
- Write mode: `REVIEW_ONLY`; only this memo is writable
- Scope: planning review only; no implementation, tests, media, providers, network, model downloads, or runtime claims

## Evidence boundary and documents read

Read the governing issue contract `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`,
`AGENTS.md`, `docs/INDEX.md`, `docs/implementation-spec-v1.1.md`,
`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`,
`docs/architecture/CANONICAL_CONTRACTS.md`,
`docs/plans/2026-09-12-gate0-implementation.md`,
`docs/audits/LUNA_GATE0_SIX_CYCLE_LEDGER.md`,
`docs/audits/GATE0_IMPLEMENTATION_PLAN_SIX_CYCLE_REVIEW.md`,
`docs/agent-runs/run-20260912-gate0-plan/ledger.md`, and the first fresh
red-team memo `lanes/final-red-team.md`. The current canonical `main` and
`origin/main` were synchronized at the stated base SHA before this isolated
lane. The current plan/remediation files are untracked planning state in the
main checkout and were read there without modifying them.

No runtime evidence exists. Decoder behavior, bwrap enforcement, model
feasibility, retention transitions, artifact publication, performance, and
repeatability remain `NOT_OBSERVED`.

## F-01 through F-10 closure audit

| Finding | Status | Evidence and decision |
|---|---|---|
| F-01 artifact authority / 12 vs 13 files | CLOSED | Plan §2 decision 0 explicitly makes v1.1 the normalized implementation handoff, supersedes the older 12-file result inventory at the discovery boundary, freezes exactly 13 persisted files, and requires the older list to be treated as historical context. Spec §3 says the same. |
| F-02 repeated-frame aggregation | CLOSED | Plan §2 decision 4 and T05 explicitly freeze target-slot aggregation, retain one row per target, preserve repeated selections, and make unique-frame occupancy diagnostic only. The plan records this as the v1.1 interpretation and says changing it creates a new protocol version/run. |
| F-03 config/runtime/digest contract | OPEN | The top-level decision freezes `Python 3.11.9` and `config/gate0/default.json`, but T00 still directs an agent to define `config/gate0/profile.yaml` or an equivalent format, while T01 calls the control input `config.json`. No exact lockfile path, dependency set, canonical dependency-lock digest, or required run-manifest field set is named. These are still materially divergent choices. |
| F-04 rational target-to-stream mapping | OPEN | T05 gives `t*q <= 2*p`, but does not state whether `p` is raw PTS or normalized PTS after subtracting the selected stream origin. The spec separately defines the origin-normalized technical window and later maps `(normalized_pts - normalized_origin_pts) * time_base`; the plan must promote one exact origin-adjusted comparison formula and canonical rational representation. Also, `mapping_ref` is optional in the spec field matrix (§9.2) while T05 treats it as required. |
| F-05 decoder/presentation/equal-PTS authority | CLOSED WITH A TESTABILITY NOTE | The plan freezes selected-stream configuration, declared decoder presentation sequence, no silent reorder, decoder ordinal then bytewise source-frame identity for equal PTS, and explicit B-frame/equal-PTS oracles. The adapter seam is now single-valued enough for implementation. The dedicated oracle must remain mandatory during implementation; this is not runtime verification. |
| F-06 numeric determinism/ranking | CLOSED | T07 freezes float64 inputs/outputs, fixed row-major accumulation, model evaluation mode, single-thread BLAS/runtime controls, interpreter/OS/library digests, and a reduced integer numerator/denominator tie key. The remaining result is implementation evidence, not a planning ambiguity. |
| F-07 vector evidence within 13 files | PARTIAL / OPEN | T10 assigns canonical float64 vector digests and descriptors to representation records owned by `run_manifest.json`, and disallows a vector sidecar. However, the spec field matrix makes `vector_digest` optional, the ranked-candidate schema has no explicit digest-reference field, and T10 says `ranked_candidates` carries a “digest reference” without defining whether that means an actual field or an indirect representation join. The plan must state the conditional requirement for valid representations and the exact join/field name. |
| F-08 concrete egress boundary | CLOSED | Plan §2 decision 5 names `scripts/gate0-run.sh`, Linux `bwrap --unshare-net --die-with-parent`, read-only workspace/output policy, inherited child namespace, executable/version digest and attestation in `run_manifest.json`, no fallback, and exit 20 when unavailable. This is sufficiently single-valued for planning; actual enforcement remains `NOT_OBSERVED`. |
| F-09 retention/tombstone/rollback | CLOSED | T09 names `config/gate0/policy.json`, all five retention classes and required policy fields, the closed bytewise-sorted affected-artifact set and membership digest, event ownership, transition guards, cleanup behavior, and tombstone privacy. The spec annex independently matches the state machine. |
| F-10 exhaustive task-to-test ownership | OPEN | §4 adds a matrix, but it conflicts with task-card commands: T00 names `tests/gate0/test_config.py` while the matrix owns `tests/gate0/unit/test_config.py`; T02 names `test_inventory.py` while the matrix owns `tests/gate0/integration/test_inventory_policy.py`. The general command block also does not define one exact RED/GREEN command per card. A fresh agent can create different test locations/coverage while claiming compliance. |

## Detailed residual findings

### F-03R — HIGH — T00/T01 still contradict the frozen control-input decision

Evidence: plan lines 17–18 freeze `config/gate0/default.json`, RFC-8785-style
canonical bytes, SHA-256, and Python 3.11.9; T00 lines 52–56 still says
`config/gate0/profile.yaml` or an equivalent format; T01 line 60 says
`config.json`. “Equivalent” is precisely the freedom the first red-team
finding identified. The plan also says a lockfile must be checked in at
approval time without fixing its path, package names/versions, resolver, or
the digest field that binds it to `run_manifest.json`.

Required closure: replace all three names with the exact canonical path;
define the lockfile path and exact resolved dependency/runtime identity
fields; state whether the lockfile bytes are included in `config_digest`, a
separate `dependency_lock_digest`, or both; require those exact fields in the
run-manifest schema and in the config golden test. Do not leave a format
alternative.

### F-04R — HIGH — origin subtraction is not frozen at the selection seam

Evidence: the spec defines the technical origin as the selected stream’s
normalized presentation origin and the plan says windows start from that
origin, but T05’s executable predicate uses `t*q <= 2*p` while calling `p` a
PTS. A raw PTS with a nonzero origin and a normalized PTS produce different
selection results. The spec’s candidate mapping formula also requires
origin/time-base evidence, while the field matrix marks `mapping_ref` optional.
The two competent implementations can therefore disagree on nonzero-origin
or non-unit-time-base fixtures while both cite T05.

Required closure: define named exact rationals for `raw_pts`,
`origin_pts`, `normalized_pts = raw_pts - origin_pts`, target offset, and
window end; give the integer cross-multiplication predicate in those named
variables; prohibit pre-rounding; make `mapping_ref` required for selected
and terminally mapped targets (or explicitly define the only cases where it
may be absent); add a nonzero-origin oracle, not only a nonunit-time-base
oracle.

### F-07R — MEDIUM/HIGH — vector-digest conditionality and reference shape remain underspecified

Evidence: T10 fixes ownership in `run_manifest.json`, which resolves the old
13-file sidecar conflict, but spec §9.2 lists `vector_digest` as optional for
the space/representation record. T10 then requires every representation’s
canonical vector digest and says ranked candidates carry a digest reference,
while ranked-candidate required fields list only `representation_id` and no
digest-reference field. This leaves direct-field versus representation-join
semantics open and permits a valid representation without persisted vector
evidence.

Required closure: make `vector_digest` and its canonicalization/dtype/
normalization descriptor required for every rank-eligible representation;
define the exact `run_manifest.json` representation field; either add an
explicit ranked-candidate `representation_digest_ref` field or remove the
phrase “digest reference” and state that the representation ID is the sole
join. Define the status-row exception for failed/zero/non-finite vectors.

### F-10R — MEDIUM — ownership matrix is present but not internally authoritative

Evidence: plan lines 56, 68, and 152 use different paths for T00/T02 than the
matrix. The matrix is otherwise a useful near-complete assignment for T00–T11,
but these path contradictions make test ownership non-executable. It also
does not give the exact task-specific RED/GREEN command for each card; the
generic suite commands are not a substitute for that mapping when the issue
requires fresh agents to work independently.

Required closure: make the matrix the sole authoritative task-to-test table,
correct every task-card `Check` to the same paths, and add columns for fixture/
oracle, RED command, GREEN command, and verifier command. Add explicit rows for
the nonzero-origin temporal oracle, config/runtime/digest golden contract,
vector-digest persistence/reference, bwrap-unavailable fail-closed behavior,
and retention cleanup-pending behavior.

## Scope and architecture check

The remediation does not visibly widen Gate 0: it keeps the run local-only,
provider-neutral, source-preserving, artifact-bounded, and planning-only. The
remaining issues are contract consistency and implementation determinism, not
requests for a new service, provider, archive-scale index, UI, scheduler,
ASR/VDF, or later-gate capability. They should be repaired in the canonical
plan/spec handoff, not solved by an implementation agent.

## Verdict

`NEEDS_WORK`

F-01, F-02, F-05, F-06, F-08, and F-09 are closed at the planning-contract
level. F-03 and F-04 remain open; F-07 and F-10 are only partially closed.
Those residual inconsistencies are sufficient for two competent agents to
produce materially incompatible config/runtime identities, target selections,
vector-repeatability evidence, and test ownership layouts. The plan is not
ready for execution review until the exact path/schema/formula/matrix rulings
above are integrated and a fresh red-team pass verifies them.

All runtime claims are `NOT_OBSERVED`. This memo is not production readiness,
implementation approval, or evidence that bwrap, FFmpeg, numeric controls,
retention, or repeatability work in execution.

## Re-assessment gate

Re-review after the canonical plan removes the config-name/format alternatives,
locks the dependency/runtime digest contract, promotes origin-normalized
rational mapping into the executable sampling schema and fixture oracle,
resolves vector-digest required/reference semantics, and makes the task-to-test
matrix internally authoritative. Keep this lane planning-only and preserve the
same no-runtime/no-provider boundary.
