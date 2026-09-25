# D2 post-repair schema + registry
BASE_SHA=ce397ddb93d0132a1c133aca9bf609585626e05c
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=12
ATTEMPTS_TOTAL=288 REFUSED_TYPED=141 ACCEPTED=139 RAW_EXCEPTIONS=8 ESCAPES=3 STRAY_STAGING=1
## SCHEMA_VALIDATOR_DIFFERENTIAL
- oracle_used=jsonschema 4.26.0 (`Draft202012Validator` + `check_schema`), installed with
  `python3 -m pip install --target /tmp/d2/oracle jsonschema` only; the repo venv still
  raises `ModuleNotFoundError: No module named 'jsonschema'` (checked).
- Secondary ECMA-262 regex oracle: Node `v26.8.2` (`new RegExp(p).test(v)`) because
  jsonschema implements `pattern` with Python `re` and therefore cannot detect the
  regex-dialect divergence in D2-08.
- 205 targeted cases + 4818 mutations of real `_build_payloads(spec)` payloads against all
  14 shipped schemas. Targeted outcomes: hand ACCEPT 105 / REJECT 64 / REFUSE 30 / RAW 6;
  divergences: **11 false accepts, 2 false rejects, 6 raw exceptions**, 11 refusals of
  oracle-valid documents (fail-closed, not soundness holes).
- The 4818-mutation sweep produced exactly one divergence class: `comparison.json` with
  `treatment.values = [1, 1.0]` (D2-01). Every other mutation agreed with the oracle.
- Attacks that produced **no** divergence (all agreed): `$ref` + `const`/`type`/
  `properties`/`additionalProperties`/`oneOf` siblings, `$ref` inside `items`,
  `prefixItems`, `oneOf`, `not`, `additionalProperties`, `propertyNames`, chained `$ref`,
  `~1` pointer escaping, integer semantics for `1.0`, `-0.0`, `0.0`, `10**400`, `inf`,
  `nan`, `bool`, number/integer type unions, `oneOf` exactness (0/1/2/overlapping/`{}`
  branches), `propertyNames` pattern/minLength, `minProperties`/`maxProperties`,
  `prefixItems`+`items` interaction (including `prefixItems` longer than the instance and
  `maxItems`-capped instances), `minimum`/`maximum` on non-numeric instances.
- Fail-closed boundary found: `_validate` only inspects keywords on **visited** schema
  nodes, so an unsupported keyword in an unused `$defs` entry, in `properties` for an
  absent property, in `items` for an empty array, or in an out-of-range `prefixItems`
  index is accepted silently (`kw_unsupported_in_unused_defs#0`,
  `kw_unsupported_in_unvisited_property#0`, `kw_unsupported_in_unvisited_items#0`,
  `kw_unsupported_in_unvisited_prefix#0`, `kw_unsupported_nested_defs_only#0` → ACCEPT).
  In every such case the oracle also returned VALID, so **no payload was accepted that the
  schema rejects**; the module's absolute docstring claim ("refuses any keyword it does not
  implement rather than silently ignoring it") is nevertheless false for unvisited nodes.
  Every visited occurrence (`top`, `$defs` reached through `$ref`, `oneOf` branch, `not`,
  property present, item present) refuses loudly.

## REGISTRY_SNAPSHOT_ESCAPE
- `validate_registry` does return a `ValidatedRegistry` and `write_run`/`load_closed_run`
  re-validate and use only that snapshot. Subclass overrides of `expected_paths`,
  `spec_for`, `digest`, a per-access-changing `specs` (`__getattribute__`, because a frozen
  dataclass field cannot be shadowed by a property at all), a duck-typed proxy, `str`/
  `bytes`/`dict`/`None`/`int` `specs`, non-`ArtifactSpec` elements, non-string `run_shape`
  and a spec mutated with `object.__setattr__` after validation were **all refused typed**
  or ignored by the snapshot (see FALSIFIED_HYPOTHESES).
- **Escape found (D2-02):** the snapshot copies the `ArtifactSpec` *objects*, not their
  field values, so a spec whose `path` reports a confined string to every validation read
  and an escaping string afterwards lands an absolute/`..` path in
  `snapshot.expected_paths`, and `write_run` writes it with `(staging / path)` (pathlib
  discards the base for an absolute path, and the OS resolves `..`). Confirmed write
  outside the destination with file-content inspection (ESCAPES=3).
