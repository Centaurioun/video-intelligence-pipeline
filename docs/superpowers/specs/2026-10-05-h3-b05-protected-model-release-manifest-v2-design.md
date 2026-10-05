# Protected model release manifest v2 design

**Task:** `H3-B05-PROTECTED-MODEL-RELEASE-MANIFEST-V2-DESIGN`  
**Status:** `B05_MODEL_RELEASE_MANIFEST_V2_DESIGN_READY`  
**Disposition:** Design only. This document does not implement a schema or verifier, run a model, mutate Atlas/controller state, or publish a protected release.

## 1. Purpose and constraints

Design `protected-model-release-manifest.v2` to represent a protected model release as a closed, byte-verified file set while distinguishing runtime inputs from evidence. The v1 schema at `docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/model-admission-manifest-schema.json` remains frozen and readable under its original rules.

This design is based on the recorded 224 source inventory of nine regular files: seven runtime semantic inputs (`model.safetensors` and the six required processor/tokenizer assets) plus `README.md` and `BIG_VISION_LICENSE.txt` as auxiliary evidence. The recorded sizes and hashes in `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/source-release-semantics.md` are historical evidence, not proof of current bytes or admission authority. Any later authorized operation must enumerate and hash its exact source bytes afresh.

V2 preserves v1's closed-path, regular-file-only, no-symlink, no-hardlink-alias, no-path-escape, exact-size, exact-hash, fail-closed authority, offline policy, and protected copy/reverification principles. It makes file roles, digest meanings, source/release derivation, and v1 compatibility explicit.

## 2. V2 role model and closed file set

Every path in the protected release belongs to exactly one closed role:

| Role | Contents | SemanticSpace input? |
|---|---|---|
| `runtime_weight` | Every exact checkpoint or weight file needed by this model release | Its raw content digest participates only according to the preserved SemanticSpace rule below |
| `runtime_processor_tokenizer_asset` | The six required paths: `config.json`, `preprocessor_config.json`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `spiece.model` | Existing processor and image-preprocessing digest rules apply |
| `auxiliary_evidence` | Non-runtime provenance/evidence such as `README.md` and `BIG_VISION_LICENSE.txt` | No, unless a future explicit contract versions a new identity rule |

V2 records each file with its exact normalized relative POSIX path, byte size, and lowercase full-file SHA-256. Role is encoded by the role-specific collection and is also included in a canonical `role_assignment_digest` over every release path-to-role pair. A path cannot occur in multiple roles. Authority must bind the expected role-assignment digest; a valid content hash alone cannot authorize reclassification.

The verifier compares the observed regular-file path set with the declared set exactly. It rejects missing, extra, hidden, unlisted, duplicate, or multiply classified paths; glob expansion and implicit directory recursion are not allowed. It rejects absolute paths, empty/dot/dot-dot components, backslashes, NULs, duplicate or case-fold/Unicode-equivalent names, path escape, symlinks at any traversed component, hardlink aliases, and non-regular files. The collision key is `NFC(full_default_casefold(NFC(path)))`; the verifier must pin and report the Unicode Character Database version used for NFC and full default case folding, and fails closed if that version or operation is unavailable. The stored relative path remains exact and is never rewritten to its collision key. File checks bind to opened objects and recheck identity across hash/copy stages to detect races. Each source and release file's byte size and complete SHA-256 are independently checked.

The default role assignment for the recorded 224 set is seven `runtime_weight` / `runtime_processor_tokenizer_asset` entries as specifically identified in the source inventory, and two `auxiliary_evidence` entries (`README.md`, `BIG_VISION_LICENSE.txt`). The README and license are never inferred to be processor or weight inputs based on extension, content, or location.

## 3. Digest names and identity rules

V2 uses separate fields with non-interchangeable meanings:

| Name | Meaning and rule |
|---|---|
| `raw_weights_content_sha256` | SHA-256 of exact bytes of one weight file, with no path, size, or manifest metadata. For the one-file `model.safetensors` historical identity it remains `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`. |
| `weight_set_manifest_digest` | SHA-256 of UTF-8 canonical JSON for the ordered list of weight `{relative_path, byte_size, sha256}` records. It binds the weight file set, not the raw contents digest. |
| `processor_digest` | Existing algorithm: for the six required processor/tokenizer paths in lexical order, hash UTF-8 path bytes, NUL, lowercase per-file SHA-256 ASCII, LF. |
| `image_preprocessing_digest` | Existing algorithm: SHA-256 of exact bytes of `preprocessor_config.json`. |
| `space_id` | Existing `semantic_space_id(SemanticSpace)` algorithm over exactly the existing nine fields and current canonical JSON behavior. |
| `role_assignment_digest` | SHA-256 of canonical JSON over all `{relative_path, role}` pairs sorted by UTF-8 bytewise relative path. It is integrity data and must also be bound by independent selection authority. |
| `full_release_manifest_digest` | SHA-256 of UTF-8 canonical JSON for the complete v2 manifest with only the `full_release_manifest_digest` field omitted. No null/empty/placeholder substitution. |

Canonical JSON follows `experiments/persistent_local_index/model_space.py`: recursively sorted object keys, compact separators, UTF-8 encoding, and `ensure_ascii=false`; arrays use the ordering stated by their digest rule. Reject non-finite numbers, duplicate JSON object keys, invalid paths, and non-lowercase digest strings.

