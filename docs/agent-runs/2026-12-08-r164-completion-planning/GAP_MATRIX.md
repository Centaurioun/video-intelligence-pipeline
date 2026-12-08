# R164 Completion Gap Matrix

**Planning disposition:** `READY_FOR_R165_COMPLETION_PLAN_ADJUDICATION`

**Engineering anchor:** `antigravity/vip07-shared-product-retrieval-recovery-20261206` at `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`, tree `797fabc186cd3df571aaaa84e3d5c7151dfe259e`

**Policy source:** canonical `main` at `988d89d8ba31d5cc87e393b1a13d04699c51bc81`, including `docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md`

**Planning branch:** `codex/vip07-r165-completion-planning-20261208`, based directly on the engineering anchor; no canonical-main merge.

## Decisions and scope

The Architect accepted the completion-first design as R165 and released executable planning only. Product implementation, live MCP/GUI execution, actual media access, model inference/downloads, dependency acquisition, P6 route qualification, P6-T4 activation, P7, engineering-branch advancement, production operation and Gate promotion remain held. This matrix turns the accepted design into separate minimum closure plans. It is not implementation or qualification evidence.

Evidence from accepted P1–P5 and P6 Tasks 1–8, including the accepted P5 synthetic POINT result and the R161 integration/review, is reused. The R161 report records 923 overlapping test executions; no repeat campaign is proposed.

| Front | Existing required outcome | Observed gap and type | Smallest closure and acceptance | Dependencies / stop condition |
|---|---|---|---|---|
| A — route to P6 | Compare the four approved retrieval arms using the accepted P6 evidence and metric contracts. | `ArmIdentity` is descriptive, not proof of route execution. The P6 integration fixture manually builds metric inputs. No route-to-P6 runner exists. **Missing composition and verification seam**, not metrics/ranker. | Thin internal composition only if existing wiring cannot satisfy it; call actual Text→POINT, Text→VIDEO_WINDOW, Image→POINT and Video→VIDEO_WINDOW routes; map actual ordered candidates/status/provenance into existing authority-bound inputs. Synthetic composed checks must establish route identity, occurrence and candidate order, digests, native PTS/timebase, typed unavailable/ambiguous/exhausted states, independent authority verification, and metric consumption. | Separate implementation grant; accepted upstream route and P6 contracts. Stop if a route/evidence contract is missing or closure needs a new retrieval feature. Any real evaluation waits separate adjudication. P6-T4 remains held. |
| B1 — MCP video reference | Independent MCP product supports search and inspection of source-attributed results. | Accepted synthetic adapter tests do not establish end-to-end live video-reference stdio startup/search/inspection or actual artifact-byte digest validation. **Missing verification**, with a bounded synthetic composition gap if subprocess composition fails. | Exercise trusted startup through actual MCP stdio tools/list and tools/call for search_by_video then inspect_visual_evidence. Distinguish metadata digest propagation from hashing bytes actually returned; enforce the authorized synthetic artifact policy. Verify redaction, refusal and output parity; history must not authorize disclosure. | Future explicit synthetic process/stdio and artifact fixture grant; no real source. Stop on startup authority ambiguity, artifact digest mismatch, byte disclosure beyond policy, or history-only authorization. |
| B2 — native isolation | Safe, isolated desktop/MCP product entry. | `VIP06-PROBLEM-W06-A-001` remains OPEN: host-default collection DB access was reported; persistent effects are NOT_OBSERVED; containment reported; safe GUI launch/attachment NOT_ESTABLISHED. **Missing operational authorization/readiness**, underlying cause unverified. | First reconcile existing W06 receipts and process/database evidence. Produce a bounded diagnosis and isolation proposal; no host collection DB access. A later isolated synthetic startup probe may use explicit temporary DB/config roots only after separate approval. | W06 diagnosis precedes any native GUI/stdio probe. Stop on host-default path resolution, persistent-state touch, unknown process/attachment, or inability to prove temporary roots before launch. |
| B3 — desktop VIDEO_WINDOW | Desktop library/search lets users inspect and play/seek original source evidence safely. | `VideoHitDetailPanel` explicitly disables VIDEO_WINDOW playback/preview. Existing playback says admission checks do not establish continuing byte identity and offers no PTS mapping. **Missing UI behavior and source/timing verification**. | Enable only the VIDEO_WINDOW inspection and original-playback actions required by existing outcome, guarded by verified occurrence/revision/digest continuity. Source-native exact seek only with verified stream/PTS/timebase mapping; otherwise clearly unavailable and do not claim exact seek. | B2 safe GUI path and separate implementation/native execution grant. Stop if identity continuity or PTS mapping cannot be proven; retain safe unavailable UI. Similarity, collections and other disabled actions remain excluded unless separately justified. |
| C — real-video retrieval pilot preparation | Establish whether current retrieval provides useful source-attributed discovery on a defensible real-video sample. | PR #325 is exploratory: 15 sources, 139 frames, five queries, mixed relevance, no accepted human score. A tokenizer warning remains historically recorded. Current 130-source inventory is metadata-only; source groups/holdout and visual permissions are not established. **Missing scientific/rights readiness**, not model implementation. | Prepare a versioned protocol only: rights-cleared sources once authorized; source/session/performer/duplicate group split; frozen queries and full candidate pool; exploratory vs confirmatory tracks; two qualified human reviewers/adjudication for confirmatory judgments; existing metrics with complete denominators; runtime-specific warning applicability; reproducibility, disclosure/retention, resource, abort and stop criteria. Do not invent sample size, threshold or source list. | Protocol preparation is planning-only. Execution requires separate exact media, process, model/runtime, resource, disclosure and protocol authorization. Stop if rights, grouping, human review, evaluator denominator or exact runtime remains unresolved. |

