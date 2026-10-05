# H3-B05 Manifest v2 T2 receipt

- Task: `H3-B05-MANIFEST-V2-T2-PARSER-AND-DIGEST-DISPATCH`
- Status: `T2_BUILD_GREEN`
- Approved plan: `docs/superpowers/plans/2026-10-05-h3-b05-protected-model-release-manifest-v2-implementation-plan.md`
- Plan head: `734d85b9bbb7e975af231240488907135fbd2856`
- F1 product base: `59b5c7546ee05306547fa734447db3f6988cdae5`
- F2 candidate: `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`
- F2 tree: `d54183779b9ee63cce193193408a2b8ec53b52fc`
- Changed product/test paths:
  - `experiments/persistent_local_index/model_release_manifest.py` (blob `12914827dd15caf19927c4c3062c7a9d6cdec5d9`)
  - `experiments/persistent_local_index/tests/test_model_release_manifest.py` (blob `a602a001a93131d63f5aa0f77257b673e4b1461e`)
- F1 v2 schema consumed: blob `66a23d67080be8f5cbb2cd36effe02a4af08d8d9`; SHA-256 `9acf61218db300d305c898b4f988893aa96284277f062518094470aa24ddc994`.
- Historical v1 schema reference: blob `981977e06e0e3154b770739bf7523c1e477523dc`; SHA-256 `8a9e519b5f8b880acf97febf0fb9ec10774e493c64a8793c2176a5da4a69086a`.

## API and behavior

Public API: `load_release_manifest(raw: bytes, *, enable_v2: bool) -> V1Manifest | V2Manifest`, `load_v1_manifest(raw: bytes) -> V1Manifest`, `load_v2_manifest(raw: bytes) -> V2Manifest`, `canonical_manifest_json(value: object) -> bytes`, `compute_raw_weights_content_sha256`, `compute_weight_set_manifest_digest`, `compute_role_assignment_digest`, `compute_source_file_set_digest`, `compute_release_file_set_digest`, and `compute_full_release_manifest_digest`.

Dispatch accepts only exact `protected-model-release-manifest.v1` and `.v2` literals. Missing/malformed/unknown versions, duplicate JSON keys, and disabled v2 fail closed before v2 schema/path access. There is no fallback. V1 retains original input bytes and historical `weights_sha256` meaning; it is not relabeled as a v2 digest. Canonical serialization delegates to the existing model-space canonical JSON contract.

V2 validation consumes the pinned F1 schema, adds duplicate/colliding path and ascending UTF-8 file-set path checks, and enforces schema-declared cross-field nullability: a single release runtime weight requires a raw content digest; null transformation requires identical path/role/size/SHA projections. Six digest helpers keep the raw-file, weight-set, role, source-set, release-set, and full-manifest domains distinct. The full-manifest digest omits only `full_release_manifest_digest`.

## TDD and vectors

Stub-stage RED was recorded before the initial implementation (`20 failed, 14 passed`, assertion failures against `NotImplementedError("NOT_IMPLEMENTED")`, no collection/import failures). Later review-driven regressions were added before each fix. Final cross-field regression RED: 2 failed with DID NOT RAISE; GREEN after implementation.

Golden digest vectors:

- Synthetic raw bytes `b"synthetic model bytes"`: raw SHA-256 `daa8eac9dcb9959a436b35d5dedd9a516690af96a3db00ca8125c52ef9652358`.
- One-file weight-set canonical JSON digest: `4fc4c9e6c77a783dba9006509b85cadf7adcb0af3aa230965c9359f3120d2aad` (distinct from raw bytes digest).
- Role-assignment digest: `d17a7837daaae787a0e95fecfcb51a88278f5c912bfa47f3162d976b0c6ac2d5`.
- One-file source-set and release-set digests: `7ca72229a796243c3c3ed96fff9b3c8221f8b0e1305bf4f95702b75c27b8ee9a`.
- Sorted multi-record source-set digest: `7956014d63dfd4696d72903f6d0fde35e71e88a229a8c6db4d961aac1c4a6982`.
- Full manifest digest with only its self-digest omitted: `c5b7a3ec9e123d696c5f38d6aeca28f19d8e1b9b0ece838fff284b78552fdd45`.
- Generation-change vector: `71710feda06787d815b096a9ab5579409f687ecfee1343446dca3ccab3143e6e`.
- Historical one-file raw digest: `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`; regression proves it is not interchangeable with the weight-set digest.
- Existing nine-field SemanticSpace projection ID: `2252832543452e1f8d4dd996bce7696be77b4a88f58a693fa68975eacc0966ce`; `model_space.py` and its algorithm are unchanged.

## Verification and review

- `PYTHONPATH=experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_model_release_manifest.py` — 61 passed.
- Same command for `experiments/persistent_local_index/tests/test_model_space.py` — 39 passed.
- `python3 -m compileall -q experiments/persistent_local_index/model_release_manifest.py experiments/persistent_local_index/tests/test_model_release_manifest.py` — passed.
- `git diff --check` — passed.
- Exact write-domain audit: exactly the two authorized product/test paths differ from F1; `model_space.py` unchanged.
- High-confidence tracked-secret scan — passed, no tracked-file matches.
- Feature review of exact F2 — BUILD_GREEN Yes; no Critical or Important findings. Review included literal dispatch, duplicate-key fail closed, v1 preservation, digest separation, canonical JSON, one-file projection, unchanged SemanticSpace, pre-path refusal, cross-field rules, and authority boundaries.
- Full `scripts/verify-workspace.sh` — failed on known unrelated repository conditions: local branch is not `main`; reference-pack source/map integrity check; prototype `.env.local` absent or not ignored. The verifier's high-confidence tracked-secret scan passed. No unrelated state was modified to address these failures.

## Durability and unlock

Execution branch: `implementation/h3-b05-manifest-v2-t2-parser-digests-20261005`. Candidate is based on F1 product SHA, not verification evidence. Evidence is stored only in this new run directory. After evidence commit and final fetch, push this branch non-force and require local execution head to equal its remote head. This receipt does not authorize Manifest-v2 Task 3; it unlocks one exact F2 verification task only.
