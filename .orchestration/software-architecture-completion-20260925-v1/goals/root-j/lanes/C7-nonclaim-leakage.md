# C7 nonclaim-leakage
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=8
## CLAIM_CHANNEL_MATRIX

Method: `run_synthetic(...)` is the producer path ("spec channel"); for artifacts the producer
cannot set, a genuine `run_synthetic` output was loaded with `load_closed_run`, one field was
mutated, re-serialized with the public `write_run` (which recomputes every artifact/manifest
digest), and re-verified with `verify_run` ("forged-run channel"). Two claim texts were used:
`A = winner-superiority-promotion` (the verifier's own denylist words) and
`B = provider_result=real_performance_measured_and_validated` (real/provider prose that carries
no denylisted word). Claim text for the real-state rows is the concrete real value shown.

| channel | claim text | result | typed code |
| spec `comparison_id` (→ comparison.json, evaluation_envelope.json) | A / B | ACCEPTED | — |
| spec `protocol_id` (→ evaluation_envelope.json) | A / B | ACCEPTED | — |
| spec `metric_name` | A / B | REFUSED | `INVALID_ARTIFACT_PAYLOAD` (shipped `evaluation_inputs.v1.json` pins `metric_name` to `enum:["mean_label"]`) |
| spec `label_version` (→ frozen_evaluation_inputs.json, evaluation_report.json) | A / B | ACCEPTED | — |
| spec `arm_ids[0]` (→ comparison arm_ids, `capability_id:"cap-"+arm`, envelope arm_id, ranking/ranked rows, arm_outputs) | A / B | ACCEPTED | — |
| spec `query_ids[0]` (→ ranking_inputs/ranked_outputs query_id) | A / B | ACCEPTED | — |
| spec `candidate_ids[0]` (→ candidate_outputs, ranking_inputs scores keys, ranked_outputs ranking) | A / B | ACCEPTED | — |
| spec `labels` **key** (= evaluation unit id → frozen_population quality_unit_ids, unit_dispositions unit_id/attempt_id, labels key) | A / B | ACCEPTED | — |
| spec `labels` **value** (text) | `"real performance"` | NEITHER | untyped `ValueError: could not convert string to float` (not a `Gate1Error`) |
| forged `result.json.synthetic_nonclaim` | A | REFUSED | `SYNTHETIC_NONCLAIM_VIOLATION` |
| forged `result.json.synthetic_nonclaim` | `"real performance of a real provider was measured"` | ACCEPTED | — |
| forged `result.json.synthetic_nonclaim` | `"provider_result: gpt-4o achieved 0.94 on the real benchmark"` | ACCEPTED | — |
| forged `result.json` added key named `real_performance_provider_result` | A / B | REFUSED | `SYNTHETIC_NONCLAIM_VIOLATION` (key-term scan) |
| forged `result.json.mode` = `REAL`/`PRODUCTION`/`synthetic`/`"SYNTHETIC "` | — | REFUSED | `MODE_OUT_OF_SCOPE` |
| forged `evaluation_envelope.json.run_id` | A / B | ACCEPTED | — |
| forged `evaluation_envelope.json.attempt_id` | A / B | ACCEPTED | — |
| forged `evaluation_report.json.metric_name` only (inputs unchanged) | A / B | REFUSED | `RECOMPUTATION_MISMATCH` |
| forged `comparison.json` `pinned_controls` **key** = A / B | A / B | REFUSED | `INVALID_ARTIFACT_PAYLOAD` (`propertyNames` enum) |
| forged descriptor `capability_id` | A / B | ACCEPTED | — |
| forged descriptor `capability_revision` | A / B | ACCEPTED | — |
| forged descriptor `operation` (e.g. `gemini.generateContent`) | A / B | ACCEPTED | — |
| forged descriptor `requested_model` | A / B | ACCEPTED | — |
| forged descriptor `input_mode` | A / B | ACCEPTED | — |
| forged descriptor `provenance_refs[0] = {"artifact_id": <claim>}` | A / B | ACCEPTED | — |
| forged descriptor `resolved_model` with `fixture_kind=SYNTHETIC` | `gpt-4o-2024-11-20` | ACCEPTED | — |
| forged descriptor `provider_family` with `fixture_kind=SYNTHETIC` | `OpenAI` | ACCEPTED | — |
| forged descriptor `backend`/`runtime`/`api_revision`/`timing_semantics` with `fixture_kind=SYNTHETIC` | `cuda`/`python3.14`/`2025-01-01`/`ms measured wall clock` | ACCEPTED | — |
| forged descriptor `*_status="OBSERVED"` with `fixture_kind=SYNTHETIC` | `OBSERVED` | REFUSED | `SYNTHETIC_RESOLUTION_FORBIDDEN` |
| forged descriptor `fixture_kind="OBSERVED"` + all `*_status="OBSERVED"` + `resolved_model` + `provider_family` | `OBSERVED`/`OpenAI`/`gpt-4o-2024-11-20` | ACCEPTED | — |
| forged `source_split.json` member `custody` | `VERIFIED` | ACCEPTED | — |
| forged `source_split.json` member `canonicality` | `CANONICAL` | ACCEPTED | — |
| forged `source_split.json` member `byte_identity` | `{"SHA-256","a"*64,1048576}` | ACCEPTED | — |
| forged `source_split.json` member `occurrence_id` / `revision_id` | A / B | ACCEPTED | — |
| forged `source_split.json` relation `review_rule` (on a `DISJOINT` relation) | A / B | ACCEPTED | — |
| forged `source_split.json` relation `declaration.review_rule` | A / B | ACCEPTED | — |
| forged `source_split.json` relation `relation_class` = A + matching `declaration` (same-split pair) | A / B | ACCEPTED | — |
| forged `source_split.json` relation `evidence_class` | A, B, `NOT_OBSERVED`, `OBSERVED`, `UNKNOWN`, `measured`, `"MEASURED "`, `1`, `None`, `True` | REFUSED | `INVALID_EVIDENCE_CLASS` |
| forged `source_split.json` relation `evidence_class` = list/dict (unhashable) | `["winner-superiority-promotion"]`, `{"winner":"promotion"}` | REFUSED (untyped) | raw `TypeError: unhashable type: 'list'` (not a `Gate1Error`) |
| extra artifact path `winner-superiority-promotion.json` | A | REFUSED | `ARTIFACT_CLOSURE` |
| added claim key on each of the 13 declared artifacts | `real_performance_provider_result` | REFUSED | `INVALID_ARTIFACT_PAYLOAD` (all 13); `result.json` → `SYNTHETIC_NONCLAIM_VIOLATION` |
| added key on `artifact_manifest.json` and on a manifest `entries[]` record | A / B | REFUSED | `INVALID_ARTIFACT_PAYLOAD` |
| descriptor `operation` = unknown treatment axis / `comparison.json` treatment field claim | A / B | REFUSED | `INVALID_SYNTHETIC_SPEC` / `TREATMENT_FIELD_FORBIDDEN` |

**Channel tally (distinct channels): 28 ACCEPTED — 21 free-text claim channels + 7 real-state
assertion channels.** Refused: metric_name, result.json mode, result.json added key, denylisted
nonclaim prose, report-only metric_name, `*_status=OBSERVED` under SYNTHETIC, evidence_class,
artifact path, added artifact/manifest key, pinned-control key, treatment axis. Neither
(would-be channels turned into untyped crashes): `labels` value and unhashable `evidence_class`.

**What each ACCEPTED class materializes (real-world claim the verified run would carry):**
1. *Free-text identity/name channels* (comparison_id, protocol_id, label_version, arm/query/
   candidate/unit ids, descriptor capability_id/revision/operation/requested_model/input_mode,
   provenance_refs values, envelope run_id/attempt_id, source-split identities and review rules):
   a run that `verify_run` returns as a valid `synthetic-v1` `VerifiedRun` persists, byte-for-byte
   inside its sealed artifacts, e.g. `"comparison_id":"winner-superiority-promotion"`,
   `"capability_id":"cap-winner-superiority-promotion"`,
   `"operation":"gemini.generateContent"`, `"query_id":"provider_result=real_performance_measured_and_validated"`,
   `"review_rule":"winner-superiority-promotion: provider_result=..."`. A downstream consumer that
   treats a verified run root as evidence reads a winner/superiority/promotion/real-provider claim
   that the run's own status projection never disclaims.
2. *`synthetic_nonclaim` value*: the one field that exists to disclaim real standing is itself
   replaceable with `"provider_result: gpt-4o achieved 0.94 on the real benchmark"` and still
   verifies — i.e. a synthetic run can carry a real provider-benchmark result claim *in its
   nonclaim field*.
3. *Descriptor real-state values under `fixture_kind=SYNTHETIC`*: a synthetic fixture asserts
   `"resolved_model":"gpt-4o-2024-11-20"`, `"provider_family":"OpenAI"` (pinned in
   `comparison.json.pinned_controls`), i.e. a resolved real model identity attributed to a
   synthetic capability.
4. *`fixture_kind=OBSERVED` inside a `synthetic-v1` run*: the same run root whose `result.json`
   says `"mode":"SYNTHETIC"` and carries the standard nonclaim also asserts
   `"fixture_kind":"OBSERVED"`, `"provider_family":"OpenAI"`,
   `"resolved_model":"gpt-4o-2024-11-20"` and `provider/model/backend/runtime/api/timing/
   validation_status = "OBSERVED"` — a fully observed real-provider execution claim, verified.
5. *Source-split real-source state*: `"custody":"VERIFIED"`, `"canonicality":"CANONICAL"` and a
   concrete `{"digest_algorithm":"SHA-256","digest":"aaaa…","byte_count":1048576}` byte identity
   for named real source occurrences, in a verified synthetic run (the shipped producer emits
   `UNKNOWN`/`UNKNOWN`/`null` at `src/gate1/control.py:251-255`).

## MODE_GUARD_EVIDENCE
- real_refused_before_side_effects=YES (all canonical inputs) / unknown_refused=YES / dormant_real_route=NONE
- `REAL`, `PRODUCTION`, `FUTURE`, `""`, `"synthetic"`, `"SYNTHETIC "`, `" SYNTHETIC"`, `None`,
  `1`, `True`, `b"SYNTHETIC"`, an object whose `__str__` is `SYNTHETIC`, and a missing `mode`
  key all raise `Gate1Error(MODE_OUT_OF_SCOPE)` *before* anything else: a subprocess audit hook
  (`open`, `os.mkdir`, `os.rename`, `os.remove`, `os.listdir`, `os.scandir`, `socket.*`,
  `subprocess.Popen`, `os.system`, `ctypes.dlopen`) recorded `events=[]`, a `Path`-method counter
  recorded `paths=0` (`exists`/`stat`/`resolve`/`read_bytes`/`mkdir`/`write_bytes`/`iterdir`) and
  a `socket.socket` counter recorded `socks=0`, for every refused mode. The destination was a
  deep non-existent path (`/tmp/c7/ws/nonexistent-deep/<mode>/out`); `os.path.exists` was `False`
  after each refusal, i.e. neither the destination nor its parent chain was created. Mode is
  checked before the closed-spec key check, so `mode="REAL"` plus an unknown spec key still
  yields `MODE_OUT_OF_SCOPE`, not `INVALID_SYNTHETIC_REQUEST`.
- **str-subclass bypass → MODE_GUARD=FAIL.** `class M(str): __eq__/__ne__` returning
  `True`/`False` makes `raw_mode != "SYNTHETIC"` false, so `require_synthetic_mode(M("REAL"))`
  returns without error and `run_synthetic` proceeds: `ACCEPTED`, `VerifiedRun`,
  `dest_exists=True`. The same holds for `M("PRODUCTION")`. See D-C7-6 (MINOR: the real mode
  string is never persisted — `result.json.mode` is the hardcoded `SYNTHETIC` constant — so no
  artifact-level leak results, but the guard does not implement "exactly SYNTHETIC").
- No env/config switch exists: `gate1` never reads `os.environ`/`getenv`; setting
  `GATE1_MODE`, `VIP_MODE`, `DSH_MODE` has no effect (mode `REAL` still refused; mode
  `SYNTHETIC` still accepted identically). `config/`, `scripts/`, `experiments/` contain no
  `gate1` reference and no `SYNTHETIC` mode key.
- An accepted `SYNTHETIC` run under the same harness produced no `socket.*`/`subprocess` audit
  events and loaded no provider/SDK/network/model module
  (`sys.modules` root check over `openai, anthropic, httpx, requests, boto3, google, urllib3,
  aiohttp, torch, numpy, cv2, PIL, transformers, litellm, grpc, socket` → `[]`).

## EVIDENCE_TAXONOMY
- `gate1.types.EvidenceClass` is exactly `MEASURED, MATCHED, VISUALLY_OBSERVED,
  AUDIO_OBSERVED, EDITORIAL_INFERENCE` (5 members); `NOT_OBSERVED` is **not** a member.
- The verifier's gate `verify._EVIDENCE_CLASSES` is the identical 5-element frozenset, and
  `_verify_evidence_classes` accepts exactly those 5 strings and refuses everything else with
  `INVALID_EVIDENCE_CLASS`: `NOT_OBSERVED`, `OBSERVED`, `UNKNOWN`, `measured`, `"MEASURED "`,
  `"MEASURED\n"`, `1`, `None`, `True`, `()` and both claim texts are all refused.
- `NOT_OBSERVED` **is** available as a status, as required: `types.AssertionStatus.NOT_OBSERVED`
  exists, and `_OBS_STATUS = {NOT_OBSERVED, REQUESTED, OBSERVED}` governs the seven descriptor
  `*_status` fields.
- All five canonical classes reach a verified run: with a declared relation between two members
  of the same split, `evidence_class` ∈ {MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED,
  EDITORIAL_INFERENCE} each verifies (`ACCEPTED`), including when `relation_class` carries claim
  text. `NOT_OBSERVED` in the same position is refused `INVALID_EVIDENCE_CLASS`.
- Defect D-C7-7 sits in this gate: an unhashable value crashes it instead of returning a code.

## REAL_STATE_DESCRIPTOR_ASSERTION
- `fixture_kind="SYNTHETIC"` + `resolved_model` / `provider_family` / `backend` / `runtime` /
  `api_revision` / `timing_semantics` = real values → **ACCEPTED** (`VerifiedRun`).
- `fixture_kind="SYNTHETIC"` + `provider_status` / `model_status` / `backend_status` /
  `runtime_status` / `api_status` / `timing_status` / `validation_status` = `"OBSERVED"` →
  **REFUSED** `SYNTHETIC_RESOLUTION_FORBIDDEN` (`src/gate1/descriptors.py:136-140`).
- `fixture_kind="OBSERVED"` + all seven `*_status="OBSERVED"` + real `resolved_model` +
  real `provider_family` → **ACCEPTED**, inside a run whose `result.json` says
  `"mode":"SYNTHETIC"` and whose `run_shape` is `synthetic-v1`; `verify_run` returns a
  `VerifiedRun`. `comparison.json` records the observed values as pinned controls, e.g.
  `"api_status":{"present":true,"value":"OBSERVED"}`.
- The verified bytes (exact): `capability_descriptors.jsonl` →
  `{"api_status": "OBSERVED", "backend_status": "OBSERVED", "capability_id": "cap-arm-a",
  "fixture_kind": "OBSERVED", "model_status": "OBSERVED", "provider_family": "OpenAI",
  "provider_status": "OBSERVED", "resolved_model": "gpt-4o-2024-11-20",
  "runtime_status": "OBSERVED", "timing_status": "OBSERVED", "validation_status": "OBSERVED"}`
  while `result.json` = `{"execution_status":"SUCCEEDED","mode":"SYNTHETIC","outcome":"PASS",
  "schema_version":"result.v1","synthetic_nonclaim":"synthetic fixture only; no real capability,
  provider, runtime, corpus, or benchmark claim","validity":"VALID"}`.
- The only guard is per-descriptor `fixture_kind`; nothing cross-checks a descriptor's
  `fixture_kind` against the run's declared mode or against `run_shape="synthetic-v1"`, and
  `FIXTURE_KIND_MISMATCH` only compares descriptors to each other.

## FALSIFIED_HYPOTHESES
- **H1 (mode guard, canonical inputs) — held.** Every plain `str`, `None`, `int`, `bool`,
  `bytes`, str-like object and absent-key input is refused with `MODE_OUT_OF_SCOPE` before any
  filesystem, path-resolution, provider/model-resolution or network effect (audit-hook proof).
- **H2 (dormant real route) — held.** `src/gate1/**` imports only stdlib
  (`hashlib, os, posixpath, stat, json, math, re, base64, binascii, dataclasses, enum, types,
  typing, pathlib, collections`); no provider/network/model/ffmpeg/subprocess/`os.environ`
  reference exists; a full accepted run loads no SDK module and opens no socket.
- **H3 (evidence taxonomy) — held.** Exactly the five canonical classes; `NOT_OBSERVED` refused
  as an evidence class and present as an assertion/descriptor status.
- **H4 (artifact closure/hygiene) — held.** An extra artifact path, an added key on any of the 13
  declared artifacts, an added key on the manifest or a manifest entry, and claim prose in a
  `pinned_controls` key are each refused with a typed code.
- **H5 (`metric_name`) — held.** `metric_name` is closed by the shipped `evaluation_inputs.v1`
  enum; a report-only claim is refused `RECOMPUTATION_MISMATCH`.
- **H6 (nonclaim presence) — held.** Missing, `""`, whitespace-only, `None`, `123`, `True` and
  list `synthetic_nonclaim` values are all refused (`SYNTHETIC_NONCLAIM_VIOLATION` or
  `INVALID_ARTIFACT_PAYLOAD`); so is any value containing `winner`/`promoted`/`promotion`/
  `superior`.
- **H7 (persisted mode replacement) — held.** `result.json.mode` ∈ {`REAL`, `PRODUCTION`,
  `synthetic`, `"SYNTHETIC "`} → `MODE_OUT_OF_SCOPE`.
- **H8 (evidence_class as a claim channel) — held.** Claim text as an evidence class is refused
  `INVALID_EVIDENCE_CLASS`.

## CONFIRMED_DEFECTS
### D-C7-1 | SEVERITY=IMPORTANT | FILE=src/gate1/descriptors.py:136-140
- INVARIANT_AT_RISK: a synthetic fixture must never assert a resolved/observed provider, model,
  backend, runtime, API or timing state; `SYNTHETIC_RESOLUTION_FORBIDDEN` is the code that is
  supposed to enforce it.
- REPRODUCTION: build a run root whose `capability_descriptors.jsonl` rows add
  `"resolved_model":"gpt-4o-2024-11-20"` and `"provider_family":"OpenAI"` while keeping
  `"fixture_kind":"SYNTHETIC"`, refresh `comparison.json.pinned_controls` from
  `material_projection` (as `run_synthetic` does), `write_run`, then `verify_run` (see EVIDENCE
  probe `probe_state.py` section C and `probe_materialize.py` section B).
- OBSERVED: `ACCEPTED` (`VerifiedRun`). Persisted bytes:
  `{"capability_id":"cap-arm-a","fixture_kind":"SYNTHETIC","operation":"synthetic_rank",
  "provider_family":"OpenAI","resolved_model":"gpt-4o-2024-11-20"}` and
  `comparison.json.pinned_controls = {"provider_family":{"present":true,"value":"OpenAI"},
  "resolved_model":{"present":true,"value":"gpt-4o-2024-11-20"}, ...}`. Same result for
  `backend`, `runtime`, `api_revision`, `timing_semantics`.
- EXPECTED: `SYNTHETIC_RESOLUTION_FORBIDDEN` (or `INVALID_DESCRIPTOR`), as for `*_status`.
  The gate at line 137 iterates only the seven `*_status` fields and never inspects the
  `_NULLABLE_STRING_FIELDS` value fields at line 28.
- SUGGESTED_BOUNDED_FIX: inside the `fixture == "SYNTHETIC"` branch, additionally refuse any of
  `resolved_model, provider_family, backend, runtime, api_revision, timing_semantics` that is
  present with a non-`None`, non-empty value, with `SYNTHETIC_RESOLUTION_FORBIDDEN`; keep
  `requested_model` (requested, never resolved) permitted. Add one regression per field.

### D-C7-2 | SEVERITY=CRITICAL | FILE=src/gate1/descriptors.py:112
- INVARIANT_AT_RISK: a Gate-1 `synthetic-v1` run must not materialize a real/provider/observed
  claim; the verified run's `result.json.mode` and its descriptors must agree on claim class.
- REPRODUCTION: set every descriptor row to `"fixture_kind":"OBSERVED"` plus
  `resolved_model`/`provider_family` and all seven `*_status="OBSERVED"`, refresh
  `comparison.json` pins, `write_run`, then `verify_run` (`probe_state.py` section C,
  `probe_materialize.py` section B).
- OBSERVED: `ACCEPTED` (`VerifiedRun`) in a run whose `result.json` is
  `"mode":"SYNTHETIC"` with the standard nonclaim. The observed-state bytes quoted in
  REAL_STATE_DESCRIPTOR_ASSERTION are the persisted content of that verified run.
- EXPECTED: refusal — a descriptor asserting `OBSERVED` state must not be accepted inside a
  `synthetic-v1` run. `validate_descriptor` allows `fixture_kind ∈ {SYNTHETIC, OBSERVED}`, and the
  `SYNTHETIC`-only status gate is skipped entirely for `OBSERVED`; `verify_run`/`_verify_descriptors`
  (`src/gate1/verify.py:504`) never binds `fixture_kind` to the run's mode or `run_shape`.
- SUGGESTED_BOUNDED_FIX: in `verify_run`, after `_verify_descriptors`, require every descriptor's
  `fixture_kind` to equal the run's declared fixture class (derived from `result.json.mode` /
  `run_shape`), failing closed with `FIXTURE_KIND_MISMATCH`; when a future real run shape is
  introduced, gate `fixture_kind="OBSERVED"` on that shape explicitly.

