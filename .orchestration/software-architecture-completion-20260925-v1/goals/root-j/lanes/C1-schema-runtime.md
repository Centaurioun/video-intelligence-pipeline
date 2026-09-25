# C1 schema-runtime
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=5
## FALSIFIED_HYPOTHESES
Probed and **falsified** (shipped behaviour is correct); recorded so they are not re-opened:

- **H1 (falsified): `not` is inverted in the hand validator.** Lines 115-119 append nested failures to a **fresh list** and error only when that list is empty, which is the correct semantics for `not`. An independent oracle (`jsonschema` 4.26.0, `Draft202012Validator`) agrees on every probed `not` payload: the shipped `comparison.v1.json` `$defs/materialProjectionValue` site (6 payloads) and three synthetic `not` shapes × several values. My first two drafts of this probe reported divergences; **both were probe bugs** (one reused a single filename for different schemas; one omitted the `.json` suffix, so the hand validator and the oracle read different documents). The corrected, decisive probe is in E6. No `not` divergence exists.
- **H2 (falsified): empty JSONL stream slips past schema validation.** `_verify_payload_schemas` iterates `enumerate(payload)`, so a zero-row stream is vacuously schema-valid — but it is unreachable. `canonical.parse_canonical_jsonl` rejects `b""` first (`JSONL must contain LF-terminated rows only` → `NON_CANONICAL_VALUE`/`NON_CANONICAL_ARTIFACT_BYTES`). Probed: `arm_outputs.jsonl := []` → refused at parse. See E5.
- **H3 (falsified): a JSONL row valid at index 0 but invalid at index 1.** Rows are validated individually. Probed at index 1 (wrong type on `ranking_inputs.jsonl`; extra key appended to `unit_dispositions.jsonl`) → `INVALID_ARTIFACT_PAYLOAD`. See E5.
- **H4 (falsified): unsupported keywords are silently ignored.** Every unsupported keyword probed *that the payload actually reaches* fails closed: `allOf`, `anyOf`, `contains`, `maxContains`, `if/then`, `dependentRequired`, `exclusiveMinimum`, `multipleOf`, `patternProperties`, `unevaluatedProperties`, `$dynamicRef`, `format`. See E4; the traversal-scoped residual is D3.
- **H5 (falsified): a duplicate-key JSON document is accepted.** `canonical_json_loads` uses `object_pairs_hook=_unique_object` and round-trips the bytes. Probed: `{"schema_version":"result.v1","schema_version":"evil_v9",…}` → `NON_CANONICAL_VALUE: duplicate object key: schema_version`.
- **H6 (falsified): the runtime validates a cached or hard-coded copy of the schemas.** `load_schema` re-reads `schemas/gate1/<id>.json` per call and returns a distinct object each time; `SCHEMA_DIRECTORY` resolves to the real checkout; a `/tmp` copy mutated to `{"const":"TAMPERED"}` changes the verdict. See E3.
- **H7 (falsified, with a stated limit): `$ref` siblings, `prefixItems`, `minProperties`/`maxProperties`, `pattern`, `minimum`/`maximum`, `propertyNames`, `oneOf` arity, and `type` arrays containing `null` are not broadly wrong.** An 18 522-case flat differential sweep and a 46 693-case schema-directed sweep found **zero** divergences. **Limit:** the directed sweep could not reach the nested-integer values that D5 exploits (its generated payloads trip unrelated `oneOf`/`minItems` violations first, so both sides reject and nothing is flagged). The sweeps bound, but do not exhaust, the divergence space.
- **H8 (falsified): an unidentified registry/schema combination slips through `validate_registry`'s identity rules.** Duplicate id, duplicate path, dangling parent, stage-inappropriate parent, cycle, missing schema file, and "declares a payload version the schema does not constrain at all" all fail closed. The real defect is narrower and is D4.
- **H9 (falsified): a shipped schema is invalid draft 2020-12, or a registry identifier does not resolve.** All 18 `schemas/gate1/*.json` validate against the **official** draft 2020-12 meta-schema, and all 14 registry identifiers resolve to real files. See E1.
- **H10 (falsified): the registry that D1 accepts also fools the runtime.** `verify_run` calls the code-hard-coded `synthetic_v1_registry()`; `load_closed_run` even rejects a run root containing `registry.v1.json`. D1 has no demonstrated runtime escalation — it is a validator-correctness defect on a document the runtime never validates.
- **H11 (falsified): a "coherent but wrong registry" built by editing a schema file is undetected.** The runtime reads the real files (H6), so a `/tmp` `const` change *is* noticed: with `comparison.v1.json` set to `{"const":"NEVER-EQUAL"}`, `validate_registry` still ACCEPTs (that is D4) but the payload layer immediately rejects `comparison.json.schema_version` — i.e. the runtime notices the change, though later and with a worse diagnosis than it should.
- **H12 (falsified): the shipped `const` values are in place.** Every `const` in the hand-written registry/artifact specs agrees with its schema: `comparison.v1`→`"1.0"`, `frozen_population.v1`→`"gate1.frozen_population.v1"`, `evaluation_report.v1`→`"gate1.evaluation_report.v1"`, `result.v1`→`"result.v1"`, `artifact_manifest.v1`→`"gate1.artifact_manifest.v1"`, `source_split.v1`→`"source_split.v1"`, `evaluation_inputs.v1`→`"evaluation_inputs.v1"`. The shipped registry is coherent today; D4 is a guard gap, not a live misconfiguration.

