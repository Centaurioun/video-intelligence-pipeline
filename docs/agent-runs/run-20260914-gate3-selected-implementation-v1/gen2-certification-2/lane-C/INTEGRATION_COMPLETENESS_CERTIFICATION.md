# Gate-3 Static Re-Certification — Generation 2 — Lane C (Integration / Completeness / Regression)

**Certifier:** C (fresh, independent, sealed)
**Run:** `run-20260914-gate3-selected-implementation-v1`, `gen2-certification-2`, lane `C`
**Lane branch:** `gen2cert/C-integration-completeness`
**Lane tip at audit time:** `5cb60cf80b4b99ebb75c333f6b50359d1587b494` (documentation-only correction on top of the certified SHA)
**CERTIFICATION_SHA (certified subject):** `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`
**Gen-2 base:** `6a38c5522ccac6c385bbcd567aa08633c4d94f26`
**Red-wave base used by the static checks:** `f6b4df2638273bcf10140551573fd90b5110b0b9`
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-cert2/lanes/C-integration-completeness`

**CERT_C_VERDICT: ACCEPTABLE**

---

## 0. Seal, subject identity, and sealing discipline

### 0.1 Subject-identity proof

```
$ git rev-parse HEAD
a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932      # at lane start (clean tree, `git status --short` empty)
```

The delegating agent later committed one documentation-only correction (the wrong
`GEN2_CANDIDATE_SHA` value in `SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md`), moving the lane tip
to `5cb60cf`. The certified subject is unchanged; the proof is byte-identity over every
non-documentation path:

```
$ git diff --name-only a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 HEAD -- src tests schemas scripts
                                        # <- EMPTY
