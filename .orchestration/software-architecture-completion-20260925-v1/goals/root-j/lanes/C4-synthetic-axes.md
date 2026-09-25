# C4 synthetic-axes
BASE_SHA=15679b9d0d64c99026a57794af009beb74fc696f
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=3

Lane: C4, fresh independent adversarial falsification, READ-ONLY on the repo.
Probes: `/tmp/c4/p1_axes.py` … `/tmp/c4/p10_evidence.py` (run with
`PYTHONPATH=src:experiments .venv-gate1/bin/python <probe>` from the worktree root).
Baseline: `pytest tests/gate1 -q` → **500 passed** at BASE_SHA before any probe, so every
finding below is a gap the shipped suite does not cover, not a broken tree.

Mission claim under test: *the end-to-end synthetic harness can exercise legally synthetic
representation/capability treatment axes, while preserving synthetic nonclaims and refusing
fields whose variation would falsely assert a real resolved/observed state.*

Bottom line: the **producer** half of the claim holds exactly (all three axes round-trip and
verify; every observed-state axis is refused with a typed code before any write; the default
is byte-identical to the pre-R5 implementation). The **framework** half does not: the
observed-state refusal lives only in `control._treatment_axis`, so the comparison contract,
the descriptor contract, the shipped `comparison.v1` schema and the independent verifier all
accept `resolved_model` (and five other observation channels) as the single varying material
axis of a run whose arms are stamped `fixture_kind: SYNTHETIC` — and `verify_run` returns a
`VerifiedRun` for it (C4-D1).

## AXIS_ROUND_TRIP_EVIDENCE
| axis | VerifiedRun | single varying axis | others pinned | sealed ranking identical | descriptor differs |
| --- | --- | --- | --- | --- | --- |
| config_digest | yes | yes (`changed == {config_digest}`) | yes (20/20 pins, all constant) | yes | yes (2 distinct 64-hex levels) |
| canonical_representation_ref | yes | yes (`changed == {canonical_representation_ref}`) | yes (20/20 pins, all constant) | yes | yes (`synthetic-representation-arm-a`/`-arm-b`) |
| requested_model | yes | yes (`changed == {requested_model}`) | yes (20/20 pins, all constant) | yes | yes (`synthetic-requested-model-arm-a`/`-arm-b`) |

`MATERIAL_DESCRIPTOR_FIELDS` has 21 members; each accepted axis pins the other 20 and the axis
is absent from `pinned_controls` (`pin_count=20`, `axis_pin_absent_from_pins=true` for all three).
Independent checks per axis (`/tmp/c4/p1_axes.py`):

- (a) `run_synthetic(...)` returned a `VerifiedRun`; `verify_run(dest)` re-verified the same
  sealed root with identical `report` **and** identical `artifact_bytes`.
- (b) persisted `comparison.json` `treatment.field` equals the requested axis for all three axes.
- (c) the changed-material set recomputed from the persisted descriptor rows equals exactly
  `{axis}`; every other material field is constant across arms (all pinned values are
  `{"present": false}` except `config_digest`/`operation`/`input_modalities`/`output_modalities`).
- (d) `ranked_outputs.jsonl` is byte-identical across the three axes
  (sha256 `b3875a8e980a7093…`) and `ranking_inputs.jsonl` is byte-identical too, so the axis
  cannot have moved the sealed ranking.
- (e) descriptors differ only in the axis; `config_digest` levels are
  `8fbb280b…a692` / `4ee01650…5028`.
- Refusals reach the axis check **before** any destination work: for every refused axis the
  destination did not exist afterwards (`dest_created=false`).

## REAL_STATE_REFUSAL_EVIDENCE
Entry point `run_synthetic` (all 13 fields named in the mission, plus the full 21-field sweep;
`/tmp/c4/p2_refusals.py`, `/tmp/c4/p5_robust.py`):