## CONFIRMED_DEFECTS
### C1-D1 | SEVERITY=IMPORTANT | FILE=src/gate1/schema_validator.py:102-104
- **INVARIANT_AT_RISK**: Draft 2020-12 makes `$ref` a **sibling-compatible applicator**: `{"$ref": …, "properties": …}` must satisfy *both* subschemas. `_validate` resolves the `$ref` and then `return`s, discarding every sibling keyword. `schemas/gate1/registry.v1.json` uses exactly this construction in all 14 `prefixItems` entries (`$ref: "#/$defs/artifact"` + `properties.path.const`), so the 14 per-index path constants are inert and the schema does not actually fix artifact order.
- **REPRODUCTION (exact runnable commands + code)**:
  ```bash
  cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j
  # one-time, read-only oracle into /tmp (repo venv untouched):
  .venv-gate1/bin/python -m pip download jsonschema -d /tmp/c1/wheels --no-deps
  .venv-gate1/bin/python -m pip install --target /tmp/c1/pylib jsonschema
  PYTHONPATH=/tmp/c1/pylib:src .venv-gate1/bin/python -c "
  import json, sys; sys.path[:0]=['src']
  from jsonschema import Draft202012Validator
  from gate1 import schema_validator
  from gate1.artifacts import SYNTHETIC_V1_SPECS
  schema = json.load(open('schemas/gate1/registry.v1.json'))
  doc = {'schema_version':'gate1.registry.v1','run_shape':'synthetic-v1',
         'artifacts':[s.to_projection() for s in SYNTHETIC_V1_SPECS]}
  doc['artifacts'][0]['path'] = 'capability_descriptors.jsonl'   # schema demands comparison.json
  doc['artifacts'][1]['path'] = 'comparison.json'
  print('oracle invalid:', [e.message for e in Draft202012Validator(schema).iter_errors(doc)])
  print('hand :', schema_validator.validate_document(doc,'registry.v1','registry.v1.json'))
  "
  ```
  Minimal form (also reproduced): schema `{"$defs":{"name":{"type":"object","required":["name"]}},"properties":{"person":{"$ref":"#/$defs/name","properties":{"name":{"const":"alice"}}}}}` with payload `{"person":{"name":"bob"}}` → hand ACCEPT, oracle `INVALID ('alice' was expected)`.
