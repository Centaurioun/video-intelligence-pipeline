# D1 post-repair binding
BASE_SHA=ce397ddb93d0132a1c133aca9bf609585626e05c
VERDICT=CONFIRMED_DEFECTS
CONFIRMED_COUNT=6
ATTEMPTS_TOTAL=104 REFUSED_TYPED=66 ACCEPTED=38 RAW_EXCEPTIONS=0

Lane identity: fresh READ-ONLY adversarial lane. No code under test was written by this
lane. Every claim below was reproduced by building a real run root with
`gate1.control.run_synthetic(spec, root)`, rewriting artifacts, repairing the
`artifact_manifest.json` entry digest (and `evaluation_envelope.ranking_artifact_digest`
whenever ranking rows changed), then calling `gate1.verify.verify_run(root)`.

Counting convention: `ATTEMPTS_TOTAL` counts every probe of every kind —
75 run-root `verify_run` probes, 14 direct in-process guard probes, 13 producer
`run_synthetic` probes. `REFUSED_TYPED` = a `Gate1Error` with a named `ErrorCode`.
`RAW_EXCEPTIONS` = any other exception escaping (0). Of the 38 ACCEPTED probes,
13 are legitimate controls (baseline, all four legitimate execution states, the canonical
mode, and the declared-material boundary probes), 2 are direct-call str-subclass
constructions that are unreachable from a run root, and 23 are the bypasses grouped under
the six confirmed defects below. `tests/gate1 -q` = **505 passed** at this SHA, so none of
these paths is covered by the existing suite.

## DESCRIPTOR_CLAIM_CLASS

`verify._verify_descriptors` (`src/gate1/verify.py:220-237`) refuses an `OBSERVED`
`fixture_kind` and per-row validates every descriptor. Inside the descriptor path the guard
holds under every attempt:

| probe | mutation | result |
|---|---|---|
| G1-2 | only `result.json.mode="OBSERVED"` | REFUSED `MODE_OUT_OF_SCOPE` |
| G1-3 | both descriptors `fixture_kind="OBSERVED"` | REFUSED `FIXTURE_KIND_MISMATCH` |
| G1-4 | one descriptor `fixture_kind="OBSERVED"` | REFUSED `FIXTURE_KIND_MISMATCH` |
| G1-5 | duplicate descriptor rows, one SYNTHETIC one OBSERVED | REFUSED `FIXTURE_KIND_MISMATCH` (per-row, order-independent) |
| G1-6 | `fixture_kind` omitted | REFUSED `INVALID_ARTIFACT_PAYLOAD` (schema `required`) |
| G1-7 | aliased key `fixtureKind` | REFUSED `INVALID_ARTIFACT_PAYLOAD` |
| G1-8 | `fixture_kind` nested in a modality tag | REFUSED `INVALID_ARTIFACT_PAYLOAD` |
| G1-9 / G1-10 | `"synthetic"` / `null` | REFUSED `INVALID_ARTIFACT_PAYLOAD` |
| G1-11 | `fixture_kind="OBSERVED"` in `candidate_outputs.jsonl` | REFUSED `INVALID_ARTIFACT_PAYLOAD` |

The claim class is **not** bound anywhere else, and the evaluation envelope is a live
claim channel in the same run: see **D1-D2** and **D1-D3** below.

## SYNTHETIC_RESOLUTION_BOUNDARY

`descriptors.validate_descriptor` (`src/gate1/descriptors.py:135-148`) refuses a non-null
`resolved_model` and any of the seven `*_status` fields set to `OBSERVED`:

