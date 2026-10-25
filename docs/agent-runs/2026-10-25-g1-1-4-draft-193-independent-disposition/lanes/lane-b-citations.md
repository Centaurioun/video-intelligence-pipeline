# Lane B — Source Citation Audit (read-only)

- **PR:** #193 · G1.1.4 Representation Baseline/Design/Task Reconciliation
- **Reviewed documents:** `.review-193/pr193/README.md` (§3–§7, §11), `.review-193/pr193/SOURCE_TEST_MAP.md` (§1–§7), spot-check of `WBS_DELTA.md` file:line cites, plus the remediation claims in `INDEPENDENT_REVIEW.md`.
- **Audit base:** `/tmp/vip-lane-b`, detached at `eaa90f3b984bae84f97f0cb229521378b24b7717`; worktree verified clean (`git status --porcelain` = 0 entries) before and after the audit. No checkout/stash/reset/clean/commit/push; no writes to either worktree; the only file written by this lane is this memo.
- **Method:** every cited `path:line`/range was opened with `sed -n` at the base tree; test-node counts were confirmed with `pytest --collect-only -q` (`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`, repo `.venv`; collect-only, no execution, no model import). Two V2 `SemanticSpace` ids were recomputed with the repo helpers (pure SHA-256, no model access). Absence claims were tested with `ls`/`grep`. No model load, inference, network, or protected-media access. Git-object/ancestry claims (SHAs, merge parents) are Lane A scope and were only checked for correct prose attribution here.
- **Verdict vocabulary:** `CONFIRMED` · `OFF-BY-N` (line range imprecise, cited content still inside/at the range) · `MISATTRIBUTED` (cited line(s) say something materially different from the claim, or a negative/status claim is wrong) · `ABSENT` (cited file/symbol does not exist at base).

## Verdict summary

| Verdict | Count |
| --- | --- |
| CONFIRMED | 165 |
| OFF-BY-N (NIT severity) | 8 |
| MISATTRIBUTED (MINOR severity) | 5 |
| ABSENT | 0 |
| **Total citation units checked** | **178** |

No `MAJOR` defect. **No §5 V1-provenance claim rests on a wrong citation** — the §5 chain (snapshot `:150`/`:152`/`:154`/`:158`, `INDEX.md:53`, `test_model_profile.py:100`/`:127`, the pilot receipt, and the recomputed digests) was verified correct at base; see §L and the explicit answer in §M.

## A. README §3 — profile inventory

| # | Citation | Claim checked | Observed at base | Verdict |
| --- | --- | --- | --- | --- |
| 1 | `model_profile.py:16-26` | exactly three closed profile ids | `_PROFILE_SPECS` = vip-v1-siglip-base-224, vip-v2-siglip2-base-224, vip-v2-siglip2-so400m-384 (224/16/768, 224/16/768, 384/14/1152) | CONFIRMED |
| 2 | `model_profile.py:5` | V2 text ids are synthetic identity labels, not tokenizer specs | docstring says exactly that | CONFIRMED |
| 3 | `model_profile.py:38-42` | V1 `padding=max_length`; V2 `<profile>:text-synthetic:v1` | exact | CONFIRMED |
| 4 | V1 space id `3840a0f4…` | value | asserted at `tests/test_model_profile.py:124`; equals frozen value | CONFIRMED |
| 5 | V2-Base space id `4e08b5c4…` | value | recomputed from synthetic fixture profile via `profile_semantic_space`→`semantic_space_id` = `4e08b5c4e1fc6c00f6a6f1142136c4bac696a2b864aedd9c4e47909c2a0531c7` | CONFIRMED |
| 6 | SO400M space id `69d73590…` | value | recomputed = `69d73590ea24500695fd839a818f0f80e0600babaa239b311bc93c07ea797374` | CONFIRMED |
| 7 | plan SO400M digest `9f4f4a49…` "recorded as `NOT_VERIFIED`" | plan labels the digest NOT_VERIFIED | plan `:26` pins the digest as frozen spike identity; only "Q8 real inference" is `NOT_VERIFIED` (`:26`) / tokenizer semantics stop at `NOT_VERIFIED` (`:188`) | **MISATTRIBUTED** (MINOR) |
| 8 | `model_space.py:52-64` | 9-field `SemanticSpace` | exact (fields 56-64) | CONFIRMED |
| 9 | `model_space.py:139-141` | `semantic_space_id` = sha256(canonical json of space) | exact | CONFIRMED |
| 10 | `test_model_profile.py:127` | V1 vs V2-Base 768 never match | exact node; non-equality assert at `:131` | CONFIRMED |
| 11 | `model_profile.py:201-204` | `profile_row_width_bytes` = dim × 4 | exact (3072/4608 derived; `embedding_dim * 4`) | CONFIRMED |
| 12 | "no V2 path hardcodes a width" | no literal 3072/4608 in source | `grep 3072\|4608 experiments/persistent_local_index/*.py src/vip_fvs/*.py` → 0 hits | CONFIRMED |

## B. README §4 — storage/query geometry