- **OBSERVED**: `validate_document(swapped_registry, "registry.v1", …)` returns `None` (accepted). Removing `$ref`'s early `return` would produce the correct verdict — the resolved `$defs/artifact` schema alone already forbids the swap via `properties.path.const`, and my independent reference implementation (which applies siblings) rejects it.
- **EXPECTED**: `INVALID_ARTIFACT_PAYLOAD` on the `properties.path.const` violation.
- **SUGGESTED_BOUNDED_FIX**: drop the early `return` in the `$ref` branch so the remaining keywords are applied to the same instance after the referenced schema is validated; add a regression test asserting a path-swapped registry payload is refused, and a meta-test asserting `prefixItems[i].properties.path.const == SYNTHETIC_V1_SPECS[i].path` **through the validator** rather than by reading the JSON.
- **REACHABILITY_NOTE**: bounded by H10 — no runtime path validates the registry document, so this is a contract-enforcement defect, not an exploited bypass.

### C1-D2 | SEVERITY=IMPORTANT | FILE=src/gate1/schema_validator.py:39-42
- **INVARIANT_AT_RISK**: Draft 2020-12 §4.2.1: `"integer"` matches any number with a **zero fractional part**, including `1.0`, `-0.0`, `1e2`. `_JSON_TYPES["integer"]` is `isinstance(v, int) and not isinstance(v, bool)`, which is true only for Python `int`, so every JSON number written as a float (`1.0`) is rejected. The failure direction is **stricter**, but it is a false rejection of schema-valid artifacts whose error message actively misleads (`must match exactly one oneOf branch (matched 0)`).
- **REPRODUCTION (exact runnable commands + code)**:
  ```bash
  PYTHONPATH=/tmp/c1/pylib:src .venv-gate1/bin/python /tmp/c1/integer_type_probe.py
  ```
  The payload is fully schema-valid by construction except for `byte_count`; only that field varies:
  ```python
  split = json.load(open('schemas/gate1/source_split.v1.json'))
  def member(bc):
      return {"occurrence_id":"a","revision_id":"r1","leakage_groups":[],
              "split":"DEVELOPMENT","custody":"UNKNOWN","canonicality":"UNKNOWN",
              "byte_identity":{"digest_algorithm":"SHA-256","digest":"a"*64,"byte_count":bc}}
  payload = {"schema_version":"source_split.v1","relations":[],"relations_digest":"b"*64,
             "members":[member(1.0), member(1.0)]}
  ```
- **OBSERVED**: `byte_count: 1.0`, `0.0`, `2.0`, `100.0` → hand **REJECT**, official oracle **VALID**. (`1`, `0`, and `1.5` agree.) All three integer-typed locations in the shipped schemas are exposed: `evaluation_report.v1.json .accounted_units`, `registry.v1.json $defs.artifact.order`, `source_split.v1.json $defs.member.byte_identity` `oneOf[1].byte_count`. The semantic layer does **not** backstop this: `verify._verify_split` builds `ByteIdentity(identity["digest_algorithm"], identity["digest"], identity["byte_count"])` with no integer check, so a `1.0` byte count is silently coerced downstream.
- **EXPECTED**: `ACCEPT` for any number with a zero fractional part at an `integer` location.
- **SUGGESTED_BOUNDED_FIX**: `"integer": lambda v: (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, float) and v.is_integer())`, and add a differential test over the integer corpus `{1, 0, 1.0, 0.0, -0.0, 1e2, 1.5}` at each integer-typed location.
- **REACHABILITY_NOTE**: reachable in the sense that a producer emitting `1.0` for a byte count (natural for any JSON writer that stores the count as a float) is refused; not a security bypass. Rated IMPORTANT because it is a reproducible, object-level contract disagreement on the live validation path (`verify_run` → `_verify_payload_schemas`), not a latent one.
- **PROBE_DISCIPLINE_NOTE**: two earlier attempts (flat `LEAF_VALUES` wrappers, and a schema-directed sweep) missed this because their generated payloads tripped unrelated `oneOf`/`minItems` violations, causing both validators to reject for a different reason. The finding is established by the fully-valid payload above.

