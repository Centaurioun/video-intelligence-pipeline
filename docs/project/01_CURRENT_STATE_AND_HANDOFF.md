# Video Intelligence Pipeline — Current State & Handoff

**Document role:** canonical repository-level mutable handoff for fresh ChatGPT/Codex sessions  
**Update ownership:** independent post-run reconciliation agent; see `STATE_MAINTENANCE_PROTOCOL.md`  
**Last reconciled:** 2026-09-13  
**Canonical anchor before this reconciliation refresh:** `main@2a0ad6f8d7fa3f88921ae1cd18119a282aac1ff5`  
**Issue-16 evidence branch:** `issue16/pilot1-concurrency-closure@c3e56e8741927798ca3cbf00d18a68f81ba71930`  
**Detailed reconciliation:** `docs/audits/2026-09-13-post-issue16-pilot1-reconciliation.md`  
**Technical authority:** explicit current user authorization and verified repository evidence override this summary.

---

## 1. Current Project State

Gate-0 T00–T11 local/synthetic implementation remains:

`GATE0_T00_T11_SYNTHETIC_IMPLEMENTATION_COMPLETE`

Gate-0 implementation maturity remains:

`M3_SYNTHETIC_READY`

This is synthetic implementation readiness only. Real Gate-0 archive/corpus outcome evidence, local semantic-model feasibility, provider behavior, archive-scale performance, and actual required process-boundary execution remain unestablished.

The bounded two-controller orchestration experiment and its reproducibility continuation are now terminally reconciled as:

`PILOT_1_COMPLETE`

Current measured topology disposition:

`KEEP_2_CONTROLLERS`

Do **not** expand to three or four controllers from this evidence.

---

## 2. Issue #16 / Pilot-1 Certified Evidence

Independently verified repository evidence includes:

- `PILOT_BASE_SHA = 57fc65311d2cdf96a1f4b78b9a97c52d31a0c752`;
- `CONTINUATION_BASE_SHA = da0eaa57e453a953bfdc2353288b1f032f875ba6`;
- corrected Controller-B candidate and `CERTIFICATION_TARGET_SHA = a833667d4a541849bd4fad6be027281d21632bd3`;
- `CERTIFIED_CANDIDATE_SHA = a833667d4a541849bd4fad6be027281d21632bd3`;
- `CLOSEOUT_HEAD_SHA = f7dc1ad45a75f586aa940a8c7736c63664a4a4f6`;
- later remote evidence/bookkeeping head `origin/issue16/pilot1-concurrency-closure@c3e56e8741927798ca3cbf00d18a68f81ba71930`;
- fresh recertifier A: PASS;
- fresh recertifier B: PASS;
- fresh recertifier C: PASS.

The committed checked-in Controller-B fixture itself now reproducibly emits:

- exactly six unique useful children: `A-B-01`, `A-B-02`, `A-B-03`, `B-B-01`, `B-B-02`, `B-B-03`;
- completed terminal statuses with no duplicate or missing IDs;
- explicit monotonic `start_ns` / `end_ns` intervals;
- interval-derived `overlap_observed=true` and overlap pairs;
- deterministic `synthetic_checkpoint_restore` recovery evidence;
- structured non-zero fail-closed output for worker, barrier, and duplicate-accounting failures.

Focused pytest execution remained `NOT_OBSERVED` in certification worktrees where pytest was unavailable. Direct fixture execution, failure-mode probes, `py_compile`, and static diff checks passed. No package installation or network access was used to convert that environment limitation into a false PASS.

---

## 3. Orchestration Disposition

Pilot 1 validates the bounded two-controller orchestration approach sufficiently for current project use:

`KEEP_2_CONTROLLERS`

This is an orchestration/process result, not product-capability evidence. It does not establish real retrieval quality, archive-scale throughput, model feasibility, provider behavior, or real-media safety.

The current orchestration architecture in `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` remains valid. No redesign is required, but the measured evidence does not justify the optional three-controller expansion path yet.

Do not manufacture another topology experiment merely to increase agent count.

---

## 4. Immediate Next Action

The next meaningful project step is **planning only** for activation/readiness of the frozen Gate-0 real diagnostic-retrieval experiment.

Governing contract:

`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`

