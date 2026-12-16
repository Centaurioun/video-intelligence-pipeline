# RUL-137 Track B — Static Model and Runtime Inventory

## Scope and method

This was the read-only RUL-132-D1 inventory against the exact Owner-authorized model and runtime roots. The sanitized record intentionally omits those machine-specific absolute paths. Inspection used non-following metadata and hashes only. No symlink was followed; no interpreter was executed; no package was imported; no model was loaded; no media, network, cache, or unrelated directory was accessed; no file was changed.

Committed comparison profile: `config/runtime/eg2-mps-py313-darwin-arm64-v2.json` at candidate base `f610ff19fc40feb028e4af141be3bab09352507f`.

## Model artifact identity

The profile declares model revision `f9972ac22e696a105c482202646979e33e4b5a1e` and 12 artifacts. Every declared artifact was a regular non-symlink file and matched its profile size and SHA-256.

| Relative artifact path | Bytes | SHA-256 |
|---|---:|---|
| `config.json` | 4,455 | `b8f1e9931b57fbc054acdb445c41765d55b0074c58d145fa82839941ad1b5bb3` |
| `config_sentence_transformers.json` | 1,565 | `031e56a498d33c349ab89a21885bcfe25b4fcba841149dc99e1e90d4a7c28f5` |
| `model.safetensors` | 1,488,915,288 | `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` |
| `modules.json` | 413 | `3d02572a0455b832de67fb8e63a54981bc7e8b46e337c95e917bd8122a533bfd` |
| `preprocessor_config.json` | 511 | `ea2ae257e901064abdd98dceb19f2b0da06af600bed15e0f99f5c85c37ee9d78` |
| `processor_config.json` | 1,788 | `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c` |
| `sentence_bert_config.json` | 747 | `b1bcd9f2dce3ae863b359e87d0710b5dbc3314a59ecb4e2f97c7778fc8e4b228` |
| `tokenizer.json` | 32,170,510 | `4d777ef5bdc1aa36227abdfb77c3e49e7b9c892d16e1b6bda41c393504828be4` |
| `tokenizer.model` | 4,689,013 | `e594c8a90eb08d8bda498ff4747977dc827ae0c3c56b5c0d41a605a22d02ef03` |
| `tokenizer_config.json` | 1,599 | `17bd5d6e9364ca49a534e1502076593317c298d4a663623091ed45388f004874` |
| `1_Pooling/config.json` | 90 | `8759bdf7c77efc7df7723f64856a593c8943b71ee38baf2a88771fbaf78438f9` |
| `2_Normalize/config.json` | 97 | `cdb09dfca347a56aa2d691744e38d5ad3c7cbc2834e7181272b9a15328b82524` |

Canonical inventory digest computed from the profile entries and observed file digests: `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; it matches the committed profile. An earlier preliminary handoff counted 11; reconciliation against the complete 12-entry profile and full recheck establishes 12/12.

## Runtime and package metadata

- Runtime root and path components were present directories under non-following metadata inspection.
- `pyvenv.cfg` was a regular file and reported `include-system-site-packages = false`, `uv = 0.13.6`, and Python major/minor `3.13`.
- The profile declares Python `3.13.18`. The actual interpreter patch identity remains `NOT_OBSERVED` because `bin/python`, `bin/python3`, and `bin/python3.13` were symlinks and were not resolved or executed.
- The committed lock is `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`, SHA-256 `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`; this matches the profile.
- Static `.dist-info/METADATA` inspection found 49 distributions. Names and versions matched all 49 lock entries; no missing, mismatched, or unlocked distributions were found.
- A first local comparison parser reported false version mismatches because its regex retained trailing whitespace. The parser was corrected, then rerun: 49 matched, 0 missing, 0 mismatched, 0 unlocked. This was a reporting-parser defect, not an observed runtime package mismatch.

## Limits and disposition

- `TRACK_B_MODEL_INVENTORY_STATUS=VERIFIED` against the committed 12-entry profile and canonical digest.
- `TRACK_B_RUNTIME_IDENTITY_STATUS=VERIFIED (STATIC ONLY)` against profile/lock/static metadata.
- Upstream model artifact authenticity is not established by local hash agreement.
- Interpreter execution, importability, runtime behavior, MPS availability/allocation, model construction, inference, and retrieval behavior remain `NOT_OBSERVED`.
- D2 acquisition is not presently required for reuse based on this inventory; D1 does not authorize D2.
- D3 readiness is `NOT_ESTABLISHED` and D3 execution remains separately unauthorized.