### C1-D3 | SEVERITY=IMPORTANT | FILE=src/gate1/artifacts.py:207-212
- **INVARIANT_AT_RISK**: `validate_registry`'s docstring promises each artifact "must declare the payload-local `schema_version` value **that document constrains**". The check is purely presence-based: `constrains_version = "schema_version" in (schema.get("properties") or {})`. The declared **value** is never compared with the schema's constraint, so a registry can pass validation while declaring a payload version its own schema forbids — the exact incoherence the check exists to prevent, and the schema-coherence half of the "registry declares a contract no runtime check can enforce" failure mode.
- **REPRODUCTION (exact runnable commands + code)**:
  ```bash
  PYTHONPATH=/tmp/c1/pylib:src .venv-gate1/bin/python /tmp/c1/consolidated.py   # section C1-D4
  ```
  ```python
  import json, shutil; from pathlib import Path
  from gate1.artifacts import synthetic_v1_registry, validate_registry
  from gate1 import schema_validator
  src = Path('/tmp/c1/schemas_never'); shutil.rmtree(src, ignore_errors=True)
  shutil.copytree('schemas/gate1', src)
  d = json.loads((src/'comparison.v1.json').read_text())
  d['properties']['schema_version'] = {'const': 'NEVER-EQUAL'}
  (src/'comparison.v1.json').write_text(json.dumps(d))
  schema_validator.SCHEMA_DIRECTORY = src
  validate_registry(synthetic_v1_registry())          # ACCEPTS, no exception
  golden = {"schema_version":"1.0","comparison_id":"c","arm_ids":["a","b"],
            "treatment":{"field":"config_digest","values":["x"*64,"y"*64]},"pinned_controls":{}}
  schema_validator.validate_document(golden, "comparison.v1", "comparison.json")
  # -> INVALID_ARTIFACT_PAYLOAD: comparison.json.schema_version: must equal 'NEVER-EQUAL'
  ```
  Direct dataclass probe: `ArtifactSpec("comparison","comparison.json","COMPARISON", schema_version="comparison.v1", payload_schema_version="9.9", …)` inside an otherwise shipped registry → `validate_registry` **ACCEPT**, although the shipped schema's `const` is `"1.0"`.
- **OBSERVED**: an incoherent registry is accepted at build/load time, and the contradiction then surfaces as a run-time refusal (or, if a producer matched the tampered schema instead, as an `UNSUPPORTED_SCHEMA_VERSION` in `_verify_payload_versions`).
- **EXPECTED**: `UNSUPPORTED_SCHEMA_VERSION` naming the artifact whose declared payload version its schema forbids.
- **SUGGESTED_BOUNDED_FIX**: after computing `constrains_version`, extract `properties.schema_version` and, when it carries a `const`, require `spec.payload_schema_version == constraint["const"]`; fail closed when the constraint is version-bearing but not `const`-shaped (e.g. only `{"minLength": 1}`, or hidden behind `$ref`/`oneOf`). Separately, validate the registry **document** against `registry.v1.json` in the test suite so D1's vector is exercised.
- **REACHABILITY_NOTE**: shipped registry is coherent today (H12), so no current payload is affected; the guard does not do what it documents.

