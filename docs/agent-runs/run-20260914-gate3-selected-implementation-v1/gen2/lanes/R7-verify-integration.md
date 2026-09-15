# R7 — Verify Integration (whole-chain coherence) — gen2 lane memo

**Lane:** `R7-verify-integration` (RED verification lane: verifier integration / whole-chain coherence)
**Branch:** `gen2/R7-verify-integration`
**Base SHA:** `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (confirmed clean at lane open)
**Head SHA:** the single lane tip commit that contains this memo and
`tests/gate3/test_gen2_r7_integration_seams.py` (resolvable with
`git log -1 --format=%H -- docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R7-verify-integration.md`);
the exact value is reported in the lane handoff to the parent.
**Epoch:** Gate-3 selected-candidate remediation generation 2
**Run ID:** `run-20260914-gate3-selected-implementation-v1`, sub-directory `gen2/`
**Maturity:** `M1_CONTRACTED` (unchanged; no promotion, no production edit)

Authority read at the base SHA: `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §2/§4/§6,
`static-recertification-1/root/ROOT_ADJUDICATION.md` §4, and the sealed certifier memos
(`memos/C-A-authority-spec.md`, `memos/C-C-integration-completeness.md`).

---

## 0. Lane open evidence

```
$ git rev-parse HEAD
6a38c5522ccac6c385bbcd567aa08633c4d94f26
$ git status --short
                                    # clean
$ git rev-parse --abbrev-ref HEAD
gen2/R7-verify-integration
```

Frozen baseline (all four mandated modules, before this lane added a file):

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr15_full_chain \
    tests.gate3.test_fx04_qc_identity_seam tests.gate3.test_fx01_receipt_binding \
    tests.gate3.test_fx02_authoritative_binding 2>&1 | tail -4
................................................
----------------------------------------------------------------------
Ran 48 tests in 0.510s

OK
```

---

## 1. DEMO-1 (FR-15) — is a genuinely claimable receipt reachable on an honest persisted chain?

**VERDICT: CONFIRMED — a positively claimable receipt IS reachable, through BOTH (a) the shipped CLI
and (b) the library API. DEMO-1 is a coverage/demonstration gap, not a code defect.**
**New test classification: CONTROL (passes now; it is the missing positive demonstration).**

### 1.1 Frozen surface (read + reproduced)

`tests/gate3/test_fr15_full_chain.py:429-436` calls `build_receipt` with **no** persisted evidence
paths, so `receipt.py:132` cannot reach the verifier and the test can only observe a blocked receipt:

```
VERIFIER_REPORT_PATH_MISSING, VERIFIER_REPORT_INVALID, m3_blocked_by = NO_VERIFIER_REPORT
```

The FR-15 `→ receipt` link is therefore never demonstrated positively in the frozen module. Note it
IS partially covered elsewhere: `test_fx_fr07_manifest_completeness.py:194-239` (library API) and
`TestShippedEntryPointBindsManifest::test_entry_point_consumes_the_persisted_run_manifest_by_default`
(`:345-373`, shipped CLI) already reach claimable receipts — but **neither chain executes the FR-15
render → mapping → reverse mapping → technical-QC links**, so the FR-15-specific positive is the gap.

### 1.2 Execution — (b) library API on the full Task-36 chain

Probe (`/tmp/r7/probe_fullchain.py`, synthetic fixtures only):

```
mapping status: exact
resolve: {'coordinate_domain': 'rendered_output', 'timeline_tick': 10, 'timeline_interval': (0, 50),
          'source_interval': (0, 50), 'placement_id': 'p1'}
