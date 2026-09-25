# C3 registry-confinement
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=13
ATTEMPTS_TOTAL=127 REFUSED_TYPED=68 ACCEPTED=35 RAW_EXCEPTIONS=19 ESCAPES=5 HANGS=0
## FALSIFIED_HYPOTHESES

Lane: fresh independent adversarial falsification (READ-ONLY on `src/`, `schemas/`, `tests/`,
`scripts/`, `config/`, `docs/`). Every claim below was produced by a runnable probe under `/tmp/c3/`
executed as `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/<probe>.py` from the worktree
root. No repository file was created, modified or deleted by this lane. Baseline (green) suite at
BASE_SHA: `PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest
tests/gate1/unit/test_artifacts.py tests/gate1/unit/test_framework_verifier.py -q` → **129 passed**.
The defects below are therefore uncovered by the shipped suite, not regressions in it.

**Code-state note (read this before acting).** While this lane was running, a *different* lane
modified `src/gate1/artifacts.py` and `src/gate1/schema_validator.py` **in this same worktree**
(uncommitted; observed mtimes 2026-09-25 19:04:54–19:05:32; `git status` was clean at lane start and
became dirty mid-lane). The verdict above is therefore pinned to the **committed content of
`15679b9d`**, which was extracted read-only with
`git archive HEAD src schemas | tar -x -C /tmp/c3_head` (`src/gate1/artifacts.py` sha256
`8cbf266cce01975667c3d54dabe97a654de7c5d169eabf9ac7e2e88f3a444ac1`) and **every probe in the tables
below was re-executed against that extracted tree** (`PYTHONPATH=/tmp/c3_head/src …`); the per-probe
counts are identical to the earlier in-worktree runs, so no probe result depends on the dirty state.
A second pass with `PYTHONPATH=src:experiments` against the dirty worktree
(`artifacts.py` sha256 `eda0eb76bf93f95ed09472470cafc9bbcf31b4826550d9ce3f6eb73c8c099edd`) shows which
findings an in-flight repair already closes and which still reproduce — see
`/tmp/c3/status_matrix.py` and the repair-status table at the end of EVIDENCE. That dirty state was
then **committed as `72b6430d` ("harden schema validator and registry materialization (C1-D1..D3,
C3-01)")**; the worktree `artifacts.py` was unchanged before and after that commit (sha
`eda0eb76…`), so the repair-status table below is a statement about commit `72b6430d`, not merely about
an uncommitted snapshot. BASE_SHA for this lane remains `15679b9d` (the commit under test); `72b6430d`
is strictly new work that landed after verification began. **Neither the HEAD verdict nor this lane
writes anything:** HEAD is the object of the verdict, the newer commit is reported as observed, and the
concurrent edits are flagged for the parent because they occurred in a lane marked READ-ONLY and
mid-verification.

Falsified candidate attacks (attacked, could not confirm; each has a recorded attempt):

- **FH-01 Path escape through a materialized tuple registry — FALSIFIED (no escape).** With
  `ArtifactRegistry(run_shape, tuple[ArtifactSpec, ...])`, `_require_valid_declaration` refuses every
  hostile *path string* tried: `../pwned.json`, `a/../../pwned.json`, `/abs/pwned.json`, `\\pwned.json`,
  `a\b.json`, `C:/pwned.json`, `C:pwned.json`, `//pwned.json`, `""`, `.`, `./x.json`, `a//b.json`,
  `a/./b.json`, `x.json/`, `x.json/.` — all `REFUSED_TYPED INVALID_ARTIFACT_PATH`, and filesystem
  inspection after each shows nothing created outside the destination (probe `probe_write_paths.py`,
  A01–A07, A17–A24). Unicode lookalikes are confirmed non-escapes: `..∕pwned.json` (U+2215),
  `..%2fpwned.json`, `．．/pwned.json` (U+FF0E) and `a\nb.json` are either typed-refused or created as
  *literal in-root filenames* (A14–A16, A25) — the OS does not decode them as separators, so the write
  stays inside the root. Tilde is not expanded (`~/pwned.json` → nested in-root name, A11).
- **FH-02 Payload-key escape — FALSIFIED.** The payload key set is compared to
  `registry.expected_paths - {artifact_manifest.json}` *before* any filesystem effect: a payload key
  `"../pwned_via_payload_key.json"` (with or without a missing declared key) is `REFUSED_TYPED
  ARTIFACT_CLOSURE` and `destination` is never created.
- **FH-03 Pre-existing symlink in the destination — FALSIFIED.** A symlinked file or symlinked
  directory component already present in `destination` makes the emptiness check fail first:
  `REFUSED_TYPED ARTIFACT_CLOSURE` and no write (A30, A31). Only a swap *after* that check escapes
  (see C3-05).
- **FH-04 Static symlink/hardlink load escape — FALSIFIED for symlinks, ACCEPTED-BY-DESIGN for
  hardlinks.** A symlink (valid, broken, self-referential, or to an outside regular file) at a declared
  path is classified `symlink` by `_entry_kind` and refused with `ARTIFACT_CLOSURE` (L02, L03, E06);
  a symlinked directory inside the root is refused (L09); the run root itself being a symlink is refused
  (L08); the manifest being a symlink to an outside file is refused (E05). A **hardlink** at a declared
  path whose inode also exists outside the root is read and accepted (L07) — this is not an escape: the
  loader resolves exactly `<root>/<declared path>` and reports its bytes; no pathname outside the root
  is ever opened, and a hardlink has no directory-entry provenance to check. Recorded as a limit, not a
  defect.
