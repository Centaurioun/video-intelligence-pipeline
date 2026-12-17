# VIP-FIN-26 B22 consumer contract receipt

**Disposition:** COMPONENT VERIFIED — synthetic generated-fixture behavior and consumer contract

## Identity and scope

- Task: VIP-FIN-26 / B22 / generation 1, under VIP-RUL-195.
- Project/worktree: `video-intelligence-pipeline` at `/Users/yusuf/.codex/worktrees/25d2/video-intelligence-pipeline`.
- Branch: `codex/vipfin26-b22-20261217`.
- Exact base: `c02b58b3f7b8bfc2e247c2e0abac9a238dd4a805`, tree `72110c79382da6436a5a8928067e76c2487373f1`.
- Tested implementation/contract candidate: `964c681df6b6dfe50321e45bbfb9eba710bf7bff`, tree `bf98c20436b7b645d327921959282a675bba8bb0`.
- Candidate parent is the exact supplied base. The worktree was clean before the task and contained only the authorized B22 changes at candidate creation.
- Candidate changed paths:
  - `tests/vip_fvs/integration/test_personal_local_library_search.py`
  - `docs/agent-runs/2026-12-17-vip-fin-26/B22/CONSUMER_CONTRACT.json`
- No production source files required changes: the existing Personal Local executor already enforced the tested member/profile provenance and deterministic ranking path. The candidate extends integration coverage and pins its consumer contract.

## Dependency composition

- A12 accepted receipt successor: `00b5381cb34a8fb296bb90ed0db8dd933078feeb`; reviewed A12 implementation candidate: `f3c6cf944649cc32fefd1554fa423e0bb8eb5d38`, tree `2c489d3376f397e9919d4503603f73d88acb261d`.
- A12 portable golden expectation SHA-256: `dc6dad7f7e140f33ecf87c142294e6bff0da19b439809d53d2047e13fd243c5e`.
- B21 accepted implementation: `78ba95cccd4068e99cb6e3b1c12ee17b1a5d7bb2`; acceptance receipt `5e31465ab6ac31ac4267184995576eeaf597c203`.
- The B22 base contains B21 code and its acceptance record as clean cherry-picks: `84927a53a1a14b65547682d5b06cf15250a7d98b` and base commit `c02b58b3f7b8bfc2e247c2e0abac9a238dd4a805`, respectively. Both are ancestors of the tested candidate. No A12 or B21 paths were changed.

## Consumer artifact

- Contract: [`CONSUMER_CONTRACT.json`](CONSUMER_CONTRACT.json)
- Schema: `vip.fin26.b22.library-search-consumer-contract.v1`
- SHA-256: `f2110fd111c1bcb22b97dd3f54e4b1084633a4296abd793ce61a8856663c5eee`
- The contract defines exact-query hashing, B21 original-plus-assisted variant provenance, hit identity, source-native half-open PTS intervals and rational timebases, profile binding, tie order, score meaning, duplicate handling, expected synthetic cases, and capability limits for study, desktop, and MCP consumers.
- Snapshot manifest digests are generated-root-bound; consumers must use their own run's digest and must not substitute the A12 producer's observed digest.

## Observed verification

Command, using the existing A12 Python environment without installation:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments:scripts:tests/vip_fvs/unit:tests/vip_fvs/integration /Users/yusuf/.codex/worktrees/vipfin26-a12-session-20261217/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib -q -p no:cacheprovider tests/vip_fvs/integration/test_personal_local_library_search.py
```

Result: **1 passed in 0.73s**. The journey used the existing generated `VideoBuildSpec.synthetic_fixture` route, `verify_library_member`, and `publish_library_snapshot`. It observed:

- altered source revision refused as `LIBRARY_MEMBER_CANONICAL_CONTRACT_INVALID` before runtime construction;
- two same-content results retained with distinct occurrence and source-revision identities and deterministic rank order;
- exact VFR coordinates retained as `(stream=0, PTS=[1001,2003), timebase=1001/30000)` and `(stream=0, PTS=[0,2), timebase=1/30)`;
- stable snapshot and compatibility identities, with the explicit profile fingerprint bound through the verified compatibility record;
- an orthogonal `unseen song` query returned the two nearest candidates with score `0.0`. The current API does not abstain or return `NO_MATCH`, so callers must not present these as confirmed matches.

`python -m json.tool .../CONSUMER_CONTRACT.json` and `git diff --check` passed. No real media, model/provider calls, model weights, operational qualification, Gate promotion, publication, push, or canonical-main integration occurred. The shared A12 environment already contained the test prerequisites; no dependency was installed.

## Evidence and open issues

- Evidence is generated-fixture and local synthetic integration evidence only. Retrieval relevance on authentic queries/media, production runtime behavior, and operational qualification remain `NOT_OBSERVED`.
- The no-match control exposed a capability gap: the current search API always returns nearest candidates when the library has windows; no calibrated threshold or explicit abstention policy exists. Setting one requires a separate justified decision and evidence.
- B22 returns one exact query's result. B21 owns original/assisted expansion provenance and fusion; downstream consumers must carry that parent query context when combining results.
- Duplicate content is retained by source occurrence/revision. The contract does not define content-level collapse because that would hide distinct source attribution.
- Chronological behavior-failure RED was `NOT_OBSERVED`: implementation behavior already met the bounded tested contract. Early test failures were fixture/assertion setup corrections, not evidence of a pre-existing behavior defect.