### C1-D4 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:178-181
- **INVARIANT_AT_RISK**: `uniqueItems` must compare JSON values by JSON equality, under which the numbers `1` and `1.0` are the same value. The implementation compares serialisations (`json.dumps(item, sort_keys=True, default=repr)`), and `json.dumps(1) == "1"` while `json.dumps(1.0) == "1.0"`.
- **REPRODUCTION (exact runnable commands + code)**:
  ```bash
  PYTHONPATH=/tmp/c1/pylib:src .venv-gate1/bin/python /tmp/c1/consolidated.py   # section C1-D2
  ```
  Reachable in a **shipped** schema: `comparison.v1.json` `$defs/treatment.values` is `{"type":"array","minItems":2,"uniqueItems":true,"items":{"$ref":"#/$defs/materialValue"}}` and `materialValue` admits `{"type":"number"}`. Payload `{… "treatment":{"field":"config_digest","values":[1,1.0]} …}` → hand **ACCEPT**, oracle **INVALID** (`[1, 1.0] is not unique`). Diverges for `[1,1.0]` and `[0,0.0]`; agrees for `[1,1]`, `["a","a"]`, `[null,null]`, `[true,1]`.
- **OBSERVED**: `[1, 1.0]` passes the shipped `uniqueItems` check. A matching gap exists in `comparison.TreatmentAxis.__post_init__` (de-duplicates via `json.dumps`), so `TreatmentAxis("config_digest", (1, 1.0))` constructs without error.
- **EXPECTED**: `INVALID_ARTIFACT_PAYLOAD` (`items must be unique`).
- **SUGGESTED_BOUNDED_FIX**: compare with a JSON-equality predicate (type-tagged; numeric equality for numbers, structural for arrays/objects, identity for booleans) instead of text, and apply the same numeric-equality treatment to `comparison._canonical`-based uniqueness.
- **REACHABILITY_NOTE (bounds severity)**: not exploitable end-to-end today. `verify_run` refuses the `[1, 1.0]` document one layer later with `TREATMENT_VALUES_MISMATCH`, while genuine string duplicates are refused by the schema layer (`INVALID_ARTIFACT_PAYLOAD`). No registered payload reached this branch.

### C1-D5 | SEVERITY=MINOR | FILE=src/gate1/schema_validator.py:23-33, 97-100
- **INVARIANT_AT_RISK**: the module docstring claims "**refuses any keyword it does not implement rather than silently ignoring it**" and calls this "the fail-closed property that matters here". The refusal lives inside `_validate`, per visited node, so it fires only for subschemas the specific payload traverses. An unsupported keyword in a branch the payload does not enter — or anywhere in `$defs` — is never seen, and the guarantee degrades from "schema property" to "traversal property".
- **REPRODUCTION (exact runnable commands + code)**:
  ```bash
  PYTHONPATH=/tmp/c1/pylib:src .venv-gate1/bin/python /tmp/c1/consolidated.py   # section C1-D3
  ```
  Schema `{"type":"object","properties":{"a":{"allOf":[{"type":"string"}]}}}`: payload `{"a":"x"}` → **REJECT** (`unsupported keyword(s) ['allOf']`); payload `{}` → **ACCEPT**. An unsupported keyword inside an unused `$defs` entry is accepted for every payload.
