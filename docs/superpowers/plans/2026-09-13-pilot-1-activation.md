# Pilot 1 Activation Plan — Two-Controller Orchestration Experiment

**Status:** PLANNING ONLY — execution is not authorized by this file.  
**Planning branch:** `planning/superpowers-orchestration-v2`  
**Tentative execution label:** Issue #15 (naming only; no tracker Issue is assumed)  
**Fresh canonical anchor observed before planning:** `main@57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`  
**Prior planning tip inspected:** `origin/planning/superpowers-orchestration-v2@5e7be58300dd6754382b1c4644c4d86e6ac3e682`

## 1. Decision and boundary

The current evidence confirms `GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE` and `M3_SYNTHETIC_READY`. This is synthetic readiness only. Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` child-boundary execution, real archive outcomes, model feasibility, provider behavior, archive-scale performance, and safe host concurrency remain `NOT_OBSERVED`.

No genuine architecture or contract ambiguity was found. The existing hierarchical continuous-parallelism design is sufficiently specified for a bounded two-controller experiment. This plan does not authorize real/protected archive execution, model downloads, provider/cloud calls, external egress, real-media editing/render/export, Gate 1–3 execution, production promotion, or destructive cleanup. If a required step would cross one of those boundaries, stop with `AUTHORIZATION_BOUNDARY_BLOCKED`.

Pilot 1 measures orchestration, not product capability: accepted-milestone wall-clock time and correctness under exactly two top-level controllers, rolling-frontier scheduling, immutable bindings, exclusive writers, deferred portfolio integration, and bounded certification.

## 2. Activation prerequisites

At a future explicit activation, the main agent must freshly fetch and synchronize `main`/`origin/main`, reread the four current handoff documents, verify the current Gate-0 disposition, and record a new run ID. The planning branch and this plan are not an execution base promise.

The run is permitted only if:

- the fresh state still independently supports `M3_SYNTHETIC_READY`;
- the user has explicitly activated Pilot 1;
- the requested scope remains local/synthetic and provider-neutral;
- no shared contract has changed since this plan without a new binding;
- the bootstrap backup and freeze checks pass.

## 3. What Pilot 1 measures

Record separately for each controller and for the portfolio:

`controller_start/end`, `milestone_elapsed`, `parallel_elapsed_to_both_milestones`, `portfolio_integration_elapsed`, `certification_elapsed`, `accepted_end_to_end_elapsed`, `single-controller comparator`, `useful-child count`, `ready-frontier utilization`, `heavy-local-process contention`, `integration backlog high-water`, `stale-base/revalidation count`, `semantic conflict count`, `rejected/parked candidate count`, `manual interventions`, `rework time`, and `recovery time after an injected interruption`.

The primary outcome is accepted, certified portfolio output per unit wall-clock time. Visible child count, raw commits, and concurrent prompts are not outcomes. Functional correctness, evidence completeness, authorization compliance, and recoverability are co-primary guardrails.

## 4. Bootstrap, freeze, and recovery

Create `docs/portfolio-runs/<run_id>/` with `manifest.md`, `integration-ledger.md`, `shared-contract-registry.md`, `recovery.md`, and controller subdirectories. Record current local/remote state, pre-existing dirty/untracked paths, tool versions, and the exact user authorization.

Set `PILOT_BASE_SHA` to the freshly synchronized canonical `main` SHA. Create a non-moving `freeze/pre-pilot-<run_id>-<shortsha>` tag, an off-repo `git bundle --all`, and a SHA-256 record in `backup-manifest.md`; verify the bundle. Preserve all pre-existing recovery refs/worktrees. Do not clean or delete anything.

Recovery is deterministic: stop new dispatch, persist the latest controller/portfolio checkpoints, close or mark inactive children, record the last verified candidate SHAs, recreate worktrees from the frozen SHA or exact candidate commit, and resume only after dependency and contract bindings are revalidated. A host/process loss is measured as recovery latency; it is not permission to widen scope.

## 5. Immutable shared-contract bindings

Before dispatch, the portfolio manifest freezes exact SHAs for canonical contracts, packet schema, evidence classes, typed time domains, policy/authorization envelopes, identity/revision/artifact records, verifier configuration, and any shared fixtures. The registry gives each contract one owner and one `contract_id@epoch/SHA`; consumers are read-only.

If a contract must change: persist a change request, pause only the affected dependency cone, continue unrelated work, obtain explicit approval, create a new epoch, and rebind/retest affected packets. Never silently advance a shared contract in-run. Missing or ambiguous bindings are stale, not safe.

## 6. Exactly two controller ownership cones

Pilot 1 starts exactly two top-level controllers, both based on `PILOT_BASE_SHA`:

**Controller A — Gate-0 synthetic readiness/evidence cone.** Owns only the explicitly authorized local/synthetic Gate-0 readiness packet set and its task-local ledgers, fixtures, tests, receipts, and candidate branch. It may not execute a real archive, download a model, call a provider, or alter shared contracts.

**Controller B — orchestration/verification cone.** Owns only the disjoint process-contract, packet/ledger/verifier, synthetic recovery/measurement, and documentation surfaces assigned in the portfolio manifest. It may not rewrite Controller A's implementation/tests, claim Gate-0 outcome evidence, or promote any product/runtime architecture.

The manifest must list exact `write_paths`, `dependency_paths`, shared read-only paths, resource leases, and maturity/authorization targets for each. Overlap is a pre-dispatch blocker. No controller writes canonical `main`; no controller writes the other controller's cone.

The activation packet set must include an authorization matrix with rows for archive/media access, model/runtime access, network/provider access, Gate 1–3 activity, production promotion, destructive operations, shared-contract edits, and canonical-main writes. Each row records `AUTHORIZED`, `PLANNING_ONLY`, `FORBIDDEN`, or `OUTCOME_GATED`, the approving authority path, evidence required, owner, and stop action. A packet cannot inherit authorization from a role label.

## 7. Packet structure and READY semantics

Every packet is a durable Markdown record with closed metadata: packet ID, objective/non-objectives, gate, controller, maturity from/target, design and plan state, authorization state, outcome gate, critical-path/resource class, authority paths, hard/soft dependencies, exact shared-contract bindings, exclusive write paths, dependency paths, resource lease, Superpowers routing, RED expectation and command, GREEN/regression commands, review scope, forbidden side effects, evidence paths, handoff format, and terminal stop verdicts.

`READY` means all hard dependencies are terminal at the required state, every shared binding resolves to the frozen SHA, exclusive write paths are available, required RED evidence exists for behavior changes (or the packet explicitly records baseline-GREEN characterization), resource and authorization leases are available, and the exact base SHA is recorded. Path disjointness alone never makes a packet READY. A packet with missing/ambiguous dependencies is `BLOCKED`.

## 8. Concurrency characterization before heavy parallelism

Run a bounded local/synthetic canary before filling the heavy frontier: one controller with a small child budget, then the two-controller pair with the same synthetic workload. Measure child-thread capacity, candidate-writer throughput, pytest/FFmpeg contention where applicable to synthetic fixtures, Git/worktree contention, scheduler/integration backlog, stale/rework rate, and recovery behavior. Do not increase limits merely because a quota exists. Heavy-local slots are separately budgeted from cognitive child slots.

Stop characterization if forbidden egress, unexpected archive/media access, host instability, resource exhaustion, or unexplained correctness drift appears. Use observed useful throughput and guardrails to choose a conservative global budget; do not manufacture work to keep either controller busy.

## 9. Rolling-frontier controller loop

Each controller repeatedly consumes verified handoffs, persists/dispositions/closes completed children, integrates only dependency-safe candidates into its own branch, recomputes the DAG, and dispatches newly READY useful packets. Older unrelated work may continue. Barriers exist only for real dependencies, frozen shared contracts, canonical integration, or certification. Child handoffs include exact base SHA, candidate SHA, write/dependency paths, contract bindings, tests, maturity, authorization blockers, and durable memo path.

## 10. Stale-base and shared-change handling

For candidate base `B` and current canonical/portfolio state `M`, compare changed paths in `B..M` with the candidate's write paths, dependency paths, and consumed contracts. No relevant intersection permits normal verification; any intersection yields `STALE_REVALIDATION_REQUIRED`; ambiguous declarations fail safe. Rebase/retest or respawn the affected packet only. Never silently merge semantic conflicts or use a newer base without recording a new immutable binding.

## 11. Deferred portfolio integration

After both controllers publish bounded terminal milestones, create an isolated `portfolio/integration/<run_id>` branch from `PILOT_BASE_SHA`. Intake verifies exact candidate reachability, receipts, packet sets, base, paths, contracts, tests, and forbidden-side-effect checks. Analyze path, semantic, shared-contract, identity, schema, timing, and policy conflicts before applying candidates.

Integrate only exact immutable candidate commits in deterministic order (shared owner, then critical-path, then lexical controller ID). Run focused checks after each candidate; a clean Git merge is not acceptance. Semantic conflict or undeclared overlap is `INTAKE_NEEDS_REVALIDATION`, not an improvised merge. Controllers remain unchanged and canonical `main` remains untouched.

## 12. Whole-state certification and bounded remediation

Freeze one integration SHA and run exactly three independent review-only certification lanes in parallel: (A) authority/spec/packet compliance; (B) cross-controller semantic compatibility and shared contracts; (C) tests/security/process integrity, including no forbidden side effects and durable handoffs. All inspect the same immutable SHA and write only unique memos.

Union justified blockers once. Allow at most one bounded remediation generation and one fresh recertification generation. If blockers remain, disposition `PILOT_1_NEEDS_WORK`; do not enter an unbounded loop. If all certifiers pass with only non-blocking comments, record `CERTIFIED_CANDIDATE_SHA` as the substantive certified integration SHA.

## 13. Closeout identities and evidence classes

`CERTIFIED_CANDIDATE_SHA` is the exact integration commit on which substantive whole-state checks/certification ran. `CLOSEOUT_HEAD_SHA` is a later bookkeeping/evidence head, if any; it must not be relabeled as the certification SHA. `REMOTE_DURABILITY` is an independently observed remote ref/SHA after non-force push and fetch/compare; it is not implied by a local commit.

Classify every result assertion-level: `MEASURED` only for commands/observations run in this Pilot 1; `MATCHED` for faithfully reproduced committed evidence not rerun; `NOT_OBSERVED` for unavailable real host/corpus/provider/scale facts; retain `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, and `EDITORIAL_INFERENCE` only when applicable. Do not turn M3 synthetic readiness into real-corpus evidence.

## 14. Success, failure, and stop criteria

**Success:** both authorized controller milestones are accepted; no undeclared writer overlap or unresolved contract conflict; integration and all three certifiers pass; no forbidden side effect occurs; recovery/checkpoint evidence is complete; measured accepted-milestone throughput is no worse than the single-controller comparator or the result explains the trade-off; all closeout identities and remote durability are independently verified.

**Failure/stop:** any authorization violation, network/provider/model attempt, real/protected media access, destructive action, missing immutable binding, undeclared overlap, semantic conflict, stale-base ambiguity, unrecoverable ledger gap, security/verifier failure, host/resource exhaustion, or certification blocker beyond the bounded remediation budget. Record `BLOCKED`/`NEEDS_WORK` with evidence and preserve all artifacts.

## 15. Expansion decision

Expand to three controllers only if two-controller accepted throughput improves materially with bounded stale/rework/conflict/recovery cost and no guardrail failure. Expand to four only after a measured three-controller run shows additional accepted throughput without portfolio integration becoming the dominant bottleneck. Otherwise keep two or roll back to one. This is a measured disposition, not a quota or architectural commitment.
