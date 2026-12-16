# RUL-138 Track C — RUL-130B preparation consolidation

**Status:** `PREPARATION_COMPLETE / RUL130B_NOT_AUTHORIZED`
**Decision sources:** accepted RUL-129 packet, RUL-130A readiness, RUL-132 enablement, RUL-133/RUL-137 D1 evidence and current source inspection. No media, model, index, retrieval result, application, or Bridge was accessed or run.

## P0–P5

| Phase | Required decision/evidence | State and dependency |
|---|---|---|
| P0 — corpus and rights | Owner selects 5–10 videos and documents source identity/revision, processing/frame/index/embedding rights, named-judge disclosure, expiry/revocation, retention/deletion and authorized operators. | `NOT_OBSERVED`; blocks execution. No source admission inferred from availability. |
| P1 — profile and runtime | Freeze exact model revision, all artifact digests, processor/tokenizer/preprocessing, lock/runtime/interpreter, sampler, MPS dtype, flags and profile digest. | Model files and distribution inventory match D1; interpreter target identity and current-candidate executable compatibility remain `NOT_OBSERVED`; requires D3 adjudication. |
| P2 — protocol | Freeze 24–30 English queries, strata, no-match labels, metadata field allowlist/ranker, sampling, K=5 primary/K=10 secondary, blinded pool/randomization, adjudication and failure rubric. | Preparation candidate only; Owner/study owner approval needed before scored run. |
| P3 — paired retrieval | Same admitted corpus and frozen queries for `MATCHES_ONLY` metadata baseline (primary) and semantic arm; `FORCED_TOP_K` is sensitivity only. | `NOT_OBSERVED` and `NO_GO`; depends on P0–P2 and separate execution authority. No end-to-end query-to-ranking pilot invocation is evidenced by accepted receipts. |
| P4 — human judgment | Two independent qualified judges, blinded arm/rank/score, retain separate labels; freeze before adjudication. | Judge identity/access/retention authority `NOT_OBSERVED`; depends on P3. |
| P5 — decision | Recompute frozen metrics, report all denominators/failures and decide whether a measured product gap exists. | Depends on P4; no result or product decision exists. |

## Frozen analysis proposal for adjudication

- Preserve the accepted 24–30 English query set size; do not rewrite queries after seeing retrieval output. Use K=5 primary and K=10 secondary.
- `MATCHES_ONLY` is the primary metadata baseline. `FORCED_TOP_K` is sensitivity only and cannot be treated as baseline success when no evidence matches.
- Primary paired video-level endpoint: per-query success (at least one `USEFUL` result in top K); report paired difference and raw paired counts. Keep absolute semantic moment usefulness separate. Do not claim paired moment lift unless the baseline supplies a genuine source-native moment interval.
- Use the three ordinal usefulness labels `USEFUL`, `PARTLY_USEFUL`, `NOT_USEFUL`; keep `CANNOT_JUDGE` as judgeability/missingness, not an ordinal value. Preserve each judge's raw label and adjudication separately.
- Primary agreement: linear-weighted Cohen's kappa; quadratic-weighted kappa as sensitivity. Also report raw agreement, contingency table, denominator, and uncertainty; small pilot estimates are descriptive.
- Keep query answerability, no-match correctness and judge uncertainty distinct from retrieval utility. Report no-match false-positive rate and any-result rate separately.
- Every candidate retains source occurrence/revision, stream, integer source-native PTS interval, rational timebase, sampling/profile/run provenance and artifact identity. Never convert semantic time or nominal FPS into exact frame claims.

RUL-130A's proposed +10 percentage-point K=5 threshold, no more than +5 points no-match false-positive increase, and minimum evaluability conditions remain provisional. Owner must approve the primary endpoint threshold, harm limit, corpus, judges, resources/offline controls and retention/deletion before registration or execution.

## Capability and readiness boundary

Repository code contains Personal Local and shared retrieval/MCP components, but accepted evidence does not show a current end-to-end pilot invocation that produces paired baseline/semantic ranked result manifests for human review. Therefore P3 execution readiness is `NOT_OBSERVED`; the packet does not claim an absent source function or authorize an adapter. Current RUL-130B remains `NO_GO` pending P0–P2 decisions and separate execution grant. D1 supports reuse of the statically matching artifacts only; it does not establish interpreter identity, runtime operation, retrieval quality, or D3 readiness.

## Owner decision packet

1. Choose the 5–10 corpus items and approve the complete rights/disclosure/retention scope.
2. Approve query set owner, primary endpoint and practical success threshold, false-positive/harm bound, and inconclusive rule.
3. Name two independent judges and approve blinded result disclosure and secure label retention.
4. Decide whether D3 prerequisite investigation (symlink target identity and static loader compatibility) may proceed under a separate bounded grant; no D3 execution requested here.
5. Set compute, scratch, offline enforcement and abort requirements only after a defensible execution boundary is evidenced.
6. Issue a separate RUL-130B execution directive only after P0–P2 are frozen and required operational controls are verified.

**Remaining blockers:** rights-cleared corpus, approved query/rubric/thresholds, judge authorization, exact executable identity, current loader compatibility, enforced egress denial and resource/scratch controls, end-to-end pilot run contract, retention decision. T10-B1 stays HELD; RUL-059/RUL-060 remain unresolved. No product implementation or Gate/product acceptance is proposed.
