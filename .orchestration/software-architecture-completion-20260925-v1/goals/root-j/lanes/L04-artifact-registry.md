# L04 artifact-registry
BASE_SHA=187baad58939c7cfc961c31958d11f5dfd34f263
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=8

Lane: adversarial verification, READ-ONLY on repository source. All probes were executed from
`/tmp/l04/` via `PYTHONPATH=src:experiments ./.venv-gate1/bin/python /tmp/l04/<probe>.py`; no
repository file was created or modified by this lane. Baseline suite at BASE_SHA:
`pytest tests/gate1/unit -q` → 259 passed; `pytest tests/gate1/integration -q` → 27 passed.

## STRUCTURAL_CLOSURE_VERIFICATION
- schema_version_namespaces=ENFORCED (partial, see limits) evidence: four distinct version namespaces are
  mechanically separated on the *verifier* path and every confusion direction is rejected with
  `UNSUPPORTED_SCHEMA_VERSION`: (a) registry identifier `gate1.registry.v1` offered as a payload-local
  `schema_version` (source_split) → rejected; (b) registry-level artifact id `result.v1` offered as the
  payload-local version of result.json → rejected; (c) the payload-local version `1.0` offered as the
  manifest entry `schema_version` for comparison.json → rejected; (d) `gate1.registry.v1` offered as the
  manifest-document `schema_version` → rejected; (e) a foreign payload version
  (`gate1.evaluation_report.v1`) offered to result.json → rejected (`probe_versions.py` items 1–7,11).
  LIMITS (findings L04-04/L04-05): the check lives in `src/gate1/verify.py:130-144`
  (`_verify_payload_versions`), NOT in `load_closed_run`; `load_closed_run` accepts
  `result.json = {"schema_version": "result.v99"}` with a repaired digest (probe_digest item 8,
  probe_versions item 12). `REGISTRY_SCHEMA_VERSION` (`src/gate1/artifacts.py:28`) is never compared to
  `schemas/gate1/registry.v1.json` `properties.schema_version.const` at runtime; no module under
  `src/`, `scripts/`, or `experiments/` opens `registry.v1.json` (grep probe, empty result).
- registry_graph_dag=ENFORCED evidence: direct self-reference A→A, a 2-cycle, a 3-cycle, and a
  600-node ring all raise `CYCLIC_ARTIFACT_REFERENCE`; the 600-node ring is detected in 0.0007 s and a
  4000-node acyclic chain validates in 0.0063 s (hard 10 s alarm, no hang, no `RecursionError`) —
  `probe_cycles.py`. No false positives: diamond graphs, duplicate parent entries, and a 14-node
  shipped registry all validate. Cycle detection uses a shared `done` set plus a per-root `on_path`
  gray set (`src/gate1/artifacts.py:126-144`); I could not construct a false negative or a false
  positive. Pipeline order is enforced only as a *non-strict* rule: `known[parent].order > spec.order`
  → `STAGE_INAPPROPRIATE_REFERENCE` (`:124-125`). Equal-order edges are accepted by design (the code
  comment at `:126` says so), and the declared `ArtifactSpec.stage` string is never read by any
  validator (grep: `stage` appears only in `to_projection()` in artifacts.py) — see L04-08.
- manifest_entry_closure=ENFORCED for entries / NOT_ENFORCED for the manifest document evidence:
  entries are closed to exactly `{path,kind,schema_version,producer,digest}` (extra key, missing key,
  producer mismatch, kind mismatch, entry-version drift, duplicate path, omitted path, dangling path,
  subdir/traversal/absolute path → all fail closed, `probe_manifest.py`). The manifest *document*
  itself is not closed: extra top-level keys are accepted and survive into `VerifiedRun.manifest`
  (`probe_versions.py` item 9) although `schemas/gate1/artifact_manifest.v1.json:6-7` declares
  `additionalProperties: false` with exactly four required properties — see L04-02.
