# Critical Path Review — R3

## F's claimed path

`F cold review -> owner graph approval -> Gate-0 plan revision -> Gate-0 plan review -> owner plan approval -> portable Gate-0 implementation -> Mac preflight -> runtime policy -> live-probe authorization -> live Stage-B probe -> terminal Gate-0 reconciliation -> Gate-1 upstream provenance`

Overall: **FAIL**.

## CP-1 — portfolio graph approval before NW-G0-PLAN / NW-X-PORTABILITY

**PASS.**

The owner-approved ChatGPT-first master orchestration explicitly sequences fresh synthesis cold review, owner approval/revision of the residual graph, and then the next ChatGPT-executable/residual work. Existing Gate-0 plan-writing authority is narrower and does not erase this later portfolio-level routing gate.

`PF-O01-GRAPH-APPROVAL` should remain.

## CP-2 — immediate Gate-0 step

**PASS.**

Current Gate-0 authority establishes:

- rev7 evidence-DAG specification: certified and subsequently owner-approved for plan writing;
- frozen implementation plan: `PLAN_NEEDS_WORK`;
- PB-1..PB-12: current blocker set;
- `PLAN_READY_FOR_OWNER_REVIEW=NO`;
- `IMPLEMENTATION_AUTHORIZED=NO`.

The immediate technical step is one authoritative full plan revision on the Gate-0 authority lineage, closing PB-1..PB-12 without widening rev7, followed by a clean independent plan review. Only then is owner plan review actionable.

## CP-3 — implementation after plan approval

**FAIL — R3-B01.**

The governing frozen Gate-0 implementation plan explicitly says the plan does not authorize implementation and that implementation remains a later explicitly owner-authorized act.

F's `G0-O01` asks the owner to approve/revise the exact plan. `G0-P01` depends only on that node. A stop-condition sentence cannot manufacture the distinct owner authorization.

Required correction: preserve plan approval as one decision and represent explicit bounded implementation authorization as a separate owner decision, or record two explicitly separate owner decisions in one interaction without inferring one from the other. Implementation nodes must depend on the implementation authorization.

## CP-4 — Mac preflight before runtime policy/live authorization

**FAIL — R3-B02.**

The following can be preflight facts when separately authorized:

- read-only tool/runtime identity and presence;
- local filesystem/tool prerequisites;
- signed-build/codesign identity only inside the authorized implementation/build-sign envelope.

**Actual App Sandbox denial behavior is different.** It is runtime OS-boundary evidence for governed Stage-B attempt classes. The evidence-DAG design requires a separate Generation-B runtime-policy artifact before execution. Lane A also distinguishes actual sandbox denial evidence from static/local prerequisite checks.

F's `G0-M01` combines both categories, has no `G0-O02` dependency, and is placed before runtime policy in the prose critical path.

Required correction: split `G0-M01`. Keep non-executing/static local preflight before runtime policy where authority permits. Put actual App Sandbox denial observations under runtime policy and the exact live-execution authorization, normally inside or immediately adjacent to `G0-M02`.

## CP-5 — Gate-1 prerequisite

**PASS.**

Current Gate-1 controller authority says real Gate-1 execution remains parked pending an exact validity-bearing terminal Gate-0 milestone/receipt SHA. It does **not** require Gate-0 promotion. F's upstream-provenance node is correct on this point.

## Corrected minimum path shape

`F cold review -> owner graph approval -> Gate-0 authoritative plan revision -> clean plan review -> owner plan approval -> explicit bounded implementation authorization -> portable/static implementation -> safe target-Mac static/local preflight as authorized -> Generation-B runtime policy -> explicit live Stage-B authorization -> actual Stage-B/App-Sandbox denial observations + live signed probe -> terminal Gate-0 reconciliation -> Gate-1 accepted-upstream provenance`

Safe local preflight and runtime-policy preparation may overlap where their independent authority permits. The hard invariant is that no actual Generation-B/Stage-B runtime observation crosses the runtime-policy/live-execution boundary early.

## Result

`CRITICAL_PATH_VALIDATION=FAIL`