The v2 manifest names the raw file digest `raw_weights_content_sha256`, not the ambiguous `weights_sha256` field in the frozen v1 **manifest**. The two same-named historical concepts have different contracts: v1 manifest `weights_sha256` is the frozen aggregate over weight record tuples, while `SemanticSpace.weights_sha256` is the value present in the existing nine-field semantic object. For the one-file 224 historical semantic identity only, the separately constructed SemanticSpace projection receives `raw_weights_content_sha256` under its existing `weights_sha256` key. This preserves the existing SemanticSpace key, raw value, canonical serialization, and `space_id` algorithm; it does not read, modify, or reinterpret v1 manifest `weights_sha256`. `weight_set_manifest_digest` is not substituted into the SemanticSpace projection. A multi-file weight set may be represented and integrity checked, but `raw_weights_content_sha256` is null and semantic admission fails closed until a separately authorized identity contract defines its projection. V2 does not redefine multi-shard SemanticSpace identity.

`auxiliary_evidence`, its per-file digests, `role_assignment_digest`, `weight_set_manifest_digest`, `full_release_manifest_digest`, source/release metadata, and transformation evidence do not become SemanticSpace inputs. They may alter the complete release manifest digest while leaving the same `space_id` intact. Selection authority binds exact model/revision, raw weight identity (when one file), weight-set digest, processor/image-preprocessing digests, expected `space_id`, schema version, and role assignment. Integrity digests are not publisher authentication or owner authority.

## 4. Source set, release set, and transformations

V2 models `source_file_set` and `release_file_set` as explicit, separate required fields. Each is a closed array of `{relative_path, role, byte_size, sha256}` records rooted in separately pinned source and release identities. `source_file_set_digest` and `release_file_set_digest` each use SHA-256 of canonical JSON over the corresponding records sorted by UTF-8 bytewise relative path. `role_assignment_digest` uses the same ordering over `{relative_path, role}` pairs. The complete source/release entries, both set digests, role digest, and any transformation reference/digest are included in `full_release_manifest_digest`.

The default policy requires source and release sets to be identical by path, role, size, and SHA-256, and retains all nine recorded files. Runtime role membership remains explicit, so downstream runtime resolution can select the seven runtime files without misclassifying or dropping the two evidence files from the release.

If an explicitly authorized release intentionally excludes or changes any source entry, the manifest contains a `source_release_transformation` reference plus the SHA-256 of a distinct, immutable, audited transformation manifest. The field is null only when the canonical source and release set projections are identical. The independently trusted selection authority is required to bind the expected role assignment digest, source set digest, release set digest, and transformation-manifest digest (null only for identical sets); missing bindings make a release ineligible for admission under this design. The transformation records exact source and release manifests, deterministic transform identifier/rule and version, run/attempt and tool/configuration identity, status/time, and validation evidence. It accounts for every source path as either copied with identical bytes or omitted/changed with exact source digest, role, reason, and durable retained-evidence disposition. The verifier rejects a missing transform, a transform bound to different set digests, unaccounted paths, detached evidence, changed copied bytes, or a non-closed output set. The record does not authorize source acquisition, mutation, model execution, or publication.

Alternatives considered: one undifferentiated nine-file set preserves bytes but confuses runtime and evidence roles; a runtime-only seven-file default silently loses provenance; the selected distinct-set design preserves the nine-file identity-preserving release by default and permits a reduced view only with explicit transformation evidence. See the detailed comparison and recorded inventory in `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/source-release-semantics.md`.

## 5. V1 compatibility

V1 remains an immutable historical format:

1. Readers dispatch on the literal version. V1 artifacts use the unchanged v1 schema and rules; v2 artifacts use the exact v2 version only when a separately implemented and enabled v2 reader exists. Unknown/malformed versions fail closed.
2. No v1 manifest, receipt, or historical record is rewritten, normalized, renamed, reserialized, backfilled, or upgraded in place.
3. V1 `weights_sha256` retains its v1 meaning as defined in the frozen artifact. A v2 reader never reinterprets it as `raw_weights_content_sha256` or `weight_set_manifest_digest`, and never assumes equality to a v2 aggregate.
4. Any later migration would create a distinct artifact with preserved v1 digest, source-to-output lineage, tool/version/configuration, and fresh v2 byte verification. Conversion alone is not v2 admission.
5. Successful v1 validation grants no additional selection, acquisition, execution, network, protected-host, or publication authority.

Full compatibility cases and acceptance oracles are in `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/v1-compatibility.md`.

## 6. Refusal oracles and verification order

The future verifier refuses, without repair or publication, at least the cases in `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/attack-matrix.json`: auxiliary evidence omission; README-as-processor or license-as-weight; role change with unchanged bytes; raw digest/set digest substitution; hidden extra runtime files; same filenames with different bytes; symlinks; hardlink aliases; case-fold/Unicode collisions; path traversal; source/release mismatch without a verified transform; unknown or downgraded versions; authority mismatch; processor/preprocessing substitution; TOCTOU changes; failed staging/publication; and network/cache fallback.

The eventual verification sequence is: strict version/schema/duplicate-key parse; independently establish authority trust and exact expected identity/role bindings; verify source-root identity and exact source path/type/link set; hash source bytes; recompute raw and set digests, processor/image digests, role digest, and unchanged `space_id`; reconcile source/release equality or validate transformation; stage only verified bytes; independently verify exact staged/release set and every byte digest; compute the full release manifest digest from the omission projection; atomically publish to an authorized fresh generation; and reverify the published release. Any incomplete evidence or error refuses.

## 7. Proposed artifact map

- `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/field-map.json` — proposed closed field/role model.
- `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/digest-model.json` — digest projections and compatibility bindings.
- `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/source-release-semantics.md` — recorded source inventory and transformation semantics.
- `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/attack-matrix.json` — refusal stages, reasons, evidence, and oracles.
- `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/v1-compatibility.md` — v1 reader/migration invariants.
- `docs/agent-runs/run-20261005-h3-b05-manifest-v2-design/independent-review.md` — review disposition for this design candidate.

The lane artifacts are design proposals. Before any implementation planning, the owner must approve this written design. No implementation plan is included or authorized by this document.
