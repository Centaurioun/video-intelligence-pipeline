# G2.1.3 — WBS Checkbox Recommendations

**Run ID:** `2026-10-25-g2-1-3-representative-workload-profile`
**Baseline:** `eaa90f3b984bae84f97f0cb229521378b24b7717`
**Status:** `RECOMMENDATION_ONLY` — this PR does **not** modify `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`.
**Not a promotion:** applying these strings records a partial/specification state; it does not accept Gate-2, assert representativeness, or authorize execution.

Why no WBS edit here: the WBS is the owner-approved design/authority tracker, and amending it is a separate tracked act (WBS:32 refines scheduling only and does not silently amend frozen contracts; WBS:339 forbids automatic checkmarks from PR existence or agent prose). This packet provides verified wording plus the evidence pointers a WBS editor needs.

---

## 1. Current text at this baseline (verbatim)

```
- [ ] **G2.1.3 — Representative workload profile [P]**
  - [ ] Capture expected archive counts, lengths, codec variety, storage, concurrency and operator usage.
  - [ ] Specify indexing, query, interruption, resume, repeatability, cache and failure workloads.
  - [ ] Freeze accepted metrics and workload identity without inventing representative production statistics.
```
(`docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:178-181`)

## 2. Recommended state after this packet

**Keep the parent unchecked.** Do not use `[~]`; the repository has no such glyph, and `[ ]` already covers "proposed/pending/blocked/partially implemented" (WBS:37).

Recommended replacement block (verbatim, ready to apply when a WBS-editing task is authorized):

```
- [ ] **G2.1.3 — Representative workload profile [P]** — PARTIAL (synthetic profile only): workload identity tuple, W0–W10 profile catalogue, metric/unit/acceptance contract, failure classification, reproducibility requirements and synthetic-case coverage map recorded in `docs/agent-runs/2026-10-25-g2-1-3-representative-workload-profile/` at `eaa90f3b984bae84f97f0cb229521378b24b7717`; real archive counts/lengths/codecs/storage/operator concurrency remain `NOT_OBSERVED` and require owner-provided inventory (`G2_1_3_GAP_REGISTER.md` G-01, G-02).
  - [ ] Capture expected archive counts, lengths, codec variety, storage, concurrency and operator usage. — `NOT_OBSERVED`; input form and closure evidence in `OBSERVATION_INPUT_TEMPLATE.md` (W1 block) and gap register G-01/G-02.
  - [ ] Specify indexing, query, interruption, resume, repeatability, cache and failure workloads. — specification complete for synthetic scope, proposed for real scope (`G2_1_3_REPRESENTATIVE_WORKLOAD_PROFILE.md` §4–§6). Specification only; not a measurement.
  - [ ] Freeze accepted metrics and workload identity without inventing representative production statistics. — synthetic-scope freeze exists and is digest-bound (PR #161, evidence head `4453430a9be0edd21d89ccaa389bd662f48219f6`); real-scope freeze not possible while archive facts are `NOT_OBSERVED`. "Accepted" remains an Owner/integration-controller act.
```

Rationale per subitem:

| Subitem | Keep `[ ]` because | Evidence that is genuinely satisfied |
| --- | --- | --- |
| (1) archive facts | zero admissible observations exist; every candidate number is editorial or derived | none |
| (2) workload specification | a specification is not a demonstrated production workload, and the parent cannot close on subitems 2–3 alone | §4 profile catalogue W0–W10, §6 coverage map |
| (3) freeze metrics/identity | only the synthetic scope is frozen; freezing real metrics would require inventing statistics | §3 identity model, §5 metric table, `run-v2/preregistration.json` |

## 3. Adjacent rows (do not change their state in this PR)

- `G2.1.4` is already `[x]` for **local synthetic** scope (host/OS/storage/primitive evidence from PR #161). No change recommended; if a later editor touches it, cite `docs/agent-runs/2026-10-25-gate2-reliability-execution/lanes/host-and-real-v1-prerequisites.md`.
- `G2.2.1` is already `[x]` for the frozen synthetic workload (two bundles, `BR-1`). This packet adds no new executed run, so it does not re-justify that box; the pending action remains the integration-controller review of exact commit `4453430a9`, already recommended by the prior lane.
- `G2.2.2` must stay `[ ]` and **not READY**: it needs `[D: G2.1 + accepted exact source/runtime/host; A]` (WBS:190). This packet supplies the pre-execution checklist (M3 in the profile spec) but no authorization and no inventory.
- `G2.2.3`, `G2.3.x`, `G2.4.x` unchanged. In particular do not open `G2.3.2` (cache/queueing/ANN): no measured deficit exists and all nine mechanisms are `adopted=false eligible=false` in both committed bundles.

## 4. Explicitly not recommended

- Marking `G2.1.3` `[x]`, or adding any marker that reads as representative/complete.
- Writing "representative archive workload measured" or any archive statistic into the WBS.
- Splitting `G2.1.3` into new sub-rows without an owner decision; the recommended block above keeps the existing three subitems and only annotates them.
- Using this packet as evidence for a Gate-2 promotion, an SLO, a capacity plan, or a mechanism decision.