- payload_schema_version_validation=PARTIAL evidence: `verify_run` enforces the 7 registry-declared
  payload versions and rejects drift (`test_payload_schema_version_drift_is_rejected`); `load_closed_run`
  enforces none (L04-05). For artifacts with `payload_schema_version=None` there is no positive version
  check at all: an `evaluation_envelope.json` carrying `schema_version="evaluation_envelope.v99"` is
  rejected only incidentally as `UNKNOWN_ENVELOPE_FIELD` (closed envelope key set), not as a version
  violation (`probe_versions.py` item 8). "Registry declarations must agree with every shipped schema
  const" is not mechanized: the only cross-check test asserts 5 of 14 artifacts and silently `continue`s
  the other 9 (`test_registry_payload_versions_agree_with_the_shipped_schemas`,
  `tests/gate1/unit/test_artifacts.py:265-274`); 2 of the 7 declared payload versions
  (`result`='1.0', `frozen_evaluation_inputs`='evaluation_inputs.v1') have no shipped `const` to agree
  with at all (probe_registry_schema.py).
- registry_unique_ids_and_parents=ENFORCED for identity / NOT_ENFORCED for parent-set integrity and path
  form evidence: duplicate `artifact_id` → `DUPLICATE_ARTIFACT_ID`; two ids sharing one path →
  `DUPLICATE_ARTIFACT_PATH`; one id with two paths is unrepresentable in the dataclass and its nearest
  encoding is rejected as a duplicate id; unknown parent → `DANGLING_ARTIFACT_REFERENCE`; parent order
  later than the child → `STAGE_INAPPROPRIATE_REFERENCE` (`probe_identity.py`). NOT enforced:
  `parents` uniqueness (duplicate `("p","p")` accepted although `registry.v1.json:209` says
  `uniqueItems: true`), and every other `$defs/artifact` constraint — `kind` enum, `encoding` enum,
  `order` minimum 0, and the `minLength: 1` fields — is accepted when violated
  (`probe_registry_schema.py` items 2–3). Consequence: `artifact_manifest`'s parent list can silently
  lose a real dependency while `validate_registry` and the guarding test still pass (L04-04).
  Path *form* is unconstrained: `validate_registry` accepts `"../pwned.json"` and absolute paths, and
  `write_run` then writes outside the destination (L04-03).

## FALSIFIED_HYPOTHESES
Each item below was attacked and did NOT break; the invariant holds.
- H1 cycle-detection bypass: self, 2-cycle, 3-cycle, 600-node ring, equal-order cycles, cycles entered
  through an already-`done` node, duplicate-parent edges — all rejected, no hang, no false positive.
- H2 dangling/duplicate identity bypass: unknown parent, duplicate id, duplicate path, id/path empty —
  all rejected (`ARTIFACT_CLOSURE`/`DUPLICATE_*`/`DANGLING_*`).
- H3 digest bypass: artifact bytes tampered, manifest declared digest tampered, one artifact's digest
  substituted for another's, `null` digest, byte swap between two artifacts with both digests repaired —
  first four rejected with `ARTIFACT_DIGEST_MISMATCH`; the repaired byte swap is digest-consistent by
  construction and is caught downstream by `verify_run` semantics (not a closure defect).
- H4 non-canonical bytes bypass: 21 deviations (whitespace, key order, trailing newline/space, BOM,
  duplicate keys, trailing data, NaN/Infinity, `1.00`, `1e2`, `1E+2`, `\u00e9`, surrogate-pair escape,
  lone surrogate; JSONL CRLF, missing trailing LF, blank row, inner space, empty file) — every one
  rejected with `NON_CANONICAL_ARTIFACT_BYTES`; canonical-but-different content rejected with
  `ARTIFACT_DIGEST_MISMATCH` (decode precedes the digest comparison).
- H5 manifest-entry bypass: extra key, missing key, producer mismatch, kind mismatch, entry version
  drift, duplicate entry, omitted entry, dangling entry, subdir/traversal/absolute entry path — all
  rejected.
- H6 run-root confinement bypass (read side): directory in place of a declared file, symlinked file,
  symlinked directory, symlinked run root, missing run root, run root that is a regular file, undeclared
  nested/deep directory, undeclared hidden file, missing declared artifact, missing manifest — all
  `ARTIFACT_CLOSURE`. A hard link to an outside file with identical bytes is accepted, but byte and path
  identity both hold, so no integrity claim is broken.
- H7 run-root trust-anchor substitution: a `registry.v1.json` shipped inside the run root is ignored
  (rejected as an undeclared file); the run cannot supply its own registry.
- H8 version-namespace confusion in all four directions (registry id ↔ manifest document version ↔
  manifest entry version ↔ payload-local version) via `verify_run` — all rejected with
  `UNSUPPORTED_SCHEMA_VERSION`.
- H9 reordered manifest entries: accepted, deterministically (closure is set-based). Not a defect, but
  it means manifest bytes are not bound by any digest (see L04-02).
