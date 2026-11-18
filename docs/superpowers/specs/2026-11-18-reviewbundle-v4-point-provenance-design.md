# ReviewBundle v4 POINT provenance design

**Status:** Design candidate for owner review. No implementation is authorized by this file alone.

**Context:** `VIP/NONHUMAN-PRODUCT-COMPLETION/01`, P40 generated retrieval-to-preview integration. The owner directed H0 to follow the public ChatGPT architecture ruling as the owner's decision. The ruling recommends a narrow additive ReviewBundle v4 for a typed POINT retrieval candidate; the current v3 contract cannot represent that point faithfully.

## Goal

Connect a generated retrieval result to the existing E01–E05 synthetic editorial path while preserving three separate claims:

1. Retrieval identifies a nonbinding candidate at a source-native POINT.
2. E01 independently measures and validates an explicitly requested source region against source bytes.
3. An explicit editorial decision fixture selects whether the measured region enters a versioned plan.

The candidate POINT never supplies or implies an edit boundary.

## Current contract and gap

ReviewBundle v1–v3 use closed payload shapes. The candidate record requires `semantic_interval`; v3 has no typed POINT location field. `refinement_adapter._candidate_record` supplies an internal `0..1` semantic-window placeholder to satisfy the Gate-3 ingress shape and retains the upstream claim in `original_claim`. This placeholder is not source timing evidence, but v3 cannot distinguish it from the candidate's required semantic interval at the bundle boundary.

The current `refine_requested_candidate` path requires an explicit `requested_pts` interval and binds the request to the source revision, digest, stream and rational timebase. The fixture plan builder reloads a validated bundle and requires an explicit `SYNTHETIC_HUMAN` decision. These E01–E05 boundaries remain in force.

## Approaches considered

1. **Keep P40 blocked.** Preserve all current contracts and report the disconnected journey as `BLOCKED_CONTRACT`. This is safest if additive v4 is outside owner scope, but leaves the authorized generated product journey unconnected.
2. **Relax v3 or overload its interval.** Rejected. It changes a closed historical contract and would let a point or placeholder appear to be semantic timing.
3. **Add a separate v4 record contract.** Recommended. V1–v3 readers, schema files, records and digest meanings remain unchanged. V4 expresses POINT provenance separately and makes its timing interpretation explicit.

## Proposed v4 payload

V4 retains the existing ReviewBundle envelope and all required source, authorization, query, generation, refinement and presentation evidence. It introduces one closed `candidate_provenance` object for a POINT candidate. The exact schema will contain:

- a provenance schema identifier and `location_kind: "POINT"`;
- `location.domain: "source_pts"`, a nonnegative integer `pts`, and a positive rational timebase;
- a candidate assertion reference and digest binding to the existing candidate identity;
- relational checks that the candidate source revision, source digest, stream, query and generation match the corresponding bundle sections;
- `evidence_class: "MATCHED"` and `binding_eligible: false` for the retrieval claim.

For V4 POINT bundles, `candidate.semantic_interval` is `null`. V1–v3 keep their existing required interval and validation unchanged. The V4 schema rejects extra keys, malformed or negative PTS, invalid timebases, changed candidate/source identity, any non-MATCHED candidate class and any attempt to make retrieval evidence binding-eligible.

`candidate_provenance` is included in V4's dependency digest as well as the record digest. Changing the locator or its binding therefore invalidates the bundle and every downstream artifact that depends on that bundle.

## Data flow and authority boundaries

1. A generated index/query run emits the typed `MATCHED` POINT candidate and its retrieval provenance.
2. A separate caller-supplied `RefinementRequest` names the source, selected stream and explicit integer PTS interval. The POINT is not used to derive this interval. The request records the candidate assertion reference and binds source revision, source digest and rational timebase.
3. E01 probes only the generated fixture and emits independently measured source-native evidence. It refuses missing, ambiguous, contradictory or stale source timing.
4. A V4 ReviewBundle stores the unchanged POINT provenance separately from the E01 measured interval. Save/reopen verifies canonical bytes, schema, record/dependency digests and current E01 byte authority.
5. E02 requires the existing explicit `SYNTHETIC_HUMAN` fixture decision. The fixture marker is test data, never real reviewer identity or Owner consent.
6. E03 creates/reopens a versioned plan bound to the bundle, measured refinement and fixture decision.
7. E04 renders only generated media through the existing bounded preview path. The result stays nonproduction and export-ineligible.
8. E05 verifies source, plan, output, QC and receipt identities; mismatch or tampering fails closed.

No sub-second timestamp is fabricated. POINT PTS, requested PTS interval, measured interval, display seconds, proxy coordinates and rendered output coordinates remain distinct.

## Compatibility

- Add a new `schemas/vip_fvs/review_bundle.v4.json`; do not edit or replace `review_bundle.json`, `review_bundle.v2.json` or `review_bundle.v3.json`.
- V4 is additive. Existing v1–v3 records continue to load and round-trip according to their existing rules; their bytes and dependency/record digest semantics are unchanged.
- New writes for this connected path use v4. Readers fail closed on unknown versions and on a V4 record missing its POINT provenance.
- The v4 implementation may extend `src/vip_fvs/review_bundle.py` and the narrowly necessary candidate adapter/plan path. Existing caller behavior for v1–v3 must remain unchanged.

## Required generated tests

- Positive: fresh-process generated retrieval yields a POINT with exact PTS/timebase; the same candidate assertion and digest survive V4 save/reopen; a separately requested measured region enters E01; explicit fixture decision produces the versioned plan; actual generated FFmpeg/FFprobe preview, QC and receipt pass.
- Separation: candidate PTS is not used as the requested interval; `semantic_interval` is null for a V4 POINT; only measured E01 boundaries become plan timing; retrieval remains `MATCHED` and nonbinding through the flow.
- Negative: reject point-to-interval coercion, missing/implicit region request, changed source revision/digest/stream/generation, altered candidate provenance, invalid PTS/timebase, digest mismatch, stale refinement/plan, rejected decision, and export-authority escalation.
- Compatibility: all existing v1–v3 schema, persistence, editorial and plan tests pass unchanged.
- Test media and outputs are generated in disposable temporary directories. No actual archive or private review media is read, copied or published.

## Scope and non-goals

This change only connects the already implemented local generated-fixture product flow. It does not add image/video reference execution, a new model or provider, real-media access, actual human approval, owner authorization, an edit/export pipeline, Gate promotion or production readiness. It does not alter shared canonical contracts or historical ReviewBundle schemas.

## Decision and implementation gate

The owner has approved following the ChatGPT ruling as the owner's decision: use the narrow v4 approach if the existing source-only goal permits the exact additive contract and current contracts are preserved. The v1–v3 invariants above remain hard requirements. Before code changes, review this written spec and produce an implementation plan. If a required v4 field or consumer would change the meaning of E01–E05, stop and report the conflict rather than weakening the authority boundary.
