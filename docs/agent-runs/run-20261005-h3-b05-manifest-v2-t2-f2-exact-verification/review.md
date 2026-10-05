# Exact F2 read-only review

Candidate: `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673` (`d54183779b9ee63cce193193408a2b8ec53b52fc`). Reviewed parser implementation, exact pinned v2 schema, exact test module, F1 design/plan contracts, and unchanged `model_space.py`.

## Findings

No Critical or Important finding in the bounded Task 2 parser/API/digest scope. No code or test repair was performed.

## Adjudication

- Version dispatch is literal for v1/v2; duplicate keys, malformed/unknown/missing/disabled versions are rejected. Focused tests prove refusals occur before any `Path.read_bytes/read_text` call; additional direct refusal checks are in `independent-checks.txt`.
- Schema bytes are pinned by the parser constant and an independent SHA-256 check; a deliberately mismatched in-memory pin is refused as `V2_SCHEMA_CONTRACT_MISMATCH`.
- V1 parses as its own closed historical structure and keeps `weights_sha256` under that name and meaning; original bytes and their raw SHA-256 are separate fields. No historical artifact was reconstructed or edited. The historical schema blob hash matches the supplied SHA-256.
- V2 structural rules cover closed objects, three exact roles, six processor/tokenizer paths, runtime weight membership, lowercase SHA-256, sorted UTF-8 paths, duplicate/collision/path refusal, single release runtime-weight raw digest nullability, and exact source/release projection equality for a null transformation.
- Digest helpers use separate projections and established canonical JSON. Independent standard-library golden calculations reproduce every supplied vector, including the full-manifest omission and generation-change vector; raw-file SHA-256 differs from the one-file weight-set digest.
- `canonical_manifest_json` calls the existing `model_space.canonical_json`; the `model_space.py` bytes are unchanged from F1 and the fresh semantic-space projection yields the frozen `space_id`.
- The exact parser and model-space suites pass; compileall and `git diff --check F1 F2` pass.
- Reviewed code performs no model loading/inference, download, provider request, publication, or mutation of product artifacts.

Task 3 file-tree scanning, byte verification, transformation authorization, and publication behavior are outside this candidate and remain unverified here. This review does not authorize starting Task 3.
