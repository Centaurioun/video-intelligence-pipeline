# Gate-2 Reliability and Scale Survey

**Portfolio:** `remaining-work-portfolio-v1`
**Goal:** `codex-remaining-work-survey-v1`
**Lane:** `gate2`
**Base/head inspected:** `72c71b7474968fa2dc88ecf9145489226a4cc986` (read-only survey; no commit)
**Disposition:** `SURVEY_COMPLETE_WITH_SOURCE_GAPS`

## Question

What does current repository evidence establish about Gate-2 reliability/scale readiness, measured workload evidence, justified mechanisms, constraints, remaining work, dependencies, and parallelism?

## Inspected refs and files

- `docs/INDEX.md` — source hierarchy and experimental evidence pointers.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` — current execution epoch, authority limits, FVS and real-preview state.
- `docs/audits/2026-09-13-portfolio-state-reconciliation-after-gate2-m3.md` — Gate-2 closeout reconciliation and exact historical controller/candidate identities.
- `docs/audits/ASTRA_ARCHITECTURE_DECISION_PACKAGE.md` — Gate definitions and scale-promotion conditions (§§5, 15, 19, 21).
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-real-media-and-320k-scale-reconciliation.md` — bounded real-media smoke and synthetic exact-search scale measurements.
- `docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md` — current synthetic FVS evidence and explicit Gate-2 non-claims.
- `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md`, `docs/portfolio/portfolio-v1/resource-policy-v4.yaml`, `docs/superpowers/specs/2026-09-23-execution-portfolio-orchestration-design.md` — current process/resource policy and provisional remaining capability blocks.

The reconciliation names `docs/gates/gate2/COORDINATOR_STATE.md`, `docs/gates/gate2/receipts/m3-synthetic-ready-receipt.md`, `docs/gates/gate2/receipts/m3-closeout-state-reconciliation.md`, and `docs/agent-runs/run-20260913-gate2-exec/ledger.md` as its Gate-local evidence sources. Those paths are absent from this inspected checkout (`rg --files docs/gates/gate2 docs/agent-runs/run-20260913-gate2-exec` returned no files), so this survey does not claim direct reinspection or rerun of that evidence.

## VERIFIED

**Fact — historical synthetic maturity:** the independent reconciliation records Gate 2 advancing `M1_CONTRACTED` to `M3_SYNTHETIC_READY`; certified candidate `88bff2e1be00bf3717a48c00a3529cabce3d16b5`; controller closeout `2ff37268d032af7287fc1f685e0e76f5b7654d2d`. It records M2 checks 9/9 and M3 checks 8/8 true, based on Gate-local evidence, not a rerun by the reconciliation. Evidence is matched here to that reconciliation. This proves synthetic readiness only.

**Fact — Gate-2 answer remains open:** reliability/scale deficit is recorded `NOT_OBSERVED`; justified mechanism `NONE` (nine mechanism rows, zero adopted); M4 `NOT AUTHORIZED / NOT READY`; frontier `PARKED_UPSTREAM_DEPENDENCY`. The reconciliation says hardening items `C-1`…`C-10` were nonblocking and unexecuted. No Gate-2 real workload was run.

**Fact — architecture threshold:** Gate 2 asks whether an accepted workflow needs scale/resume infrastructure and requires a measured capacity target and fault cases. A durable queue/event projection or other infrastructure is warranted only after a predeclared workload/fault test demonstrates the simple run misses capacity, restart, change-detection, or recovery targets. Vector persistence, leases, backoff, Drive materialization, proxy lifecycle, and cache controls are conditional mechanisms, not defaults (`ASTRA_ARCHITECTURE_DECISION_PACKAGE.md` §§5, 19).

**Fact — adjacent workload measurements, not Gate-2 reliability proof:** the isolated persistent-index experiment reports a one-file real-media index of 59 rows in 51.30 s and seven-query process times 3.07/2.58/2.57 s; its separate synthetic 320,000-row exact-search benchmark is in the same reconciliation. This is experimental evidence on a branch, not Gate-2 execution, archive reliability, or end-to-end capacity evidence. The file explicitly says it has no Gate effect and retains measurement qualifications.

**Fact — newer synthetic integration does not close the question:** the FVS reconciliation records test results and a complete synthetic/local chain, but explicitly leaves archive-scale reliability `NOT_OBSERVED`; Gate 1 and Gate 2 are not prerequisites for that slice. Later local-real preview evidence in the current handoff likewise prohibits archive-scale readiness claims.

**Fact — execution/resource constraints:** current process policy favors milestone work on isolated execution branches, rolling-frontier scheduling, and no automatic canonical-main integration. Heavy local and FFmpeg/model-heavy execution concurrency remains at most one absent new accepted measurement/authority (`01_CURRENT_STATE_AND_HANDOFF.md`; resource-policy v4). Existing repository guidance prohibits protected/archive media, provider/cloud activity, model acquisition, production export, and Gate promotion without separate authorization. Synthetic fixtures and explicitly authorized developer-local sources are distinct scopes.

## PENDING / NOT_OBSERVED

