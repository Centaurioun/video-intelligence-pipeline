# L07 mode-guards
BASE_SHA=187baad58939c7cfc961c31958d11f5dfd34f263
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=8

Lane scope: mode guards / fail-closed authority / synthetic non-claim / malformed-input
robustness. Read-only on repository source; every claim below is reproduced by an executed
probe.

IMPORTANT PROVENANCE NOTE: the shared worktree was concurrently modified by another lane
during this run (`src/gate1/verify.py` and `tests/gate1/unit/test_framework_verifier.py` are
dirty in `git status`). To keep every result attributable to `BASE_SHA`, all evidence below
was produced against a clean export of the base commit:

```
git archive 187baad58939c7cfc961c31958d11f5dfd34f263 src tests schemas experiments config \
  scripts requirements | tar -x -C /tmp/l07/base
cd /tmp/l07/base && PYTHONPATH=src:experiments <venv>/bin/python -m pytest tests/gate1 -q
# 269 passed   (four listed files only: 64 passed)
```
All probe harnesses live under `/tmp/l07/` (`lib.py`, `probe_verify.py`, `probe_failopen_op.py`,
`probe_canonical.py`, `probe_producer.py`, `probe_authority.py`, `probe_mode.py`,
`probe_ordering.py`, `probe_determinism.py`, `probe_network.py`, `probe_errors2.py`,
`mutation_base.py`, `plug.py`) and were run with `L07_SRC=/tmp/l07/base/src`.
No repository file was created, modified, or deleted except this memo.

## MODE_GUARD_VERIFICATION
- real_mode_refused_before_side_effects=YES
  `probe_ordering.py` installs an `sys.addaudithook` filter plus counting wrappers on
  `Path.{exists,stat,lstat,resolve,read_bytes,read_text,write_bytes,mkdir,iterdir,open}`,
  `builtins.open`, and `socket.socket`, then calls `run_synthetic(spec(mode=REAL), dest)` with a
  NON-EXISTENT destination. Result: `code=MODE_OUT_OF_SCOPE sideeffects_before_probe=0
  audit_events=[] created=False`. `probe_mode.py` additionally monkeypatches
  `importlib.import_module` to count lazy imports: rejected modes record 0 guard-side
  path/socket/import sentinels, and the destination is never created. Setting
  `GATE1_MODE=REAL MODE=REAL GATE1_EXECUTION_MODE=REAL` in the process environment changes
  nothing (no `os.environ`/`getenv` read exists anywhere in `src/gate1/**`).
- unknown_mode_refused_before_side_effects=YES
  Same sentinel program for `""`, `None`, `"synthetic"`, `"SYNTHETIC "` (trailing), `" SYNTHETIC"`
  (leading), `"SYNTHETIC\u200b"` (zero-width), `"\u0405YNTHETIC"` (Cyrillic homoglyph),
  `"SYNTHETlC"` (Latin-small-l homoglyph), `1`, `True`, `b"SYNTHETIC"`, `["SYNTHETIC"]`,
  a missing `mode` key, an object whose `__str__` returns `SYNTHETIC`, and a `dict` subclass
  whose `get("mode")` lies: all `MODE_OUT_OF_SCOPE`, 0 side effects, destination absent.
- dormant_real_route=NONE
  (a) AST import scan of all `src/gate1/*.py`: only `collections`, `dataclasses`, `enum`,
  `hashlib`, `json`, `math`, `os`, `pathlib`, `re`, `types`, `typing` + relative imports.
  (b) Literal token scan of `src/gate1/*.py` for `socket|requests|urllib|httpx|openai|anthropic|
  boto3|torch|transformers|ffmpeg|subprocess|os.system|urlopen|http://|https://` -> NO_HITS.
  (c) Importing all 14 gate1 modules leaks no `socket/ssl/http/urllib/requests/httpx/openai/
  anthropic/torch/transformers/numpy/subprocess/yaml` module. No provider SDK is installed.
  (d) `run_synthetic` refuses every provider/model/runtime/eligibility-shaped key
  (`provider_status`, `model_status`, `runtime_status`, `fixture_kind`, `gate0_sha`,
  `real_eligibility`, unknown keys) with `INVALID_SYNTHETIC_REQUEST` before any write; the
  producer's `_build_payloads` writes the constant `SYNTHETIC` only, and the independent
  verifier refuses any other persisted mode with `MODE_OUT_OF_SCOPE`.
  (e) Tampering `gate1.control._SYNTHETIC_MODE = "REAL"` in-process lets the guard accept
  `"REAL"`, but the produced `result.json` then carries `mode="REAL"` and `verify_run` refuses
  it (`MODE_OUT_OF_SCOPE`) — no verifiable real-mode run can be produced.
  (f) `REAL_PREREQUISITE_STATUS == "NOT_OBSERVED"` is a status constant, not a route.
  Residual (not a route): see D6 — the guard's *equality* is bypassable by a `str` subclass.