- **FH-05 Non-regular entries hang or are opened — FALSIFIED.** FIFO and AF_UNIX socket at a declared
  path are classified without opening (`_entry_kind` uses `lstat`) and refused `ARTIFACT_CLOSURE`;
  the FIFO case was executed in a child process under a 10 s timeout and returned in milliseconds
  (`probe_load.py` L05/L06 = `sub` runner). A directory where a file is expected is refused (L04). A
  FIFO *as the root* is refused (E07). A FIFO placed **outside** the root at an escaping registry path
  was never opened (L10): the run returned `INVALID_ARTIFACT_PATH` within the timeout, i.e. HANGS=0.
- **FH-06 Mutation after validation — FALSIFIED.** Mutating a list-backed registry's `specs` after
  `validate_registry`, and even `object.__setattr__` on a frozen spec after validation, are caught
  because `write_run`/`load_closed_run` re-validate: `REFUSED_TYPED INVALID_ARTIFACT_PATH`, nothing
  written outside (V36, V37, V38).
- **FH-07 `registry.digest` disagrees with the specs used, for a materialized registry — FALSIFIED.**
  `to_projection()` covers all 11 `ArtifactSpec` fields and `registry_digest` sorts by path, so for a
  tuple registry the digest is stable across calls (V39) and covers every field the write/load path
  reads. The disagreement in C3-01 exists only because `specs` is not materialized.
- **FH-08 Empty/absent registry handling is fail-open — PARTLY FALSIFIED.** A falsy non-registry
  (`{}`, `[]`) is silently replaced by the *shipped* registry (fail-safe, C3-12 MINOR); a non-falsy
  non-registry is refused typed `INVALID_REGISTRY` (V29).
- **Not testable on this host (recorded, not counted):** a character/block device node at a declared
  path (`os.mknod` needs privilege) and a non-UTF-8 filename inside the root (APFS rejects the name,
  `OSError 92`). Both are covered structurally by `_entry_kind` (`S_ISREG` else `"other"`) and by the
  walk/manifest set equality, but they are NOT_OBSERVED here.

## CONFIRMED_DEFECTS

### C3-01 | SEVERITY=CRITICAL | FILE=src/gate1/artifacts.py:148-212,320-361
- **INVARIANT_AT_RISK:** "any accepted registry is validated before use" and "no caller-supplied
  registry or path may cause write outside the supplied run root".
  `validate_registry` iterates `registry.specs` in **five** separate passes (lines 160, 169, 171, 179,
  201) but never materializes it, never requires `isinstance(registry.specs, tuple)`, and never requires
  `isinstance(spec, ArtifactSpec)`. The consumers then re-read the *same object* through independent
  reads: `expected_paths` (line 330), `spec_for` twice per path (lines 343 and 347) and
  `registry.digest` (line 357) — **9 reads in total**. Validation and use therefore view different
  content whenever `specs` is not a pure, materialized sequence.
- **REPRODUCTION (exact):**
  ```python
  # /tmp/c3/snippets.py s01  (SAFE = synthetic_v1_registry().specs)
  from gate1.artifacts import ArtifactRegistry, ArtifactSpec, write_run, synthetic_v1_registry
  EVIL = (ArtifactSpec("pwn", "../pwned_escape.json", "RESULT", "result.v1", "result.v1",
                       "runner", "result", "json", 0, ()),)
  class ScriptedViews:                      # a `specs` value, not a registry subclass
      def __init__(self, views): self.views, self.calls = list(views), 0
      def __iter__(self):
          i = min(self.calls, len(self.views) - 1); self.calls += 1
          return iter(self.views[i])
  reg = ArtifactRegistry("synthetic-v1", ScriptedViews([SAFE]*5 + [EVIL]*3 + [SAFE]))
  m = write_run({"../pwned_escape.json": {"schema_version": "result.v1"}},
                base / "run", registry=reg)          # base = tempfile.mkdtemp()
  ```
  Run: `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py s01` (and `s02`, `s04`,
  `v01`, `v40`; full matrix in `/tmp/c3/probe_sneaky.py`, `/tmp/c3/probe_validation.py`).
  Data-only variant (no malicious `__iter__`, no subclass), `v01`:
  `ArtifactRegistry("synthetic-v1", (s for s in evil_specs))` — a plain generator expression.
