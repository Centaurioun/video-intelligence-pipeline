# Owner Decision Queue

The queue is deliberately small at each frontier. Ordinary static verification, portable testing, evidence packaging, and implementation details are not owner decisions.

## Decision O-PF — reviewed synthesis graph

- Node: PF-O01-GRAPH-APPROVAL
- Actionability: FUTURE, immediately after PF-N01B-R3-TARGETED-REREVIEW returns a satisfactory disposition on the corrected F head.
- Why human authority is required: the owner must approve/revise the portfolio allocation before later execution/integration.
- Unlocks: NW-G0-PLAN, NW-X-PORTABILITY, and the routing framework for later owner/local nodes.
- Current ask: NONE until the targeted R3 re-review is complete.

## Gate 0

### G0-O01-PLAN-APPROVAL
- Actionability: FUTURE, not now.
- Human reason: approve/revise one exact cleanly reviewed Gate-0 implementation plan.
- Unlocks: only G0-O01B-IMPLEMENTATION-AUTH; plan approval does not itself authorize implementation.
- Do not ask until: PB-1..PB-12 are closed in a full authoritative plan and G0-N02 returns clean review.

### G0-O01B-IMPLEMENTATION-AUTH
- Actionability: FUTURE immediately after exact plan approval if the owner wishes to proceed.
- Human reason: governing Gate-0 authority requires implementation to be a separate explicitly authorized act.
- Unlocks: G0-P01 bounded implementation and implementation-turn build/sign-local validation within the exact approved scope.
- Excludes: runtime ALLOW, live Stage-B probe, model/download/dependency/signing exceptions, protected media, Gate promotion, production/export.
- Owner-burden rule: G0-O01 and G0-O01B may be decided in one owner interaction, but they must be durably recorded as two distinct decisions.

### G0-O02-RUNTIME-POLICY
- Actionability: FUTURE/PRE-EXECUTION.
- Human reason: design/plan/implementation approval is not the required Generation-B runtime ALLOW.
- Unlocks: the runtime-policy limb required before governed Stage-B execution.
- Do not ask until: explicitly authorized implementation exists at an exact candidate.

### G0-O03-LIVE-PROBE-AUTH
- Actionability: FUTURE.
- Human reason: live signed Stage-B execution is a separate hard boundary.
- Unlocks: G0-M02 only after G0-M01 safe preflight and G0-O02 runtime policy are valid.
- Do not ask until: exact candidate, preflight identity, runtime policy, and live envelope are stable.

### G0-O05-ENV-EXCEPTION
- Actionability: CONDITIONAL ONLY.
- Human reason: model/download/dependency/entitlement/signing widening cannot be inferred.
- Unlocks: only the specifically proven missing prerequisite.
- Do not ask unless: safe Mac preflight demonstrates the exact necessity.

### G0-O04-PROMOTION
- Actionability: FUTURE/CONDITIONAL.
- Human reason: evidence never self-promotes.
- Unlocks: formal Gate state only; it is not automatically required for Gate-1 receipt provenance.

## Gate 1

### G1-O01-REAL-SCOPE
- Actionability: FUTURE after accepted validity-bearing Gate-0 terminal receipt.
- Human reason: research question, corpus authority/access, reviewers, and provider/model intent are governance/scientific choices.
- Unlocks: exact real preregistration.

### G1-O02-EXEC-AUTH
- Actionability: FUTURE after G1-N02.
- Human reason: exact real arms/corpus/metric/policy execution needs explicit scope approval, including provider/model/egress/retention authority when applicable.
- Unlocks: authorized local-arm execution and G1-N02A provider capability/routing inspection.
- Does not preassign provider execution to ChatGPT or Codex.

### G1-O03-NEXT-DECISION
- Actionability: FUTURE after measured evidence and G1-N02B arm closure.
- Human reason: broader-study/promotion-like next step is a human portfolio judgment.
- Unlocks: only the chosen next study/state; no global winner is assumed.

## Gate 2

### G2-O01-REAL-STUDY-SCOPE
- Actionability: FUTURE; no current workload request.
- Human reason: exact bounded real workload/source authority is required.
- Unlocks: concrete preregistration and admission assessment; it does not authorize code changes by itself.

### G2-O02-ARCH-IF-WIDEN
- Actionability: CONDITIONAL ONLY.
- Human reason: only a proposed solution that actually widens architecture/interfaces requires this design approval.
- Unlocks: architecture/design work only.
- Does NOT unlock measurement by itself: implementation planning, explicit implementation authorization, implementation, verification/review, and a fresh admission reassessment must still close before G2-N03B can become measurement-eligible.
- Do not ask if: bounded existing-interface fixes suffice.

### G2-O03-MECHANISM-EVAL
- Actionability: CONDITIONAL ONLY after valid BR-8.
- Human reason: even a valid deficit only makes one smallest mechanism eligible for later evaluation; it does not authorize adoption.

### G2-O04-PROMOTION
- Actionability: FUTURE/CONDITIONAL after eligible real evidence.

## Gate 3

### G3-O01-REOPEN-RESIDUAL
- Actionability: FUTURE/OPTIONAL after reviewed synthesis approval; technically independent of Gate 0 but not on the portfolio critical path.
- Human reason: current controller explicitly parked further F-1..F-5 repair pending owner direction.
- Unlocks: one repair epoch; not five architecture decisions.
- After reopening: F-1/F-3/F-5 and bounded FR-15 F-2 are implementation work; F-4 is primarily Mac measurement.

### G3-O02-PROMOTION
- Actionability: FUTURE/OPTIONAL.
- Human reason: formal M3/Gate promotion requires owner/controller ruling; current M3 is evidence-supported only.

### G3-O03-REAL-SCOPE and G3-O04-EDITORIAL-QC
- Actionability: FUTURE/CONDITIONAL.
- Human reason: protected/archive source authority and human editorial/visual/audio review cannot be inferred from FVS technical success.

### G3-O05-PRODUCTION
- Actionability: FUTURE/CONDITIONAL.
- Human reason: production renderer/export is a separate authority/design boundary.

## Current owner burden

No Gate-specific owner decision is actionable before the corrected F package completes PF-N01B targeted R3 re-review. The next owner interaction should then be one portfolio-level decision on the reviewed graph, not a batch of premature Gate approvals.

Later, Gate-0 plan approval and Gate-0 implementation authorization may be handled in one owner interaction for efficiency, but they must remain two separately recorded authority decisions. Runtime policy, live-probe authorization, environment exceptions, and Gate promotion remain distinct and may not be collapsed into that interaction by implication.

