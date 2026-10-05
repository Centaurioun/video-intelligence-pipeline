# H3-B05 T2 exact F2 verification receipt

- TASK: `H3-B05-MANIFEST-V2-T2-F2-EXACT-CANDIDATE-VERIFICATION`
- STATUS: `VERIFIED_PASS`
- F1_BASE_SHA: `59b5c7546ee05306547fa734447db3f6988cdae5`
- F2_CANDIDATE_SHA: `a90f9d6b16d170c7f6a2f4c3f7ad01f14afe6673`
- F2_CANDIDATE_TREE: `d54183779b9ee63cce193193408a2b8ec53b52fc`
- F2_PRODUCT_BLOBS: parser `12914827dd15caf19927c4c3062c7a9d6cdec5d9`; tests `a602a001a93131d63f5aa0f77257b673e4b1461e`
- CANDIDATE_TO_EVIDENCE_DELTA: `f3ef3ddfcd536566248bf180ba06343bb070f3c7`; only `docs/agent-runs/run-20261005-h3-b05-manifest-v2-t2/receipt.md`
- CHANGED_PATHS: F1..F2 exactly parser and its test module; this verification branch adds only this evidence directory.
- PARSER_API: all four required public interfaces and all six requested digest helpers exist.
- VERSION_DISPATCH: only exact v1/v2 literals accepted; missing, malformed, unknown, disabled v2, duplicate keys, invalid UTF-8/JSON, non-object, and non-finite numeric payloads refuse. Refusals precede v2 schema/path access.
- V1_PRESERVATION: PASS; byte-preserving input and separate raw SHA-256; historical aggregate `weights_sha256` remains under the v1 field without v2 relabeling; nested unknown properties fail closed.
- V2_SCHEMA_BINDING: PASS; exact F1 schema digest is pinned and mismatch refuses; structural checks in `review.md`.
- DIGEST_VECTOR_VERIFICATION: PASS; all supplied raw, set, role, source/release, sorted multi-record, full manifest, generation-change, and historical raw vectors independently recomputed with Python standard library.
- CANONICAL_JSON_VERIFICATION: PASS; delegates to existing `model_space.canonical_json` and output matches exactly.
- SEMANTIC_SPACE_REGRESSION: PASS; frozen `space_id` `2252832543452e1f8d4dd996bce7696be77b4a88f58a693fa68975eacc0966ce`; `model_space.py` unchanged from F1.
- FOCUSED_TESTS: 61 passed, 0 failed, 0 skipped, 0 xfailed.
- MODEL_SPACE_TESTS: 39 passed, 0 failed, 0 skipped, 0 xfailed.
- COMPILEALL: passed.
- DIFF_CHECK: `git diff --check F1 F2` passed.
- SECRET_SCAN: exact F2 tracked tree had no high-confidence credential/private-key matches; workspace verifier secret subcheck also passed.
- WORKSPACE_VERIFIER: exit 1 with three non-candidate findings: execution worktree is not `main`; reference-pack source/map integrity check fails; prototype `.env.local` is absent/not ignored. Full output retained at `workspace-verifier.txt`. These do not indicate F2 product defects.
- CODE_REVIEW: no Critical or Important finding for Task 2 scope; see `review.md`.
- PROBLEMS: none affecting Task 2 candidate acceptance. Workspace-verifier baseline findings are recorded above.
- DURABLE_HANDOFF: this receipt plus identity, independent calculations, transcripts, workspace verifier output, and review memo are committed in this evidence directory.
- PUSH_STATUS: non-force push succeeded; final receipt checkpoint will be pushed after this update and verified by post-push fetch/HEAD equality.
- UNLOCKS: `H3-B05-MANIFEST-V2-T3-EXACT-SOURCE-RELEASE-TREE-VERIFIER` after successful evidence push. T3 is not started here.
- NEXT_ACTION: downstream owner may start T3 only as a new separately authorized task.

Forbidden actions were not taken: no parser/test repair, Task 3 implementation, model execution, downloads/provider lookups, archive media, benchmark, release publication, canonical-main integration, Gate promotion, controller/Atlas mutation, or destructive Git operation.