- H10 validator performance: 4000-node chain 6 ms, 600-node ring 0.7 ms — no exponential blowup.

## CONFIRMED_DEFECTS
### L04-01 | SEVERITY=CRITICAL | FILE=src/gate1/artifacts.py:188,327 (also 288,277-279)
- INVARIANT_AT_RISK: `walk_run_root` documents "reporting each entry's exact type" and the module
  docstring requires the walk to match the registry "including file/directory/symlink type". A
  non-regular, non-symlink filesystem object (FIFO, unix socket) is classified `kind="file"`, passes the
  `entry.kind != "file"` guard at `:277-279`, and is then opened by an unbounded whole-file
  `read_bytes()` at `:327` (and `:288` for the manifest). The fail-closed closure gate therefore does not
  fail closed: it blocks forever, or allocates multiples of the file size.
- REPRODUCTION: `/tmp/l04/probe_paths.py` (items 9/11) and `/tmp/l04/probe_fifo_child.py`,
  `/tmp/l04/probe_verify_fifo_child.py` (subprocess with `timeout=6`), plus
  `/tmp/l04/probe_mem_rss.py`.
  `os.mkfifo(<run_root>/result.json)` (equivalently `artifact_manifest.json`) then `load_closed_run(root)`
  or `verify_run(root)`.
- OBSERVED: `walk_run_root` reports `('result.json', 'file')` for the FIFO; the child prints
  "calling load_closed_run" and is killed after 6 s (TimeoutExpired) — both for an artifact path and for
  `artifact_manifest.json`; `verify_run` hangs identically. A unix socket at a declared path is also
  classified `'file'` and escapes as a raw `OSError: [Errno 102] Operation not supported on socket` (not
  a `Gate1Error`). Size amplification measured: a 1 GiB sparse `result.json` raised peak RSS by
  2048.1 MiB before failing decode. No false ACCEPT was observed — this is an availability/robustness
  break of the trust-anchor closure path, not an integrity break.
- EXPECTED: a declared artifact slot occupied by anything other than a regular file →
  `ARTIFACT_CLOSURE` immediately; no unbounded read on the closure path.
- SUGGESTED_BOUNDED_FIX: in `walk_run_root`, classify with `os.lstat`/`stat.S_ISREG` and report
  `fifo|socket|device|other` for non-regular entries, so `load_closed_run`'s existing
  `entry.kind != "file"` guard rejects them; additionally refuse `read_bytes()` for an entry whose
  `st_size` exceeds a declared maximum artifact size (e.g. a registry-level `max_bytes`) and surface
  `ARTIFACT_CLOSURE` for it. Wrap the manifest/artifact reads so `OSError`/`ValueError` become
  `Gate1Error` (see L04-06).

### L04-02 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:289-310 (schema: schemas/gate1/artifact_manifest.v1.json:6-7)
- INVARIANT_AT_RISK: the manifest is the run's self-description and its shipped schema declares a closed
  record (`additionalProperties: false`, `required = [schema_version, run_shape, registry_digest,
  entries]`). `load_closed_run` checks those four keys individually but never checks the key *set*, and
  `verify_run` re-decodes the manifest independently (`src/gate1/verify.py:306-309`) without any closure
  check, so undeclared top-level fields survive into the "verified" object. The manifest is also not
  bound by any digest anywhere in the tree (no `src/` reader other than `verify.py`; `VerifiedRun`
  exposes `artifact_bytes` including the manifest bytes but nothing hashes them, and entry order is
  free), so those fields are unauthenticated malleable state attached to a verified run.
- REPRODUCTION: `/tmp/l04/probe_manifest.py` (`c-toplevel-extra` block) and
  `/tmp/l04/probe_versions.py` item 9.
  Build a valid run, add `manifest["smuggled"] = {...}` and `manifest["registry_digest_alt"] = "0"*64`
  to `artifact_manifest.json`, re-serialize canonically, then `load_closed_run(root)` / `verify_run(root)`.
- OBSERVED: both calls succeed; `VerifiedRun.manifest` keys are
  `['entries','registry_digest','registry_digest_alt','run_shape','schema_version','smuggled']`.
  (By contrast an extra key inside an *entry* is rejected: `INVALID_ARTIFACT_MANIFEST`.)
