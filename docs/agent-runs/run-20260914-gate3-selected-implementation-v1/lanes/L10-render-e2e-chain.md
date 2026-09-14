# L10 — render-e2e-chain (READ-ONLY DISCOVERY LANE)

## 1. Lane identity

| Item | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `L10-render-e2e-chain` |
| Kind | READ-ONLY discovery (no production/test/schema edit) |
| Exact base SHA | `ce4208037ea50c04984562f5e91af4e64a9f2ae2` |
| Branch | `disc/L10-render-e2e-chain` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/L10-render-e2e-chain` |
| FR scope | FR-15 (BLOCKER) — rendered-output mapping, reverse round trip, full Task-36 chain |
| Runtime observed | `Python 3.14.7 (main, Aug 5 2026, 10:29:49) [Clang 21.0.0]`, macOS Darwin 25.6.0 arm64 |
| Only writable file | this memo |

Baseline confirmation at `ce42080` (all commands `cd <worktree> && PYTHONPATH=src python3 …`):

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_render_roundtrip tests.gate3.test_m3_end_to_end \
    tests.gate3.test_m3_origin_and_rate tests.gate3.test_m3_discriminating_vfr -v
Ran 9 tests in 0.017s
OK
```

All scoped tests are GREEN at the base SHA. **Every RED design below is a missing-behaviour RED, not a
broken-test RED.** Throwaway probes were run from `/tmp/l10probe/*.py` only; nothing was written inside the repo.

## 2. Scope / question

- What does the chain execute TODAY end to end (actual call sequence, `file:line`)? Where does it stop or fake a link?
- What is missing for (a) attributable rendered-output mapping, (b) reverse resolution under T10, (c) the full
  `refinement → decision → plan → placement → render → mapping → reverse → verifier → technical QC → receipt` chain?
- What are the production-leakage guard conditions, and how is the chain provably synthetic?
- Which Task-35/36 requirements are unmet (requirement → status table)?
- Which RED cases are dependency-blocked on FR-01/02/04/06/07/11/13/14?

## 3. Authority read

### 3.1 FR-15 acceptance (verbatim, `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:138-142`)

> ### FR-15 — Rendered-output mapping, reverse round trip and full Task-36 chain
> **Severity:** BLOCKER
> **Affected:** `render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py`, `test_render_roundtrip.py`, `test_m3_end_to_end.py`, related schemas.
> **Required result:** synthetic/non-production render emits attributable mapping and reverse resolution; full chain executes source refinement → decision → plan → placement → render → mapping → reverse mapping → verifier → technical QC → receipt.
> **Acceptance:** honest synthetic chain satisfies T10 and remains synthetic; wrong mapping/source/stream, incomplete verification/QC, or production leakage fail closed.

Reconciliation wording (`FINAL_RECONCILIATION.79b8b526.md:349-359`): acceptance test = *"honest synthetic chain round-trips
within declared exact/quantized rule and reaches only synthetic technical candidate state; mapping mismatch, wrong
source/stream, incomplete attestation/QC, or production/real-authority leakage fails closed."* Dependency (line 358):
**FR-01/02/04/06/07/11/13/14 precede FR-15**. Contract §6 line 170 repeats it. RT-03 (§11 lines 246-247, recon 491-500)
names the exact subsystem order and PASS/FAIL conditions.

### 3.2 Binding T-invariants (§2, lines 21-40)

T2 `source_frame` = 0-based retained presentation-order ordinal, duplicates retained; T4 exact rational arithmetic;
T5 duration=end-start, last-frame extent separate; T10 sampled round-trip exactness/quantization rule;
T11 exact-rational integer timeline ticks; measurement-first/render-second; separate independent verifier;
technical and editorial QC remain distinct; no production eligibility from synthetic or merely REAL-scoped records.

### 3.3 Task-35 requirements (`plans/2026-09-13-gate3-editing-qc-implementation.md:6365-6510`)

| # | Requirement (from Step 1/3 of the plan) | Symbol |
| --- | --- | --- |
| T35-1 | Adapter self-describes: `adapter_id == "gate3.synthetic-render.v0"`, `render_kind == "SYNTHETIC_TEST_HARNESS"`, `production_renderer_selected is False` | `SyntheticRenderAdapter` |
| T35-2 | `render(plan)` returns `rendered_frame_count`; mapping is a real `MappingArtifact` with `hop == HOP_TIMELINE_TO_RENDERED` and `validate_hop(m) == "exact"` | `SyntheticRenderAdapter.render` |
| T35-3 | `resolve_output_frame(out, 10)` returns `timeline_tick == 10` and `source_interval == (0, 50)` | reverse resolution |
| T35-4 | Render artifact carries `artifact_id, artifact_type(=="rendered_output"), digest, parents, producer_attempt_id, mapping_artifact_ref, retention, availability, coordinate_domain(=="rendered_output")` | render artifact |
| T35-5 | `scope == "SYNTHETIC_FIXTURE"`, `production_eligible is False`, `output_bytes > 0` | synthetic boundary |
| T35-6 | Output timestamp is never presented as a source cut: `resolve_output_frame(...)["coordinate_domain"] == "rendered_output"` | domain typing |

