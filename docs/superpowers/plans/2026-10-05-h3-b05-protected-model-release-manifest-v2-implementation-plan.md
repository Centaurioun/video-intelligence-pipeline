# H3-B05 Protected Model Release Manifest v2 Implementation Plan

> **For agentic workers:** Execute only after this plan is separately authorized. Use repository lane isolation and the pinned Codex LUNA/medium model policy. The steps below describe future implementation; this planning task creates no schema or product code.

**Goal:** Implement explicit, fail-closed v1/v2 protected model release manifest handling and produce synthetic-only B05 candidate-admission evidence while preserving the approved v1 contract and current `SemanticSpace` identity.

**Architecture:** Add a closed v2 JSON Schema, then a dedicated release-manifest module that dispatches on the literal version and owns canonical parsing/digest projection. Add a separate file-set verifier/stager/publisher for exact source and release trees, and a bounded CLI/evidence writer. Keep the existing persistent-index `manifest.json` and runtime loader contracts separate; use the current semantic identity functions without changing their algorithm.

**Tech Stack:** Python 3; JSON Schema Draft 2020-12; `hashlib`, `json`, `pathlib` plus descriptor-relative/no-follow filesystem APIs where supported; pytest; existing `experiments/persistent_local_index/model_space.py` identity utilities.

**Spec:** `docs/superpowers/specs/2026-10-05-h3-b05-protected-model-release-manifest-v2-design.md` at approved design commit `2cd4e7393c15b216ce155a7418c955963423d2f3`.

## Global Constraints

- Frozen v1 remains at `docs/agent-runs/run-20261004-h3-b05-model-artifact-admission/model-admission-manifest-schema.json`; do not rewrite, move, normalize, upgrade, or change its `weights_sha256` semantics.
- The v1 dispatch literal is exactly `protected-model-release-manifest.v1`; the v2 dispatch literal is exactly `protected-model-release-manifest.v2`.
- V2 exact version is `protected-model-release-manifest.v2`; dispatch only on exact literal `schema_version`; missing, malformed, duplicate-key, or unknown versions fail closed before artifact path reads.
- V2 roles are exactly `runtime_weight`, `runtime_processor_tokenizer_asset`, and `auxiliary_evidence`; each role-tagged file binds exact relative path, byte size, and lowercase full-file SHA-256.
- The observed source and protected release default to the same exact nine-file closed set; any path, role, size, or digest difference requires a separately immutable, digest-bound, authority-bound transformation manifest that accounts for every source path.
- Reject unlisted/hidden paths, absolute paths, empty/dot/dot-dot components, backslashes, NUL, duplicate paths, NFC/full-default-casefold collisions, symlinks at any component, hardlink aliases, special files, path escape, and source/copy races. Pin/report the Unicode Character Database version; fail closed if the required operation is unavailable.
- Keep `raw_weights_content_sha256`, `weight_set_manifest_digest`, `processor_digest`, `image_preprocessing_digest`, `full_release_manifest_digest`, and `space_id` non-interchangeable.
- For the one-file 224 historical identity, the raw model bytes digest is `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`; v2 projects this into the unchanged `SemanticSpace.weights_sha256` field only to preserve the existing nine-field `space_id` algorithm. Never infer it from the v1 aggregate.
- Multi-file weight sets may be recorded and set-digested, but `raw_weights_content_sha256=null` and semantic admission fails closed until a separately authorized identity projection exists.
- No model code load or inference; use tiny synthetic bytes in temporary test roots only. No download, provider call, benchmark, protected/archive media, deployment, Gate promotion, Atlas/controller mutation, or canonical-main integration.
- Future runtime/API integration to consume verified release manifests is out of scope; the result may support B05 candidate-admission evidence only, and integrity alone never establishes selection, license, acquisition, or owner authority.

## Review Focus

- V1 `weights_sha256` aggregate versus v2 raw file digest versus v2 weight-set digest: pinned by Task 2 golden and substitution tests.
- Role reassignment without byte changes and loss of README/license evidence: pinned by Tasks 1–3 role and closed-set tests.
- Path aliases, Unicode collisions, links, and TOCTOU changes: pinned by Task 3 filesystem attacks and fail-closed unsupported-platform behavior.
- Source/release divergence and detached transformation evidence: pinned by Task 3 transformation tests and Task 4 publication tests.
- Accidental `SemanticSpace` key/order/algorithm change: pinned by Task 2 and Task 5 identity golden tests; production identity module is not edited.

---

## Repository Impact Map and File Responsibilities

