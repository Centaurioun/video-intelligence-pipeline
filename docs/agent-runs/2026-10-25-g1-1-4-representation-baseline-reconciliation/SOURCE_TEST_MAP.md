# Source and Test Map — G1.1.4 Reconciliation

All line references are at canonical base `eaa90f3b984bae84f97f0cb229521378b24b7717` unless stated
otherwise. Paths are repository-relative. This map exists so the reconciliation's classifications in
`README.md` can be checked symbol-by-symbol without re-deriving them.

**Citation convention:** line numbers refer to the base commit above. Full paths are used on first mention; a bare `model_profile.py`, `model_space.py`, `storage.py`, `search.py`, `indexer.py`, `siglip2_native.py`, `embedding.py` or `local_model.py` refers to `experiments/persistent_local_index/<name>`; a bare `cli.py`, `local_semantic.py` or `retrieval_adapter.py` refers to `src/vip_fvs/<name>`; bare test filenames refer to the directory given for them in `SOURCE_TEST_MAP.md`. The 40-hex value `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` is a model revision, not a Git commit.

## 1. Representation identity and profiles

| Symbol / file | Lines | What it does | Status |
| --- | --- | --- | --- |
| `experiments/persistent_local_index/model_profile.py` — `_PROFILE_SPECS` | `:16-26` | Exactly three closed profile ids: `vip-v1-siglip-base-224`, `vip-v2-siglip2-base-224`, `vip-v2-siglip2-so400m-384` | IMPLEMENTED |
| `model_profile.py` — `ModelProfile` dataclass | `:46-66` | Immutable profile: model id, revision, weights digest, processor assets, image size, patch size, dim, dtype, normalization, device backend, precision policy, text contract, loader family | IMPLEMENTED |
| `model_profile.py` — `validate_model_profile` | `:73-161` | Rejects unknown family/loader, non-40-hex revision, non-64-hex digest, invalid dim, unsupported V1 representation policy, malformed asset map | IMPLEMENTED |
| `model_profile.py` — `_TEXT_CONTRACT_IDENTITIES` | `:38-42` | V1 `padding=max_length`; both V2 ids literally `"<profile>:text-synthetic:v1"` | SYNTHETIC (V2) |
| `model_profile.py` — `_effective_image_preprocessing_digest` | `:164-182` | V1 digest raw byte-for-byte; V2 hashes identity mapping `vip-model-profile-semantic-identity-v1` + profile id + digest + device + precision | IMPLEMENTED |
| `model_profile.py` — `profile_semantic_space` | `:185-198` | Maps a validated profile to the persisted 9-field `SemanticSpace` | IMPLEMENTED |
| `model_profile.py` — `profile_row_width_bytes` | `:201-204` | `embedding_dim * 4` (3072 / 4608) | IMPLEMENTED |
| `model_space.py` — `SemanticSpace` | `:52-64` | 9 frozen identity fields; space id is a pure function of them | FROZEN CONTRACT |
| `model_space.py` — `semantic_space_id` | `:139-141` | `sha256(canonical_json(asdict(space)))` | IMPLEMENTED |
| `model_space.py` — `digest_processor_assets` | `:107-123` | Aggregate over six required processor assets | IMPLEMENTED |
| `model_space.py` — `digest_image_preprocessing_assets` | `:126-131` | Image-preprocessing identity digest | IMPLEMENTED |
| `model_space.py` — `TEXT_PREPROCESSING_CONTRACT` / `EMBEDDING_DIM` | `:32` / `:34-36` | V1 text contract; V1 default dimension/dtype/normalization | V1 POLICY |
| `model_space.py` — `build_generation_spec` | `:168-…` | Builds the committed generation spec from a `SemanticSpace` | IMPLEMENTED |

## 2. Storage geometry and read integrity

