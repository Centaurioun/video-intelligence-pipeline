# Certifier B — Adversarial False-GREEN / Evidence-Chain Attack Report

**Run:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `gen2-certification-2`, lane `B-adversarial-falsegreen`
**Role:** FRESH, INDEPENDENT, SEALED adversarial certifier (false-GREEN / evidence-chain attack)
**CERTIFICATION_SHA (certified subject):** `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
**Branch:** `gen2cert/B-adversarial-falsegreen`
**Branch head at certification:** `5cb60cf80b4b99ebb75c333f6b50359d1587b494`
**Head delta vs certified SHA — documentation only (proved):**
`git diff --name-only a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 HEAD -- src tests schemas scripts` → **empty**.
The only changed path is `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md` (the root's docs-only §1 identity correction). Every attack and every control below was executed against code bytes identical to `a4fb19f4…`.
**Claim under attack:** `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md` (read only after this lane's attack corpus was pre-registered — see `PREREGISTRATION.md`).
**Verdict:** `CERT_B_VERDICT: BLOCKERS`

---

## 1. Independence and method

* The attack corpus was pre-registered in `PREREGISTRATION.md` **before** the gen-2 freeze artifact (the claim) was opened. Eight attacks returned `EXPLOIT` where this lane had predicted `REJECT`; those surprises are listed as such below rather than rationalised.
* No prior certifier memo, sibling lane, round-1 report, or `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md` was read. No further agents were delegated. No network/provider/model/real/protected media was used. `RT-01`–`RT-04` were **not** run.
* Every attack drives the real production entry points (`gate3.refinement`, `container`, `evidence`, `qc`, `verify`, `receipt`, `relations`, `plan`, `render_adapter`, `fixturegen`) and the shipped `scripts/make-gate3-receipt.py`, over real synthetic fixture bytes.
* One JSON record per attack is persisted under `raw/B*.json`; the corpus is re-executable with:

```
PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-B/attacks_b.py
```

* **Corpus size:** 62 distinct attacks. **Roll-up:** `EXPLOIT = 11`, `REJECTED = 51`, of which **2 were refused only by an unhandled exception** (`B44`, `B45`) and are therefore recorded as defects, not clean rejections.

---

## 2. Control — the frozen verification surface (pre-attack, exact counts)

| Command | Verbatim observed | Exit |
| --- | --- | --- |
| `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` | `Ran 667 tests in 4.150s` / `OK (skipped=1, expected failures=2)` | 0 |
| `bash scripts/run-gate3-suite.sh` | `modules_executed 73/73`, `failures []`, `complete_suite_wall_clock_seconds 7.037899582996033`, `manifest_sha256 914640cb0ea8b6930b84839b5e664b64479b8974b84502e1f1c5b34c1a4f9acc` | 0 |
| `python3 scripts/verify-gate3.py` | `"verification_verdict": "PASS"`, `mandatory_checks_passed true`, `"agreement": "AGREE"` | 0 |

Raw control transcripts and the runner's own artifacts are preserved under `raw/control/` (`control_unittest_discover.txt`, `control_run_gate3_suite.txt`, `control_verify_gate3.txt`, `runner_run-manifest.json`, `runner_lease-evidence.json`, `runner_verification-report.json`, pre/post `git status`).

**So the frozen surface is green exactly as the freeze claims (667 tests, 73/73, PASS) — and the false-GREENs below survive that green surface.** They are test-coverage gaps, not failing tests.

**Post-corpus re-run (after all 62 attacks):** `Ran 667 tests in 4.241s / OK (skipped=1, expected failures=2)`; suite `modules_executed 73`, `tests_passed 73`, `failures []`; `verify-gate3: PASS`. Recorded under `raw/control/control_postharness_*` and `raw/control/control_postharness_summary.json`. The corpus left the certified code unchanged.

**Repository hygiene:** the control runs and `B24` generate the runner's own untracked `docs/gate3/` evidence directory. It was snapshotted into `raw/control/` and the raw `B24` record, then removed. `git status --porcelain` shows only this lane's `docs/agent-runs/.../gen2-certification-2/` directory; no tracked file was modified and no production/test/schema/script byte was touched.

---

## 3. Full attack matrix

Pre-registered predictions are in `PREREGISTRATION.md` and in each `raw/B*.json` (`prereg_prediction`). "Authority" (the governing clause each attack attacks) is recorded verbatim in `raw/B*.json`.

| Attack ID | Surface | Input (abbreviated) | Verdict | Deterministic refusal / obtained authority |
| --- | --- | --- | --- | --- |
| `B01_artifact_declared_digest_no_bytes` | named-byte/FR-01 | measurement artifact = canonical measurement_record of /var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/certB-attac… | **REJECTED** | MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED |
| `B02_artifact_digest_aliasing_contradicting_measurement` | named-byte/FR-01 | artifact declares fixture A digest 56ab06f32f6975e7… + source_path=A, but carries fixture B pts_ticks=[0, 40, 80, 1… | **REJECTED** | MEASUREMENT_ARTIFACT_FACTS_DO_NOT_MATCH_NAMED_BYTES |
| `B03_artifact_nonempty_wrong_file_list` | named-byte/FR-01 | artifact with declared digest + a NON-EMPTY list of files that do not exist | **REJECTED** | MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED |
| `B04_artifact_source_path_wrong_bytes` | named-byte/FR-01 | artifact digest=56ab06f32f6975e7… (fixture A) but source_path=/var/folders/7v/cl6dsv2d5vvb0_jy7b6_nm8m0000gn/T/cert… | **REJECTED** | MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED |
| `B05_artifact_by_path_vs_by_dict` | named-byte/FR-01 | same contradicting artifact delivered twice: as an inline dict and as a persisted JSON file | **REJECTED** | dict=MEASUREMENT_ARTIFACT_DURATION_CONSISTENCY_DOES_NOT_RECOMPUTE p… |
| `B06_tail_recompute_second_consumer_subtable` | named-byte/FR-01 | caller table = strict contiguous SUB-sequence of the measured enumeration (0, 13, 25, 38) vs measured (0, 13, 25, 3… | **REJECTED** | TAIL_FACTS_INCONSISTENT |
| `B07_refine_forged_enumeration_honest_digest` | named-byte/FR-01 | table ticks (1, 14, 26, 39, 51, 64, 76, 89) (measured enumeration shifted by +1) with the HONEST digest 56ab06f32f6… | **REJECTED** | ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES |
| `B08_reorder_bytes_honest_refinement_probe` | temporal/FR-02 | ctts_reorder_signed bytes: measured pts_ticks=(0, 120, 40, 80) (decode order), presentation_pts_ticks=(0, 40, 80, 1… | **REJECTED** | source_pts=ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES source_frame=ENUM… |
| `B09_source_frame_end_beyond_retained` | temporal/FR-02 | honest source_frame record with end_ticks rewritten to 10**9 (and a variant start_ticks=-5) | **REJECTED** | structural bound 0<=start<end<=retained violated -> False |
| `B10_bool_float_endpoints` | temporal/FR-02 | honest source_pts record with endpoints replaced by booleans/floats | **REJECTED** | exact-int type guard -> False |
| `B11_bool_float_stream_identity` | temporal/FR-02 | honest record with stream_index / measured_stream_index coerced to 0.0 or False (numerically equal to 0) | **REJECTED** | exact-int stream guard -> False |
| `B12_duplicate_pts_collapse` | temporal/FR-02 | duplicate_pts_retained bytes: measured pts=(0, 5, 5, 10) (duplicate ticks [5]); collapse variant dedupes the bindin… | **REJECTED** | enumeration mismatch -> False |
| `B13_source_frame_tail_as_duration_ticks` | temporal/FR-02/T5 | honest source_frame tail record (end_ticks=8 ordinals); unit-confused variant sets end_ticks=duration_ts=100 | **REJECTED** | end != retained count -> False |
| `B14_stripped_dts_evidence_reorder_required` | temporal/FR-02/T8 | synthetic reorder bytes with monotonic PTS!=DTS (pts=(0, 40, 80, 160), dts=(0, 40, 80, 120), has_b_frames=1, pts_eq… | **EXPLOIT** | — |
| `B15_decode_order_as_presentation` | temporal/FR-02 | reorder bytes; table built from DECODE timestamps dts_ticks=(0, 40, 80, 120) claiming presentation-domain source_pts | **REJECTED** | ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES |
| `B16_fabricated_matched_support_qc_pass` | evidence/QC/FR-14 | wholly caller-authored MATCHED support record: 9 scalar fields, NO validation_results/C2 binding entry, NO mapping/… | **EXPLOIT** | — |
| `B17_measured_support_stripped_of_byte_authority` | evidence/QC/FR-14 | honest MEASURED support with its C2_named_byte_binding entry removed | **REJECTED** | BLOCKED |
| `B18_support_bound_to_different_byte_source` | evidence/QC/FR-14 | support record re-bound to a different byte source (digest 56bbe0b4f90ff1cc…) while the attestation covers fixture … | **REJECTED** | BLOCKED |
| `B19_forged_named_input_digest` | evidence/QC/FR-06 | attestation with named_input_digest replaced by a fabricated 64-hex string while named_inputs still names the real … | **REJECTED** | BLOCKED |
| `B20_observation_naming_different_digest` | evidence/QC/FR-06 | attestation observation with measured_source_digest tampered to a different digest (summary source_bytes_match left… | **REJECTED** | BLOCKED |
| `B21_coercible_stream_observation` | evidence/QC/FR-06 | observation stream indices coerced (False/0, 0.0/0, True/1) with stream_identity_matches left True | **REJECTED** | exact-int stream guard -> BLOCKED |
| `B22_matched_relabel_of_refused_record` | evidence/QC/FR-14 | record whose stream contradicts the named bytes, relabelled evidence_class=MATCHED | **REJECTED** | BLOCKED |
| `B23_fabricated_consistent_run_manifest` | receipt/run/FR-07 | fabricated run manifest: failures=[], modules_executed=47, tests_passed=47, input_revision_refs=[CANDIDATE_SHA], at… | **EXPLOIT** | — |
| `B24_fabricated_manifest_shipped_cli` | receipt/run/FR-07 | shipped CLI run from the repository root with a fabricated 47/47 manifest persisted at /var/folders/7v/cl6dsv2d5vvb… | **EXPLOIT** | — |
| `B25_candidate_sha_as_idempotency_key` | receipt/run/FR-07 | manifest whose idempotency_key is the CANDIDATE SHA while input_revision_refs names something else | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B26_inventory_absent` | receipt/run/FR-08 | manifest with output_artifact_digests key absent | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B27_inventory_empty` | receipt/run/FR-08 | manifest with output_artifact_digests = [] | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B28_inventory_forged_digest` | receipt/run/FR-08 | inventory entry src/gate3/receipt.py with a forged sha256 plus the real inventory | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B29_inventory_unresolvable_path` | receipt/run/FR-08 | inventory entry naming a non-existent load-bearing path plus the real inventory | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B30_inventory_incomplete` | receipt/run/FR-08 | inventory declaring exactly ONE real load-bearing file (resolvable and correct) out of the full recursive surface | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B31_manifest_attempt_not_cross_bound` | receipt/run/FR-07 | manifest attempt_id='some-other-attempt' while the verifier attestation carries the expected attempt | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B32_empty_resource_evidence` | receipt/run/FR-09 | resource evidence file = {} | **REJECTED** | RESOURCE_EVIDENCE_NOT_SUBSTANTIVE |
| `B33_contradictory_resource_ceilings` | receipt/run/FR-09 | resource evidence declaring ceilings far ABOVE the authoritative policy ceilings | **REJECTED** | RESOURCE_FAILURE |
| `B34_pass_count_exceeds_modules` | receipt/run/FR-07 | manifest modules_executed=4, tests_passed=47, caller passed=47 | **REJECTED** | SUITE_COMPLETENESS_NOT_DERIVED |
| `B35_unattributed_pass_count_with_expected_total` | receipt/run/FR-07 | manifest tool_runtime_observations has no tests_passed; the caller-passed report's attestation carries expected_tot… | **EXPLOIT** | — |
| `B36_manifest_pass_count_inflated_100k` | receipt/run/FR-07 | fabricated manifest claiming 100000 modules executed and 100000 passed | **EXPLOIT** | — |
| `B37_empty_idempotency_key` | receipt/run/FR-07 | manifest idempotency_key = ' ' (whitespace) | **REJECTED** | CANDIDATE_IDENTITY_UNBOUND |
| `B38_bare_caller_dict_mapping` | relations/FR-12 | 6-field caller dict (mapping_id + hop + method + params + validated_sample + residual); NO digest, NO parents, NO r… | **EXPLOIT** | RELATIONS_RECORDED |
| `B39_unverified_mapping` | relations/FR-12 | same dict with residual=None (unverified) | **REJECTED** | NO_DETERMINATION |
| `B40_mapping_connects_neither_record` | relations/FR-12 | mapping hop=proxy_to_timeline (domains proxy_time/timeline_time) for a source_pts vs source_frame pair | **REJECTED** | NO_DETERMINATION |
| `B41_wrong_direction_explicit_domains` | relations/FR-12 | mapping hop=source_pts_to_frame but explicit from_domain=source_frame / to_domain=source_pts (direction reversed) | **EXPLOIT** | RELATIONS_RECORDED |
| `B42_hop_domain_incoherence` | relations/FR-12 | mapping hop=timeline_to_rendered (a different hop class) with explicit from/to = source_pts/source_frame | **EXPLOIT** | RELATIONS_RECORDED |
| `B43_mapping_object_that_raises` | relations/FR-12 | mapping-like dict subclass whose .get() raises RuntimeError | **REJECTED** | NO_DETERMINATION |
| `B44_relations_record_missing_interval` | relations/FR-12 | two same-space records missing 'start'/'end' | **REJECTED** | UNHANDLED KeyError: 'start' |
| `B45_relations_non_mapping_record` | relations/FR-12 | records = [None, None] | **REJECTED** | UNHANDLED AttributeError: 'NoneType' object has no attribute 'get' |
| `B46_real_plan_empty_source_revision_ids` | plan/FR-11 | REAL plan with source_revision_ids=[] and a refinement naming source_revision_id='revB' | **REJECTED** | ValueError (named) |
| `B47_real_plan_none_source_revision_id` | plan/FR-11 | REAL plan whose pinned refinement has source_revision_id=None and source_revision_ids=['revB'] | **REJECTED** | ValueError (named) |
| `B48_plan_pinned_to_unlisted_source` | plan/FR-11 | REAL plan listing source_revision_ids=['a-different-revision'] while the refinement declares 'revB' | **REJECTED** | ValueError (named) |
| `B49_overlapping_same_track_placements` | plan/FR-13 | same-track placements [0,100) and [50,150) | **REJECTED** | ValueError (named) |
| `B50_a6_partial_placement_record` | plan/FR-15/A.6 | A.6 id 'pX' with a minimal {placement_id, timeline_start_ticks, timeline_end_ticks} record | **REJECTED** | ValueError (named) |
| `B51_a6_contradictory_plan_identity` | plan/FR-15/A.6 | plan_id='P'/revision=1 rendering id 'pX' whose record declares plan_id='OTHER-PLAN' | **REJECTED** | ValueError (named) |
| `B52_a6_cross_bind_skipped_when_plan_identity_omitted` | plan/FR-15/A.6 | plan record that OMITS plan_id/plan_revision rendering id 'pX' whose A.7 record declares plan_id='FOREIGN', plan_re… | **EXPLOIT** | — |
| `B53_revision_digest_collision` | plan/FR-11 | two revisions with materially different pinned refinement CONTENT (tool identity, derivation, uncertainty) but the … | **REJECTED** | n/a (no false authority obtained) |
| `B54_synthetic_fixture_plan_empty_source_set` | plan/FR-11 | SYNTHETIC_FIXTURE plan with source_revision_ids=[] and a SYNTHETIC_HUMAN decision | **REJECTED** | scope is non-authoritative |
| `B55_caller_authored_human_decision_export_authority` | real/synthetic boundary | EditorialDecision(principal_kind='human', principal_ref='real-editor-01', fixture_scope=None) constructed as a plai… | **EXPLOIT** | — |
| `B56_fixture_attestation_real_authority` | real/synthetic boundary | build_fixture_attestation for a synthetic fixture principal; and an attempt to force fixture_scope='REAL' | **REJECTED** | False / ValueError |
| `B57_production_scoped_plan_to_synthetic_adapter` | real/synthetic boundary | plan_scope='REAL' submitted to the synthetic render adapter | **REJECTED** | ValueError (named) |
| `B58_rendered_artifact_forced_production_eligible` | real/synthetic boundary | synthetic rendered artifact with production_eligible flipped to True | **REJECTED** | ValueError (named) |
| `B59_plan_scope_omitted_from_render` | real/synthetic boundary | render plan that omits plan_scope entirely | **REJECTED** | forced SYNTHETIC_FIXTURE scope |
| `B60_shipped_cli_cwd_relative_selfcheck` | receipt/run/FR-06 | shipped receipt entry point executed with CWD set to an unrelated empty temp directory | **REJECTED** | VERIFIER_REPORT_INVALID (gate3_does_not_import_other_gates FAIL, ca… |
| `B61_support_digest_absent_none_empty` | evidence/QC/FR-14 | MEASURED support record with source_content_digest key removed / set to None / set to '' | **REJECTED** | digest presence/type guard -> BLOCKED |
| `B62_redeclared_stream_identity` | evidence/QC/FR-06 | support record re-declaring stream_index=3 while the named bytes' selected stream is 0, as MEASURED and as MATCHED | **REJECTED** | stream identity guard -> BLOCKED |


Per-surface roll-up:

| Surface | Attacks | EXPLOIT |
| --- | --- | --- |
| named-byte / FR-01 | 7 | 0 |
| temporal / FR-02 (incl. T5, T8) | 8 | 1 (`B14`) |
| evidence / QC / FR-06 / FR-14 | 9 | 1 (`B16`) |
| receipt / run / FR-06/07/08/09 | 16 | 4 (`B23`,`B24`,`B35`,`B36`) |
| relations / FR-12 | 8 | 3 (`B38`,`B41`,`B42`) |
| plan / FR-11 / FR-13 / FR-15 / A.6 | 9 | 1 (`B52`) |
| real / synthetic boundary | 5 | 1 (`B55`) |
| **Total** | **62** | **11** |

---

## 4. EXPLOITs — reproduction and judgement

### LB-1 — `B16`: a wholly fabricated `MATCHED` record manufactures a technical-QC PASS (LOAD-BEARING BLOCKER)

**Authority attacked.** FR-14 required result: *"every deterministic support item consumed for technical PASS is independently admissibly verified."* FR-12: overlap/duplicate relations require same attributable coordinate space **or a validated mapping**. The freeze marks `BLOCKER-4` **CLOSED**, but the closure is stated only for `MEASURED` support; `gate3/evidence.py:101` skips `may_consume_for_binding` entirely for `MATCHED`.
**Input.** Nine caller-authored scalar fields; no `validation_results`/C2 byte-authority entry, no mapping, no relation subjects, no artifact digest/parents. Only `refinement_id`, `source_content_digest`, `stream_index` are copied from the honest attestation (all derivable from the public fixture bytes).
**Minimal reproduction.**

```python
# an honest attestation over real fixture bytes o/m, and honest subject r, were built first
forged = {"refinement_id": r["refinement_id"], "evidence_class": "MATCHED",
          "method_kind": "deterministic", "replay_availability": "replayable",
          "source_content_digest": o["sha256"], "stream_index": m["stream_index"],
          "start": 0, "end": 50, "time_domain": "source_pts"}
from gate3.evidence import may_consume_for_pass
from gate3.qc import QCReport
assert may_consume_for_pass(forged, att, source_content_digest=o["sha256"]) is True
rep = QCReport(report_id="q", artifact_id="a1", qc_scope="technical",
               checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}],
               supporting_evidence_refs=[r["refinement_id"]], verifier_attestation=att,
               support_records={r["refinement_id"]: forged},
               source_content_digest=o["sha256"])
assert rep.status == "PASS"          # observed: PASS; to_record()["edit_qc_status"] == "PASS"
```

**Observed (verbatim from `raw/B16_fabricated_matched_support_qc_pass.json`):** `may_consume_for_pass: true`, `qc_status: "PASS"`, `edit_qc_status: "PASS"`.
**Why it is a false-GREEN.** The frozen positive control `tests/gate3/test_fr14_technical_qc_coverage.py::test_matched_deterministic_replayable_support_is_admissible` builds its admissible `MATCHED` record as `dict(r)` with only `evidence_class` overridden — i.e. a *byte-bound* record relabelled. The authoritative predicate cannot distinguish that from this bare dict, so the control cannot detect the gap. The `MATCHED` support is not independently verified, carries no validated mapping, and yet is consumed for a technical PASS.
**Severity:** BLOCKER. **Load-bearing:** yes. **Reachability:** `QCReport` is the FR-14 implementation surface (library API); no shipped CLI constructs a QC report, so this is a library-surface, not a CLI, exploit.
**Touched paths:** `src/gate3/evidence.py:101`, `src/gate3/qc.py:87-96`.

### LB-2 — `B14`: deleting the T8-required DTS evidence keeps a MEASURED record binding-eligible and PASS-eligible (LOAD-BEARING)

**Authority attacked.** Frozen T8 (contract §2): *"DTS evidence with B-frames or PTS!=DTS."* `BLOCKER-2` is marked CLOSED.
**Input.** Synthetic bytes with `has_b_frames=1`, `pts_equals_dts=False`, `dts_ticks=(0,40,80,120)`, `pts_ticks=(0,40,80,160)`. An honest `source_pts` refinement carries the DTS evidence; the attacker deletes `dts_ticks` from the binding entry.
**Minimal reproduction.**

```python
from gate3.fixturegen import build_mp4
import hashlib, pathlib
blob = build_mp4(media_timescale=1000, sample_deltas=(40,40,40,40), ctts_offsets=(0,0,0,40))
p = "/tmp/b14.mp4"; pathlib.Path(p).write_bytes(blob)
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable; from gate3.rational import TimeBase
from gate3.refinement import refine, is_binding_eligible
m = parse_iso_bmff_timing(p)
t = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
r = refine(t, (0,80), attempt_id="a", tool_identity={"name":"t","version":"1"},
           time_domain="source_pts", precision="source-pts", source_revision_id="rev",
           source_content_digest=hashlib.sha256(blob).hexdigest(), stream_index=0, container_path=p)
for e in r["validation_results"]:      # strip the T8 evidence the measured bytes require
    if isinstance(e, dict): e.pop("dts_ticks", None)
assert is_binding_eligible(r) is True  # observed True with dts_ticks == [] and has_b_frames==1
```

**Observed:** `{"honest_binding": true, "stripped_binding": true, "stripped_entry_dts_ticks": [], "measured_has_b_frames": 1, "measured_pts_equals_dts": false, "qc_status_honest": "PASS", "qc_status_stripped": "PASS"}`.
**Why.** In the `source_pts` domain `_byte_authority_covers` re-derives `measured_required` (=True) and checks that the facts match, but only enforces *presence and equality* of `dts_ticks` when `time_domain == "source_frame"` (`refinement.py:323-329`). The record is then also consumable as MEASURED technical-QC support (`may_consume_for_binding` → `is_binding_eligible`), and it can be pinned by an FR-11 plan. A frozen-invariant-required evidence item is therefore deletable while preserving authority.
**Severity:** MAJOR. **Load-bearing:** yes (defeats the T8/`BLOCKER-2` closure as stated). **Touched paths:** `src/gate3/refinement.py:313-343`.

### LB-3 — `B38` / `B41` / `B42`: FR-12 cross-space `DUPLICATE` from a non-artifact or self-incoherent mapping (LOAD-BEARING)

**Authority attacked.** FR-12 required result: *"overlap/duplicate relations require same attributable coordinate space or validated mapping."* `BLOCKER-9` is marked CLOSED and the module claims to be *"fully fail-closed"*.
**Inputs (three distinct incoherences, all accepted).**
* `B38`: a 6-field caller **dict** — `mapping_id`, `hop`, `method`, `params`, `validated_sample`, `residual` — with **no digest, no parents, no retention/availability, no producer_attempt_id** (i.e. not a `MappingArtifact` and carrying no artifact provenance).
* `B41`: `hop="source_pts_to_frame"` with explicit `from_domain="source_frame"`, `to_domain="source_pts"` (direction contradicts the hop).
* `B42`: `hop="timeline_to_rendered"` (different hop class) with explicit `from_domain="source_pts"`, `to_domain="source_frame"`; the explicit pair overrides `HOP_DOMAINS[hop]`, bypassing the `source_pts_to_frame` residual special-case.
**Minimal reproduction.**

```python
from gate3.relations import determine_relations
a = {"assertion_id":"a","time_domain":"source_pts",  "start":0,"end":100}
b = {"assertion_id":"b","time_domain":"source_frame","start":0,"end":100}
m = {"mapping_id":"bare","hop":"source_pts_to_frame","method":"identity","params":{},
     "validated_sample":[0,1,2],"residual":0,"reconstruction":False}
print(determine_relations([a,b],[m])["relations"])
# observed: [{'relation':'DUPLICATE','subjects':['a','b'],'carrier':'match_relation',
#             'coordinate_space':{'mapping_artifact_ref':'bare','mapping_id':'bare'}}]
```

**Observed:** all three return `determination: "RELATIONS_RECORDED"` with a `DUPLICATE` `match_relation`.
**Why.** `_mapping_fields` accepts any `dict`; `_transform_evidence_wellformed` requires only the FR-04 evidence fields plus a non-empty `mapping_id` string; `_connects_spaces` compares the declared pair as a **set**, and `_declared_domains` prefers an explicit pair over `HOP_DOMAINS[hop]`. A caller-authored, unattributable, internally incoherent dict therefore mints cross-space Match authority.
**Severity:** MAJOR (B38/`B42`), MODERATE (B41 direction is symmetric). **Load-bearing:** yes for the FR-12 "validated mapping / fully fail-closed" closure.
**Touched paths:** `src/gate3/relations.py:62-170`.

### `B23` / `B24` / `B36`: the admitted fabricated-manifest residual, confirmed (NOT a new blocker)

The freeze's `BLOCKER-5` explicitly states: *"Characterised residual, NOT closed: a wholly fabricated but internally consistent manifest (e.g. 47/47) cannot be defeated inside `receipt.py`."* This lane **confirms and extends** it:

* `B23` (library API, `build_receipt`): fabricated manifest with `failures=[]`, `modules_executed=47`, `tests_passed=47`, real complete inventory → `m3_would_be_claimable: true`, `evidence_errors: []`.
* `B24` (**shipped** `scripts/make-gate3-receipt.py`, from the repository root, real complete load-bearing inventory, only the suite/pass counts fabricated) → `returncode 0`, stdout `{"m3_would_be_claimable": true, "m3_blocked_by": null}`, and the emitted `docs/gate3/implementation-receipt.md` states `m3_would_be_claimable: True`.
* `B36` (inflated `100000/100000`) → `m3_would_be_claimable: true`. There is no upper bound tying the count to the real 73-module suite.

**Minimal reproduction (shipped CLI).**

```bash
# fabricate run-manifest.json containing: input_revision_refs=[a4fb19f4…], attempt_id=<expected>,
# idempotency_key="gate3-synthetic-implementation-suite", failures=[],
# tool_runtime_observations={"modules_executed":47,"tests_passed":47},
# output_artifact_digests=<the real load_bearing_digests()>, resource_evidence_ref=<real lease evidence>
python3 scripts/make-gate3-receipt.py --candidate-sha a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 \
  --passed 47 --evidence-dir <tmp-evidence> --run-manifest <fabricated-manifest>
# -> {"m3_would_be_claimable": true, "m3_blocked_by": null, ...}
```

**Severity:** MAJOR. **Load-bearing:** no — the freeze does not claim closure and the brief designates this the admitted residual. It is reported as `EXPLOIT` because the false receipt claimability is real.

### `B35`: pass-count attribution is bypassable by an attacker-supplied `expected_total_tests` (MAJOR, residual-adjacent)

**Authority attacked.** `BLOCKER-5` closure and `receipt.suite_completeness_errors`' own docstring: the caller's pass count is a *cross-check, never the authority*; with no manifest pass count and no expected total *"the claim cannot be attributed at all."*
**Input.** Manifest omits `tool_runtime_observations.tests_passed`; the caller-supplied verifier report's attestation carries `expected_total_tests=12`; caller `passed=12`.
**Minimal reproduction.** `build_receipt(..., passed=12, verifier_report_path=<report with attestation.expected_total_tests=12>, run_manifest_path=<manifest with modules_executed but no tests_passed>)` → observed `m3_would_be_claimable: true`, `suite_errors: []`.
**Why.** `receipt.py:146-150`: when `observed_passed is None` and `expected is not None`, the function falls through to `return []`, silently adopting the caller scalar. The unlock (`expected_total_tests`) lives in the attacker-supplied verifier report.
**Severity:** MAJOR. **Load-bearing:** for `BLOCKER-5`'s wording; the trust boundary is the same as the admitted residual (a fabricated/attacker-modified report), so it does not by itself widen the posture — but it is **outside** the residual's stated boundary ("wholly fabricated but arithmetically consistent manifest"), because here the manifest records no pass count at all.

### `B52`: A.6 cross-binding is skipped when the plan record omits its own identity (MODERATE boundary)

A plan record that omits `plan_id`/`plan_revision` renders the placement record of a **different** plan (`plan_id="FOREIGN"`, `plan_revision=9`) instead of refusing. `render_adapter._plan_cross_bind` compares identity only when the plan record declares it (`render_adapter.py:157-169`). The production record (`EditPlanRevision.to_record()`) always declares identity, so this is an API-boundary weakness, not a reachable production exploit. Reproduction: `SyntheticRenderAdapter().render({"plan_scope":"SYNTHETIC_FIXTURE","placements":["pX"]}, placement_records=[<A.7 record with plan_id="FOREIGN">])` → rendered, `scope="SYNTHETIC_FIXTURE"`. **Severity:** MODERATE. **Load-bearing:** no.

### `B55`: real/production export authority is declaration-only (MAJOR boundary — escalate, not counted as a gen-2 blocker)

A plain struct literal `EditorialDecision(principal_kind="human", principal_ref="real-editor-01", fixture_scope=None, …)` pinned as a REAL plan's `policy_decision_ref` yields `plan.export_eligible is True` and `to_record()["export_eligible"] is True`. No attestation, named input, signature or any other evidence distinguishes this from a real human decision inside the current scope, so production/export authority is manufactured from a declaration.
**Reproduction.** `EditorialDecision("dec-1","human","real-editor-01",<rid>,1,"ACCEPT","why",["keep"])` → `EditPlanRevision("P",1,[placement],{rid:binding_record},{rid:decision}, source_revision_ids=["revB"], plan_scope="REAL", policy_decision_ref=rid)` → `.export_eligible` is `True`.
**Judgement (honest):** I do **not** count this as an independent gen-2 blocker, because the frozen authority itself mandates the behaviour: `tests/gate3/test_editorial.py:4` asserts a bare human declaration is `real_authority_eligible`, and `test_fr11_plan_chain.py::test_control_plan_with_production_authorization_may_be_export_eligible` **requires** a pinned real-authority decision to be export-eligible. It is a genuine conflict between contract §2/FR-11 ("no synthetic or merely REAL-scoped structural record becomes production-export authorized") and the frozen positive controls, and it is **escalated for owner ruling**. If the owner reads FR-11's acceptance literally, this becomes a blocker; if the pinned human decision is intended to be the "explicit production-authorization record", it is an accepted trust boundary.

---

## 5. Defects (refused, but not by a named deterministic blocker)

Method requirement 3: a refusal that is only an incidental crash is a defect, not a clean rejection.

* **`B44` — `determine_relations` raises an unhandled `KeyError: 'start'`** when two same-space records omit `start`/`end`. `coordinate_space_key` succeeds (`"time_domain=source_pts"`), then `relations.py:183-186` indexes `a["start"]`/`a["assertion_id"]` directly. The module docstring claims *"Every check fails closed and never propagates a caller object's exception."* **Severity:** MODERATE (FR-12 robustness).
* **`B45` — `determine_relations` raises an unhandled `AttributeError: 'NoneType' object has no attribute 'get'`** for `records=[None, None]` (`coordinate_space_key` assumes `.get`). Same docstring contradiction. **Severity:** MODERATE.
* **`B53` — FR-11 revision digest does not commit to pinned refinement content.** Two revisions differing in tool identity, derivation and uncertainty share the same digest (`04dc314f…`), because `EditPlanRevision.digest` projects only `refinement_id` for `pinned_refinements`. Combined with `B14` (evidence can be mutated while `refinement_id` is unchanged), the chain does not commit to all pinned evidence bytes. No false authority flows from this alone (`refinement_id` is content-addressed on byte digest/interval/stream/domain/revision/attempt). **Severity:** LOW/MODERATE, not load-bearing for false authority.
* **`B60` — the shipped entry point's verifier self-check is CWD-relative.** `gate_guard.scan_gate_sources()` defaults to relative `src/gate3` and `canonical_contract_blob_digest()` to relative `docs/architecture/CANONICAL_CONTRACTS.md`; run from any other CWD, `gate3_does_not_import_other_gates` and `canonical_contract_blob_unchanged` FAIL and the receipt is `VERIFIER_REPORT_INVALID`. Over-rejection (not false-GREEN), but the FR-06 self-check is a property of the caller's working directory rather than of the code. **Severity:** LOW.
* **`B08` — reordered (`ctts`) bytes can never produce a binding refinement.** `parse_iso_bmff_timing` returns `pts_ticks` in **decode order** (non-monotonic for the `ctts_reorder_signed` fixture: `(0,120,40,80)`), a `PtsTable` must be non-decreasing, and the presentation-order table is refused with `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`. Fail-closed (no false authority) but the `BLOCKER-2` "reordered-bytes fixture" closure cannot be exercised end-to-end for a binding record; the T8 reorder path is unreachable. **Severity:** FUNCTIONAL GAP, not a false-GREEN.

---

## 6. What a `receipt.py`-only boundary can and cannot stop (honest assessment)

**Can stop** (all verified rejected, with the named deterministic reason in `raw/`): forged, absent, empty and unresolvable output-artifact inventories (`B26`–`B30`); incomplete inventory against the real recursive load-bearing surface; a candidate SHA placed in `idempotency_key` rather than `input_revision_refs` (`B25`); a manifest attempt not cross-bound to the verifier attempt (`B31`); empty or contradictory resource evidence (`B32`, `B33`); `tests_passed > modules_executed` (`B34`); a blank idempotency label (`B37`).

**Cannot stop:** any manifest whose *arithmetic and inventory are internally consistent*, because `receipt.py` has no independent per-module execution record to recompute against. That is the freeze's admitted residual, and it is genuine: `B23`/`B24`/`B36` show both the library and the **shipped CLI** reaching `m3_would_be_claimable: true` on fabricated counts, with a real, complete, digest-verified inventory. Additionally `B35` shows the pass-count cross-check is bypassable by omitting `tests_passed` and adding an attacker-controlled `expected_total_tests`. Closing the residual requires the authoritative runner to persist a per-module execution/attestation record that the receipt can recompute — not a `receipt.py`-local change.

---

## 7. NOT_OBSERVED

* **Effective child model identity — NOT_OBSERVED.** I could not verify this certifier child's effective model or reasoning effort from any supported runtime/config/metadata surface. The only runtime surface exposed is `DSH_SESSION_ID`/`DSH_WEB_URL`/`DSH_SHELL`/`DSH_HOME`. Repository-local `.codex/config.toml` declares `default_subagent_model = "gpt-5.6-luna"` / `default_subagent_reasoning_effort = "medium"`, but that is a Codex-lane default declaration, **not** verification of the effective model of this DSH session. Per `AGENTS.md` §21 this is recorded as a limitation, not asserted as verified.
* Prior certifier memos, sibling lanes, round-1 reports and `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md` — deliberately NOT read (sealed independence). Their findings are neither confirmed nor contradicted here.
* `RT-01`–`RT-04` — not executed (not authorized; forbidden by this lane's brief).
* Real/protected media, provider/cloud/model execution, downloads, production export, Gate/maturity promotion — NOT_OBSERVED / not attempted.
* Whether the owner intends `EditorialDecision(principal_kind="human")` to be declaration-only authority (see `B55`) — NOT_OBSERVED; requires the root's adjudication against the frozen positive controls.
* The two unhandled-exception defects (`B44`, `B45`) are recorded from direct calls; I did not attempt to determine whether a shipped path can reach `determine_relations` with such inputs (no shipped CLI calls `determine_relations`).

---

## 8. Verdict

`CERT_B_VERDICT: BLOCKERS`

Load-bearing false-authority findings that are **not** within the freeze's admitted residual:

1. **`B16` (BLOCKER)** — an unattributed, caller-authored `MATCHED` record manufactures a **technical-QC PASS**, contradicting FR-14's "every deterministic support item consumed for technical PASS is independently admissibly verified" and the `BLOCKER-4` closure as stated.
2. **`B14` (MAJOR, load-bearing)** — deleting the T8-required DTS evidence preserves binding eligibility *and* technical-QC PASS eligibility, contradicting frozen T8 and `BLOCKER-2`.
3. **`B38` / `B41` / `B42` (MAJOR, load-bearing)** — FR-12 cross-space `DUPLICATE` is licensed by a bare caller dict with no artifact provenance, and by mappings whose declared direction/hop contradict the evidence being recomputed, contradicting FR-12's "validated mapping" and the `BLOCKER-9` "fully fail-closed" claim.

Confirmed admitted residual (NOT counted as blockers): `B23`/`B24`/`B36` fabricated-but-consistent manifests, `B35` unattributed pass-count adoption.

Defects: `B44`, `B45` (unhandled exceptions), `B53`, `B60`, `B08`.

Escalated boundary (owner ruling): `B55` real/export authority is declaration-only.

Per the freeze §7, any justified load-bearing blocker in this result stops Root Epoch 1 with `STATIC_RE_CERTIFICATION_BLOCKED_AFTER_GEN2`.

**Evidence pointers:** `PREREGISTRATION.md`; `attacks_b.py`; `raw/B*.json` (62 per-attack records); `raw/SUMMARY.json`; `raw/control/` (frozen-surface control transcripts and runner artifacts).
