# Independent T1 schema review (VERIFY-02)

**Disposition: PASS**

Reviewed exact candidate `59b5c7546ee05306547fa734447db3f6988cdae5`, tree `cf8dd703ac83f3086f43820a8d4ca91adef6f753`, against approved plan HEAD `734d85b9bbb7e975af231240488907135fbd2856` and design commit `2cd4e7393c15b216ce155a7418c955963423d2f3`, including field map, digest model, and attack matrix. Review scope was the candidate schema/test files and frozen v1 schema comparison. No product changes made.

## Findings

No blocking or non-blocking findings for T1's structural-freeze scope.

- **Prior finding resolved:** both `source_file_set` and `release_file_set` require at least one `runtime_weight` via `contains`/`minContains: 1` (`/properties/source_file_set/allOf/6`, `/properties/release_file_set/allOf/6`). Each set requires exactly one of each of the six approved processor paths (`.../allOf/0` through `.../allOf/5`, each `minContains: 1`, `maxContains: 1`); the file-record conditional limits `runtime_processor_tokenizer_asset` to those six names (`/$defs/role_file_record/allOf/0/then/properties/relative_path/enum`).
- **V1 preserved:** the frozen v1 schema has no diff from the exact implementation base; its version and aggregate `weights_sha256` contract remain untouched.
- **Roles and digest separation:** file role enum is exactly `runtime_weight`, `runtime_processor_tokenizer_asset`, `auxiliary_evidence` (`/$defs/role_file_record/properties/role/enum`). Required v2 raw weight, weight-set, processor, preprocessing, full-release, and `space_id` fields are separately named; there is no v1-style `weights_sha256` alias.
- **Separate sets and transform shape:** source and release arrays are distinct required properties and use role-tagged records. Transformation is a required nullable reference; its non-null object binds immutable-manifest reference/hash and both set digests. The null-only-if-identical-set condition is explicitly documented at `/properties/source_release_transformation` and `/$defs/source_release_transformation` as an extension annotation. That relation is semantic and requires a future verifier; T1 correctly does not implement verification.
- **Closed shape/version/digests:** top-level and every declared nested object are closed with `additionalProperties: false`; version and authority expected-version use the exact v2 literal, without fallback. Digest definitions use `^[0-9a-f]{64}$`; expected authority bindings include schema, role assignment, source/release digests, and nullable transform-manifest digest.
- **Approved-design alignment:** required field names and identity/digest distinctions match the approved field map and digest model. The tests map their covered structural cases to attack-matrix A01, A02, A05, A08, A10–A12, A19, A20, and A22; they explicitly limit themselves to schema shape.
- **Post-completion docs:** no post-completion-only material was used as authority or appears in this candidate. Review relied only on the exact approved plan/design and candidate/v1 files.

## Checks

- `git diff --quiet <base>..HEAD -- <frozen-v1-schema>`: passed (unchanged).
- `python3 -m json.tool schemas/protected-model-release-manifest.v2.json`: passed.
- `python3 -m py_compile experiments/persistent_local_index/tests/test_model_release_manifest.py`: passed.
- `git diff --check <base>..HEAD`: passed.
- Focused pytest was not run: the prescribed `.venv/bin/python` does not exist in this review worktree; no alternate project environment was available. No dependencies were installed.
- Changed paths at reviewed HEAD are limited to `schemas/protected-model-release-manifest.v2.json` and `experiments/persistent_local_index/tests/test_model_release_manifest.py`.

## Durable handoff

PASS for F1 structural review at the exact candidate above. This is schema-shape review only; it does not claim parser, transformation, filesystem, admission, or later-task verification. No T2 work was started. Reviewer worktree remains clean apart from this assigned memo.