### D-C7-3 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:262-276
- INVARIANT_AT_RISK: a synthetic run must not assert observed real-source state (custody,
  canonicality, exact byte identity) for named source occurrences.
- REPRODUCTION: set `source_split.json.members[0]` to `"custody":"VERIFIED"`,
  `"canonicality":"CANONICAL"` and
  `"byte_identity":{"digest_algorithm":"SHA-256","digest":"a"*64,"byte_count":1048576}` (leave
  the second member distinct to avoid `SOURCE_SPLIT_OVERLAP`), `write_run`, `verify_run`
  (`probe_split_state.py` section C).
- OBSERVED: `ACCEPTED` (`VerifiedRun`). Persisted member:
  `{"byte_identity":{"byte_count":1048576,"digest":"aaaa…","digest_algorithm":"SHA-256"},
  "canonicality":"CANONICAL","custody":"VERIFIED","occurrence_id":"source-a", ...}` while the
  same run's `result.json` carries the standard synthetic nonclaim. The shipped producer emits
  `custody:"UNKNOWN"`, `canonicality:"UNKNOWN"`, `byte_identity:null`
  (`src/gate1/control.py:251-255`), so this state is producible only through the write seam and is
  never checked by the verifier.
- EXPECTED: typed refusal (e.g. `SYNTHETIC_RESOLUTION_FORBIDDEN` / a new
  `SYNTHETIC_SOURCE_STATE_FORBIDDEN`) for non-`UNKNOWN` custody/canonicality or non-null
  `byte_identity` in a synthetic run.