### 3.4 Task-36 requirements (`plans/…:6513-6654`)

| # | Requirement | Symbol |
| --- | --- | --- |
| T36-1 | fixture bytes → `parse_iso_bmff_timing` MEASURED (not recipe side-field) | `generate_fixture`, `parse_iso_bmff_timing` |
| T36-2 | deterministic refinement from the measured enumeration, carrying `source_revision_id`/`source_content_digest`/`stream_index` | `refine` |
| T36-3 | fixture-scoped `EditorialDecision` + `EditPlanRevision(plan_scope="SYNTHETIC_FIXTURE")` pinned with the **record** (not `decision_id`) | `editorial`, `plan` |
| T36-4 | `TimelinePlacement` built from the plan and the refinement | `TimelinePlacement` |
| T36-5 | independent verifier re-derives; `agreement` COMPUTED; `independent_of_producer` COMPUTED; entry point `gate3.verify.run_verification`; `is_verifier_produced(att)` True | `run_verification` |
| T36-6 | render round trip through the adapter | `SyntheticRenderAdapter` |
| T36-7 | fixture attestation carries no real authority: `plan.real_authority_eligible is False`, `plan.export_eligible is False` | `plan`, `attestation` |
| T36-8 | technical consumption requires the COMPUTED attestation: `attestation_covers` / `may_consume_for_pass` True for the honest record and False for a fabricated two-key dict and for a different refinement | `evidence` |
| T36-9 | render artifact type/digest asserted inside the chain | `rendered_output` |

## 4. Observed current chain

### 4.1 Actual call sequence of the live E2E test (single method, `tests/gate3/test_m3_end_to_end.py:12-14`)

| Step | Call (file:line) | Result today |
| --- | --- | --- |
| 1 | `generate_fixture('cfr_4s_shape',d,out_name='a.mp4')` (`test_m3_end_to_end.py:14`) | real synthetic ISO-BMFF bytes written |
| 2 | `parse_iso_bmff_timing(o['path'])` (`:14`) | MEASURED timing table |
| 3 | `refine(t,(0,50),attempt_id='a',…,stream_index=0)` (`:14`) | refinement record |
| 4 | `run_verification(evidence_dir=d,subjects=[r],container_path=o['path'])` (`:14`) | `agreement == 'AGREE'` (asserted `:14`) |
| 5 | `EditorialDecision('d','SYNTHETIC_HUMAN','fixture',…,fixture_scope='SYNTHETIC_FIXTURE')` (`:14`) | synthetic decision |
| 6 | `EditPlanRevision('P',1,['p1'],{…:r},{…:dec},plan_scope='SYNTHETIC_FIXTURE')` (`:14`) | plan with `placements=['p1']` (a bare string) |
| 7 | `self.assertFalse(p.real_authority_eligible)` (`:14`) | synthetic boundary only |

**The chain stops at step 7.** There is no placement → render → mapping → reverse → technical QC → receipt step at all.
`tests/gate3/test_render_roundtrip.py:5-7` is a separate 1-test file that calls `render_synthetic` with a raw dict
placement and asserts only two things: the output file exists and `production_eligible` is `False`.

### 4.2 What the renderer actually is (`src/gate3/render_adapter.py:1-6`)

```python
def render_synthetic(*,source_path,out_path,placement,mapping_artifact_ref,producer_attempt_id):
    src=pathlib.Path(source_path).read_bytes();meta=json.dumps({"placement":…,"mapping_artifact_ref":…,"producer_attempt_id":…}).encode()
    blob=b"G3RENDER\0"+hashlib.sha256(src).digest()+meta; p.write_bytes(blob)
    return {"artifact_id":"render_"+…,"artifact_type":"synthetic_render","digest":sha256(blob),
            "parents":[sha256(src)],"producer_attempt_id":…,"mapping_artifact_ref":…,
            "time_domain":"rendered_output","production_eligible":False,"path":str(p)}
```

### 4.3 Where each link is missing or faked (probe `probeB.py`, `/tmp/l10probe/`)