- evidence_class_taxonomy=ENFORCED
  `gate1.types.EvidenceClass` has exactly MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED,
  EDITORIAL_INFERENCE; `EvidenceClass("NOT_OBSERVED")` raises `ValueError`.
  `gate1.verify._EVIDENCE_CLASSES` is the same 5-set; a persisted relation with
  `evidence_class="NOT_OBSERVED"` (or `"measured"`, or `None`) is refused with
  `INVALID_EVIDENCE_CLASS`; `gate1.splits.validate_split` enforces the same closed set; and
  `schemas/gate1/source_split.v1.json` enums exactly those 5 with no `NOT_OBSERVED`.
  `NOT_OBSERVED` appears only as a *status* (capability-descriptor observation statuses,
  `AssertionStatus.NOT_OBSERVED`). Caveat: enforcement is not total — a non-string or absent
  `evidence_class` crashes (D2).

## ERROR_VOCABULARY_AUDIT
- total_codes=116 undefined_raised=[] assigned_never_raised=[]
  AST scan of `src/gate1/*.py` (calls to `_fail`/`_invalid`/`ErrorCode`/`Gate1Error` with literal
  first argument, plus every `ErrorCode.<MEMBER>` attribute reference): all 116 members are
  statically raised/referenced; 0 raised literals are outside the vocabulary.
  Runtime coverage is much thinner (`plug.py` monkeypatches `Gate1Error.__init__` and records
  `exc.code`): full `tests/gate1` exercises 66/116; the four listed test files exercise 8/116
  (`INVALID_DOMAIN_VALUE, INVALID_SYNTHETIC_SPEC, LABEL_FIREWALL_VIOLATION, MODE_OUT_OF_SCOPE,
  NON_CANONICAL_VALUE, SOURCE_SPLIT_OVERLAP, SYNTHETIC_RESOLUTION_FORBIDDEN,
  UNIT_DISPOSITION_BIJECTION`); 50/116 are never raised by the suite:
  `ARTIFACT_REGISTRY_ID_MISMATCH, ARTIFACT_STAGE_MISMATCH, ATTEMPT_HISTORY, ATTEMPT_REASON,
  COMPARISON_ARM_COUNT_MISMATCH, DUPLICATE_ARTIFACT_PATH, EMPTY_ARTIFACT_ROOTS, INVALID_ACCOUNTING,
  INVALID_ARTIFACT_CHANNEL, INVALID_ARTIFACT_ID, INVALID_ARTIFACT_KIND, INVALID_ARTIFACT_REFERENCE,
  INVALID_ARTIFACT_REGISTRY, INVALID_ARTIFACT_STAGE, INVALID_COMPARISON_ARMS, INVALID_COMPARISON_ID,
  INVALID_COMPARISON_VALUE, INVALID_CONFIG_DIGEST, INVALID_DESCRIPTOR, INVALID_DESCRIPTOR_IDENTITY,
  INVALID_DESCRIPTOR_PROJECTION, INVALID_ENVELOPE, INVALID_ENVELOPE_KIND, INVALID_IDENTIFIER,
  INVALID_LABELS, INVALID_METRIC_RULES, INVALID_METRIC_VALUE, INVALID_OBSERVATION_STATUS,
  INVALID_PINNED_CONTROLS, INVALID_PROVIDER_STATUS, INVALID_RANKING_ARTIFACT, INVALID_RANKING_INPUT,
  INVALID_REGISTRY, INVALID_SEALED_ARTIFACT_BYTES, INVALID_SEALED_ARTIFACT_DIGEST,
  INVALID_SEALED_RANKING_REFERENCE, INVALID_SOURCE_RECORD, INVALID_STAGE_STATUS,
  INVALID_SYNTHETIC_REQUEST, INVALID_TREATMENT_VALUES, MEASURED_UNIT, MISSING_ENVELOPE_FIELD,
  MISSING_METRIC, PINNED_CONTROL_MISMATCH, SEALED_ARTIFACT_BYTES_MISSING,
  SEALED_ARTIFACT_DIGEST_MISMATCH, TREATMENT_FIELD_ALSO_PINNED, TREATMENT_VALUES_MISMATCH,
  UNIT_DISPOSITION, UNSUPPORTED_RUN_SHAPE`.
  Several of these are demonstrably reachable via probes (`INVALID_SYNTHETIC_REQUEST`,
  `INVALID_IDENTIFIER`, `INVALID_METRIC_RULES`, `INVALID_EXECUTION_STATUS`, `INVALID_RANKING_INPUT`,
  `INVALID_EVIDENCE_CLASS`, `INVALID_SOURCE_RECORD`, `FROZEN_POPULATION`,
  `UNSUPPORTED_SCHEMA_VERSION`, `NON_CANONICAL_ARTIFACT_BYTES`), so "reachable" is established
  statically + by adversarial probe, not by the suite.