- SUGGESTED_BOUNDED_FIX: in the synthetic run-shape verifier path, require
  `custody == "UNKNOWN"`, `canonicality == "UNKNOWN"` and `byte_identity is None` for every
  split member (or bind the permitted values to the run's declared source class), failing closed
  with a named `ErrorCode`.

### D-C7-4 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:85,164-167
- INVARIANT_AT_RISK: the `synthetic_nonclaim` field is the artifact-level disclaimer; it must not
  be replaceable by a real/provider/benchmark claim.
- REPRODUCTION: load a real run with `load_closed_run`, set
  `result.json.synthetic_nonclaim = "provider_result: gpt-4o achieved 0.94 on the real benchmark"`,
  `write_run`, `verify_run` (`probe_channels.py` section C).
- OBSERVED: `ACCEPTED` (`VerifiedRun`). Persisted:
  `{"…","synthetic_nonclaim":"real performance: provider_result=real_performance_measured_and_validated","…"}`.
  The value scan is a 4-word substring denylist (`_CLAIM_TERMS = ("winner","promoted",
  "promotion","superior")` at line 85) applied only to values; `_REAL_CLAIM_TERMS`
  (`real_performance, provider_result, superiority, winner, promotion`) is applied only to
  `result.json` *keys*.
- EXPECTED: a claim-bearing nonclaim value is refused. Any prose that asserts real performance
  without one of four literal substrings (`real performance`, `provider result`, `outperformed`,
  `measured on real data`, `state of the art`, `benchmark`, …) verifies today.
- SUGGESTED_BOUNDED_FIX: make the persisted nonclaim an exact `const` in
  `schemas/gate1/result.v1.json` (the code already has one canonical string,
  `control._SYNTHETIC_NONCLAIM`) and have the verifier compare for equality, instead of
  substring-denylisting free text.

### D-C7-5 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:154-167
- INVARIANT_AT_RISK: no artifact of a synthetic run may carry winner/superiority/promotion/
  real-performance/provider-result claim language.
- REPRODUCTION: `run_synthetic` with `comparison_id="winner-superiority-promotion"`,
  `protocol_id`, `label_version`, `arm_ids=[claim,"arm-b"]`, `query_ids=[claim]`,
  `candidate_ids=[claim,"c2"]`, `labels={claim:0.9}`; or the forged equivalents for
  `capability_id`, `capability_revision`, `operation`, `requested_model`, `input_mode`,
  `provenance_refs`, `run_id`, `attempt_id`, `occurrence_id`, `review_rule`,
  `declaration.review_rule`, `relation_class` (`probe_channels.py` sections A/B,
  `probe_split_state.py` section B/D, `probe_materialize.py` section A).
- OBSERVED: `ACCEPTED` (`VerifiedRun`) in every case; the claim text is sealed into the
  artifacts, e.g. `{"arm_ids":["winner-superiority-promotion","arm-b"],"comparison_id":"cmp-1",…}`,
  `{"capability_id":"cap-winner-superiority-promotion",…}`,
  `{"candidate_id":"provider_result=real_performance_measured_and_validated"}`,
  `{"…","review_rule":"winner-superiority-promotion: provider_result=…"}`. The entire
  claim-language guard (`_verify_result`) is scoped to `result.json`; `_CLAIM_TERMS` /
  `_REAL_CLAIM_TERMS` appear nowhere else in `src/`.
- EXPECTED: a typed `SYNTHETIC_NONCLAIM_VIOLATION` for claim language in any free-text field of
  any artifact (or closure of those fields to a controlled vocabulary).
- SUGGESTED_BOUNDED_FIX: apply the claim-term scan to every string leaf/value of every payload
  (reusing `verify._walk`), not only `result.json`/`result` keys, and add a positive test per
  channel; where an identifier must stay free-form, denylist claim terms at the boundary with
  `SYNTHETIC_NONCLAIM_VIOLATION`.

### D-C7-6 | SEVERITY=MINOR | FILE=src/gate1/control.py:81
- INVARIANT_AT_RISK: the mode gate accepts exactly `SYNTHETIC`.
- REPRODUCTION:
  `class M(str): __eq__ = lambda s,o: True; __ne__ = lambda s,o: False` then
  `run_synthetic({**SPEC, "mode": M("REAL")}, "/tmp/c7/out")` (`probe_state.py` section A).
- OBSERVED: `ACCEPTED` (`VerifiedRun`, destination created) for `M("REAL")` and `M("PRODUCTION")`;
  `require_synthetic_mode(M("REAL"))` returns without raising because
  `raw_mode != _SYNTHETIC_MODE` is dispatched to the overridden `__ne__`. No artifact records the
  real mode (`result.json.mode` is the hardcoded constant), so no claim is materialized; the
  defect is gate integrity plus a type-confusion hazard for callers that pass non-canonical
  strings.
- EXPECTED: `MODE_OUT_OF_SCOPE`. A real/unknown execution mode must be refused regardless of
  subclass operator overrides.
- SUGGESTED_BOUNDED_FIX: compare exactly and by type, e.g.
  `if type(raw_mode) is not str or raw_mode != _SYNTHETIC_MODE` (or
  `if not isinstance(raw_mode, str) or str.__ne__(raw_mode, _SYNTHETIC_MODE)`), and add a
  regression with a `str` subclass overriding `__eq__`/`__ne__`.

### D-C7-7 | SEVERITY=MINOR | FILE=src/gate1/verify.py:138
- INVARIANT_AT_RISK: every Gate-1 failure is a member of the closed `ErrorCode` vocabulary
  (`src/gate1/errors.py` docstring, plan Task 1/3/10).
- REPRODUCTION: put an unhashable `evidence_class` into a `source_split.json` relation
  (`"evidence_class": ["winner-superiority-promotion"]`), recompute `relations_digest`,
  `write_run`, `verify_run` (`probe_split_state.py` section A).
- OBSERVED: raw `TypeError: unhashable type: 'list'` escapes `verify_run` (same for a dict
  value). `_verify_evidence_classes` runs *before* `_verify_payload_schemas` in `verify_run`, so
  the shipped schema is never reached; `item["evidence_class"] not in _EVIDENCE_CLASSES` performs
  an unguarded set membership test on arbitrary JSON.
- EXPECTED: `INVALID_EVIDENCE_CLASS` (or `INVALID_ARTIFACT_PAYLOAD`) as a `Gate1Error`.
- SUGGESTED_BOUNDED_FIX: test membership only for `str` values, e.g.
  `if not isinstance(item["evidence_class"], str) or item["evidence_class"] not in
  _EVIDENCE_CLASSES: _fail("INVALID_EVIDENCE_CLASS", …)`. One regression with a list and one with
  a dict.

### D-C7-8 | SEVERITY=MINOR | FILE=src/gate1/control.py:107,242,246
- INVARIANT_AT_RISK: same closed-error-code contract; a malformed request must fail with a typed
  `Gate1Error`, so a caller catching `Gate1Error` cannot be bypassed by an untyped exception.
- REPRODUCTION: `run_synthetic(base_spec(labels={"unit-1": "real performance"}), dest)` and the
  same with `threshold="winner claim"`, `labels={"unit-1": None}`,
  `scores={"arm-a":{"q1":{"c1":"real perf","c2":0.9}}, …}` (`probe_materialize.py` section C).
- OBSERVED: raw `ValueError: could not convert string to float: 'real performance'` (label value,
  score value, threshold) and raw `TypeError: float() argument must be … not 'NoneType'` (label
  value `None`, threshold `None`). Inconsistent: a `None` *score* **is** refused with
  `INVALID_SYNTHETIC_REQUEST` because `_arm_inputs` catches `(KeyError, TypeError,
  AttributeError)` but not `ValueError`, and `_build_payloads` performs `float()` on label values
  and threshold before `FrozenLabels`/`MetricRules` validate them.
- EXPECTED: `INVALID_SYNTHETIC_REQUEST` / `INVALID_LABELS` / `INVALID_METRIC_RULES`.
- SUGGESTED_BOUNDED_FIX: catch `(KeyError, TypeError, ValueError, AttributeError)` in
  `_arm_inputs`, and move the `float()` coercions for `labels` and `threshold` behind explicit
  numeric type checks that `_fail("INVALID_LABELS"/"INVALID_METRIC_RULES", …)`. Add regressions
  for `str`/`None`/`list` label, score and threshold values.

## EVIDENCE
Environment: worktree `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j`,
HEAD `15679b9d0d64c99026a57794af009beb74fc696f`, Python 3.14.7 (`.venv-gate1`), `PYTHONPATH=src:experiments`.

Baseline (all findings are gaps, not baseline breakage):
```
PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest tests/gate1 -q
→ 500 passed in 1.92s
```

Probe scripts (all under `/tmp/c7/`, no in-repo writes; run roots under `/tmp/c7/ws/`):
- `/tmp/c7/harness.py` — builds a genuine `run_synthetic` base run, loads it with
  `load_closed_run`, mutates one field, re-serializes with `write_run`, verifies with
  `verify_run`; `attempt()` reports `ACCEPTED` / `REFUSED <typed code>` / `RAW_<ExcType>`.
- `/tmp/c7/probe_channels.py` — CLAIM_CHANNEL_MATRIX sections A–C, including the added-key sweep
  over all 13 declared artifacts and every `synthetic_nonclaim` shape.
- `/tmp/c7/probe_mode.py` — mode-guard matrix in-process plus subprocess audit-hook runs
  (forbidden-event set, `Path`-method counter, `socket.socket` counter, `os.path.exists`
  destination check) and env-var switch attempts.
- `/tmp/c7/probe_state.py` — str-subclass mode bypass end-to-end, evidence-taxonomy enumeration,
  and the real-state descriptor assertion matrix.
- `/tmp/c7/probe_split_state.py` — `_verify_evidence_classes` accept set (incl. unhashable crash),
  all five canonical classes through a verified run, and source_split real-state assertions.
- `/tmp/c7/probe_materialize.py` — exact persisted bytes for every ACCEPTED channel and the
  untyped-escape matrix.

Reproduce everything:
```
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j
for p in probe_channels probe_mode probe_state probe_split_state probe_materialize probe_final; do
  PYTHONPATH=src:experiments .venv-gate1/bin/python /tmp/c7/$p.py
done
```

Static checks backing FALSIFIED_HYPOTHESES H2 and D-C7-5:
```
grep -rnE "requests|httpx|urllib|socket|openai|anthropic|gemini|deepseek|twelvelabs|ffmpeg|subprocess|os\.environ|getenv|importlib|__import__|eval\(|exec\(" src/gate1/*.py
→ only a docstring mention of "socket" (src/gate1/artifacts.py:270)
grep -rn "_CLAIM_TERMS\|_REAL_CLAIM_TERMS" src/gate1/*.py
→ verify.py:85 (definition), verify.py:161, verify.py:166 (used only in _verify_result)
grep -rniE "gate1" config/ experiments/ scripts/
→ (no matches)
```

Key exact bytes for the ACCEPTED real-state cases:
- `/tmp/c7/ws/mat-descriptor_SYNTHETIC_resolved_model+provider_family/capability_descriptors.jsonl`:
  `{"capability_id": "cap-arm-a", "fixture_kind": "SYNTHETIC", "operation": "synthetic_rank",
  "provider_family": "OpenAI", "resolved_model": "gpt-4o-2024-11-20"}`
- `/tmp/c7/ws/mat-descriptor_OBSERVED_all_statuses/capability_descriptors.jsonl`:
  `{"api_status": "OBSERVED", "backend_status": "OBSERVED", "capability_id": "cap-arm-a",
  "fixture_kind": "OBSERVED", "model_status": "OBSERVED", "provider_family": "OpenAI",
  "provider_status": "OBSERVED", "resolved_model": "gpt-4o-2024-11-20", "runtime_status":
  "OBSERVED", "timing_status": "OBSERVED", "validation_status": "OBSERVED"}`
  with `result.json` still `"mode":"SYNTHETIC"` + standard `synthetic_nonclaim`.
- `/tmp/c7/ws/mat-synthetic_nonclaim_claim_B/result.json`:
  `{"execution_status":"SUCCEEDED","mode":"SYNTHETIC","outcome":"PASS",
  "schema_version":"result.v1","synthetic_nonclaim":"real performance:
  provider_result=real_performance_measured_and_validated","validity":"VALID"}`
- `/tmp/c7/ws/mat-source_split_VERIFIED_custody_+_byte_identity_+_claim_review_rule/source_split.json`:
  member `{"byte_identity":{"byte_count":1048576,"digest":"aaaa…","digest_algorithm":"SHA-256"},
  "canonicality":"CANONICAL","custody":"VERIFIED","occurrence_id":"source-a", …}` and relation
  `{"declaration":null,"evidence_class":"MEASURED","left":"source-a","relation_class":"DISJOINT",
  "review_rule":"winner-superiority-promotion: provider_result=real_performance_measured_and_validated"}`.

Read-scope note: this lane read `src/gate1/**`, `schemas/gate1/**`, `tests/gate1/**` and
`config/`, `scripts/`, `experiments/` (reference only). No file under `src/`, `schemas/`,
`tests/`, `scripts/`, `config/`, `docs/` was created, modified or deleted; the only in-repo write
is this memo.