The exact machine-readable map is `docs/agent-runs/run-20261005-h3-b05-manifest-v2-plan/impact-map.json`.

| Future path | Responsibility | Ownership boundary |
|---|---|---|
| `schemas/protected-model-release-manifest.v2.json` | New closed v2 schema; v1 schema remains where it is | Task 1 only |
| `experiments/persistent_local_index/model_release_manifest.py` | Literal version dispatch; v1/v2 parsing; canonical JSON and digest projections | Task 2 only |
| `experiments/persistent_local_index/protected_model_release.py` | Exact source/release tree scan, file verification, transform validation, synthetic-safe staging/publication, admission result | Tasks 3–5, serial exclusive ownership |
| `scripts/verify-protected-model-release.py` | Bounded CLI over already-present files, offline by construction | Task 4 only |
| `experiments/persistent_local_index/tests/test_model_release_manifest.py` | Schema, parsing, version, digest and v1 compatibility tests | Task 1 then Task 2; no parallel writers |
| `experiments/persistent_local_index/tests/test_protected_model_release.py` | Path/link/role/transform/copy attacks and receipt behavior | Task 3 then Tasks 4–5; no parallel writers |
| `experiments/persistent_local_index/tests/test_protected_model_release_cli.py` | CLI outcome and side-effect tests | Task 4 only |
| `experiments/persistent_local_index/tests/test_model_space.py` | Existing semantic identity regression plus one-file v2 projection golden | Task 5 additive test only |
| `experiments/persistent_local_index/tests/test_local_model.py` | Existing loader API/raw weight semantics regression | Task 5 additive test only |

Direct discovery found no implemented reader, validator, or writer for the B05 protected release v1 schema and no version-dispatch seam. The `manifest.json` APIs in `experiments/persistent_local_index/model_space.py` and `storage.py` are for index-generation manifests, not protected model release manifests. Do not merge these artifact types. Adjacent loaders in `experiments/persistent_local_index/local_model.py` and `src/gate0/adapters/siglip_local.py` do not consume either B05 manifest; leave them unchanged under this plan. B05 admission records remain historical/design contracts; write any eventual new admission result to a separately versioned output, never overwrite the existing candidate-admission or decision record.

## Executable Ordered Tasks

Each implementation task is executed only after the previous candidate-freeze gate. `RED` means run the focused behavior test against pre-implementation code and observe the named assertion failure; import/collection failures do not count. `GREEN` means the same test passes after minimal implementation. All tests use synthetic temporary files; no model loader is invoked.

### Task 1: Freeze v2 schema shape and structural tests

**Files:**

- Create: `schemas/protected-model-release-manifest.v2.json`
- Create: `experiments/persistent_local_index/tests/test_model_release_manifest.py`
- Read-only references: approved design, `field-map.json`, `digest-model.json`, `attack-matrix.json`, `v1-compatibility.md`, frozen v1 schema path listed above.

**Exclusive write ownership:** schema lane owns the v2 schema and this new test module. No other writer edits either path until F1.

**Interfaces:** schema identifier `protected-model-release-manifest.v2`; top-level fields and role enum values follow the approved design field map exactly. The first test module establishes helper names and fixture shape for later Task 2.

- [ ] **Step 1: Write structural RED tests.** Add tests for exact `schema_version`, `additionalProperties:false` at every object, required distinct digest fields, role enums, explicit `source_file_set` and `release_file_set`, authority-bound expected set/role/transformation digests, and null transformation only for identical projections. The test module must import only the standard library in Task 1 and assert schema properties directly so no new test dependency is introduced.
- [ ] **Step 2: Create the TDD seed and run RED.** Create the new schema path as valid JSON `{}`; run `PYTHONPATH=experiments:. .venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_model_release_manifest.py`; expected failures are assertion failures naming missing v2 schema constraints, not a missing file or import/collection failure.
- [ ] **Step 3: Replace the seed with the minimal v2 schema.** Encode each design field once; require per-file `relative_path`, `role`, `byte_size`, `sha256`; constrain the six processor paths; require role assignment and complete set digests; define the digest omission projection in schema annotations/extension rules; do not edit or copy over the frozen v1 schema.
- [ ] **Step 4: Run focused tests GREEN and review schema.** Re-run the command above. Validate the schema itself as JSON and Draft 2020-12; record the schema SHA-256 and structural review disposition at F1.
- [ ] **Candidate freeze F1:** freeze schema digest, required field names, and enum values. Any subsequent contract change returns to owner-design reconciliation before implementation continues.

### Task 2: Implement strict version dispatch and digest projections