```
LINK1 fixture->refinement: OK refinement_id= ref_26e0ded0a1cd79a5
LINK2 verifier agreement: AGREE
LINK3 decision+plan: real_authority_eligible= False export_eligible= False
LINK4 real TimelinePlacement constructed: p1 0 50
LINK4b plan.placements content: ['p1'] <- raw string, no coordinates, no overlap construction check
LINK5 render keys: ['artifact_id','artifact_type','digest','mapping_artifact_ref','parents','path','producer_attempt_id','production_eligible','time_domain']
LINK6 mapping built standalone; render links to ref m1 … render digest 9ff38521264a parents ['56ab06f3…']
LINK6b render digest equals mapping digest? False | mapping digest is caller-declared: d
LINK7 reverse resolution API: NONE
LINK8 QC status: BLOCKED (attestation subjects = [refinement], QC support refs = [rendered artifact])
```

Faked/absent links:

1. **L4** — the plan never carries real placements (`['p1']`), and the E2E test never constructs `TimelinePlacement`.
2. **L4b/L5** — nothing in the repo calls `render_synthetic` outside its own test; no module imports it
   (`grep -rn "render_synthetic|SyntheticRenderAdapter" src tests scripts` → only `render_adapter.py:3`,
   `test_render_roundtrip.py:3,7`).
3. **L5** — the renderer takes a caller-supplied `placement` dict, never a `TimelinePlacement`; nothing validates it.
4. **L6** — `mapping_artifact_ref` is a free string. No `MappingArtifact` object is ever constructed by any chain code,
   and the render artifact carries no mapping digest, so **the mapping is not attributable to the rendered output**.
   The render digest is `sha256(b"G3RENDER\0" + sha256(source_bytes) + json(placement, mapping_ref, attempt))` — it is
   **not** a digest of the rendered output bytes, and it is unchanged if the output file is later tampered with
   (`probeH2.py`: no `gate3.*` function recomputes it; tampered file digest `beeb6b97…` vs claimed `5b84cb0c…`).
5. **L6b** — `mapping.digest` is caller-declared (`'d'`); `validate_hop` reads only `residual`/`validated_sample`
   (`src/gate3/mapping.py:21-24`), so a piecewise map declaring rendered `[0,50] → timeline [999,1049]` with
   `residual=0, validated_sample=(10,)` validates as `"exact"` while the render artifact digest equals the mapping
   digest (`probeE.py` case A).
6. **L7** — no rendered→source/timeline resolver exists anywhere in `gate3` (`probeA.py` P2/P3; the only `resolve*`
   symbols are source/temporal: `prerevision.resolve_prerevision`, `refinement_request.ResolvedResult`,
   `temporal.resolve_start/resolve_end`).
7. **L8** — technical QC over the rendered artifact is `BLOCKED` because the verifier's subject set only contains the
   refinement, while the QC report's subject is the rendered artifact. QC never compares `artifact_id` to verifier
   subjects: re-pointing `supporting_evidence_refs` at the refinement turns the same QC `PASS` (`probeE.py` D/D2).
8. **Receipt** — `build_receipt` has no rendered/QC inputs at all
   (`src/gate3/receipt.py:30` params: `candidate_sha, suite_command, passed, verifier_report_path,
   container_measurement_path, resource_evidence_path, subject_ref, discriminating_report_path,
   expected_verifier_attempt_id, control_container_path, fixture_container_path, out_dir, gate0_suite_executed`).

### 4.4 Current chain completion

`fixture ✓ → refinement ✓ → verifier ✓ → decision ✓ → plan(structural only) ✓ → placement ✗ → render ✗(orphan probe
only) → mapping ✗ → reverse ✗ → technical QC ✗ → receipt ✗`. Counting the §11 RT-03 subsystem list (10 stages),
**~5/10 execute honestly; the chain stops at plan/placement and the last five stages are absent.**

## 5. Gap analysis — requirement → status