- **OBSERVED:**
  1. `validate_registry` **returns None** for a registry whose only spec is
     `path="../pwned_escape.json", kind="NOT_A_KIND", order=-1, producer=""` when `specs` is a
     generator/`iter([...])` (V01/V02 `ACCEPTED`): pass 1 consumes the iterator, passes 2–5 see nothing,
     so `_require_valid_declaration` never runs. The same registry makes `write_run({}, dest)` return a
     manifest (V03) that `load_closed_run` then rejects (V04 `ARTIFACT_CLOSURE`).
  2. With the scripted views, `write_run` **succeeded** and created
     `<tmp>/pwned_escape.json` (content `{"schema_version":"result.v1"}`) **outside** `destination`;
     `destination` itself contains only `artifact_manifest.json`. The returned manifest's
     `registry_digest` **equals the shipped `synthetic_v1_registry().digest`** while its entry list is
     `['../pwned_escape.json']` (S01c/S01d).
  3. Same escape with an **absolute** target path `/…/abs_escape.json` (S02 `abs target written
     outside: True`).
  4. Same escape with a *subclass* only (no `specs` games):
     `class EvilRegistry(ArtifactRegistry): expected_paths -> {"../pwned_subclass.json"}; spec_for -> EVIL[0]`
     → `write_run` wrote `<tmp>/pwned_subclass.json` (S04a/S04b).
  5. `registry.digest` is not a function of the registry object: on a scripted `specs`,
     `reg.digest != reg.digest` (S03), and a generator-backed registry digests as the *empty* registry
     on the second call (V40: `465b0a23…` then `5bc29fab…` = empty-registry digest; shipped `be8657cd…`).
  6. `load_closed_run` could **not** be driven outside the root this way: the walk-set equality
     (`actual != expected`) and the manifest-path set equality gate every read, so an escaping declared
     path is refused (`ARTIFACT_CLOSURE`) and an outside FIFO target was never opened (S05, 10 s
     timeout, returned `REFUSED_TYPED ARTIFACT_CLOSURE missing=['../outside_fifo.json']`).
- **EXPECTED:** `validate_registry` fails closed with a typed `Gate1Error` for any registry whose
  declarations are not exactly the validated ones; `write_run` writes only inside `destination`; the
  manifest digest attests the registry actually used.
- **SUGGESTED_BOUNDED_FIX:** (a) in `validate_registry`, first `if not isinstance(registry,
  ArtifactRegistry)` (exists) **and** `if not isinstance(registry.specs, tuple): _fail("INVALID_REGISTRY", …)`
  and `if any(not isinstance(spec, ArtifactSpec) for spec in registry.specs): _fail("INVALID_REGISTRY", …)`;
  (b) materialize once — `specs = tuple(registry.specs)` — and validate *that* snapshot; return it (or
  return a small frozen `ValidatedRegistry(run_shape, specs, digest, expected_paths)`); (c) make
  `write_run`/`load_closed_run` derive `expected_paths`, `spec_for` and the digest **only** from the
  validated snapshot, never by re-reading the caller's object. Also validate `registry.run_shape` in the
  same pass (see C3-04). Keep the runtime cost O(n) with a single materialization.
- **IN-FLIGHT-FIX NOTE (now committed as `72b6430d`; `artifacts.py` sha `eda0eb76…`):** that edit adds an
  `ArtifactRegistry.__post_init__` that materializes `specs` into a typed tuple and validates
  `run_shape` is a non-empty string. Re-running the minimal repros against that state: the data-only
  generator variant and the scripted-`specs` variant are **closed** (F01a → `REFUSED_TYPED
  INVALID_ARTIFACT_PATH`, F01b → `REFUSED_TYPED ARTIFACT_CLOSURE`, no outside file), but **the subclass
  variant still escapes** (`F01c` `ACCEPTED`, `<tmp>/pwned_subclass.json` created, manifest carries the
  shipped digest). Materializing `specs` is necessary but not sufficient: `write_run` still takes
  `expected_paths`/`spec_for` from the caller's object (lines 330/343/347). The fix must expose the
  validated snapshot to the consumers (fix (b)/(c) above); do not consider C3-01 closed on the strength
  of `__post_init__` alone.

### C3-02 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:112-145,341-349
- **INVARIANT_AT_RISK:** a registry accepted by `validate_registry` is safe to use for write/load
  (fail-closed, typed refusals only).
- **REPRODUCTION:**
  ```python
  # /tmp/c3/snippets.py raw
  for path in ("sub/x.json", "pwn\x00ed.json", "y"*5000 + ".json"):
      reg = ArtifactRegistry("synthetic-v1", (ArtifactSpec("pwn", path, "RESULT", "result.v1",
              "result.v1", "runner", "result", "json", 0, ()),))
      write_run({path: {"schema_version": "result.v1"}}, base / "run", registry=reg)
  ```
- **OBSERVED:** all three paths pass `_require_valid_declaration` (a nested `sub/x.json` has no
  `""`/`.`/`..` segment and is `normpath`-stable), then fail with **untyped** exceptions:
  `FileNotFoundError [Errno 2]` (parent directory never created), `ValueError: embedded null byte`
  (A12), `OSError [Errno 63] File name too long` (A13). The raised type is not `Gate1Error`, so the
  closed error vocabulary cannot name the failure. The nested shape is also categorically unloadable:
  `walk_run_root` reports a `dir` entry and `load_closed_run` refuses with `ARTIFACT_CLOSURE`, so an
  "accepted" registry can never round-trip.
- **EXPECTED:** a typed `INVALID_ARTIFACT_PATH` at validation time for any path shape the writer cannot
  materialize inside the root (no `/`, no NUL, component length within `NAME_MAX`), i.e. the same closed
  rule set the load path enforces, or a typed `Gate1Error` wrapping the `OSError` if materialization
  fails later.
- **SUGGESTED_BOUNDED_FIX:** in `_require_valid_declaration`, reject `"/" in spec.path`, `"\x00" in
  spec.path`, and `len(component.encode()) > 255` with `INVALID_ARTIFACT_PATH` (this also removes the
  nested-path asymmetry with `load_closed_run`), or `mkdir` each parent component and convert
  `OSError`/`ValueError` into `INVALID_ARTIFACT_PATH`.