- gate1error_code_is_typed=YES
  `Gate1Error.__init__` does `self.code = ErrorCode(code)`; verified at runtime:
  `type(exc.code).__name__ == "ErrorCode"`, `isinstance(exc.code, ErrorCode)` is True,
  `exc.code == "NON_CANONICAL_VALUE"` is True, `exc.code.value` is the machine token, and
  `exc.detail` is a separate `str`. Distinct real codes observed across probes:
  `MODE_OUT_OF_SCOPE, INVALID_SYNTHETIC_REQUEST, INVALID_SYNTHETIC_SPEC, INVALID_METRIC_RULES,
  INVALID_EXECUTION_STATUS, INVALID_RANKING_INPUT, INVALID_EVIDENCE_CLASS, INVALID_IDENTIFIER,
  INVALID_SOURCE_RECORD, INVALID_SPLIT_MEMBERSHIP, INVALID_ARTIFACT_PAYLOAD,
  INVALID_COMPARISON_SPEC, INVALID_STAGE_STATUS, NON_CANONICAL_VALUE, NON_CANONICAL_ARTIFACT_BYTES,
  ARTIFACT_CLOSURE, ARTIFACT_DIGEST_MISMATCH, UNSUPPORTED_SCHEMA_VERSION, FROZEN_POPULATION,
  FROZEN_DENOMINATOR_MISMATCH, RECOMPUTATION_MISMATCH, DUPLICATE_RANKING_ROW,
  LABEL_FIREWALL_VIOLATION, SYNTHETIC_RESOLUTION_FORBIDDEN, SYNTHETIC_NONCLAIM_VIOLATION` — so
  callers do surface the real code, not a constant `INVALID_DOMAIN_VALUE`.
  Nuance (see FALSIFIED_HYPOTHESES F11): an out-of-vocabulary code is rejected by a bare
  `ValueError`, not by a typed Gate1 error, so a typo'd code escapes `except Gate1Error`.

## MALFORMED_INPUT_ROBUSTNESS
- typed_error_rate=103/150 (68.7%)
  Corpus of 150 adversarial inputs that must be refused, all executed against base:
  tampered-but-self-consistent run roots fed to `verify_run` (73), canonical/JSONL helper
  attacks (31), malformed `run_synthetic` requests and destinations (23), the fail-open matrix
  (6), and authority/closure/deep-nesting cases (17). Observed: 103 typed `Gate1Error`,
  30 uncaught non-Gate1 exceptions, 17 silent acceptances.
- crashes=<list> (30 cases, by family)
  - `TypeError` (8): `evidence_class=["MEASURED"]` / `{"k":...}` (unhashable set membership,
    verify.py:98); `unit_dispositions[*].attempts=["x"]` (verify.py:231); `leakage_groups=5`
    (verify.py:191); `ranking_inputs[*].scores=["a"]` (verify.py:253); `ranking_inputs` row = `3`
    (verify.py:248); `ranked_outputs[*].ranking=5` (verify.py:265); `threshold=None` in
    `run_synthetic` (control.py:152).
  - `KeyError` (7): `evidence_class` key absent (verify.py:197); `attempts=[{}]` missing
    `attempt_id` (verify.py:231); `split.members[0]` missing `occurrence_id` (verify.py:187);
    `byte_identity={}` missing `digest_algorithm` (verify.py:190); `ranking_inputs[*]` missing
    `scores` (verify.py:251); `threshold` absent (verify.py:293); `comparison` absent
    (verify.py:294).
  - `ValueError` (5): `attempts[*].execution_status="BOGUS"` (verify.py:232);
    `scores[c]="not-a-number"` (verify.py:253); `threshold="abc"` (verify.py:293);
    `labels={"u1":"x"}` (control.py:156); `scores` non-numeric (control.py:85).
  - `AttributeError` (2): `source_split.members=["x"]` (verify.py:185 `member.get`);
    `labels=["u1","u2"]` in `run_synthetic` (control.py:156 `.items`).
  - `RecursionError` (7): deep nesting in `canonical_json_loads`/`canonical_json_bytes`
    (`"["*1500` already recurses, 3000 and 60000 confirmed; verify.py `_walk` likewise);
    `raw_result_deep_nesting_200k` additionally emits
    `RecursionError: Stack overflow (used 16352 kB) while decoding a JSON array from a unicode string`.
  - `NotADirectoryError` (1): `run_synthetic(spec, <existing regular file>)` (artifacts.py:243
    `destination.iterdir()`).
  13 of the 17 silent acceptances are fail-open behavior (D1/D3, plus producer type-coercion);
  4 are the D6 guard bypass.

## FALSIFIED_HYPOTHESES
- F1 Real/dormant route via `mode`: falsified for every tested value (REAL, FUTURE, "", None,
  `synthetic`, padded, zero-width, two homoglyphs, int, bool, bytes, list, str-like object,
  dict-like mapping, missing key). All refuse with `MODE_OUT_OF_SCOPE`, 0 side effects, no output
  root. `Mode = Literal["SYNTHETIC"]` and `REAL_PREREQUISITE_STATUS = "NOT_OBSERVED"`.
- F2 Environment/config influence: falsified. `GATE1_MODE`/`MODE`/`GATE1_EXECUTION_MODE=REAL` have
  no effect; `src/gate1/**` reads no environment variable; `config/` contains only
  `gate0/default.json` (sampling/window/threshold settings) with no gate/mode key.