- EXPECTED: an undeclared top-level manifest field → `INVALID_ARTIFACT_MANIFEST` (matching
  `additionalProperties: false`), or the shipped schema amended — but not silent acceptance.
- SUGGESTED_BOUNDED_FIX: in `load_closed_run`, after the `schema_version`/`run_shape`/`registry_digest`
  checks, require `set(manifest) == {"schema_version","run_shape","registry_digest","entries"}` and fail
  `INVALID_ARTIFACT_MANIFEST`; mirror the same closure assert in `verify_run`'s manifest re-read (or have
  `verify_run` consume the manifest returned by `load_closed_run`).

### L04-03 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:107-144 (write: :250-255; entry: :233,272)
- INVARIANT_AT_RISK: run-root path confinement is enforced only *indirectly*, by exact set equality
  between the manifest/`expected_paths` and the filesystem walk. Nothing constrains a registry
  `ArtifactSpec.path` to a bare relative filename, and `write_run`/`load_closed_run` never call
  `validate_registry` on a caller-supplied registry, so the "closed versioned registry is the root trust
  anchor" property holds only for the code-shipped `synthetic_v1_registry()`.
- REPRODUCTION: `/tmp/l04/probe_paths.py` items 10 and `/tmp/l04/probe_custom_registry.py`.
  (a) `ArtifactSpec("s","../pwned.json",...)` and `ArtifactSpec("s",str(outside),...)`, each in a
  one-spec `ArtifactRegistry`, passed to `validate_registry` and then to
  `write_run({spec.path: {...}}, run_dir, registry)`.
  (b) a registry whose two specs reference each other at equal order (rejected by `validate_registry`
  with `CYCLIC_ARTIFACT_REFERENCE`) passed to `write_run`/`load_closed_run`.
- OBSERVED: (a) `validate_registry` returns `True` for both; `write_run` writes to
  `<destination>/../pwned.json` (i.e. *outside* the run root) and to the absolute path
  `/var/folders/.../g-pwned-absolute.json` — both files exist after the call.
  (b) `write_run` and `load_closed_run` both succeed on a registry that `validate_registry` rejects, and
  the manifest's `registry_digest` matches that invalid registry.
- EXPECTED: `validate_registry` rejects any `path` that is absolute, empty, contains a path separator,
  or normalizes to anything other than a single in-root filename; `write_run`/`load_closed_run` validate
  a caller-supplied registry before use.
- SUGGESTED_BOUNDED_FIX: add to `validate_registry` a path-confinement clause
  (`path == PurePosixPath(path).name` and `path not in {"", ".", ".."}` and no `os.sep`/`".."`), and call
  `validate_registry(registry)` at the top of `write_run` and `load_closed_run` (idempotent for the
  shipped registry).

### L04-04 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:107-144 vs schemas/gate1/registry.v1.json:142-219
- INVARIANT_AT_RISK: the claimed structural closure "registry declarations must agree with every shipped
  schema `const`; drift → `UNSUPPORTED_SCHEMA_VERSION`" is not mechanized. `validate_registry` never
  consults `registry.v1.json` (no `src/` module reads it — grep probe returns empty), so the code
  registry may violate every structural constraint of its own shipped schema without any runtime
  failure, and the shipped schema pins no per-artifact `schema_version`/`kind`/`producer`/`order`/
  `parents` at all (only the 14 `path` consts).
- REPRODUCTION: `/tmp/l04/probe_registry_schema.py`.
  Build one-spec registries with `parents=()` violating `$defs/artifact` and call `validate_registry`.