| requested axis | typed result | destination created |
| --- | --- | --- |
| `resolved_model`, `model_status`, `provider_status`, `provider_family`, `runtime`, `backend`, `api_revision`, `timing_semantics`, `validation_status`, `api_status`, `backend_status`, `runtime_status`, `timing_status` | `SYNTHETIC_RESOLUTION_FORBIDDEN` | no |
| `operation`, `input_mode` | `TREATMENT_FIELD_FORBIDDEN` | no |
| `canonical_space_ref`, `input_modalities`, `output_modalities` | `INVALID_SYNTHETIC_SPEC` ("not expressible") | no |
| `provider`, `model`, `model_revision`, `observed_model`, `resolved_provider`, `gpu`, `latency_ms`, `timestamp`, `timing`, `validation`, `resolved`, `observed`, `fixture_kind`, `provenance_refs`, `capability_id`, `capability_revision` | `INVALID_SYNTHETIC_SPEC` ("unknown treatment axis") | no |
| extra spec keys `resolved_model`, `pinned_controls`, `treatment_axes`, `observations`, `descriptor`, `fixture_kind`, `policy_decision_refs`, `gate0_sha` | `INVALID_SYNTHETIC_REQUEST` | no |

Request vs observation: a real provider name is **not** promotable to a resolved observation
through the entry point. `spec(arm_ids=["gemini-2.5-pro", "arm-b"], treatment_axis="requested_model")`
verifies, but the persisted level is `"synthetic-requested-model-gemini-2.5-pro"`, `resolved_model`
is **absent** from every descriptor, `model_status` is **absent**, and `fixture_kind == "SYNTHETIC"`.
The distinction is carried by field identity (`requested_model` vs `resolved_model`) plus the
absence of every observation channel — never by a resolved value.

Where the refusal does **not** exist (C4-D1):
`comparison._TREATABLE_FIELDS = MATERIAL_DESCRIPTOR_FIELDS - {operation, input_mode}`
(`src/gate1/comparison.py:16-17`) has no observed-state concept; `descriptors.validate_descriptor`'s
SYNTHETIC branch (`src/gate1/descriptors.py:135-140`) guards only the seven `*_status` fields; and
`schemas/gate1/comparison.v1.json:149-168` (`treatmentField`) enumerates `resolved_model`,
`provider_family`, `backend`, `runtime`, `api_revision`, `timing_semantics` as **legal** treatment
fields. Direct probe (`/tmp/c4/p9_guard_location.py`):
`validate_descriptor(SYNTHETIC + resolved_model="gpt-4o")` → ACCEPTED;
`ComparisonSpec(TreatmentAxis("resolved_model", ("gpt-4o","o3-mini")))` → ACCEPTED;
only `model_status="OBSERVED"` is refused (`SYNTHETIC_RESOLUTION_FORBIDDEN`).

## NONCLAIM_LEAKAGE_EVIDENCE
The harness's own nonclaim is always intact: `result.json` carries
`"synthetic fixture only; no real capability, provider, runtime, corpus, or benchmark claim"`,
`mode="SYNTHETIC"`, and none of the spec-derived identity strings reach `result.json`
(`/tmp/c4/p10_evidence.py`). No harness-generated artifact asserts a winner, promotion,
superiority or real performance.

The prose guard is however `result.json`-only (`src/gate1/verify.py:154-167`, terms
`real_performance/provider_result/superiority/winner/promotion` on keys and
`winner/promoted/promotion/superior` on values). Caller-declared identity strings are not scanned
(`/tmp/c4/p4_nonclaim.py`, tokens `winner`, `superior`, `promoted`, `promotion`,
`real_performance`, `provider_result`, `superiority`):

| injection site | result | where the token persists |
| --- | --- | --- |
| `comparison_id` | VERIFIED | `comparison.json`, `evaluation_envelope.json` |
| `protocol_id` | VERIFIED | `evaluation_envelope.json` |
| `label_version` | VERIFIED | `evaluation_report.json`, `frozen_evaluation_inputs.json`, **and `VerifiedRun.report["label_version"]`** |
| `arm_ids` | VERIFIED | `capability_descriptors.jsonl`, `comparison.json`, `ranking_inputs.jsonl`, `arm_outputs.jsonl`, `ranked_outputs.jsonl`, `evaluation_envelope.json` |
| `query_ids` | VERIFIED | `ranking_inputs.jsonl`, `ranked_outputs.jsonl` |
| `candidate_ids` | VERIFIED | `candidate_outputs.jsonl`, `ranking_inputs.jsonl`, `ranked_outputs.jsonl` |
| label unit ids | VERIFIED | `frozen_population.json`, `unit_dispositions.jsonl`, `frozen_evaluation_inputs.json` |
| `metric_name` | `INVALID_ARTIFACT_PAYLOAD` | closed by schema `enum: ["mean_label"]` (`schemas/gate1/evaluation_inputs.v1.json:25`) — refused, but by the metric enum, not by a nonclaim guard |