| Req | Requirement | Status @ `ce42080` | Evidence |
| --- | --- | --- | --- |
| T35-1 | adapter class + declared capability | **MISSING** | `ImportError: cannot import name 'SyntheticRenderAdapter'` |
| T35-2 | `render(plan)` + real `MappingArtifact`, `validate_hop == "exact"` | **MISSING** | no class; `render_synthetic` never builds a mapping |
| T35-3 | reverse resolution output → timeline/source | **MISSING** | no `resolve_*` symbol in `gate3` |
| T35-4 | render artifact canonical fields | **PARTIAL** | has `artifact_id/artifact_type(="synthetic_render")/digest/parents/producer_attempt_id/mapping_artifact_ref/time_domain`; missing `retention`, `availability`, `coordinate_domain`, `scope`, `digest_algorithm`, `byte_count`; `artifact_type` is `"synthetic_render"` not `"rendered_output"` |
| T35-5 | synthetic scope + `production_eligible False` | **PARTIAL / SELF-DECLARED** | `production_eligible: False` is a literal; no `scope` field; no admission control on source |
| T35-6 | output timestamp never a source cut | **PARTIAL** | `time_domain: "rendered_output"` label only; nothing consumes it |
| T36-1..T36-3 | fixture/refinement/decision/plan | **GREEN** | `test_m3_end_to_end.py:14` |
| T36-4 | `TimelinePlacement` in the chain | **MISSING** | E2E never builds it; plan holds `['p1']` |
| T36-5 | computed attestation | **GREEN** | `test_m3_end_to_end.py:14` asserts `AGREE` |
| T36-6 | render round trip in the chain | **MISSING** | E2E stops before render; `test_render_roundtrip.py` is a separate orphan |
| T36-7 | no real authority | **GREEN** | `assertFalse(p.real_authority_eligible)` |
| T36-8 | attested technical consumption | **GREEN (unit level)** | covered by `test_m3_end_to_end.py` in the plan; live file only asserts `AGREE` |
| T36-9 | rendered artifact type/digest in chain | **MISSING** | no render step in chain |
| FR-15 | full RT-03 chain + reverse + attribution | **NOT MET** | §4.3, §5 rows above |
| FR-13 | no-overlap enforced by construction | **NOT MET** | overlapping same-track placements accepted into a valid plan (`probeG.py` A/B/C) — `check_no_overlap` is an optional helper (`placement.py:13-19`) |
| FR-14 | complete technical-QC coverage | **NOT MET** | one verified + one unverified support item → QC `PASS` (`probeC.py`) |
| FR-04 | T10 authority from real round-trip evidence | **NOT MET** | `validate_hop` trusts caller `residual` (`mapping.py:21-24`) |
| FR-06 | complete verifier attestation | **PARTIAL** | `is_verifier_produced` shape is strict, but pipeline/QC/reverse identity is absent |
| FR-07 | exact receipt binding | **PARTIAL, no render/QC binding** | `receipt.py:30` has no rendered/QC params |
| FR-01/02/11 | named-byte authority, source-frame, immutable plan chain | out of this lane's read scope; consumed as prerequisites | contract §6 |
| — | `rendered_output` schema | **MISSING** | no `schemas/gate3/*.json` defines a rendered artifact (`grep -rln rendered schemas/` → only `mapping_artifact.json` hop enum and `ingress_candidate.json`) |

## 6. RED test design

All designs are additive (new test functions). Synthetic setup is always: `generate_fixture(..., scratch_dir(...))`
in the current process temp root (`GATE3_ARTIFACT_ROOT` honoured by `fixturegen.py:5-10`); no real media, no network.
"Dependency-blocked" means the honest GREEN cannot be reached until the named earlier FR is integrated, because the fix
would otherwise be re-implemented outside its owner's contract.

### R1 — honest full chain (highest value)

- **File:** `tests/gate3/test_m3_end_to_end.py` · **Function:** `T.test_full_chain_fixture_to_receipt`
- **Setup:** `cfr_4s_shape` fixture → `parse_iso_bmff_timing` → `refine(..., stream_index=0)` →
  `TimelinePlacement('p1','PLAN_1',1,ref['refinement_id'],dec.decision_id,'V1',1,0,50,<mapping_id>,
  TimelineDomain('tlA',TimeBase(1,1000)))` → `SyntheticRenderAdapter().render({'placements':[pl.to_record()]})` →
  `render['mapping']` → `resolve_output_frame(out, 10)` → `build_verifier_attestation_from_re_derivation`/`run_verification`
  → `QCReport(...,'technical',…)` → `build_receipt(..., qc_report_path=…)`.
- **Assertion:** `validate_hop(mapping) == "exact"`; `resolve_output_frame(out,10)['timeline_tick'] == 10` and
  `['source_interval'] == (0,50)`; `qc.status == "PASS"`; `receipt['m3_would_be_claimable"] is True`;
  `receipt["m3_blocked_by"] is None`; `receipt`/artifact `production_eligible is False` and `scope == "SYNTHETIC_FIXTURE"`.
- **Pre-fix failure mode:** `AttributeError: type object 'MappingArtifact' has no attribute 'resolve_output_frame'`
  (and earlier, `ImportError: cannot import name 'SyntheticRenderAdapter'`).
- **Dependency-blocked?** **YES — core blocked by FR-04** (T10 exactness must come from real sampled round-trip
  evidence, not declared `residual`) and **FR-14** (QC PASS must require complete verifier coverage). Chain *wiring*
  (placement/render/mapping objects, reverse resolver, receipt inputs) is FR-15's own; GREEN requires FR-06/07/13 too.

