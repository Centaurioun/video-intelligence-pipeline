# VIP-RUL-135 Correctness Remediation Receipt

**Status:** Remediation candidate in progress; independent review and integration adjudication pending.

**Controller:** 01a27cae-eb8f-72b1-901f-f27eb53a39a7

**Branch:** `codex/vip-rul134-retrieval-study-adapter-20261216`

**Worktree:** `/Users/yusuf/.codex/worktrees/vip-rul134-retrieval-study-adapter-20261216/video-intelligence-pipeline`

**Frozen implementation base:** `0f852384564bb9090fdcf56e55c5e124f67d9d5d`

**Original candidate history:** RUL-134 implementation `920bc794ab23f723b90cce4d35c2208724ff22cf`; original receipt and publication commits remain unchanged.

## Architect adjudication

The designated Principal Architect conversation issued a binding interim ruling during RUL-135 remediation:

- F05: strict usefulness is the primary endpoint (`USEFUL` only); three categories are `NOT_USEFUL=0`, `PARTLY_USEFUL=1`, `USEFUL=2`. `CANNOT_JUDGE` is separate. Linear-weighted Cohen kappa is primary; quadratic-weighted kappa is sensitivity; exact agreement and judgeability agreement remain separate. Report the complete 3x3 counts, marginals, valid and excluded pair counts. Degenerate kappa is `NOT_EVALUABLE`.
- F06: `MATCHES_ONLY` is the primary metadata baseline; `FORCED_TOP_K` is sensitivity only under a separate arm identity. Both retain the same fixed-K denominator. No scored pilot labels may select the policy.
- RUL-135 continuation: finish the six findings, adversarial synthetic tests and independent review. Candidate integration remains unauthorized.

## F01-F06 dispositions

- F01: fixed-K numerator uses all judged useful results; denominator is frozen query count times K only when the arm's full execution universe is complete. A completed empty search contributes K unfilled slots; missing/failed execution is not treated as empty.
- F02: answerability is independent of result count. False abstention is per answerable completed query-arm; a completed zero-result or explicit abstention counts. Missing/failed execution is excluded. Confirmed no-match and unknown/unevaluable remain separate states.
- F03: primary retrieval metrics are explicitly keyed by arm and include `arm_id`, K, query count, per-query records and execution completeness.
- F04: paired video success is query-specific, uses a common frozen query universe, counts two completed empty arms as paired zero/zero, excludes incomplete pairs, and deduplicates by `(video_id, source_revision_id)` with unique ranks.
- F05: implemented according to the Architect ruling above. Synthetic independent calculation expects linear observed agreement `3/4`, expected agreement `1/2`, and kappa `1/2` on the two-pair oracle; degenerate expected-agreement-one returns `NOT_EVALUABLE`.
- F06: primary default is now `MATCHES_ONLY`; forced Top-K must be requested explicitly and converted into the exactly named `metadata_forced_top_k_sensitivity` arm. The conversion helper rejects policy/arm mismatches and zero-score rows in the primary arm. Zero-positive-match output is empty; fewer than K matches leave unfilled fixed-K slots.

## Additional validation addressed

Validation rejects duplicate candidate IDs/ranks, invalid or unknown query-arm identities, duplicate/invalid execution universes, result rows paired with incomplete execution, missing labels distinct from `CANNOT_JUDGE`, conflicting boolean and ordinal labels, malformed no-match/abstention states, short run seeds, incompatible query-specific localization references, unknown video-ranking kinds, and public records containing private rank/locator data. Explicit abstention counts are separate from completed-empty-result counts. All six findings have focused regression coverage.

## Six-cycle refinement record

1. **Observe:** independent review identified incorrect denominator, collapsed answerability/abstention, pooled-arm metrics, dropped empty pairs, unsupported ordinal handling and ambiguous zero-score baseline behavior.
2. **Specify:** preserve fixed K, frozen query x arm universe, source identity, three-level ordinal scale, explicit answerability/execution state and separate primary/sensitivity methods.
3. **RED:** old candidate was exercised through an isolated import of the immutable `920bc…` source. Counterexamples observed: F01 used denominator 5 rather than 50 for ten queries at K=5; F02 false abstention was 0/1 rather than 1/1 for a completed empty answerable search; F03 omitted arm metrics; F04 discarded completed empty paired queries; F05 had no weighted agreement and admitted a nonapproved five-level path. F06 was escalated for architectural adjudication rather than treated as a code defect.
4. **Implement:** changes are confined to the adapter and its focused unit test. The F05/F06 ruling is now reflected without changing the original receipt.
5. **GREEN / adversarial check:** focused `unittest` suite passes 33 tests; `py_compile` and `git diff --check` pass. The suite includes empty, missing, failed, zero-match, under-K and over-K cases, exact/adjacent/opposite ordinal differences, CANNOT_JUDGE exclusion, degenerate kappa and an independent rational oracle.
6. **Review / freeze:** on interim immutable SHA `c87316d4735fd14d1210c0836fc67f044e60a9bd`, the independent numerical reviewer and source/timebase reviewer reported no findings; the identity/blinding reviewer correctly stopped before code review because its verified checkout was detached. Subsequent hardening changes remain unreviewed. Independent review must be repeated on the final exact candidate SHA using separate numerical and identity/blinding/temporal lenses. No integration, product acceptance, pilot execution or Gate claim follows from this receipt.

## Environment and verification limits

- `python -m unittest discover -s tests/vip_fvs/unit -p 'test_retrieval_study_adapter.py' -v`: 33 passed.
- `python -m py_compile src/vip_fvs/retrieval_study_adapter.py tests/vip_fvs/unit/test_retrieval_study_adapter.py`: passed.
- `git diff --check`: passed.
- `pytest` is unavailable in existing Python 3.12, 3.13 and 3.14 environments, and there is no checkout-local virtual environment. No dependency install was attempted. Broader pytest regressions remain unrun; request only a narrow pytest-environment authorization if those checks remain required.
- No app/Bridge launch, media access, model execution/acquisition, provider request, security/host change, or canonical-main operation occurred.

## State and authority

This is not a RUL-135 terminal receipt yet: reviewers, final source audit, workspace verifier/secret scan, signed remediation commits, non-force candidate-branch publication and fresh remote readback remain outstanding. The historical RUL-134 receipt is preserved unchanged. Candidate integration is not authorized. D1 remains pending explicit Owner authorization; D2, D3 and RUL-130B remain unauthorized; T10-B1 remains HELD; RUL-059/RUL-060 remain unresolved.