| # | Citation | Claim checked | Observed at base | Verdict |
| --- | --- | --- | --- | --- |
| 13 | `storage.py:330-351` | `require_committed_geometry(committed_rows, committed_bytes, row_width_bytes)` | exact def/return | CONFIRMED |
| 14 | same | error order negative → alignment → rows×bytes | raises at `:340` `COMMITTED_COUNTS_NEGATIVE`, `:344` `COMMITTED_BYTES_NOT_ROW_ALIGNED`, `:348` `COMMITTED_ROWS_BYTES_DISAGREE` | CONFIRMED |
| 15 | `storage.py:369` | caller in `reconcile_vector_tail` | exact (def `:354`) | CONFIRMED |
| 16 | `storage.py:468` | caller in `append_source_segment` | exact (def `:444`) | CONFIRMED |
| 17 | `storage.py:573` | caller in `memmap_committed_prefix` | exact (def `:564`) | CONFIRMED |
| 18 | `search.py:457` | caller in query-open | exact | CONFIRMED |
| 19 | `indexer.py:61-66` | `_row_width_bytes` = dim × float32 itemsize | exact; used at 233/243/296/510 | CONFIRMED |
| 20 | `search.py:457-459` | query-open calls shared invariant with live dim×4 | exact | CONFIRMED |
| 21 | `search.py:473-474` | live row width / columns | exact | CONFIRMED |
| 22 | `search.py:482-485` | committed prefix memmapped at exact shape | memmap call is at `:485`; `:482` is a blank line (block = blank/open/try/memmap) | OFF-BY-N (NIT) |
| 23 | `search.py:582-585` | query-dimension re-check | block runs `:582-586` (closing paren at 586) | OFF-BY-N (NIT) |
| 24 | `test_read_geometry_refusal.py` 8 nodes | count | 8 collected | CONFIRMED |
| 25 | `:106` | memmap rows/bytes disagreement | `def test_memmap_refuses_rows_bytes_disagreement` | CONFIRMED |
| 26 | `:128` | 1152 wider rows | `def test_memmap_refuses_1152_wider_rows_bytes_disagreement` | CONFIRMED |
| 27 | `:152` | query-open disagreement | `def test_query_open_refuses_rows_bytes_disagreement` | CONFIRMED |
| 28 | `:178` | query-open 1152 | `def test_query_open_refuses_1152_rows_bytes_disagreement` | CONFIRMED |
| 29 | `:205` | negative committed counts | `def test_memmap_refuses_negative_committed_counts` | CONFIRMED |
| 30 | `:227` | valid 768 exact prefix | `def test_valid_768_generation_still_reads_exact_committed_prefix` | CONFIRMED |
| 31 | `:256` | valid 1152 exact prefix | `def test_valid_1152_generation_query_reads_exact_committed_prefix` | CONFIRMED |
| 32 | `:282` | empty generation | `def test_empty_generation_query_reads_zero_rows` | CONFIRMED |
| 33 | `test_storage.py:534` | 1152 append 4608 B/row | `def test_1152_append_commits_4608_bytes_per_row` | CONFIRMED |
| 34 | `test_storage.py:551` | 1152 tail reconcile | `def test_1152_tail_reconciles_only_uncommitted_bytes` | CONFIRMED |
| 35 | `test_storage.py:568` | 1152 wrong width rejected | `def test_1152_wrong_width_rejected_before_write` | CONFIRMED |
| 36 | `test_storage.py:588` | 768 legacy preserved | `def test_768_legacy_append_and_restart_preserved` | CONFIRMED |
| 37 | `test_indexer.py:76` | 1152 indexing uses profile-derived geometry | exact def | CONFIRMED |

## C. README §5 — V1 provenance (load-bearing section)