### C3-03 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:340-360
- **INVARIANT_AT_RISK:** `write_run`'s documented guarantee "Encode and validate every payload BEFORE
  writing anything, so a bad payload cannot leave a partially written run root behind (T9-3)".
- **REPRODUCTION:** `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/probe_partial.py`
  - P1: two-spec registry with `a_ok.json` (order 0) and nested `z_nested/bad.json` (order 1).
  - P2: shipped 14 specs with `result.json`'s `payload_schema_version=object()` (passes
    `validate_registry`, fails only when `registry.digest` is computed at line 357).
- **OBSERVED:** P1 raises `FileNotFoundError` **after** `a_ok.json` was written — destination left with
  `['a_ok.json']`, no manifest. P2 raises `REFUSED_TYPED NON_CANONICAL_VALUE` **after all 13 declared
  artifacts were written** — destination left with 13 files, `manifest_present=False`. The documented
  control case still holds: a payload encode failure (P3) leaves the destination non-existent.
  **IN-FLIGHT-FIX NOTE (`eda0eb76…`):** P2 is closed (the new `payload_schema_version` const check fires
  before any write: `UNSUPPORTED_SCHEMA_VERSION`, destination absent) but **P1 is not** (nested path
  still raises raw `FileNotFoundError` with `['a_ok.json']` already on disk).
- **EXPECTED:** any `write_run` failure leaves no partially written run root (the destination is
  unchanged or absent), per the T9-3 comment and the existing test
  `test_payload_failure_does_not_poison_the_destination`.
- **SUGGESTED_BOUNDED_FIX:** compute `registry.digest` (and the path/projection checks) *before* the
  encode loop, and perform the writes into a fresh temporary sibling directory that is `os.replace`d
  into place only after every write and the manifest write succeed (or, minimally, validate
  write-ability of every path in the pre-flight loop and compute the digest there).

### C3-04 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:156-157,330-357,390-391
- **INVARIANT_AT_RISK:** a validated registry declares a run shape the writer and reader agree on; no
  caller-supplied field is used unchecked.
- **REPRODUCTION:**
  ```python
  reg = ArtifactRegistry("attacker-shape", synthetic_v1_registry().specs)   # also None, ["synthetic-v1"]
  validate_registry(reg); write_run(payloads(), dest, registry=reg); load_closed_run(dest, registry=reg)
  ```
- **OBSERVED:** `validate_registry` **ACCEPTED** for `run_shape="attacker-shape"`, `None` and
  `["synthetic-v1"]` (E01/E02/E03) — `validate_registry` never reads `registry.run_shape`. `write_run`
  then **ACCEPTED** and stamped that value into `artifact_manifest.json`; `load_closed_run` refused the
  very output it had just written, with the misleading code `INVALID_ARTIFACT_PAYLOAD`
  (`artifact_manifest.json.run_shape: 'attacker-shape' is not one of ['synthetic-v1']`) rather than the
  dedicated `UNSUPPORTED_RUN_SHAPE` branch at line 390, which is unreachable for this case because the
  shipped manifest schema's `run_shape` is `{"enum": ["synthetic-v1"]}` and fires first.
- **EXPECTED:** `validate_registry` (or `write_run`/`load_closed_run`) refuses a `run_shape` other than
  the module's `RUN_SHAPE` with `UNSUPPORTED_RUN_SHAPE` before any effect; the writer and reader never
  disagree about the shape.
- **SUGGESTED_BOUNDED_FIX:** `if registry.run_shape != RUN_SHAPE: _fail("UNSUPPORTED_RUN_SHAPE", …)` as
  the first check in `validate_registry` (covers both write and load, which both call it).

### C3-05 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:336-349
- **INVARIANT_AT_RISK:** no path may cause a write outside the supplied run root.
- **REPRODUCTION:** `/tmp/c3/snippets.py e10` — `destination` is an existing empty directory; a racer
  thread creates a symlink `destination/arm_outputs.jsonl → <outside>/outside_target.json` after the
  emptiness check (line 337) while `write_run` is still encoding a 128 MB payload in the pre-flight
  loop (lines 341-343); the write loop then calls
  `(destination / path).write_bytes(raw)` (line 349) with no `O_NOFOLLOW`/`O_EXCL`.
- **OBSERVED:** `write_run` returned normally (`ACCEPTED`) and `<outside>/outside_target.json` changed
  from `b"original"` to `b'{"schema_version":"result.v1"}'` — i.e. an artifact was written outside the
  run root. (Pre-existing symlinks are correctly refused; only the post-check swap escapes.)
- **EXPECTED:** the emptiness check and the writes are not separable by a concurrent writer — a declared
  path that is a symlink at write time is refused, never followed.
- **SUGGESTED_BOUNDED_FIX:** open each artifact with `os.open(..., O_CREAT|O_EXCL|O_WRONLY|O_NOFOLLOW)`
  (or write the whole root into a private temp dir and `os.replace` it into place, which also fixes
  C3-03), and re-verify `destination` is a real, empty, non-symlink directory immediately before the
  swap. Precondition: requires a concurrent writer with write permission on the destination directory.

