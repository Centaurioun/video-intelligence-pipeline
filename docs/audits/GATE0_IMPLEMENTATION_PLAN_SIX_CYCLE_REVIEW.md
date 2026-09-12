# Gate-0 Implementation Plan — Six-Cycle Refinement Ledger

- Plan under review: `docs/plans/2026-09-12-gate0-implementation.md`
- Governing task: GitHub issue #6
- Review mode: `PLANNING`, intent `REVIEW_AND_IMPROVE`
- Base authority: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Runtime evidence: `NOT_OBSERVED`; no implementation, tests, fixtures, real media, providers, or model downloads were run.
- Independent inputs: six committed Luna Medium lane memos under `docs/agent-runs/run-20260912-gate0-plan/lanes/`.

## Cycle 1 — architecture/spec fidelity and scope

- Builder: mapped the v1.1 scope, legal CLI order, 13-file inventory, Gate-0 non-goals, typed evidence/status, and approval boundary into T00–T11.
- Critic: decomposition lane identified load-bearing ambiguity around runtime/interface ownership, artifact layout, network boundary, decoder authority, and repeated-sample aggregation.
- Disposition: accepted. The plan now freezes Python 3.11+ as the planned runtime subject to execution approval, exact 13-file output layout, decoder presentation ordering, target-slot aggregation, deny-by-default child-inherited network boundary, and policy-supplied retention inputs. It explicitly stops on any new architecture need.
- Regression check: plan still prohibits production implementation, real-archive execution, provider/cloud use, and later gates; current spec remains review-only.
- Evidence: static document/lane review only; runtime `NOT_OBSERVED`.
- Outcome: `PASS_WITH_REVISIONS`.

## Cycle 2 — completeness, dependency ordering, and task granularity

- Builder: checked T00–T11 dependency order, exact future ownership paths, stage boundaries, bounded tasks, and checkpoint commits.
- Critic: required one-owner artifact mapping, no ad hoc sidecars, explicit discovery-before-processing sequencing, and a direct preflight decision table.
- Disposition: accepted. Added exact artifact-owner mapping, atomic temporary-path rule, explicit preflight decision table, and per-task RED/GREEN/REFACTOR checks.
- Regression check: no new persisted artifact or shared write ownership was introduced; schemas/fixtures remain test/source-owned.
- Evidence: lane memos and specification matrix; no runtime claim.
- Outcome: `PASS_WITH_REVISIONS`.

## Cycle 3 — TDD, test, fixture, schema, and verifier completeness

- Builder: checked every behavior-changing task for focused RED, smallest GREEN, regression, schema/fixture paths, and final verifier commands.
- Critic: tdd-fixtures lane required stable temporal fixtures, fake decoder/clock/embedding/filesystem/policy/egress seams, failure injection, target conservation, no-egress sentinels, and exact 13-artifact validation.
- Disposition: accepted. Added the stable fixture/oracle catalog, tiny media-backed smoke requirement, schema/FK/unknown-field checks, synthetic-only verifier commands, secret/prohibited-artifact checks, and target-conservation expectations.
- Regression check: no fixture is real archive media and no verifier command is described as runtime quality validation.
- Evidence: static plan and lane memo; runtime behavior `NOT_OBSERVED`.
- Outcome: `PASS_WITH_REVISIONS`.

## Cycle 4 — temporal, VFR, determinism, and repeatability correctness

- Builder: checked exact half-second rational schedule, four-second half-open windows, presentation-order selection, boundary behavior, duplicate handling, total ranking tuple, and replay projection.
- Critic: temporal-ranking lane required the authority and aggregation choice to be single-valued, with no silent PTS repair or FPS-derived frame identity.
- Disposition: accepted. Frozen decoder/presentation order and target-slot aggregation; retained unique-frame occupancy only as a diagnostic; required raw PTS, derived rational/tick mapping, target disposition, and complete identity-bearing replay comparison.
- Regression check: incomplete final windows remain omitted by v1.1 default; no historical retain-tail wording is reintroduced; semantic timestamps cannot authorize cuts.
- Evidence: static contract/lane review; FFmpeg/model numerical behavior `NOT_OBSERVED`.
- Outcome: `PASS_WITH_REVISIONS`.

## Cycle 5 — security, policy, provenance, failure, and rollback

- Builder: checked discovery versus processing authorization, stage-boundary revalidation, secret redaction, no-egress, retention, tombstones, invalidation closure, retry, and rollback.
- Critic: policy-security lane identified P1–P10 obligations and six residual execution-policy inputs.
- Disposition: accepted. Added fail-closed policy sequencing, child-inherited network boundary, attempted/transmitted byte distinction, policy-supplied retention, tombstone privacy, dependency-closure digest, idempotent rollback, and status/exit precedence matrix.
- Regression check: source media remains immutable; no cloud fallback, provider dispatch, source deletion, vector/index sidecar, or secret-bearing diagnostic is authorized.
- Evidence: static lane review; future enforcement remains `NOT_OBSERVED`.
- Outcome: `PASS_WITH_REVISIONS`.