| # | Citation | Claim checked | Observed at base | Verdict |
| --- | --- | --- | --- | --- |
| 38 | `03_V1_BASELINE_SNAPSHOT.md:154` | residual "exact completion-runtime applicability … remains `BLOCKED` pending permitted evidence" | verbatim at `:154` | CONFIRMED |
| 39 | `docs/INDEX.md:53` | preserved V1 anchor recorded; plan "pending owner plan review and execution method selection" | both present verbatim at `:53` | CONFIRMED |
| 40 | preserved ref `3586eeaa…` cited by `INDEX.md:53` | provenance text | exact anchor + tree in `:53`/snapshot `:150`; ancestry is Lane A scope and was not re-derived here | CONFIRMED |
| 41 | `03_V1_BASELINE_SNAPSHOT.md:150` | migration-surface code/test paths byte-identical between `748818e8…` and preserved anchor | verbatim at `:150` (trees `ad0d988f…`, `a7fbe1b0…`) | CONFIRMED |
| 42 | `test_model_profile.py:100` | V1 space identity asserted | `def test_v1_profile_recreates_preserved_semantic_space`; the full 9-field identity tuple + digest are asserted at `:103-124` (digest equality at `:124`) | CONFIRMED (NIT: exact digest assert at `:124`) |
| 43 | `test_model_profile.py:127` | never-match | `def test_v1_and_v2_base_768_spaces_never_match` | CONFIRMED |
| 44 | `docs/agent-runs/run-20260921-local-semantic-real-pilot/normalized-results.json` | authentic local V1 pilot receipt on `main` | exists; schema `vip-local-semantic-real-pilot.v1`, result PASS | CONFIRMED |
| 45 | same | device MPS | `model.device = "mps"` | CONFIRMED |
| 46 | same | 59 rows | `index.rows = 59` | CONFIRMED |
| 47 | same | 768-D | **no** dimension field in the JSON (`grep 768\|embedding_dim\|dimension` → no match); value is supported at base by `run-20261011-vip-v2-task0-plan-owner-review/owner-review-packet.md:32` ("768-D float32/L2") and `EMBEDDING_DIM=768` (`model_space.py:34`) | CONFIRMED (NIT: cite the doc, the JSON alone does not carry the dimension) |
| 48 | same | generation `648dd739…` | `index.generation_id = 648dd7391ec2a92e51aacdd20d11c4bd5c1a5c3ce88755066c819e0faa852508` | CONFIRMED |
| 49 | same | space `3840a0f4…` | `index.space_id = 3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a` | CONFIRMED |
| 50 | "seven expected files match the 2026-10-11 published per-file identities" (config `cd85b3d2…`, tokenizer `c6e405cb…`, tokenizer_config `d6423dae…`, special_tokens_map `2b6a1ff6…`, spiece `1e5036be…`) | per-file identities are published at base | **none of the five per-file digest prefixes occurs anywhere in the base tree**; only weights `2c63cb7d…`, preprocessing `d11ccb80…`, processor `4806b21b…`, space `3840a0f4…` are traceable (`03…:152`, `owner-review-packet.md:32`). The per-file list appears to come from the unmerged `artifact-identity.json`, not from a `main` document | **MISATTRIBUTED** (MINOR, traceability) |
| 51 | `digest_processor_assets` = `4806b21b…` | equals frozen value | frozen value in `03…:152`, `owner-review-packet.md:32`, and fixture `test_model_profile.py:37` | CONFIRMED |
| 52 | `digest_image_preprocessing_assets` = `d11ccb80…` | equals frozen value | `03…:152`, `owner-review-packet.md:32` | CONFIRMED |
| 53 | `semantic_space_id` = `3840a0f4…` | equals frozen value | `03…:152`, fixture `:124` | CONFIRMED |
| 54 | "bundle carries no revision sidecar; exact-directory-name rule is the documented V1 validation rule" | rule exists | `local_model.py:141-142` (`observed_revision is None and root.name == spec.frozen_revision`), `MODEL_REVISION_MISMATCH` at `:145-146` | CONFIRMED |
| 55 | `03_V1_BASELINE_SNAPSHOT.md:158` | cites the three branch review-tip commits | `:158` cites `989c1bc6…`, `634bfed4…`, `ce3f5700…` exactly | CONFIRMED |
| 56 | `03_V1_BASELINE_SNAPSHOT.md:152` (README §7 row) | historical pilot identity + "not freshly verified" | described plus "This refresh did not inspect or hash any local model asset" at `:152` | CONFIRMED |

## D. README §6 — V2 boundary

| # | Citation | Claim checked | Observed at base | Verdict |
| --- | --- | --- | --- | --- |
| 57 | `siglip2_native.py:167-229` | `open_siglip2_session(profile, model_root, *, device, loader=None)` | exact | CONFIRMED |
| 58 | `:223-226` | `SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE` on `authentic=True` | exact | CONFIRMED |
| 59 | `:39-48` | inert eight-item `AUTHENTIC_SESSION_REQUIREMENTS` | exact: 8 strings at `:40-47`, referenced only in docstring | CONFIRMED |
| 60 | `:200-203` | no default loader; `SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE:source_only_loader_required` | exact | CONFIRMED |
| 61 | `:18-26` | imports only stdlib + numpy + `.model_profile`; no torch/transformers | exact | CONFIRMED |
| 62 | `grep -rn "siglip2\|Siglip2" --include=*.py src/` → 0 hits | no V2 product surface | reproduced: 0 hits | CONFIRMED |
| 63 | `open_siglip2_session` zero non-test callers | | only definition + docstring mention; no callers | CONFIRMED |
| 64 | `cli.py:689-706` | real-mode branch builds only V1 runtime | exact (`_real_runtime` = `LocalModelSpec`+`SemanticSpace`+`checked_runtime`; no V2 branch) | CONFIRMED |
| 65 | `cli.py:613-615` | `--model-profile-json` fake-only guard | exact (`MODEL_PROFILE_JSON_REQUIRES_EXPLICIT_FAKE_MODE` at `:615`) | CONFIRMED |
| 66 | `cli.py:411`, `:431`, `:445` | flags on index-local/query-local/query-multi | exact | CONFIRMED |
| 67 | BOS/EOS `49406`/`49407` exceed "the fixture vocabulary range" | ids documented as exceeding tokenizer vocab | ids recorded in `AUTHENTIC_SESSION_REQUIREMENTS:41`; base docs describe the historical warning's `0..31999` range (`12_V2_BASE_TO_SO400M_RUNBOOK.md:17`, design spec `:112`) | CONFIRMED (NIT wording: "fixture vocabulary" is not a base-tree phrase; "historical warning's 0..31999" is) |

## E. README §7 — status table (WBS line refs + evidence refs)

All WBS line refs were checked against `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md`.