Sharpest instance: `label_version="labels-superiority-winner-v1"` produces a `VerifiedRun`
whose own `report["label_version"]` is `"labels-superiority-winner-v1"`, and the same term inside
`result.json` would have been refused by `_verify_result`. That asymmetry is C4-D2.
Caveat recorded for the parent: these are caller-supplied opaque identifiers, not harness-emitted
claims; the run's nonclaim stamp is present and correct in every case.

## DEFAULT_PRESERVATION_EVIDENCE
`/tmp/c4/p6_default.py` compares the tree under test against the **pre-R5 implementation exported
read-only from the parent commit** (`git archive 5c25c465 src schemas` → `/tmp/c4/hist`, run in a
fresh interpreter; `5c25c465` is the last commit touching `src/gate1/control.py` before the
treatment-axis commit `997f174f`; `git diff --stat 5c25c465 HEAD -- src/gate1 schemas/gate1` shows
only `control.py` + `artifacts.py` validation + 2 error codes, i.e. the write path is unchanged).

- Pre-R5 root digest (spec with **no** `treatment_axis` key): `73552e352760854d7ef64329c4faaa2f60f014b81d55595e33bd9959d8451aca`
- Current root digest, key omitted: `73552e352760854d7ef64329c4faaa2f60f014b81d55595e33bd9959d8451aca`
- `roots_byte_identical=true`, `identical_file_set=true`, `differing_files=[]` (all 14 artifacts,
  including `artifact_manifest.json`), `reports_equal=true`.
- Current tree, key omitted vs key explicitly `"config_digest"`: identical bytes
  (`/tmp/c4/p10_evidence.py`, `bytes_identical=true`, same digest).
- Implicit default still declares `treatment.field == "config_digest"`.

## FALSIFIED_HYPOTHESES
- **F1 (attack) run_synthetic can be steered to vary an observed-state axis — falsified.** All 13
  observed-state fields → `SYNTHETIC_RESOLUTION_FORBIDDEN`; `operation`/`input_mode` →
  `TREATMENT_FIELD_FORBIDDEN`; destination never created.
- **F2 (attack) smuggle an observation through a non-axis key / `pinned_controls` / extra spec
  key — falsified.** 8/8 attempts → `INVALID_SYNTHETIC_REQUEST` ("the synthetic request is closed"),
  no destination.
- **F3 (attack) force a synthetic level to be a real-looking provider/model identity — falsified as
  a claim.** Levels are harness-generated; a real arm name only appears inside the prefixed
  `synthetic-requested-model-<arm>` request string and `cap-<arm>` identity, with `resolved_model`
  and every `*_status` absent and `fixture_kind=SYNTHETIC`.
- **F4 (attack) `metric_name` as a claim-prose channel — falsified.** The metric name is a closed
  enum (`["mean_label"]`); anything else is refused `INVALID_ARTIFACT_PAYLOAD`. Remaining prose
  channels are the free-text identity fields in C4-D2.
- **F5 multiple simultaneous axes — not expressible.** A list/dict axis → `INVALID_SYNTHETIC_SPEC`;
  only a single `spec.get("treatment_axis")` value is ever consulted, so "two axes" has no
  representation.
- **F6 axis == another pinned field — unreachable.** `_comparison_document` pins exactly
  `MATERIAL_DESCRIPTOR_FIELDS - {axis}` (20 pins) and `ComparisonSpec.__post_init__`'s
  `TREATMENT_FIELD_ALSO_PINNED` cannot fire from the entry point.
- **F7 axes that cannot vary.** With ≥2 unique arm ids every accepted axis differs by construction
  (levels embed the arm id or a digest of it). A 1-arm request is refused earlier:
  `INVALID_TREATMENT_VALUES` ("at least two ordered values are required"). Duplicate arm ids →
  `INVALID_SYNTHETIC_SPEC`.
- **F8 malformed axis values are typed** (mission item 4): `None`/`True`/`False`/`7`/`3.5`/list/dict/
  bytes/`""`/`"   "`/`"\t"`/`"\n"` → `INVALID_SYNTHETIC_SPEC` ("must be a non-empty string");
  `" config_digest"`/`"config_digest "`/`"CONFIG_DIGEST"`/`"not_a_field"` → `INVALID_SYNTHETIC_SPEC`
  ("unknown treatment axis"). No axis case is ACCEPTED.
