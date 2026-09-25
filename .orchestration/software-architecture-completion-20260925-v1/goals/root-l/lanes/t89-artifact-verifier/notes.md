# lane-t89-artifact-verifier — Root-L Task 8 / Task 9 contract & adversarial matrix

**Base SHA (verified):** `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
**Binding source commit:** `063de4075763193468c20e97bbcbac367aebb326`
**Write mode:** read-only lane; this file and `report.json` are the only writes.
**Status:** specification only. No `src/gate2/**`, `schemas/gate2/**`, or `tests/gate2/**` file was created or modified.
At the base SHA those three trees do not exist, so every implementation sketch below is a specification, not a measured result.

Full machine-readable detail: [`report.json`](report.json).

---

## 1. Binding source quoted verbatim

From `docs/superpowers/plans/2026-09-24-root-c-gate2-reliability-implementation-plan.md`, "Frozen public interfaces", third paragraph (blob read at `063de407`):

> When artifact policy permits publication, the exact bundle set has seven files: `preregistration.json`, `workload.json`, `attempts.jsonl`, `observations.jsonl`, `fault_recovery.jsonl`, `decision.json`, and `bundle.json`. `bundle.json` is the manifest and lists the exact six payload paths, types, schema versions, digests, producer identity, policy refs, and input refs; it has no self-digest. If a required artifact publication policy is denied, write no governed bundle and return only the allowed in-memory `PRECONDITION_UNMET`; do not publish a decision artifact. If publication is permitted but the run is blocked before any preregistered attempt begins, `attempts.jsonl` MUST NOT be empty and MUST contain exactly one run-level sentinel row `{record_kind: RUN, status: NOT_STARTED, attempt_id: null, reason: <nonempty>}`. That sentinel is not an `AttemptRecord`, and no preregistered `AttemptRecord` is fabricated. `observations.jsonl` MAY be empty only if no observation record class began and the frozen protocol permits that blocked state. `fault_recovery.jsonl` MAY be empty only if no fault/recovery record class began and the frozen protocol permits that blocked state. Once attempts begin, `attempts.jsonl` contains exactly one terminal `AttemptRecord` (`COMPLETED`, `FAILED`, `OMITTED`, or `EXCLUDED`) for every preregistered attempt ID; no run-level `NOT_STARTED` sentinel may substitute for a missing attempt record, and attempt conservation remains exact. Observation and fault/recovery records obey their own preregistered required/optional accounting. The verifier derives the expected seven-path set and schema dispatch from checked-in version/type rules and the frozen preregistration, never from the untrusted manifest. Six payload schemas are `preregistration.json`, `workload.json`, `measurement.json` (closed discriminated variants for the run-level sentinel, attempts, and observations), `fault_recovery.json`, `decision.json`, and `evidence_bundle.json` under `schemas/gate2/`; every schema is strict-closed. `bundle.json` schema version/types are selected from verifier-internal allowlist, never an artifact-supplied schema path. A verifier report is returned to the caller and is not a member of the input bundle.

Two adjacent binding paragraphs:

> `artifacts.py` exposes `EXPECTED_BUNDLE_PATHS` as the seven exact relative POSIX paths stated below. `verify.py` owns a separately declared internal path/type/schema allowlist and must not import this producer constant.

> Canonical artifacts use gate0.canonical_json UTF-8 canonical bytes and SHA-256 from gate0.identity. Bundle-relative paths use normalized POSIX relative paths only; absolute paths, dot segments, symlinks escaping the root, non-regular files, duplicate resolved paths/IDs, and unreferenced load-bearing files fail closed. These helpers may be reused only as pure canonicalization/digest primitives, not as producer decision logic.

---

## 2. The exact bundle contract

### 2.1 Seven paths in canonical order

| # | Relative POSIX path | Role | Schema under `schemas/gate2/` | Serialization |
|---|---|---|---|---|
| 1 | `preregistration.json` | payload | `preregistration.json` | JSON object |
| 2 | `workload.json` | payload | `workload.json` | JSON object |
| 3 | `attempts.jsonl` | payload | `measurement.json` (variants `RUN`, `ATTEMPT`) | JSONL |
| 4 | `observations.jsonl` | payload | `measurement.json` (variant `OBSERVATION`) | JSONL |
| 5 | `fault_recovery.jsonl` | payload | `fault_recovery.json` | JSONL |
| 6 | `decision.json` | payload | `decision.json` | JSON object |
| 7 | `bundle.json` | **manifest** | `evidence_bundle.json` | JSON object |

Six payloads, one manifest, six schema documents. The mapping is not 1:1: `evidence_bundle.json` is the *manifest's* schema and `measurement.json` covers *two* payload files. Keep the plan's wording; do not invent a sixth payload.

Canonical order is the order above. The manifest `artifacts` array must follow that order restricted to payloads. Lexicographic order is a different order and must not be used, otherwise two conforming implementations can emit different canonical manifest bytes.

### 2.2 Manifest key set

`bundle.json` has exactly these eleven top-level keys and no others:

`schema_version`, `record_type`, `bundle_id`, `run_id`, `preregistration_id`, `protocol_version`, `scope`, `producer`, `policy_refs`, `input_refs`, `artifacts`

- `schema_version` = `"gate2.evidence_bundle.v1"` (const), `record_type` = `"gate2.evidence_bundle"` (const), `scope` = `"synthetic_local"` (const).
- `producer` = `{producer_id, producer_kind:"deterministic_tool", producer_version, execution_commit, root_c_commit}`.
- `policy_refs` = one `{artifact_type, policy_decision_id, decision:"ALLOW", policy_digest}` per governed payload artifact type, ordered by `artifact_type`.
- `input_refs` = `[{ref_id, path, digest}]`, including the sealed preregistration ref and the Root-F code-identity ref.
- `artifacts` = exactly six `{path, artifact_type, schema_version, media_type, digest, byte_count, record_count}` entries in canonical order.

**NO SELF-DIGEST.** Any `digest`, `record_digest`, `manifest_digest`, `bundle_digest`, or `self_digest` key is an additional property and therefore a strict-closed violation. A bundle/manifest digest *may* exist as a **derived** value computed by a reader over canonical manifest bytes — this is what Task 10's `first.bundle_digest == second.bundle_digest` compares — but it is never stored in the bundle and never read from it. Do **not** copy `review_bundle.py`'s `record_digest` envelope idiom here; that module legitimately has a self-digest and Gate-2 explicitly does not.

### 2.3 Why the expected set can never come from the manifest

The manifest is *inside* the artifact under test. A control input the attacker can rewrite cannot constrain the attacker: a pruned manifest (drop a payload ref **and** its file) is perfectly self-consistent, so a manifest-derived expected set accepts it — precisely the attack named by Task 9's `test_manifest_rewrite_cannot_prune_or_add_artifacts`.

Resolution order the verifier must use:

1. **Path set, canonical order, per-path schema/type dispatch** ← `verify.py`'s own separately declared allowlist plus the checked-in `schemas/gate2/*.json` version/type rules.
2. **Expected IDs, accounting, policy refs, scope, identity digests** ← the sealed `preregistration.json` (its own seal digest recomputed and its required-field closure enforced).
3. **Everything in `bundle.json`** ← treated as an untrusted *claim* to be checked, never as a control input.
4. **`verify.py` must not import `artifacts.py`'s `EXPECTED_BUNDLE_PATHS`**, because a shared producer constant makes the verifier follow producer edits instead of failing a drift guard. Drift is caught test-side instead (see §4.5).

### 2.4 Path and file rules

Normalized POSIX relative paths only: no leading `/`, no `.`/`..`/empty segment, no leading `./`, no trailing `/`, no `//`, no backslash, no NUL/newline, non-empty. Check `is_absolute()` **before** joining, then `resolve(strict=True)` and require `bundle_root.resolve()` to be a parent. Resolution is *not* the primary escape check — it accepts in-root dot segments the contract forbids. Every member must be a regular file: check `is_symlink()` and `stat` before opening; symlink (in-root or escaping), directory, FIFO, socket, device all fail closed. The bundle directory is listed **unfiltered** and compared to the expected set, so a directory occupying a payload path is detected. `attempts.jsonl` is never a directory, never a FIFO, never empty.

---

## 3. Run-level sentinel rules

### 3.1 When a governed bundle may not be published at all

If the effective policy decision for **any** required governed artifact type is absent or not an allow, the run returns the in-memory `PRECONDITION_UNMET` only: no bundle, no decision artifact, no directory. Verifiable converse: the verifier refuses any *published* bundle whose sealed preregistration lacks an effective `ALLOW` for every governed payload artifact type present.

### 3.2 When the RUN sentinel is mandatory

Publication permitted **and** the run blocked before any preregistered attempt begins. Then `attempts.jsonl` is non-empty and contains exactly one row:

```
{"record_id":"run_sentinel","record_kind":"RUN","status":"NOT_STARTED","attempt_id":null,"reason":"<nonempty, non-blank>"}
```

Preconditions the verifier recomputes: (1) preregistration sealed, digest-verified, strict-closed, identities matching; (2) every governed policy ref an effective `ALLOW`; (3) zero ATTEMPT rows and a non-empty preregistered expected attempt set; (4) no observation class and no fault/recovery record begun; (5) recomputed disposition is a non-outcome disposition.

`record_id` is required because `gate0.canonical_json.canonical_jsonl` demands a unique string `record_id` on every row. No preregistered attempt id may equal `run_sentinel`.

### 3.3 Empty-file rules

| File | Empty allowed? |
|---|---|
| `attempts.jsonl` | **Never.** ≥1 ATTEMPT rows with exact conservation, or exactly one RUN sentinel. 0 bytes is always `ATTEMPTS_FILE_EMPTY`. |
| `observations.jsonl` | Exactly 0 bytes **only if** no observation record class began **and** the frozen preregistration permits that blocked state. |
| `fault_recovery.jsonl` | Same rule, evaluated **independently**. A non-empty fault file never licenses an empty observation file. |

Empty means **exactly 0 bytes**, exempt from `normalize_jsonl_bytes` (which raises on empty input). A file containing only `\n`, whitespace, or a lone `{}` is *not* empty and is refused. `record_count` must be 0 for an accepted empty file.

### 3.4 Conservation once attempts begin

`{row.attempt_id for row in attempts if row.record_kind == "ATTEMPT"} == set(preregistration.expected_attempt_ids)` as **exact set equality** — no missing, no extra, no duplicate ids. Every row's `terminal_state` ∈ {`COMPLETED`,`FAILED`,`OMITTED`,`EXCLUDED`}; `validity` ∈ {`VALID`,`INVALID`} is a separate field; `OMITTED`/`EXCLUDED` carry a non-empty reason; `EXCLUDED` only when frozen in the preregistration; zero RUN rows present. No run-level `NOT_STARTED` sentinel may substitute for a missing attempt record. The verifier also recomputes required metric×attempt cell conservation and the derived denominators.

Recommended mechanical definition of "attempts have begun", evaluated over the whole bundle: any ATTEMPT row, or any `observations.jsonl` row, or any `fault_recovery.jsonl` row, or a `decision.json` claiming an outcome disposition. This cannot be gamed by moving evidence between files.

### 3.5 RUN vs ATTEMPT: a closed discriminated union

| | RUN sentinel | ATTEMPT record |
|---|---|---|
| `record_kind` | `"RUN"` (required, no default) | `"ATTEMPT"` (required, no default) |
| `attempt_id` | `null` (required null) | preregistered non-null opaque id |
| `status` | `"NOT_STARTED"` | **forbidden field** |
| `terminal_state` | **forbidden field** | one of the four terminal values |
| `validity` | **forbidden field** | `VALID`/`INVALID` |
| `process_id`/`run_id` | forbidden | required |

Each variant is its own strict-closed branch (`oneOf` + `additionalProperties:false` per branch), so fields exclusive to the other branch are additional-property errors. `record_kind` has no default, so no coercion by defaulting. `NOT_STARTED` is a RUN status and is **not** a member of `AttemptTerminalState`. The verifier **partitions rows by `record_kind` before counting**: RUN rows contribute to a separate sentinel count (0 or 1) and zero attempts, zero denominators, zero summaries.

Why coercion must be impossible: if the sentinel could be counted as an attempt, a run that lost attempt records could be republished as a complete pre-attempt blocked run — converting missing evidence into an admissible blocked state. Counting is the attack surface, so partition-before-count is the enforcement, not documentation.

Mutual exclusion: a bundle with a RUN sentinel **and** any ATTEMPT row is invalid; more than one RUN row is invalid; a RUN sentinel with any started evidence is invalid.

---

## 4. Verifier independence design (the core deliverable)

### 4.1 Requirement

> `verify.py` must not import/call `decision.py` or any producer validity/summary/bundle-building function, and must not import `artifacts.py`'s `EXPECTED_BUNDLE_PATHS` producer constant.

### 4.2 Forbidden set

`gate2.decision`, `gate2.artifacts`, `gate2.measurement`, **plus** `gate2.preregistration`, `gate2.workload`, `gate2.faults`, `gate2.recovery`, and any other `gate2.*` module except `gate2.contracts`. Also forbidden by name: `derive_disposition`, `reconcile_attempts`, `summarize`, `write_bundle`, `build_bundle`, `validate_artifact_set`, `evaluate_recovery`, `verify_preregistration`, `build_workload`, `EXPECTED_BUNDLE_PATHS`, `EXPECTED_BUNDLE_FILES`.

**Why recovery/preregistration are added to the plan's literal list:** the verifier must produce *verifier-derived* protocol validity, and §9 validity requires successful declared fault injection. Reusing `evaluate_recovery` or `verify_preregistration` lets a tampered fault record or a tampered seal be blessed by producer logic that is not the verifier's own, collapsing the independence property.

### 4.3 Allowed shared primitives (kept narrow)

- `gate0.canonical_json`: `canonical_bytes`, `canonical_jsonl`, `normalize_jsonl_bytes`
- `gate0.identity`: `digest_bytes`, `validate_digest`, `validate_opaque_id`
- `gate2.contracts`: **classes only** — `VerificationReport` and the frozen closed enums, from a literal allowed-name list; no function imported or called.

Explicitly *not* shared: `gate0.identity.opaque_id` (minting is producer logic), `canonical_text` (superfluous; invites divergent trailing-LF policy), `normalize_markdown_bytes`, anything from `src/vip_fvs/**`.

`gate2.contracts` cannot be forbidden outright: the frozen interface is `verify_bundle(bundle_root) -> VerificationReport` and Task 1 defines `VerificationReport` in `contracts.py`, so a strict no-`gate2` rule would force T9 to redeclare a T1 type. Contracts-only, classes-only is the narrowest rule that still returns the frozen type.

**Narrowness mechanism:** `verify.py` declares `_SHARED_PRIMITIVE_ALLOWLIST` as an explicit literal. The independence test asserts **equality** (not subset) between the names actually imported from `gate0`/`gate2` and that literal. Adding a fourth shared symbol fails a test and forces a reviewed widening — that is the mechanism that stops the shared surface creeping toward producer logic.

### 4.4 Proof mechanism (three parts in one node)

**Node id:** `tests/gate2/integration/test_bundle_verifier.py::test_verifier_does_not_call_producer_reducer_or_bundle_builder`

1. **Static AST/import allowlist equality** on `src/gate2/verify.py`: `gate2.*` imports ⊆ `{gate2.contracts}`; names imported from `gate2.contracts` are all classes from a literal list; names imported from `gate0` equal `_SHARED_PRIMITIVE_ALLOWLIST` exactly; no forbidden `Name`/`Attribute` id appears.
2. **Runtime import sentinel, in an isolated subprocess.** `gate2.decision`, `gate2.artifacts`, `gate2.measurement`, `gate2.preregistration`, `gate2.workload`, `gate2.faults`, `gate2.recovery` are replaced in `sys.modules` by a `types.ModuleType` subclass overriding `__getattribute__` so **any** non-metadata attribute access raises `PRODUCER_ACCESS_BLOCKED`, backed by a `MetaPathFinder` so the real module bodies are **never executed**. The sentinels are installed before `gate2.verify` is imported. Then `verify_bundle(valid_root)` must return `valid=True` with the correct recomputed disposition, the sentinel objects must still be the ones installed (real modules never loaded), and the refusal counter must be 0.
3. **Non-vacuity self-test.** The *same* harness runs probe programs that do `from gate2.decision import derive_disposition`, `import gate2.artifacts; gate2.artifacts.EXPECTED_BUNDLE_PATHS`, and `from gate2.measurement import reconcile_attempts`; each must fail with `PRODUCER_ACCESS_BLOCKED`. Only if all probes trip is the detector proven live. Without this part, a mistyped module name in the sentinel list would make part 2 pass forever — the greenfield risk of a test that can never fail.

Sentinel granularity is attribute access on the module object, so **transitive** use is caught too. The residual loophole (reading the sentinel's empty `__dict__`) yields no producer callable or constant.

A corroborating second mechanism is recommended inside the same node: copy `src/gate2` to `tmp_path`, overwrite `decision.py`/`artifacts.py`/`measurement.py` in the **copy** with `__getattr__`-raising sentinels, and put the copy first on `PYTHONPATH`. This defeats any "poisoned too late" objection at the cost of a file copy.

### 4.5 Independence from `gate2.measurement` accounting, and the drift guard

The sentinel covers `gate2.measurement` directly. The **semantic** proof is `test_verifier_rejects_semantic_tamper_after_all_digests_recomputed`: it mutates an observation value (12 → 12000) and re-seals every digest. A verifier that delegated summary computation to `reconcile_attempts` would necessarily **agree** with the tampered summary and return `valid=True`, so the node fails. The two nodes are mutually load-bearing: the sentinel proves the call is absent, the tamper node proves the absence produces independent meaning.

Precondition: `src/gate2/__init__.py` must not re-export producer functions, or the sentinel harness cannot import `gate2.verify` cleanly. Freeze it as an attribute-free namespace package and assert that.

**Drift guard (test-side, legitimate):** the test file may import both sides and assert `tuple(verify._EXPECTED_BUNDLE_PATHS) == tuple(artifacts.EXPECTED_BUNDLE_PATHS)` plus `len == 7` and `len(payloads) == 6`. `verify.py` itself never imports `artifacts.py`, but a future producer edit that drifts the constant now fails a test.

### 4.6 Verifier report

`VerificationReport(valid, protocol_validity, recomputed_disposition, eligible_candidate_id, failures)` — exactly five fields. Because that field set is frozen, **"eligibility is not adoption" is provable from the type**: there is no adoption, export, production, or gate-promotion field to set. The report is returned to the caller and never written into the bundle; after verification the directory still contains exactly seven files. The verifier keeps no cache — a node mutates a bundle *after* a successful verification of the same path and requires the second call to fail.

---

## 5. Adversarial test matrix

Full arrangements, expected outcomes, and per-node non-tautology analysis are in `report.json` (`t8_test_matrix`, `t9_test_matrix`). Node ids are exactly the nine Task 8 names and the twelve Task 9 names from the plan; no node was added, renamed, or dropped.

**Total: 21 nodes (T8 = 9, T9 = 12). Mandatory positive controls: `test_bundle_has_exact_seven_paths_and_six_payload_refs` (T8) and `test_verifier_accepts_valid_closed_bundle` (T9).** Every other node materializes the same valid bundle first and applies exactly one mutation, so a failure is attributable to the mutation rather than to a broken fixture.

| Node | Attacks covered |
|---|---|
| T8-1 `..._bytes_are_deterministic_for_same_records` | determinism, `PYTHONHASHSEED` variation |
| T8-2 `..._has_exact_seven_paths_and_six_payload_refs` (control) | exact-seven closure, manifest key set, no self-digest |
| T8-3 `..._rejects_missing_unexpected_duplicate_and_dangling_artifacts` | missing/extra artifact, duplicate resolved path, duplicate id, dangling ref, unreferenced file, policy-denied no-publish |
| T8-4 `..._rejects_digest_mismatch_and_path_escape` | digest mismatch, ref tampering, path escape, absolute path, dot segments, invalid path |
| T8-5 `..._labels_scope_synthetic_local` | `synthetic_local` label, scope relabel |
| T8-6 `..._has_exactly_one_run_sentinel` | blocked pre-attempt, RUN sentinel shape, union closure |
| T8-7 `..._is_never_ambiguously_empty...` | empty-file asymmetry, attempts never empty |
| T8-8 `..._sentinel_is_not_counted_as_attempt_record` | sentinel ≠ attempt, denominator conservation |
| T8-9 `..._may_be_empty_only_under_frozen_blocked_rule` | empty rules, blocked-state permission |
| T9-1 `test_verifier_accepts_valid_closed_bundle` (control) | bytes-only input, report not in bundle, verifier determinism |
| T9-2 `..._rejects_forged_validity_with_raw_attempts` | forged validity, claimed-vs-recomputed, fresh-process identity |
| T9-3 `..._rejects_forged_decision_and_disposition` | forged disposition, precedence, eligibility preconditions, free text |
| T9-4 `..._rejects_digest_reference_and_closure_tampering` | digest mismatch, ref tampering, byte/record count, non-canonical bytes |
| T9-5 `test_manifest_rewrite_cannot_prune_or_add_artifacts` | manifest pruning/addition, allowlist independence |
| T9-6 `..._rejects_schema_downgrade_or_untrusted_schema_path` | schema downgrade, untrusted schema path, closed schema |
| T9-7 `..._rejects_symlink_escape_nonregular_and_unreferenced_files` | symlink escape, non-regular file, directory, FIFO hang, unreferenced |
| T9-8 `..._rejects_semantic_tamper_after_all_digests_recomputed` | semantic tamper after re-seal, forged summaries, cell binding, `NOT_OBSERVED` ≠ satisfaction, evidence class |
| T9-9 `..._rejects_synthetic_to_archive_or_production_relabel` | scope relabel, archive/production upgrade, free text |
| T9-10 `..._recomputes_eligibility_without_adoption` | eligibility without adoption, fresh-process independence |
| T9-11 `..._does_not_call_producer_reducer_or_bundle_builder` | **independence proof** (§4.4) |
| T9-12 `..._started_run_cannot_use_run_sentinel_to_cover_missing_attempt` | sentinel covering a missing attempt, conservation, cross-file "begun" predicate |

### Hardest-case note (T9-8)

After re-sealing, no digest is left to catch the tamper, so the verifier must recompute *meaning*. The sharpest param swaps two attempts' metric values between attempt ids: `n`/`min`/`max`/`mean` and every count are **unchanged**, so only per-cell `(run_id, attempt_id, metric_id)` binding detects it. Another param rewrites a `NOT_OBSERVED` **reason** so a required metric looks satisfied while availability stays `NOT_OBSERVED` — the verifier must still treat it as unavailable.

---

## 6. Determinism contract (Task 8)

Byte-identical output across runs, processes, `PYTHONHASHSEED` values, and absolute output directories.

1. `.json` artifacts: `canonical_bytes` — UTF-8, `ensure_ascii=False`, `sort_keys=True`, `separators=(",",":")`, `allow_nan=False`, **no trailing newline**.
2. `.jsonl` artifacts: one canonical record per line, exactly one terminating LF, no blank lines, no CR.
3. Empty JSONL is **exactly 0 bytes** — the only representation; whitespace-only is non-canonical.
4. Sorted keys recursively at every depth, including inside arrays of objects.
5. Stable record ordering: rows sorted by `record_id`; ids unique. `record_id` derives deterministically (attempts → the attempt id; sentinel → the literal `run_sentinel`; observation/fault → `opaque_id(kind, canonical cell key)`).
6. Stable container ordering: manifest `artifacts` in canonical seven-path order restricted to payloads; `policy_refs` by `artifact_type`; producer collections iterated as sorted tuples/lists, never sets or dict views.
7. **No wall-clock**: no `created_at`, `generated_at`, `verified_at`, `timestamp`, `occurred_at`, or `*_time`. Measured durations are preregistered inputs, not producer-generated times.
8. **No environment leakage**: no hostname, username, absolute path, temp-dir path, env var, locale, platform string, Python version, or OS pid. `process_id` must equal the preregistered fresh-process identity for that attempt — never `os.getpid()`, never a random UUID.
9. No floating-point drift: integers or exactly representable literals; non-finite values rejected.
10. Deterministic ids only: `opaque_id(kind, canonical seed)` or read from the sealed preregistration.
11. `write_bundle` writes exactly the seven files — no sidecar, no verifier report.

**Pinning test:** `tests/gate2/unit/test_artifacts.py::test_bundle_bytes_are_deterministic_for_same_records` — in-process byte equality across two roots plus a reversed-key-order rebuild, **plus** a two-subprocess comparison with `PYTHONHASHSEED=0` and `PYTHONHASHSEED=1` comparing a recursive `(relpath, sha256(bytes))` tree digest, plus per-file LF/CR assertions and `recanonicalize(parse(raw)) == raw` for all seven files. Cross-suite acceptance pin: `tests/gate2/integration/test_protocol_end_to_end.py::test_end_to_end_valid_clean_negative_bundle_is_reproducible` (Task 10).

Why the `PYTHONHASHSEED` pair is mandatory: same-process repetition cannot detect set-iteration order, because one interpreter may produce the same order twice by luck. The seed pair is the only assertion that reliably detects unordered containers — the classic real determinism bug.

---

## 7. Reuse-check result

**Is there any existing verifier that independently recomputes a bundle?** No Gate-2 bundle verifier exists; `src/gate2/`, `schemas/gate2/`, and `tests/gate2/` do not exist at the base SHA. Adjacent house precedents are worth **copying as patterns**; none may be imported by `verify.py`.

| Source | Verdict | What to take |
|---|---|---|
| `src/vip_fvs/real_preview_verifier.py` | copy pattern, do not import | The canonical independent-verifier shape: docstring stating independence, re-reading bytes, re-deriving the authority preimage from the sealed plan instead of trusting producer digests, fail-closed stable reason codes, `independent_of_producer=True`. Its `_canonical_digest()` re-implements canonical JSON locally — direct precedent for `verify.py` keeping its own serializer for the closure check. |
| `src/vip_fvs/review_bundle.py` | copy pattern, do not import | `_require_keys` exact-key-set helper, dependency-projection digest, canonical sealed JSON with trailing LF, atomic hardlink publication, load path that re-checks canonical bytes. **Critical divergence:** its envelope *has* a `record_digest`; Gate-2 `bundle.json` explicitly has **no self-digest**. Do not carry that idiom across. |
| `scripts/verify-gate0.py` | copy pattern, do not import | Verifier declares its own filename tuple and cross-checks it against a checked-in registry (`schemas/gate0/registry.json`); exact-count assertions. Its listing idiom `{p.name for p in path.iterdir() if p.is_file()}` is an **anti-pattern to avoid** — the filter hides a directory or FIFO occupying a payload path. |
| `tests/gate0/integration/test_verifier_semantic_closure.py` | copy pattern | `clone(tmp_path)` → one mutation → run verifier in a subprocess → assert a specific refusal token. Template for the T9 matrix, except `verify_bundle` is a library function, so assertions read `VerificationReport` fields rather than CLI exit codes (no Gate-2 CLI exists in any writer path). |
| `src/gate0/contracts/validator.py` sentinel blocks + `test_missing_sentinel_protocol_fails` | copy pattern | Precedent that a sentinel is a first-class schema concept with join and exclusivity invariants verified as a distinct failure mode — supports modelling the RUN sentinel as a discriminated variant with invariants, not an empty-file special case. |

**Primitive mechanics that constrain the contract:**

- `canonical_jsonl` **requires** a unique string `record_id` on every row and already-sorted rows → every JSONL row schema must declare `record_id`, including the RUN sentinel.
- `normalize_jsonl_bytes` **raises on 0 bytes** and on a lone `\n` → emptiness must be special-cased for the two files where it is legal, and `attempts.jsonl` must never take the empty path.
- `canonical_bytes` emits **no** trailing newline while `canonical_text` defaults to one → mixing them across `.json`/`.jsonl` is the likeliest determinism defect.
- `validate_opaque_id` accepts a purely numeric string, so it does **not** forbid an OS pid as `process_id`; determinism needs the preregistered fresh-process identity rule, not id-shape validation.
- `opaque_id` **mints** identities; `verify.py` may validate ids and derive expected ids from the preregistration but should not mint.

---

## 8. Gaps and risks (16 recorded ambiguities)

Full recommendation + evidence for each is in `report.json` → `ambiguities`. Highest-impact:

1. **Empty JSONL vs `normalize_jsonl_bytes`.** The plan says MAY-be-empty but never defines the byte representation, and the primitive rejects empty input. → define emptiness as exactly 0 bytes, exempt from the helper, `record_count` 0.
2. **`record_id` is forced by the shared primitive.** `canonical_jsonl` rejects rows without a unique string `record_id`, but the frozen RUN sentinel shape and `AttemptRecord` have none. → add `record_id` at serialization level; sentinel uses literal `run_sentinel`.
3. **Task 10's `bundle_digest` vs "no self-digest".** Two implementers will disagree on whether a bundle digest exists. → derived, never stored; reject the key as an additional property.
4. **No Task 8 node for policy-denied publication.** The nearest analogue is a Task 2 node. → fold into T8-3 as an extra param plus the verifier-side converse in T9; a dedicated tenth node would be a plan amendment.
5. **Dispositions admissible with the RUN sentinel are unfixed.** → non-outcome only `{PRECONDITION_UNMET, INVALID_PROTOCOL, INSUFFICIENT_EVIDENCE}`, recomputed by the verifier.
6. **"The frozen protocol permits that blocked state" has no field.** The required-field list has no blocked-state flag. → recommend an explicit strict-closed `blocked_pre_attempt_state {permitted, reason}` field; that edits Task 2's required-field list, so it is a `PRODUCED_CONTRACT_DELTA` needing owner approval.
7. **`jsonschema` is not installed and not declared** (`requirements/gate0.lock` has only `pytest==8.3.3`; `import jsonschema` → `ModuleNotFoundError`). → dependency-free hand-written strict-closed validators, schema documents as the declarative contract, a test asserting verifier key/enum/version/variant sets equal the schema structure, and an explicit supported-keyword subset.
8. **`process_id` has no derivation rule** (T1 freezes only `process_id: str`). → require exact equality with the preregistration-declared fresh-process identity; a real pid or UUID would make bundle determinism unprovable.
9. **Manifest `artifacts` ordering is unstated.** → pin canonical order; set equality alone lets two conforming implementations emit different bundle digests.
10. **`gate2/__init__.py` is in no writer path.** → freeze it attribute-free; the sentinel harness depends on it.
11. **In-root symlinks and hardlinks are unnamed by the contract.** → refuse every symlink at a member path; document hardlinks as an accepted scope limit and assert the chosen behavior.
12. **Normalized-form vs resolvable-form paths.** → reject non-normalized form outright, independent of whether resolution stays inside the root.
13. **Claimed-vs-recomputed validity.** → claimed validity/disposition/summaries are claims that must equal recomputation; a mismatch is a refusal, a match is not evidence, a missing claim is not an error.
14. **"Six payload schemas" wording.** → reproduce literally (six schema documents, six payloads, seven bundle files); do not add a sixth payload or seventh schema.
15. **T9 owns no schema files.** → fail closed on a missing schema document; return a needed edit to the owning task.
16. **Spec §11's `INSUFFICIENT_EVIDENCE / NOT_OBSERVED` shorthand** lists `NOT_OBSERVED` as a disposition spelling while the plan freezes the disposition enum at exactly eight values with `NOT_OBSERVED` excluded. → the enum is authoritative; `NOT_OBSERVED` is an availability condition only.

**Blockers:** none for the specification. Implementation is blocked only by ordinary dependency order (T8 after T2/T3/T7; T9 after T2/T3/T5/T6/T7/T8). Three owner decisions gate a fully deterministic implementation: A6 (blocked-state permission field), A3 (bundle digest derived not stored), A7 (dependency-free closed validation).
