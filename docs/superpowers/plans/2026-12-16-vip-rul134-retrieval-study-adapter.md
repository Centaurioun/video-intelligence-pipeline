# VIP RUL-134 Retrieval Study Adapter Implementation Plan

> **For agentic workers:** Execute this plan only under the RUL-134 directive. The frozen design is adjudicated; this plan does not authorize work outside its exact file scope.

**Goal:** Provide a pure, deterministic adapter for synthetic comparison of metadata and semantic retrieval outputs with blinded human judgments and recomputable metrics.

**Architecture:** One stdlib-only module accepts explicit in-memory inputs and returns immutable public/private bundles, primary clusters and metrics. A single synthetic unit test module proves input validation, exact temporal clustering, arm-independent metadata ranking, blinding and metric denominators. No production ranking, I/O, model, media or persistence code is touched.

**Tech Stack:** Python standard library; use repository pytest when available, with stdlib unittest as a no-install fallback.

**Spec:** Architect directive VIP-RUL-134 in the active Principal Architect coordination conversation (2026-12-16).

## Global Constraints

- Product write scope is exactly `src/vip_fvs/retrieval_study_adapter.py` and `tests/vip_fvs/unit/test_retrieval_study_adapter.py`.
- Use only in-memory synthetic fixtures; adapter performs no I/O, subprocess, network, database, model or media operations.
- Keep semantic retrieval scores and production behavior untouched; metadata ranking reads only frozen metadata fields.
- Temporal comparisons use integer PTS and exact rational/integer arithmetic; all source identity dimensions must match.
- Public judge records are allowlisted and separate from private resolver and arm/rank/score records.
- Missing denominators yield explicit `NOT_EVALUABLE`; do not assert study success thresholds or recall.

## Review Focus

- Equal cluster-priority and threshold boundary arithmetic: exercise rational comparison and canonical tie ordering.
- Cross-source/revision/stream/timebase collisions: prove identities stay isolated.
- Public record leakage: assert exact field allowlist, including nested data.
- Invalid labels and unjudgeable candidates: prove ordinal metrics exclude `CANNOT_JUDGE` and report bounds.
- Input and seed variation: prove stable same-seed output and changed public IDs across seeds.

### Task 1: Define the pure adapter and synthetic contracts

**Files:** Create `src/vip_fvs/retrieval_study_adapter.py`; create `tests/vip_fvs/unit/test_retrieval_study_adapter.py`.

- [ ] Write synthetic tests for module exports, metadata ranking independence, input permutation invariance, source-native interval validation, threshold boundary, A-B-C complete-link behavior, priority tie resolution, span cap and cross-identity separation.
- [ ] Run each test group against an unimplemented behavioral stub and record runtime RED (not import/collection failure).
- [ ] Implement immutable records and pure functions for metadata ranking, exact clustering, separate video/moment pools, seeded blinding, localization availability and metric recomputation.
- [ ] Run the focused tests to GREEN; refactor names/data flow without changing output and rerun.
- [ ] Add remaining specified synthetic cases: duplicate pooling, independent labels, judgeability, missing localization, K slots, no-match/abstention, seed separation, schema allowlist and exact metric oracles.
- [ ] Run focused adapter and dependency-relevant retrieval/provenance regression tests; if pytest is unavailable and install is prohibited, use stdlib unittest for the adapter and record regression execution as blocked.
- [ ] Perform scoped diff, secret, workspace, signature and branch readback checks; obtain independent read-only review before candidate freeze/publication.

## Six-cycle refinement record

1. **Scope:** two product/test files only; no deployment or real pilot.
2. **Interfaces:** pure typed records and functions, no external dependency.
3. **Correctness:** exact integer overlap/span comparisons and rational priority comparison.
4. **Privacy:** allowlisted public schema and separate private mappings.
5. **Evidence:** synthetic behavioral RED/GREEN/refactor plus existing retrieval/provenance regressions.
6. **Release:** independent review, signed candidate identity, remote readback; integration remains held for Architect adjudication.

## Execution notes

- python -m pytest -q tests/vip_fvs/unit/test_retrieval_study_adapter.py was attempted first and could not start because Python 3.14 has no pytest module. RUL-134 prohibits package installation.
- The adapter suite therefore uses unittest with a direct import of the pure module to avoid unrelated eager runtime imports. No pytest-compatible existing retrieval/provenance regressions could be executed in this environment.
- Lexical result conversion, shared video judgment pooling, VIDEO_WINDOW binding conversion, exact source-native clustering, and separate usefulness boolean / ordinal labels are included in the frozen adapter scope.