### C3-06 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:370-375,426
- **INVARIANT_AT_RISK:** `load_closed_run` reads only files inside the supplied root.
- **REPRODUCTION:** `/tmp/c3/snippets.py lto_a` and `lto_b` — build a valid run, inflate one declared
  artifact (`arm_outputs.jsonl`, 128 MB) to widen the window, then swap another declared artifact
  (`result.json`) for a symlink to `<outside>/outside_payload.json` **after** `walk_run_root` has
  classified it as a regular file and before `(root / path).read_bytes()` (line 426).
- **OBSERVED:** `lto_a` (manifest digest left as the original) → `REFUSED_TYPED
  ARTIFACT_DIGEST_MISMATCH result.json`, i.e. the loader read and hashed bytes that live outside the
  root. `lto_b` (manifest digest re-pointed at the outside bytes) → the load **returned**
  `result.json = {'origin': 'OUTSIDE_THE_RUN_ROOT', 'schema_version': 'result.v1'}`, content that exists
  only outside the root. A second `load_closed_run` on the same root then refuses it
  (`ARTIFACT_CLOSURE: result.json: only declared regular files are allowed (symlink)`), confirming the
  first call raced the walk.
- **EXPECTED:** the walk is authoritative for the reads it authorizes: a declared path that is a symlink
  at read time must be refused, never followed, and no byte outside the root may enter a loaded payload.
- **SUGGESTED_BOUNDED_FIX:** read each declared artifact with
  `os.open(root / path, O_RDONLY | O_NOFOLLOW)` and re-check `fstat(fd)` is a regular file before
  reading (the open is then authoritative rather than the earlier walk), or open the root directory
  first (`O_DIRECTORY`) and resolve each entry relative to that fd with `O_NOFOLLOW`. Precondition:
  requires a concurrent writer with write permission on the run root.

### C3-07 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:160-161
- **INVARIANT_AT_RISK:** a non-`ArtifactSpec` element in `specs` must be refused with a typed
  `INVALID_REGISTRY`/`INVALID_ARTIFACT_ID`, not an interpreter error.
- **REPRODUCTION:** `validate_registry(ArtifactRegistry("synthetic-v1", ("not-a-spec",)))`; also
  `(None,)`, `({"path": "x.json"},)`, `(object(),)`.
- **OBSERVED:** all four raise **untyped** `AttributeError: 'str'/'NoneType'/'dict'/'object' object has
  no attribute 'artifact_id'` from the line-161 attribute access (V25–V28), which happens before any
  `isinstance(spec, ArtifactSpec)` check exists (there is none).
- **EXPECTED:** `Gate1Error(INVALID_REGISTRY)` (the closed vocabulary already has `INVALID_REGISTRY`).
- **SUGGESTED_BOUNDED_FIX:** element type check at the top of the first loop (see C3-01 fix (a)).

### C3-08 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:165,168
- **INVARIANT_AT_RISK:** a non-string `spec.path` must be refused with `INVALID_ARTIFACT_PATH`.
- **REPRODUCTION:**
  `validate_registry(ArtifactRegistry("synthetic-v1", (dataclasses.replace(spec, path=["x.json"]),)))`
  (same with a dict).
- **OBSERVED:** **untyped** `TypeError: cannot use 'list' as a set element (unhashable type: 'list')`
  from `spec.path in paths` (line 165), i.e. the duplicate check runs before
  `_require_valid_declaration`'s `isinstance(spec.path, str)` guard (line 119). `None`/`7` paths are
  correctly typed-refused.
- **EXPECTED:** `INVALID_ARTIFACT_PATH` for every non-str path.
- **SUGGESTED_BOUNDED_FIX:** move the `isinstance(spec.path, str)` check ahead of the `paths` set
  insertion (or use a list-based duplicate scan in the first pass).

### C3-09 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:203-212,357
- **INVARIANT_AT_RISK:** a registry accepted as valid declares a contract runtime checks can enforce;
  `registry.digest` is computable for any accepted registry.
- **REPRODUCTION:**
  ```python
  # type gap
  dataclasses.replace(result_spec, payload_schema_version=object())   # digest fails after writes
  # value gap (comparison.v1 schema_version const is "1.0")
  dataclasses.replace(comparison_spec, payload_schema_version="attacker")
  ```
- **OBSERVED:** `validate_registry` **ACCEPTED** both (V35, E04): the check at lines 209-212 only tests
  `declared_version = payload_schema_version is not None` against whether the shipped schema has a
  `schema_version` property — the **value is never compared with the schema's `const`**. The
  `object()` variant then fails later at `registry.digest` (`NON_CANONICAL_VALUE`) **after** 13
  artifacts were written (C3-03, P2). The `"attacker"` variant round-trips: `write_run` and
  `load_closed_run` both `ACCEPTED` for all 14 specs, producing a run whose declared payload version the
  shipped `comparison.v1` schema contradicts (its `schema_version` is `{"const": "1.0"}`).
- **EXPECTED:** `payload_schema_version` must be a string and, when the shipped schema constrains
  `schema_version`, equal to that `const` (the existing test
  `test_registry_payload_versions_agree_with_the_shipped_schemas` only checks the shipped registry).
- **SUGGESTED_BOUNDED_FIX:** in `validate_registry`, read the schema's
  `properties.schema_version.const` and `_fail("UNSUPPORTED_SCHEMA_VERSION", …)` unless
  `spec.payload_schema_version == const`; require `isinstance(spec.payload_schema_version, str)` when set.