### R2 — wrong mapping fails closed (adversarial)

- **File:** `tests/gate3/test_render_roundtrip.py` · **Function:** `T.test_lie_declared_exact_mapping_is_rejected`
- **Setup:** honest render of `[0,50)`; build/accept a `MappingArtifact(hop=timeline_to_rendered,
  method="piecewise", params={"segments":[{"rendered":[0,50],"timeline":[999,1049]}]}, residual=0,
  validated_sample=(10,))`; ask the resolver for output tick 10.
- **Assertion:** resolver returns timeline tick `10` (not 999) **and** `validate_hop` does not return `"exact"` for a
  transform whose replayed sample contradicts `params`; residual must be recomputed from the replay.
- **Pre-fix failure mode (OBSERVED, `probeE.py` A):** `A) WRONG MAPPING: declared exactness = exact | render
  digest==mapping digest: True` — the lie is accepted and there is no API to catch it.
- **Dependency-blocked?** **YES — FR-04** for the recomputation; **FR-02** for source-side identity of the segment.

### R3 — wrong source fails closed

- **File:** `tests/gate3/test_render_roundtrip.py` · **Function:** `T.test_render_of_wrong_source_bytes_is_rejected_by_reverse_resolution`
- **Setup:** honest render from fixture `cfr_4s_shape`; build the mapping/reverse record against
  `cfr_30000_1001` bytes (same timing-shape family, different `sha256`); call the reverse resolver with the honest
  render output.
- **Assertion:** resolution returns a fail-closed disposition (not `None`-free silent success); the parent digest of the
  mapping must equal the rendered artifact's recorded source digest, otherwise `ValueError`/blocked result.
- **Pre-fix failure mode:** `AttributeError` (no resolver). Today the renderer also accepts any bytes as "source"
  (`probeD.py` (a): `rendered non-fixture arbitrary bytes: synthetic_render production_eligible: False`).
- **Dependency-blocked?** **YES — FR-01** (named-byte source authority) and **FR-15** wiring. Partially testable now
  as a guard test (see R8) without FR-01.

### R4 — wrong stream fails closed

- **File:** `tests/gate3/test_m3_end_to_end.py` · **Function:** `T.test_chain_wrong_stream_never_reaches_receipt`
- **Setup:** `refine(...)` with `stream_index=0` (measured 0); build a second refinement record claiming
  `stream_index=7`; run the chain and reverse resolution using the wrong-stream record; then attempt receipt.
- **Assertion:** reverse resolution must carry/verify the measured `stream_index`; the chain must not produce a
  claimable receipt; `receipt["m3_would_be_claimable"] is False` with an attributable `m3_blocked_by`.
- **Pre-fix failure mode (OBSERVED, `probeE.py` B):** the verifier already `DISAGREE`s
  (`stream_identity_matches False, claimed 7, measured 0`) — but **no downstream stage consumes that disagreement**:
  the receipt path never sees the render/mapping, so the chain has no wrong-stream gate of its own.
- **Dependency-blocked?** **PARTIAL** — verifier half is green; end-to-end wrong-stream failure requires FR-06/FR-07
  plus FR-15 wiring. Not blocked for the reverse-resolution half.

### R5 — incomplete verification fails closed

- **File:** `tests/gate3/test_m3_end_to_end.py` · **Function:** `T.test_technical_qc_subject_must_be_covered_by_verifier`
- **Setup:** honest chain; `QCReport('q', artifact_id=render_artifact_id, 'technical',
  checks=[{...PASS, MEASURED...}], supporting_evidence_refs=[refinement_id], verifier_attestation=att)` where `att` is a
  real attestation whose `subject_assertion_refs == [refinement_id]` and whose verifier never observed the rendered
  artifact.
- **Assertion:** `qc.status != "PASS"` — a technical PASS whose `artifact_id` is not in the attestation's observed
  subjects must be refused; verifier attestation must cover the rendered artifact digest, not only the refinement.
- **Pre-fix failure mode (OBSERVED, `probeE.py` D/D2):**
  `D) technical QC keyed on rendered artifact with refinement-scoped attestation -> BLOCKED`
  `D2) same QC re-pointed at the refinement support ref -> PASS (artifact_id is not compared to verifier subjects at all)`
  → the wrong-subject QC is one keyword argument away from PASS today.
- **Dependency-blocked?** **YES — FR-14** (complete technical-QC coverage) and **FR-06** (attestation completeness).
  The `artifact_id ∈ attestation subjects` half is FR-15 chain wiring and can be written/tested independently.