- Current Gate-2 controller ref/state/receipt/ledger contents are not present at the named paths in this checkout; the latest directly surfaced Gate-2 reconciliation is dated 2026-09-13. Current Gate-2 branch/ref liveness and any subsequent Gate-2-specific work are `NOT_OBSERVED` here.
- No current accepted end-to-end workload, predeclared capacity target, representative corpus size/profile, throughput/SLO, restart/fault matrix, change-detection target, recovery objective, or measured deficit is present in the inspected current handoff/FVS records.
- The exact provenance and detailed setup/controls for the 320k benchmark are not expanded in the canonical reconciliation; it points to the branch-local evidence ledger on an experimental branch. Treat headline timing as historical reported measurement, not an independently reproduced number.
- No evidence establishes archive-wide indexing reliability, resume/restart correctness under interruption, incremental update behavior, sustained resource contention, or a need for queue/event projection, leases, backoff, proxy lifecycle, Drive materialization, ANN/vector service, or cache policy.
- No current durable Problem Catalog record for Gate-2 C-1…C-10 or a Gate-2 runtime defect was found in the inspected current paths. This is not evidence that none exists elsewhere.
- Whether the prior hardening list remains useful under current execution-first process policy is unresolved; old certification-centric sequencing must not be presumed current.

## Stale or superseded evidence

- The 2026-09-13 Gate-2 closeout is authoritative evidence for its exact historical controller/candidate heads, but its controller SHA is not demonstrated to be the current live ref in this checkout. The 2026-09-24 current-state overlay says ordinary work now follows Execution Portfolio policy; old four-Gate orchestration procedures do not define the current default process.
- Older project handoff sections that call four-Gate topology the active day-to-day frontier are superseded by the handoff's 2026-09-24 Execution Portfolio overlay and 2026-09-21 FVS/global-frontier overlay. Gate maturity/evidence remains historical evidence; process topology changed.
- Persistent-index experiment branch results are not promoted to Gate-2 acceptance and do not establish reliability needs. FVS and bounded real-preview results are also not scale evidence.

## Remaining work, shared contracts, dependencies, parallelism

**Inference — minimum evidence-first Gate-2 continuation:** define an owner-authorized, bounded workload and explicit capacity/recovery/fault acceptance targets for an already accepted workflow; establish baseline results on the simple run path; inject representative failures/restarts and change cases; compare measured results with targets; only then select, implement, and verify the smallest justified mechanism. Preserve provenance, immutable source media, typed time domains, and assertion-level evidence classes. Do not turn synthetic scale numbers into real archive claims.

**Inference — dependencies:** Gate-2 mechanisms depend on a concrete accepted workflow and workload contract, not merely on Gate-2 synthetic maturity. The current synthetic FVS is a candidate workflow surface, but its local-real/model and archive constraints mean it does not itself constitute the authorized Gate-2 workload. Gate 1 is not stated as a prerequisite by the 2026-09-21 FVS reconciliation; avoid adding a serial Gate-1 dependency without a contract that requires it. A Gate-2 real/representative workload requires its own authorization and evidence boundary.

**Recommendation — shared contracts:** retain current identity/revision, run/attempt/artifact provenance, typed temporal domains, source immutability, and evidence-class contracts. Any reliability extension should specify which existing artifacts remain authoritative versus rebuildable projection, and define restart/idempotency/change-detection semantics before parallel implementation. No shared-contract change is evidenced as currently necessary.

**Recommendation — parallelism/candidate Goal:** a survey/design packet and workload-contract/fixture design can proceed as bounded planning work; once accepted, independent fault scenarios and instrumentation may be split by exclusive paths. Baseline/fault workload execution and FFmpeg/model-heavy operations should be serialized under the current max-one heavy-resource policy. Do not run multiple overlapping writers on a shared scheduler/index lifecycle. No production/real-archive Goal should be inferred from this survey.

Provisional capability block correspondence: mostly **Block F — Reliability/scale/restart** from the 2026-09-23 Execution Portfolio design, with dependency input from **Block B — Semantic core productization** or an explicitly selected accepted workflow. The block names are provisional; actual code dependencies and workload authority must be inspected before DAG assignment.

## Open Problems

- No Gate-2-specific open Problem ID was observable in the inspected current checkout. Historical unexecuted items `C-1`…`C-10` are labels from the Gate-2 closeout, not verified current Problem Catalog IDs or automatically open blockers.

## Follow-up questions

1. What exact workflow and source/corpus are authorized as Gate-2 workload, and is it synthetic-only, bounded developer-local, or something else?
2. What owner-approved throughput, latency, restart/recovery, and change-detection targets define failure of the simple run path?
3. Is the historical Gate-2 controller branch/ref still intended as a continuation source, or should the new Goal derive its baseline from current integrated FVS/local-semantic code?
4. Which historical C-1…C-10 items, if any, map to live Problems or current implementation gaps?
5. What fault scenarios and measurement repetitions are sufficient for a defensible mechanism decision while respecting the one-heavy-execution-at-a-time constraint?

## Fact / inference / recommendation boundary

Sections labeled **VERIFIED** state source claims with their evidence qualification; **PENDING / NOT_OBSERVED** states unavailable observations; remaining-work statements explicitly label inference or recommendation. No claim of fresh Gate-2 test execution, current Gate-2 ref verification, archive-scale readiness, or Gate promotion is made.