| probe | mutation | result |
|---|---|---|
| G2-1 / I-5 | `resolved_model="gemini-2.5-pro"` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` |
| G2-2 | `model_status="OBSERVED"` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` |
| G2-3 / H-3..H-6 | `runtime_status`/`provider_status`/`backend_status`/`api_status`/`timing_status`/`validation_status` = `OBSERVED` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` |
| I-4 | real identities + `provider_status="OBSERVED"` | REFUSED `SYNTHETIC_RESOLUTION_FORBIDDEN` |

The declared material/treatment fields remain legitimately usable, as the repair's comment
claims (`descriptors.py:136-142`), and they can carry real-looking declared identities:

* **I-1/I-2 ACCEPTED** — `requested_model = "gemini-2.5-pro" / "gemini-3.0-ultra"` as the
  declared treatment axis, with `model_status="REQUESTED"`.
* **I-3 ACCEPTED** — additionally `provider_family="google"`, `provider_status="REQUESTED"`,
  `backend="vertex-ai-gemini"`, `backend_status="NOT_OBSERVED"`,
  `runtime="cuda-12.4-a100"`, `runtime_status="REQUESTED"`, `api_revision="v1beta-2026-09"`,
  `api_status="REQUESTED"`, `timing_semantics="provider server-side latency"`,
  `timing_status="NOT_OBSERVED"`; pins repaired so `comparison.json` stays consistent.

Boundary verdict: the guard's stated invariant (no **RESOLVED** identity, no **OBSERVED**
status) holds. A SYNTHETIC descriptor may still name a real provider/model/backend/runtime/API
stack as long as every `*_status` is `NOT_OBSERVED`/`REQUESTED` and `resolved_model` is
absent or `null` (G2-8 direct probe accepts an explicit `resolved_model: null`). That is the
C7-D1 channel deliberately left open by `110fcaf0`; the values assert a *request/declaration*,
not an observation, so this lane does not count it as a defect — but it is a residual risk the
parent should record, because `runtime`/`timing_semantics` are not semantically "requestable"
and their status fields are independently set to `REQUESTED`.

Direct-call residue (not reachable from a run root): a `str` subclass whose buffer is
`"OBSERVED"` but which overrides `__eq__`/`__ne__`/`__hash__` to compare as `"SYNTHETIC"`
passes both `row.get("fixture_kind") != "SYNTHETIC"` and `validate_descriptor`
(**G2-9 ACCEPTED**, `str(value) == 'OBSERVED'`). Unreachable through the artifact path: every
payload is produced by `canonical_json_loads`, which yields exact `str`. A non-`str` object
that `__str__`s to `SYNTHETIC` is refused **G2-10 `FIXTURE_KIND_MISMATCH`**.

## NONCLAIM

`verify._verify_result` (`src/gate1/verify.py:161-178`) now enforces exact equality with
`_SYNTHETIC_NONCLAIM`.

| probe | mutation | result |
|---|---|---|
| G3-1 | Cyrillic-і homoglyph in "fixture" | REFUSED `SYNTHETIC_NONCLAIM_VIOLATION` |
| G3-2 | trailing space | REFUSED `SYNTHETIC_NONCLAIM_VIOLATION` |
| G3-3 | upper-cased constant | REFUSED `SYNTHETIC_NONCLAIM_VIOLATION` |
| G3-4 | non-string (array) | REFUSED `SYNTHETIC_NONCLAIM_VIOLATION` |
| G3-10 | duplicate `synthetic_nonclaim` key in raw JSON | REFUSED `NON_CANONICAL_ARTIFACT_BYTES` (`canonical_json_loads` duplicate-key hook) |
| G3-5 | claim prose under an added result.json key | REFUSED `INVALID_ARTIFACT_PAYLOAD` (closed schema) |
| G3-6 | claim prose in a result.json *key* (`winner_note`) | REFUSED `SYNTHETIC_NONCLAIM_VIOLATION` |

`result.json` is now effectively closed (6 schema-constrained keys), so no prose channel
survives there. Claim prose **does** survive elsewhere: **G3-7/G3-8/G3-9 ACCEPTED** with
`label_version`, `comparison_id` and `capability_id` carrying
`"arm-a was superior; real gemini-2.5-pro performance was measured"`. This is the unclosed
residual of C7-D5 (see **D1-D6**).

## UNIVERSE_BINDING

`verify._require_binding_to_declared_universe` (`src/gate1/verify.py:579-635`) binds the arm
set, the candidate set of every ranking row, and the envelope identity. Refused as designed:

| probe | mutation | result |
|---|---|---|
| G4-2 | `arm_outputs` gains an arm absent from `comparison.arm_ids` | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-3 | duplicate arm row | REFUSED `INVALID_ARTIFACT_PAYLOAD` |
| G4-16 | ranking row for an undeclared arm | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-4 | `ranked_outputs` row for a query absent from `ranking_inputs` | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-5 | `ranking` list omits a scored candidate (subset) | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-6 | `ranking` list repeats a candidate | REFUSED `INVALID_ARTIFACT_PAYLOAD` (`uniqueItems`) |
| G4-7 | `ranking` list carries an undeclared candidate | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-8 | NFC-declared / NFD-scored candidate id | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-14 | envelope `arm_id` not a declared arm | REFUSED `RECOMPUTATION_MISMATCH` |
| G4-15 | `comparison.arm_ids` drops an arm | REFUSED `INVALID_ARTIFACT_PAYLOAD` |
| G4-17 | empty `candidate_outputs.jsonl` | REFUSED `NON_CANONICAL_ARTIFACT_BYTES` |

Accepted bypasses: duplicate candidate/descriptor identities (**D1-D4**), the unbound query
and reference universe (**D1-D3**), and the unbound arm↔treatment-level attribution
(**D1-D1**). A `str`-subclass id is unreachable from a run root (JSON yields exact `str`); the
direct-call form is recorded as G4-18 ACCEPTED, `kind=direct`.

## EXECUTION_STATUS_BINDING

`verify._require_execution_status_agrees_with_accounting` (`src/gate1/verify.py:511-545`)
closes the C5-D1 forged-PASS channel:

| probe | state | result |
|---|---|---|
| G5-2 | SUCCEEDED declared over all-FAILED accounting | REFUSED `RECOMPUTATION_MISMATCH` |
| G5-5 | SUCCEEDED declared, every unit QUARANTINED on NOT_RUN attempts | REFUSED `RECOMPUTATION_MISMATCH` |
| G5-3 | FAILED over fully executed accounting | REFUSED `RECOMPUTATION_MISMATCH` |
| G5-4 | NOT_RUN over executed accounting | REFUSED `RECOMPUTATION_MISMATCH` |
| G5-1 | SUCCEEDED over Succeeded accounting | ACCEPTED (legitimate control) |
| G5-6 | FAILED over all-FAILED accounting | ACCEPTED, outcome=FAIL (legitimate) |
| G5-7 | NOT_RUN over OMITTED/NOT_RUN accounting | ACCEPTED, outcome=NO_CONCLUSION (legitimate) |
| G5-9 | BLOCKED over OMITTED/BLOCKED accounting | ACCEPTED (legitimate) |
| **G5-8** | **BLOCKED over fully succeeded accounting** | **ACCEPTED, outcome=NO_CONCLUSION** |
| **G5-P-BLOCKED** | **`run_synthetic(spec(execution_status="BLOCKED"))`** | **ACCEPTED — the shipped producer emits it** |
| G5-P-FAILED / G5-P-NOT_RUN | producer cannot emit these over its Succeeded accounting | REFUSED `RECOMPUTATION_MISMATCH` |

`BLOCKED` is the one `ExecutionStatus` with no branch in the helper, so a fully executed,
fully succeeded accounting can be declared blocked and verify (see **D1-D5**). Separately,
`evaluation_envelope.stage_status="FAILED"` coexists with `result.json`
`execution_status="SUCCEEDED"`/`outcome="PASS"` (**H-13 ACCEPTED**).

## MODE_GUARD

`control.require_synthetic_mode` (`src/gate1/control.py:75-90`) now uses
`type(raw_mode) is not str`:

| probe | input | result |
|---|---|---|
| G6-1 / G6-S-2 | `"SYNTHETIC"` | ACCEPTED (canonical) |
| G6-2 / G6-S-3 | `"REAL"` | REFUSED `MODE_OUT_OF_SCOPE`, destination not created |
| G6-3 / G6-S-4 | `"synthetic"` | REFUSED, destination not created |
| G6-4 / G6-S-5 | `""` | REFUSED, destination not created |
| G6-5..G6-7 / G6-S-6..S-8 | `None`, `1`, `b"SYNTHETIC"` | REFUSED, destination not created |
| **G6-8 / G6-S-9** | `str` subclass `__eq__`→True/`__ne__`→False on `"SYNTHETIC"` | **REFUSED `MODE_OUT_OF_SCOPE`, destination not created** |
| G6-9 / G6-S-10 | same subclass claiming `"REAL"` | REFUSED, destination not created |

The C7-D6 bypass is closed and every canonical mode is refused before any path resolution or
directory creation. No defect.

## FALSIFIED_HYPOTHESES

* **"A SYNTHETIC run accepts an OBSERVED `fixture_kind`."** FALSIFIED — G1-3/G1-4/G1-5, all
  `FIXTURE_KIND_MISMATCH`, including the mixed duplicate-descriptor case (the per-row loop
  cannot be satisfied by pairing one SYNTHETIC row with one OBSERVED row).
* **"`fixture_kind` can be omitted, aliased, nested, cased away, or nulled."** FALSIFIED —
  G1-6..G1-10 `INVALID_ARTIFACT_PAYLOAD`; the shipped schema closes the row and every nested
  object.
* **"An OBSERVED claim in a non-descriptor *data* artifact is refused."** PARTIALLY
  FALSIFIED — `candidate_outputs.jsonl` refuses it (G1-11), but the evaluation envelope does
  not (D1-D2). The repair bound the claim class in `result.json` and descriptors only.
* **"`fixture_kind` can be a str subclass / a stringifying object."** NOT REACHABLE from a run
  root — every payload is decoded by `canonical_json_loads`, which yields exact `str`. The
  direct-call residue G2-9 (subclass whose buffer is `OBSERVED`, comparing as `SYNTHETIC`)
  passes both checks; G2-10 (non-str `__str__`-ing to `SYNTHETIC`) is refused.
* **"`resolved_model` / any `*_status="OBSERVED"` slips through for SYNTHETIC."** FALSIFIED —
  G2-1..G2-4, I-4, I-5, H-3..H-6 all `SYNTHETIC_RESOLUTION_FORBIDDEN`.
* **"`requested_model`, `provider_family`, `backend`, `runtime`, `api_revision`,
  `timing_semantics`, `canonical_representation_ref` became unusable."** FALSIFIED — I-1, I-2,
  I-3 ACCEPTED; the material/treatment contract is intact (and C4's treatment-axis round trips
  still pass in the suite).
* **"The nonclaim can be bypassed by homoglyph, whitespace, case, non-string, or duplicate
  key."** FALSIFIED — G3-1..G3-4, G3-10; exact equality is enforced.
* **"Claim prose can be smuggled into an added `result.json` field."** FALSIFIED — G3-5
  (closed schema) and G3-6 (key scan). `result.json` no longer offers a prose channel.
* **"Duplicate/foreign arms, undeclared queries, subset/duplicate/extra ranking candidates,
  and unicode-equivalent ids pass."** FALSIFIED — G4-2..G4-8, G4-14..G4-17;
  `uniqueItems` now type-aware, exact list equality against the recomputed ranking, and the
  arm/query key grid are all enforced.
* **"A forged SUCCEEDED status over failed/omitted accounting verifies (C5-D1)."**
  FALSIFIED — G5-2 and G5-5 are refused; the four legitimate states still verify (G5-1, G5-6,
  G5-7, G5-9).
* **"A str-subclass mode passes the guard (C7-D6)."** FALSIFIED — G6-8/G6-S-9 refused before
  any side effect.

## CONFIRMED_DEFECTS

### D1-D1 | SEVERITY=CRITICAL | FILE=src/gate1/comparison.py:158
- INVARIANT_AT_RISK: the preregistered per-arm treatment level must be the level the executed
  descriptor of that arm carries. `comparison.arm_ids[i]` and
  `comparison.treatment.values[i]` are index-aligned by construction in
  `control._comparison_document` and are read index-aligned by `validate_comparison`
  (`f"{field}@{spec.arm_ids[index]}"`), but `validate_comparison` compares treatment values as
  **sets** (`comparison.py:158-161`) and the arm set as a **set** (`verify.py:569`), so order
  is never bound.
- MATERIALIZED_CLAIM: a verified run can certify that arm *A* used treatment level *L*
  (e.g. that `arm-a` requested `gemini-2.5-pro` and `arm-b` `gemini-3.0-ultra`) while the
  executed capability records, or the preregistered arm order, say the opposite. The
  arm↔configuration attribution — the primary output of a one-axis capability comparison —
  is silently rewritable and verification endorses it.
- REPRODUCTION: `PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py` (G4-13) and
  `/tmp/d1/probe_d2.py` (H-7, H-8, H-9). Build a default run, then for H-7 swap the two rows
  of `capability_descriptors.jsonl`; for H-8 set
  `comparison.arm_ids=["arm-b","arm-a"]`; for H-9 additionally reverse
  `comparison.treatment.values`. Re-serialize and repair the `artifact_manifest.json` entry
  digests, then `verify_run`.
- OBSERVED: all three **ACCEPTED**, `outcome=PASS`. Persisted state after H-7:
  `comparison.treatment.values = [8fbb280b…a692 (arm-a), 4ee01650…5028 (arm-b)]` while
  `capability_descriptors.jsonl` row 0 is `{"capability_id":"cap-arm-b","config_digest":"4ee01650…5028"}`
  and row 1 is `{"capability_id":"cap-arm-a","config_digest":"8fbb280b…a692"}` — i.e.
  `treatment.values[0] == descriptors[0].config_digest` is **False** for both indices, and
  `verify_run` still returns `ACCEPTED (PASS)`.
- EXPECTED: `RECOMPUTATION_MISMATCH` (or `TREATMENT_VALUES_MISMATCH`) — the executed descriptor
  vector may not contradict the preregistered per-arm treatment vector.
- SUGGESTED_BOUNDED_FIX: in `validate_comparison`, replace the set comparison at
  `comparison.py:158-161` with an index-wise comparison
  (`_canonical(projections[i][axis]["value"]) == _canonical(spec.treatment.values[i])` for
  every `i`), and bind the arm order itself by requiring `spec.arm_ids` to equal the
  `arm_outputs.jsonl` row order (or by carrying an explicit `arm_id` on each descriptor).
  Add two regressions: descriptor-row swap and arm-order swap.

### D1-D2 | SEVERITY=IMPORTANT | FILE=src/gate1/descriptors.py:179
- INVARIANT_AT_RISK: `_verify_descriptors` binds the run's claim class to its descriptors,
  and `_verify_result` binds it to `result.json`; no other artifact of a SYNTHETIC run may
  assert an observed real-provider or real-provenance state.
- MATERIALIZED_CLAIM: a sealed SYNTHETIC run — whose `result.json` still carries the exact
  nonclaim — materializes "a real provider invocation returned SUCCESS/ESCALATED" and/or
  "real human reviewers adjudicated the frozen labels against a real canonical gold-label
  corpus". The run's own nonclaim explicitly disclaims provider and corpus claims.
- REPRODUCTION: `PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py` (G1-12, G1-13) and
  `/tmp/d1/probe_d2.py` (H-10, H-11, H-12). Add to `evaluation_envelope.json`
  `"provider_status":"SUCCESS"` (or `reviewer_refs:[{"unit_id":"u1"},{"unit_id":"u2"}]`,
  `gold_label_refs:[{"artifact_id":"labels-real-v9"}]`,
  `judgment_refs`/`adjudication_refs`), repair the manifest entry digest, `verify_run`.
- OBSERVED: all **ACCEPTED**, `outcome=PASS`. Persisted envelope:
  `{"arm_id":"arm-a",...,"provider_status":"SUCCESS","ranking_artifact_ref":{"artifact_id":"ranked_outputs"},"run_id":"synthetic-run-1","stage_status":"SUCCEEDED"}`,
  and separately with `"reviewer_refs":[{"unit_id":"u1"},{"unit_id":"u2"}]`.
  `validate_envelope` checks only that `provider_status` is a member of `ProviderStatus`
  (`SUCCESS/PARTIAL/FAILED/UNSUPPORTED/ESCALATED` — a vocabulary with no `NOT_OBSERVED`), and
  the evaluation-only label fields are permitted for `kind="evaluation"`
  (`descriptors.py:81-82,164-167`). Nothing binds either to the synthetic claim class.
- EXPECTED: typed refusal (e.g. `SYNTHETIC_RESOLUTION_FORBIDDEN` /
  `SYNTHETIC_NONCLAIM_VIOLATION`) when a SYNTHETIC run's evaluation envelope carries a
  non-absent `provider_status` or any `EVALUATION_ONLY_FIELDS` real-provenance ref.
- SUGGESTED_BOUNDED_FIX: in the synthetic run-shape verifier path, gate
  `provider_status`, `gold_label_refs`, `judgment_refs`, `reviewer_refs`,
  `adjudication_refs` and `label_version_ref` on the run's declared claim class
  (`manifest.run_shape`/`result.json.mode`), failing with a named code; keep them available
  for a future real run shape. Add one regression per field.

### D1-D3 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:594
- INVARIANT_AT_RISK: the sealed ranking covers exactly the declared query universe and the
  evaluation envelope's declared references resolve to the run's own artifacts
  (`comparison.py` docstring; the guard's stated purpose at `verify.py:579-587`).
- MATERIALIZED_CLAIM: the query universe is declared only by `ranking_inputs.jsonl` itself, so
  a re-digested run can relabel, drop or add queries (e.g. keep only the queries where the
  treatment won) and verify; and the envelope may declare a query universe, capability and
  coverage/failure evidence that no other artifact of the run contains.
- REPRODUCTION: `PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py` (G4-9..G4-12) and
  `/tmp/d1/probe_d2.py` (H-14). G4-9 relabels `q2`→`q9` in both `ranking_inputs.jsonl` and
  `ranked_outputs.jsonl` and rebinds `ranking_artifact_digest`; G4-11 sets
  `envelope.query_refs=[{"query_id":"q-ghost"}]`; G4-12 sets
  `envelope.capability_ref={"capability_id":"cap-nonexistent"}`; H-14 adds
  `coverage_refs`/`failure_refs` naming absent artifacts. Repair the manifest digests.
- OBSERVED: all five **ACCEPTED**, `outcome=PASS`. G4-9 persists ranking/ranked rows over
  `{q1,q9}` with the envelope still sealing them, and no artifact records `q2`; G4-10 shows
  `query_refs=[q1,q2]` coexisting with a ranking over `{q1,q9}`. `query_ids` is derived from
  `ranking_inputs.jsonl` (`verify.py:594-599`) — the artifact being checked declares the
  universe it is checked against — and the envelope binding at `verify.py:632-635` reads only
  `comparison_id` and `arm_id`. `query_refs` is a declared `COMMON_ENVELOPE_FIELDS` member
  (`descriptors.py:76`) and is never consulted.
- EXPECTED: `RECOMPUTATION_MISMATCH` when `ranking_inputs`, `ranked_outputs` and a frozen
  query declaration disagree, and `DANGLING_ARTIFACT_REFERENCE` (or equivalent) for
  `query_refs`/`capability_ref`/`coverage_refs`/`failure_refs` naming ids the run does not
  declare.
- SUGGESTED_BOUNDED_FIX: add a frozen query universe to a pre-evaluation artifact (e.g.
  `comparison.json.query_ids`, or `query_ids` on `frozen_population.json`) and require
  `{ranking_inputs queries} == {ranked_outputs queries} == declared`;
  then resolve every typed ref in `validate_envelope` against the registry's declared
  artifact ids and descriptor `capability_id` set (extends the C2-D5 suggestion).

### D1-D4 | SEVERITY=MINOR | FILE=src/gate1/verify.py:553
- INVARIANT_AT_RISK: a declared universe is a set of *distinct* identities; the arm branch of
  `_declared_universe` enforces distinctness (`verify.py:564-565`) but the candidate and
  descriptor branches do not.
- MATERIALIZED_CLAIM: the run declares the same candidate twice (or two arms under the same
  `capability_id`/`capability_revision`) and the verifier collapses the duplicates, so the
  artifact row count and the certified universe disagree.
- REPRODUCTION: `PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py` (G4-1) plus
  `PYTHONPATH=src .venv-gate1/bin/python - <<'PY'` with
  `/tmp/d1/harness.py` mutations J-1/J-2 (set `descriptors[1].capability_id` resp.
  `.capability_revision` equal to `descriptors[0]`'s).
- OBSERVED: **ACCEPTED**, `outcome=PASS`. Persisted
  `candidate_outputs.jsonl = [{"candidate_id":"c1"},{"candidate_id":"c1"},{"candidate_id":"c2"},{"candidate_id":"c3"}]`;
  `_declared_universe` builds `frozenset(str(row["candidate_id"]) ...)` with no length check
  (`verify.py:553`), and `descriptor_ids` is collected but never used.
- EXPECTED: `INVALID_ARTIFACT_PAYLOAD` ("declares a duplicate candidate" / duplicate
  `capability_id`), mirroring the arm check.
- SUGGESTED_BOUNDED_FIX: add `if len(candidate_ids) != len(candidates)` and
  `if len(descriptor_ids) != len(descriptors)` refusals next to the existing arm check at
  `verify.py:564-565`.

### D1-D5 | SEVERITY=MINOR | FILE=src/gate1/verify.py:538
- INVARIANT_AT_RISK: `_require_execution_status_agrees_with_accounting` exists so that
  "execution_status reports what the attempt did ... and may not contradict the accounting";
  every `ExecutionStatus` member needs a branch or a documented exemption.
- MATERIALIZED_CLAIM: a run whose every unit executed and succeeded can be declared
  `BLOCKED` and verify as `NO_CONCLUSION` — a completed, fully accounted outcome can be
  suppressed by relabelling the run blocked. The same envelope can simultaneously declare
  `stage_status="FAILED"` while `result.json` declares `SUCCEEDED`/`PASS`.
- REPRODUCTION: G5-8 in `PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py` (rewrite
  `result.json`/`evaluation_report.json` execution_status to `BLOCKED`, outcome
  `NO_CONCLUSION`, recompute the report digest) and G5-P-BLOCKED (no mutation at all:
  `run_synthetic(spec(execution_status="BLOCKED"), dest)`); H-13 in `probe_d2.py`
  (`stage_status="FAILED"`).
- OBSERVED: **ACCEPTED** in all three. Persisted `result.json`:
  `{"execution_status":"BLOCKED","mode":"SYNTHETIC","outcome":"NO_CONCLUSION",...}` while
  `unit_dispositions.jsonl` records `{"attempts":[{"attempt_id":"attempt-u1","execution_status":"SUCCEEDED"}],"disposition":"SUCCEEDED",...}`
  for both units. The helper has branches for `SUCCEEDED`, `FAILED` and `NOT_RUN` only
  (`verify.py:527,538,542`); `BLOCKED` falls through. H-13 persisted envelope has
  `"stage_status":"FAILED"` with result `"execution_status":"SUCCEEDED","outcome":"PASS"`.
- EXPECTED: `RECOMPUTATION_MISMATCH` for a `BLOCKED` declaration over an accounting that
  records executed attempts (or a derived-status rule as C5-D1 suggested), and a
  `stage_status`/`execution_status` agreement check.
- SUGGESTED_BOUNDED_FIX: add an `elif status is ExecutionStatus.BLOCKED:` branch mirroring
  `NOT_RUN` (refuse when `executed` is true, or when
  `summary.succeeded + summary.quarantined == summary.planned_denominator`), and compare
  `envelope["stage_status"]` against `result["execution_status"]` in
  `_require_binding_to_declared_universe`.

### D1-D6 | SEVERITY=IMPORTANT | FILE=src/gate1/verify.py:161
- INVARIANT_AT_RISK: no artifact of a synthetic run may carry winner/superiority/
  real-performance claim language (C7-D5). The `d89c6ed7` repair made the `result.json`
  nonclaim an exact constant but left the cross-artifact claim-language channel open.
- MATERIALIZED_CLAIM: a verified SYNTHETIC run whose artifacts read
  `"arm-a was superior; real gemini-2.5-pro performance was measured"` in
  `frozen_evaluation_inputs.label_version`, and the same prose is returned inside
  `VerifiedRun.report["label_version"]` — the verifier itself propagates unvalidated claim
  prose in its verified output. `comparison_id` and `capability_id` carry claim prose equally
  freely.
- REPRODUCTION: G3-7/G3-8/G3-9 in `PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py`
  — set `label_version` (and the matching `evaluation_report.label_version`, recomputing the
  report digest), `comparison_id` (plus the envelope copy), or `capability_id`, repair the
  manifest digests, `verify_run`.
- OBSERVED: all three **ACCEPTED**, `outcome=PASS`. `verified.report["label_version"] ==
  "arm-a was superior; real gemini-2.5-pro performance was measured"`; persisted
  `frozen_evaluation_inputs.json` carries the same string. `_verify_result`
  (`verify.py:161-178`) scans only `result.json`; `_CLAIM_TERMS`/`_REAL_CLAIM_TERMS` appear
  nowhere else in `src/`.
- EXPECTED: typed `SYNTHETIC_NONCLAIM_VIOLATION` for claim language in any free-text field of
  any artifact, as C7-D5 required.
- SUGGESTED_BOUNDED_FIX: apply the claim-term scan to every string leaf of every payload
  (reuse `verify._walk`) rather than only `result.json`, and either validate or stop
  propagating `label_version` into `VerifiedRun.report`.

## EVIDENCE

Probe roots and scripts (all outside the repo):

```
/tmp/d1/harness.py     run_synthetic -> mutate -> re-serialize -> repair manifest entry digest + ranking digest -> verify_run
/tmp/d1/probe_d1.py    groups DESCRIPTOR_CLAIM_CLASS, NONCLAIM, UNIVERSE_BINDING, EXECUTION_STATUS_BINDING, MODE_GUARD (56 verify + 14 direct + 13 producer probes)
/tmp/d1/probe_d2.py    corrected boundary, arm<->level index binding, envelope claim channels (14 probes)
/tmp/d1/probe_d3.py    declared-material boundary, legitimate usage (5 probes)
/tmp/d1/results*.json  raw per-probe records (id, group, name, outcome, detail)
```

```
cd /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-j
PYTHONPATH=src:experiments .venv-gate1/bin/python -m pytest tests/gate1 -q      # 505 passed
PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d1.py
PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d2.py
PYTHONPATH=src .venv-gate1/bin/python /tmp/d1/probe_d3.py
```

Digest-repair primitive used by every run-root mutation (the only write the harness makes,
against `/tmp` run roots):

```python
enc = {p: encode(p, payloads[p]) for p in ENCODING if p != "artifact_manifest.json"}
manifest = payloads["artifact_manifest.json"]
by_path = {e["path"]: dict(e) for e in manifest["entries"]}
for path, data in enc.items():
    by_path[path]["digest"] = hashlib.sha256(data).hexdigest()      # repair entry digest
    (root / path).write_bytes(data)