qc.status: PASS
claimable: True blocked: None errors: []
```

`refine → decision → plan → placement → render → mapping → reverse mapping → verifier → technical QC
→ receipt` is honestly claimable (`m3_would_be_claimable=True`, `m3_blocked_by=None`,
`evidence_errors=[]`).

### 1.3 Execution — (a) shipped CLI `scripts/make-gate3-receipt.py`

The entry point is only claimable from a repository-shaped cwd (see MINOR-3): a scratch cwd with
`src` and `docs/architecture/CANONICAL_CONTRACTS.md` symlinked to the real bytes:

```
exit: 0
stdout: {
  "m3_would_be_claimable": true,
  "m3_blocked_by": null,
  "run_manifest_present": true,
  "evidence_errors": []
}
```

Control: the *same* entry point run from a non-repository cwd blocks with
`MANDATORY_CHECK_NOT_PASS:gate3_does_not_import_other_gates: FAIL` and
`MANDATORY_CHECK_NOT_PASS:canonical_contract_blob_unchanged: FAIL` — a live coupling of the shipped
receipt claimability to the process CWD (MINOR-3).

### 1.4 This is a demonstration gap, not a code defect

No production change is required for the positive path to exist. The frozen FR-15 module simply
never supplies the persisted evidence the same chain already produced. **PROPOSED GREEN DIRECTION
(not performed):** extend `test_fr15_full_chain.py::test_c1` (or keep the new R7 positive control) to
supply the persisted run manifest / verifier report / container measurement / resource evidence / B2
report and assert `m3_would_be_claimable is True`.

### 1.5 Permanent positive control added

`Demo1Fr15ChainReachesAReceiptPositively` (3 CONTROL tests):
`test_demo1_full_task36_chain_reaches_a_positively_claimable_receipt`,
`test_demo1_the_only_delta_from_the_frozen_negative_assertion_is_persisted_evidence`,
`test_demo1_shipped_cli_reaches_a_positively_claimable_receipt`.
The fixtures already satisfy the **repaired** FR-07 identity contract (candidate named by
`input_revision_refs`; manifest `attempt_id == expected_verifier_attempt_id`) and carry the completed
FR-08 digest inventory, so they do not depend on the BLOCKER-7 `idempotency_key` overload.

---

## 2. MINOR-1 (T2 latent) — decode-order composition PTS labelled as the retained presentation enumeration

**VERDICT: CONFIRMED. Fail-safe latent mislabel in a load-bearing field; NOT load-bearing for any
generation-2 blocker, but on the critical path of the FR-01/FR-02 repair lanes (same field). One
FR-02 assertion is unreachable.**
**New test classification: 2 RED (authority-derived) + 1 CONTROL (fail-safe).**

### 2.1 Execution

Probe on `ctts_reorder_signed` (`/tmp/r7/probe_minors.py`):

```
pts_ticks              : (0, 120, 40, 80)      <- decode-order composition PTS
presentation_pts_ticks : (0, 40, 80, 120)      <- sorted retained presentation enumeration
dts_ticks              : (0, 40, 80, 120)
has_b_frames, pts_equals_dts: 1 False
pts monotonic: False
PtsTable(raw pts_ticks): ValueError: presentation PTS must be non-decreasing
verified_measurement_artifact(measurement_record(m)): REFUSED: MEASUREMENT_ARTIFACT_PTS_NOT_MONOTONIC
refine(sorted presentation table).blocked: ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES
  produced_by_gate3_refinement_attempt: False
  is_binding_eligible: False