- A hand-built `ValidatedRegistry` whose `_by_path` disagrees with `specs` is constructible
  and indistinguishable by any validator, and `_by_path` (a plain `dict` field of a frozen
  dataclass) is mutable in place; but no public consumer accepts a `ValidatedRegistry` as
  input (`write_run`/`load_closed_run`/`validate_registry` reject it as `INVALID_REGISTRY`),
  so this is latent (D2-12).
- `load_schema` is not confined (D2-04): `schema_version` is concatenated into a path and
  an absolute or `..`-traversing identifier resolves outside `schemas/gate1`.

## WRITE_RUN_STAGING
- 31 targeted cases. The staging design is sound against every filesystem shape tried:
  pre-existing `<dest>.staging` (empty dir, non-empty dir, regular file, symlink to a dir,
  dangling symlink), destination as symlink (to empty dir / non-empty dir / file / dangling),
  destination as empty dir / non-empty dir / regular file / absent / deep-absent, parent is
  a file, parent read-only, and injected `OSError` at staging `mkdir`, at the 1st and 3rd
  artifact write, and at `staging.rename` — **all 20+ produced `Gate1Error:ARTIFACT_CLOSURE`
  with no stray staging and no partial run root**.
- Injected mid-write `OSError` never leaves a partial root: nothing is written to the
  destination until the successful `rename`; cleanup removed the staging tree in every case.
- Concurrency (6 threads on one destination, real payloads): exactly 1 `OK`, 5 typed
  refusals, no stray staging, and the winner's root loads via `load_closed_run` — the
  `<name>.staging` name collision is safely resolved by `mkdir`'s EEXIST.
- Cross-filesystem rename is structurally impossible here: `staging` is always
  `<destination>.staging`, a sibling of the destination, so `rename` cannot cross a device.
  A genuinely different filesystem was **NOT_OBSERVED** (no second writable fs; `/tmp` and
  `/Volumes` report the same `st_dev`).
- **Defects found:** a `\x00` in a declared spec path escapes as a raw `ValueError` and
  leaves `<dest>.staging` behind (D2-03); a failed run leaves the empty parent directories
  it created and a failed `rename` deletes a pre-existing empty destination (D2-11).

## REGISTRY_MATERIALIZATION
- `ArtifactRegistry.__post_init__` materializes one-shot iterables exactly once and refuses
  everything unusable typed: a generator is frozen at construction (a generator that yields
  an escaping spec on a later iteration keeps the escaping spec in `specs`, and
  `validate_registry` then refuses it `INVALID_ARTIFACT_PATH`); an iterable whose `__iter__`
  has side effects is iterated exactly once (`iterations=1`); `str`, `bytes`, `dict`, `None`,
  `int`, non-`ArtifactSpec` elements and non-string/empty `run_shape` all raise
  `INVALID_REGISTRY`; a `list` is materialized to a plain `tuple`.
- **Gap (D2-12):** the early return at `artifacts.py:108-110` returns without materializing
  when `specs` is already a tuple of `ArtifactSpec`, so a `tuple` **subclass** survives as
  the field value; a subclass whose `__iter__` changes per iteration makes the caller's
  `registry.expected_paths` diverge from the validated snapshot (observed 14 → 1). Consumers
  are safe because `validate_registry` reads `specs` once and everything downstream uses the
  snapshot, but the docstring's "materialize exactly once, as an immutable typed tuple" does
  not hold for tuple subclasses.
- An empty tuple is accepted by `ArtifactRegistry` and by `validate_registry` (0 specs, empty
  `expected_paths`), and `write_run({}, dest, empty_registry)` writes a run root containing
  only `artifact_manifest.json`. This is a caller-supplied declaration, not a breach of the
  shipped trust anchor (`verify_run` always uses `synthetic_v1_registry()`), so it is
  recorded as observed behaviour, not a defect.

## POSITIVE_RECONFIRMATION
- Exactly **14** distinct schema identifiers are declared by `SYNTHETIC_V1_SPECS`; every one
  resolves to a shipped file in `schemas/gate1` and validates under the independent oracle:
  `arm_output.v1`, `artifact_manifest.v1`, `candidate_output.v1`,
  `capability_descriptor.v1`, `comparison.v1`, `evaluation_envelope.v1`,
  `evaluation_inputs.v1`, `evaluation_report.v1`, `frozen_population.v1`, `ranking.v1`,
  `ranking_input.v1`, `result.v1`, `source_split.v1`, `unit_disposition.v1`.
