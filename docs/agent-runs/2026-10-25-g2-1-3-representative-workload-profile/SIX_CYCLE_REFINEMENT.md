# G2.1.3 — Six-Cycle Iterative Refinement Record

**Run ID:** `2026-10-25-g2-1-3-representative-workload-profile`
**Baseline:** `eaa90f3b984bae84f97f0cb229521378b24b7717`
**Status:** `REFINEMENT_RECORDED` — each cycle records what the previous draft got wrong and what changed as a result.
**Not a promotion:** this record documents design iteration only; no cycle produced or accepted a measurement.

The WBS's own Six-Cycle Refinement Record (`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md` §2) governs the portfolio design. This record applies the same six axes to the `G2.1.3` deliverable.

---

## Cycle 1 — Product scope

**Draft:** treat `G2.1.3` as a documentation task whose completion is "spec written", and close it once the profile catalogue existed.
**Refinement:** the WBS subitems separate *capture authentic facts* (1) from *specify workloads* (2) and *freeze metrics/identity* (3). Only 2–3 are documentation-satisfiable; 1 is an observation task owned by the Owner. Writing a specification cannot substitute for an observation.
**Result:** deliverable restructured around an evidence matrix that keeps `NOT_OBSERVED` load-bearing (profile spec §2), and the "closable now" verdict is subitem-scoped (profile spec §8). Parent `G2.1.3` recommended as `[ ]` + PARTIAL annotation, never `[x]`.

## Cycle 2 — Repository evidence

**Draft:** use the human run report (`gate2-reliability-execution-report.md` §3B) as the authoritative numeric source, since it is the narrative most reviewers read.
**Refinement:** digest-bound carriers disagree with that report (fixture `187.3550` vs `178.02525` ms; peak RSS `42,762,240` vs `42,532,864` B; confirmation peak RSS `42,352,640` vs `44,433,408` B). Carriers + `BUNDLE_MANIFEST.json` are the evidence; the report is a secondary rendering.
**Result:** every value in this packet is quoted from carriers or the manifest (`lanes/evidence-inventory.md` §1.1, `lanes/independent-verification.md`); R5 makes "report derives from carriers" a requirement; gap G-12 records the defect for a separate fix.

**Additional refinement:** checked code currency — `git diff --stat 4453430a9…HEAD -- src/gate2 schemas/gate2 tests/gate2` is empty, so the committed evidence is still code-current at this baseline. Without this check a "stale evidence" caveat would have been wrong in either direction.

## Cycle 3 — Dependencies and authorization

**Draft:** describe the real-archive workload profile (W1) as a "template to fill later", which let the document look complete while its central input was missing.
**Refinement:** W1 is a hard blocker, not a placeholder: no census artifact exists, and every candidate archive number in the repository is `EDITORIAL_INFERENCE` or derived arithmetic. Real-scope bounds cannot be "proposed" meaningfully without an origin.
**Result:** W1/W2 separated; `PROPOSED_UNFROZEN` bounds explicitly require an origin before freezing; the real-workload gate M3 lists the eight preconditions (inventory, source identity, host/storage, provenance, fresh `A`, v5 lease window, real-scope metric extension, written conventions); G2.2.2 kept `NOT_READY`; gap register encodes dependency order.

## Cycle 4 — Parallelism and ownership

**Draft:** one author would read every source sequentially, and the packet would be a single file.
**Refinement:** the evidence base splits cleanly into three read-only lanes (source contract, evidence inventory, requirements/authority) plus an independent verification lane and a template lane, with the Lead as sole integrator and no overlapping writes (AGENTS.md items 22–27; `dispatching-parallel-agents`).
**Result:** `lanes/source-implementation-audit.md`, `lanes/evidence-inventory.md`, `lanes/gate2-requirements-map.md`, `lanes/independent-verification.md` are independent artifacts; the spec consumes their load-bearing facts; the observation template is authored independently against a fixed field list; the PR remains documentation-only.

## Cycle 5 — Failure/safety

**Draft (twice revised):**
(a) include the pre-Astra pilot's n=1 real-media numbers as a "real workload baseline";
(b) propose a synthetic scale-up (jobs 20, 1 MB artifacts) as the "representative" workload;
(c) accept p95 latency as an acceptance metric.
**Refinements:** (a) the pilot is n=1 on a different code path and cannot support codec-variety or scaling claims — recorded as historical context only and as gap G-16; (b) the scale-up is still uniform random bytes at `concurrency=1` and is not representative — demoted to M2, conditional on an owner request, explicitly not required; (c) the contract has no percentile API and max-only bounds, so a p95 claim is unenforceable without a stated convention and a bound form that does not exist yet — kept as `PROPOSED_UNFROZEN` with a mandatory convention field and gap G-08.
**Result:** no invented statistics, no premature mechanism, no unenforceable acceptance criterion. Durability wording carries the `fsync`-vs-`F_FULLFSYNC` limit (G-06) instead of claiming crash safety.

## Cycle 6 — Execution simulation

**Simulated sequence:** an editor applies the recommended WBS annotation → G2.1.3 stays `[ ]` → Owner fills W1/W2 blocks → all real-scope bounds acquire origins → M3 checklist completes → G2.2.2 executes and produces real measurements → G2.1.3 subitem 1 becomes closable, and only then can subitems 2–3 be re-frozen against real scope.
**Findings from the simulation:**
1. Nothing in the chain requires this PR to be re-opened; the gap register is the durable handoff.
2. The smallest blocking action is an Owner input (W1 inventory + operator usage), not a repo change. This is stated as the smallest next READY task.
3. If the WBS annotation were applied while the PR is unmerged, the evidence pointer would dangle — so the recommendation is to apply it only after merge, citing the merge commit.
4. Re-running the frozen synthetic workload (M1) can be done at any time and would change **no** verdict: it is apparatus regression only, and a second synthetic point does not make the profile representative.
5. Failure mode to watch: an editor marking `G2.1.3` `[x]` because "the spec exists". The checkbox recommendation document names this explicitly as not recommended.

**Net effect of six cycles:** the packet moved from "documentation task that could close the box" to "evidence-classified specification that provably cannot close the box without Owner data, with the missing inputs made fillable". Three wrong drafts (pilot-as-baseline, scale-up-as-representative, p95-as-acceptance) were removed rather than hedged.