refine(raw table): caller-side ValueError: presentation PTS must be non-decreasing
```

### 2.2 Findings (file:line)

1. `src/gate3/container.py:128-137` emits `"pts_ticks": tuple(pts)` (decode order) and the correctly
   sorted enumeration as `"presentation_pts_ticks"` — which is **unused** anywhere in `src/`,
   `tests/` or `scripts/` (grep: only `container.py:134`; no test references it).
2. `container.verified_measurement_artifact` (`container.py:141-183`) is the *only* admissibility
   predicate for the FR-01 persisted-artifact branch, and it requires `pts_ticks` to be
   presentation-monotonic (`container.py:161`). Therefore the canonical artifact this module emits
   for a reordered source is refused by its own verifier: the FR-01
   "verified persisted measurement artifact" branch is unusable for reordered media.
3. `refinement.py:86,90-94` compares the caller table against `facts["pts_ticks"]` and
   `refinement.py:254` requires exact tuple equality. A caller who sorts correctly is refused with
   `ENUMERATION_DOES_NOT_MATCH_NAMED_BYTES`; a caller who does not is refused by an incidental
   caller-side `PtsTable` precondition. Neither is a deterministic FR-02 blocker
   (`refinement.py:296-299` / `ordinal.py` would be the authority-shaped refusal site).
4. **Unreachable FR-02 assertion:** `tests/gate3/test_fr02_presentation_ordinal.py:309-325`
   (`test_dts_evidence_requirement_is_enforced_not_merely_defined`) early-returns at `:319` because
   `is_binding_eligible(r)` is always `False` for this fixture; the T8 assertion at `:320-325` is
   **never executed** (confirmed: the sorted-table path returns a non-binding named blocker, the
   raw-table path raises before the call).

### 2.3 Load-bearing assessment

Not load-bearing for any of the nine BLOCKERs. It is fail-safe (both paths refuse; no forged
authority is possible). It **is** a cross-lane hazard because `pts_ticks` is exactly the field
BLOCKER-1 (`container.py:141-183`, `refinement.py:66-77,231-240`), BLOCKER-2
(`refinement.py:158-164,259-260`) and BLOCKER-3 (`refinement.py:153-155`) all read; a writer who
touches the enumeration comparison can entrench or silently shift it.

### 2.4 RED collision (must be serialized)

Making `pts_ticks` the presentation enumeration **breaks a frozen assertion**:
`tests/gate3/test_fr02_presentation_ordinal.py:281` asserts `tuple(m["pts_ticks"]) == (0, 120, 40, 80)`
for the very fixture whose name says decode order must **not** be reported as presentation PTS. The
root must re-author that assertion together with any MINOR-1 fix; the new RED test
`test_minor1_decode_order_composition_pts_cannot_be_the_retained_presentation_enumeration` names this
collision in its docstring.

**PROPOSED GREEN DIRECTION (not performed):** emit a single monotonic retained presentation
enumeration in `pts_ticks` (sorting, with decode-order composition PTS and DTS kept in distinct
fields), so that `verified_measurement_artifact` admits the emitted artifact and the ordered
`PtsTable` can be built; OR keep `pts_ticks` as-is and have `verified_measurement_artifact` consume
`presentation_pts_ticks` as the monotonic enumeration while explicit
`has_b_frames`/`pts_equals_dts`/`dts_ticks` evidence is recorded. Either way, re-author
`test_fr02:281` and re-enable `test_fr02:320`.

---

## 3. MINOR-2 (FR-06 provenance) — `producer_entry_point_id` is never set by the producer

**VERDICT: CONFIRMED, but the adjudication's framing is CORRECTED: same-path producer/verifier
detection is NOT reachable only from a hand-authored record. Purely cosmetic for BLOCKER-4/FR-06
closure.**
**New test classification: 2 CONTROL.**

### 3.1 Execution

```
honest record has producer_entry_point_id key?: False
is_binding_eligible: True
honest attestation agreement: AGREE independent: True
hand-authored same-path attestation agreement: DISAGREE independent: False
observation.producer_entry_point_id: gate3.verify.run_verification
```

Correction: `verify._declares_same_producer` (`verify.py:44-52`) reads `producer_entry_point_id`
**and** `method.tool` (string name or `tool.name`). `refine()` *does* populate `method.tool` from the
caller-supplied `tool_identity` (`refinement.py:365`), so an honest producer record whose
`tool_identity` names the verifier already trips the same-path detection:

```
honest record has producer_entry_point_id key: False
method.tool: {'name': 'gate3.verify.run_verification', 'version': '0.1'}
agreement: DISAGREE independent: False
```

So the FR-06 acceptance clause "same-path producer/verifier ... fail closed" is reachable from the
honest producer path; MINOR-2 is a provenance/coverage comment, not an unreachable acceptance.

### 3.2 Load-bearing assessment

Not load-bearing for BLOCKER-4. BLOCKER-4 lives in `evidence.may_consume_for_pass`
(`evidence.py:55-56`) and `qc.QCReport.status` (`qc.py:23-33,79-84`); neither consults
`producer_entry_point_id`. Closing BLOCKER-4 does not require populating the field.

**PROPOSED GREEN DIRECTION (not performed):** have `refine()` set
`producer_entry_point_id="gate3.refinement.refine"` (or a shared producing-entry-point constant) so
the FR-06 provenance record is complete and same-path detection does not depend on the tool-identity
channel; keep the existing `method.tool` read for backwards compatibility. At risk if changed:
`tests/gate3/test_fr06_verifier_attestation.py:68-105::test_fr06_same_path_producer_verifier_fails_closed`
(asserts the `method.tool` channel still works).

---

## 4. MINOR-3 — `gate_guard.scan_gate_sources` is cwd-relative and inspects only simple imports

**VERDICT: CONFIRMED. Cannot mask a scope violation that would otherwise pass (it fails closed), but
its coverage is incomplete for dynamically mediated imports, and the cwd-relative root covertly
couples the shipped receipt's claimability to the process CWD.**
**New test classification: 1 RED (coverage) + 2 CONTROL.**

### 4.1 Execution

```
scan_gate_sources() from repo root: 29 files
plain import findings: ['.../plain.py: import gate0.util', '.../plain.py: from gate2.x import']
dynamic import findings: []
scan_gate_sources() from non-root cwd: (0, 'GATE3_SOURCE_ROOT_MISSING: src/gate3')
```

Code: `gate_guard.py:1-18` walks only `ast.Import`/`ast.ImportFrom` and resolves `root="src/gate3"`
against the process CWD (`gate_guard.py:14-16`).

### 4.2 Gen2 relevance

- Plain forbidden imports ARE caught, and a missing root fails **closed**
  (`verify.run_verification:153` sets `gate3_does_not_import_other_gates = FAIL`). A gen2 repair
  cannot silently introduce a statically visible Gate-0/1/2 dependency.
- A gen2 repair *could* introduce an `importlib`/`__import__`-mediated dependency and the mandatory
  verifier check would not see it. No such usage exists today (`NOT_OBSERVED` beyond the synthetic
  probe).
- The cwd coupling is a real integration hazard: the shipped CLI is only claimable from a
  repository-shaped cwd because `run_verification` also resolves `canonical_contract_blob_digest()`
  from `docs/architecture/CANONICAL_CONTRACTS.md` relative to the CWD (`verify.py:13-17`). Any lane
  that runs the shipped entry point from another directory sees a false block. Demonstrated live in
  §1.3.

**PROPOSED GREEN DIRECTION (not performed):** resolve the scan root (and the canonical-contract path)
from the module/repo location rather than the process CWD, and emit an explicit
`DYNAMIC_IMPORT`/`DYNAMIC_GATE_REFERENCE` finding for `importlib.import_module` / `__import__`
call sites.

---

## 5. MINOR-4 — the frozen `test_c3` raise is satisfied by the FR-01 gate, not the REAL-scope rule

**VERDICT: CONFIRMED. The masked assertion is real; the named rule is genuinely covered elsewhere
(`test_fx06_principal_authority.py:148-156`). Not a blocker.**
**New test classification: 2 CONTROL.**

### 5.1 Execution (throwaway copy inside the R7 module; original test untouched)

The frozen literal (`test_fr15_full_chain.py:458-464`) has no `validation_results` byte-authority
entry, so `is_binding_eligible` is `False` and `plan.py:51` raises **before** `plan.py:59`:

```
bare refinement raise: not an authoritatively binding-eligible gate3 refinement
                       (FR-01 byte-bound evidence required)