**Files:**

- Create: `experiments/persistent_local_index/model_release_manifest.py`
- Modify: `experiments/persistent_local_index/tests/test_model_release_manifest.py`
- Read-only: frozen v1 schema, `experiments/persistent_local_index/model_space.py`.

**Exclusive write ownership:** one manifest-core lane owns only the new parser module and its dedicated test module.

**Interfaces:** implement `load_release_manifest(raw: bytes, *, enable_v2: bool) -> V1Manifest | V2Manifest`; `load_v1_manifest(raw: bytes) -> V1Manifest`; `load_v2_manifest(raw: bytes) -> V2Manifest`; `canonical_manifest_json(value: object) -> bytes`; plus digest helpers named in `impact-map.json`. The version wrapper returns the original byte digest and typed version; it never writes input.

- [ ] **Step 1: Write RED tests** for duplicate JSON keys, unknown/missing/malformed version, disabled v2 dispatch, v1 schema-only acceptance with byte-for-byte preserved raw bytes, and a fixture proving v1 `weights_sha256` is carried unchanged and not labeled as v2 raw/set digest.
- [ ] **Step 2: Add importable behavior stubs.** Create `model_release_manifest.py` with the declared public names and minimal typed return structures; each behavior function raises `NotImplementedError("NOT_IMPLEMENTED")`. Tests must import successfully and assert specified results/errors, so the observed RED is an assertion mismatch against `NOT_IMPLEMENTED`, never collection failure.
- [ ] **Step 3: Run focused RED** using the Task 1 command; verify failing assertions concern exact version, duplicate-key, or v1 byte-preservation behavior before any source path open.
- [ ] **Step 4: Implement literal dispatch and strict parsing.** Dispatch exact v1 to the frozen v1 schema/rules; dispatch exact v2 only when `enable_v2=True`; reject all other values without fallback. Reject duplicate keys, non-finite numbers, non-lowercase digest strings, and unknown properties. Do not normalize/write v1.
- [ ] **Step 5: Add digest RED/GREEN cases.** Separately calculate raw file SHA-256, sorted weight-set canonical JSON digest, role assignment digest, source/release set digests, and full manifest digest with only `full_release_manifest_digest` omitted. Use approved canonical JSON from `model_space.py`. Assert raw value `2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8` never substitutes for its one-file set digest.
- [ ] **Step 6: Run focused tests GREEN and v1 regression.** Run the focused parser module plus `experiments/persistent_local_index/tests/test_model_space.py`; assert `semantic_space_id(SemanticSpace(...weights_sha256=raw_digest...))` still matches the frozen one-file golden and the v1 input bytes remain identical.
- [ ] **Candidate freeze F2:** publish exact parser API, schema digest, version behavior, digest test vectors, and error names before tree-verifier work starts.

### Task 3: Verify exact source/release trees and transformation evidence

**Files:**

- Create: `experiments/persistent_local_index/protected_model_release.py`
- Create: `experiments/persistent_local_index/tests/test_protected_model_release.py`
- Consume: Task 2 typed v2 manifest and digest helper API.

**Exclusive write ownership:** one file-set lane owns the new verifier module and its dedicated test module. No concurrent writer touches these paths.

**Interfaces:** `inspect_closed_file_set(root: Path, declared_records: Sequence[FileRecord], *, unicode_data_version: str) -> VerifiedFileSet`; `verify_source_set(...)`; `verify_release_set(...)`; `verify_transformation_manifest(source, release, transform_bytes, expected_transform_sha256, authority) -> VerifiedTransform | None`. Every result retains exact path, byte size, full digest, file identity (device/inode/link count), scan completion, and refusal stage/reason.