### R6 — incomplete QC cannot reach a claimable receipt

- **File:** `tests/gate3/test_m3_end_to_end.py` · **Function:** `T.test_receipt_requires_complete_technical_qc`
- **Setup:** honest chain to the end; pass a persisted technical QC report with one `NOT_RUN` check (or one unverified
  support item) into `build_receipt`.
- **Assertion:** `receipt["m3_would_be_claimable"] is False`; `receipt["m3_blocked_by"]` names the QC gate;
  an honest full-QC run is claimable.
- **Pre-fix failure mode (OBSERVED, `probeC.py`):**
  `QC status with one UNVERIFIED extra support item appended: PASS <- FR-14 gap`;
  and `probeE.py` E: `build_receipt params: [...] | accepts qc_report_path? False | accepts rendered artifact? False`
  → `TypeError: build_receipt() got an unexpected keyword argument 'qc_report_path'` for the honest control as well.
- **Dependency-blocked?** **YES — FR-14 plus FR-07** (receipt consumes exact persisted evidence). The `qc_report_path`
  input on the receipt is FR-15/FR-07 shared surface; coordinate before writing.

### R7 — production leakage fails closed

- **File:** `tests/gate3/test_render_roundtrip.py` · **Function:** `T.test_only_catalog_synthetic_fixtures_are_renderable`
- **Setup:** (a) a non-container byte payload `b"NOT-ISO-BMFF"*50` written under the scratch dir; (b) an empty file;
  (c) a file outside the scratch root. Attempt `render(plan)` for each.
- **Assertion:** each attempted render fails closed with an attributable synthetic-admission error; the honest
  catalog fixture renders; the resulting artifact carries `scope == "SYNTHETIC_FIXTURE"`, `adapter_id`,
  `render_kind == "SYNTHETIC_TEST_HARNESS"`, `production_eligible is False`, and is reachable only via a declared
  synthetic adapter identity.
- **Pre-fix failure mode (OBSERVED, `probeD.py`/`probeF.py`):**
  `(a) rendered non-fixture arbitrary bytes: synthetic_render production_eligible: False`
  `(a) no synthetic-scope field in artifact: False | keys: [...]`
  `(b) inverted interval start>end accepted: synthetic_render | empty mapping_artifact_ref: '' | empty producer_attempt_id: ''`
  `(c) placement='NOT_A_PLACEMENT' accepted: synthetic_render`
- **Dependency-blocked?** **NO for the guard**, but the honest control (`catalog fixture renders`) needs FR-15's adapter
  plus the fixture registry linkage (`tests/gate3/fixtures/catalog.json` ↔ `fixturegen.RECIPES`), which is FR-15 scope.

### R8 — no-overlap construction invariant (FR-13-adjacent, needed by this chain)

- **File:** `tests/gate3/test_render_roundtrip.py` · **Function:** `T.test_render_plan_rejects_overlapping_same_track_placements`
- **Setup:** two same-track `TimelinePlacement`s `[0,100)` and `[50,150)`; build the plan and attempt to render it.
- **Assertion:** construction/validation raises `ValueError`; render input must not accept overlapping placements.
- **Pre-fix failure mode (OBSERVED, `probeG.py`):**
  `A) overlapping same-track placements ACCEPTED into a valid plan: [('p1',0,100),('p2',50,150)]`
  `B) non-TimelinePlacement placement accepted: ({'not': 'a placement'},)`
  `C) check_no_overlap is an OPTIONAL helper: raises only when the caller remembers to call it -> overlap`
- **Dependency-blocked?** **YES — FR-13** (`placement.py`/`plan.py` enforced-by-construction). This lane must not
  pre-empt FR-13's hunks; it only needs the render side to refuse an already-invalid plan.
- **Note:** the fix lands in FR-13-owned hunks (`placement.py:13-19`, `plan.py:9-18`); FR-15 must rely on it.

### R9 — attributable rendered-output digest / tamper detection

- **File:** `tests/gate3/test_render_roundtrip.py` · **Function:** `T.test_rendered_digest_detects_tampered_output`
- **Setup:** honest render; overwrite the produced output file; ask the chain to re-validate the rendered artifact.
- **Assertion:** re-validation fails closed; the render digest must be a digest of the rendered output artifact and must
  be recomputable from it.
- **Pre-fix failure mode (OBSERVED, `probeH2.py`):**
  `render-integrity validators available: ['gate3.render_adapter.render_synthetic']`
  `artifact digest still claims: 5b84cb0ceb79c2dc | file bytes now: b'TAMPERED-REN'`
  `digest of tampered file: beeb6b9766e29d58`
