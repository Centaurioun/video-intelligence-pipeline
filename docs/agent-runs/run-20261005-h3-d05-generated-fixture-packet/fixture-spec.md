# H3-D05 deterministic generated fixture packet

**Status:** `D05_GENERATED_FIXTURE_PACKET_READY`
**Mode:** prebuild data/oracle design only
**Frozen core:** `h3-d05-core-v1.0.1`, SHA-256 `4e9428b31f108edbcc2ebdbd9da276d8978f66266d9499cd7327405f82523bbd`
**Accepted prebuild audit:** commit `6f1ccc188e9bae07d7a7d0ee8cec4c15a577eef9`; source matrix `docs/agent-runs/run-20261004-h3-d05-gate1-harness-prebuild-audit/case-matrix.json`

## Scope and dependency boundary

This packet freezes generated fixture values and independent expected oracles for a future H3-D05 harness. It does not implement, invoke, or verify a harness. The packet depends on the accepted prebuild audit and frozen H3-D05 core only. D04 repair candidates are not inputs; D04 behavior is not treated as newly validated here. The earlier accepted audit's D04 binding remains historical audit context, not a dependency on the in-progress repair.

No files under `src/` or `tests/` are changed. No fixture is installed under `tests/`. No real data, media, provider, model, network, credentials, or backend is named or accessed. No model/provider/media identity is asserted.

## Fixed identity and observation rules

- Comparison IDs, attempt IDs, query IDs, candidate IDs, representation IDs, vectors, judgments, and any literal expected rankings are recorded in `valid-cases.json` and `invalid-cases.json`.
- `occurred_at` is the literal `SYNTHETIC_FIXED`; it is fixture content, not a clock reading. `wall_time_ms` is `null`.
- Backend, runtime, and resource observations are `NOT_OBSERVED` in every case. The V05 failure is a synthetic event with `measurement: null` and `measurement_status: NOT_OBSERVED`.
- Identity claims use `NONE` for provider, model, and media. Prohibited claims are listed per case.
- IDs remain stable across repeated use of a case. V06 intentionally reuses its fixed logical comparison and attempt IDs across two separate output roots; only the root/copy labels differ.
- Judgments are stored as expected-oracle data. A future harness must not expose them to candidate production or ranking; it may release them only after candidate records and rankings are frozen.

## Fixture sets

`valid-cases.json` contains six audit-aligned cases:

1. `V01_ONE_AXIS_POSITIVE` — one declared changed axis, disjoint sources, fixed vectors, literal rankings, and a positive synthetic `macro_hit_at_1` delta of `1.0`.
2. `V02_TIE_NO_FABRICATED_SUPERIORITY` — each candidate's dot product is `0.8` in both arms; literal tie order is candidate-a then candidate-b by UTF-8 bytes; equal arm values and no superiority claim define “neutral.” The `0.0` delta is still below `min_delta=0.5`, so the valid synthetic disposition is `QUALITY`, not a pass.
3. `V03_PARTIAL_COVERAGE` — one explicit `OMITTED` row carries fixture-level reason `DECLARED_SYNTHETIC_OMISSION_NO_VECTOR_REQUESTED` (separate from the D03 failure field), and one explicit `FAILED` row retain null score/rank; the single-query denominator stays fixed.
4. `V04_VALID_QUALITY_FAILURE` — protocol validity stays `VALID`; the literal delta is `-1.0` and outcome class is `QUALITY`.
5. `V05_VALID_RESOURCE_FAILURE` — one frozen `RESOURCE_OPERABILITY` event has `occurred_at="SYNTHETIC_FIXED"`; resource measurements remain `NOT_OBSERVED`.
6. `V06_DETERMINISTIC_REBUILD_PAIR` — two independent output roots replay the same frozen fixture identity with literal ranking/report expectations.

`invalid-cases.json` contains one isolated mutation for each accepted audit boundary: multi-axis comparison, pinned-control mismatch, source overlap, label leakage declaration, incompatible semantic space, policy ineligibility, fabricated backend/runtime/resource observation, and post-freeze mutation. Each names the fixed base fixture and explicit IDs, and expects `INVALID_PROTOCOL`, null primary value, empty arm values, and no outcome claim. No ranking is produced for an invalid case.

## Oracle independence

Expected rankings and scores are literal data, not computed from the production ranker. For the two-dimensional unit vectors, the listed scores are independently specified dot products: basis-vector matches yield `1.0`, orthogonal pairs yield `0.0`, and `[1,0] · [0.8, ±0.6]` yields `0.8`. The V02 tie order follows the accepted audit's UTF-8 candidate-ID rule. Judgments are compared only after rankings are fixed. Expected arm values and deltas are also literal; for `macro_hit_at_1`, the sole frozen query contributes `1` when a relevant candidate is in rank 1 and `0` otherwise.

This documentation does not establish that a future implementation agrees with these oracles. A future implementation must independently recompute rankings/reports and be checked against the literals.

## Canonical JSON bodies and digests

`golden-digests.json` stores each canonical JSON body as `canonical_json` and freezes its SHA-256 for each complete document, each case object, and each valid case's ranking oracle. Canonicalization is UTF-8 JSON with recursively sorted object keys, compact separators, preserved array order, finite JSON numbers only, and no trailing newline in the hashed body. The canonicalization parameters are repeated in `golden-digests.json` so a future verifier can reproduce each digest without relying on file formatting.

## Later execution gates retained from the accepted audit

- Reconcile the exact D02 implementation/capability boundary before execution; image/video-reference declarations do not imply execution or fallback.
- Reconcile exact D03/D04 candidate contracts at future launch. Do not consume the repaired D04 candidate unless separately authorized and bound.
- Resolve or narrowly bound D04 volatile-field normalization before using it for run-dependent identity claims. These fixtures freeze timestamps and attempts, so they make no general normalization claim.
- Keep future invocation generated-only and fail closed for REAL mode.
- Treat the packet as protocol-readiness material only: no benchmark result, real quality claim, winner, recommendation, or Gate promotion.