| # | Citation | Claim checked | Observed at base | Verdict |
| --- | --- | --- | --- | --- |
| 68 | `:126` | G1.1.4 item | exact | CONFIRMED |
| 69 | `:127` | V1 behavior + preserved ref + local model/runtime provenance | exact | CONFIRMED |
| 70 | `:128` | distinguish model-free profiles from incomplete V2 runtime | exact | CONFIRMED |
| 71 | `:129` | ADR-0002/Gate-B readiness + plan authority + symbols | exact | CONFIRMED |
| 72 | `:130` | exclusive ownership for shared interfaces | exact | CONFIRMED |
| 73 | `G1.2.1 :133-135` | storage geometry, width-aware, V1 preserved | exact | CONFIRMED |
| 74 | `G1.2.2 :136-137` | query geometry fail-closed, cross-space refusal | exact | CONFIRMED |
| 75 | `G1.2.3 :139` | complete Base+SO400M adapter source | exact | CONFIRMED |
| 76 | `G1.2.3 :140` | authentic tokenizer/processor/pooling/precision/device contract | exact | CONFIRMED |
| 77 | `G1.2.3 :141` | no acquisition/load/provider from source-only task | exact | CONFIRMED |
| 78 | `G1.2.4 :142-143` | product-facing runtime seam, V1 default unchanged | exact | CONFIRMED |
| 79 | `G1.2.4 :144` | source-use policy + space isolation | exact | CONFIRMED |
| 80 | `03_…:150`/`:152`/`:158`/`:154` | evidence chain | all verbatim at cited lines | CONFIRMED |
| 81 | pilot receipt | evidence | exists | CONFIRMED |
| 82 | `test_model_profile.py:100`,`:127` | identity + never-match | node starts correct (assert at `:124`) | CONFIRMED |
| 83 | `storage.py:330-351` | invariant | exact | CONFIRMED |
| 84 | 8 refusal tests | count | 8 | CONFIRMED |
| 85 | `search.py:457-458` | query-open invariant call | call spans `:457-459` | OFF-BY-N (NIT) |
| 86 | `search.py:473-474` | live width | exact | CONFIRMED |
| 87 | `search.py:582` | dimension re-check | block starts `:582` | CONFIRMED |
| 88 | `test_ranking.py:86` | cross-space refusal | `def test_rank_arm_refuses_cross_arm_and_cross_space_scoring` (+10 nodes) | CONFIRMED |
| 89 | `siglip2_native.py:18-26`,`:200-203`,`:223-226` | no-load refusals | exact | CONFIRMED |
| 90 | 26 session tests | count | 26 collected | CONFIRMED |
| 91 | `cli.py:580-706` | fake/real seam | span covers `_fake_profile_runtime:580-600` … `_real_runtime:689-706` | CONFIRMED |
| 92 | no `siglip2` in `src/` | | 0 hits | CONFIRMED |
| 93 | `test_rejected_source_does_not_open_v2_model` "absent repo-wide" | absent everywhere | **false**: identifier occurs in `docs/agent-runs/2026-10-25-gate1-v2-representation-execution/GATE3_CLI_HANDOFF.md:81`,`:98` and the migration plan `:38`,`:145` (all four line numbers correct). No test definition/file exists, which is what the report's own G-4 row and SOURCE_TEST_MAP line 88 correctly state | **MISATTRIBUTED** (MINOR) |
| 94 | `cli.py:689-706` V1 ordering only | | exact | CONFIRMED |
| 95 | `AUTHENTIC_SESSION_REQUIREMENTS` inert | | referenced only in docstring `:114` | CONFIRMED |
| 96 | "precision ids exist but unverified" | ids exist | `model_profile.py:32-37` (`v1-float32`, `siglip2-fp16-…`, `siglip2-fp32-…`, `siglip2-q4-mixed-…`) | CONFIRMED |
| 97 | `INDEX.md:53` | plan authority | exact | CONFIRMED |

Suite context in §13 (`experiments` 310 passed/10 skipped; `tests/gate1` 211; `tests/vip_fvs` 1217 passed/1 xfailed) is consistent with collect-only node counts 320 / 211 / 1218 at base; pass/skip split not re-run by this lane (execution is Lane C scope).

## F. README §11 — frozen-contract dispositions

| # | Citation | Claim checked | Observed at base | Verdict |
| --- | --- | --- | --- | --- |
| 98 | `model_space.py:52-64` | nine-field persisted identity | exact | CONFIRMED |
| 99 | `model_space.py:298-334` | validator | `validate_manifest_compatibility` (validates generation manifest incl. all nine space fields); it is the manifest-compat validator, not a standalone `SemanticSpace` validator — description acceptable in disposition context | CONFIRMED (NIT naming) |
| 100 | `model_space.py:32` | `TEXT_PREPROCESSING_CONTRACT="padding=max_length"` | exact | CONFIRMED |
| 101 | `model_profile.py:38-42` | V2 synthetic text mapping | exact | CONFIRMED |
| 102 | `storage.py:330-351` | invariant + error-code order consumed by read paths/tests | exact | CONFIRMED |

## G. SOURCE_TEST_MAP.md §1–§7

### §1 Representation identity and profiles