- OBSERVED: accepted violations: `kind="NOT_A_KIND"`, `encoding="xml"`, `order=-1`,
  `artifact_id=""`, `path=""`, `producer=""`, `stage=""`, `required="yes"`,
  `payload_schema_version=7`, and duplicate `parents=("p","p")` (schema: `uniqueItems: true`). A
  *dependency-dropping* mutation is worse: replacing one of `artifact_manifest`'s 13 parents with a
  duplicate of another keeps `len(parents) == 13`, yields 12 unique ids, drops a real dependency
  (`comparison`), and still passes `validate_registry` and all three assertions of
  `test_registry_declares_unique_artifact_identity_and_parent_graph`.
  Of the 7 registry-declared payload versions, 5 have a matching shipped `const`
  (`comparison`, `source_split`, `frozen_population`, `evaluation_report`, `artifact_manifest`);
  `result`'s schema has no `const` and `frozen_evaluation_inputs`'s schema file is named
  `evaluation_inputs.v1.json` (so the test's `f"{artifact_id}.v1.json"` lookup misses it) and declares
  no `schema_version` `const` either.
- EXPECTED: registry↔schema drift detectable mechanically (a runtime or test-level check covering all
  14 artifacts and all schema-pinned fields), and `validate_registry` refusing registries that violate
  `registry.v1.json` (kind/encoding enums, `order >= 0`, `minLength` fields, `uniqueItems` parents).
- SUGGESTED_BOUNDED_FIX: add a `validate_registry_against_schema(registry, schema_path)` helper (using
  `gate3/schema_subset.py`-style `const`/`enum` identity if a JSON-Schema dependency is undesirable) and
  call it from `verify_run`; fix the payload-const test to map `artifact_id → schema file` explicitly
  (e.g. via `spec.schema_version`) and to `fail` rather than `continue` when no schema file is found.

### L04-05 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:312-331
- INVARIANT_AT_RISK: the registry declares a payload-local `schema_version` per artifact
  (`ArtifactSpec.payload_schema_version`) and the project claims payload-version validation (T9-1), but
  `load_closed_run` — the artifacts module's closure API and the function whose docstring promises the
  canonical payloads of a closed run root — performs no payload-version check. A run root that
  `load_closed_run` accepts can carry a future/invalid payload version; only `verify_run`
  (`src/gate1/verify.py:130-144`) rejects it, and only for the 7 of 14 specs that declare a version.
- REPRODUCTION: `/tmp/l04/probe_digest.py` item 8 and `/tmp/l04/probe_versions.py` item 11.
  `seal(root, "result.json", {"schema_version": "result.v99", "future": True})` (digest repaired) then
  `load_closed_run(root)`; then the same rewrite plus `verify_run(root)`.
- OBSERVED: `load_closed_run` returns `{'future': True, 'schema_version': 'result.v99'}` for
  `result.json` (registry declares `payload_schema_version='1.0'`); `verify_run` raises
  `UNSUPPORTED_SCHEMA_VERSION`.
- EXPECTED: the closure API validates (or at minimum exposes) the declared payload version, so a
  "closed run" cannot carry an unsupported payload schema.
- SUGGESTED_BOUNDED_FIX: move `_verify_payload_versions` (or an equivalent
  `registry`-driven loop) into `load_closed_run` after decoding, or have `load_closed_run` return the
  decoded payloads only after asserting `payload["schema_version"] == spec.payload_schema_version` for
  every spec that declares one (and document that `None` means "unversioned").

### L04-06 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:327,288,243,255
- INVARIANT_AT_RISK: `errors.py` states that "every failure identity in the Gate-1 surface is a named
  member of this closed vocabulary" (`Gate1Error.code`). Several filesystem failures on the closure path
  escape as raw `OSError` family exceptions instead.
- REPRODUCTION: `/tmp/l04/probe_paths.py` items 7–9 and `/tmp/l04/probe_fifo_child.py` (socket mode).
  (a) `chmod 000 <run_root>/result.json`, then `load_closed_run(root)`.
  (b) a unix socket at a declared artifact path, then `load_closed_run(root)`.
  (c) `write_run(payloads(), <path to an existing regular file>)`.
- OBSERVED: (a) `PermissionError: [Errno 13] Permission denied ...` (not a `Gate1Error`);
  (b) `OSError: [Errno 102] Operation not supported on socket` (not a `Gate1Error`);
  (c) the destination guard `destination.exists() and any(destination.iterdir())` raises
  `NotADirectoryError` for an existing regular file instead of `ARTIFACT_CLOSURE`.
- EXPECTED: a named failure (`ARTIFACT_CLOSURE` / `INVALID_ARTIFACT_MANIFEST`) for an unreadable,
  non-regular, or non-directory target.
- SUGGESTED_BOUNDED_FIX: wrap the manifest/artifact reads and the destination-is-directory guard in
  `try/except OSError` and re-raise via `_fail("ARTIFACT_CLOSURE", ...)`; combine with the `stat`-based
  type check from L04-01 so unreadable/non-regular entries are rejected before opening.

### L04-07 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:293-294
- INVARIANT_AT_RISK: the only binding between a run root and the code-shipped trust anchor is the
  manifest's `registry_digest`. A mismatch is reported as `UNSUPPORTED_SCHEMA_VERSION`
  ("manifest does not reference the shipped registry"), although the closed vocabulary contains
  `ARTIFACT_REGISTRY_ID_MISMATCH` and `INVALID_ARTIFACT_REGISTRY`; a machine consumer that treats
  `UNSUPPORTED_SCHEMA_VERSION` as "the producer used a newer schema" is misled. No test exercises this
  branch (`grep -rn "registry_digest" tests/` shows only equality assertions at
  `tests/gate1/unit/test_artifacts.py:93,227`).
- REPRODUCTION: `/tmp/l04/probe_manifest.py` (`c-regdigest` block): set
  `manifest["registry_digest"] = "0"*64`, then `load_closed_run(root)`.
- OBSERVED: `UNSUPPORTED_SCHEMA_VERSION: manifest does not reference the shipped registry`.
- EXPECTED: a registry/digest failure identity (or `ARTIFACT_CLOSURE`), and a regression test for a
  tampered `registry_digest`.
- SUGGESTED_BOUNDED_FIX: raise `ARTIFACT_REGISTRY_ID_MISMATCH` (or `INVALID_ARTIFACT_REGISTRY`) for a
  `registry_digest` mismatch, keeping `UNSUPPORTED_SCHEMA_VERSION` for the manifest/entry version
  checks only; add a test.

### L04-08 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:124-125,44-51
- INVARIANT_AT_RISK: `STAGE_INAPPROPRIATE_REFERENCE` is decided purely by the integer `order`
  (`known[parent].order > spec.order`). The declared `ArtifactSpec.stage` string — required by
  `registry.v1.json` and stored in the registry digest — is never read by any validator, so a
  same-`order` edge can cross declared stages in the wrong direction and garbage stage values pass.
- REPRODUCTION: `/tmp/l04/probe_cycles.py` (equal-order-cross-stage and garbage-stages cases).
- OBSERVED: a `stage="comparison"` artifact with `order=0` depending on a `stage="evaluation"`
  artifact with `order=0` passes `validate_registry`; relabelling every shipped spec's `stage` to
  `"NOT-A-STAGE"` also passes.
- EXPECTED: either `stage` participates in the reference-direction rule (a parent may not belong to a
  later stage) or the field is removed from the contract; today the failure name overstates what is
  enforced and the field is dead metadata in a schema-required slot.
- SUGGESTED_BOUNDED_FIX: add a stage-ordering table (comparison < split/accounting < ranking <
  evaluation < result) and reject a parent whose stage rank exceeds the child's (with equal ranks
  allowed), or validate `stage` against the closed set at minimum.