- **Dependency-blocked?** **PARTIALLY — FR-15-owned** (attribution/measurement of the rendered output). No earlier FR
  owns "measure the render output". This is the most self-contained high-value RED for FR-15.

### Dependency-blocked summary

| RED | Independent of earlier FRs? | Blocked on |
| --- | --- | --- |
| R1 full chain | no | FR-04, FR-06, FR-07, FR-13, FR-14 (+FR-01/02/11 for source authority/plan immutability) |
| R2 wrong mapping | no | FR-04 (T10 recompute), FR-02 |
| R3 wrong source | no | FR-01, FR-15 wiring |
| R4 wrong stream | partial | FR-06/07 for end-to-end; reverse half self-contained |
| R5 incomplete verification | no | FR-14, FR-06 (subject binding half is FR-15) |
| R6 incomplete QC → receipt | no | FR-14, FR-07 |
| R7 production leakage | **yes (guard half)** | none for the refusal; FR-15 for the honest control |
| R8 no-overlap | no | FR-13 |
| R9 rendered digest attribution | **yes** | none (FR-15-owned) |

**R7 and R9 can be written and driven RED→GREEN inside FR-15 without waiting on any earlier FR.** R1-R6 and R8 must
not be "fixed" by FR-15 pre-empting FR-04/06/07/13/14 hunks.

## 7. Write-collision file list (shared with earlier FRs)

Every one of the five FR-15-affected modules is also named by an earlier FR in contract §4. Exact surface:

| File | Shared with | Exact functions/hunks at risk |
| --- | --- | --- |
| `src/gate3/render_adapter.py` | FR-15 only (no earlier FR names it) | whole file; `render_synthetic` (lines 3-6) is the only symbol — replacing it with `SyntheticRenderAdapter` is a whole-file change |
| `src/gate3/mapping.py` | **FR-04** (`mapping.py`, mapping schema/tests) | `MappingArtifact.__post_init__` (9-16), `.to_record` (19), `.may_support_binding` (20), `validate_hop` (21-24), `HOPS`/`METHOD_TOKENS`/`EXACTNESS_TOKENS` (3-5). **FR-04 owns exactness computation**; FR-15 must add reverse resolution *without* touching `validate_hop` semantics |
| `src/gate3/placement.py` | **FR-13** (`placement.py`, `plan.py`, placement/plan/E2E tests) | `TimelinePlacement.__post_init__` (7-11), `to_record` (12), **`check_no_overlap` (13-19)** — FR-13 moves no-overlap from optional helper to construction invariant. FR-15 must not edit this file's invariants |
| `src/gate3/qc.py` | **FR-14** (`qc.py`, `evidence.py`, verifier/QC schema/tests) | `QCReport.__post_init__` (6-12), **`.status` (13-21)**, `to_record` (22-25), `bare_pass_is_insufficient` (26). FR-14 owns complete support coverage; FR-15 needs subject↔rendered-artifact binding, likely a new field + `.status` hunk — coordinate the exact lines |
| `src/gate3/receipt.py` | **FR-07** (`receipt.py`, `scripts/make-gate3-receipt.py`, receipt tests) | `verify_verifier_report` (15-29), **`build_receipt` signature (30)** and its `gates` list (38). FR-15 must add rendered/QC inputs behind FR-07's exact run/candidate binding |
| `src/gate3/plan.py` | **FR-11** (plan chain), **FR-13** | `EditPlanRevision.__post_init__` (9-18), `.digest` (24-26), `new_revision` (31). Placement typing/no-overlap belongs to FR-13 |
| `src/gate3/evidence.py` | **FR-14**, FR-01 | `VERIFIER_PROVENANCE_FIELDS` (3), `attestation_covers` (16-17), `may_consume_for_pass` (19-20) |
| `src/gate3/verify.py` | **FR-06** | `MANDATORY_VERIFIER_CHECKS` (6), `build_verifier_attestation_from_re_derivation` (22-30), `run_verification` (38-48) — if reverse resolution requires verifier coverage of rendered output, it must go through FR-06's attestation shape |
| `schemas/gate3/mapping_artifact.json` | **FR-04, FR-10** | hop enum, `exactness`, `validated_sample`, `residual` |
| `schemas/gate3/timeline_placement.json` | **FR-10, FR-13** | whole file (required list) |
| `schemas/gate3/qc_report.json` | **FR-10, FR-14** | `allOf` PASS⇒`verifier_attestation_ref` conditional (4-26) |
| `schemas/gate3/run_manifest.json` | **FR-08, FR-10** | whole file |
| `tests/gate3/test_render_roundtrip.py` | FR-04 (later render tests) | whole file (7 lines today) |
| `tests/gate3/test_m3_end_to_end.py` | FR-13 (placement/plan/E2E tests) | whole file (14 lines today) |
| new `schemas/gate3/rendered_output_artifact.json` | none yet — FR-10 owns `schemas/gate3/*.json` authorization | adding a new schema is an FR-10/controller decision; record the need rather than create it unilaterally |