| Symbol / file | Lines | What it does | Status |
| --- | --- | --- | --- |
| `experiments/persistent_local_index/storage.py` — `require_committed_geometry` | `:330-351` | Single shared invariant; error order negative → row alignment → rows×width product | IMPLEMENTED (PR #160 `8bfa4b54e`) |
| `storage.py` — `reconcile_vector_tail` | `:354-…` | Fails closed before tail truncation/repair; caller `:369` | IMPLEMENTED |
| `storage.py` — `append_source_segment` | `:444-…` | Validates committed geometry before append; caller `:468` | IMPLEMENTED |
| `storage.py` — `memmap_committed_prefix` | `:564-…` | Exact committed-prefix memmap; caller `:573`; no non-test caller yet | IMPLEMENTED |
| `experiments/persistent_local_index/indexer.py` — `_row_width_bytes` | `:61-66` | Width derived from `spec.space.embedding_dim` for every write path | IMPLEMENTED |

## 3. Query geometry and cross-space refusal

| Symbol / file | Lines | What it does | Status |
| --- | --- | --- | --- |
| `experiments/persistent_local_index/search.py` — `open_generation_for_query` | `:421-…` | Query-open; calls `require_committed_geometry(..., live_spec.space.embedding_dim * 4)` at `:457-459`; manifest-ahead and short-file refusals `:461-471` | IMPLEMENTED (PR #160) |
| `search.py` — committed-prefix read | `:473-474`, `:483-485`, `:582-586` | Live width derived `:473-474`; committed-prefix read block `:483-485` (opened `:483`, `np.memmap` `:485`); query-dimension re-check block `:582-586` | IMPLEMENTED |
| `src/vip_fvs/semantic_index.py` / `src/vip_fvs/coordinator.py` | `:46`,`:52` / `:168`,`:201` | `coordinator.py:168`,`:201` bind index/query to the checked runtime's embedders rather than globals; the `semantic_index.py:46`,`:52` lines are one-line delegations to that runtime | VERIFIED_NO_CHANGE |

## 4. V2 session source boundary (no authentic runtime)

| Symbol / file | Lines | What it does | Status |
| --- | --- | --- | --- |
| `experiments/persistent_local_index/siglip2_native.py` — module docstring/imports | `:1-26` | Declares source-only scope; imports only stdlib + numpy + `model_profile`; no torch/transformers | IMPLEMENTED |
| `siglip2_native.py` — `AUTHENTIC_SESSION_REQUIREMENTS` | `:39-48` | Eight-item acceptance checklist (tokenizer ids, preprocessing binding, pooling, precision, device, offline flags, before/after digest binding); inert data, not enforcement | ACCEPTANCE CHECKLIST |
| `siglip2_native.py` — `create_adapter` | `:88-102` | Injected-factory adapter for synthetic sessions; rejects non-`siglip2` profile (`SIGLIP2_PROFILE_REQUIRED`) | IMPLEMENTED |
| `siglip2_native.py` — `Siglip2Session` Protocol | `:111-…` | `profile`, `runtime_identity`, `authentic`, `encode_image_paths`, `encode_texts` | IMPLEMENTED |
| `siglip2_native.py` — `open_siglip2_session` | `:167-229` | Validates profile/root/device; no default loader (`SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required`, `:200-203`); `authentic=True` refused (`SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE`, `:223-226`) | IMPLEMENTED |
| `siglip2_native.py` — device map | `:28-32`, `:158-164` | Profile-declared device; no silent CPU fallback | IMPLEMENTED (source) |

## 5. Product-facing FVS/CLI interfaces

| Symbol / file | Lines | What it does | Status |
| --- | --- | --- | --- |
| `src/vip_fvs/cli.py` — `--model-profile-json` flags | `:411`, `:431`, `:445` | Profile selection surface on `index-local` / `query-local` / `query-multi` | IMPLEMENTED (fake-only) |
| `cli.py` — `_fake_profile_runtime` | `:580-600` | Builds synthetic profile runtime via `embedding.build_fake_profile_runtime` | IMPLEMENTED |
| `cli.py` — `_product_runtime` | `:603-686` | fake/real dispatch; `MODEL_PROFILE_JSON_REQUIRES_EXPLICIT_FAKE_MODE` `:615`; `FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS` `:618`; `REAL_MODE_EXPLICIT_INPUTS_REQUIRED` `:633`,`:659`; `REAL_RUNTIME_MUST_NOT_BE_FAKE` `:680`; `LOCAL_RUNTIME_IDENTITY_MISMATCH` `:685` | IMPLEMENTED (V1 only) |
| `cli.py` — `_real_runtime` | `:689-706` | Builds the V1 `LocalModelSpec` + `SemanticSpace` + checked runtime; **no V2 branch** | PENDING (G1.2.4) |
| `cli.py` — vertical-slice guards | `:231`, `:886`, `:900` | Fake/real ambiguity and explicit-input refusals added after PR #160 base; additive only | IMPLEMENTED |
| `src/vip_fvs/local_semantic.py` — `CheckedLocalSemanticRuntime` / `checked_runtime` | `:41-70` / `:73-99` | Provenance-carrying wrapper; does not discover/import/download models | IMPLEMENTED |
| `local_semantic.py` — `build_local_semantic_runtime` | `:102-131` | Real path rejects `fake=True` (`REAL_RUNTIME_MUST_NOT_BE_FAKE`) | IMPLEMENTED |
| `src/vip_fvs/retrieval_adapter.py` — fake space / retrieve | `:104-116` / `:148-205` | Synthetic space identity; explicit embedders authoritative; no fake fallback on real path | IMPLEMENTED |
| `experiments/persistent_local_index/local_model.py` — `LocalModelSpec` / `validate_local_model` | `:25` / `:100-147` | V1 model root validation, digest and revision checks | IMPLEMENTED |
| `local_model.py` — `open_local_model` / `_load_runtime` | `:150-165` / `:177-185` | Loads only via injected loader; compat API always raises `LOCAL_MODEL_RUNTIME_UNAVAILABLE` | IMPLEMENTED |
| `experiments/persistent_local_index/embedding.py` — `load_session` | `:82-109` | Verifies checkpoint SHA-256 before load; explicit MPS with no silent CPU fallback | IMPLEMENTED (V1) |
| `embedding.py` — `build_fake_profile_runtime` | `:152-196` | Synthetic vectors + `runtime_identity = vip-profile-fake/v1:<profile_id>`, `fake=True` | SYNTHETIC |

## 6. Test map

| Test file / node | Count | What it pins | Status |
| --- | --- | --- | --- |
| `experiments/persistent_local_index/tests/test_read_geometry_refusal.py` | 8 | `:106` memmap rows/bytes disagreement; `:128` 1152 wider rows; `:152` query-open disagreement; `:178` query-open 1152; `:205` negative committed counts; `:227` valid 768 exact prefix; `:256` valid 1152 exact prefix; `:282` empty generation | PASS (PR #160 `8bfa4b54e`, `53d2872cd`) |
| `experiments/persistent_local_index/tests/test_siglip2_session.py` | 26 | No default loader (`:135`), non-siglip2 profile (`:167`), relative/missing root, device disagreement, non-callable loader, incomplete session, missing identity, authentic refusal, profile declaration mismatch | PASS (PR #160 `4815ff0ce`) |
| `experiments/persistent_local_index/tests/test_siglip2_native.py` | 15 | Pre-existing synthetic adapter contract (T4-SYN) | PASS |
| `experiments/persistent_local_index/tests/test_model_profile.py` | 42 | `:19-97` `_profile` fixture (V1 branch `:28-53`; V2 synthetic branch `:54-97`); `:100` V1 space recreation node = `3840a0f4…` (space-id equality assertion at `:124`); `:127` V1 vs V2-Base 768 never match (non-equality assertion at `:131`); V2 fixtures are synthetic placeholders | PASS |
| `experiments/persistent_local_index/tests/test_storage.py` | 33 | Committed-geometry invariant incl. `:534`,`:551`,`:568`,`:588` | PASS |
| `experiments/persistent_local_index/tests/test_search.py` | 28 | Query-open and search behavior | PASS |
| `experiments/persistent_local_index/tests/test_indexer.py` | (suite) | `:76` 1152-D indexing uses profile-derived row geometry | PASS |
| `tests/gate1/unit/test_ranking.py` | 10 | `:86` cross-space comparison refusal / ranking invariants | PASS |
| `tests/vip_fvs/integration/test_product_index_query.py` | 28 | `:104` fake V2-Base 768 CLI selects its own space and width; `:135` profile JSON rejected without explicit fake mode; `:156` query binds to the indexed profile; `:302` fail-closed real mode | PASS |
| `tests/vip_fvs/integration/test_three_profile_synthetic_space_contract.py` | 0 | Planned T9-SYN three-profile contract test — **does not exist** | NOT PRESENT (G-5/P-B) |
| `tests/vip_fvs/integration/test_native_base_cli_contract.py` | 0 | Planned T5-SYN native/fake CLI contract test — **does not exist** | NOT PRESENT (P-D) |
| `tests/vip_fvs/integration/test_rejected_source_does_not_open_v2_model` (any file) | 0 | Planned Gate-3 refusal test — **no test definition or file exists**; the identifier appears only as a future-test name in `GATE3_CLI_HANDOFF.md:81`,`:98` and the migration plan `:38`,`:145` | NOT PRESENT (G-4) |

Suite totals at base (read-only re-run): `experiments/persistent_local_index/tests` 310 passed /
10 skipped; `tests/gate1` 211 passed; `tests/vip_fvs` 1217 passed / 1 xfailed (the xfail is an
intentional tripwire at `tests/vip_fvs/adversarial/test_temporal_evidence_v1_matrix.py:376`).

## 7. Deliberate absences (do not "fix" by re-implementing)

- No V2 product code: `grep -rn "siglip2|Siglip2" --include=*.py src/` → 0 hits at base.
- `open_siglip2_session` has zero non-test callers.
- No authentic V2 model bundle or authentic V2 receipt exists in permitted scope.
- No 1152-D product-path CLI test exists (the SO400M arm is exercised only at storage/indexer level).
- `build_fake_profile_runtime` has no direct unit test in the experiments suite; it is covered only
  indirectly through the V2-Base fake CLI seam.