## TEST_EFFICACY_FINDINGS
Run as `PYTHONPATH=src:experiments:/tmp/l04 VARIANT=<v> ./.venv-gate1/bin/python -m pytest
tests/gate1/unit/test_artifacts.py -q -p noop_validate_plugin` (`/tmp/l04/noop_validate_plugin.py`;
the plugin patches after test-module import so the two failure modes are distinguishable).
- T1 Tautological assertion. `tests/gate1/unit/test_artifacts.py:76`:
  `assert registry_digest(registry) == registry.digest`. `ArtifactRegistry.digest` is
  `return registry_digest(self)` (`src/gate1/artifacts.py:96-98`), so both sides are the same call; the
  assertion cannot fail and tests nothing. A real check would pin the digest against a recorded
  constant or recompute the projection independently.
- T2 The production wiring of the validator is untested. `VARIANT=module` (only
  `gate1.artifacts.validate_registry` replaced by a no-op, i.e. simulating removal of the
  `validate_registry(registry)` call inside `synthetic_v1_registry()`) → **21 passed**. Only
  `VARIANT=both` (function removed everywhere) → 4 failed
  (`test_duplicate_artifact_identity_fails_closed`, `test_dangling_parent_reference_fails_closed`,
  `test_stage_inappropriate_parent_reference_fails_closed`,
  `test_cyclic_parent_reference_fails_closed`). So the four named-failure tests are non-vacuous with
  respect to the function body, but no test detects the constructor-level wiring being dropped.
- T3 Shape assertion instead of recomputation.
  `test_registry_declares_unique_artifact_identity_and_parent_graph`
  (`tests/gate1/unit/test_artifacts.py:231-237`) asserts only that `artifact_manifest.parents` is
  non-empty and has length 13. `probe_registry_schema.py` shows that replacing one parent with a
  duplicate of another (13 entries, 12 unique ids, the `comparison` dependency dropped) satisfies all
  three assertions and `validate_registry`; the test never recomputes the declared parent *set* (e.g.
  `set(parents) == {s.artifact_id for s in specs} - {"artifact_manifest"}`).