- All **18** shipped `schemas/gate1/*.json` documents declare
  `$schema=https://json-schema.org/draft/2020-12/schema` and pass
  `Draft202012Validator.check_schema`. No shipped schema uses a keyword outside
  `_SUPPORTED_KEYWORDS` (all 69 `$ref`s are simple `#/$defs/<Name>` pointers), so the
  hand-written subset is a subset of the shipped contract.
- `tests/gate1` is **green** at the commit under test: `505 passed in 1.90s`
  (`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest
  tests/gate1 -q -p no:cacheprovider`), reproducing the byte-identical `/tmp/d2/repo` copy
  (`505 passed in 2.36s`). The suite was run with `-p no:cacheprovider` and
  `PYTHONDONTWRITEBYTECODE=1` so the repo tree was not written; `git status --porcelain`
  immediately after contained no entry for any file I created.
- `validate_registry(synthetic_v1_registry())` returns a `ValidatedRegistry` whose digest is
  stable across calls and equals `registry_digest(synthetic_v1_registry())`
  (`be8657cd7a2645f0…`); `load_closed_run` of a fresh synthetic run returns all 13 payloads.

## FALSIFIED_HYPOTHESES
- "A `write_run`/`load_closed_run` caller can substitute a declaration through an
  `ArtifactRegistry` subclass" — FALSE. `expected_paths`, `spec_for`, `digest` overrides and
  a `specs` whose value changes per access are all bypassed; the snapshot is authoritative
  for the path set, and the payload-key check is done against the snapshot.
- "A `specs` property can return a different value on each access" — it cannot even be
  constructed (a frozen-dataclass field cannot be shadowed by a property: `AttributeError:
  property 'specs' of 'FlipSpecs' object has no setter` at construction); the
  `__getattribute__` equivalent is refused typed.
- "A duck-typed proxy registry escapes" — FALSE, `INVALID_REGISTRY` (isinstance gate).
- "A generator / side-effecting iterable / tuple subclass lets validation and use see
  different declarations" — FALSE for consumers; `validate_registry` reads once and the
  snapshot protects `write_run`.
- "A spec mutated after validation escapes" — FALSE (`INVALID_ARTIFACT_PATH` on the next
  validate; `write_run` re-validates).
- "`uniqueItems` treats unhashable nested values specially" — FALSE; lists/dicts are
  canonicalized to strings, so no `TypeError` occurs for `[[1],[1]]`, `[{},{}]`, `[[],[]]`.
- "Unsupported keywords fail closed everywhere in the document" — FALSE for unvisited nodes
  only (see §SCHEMA_VALIDATOR_DIFFERENTIAL); **no payload is accepted that the oracle
  rejects** in those cases, so fail-closed soundness holds.
- "A pre-existing / symlinked / non-directory `<dest>.staging`, a symlinked destination, or a
  destination whose parent is a file causes an untyped failure or a write outside the
  destination" — FALSE, every such case is a typed `ARTIFACT_CLOSURE` with a clean tree.
- "Concurrent writers on one destination corrupt the run root or leave stray staging" —
  FALSE, 1 winner / 5 typed refusals, root loads, no stray staging.
- "A failure inside `write_run` leaves a partial run root" — FALSE for injected write/rename
  failures (destination untouched); the residual issues are empty created parents and the
  removal of a pre-existing empty destination (D2-11).
- "Shipped schemas already use an unsupported keyword, so the subset claim is wrong" — FALSE
  (all 18 documents stay inside the supported subset).
- "An `ArtifactSpec` used as `specs` (a "str/bytes/dict/None" confusion) reaches
  `write_run`" — FALSE, all refused typed.

## CONFIRMED_DEFECTS