- [ ] **Step 1: Write filesystem attack RED tests** for every T3-owned item in `approved_design_attack_coverage`, including authority reference/expectation tampering, immutable model identity, auxiliary omission, role/path/link/closed-set attacks, byte and processor/preprocessor mismatch, source-root/TOCTOU change, semantic identity laundering, and source/release mismatch or unaccounted transformation. Keep each test in the uniquely owned test module.
- [ ] **Step 2: Add importable behavior stubs.** Create `protected_model_release.py` with the declared public names and typed result structures; each function raises `NotImplementedError("NOT_IMPLEMENTED")`. Test imports must succeed and assertions must fail on that sentinel.
- [ ] **Step 3: Run focused RED** with `PYTHONPATH=experiments:. .venv/bin/python -m pytest -q experiments/persistent_local_index/tests/test_protected_model_release.py`; expected failures are the specific refusal reason assertions, never missing dependencies or collection failures.
- [ ] **Step 4: Implement fail-closed path and file checks.** Compare exact observed regular-file paths with declared paths; use no-follow checks for every traversed component and opened file; require one link per file; compare file identity before/after hashing; reject special files, hidden/unlisted paths, root escape, aliases, collision keys, size/hash mismatches, and unavailable pinned Unicode operation.
- [ ] **Step 5: Implement minimal transform verification.** Accept `null` only when source and release `{path,role,size,sha256}` projections match exactly. Otherwise require immutable transform bytes matching the bound SHA-256 and independently authorized expected digest; require deterministic transform rule/version, exact source/release digests, copied-byte equality, and a disposition for every omitted/changed source record. No generic package-management behavior.
- [ ] **Step 6: Run focused GREEN and preservation check.** Re-run the module; assert source fixture bytes/metadata are unchanged after each refusal and successful verification; explicitly test both identical nine-file and synthetic authorized reduced-set cases.
- [ ] **Candidate freeze F3:** freeze file-set and transform validation result/API before adding staging/publication.

### Task 4: Stage, reverify, publish fresh synthetic generations, and add CLI

**Files:**

- Modify: `experiments/persistent_local_index/protected_model_release.py`
- Create: `scripts/verify-protected-model-release.py`
- Modify: `experiments/persistent_local_index/tests/test_protected_model_release.py`
- Create: `experiments/persistent_local_index/tests/test_protected_model_release_cli.py`

**Exclusive write ownership:** release-writer lane owns verifier module, CLI, and release/CLI test modules for the duration of Task 4; no parallel editor of these files.

**Interfaces:** add `stage_verified_release(source: VerifiedFileSet, destination: Path, manifest: V2Manifest) -> StagedRelease`; `publish_fresh_generation(staged: StagedRelease, release_root: Path, generation: int) -> PublishedRelease`; CLI supports only explicit manifest/source/release paths, `--verify-only`, and an opt-in synthetic/test destination; default never downloads, executes, or mutates source.

- [ ] **Step 1: Write RED tests** for every T4-owned item in `approved_design_attack_coverage`, including source mutation between scan/copy, staged byte tamper, hidden staged file, missing staged evidence, pre-existing generation, publication race/partial commit, network/cache/environment override, and CLI unknown-version/no-path-read outcomes.
- [ ] **Step 2: Add executable stubs.** Add the CLI entrypoint that accepts the planned arguments and emits `{"status":"NOT_IMPLEMENTED"}`; add `NOT_IMPLEMENTED` stubs for stage/publish functions. Tests must execute these stubs and fail status assertions rather than failing on missing script/module/import.
- [ ] **Step 3: Run focused RED** on the two owned test modules and capture the assertion diffs and exact expected refusal diagnostics.
- [ ] **Step 4: Implement minimal staging/publish seam.** Copy only verified opened bytes into a fresh isolated staging directory; recheck source file identity while copying; independently enumerate and hash stage bytes; refuse an existing generation; publish atomically only after exact release-set verification; re-open/reverify published output. Do not include model import/load APIs.
- [ ] **Step 5: Implement bounded CLI.** Parse only declared local paths, keep network flags and cache/path overrides unavailable, call version dispatch before opening file roots, and emit deterministic machine-readable verification status plus manifest/source/release digests and refusal stage/reason.
- [ ] **Step 6: Run focused GREEN** for release and CLI tests; inspect source tree snapshots proving input bytes and metadata did not change. Candidate result must remain `NOT_ADMITTED` absent selection, license/use, and acquisition authority.
- [ ] **Candidate freeze F4:** freeze the synthetic-capable release verifier candidate and durable result format before an admission record can consume it.

### Task 5: Add candidate-admission evidence binding and identity regressions

**Files:**

- Modify: `experiments/persistent_local_index/protected_model_release.py` only for the result adapter
- Modify: `experiments/persistent_local_index/tests/test_protected_model_release.py`
- Modify: `experiments/persistent_local_index/tests/test_model_space.py` add-only
- Modify: `experiments/persistent_local_index/tests/test_local_model.py` add-only
- Create: a new versioned evidence output under `docs/agent-runs/run-20261005-h3-b05-model-v2-admission/`; do not edit the prior `candidate-admission.json`, `decision.json`, design run, or benchmark protocol.

**Exclusive write ownership:** one B05 evidence lane owns only the result adapter and the named test changes; do not overlap with shared manifest/parser files.