| # | Citation | Claim checked | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 103 | `_PROFILE_SPECS :16-26` | three closed ids | exact | CONFIRMED |
| 104 | `ModelProfile :46-71` | immutable profile fields | class body is `:46-66`; `:67-71` is blanks + `_is_digest` helper (`:69-70`) | OFF-BY-N (NIT) |
| 105 | `validate_model_profile :73-162` | rejections | exact | CONFIRMED |
| 106 | `_TEXT_CONTRACT_IDENTITIES :38-42` | V1/V2 contracts | exact | CONFIRMED |
| 107 | `_effective_image_preprocessing_digest :164-182` | V1 raw; V2 hashes identity mapping + id + digest + device + precision | exact (`_IDENTITY_MAPPING_VERSION` + 5 fields, sha256) | CONFIRMED |
| 108 | `profile_semantic_space :185-198` | 9-field mapping | exact | CONFIRMED |
| 109 | `profile_row_width_bytes :201-204` | dim×4 | exact | CONFIRMED |
| 110 | `SemanticSpace :52-64` | 9 fields | exact | CONFIRMED |
| 111 | `semantic_space_id :139-141` | sha256(canonical_json(asdict)) | exact | CONFIRMED |
| 112 | `digest_processor_assets :107-124` | aggregate over six required assets | exactly 6 in `PROCESSOR_ASSETS` (`config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `spiece.model`) | CONFIRMED |
| 113 | `digest_image_preprocessing_assets :126-131` | image identity digest | exact | CONFIRMED |
| 114 | `TEXT_PREPROCESSING_CONTRACT :32` / `EMBEDDING_DIM :34-36` | V1 policy | exact | CONFIRMED |
| 115 | `build_generation_spec :168-…` | builds committed spec | def `:168`, body to `:189` (open range) | CONFIRMED |

### §2 Storage geometry

| # | Citation | Claim checked | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 116 | `require_committed_geometry :330-351` + evidence commit `8bfa4b54e` | shared invariant | exact (commit provenance = Lane A) | CONFIRMED |
| 117 | `reconcile_vector_tail :354-…`, caller `:369` | fails closed before tail repair | exact | CONFIRMED |
| 118 | `append_source_segment :444-…`, caller `:468` | validates before append | exact | CONFIRMED |
| 119 | `memmap_committed_prefix :564-…`, caller `:573`, "no non-test caller yet" | exact prefix memmap; unused outside storage | exact; `grep` shows no non-test caller | CONFIRMED |
| 120 | `_row_width_bytes :61-66` | width from `spec.space.embedding_dim` | exact | CONFIRMED |

### §3 Query geometry

| # | Citation | Claim checked | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 121 | `open_generation_for_query :421-…` | query-open | def `:421` | CONFIRMED |
| 122 | invariant call `:457-459` | live dim×4 | exact | CONFIRMED |
| 123 | `:461-471` | manifest-ahead / short-file refusals | `MANIFEST_COMMITTED_ROWS_AHEAD_OF_SQLITE` `:461-464`, `VECTOR_FILE_SHORTER_THAN_COMMITTED` `:466-469`, `finally` `:470-471` | CONFIRMED |
| 124 | `:473-474` | live width | exact | CONFIRMED |
| 125 | `:482-485` | memmap exact shape | memmap at `:485` (`:482` blank) | OFF-BY-N (NIT) |
| 126 | `:582-585` | query-dimension re-check | block `:582-586` | OFF-BY-N (NIT) |
| 127 | `semantic_index.py :46`,`:52` | index/query delegate to checked runtime embedders | `:46` = `indexer.index_inputs(...)` delegation; `:52` = `search.query_generation(...)` delegation; the "not globals" property is realized in `coordinator.py` call sites | CONFIRMED (NIT: description is indirect for semantic_index) |
| 128 | `coordinator.py :168`,`:201` | consume `checked.image_embedder` / `checked.text_embedder` | exact | CONFIRMED |

### §4 V2 session source boundary

| # | Citation | Claim checked | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 129 | module docstring/imports `:1-26` | source-only scope declared; imports stdlib+numpy+model_profile | exact | CONFIRMED |
| 130 | `AUTHENTIC_SESSION_REQUIREMENTS :39-48` | eight-item inert checklist | 8 strings `:40-47`; referenced only in docstring | CONFIRMED |
| 131 | `create_adapter :88-109` | injected-factory adapter; rejects non-siglip2 profile | function body is `:88-102` (rejects at `:93-94`); `:103-109` are blanks + the "native session SOURCE boundary" section header | OFF-BY-N (NIT; content correct, range over-extends into next section) |
| 132 | `Siglip2Session Protocol :111-…` | protocol surface | `@runtime_checkable` `:110`, class `:111` | CONFIRMED |
| 133 | `open_siglip2_session :167-229` | validates profile/root/device; no default loader; authentic refusal | exact; refusals at `:200-203` / `:223-226` | CONFIRMED |
| 134 | device map `:28-32`, `:158-164` | profile-declared device, no silent CPU fallback | `_PROFILE_DEVICE` `:28-32`; `_expected_device` `:158-164` | CONFIRMED |

### §5 Product-facing FVS/CLI interfaces

| # | Citation | Claim checked | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 135 | `--model-profile-json` flags `:411`, `:431`, `:445` | three commands | exact | CONFIRMED |
| 136 | `_fake_profile_runtime :580-600` | builds via `embedding.build_fake_profile_runtime` | exact (import at `:582`, return `:600`) | CONFIRMED |
| 137 | `_product_runtime :603-686` | fake/real dispatch + six error codes | exact; codes at `:615`, `:618`, `:633`, `:659`, `:680`, `:685` | CONFIRMED |
| 138 | `_real_runtime :689-706` | V1 `LocalModelSpec` + `SemanticSpace` + checked runtime; no V2 branch | exact | CONFIRMED |
| 139 | guards `:231`, `:886`, `:900` | fake/real ambiguity + explicit-input refusals | exact (`:231` `FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS` fixture; `:886` same code vertical slice; `:900` `REAL_MODE_EXPLICIT_INPUTS_REQUIRED`) | CONFIRMED |
| 140 | `local_semantic.py :41-70` / `:73-99` | provenance wrapper; no discovery/import/download | exact (`CheckedLocalSemanticRuntime` decorator `:40`, class `:41`) | CONFIRMED |
| 141 | `build_local_semantic_runtime :102-131` | real path rejects `fake=True` | exact; `REAL_RUNTIME_MUST_NOT_BE_FAKE` at `:122` | CONFIRMED |
| 142 | `retrieval_adapter.py :104-116` / `:148-205` | synthetic space identity; explicit embedders; no fake fallback | exact | CONFIRMED |
| 143 | `LocalModelSpec :25` / `validate_local_model :100-147` | V1 root/digest/revision validation | exact (rule at `:141-142`) | CONFIRMED |
| 144 | `open_local_model :150-165` / `_load_runtime :177-185` | injected loader only; compat API always raises | exact | CONFIRMED |
| 145 | `load_session :82-109` | checkpoint SHA-256 verified before load; explicit MPS, no silent CPU fallback | exact (digest check `:97`, MPS move `:101-108`) | CONFIRMED |
| 146 | `build_fake_profile_runtime :152-197` | synthetic vectors; `fake=True`; identity `vip-profile-fake/v1:<id>` | body ends `:196` (`:194` fake, `:195` identity); `:197` blank | OFF-BY-N (NIT) |

### §6 Test map

| # | Citation | Claim checked | Observed | Verdict |
| --- | --- | --- | --- | --- |
| 147 | `test_read_geometry_refusal.py` 8 + `:106`,`:128`,`:152`,`:178`,`:205`,`:227`,`:256`,`:282` | count + node descriptions | 8 collected; all eight def lines and descriptions exact | CONFIRMED |
| 148 | `test_siglip2_session.py` 26 + `:135`, `:167` | count; no default loader; non-siglip2 profile | 26 collected; `test_open_requires_an_injected_loader` (:135) matches `SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE`; `test_open_rejects_non_siglip2_profile` (:167) matches `SIGLIP2_PROFILE_REQUIRED` | CONFIRMED |
| 149 | `test_siglip2_native.py` 15 | count | 15 collected | CONFIRMED |
| 150 | `test_model_profile.py` 42 | count | 42 collected | CONFIRMED |
| 151 | `test_model_profile.py :19-72` "authentic V1 identity fixture (V1 branch `:28-72`)" | fixture span and V1 branch | `_profile` spans `:19-97`; V1 branch is `:28-53`; `:54-97` is the V2 branch — the cited `:28-72` includes 19 lines of V2 fixture | **MISATTRIBUTED** (MINOR) |
| 152 | `test_model_profile.py :100` "V1 space recreation = `3840a0f4…`" | value pinned | test at `:100`; the `semantic_space_id == "3840a0f4…"` equality is at `:124` | CONFIRMED (NIT: exact assert line) |
| 153 | `test_model_profile.py :127` | V1 vs V2-Base never match | exact | CONFIRMED |
| 154 | `test_storage.py` 33 + `:534`,`:551`,`:568`,`:588` | count + nodes | 33 collected; exact | CONFIRMED |
| 155 | `test_search.py` 28 | count | 28 collected | CONFIRMED |
| 156 | `test_indexer.py :76` | 1152 profile-derived geometry | exact | CONFIRMED |
| 157 | `tests/gate1/unit/test_ranking.py` 10 + `:86` | count + cross-space refusal | 10 collected; exact | CONFIRMED |
| 158 | `test_product_index_query.py` 28 + `:104`,`:135`,`:156`,`:302` | count + nodes | 28 collected; all four def lines/descriptions exact | CONFIRMED |
| 159 | `test_three_profile_synthetic_space_contract.py` 0 | does not exist | absent | CONFIRMED |
| 160 | `test_native_base_cli_contract.py` 0 | does not exist | absent | CONFIRMED |
| 161 | `test_rejected_source_does_not_open_v2_model` (any file) 0 | no test definition/file; identifier only as future-test name at `GATE3_CLI_HANDOFF.md:81`,`:98` and plan `:38`,`:145` | all four occurrences/lines correct; no definition/file | CONFIRMED |
| 162 | suite totals 310/10, 211, 1217/1; xfail file `:376` | collect-only consistency | 320 / 211 / 1218 nodes collected; `@pytest.mark.xfail(strict=True)` starts `test_temporal_evidence_v1_matrix.py:376` | CONFIRMED |

### §7 Deliberate absences

| # | Claim | Observed | Verdict |
| --- | --- | --- | --- |
| 163 | no `siglip2` in `src/` .py | 0 hits | CONFIRMED |
| 164 | `open_siglip2_session` zero non-test callers | 0 | CONFIRMED |
| 165 | no authentic V2 bundle or V2 receipt in permitted scope | not independently checkable without model-root access; not contradicted by base tree; Lane A/model-evidence scope | CONFIRMED (not independently re-derived) |
| 166 | no 1152-D product-path CLI test | `test_product_index_query.py` has 0 `1152` matches; only storage/indexer cover 1152 | CONFIRMED |
| 167 | `build_fake_profile_runtime` no direct unit test in experiments suite | no reference in `experiments/persistent_local_index/tests/`; covered indirectly via the V2-Base fake CLI seam | CONFIRMED |

## H. WBS_DELTA.md spot-check (proposal cites)

| # | Citation | Observed | Verdict |
| --- | --- | --- | --- |
| 168 | `03_V1_BASELINE_SNAPSHOT.md:150` / `:154` / `:158` | verbatim at cited lines | CONFIRMED |
| 169 | `test_model_profile.py:100` | exact node | CONFIRMED |
| 170 | `cli.py:603-686` / `:689-706` / `:411,431,445` / `:580-600` | exact | CONFIRMED |
| 171 | `INDEX.md:53` | exact | CONFIRMED |
| 172 | `storage.py:330-351`, callers `storage.py:369,468,573`/`search.py:457` | exact | CONFIRMED |
| 173 | `search.py:421`,`:457-459`,`:473-474`,`:582`; `indexer.py:61-66` | exact | CONFIRMED |
| 174 | `test_read_geometry_refusal.py:152,178,227,256`; `test_ranking.py:86` | exact | CONFIRMED |
| 175 | `siglip2_native.py:18-26`,`:200-203`,`:39-48`; device map `:28-32` | exact | CONFIRMED |
| 176 | `model_profile.py:29-36` as "precision ids" | precision-policy constants are `:32-37`; `:29-31` are `_IDENTITY_MAPPING_VERSION`, `_ASSET_MAPPING_VERSION`, `_SUPPORTED_DEVICE_BACKENDS`, and `:37` is the closing brace omitted by the range | **MISATTRIBUTED** (MINOR) |
| 177 | `test_product_index_query.py:104,135,156` | exact | CONFIRMED |
| 178 | `docs/agent-runs/2026-10-25-gate1-v2-representation-execution/README.md:184` (F-1: Gate-1 report asserted G1.1.4 "completed") | `:184` = "G1.1.4 reconcile baseline/design/tasks \| completed" | CONFIRMED |

## I. Remediation-record check (INDEPENDENT_REVIEW.md)

`INDEPENDENT_REVIEW.md:23` claims the NIT "small range drift (`_PROFILE_SPECS`, `digest_image_preprocessing_assets`, `build_fake_profile_runtime`, V1 fixture span, `:457-458` vs `:457-459`)" was "all corrected in `SOURCE_TEST_MAP.md` and `README.md`". **This is not true of the documents as committed:**

| NIT item | Status in reviewed docs |
| --- | --- |
| `_PROFILE_SPECS` :16-26 | corrected/clean |
| `digest_image_preprocessing_assets` :126-131 | corrected/clean |
| `build_fake_profile_runtime` :152-197 | **still 1 line long** (actual 152-196) — SOURCE_TEST_MAP §5 |
| V1 fixture span | **still wrong** — SOURCE_TEST_MAP §6 says `:19-72`/`V1 branch :28-72` (actual 19-97 / 28-53) |
| `:457-458` vs `:457-459` | README §7 G1.2.2 still says `:457-458` |
| (not listed) `ModelProfile` :46-71 | **still 5 lines long** (actual 46-66) — SOURCE_TEST_MAP §1 |
| (not listed) `create_adapter` :88-109 | **still 7 lines long** (actual 88-102) — SOURCE_TEST_MAP §4 |

→ **MINOR**: the disposition record overstates remediation; five of the ranges it says were corrected are still off, and two further over-extended ranges are not mentioned.

## J. Defect list, ranked

### MAJOR
None. Every load-bearing §5 provenance citation was independently re-verified correct at base.

### MINOR (correct the text before merge)
1. `SOURCE_TEST_MAP.md:80` — "`:19-72` authentic V1 identity fixture (V1 branch `:28-72`)". **Corrected text:** "`:19-97` profile fixture; V1 branch `:28-53`; V2 synthetic branch `:54-97`".
2. `README.md:203` — "`test_rejected_source_does_not_open_v2_model` absent repo-wide". **Corrected text:** "no test definition or file exists; the identifier appears only as a future-test name in `GATE3_CLI_HANDOFF.md:81`,`:98` and the migration plan `:38`,`:145`" (i.e. use the G-4 wording).
3. `README.md:78-79` — "the plan's SO400M checkpoint digest `9f4f4a49…` is recorded as `NOT_VERIFIED`". **Corrected text:** "the plan pins the SO400M checkpoint digest `9f4f4a49…` as frozen spike identity (`…plan…:26`) while recording Q8 real inference as `NOT_VERIFIED`; no SO400M bundle exists locally."
4. `README.md:128-131` — the five per-file processor digests are attributed to "the 2026-10-11 published per-file identities", but no base-tree document publishes `cd85b3d2…`/`c6e405cb…`/`d6423dae…`/`2b6a1ff6…`/`1e5036be…`. **Corrected text:** cite the actual artifact (`artifact-identity.json` on the unmerged `codex/*` evidence branch) or drop "published" and present the values as this report's own re-hash (only the aggregate digests are base-tree traceable via `03…:152`).
5. `INDEPENDENT_REVIEW.md:23` — "All ranges corrected in SOURCE_TEST_MAP.md and README.md". **Corrected text:** list the residual range defects (see §I) or drop the claim.
6. `WBS_DELTA.md:132` — "precision ids `model_profile.py:29-36`". **Corrected text:** "precision ids `model_profile.py:32-37`" (or `:32-36` for the id strings).

### NIT (content correct; range hygiene)
7. `SOURCE_TEST_MAP.md:14` — `ModelProfile :46-71` → `:46-66` (67-71 is blank + `_is_digest`).
8. `SOURCE_TEST_MAP.md:51` — `create_adapter :88-109` → `:88-102` (103-109 is blank + section header).
9. `SOURCE_TEST_MAP.md:71` — `build_fake_profile_runtime :152-197` → `:152-196`.
10. `README.md:98` / `SOURCE_TEST_MAP.md:42` — `search.py:482-485` starts on a blank line; memmap statement is `:483-485`.
11. `README.md:99` / `SOURCE_TEST_MAP.md:42` — `search.py:582-585` closes at `:586`.
12. `README.md:198` — `search.py:457-458` → `:457-459`.
13. `README.md:123-124` / `SOURCE_TEST_MAP.md:80` — `test_model_profile.py:100` is the test node; the digest equality assertion is `:124` (acceptable as a node citation; label it "test at :100, assert at :124").
14. `README.md:140` — "59 rows, 768-D": 768-D is not present in the pilot JSON; cite `owner-review-packet.md:32` (768-D float32/L2) or `model_space.py:34` in addition.
15. `README.md:178-179` — "fixture vocabulary range": the base docs record the historical warning's `0..31999` range (`12_V2_BASE_TO_SO400M_RUNBOOK.md:17`); "fixture" has no base-tree referent.
16. `README.md:271-272` — `model_space.py:298-334` is `validate_manifest_compatibility`, not a standalone `SemanticSpace` validator; acceptable, but naming it as the validator in a frozen-contract disposition is loose.

## K. What held up especially well

- The three claimed-absent test files/identifiers are correctly reported (with the four future-test-name occurrences and exact line numbers).
- Test-node counts (8/33/42/26/15/28/10/28 = 190) and all 30+ cited test-node line numbers are exact, including the two 1152/768 geometry pairs.
- All §7 WBS line refs (`:126`–`:144`) are exact, including the split `:133-135` / `:136-137` / `:142-143` ranges.
- The §5 re-attribution after the MAJOR review findings is genuinely fixed: `03…:150`/`:152`/`:154`/`:158` and `INDEX.md:53` say exactly what the report says they say; the producing-commit vs review-tip table is correctly structured.
- The V2 synthetic space ids in §3 are numerically correct (recomputed).

## L. Explicit answer to the load-bearing question

> **"Does any load-bearing §5 V1-provenance claim rest on a wrong citation?"**

**No.** The §5 chain is correctly cited at base:
- preserved ref + plan authority → `docs/INDEX.md:53` ✓;
- byte-identical migration surface → `03_V1_BASELINE_SNAPSHOT.md:150` ✓;
- historical pilot identity → `03…:152` ✓ and the named JSON (identity/device/rows/generation/space all present; only "768-D" needs the supporting doc);
- residual `BLOCKED` limit → `03…:154` ✓ (not lifted);
- post-adoption receipts → `03…:158` ✓ (cites exactly the three review-tip commits);
- V1 space recreation/never-match → `test_model_profile.py:100`/`:127` ✓;
- exact-directory-name revision rule → `local_model.py:141-142` ✓.

The §5/§7 defects found are peripheral to that chain: (a) five per-file processor digests are attributed to a "published" 2026-10-11 source that is not present at base (traceability, not wrongness of the aggregate identity); (b) the SOURCE_TEST_MAP §6 fixture span mislabels V2 fixture lines as V1 (the V1 identity values themselves are at `:28-53` and the cited values are correct); (c) README §7 G1.2.4's "absent repo-wide" wording. None of these changes the V1 provenance conclusion, and no §5 claim points at the wrong file or the wrong statement.

**Disposition recommendation for this lane:** `ACCEPT_WITH_LIMITS` on citation integrity — the load-bearing §5 chain is sound; MINOR fixes 1–6 and NITs 7–16 should be applied before merge, and `INDEPENDENT_REVIEW.md:23` should be corrected so the disposition record does not overstate remediation.