- **F9 determinism — falsified as a risk.** Each axis (and the implicit default) built in four
  fresh interpreters under `PYTHONHASHSEED` 0/1/2/3 produced identical bytes for all 14 artifacts
  and one root digest (config_digest/implicit `73552e35…`, canonical_representation_ref `f41d4395…`,
  requested_model `0d1b1bc0…`); `differing_artifacts=[]`.
- **F10 default preservation — falsified as a risk.** See DEFAULT_PRESERVATION_EVIDENCE.
- **F11 the observed-state axis rule is enforced at the trust anchor — falsified** (this is C4-D1):
  a re-digested run root whose treatment axis is `resolved_model` verifies.
- **F12 "defect is unreachable because run_synthetic is the only producer" — rejected.** The J-R3
  commit message and `tests/gate1/unit/test_framework_verifier.py` explicitly adopt the attacker
  model "artifact rewritten AND its manifest entry digest repaired", and `verify_run` is the
  repo's independent trust anchor. C4-D1 is reachable under that model with public APIs only.

## CONFIRMED_DEFECTS
### C4-D1 | SEVERITY=IMPORTANT | FILE=src/gate1/comparison.py:16-17 (also src/gate1/descriptors.py:135-140, schemas/gate1/comparison.v1.json:149-168)
- INVARIANT_AT_RISK: "refusing fields whose variation would falsely assert a real
  resolved/observed state" must hold at the framework's trust anchor, not only inside the one
  producer. A comparison declaring `resolved_model` / `provider_family` / `backend` / `runtime` /
  `api_revision` / `timing_semantics` as the single varying material axis of `fixture_kind:
  SYNTHETIC` arms must be a typed refusal; today it verifies.
- REPRODUCTION: `/tmp/c4/p8_rewrite_axis.py` (public APIs only): (1)
  `run_synthetic(spec(treatment_axis="canonical_representation_ref"), dest)`; (2) rewrite
  `capability_descriptors.jsonl` so `resolved_model` varies
  `["gpt-4o-2024-08-06", "o3-mini-2025-01-31"]` and `canonical_representation_ref` is pinned;
  (3) rewrite `comparison.json` with `treatment.field="resolved_model"` and the recomputed
  20-field pin map; (4) repair the two manifest entry digests; (5) `verify_run(dest)`.
  Variant without any private helper: `/tmp/c4/p3b_axis_forgery.py` (builds payloads through
  `write_run`), and `/tmp/c4/p9_guard_location.py` for the unit-level location.
- OBSERVED:
  - `verify_run` returns a **`VerifiedRun`**; the recomputed report is unchanged
    (`after_report_equal_to_before=true`, `outcome=PASS`).
  - persisted `comparison.json` treatment: `{"field": "resolved_model", "values":
    ["gpt-4o-2024-08-06", "o3-mini-2025-01-31"]}`; arms remain `fixture_kind: ["SYNTHETIC",
    "SYNTHETIC"]`.
  - `provider_family` `["openai","google"]`, `backend` `["cuda-12.4","metal-3"]`, `runtime`
    `["torch-2.6.0","mlx-0.20"]`, `api_revision` `["2024-08-06","2025-01-31"]`,
    `timing_semantics` `["wall_clock","gpu_kernel"]` all **VERIFIED** as treatment axes.
  - Guard inventory: `control._OBSERVED_STATE_FIELDS` is referenced only at
    `src/gate1/control.py:134`; `grep` finds no counterpart in `comparison.py`, `descriptors.py`,
    `verify.py`, or `schemas/`. `TreatmentAxis("resolved_model", …)` constructs successfully;
    `validate_descriptor(SYNTHETIC + resolved_model="gpt-4o")` is ACCEPTED (only the seven
    `*_status` fields are guarded, so `resolved_model` may be asserted with **no** status
    contradiction).
- EXPECTED: a typed refusal (`SYNTHETIC_RESOLUTION_FORBIDDEN`, or `TREATMENT_FIELD_FORBIDDEN`)
  whenever the persisted varying material axis or a SYNTHETIC descriptor names an observation
  channel, identically from the producer and the verifier.