```

With a genuinely binding refinement, the named rule fires with the exact message:

```
binding eligible: True
decision.real_authority_eligible: False
REAL plan raise: real plan requires real human
```

`tests/gate3/test_fx06_principal_authority.py:148-156`
(`test_real_scope_plan_cannot_pin_fixture_addressed_principal`) uses `binding_ref(...)` from
`test_fx06` and asserts the exact message, so the rule is genuinely covered.

**PROPOSED GREEN DIRECTION (not performed):** re-author `test_fr15_full_chain.py::test_c3` to pin a
genuinely binding refinement (as the new CONTROL does) or rename it to the FR-01 predicate it
actually exercises.

---

## 6. Cross-lane collision / dependency map (primary deliverable)

### 6.1 Production surfaces each repair must touch

| Repair | Primary production surfaces (file:line at base SHA) | Secondary |
| --- | --- | --- |
| BLOCKER-1 (FR-01 artifact branch shape-only) | `container.py:141-183` (`verified_measurement_artifact`), `refinement.py:66-77` (`_resolve_byte_authority`), `refinement.py:231-240` (`_remeasured_facts`) | `evidence.py:34-41`, `verify.py:19-42` |
| BLOCKER-2 (FR-02 T8 not re-derived) | `refinement.py:158-164` (`_dts_evidence_ok`), `refinement.py:259-260` (`_byte_authority_covers`) | `ordinal.py:dts_evidence_required`, `plan.py:51` |
| BLOCKER-3 (FR-02 `source_frame` endpoints unbounded) | `refinement.py:153-155` (`_binding_covers`), `refinement.py:296-299` (`refine`) | `ordinal.py:FrameOrdinalBasis` |
| BLOCKER-4 (FR-06/FR-14 QC over unbound support) | `evidence.py:55-56` (`may_consume_for_pass`), `qc.py:23-33,79-84` | `refinement.py:317,334` (content-addressing of `refinement_id`) |
| BLOCKER-5 (FR-07 pass-count circular) | `receipt.py:98-128` (`suite_completeness_errors`), `receipt.py:154` | `scripts/run-gate3-suite.sh:49` (`tests_passed` = executed modules minus failing modules) |
| BLOCKER-6 (FR-07 digest inventory ignored) | `receipt.py:139-151`, `receipt.py:171` | `runmanifest.py:70-98` (`reconcile_output_artifact_digests`) |
| BLOCKER-7 (FR-07 candidate/attempt identity) | `receipt.py:149`, `receipt.py:157-158` | `runmanifest.py:146-159`, `scripts/run-gate3-suite.sh:45-49` |
| BLOCKER-8 (FR-03/FR-10 tail schema) | `schemas/gate3/refinement.json:3-4` (per `additionalProperties:false`, `extent_state`/`last_frame_extent`/`tail_measurement_ref` unpublished), `refinement.py:371-374` | `schema_subset.py`, `plan.py:84` (`to_record`) |
| BLOCKER-9 (FR-12 mapping proof) | `relations.py:26-34` (`_mapping_proof`), `relations.py:37-44` (`_licensing_proof`) | `mapping.py:120-154` (`computed_exactness`, `may_support_binding`, `validate_hop`) |
| MAJOR-1 (FR-09 empty resource evidence) | `lease.py:49-77`, `receipt.py:166` (`NO_RESOURCE_EVIDENCE`/`RESOURCE_FAILURE` gates) | `scripts/run-gate3-suite.sh` lease evidence |
| MAJOR-2 (FR-02/FR-10 int/bool/float stream seam) | `refinement.py:83-85,146-147`, `schemas/gate3/refinement.json` | `container.py:163-166` |
| MAJOR-3 (FR-11 empty `source_revision_ids`) | `plan.py:53-54` | `plan.py:37,84` |
| MAJOR-4 (FR-10/FR-15 `placements` type) | `schemas/gate3/edit_plan_revision.json:12` (`items: string`), `render_adapter.py:107-109,126-127` | `plan.py:37,84`, `schema_subset.py:49-51` (enforces `items`) |
| MINOR-1 (R7) | `container.py:128-137`, `container.py:141-183` | `refinement.py:86-94,254` |
| MINOR-3 (R7) | `gate_guard.py:1-18`, `verify.py:13-17,153` | `scripts/make-gate3-receipt.py` (cwd-dependent claimability) |

### 6.2 Hotspots on multiple lanes' critical paths

1. **`src/gate3/refinement.py` — 5 lanes collide.** BLOCKER-1 (`:66-77,231-240`), BLOCKER-2
   (`:158-164,259-260`), BLOCKER-3 (`:153-155,296-299`), BLOCKER-4's content-addressing
   (`:317,334`), MAJOR-2 (`:83-85,146-147`). **Single writer required.** A naive BLOCKER-2 fix that
   sets `dts_evidence_required` from the *bytes* instead of the record flag touches the same object
   literal BLOCKER-1's `_remeasured_facts` and BLOCKER-3's `_binding_covers` read.
2. **`src/gate3/receipt.py` — 3 BLOCKERs + 1 MAJOR + DEMO-1 collide.** BLOCKER-5 (`:98-128,154`),
   BLOCKER-6 (`:139-151,171`), BLOCKER-7 (`:149,157-158`), MAJOR-1 gate (`:166`). **Single writer
   required.** The `gates` order at `:166-167` decides which axis a receipt reports; a fix in one
   blocker can change another blocker's reported axis and break its test's asserted vocabulary.
3. **`src/gate3/container.py` — BLOCKER-1 + MINOR-1.** `verified_measurement_artifact` (`:141-183`)
   and the enumeration it validates (`:128-137`). A BLOCKER-1 writer must decide MINOR-1's field
   semantics first, or the two fixes conflict.
4. **`src/gate3/evidence.py` + `src/gate3/qc.py` — BLOCKER-4 only, but jointly with refinement.py**
   (`may_consume_for_pass` cannot be tightened to byte authority without a content-addressed subject
   key from `refinement.py:317,334`).
5. **`schemas/gate3/refinement.json` — BLOCKER-8 + MAJOR-2.** Both edit the same closed schema
   (`additionalProperties:false` + `required`).
6. **`schemas/gate3/edit_plan_revision.json` + `plan.py` + `render_adapter.py` — BLOCKER-8 family /
   MAJOR-4 / MAJOR-3.** MAJOR-4 must make plan and adapter agree on A.6's `items: string`.
7. **`src/gate3/runmanifest.py` — BLOCKER-6 + BLOCKER-7** (inventory and identity are both read by
   `receipt.py`).

### 6.3 Existing tests that a naive repair would break (file:line + method)

**BLOCKER-1 / BLOCKER-2 / BLOCKER-3 (tightening the binding predicate) — over-rejection risk:**

- `tests/gate3/test_fx02_authoritative_binding.py:218` `test_control_honest_byte_bound_record_stays_authoritative_and_pinnable`
- `tests/gate3/test_fr01_source_authority.py:171` `test_honest_byte_derived_derivation_can_bind`
- `tests/gate3/test_fx01_absent_typed_fields.py:222` `test_honest_bound_chain_with_all_typed_fields_present_is_claimable`
- `tests/gate3/test_fr02_presentation_ordinal.py:433` `test_positive_control_honest_single_track_cfr_measurement_and_source_pts_binding`, `:448` `test_positive_control_duplicate_pts_enumeration_is_retained_not_deduped`, `:460` `test_positive_control_single_nonnegative_edit_list_origin_stays_measurable`
- R7 guard: `CrossLaneCollisionGuards::test_collision_honest_named_byte_refinement_stays_binding_eligible`

**MINOR-1 (if `pts_ticks` becomes presentation-ordered):**

- `tests/gate3/test_fr02_presentation_ordinal.py:271` `test_ctts_decode_order_cannot_be_reported_as_presentation_pts` — the **frozen assertion at `:281`** asserts the decode-order tuple; must be re-authored.
- `tests/gate3/test_fr02_presentation_ordinal.py:309` `test_dts_evidence_requirement_is_enforced_not_merely_defined` — its assertion at `:320-325` is currently unreachable and should become reachable.

**BLOCKER-4 (tightening `may_consume_for_pass` / QC keys) — over-rejection risk:**

- `tests/gate3/test_fr14_technical_qc_coverage.py:114` `test_one_verified_plus_one_unverified_support_cannot_pass`, `:252` `test_fully_verified_support_can_pass`, `:277` `test_matched_deterministic_replayable_support_is_admissible`
- `tests/gate3/test_fx04_qc_identity_seam.py:260` `test_honest_fully_verified_support_still_passes`, `:266` `test_honest_multi_subject_support_still_passes`, `:277` `test_honest_mandatory_checks_still_pass`
- `tests/gate3/test_fr15_full_chain.py:313` `test_c1_full_task36_chain_fixture_to_receipt` (QC PASS), `:524` `test_a2_technical_qc_of_rendered_artifact_needs_matching_verifier_subject`
- `tests/gate3/test_fr06_verifier_attestation.py:68` `test_fr06_same_path_producer_verifier_fails_closed` (if `producer_entry_point_id`/`method.tool` semantics change)
- R7 guard: `CrossLaneCollisionGuards::test_collision_honest_technical_qc_single_verified_support_still_passes`

**BLOCKER-5 (pass-count attribution) — the runner invariant `tests_passed <= modules_executed`
(`run-gate3-suite.sh:49`) is satisfiable** because the runner records `tests_passed` as executed
**modules** minus failing modules. At risk if a repair instead compares against method counts:

- `tests/gate3/test_fx_fr07_manifest_completeness.py:259` `test_unattributable_scalar_cannot_ride_on_a_single_module_record`, `:272` `test_manifest_without_modules_executed_blocks_claimability`, `:287` `test_caller_scalar_without_any_manifest_blocks_claimability`, `:301` `test_zero_passing_tests_blocks_claimability`
- `tests/gate3/test_fr07_receipt_claimability.py:253`+ (all `TestFr07ReceiptClaimability` cases via `_build_honest_chain`, `:186` records `tests_passed: 1` with `modules_executed: 7`)

**BLOCKER-6 (manifest digest inventory) — HIGHEST cross-lane risk.** Every frozen *honest* chain
manifest omits `output_artifact_digests`. A repair that **requires** the key or reconciles it at
claim time will break:

- `tests/gate3/test_fx_fr07_manifest_completeness.py:122-191` `_honest_chain` manifest at `:165-171` (no `output_artifact_digests`) → affects `:201`-`:307` cases
- `tests/gate3/test_fx_fr07_manifest_completeness.py:345` `test_entry_point_consumes_the_persisted_run_manifest_by_default` (hand-written manifest at `:325-333`, no `output_artifact_digests`)
- `tests/gate3/test_fr07_receipt_claimability.py:180-187` `_build_honest_chain` manifest (no `output_artifact_digests`) → affects `:253-408` cases
- `tests/gate3/test_fx01_absent_typed_fields.py:222` `test_honest_bound_chain_with_all_typed_fields_present_is_claimable` (chain manifest)
- `tests/gate3/test_fr08_run_manifest.py:256,286,336,366` (inventory recompute tests)
- The R7 DEMO-1 fixtures are robust: they build manifests through `build_run_manifest`, which completes the inventory.

**BLOCKER-7 (candidate/attempt identity) — second highest.** A repair that compares the manifest
`attempt_id` with `expected_verifier_attempt_id` breaks:

- `tests/gate3/test_fx_fr07_manifest_completeness.py:345` `test_entry_point_consumes_the_persisted_run_manifest_by_default` — its manifest (`:325-333`) has **no `attempt_id`**, while the CLI verifies with the hardcoded `receipt-attempt`: the test would block with `CANDIDATE_IDENTITY_UNBOUND` and fail its `exit_code == 0` / `claimable is True` assertion. **The root must re-author this manifest.**
- `tests/gate3/test_fx_fr07_manifest_completeness.py:272` `test_manifest_without_modules_executed_blocks_claimability` — manifest has only `idempotency_key`; after dropping that overload it also fails identity, but the asserted suite axis still fires first (medium risk).
- `tests/gate3/test_fr07_receipt_claimability.py:180-187` and the R7 fixtures are robust (`attempt_id == ATTEMPT_ID == expected`).

**BLOCKER-8 (tail fields published / schema shape):**

- `tests/gate3/test_fr10_appendix_a_conformance.py:104` `test_all_twelve_exist_parse_and_close_unknown_fields`, `:110` `test_required_key_sets_are_exact`, `:211` `test_representative_RUNTIME_records_conform_to_their_schemas`, `:288` `test_producers_refuse_to_emit_a_record_their_own_schema_rejects`, `:482` `test_A3_refinement_admits_supersedes_and_superseded_by`
- `tests/gate3/test_schemas.py:104,110,141,211`
- `tests/gate3/test_fr03_tail_state.py` (tail record shape), `tests/gate3/test_catalog.py`, `tests/gate3/test_contract_compat.py`, all `test_m3_*` tail flows

**BLOCKER-9 (FR-12 mapping proof) — must not over-tighten the validated-mapping positive:**

- `tests/gate3/test_fr12_match_comparability.py:233` `test_g_a_mapping_that_is_not_validated_does_not_authorise_a_match`, `:260` `test_i_validated_mapping_permits_a_genuinely_mapped_match`, `:280` `test_j_same_coordinate_space_duplicate_still_matches_and_carries_proof`, `:291` `test_k_same_coordinate_space_overlap_still_matches`
- `tests/gate3/test_relations.py:4` `test_overlap` (bare dicts, legacy comparable space must stay `OVERLAP`)

**MAJOR-2 (stream-index type guard):** `tests/gate3/test_fr01_source_authority.py:105`
`test_forged_stream_index_against_named_bytes_cannot_bind`, `tests/gate3/test_refinement.py`,
`tests/gate3/test_fx02_authoritative_binding.py:44-79` (`forged_record` uses `stream_index=0`).

**MAJOR-3 (empty `source_revision_ids`):** `tests/gate3/test_plan.py:18` `test_json`,
`tests/gate3/test_fr11_plan_chain.py`, `tests/gate3/test_m3_revision.py`,
`tests/gate3/test_fx02_authoritative_binding.py:228` `test_control_honest_byte_bound_record_stays_authoritative_and_pinnable`
(pins with `source_revision_ids=["rev-honest"]`).

**MAJOR-4 (`placements` type coherence):** `tests/gate3/test_fr15_full_chain.py:313`
`test_c1_full_task36_chain_fixture_to_receipt` and `:496` `test_a1_reverse_resolution_rejects_mapping_contradicting_rendered_output`
(feed `render_adapter.render` **dict** segments via `_plan_segment()`),
`tests/gate3/test_render_roundtrip.py`, `tests/gate3/test_m3_end_to_end.py`,
`tests/gate3/test_fr10_appendix_a_conformance.py:211,495` `test_A6_edit_plan_revision_admits_producer_and_policy_refs`,
`tests/gate3/test_schemas.py:104`.

**MAJOR-1 (resource evidence):** `tests/gate3/test_fr09_resource_recovery.py`,
`tests/gate3/test_lease.py`, `tests/gate3/test_suite_budget.py`,
`tests/gate3/test_fr07_receipt_claimability.py` `_resource_evidence()` at `:106`.

### 6.4 Contract §6 ordering constraints that bound writer serialization

`FR-01 → FR-02/03`, `FR-02 → FR-04`, `FR-04 → FR-12/FR-15`, `FR-11 → FR-13`,
`FR-06/10 → FR-14`, `FR-01/02/04/06/07/11/13/14 → FR-15`, and
`FR-06/08/09/10/14/15 → final FR-07 claimability closure`. The pair `FR-07 → FR-15` and
`FR-15 → final FR-07 closure` is **not a cycle in effect**: the *provisional* FR-07 binding
(already present) precedes FR-15, while the *final* FR-07 claimability closure — BLOCKER-5/6/7 —
must run last, after the FR-15 receipt link is positively demonstrated. **Serialization
consequence:** the receipt.py writer group (BLOCKER-5/6/7/MAJOR-1) is the terminal group, and the
DEMO-1 positive control should be re-run after it lands.

---

## 7. Files created

- `tests/gate3/test_gen2_r7_integration_seams.py` (718 lines) — 15 tests: 12 CONTROL (pass), 3 RED (fail at base SHA).
- `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/R7-verify-integration.md` — this memo.

No other file was created or modified. `git status --short` before commit showed only
`?? tests/gate3/test_gen2_r7_integration_seams.py`; `docs/gate3/` was not created.

---

## 8. Exact commands and verbatim observed output

Command A — the R7 module:

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r7_integration_seams -v
```