- F3 Module-constant tampering (`control._SYNTHETIC_MODE = "REAL"`): falsified as a route — the
  guard accepts "REAL" but the persisted mode then fails independent verification
  (`MODE_OUT_OF_SCOPE`). Residual side effect: the output root is created before the verifier
  refuses (in-process tampering only, not reachable from persisted input).
- F4 Provider/model/ffmpeg/network presence: falsified by AST scan, literal scan (NO_HITS),
  runtime `sys.modules` check after importing all gate1 modules (no leak), and environment
  inspection (no provider SDK installed; only numpy/Pillow). No `tests/gate1` file performs
  network I/O; the single `https://` token is the JSON-Schema `$schema` identifier in
  `test_comparison.py`.
- F5 `NOT_OBSERVED` as an evidence class: falsified — refused with `INVALID_EVIDENCE_CLASS`
  (verifier), `ValueError` (type), and the same closed set in `splits.py` and the schemas.
- F6 Synthetic resolution (`provider_status`/`model_status`/`runtime_status`/`fixture_kind`/
  eligibility/`gate0_sha`) through the public entrypoint: falsified — `INVALID_SYNTHETIC_REQUEST`
  before any write; `validate_descriptor(runtime_status="OBSERVED")` ->
  `SYNTHETIC_RESOLUTION_FORBIDDEN` on the direct descriptor path.
- F7 Canonical JSON attacks: falsified — set/object/bytes/tuple/non-string-key/NaN/±Infinity/
  lone-surrogate values, empty and invalid-UTF-8 bytes, non-canonical spacing, trailing newline,
  leading zero, duplicate keys, `NaN`/`Infinity` constants, BOM, and lone-surrogate escapes are
  all refused with `NON_CANONICAL_VALUE`. (Deep nesting is the exception — see D5.)
- F8 Run-root closure: falsified as a bypass — stray file, stray directory, symlink, missing
  file, non-directory root, and payload tamper without manifest repair all yield typed
  `ARTIFACT_CLOSURE` / `ARTIFACT_DIGEST_MISMATCH`.
- F9 Determinism: falsified as a risk — two full round trips produce byte-identical bytes for all
  14 artifacts, an identical manifest, an identical recomputed report, an identical on-disk tree,
  and identical root digest `c7789011ea90a7898052648e3fb7592c7fe77ab49cf414a45a29268150a93969`.
  Re-verification of the same root twice is idempotent.
- F10 Verifier trusts emitted claims: falsified for metric/outcome/ranking/digest/conclusion —
  `verify.py` imports no producer module (`ranking`, `evaluation`, `synthetic`, `control` absent
  from its import set) and rejects each tampering class with `RECOMPUTATION_MISMATCH`.
  Caveat recorded: it reuses `accounting.account_units` for the denominator (shared
  implementation, not producer output), and its metric formula is not discriminated by tests (T3).
- F11 Unknown `Gate1Error` code produces a typed refusal: PARTLY falsified — the code is rejected,
  but by a bare `ValueError("Unknown Gate 1 error code: ...")`, which no `except Gate1Error`
  handler catches. Recorded as a nuance in ERROR_VOCABULARY_AUDIT rather than a counted defect
  because the required "rejects an unknown code" behavior holds and the constructor is documented
  as a programming-error check.
- F12 `assert SourceRelation is not None` / `assert not (tmp_path/"out").exists()` style claims:
  falsified as evidence — see TEST_EFFICACY_FINDINGS.

## CONFIRMED_DEFECTS
### L07-D1 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:295
- INVARIANT_AT_RISK: the verifier must independently enforce the closed preregistered decision
  rule; a malformed/unknown `comparison` operator must be a typed refusal, never silently
  reinterpreted.
- REPRODUCTION:
  ```
  L07_SRC=/tmp/l07/base/src /tmp/l07/../<venv>/bin/python - <<'PY'
  import sys; sys.path.insert(0, "/tmp/l07")
  from lib import *                       # builds a valid run in /tmp/l07/fo
  # set inputs.comparison = "!=" (or ""), report.comparison = same, report.outcome = "FAIL",
  # report.conclusion = "the preregistered decision rule was not met", result.outcome = "FAIL"
  PY
  ```
  (`/tmp/l07/probe_failopen_op.py`, cases `comparison_not_equal_operator`,
  `comparison_empty_operator`, `threshold_bool_true`, `metric_name_int`.)
- OBSERVED: all four tampered roots verify successfully (`silent`, `None`).
  `_recompute_outcome` line 295 is `met = metric >= threshold if comparison == ">=" else metric <= threshold`,
  so `"!="`, `""`, `1`, `None` are all evaluated as `<=`; `float(inputs["threshold"])` (line 293)
  and `report.get("threshold") == float(...)` (line 350) accept `True`/`"0.5"`; the metric name is
  compared by equality only, so an integer `metric_name` passes.
- EXPECTED: a typed refusal (`INVALID_METRIC_RULES` / `INVALID_COMPARISON_VALUE`) for any operator
  or threshold type outside `{">=", "<="}` and `{int, float}` (bool excluded), and a non-string
  `metric_name` refused even when the report mirrors it.