- **OBSERVED**: acceptance depends on which branches the payload happens to enter (confirmed also for boolean subschemas: `registry.v1.json`'s `items: false` is only surfaced when a 15th item is present — 14 and 15 items behave differently purely as a function of traversal).
- **EXPECTED**: per the stated contract, a schema containing an unimplemented keyword should refuse to validate *any* payload.
- **SUGGESTED_BOUNDED_FIX**: add a one-time structural pre-scan of the loaded document (walking `$defs`, all `oneOf`/`allOf`/`anyOf` branches and boolean subschemas) that fails closed on any unsupported keyword, independent of the payload; make boolean-subschema support explicit rather than incidental.
- **REACHABILITY_NOTE**: no shipped schema contains an unsupported keyword, so this is a robustness/contract gap rather than a live false-accept. It matters because fail-closedness is the stated justification for a hand-written validator in place of a third-party one.

## EVIDENCE
Environment: worktree `…/software-architecture-completion-20260925-v1/root-j` at base `15679b9d0d64c99026a57794af009beb74fc696f`; `.venv-gate1/bin/python` 3.14.7; `pytest 8.3.3`. All probes are read-only against the repo; the only in-repo write by this lane is this memo. Probe scripts and scratch live under `/tmp/c1/`.

**E0 — baseline.** `git status --porcelain` is empty before and after the lane. `PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest tests/gate1 -q` → `500 passed in 2.22s`. The shipped suite contains no case exercising D1–D5.

**E1 — inventory, identifier resolution, official meta-schema validity (H9, H12).** 18 shipped schema documents; all 18 VALID against the official draft 2020-12 meta-schema (all declare `$schema: https://json-schema.org/draft/2020-12/schema`); all 14 `SYNTHETIC_V1_SPECS.schema_version` identifiers resolve to a real file; four shipped files are referenced by no registry spec (`arm_output_envelope.v1.json`, `candidate_envelope.v1.json`, `ranking_envelope.v1.json`, `registry.v1.json`). Commands: `PYTHONPATH=/tmp/c1/pylib:src .venv-gate1/bin/python /tmp/c1/jsonschema_crosscheck.py` (section 1) and `/tmp/c1/schema_inventory_probe.py` (sections A–B).
Oracle acquisition (one-time, non-mutating, no repo change): `.venv-gate1/bin/python -m pip download jsonschema -d /tmp/c1/wheels --no-deps` then `pip install --target /tmp/c1/pylib jsonschema` → `jsonschema-4.26.0`. Used **only** as a differential oracle; the repo environment and lockfile are untouched.

**E2 — differential sweeps (H7).** `/tmp/c1/ref_validator.py` is an independently written draft 2020-12 validator (sibling-aware `$ref`, boolean schemas, numeric `uniqueItems`). `/tmp/c1/diff_probe.py`: 18 522 flat payloads across all 18 schemas → `cases=18522 divergences=0` (also 20 358 with widened float leaves). `/tmp/c1/directed_sweep.py`: schema-directed leaf-targeting sweep, `oracle=jsonschema cases=46693 FALSE_ACCEPTS=0 FALSE_REJECTS=0`. **Limit (documented, not hidden):** the directed sweep cannot reach the nested-integer values D5 exploits — its generated payloads trip unrelated `oneOf`/`minItems` violations, so both sides reject for a different reason and nothing is flagged.

**E3 — schema provenance / caching (H6, H11).** `/tmp/c1/schema_inventory_probe.py` section D: `directory=None` ACCEPTs the golden `comparison.json`; `load_schema("comparison.v1") is not load_schema("comparison.v1")` → `True` (no cache); `SCHEMA_DIRECTORY` equals the checkout's `schemas/gate1`; with a `/tmp` copy mutated to `{"const":"TAMPERED"}` the same document is rejected `comparison.json.schema_version: must equal 'TAMPERED'`. The runtime reads the real shipped files.

**E4 — fail-closed audit (H4, bounds D5).** `/tmp/c1/targeted_probe.py` section P5: `allOf`, `anyOf`, `if/then/else`, `dependentRequired`, `maxContains`, `contains`, `exclusiveMinimum`, `multipleOf`, `patternProperties`, `unevaluatedProperties`, `$dynamicRef`, `format` each REJECT with `INVALID_ARTIFACT_PAYLOAD: … unsupported keyword(s) […]` **when reached**.

**E5 — `verify_run` attack sweep (H2, H3).** `/tmp/c1/verify_attack.py`: a golden synthetic run built with the repo's own fixture shape verifies (`golden run verifies: OK`; `hand_schema_problems=0 ref_problems=0`). 41 mutations were applied to one registered payload each with the outer manifest digest recomputed, then `verify_run` re-run and both validator layers recorded per case. Rejected by the schema layer: extra nested keys in `treatment`, in a `pinned_controls` value, in `input_modalities[0]`, in a split `member`, in `byte_identity`, in `attempts[0]`, in `ranking_artifact_ref`, in `evaluation_input_refs[0]`; wrong-typed nested values (pinned `present`, invalid `mode`/`split`/`disposition`/`stage_status`/`comparison`/`execution_status` enum, non-64-hex digest, string label, string score, empty `terminal_attempt_id`, negative `accounted_units`); top-level violations (`arm_ids` duplicates and length 1, ranking duplicates, empty `scores`, empty score key, duplicate unit ids, duplicate leakage groups, two-id and empty `typedRef`, two-property `canonical_space_ref`, `present=1`, `present=false+value`); JSONL index-1 violations. Rejected upstream/elsewhere: empty JSONL → `NON_CANONICAL_ARTIFACT_BYTES`; schema-valid duplicate-member `source_split.json` → `INVALID_SPLIT_MEMBERSHIP` (the schema is correct to accept it — `members` declares no `uniqueItems`). Harness correction: an early revision printed one spurious `VERIFIED(!!)` because its mutator was not invoked; the recorded results are from the corrected run, in which that case (armed with a genuine mutation) is rejected.

**E6 — authoritative cross-checks (D1, D2, D4; falsifies H1).** `/tmp/c1/jsonschema_crosscheck.py`, `/tmp/c1/reach_probe.py`, `/tmp/c1/integer_type_probe.py`:
- registry with swapped paths → oracle `INVALID` (`'comparison.json' was expected`), hand `ACCEPT` (**D1**);
- `[1, 1.0]` / `[0, 0.0]` under shipped `uniqueItems` → oracle `INVALID`, hand `ACCEPT` (**D4**); `[1,1]`, `["a","a"]`, `[null,null]`, `[true,1]` agree;
- `byte_count: 1.0/0.0/2.0/100.0` in a fully valid `source_split.json` → oracle `VALID`, hand `REJECT` (**D2**); `1`, `0`, `1.5` agree;
- `not`: 22 payloads across the shipped `materialProjectionValue` site (validated through a `$ref` shim over `comparison.v1.$defs`) and three synthetic `not` shapes → 21 agreements, and the single disagreement is `{"type":"integer"}` vs `5.0`, which is **D2**, not a `not` bug (**H1 falsified**).

**E7 — consolidated reproduction and defect↔section map.** The consolidated script's internal section labels (`C1-D1`…`C1-D4`) were assigned before D5 was inserted with the mission's own `D#` numbering; they do **not** line up one-to-one with the memo's defect IDs. The mapping is:

| memo defect | what it is | reproduction |
| --- | --- | --- |
| **C1-D1** | `$ref` siblings inert | `/tmp/c1/consolidated.py` section `C1-D1`; `/tmp/c1/jsonschema_crosscheck.py` section 2 |
| **C1-D2** | zero-fraction float not `integer` | `/tmp/c1/integer_type_probe.py`; `/tmp/c1/consolidated.py` has no section for it |
| **C1-D3** | `validate_registry` presence-only | `/tmp/c1/consolidated.py` section `C1-D4`; `/tmp/c1/schema_inventory_probe.py` section E |
| **C1-D4** | `uniqueItems` numeric equality | `/tmp/c1/consolidated.py` section `C1-D2`; `/tmp/c1/reach_probe.py` |
| **C1-D5** | fail-closed is traversal-dependent | `/tmp/c1/consolidated.py` section `C1-D3`; `/tmp/c1/targeted_probe.py` section P5 |

`/tmp/c1/consolidated.py` re-runs its four sections as labelled `OBSERVED`/`EXPECTED` pairs and prints the surviving falsifications (`TOTAL recorded claims: 11`).

**E8 — scope and limits.** No network beyond the single read-only `pip download`/`--target` retrieval of `jsonschema` into `/tmp`; no providers or models; no real media; no mutation of any tracked file; no git mutation. Out of scope except as backstops: ranking, accounting, split and descriptor semantics. Two probe defects found and corrected during the lane are recorded in H1; all five confirmed defects are reproduced with the shipped code at the stated lines.