### D2-01 | SEVERITY=IMPORTANT | FILE=src/gate1/schema_validator.py:197-222
- INVARIANT_AT_RISK: `uniqueItems` must implement draft 2020-12 JSON equality, where two
  numbers are equal iff they have the same **mathematical** value ("1 and 1.0 are the same
  value"). A payload that the shipped schema rejects must be rejected.
- REPRODUCTION:
  `PYTHONDONTWRITEBYTECODE=1 python3 /tmp/d2/probe_fuzz.py` (section 1a), or directly:
  build `_build_payloads(spec)["comparison.json"]`, set
  `payload["treatment"]["values"] = [1, 1.0]`, then call
  `gate1.schema_validator.validate_document(payload, "comparison.v1", "comparison.json")`
  and `Draft202012Validator(schema).iter_errors(payload)`.
- OBSERVED: hand validator ACCEPTS; oracle reports
  `error at ['treatment','values']: [1, 1.0] has non-unique elements`. The `_canonical_item`
  tags are `int:1` vs `float:1.0`, so the type-aware repair over-corrected: the code comment
  ("1 and 1.0 are different values") is wrong for numbers. Confirmed variants:
  `[0.0, -0.0]`, `[[1],[1.0]]`, `[{"a":1},{"a":1.0}]`, and the 4818-mutation sweep found this
  as the only divergence. This is the only false accept reachable from artifact **data**
  through a shipped schema.
- EXPECTED: `uniqueItems` must treat `1` and `1.0` (and `0.0`/`-0.0`) as equal, while
  keeping `true` distinct from `1`.
- SUGGESTED_BOUNDED_FIX: replace the string-canonical-key dedupe with a pairwise JSON
  equality predicate (numbers: both non-bool `(int,float)` and `a == b`; booleans:
  bool-to-bool only; strings; lists/objects recursive) and compare in O(n²), or keep the
  canonical key but emit numbers as a single normalized token, e.g.
  `num:` + `repr(Fraction(value))` / `repr(Decimal(value))`, so `1` and `1.0` collide while
  `true` (tag `bool:`) does not.

### D2-02 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:168-178,279-285,442
- INVARIANT_AT_RISK: nothing may be written outside `destination`. `_require_valid_declaration`
  and the `ValidatedRegistry` snapshot are the two confinement gates; the second never
  re-checks the value it stores.
- REPRODUCTION: `PYTHONDONTWRITEBYTECODE=1 python3 /tmp/d2/probe_str_path.py` and
  `/tmp/d2/probe_liar.py`. Both define an `ArtifactSpec` whose `path` reports a confined
  string to `_require_valid_declaration` (a `str` subclass overriding
  `startswith`/`split`/`__contains__`/`__eq__`, or an `ArtifactSpec` subclass whose
  `__getattribute__` lies only for post-validation reads), build
  `ArtifactRegistry("synthetic-v1", (spec,))`, then call `write_run({...}, dest, reg)`.
- OBSERVED: `validate_registry` returns OK with `expected_paths =
  ['../ESCAPED_ARTIFACT.json']` (resp. an absolute path); `write_run` returns normally and
  `/tmp/…/ESCAPED_ARTIFACT.json` exists with the **payload bytes**
  (`b'{"pwned":"by a spec.path that lied to validation"}'`) while `destination` contains only
  `artifact_manifest.json` and no staging is left. ESCAPES=3 (`..` relative, absolute, and
  the plain `str`-subclass variant).
- EXPECTED: `validate_registry` must fix the declaration's field values as plain data and
  `write_run` must refuse any path whose real target is not inside `staging`.
- SUGGESTED_BOUNDED_FIX: (1) in `validate_registry`, read each field once into plain values
  (`str(spec.path)` — confirmed to strip a `str` subclass — plus kind/encoding/order/…) and
  validate and use *those* values for `expected_paths`, `_by_path` and the digest, never
  re-reading `spec.path`; (2) defence in depth in `write_run`: compute
  `target = staging / path` and refuse unless
  `os.path.commonpath([os.path.realpath(target), os.path.realpath(staging)]) ==
  os.path.realpath(staging)` (also covers `\x00` via the `_require_valid_declaration` fix in
  D2-03).
- Escalation note: preconditions are an in-process caller-supplied registry object (verified:
  no code path builds an `ArtifactRegistry` from data). Grade CRITICAL if a registry can ever
  be derived from a config file, run directory, or any other untrusted input.

### D2-03 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:168-178,439-455
- INVARIANT_AT_RISK: every `write_run` failure is a typed `Gate1Error`, and a failure never
  leaves a stray `<dest>.staging`.
- REPRODUCTION: build
  `ArtifactSpec("evil", "ev\x00il.json", "RESULT", "result.v1", "result.v1", "runner",
  "result", "json", 0, ())`, wrap it in `ArtifactRegistry("synthetic-v1", (spec,))`, and call
  `write_run({"ev\x00il.json": {"k": 1}}, dest, registry)` (script:
  `/tmp/d2/probe_followup.py`, `/tmp/d2/probe_staging.py`).
- OBSERVED: `validate_registry` accepts the declaration (no NUL check exists) and
  `write_run` raises a bare `ValueError: embedded null byte` — **not** a `Gate1Error` —
  because `pathlib` rejects the path before the `except OSError` handler at line 447 can run.
  The cleanup block is skipped, so the empty `run.staging` directory survives
  (`STRAY_STAGING=1`). An over-long component (`"x"*300+".json"`) is correctly typed
  (`ARTIFACT_CLOSURE`, Errno 63) with cleanup.
- EXPECTED: `Gate1Error:INVALID_ARTIFACT_PATH` (or `ARTIFACT_CLOSURE`) and no leftover
  staging directory.
- SUGGESTED_BOUNDED_FIX: reject `"\x00"` (and any non-encodable/`os.sep`-bearing) path in
  `_require_valid_declaration`, and widen the `write_run` handler to
  `except (OSError, ValueError, UnicodeError)` so the cleanup-and-fail path always runs.

### D2-04 | SEVERITY=IMPORTANT | FILE=src/gate1/schema_validator.py:63-67
- INVARIANT_AT_RISK: a registry entry "must name a shipped JSON Schema document"; the
  `schemas/gate1` directory is the schema trust boundary.
- REPRODUCTION: `/tmp/d2/probe_final.py` section 6 and `/tmp/d2/probe_roundtrip.py`.
  Write `/tmp/…/pwned.json = {"type":"object","required":["schema_version"],
  "properties":{"schema_version":{"const":"pwned.v1"}}}` and build
  `ArtifactSpec("p","p.json","RESULT", "/tmp/…/pwned", "pwned.v1", "runner","result","json",0,())`
  — `schema_version` is an absolute path. Also try
  `schema_version="../gate1/comparison.v1"`.
- OBSERVED: `validate_registry` returns OK for both, i.e. it certifies a contract from a
  document **outside** `schemas/gate1`. The relative-traversal identifier is written into the
  manifest (`"schema_version": "../gate1/comparison.v1"`) and the run root closes/reloads
  under the same registry; the code registry refuses it
  (`UNSUPPORTED_SCHEMA_VERSION`), so a smuggled identifier cannot enter a
  `synthetic_v1_registry()` verification.
- EXPECTED: `INVALID_ARTIFACT_PAYLOAD`/`UNSUPPORTED_SCHEMA_VERSION` for any identifier that
  is not a bare name resolving inside `SCHEMA_DIRECTORY`.
- SUGGESTED_BOUNDED_FIX: in `load_schema`, reject an identifier containing `/`, `\`, a
  leading separator or `..` (or a `Path(schema_version).name != schema_version` test), and
  assert `path.resolve().parent == directory.resolve()` before reading.

### D2-05 | SEVERITY=MINOR | FILE=src/gate1/verify.py:209,641-651
- INVARIANT_AT_RISK: the stated post-repair contract "consumers use only the
  `ValidatedRegistry` snapshot".
- REPRODUCTION: `PYTHONDONTWRITEBYTECODE=1 python3 /tmp/d2/probe_final.py` section 1. Inspect
  `verify_run`'s body and call `gate1.verify._verify_payload_schemas(payloads, obj)` with an
  object exposing only `.specs`.
- OBSERVED: `verify_run` binds `registry = synthetic_v1_registry()` — a raw `ArtifactRegistry`
  — and hands that object to `load_closed_run`, `_verify_payload_versions` (which calls
  `validate_registry(registry)` at line 209 and **discards** the snapshot) and
  `_verify_payload_schemas` (which iterates `registry.specs` and never validates the
  registry). A duck-typed object exposing `.specs` with `schema_version="result.v1"` made
  `_verify_payload_schemas` **accept a `result.v1` document as `comparison.json`**, while the
  snapshot correctly raised `INVALID_ARTIFACT_PAYLOAD`. Not currently exploitable because
  `verify_run` constructs the registry from the module constant.
- EXPECTED: only `ValidatedRegistry` instances reach these consumers, and the snapshot is
  derived once (`registry = validate_registry(synthetic_v1_registry())`).
- SUGGESTED_BOUNDED_FIX: annotate `_verify_payload_schemas`/`_verify_payload_versions` with
  `ValidatedRegistry`, have `verify_run` bind the snapshot, and drop the discarded
  `validate_registry(registry)` call.

### D2-06 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:191-209
- INVARIANT_AT_RISK: `uniqueItems` must accept every conformant payload; the canonical key
  must be injective over JSON values.
- REPRODUCTION: `/tmp/d2/probe_final.py` section 5 (shipped-schema reachable) and
  `/tmp/d2/probe_schema_diff.py` cases `uniq_nested_arrays#1`, `uniq_nested_objects#1`.
- OBSERVED: `[["a","b"], ["a,str:b"]]` and `[{"a":1,"b":2}, {"a:int:1,b":2}]` produce a
  colliding canonical string, so the hand validator REJECTS ("items must be unique") a
  payload the oracle reports VALID. Reachable through `comparison.v1` `treatment.values`.
  Fail-closed (a valid run is refused), hence MINOR.
- EXPECTED: no collision; conformant payloads accepted.
- SUGGESTED_BOUNDED_FIX: make the canonical form injective (length-prefix each component or
  use `json.dumps(..., sort_keys=True, separators=...)` per element with type tags) rather
  than raw `":"`/`","` concatenation.

### D2-07 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:124-128
- INVARIANT_AT_RISK: `const`/`enum` equality must be JSON equality (a boolean is never equal
  to a number); draft 2020-12 conformance for future schemas.
- REPRODUCTION: `/tmp/d2/probe_schema_diff.py` cases `const_int_vs_bool`, `const_zero_vs_bool`,
  `const_bool_vs_int`, `enum_int_vs_bool`, `enum_bool_vs_int`.
- OBSERVED: hand ACCEPTS `{"const": 1}` with `True`, `{"const": 0}` with `False`,
  `{"const": true}` with `1`, `{"enum":[1,2]}` with `True`, `{"enum":[true,false]}` with `1`
  and `0`; the oracle rejects all six (Python `1 == True` / `0 == False`). **Not reachable
  through the shipped schemas**: the only non-string `const`s are `comparison.v1`
  `materialProjectionValue/oneOf[*]/properties/present` (`false`/`true`), and that node's
  sibling `type: "boolean"` rejects `1`/`0` (verified: hand=REJECT, oracle=INVALID). Latent.
- EXPECTED: `Gate1Error` for each of those six instances.
- SUGGESTED_BOUNDED_FIX: route `const`/`enum` through the same JSON equality predicate as
  D2-01 (booleans compare only to booleans).

### D2-08 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:240-245
- INVARIANT_AT_RISK: draft 2020-12 `pattern` is an ECMA-262 regex; Python `re` gives `$`
  "before a trailing newline" semantics, so anchored patterns in shipped schemas accept a
  trailing `\n`.
- REPRODUCTION: `node -e 'console.log(/^[0-9a-f]{64}$/.test("a".repeat(64)+"\n"))'` → `false`;
  `python3 -c 'import re;print(bool(re.search(r"^[0-9a-f]{64}$","a"*64+"\n")))'` → `True`;
  `/tmp/d2/probe_fuzz.py` section 1c.
- OBSERVED: `validate_document` ACCEPTS a `capability_descriptor` whose
  `config_digest = "a"*64 + "\n"` (and an `artifact_manifest` with a newline-suffixed
  `registry_digest`). jsonschema also accepts (it shares Python `re`), so this is a
  divergence from the standard's dialect, not from the primary oracle. Downstream checks
  mitigate both fields I could reach (`descriptors.validate_descriptor` →
  `INVALID_CONFIG_DIGEST`; `load_closed_run` → digest comparison).
- EXPECTED: the 8 shipped `^[0-9a-f]{64}$` patterns reject a trailing newline.
- SUGGESTED_BOUNDED_FIX: rewrite anchors before compiling (`^`→`\A`, trailing `$`→`\Z`) so
  Python `re` matches ECMA-262 end-of-input semantics, and add a schema lint that every
  shipped `pattern` is anchor-normalized or newline-free by construction.

### D2-09 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:104-111,127,173-176,213-232,240-245
- INVARIANT_AT_RISK: the fail-closed promise — a schema document the validator cannot honour
  must produce a typed refusal, never a raw exception and never a silent ignore.
- REPRODUCTION: `/tmp/d2/probe_schema_diff.py` (`mal_*` cases).
- OBSERVED: a wrong-typed keyword operand escapes as a bare `TypeError` (`minItems:"3"`,
  `minLength:"3"`, `minimum:"0"`, `enum:"abc"`, `pattern:5` — 5 of the 6 raw exceptions),
  while `uniqueItems:"yes"`, `additionalProperties:[…]`, `prefixItems:{…}`,
  `minProperties:-1`, `maxItems:2.5`, `type:["integer","nope"]` are **silently ignored**
  (hand ACCEPT). All are schema-authoring errors, unreachable from shipped documents, but
  D2-04 lets a non-shipped document reach these paths.
- EXPECTED: `Gate1Error:INVALID_ARTIFACT_PAYLOAD` for every mistyped supported keyword.
- SUGGESTED_BOUNDED_FIX: validate keyword operand types on visit (int for the
  count/bound keywords, non-empty list for `enum`/`required`/`oneOf`, str for `pattern`,
  bool for `uniqueItems`, mapping-or-bool for `additionalProperties`, list for
  `prefixItems`) and `_fail` typed on mismatch.

### D2-10 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:117-118
- INVARIANT_AT_RISK: typed refusals only; a cyclic `$ref` must not blow the stack.
- REPRODUCTION: `/tmp/d2/probe_schema_diff.py` case `ref_cycle`
  (`{"$defs":{"a":{"$ref":"#/$defs/a"}},"$ref":"#/$defs/a"}`).
- OBSERVED: hand raises `RecursionError: maximum recursion depth exceeded` (the oracle does
  too, so there is no accept/reject divergence). Unreachable unless a shipped schema
  contains a cycle.
- EXPECTED: `Gate1Error:INVALID_ARTIFACT_PAYLOAD` naming the cycle.
- SUGGESTED_BOUNDED_FIX: thread a `visiting` set (or a depth counter) through `_validate`
  and `_fail` on re-entry.

### D2-11 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:440,444-455
- INVARIANT_AT_RISK: a failed `write_run` must not create or destroy anything outside the
  destination.
- REPRODUCTION: `/tmp/d2/probe_followup.py` (`deep destination parent`, injected write
  failure) and `/tmp/d2/probe_staging.py` (`inject_staging_rename`).
- OBSERVED: with `destination = <root>/x/y/run` and an injected `OSError` on the 2nd staging
  write, the call is correctly typed (`ARTIFACT_CLOSURE`) with no staging and no partial
  root, but the empty directories `x/` and `x/y` created by `staging.mkdir(parents=True)`
  remain. With an injected `rename` failure the pre-existing empty destination directory has
  already been removed by `destination.rmdir()` and is gone (`dest=None`).
- EXPECTED: no leftover directories created by a failed call; the pre-existing destination
  preserved on failure.
- SUGGESTED_BOUNDED_FIX: use `staging.mkdir()` (no `parents`) and require the parent to
  exist, or record and remove the parents created on the failure path; perform
  `destination.rmdir()` only after a successful rename (rename the staging tree first to
  `destination` when the destination is absent, and only unlink/rmdir an empty destination
  once the new tree is in place, e.g. rename to a temp sibling and then swap).

### D2-12 | SEVERITY=MINOR | FILE=src/gate1/artifacts.py:108-110,152,279-285
- INVARIANT_AT_RISK: "Materialize the declaration exactly once, as an immutable typed tuple"
  and "consumers operate exclusively on this plain snapshot, whose fields are a tuple and a
  frozenset".
- REPRODUCTION: `/tmp/d2/probe_final.py` section 2 (tuple subclass), `/tmp/d2/probe_registry.py`
  section 5 (`_by_path` mutation, forged snapshot).
- OBSERVED: the early return leaves a `tuple` **subclass** un-materialized, and a subclass
  with a varying `__iter__` makes the caller object's `expected_paths` change (14 → 1) after
  validation while the snapshot stays stable. `ValidatedRegistry._by_path` is a plain mutable
  `dict` on a frozen dataclass — `snapshot._by_path["injected.json"] = EVIL_SPEC` succeeds —
  and a hand-built `ValidatedRegistry` whose `_by_path` disagrees with `specs` is
  constructed and used without any check (`spec_for('comparison.json').path` returned a
  different spec's path). No public consumer accepts such a snapshot
  (`INVALID_REGISTRY`), so this is latent.
- EXPECTED: the materialized field is a plain `tuple`; the snapshot's path index cannot be
  mutated or diverge from `specs`.
- SUGGESTED_BOUNDED_FIX: narrow the early return to `type(self.specs) is tuple` (or drop it
  and always `tuple(self.specs)`); store `_by_path` as a `types.MappingProxyType` over a
  freshly built dict, or drop the field and derive it from `specs`.

## EVIDENCE
Header counter semantics: one bucket per executed targeted case — `REFUSED_TYPED` = ended in
a `Gate1Error`; `ACCEPTED` = the operation proceeded normally (in the schema lane that means
"the hand validator accepted the payload", not "the attack won"); `RAW_EXCEPTIONS` = a
non-`Gate1Error` exception escaped. `ESCAPES` and `STRAY_STAGING` are orthogonal flags. The
4818-mutation sweep is reported in §SCHEMA_VALIDATOR_DIFFERENTIAL but is not folded into the
header counts. All probes ran against the **committed** base content: the `/tmp/d2/repo` copy
was byte-identical to `git show HEAD:<path>` for `schema_validator.py` (`dda2ba15…`),
`artifacts.py` (`12adbd66…`), `verify.py` (`db69faaf…`) and `comparison.py` (`7ee9c272…`).

Probe scripts (all under `/tmp/d2/`, none inside the repo; run from `/tmp/d2`):
- `probe_schema_diff.py` → prints the non-agreement table and writes
  `schema_diff_rows.json` (205 cases; 11 FALSE_ACCEPT, 2 FALSE_REJECT, 6 RAW, 11
  REFUSE_VALID; full fail-closed summary).
- `probe_fuzz.py` → reachability on real `_build_payloads` payloads + 4818-mutation sweep
  (`fuzz_summary.json`); single divergence `comparison.json treatment.values=[1,1.0]`.
- `probe_registry.py` → 32 registry/snapshot cases, writes `registry_results.json` and
  `registry_log.txt`; `probe_liar.py` and `probe_str_path.py` → the three working
  write-outside-destination escapes (with file-content inspection).
- `probe_staging.py` (26 cases, `staging_results.json`), `probe_followup.py` (concurrency
  with real payloads, deep-parent leftover, NUL path), `probe_final.py` (consumer snapshot
  discipline, tuple subclass, empty registry, canonical collisions, `load_schema`
  confinement), `probe_roundtrip.py` (non-canonical identifier inside a closed run root),
  `probe_positive.py` (14 identifiers, 18 schemas, oracle validity, file hashes),
  `probe_tally.py` (`tally.json`: ATTEMPTS_TOTAL=288, REFUSED_TYPED=141, ACCEPTED=139,
  RAW_EXCEPTIONS=8, ESCAPES=3, STRAY_STAGING=1).
- Test + identity commands:
  - `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest
    tests/gate1 -q -p no:cacheprovider` → `505 passed in 1.90s` in the worktree at
    `ce397ddb`, and `505 passed in 2.36s` in the byte-identical `/tmp/d2/repo` copy.
  - `git show HEAD:<path> | shasum -a 256` vs the copy: SAME for
    `schema_validator.py dda2ba15…`, `artifacts.py 12adbd66…`, `verify.py db69faaf…`,
    `comparison.py 7ee9c272…`.
  - Oracle provenance: `python3 -m pip install --target /tmp/d2/oracle jsonschema` →
    `jsonschema 4.26.0`; `.venv-gate1/bin/python -c "import jsonschema"` →
    `ModuleNotFoundError` (the repo venv is unpolluted). ECMA-262 oracle: `node v26.8.2`.
- Repo write discipline: no probe wrote inside the worktree. The line numbers above refer to
  the committed blobs at `ce397ddb`. At memo time the shared worktree had **uncommitted edits
  by another lane** in `src/gate1/comparison.py`, `src/gate1/verify.py` and
  `tests/gate1/unit/test_framework_verifier.py` (duplicate-candidate/descriptor and
  arm-order checks — not authored by this lane, and not present when the base content was
  copied or when the 505-pass run was executed). A re-check of D2-02/D2-05 against those
  in-flight edits is the parent's decision.