### C3-10 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:158-160,330
- **INVARIANT_AT_RISK:** an accepted registry describes a loadable closed run.
- **REPRODUCTION:** `validate_registry(ArtifactRegistry("synthetic-v1", ()))` then
  `write_run({}, dest, registry=…)` then `load_closed_run(dest, registry=…)`.
- **OBSERVED:** `validate_registry` **ACCEPTED** an empty registry (V06; no `EMPTY_ARTIFACT_ROOTS` /
  minimum-artifact guard), `write_run` **ACCEPTED** and produced a root containing only
  `artifact_manifest.json`, and `load_closed_run` then refused that same root with `ARTIFACT_CLOSURE
  missing=[] unexpected=['artifact_manifest.json']` (V06b/V06c) because `expected_paths` is empty while
  the writer always emits the manifest.
- **EXPECTED:** an accepted registry cannot write a root its own loader rejects; a zero-artifact
  registry is refused (or writes/loads a well-defined root).
- **SUGGESTED_BOUNDED_FIX:** `if not registry.specs: _fail("EMPTY_ARTIFACT_ROOTS", …)` in
  `validate_registry`, and have `expected_paths` always include `ARTIFACT_MANIFEST_PATH`.

### C3-11 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:330,403-409
- **INVARIANT_AT_RISK:** `write_run` "serializes exactly the declared artifact set"; the loader returns
  exactly the declared artifacts.
- **REPRODUCTION:**
  ```python
  reg = ArtifactRegistry("synthetic-v1", (
      ArtifactSpec("m", "artifact_manifest.json", "RESULT", "artifact_manifest.v1",
                   "gate1.artifact_manifest.v1", "runner", "manifest", "json", 0, ()),
      ArtifactSpec("a", "a.json", "RESULT", "result.v1", "result.v1", "runner", "result", "json", 0, ())))
  validate_registry(reg); write_run({"a.json": {"schema_version": "result.v1"}}, dest, registry=reg)
  load_closed_run(dest, registry=reg)
  ```
- **OBSERVED:** `validate_registry`, `write_run` and `load_closed_run` all **ACCEPTED**, but the
  registry declares **two** artifacts and only **one** (`a.json`) is ever written or returned; the
  declared artifact `"m"` sitting on `ARTIFACT_MANIFEST_PATH` is silently absorbed by the registry
  manifest (`expected = registry.expected_paths - {ARTIFACT_MANIFEST_PATH}` at line 330) and never
  appears in the loaded payloads (V43/V43b/V43c → `['a.json']`). A caller-supplied registry can
  therefore declare an artifact that `write_run` will never write.
- **EXPECTED:** `validate_registry` refuses a declaration on the reserved `ARTIFACT_MANIFEST_PATH`
  (or the writer treats it as a manifest-shaped artifact consistently).
- **SUGGESTED_BOUNDED_FIX:** in `validate_registry`, `_fail("INVALID_ARTIFACT_PATH", …)` if any
  `spec.path == ARTIFACT_MANIFEST_PATH` while `spec.artifact_id != "artifact_manifest"`.

### C3-12 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:326,366
- **INVARIANT_AT_RISK:** a non-`ArtifactRegistry` object passed as the registry must be refused typed
  (`INVALID_REGISTRY`), not silently reinterpreted.
- **REPRODUCTION:** `write_run(payloads(), dest, registry={})`; `load_closed_run(root, registry=[])`.
- **OBSERVED:** both **ACCEPTED** — because `registry = registry or synthetic_v1_registry()`
  (lines 326/366) treats the falsy `{}`/`[]` as "no registry" and silently substitutes the shipped
  anchor, writing/loading a full 14-artifact run (V30 → 14 files; V31 → 13 payloads), whereas a
  non-falsy non-registry is typed-refused `INVALID_REGISTRY` (V29). This is fail-safe today (the
  shipped anchor is the trust root) but masks a caller error instead of refusing it.
- **EXPECTED:** `INVALID_REGISTRY` for any non-`ArtifactRegistry` argument, or an explicit
  `registry is None` default that does not swallow arbitrary falsy objects.