- T4 Silent skips in the registry↔schema cross-check.
  `test_registry_payload_versions_agree_with_the_shipped_schemas`
  (`tests/gate1/unit/test_artifacts.py:265-274`) walks `spec.artifact_id` and does
  `if not schema_path.exists(): continue`. Measured coverage (`probe_versions.py` item 12):
  5 asserted (`comparison`, `source_split`, `frozen_population`, `evaluation_report`,
  `artifact_manifest`); 7 skipped because the schema file name does not match the artifact id
  (`capability_descriptors`, `ranking_inputs`, `candidate_outputs`, `arm_outputs`, `ranked_outputs`,
  `unit_dispositions`, `frozen_evaluation_inputs`); 2 skipped because the schema has no
  `properties.schema_version.const` (`evaluation_envelope`, `result`). The test therefore cannot detect
  registry↔schema drift for 9 of 14 artifacts and reports no skip signal.
- T5 Test name/coverage mismatch.
  `test_exact_walk_matches_manifest_path_set_including_symlinks_and_empty_dirs`
  (`tests/gate1/unit/test_artifacts.py:119-126`) creates no empty directory (that case lives in
  `test_missing_required_and_unexpected_file_or_directory_rejected`) and asserts the walk shape against a
  hardcoded `EXPECTED_PATHS` literal rather than deriving it.
- T6 The trust-anchor test does not test the trust anchor.
  `test_load_closed_run_ignores_a_registry_supplied_by_the_run_directory`
  (`tests/gate1/unit/test_artifacts.py:200-205`) asserts `ARTIFACT_CLOSURE` after adding a file to the run
  root; that assertion is satisfied by the generic "unexpected file" branch and would also pass if
  `load_closed_run` preferred a run-supplied registry. The actual binding (tampered `registry_digest`) has
  no test at all — see L04-07.
- T7 Untested named failure. `EMPTY_ARTIFACT_ROOTS` (`src/gate1/lineage.py:322`) is never referenced by
  any test (`grep -rn EMPTY_ARTIFACT_ROOTS tests/` → none). `probe_empty_roots.py` confirms it fires for
  an empty list, empty tuple, and exhausted generator, so the branch is live but uncovered. Note this
  identity is not on the run-root closure path (`artifacts.py` never emits it); it belongs to
  `lineage.validate_lineage`.
- T8 Untested paths confirmed by probe: manifest top-level key closure (L04-02), tampered
  `registry_digest` (L04-07), non-regular file types (L04-01), registry path confinement / unvalidated
  caller-supplied registries (L04-03), payload versions of `result` and `frozen_evaluation_inputs`
  (L04-04/L04-05).

## EVIDENCE
Probe files (all under `/tmp/l04/`, no repository writes):
- `common.py` — shared harness: minimal payload set matching `test_artifacts.payloads()`, canonical
  re-sealing with digest repair, `Expect` assertion recorder.
- `probe_cycles.py` — self/2/3/600-node cycles with a 10 s SIGALRM guard; 4000-node chain; diamond;
  duplicate parents; equal-order cross-stage; garbage stages; shipped registry. → `[cycles] PASS`
  (ring 0.0007 s, chain 0.0063 s).
- `probe_identity.py` — duplicate id, duplicate path, one-id-two-paths, dangling parent, empty
  identity, bad enums. → `[identity] PASS`.
- `probe_manifest.py` — entry closure, producer/kind/version, duplicate/omitted/dangling entry,
  reordering, top-level extra keys, missing run_shape/entries, path traversal/subdir/absolute entry
  paths, manifest non-canonical bytes, registry_digest tamper. → `[manifest] PASS`
  (`top_level_extra_keys_loaded_ok=True`; `tampered registry_digest -> UNSUPPORTED_SCHEMA_VERSION`).
- `probe_digest.py` — byte/digest/cross-substitution/null-digest tampering, run-supplied registry,
  decode-vs-digest ordering, empty artifacts, repaired byte swap, future payload version,
  manifest malleability. → `[digest] PASS`
  (`load_closed_run accepts payload schema_version='result.v99'`).
- `probe_versions.py` — four-namespace confusion matrix through `verify_run`; undeclared manifest keys;
  `load_closed_run` payload-version gap; payload-const coverage table. → `[versions] PASS`.
