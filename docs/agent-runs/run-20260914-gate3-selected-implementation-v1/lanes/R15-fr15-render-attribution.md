# Lane R15-fr15-render-attribution

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R15-fr15-render-attribution` |
| Kind | RED (tests only; no production/schema/test-edits outside the two owned paths) |
| FR scope | FR-15 (BLOCKER) — rendered-output mapping, reverse round trip, full Task-36 chain |
| Exact base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R15-fr15-render-attribution` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R15-fr15-render-attribution` |
| Head SHA after commit | recorded in the final chat reply (this memo + the RED module) |
| Runtime observed | `Python 3.14.7 (main, Aug 5 2026, 10:29:49) [Clang 21.0.0]`, macOS Darwin 25.6.0 arm64 |
| Only writable paths used | `tests/gate3/test_fr15_full_chain.py` (create), this memo |

## 2. Scope and question answered

I was asked to author the FR-15 RED module: (R9) rendered-output attribution must be measured from
the bytes actually written so a mutated output file is detected; (R7) the render adapter must admit
only authorized synthetic/non-production input and fail closed on production leakage as a *checked*
condition; the full Task-36 chain `fixture → refinement → synthetic decision → plan → placement →
render → mapping → reverse resolution → verifier → technical QC → receipt` must be executable and
must satisfy T10 while remaining synthetic; plus adversarial wrong-mapping / wrong-source /
wrong-stream / incomplete-verification / incomplete-QC / receipt-mismatch cases, classified honestly
as authored or `BLOCKED_ON(FR-nn)`. I did **not** touch production code, did **not** edit any
root-reserved existing test module, did **not** create a schema file (R-02.g.2), did **not** spawn
subagents, and did **not** use the network. All fixtures are in-process synthetic ISO-BMFF bytes.

## 3. Authority read

Read at base SHA `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

1. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` (all; §2
   absolute rules, §4 RED acceptance, §6 memo format).
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L10-render-e2e-chain.md`
   (all; §4 observed chain, §6 R1–R9 designs, §7 write-collision table).
3. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2, §4 FR-15, §6, §8, §10, §11 RT-03.
4. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md`
   §R-02.b and §R-02.g.1/.2/.3 (binding).
5. `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` — grep `Task 35`/`Task 36`;
   read only lines 6365-6656.
6. Scoped instructions: `AGENTS.md`, `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`.

Binding acceptance, verbatim (`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:138-142`):

> ### FR-15 — Rendered-output mapping, reverse round trip and full Task-36 chain
> **Severity:** BLOCKER
> **Affected:** `render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py`, `test_render_roundtrip.py`, `test_m3_end_to_end.py`, related schemas.
> **Required result:** synthetic/non-production render emits attributable mapping and reverse resolution; full chain executes source refinement → decision → plan → placement → render → mapping → reverse mapping → verifier → technical QC → receipt.
> **Acceptance:** honest synthetic chain satisfies T10 and remains synthetic; wrong mapping/source/stream, incomplete verification/QC, or production leakage fail closed.

Root ruling, verbatim (`R-02-cross-fr-rulings.md:227-240`):

> **Ruling: re-measure the output bytes.** The render adapter must return an attribution whose digest is computed over the bytes actually written, and FR-15's GREEN must include a tamper-detection RED (R9) proving a mutated output file is not accepted. A declared `production_eligible=False` literal is also insufficient: production leakage must be a **checked admission condition**, not a self-declared constant

> **Ruling: FR-15 creates no new `schemas/gate3/*.json` file in Epoch 1.**

> **Ruling: no widening in Epoch 1.** … Technical QC for the rendered output is expressed through the refinement-shaped attestation plus the mapping artifact that connects the rendered hop back to the attested source subjects. FR-15 must therefore make the rendered artifact traceable: the `timeline_to_rendered` mapping artifact's `parents` chain must reach the attested refinement/placement artifacts

Contract §6 `:170`: "FR-01/02/04/06/07/11/13/14 precede FR-15." §11 RT-03 `:246-247` names the
exact chain order executed by test `c1`.

## 4. Observed facts

All commands are `cd <worktree> && PYTHONPATH=src python3 …`.

- **F1 — baseline suite green before the RED module.** `python3 -m unittest discover -s tests/gate3
  -p 'test_*.py'` → `Ran 79 tests … OK (skipped=1)`.
- **F2 — the renderer is one orphan function.** `src/gate3/render_adapter.py` contains only
  `render_synthetic` (lines 3-6); `render_adapter.py:4` computes
  `blob=b"G3RENDER\0"+sha256(src).digest()+meta` and writes that envelope as the "rendered" file,
  and `:6` returns `"digest": sha256(blob)` plus a self-declared `"production_eligible": False`.
  `grep -rn "render_synthetic\|SyntheticRenderAdapter" src tests scripts` → only
  `render_adapter.py:3`, `test_render_roundtrip.py:3,7` (no chain caller).
- **F3 — R9 defect observed (probe `/tmp/r15probe/p1.py`).** With the honest fixture:
  `keys: ['artifact_id','artifact_type','digest','mapping_artifact_ref','parents','path','producer_attempt_id','production_eligible','time_domain']`;
  `digest==sha256(file): True`; after overwriting the output,
  `claimed: 9ff38521264a82b7  file now: b9c610cf08e2456d`. The digest momentarily matches the file's
  bytes, but **no `gate3.*` symbol re-measures it** — `module attrs: ['hashlib','json','pathlib','render_synthetic']`
  — so the artifact record is trusted after mutation and the measured output identity
  (`byte_count`/`digest_algorithm`) is absent. This is FR-15-owned; R-02.g.1 mandates the re-measure.
- **F4 — R7 leakage observed (probe `/tmp/r15probe/p1.py`).**
  `(a) non-fixture bytes accepted: synthetic_render prod: False scope field: None`;
  `(b) inverted interval+empty refs accepted`; `(c) bogus placement accepted` (all three produced an
  artifact, i.e. `ValueError not raised`).
- **F5 — chain stops at plan.** `tests/gate3/test_m3_end_to_end.py:12-14` runs fixture → timing →
  refine → `run_verification` (`AGREE`) → decision → plan with `placements=['p1']` → asserts
  `real_authority_eligible` False. No placement/render/mapping/reverse/QC/receipt step exists.
  `SyntheticRenderAdapter` is absent: `hasattr(render_adapter,'SyntheticRenderAdapter') → False`
  (probe `/tmp/r15probe/p2.py`).
- **F6 — wrong-subject technical QC passes (probe `/tmp/r15probe/p2.py`).** With a real AGREE
  attestation whose `subject_assertion_refs == ['ref_26e0ded0a1cd79a5']`, a `QCReport` keyed on
  `artifact_id='art_rendered_1'` with that refinement as support returns
  `qc.status (rendered artifact, refinement attestation): PASS`. `src/gate3/qc.py:19` only
  set-intersects subjects with support refs and never compares `artifact_id`.
- **F7 — wrong stream reaches DISAGREE (probe `/tmp/r15probe/p3.py`).** `refine(..., stream_index=7)`
  is accepted; `run_verification` returns `agreement: DISAGREE`, observation
  `stream matches: False claimed 7 measured 0`. Nothing downstream consumes it.
- **F8 — receipt has no render/QC inputs (probe `/tmp/r15probe/p2.py`).**
  `build_receipt params: ['candidate_sha','suite_command','passed','verifier_report_path','container_measurement_path','resource_evidence_path','subject_ref','discriminating_report_path','expected_verifier_attempt_id','control_container_path','fixture_container_path','out_dir','gate0_suite_executed']`
  (`src/gate3/receipt.py:30`).
- **F9 — forged residual accepted as exact (probe `/tmp/r15probe/p2.py`).**
  `MappingArtifact(hop=timeline_to_rendered, method='piecewise',
  params={'segments':[{'rendered':[0,50],'timeline':[999,1049]}]}, residual=0, validated_sample=(10,))`
  → `forged residual validate_hop: exact` (`src/gate3/mapping.py:21-24`).
- **F10 — T10 controls.** `design of the honest control`: identity + `validated_sample=(0,10)` +
  `residual=0` → `exact`; empty sample → `unverified`; `residual=3` → `quantized`.
- **F11 — RED module measured on base.**
  `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr15_full_chain -v` →
  `Ran 17 tests in 0.040s` / `FAILED (failures=11)`. No errors, no import failures, no typos.
- **F12 — rest of the suite unaffected.**
  `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` →
  `Ran 96 tests in 0.109s` / `FAILED (failures=11, skipped=1)` = the 79 pre-existing tests (1
  pre-existing skip) plus this lane's 17. Every failure is inside `test_fr15_full_chain`.

## 5. Analysis

OBSERVED (numbered, evidence above):

1. **R9 is real and FR-15-owned, but narrower than a naive "digest mismatch" reading.** The base
   digest happens to equal `sha256(written file)` at render time (F3), so the honest defect is the
   *absent measurement and re-validation* plus the missing measured output identity — exactly
   R-02.g.1's "re-measure the output bytes". Authored as two REDs (`r9_*`), neither of which fails by
   import error.
2. **R7 is real and independent.** All three L10 probe behaviours reproduce (F4). Authored as five
   base-expressible REDs plus one checked-admission RED that needs the FR-15 adapter to exist.
3. **The full chain does not exist (F5).** `c1` stops at `AssertionError: unexpectedly None : FR-15
   chain incomplete … stops at placement` — the intended authority reason, not an import error.
4. **Technical QC subject binding is broken (F6).** `a2` reproduces L10 `probeE` D2 exactly.
5. **Wrong-stream verifier half already works (F7); the end-to-end gate does not exist.** `a3` is an
   ALREADY_PASSES control; the receipt half is BLOCKED_ON(FR-06/FR-07).
6. **INFER (labelled):** the FR-15 GREEN that satisfies these tests is the Task-35
   `SyntheticRenderAdapter` (declared identity, `render(plan)`, `resolve_output_frame`) extended with
   an output-byte re-measurement and checked synthetic admission, plus wiring into the Task-36 chain
   and FR-07's receipt. This is inference from Task 35/36 + R-02.g; the tests state observable
   requirements, not implementation shape.

Per-requirement status @ base SHA (from L10 §5, re-confirmed by F3–F10): T35-1/T35-2/T35-3
MISSING; T35-4 PARTIAL (no `scope`/`byte_count`/`digest_algorithm`/`coordinate_domain`; type is
`synthetic_render` not `rendered_output`); T35-5 PARTIAL/self-declared; T35-6 PARTIAL; T36-1/2/3/5/7
GREEN; T36-4/T36-6/T36-9 MISSING; T36-8 GREEN at unit level; FR-15 NOT MET. FR-04 (`validate_hop`,
F9), FR-14 (QC per-item coverage, F6) and FR-07 (receipt binding, F8) remain unmet and precede FR-15.

## 6. Deliverable detail

New module: `tests/gate3/test_fr15_full_chain.py` (17 tests). RED = 11, ALREADY_PASSES = 6, errors = 0.

### 6.1 RED designs and observed failures (verbatim)

Command: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fr15_full_chain -v`

| # | Test | Synthetic setup | Assertion | Observed failure text (verbatim) |
| --- | --- | --- | --- | --- |
| R9-a | `RenderedOutputAttributionTests.test_r9_render_attribution_records_the_measured_output_bytes` | `generate_fixture('cfr_4s_shape')`; `render_synthetic(source_path=…, out_path=…/rendered.bin, placement={placement_id:p1,timeline_start_ticks:0,timeline_end_ticks:50,source_interval:(0,50)}, mapping_artifact_ref='map1', producer_attempt_id='att1')` | `artifact['digest'] == sha256(written file)`; `artifact['byte_count'] == len(written)`; `artifact['digest_algorithm'] == 'sha256'`; digest ≠ `sha256(source bytes)` | `AssertionError: None != 222 : R-02.g.1: the rendered attribution must record the measured byte count of the bytes actually written (Task 35 artifact shape); a mutated output file currently leaves the record untouched` |
| R9-b | `…test_r9_mutated_output_file_is_not_accepted` | honest render, then `output.write_bytes(b"TAMPERED-RENDER"+original[15:])` | an integrity re-measurement entry point exists; honest output is not rejected; tampered output raises `ValueError` | `AssertionError: unexpectedly None : R-02.g.1: no rendered-output integrity re-measurement exists, so a mutated output file is still accepted; the render attribution must be re-measurable from the bytes on disk and fail closed on mismatch` |
| R7-a | `SyntheticAdmissionTests.test_r7_non_fixture_bytes_are_not_admitted` | `b"NOT-ISO-BMFF"*50` written to scratch | `render_synthetic(...)` raises `ValueError` | `AssertionError: ValueError not raised` |
| R7-b | `…test_r7_inverted_interval_is_rejected` | honest fixture; `placement=_plan_segment(start=50,end=0)` | `ValueError` | `AssertionError: ValueError not raised` |
| R7-c | `…test_r7_empty_provenance_refs_are_rejected` | honest fixture; `mapping_artifact_ref=''`, `producer_attempt_id=''` | `ValueError` | `AssertionError: ValueError not raised` |
| R7-d | `…test_r7_unrecognized_placement_shape_is_rejected` | honest fixture; `placement='NOT_A_PLACEMENT'` | `ValueError` | `AssertionError: ValueError not raised` |
| R7-e | `…test_r7_render_artifact_carries_checked_synthetic_scope` | honest render | `scope=='SYNTHETIC_FIXTURE'`, `render_kind=='SYNTHETIC_TEST_HARNESS'`, `adapter_id=='gate3.synthetic-render.v0'`, `production_eligible is False`, `artifact_type=='rendered_output'` | `AssertionError: None != 'SYNTHETIC_FIXTURE' : R-02.g.1/R-02.g.2: the render record must declare the checked synthetic admission scope it was admitted under; no scope field exists today` |
| R7-f | `…test_r7_production_scoped_plan_is_refused` | plan `{placements:[_plan_segment()], plan_scope:'REAL', production_eligible:True}` | adapter `render(plan)` raises `ValueError` | `AssertionError: unexpectedly None : R-02.g.1: no synthetic render adapter exists to enforce production admission as a CHECKED condition rather than a self-declared production_eligible literal` |
| C1 | `FullChainTests.test_c1_full_task36_chain_fixture_to_receipt` | fixture → timing → refine → `run_verification` (AGREE) → synthetic decision → `EditPlanRevision(plan_scope='SYNTHETIC_FIXTURE')` → `TimelinePlacement('p1',…,0,50,…)` → adapter `render` → mapping `validate_hop=='exact'` → output-byte digest → `resolve_output_frame(out,10)` → `timeline_tick==10`, `source_interval==(0,50)` → mapping parents reach the attested refinement → `QCReport(status=='PASS')` → `build_receipt(m3_would_be_claimable is False)` | the chain executes every RT-03 stage, stays synthetic, satisfies T10 | `AssertionError: unexpectedly None : FR-15 chain incomplete: no SyntheticRenderAdapter exists, so the Task-36 chain stops at placement and never executes render -> mapping -> reverse mapping -> technical QC -> receipt` |
| A1 | `AdversarialTests.test_a1_reverse_resolution_rejects_mapping_contradicting_rendered_output` | honest render, then `out['mapping']` replaced by a piecewise mapping declaring `rendered [0,50] → timeline [999,1049]`, `residual=0`, `validated_sample=(10,)` | `resolve_output_frame(out,10)` raises `ValueError` | `AssertionError: unexpectedly None : FR-15 chain incomplete: no reverse-resolution surface exists, so a mapping that contradicts the rendered segments cannot be refused (BLOCKED_ON(FR-04) for the residual recomputation itself)` |
| A2 | `…test_a2_technical_qc_of_rendered_artifact_needs_matching_verifier_subject` | real AGREE attestation over refinement; `QCReport('fr15_qc_render','art_rendered_1','technical',[…PASS MEASURED…],supporting_evidence_refs=[refinement_id],verifier_attestation=att)` | `qc.status != 'PASS'` | `AssertionError: 'PASS' == 'PASS' : R-02.g.3: a technical PASS keyed on a rendered artifact whose verifier attestation covers only an unrelated refinement must be refused` |

### 6.2 ALREADY_PASSES (6 — anti-over-rejection controls, green before and after GREEN)

| Test | What it protects |
| --- | --- |
| `SyntheticAdmissionTests.test_r7_honest_catalog_fixture_still_renders` | an honest `generate_fixture` source must still render; `production_eligible is False` |
| `FullChainTests.test_c2_chain_evidence_remains_synthetic` | synthetic decision/plan carry no real authority; `plan_scope=='SYNTHETIC_FIXTURE'`; `export_eligible is False` |
| `FullChainTests.test_c3_real_plan_cannot_pin_a_synthetic_principal` | a REAL plan pinning a synthetic principal still raises `ValueError` (Task 36) |
| `AdversarialTests.test_a3_wrong_stream_attestation_cannot_support_a_technical_pass` | wrong-stream refinement already reaches `DISAGREE`; `may_consume_for_pass` is False even though `attestation_covers` is True |
| `AdversarialTests.test_a4_fabricated_attestation_cannot_support_a_pass` | a two-key `{"agreement","independent_of_producer"}` dict is not verifier-produced; QC is `BLOCKED` |
| `AdversarialTests.test_a5_t10_exactness_requires_sample_and_zero_residual` | T10 exactness still requires exact-rational eligibility **and** measured zero residual: `exact` / `unverified` / `quantized` |

### 6.3 BLOCKED_ON register (7 — not authored as RED, not counted as proven RED)

1. **BLOCKED_ON(FR-04)** — T10 residual recomputation. Intended assertion:
   `self.assertNotEqual(validate_hop(m), "exact")` for the F9 mapping, with `residual` recomputed
   from the replayed sample. Not authored: `validate_hop` semantics are FR-04-owned
   (`src/gate3/mapping.py`, L10 §7 write-collision) and FR-04 may legitimately change the exactness
   derivation; asserting a specific recomputation shape would be speculative. The FR-15-owned half
   (reverse resolution refusing the lie) is authored as A1.
2. **BLOCKED_ON(FR-01)** — wrong-source named-byte authority. Intended assertion: the
   `timeline_to_rendered` mapping's `parents` must equal the rendered artifact's recorded source
   digest, else `resolve_output_frame` raises `ValueError`. FR-15's own half is covered by R7-a.
3. **BLOCKED_ON(FR-06/FR-07)** — wrong stream must never reach a claimable receipt. Intended
   assertion: from the persisted wrong-stream verifier report,
   `receipt["m3_would_be_claimable"] is False` and `receipt["m3_blocked_by"]` names the stream
   identity gate. The verifier half is authored (A3, ALREADY_PASSES).
4. **BLOCKED_ON(FR-07)** — receipt positive binding. Intended assertion: on the honest full chain
   with the persisted technical-QC report and rendered-artifact attribution,
   `build_receipt(...)["m3_would_be_claimable"] is True` and `["m3_blocked_by"] is None`. Not
   authored: `build_receipt`'s post-FR-07 accepted evidence arguments are not frozen (F8). The base
   expresses only the negative direction, asserted in C1.
5. **BLOCKED_ON(FR-11)** — immutable/versioned plan chain and exact decision/refinement/source
   cross-links for the placement → render linkage (contract §6).
6. **BLOCKED_ON(FR-13)** — render input must refuse overlapping same-track placements (L10 R8,
   `probeG.py`: `[0,100)` and `[50,150)` accepted). Intended assertion: `ValueError` from the FR-15
   render surface. Not authored: the invariant's fix is FR-13-owned in `placement.py`/`plan.py` and
   FR-13 may change the plan's placement typing.
7. **BLOCKED_ON(FR-14)** — full per-item technical-QC admissibility (R-02.b `support_records`).
   A2 asserts only the base-expressible `status != "PASS"`; the complete per-item rule is FR-14's,
   and C1 constructs QC conditionally so it adopts the R-02.b shape once FR-14 is integrated.

## 7. Owned paths actually changed

- `tests/gate3/test_fr15_full_chain.py` (created — the RED module)
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R15-fr15-render-attribution.md` (this memo)

No other path was written. No existing test module, production file, or schema was touched. No
scratch file was left in the repo (probes lived in `/tmp/r15probe/`).

## 8. Candidate-B mapping

Not applicable. Contract §5 (`:159`) lists "none to renderer/full chain"; R-02.e confirms B (`5a983d14`)
contributes nothing under `src/gate3/**` or `tests/gate3/**`. No B-derived renderer or reverse-mapping
artifact was used; the forbidden `gate3_challenger_b` namespaces are untouched.

## 9. Risks / NOT_OBSERVED

- **ASSUMED INTERFACE (INFER, not authority; GREEN must reconcile):**
  1. `gate3.render_adapter.SyntheticRenderAdapter` with `adapter_id=='gate3.synthetic-render.v0'`,
     `render_kind=='SYNTHETIC_TEST_HARNESS'`, `production_renderer_selected is False`,
     `render(plan) -> {"artifact","mapping","segments","rendered_frame_count"}` and
     `resolve_output_frame(out, tick) -> {"coordinate_domain","timeline_tick","source_interval",…}`
     — taken from Task 35 Step 3 / Task 36 Step 1.
  2. Integrity re-measurement entry point: the test accepts any of
     `verify_rendered_output`, `validate_rendered_output`, `revalidate_rendered_output`,
     `re_measure_rendered_output`, `verify_output`, `validate_output` as a module-level function or
     adapter method; tampered output must fail closed with `ValueError`, matching the module's
     existing `ValueError` validation convention. Canonical intent:
     `gate3.render_adapter.verify_rendered_output(artifact)`. The adapter file is wholly FR-15-owned,
     so this is not a prerequisite-FR interface.
  3. `render(plan)` must refuse a plan whose `plan_scope != "SYNTHETIC_FIXTURE"` or whose
     `production_eligible` is truthy (R-02.g.1 "checked admission condition").
  4. Render artifact fields `scope`, `adapter_id`, `render_kind`, `digest_algorithm`, `byte_count`,
     `artifact_type=='rendered_output'` (Task 35 Step 3 + R-02.g.1/.2). Per R-02.g.2 the attribution
     rides the existing `mapping_artifact` (`timeline_to_rendered`) + render return record + receipt
     digest fields; **no thirteenth schema is created**, and the module never asserts one.
  5. `mapping.parents` for `timeline_to_rendered` must reach the attested placement/refinement
     (R-02.g.3 traceability).
  6. `QCReport` gains R-02.b's optional `support_records` / `source_content_digest`; C1 detects them
     by `dataclasses.fields` so it neither requires nor forbids them on the base.
- **NOT_OBSERVED:** any real/protected media, provider/model/cloud call, production renderer, or
  real editorial execution. All bytes are in-process synthetic ISO-BMFF fixtures under `scratch_dir`.
- **NOT_OBSERVED:** whether FR-04/06/07/11/13/14 are integrated when FR-15 GREEN runs. The chain
  test `c1` and `A2` can only reach GREEN on an integration state that contains those prerequisites
  (contract §6). If FR-15 GREEN is attempted first, C1/A1/R7-f will remain RED for the missing
  adapter, A2 for the QC subject rule, and the `BLOCKED_ON(FR-07)` receipt positive path stays
  unproven.
- **RISK:** the `R7-f` production-scope refusal and the integrity entry-point name are the two
  least-constrained assertions (they define new FR-15-owned surface). If FR-15 GREEN adopts a
  different-but-equivalent discipline (e.g. refusal by a distinct exception type, or an admission
  predicate exposed elsewhere), the root should treat that as an interface reconciliation, not as
  grounds to weaken the test.
- **RISK:** `R9-a`'s `byte_count` field name comes from Task 35 Step 3; if FR-15 GREEN names the
  measured-byte field differently, reconcile the field name in the RED module rather than dropping
  the measurement.

## 10. Handoff

- **Status:** RED module authored and observed failing on the base for authority-derived reasons.
- **Verdict:** FR-15 RED evidence delivered. `R9` **reproduced** (2 RED); `R7` **reproduced** (6 RED,
  5 base-expressible + 1 adapter-dependent); full-chain RED **reproduced**, stopping reason
  `FR-15 chain incomplete: no SyntheticRenderAdapter exists, so the Task-36 chain stops at placement`.
  `test_a2` independently reproduces L10 `probeE` D2 (technical QC `PASS` on a rendered artifact with
  an unrelated refinement attestation).
- **Counts:** 17 tests → 11 RED, 6 ALREADY_PASSES, 0 errors. Rest of suite unaffected
  (`Ran 96 … FAILED (failures=11, skipped=1)`; all 11 failures are this module's intended REDs).
- **Blockers for GREEN:** FR-01, FR-04, FR-06, FR-07, FR-11, FR-13, FR-14 per contract §6; the
  positive receipt binding is `BLOCKED_ON(FR-07)` and must not be counted as proven RED.
- **Recommended next action:** serialize FR-15 GREEN after FR-01/02/04/06/07/11/13/14; implement
  `SyntheticRenderAdapter` (Task 35 shape + output-byte re-measurement + checked synthetic
  admission + `parents` traceability), then re-run this module and the full suite.
