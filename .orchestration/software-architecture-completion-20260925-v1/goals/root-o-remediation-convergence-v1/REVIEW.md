# Fresh convergence review dispositions

Subject candidate: `d9cd3b5275715821e39465d1ec5bc7d1dd84723b`.

- **R1 temporal / real-source:** actionable blocker. The timestamp string normalizer violates the frozen exact-format/fallback contract: malformed `best_effort_timestamp="--40"` raises before a later valid `pts="40"`; whitespace-padded `" 40 "` is accepted. No repair is authorized. The reviewer’s `following[0]` versus numeric minimum finding is rejected as a false positive: the frozen plan requires input encounter order and selecting from that sequence.
- **R2 Gate-2 semantic/integrity independence:** no actionable finding. Producer validation and verifier derivation are separate; mutation tests reseal digests and exercise semantics; generator/version/seed/scenario remain bound to sealed preregistration; workload schema is unchanged; PROB-ROOT-O-007 is documented out of scope.
- **Authority / SOURCE-AUTH:** no static blocker. Contract test remains 67/67. Runtime on the pinned admin ref resolves this root and reports unauthorized-count=0, no DENY. The broad workspace verifier reports three separate workspace checks failing (not on main, reference-pack source/map integrity, absent prototype `.env.local`); its secret scan passes.
- **Exact union:** exact 12-path union from the base; direct product/test union is exactly seven paths, and five are accepted R2 evidence files. No schema/workload/config change or overlap.
- **False-green / test efficacy:** no additional test-efficacy blocker. R1 tests distinguish packet/frame/stream inputs; R2 tests reseal forgery payloads and probe the independence sentinel; SOURCE-AUTH retains ordinal, identity, ordering and base-link controls. R2 historical focused count discrepancy is reconciled by a fresh complete Gate-2 result of 256 passed.

Overall disposition: `BLOCKED_VERIFICATION`. Do not use this candidate for fresh Root-O re-certification until the R1 defect is repaired under new authority and verification is repeated.