## 8. Candidate-B observations

None applicable: contract §5 lists no Candidate-B contribution to the renderer or the full chain
(`SELECTED_CANDIDATE_EXECUTION_CONTRACT.md:159` "none to renderer/full chain"; reconciliation line 359 identical).
Candidate-B's ledger/reconciliation material touches B2 measurement, ctts/edit-list/multitrack fail-closed, and M-8
ingress only — all outside FR-15. No B-derived renderer or reverse-mapping artifact was located in the read scope.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED:** any real-media, protected-media, provider/model/cloud, production-render, or real-editorial
  execution. All probes used in-process synthetic ISO-BMFF fixtures in `/tmp` scratch dirs.
- **NOT_OBSERVED:** RT-01–RT-04 runtime certification; whether target-Mac runtime behaves identically to this
  local Python 3.14.7 run.
- **Risk — cross-lane hunk contention:** the FR-15 change set must land inside `mapping.py` (FR-04), `placement.py`
  (FR-13), `qc.py` (FR-14), `receipt.py` (FR-07), `evidence.py`/`verify.py` (FR-06/FR-14). Writing FR-15 first would
  either duplicate or silently pre-empt those invariants. The controller must serialize FR-15 *after* those five and
  freeze their interfaces (especially `validate_hop`, `QCReport.status`, and the `build_receipt` signature).
- **Risk — "attributable mapping" ambiguity:** FR-15 acceptance says the render "emits attributable mapping", but the
  current render digest is over source+placement metadata, not over output bytes. Whether the fix must re-measure the
  rendered output file (R9) or only bind the mapping artifact by digest is a controller/§4 scope decision; R9 assumes
  the stronger reading (measurement-first/render-second, §2 line 36).
- **Risk — verifier subject expansion:** making technical QC cover the rendered artifact may require
  `run_verification` subjects to accept non-refinement subjects. `_re_derive` (`verify.py:7-21`) is refinement-shaped
  (`refinement["start_ticks"]`, `stream_index`, `source_content_digest`); expanding it is FR-06 territory, not FR-15.
- **Gap — no `rendered_output` schema:** `schemas/gate3/` has no rendered-artifact contract, so a render artifact cannot
  be schema-validated today (FR-10/FR-08 boundary).
- **NOT_OBSERVED:** `tests/gate3/AGENTS.md`/`schemas/gate3/AGENTS.md` were not read (outside the mandated read list);
  the write-collision table is derived from contract §4 and directory inspection.
- All observed failure text was produced by throwaway probes under `/tmp/l10probe/`; no repo file was created or
  modified except this memo.

## 10. Handoff

- **Lane verdict:** FR-15 is **NOT MET** at `ce42080`. The chain executes ~5/10 RT-03 stages honestly and stops at
  plan/placement; rendered-output mapping, reverse resolution, technical QC over the rendered artifact, and receipt
  consumption of the chain do not exist. The renderer is an orphan single function with a self-declared
  `production_eligible: False`, no synthetic admission control, and no output-digest attribution.
- **Highest-value RED:** **R9** (rendered-digest attribution / tamper detection) and **R7** (synthetic-admission and
  production-leakage guard) are FR-15-owned and **not** dependency-blocked; run them first as the FR-15 RED evidence.
  **R1** is the acceptance test but is blocked on FR-04/06/07/13/14.
- **Blocking prerequisite for scheduling:** do not start FR-15 writes until FR-04 (`validate_hop` exactness),
  FR-13 (`placement.py`/`plan.py` construction invariants), FR-14 (`QCReport.status` coverage), FR-07 (`build_receipt`
  binding), and FR-06 (attestation shape) are integrated and their interfaces frozen — otherwise FR-15 will collide in
  five shared files.
- **Open controller decisions:** (1) does "attributable rendered-output mapping" require re-measuring the output bytes
  (R9) or only a digest link; (2) may FR-15 add a new `schemas/gate3/rendered_output_artifact.json`, or must that go
  through FR-10; (3) may the verifier's subject model be widened for the rendered artifact (FR-06), or must technical QC
  coverage be expressed with the existing refinement-shaped attestation.
- **Memo commit:** recorded in the final chat reply. Only this file was added and committed on `disc/L10-render-e2e-chain`.