- SUGGESTED_BOUNDED_FIX: in `_recompute_outcome`, before comparing:
  `if inputs.get("comparison") not in (">=", "<="): _fail("INVALID_COMPARISON_VALUE", ...)`, and
  `if isinstance(t, bool) or not isinstance(t, (int, float)): _fail("INVALID_METRIC_RULES", "threshold")`;
  in `verify_run` require `type(inputs.get("metric_name")) is str and inputs["metric_name"].strip()`.

### L07-D2 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:94-99, 179-202
- INVARIANT_AT_RISK: fail-closed verification — any malformed persisted evidence class must
  produce a typed `Gate1Error`, not an interpreter exception.
- REPRODUCTION: `/tmp/l07/probe_verify.py` cases `evidence_list`, `evidence_dict`,
  `evidence_missing_key` (base run log `/tmp/l07/probe_verify_base.out`).
- OBSERVED:
  `evidence_class=["MEASURED"]` -> `TypeError: cannot use 'list' as a set element (unhashable type: 'list')`;
  `evidence_class={"k":"MEASURED"}` -> `TypeError: ...'dict'...`;
  relation without the `evidence_class` key -> `KeyError: 'evidence_class'` at verify.py:197.
- EXPECTED: `INVALID_EVIDENCE_CLASS` for every non-member value, and a typed
  `INVALID_SOURCE_RELATION`/`INVALID_EVIDENCE_CLASS` for a relation that omits the key.
- SUGGESTED_BOUNDED_FIX: `value = item.get("evidence_class")`; `if not isinstance(value, str) or
  value not in _EVIDENCE_CLASSES: _fail("INVALID_EVIDENCE_CLASS", ...)`; in `_verify_split`,
  require the key with `raw.get("evidence_class")` and a typed failure.

### L07-D3 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:114-127
- INVARIANT_AT_RISK: "synthetic values may NOT substantiate real / provider / superiority /
  winner / promotion claims" — the verifier is the last guard for that non-claim contract.
- REPRODUCTION: `/tmp/l07/probe_verify.py` cases `res_nonclaim_weak_literal`,
  `res_claim_value_realperf`, `claim_comparison_id`, `claim_protocol_id_env`,
  `claim_descriptor_capid`; `/tmp/l07/probe_producer.py` cases `claim_comparison_id`,
  `claim_protocol_id`, `claim_metric_name`, `claim_label_version`.
- OBSERVED (all silent successes):
  (a) `result.json.synthetic_nonclaim = "x"` passes the presence check;
  (b) `synthetic_nonclaim = "real performance observed; provider result recorded"` passes because
  the term lists use underscore forms (`real_performance`, `provider_result`) while the value scan
  only uses `winner|promoted|promotion|superior`;
  (c) `run_synthetic(comparison_id="superiority-of-arm-a")`, `protocol_id="winner-protocol"`,
  `metric_name="real_performance"`, `label_version="winner-labels-v1"`, and
  `capability_id="promoted-winner"` all produce run roots that `verify_run` accepts, because only
  `result.json` is scanned.
- EXPECTED: `SYNTHETIC_NONCLAIM_VIOLATION` for claim language anywhere in the persisted run, and a
  nonclaim field pinned to the canonical non-claim string (or its digest).
- SUGGESTED_BOUNDED_FIX: require `result["synthetic_nonclaim"] == <canonical constant>` (or a
  declared digest); normalize claim matching by stripping `_`/`-`/whitespace before comparison and
  add `real performance`, `provider result`, `outperforms`, `best arm` terms; run the claim scan
  over every payload returned by `load_closed_run`, not just `result.json`.

### L07-D4 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:219-239, 242-254, 179-202
- INVARIANT_AT_RISK: fail-closed verification of a hostile-but-self-consistent run root — every
  malformed row must be a typed refusal.
- REPRODUCTION: `/tmp/l07/probe_verify.py` cases `disp_attempts_string`, `disp_attempt_missing_id`,
  `disp_bad_exec_status`, `split_member_missing_occ`, `split_member_not_mapping`,
  `split_byte_identity_empty`, `split_leakage_groups_int`, `rank_missing_scores`,
  `rank_scores_list`, `rank_scores_nonnumeric`, `rank_row_int`, `ranked_ranking_int`,
  `inputs_threshold_str_bad`, `inputs_threshold_missing`, `inputs_comparison_missing`.
- OBSERVED: 15 uncaught `KeyError`/`TypeError`/`ValueError`/`AttributeError` escapes (full list in
  MALFORMED_INPUT_ROBUSTNESS). `_disposition_rows` only guards the `Disposition(...)` lookup
  (verify.py:227-229), not `attempt[...]` access or `ExecutionStatus(...)`; `_verify_split` and
  `_recompute_ranking` index payload fields directly.
