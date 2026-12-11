# T7a — Deterministic terminology lookup

## Scope and ownership

Implement offline exact-term lookup in the existing `query_modality.py` seam. Root is the sole writer for this candidate. Preserve the user’s query verbatim and return canonical French term suggestions separately. Handle curated Turkish spelling variants, explicit standalone `arabesk` ambiguity, and unknown open-vocabulary phrases. No fuzzy ranking, multi-query fusion or external AI is included.

## Baseline and contract

- Canonical repository: `Centaurioun/video-intelligence-pipeline`.
- Exact base: `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`.
- Root tree: `43f0677bea9689419f2997025a3796cf6d22f57a`.
- Existing source blob: `src/vip_fvs/query_modality.py` → `7db721771a0cadfa0961ef6ce1f6386c17604878`.
- Applicable rulings: `VIP-P1-ADR-005` and `VIP-P2-ADR-001`.
- Consumes text queries; produces a lookup key, status, canonical suggestions and unchanged original query.
- Candidate commit: `95c78b12fd3ac7c50b3d43d6467fb5f6e5f6dec9`, published on `codex/vip-phase2-continuous-implementation`.

## Files

- `src/vip_fvs/query_modality.py`: Unicode lookup normalizer, result/status types, curated exact alias table and resolver; existing query envelope behavior remains unchanged.
- `tests/vip_fvs/unit/test_query_terminology.py`: standard-library `unittest` assertions for composed/decomposed Unicode, aliases, ambiguity, canonical spelling and unknown phrases.

## Verification

- RED: the new test file failed before implementation because the resolver and normalizer exports were absent (5 test methods; 12 error cases including subtests).
- GREEN: `PYTHONPATH=src python3 tests/vip_fvs/unit/test_query_terminology.py` passed (5 tests).
- Syntax: `python3 -m py_compile src/vip_fvs/query_modality.py tests/vip_fvs/unit/test_query_terminology.py` passed.
- Independent review found that decomposed canonical text was initially classified as an alias. NFC comparison and a regression assertion closed that finding; review then reported no further findings and the focused test passed again.

## Limits

The candidate is published but remains `UNVERIFIED_CANDIDATE`. Tests ran against a partial verified source snapshot using system Python 3.14.9 and the standard library. `pytest` is unavailable in this interpreter, and the snapshot excludes the package initializer, the rest of VIP and existing regressions. No full suite, package-level integration, retrieval-quality comparison, model/runtime qualification or private-data operation is claimed.