Verbatim result (summary):

```
CONTROL: BLOCKER-1/2/3 tighten the FR-01/FR-02 binding predicate; the honest ... ok
CONTROL: BLOCKER-4 tightens QC support admissibility; a single genuinely verified, ... ok
CONTROL: refine -> decision -> plan -> placement -> render -> mapping -> reverse mapping ... ok
CONTROL: the shipped ``scripts/make-gate3-receipt.py`` entry point is positively ... ok
CONTROL: reproduce the frozen 429-436 shape and show the exact delta. ... ok
RED: ``pts_ticks`` must be the retained *presentation* enumeration, not decode-order ... FAIL
RED: the canonical artifact ``measurement_record(parse_iso_bmff_timing(x))`` emits for a ... FAIL
CONTROL: T2/FR-02 acceptance — a reordered source either derives presentation/DTS ... ok
CONTROL: the FR-06 provenance field is absent from every honest producer record. ... ok
CONTROL: FR-06 acceptance ("same-path producer/verifier ... fail closed") is reachable ... ok
RED: a dynamically mediated dependency on another gate is not caught. ... FAIL
CONTROL: outside the repository root the guard reports a missing root (fail-closed). ... ok
CONTROL: the guard's actual coverage — plain ``import`` / ``from ... import``. ... ok
CONTROL: reproduce the frozen case (a throwaway copy inside this module) and show the ... ok
CONTROL: with a genuinely binding refinement the REAL-scope synthetic-principal rule is ... ok
----------------------------------------------------------------------
Ran 15 tests in 0.236s

FAILED (failures=3)
```

