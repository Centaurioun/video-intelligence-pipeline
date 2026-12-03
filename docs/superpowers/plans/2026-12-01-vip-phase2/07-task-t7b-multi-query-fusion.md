# T7b — Bounded offline multi-query fusion

**State:** PUBLISHED CANDIDATE; exact-head CI pending.  
**Canonical base:** `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`.  
**Consumes:** T1 shared `DiscoveryRequest`, `DiscoveryResult` and context-scoped candidate resolution.

## Contract

Accept one to four distinct, exact query strings and bounded per-query and fused result limits. Run each through the shared discovery service in order. Deduplicate using resolved canonical source revision, occurrence, source-native PTS/timebase and selected stream; preserve distinct point hits even within one occurrence. Fuse by reciprocal rank (k=60), retain each query's rank and raw score, and expose an explicit fused rank. Scores are ranking values, never probabilities.

Pin generation and semantic space for the full fan-out. Any retrieval/preflight failure, reference-resolution failure or generation drift returns `ABSTAIN`, not `NO_MATCH`. Duplicate rows within one query contribute only their first/best-ranked occurrence. The helper performs no provider calls, model inference or evaluation against real judgments.

## Files

- `src/vip_fvs/multi_query.py`: bounded orchestration, canonical candidate resolution, per-query dedup and deterministic RRF ordering.
- `tests/vip_fvs/unit/test_multi_query.py`: synthetic assertions for fusion/provenance, occurrence points, duplicate identity, input bounds, generation drift, sanitized preflight failure and stale references.

## Verification and limitations

- Red/green: the first behavioral run against the failing skeleton produced expected assertion failures for missing fan-out, abstention and bounds; the implemented helper then passed all 8 tests.
- `python3 tests/vip_fvs/unit/test_multi_query.py` — 8 passed.
- `python3 -m py_compile src/vip_fvs/multi_query.py tests/vip_fvs/unit/test_multi_query.py` — passed.
- Independent read-only review found and closed point-collapse, mixed-generation, fused-rank, unbounded-input, duplicate-contribution and preflight-exception findings; final review reported no remaining actionable issue.
- This is synthetic contract verification only. No human judgments, real-model comparison, protected index or media were used; empirical quality and product-facing integration remain unqualified.