- EXPECTED: `INVALID_ARTIFACT_PAYLOAD` (or the specific named code) for every malformed row.
- SUGGESTED_BOUNDED_FIX: validate each row with `isinstance` checks and a keys allowlist before
  indexing (mirror `_UNIT_DISPOSITION_KEYS`-style closed shapes), and wrap the row-parsing helpers
  so that `KeyError/TypeError/ValueError/AttributeError` become `_fail("INVALID_ARTIFACT_PAYLOAD", ...)`.
  Note: a concurrent lane is already implementing exactly this repair in the dirty worktree
  (`_UNIT_DISPOSITION_KEYS`, `_ATTEMPT_KEYS`, `_unit_members` in the uncommitted `verify.py`).

### L07-D5 | SEVERITY=IMPORTANT | FILE=src/gate1/canonical.py:55-70 (and :14-31, verify.py:74-91)
- INVARIANT_AT_RISK: canonical decoding/validation is the fail-closed boundary for every persisted
  artifact; a resource-shaped malformed input must not escape as an interpreter error.
- REPRODUCTION: `/tmp/l07/probe_authority.py` cases `loads_depth_1500`, `bytes_depth_1500`,
  `loads_depth_3000`, `bytes_depth_3000`; `/tmp/l07/probe_verify.py` case
  `raw_result_deep_nesting_200k`; `/tmp/l07/probe_canonical.py` case `canon_loads_deep_60k`.
- OBSERVED: `"["*1500 + "]"*1500` -> `RecursionError: maximum recursion depth exceeded` from
  `canonical_json_loads`; the encode side (`recursive validate`) recurses identically; at 200 000
  depth the decoder raises `RecursionError: Stack overflow (used 16352 kB) while decoding a JSON
  array from a unicode string`. Depth 900 still succeeds.
- EXPECTED: `NON_CANONICAL_VALUE` for any nesting depth beyond a declared bound.
- SUGGESTED_BOUNDED_FIX: enforce a maximum depth (e.g. 64) iteratively before `json.loads`/
  `json.dumps` using a byte-level bracket counter, and additionally catch `RecursionError` in
  `canonical_json_loads`/`canonical_json_bytes` and re-raise as `NON_CANONICAL_VALUE`; make
  `verify._walk`/`_walk_keys` depth-bounded or iterative.

### L07-D6 | SEVERITY=MINOR | FILE=src/gate1/control.py:53-63
- INVARIANT_AT_RISK: "execution mode accepts EXACTLY `SYNTHETIC`" (the lane's primary binding
  contract). The guard's equality is not value-authoritative.
- REPRODUCTION: `/tmp/l07/probe_authority.py` cases `guard_BothLying_accepted`,
  `run_synthetic_BothLying`, `guard_NeLying_accepted`, `run_synthetic_NeLying`.
  ```
  class L(str):
      def __ne__(self, other): return False
  run_synthetic({**spec, "mode": L("REAL")}, dest)   # succeeds, writes dest
  ```
- OBSERVED: `require_synthetic_mode` passes and `run_synthetic` completes a full round trip
  (destination created, 91 counted path operations, 48 audit events) although the mode value's
  string buffer is `"REAL"`. A subclass overriding only `__eq__` is still refused (inherited
  `str.__ne__`), so `__ne__` (or `__eq__`+`__ne__`) is the required ingredient.
- EXPECTED: refusal (`MODE_OUT_OF_SCOPE`) for any object that is not exactly the built-in `str`
  `"SYNTHETIC"`.
- SUGGESTED_BOUNDED_FIX: `if type(raw_mode) is not str or raw_mode != _SYNTHETIC_MODE:` (or
  `str.__ne__(raw_mode, _SYNTHETIC_MODE)`), plus the same exact-type check on `spec.get("mode")`
  in `run_synthetic`.
- SCOPE: **no dormant real route results.** The persisted mode is the `SYNTHETIC` constant, the
  artifacts are synthetic, and the verifier independently refuses any non-SYNTHETIC persisted mode.
  There is no in-repo caller that can feed a `str` subclass into the guard (only tests call it).

### L07-D7 | SEVERITY=MINOR | FILE=src/gate1/control.py:85, 152-156; src/gate1/artifacts.py:243
- INVARIANT_AT_RISK: malformed synthetic requests must fail with the typed
  `INVALID_SYNTHETIC_REQUEST`/`INVALID_ARTIFACT_PAYLOAD`, not raw interpreter errors.
- REPRODUCTION: `/tmp/l07/probe_producer.py` cases `scores_non_numeric`, `labels_non_numeric`,
  `labels_list`, `threshold_none`, `dest_existing_file`.
- OBSERVED: `float(score)` -> `ValueError`; `labels.items()` on a list -> `AttributeError`;
  `float(threshold=None)` -> `TypeError`; destination pointing at an existing regular file ->
  `NotADirectoryError` from `destination.iterdir()`. Additionally `float()` coercion lets
  `threshold="0.5"` and `threshold=True` through (type-unsound acceptance, bypassing the
  `MetricRules` bool guard), and `labels=None` would raise `AttributeError`.
- EXPECTED: a typed Gate1 error in every case (and rejection of non-numeric threshold types).
- SUGGESTED_BOUNDED_FIX: validate scores/labels/threshold/query_ids/arm_ids with explicit
  `isinstance` checks before coercion, and check `destination.exists() and not destination.is_dir()`
  in `write_run`.