The three RED failures, verbatim assertions:

```
AssertionError: Tuples differ: (0, 120, 40, 80) != (0, 40, 80, 120)
  ... MINOR-1 RED: the field the whole binding chain consumes as the retained presentation
  enumeration (refinement.py:86,90-94,254) is decode-order composition PTS; the correctly sorted
  enumeration sits in the strictly unused `presentation_pts_ticks`

AssertionError: unexpectedly None : MINOR-1 RED: the persisted measurement artifact the module
  itself emits for a reordered source must be admissible to its own verifier ... got
  'MEASUREMENT_ARTIFACT_PTS_NOT_MONOTONIC'

AssertionError: [] is not true : MINOR-3 RED: an importlib/__import__-mediated forbidden-gate
  dependency must be flagged as a potential scope violation ...
```

Command B — the whole frozen suite with the new module present:

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
----------------------------------------------------------------------
Ran 501 tests in 2.813s

FAILED (failures=3, skipped=1)
```

`501 - 15 = 486` matches the certified frozen baseline (`ROOT_ADJUDICATION.md` §2); the single skip
is the documented conditional skip in `test_suite_budget.py`
(`docs/gate3/evidence/lease-evidence.json` absent). No existing test changed state.

---

## 9. PROPOSED GREEN DIRECTION (not performed)

1. **DEMO-1:** add the persisted-evidence positive to the FR-15 chain (R7's CONTROL already does it);
   no production change needed.
2. **MINOR-1:** emit one monotonic retained presentation enumeration in `pts_ticks` (or admit
   `presentation_pts_ticks` in `verified_measurement_artifact`), keeping decode-order composition PTS
   and DTS in distinct fields; re-author `tests/gate3/test_fr02_presentation_ordinal.py:281` and make
   `:320-325` reachable. Sequence **before** BLOCKER-1/2/3 edit the same field.
3. **MINOR-2:** populate `producer_entry_point_id` in `refine()`; keep the `method.tool` channel.
4. **MINOR-3:** resolve the gate-scan root and canonical-contract path from the repository location;
   add a dynamic-import finding.
5. **MINOR-4:** re-author `test_fr15_full_chain.py::test_c3` to pin a genuinely binding refinement.
6. **Serialization:** single writer for `refinement.py`, single writer for `receipt.py`; the
   `container.py` writer owns both BLOCKER-1 and MINOR-1; the receipt group lands last per §6.

---

## 10. NOT_OBSERVED

- Real-media, protected/archive-media, provider/cloud/model execution, network, or `RT-01`–`RT-04`
  behaviour: not executed and not inferred.
- Whether any generation-2 repair implementation exists: none exists at the base SHA; every repair
  assessment is a code-read plus synthetic-execution projection, not an observation of a repair.
- Dynamic forbidden-gate imports in the actual `src/gate3/**`: none observed; MINOR-3's dynamic-import
  gap is demonstrated only with a synthetic probe module in `/tmp`.
- Non-macOS/non-repository-root behaviour of the shipped CLI: only the macOS worktree and scratch
  cwds were exercised; the cwd coupling is asserted from code (`gate_guard.py:14`,
  `verify.py:13-17`) plus the two observed runs.
- Whether a future MINOR-1 fix keeps `presentation_pts_ticks` or reuses `pts_ticks`: deliberately
  left open; the collision with `test_fr02:281` is recorded rather than resolved.