The next planning task should use `superpowers:writing-plans` and produce a bounded execution/readiness plan plus an inactive Goal. It must not run real/protected media or download a model during planning.

The plan must bind the frozen Gate-0 contract and determine exact prerequisites for a future valid scored run, including at minimum:

1. owner-approved, already-local 60–120 minute evaluation corpus from at least three recording sessions and six source revisions, with provenance/policy evidence;
2. optional source-disjoint 10–15 minute development subset, never part of the evaluation denominator;
3. frozen 32 evaluation queries (24 positive + 8 plausible absent) and eight separate development queries in the editor's actual language;
4. two independent human labelers, adjudication, and blinded top-ten union review;
5. one offline local text-to-image embedding arm with frozen model/weights/processor/runtime/precision/preprocessing/window profile/configuration digest;
6. deterministic 4-second half-open windows and declared 2 FPS target sampling using decoded PTS/time-base evidence rather than nominal-FPS frame inference;
7. transparent metadata-floor baseline exactly as contracted;
8. the required Gate-0 artifact set, repeatability requirements, resource budgets, validity rules, and frozen diagnostic thresholds;
9. explicit prerequisite handling for local model availability/license/smoke feasibility and actual host process-boundary availability;
10. explicit user authorization gates for corpus/policy and any model download or media execution that is not already authorized.

Missing corpus authority, missing model/runtime prerequisites, absent human-labeling capacity, or unavailable process/sandbox prerequisites must be reported as `BLOCKED_PREREQUISITE`, not converted into negative retrieval evidence.

The Pilot-1 two-controller result must not become a dependency of the scored Gate-0 retrieval claim. The Gate-0 experiment contract explicitly remains a deterministic local diagnostic and prohibits unnecessary orchestration/infrastructure dependencies inside the experiment.

---

## 5. Current Authorization Boundary

Current state does **not** authorize:

- real/protected archive/media execution;
- model downloads;
- provider/cloud calls;
- external product/runtime network egress;
- a scored Gate-0 real-corpus run;
- Gate 1–3 execution;
- real-media editing/render/export;
- production promotion;
- destructive cleanup;
- three- or four-controller expansion;
- canonical-main integration of Pilot evidence branches.

A planning-only Gate-0 activation/readiness task may inspect repository contracts and current local/repository evidence, but it must prepare rather than silently grant the missing execution authorizations.

---

## 6. Important `NOT_OBSERVED` Facts

Still `NOT_OBSERVED` or not experimentally established:

- actual required Linux `/usr/bin/bwrap` + `/usr/bin/python3.11` child process-boundary execution;
- real Gate-0 archive/corpus outcome;
- local semantic-model feasibility on the intended hardware/runtime;
- provider/cloud behavior;
- representative heavy local-process contention;
- archive-scale performance;
- production integration behavior;
- three-controller accepted-throughput benefit;
- four-controller accepted-throughput benefit.

Do not infer these from synthetic Gate-0 readiness or Pilot-1 completion.

---

## 7. Closeout / Evidence Semantics

Keep distinct:

- `CERTIFIED_CANDIDATE_SHA` — substantive candidate on which required certification passed;
- `CLOSEOUT_HEAD_SHA` — later bookkeeping/evidence head;
- `REMOTE_DURABILITY` — independently observed remote ref/SHA.

For Issue #16, substantive certification ran at `a833667d4a541849bd4fad6be027281d21632bd3`; later remote evidence reaches `c3e56e8741927798ca3cbf00d18a68f81ba71930`.

---

## 8. Fresh-Session Rule

A fresh agent should:

1. read `AGENTS.md`;
2. read `docs/INDEX.md`;
3. read `docs/project/00_PROJECT_CHARTER.md`;
4. read this file;
5. read `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
6. read `docs/project/STATE_MAINTENANCE_PROTOCOL.md`;
7. read `docs/audits/2026-09-13-post-issue16-pilot1-reconciliation.md`;
8. inspect Issue #16 disposition and fresh recertifier memos on `issue16/pilot1-concurrency-closure` when relevant;
9. read `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md` before planning the next experiment;
10. verify all mutable/current claims against GitHub/repository state before acting.

ChatGPT Project-uploaded files remain bootstrap/orientation copies only.