- `probe_canonical.py` — 30-byte-sequence canonicality matrix. → 21 non-canonical deviations all
  `NON_CANONICAL_ARTIFACT_BYTES`; 8 canonical rewrites `ARTIFACT_DIGEST_MISMATCH` (expected, digest not
  repaired).
- `probe_paths.py` — directory-in-place-of-file, symlinked file/dir/root, missing/file roots, nested and
  hidden undeclared entries, unreadable artifact, hard link, FIFO/socket subprocess probes, registry
  path escape. → `[fs] PASS` (FIFO artifact and manifest HANG at 6 s; socket → raw `OSError`;
  traversal/absolute registry paths → `validate_registry -> True` and files written outside the run
  root).
- `probe_fifo_child.py`, `probe_verify_fifo_child.py` — subprocess children that `mkfifo` a declared
  artifact slot and call `load_closed_run` / `verify_run`; both killed by the parent `timeout=6`.
- `probe_mem_rss.py` — 1 GiB sparse artifact: `peak_rss delta = 2048.1 MiB` before
  `NON_CANONICAL_ARTIFACT_BYTES`.
- `probe_registry_schema.py` — `registry.v1.json` constraint matrix vs `validate_registry`; duplicate
  parents; dependency-dropping parent mutation vs the guarding test's assertions; payload-const coverage
  table. → `[registry-schema] PASS`.
- `probe_custom_registry.py` — cyclic registry through `write_run` + `load_closed_run`. → both succeed;
  `manifest.registry_digest == cyclic.digest`.
- `probe_empty_roots.py` — `EMPTY_ARTIFACT_ROOTS` for empty list/tuple/generator; no test references it.
- `noop_validate_plugin.py` — pytest plugin for the validator-removal experiments (VARIANT=module /
  both).

Commands (exact):
```
PYTHONPATH=src:experiments ./.venv-gate1/bin/python -m pytest tests/gate1/unit -q          # 259 passed
PYTHONPATH=src:experiments ./.venv-gate1/bin/python -m pytest tests/gate1/integration -q   # 27 passed
PYTHONPATH=src:experiments ./.venv-gate1/bin/python -m pytest tests/gate1/unit/test_artifacts.py -q  # 21 passed
PYTHONPATH=src:experiments ./.venv-gate1/bin/python /tmp/l04/<probe>.py
PYTHONPATH=src:experiments:/tmp/l04 VARIANT=module ./.venv-gate1/bin/python -m pytest \
    tests/gate1/unit/test_artifacts.py -q -p noop_validate_plugin    # 21 passed
PYTHONPATH=src:experiments:/tmp/l04 VARIANT=both ./.venv-gate1/bin/python -m pytest \
    tests/gate1/unit/test_artifacts.py -q -p noop_validate_plugin    # 4 failed, 17 passed
```

Environmental notes (not defects, recorded for honesty):
- **Concurrent lane activity in this shared worktree.** `git status` shows `src/gate1/lineage.py`
  (+131/-24) and `tests/gate1/unit/test_lineage.py` (+168) modified by another lane while this lane was
  running; neither was written by this lane, whose only repository write is this memo. This is the most
  likely cause of one early combined `pytest tests/gate1 -q` invocation reporting `15 failed, 271 passed`
  — the identical command then passed 286/286 on four consecutive runs, including under 6 GiB of external
  memory pressure. That failure is UNREPRODUCED and is not claimed as a Gate-1 defect.
- **Attribution to BASE_SHA.** `git hash-object` equals `git rev-parse HEAD:<path>` for
  `src/gate1/artifacts.py` (37b3c971…), `src/gate1/verify.py` (c26ba07d…), `src/gate1/canonical.py`,
  `src/gate1/errors.py`, everything under `schemas/gate1/`, and
  `tests/gate1/unit/test_artifacts.py`, so L04-01…L04-08 and T1–T6/T8 are measured against the base
  commit. The only claim touching the concurrently-edited file is T7 (`EMPTY_ARTIFACT_ROOTS`), which was
  re-verified at HEAD: `git show HEAD:src/gate1/lineage.py` line 322 contains the `_fail`, and
  `git show HEAD:tests/gate1/unit/test_lineage.py` contains zero references to it.
- `walk_run_root`/`load_closed_run` were only ever pointed at `/tmp`-resident run roots; the repository
  tree was never used as a probe target.