### L07-D8 | SEVERITY=MINOR | FILE=src/gate1/canonical.py:73-78, 81-88
- INVARIANT_AT_RISK: the canonical JSONL codec must be closed and round-trip consistent.
- REPRODUCTION: `/tmp/l07/probe_canonical.py` cases `canon_jsonl_string_iterated`,
  `canon_jsonl_empty_ok`, `canon_parse_jsonl_empty`.
- OBSERVED: `canonical_jsonl_bytes("ab")` -> `b'"a"\n"b"\n'` (a bare `str` is silently iterated as
  rows); `canonical_jsonl_bytes(())` -> `b""`, but `parse_canonical_jsonl(b"")` raises
  `NON_CANONICAL_VALUE` — the encoder produces bytes its own decoder refuses.
- EXPECTED: `NON_CANONICAL_VALUE` for a `str`/bytes row sequence, and one agreed empty-rows
  contract on both sides.
- SUGGESTED_BOUNDED_FIX: reject `isinstance(rows, (str, bytes))`; either make
  `parse_canonical_jsonl(b"")` return `[]` or make the encoder refuse an empty sequence.

## TEST_EFFICACY_FINDINGS
Base suite: `tests/gate1` 269 passed; the four listed files 64 passed. Mutation study
(`/tmp/l07/mutation_base.py`) removes one guard/validator at a time from a pristine base copy and
re-runs; results are per-mutation "detected by listed files? / detected by full suite?".

- T1 (IMPORTANT, vacuous coverage of the non-claim contract): emptying the verifier's claim-term
  tuples (M4) and deleting the `synthetic_nonclaim` presence check (M6) leave the ENTIRE
  `tests/gate1` suite green (269 passed). The synthetic non-claim enforcement is untested, which is
  why L07-D3 survived.
- T2 (IMPORTANT, metric recomputation not discriminated): replacing `sum(values)/len(values)` with
  `max(values)` (M7) or `min(values)` (M7b) leaves all 269 tests green. Every fixture uses
  equal-valued labels (`{"u1":0.9,"u2":0.9}`, `{"u1":0.1,"u2":0.1}`, or a single unit), so
  `mean == max == min`; the verifier's "independent" metric formula is effectively untested.
  `test_synthetic_roundtrip.py:59-60` asserts `metric_value == 0.9/0.1`, which any of the three
  formulas satisfies.
- T3: deleting the verifier's `_verify_descriptors` call (M11) is also undetected by all 269 tests.
- T4: `_verify_evidence_classes` (M2), the ranking recomputation (M5), payload-version check (M9),
  `_verify_split` (M10), envelope validation (M12), envelope digest recomputation (M13), and the
  label firewall (M14) are each detected ONLY by `tests/gate1/unit/test_framework_verifier.py`,
  never by the four listed files — the listed set is not sufficient to protect the verifier.
- T5 (vacuous assertion): `tests/gate1/unit/test_control.py:84-89`
  (`test_real_mode_rejected_before_input_open_and_output_creation`) asserts
  `not (tmp_path / "out").exists()` for a path that is never passed to any function; the body is a
  duplicate of `test_non_synthetic_mode_has_no_side_effect`.
- T6 (sentinels cannot prove ordering): `tests/gate1/unit/test_control.py:21-54` `guard_audit`
  installs path/socket/import sentinels and then calls only
  `require_synthetic_mode(raw_mode)` — a pure string predicate with no path, input, model, or
  destination parameter. `events == "[]"` and `sentinels == 0` therefore cannot fail for ANY
  implementation of that function; the assertions are tautological for the "no input opened / no
  output created" claim. The only genuine ordering evidence in the suite is
  `test_synthetic_roundtrip.py:87-93` (destination absent after refusal) plus
  `test_real_or_unknown_mode_with_any_gate0_sha_is_rejected_before_path_access`, which at least
  passes a destination. The strongest ordering evidence in this lane is external:
  `/tmp/l07/probe_ordering.py` (0 side effects, 0 audit events, destination absent).
- T7 (regex vocabulary check is partial): `tests/gate1/unit/test_error_codes.py:44` matches only
  `(?:_fail|_invalid)\("([A-Z][A-Z0-9_]+)"`, so it misses `control.py:228 _invalid(f"...")`, misses
  lowercase-detail `_invalid` calls, ignores `ErrorCode(code)` indirection, and cannot detect
  assigned-but-never-raised members. The AST audit in this lane is the stronger check.
- T8 (tautology): `tests/gate1/unit/test_error_codes.py:84 assert SourceRelation is not None` is
  always true for an imported symbol; `tests/gate1/unit/test_control.py:139` asserts a module
  constant equals its own literal.
- T9: `tests/gate1/integration/test_synthetic_roundtrip.py:43-46` scans the verifier-CONSTRUCTED
  report for `winner|promot|superior|real_`; the report is built by the verifier itself, so the
  assertion cannot exercise the claim scanner on persisted artifacts (M4 confirms).
