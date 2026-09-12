# Issue #8 native-dispatch repair — scope-regression lane

## Identity and preflight

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `scope-regression`
- task: regression/no-scope-widening review against Issue #8 authorization and historical Issue #7 evidence
- model: `gpt-5.6-luna`
- reasoning: `medium`
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-scope-regression`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-scope-regression`
- branch: `agent/run-20260912-issue8-dispatch-repair/scope-regression`
- base_sha: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- head_sha: `13204e2b1bbca8e284dc148d344bb98f3fc5d3fe`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/scope-regression.md`
- preflight: PASS; branch, worktree, expected base, and write scope match the dispatch envelope. No pre-existing tracked or untracked changes were observed in this lane.

## Authority and evidence read

Reviewed the repository reading order and current authority boundary in:

- `docs/INDEX.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `docs/audits/GATE0_V1_1_1_ERRATUM_TASK.md`
- `docs/implementation-spec-v1.1.1-erratum.md`
- `docs/plans/2026-09-12-gate0-implementation.md`
- `docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md`
- `docs/agent-runs/run-20260912-issue8-dispatch-repair/ledger.md`
- `docs/audits/ISSUE7_GATE0_EXECUTION_REVIEW.md`
- Issue #7 historical lanes `final-red-team.md`, `final-red-team-2.md`, `final-red-team-3.md`, and `lane-process-compliance.md`.

The governing authorization permits only the v1.1.1 discovery-authorization /
processing-policy envelope erratum, directly dependent schema/ownership wording,
and five bounded Issue #7 plan corrections: discovery-policy owner/cardinality/FK,
`PolicyUseContext` purpose, T08 review-input CLI, repeat CLI, and gate-decision
ownership. It explicitly prohibits production implementation, tests/fixtures/
schemas as implementation artifacts, real media, models, provider/cloud access,
and later gates.

## Regression review

### Canonical changed-path boundary

The canonical Issue #8 change set from authorization (`018bf7f4`) through the
current base contains only documentation surfaces: `docs/INDEX.md`, the v1.1.1
overlay, the Gate-0 implementation plan, and the Issue #8 closeout/audit
records (plus durable run/dispatch evidence). No `src/` implementation, test,
fixture, schema, model, media, provider, or runtime artifact was added. The
working lane itself remains unchanged at the frozen base before memo creation.

### Scope invariants checked against Issue #7

| Invariant | Observation | Result |
|---|---|---|
| Gate-0 remains local-only/provider-neutral | Overlay and plan retain local-only, no-provider, no-cloud/no-egress, and no-later-gate language. | PASS |
| Historical 13-artifact boundary remains fixed | Overlay says the 13-file inventory is unchanged; plan retains exactly 13 named result files and config is not a fourteenth artifact. | PASS |
| Stage topology is unchanged | The plan remains T00–T11 with the existing prepare → inventory → split → label → preflight → extract → embed → rank → evaluate → report/repeat flow. `report` is explicitly a substage, not a new architecture stage. | PASS |
| Source preservation and timestamp/evidence discipline remain intact | No source mutation, semantic-to-frame upgrade, or new evidence class was introduced. Runtime and media facts remain `NOT_OBSERVED`. | PASS |
| Issue #7 residual corrections stay bounded | Changes close only the five named residual blockers: policy owner/FK/cardinality, purpose closure, T08 review input, repeat binding, and gate-decision ownership. | PASS |
| No implementation authorization is implied | Overlay, plan, and closeout explicitly preserve the separate user execution approval boundary and prohibit code/tests/fixtures/schema execution, real media, models, providers, cloud egress, and later gates. | PASS |

The single-owner policy correction is a direct fix to the Issue #7 final
red-team finding about incompatible embedded/copying policy records; it does
not add a policy capability. The one-decision-to-many-revisions rule and
identity operation-to-purpose map make the previously ambiguous contract
single-valued without changing the experiment question, sampling, ranking,
metric, or retention architecture. Exact T08/repeat CLI strings and the
`gate_decision.md` publisher rule are interface closure, not new stages or
artifacts.

### Potential non-blocking documentation issue

`docs/INDEX.md` now has duplicate visible numbering (`7` and `8` appear after
the inserted erratum entry). This is a presentation/sequence defect only; it
does not widen product scope or alter authority, and should be corrected by the
main agent only if included in its canonical documentation cleanup.

## Checks

- `git rev-parse HEAD`: expected base observed exactly.
- `git status --short --branch`: clean branch before memo creation.
- `git diff --check`: PASS before memo creation.
- Targeted `git diff --name-only 018bf7f4..13204e2b` and additions search: no implementation/runtime/test/media/model/provider paths in the Issue #8 canonical change set.
- Targeted searches over overlay/plan/audit: 13-artifact, no-provider/no-later-gate, source-preservation, `NOT_OBSERVED`, and execution-approval boundaries present.
- Repository preflight script: `NOT_OBSERVED` in this isolated lane because `.agents/skills/video-intel-orchestrator/scripts/preflight.py` is an untracked parent-worktree asset and is not present in this child worktree; no copy or out-of-scope file was created.

## Findings and disposition

- Blocking scope regression: NONE.
- Authorization regression: NONE.
- Runtime evidence: `NOT_OBSERVED` and correctly not attempted.
- Non-blocking documentation note: duplicate list numbering in `docs/INDEX.md`.

## Candidate files changed

Only this lane memo, as authorized. No canonical file changes.

## Verdict

`PASS_WITH_NONBLOCKING_DOC_NOTE` — Issue #8 remains within the explicit
documentation/specification/plan-closeout authorization and preserves the
Issue #7 Gate-0 scope invariants; the required independent certification
evidence remains a separate harness/process matter recorded as `NOT_OBSERVED`.

- candidate_head_sha: `1fffac25bc043f3fb9f244cba7b3711be6a72161` (after initial memo commit; final amended commit is reported in handoff)
- memo_commit_sha: final amended commit SHA reported in handoff
- blockers: NONE; preflight script unavailable in the isolated lane, recorded as `NOT_OBSERVED`