manifest["entries"] = [by_path[e["path"]] for e in manifest["entries"]]
(root / "artifact_manifest.json").write_bytes(canonical_json_bytes(manifest))
# and when ranking rows changed:
payloads["evaluation_envelope.json"]["ranking_artifact_digest"] = sha256_hex(payloads["ranked_outputs.jsonl"])
```

Totals: 104 probes, 66 REFUSED_TYPED, 38 ACCEPTED, 0 RAW_EXCEPTIONS. ACCEPTED split:
13 legitimate controls (G1-1, G2-7, G2-8, G5-1, G5-6, G5-7, G5-9, G5-P-SUCCEEDED, G6-1,
G6-S-2, I-1, I-2, I-3), 2 unreachable direct-only str-subclass constructions (G2-9, G4-18),
and 23 defect acceptances: D1-D1 ×4 (G4-13, H-7, H-8, H-9), D1-D2 ×5 (G1-12, G1-13, H-10,
H-11, H-12), D1-D3 ×5 (G4-9, G4-10, G4-11, G4-12, H-14), D1-D4 ×3 (G4-1, J-1, J-2),
D1-D5 ×3 (G5-8, G5-P-BLOCKED, H-13), D1-D6 ×3 (G3-7, G3-8, G3-9).

Prior-art overlap (all still open after the named repairs): D1-D1 is order-level residual of
C2-D3 (whose fix bound arm identity as a set, `f867f689`); D1-D2 extends C7-D2 (whose fix,
`110fcaf0`, bound only descriptors + `result.json`); D1-D3 is the residual explicitly left by
C2-D4 ("record a declared query universe or state the residual explicitly") plus C2-D5
(dangling envelope refs, MINOR); D1-D5 is the `BLOCKED` residual of C5-D1 (whose fix,
`d3f49aaa`, closed the forged-SUCCEEDED direction); D1-D6 is C7-D5, unclosed by `d89c6ed7`.

Repo state under test: `ce397ddb` (docs-only commit adding C1–C7 memos; the guards under test
land in `110fcaf0`, `f867f689`, `d3f49aaa`, `d89c6ed7`, `167f5a14`). No repo file was created,
modified or deleted by this lane except this memo.