- T10: `tests/gate1/unit/test_canonical.py:39-40` pins `EvidenceClass("NOT_OBSERVED") -> ValueError`
  (correct type taxonomy) but no listed test exercises `verify_run`'s evidence-class rejection
  (M2 confirms).
- T11 (runtime vocabulary coverage): the listed files exercise 8/116 error codes and the full
  suite 66/116; 50 codes are never raised by any test. Several are reachable (proved by probes),
  so the untested remainder is a coverage risk, not a reachability failure.

## EVIDENCE
Environment: `.venv-gate1/bin/python` (Python 3.14, pytest 8.3.3, numpy, Pillow); no provider SDK
installed. All commands run with `PYTHONPATH=src:experiments` from the base export
`/tmp/l07/base` (`L07_SRC=/tmp/l07/base/src` for in-process probes).

1. `git rev-parse HEAD` -> `187baad58939c7cfc961c31958d11f5dfd34f263`; base tree exported with
   `git archive <BASE_SHA>` to `/tmp/l07/base` to avoid the concurrent lane's dirty files.
2. Baseline: `pytest tests/gate1 -q` -> `269 passed`; the four listed files -> `64 passed`.
3. Ordering/sentinels: `probe_mode.py`, `probe_ordering.py` ->
   `ORDER REAL code=MODE_OUT_OF_SCOPE sideeffects_before_probe=0 audit_events=[] created=False`
   for REAL, "", None, "synthetic", and `"\u200bSYNTHETIC"`.
4. Guard bypass: `probe_authority.py` -> `guard_BothLying_accepted silent`, `run_synthetic_BothLying
   silent` (destination created), while `guard_EqOnly_accepted typed MODE_OUT_OF_SCOPE`.
5. Malformed roots: `probe_verify.py` (73 cases) -> 47 typed, 20 crashes, 6 silent; the three
   evidence-class and 15 row-parsing crashes listed above.
6. Fail-open decision rule: `probe_failopen_op.py` -> `comparison_not_equal_operator silent`,
   `comparison_empty_operator silent`, `threshold_bool_true silent`, `metric_name_int silent`,
   `nonclaim_says_real_performance silent`; `threshold_string_numeric typed RECOMPUTATION_MISMATCH`.
7. Canonical attacks: `probe_canonical.py` -> 24/31 malformed encodings typed `NON_CANONICAL_VALUE`;
   deep nesting RecursionError; `canon_jsonl_string_iterated -> b'"a"\n"b"\n'`;
   `canon_jsonl_empty_ok -> b''` vs `canon_parse_jsonl_empty typed`.
8. Producer attacks: `probe_producer.py` -> claim ids/versions accepted and verified; provider/
   model/runtime/eligibility keys typed `INVALID_SYNTHETIC_REQUEST`; 5 malformed requests crash.
9. Authority/closure: `probe_authority.py` -> stray file/dir/symlink/missing/non-dir ->
   `ARTIFACT_CLOSURE`; byte tamper -> `ARTIFACT_DIGEST_MISMATCH`; constant tamper -> verifier
   `MODE_OUT_OF_SCOPE`.
10. Determinism/independence: `probe_determinism.py` -> `BYTE_DIFFS []`, `DISK_EQUAL True`,
    `ROOT_DIGEST_A == ROOT_DIGEST_B == c7789011ea90a7898052648e3fb7592c7fe77ab49cf414a45a29268150a93969`,
    `VERIFY_TOUCHES_PRODUCER []`, `VERIFY_IDEMPOTENT True`.
11. Error vocabulary: `probe_errors2.py` (AST) -> `TOTAL 116 undefined_raised [] assigned_never_referenced []`;
    `plug.py` runtime instrumentation -> `EXERCISED_FULL 66`, `EXERCISED_LISTED 8`,
    `NEVER_EXERCISED_FULL 50`.
12. Absence: `grep -rn "socket|requests|urllib|httpx|openai|anthropic|boto3|torch|transformers|
    ffmpeg|subprocess|os.system|urlopen|http://|https://" src/gate1/*.py` -> NO_HITS; runtime
    `sys.modules` leak check -> `LEAKED []`.
13. Test efficacy: `mutation_base.py` over a pristine base copy (M0 269 passed, then one patch per
    mutation, `__pycache__` cleared and pristine files restored each iteration):
    M1 guard neutralized -> 38 failed (listed+full); M2 -> listed 0, full 1
    (`test_framework_verifier.py`); M3 -> listed 1 (`test_canonical.py`); M4 -> 0/0;
    M5 -> 0/1; M6 -> 0/0; M7 -> 0/0; M7b -> 0/0; M9 -> 0/1; M10 -> 0/1; M11 -> 0/0;
    M12 -> 0/1; M13 -> 0/1; M14 -> 0/1.
14. Adversarial corpus aggregate (`results_base.jsonl`, 180 executed cases): 150 expected-reject
    cases -> 103 typed (68.7%), 17 silent, 30 uncaught exceptions; crash families
    `TypeError 8, KeyError 7, ValueError 5, AttributeError 2, RecursionError 7,
    NotADirectoryError 1`.