## Cycle 6 — implementability, context efficiency, integration, and final polish

- Builder: checked whether a fresh implementation agent can follow the plan without reopening architecture, and whether task scope, file ownership, commands, acceptance, stop conditions, and handoff are concise but executable.
- Critic: cli-verifier lane confirmed bounded CLI/repeatability/verifier planning; remaining concern was avoiding false readiness claims from the current workspace verifier.
- Disposition: accepted. The plan states the planned runtime, exact paths, task order, command matrix, static-versus-runtime evidence boundary, checkpoint commits, final approval boundary, and explicit stop/rollback conditions.
- Regression check: fresh red-team review is still required after this integrated state; no readiness verdict is issued before it.
- Evidence: lane handoffs and static plan inspection; no runtime validation.
- Outcome: `PASS_PENDING_FRESH_RED_TEAM` at the six-cycle boundary; the first fresh red-team then found material issues, which triggered a focused remediation revision of the canonical plan.

## Cumulative result

All six mandatory cycles were completed; no early PASS terminated the process. The integrated plan is ready for a fresh independent red-team lane. Final readiness remains conditional on that lane, verification-before-completion-equivalent checks, and the end synchronization gate.

## Post-red-team remediation

The first fresh red-team (`docs/agent-runs/run-20260912-gate0-plan/lanes/final-red-team.md`, Luna Medium, memo commit `89d3a8dfa7cc1574a8ac8edcfcd2e21390e0acef`) returned `NEEDS_WORK` with two critical and eight high/medium findings. The main agent accepted all justified findings and revised the canonical plan to add: v1.1-over-12-file authority precedence; explicit target-slot aggregation interpretation/versioning; Python 3.11.9 and `config/gate0/default.json` control/digest contract; exact rational comparison and mapping fields; selected-stream/equal-PTS/B-frame rules; float64/fixed-order numeric determinism; representation vector-digest ownership in `run_manifest.json`; `bwrap --unshare-net --die-with-parent` launch attestation; exact retention/tombstone/rollback event fields; and an exhaustive task-to-test ownership matrix. This remediation is not runtime validation and requires a second fresh red-team review.
The second fresh red-team (`final-red-team-2`, memo commit `cc3880422b53e8c0d119f014470e514adf65bb39`) closed F-01, F-02, F-05, F-06, F-08, and F-09 but correctly kept F-03/F-04 open and F-07/F-10 partial. The main agent accepted those residual findings and made a second focused revision: one exact control/lock path and digest contract, an origin-subtracted rational selection formula with required mapping reference and nonzero-origin oracle, required vector-digest semantics owned by `run_manifest.json`, and an internally authoritative task-to-test matrix with exact RED/GREEN/verifier commands. A third fresh red-team is required before any readiness verdict.

The third fresh red-team (`final-red-team-3`, memo commit `0eaa97ab88915f3a98d9d1c75205f8e702a65a43`) found the remaining document/command inconsistencies: T00 still named `profile.yaml`, the specification retained a generic `config.json` reference, origin mapping lacked one literal canonical field/formula contract, vector digest byte scope and nested field shape were not fixed, and a stale generic `test_config.py` command contradicted the matrix. The main agent accepted these findings and made a third focused revision: exact `config/gate0/default.json` plus `requirements/gate0.lock`, exact runtime/lock fields, exact reduced-rational origin-subtracted predicate, required mapping exception, exact vector digest encoding/join, and removal of the stale command with explicit matrix acceptance expectations. A fourth fresh red-team is required before readiness.

The fourth fresh red-team (`final-red-team-4`, memo commit `5ccc3773663d6e07c195ee9893ba6aadaa8b7d22`) found a second-policy-path ambiguity and a mixed-domain later-window endpoint predicate, plus an imprecise T11 command. The main agent accepted these findings and made a fourth focused revision: the policy object is nested in the sole `config/gate0/default.json` control input with decisions in `policy_decisions.jsonl`; the sampling predicate now subtracts the window start and compares the relative value strictly to four seconds; and T11 has one exact full verification command. The lane wrote its memo on canonical main instead of an isolated branch; that process exception is preserved, no production changes were present, and its findings were independently dispositioned. A fifth fresh red-team is required before readiness.

The fifth fresh red-team (`final-red-team-5`, memo commit `0f12e7a0f5708fed8a4eab24585510b89731578c`) returned `READY for implementation execution review`. It confirmed the sole control/policy arrangement, relative `<4` timing domain, two-window nonzero-origin oracle, vector digest encoding/join, exact T11 verification command, task matrix authority, bounded Gate-0 scope, and `NOT_OBSERVED` runtime boundary. This verdict authorizes only a separate execution-review handoff, never implementation or production execution.
