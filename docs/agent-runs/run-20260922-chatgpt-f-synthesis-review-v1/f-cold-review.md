# ChatGPT-F Portfolio Synthesis — Independent Cold Review R3

## Verdict

- Frozen synthesis: `73a65c5f3390ea39d8e0ce069f81f04d6a5d3978`
- Verdict: **NEEDS_WORK**
- Owner-review readiness: **NO**

This is a review-only record. It modifies neither synthesis F nor lanes A–E/R1/R2, product/runtime code, Gate authority, or canonical `main`.

## Fresh authority verification

Fresh GitHub resolution at review time:

- canonical `main`: `12e3b199591511f46c9e885008ad69237f462fb7`
- Gate 0: `controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Gate 1: `controller/gate1/portfolio-v1@fdb39ea358cbf8690321df2790696669818d91d6`
- Gate 2: `controller/gate2/portfolio-v1@2ff37268d032af7287fc1f685e0e76f5b7654d2d`
- Gate 3: `controller/gate3/portfolio-v1@af60ab8d42c481dbbd2ecb141f3d130ab16accc1`

These equal F's synthesis-time mutable refs. No post-F authority movement was observed.

Canonical-main Gate-0 handoff wording is stale: it retains the older `0ed4ae84...` controller/frontier, while the current Gate-0 controller contains the later recovery failure, architecture reset, certified rev7 evidence-DAG specification, and `PLAN_NEEDS_WORK` implementation-plan result. F correctly treats this as stale handoff, not current Gate-0 authority.

## F input fidelity

**PASS.**

F consumed the controlling A–E and R1/R2 heads supplied by the synthesis freeze. Obsolete B/E heads are not controlling. The corrected B evidence taxonomy/capability split and corrected E replay/privacy findings survive. C-N1/C-N2 and R2-D-01/D-02/D-03 remain represented.

No material R1/R2 non-blocking finding was found silently erased. Lane-E's version-qualified FFmpeg result, exact-9.0.1 build limitation, test-only executable-path seam, false-GREEN audit, and stale-workspace-verifier finding remain represented by substance.

## Contradiction ledger

The ledger is materially sound.

- **CTR-02:** DEP-4 is a bookkeeping/status-token disagreement, not a substantive dependency difference. Both surfaces preserve the missing Gate-0 projection-rebuild capability and no Gate-2 unblock. Do not normalize it only for cleanliness.
- FVS evidence remains assertion/Gate scoped.
- Historical B/E NEEDS_WORK states remain preserved while corrected heads control.
- Gate-3 `container.py` delta is preserved and does not close F-1..F-5.
- The stale workspace verifier remains a false-red verifier-scope defect; removing its fail-closed guard is not authorized.
- Linux FFmpeg evidence remains Linux/version-qualified and is not promoted to Homebrew/macOS 9.0.1 evidence.

## Blocking findings

### R3-B01 — Gate-0 implementation authorization is missing as an explicit authority edge

The frozen Gate-0 implementation plan states both that work must not start until owner plan approval and that the plan itself **does not authorize implementation**; implementation remains a later explicitly owner-authorized act.

F makes `G0-P01-PORTABLE-IMPLEMENTATION` depend only on `G0-O01-PLAN-APPROVAL`. The latter asks the owner to approve/revise the plan. A stop-condition sentence saying implementation authority is explicit does not create the separately required owner act.

**Effect:** the graph can enter implementation by implication after plan approval.

### R3-B02 — Gate-0 Mac preflight crosses the runtime-policy/live boundary

`G0-M01-MAC-PREFLIGHT` combines:

- signed-build/codesign identity;
- exact local prerequisites;
- **actual App Sandbox denial behavior**.

Read-only tool/runtime facts are legitimate preflight. Signed-build facts require the exact separately authorized implementation/build-sign envelope. Actual attributable App Sandbox denial behavior is Stage-B runtime observation.

The certified evidence-DAG design makes the Generation-B runtime policy a separate pre-execution artifact. Lane A also keeps signed-build evidence, actual App Sandbox denial evidence, local prerequisites, and the live signed probe as distinct residuals.

F puts the merged `G0-M01` before `G0-O02-RUNTIME-POLICY` and gives it no dependency on `G0-O02`, even though its prose says Generation-B substeps must wait for that policy.

**Effect:** machine scheduling can cross a runtime authority boundary early.

### R3-B03 — Gate-1 provider execution is prematurely classified and required-arm closure is not fail-closed

The corrected controlling Lane-B review retired the old mixed provider execution node. It held that, after explicit authorization, provider execution should use the then-authorized provider-capable environment and is not intrinsically Mac-local or preassigned to Codex.

F instead assigns `G1-P01-PROVIDER-ARM` to `CHATGPT_PORTABLE_EXECUTABLE`. That class means ChatGPT can actually execute the node in its portable environment. A future provider arm can be connector-, credential-, policy-, egress-, or environment-dependent, so this is not currently established.

Further, `G1-P02-DETERMINISTIC-VERIFY` depends only on the local arm. If the frozen preregistration includes a provider arm, no machine dependency requires that provider arm—or its preregistered terminal failure/coverage record—before comparison verification and packaging.

**Effect:** executor identity is asserted before capability exists, and a required comparison arm can be structurally bypassed.

### R3-B04 — Gate-2 C-N2 admission hardening is preserved in prose but not enforced before real measurement

F correctly creates `G2-N03-ADMISSION-ASSESS`, conditional `G2-O02-ARCH-IF-WIDEN`, and `G2-P01-ADMISSION-FIX`.

But `G2-M01-REAL-MEASUREMENTS` depends only on the preregistration and the assessment. It does not depend on a closure proving:

- no fix is required; or
- a required bounded fix was implemented/verified; or
- required architecture widening was approved, planned, implemented, and verified.

**Effect:** a real Gate-2 measurement can become dependency-eligible immediately after an assessment that itself says repair is required.

## Non-blocking finding

### R3-N01 — Gate-2 real measurement is over-specialized to Mac before runtime identity is frozen

The scientific truth condition is the **exact accepted runtime/workload/sandbox identity**, not Mac-ness in the abstract. The governing Gate-2 design is explicitly host-qualified and even distinguishes Darwin/Linux measurement units; DEP-9 requires a declared present digest-recorded runtime identity.

The current intended owner-local realization can validly be `CODEX_MAC_LOCAL_REQUIRED`. Because the real preregistration/runtime identity is still future/PARKED, F should state that the Mac classification holds if the frozen study selects that environment; otherwise routing must be reconsidered without weakening identity requirements. No fifth class is needed.

## Critical-path rulings

- **CP-1 PASS.** `PF-O01-GRAPH-APPROVAL` is a real portfolio gate under the approved orchestration. Existing Gate-0 plan-writing authority remains valid but does not bypass the later portfolio graph-approval step.
- **CP-2 PASS.** One authoritative Gate-0 plan revision closing PB-1..PB-12, then clean review, then owner plan review is the immediate Gate-0 frontier.
- **CP-3 FAIL.** See R3-B01.
- **CP-4 FAIL.** See R3-B02.
- **CP-5 PASS.** Gate 1 needs an accepted terminal validity-bearing Gate-0 milestone/receipt SHA, not Gate-0 promotion.

## NW-G0-PLAN

**PASS.**

F has enough information to route this safely after portfolio approval: correct Gate-0 authority lineage, one authoritative full plan, PB-1..PB-12 closure, no rev7 widening, fresh clean review, and a stop before runtime implementation. It does not create a competing plan copy on the portfolio branch.

## NW-X-PORTABILITY

**PASS.**

The workspace-verifier work is reconciliation of a stale fail-closed guard, not deletion of the guard. The FFmpeg/ffprobe seam is bounded to test-only explicit executable identity; production `LocalPreviewAdapter` already accepts explicit executable paths. A generalized production tool abstraction remains outside this Goal and would require architecture review.

## Gate 3

**PASS for the reviewed partition.**

F correctly reduces F-1/F-2/F-3/F-5 to one owner reopening/scope decision, retains F-4 as measured local timing, keeps protected/archive execution owner-gated, keeps editorial QC human, and leaves production/export separate.

## Accepted content, integration, and handoff

Path-selective later integration is acceptable only as reviewed evidence/history. F explicitly states that preparation contracts, preregistration candidates, templates, and historical findings do not become governing Gate authority merely by integration. No whole-branch merge is justified.

The proposed order—reviewed evidence integration followed by independent state-maintenance reconciliation—is acceptable as one controlled integration epoch because the final reconciliation can bind exact integrated SHAs. The stale Gate-0 handoff must then be corrected forward; historical records must not be rewritten.

## Overall

F is polished and largely evidence-preserving, but it is **not yet safe for owner approval as the executable remaining-work graph**. R3-B01..R3-B04 are bounded synthesis/graph corrections; none requires product implementation or runtime execution.