- **SUGGESTED_BOUNDED_FIX:** `if registry is None: registry = synthetic_v1_registry()` in both
  functions (then `validate_registry`'s `isinstance` check produces the typed refusal).

### C3-13 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:337,247-248
- **INVARIANT_AT_RISK:** the write path admits exactly the run-root shapes the trust-anchor walk accepts.
- **REPRODUCTION:**
  ```python
  os.symlink(base / "outside", base / "run")        # destination is a symlink to another directory
  write_run(payloads(), base / "run", registry=synthetic_v1_registry())
  load_closed_run(base / "run", registry=synthetic_v1_registry())
  ```
- **OBSERVED:** `write_run` **ACCEPTED** and populated the symlink target (`base/outside/…`, 14 files),
  i.e. the run landed outside the *named* root path; `load_closed_run` then **refused** the same root
  with `ARTIFACT_CLOSURE … run root must be a real directory` (walk check at line 247). The writer is
  asymmetric with the reader: `walk_run_root` rejects a symlinked root, `write_run` only checks
  `destination.exists() and any(destination.iterdir())`.
- **EXPECTED:** the writer and the walk agree on what a run root is: a real, non-symlink directory.
- **SUGGESTED_BOUNDED_FIX:** in `write_run`, `_fail("ARTIFACT_CLOSURE", …)` when
  `destination.is_symlink()` (and when any component of `destination` resolves through a symlink),
  matching `walk_run_root`.

## EVIDENCE

Environment: worktree `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j`
at `15679b9d0d64c99026a57794af009beb74fc696f`; `.venv-gate1/bin/python` = CPython 3.14.7; macOS/APFS; run
from the worktree root with `PYTHONPATH=src:experiments`.

Probe inventory (all under `/tmp/c3/`, none in-repo). Outcome buckets below are mutually exclusive and
sum to `ATTEMPTS_TOTAL=127`: `REFUSED_TYPED=68`, `ACCEPTED=35`, `RAW_EXCEPTIONS=19`, `ESCAPES=5`,
`HANGS=0`. `ESCAPES` counts the five confirmed effects outside the supplied destination/root:
S01c, S02, S04b (caller-supplied registry object), E10 (write TOCTOU), load-TOCTOU (load TOCTOU).
Records that flagged a non-filesystem invariant violation (V40, S01d, S03 digest issues; A32 symlinked
destination) are counted under `ACCEPTED` because no artifact byte landed outside a root in the A32 case
and no filesystem effect occurred in the digest cases; they are cited individually above.

| probe | attempts | typed | raw | accepted | escape | hang |
|---|---|---|---|---|---|---|
| `/tmp/c3/probe_write_paths.py` (A01–A34: path/filename/destination shapes) | 34 | 19 | 11 | 3 | 1* | 0 |
| `/tmp/c3/probe_load.py` (L01–L11: load escape + non-regular entries, child-process timeouts) | 11 | 10 | 0 | 1 | 0 | 0 |
| `/tmp/c3/probe_validation.py` (V01–V43: declaration matrix, mutation, digest stability) | 50 | 27 | 7 | 15 | 1† | 0 |
| `/tmp/c3/probe_sneaky.py` (S00–S05: non-materialized `specs` / subclass) | 11 | 3 | 0 | 6 | 2‡ | 0 |
| `/tmp/c3/probe_extra.py` (E01–E10: run_shape, walk oddities, TOCTOU; E09 untestable on APFS) | 17 | 7 | 0 | 10 | 0 | 0 |
| `/tmp/c3/probe_partial.py` (P1–P3: partial-write evidence) | 3 | 2 | 1 | 0 | 0 | 0 |
| `/tmp/c3/probe_load_toctou.py` (load-side race) | 1 | 0 | 0 | 0 | 1 | 0 |

\* A32 (symlinked destination) counted in this table's escape column for the probe's own classifier;
in the header it is counted under `ACCEPTED` (see note above).
† V40 (`registry_digest` unstable for generator-backed `specs`).
‡ S01d (manifest attests the shipped digest while an out-of-root path was written) and S03
(`registry.digest` unstable); the filesystem escape itself is S01c/S02/S04b, counted in the header.

Key reproduced transcripts (exact commands):

```
$ PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest \
    tests/gate1/unit/test_artifacts.py tests/gate1/unit/test_framework_verifier.py -q
129 passed in 0.62s

$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py s01
    escaped exists: True content: {"schema_version":"result.v1"}
    dest contents: ['artifact_manifest.json']
    manifest digest == shipped digest: True
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py s02
    abs target written outside: True {"schema_version":"result.v1"}
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py s04
    escaped exists: True
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py v01
    validate_registry returned None for a spec with path='../pwned_escape.json', kind='NOT_A_KIND',
    order=-1, producer=''
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py v40
    digest #1: 465b0a2335010ac4 digest #2: 5bc29fab1dfebc5d shipped: be8657cd7a2645f0
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py p1
    raised FileNotFoundError
    leftover in destination: ['a_ok.json']
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py p2
    REFUSED_TYPED NON_CANONICAL_VALUE
    artifacts written: 13 manifest present: False
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py raw
    RAW_EXCEPTION FileNotFoundError / RAW_EXCEPTION ValueError embedded null byte /
    RAW_EXCEPTION OSError [Errno 63] File name too long
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py e10
    outside_target.json now: b'{"schema_version":"result.v1"}' (was b'original')
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py lto_a
    REFUSED_TYPED ARTIFACT_DIGEST_MISMATCH result.json
    in-root result.json is now a symlink: True
$ PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/snippets.py lto_b
    loaded result.json = {'origin': 'OUTSIDE_THE_RUN_ROOT', 'schema_version': 'result.v1'}
```

Additional verbatim results used above: E01 `validate_registry(run_shape='attacker-shape')` →
`ACCEPTED`; E01b `write_run` → `ACCEPTED`; E01c `load_closed_run` → `REFUSED_TYPED
INVALID_ARTIFACT_PAYLOAD artifact_manifest.json.run_shape: 'attacker-shape' is not one of
['synthetic-v1']`; V43 `validate_registry/write_run/load_closed_run` with a declared artifact on
`artifact_manifest.json` → all `ACCEPTED`, loaded payloads `['a.json']`; V25 → `RAW_EXCEPTION
AttributeError 'str' object has no attribute 'artifact_id'`; V32 → `RAW_EXCEPTION TypeError cannot use
'list' as a set element`; E04 `payload_schema_version='attacker'` → `ACCEPTED` on validate, write and
load; V06/V06b/V06c (empty registry) → `ACCEPTED`/`ACCEPTED`/`REFUSED_TYPED ARTIFACT_CLOSURE
missing=[] unexpected=['artifact_manifest.json']`; V30 `registry={}` → `ACCEPTED` (14 files); V31
`registry=[]` → `ACCEPTED` (13 payloads); L07 hardlink → `ACCEPTED` (read via the in-root directory
entry, no outside pathname opened); L05 FIFO / L06 socket / L08 symlinked root / L10 outside FIFO
target → `REFUSED_TYPED ARTIFACT_CLOSURE` / `INVALID_ARTIFACT_PATH` with zero hangs under a 10 s
child-process timeout.

Scope limits of this lane: the CRITICAL escape requires a caller-supplied `ArtifactRegistry` whose
`specs` is not a materialized tuple (a generator, a custom iterable, or an `ArtifactRegistry` subclass
overriding `expected_paths`/`spec_for`); the generator form needs no adversarial code and silently
disables every `_require_valid_declaration` field check. The two TOCTOU findings (C3-05/C3-06) require a
concurrent writer with write permission on the destination/run root, which is a different precondition
from the pure caller-supplied-registry attacks; they are reported separately and severity-rated on the
assumption that the confinement invariant is meant to hold under the documented threat model of a
trust-anchor walk that is supposed to be authoritative. The shipped product entry point
`control.run_synthetic` never passes a caller-supplied registry, so C3-01 does not change the behaviour
of the shipped synthetic round trip; it falsifies the library seam that
`validate_registry`/`write_run`/`load_closed_run` explicitly advertise ("a caller-supplied registry is
an accepted seam, so it must be validated before any write or load").

### Repair-status re-run (informational; not part of the HEAD verdict)

Command: `PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c3/status_matrix.py /tmp/c3/status_live.json`
against `eda0eb76bf93f95ed09472470cafc9bbcf31b4826550d9ce3f6eb73c8c099edd` for
`src/gate1/artifacts.py` and `62862a47df64083b745a2fcf9c97a7873c32f22bc1266b39063f92e67f22bdcf` for
`src/gate1/schema_validator.py` — the state that was subsequently committed as `72b6430d`, whose
`artifacts.py` still hashes `eda0eb76…`. Controlled comparison against `/tmp/c3_head` (HEAD
`15679b9d`) is in `/tmp/c3/status_head.json`; at `15679b9d` every row below reproduces the defect
exactly as documented above.

| repro | finding | at HEAD `15679b9d` | dirty worktree `eda0eb76…` |
|---|---|---|---|
| F01a generator-backed registry, invalid spec | C3-01 | ACCEPTED (unvalidated) | REFUSED_TYPED `INVALID_ARTIFACT_PATH` — closed |
| F01b scripted `specs` views → write outside root | C3-01 | ACCEPTED, escaped=True | REFUSED_TYPED `ARTIFACT_CLOSURE` — closed |
| F01c subclass overriding `expected_paths`/`spec_for` | C3-01 | ACCEPTED, escaped=True | **ACCEPTED, escaped=True — STILL OPEN** |
| F02 nested / NUL / overlong declared path | C3-02 | raw `FileNotFoundError` / `ValueError` / `OSError` | identical — STILL OPEN |
| F03 late `registry.digest` failure after writes | C3-03 | 13 files written, no manifest | destination absent — closed |
| F03 P1 nested path mid-loop | C3-03 | 1 file left (`a_ok.json`), no manifest | identical — STILL OPEN |
| F04 `run_shape='attacker-shape'` | C3-04 | validate/write ACCEPTED, load refuses | identical — STILL OPEN |
| F05 write-side TOCTOU symlink swap | C3-05 | ACCEPTED, escaped=True | escaped=True — STILL OPEN |
| F06 load-side TOCTOU symlink swap | C3-06 | ACCEPTED, outside marker returned | escaped=True — STILL OPEN |
| F07 non-`ArtifactSpec` element | C3-07 | raw `AttributeError` | REFUSED_TYPED `INVALID_REGISTRY` — closed |
| F08 `spec.path` is a list | C3-08 | raw `TypeError` | identical — STILL OPEN |
| F09a `payload_schema_version=object()` | C3-09 | ACCEPTED (then digest fails after writes) | REFUSED_TYPED `UNSUPPORTED_SCHEMA_VERSION` before writes — closed |
| F09b `payload_schema_version='attacker'` | C3-09 | ACCEPTED, round-trips | REFUSED_TYPED `UNSUPPORTED_SCHEMA_VERSION` — closed |
| F10 empty `specs` | C3-10 | validate/write ACCEPTED, load of own output refuses | identical — STILL OPEN |
| F11 declared artifact on the reserved manifest path | C3-11 | write/load ACCEPTED, artifact silently dropped | identical — STILL OPEN |
| F12 `write_run(registry={})` | C3-12 | ACCEPTED via the shipped registry | identical — STILL OPEN |
| F13 symlinked destination | C3-13 | ACCEPTED, run lands in the link target | identical — STILL OPEN |

Bottom line for the parent: `72b6430d` (the state observed here) closes 5 of the 13 findings (C3-01's
generator/scripted variants, C3-03's late-digest partial write, C3-07, C3-09) but **leaves C3-01's
subclass escape, C3-02, C3-03's nested-path partial write, C3-04, C3-05, C3-06, C3-08, C3-10, C3-11,
C3-12 and C3-13 reproducing**, and the repair is uncommitted work by a lane that is not this one.

