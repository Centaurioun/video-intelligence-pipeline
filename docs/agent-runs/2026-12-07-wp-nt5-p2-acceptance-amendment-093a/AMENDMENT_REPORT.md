# Ruling 093A — P2 Acceptance Amendment

## Disposition

Applied the three authorized test/planning corrections on the isolated lane based on `395b795462649033731f7939b2505f514748bd92`. No production implementation or source file was changed. The work is limited to the P2 test, P2 plan, and this compact evidence directory.

## Corrections

1. **Scope baseline:** `LexicalScope` rejects `VIDEO_WINDOW` in its constructor. A dedicated passing test records this baseline protection. P2 rejection cases continue to construct incompatible generation, semantic-space, and runtime scopes and pass them to the acceptance boundary.
2. **PARTIAL metadata coverage:** A persisted active sample without a `source_objects` parent cannot represent a valid attested schema-v2 generation. The fixture no longer deletes canonical rows before attestation. A lower-level compatibility test supplies one known and one unknown synthetic metadata row to `_metadata_filter_mask`, asserts PARTIAL coverage and its eligibility mask, then mutates a separate fully attested fixture by removing canonical source rows and asserts `verify_generation_attestation` refuses the corrupted database with `PROVENANCE_ARTIFACT_DIGEST_MISMATCH`.
3. **Lock/ranking instrumentation:** AC91-04 now wraps the shared exact-ranking primitive `_exact_top_k_located_indexed`; it no longer wraps the text-only `_query_generation_with_locations_locked` orchestration. Existing lock-state checks remain around generation attestation, metadata snapshot verification, P1 media read, image encoder, ranking, candidate attribution, and reverse-order release.

## Verification

- Acceptance module: 30 collected; **27 INTERFACE_RED**, **3 passing baseline/compatibility checks**, **0 PREREQUISITE_RED** on the amended rerun. All 27 failures reach the explicit assertion that `PersistentLocalSemanticIndexEngine.query_image_reference` is not yet implemented. They are not behavioral failures. The three passes cover the existing text/similarity compatibility baseline, the baseline VIDEO_WINDOW scope guard, and PARTIAL compatibility plus corrupt-attestation refusal.
- Full pytest output: `p2_amended_acceptance_output.txt`.
- `git diff --check`: passed.
- `git diff -- src experiments`: empty.

## Prior classification record

The ruling's required pre-rerun classification was **27 INTERFACE_RED, 2 PREREQUISITE_RED, 1 BASELINE_GREEN (30 total)**. The amended test rerun above supersedes that provisional classification for this candidate; its observed result has no prerequisite failures and three passing checks.

## Boundary

This report does not claim P2 behavior, production readiness, Gate promotion, canonical-main integration, or publication. The signed checkpoint is for Lead review only. No push/publication is authorized in this lane.