- SUGGESTED_BOUNDED_FIX: promote the rule out of `control.py` into the shared contract — e.g. add
  `_OBSERVED_STATE_FIELDS` next to `_TREATMENT_FORBIDDEN_FIELDS` in `comparison.py` and subtract it
  in `_TREATABLE_FIELDS`, narrow `schemas/gate1/comparison.v1.json` `$defs/treatmentField` to the
  same set, and extend `descriptors.validate_descriptor`'s `fixture_kind == "SYNTHETIC"` branch
  from the seven `*_status` fields to `{resolved_model, provider_family, backend, runtime,
  api_revision, timing_semantics}` (keeping `requested_model`). All three are small, closed-list
  changes and keep the existing 500 tests green only if `test_provider_family_does_not_imply_
  operation_support` is re-scoped, so that test must be adjudicated deliberately rather than
  silently (it currently asserts a SYNTHETIC descriptor may carry `provider_family="vendor-x"`).

### C4-D2 | SEVERITY=MINOR | FILE=src/gate1/verify.py:154-167 (channel via src/gate1/verify.py:567, src/gate1/control.py:283)
- INVARIANT_AT_RISK: the synthetic nonclaim should not be bypassable by moving the same prose
  into an unscanned field of an artifact the verifier itself owns.
- REPRODUCTION: `/tmp/c4/p4_nonclaim.py`, `/tmp/c4/p10_evidence.py`:
  `run_synthetic(spec(label_version="labels-superiority-winner-v1"), dest)`.
- OBSERVED: `VerifiedRun` returned, `outcome=PASS`, and the **verifier's own** returned
  `report["label_version"] == "labels-superiority-winner-v1"`; the token also persists to
  `evaluation_report.json` and `frozen_evaluation_inputs.json`. The identical term placed in
  `result.json` is refused by `_verify_result`; there is no scan of `comparison.json`,
  `evaluation_envelope.json`, `capability_descriptors.jsonl`, the four ranking/candidate/arm
  artifacts, `frozen_population.json`, `unit_dispositions.jsonl`, `evaluation_report.json`, or the
  verifier's `verified_report`. `metric_name` is the one closed site (`enum ["mean_label"]`);
  every other listed injection site verified for all seven claim tokens.
- EXPECTED: either a claim-term scan over all persisted string values the verifier returns or
  persists (not only `result.json`), or an explicit bounded decision that caller-declared identity
  strings are out of the nonclaim guard's scope.
- SUGGESTED_BOUNDED_FIX: apply the `_CLAIM_TERMS`/`_REAL_CLAIM_TERMS` scan to every artifact
  payload (the verifier already walks them for evidence classes) and to the `verified_report`
  fields it returns; or restrict `label_version` to a closed pattern. Keep it out of the
  free-text identity fields only if the owner records that decision.
- SEVERITY RATIONALE: MINOR because no harness-generated artifact asserts a claim, the run's
  `synthetic_nonclaim` stamp is always present and non-empty, and the leaked text is
  caller-supplied identity prose rather than an emitted conclusion.

### C4-D3 | SEVERITY=MINOR | FILE=src/gate1/control.py:92-114,230-248 (PRIOR ART: overlaps L07-D7, independently reproduced and extended)
- INVARIANT_AT_RISK: the closed synthetic request must fail with a typed `Gate1Error`
  (`INVALID_SYNTHETIC_REQUEST`), never with an interpreter exception or a silent coercion.
- REPRODUCTION: `/tmp/c4/p5_robust.py`.
- OBSERVED (untyped escapes — `except Gate1Error` cannot catch these):
  - missing `labels` / `label_version` / `metric_name` / `threshold` / `comparison` /
    `execution_status` → bare `KeyError` (`control.py:237,241,242,243,246,248`). The `try/except`
    at `control.py:112` covers only `SyntheticSpec` construction, not the later spec reads.
  - `labels="ab"` / `labels=["u1"]` → `AttributeError: 'str'/'list' object has no attribute 'items'`;
    `labels=5` / `labels=None` → `TypeError: 'int'/'NoneType' object is not iterable`;
    label value `"high"` and non-numeric scores → bare `ValueError` from `float()`
    (`scores_non_numeric`, `labels_list` already recorded by L07-D7).
- OBSERVED (silent coercions that still VERIFY; new beyond L07-D7):
  - `arm_ids="ab"` is iterated per character → a verified run with arms `"a"`/`"b"`;
    `query_ids="q1"` likewise runs the queries `"q"`/`"1"`.
  - `comparison_id=None` / `protocol_id=None` / `label_version=None` → `str()` → `"None"`, verified.
  - an integer label unit id `5` → `"5"` in the frozen population, verified.
  - `labels={"u1": True}` → `1.0`, verified; `threshold=True` → `1.0` (bypassing `MetricRules`'s
    bool guard, which never sees the bool) and `threshold="0.5"` → `0.5`, verified.