## Minimum plan graph

```text
A synthetic route→P6 composition plan ─┐
B1 synthetic MCP stdio/bytes plan ─────┼─ each implementation requires separate release
B2 W06 diagnosis/isolation plan ───────┴─ B3 desktop playback plan waits for B2 safety path
C pilot protocol preparation ─────────── independent documentation lane
C execution ──────────────────────────── waits for rights + protocol approval + separate run authorization
P6 route qualification / P6-T4 / P7 ──── held pending separate adjudication
```

Plans keep A, B1, B2, B3 and C separate so independently authorized work can run without unnecessary barriers. No implementation lane is released by this planning package.

## Deferred

Defer model changes, fusion/reranking, training, new public evaluation APIs, broad UI redesign, similarity/collection features for VIDEO_WINDOW, large-scale indexing, speculative infrastructure and another 923-test campaign. None is needed to close the evidenced gaps above.

The six-cycle iterative refinement is accepted by the Architect. This matrix records its result rather than reopening brainstorming: completion intent; reuse-first alternatives; contract and causality checks; minimum vertical closures; custody, isolation and leakage challenges; then scope freeze.

## R166 adjudication delta

R166 accepted the completion programme selectively. The following are planning clarifications, not newly discovered product features or implementation grants:

- **A plan-interface gap:** exact callable/result projection, evidence-qualified `QueryMetricInput`, V3 movement mapping with independently committed coordinate-origin authority, authority commitment roots, and route-outcome/status mapping were not bound tightly enough. [The amended A plan](../../superpowers/plans/2026-12-08-vip-r165-route-p6-composition.md) names the existing route stack and requires stop/adjudication if an exact candidate identity cannot be obtained without changing a shared contract. Do not weaken the synthetic-only `QueryMetricInput` guard or edit `eval_metrics.py`/shared retrieval adapters absent separate adjudication.
- **B1 startup-contract gap:** the ordinary `mcp_server.main()` does not inject trusted VIDEO_REFERENCE context. [The amended B1 plan](../../superpowers/plans/2026-12-08-vip-r165-mcp-video-stdio.md) separates ordinary default-disabled startup from a test-owned, static-import subprocess bootstrap using the existing trusted loader, `_build_server` injection and actual stdio. The synthetic injection test does not qualify normal product provisioning. Actual returned image bytes must be hashed against an independently frozen fixture commitment.
- **B2 remains OPEN:** read-only static diagnosis is released; host DB access, app launch, native attachment, mutation and unsafe reproduction remain prohibited. The parent verifies the isolated worktree/artifact before sending the diagnosis for adjudication.
- **C preparation is released and bounded:** the protocol records `NOT_OBSERVED`, preserves the current synthetic-only `QueryMetricInput` domain guard, and invents no source list, sample size, threshold, model or run permission. Pilot execution remains separately authorized.
- **B3 remains HELD** pending safe native-path evidence and a separate release. Product implementation, route qualification, P6-T4, P7, Gate, production and canonical-main integration remain held unless explicitly released later.