- [ ] **Step 1: Write RED result and regression tests.** Test that verified file integrity does not imply owner selection/license/acquisition approval; that source/release and all digest fields bind into the new versioned evidence; that legacy artifacts cannot be relabeled as v2; that incomplete verifier evidence emits no success; that semantic-space laundering is refused; and that existing model-space and local-loader calls retain raw one-file digest semantics.
- [ ] **Step 2: Run focused RED** against the Task 4 verifier and existing identity tests.
- [ ] **Step 3: Implement only the evidence adapter.** Emit a versioned, immutable admission evidence object containing v2 manifest digest, schema version, raw/set/processor/preprocessing/space/source/release/role/transformation digests, verifier/tool identity, status, and separately observed selection/license/acquisition authority references. Without each independent authority, status is non-admitted. No changes to benchmark execution or runtime model consumer.
- [ ] **Step 4: Run focused GREEN and regressions.** Run new manifest/release/CLI tests, `experiments/persistent_local_index/tests/test_model_space.py`, `experiments/persistent_local_index/tests/test_local_model.py`, then the full `experiments/persistent_local_index/tests` suite. No model execution occurs in these tests.
- [ ] **Candidate freeze F5:** freeze evidence schema/result digest and confirm zero changes to v1 artifacts, `SemanticSpace`, runtime loaders, Atlas/controller, and benchmark matrix.

### Task 6: Independent review, bounded repair, and final implementation receipt

**Files:**

- Review candidate files at exact base/head SHAs; review memo in a unique path under `docs/agent-runs/run-20261005-h3-b05-model-v2-admission/`.
- Final machine receipt: same new run directory, including changed paths, schema digest, verifier digest, focused/regression commands and output references, candidate-freeze SHAs, open Problems, and explicit non-execution boundaries.

**Ownership:** root executor integrates accepted lanes, checks exact base and exclusive path ownership, and records final disposition; reviewer is read-only except its unique review memo.

- [ ] **Step 1: Request feature-level review** against approved design and this plan, focusing on all 22 approved design attack cases plus the 12 explicitly requested categories, exact v1 preservation, source/release transformations, digest roles, and lack of unauthorized execution/side effects.
- [ ] **Step 2: Repair findings** within owned files using evidence-supported fixes, rerun affected RED/GREEN cases and required regressions; record any unresolved item as a Problem and do not assert candidate admission.
- [ ] **Step 3: Verify the complete candidate.** Re-read this plan and check every task/deliverable; run the focused and regression commands from `test-matrix.json`, a schema JSON parse/schema-dialect validation, static secret/workspace verification required before any authorized push, and diff/ownership review.
- [ ] **Step 4: Produce final implementation receipt** with exact base/head, changed paths, verification evidence, review disposition, open Problems, and `NOT_RUN` fields for model execution, download, benchmark, protected/archive media, deployment, Gate promotion, and canonical-main integration.
- [ ] **Candidate freeze F6:** implementation candidate may support only B05 candidate-admission evidence. Any later model execution, acquisition, benchmark, Gate promotion, production use, or canonical-main integration requires separate authority.

## Dependency and Parallel Work Rules

The core path is deliberately serial: T1 schema → T2 parser/digests → T3 file-set verifier → T4 stage/publish → T5 admission evidence → T6 review/receipt. The full machine DAG, exact file ownership, freeze points, and permitted independent lanes are recorded in `docs/agent-runs/run-20261005-h3-b05-manifest-v2-plan/task-dag.json`.

Parallel work is limited to independent read-only fixture/portability audits before coding, then after F2 authoring T3 tests in `test_protected_model_release.py` while a separate T3 implementation lane owns only `protected_model_release.py`; the implementation lane begins behavior code only after the RED test commit is accepted. Identity regressions and CLI contract notes may be authored in their unique files after F2. No concurrent writers may touch a shared schema, parser, verifier, or test module. A lane with unverified Luna/medium model or no isolated ownership is not dispatched.

## Acceptance and Non-Goals

Plan execution is complete only when v1 golden reads preserve original bytes and v1 digest semantics; v2 dispatch is explicit; every attack case in `test-matrix.json` refuses at the expected stage; one-file raw projection preserves the existing `space_id`; source/release identity is the default; authorized transformations are independently bound and fully accounted; staged and published bytes are reverified; and the new evidence remains non-admitted until separate authority checks pass.

This plan does not authorize or include model downloads, benchmark execution, protected/archive media, production deployment, Gate promotion, Atlas/controller mutation, canonical-main integration, or model inference. The later implementation executor must stop at candidate-admission evidence and report all absent authorities explicitly.