$ git diff --name-status a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932 HEAD
M   docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md
```

Ancestry: `f6b4df26` → `6a38c552` → `a4fb19f4` → `5cb60cf`, each an ancestor of `HEAD`
(`git merge-base --is-ancestor` = true for all three). All audit work below is against the code as
it exists at `a4fb19f4`; `git diff --name-only a4fb19f4 HEAD -- src tests schemas scripts` is empty,
so every executed result applies to the certified SHA.

### 0.2 Sealing

Read before forming my own conclusions: the execution contract, the execution authorization, the
four `AGENTS.md` files, the implementation plan's Appendix A (`A.6`/`A.7`/`A.12`). Read **last**:
`docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md` (the object of certification).

I did not read `static-recertification-1/**`, `certification-round-1/**`, `gen2/lanes/**`, any sibling
lane, or `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md`. My pre-freeze conclusions were
written to `pre_freeze_independent_conclusions.md` in this directory **before** opening the freeze
artifact.

**Disclosure of one incidental exposure.** An early repository-wide `grep` for `last_frame_extent`
(E: `grep -rn ... --include=*.md .`) returned one matching line from
`docs/gates/gate3/SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md` (a row naming that file's
BLOCKER-8 as a deficit). I did not open that file; all later searches excluded it. The item-1
verification reported in §2 was already mandated by my own brief and was executed independently
against the schema, the producer and the binding predicate — the exposure did not supply any
conclusion below, but it is recorded for completeness. No other prior-certifier material was read.

### 0.3 Constraints honoured

No production code, test, schema, script or fixture was modified. The only files I created are this
memo, the pre-freeze note, and six probe scripts, all under
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-C/`. No
delegation, no network, no providers/models, no protected or real media, all fixtures synthetic and
in-repo. `RT-01`–`RT-04` were not run (and independently: no tracked RT execution evidence exists —
see §8.4).

---

## 1. Mandated commands and their verbatim key output

### 1.1 `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'`

Run four times. Runs 1–2 were executed **before** the authoritative runner had created its evidence
artifact; runs 3–4 after. Full stdout:

```
......................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................x....x.............................................................................................................s.................
----------------------------------------------------------------------
Ran 667 tests in 4.441s

OK (skipped=1, expected failures=2)
```
(clean tree, `docs/gate3/evidence/lease-evidence.json` absent — `exit 0`)

```
......................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................................x....x..........................................................................................................................................................................................................
----------------------------------------------------------------------
Ran 667 tests in 4.204s

OK (expected failures=2)
```
(after `scripts/run-gate3-suite.sh` had created `docs/gate3/evidence/lease-evidence.json` — `exit 0`)

All four runs: `exit 0`, `Ran 667 tests`, `OK`, `expected failures=2`. The only difference is the
single artifact-conditional skip (§5.3). Determinism evidence in §6.

### 1.2 `bash scripts/run-gate3-suite.sh` (run 1 of 2)

```
{
  "modules_executed": 73,
  "modules_expected": 73,
  "complete_suite_wall_clock_seconds": 7.721572292037308,
  "attempt_id": "attempt-20260915T131058Z-37667-683dd146efc1a821",
  "idempotency_key": "gate3-synthetic-implementation-suite",
  "candidate_revision": "5cb60cf80b4b99ebb75c333f6b50359d1587b494",
  "manifest_path": "docs/gate3/run-manifest.json",
  "manifest_sha256": "5980c8b313ce6c22c8db9d026f0f770f7e291c9e1dd891d6c59eac68fc875ec9",
  "staging": [
    "docs/gate3/run-manifest.json",
    "docs/gate3/evidence/lease-evidence.json"
  ],
  "resource": {
    "observed_wall_clock_seconds": 7.682660458958708,
    "observed_peak_disk_mib": 1.1144609451293945,
    "observed_max_heavy_children": 1,
    "configured_concurrency": 1,
    "ceilings": { "wall_clock_seconds": 300, "disk_mib": 256, "concurrency": 1 },
    "resource_failure": null,
    "owner_pid": 37667,
    "attempt_id": "attempt-37667-1789477850861082000",
    "run_id": null,
    "lock_path": "/var/folders/7v/.../T/gate3-heavy-lease.lock",
    "suite_completed": true,
    "phases": [ "C" ],
    "phase_windows": [ { "name": "C", "seconds": 0.03531325003132224, "completed": true } ]
  },
  "failures": []
}
```
`exit 0`. Run 2 (`exit 0`, same shape): `attempt_id attempt-20260915T131751Z-40806-0eb78f9520d92c14`,
`manifest_sha256 6c0443f1a8b2ba152c0b81908345ba7b4dc16fafecc3c8f124de7501a36119f8`, staging now also
includes `docs/gate3/evidence/verification-report.json` (created by the verifier), `failures: []`.
**Distinct `attempt_id` across the two runs, identical `idempotency_key`** — the FR-08 identity split
is real, not nominal.

### 1.3 `python3 scripts/verify-gate3.py`

`exit 0`; stderr `verify-gate3: PASS`. Key report fields (stdout is sorted JSON):

```
"verification_verdict": "PASS",
"mandatory_checks_passed": true,
"mandatory_check_failures": [],
"verifier_entry_point_id": "gate3.verify.run_verification",
"producing_entry_point_ids": ["gate3.refinement.refine", "gate3.fixturegen.generate_fixture"],
"checks": [
  {"check": "gate3_does_not_import_other_gates",     "result": "PASS"},
  {"check": "independent_re_derivation",             "result": "PASS"},
  {"check": "source_stream_and_tail_identity",       "result": "PASS"},
  {"check": "canonical_contract_blob_unchanged",     "result": "PASS"}
],
"attestation": {
  "agreement": "AGREE",
  "independent_of_producer": true,
  "attestation_id": "att_4ebbd4f27fed25fc",
  "method": "re-derive-source-pts-stream-tail-from-container",
  "named_input_digest": "56ab06f32f6975e7d2a2776b6fdf8c300377a63deea9fc87f66a336977fef88a",
  "named_inputs": ["docs/gate3/evidence/verify-fixture/verify.mp4"],
  "residual": 0, "tolerance": 0
},
"NOT_OBSERVED": ["protected-media processing", "provider inference", "model execution"]
```

### 1.4 `gate3_static_checks.py --repo . --base f6b4df26… --check placeholders,scope,blob,schemas,properties,inventory,suite`

`exit 0`. Verbatim (identical in both invocations; only the sampled wall-clock of the nested unit
run differs):

```
gate3_static_checks  repo=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-cert2/lanes/C-integration-completeness
base=f6b4df2638273bcf10140551573fd90b5110b0b9  head=5cb60cf80b4b99ebb75c333f6b50359d1587b494  changed_paths=184

[placeholders] PASS

[scope] PASS
  integrated paths checked: 184

[blob] PASS
  MATCH  docs/architecture/CANONICAL_CONTRACTS.md: blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b size=9755 sha256=87d3b05e15d68afb2e11377e83c82e57efba408102c3541e7c403c2405d38daa

[schemas] PASS
  all 12 schemas conform structurally to Appendix A

[properties] PASS
  all 12 schemas declare exactly the Appendix-A property sets (plus sanctioned additive deltas)

[inventory] PASS
  recursive load-bearing entries: 123
  top-level-glob entries: 118
  entries the runner's non-recursive glob OMITS: 5
    omitted: scripts/make-gate3-receipt.py
    omitted: scripts/run-gate3-suite.sh
    omitted: scripts/verify-gate3.py
    omitted: tests/gate3/fixtures/__init__.py
    omitted: tests/gate3/fixtures/catalog.json

[suite] PASS
  CORRECT unit invocation (PYTHONPATH=src) exit=0
    unit: Ran 667 tests in 4.360s
    unit: OK (expected failures=2)
  authoritative runner exit=0
    runner:   "failures": []

OVERALL: PASS
```

---

## 2. Item 1 — Producer / schema / consumer agreement (probe `probe_C1_producer_schema_consumer.py`)

**Probe result: 67 checks, 2 deviations — both the same finding (F-C1).**

### 2.1 The matrix

Every shape was produced by a **real runtime producer** and validated with the in-repo normative
validator (`gate3.schema_subset.validate`) against the shipped schema file. "Consumer" lists the
runtime code paths that consume the record; `N/A` means no shipped consumer exists (recorded as
O-C2, not as a pass).

| # | Appendix shape | Producer exercised | Schema admits? | Consumer(s) that accept it | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | `ingress_candidate` | `gate3.ingress.validate_candidate` | PASS (`required` exact, `binding_eligible` const `false`) | N/A in `src/`+`scripts/` | O-C2 |
| 2 | `prerevision` | `gate3.prerevision.PreRevisionRecord` | PASS | `resolve_prerevision` (module-local) only | O-C2 |
| 3 | `refinement` (ordinary) | `gate3.refinement.refine` | PASS | `is_binding_eligible`, `gate3.plan.EditPlanRevision.__post_init__`, `gate3.verify`, `gate3.qc` | proven end-to-end in §4 |
| 4 | `refinement` (stream tail, FR-03 delta) | `gate3.refinement.refine` | PASS | same as #3 | §2.2/§2.3 |
| 5 | `editorial_decision` | `gate3.editorial.EditorialDecision` | PASS | `EditPlanRevision` pinning + `real_authority_eligible`/`export_eligible` | proven in §4 |
| 6 | `presentation_manifest` | `gate3.presentation.build_presentation_manifest` | PASS (`scores_authority` const `NONE`) | N/A in `src/`+`scripts/` | O-C2 |
| 7 | `edit_plan_revision` | `EditPlanRevision.to_record` | PASS | `SyntheticRenderAdapter.render` | A.6 topics in §3 |
| 8 | `timeline_placement` | `TimelinePlacement.to_record` | PASS (A.7 pins `1.0`/`HARD_CUT`/`half_open`) | `SyntheticRenderAdapter` resolution | §3 |
| 9 | `mapping_artifact` | `gate3.mapping.MappingArtifact` | PASS | `gate3.relations.determine_relations`, render adapter | §7(f) |
| 10 | `qc_report` | `gate3.qc.QCReport.to_record` | PASS | `gate3.receipt` (`supporting_evidence_refs`, `edit_qc_status`) | §4 |
| 11 | `verifier_attestation` | `gate3.verify.run_verification` | PASS | `gate3.evidence`, `gate3.qc`, `gate3.receipt` | §4 |
| 12 | `fixture_attestation` | `gate3.attestation.build_fixture_attestation` | PASS (const `production_eligible=false`, `real_authority_eligible=false`) | N/A in `src/`+`scripts/` | O-C2 |
| — | `run_manifest` | `gate3.runmanifest.build_run_manifest` | PASS | `gate3.receipt.manifest_identity_errors` / `manifest_inventory_errors` | §7(d) |

For the four shapes marked `N/A`, producer↔schema agreement holds and **consumer agreement is
vacuous rather than violated** — there is no shipped consumer to disagree. Recorded as observation
O-C2.

### 2.2 `additionalProperties` and unknown-property rejection

`refinement.json`, `edit_plan_revision.json`, `timeline_placement.json` and `mapping_artifact.json`
each still declare `"additionalProperties": false`; injecting `certC_unknown_property` into a valid
instance is rejected with `$: additional property 'certC_unknown_property' not admitted` in every
case. The FR-03 schema delta therefore did **not** open the record.

### 2.3 FR-03 tail fields — published, optional, unconstrained, and load-bearing

`schemas/gate3/refinement.json`:

```json
"extent_state":      {"type":"string"},
"last_frame_extent": {"type":["integer","null"]},
"tail_measurement_ref": {"type":"string"}
```

* each is in `properties`; **none** is in `required`;
* **none** carries `enum` or `const` — no value vocabulary was smuggled in;
* `additionalProperties` is still `false`, and the `required` set is byte-for-byte the pre-delta
  16-key set;
* the schema delta vs `6a38c552` is exactly three added property lines plus one line re-terminated
  with a comma — nothing else in `schemas/` changed (probe C5 §g).

At runtime the honest producer emits all three for a tail interval:

```
end_is_stream_tail        = True
extent_state              = 'DERIVED_NOT_OBSERVED'
last_frame_extent         = None
tail_measurement_ref      = 'C2_tail_measurement_reference:56ab06f3…fef88a'
uncertainty               = [ {check: C2_tail_measurement_reference, boundary: interval_end,
                               state: DERIVED_NOT_OBSERVED, derivation: 'duration_ts - last_pts',
                               measured_source_digest, tail_end_ticks: 100,
                               container_facts: {nb_frames, duration_ts, duration_consistency: MATCH}},
                              {check: C2_tail_measurement_reference, boundary: last_frame_extent,
                               state: UNCERTAIN, derivation: 'unobservable at a stream tail: no next presentation PTS'} ]
```

**Stripping the fields (probe C1):**

| Removed from a binding-eligible tail record | `is_structurally_eligible` | `is_binding_eligible` | still schema-valid? |
| --- | --- | --- | --- |
| `extent_state` | **False** | **False** | yes |
| `tail_measurement_ref` | **False** | **False** | yes |
| `uncertainty` (whole array, i.e. "gutted") | — | **False** | yes |
| `last_frame_extent` | **True** | **True** | yes |

An honest **non-tail** record carries no tail fields and is still schema-valid and binding-eligible,
confirming the delta is genuinely optional. Forged values are also refused: `extent_state =
"OBSERVED_EXACT"` (outside `TAIL_EXTENT_STATES`) cannot bind, and an empty `tail_measurement_ref`
cannot bind.

Consumers accept the tail record without loss: `verify.run_verification` → `agreement AGREE`,
`tail_matches_measured_tail: true`, `derived_tail_end_ticks: 100`; `QCReport.status == "PASS"`;
`EditPlanRevision` pins it (`placements == ["p1"]`).

### 2.4 FINDING F-C1 (MINOR, judged NON-LOAD-BEARING) — `last_frame_extent` is inert in the authoritative predicate

`src/gate3/refinement.py::_tail_evidence_ok` gates binding on `method.derivation`, `extent_state`,
`tail_measurement_ref` and a recomputed `uncertainty` entry — it never reads `last_frame_extent`.
Consequently a tail record that drops that key, **or that carries a contradictory numeric value**,
still binds:

```
$ PYTHONPATH=src python3 …/probe_C1_producer_schema_consumer.py
[FAIL] STRIPPING 'last_frame_extent' breaks structural eligibility
[FAIL] STRIPPING 'last_frame_extent' breaks BINDING eligibility
[PASS] contradictory numeric last_frame_extent on a NOT_OBSERVED tail still binds
       :: expected True on the shipped predicate -> recorded as FINDING C1 (MINOR, inert field)
[PASS] producer's honest value at a tail is None (absence == honest value)
```

Reproduction (minimal):

```python
rec = refine(table, (0, duration_ts), …, container_path=path)   # honest tail record, binds
assert is_binding_eligible({k: v for k, v in rec.items() if k != "last_frame_extent"}) is True
assert is_binding_eligible(dict(rec, last_frame_extent=12)) is True     # extent_state still DERIVED_NOT_OBSERVED
```

**Severity and load-bearing judgement: MINOR, not load-bearing.** Grounds:

1. FR-03's normative acceptance clause is *"tail records cannot silently upgrade to binding
   exactness without admissible measured end-boundary evidence."* That clause is enforced by the
   three fields I proved load-bearing: `extent_state == DERIVED_NOT_OBSERVED`, a non-empty
   `tail_measurement_ref`, and the recomputed `uncertainty` entry whose `container_facts`
   `duration_consistency == MATCH` is re-measured from the named bytes. I verified each of these
   breaks binding when removed or forged.
2. The honest producer always writes `last_frame_extent = None` at a tail (an unobservable extent),
   so *omitting the key is observationally identical to emitting the honest value*. No evidence can
   be silently upgraded by the omission.
3. **No production consumer reads the field at all** — `grep -rn last_frame_extent src/ scripts/
   schemas/` yields only the producer assignment, the `uncertainty[].boundary` label, the
   `temporal.Interval.last_frame_extent` dataclass field (which is never populated from a record),
   and the schema declaration. A contradictory numeric value therefore cannot reach any decision.
4. The residual is a *predicate-completeness* gap, not an authority hole: the risk direction is
   "should have been refused", never "was wrongly admitted into evidence".

Recommended (owner/remediation, outside my write scope): add to `_tail_evidence_ok`
`if record.get("last_frame_extent") is not None: return False` — or publish the field as
required-null for tails — so the property becomes load-bearing like its two siblings. This is a
MINOR comment, not a precondition of acceptance.

---

## 3. Item 2 — The MAJOR-D placements chain (probe `probe_C2_placements_chain.py`)

**Probe result: 29 checks, 0 failures.**

### 3.1 `edit_plan_revision.json` is byte-identical to the authority-consistent shape

```
edit_plan_revision.json blob @ 6a38c552 = 5c37569c1ddba44a0a8057d727f15640bc4f8756
edit_plan_revision.json blob @ a4fb19f4 = 5c37569c1ddba44a0a8057d727f15640bc4f8756
edit_plan_revision.json blob @ HEAD     = 5c37569c1ddba44a0a8057d727f15640bc4f8756
```

* the file is **absent** from `git diff --name-only 6a38c552..a4fb19f4` (no schema change at all);
* extracting the normative Appendix A.6 JSON block from
  `docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md` (line 7943 ff.) and
  comparing it to the shipped file gives **deep equality** (`authority == shipped`, no differing
  keys) — including `required`, `additionalProperties: false`, and
  `"placements": {"type":"array","items":{"type":"string"}}`.

So there is no unauthorized A.6 loosening; MAJOR-D was closed on the producer/consumer side, exactly
as the freeze claims, and I verified that against primary text rather than against the freeze.

### 3.2 A.6 emission with internal records retained, and FR-13 still enforced over the real records

* `EditPlanRevision(placements=[p1,p2,p3]).to_record()["placements"] == ["p1","p2","p3"]` (id
  strings) and the record validates against A.6.
* internal `plan.placements` remain the **full L4 records**:
  `[(V1,0,100,tlA), (V1,100,200,tlA), (V2,0,100,tlA)]`.
* `placement.placement_interval("p1") is None` — so an id-only internal representation *would* make
  FR-13 vacuous; it was not taken.
* FR-13 by construction: an overlapping same-track plan raises
  `ValueError: same-track placements overlap` at `EditPlanRevision.__post_init__`, and `new_revision`
  routes through the same invariant. Adjacent half-open `[0,100)/[100,200)` is correctly *not* an
  overlap; cross-track overlap is admitted; same-track records in non-comparable timeline domains
  are refused (`same-track placements are not in a comparable timeline domain`).
* the plan `digest` still serialises the **real** placement records (changing an interval changes
  the digest; an identical rebuild does not), so the projection did not move identity onto the ids.
* an internal placement with no `placement_id` fails closed at emission (`ValueError`).

### 3.3 `render_adapter` A.6 id resolution — strict A.7 admission plus plan cross-binding

| Attack / case | Result |
| --- | --- |
| resolve `["p1","p2","p3"]` via `placement_records=[…]` | resolves to the three A.7 segments |
| output artifact | `scope == SYNTHETIC_FIXTURE`, `production_eligible is False`, `production_renderer_selected is False` |
| `verify_rendered_output(artifact)` | `True` (re-measured from its own bytes) |
| id with no supplied record | `ValueError: unrecognized placement shape` |
| partial record (`{placement_id, start, end}` only) | refused (strict A.7 admission) |
| `plan_id` contradicts the plan record | refused (`resolved placement belongs to a different plan`) |
| `plan_revision` contradicts | refused (`… different plan revision`) |
| the plan's own A.6 id list passed as the record source (`placements=…`) | refused — the id list is deliberately **not** in `PLACEMENT_RECORD_KWARGS` |
| `plan_scope == "REAL"` | refused (`production-scoped plan is refused by the synthetic adapter`) |
| ambiguous duplicate `placement_id` | refused |
| inverted A.7 interval | refused |

O-C3 (pre-existing, not a regression): `SyntheticRenderAdapter.render_plan` (byte-identical at
`6a38c552`) checks the plan's scope and then calls `self.render(*args, **kwargs)` **without** the
`plan` it just validated, so a direct call would raise `TypeError`. Nothing in `src/`, `scripts/`
or `tests/` calls it, so it is dead code; the certified chain uses `adapter.render(plan_record, …)`.
Not load-bearing for this generation.

---

## 4. Item 3 — Full source→…→receipt chain (probe `probe_C3_full_chain.py`)

**Probe result: 40 checks, 0 failures.** Executed entirely on synthetic in-repo ISO-BMFF fixtures in
a scratch directory.

```
source fixture (cfr_4s_shape, synthetic)
  → parse_iso_bmff_timing → PtsTable
  → refine()                     binding-eligible; validates vs refinement.json
  → EditorialDecision            SYNTHETIC_HUMAN + fixture_scope=SYNTHETIC_FIXTURE
  → EditPlanRevision             placements == ["c3_p1"]; validates vs A.6
  → TimelinePlacement            validates vs A.7
  → SyntheticRenderAdapter.render(plan_record, placement_records=[…])
                                 resolved via A.6 ids; artifact attributed by its own bytes
  → MappingArtifact              hop timeline_to_rendered, validate_hop == "exact"
  → resolve_output_frame(10)     {"rendered_output", source_interval (0,50), placement_id "c3_p1"}
  → run_verification             agreement AGREE, independent_of_producer True
  → QCReport(technical)          status PASS (per-item support admissibility)
  → build_receipt                m3_would_be_claimable True, m3_blocked_by null
```

Held negatives on the same chain:

* `plan.export_eligible is False` and `plan.real_authority_eligible is False` for
  `SYNTHETIC_FIXTURE`; a `REAL` plan pinning a `SYNTHETIC_HUMAN` fixture decision is refused; a
  `REAL` plan whose `policy_decision_ref` resolves to nothing is **not** export eligible.
* a model/tool principal cannot decide (`ModelToolPrincipalError`).
* a mapping that contradicts the rendered segments is refused; a `REAL` plan is refused by the
  adapter; non-fixture bytes are refused as a synthetic render source.
* receipt axes: wrong candidate SHA → `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`; impossible pass count →
  `SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE` (or
  `PASS_COUNT_EXCEEDS_MODULES_EXECUTED`); absent inventory → `RUN_MANIFEST_INVENTORY_ABSENT`;
  non-substantive resource evidence → `RESOURCE_EVIDENCE_NOT_SUBSTANTIVE:…`.
* QC axes: editorial QC never reaches `PASS`; one unverified support blocks a technical `PASS`; no
  admissible support record at all blocks it.

**Synthetic scope is *checked*, not declared:** the adapter's admission conditions are positive
(`ftyp` magic bytes, non-production scope, integer non-degenerate placement, non-empty provenance
refs), the fixture attestation pins `production_eligible`/`real_authority_eligible` by `const`, and
`verify_rendered_output` re-measures the output bytes. **No production/export authority is obtained
by the chain**: the receipt carries `maturity_claimed: "M1_CONTRACTED"`,
`promotion_requires: "explicit owner promotion record referencing this run"`, a `non_claims` list
including "no production renderer selection", and `NOT_OBSERVED` entries for protected-media
processing, provider/cloud inference and model execution. No `production_eligible`/`export_eligible`
key exists on the receipt at all.

O-C1 (observation, no authority clause requires otherwise): `QCReport.status` is derived from the
consumed support set, the attestation and the named bytes; `artifact_id` is not required to appear in
`subject_assertion_refs`. A QC report whose `artifact_id` names an unrelated artifact but whose
supports are genuinely attested can therefore reach `PASS`. No FR-14/FR-15/R-02 clause binds
`artifact_id` to the attestation subject set (the `artifact_id`↔refinement linkage is carried by
`supporting_evidence_refs`), so this is recorded, not raised. A QC report with **no** admissible
support record is `BLOCKED`, which is the condition the frozen tests pin.

---

## 5. Item 4 — Test inventory reconciliation and per-changed-test judgement

**Probe result (`probe_C4_test_inventory_and_assertions.py`): 27 checks, 0 failures.**

### 5.1 Reconciled inventory

| Quantity | Value | How established |
| --- | --- | --- |
| Test modules | **73** | `ls tests/gate3/test_*.py`, and `git ls-tree a4fb19f4:tests/gate3` — identical sets |
| `def test_` methods (source) | **667** | AST scan of every module |
| Tests enumerated by the loader | **667** | `unittest.TestLoader().discover(…)`, ids walked |
| Tests executed | **667** | `Ran 667 tests`, all four runs |
| Skipped | **1** | only the artifact-conditional `test_suite_budget` skip (absent runner artifact); **0** once the runner artifact exists |
| Expected failures | **2** | both `@unittest.expectedFailure` on `test_gen2_r7_integration_seams.py` |
| Unexpected failures / errors | **0** | `OK` |

Source count, loader count and executed count agree exactly (667 = 667 = 667); there is no
collection error, no import-time skip and no module-level bail-out hiding tests. The module
inventory is identical at the certified SHA and at `HEAD`.

### 5.2 The two `expectedFailure` markers — judged LEGITIMATE

* `Minor1ReorderedPresentationEnumeration.test_minor1_decode_order_composition_pts_cannot_be_the_retained_presentation_enumeration`
  (`MINOR-1`). Body asserts that `measured["pts_ticks"]` must equal `measured["presentation_pts_ticks"]`
  for the reordered fixture. It is still **executed**; its declared docstring names the colliding
  frozen assertion and states the finding is reported, not patched.
* `Minor3GateGuardScope.test_minor3_dynamic_forbidden_gate_import_is_not_detected` (`MINOR-3`).
  Body asserts that an `importlib`/`__import__`-mediated forbidden-gate dependency is flagged by
  `gate_guard.find_forbidden_gate_imports`. It is still **executed**; the docstring records the
  GEN-2 ROOT ADJUDICATION and states the assertion is unchanged and that an XPASS forces removal.

Judgement: **legitimate, not a mechanism for silencing a live load-bearing assertion.**

1. Both are *new in this generation* (they exist only in a module added inside the gen-2 range), so
   no pre-existing assertion was converted into an xfail.
2. Both bodies still run. `unittest` reports an unexpected success as a suite failure, so if either
   defect is ever fixed the marker must be removed — the marker cannot silently rot into
   `always-pass`.
3. The load-bearing direction of each is *fail-safe*: MINOR-1 means a reordered source's
   decode-order enumeration cannot become the binding presentation table (I confirmed directly:
   `PtsTable(TimeBase(1, ts), measured["pts_ticks"])` raises
   `ValueError: presentation PTS must be non-decreasing` for `ctts_reorder_signed`), i.e. the
   failure mode is over-refusal rather than false authority. MINOR-3 is a detection-completeness gap
   in a guard helper whose static coverage still fires: the same class contains a **passing** control
   (`test_minor3_static_forbidden_gate_imports_are_detected`) and a passing
   `test_minor3_missing_scan_root_is_cwd_relative_and_fails_closed`.
4. Each accompanies a *positive control in the same class* that does pass
   (`test_minor1_reordered_measurement_artifact_is_refused_by_its_own_admissibility_predicate`,
   `test_minor1_reordered_refinement_is_fail_safe_with_a_named_blocker_not_a_false_green`).

### 5.3 The single conditional skip

`test_suite_budget.test_persisted_evidence_if_present` calls
`self.skipTest('authoritative runner not executed in this workspace')` when
`docs/gate3/evidence/lease-evidence.json` is absent. The `skipTest` is **byte-identical at the gen-2
base** (it is not introduced or widened by this generation), and once the mandated runner has run
the test executes and asserts `resource_failure is None`, `observed_peak_disk_mib <= 256`,
`observed_max_heavy_children <= 1`. This is why the summary is `skipped=1` before the runner and
`(expected failures=2)` after. Effect on determinism is analysed in §6; it is a property of the
fixture's environment, not of the code under test.

### 5.4 Whole-suite structural (AST) assertion scan

For every test module that exists at both `6a38c552` and `a4fb19f4`, every test method's body was
compared as a position-free AST (docstring dropped). **Exactly two** pre-existing test methods in the
whole suite have a different body:

```
{"test_fr11_plan_chain.py": ["test_to_record_does_not_alias_internal_state"],
 "test_receipt.py":        ["test_persisted_chain"]}
```

A line-level scan for assert statements that no longer appear anywhere in their module produced one
candidate, `test_receipt.py` base line 16 — which the AST comparison proves is a **pure reflow**
(`test_no_boolean_authority` is AST-identical at base and head; only the call was wrapped onto two
physical lines). No test method was removed from any module, and no module was deleted.

### 5.5 Per-changed-test judgement

Six pre-existing test files were modified in this generation. Verdicts:

| File | Change | Verdict |
| --- | --- | --- |
| `test_fr09_resource_recovery.py` | `_honest_chain` fixture only: the hand-written run-manifest dict → `runmanifest.build_run_manifest(...)` with `input_revision_refs` + completed `output_artifact_digests` + `resource_evidence_ref`. No assertion touched (base 14 / head 14 methods, all AST-identical). | **assertions preserved**; fixture re-authored (required — the old shorthand encoded the BLOCKER-6/7 defect) |
| `test_fx01_absent_typed_fields.py` | same fixture re-authoring in `_honest_chain`. 15/15 methods, all AST-identical. | **assertions preserved**; fixture re-authored |
| `test_fx01_receipt_binding.py` | same fixture re-authoring in `_honest_chain`. 8/8 methods, all AST-identical. | **assertions preserved**; fixture re-authored |
| `test_fx_fr07_manifest_completeness.py` | fixture re-authoring in two places; additionally the shipped-entry-point test now symlinks `tests/`, `schemas/`, `scripts/` into its scratch workspace so the FR-08 load-bearing inventory re-derivation resolves, and sets the manifest `attempt_id` to the entry point's own `receipt-attempt`. 12/12 methods, all AST-identical. | **assertions preserved**; fixture re-authored + environment made consistent with the inventory rule |
| `test_receipt.py` | whole-file reformat plus fixture re-authoring (authoritative manifest; substantive resource evidence with the ceilings/observed recomputation basis). `test_persisted_chain` body differs (fixture); the load-bearing `assertTrue(rc['m3_would_be_claimable'], …)` is intact. `test_no_boolean_authority` is AST-identical, including `assertRaises(TypeError)`. | **assertions preserved** (one body changed = fixture only) |
| `test_fr11_plan_chain.py` | `test_to_record_does_not_alias_internal_state`'s placement fixture became a real A.7 mapping, and the alias probe changed from `record["placements"][0]["placement_id"] = "TAMPERED"` to `record["placements"].append("INJECTED")` + `assertEqual(1, len(plan.placements))` + the retained `assertEqual("p1", plan.placements[0]["placement_id"])`. | **assertion adapted to the corrected A.6 shape, intent preserved and strengthened** — see below |

Why the `test_fr11` change is not a weakening (three independent grounds, all verified):

1. A.6 types `placements` as strings, so the old probe (`record["placements"][0]["placement_id"] = …`)
   is no longer expressible — the element is an immutable `str`. The old *line* could not survive.
2. The underlying property the old assertion protected — `to_record()` must not leak live internal
   placement state — is now enforced structurally and more strongly: `_freeze` converts internals to
   `MappingProxyType`/`tuple`, so `plan.placements[0]["placement_id"] = "TAMPERED"` raises
   `TypeError` (probe C4 §d3c). A deep-copy escape is impossible, not merely detected.
3. The remaining assertions still cover both halves of the original intent: appending to the emitted
   list cannot change `plan.placements` (probe C4 §d3a: `len == 1`, no `"INJECTED"`), and the
   element identity is still asserted. The sibling subTest (`pinned_refinements` nested-value
   mutation) is unchanged and still passes (probe C4 §d3b).

### 5.6 Assertion-direction inversions inside new gen-2 modules (traced through commit history)

Two assertions written during this generation were inverted before the freeze. Both are in modules
added during the same generation, so no *pre-existing* assertion was inverted or deleted.

1. **R2 (`test_gen2_r2_evidence_qc_identity.py`, commit `7734590`).** Two *setup* assertions that
   pinned the BLOCKER-4 defect — `assertEqual(p.r_a["refinement_id"], p.r_b["refinement_id"])`
   ("the two byte sources must collide on one coverage key") and
   `assertEqual(matched_b["refinement_id"], p.ref)` — became `assertNotEqual`, and two new setup
   assertions pin the equivalence axis (`identical start`, `identical end`). The load-bearing
   assertions (foreign MEASURED/MATCHED support is not consumable; QC does not PASS) are untouched.
   **Legitimate**: the pre-fix assertion asserted the defect; I independently reproduced the closure
   that makes the inversion correct (`refinement_id` is content-addressed — probe C5 §c1: identical
   interval spelling over different bytes yields `ref_763c6674…` vs `ref_d97fa87c…`). The inverted
   assertion is now a *regression guard*: if the producer ever re-collides, it fails RED.
2. **R7 (`test_gen2_r7_integration_seams.py`, commit `f9ca56b`).** `assertIsNotNone(facts, …)`
   ("the reordered measurement artifact must be admissible") became
   `assertIsNone(facts, …)` + `assertEqual(reason, "MEASUREMENT_ARTIFACT_PTS_NOT_MONOTONIC")`.
   **Legitimate**: `verified_measurement_artifact` requires a monotonically increasing integer
   presentation enumeration, and a decode-order composition-PTS sequence is not one; refusal is the
   fail-closed behaviour FR-01/FR-02 mandate. The test keeps its non-vacuous preconditions
   (`pts_ticks == (0,120,40,80)` and an explicit `assertFalse` that the sequence is monotonic), so it
   cannot pass on a fixture that is quietly monotonic.

### 5.7 New test modules added this generation (8)

`test_gen2_r1_source_temporal_authority.py` (18 tests), `…r2_evidence_qc_identity` (14),
`…r3_receipt_run_integrity` (25), `…r4_tail_schema_conformance` (22),
`…r5_relation_mapping_authority` (21), `…r6_plan_chain_provenance` (23),
`…r7_integration_seams` (15), `…r8_stream_index_type_authority` (43) — these are **new**, and all
are green. The counts the freeze cites (R1 18/18, R2 14/14, R5 21/21) match my independent counts.

---

## 6. Item 7 — Determinism

Four full `unittest discover` runs and two authoritative runs.

| Run | Command context | Summary | Dot-line md5 |
| --- | --- | --- | --- |
| 1 | runner artifact absent | `Ran 667 tests in 4.441s` / `OK (skipped=1, expected failures=2)` | `9ac65a089ba9a7f01f7224eb19f9fd54` |
| 2 | runner artifact absent | `Ran 667 tests in 4.417s` / `OK (skipped=1, expected failures=2)` | `9ac65a089ba9a7f01f7224eb19f9fd54` |
| 3 | runner artifact present | `Ran 667 tests in 4.204s` / `OK (expected failures=2)` | `09fca0191c696a6535e75b9c0ddd1e97` |
| 4 | runner artifact present | `Ran 667 tests in 4.137s` / `OK (expected failures=2)` | `09fca0191c696a6535e75b9c0ddd1e97` |

```
$ diff unittest_run1.txt unittest_run2.txt
3c3
< Ran 667 tests in 4.441s
---
> Ran 667 tests in 4.417s
$ diff <(sed -E 's/in [0-9.]+s/in Xs/' unittest_run1.txt) <(sed -E 's/in [0-9.]+s/in Xs/' unittest_run2.txt)
                                        # <- EMPTY (run 3/4 likewise)
```

**Result:** within a fixed environment, the summary is byte-identical except for the wall-clock
figure on the `Ran …` line; the progress/dot line, which encodes test order, per-test outcome and the
position of both `x` markers and the `s` marker, is byte-identical (md5 above). Module inventory is
identical across all four runs and identical at `a4fb19f4` and `HEAD`.

**Cross-environment variance, stated honestly:** the summary is *not* invariant to the presence of
the runner's own evidence artifact — `skipped=1` before it exists, `skipped=0` after — because
`test_suite_budget.test_persisted_evidence_if_present` is deliberately artifact-conditional (§5.3).
This is a property of the fixture rather than of the code under test; the executed test count (667)
and the expected-failure count (2) are stable either way. Any future recomputation of "skipped=1"
should therefore either start from a clean `docs/gate3/` or expect `skipped=0`.

Authoritative runner determinism: two runs both `exit 0`, `73/73` modules, `failures: []`, same
`idempotency_key`, **different** `attempt_id` (`attempt-…-37667-683dd146efc1a821` vs
`attempt-…-40806-0eb78f9520d92c14`) — the FR-08 requirement that repeated runs have distinct
attempts while the logical run stays recognisable. The persisted manifest digest differs between the
runs (it records the unique attempt and the staging set), which is expected.

**Housekeeping note.** `scripts/run-gate3-suite.sh` and `scripts/verify-gate3.py` write
`docs/gate3/**` (untracked, five files including a synthetic `verify.mp4`). Those files are the
by-product of the mandated commands, not part of the certified tree. I removed them afterwards so
the worktree matches the certified SHA; the exact captured output is recorded above and in §1.

---

## 7. Item 5 — No cross-lane fix interaction (probe `probe_C5_cross_lane_interaction.py`)

**Probe result: 76 checks, 0 failures.** Each repair was exercised in isolation and in combination.

**(a) Type-identity repairs (MAJOR-B) across every enumerated site.**

| Site | Probe | Result |
| --- | --- | --- |
| `refinement.refine(stream_index=…)` | `True`, `False`, `0.0`, `"0"`, `None` | all refused (`STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER` / named reason), never coerced |
| `refinement.refine(start=…)` | `True`, `1.0`, `"1"` | `REQUESTED_ENDPOINTS_NOT_EXACT_INTEGERS`, no `TypeError` |
| `container.verified_measurement_artifact` | `nb_frames=True/8.0`, `media_timescale=True`, `stream_index=False`, `stream_count=1.0` | all refused with a *distinct named* reason each |
| FR-01 byte-resolution switch | fabricated digest / false file listing / contradicting facts | `MEASUREMENT_ARTIFACT_DECLARED_BYTES_NOT_RESOLVED` / false listing ignored / `…FACTS_DO_NOT_MATCH_NAMED_BYTES` |
| shape-only surface preserved | same artifact without `require_resolved_bytes` | admitted (so schema/producer consumers keep their surface) |
| `evidence.may_consume_for_pass` | coerced declared stream `False/True/0.0/"0"` | all `False`; exact-int honest record `True` |
| `verify.observation_identity_errors`, `receipt.verifier_observation_errors` | `claimed_stream_index ∈ {False, 0.0}` | both flagged; honest observation → `[]` |
| `qc.QCReport` | consumed record with `stream_index=0.0` | `BLOCKED` |
| `schema_subset` | `{"const": 1}` vs `True` | kept distinct |

The two binding authorities remain correctly *split*: `is_structurally_eligible` stays shape-only and
`is_binding_eligible` is the only authority used by the plan chain (`plan.py` imports only
`is_binding_eligible`; `may_consume_for_pass` demands byte authority for `MEASURED` support and
deliberately not for `MATCHED`, whose shapes are MEASURED-only — verified by the passing `MATCHED`
positive control and the blocking stripped-authority control).

**(b) Tail comparison in the record's own typed domain.** `source_pts` tail with
`end = duration_ts` binds; `source_frame` tail with `end = retained ordinal COUNT` binds; the same
`source_frame` record with `end = duration_ts` does **not** bind (the unit error is gone). Neither
domain is exactness-upgraded (`extent_state == "DERIVED_NOT_OBSERVED"` in both). Duplicate-PTS
fixture retains distinct ordinals (`pts_ticks == [0,5,5,10]`, `nb_frames == 4`) and the ordinal bound
uses the retained count, not the unique-tick count.

**(c) Content-addressed `refinement_id`.** Identical interval spelling over two different byte
sources yields different ids; the same spelling over the same bytes is deterministic and equals the
independently recomputed `ref_` + sha256-prefix of
`f"{attempt}:{rev}:{stream}:{start}:{end}:{domain}:{resolved_digest}"`.

**(d) Receipt identity + inventory.** Identity errors empty for the honest manifest;
`idempotency_key` and `attempt_id` are **no longer accepted as candidate identities**
(`CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`); a mismatched expected verifier attempt, an `UNBOUND`
candidate and an absent revision-ref list each produce their own named error. Inventory: clean for
the completed manifest; present-but-empty → `RUN_MANIFEST_INVENTORY_ABSENT`; a tampered declared
digest → `RUN_MANIFEST_INVENTORY_INCONSISTENT:DIGEST_MISMATCH`; a truncated inventory →
`RUN_MANIFEST_INVENTORY_INCOMPLETE:128_LOAD_BEARING_PATH(S)_UNDECLARED`; an unresolvable entry is a
recorded failure; an impossible pass count and a bool `modules_executed` are both blocked.

**(e) Plan-chain scope rule.** `SYNTHETIC_FIXTURE` may omit `source_revision_ids`; `REAL` with an
empty or mismatching declared set is refused; `REAL` with a missing/`None` declared
`source_revision_id` is refused (`an authoritative plan refinement must declare a non-empty
source_revision_id`) — the old double-conjunct exemption is gone. An honest `REAL` plan is
real-authority eligible but not export eligible without a resolving policy ref.

**(f) Relation predicate.** Numerically equal intervals in `source_pts` vs `source_frame` produce
**no** relation and `NO_DETERMINATION`. A mapping licenses the cross-space relation only when its
status is *recomputed* to `exact` (`validate_hop == "exact"` with an identity transform over
`(0,1,2)`) **and** its declared domain pair set-equals the two differing record domains. Refused:
unverified (empty sample), `reconstruction=True`, unrelated hop, partial domain pair, bool in
`validated_sample`, bool `residual`. A caller object whose `may_support_binding()` **raises** is
never consulted (insufficient evidence fails closed); the same object with valid evidence **is**
licensed — i.e. status is recomputed, never taken from the object. A caller-declared zero residual
over an ineligible `scale=2` transform is `unverified` and refused, while the same transform with an
admissible declared bound is `quantized` and licensed — the T10 discrimination survives. Legacy
same-space metadata-equal records still produce `DUPLICATE`.

**(g) Schema delta.** The only changed schema file is `refinement.json`; the delta is three added
optional properties (plus one line re-terminated) and touches **neither** `required` **nor**
`additionalProperties`.

**Interaction conclusion:** the repairs are mutually consistent. The two seams where an interaction
was plausible — (i) FR-01 byte authority × FR-14 per-item QC consumption, and (ii) FR-04 recomputed
mapping status × FR-12 relation admission — both hold in the combined direction: the FR-14 `MATCHED`
positive control still passes while the byte-stripped MEASURED support blocks, and the FR-12
positive control still licenses while every forged/insufficient mapping is refused.

---

## 8. Item 6 — Stale references, namespace leakage, unauthorized scope (probe `probe_C6_scope_and_staleness.py`)

**Probe result: 34 checks, 0 failures.**

### 8.1 Canonical contract
`docs/architecture/CANONICAL_CONTRACTS.md` git-blob sha1 = `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`
at `f6b4df26`, `6a38c552`, `a4fb19f4` and `HEAD` — identical. `verify.canonical_contract_blob_digest()`
returns the same value as the working-tree blob, and the mandatory verifier check
`canonical_contract_blob_unchanged` is `PASS`.

### 8.2 Challenger namespace
No path anywhere in the tree contains `challenger`; `src/gate3_challenger_b/` and
`tests/gate3_challenger_b/` do not exist; **no module imports or string-loads the challenger
namespace** (AST scan of `src/`, `tests/`, `scripts/`). The only non-import mentions are (i) three
provenance docstrings in `src/gate3/runmanifest.py` recording the DIRECT adoption of Candidate B's
`persist_run_manifest`/`durable_artifact_paths` (required by the contract §5 DIRECT map and by
AGENTS.md provenance discipline) and (ii) the REJECT structural guard test
`test_fr07_receipt_claimability.py::test_no_parallel_candidate_b_receipt_authority`, which asserts the
namespaces are absent. Neither is leakage.

### 8.3 Authorized scope
Every path changed vs the red-wave base `f6b4df26` (184 paths) and vs the gen-2 base `6a38c552`
(39 paths) is inside `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §2:
`src/gate3/`, `tests/gate3/`, `schemas/gate3/`, Gate-3 `scripts/`, `docs/gates/gate3/`,
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/`. The `a4fb19f4 → HEAD` delta is
exactly one file, `docs/gates/gate3/SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md`. No
`config/`, `requirements/`, `reference-pack/`, `prototypes/` or `external/` path was touched. No
binary, bytecode, media, model or credential-shaped content is committed by this generation.

### 8.4 Stale frozen references
* Every 40-hex token appearing in a changed non-lane file **resolves** in this repository
  (`git cat-file -t` on each) — no dangling/superseded SHA is cited as live.
* The superseded draft identity `9f26d3cb…` (the real commit `9f26d3c`, a mid-generation backfill,
  not the final candidate) now appears **nowhere** in the tree: the corrected freeze artifact records
  `a4fb19f4d9c87aa8ed081ac2bd882ef918e6b932`. Independently confirmed; the correction is complete.
* Frozen authority is byte-unchanged relative to both bases where it exists: the execution contract
  (`1bcc2bad…`), the execution authorization (`ddc0e2d4…`), the gen-1 freeze/handoff
  (`bccca80d…`), the static freeze/handoff (`aecf6bd2…`), `CANONICAL_CONTRACTS.md`, the ASTRA
  decision register (`de9f6583…`) and the Gate-0 experiment contract (`55a90e54…`).
* The SHAs the freeze cites as untouched resolve as claimed: `main = d7ad5a66dec14524de330384fba981b90d62e069`,
  `origin/main = bcdffb5cdd70abe65b4e53034b0fed623e98d6b1`.
* No `TBD`/`FIXME` placeholder in any changed production/schema/script/test path.
* No tracked RT-01–RT-04 execution evidence exists anywhere in the tree, and no commit in the gen-2
  range mentions runtime execution.

### 8.5 FINDING F-C2 (MINOR, documentation-only) — the freeze's changed-path count is 183, observed 184

`SELECTED_CANDIDATE_REMEDIATION_GEN2_FREEZE.md` §5 records
`integrated paths checked: 183`. Both of my runs — and a direct
`git diff --name-only f6b4df26..a4fb19f4 | wc -l` — give **184** (and 184 also at `HEAD`). The scope
check itself is `PASS` with `184`, so this is a stale figure in a prose table, not a scope violation.
Severity MINOR, documentation-only, not load-bearing. The freeze's other numeric claims in §5 were
independently reproduced exactly (`Ran 667 tests`, `OK (expected failures=2)`,
`modules_executed 73/73`, `failures []`, `verification_verdict PASS`, `mandatory_checks_passed true`,
`agreement AGREE`, `OVERALL: PASS` for the static checks).

---

## 9. Independent check of the freeze artifact's disposition claims

The freeze was opened only after the conclusions in `pre_freeze_independent_conclusions.md` were
recorded. Every disposition that is mechanically checkable was reproduced independently; the two
non-reproducible items are named as `NOT_OBSERVED`.

| Freeze claim | My independent result |
| --- | --- |
| §1 `GEN2_CANDIDATE_SHA = a4fb19f4…` | confirmed; the lane tip differs only in that same documentation file |
| §1 canonical contract blob `c0b665d7…`, unchanged | confirmed at four revisions |
| §1 Candidate-B namespace absent | confirmed, including no import edges |
| §1 changed non-test paths = 9 `src/gate3/*.py` + `schemas/gate3/refinement.json` | confirmed exactly (`git diff --name-status` vs `6a38c552`) |
| §2 BLOCKER-1 … BLOCKER-9 "CLOSED" | reproduced for BLOCKER-1 (fabricated `"b"*64` refused; resolvable path admitted; contradicting facts refused — probe C7 §1), BLOCKER-2 (masked self-declared `dts_evidence_required=False` refused; dropped or contradicting `dts_ticks` refused — C7 §2), BLOCKER-3 (ordinal bounds incl. `10**9`, `-5`, off-by-one, bool/float refused in both `refine()` and a rewritten record — C7 §3), BLOCKER-4 (content-addressed id + digest-identity consumption — C5 §a/c), BLOCKER-6/7 (inventory + identity — C5 §d), BLOCKER-8 (schema delta — C1 §b, C5 §g), BLOCKER-9 (relation predicate — C5 §f) |
| §2 BLOCKER-5 "characterised residual, NOT closed: a wholly fabricated but internally consistent manifest cannot be defeated inside `receipt.py`" | **confirmed as disclosed** (probe C7 §4): a self-reported `modules_executed=47 / tests_passed=47 / passed=47` manifest whose inventory is recompute-verified and whose attempt is cross-bound yields `m3_would_be_claimable: true`, `m3_blocked_by: null`, `evidence_errors: []`. The receipt still fixes `maturity_claimed: "M1_CONTRACTED"` and requires an explicit owner promotion record, so the residual cannot self-promote. Disclosed, not hidden — see F-C3 |
| §3 MAJOR-A/B/C/D "CLOSED" | reproduced: A (resource substance gate blocks a thin record), B (§7a), C (§7e), D (§3) |
| §4 "MINOR-1/MINOR-3 out of scope, two `expectedFailure` markers" | confirmed; markers judged legitimate (§5.2) |
| §4 "MINOR-1's artifact-refusal assertion was inverted because it asserted the wrong expectation" | confirmed, and the inversion is justified against FR-01/FR-02 (§5.6) |
| §4 "two R2 setup assertions that asserted the now-eliminated collision were re-anchored on strictly stronger assertions" | confirmed: exactly two R2 assert lines removed, each replaced by an `assertNotEqual` closure guard plus two new `assertEqual` setup assertions; the load-bearing consumption assertions untouched (§5.6) |
| §4 "a domain-correct stream-tail end comparison in `refinement.py`" | confirmed: `source_frame` tail end is the retained-ordinal count, `source_pts` is the duration tick, and the cross-domain value does **not** bind (§7b) |
| §5 verification-evidence table | reproduced, except the path count (F-C2) and with the skip nuance (§6) |
| §5 "1 conditional `test_suite_budget` skip when the runner artifact is absent" | confirmed exactly (§5.3, §6) |
| §6 no RT-01–RT-04 execution, no protected media / provider / model / production promotion / `main` write | confirmed from tracked history; no RT evidence exists and no gen-2 commit mentions runtime execution |
| §6 `main = d7ad5a6`, `origin/main = bcdffb5` | both resolve to the cited commits |
| §4 BLOCKER-1 "the certifier's literal claim … is REFUTED" | **NOT_OBSERVED** — verifying it requires reading the prior certifier's memo, which my seal forbids |

### FINDING F-C3 (MINOR→MAJOR-by-impact, DISCLOSED, judged non-blocking for *this* certification)

The BLOCKER-5 residual is real and I reproduced it end to end: `receipt.py` cannot distinguish an
honestly executed run from a wholly self-reported one, because `scripts/run-gate3-suite.sh` persists
no per-module execution record and is root-reserved. **Not load-bearing as an undisclosed defect**:
the freeze states it explicitly as "NOT closed" and characterises it; the receipt self-limits to
`M1_CONTRACTED` + `promotion_requires: explicit owner promotion record`; and the M3 claim is likewise
bounded by `non_claims` and `NOT_OBSERVED`. I record it so the union adjudication can weigh it with
full knowledge. If the owner intends `m3_would_be_claimable` to be a forgery-resistant claim, the
closure requires a runner-persisted per-module execution record — outside this generation's scope
and outside my write authority.

---

## 10. `NOT_OBSERVED` items

* **Effective child model identity — NOT_OBSERVED.** No supported runtime surface in this session
  exposes the effective model or reasoning effort of this lane. `.codex/config.toml` exists and
  carries the repository's Codex-native defaults
  (`default_subagent_model = "gpt-5.6-luna"`, `default_subagent_reasoning_effort = "medium"`), and
  the environment exposes only `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME` — no model
  field. The harness declares this agent as `deepseek-flash`, which is not `gpt-5.6-luna`. I cannot
  verify the effective identity from inside the session and therefore do not claim it. This is a
  **policy-adjudication item for the delegating agent** (AGENTS.md §21 governs Codex subagents;
  `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §6 selects `DEEPSEEK_HARNESS` as the writer
  controller). It is not a technical defect in the certified code.
* **Prior-certifier claims** — the freeze's report of BLOCKER-1's refutation (sealed), and anything
  in `static-recertification-1/**`, `certification-round-1/**`, `gen2/lanes/**`,
  `SELECTED_CANDIDATE_STATIC_RECERTIFICATION_1_OUTCOME.md` and the sibling lanes. Not read.
* **Runtime behaviour** — `RT-01`–`RT-04`, real/protected media, provider/model inference, FFmpeg/
  ffprobe agreement, wall-clock/disk behaviour under load, fresh-process durability beyond the
  runner's own in-suite readback, and M4/production/export/Gate promotion. None observed and none
  claimed.
* **Consumer agreement for four Appendix shapes** (`ingress_candidate`, `prerevision`,
  `presentation_manifest`, `fixture_attestation`) — no shipped consumer exists, so this axis was not
  observable (O-C2).
* **`last_frame_extent` load-bearingness** — observed to be *absent*; the brief's expectation
  ("a producer dropping those fields breaks binding eligibility") is **not** satisfied for that one
  field (F-C1).

---

## 11. Findings summary

| ID | Severity | Load-bearing? | Statement |
| --- | --- | --- | --- |
| **F-C1** | MINOR | **No** | `last_frame_extent` is published and produced but inert in `refinement._tail_evidence_ok`: a tail record with the key dropped, or with a contradictory numeric value, still binds and is structurally eligible. Non-load-bearing because the honest value is `None` (absence ≡ honest emission), no production consumer reads the field, and FR-03's acceptance clause is carried by the three fields I proved load-bearing. Recommend a one-line predicate clause. |
| **F-C2** | MINOR | **No** | The freeze's §5 table records `integrated paths checked: 183`; the observed value is `184` (both runs and `git diff --name-only f6b4df26..a4fb19f4 \| wc -l`). Documentation-only; the scope check is `PASS` at `184`. |
| **F-C3** | disclosed residual (impact MAJOR if `m3_would_be_claimable` is treated as forgery-resistant) | **No, because disclosed and bounded** | BLOCKER-5's residual is correctly characterised by the freeze and independently reproduced: a wholly self-reported but internally consistent run manifest is claimable inside `receipt.py` alone. Bounded by `maturity_claimed = M1_CONTRACTED` and the explicit-owner-promotion requirement. Closure needs a runner-persisted per-module execution record (out of scope / out of my write authority). |
| O-C1 | observation | No | `QCReport.status` does not bind `artifact_id` to the attestation's subject refs; no authority clause requires it. |
| O-C2 | observation | No | Four Appendix shapes have a producer and a schema but no shipped consumer; consumer agreement is N/A, not violated. |
| O-C3 | observation (pre-existing) | No | `SyntheticRenderAdapter.render_plan` drops the `plan` it validated (byte-identical at `6a38c552`, dead code, nothing calls it). |
| O-C4 | observation (pre-existing) | No | One artifact-conditional `skipTest` makes the suite summary depend on whether the runner artifact exists (`skipped=1` → `0`). |

No BLOCKER. No unauthorized scope change. No lost or weakened pre-existing assertion. No cross-lane
fix interaction. No stale frozen reference, no challenger leakage, no production/export authority
obtained by the chain.

---

## 12. Verdict

**CERT_C_VERDICT: ACCEPTABLE**

Grounds, all established by execution on the certified bytes rather than by the freeze's claims:
the full synthetic chain is coherent end to end and terminates in a claimable M3 receipt that
obtains no production/export authority; every Appendix record shape whose producer exists emits what
its normative schema admits; the FR-03 tail fields are additive-optional with no `enum`/`const` and
`additionalProperties: false` still closes the record, with two of the three load-bearing on binding
eligibility; `edit_plan_revision.json` is byte-identical to Appendix A.6 with no loosening, and
FR-13 is still enforced over the real internal placement records while A.6 ids are resolved with
strict A.7 admission and plan cross-binding; the test inventory reconciles 73 modules / 667 methods /
667 executed / 1 conditional skip / 2 legitimate expected failures with no removed test method and
only two changed pre-existing test bodies (one a fixture, one adapted to A.6 with its intent
preserved and strengthened); the suite is deterministic within an environment and the module
inventory is stable; and the repairs do not break one another. The three findings are one non-
load-bearing predicate-completeness MINOR, one documentation MINOR, and one honestly disclosed
residual that cannot self-promote.

---

## 13. Reproducing this certification

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-cert2/lanes/C-integration-completeness
git rev-parse HEAD                     # 5cb60cf…; git diff --name-only a4fb19f4… HEAD -- src tests schemas scripts  => empty

PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
bash scripts/run-gate3-suite.sh
python3 scripts/verify-gate3.py
python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py \
    --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 \
    --check placeholders,scope,blob,schemas,properties,inventory,suite

L=docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2-certification-2/lane-C
PYTHONPATH=src python3 $L/probe_C1_producer_schema_consumer.py
PYTHONPATH=src python3 $L/probe_C2_placements_chain.py
PYTHONPATH=src python3 $L/probe_C3_full_chain.py
PYTHONPATH=src python3 $L/probe_C4_test_inventory_and_assertions.py
PYTHONPATH=src python3 $L/probe_C5_cross_lane_interaction.py
PYTHONPATH=src python3 $L/probe_C6_scope_and_staleness.py
PYTHONPATH=src python3 $L/probe_C7_freeze_claims.py
```

Probe totals: C1 67 checks (2 deviations = F-C1), C2 29/29, C3 40/40, C4 27/27, C5 76/76, C6 34/34,
C7 25/25. All probes are read-only and use `tempfile` scratch space; none writes into the repository.