- EXPECTED: `INVALID_SYNTHETIC_REQUEST`/`INVALID_LABELS`/`INVALID_METRIC_RULES` for every
  malformed or wrongly typed key/value, with no coercion of `None`, `bool`, or non-list universes.
- SUGGESTED_BOUNDED_FIX: one explicit `_require(spec, key, type)` gate at the top of
  `_build_payloads` (or a small `_ClosedSyntheticSpec` parser) that validates presence and exact
  types for `labels`, `label_version`, `metric_name`, `threshold`, `comparison`,
  `execution_status`, `query_ids`, `candidate_ids`, `arm_ids` before any `str()`/`float()`
  conversion, wrapped so every failure raises `INVALID_SYNTHETIC_REQUEST`.
- NOTE: `L07` (mode-guard lane) already recorded the `ValueError`/`AttributeError`/`TypeError` and
  threshold-coercion subset as L07-D7. This entry is reported for completeness of the axis/spec
  surface; the parent should deduplicate rather than double-count.

## EVIDENCE
All commands: `cd <worktree> && PYTHONPATH=src:experiments .venv-gate1/bin/python <probe>`.

| probe | covers | key observed output |
| --- | --- | --- |
| `/tmp/c4/p1_axes.py` | item 1 (a)-(e) | 3/3 axes `VerifiedRun`; `changed == {axis}`; 20/20 pins; `ranked_outputs.jsonl` sha256 `b3875a8e980a7093…` identical across axes; descriptors differ in the axis |
| `/tmp/c4/p2_refusals.py` | item 2 | 13/13 observed-state axes → `SYNTHETIC_RESOLUTION_FORBIDDEN`; 8/8 extra-key smuggle attempts → `INVALID_SYNTHETIC_REQUEST`; real provider arm name → prefixed request level, `resolved_model` absent |
| `/tmp/c4/p3a_descriptor_forgery.py` | item 2 (descriptor level) | SYNTHETIC descriptor + `resolved_model`/`provider_family`/`backend`/`runtime`/`api_revision`/`timing_semantics` → `verify_run` VERIFIED; only `model_status="OBSERVED"` refused |
| `/tmp/c4/p3b_axis_forgery.py` | D1 | 8 forged treatment axes (incl. `resolved_model` + `model_status=REQUESTED`) → VERIFIED |
| `/tmp/c4/p4_nonclaim.py` | item 3 | 7 claim tokens × 8 sites: 55 VERIFIED persistence cases, 1 refused (`metric_name`, schema enum); `label_version` reaches `VerifiedRun.report` |
| `/tmp/c4/p5_robust.py` | item 4 | every malformed axis typed; single arm → `INVALID_TREATMENT_VALUES`; duplicates → `INVALID_SYNTHETIC_SPEC`; 6 missing keys → `KeyError`; 4 coercion acceptances |
| `/tmp/c4/p6_default.py` | item 5 | pre-R5 tree (5c25c465) vs BASE_SHA: `roots_byte_identical=true`, digest `73552e352760854d7ef64329c4faaa2f60f014b81d55595e33bd9959d8451aca` |
| `/tmp/c4/p7_determinism.py` | item 6 | 4 axes × 4 `PYTHONHASHSEED` values: 14/14 artifacts identical per axis, `differing_artifacts=[]` |
| `/tmp/c4/p8_rewrite_axis.py` | D1 (headline repro) | rewritten verified root with `treatment.field="resolved_model"`, manifest digests repaired → `verify_run` VERIFIED, report unchanged |
| `/tmp/c4/p9_guard_location.py` | D1 mechanism | `_OBSERVED_STATE_FIELDS` reachable only at `control.py:134`; `TreatmentAxis("resolved_model")` ACCEPTED |
| `/tmp/c4/p10_evidence.py` | items 1, 3, 5 | implicit == explicit == pre-R5 digest; `pin_count=20`; `report["label_version"]="labels-superiority-winner-v1"` |

Baseline suite at BASE_SHA: `PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest tests/gate1 -q`
→ `500 passed in 1.84s` (run before and after the probes; no repo file was modified).
