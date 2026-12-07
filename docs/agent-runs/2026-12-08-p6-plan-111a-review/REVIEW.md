# VIP07-WP-NT5-P6-PLAN-111A Independent Review

## Disposition

**NOT READY for `READY_FOR_P6_IMPLEMENTATION_PLAN_ADJUDICATION`.** The plan is a useful, bounded implementation-plan draft, and its model-free versus route-dependent boundary is clear. Before it can be called ready for adjudication, its traceability must be closed for (1) the unavailable F111 clarifications and (2) two acceptance obligations whose named tests do not yet demonstrate the full design contract. This is a planning-readiness disposition only; it does not authorize implementation, tests, data/model/provider activity, route execution, or T4.

The F111 gap is specifically an authority/traceability gap, not a basis to guess requirements. The plan states that it cannot locate individually numbered `F111-*` clarifications or a separate Ruling 111/112 artifact, and its traceability row records only scope constraints relayed in the lane packet. No artifact reviewed here supplies the missing numbered content. The limitation blocks a complete “ready for adjudication” claim because the plan itself defers any additional F111 contract clarification to this review, while the reviewer has no authoritative clarification text to map. Keep F111 unresolved until its authoritative source is supplied or its decision owner confirms that no additional contract clarification exists. Do not infer it from F81/F107 or the scope packet.

## Binding and review basis

- Project/worktree: `Video Intelligence Pipeline`, `/Users/yusuf/.codex/worktrees/b59f/video-intelligence-pipeline`.
- Branch/HEAD/tree: `codex/vip07-p6-plan-111a-review` / `3255b9a06f111bd38200e95ec03eb5fcf201a513` / `0e0c7fb8da7ae3c48ffae7ba10ae4ad3004d9546`.
- Checkout was clean at review start. HEAD is a direct child of accepted design commit `0dc6dcc65b0581f9409dc9c981f1066584b0bdf7`; the plan blob reviewed is `8238bff41ae96e3e5e2947a4a63bbafffd91b663`.
- Codex thread metadata: `gpt-6-luna`, reasoning `medium`.
- Scope reviewed: that plan blob against the accepted design at `0dc6dcc…`, the lane assignment, and available repository artifacts for Rulings 111–114/F111. No tests were run. The plan and design were not modified.

## Plan coverage and task/test map

| Plan task | Planned contract work | Named acceptance evidence | Review result |
|---|---|---|---|
| 1 | Versioned origin authority, annotation commitment, movement identity, legacy refusal | Origin digest mutation; movement identity origin mutation; default-only legacy refusal; authority-scope mismatch | Good direct mapping for F81-01/F107-02. |
| 2 | External expected commitments and verified joins | External annotation expectation; partition verifier recomputation against separate expected values | Good direct mapping for F81-02/F78-01. |
| 3 | Challenge evidence and partition-derived primary universe | Direct relation projection; challenge isolation; strict ASCII fingerprint syntax; derived metric universe | Good named coverage for F81-03/F81-05/F78-02/F78-03. |
| 4 | Supported prefix, counts, completion/exhaustion evidence | Declared depth insufficient; complete K prefix or evidenced short exhaustion; status alone insufficient; emitted count distinct from unique movement count | Core F81-04/F107-01 coverage is present; design’s full status-semantics matrix is not explicitly named (see gap below). |
| 5 | Aggregate populations, denominators, missingness | Per-metric denominators/unobserved reasons; complete-gallery conditions; no observed population not zero | Good direct mapping for aggregate portion of F81-06. |
| 6 | Paired scope and component bootstrap | Matching case/component/scope; shared component draw/query-weighted estimand; typed insufficient-components state | Good direct mapping for uncertainty portion of F81-06/F107-03. |
| 7 | Composed synthetic integration from independent authorities | Positive T1/T2/T3 flow; negative authority substitution, membership tamper, unsupported prefix | Composition is mapped, but judgment-membership tamper is not explicitly covered (see gap below). |
| 8 | Focused suite, scope audit, stop disposition | Planned focused suite, diff/status audit, §11/F81/F107 traceability audit, held/NOT ACTIVATED disposition | Appropriate as a future execution gate; it does not replace missing named acceptance cases in Tasks 4 and 7. |

Dependencies are ordered coherently: T1 authority/annotation → T2 partition verification → T3 result/metrics; Tasks 4–6 consume the committed universe/results; Task 7 composes the chain. P3 `VIDEO_WINDOW` result/provenance and actual route outcomes remain a separate hard dependency for route qualification. The plan preserves `P6` final qualification **HELD** and T4 **NOT ACTIVATED**, and explicitly excludes production/archive data, models/providers, cloud, route execution and Gate promotion.

## Specific gaps blocking readiness

1. **F111 traceability cannot be adjudicated from the supplied evidence.** The plan acknowledges the absence of individually numbered `F111-*` clarifications and a Ruling 111/112 artifact, but the traceability table claims only the lane-packet scope controls. There is no authoritative F111 obligation-to-task/test mapping to assess. The disposition must remain unresolved pending the source text or explicit decision-owner confirmation that no additional clarification exists.
2. **Design §11 obligation 6 lacks a named status-semantics acceptance matrix.** Task 4 names support/exhaustion and status-only tests, and states rules for `SUCCESS`, `SUCCESS_EXHAUSTED`, and `SUCCESS_TRUNCATED`; it does not name a test that distinguishes these states across empty/non-empty results, proven prefix, and beyond-prefix cutoff behavior. Add explicit cases to the plan’s acceptance map (including the documented successful empty-list condition and truncated-beyond-prefix `NOT_OBSERVED`) before calling the plan fully mapped.
3. **Design §11 obligation 4’s judgment-membership tamper case is not named.** Task 7’s negative test covers altered expectations, partition membership mutation, and unsupported prefix. Task 5 tests incomplete/unknown judgments, but the listed cases do not explicitly mutate a judgment or judgment membership after commitment and assert fail-closed behavior before metric/aggregate success. Add a named acceptance case and map it to the owning task, or identify an existing named test contract that covers it.

These are bounded planning/test-traceability changes; no architecture replacement or speculative new route contract is indicated by this review. The six-cycle record is proportionate for the plan. Its “no TODO/TBD” self-review does not close the three evidence-mapping gaps above.

## Required next disposition

- Keep status `NOT READY_FOR_P6_IMPLEMENTATION_PLAN_ADJUDICATION` until the F111 authority source is available or explicitly resolved by its decision owner, and gaps 2–3 are represented in the plan’s acceptance mapping.
- Once those items are resolved, re-review the plan against the exact rulings and confirm task/test ownership and dependencies. Adjudication readiness remains distinct from implementation authorization.
- For any later implementation, preserve the plan’s stop conditions: synthetic contract/control-flow claims only; P3-dependent qualification blocked until accepted P3 provenance/completion contracts and authorized outcomes exist; no T4 activation or production/archive/model/provider work without separate authority.

## Review limits

This was a documentation review of the exact assigned plan blob and accepted design commit. It did not run tests, inspect implementation behavior, execute a route, evaluate retrieval quality, or establish production readiness. Rulings 111–114 were not present as individually inspectable repository artifacts in the reviewed scope; the lane packet was used only for the explicit assigned scope it states.
