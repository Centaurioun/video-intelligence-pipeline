# Lane G-B

## 1. Lane identity

- **Run id:** `run-20260914-gate3-selected-implementation-v1`, remediation **generation 2**
- **Lane id:** `G-B` (GREEN writer lane)
- **Kind:** GREEN
- **Base SHA:** `6a38c5522ccac6c385bbcd567aa08633c4d94f26` (confirmed clean: `git rev-parse HEAD` + `git status --short` at lane start)
- **Branch:** `gen2/G-B`
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-gen2-v1/writers/G-B`
- **Head SHA after commit:** code+tests+memo commit `60550917257aff45d2bbc8174d216172d0a2e097`
  (`gen2(G-B): GREEN FR-07 receipt/run identity + FR-09 resource + FR-11 plan chain + FR-10
  placements projection`). Final lane head = the immediately following
  `gen2(G-B): backfill lane memo head SHA` commit on `gen2/G-B`; its exact SHA is reported in the
  lane handoff to the root.
- **Upstream RED modules consumed (copied from the RED lane branches, not authored here):**
  - `tests/gate3/test_gen2_r3_receipt_run_integrity.py` ← `gen2/R3-receipt-run` (`5db392f`)
  - `tests/gate3/test_gen2_r6_plan_chain_provenance.py` ← `gen2/R6-planchain` (`19179a8`)

## 2. Scope and question answered

Close the authority-derived gen-2 defects that the two gen-2 RED modules reproduce on the base
SHA, using minimal production changes inside the assigned exclusive write paths:

- **BLOCKER-5 (FR-07)** — suite pass-count attribution is circular.
- **BLOCKER-6 (FR-07 + FR-08)** — the receipt never re-verifies the persisted manifest's load-bearing digest inventory.
- **BLOCKER-7 (FR-07)** — candidate/attempt identity is not bound to the manifest's own identity fields.
- **MAJOR-A (FR-09)** — empty/incomplete resource evidence produces a false acceptable state.
- **MAJOR-C (FR-11)** — empty `source_revision_ids` satisfies authoritative plan-chain requirements.
- **MAJOR-D (FR-10/FR-15, plan.py half)** — plan `placements` representation incoherence.

**Not done (deliberately):** no edit to `schemas/**`, `scripts/**` (including
`scripts/run-gate3-suite.sh` and `scripts/make-gate3-receipt.py`), and no edit to any pre-existing
`tests/gate3/test_*.py` **except** the single ROOT-AUTHORIZED fixture edit in
`test_fr11_plan_chain.py` (see the dedicated heading below). No network, provider, model,
protected/archive media, or real media was used. The R8/`evidence.py` seam is routed to G-C
(see the dedicated heading below).

## 3. Authority read

| File | Sections read | Base SHA of the read |
|---|---|---|
| `AGENTS.md` (repo root) | all | `6a38c55` |
| `src/gate3/AGENTS.md` | all | `6a38c55` |
| `tests/gate3/AGENTS.md` | all | `6a38c55` |
| `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` | §2, §3, §4 (FR-06/07/08/09/10/11/15), §6, §8 | `6a38c55` |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` | all | `6a38c55` |
| `src/gate3/runmanifest.py`, `src/gate3/lease.py`, `src/gate3/placement.py`, `src/gate3/refinement.py`, `src/gate3/plan.py`, `src/gate3/receipt.py` | all | `6a38c55` |
| `schemas/gate3/edit_plan_revision.json` | all | `6a38c55` |
| `scripts/run-gate3-suite.sh`, `scripts/make-gate3-receipt.py` | all (read-only) | `6a38c55` |

Binding acceptance sentences, quoted **verbatim** from
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`:

- §2 (:39-40): *"synthetic human structural testing does not create real editorial authority; no production eligibility from synthetic or merely REAL-scoped structural records."*
- §4 FR-07 (:93-94): **Required result** *"receipt consumes exact persisted run manifest for exact selected candidate/attempt and derives completeness/success from attributable evidence."* **Acceptance** *"wrong SHA, fake pass count, missing/mismatched manifest, absent measurement path, exact B2 wrong-byte attack, tampered strings/digests all block claimability."*
- §4 FR-08 (:99-100): **Required result** *"unique attempt identity, separate idempotency, complete load-bearing digest inventory, atomic persistence and durable evidence staging."* **Acceptance** *"repeated runs have distinct attempts; any load-bearing mutation changes/fails inventory; fresh process recomputes persisted manifest and resolves artifacts."*
- §4 FR-09 (:105-106): **Required result** *"resource consistency is recomputed; authoritative timing covers whole suite including final phase; lease records ownership/attempt and bounded stale-owner recovery while preserving concurrency=1."* **Acceptance** *"inconsistent resource evidence blocks; ceiling violations become negative evidence; live lease blocks; dead stale owner recovers deterministically."*
- §4 FR-10 (:111-112): **Acceptance** *"normative positive examples validate and required negative matrix fails deterministically; canonical contract blob is unchanged."*
- §4 FR-11 (:117-118): **Required result** *"deep immutable/versioned records; binding-eligible refinement consumption; exact decision/refinement/source links; valid supersession identity; structural scope never implies production authorization."* **Acceptance** *"post-construction mutation cannot alter prior revision; mismatched links/supersession reject; no synthetic/REAL-scoped plan becomes production-export authorized."*
- §6 (:165): *"FR-06/08/09/10/14/15 precede final FR-07 claimability closure."*
- §8 (:190-204): *"Every behavior-changing repair begins with an authority-derived failing test."*

A.6 normative authority, quoted from the RED lane R4-B docstring and
`docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md:7957`:
`"placements": {"type":"array","items":{"type":"string"}}`; A.7 owns the full timeline-interval
record. `schemas/gate3/edit_plan_revision.json` implements exactly that and declares **no**
`minItems`.

Two ROOT rulings were received during the lane (see the two dedicated headings below).

## 4. Observed facts

### 4.1 Base RED (recorded before any production change)

Command (must be run with `PYTHONPATH=src`):

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r3_receipt_run_integrity tests.gate3.test_gen2_r6_plan_chain_provenance -v
```

Per-module base result, verbatim:

```
=== R3 ===  Ran 25 tests in 0.309s   FAILED (failures=17)
=== R6 ===  Ran 18 tests in 0.003s   FAILED (failures=7)
```

The base failures are exactly the intended authority-derived reasons. Representative verbatim
tracebacks:

```
FAIL: test_root_reproduction_fake_pass_count_blocks_claimability
      (tests.gate3.test_gen2_r3_receipt_run_integrity.TestR3ASuitePassCountAttribution...)
BLOCKER-5 root reproduction: 47 modules executed, 1000000 tests passed.
  File ".../test_gen2_r3_receipt_run_integrity.py", line 313, in test_root_reproduction_fake_pass_count_blocks_claimability
    _assert_not_claimable(
AssertionError: False is not true   # receipt stayed claimable

FAIL: test_forged_load_bearing_inventory_digest_blocks_claimability
BLOCKER-6 root reproduction: a contradicting digest for a load-bearing source file.

FAIL: test_shipped_entry_point_rejects_idempotency_key_as_candidate
BLOCKER-7 exploit: ``--candidate-sha gate3-synthetic-implementation-suite``.

FAIL: test_empty_resource_evidence_object_blocks_claimability
MAJOR-1 root reproduction: the whole resource document is ``{}``.

FAIL: test_red_real_plan_with_empty_source_revision_ids_cannot_pin_an_unlisted_source
plan.py:53-54 short-circuits on ``self.source_revision_ids`` being empty.
  File ".../test_gen2_r6_plan_chain_provenance.py", line 163, in ...
    with self.assertRaises(ValueError):
AssertionError: ValueError not raised
```

Base failure names, R3 (17): `test_non_integer_modules_executed_does_not_authorise_a_pass_count`,
`test_pass_count_one_above_modules_executed_blocks_claimability`,
`test_root_reproduction_fake_pass_count_blocks_claimability`,
`test_absent_output_artifact_digests_key_blocks_claimability`,
`test_forged_load_bearing_inventory_digest_blocks_claimability`,
`test_inventory_entry_with_absent_path_blocks_claimability`,
`test_present_but_empty_inventory_key_blocks_claimability`,
`test_collapsed_attempt_and_idempotency_identities_are_not_a_candidate_identity`,
`test_idempotency_key_is_not_a_candidate_identity`,
`test_manifest_attempt_id_is_not_a_candidate_identity`,
`test_manifest_attempt_not_bound_to_expected_attempt_blocks_claimability`,
`test_shipped_entry_point_rejects_idempotency_key_as_candidate`,
`test_shipped_entry_point_rejects_manifest_attempt_id_as_candidate`,
`test_shipped_entry_point_rejects_unbound_manifest_attempt`,
`test_declared_ceilings_without_observations_blocks_claimability`,
`test_empty_resource_evidence_object_blocks_claimability`,
`test_null_only_resource_failure_field_blocks_claimability`.

Base failure names, R6 (7): `test_red_absent_source_revision_ids_defaults_to_the_empty_set`,
`test_red_real_authority_eligible_plan_admitting_the_empty_set`,
`test_red_real_export_eligible_plan_with_empty_source_revision_ids_cannot_pin_unlisted_source`,
`test_red_real_plan_with_empty_source_revision_ids_cannot_pin_an_unlisted_source`,
`test_red_real_plan_cannot_pin_a_refinement_with_an_empty_string_source_revision_id`,
`test_red_real_plan_cannot_pin_a_refinement_without_a_declared_source_revision_id`,
`test_red_real_plan_with_none_source_revision_ids_rejects`.

Five GREEN regression controls were added to the R6 module by this lane (see §6.6). With those
included the same base run is `Ran 48 tests ... FAILED (failures=28)` (17 + 7 + 4; one added
control — `test_control_bare_string_placement_passes_through_unchanged` — passes at base and is a
preservation control, not RED evidence).

### 4.2 Root reproductions re-run on the SHIPPED CLI (post-fix)

`scripts/make-gate3-receipt.py` **run, never edited**, in a repository-shaped scratch workspace:

| argv | base behaviour (per brief) | observed post-fix |
|---|---|---|
| `--candidate-sha gate3-synthetic-implementation-suite --passed 65` | exit 0, `claimable=true` | **exit 1**, `blocked_by='SUITE_COMPLETENESS_NOT_DERIVED'`, errors `['CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA', 'SUITE_COMPLETENESS_NOT_DERIVED:PASS_COUNT_NOT_ATTRIBUTABLE:65!=1']` |
| `--candidate-sha receipt-attempt --passed 65` | exit 0 | exit 1, `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA` + pass-count axis |
| `--candidate-sha 6a38c5522ccac6c385bbcd567aa08633c4d94f26[:12] --passed 65` | claimable | exit 1, `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA` |
| `--candidate-sha <real SHA> --passed 1000000` | claimable | exit 1, `PASS_COUNT_NOT_ATTRIBUTABLE:1000000!=1` |
| unbound manifest `attempt_id` | claimable | exit 1, `RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT` |

### 4.3 The authoritative runner (contract §5) — real persisted artifacts

`bash scripts/run-gate3-suite.sh` → `RUNNER_EXIT=1` (5 failing modules, the 8 pre-existing
failures below). Its **real** persisted manifest observed:

```
attempt_id            : attempt-20260915T130213Z-34420-d61c61e14d052f5c
idempotency_key       : gate3-synthetic-implementation-suite
input_revision_refs   : ['6a38c5522ccac6c385bbcd567aa08633c4d94f26']
output_artifact_digests: 124 entries
tool_runtime_observations: {'modules_executed': 67, 'tests_passed': 62, ...}
failures              : 5 (test_fr09_resource_recovery, test_fx01_absent_typed_fields,
                        test_fx01_receipt_binding, test_fx_fr07_manifest_completeness, test_receipt)
```

My new checks applied to that **genuine producer** manifest:

```
INVENTORY errors (must be []) : []          # 124 declared ⊇ 123 load_bearing_files(".")
IDENTITY  errors (must be []) : []
SUITE     errors              : ['SUITE_COMPLETENESS_NOT_DERIVED:RUN_MANIFEST_RECORDS_FAILURES']
```

The runner-generated `docs/gate3/**` artifacts (untracked, not an owned path) were removed after
the verification; `git status --short` is back to only this lane's five owned paths.

### 4.4 GREEN and full-suite results

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_gen2_r3_receipt_run_integrity \
                                      tests.gate3.test_gen2_r6_plan_chain_provenance -v
Ran 48 tests in 0.458s
OK
```

```
PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 534 tests in 3.441s
FAILED (failures=8, skipped=1)          # exit code 1
```

The 1 skip is pre-existing: `test_suite_budget.T.test_persisted_evidence_if_present ... skipped
'authoritative runner not executed in this workspace'`. There are **no errors**, only failures.

## 5. Analysis — per-defect

### 5.1 BLOCKER-5 (FR-07) — pass-count attribution circular — CLOSED for internal consistency

`receipt.py::suite_completeness_errors` adopted the manifest's own self-reported
`tool_runtime_observations.tests_passed` and only checked truthiness of `modules_executed`. The
authoritative runner sets both from one execution record and thereby maintains
`tests_passed <= modules_executed` (`scripts/run-gate3-suite.sh:49`). OBSERVED base exploit:
`{modules_executed: 47, tests_passed: 1000000}` with `passed=1000000` → `claimable=true,
errors=[]`; `tests_passed=48 > 47` likewise; `modules_executed="47"` (type confusion) likewise.

Fix: `modules_executed` must be an `int` (not `bool`) `>= 1`, and a recorded `tests_passed` must
be an `int` (not `bool`) `<= modules_executed`, else the suite axis blocks. The pre-existing
attestation cross-check (`expected_total_tests`) and the caller cross-check are untouched.

### 5.2 BLOCKER-6 (FR-07 + FR-08) — load-bearing inventory never re-verified — CLOSED

`receipt.py` never read `output_artifact_digests` and never called
`runmanifest.reconcile_output_artifact_digests` (`runmanifest.py:70-98`). OBSERVED base exploits:
forged digest for `src/gate3/refinement.py`; key absent; present-but-empty; unresolvable path —
all `claimable=true, errors=[]`.

Fix: `manifest_inventory_errors` requires the key to be a **non-empty list**, re-derives every
declared entry through `reconcile_output_artifact_digests` (so a mismatch, a malformed entry or an
unresolvable path blocks), and requires the declared path set to cover the complete load-bearing
surface (`runmanifest.load_bearing_files(root)`), which is what the authoritative producer always
emits. `runmanifest.py` semantics were **not** changed; it is called.

### 5.3 BLOCKER-7 (FR-07) — identity not bound — CLOSED, identities reclassified not deleted

Base `receipt.py:149` built the accepted candidate set as
`[idempotency_key, attempt_id] + input_revision_refs`. Neither `idempotency_key` (the runner's
constant logical-run label) nor `attempt_id` (a per-execution id) is a candidate revision SHA, and
the manifest's `attempt_id` was never compared with `expected_verifier_attempt_id`.

Fix: candidate identity binds **only** to `input_revision_refs` (a non-empty list of non-empty
strings) — `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA` / `CANDIDATE_REVISION_IDENTITY_UNBOUND`. The two
extra identities are **not** deleted but reclassified into their own typed checks:
`RUN_MANIFEST_IDEMPOTENCY_KEY_IDENTITY_INVALID` (must be a non-empty string label) and
`RUN_MANIFEST_ATTEMPT_IDENTITY_ABSENT` / `RUN_MANIFEST_ATTEMPT_ID_NOT_BOUND_TO_EXPECTED_VERIFIER_ATTEMPT`
(the run attempt must cross-bind to the attestation/B2 attempt). No equality/identity requirement
was weakened or removed.

### 5.4 MAJOR-A (FR-09) — absence of evidence read as absence of violation — CLOSED

`NO_RESOURCE_EVIDENCE` only checked that the file parsed, and `lease.py:49-77` deliberately skips
unobserved fields. OBSERVED base exploits: `{}`, `{"resource_failure": null}`, ceilings-only —
all `claimable=true, errors=[]`. Non-empty contradicting records were **already** blocked by
`lease.resource_consistency_errors`, which is unchanged (no `lease.py` semantics touched, and the
documented "an unobserved field is `NOT_OBSERVED` and skipped" design is preserved).

Fix: `resource_evidence_substance_errors` requires the recomputation basis — declared policy
limits (`ceilings`: wall/disk/concurrency numeric) and the observed magnitudes the recomputation
checks them against (`observed_wall_clock_seconds`, `observed_peak_disk_mib`,
`configured_concurrency` numeric) — otherwise a dedicated `RESOURCE_EVIDENCE_NOT_SUBSTANTIVE` gate
blocks. `observed_max_heavy_children` is deliberately **not** required because the authoritative
`Lease.evidence()` records `None` there when no heavy child ran (genuine `NOT_OBSERVED`).

### 5.5 MAJOR-C (FR-11) — missing link treated as exempt — CLOSED for the authoritative scope

Base `plan.py:53-54` `if source_revision_id and self.source_revision_ids and ...` turned a
**missing** link into an **exempt** one. OBSERVED: a REAL plan with `source_revision_ids=[]`
constructed while pinning a binding-eligible refinement whose `source_revision_id='revA'` was
unlisted, and reported `export_eligible=True`; the same mismatch against `['revB']` correctly
raised.

Fix (authority-adjudicated, contract FR-11 :117-118 "exact … source links" / "mismatched links …
reject"; contract §2 makes `REAL` the authoritative scope while synthetic structural records are a
distinct non-authoritative category): for `plan_scope == "REAL"` the pinned refinement must declare
a **non-empty string** `source_revision_id` that **is present** in `source_revision_ids`, with an
`isinstance` guard so `None` cannot be carried as a "listed" value and `source_revision_ids` must be
a list/tuple. `SYNTHETIC_FIXTURE` keeps the original falsy-tolerant behaviour, and a non-empty
mismatch still rejects on every scope. No schema `minItems` was added.

### 5.6 MAJOR-D (FR-10/FR-15, plan.py half) — placements projection — CLOSED (producer half)

Root-adjudicated against primary authority: Appendix A.6 is **correct** and the schema must not be
loosened, so the producer was wrong. `plan.py::to_record()` emitted whatever was pinned.
Fix: `_placement_id_projection` emits the placement-id string — `TimelinePlacement.placement_id`
attribute, mapping `["placement_id"]` key, bare string passes through — preserving the A.6 shape.
The plan's **internal** `placements` stay the full L4 records, `__post_init__`'s
`validate_placement_set(self.placements)` is unchanged, and `digest` still hashes
`_thaw(self.placements)` (full state) so it is **not** id-only. The consumer half
(`render_adapter.py`) is lane G-D's and was not touched.

### 5.7 R8 / `evidence.py` stream-index seam — NOT G-B's

See the "ROUTED TO G-C" heading.

## 6. Deliverable detail

### 6.1 BLOCKER-5 — `src/gate3/receipt.py`

- **Before** `receipt.py:109`: `if not (manifest.get("tool_runtime_observations") or {}).get("modules_executed"):`
  (truthiness only — `"47"` and `True` passed; no arithmetic).
- **Before** `receipt.py:111-113`: `observed_passed` coerced, **no** `<= modules_executed` check.
- **After** `receipt.py:113-125` (new): `modules_executed` must be a non-bool `int >= 1` (else
  `SUITE_COMPLETENESS_NOT_DERIVED:MODULES_EXECUTED_NOT_RECORDED`); `observed_passed` must be a
  non-bool `int` and `<= modules_executed` (else
  `...:PASS_COUNT_EXCEEDS_MODULES_EXECUTED:<passed>><modules>`).

### 6.2 BLOCKER-6 — `src/gate3/receipt.py`

- **Before:** no reference anywhere in `receipt.py` to `output_artifact_digests` or
  `reconcile_output_artifact_digests`.
- **After** `receipt.py:173-194` (new `manifest_inventory_errors`), wired at `receipt.py:238`;
  axes `RUN_MANIFEST_INVENTORY_ABSENT`, `RUN_MANIFEST_INVENTORY_INCONSISTENT:<kinds>`,
  `RUN_MANIFEST_INVENTORY_INCOMPLETE:<n>_LOAD_BEARING_PATH(S)_UNDECLARED`.

### 6.3 BLOCKER-7 — `src/gate3/receipt.py`

- **Before** `receipt.py:143-151`, in particular `:149`
  `declared=[manifest.get("idempotency_key"),manifest.get("attempt_id")]+list(manifest.get("input_revision_refs") or [])`.
- **After** `receipt.py:141-171` (new `manifest_identity_errors`), wired at `receipt.py:236`.

### 6.4 MAJOR-A — `src/gate3/receipt.py`

- **Before** `receipt.py:136`: `res_errors=resource_consistency_errors(res) if isinstance(res,dict) else []`.
- **After** `receipt.py:196-215` (new `resource_evidence_substance_errors`), wired at
  `receipt.py:229`; gate `("RESOURCE_EVIDENCE_NOT_SUBSTANTIVE", not res_substance_errors)` inserted
  after `RESOURCE_FAILURE` at `receipt.py:254`; errors joined at `receipt.py:253`. `lease.py` is
  untouched.

### 6.5 MAJOR-C — `src/gate3/plan.py`

- **Before** `plan.py:53-54` (the double-conjunct short-circuit).
- **After** `plan.py:77-84`: `REAL` ⇒ non-empty string `source_revision_id` present in a list/tuple
  `source_revision_ids`; `elif source_revision_id and self.source_revision_ids and ...` retained for
  the non-authoritative scope.

### 6.6 MAJOR-D — `src/gate3/plan.py` and regression controls

- **Before** `plan.py:84`: `"placements":_thaw(self.placements)`.
- **After** `plan.py:114`: `"placements":[_placement_id_projection(p) for p in self.placements]`;
  new helper `plan.py:35-49`. `digest` (`plan.py:111`) unchanged.
- Five GREEN controls added to `tests/gate3/test_gen2_r6_plan_chain_provenance.py`
  (`R6GreenPlacementProjection`): A.6 id projection with full internal records; bare-string
  passthrough; `TimelinePlacement` projection; **digest-not-id-only** regression (two plans whose
  placements share id `p1` but differ in `timeline_end_ticks` 50 vs 60 have different digests); and
  the producer/consumer seam (`resolved_placements`). Base-RED check for these controls: `Ran 5
  tests ... FAILED (failures=4)` (the 5th is the bare-string preservation control, green at base).

### 6.7 Independent A.6 conformance reproduction (from the plan.py side)

Full L4 `TimelinePlacement` records → `to_record()["placements"] == ['p1']` and
`validate(record, schemas/gate3/edit_plan_revision.json) == []`; string form validates too. This
reproduces lane R4-B's `test_real_chain_plan_with_L4_placement_records_conforms_to_A6` producer
assertion without touching that module. FR-13 remains non-vacuous: `placement_interval` over the
internal record is not `None`, and `test_fr13_no_overlap_invariant` is fully green.

## 7. Owned paths actually changed

| Path | Change |
|---|---|
| `src/gate3/receipt.py` | BLOCKER-5/6/7 + MAJOR-A (+ `_is_number` helper, `from gate3 import runmanifest`) |
| `src/gate3/plan.py` | MAJOR-C + MAJOR-D producer half |
| `tests/gate3/test_gen2_r3_receipt_run_integrity.py` | new (copied verbatim from `gen2/R3-receipt-run`; unmodified) |
| `tests/gate3/test_gen2_r6_plan_chain_provenance.py` | new (copied verbatim from `gen2/R6-planchain`) + 5 GREEN controls |
| `tests/gate3/test_fr11_plan_chain.py` | **ROOT-AUTHORIZED** single-fixture compatibility edit (below) |
| `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/gen2/lanes/G-B.md` | this memo |

`git status --short` at handoff contains exactly these paths; nothing under `schemas/**` or
`scripts/**` was touched.

## 8. Candidate-B mapping

Not in scope for this lane. No `src/gate3_challenger_b/**` or `tests/gate3_challenger_b/**` path was
created or touched. (Gen-2 remediation consumes the frozen integrated candidate; Candidate-B
adoption decisions belong to the contract §5 matrix owners.)

## 9. ROOT-AUTHORIZED ROOT-RESERVED FIXTURE EDIT

Root ruling (verbatim authority): *"The minimal root-reserved fixture edit at
`tests/gate3/test_fr11_plan_chain.py:231` IS AUTHORIZED (ledger D2: only the root controller may
touch pre-existing test modules, and only for compatibility adjustments that do not weaken an
assertion)."*

**Only** `test_to_record_does_not_alias_internal_state` was changed, in two places.

Before (fixture line, `test_fr11_plan_chain.py:218`):

```python
        plan = self.build_plan(placements=[placement("p1")])
```

After (verbatim as authorized):

```python
        plan = self.build_plan(placements=[{"placement_id": "p1", "track": "V1",
                                            "timeline_start_ticks": 0, "timeline_end_ticks": 100,
                                            "timeline_domain": {"domain_id": "T", "time_base": {"num": 1, "den": 25}}}])
```

Before (`test_fr11_plan_chain.py:230-234`):

```python
        with self.subTest(alias="placements element"):
            record["placements"][0]["placement_id"] = "TAMPERED"
            self.assertEqual(
                "p1", plan.placements[0]["placement_id"],
                "to_record() leaks the plan's internal placement element to its caller")
```

After (verbatim as authorized):

```python
        with self.subTest(alias="placements element"):
            # A.6 emits placement-id strings (Appendix A.6, implementation plan line 7957);
            # the emitted list must therefore not alias the internal placement records.
            record["placements"].append("INJECTED")
            self.assertEqual(
                1, len(plan.placements),
                "to_record() leaks the plan's internal placement list to its caller")
            self.assertEqual(
                "p1", plan.placements[0]["placement_id"],
                "to_record() leaks the plan's internal placement element to its caller")
```

**No assertion was weakened.** The alias/immutability intent is preserved and strengthened: the
emitted `placements` list is now proven to be a copy that cannot inject into the plan, and the
internal element is still asserted intact. `placement()`, `record_snapshot()`, and every other test
method (including `test_deep_immutability_placement_element_mutation_cannot_alter_prior_revision`)
are untouched; `tests/gate3/test_fr13_no_overlap_invariant.py` is untouched.

## 10. ROUTED TO G-C (cross-lane dependency, not closed by G-B)

Recorded at the parent's request. This is **not** G-B's scope: `src/gate3/evidence.py` is outside
G-B's exclusive write paths and G-B did **not** touch it. The artifact is also **not present in the
G-B worktree** (the R8 gen-2 module lives in lane G-A/G-C's tree), so the count below is the
parent-supplied status, not something G-B re-ran.

- Module: `tests/gate3/test_gen2_r8_stream_index_type_authority.py`
- RED tests: `:621` `test_evidence_stream_binding_refuses_a_float_stream_index` and
  `:630` `test_evidence_stream_binding_refuses_a_boolean_stream_index`.
- Defective expression (verified read-only by G-B): `src/gate3/evidence.py:52`
  `_stream_binding_ok`: `if o.get("measured_stream_index")!=r.get("stream_index"):return False` —
  a bare `!=`, so Python coercion compares `False == 0.0` and a non-integer stream identity is
  admitted.
- Required type-aware semantics, following the in-repo normative pattern
  `isinstance(v,int) and not isinstance(v,bool)` on **both** sides — cf. `container.py:93-94`
  (`selected_stream_index`) and `ordinal.py:14` (`is_retained_ordinal`).
- Honest R8 count per the parent ruling: **41/43**, with those 2 remaining G-C-owned. Because the
  module is not in G-B's worktree, G-B records this as **NOT VERIFIED BY G-B**.

The gen-2 R8 module must not be declared closed until G-C's `evidence.py` change lands.

## 11. Pre-existing tests broken by this lane — complete list with (a)/(b) judgement

All 8 are pre-existing modules that were green at the base SHA and failed only because their
**hand-written fixtures** omit fields the authority-derived fix now requires. Verdict: **(a) for
all 8 — the fixture encoded the closed defect** (a manifest with no revision identity / no
load-bearing inventory, or a resource record with no recomputation basis). **No (b) genuine
over-rejection was found**: all honest producer-shaped fixtures (canonical `_resource_evidence()`
records, `Lease.evidence()`, and the real `run-gate3-suite.sh` manifest) pass every new check
(§4.3, §12).

| # | Test | file:line (assertion) | Missing fixture field(s) | (a)/(b) |
|---|---|---|---|---|
| 1 | `test_fr09_resource_recovery.TestFr09ResourceConsistency.test_honest_baseline_chain_is_claimable` | `test_fr09_resource_recovery.py:362` (`assertTrue(receipt.get("m3_would_be_claimable"), …)`) | manifest hand-written at `:272-275` has **no `input_revision_refs`** (identity bound via `idempotency_key: "x"` == `candidate_sha: "x"`) and **no `output_artifact_digests`** | (a) |
| 2 | `test_fx01_receipt_binding.TestFx01ReceiptBinding.test_honest_bound_chain_is_claimable` | `test_fx01_receipt_binding.py:193` (`assertTrue(receipt["m3_would_be_claimable"], …)`) | manifest at `:144-152` has **no `input_revision_refs`** and **no `output_artifact_digests`** | (a) |
| 3 | `test_fx01_absent_typed_fields.TestFx01AbsentTypedFields.test_honest_bound_chain_with_all_typed_fields_present_is_claimable` | `test_fx01_absent_typed_fields.py:232` (`assertTrue`) | manifest at `:136-143` has **no `input_revision_refs`** and **no `output_artifact_digests`** | (a) |
| 4 | `test_fx01_absent_typed_fields.TestFx01AbsentTypedFields.test_explicitly_restated_present_and_equal_typed_fields_still_claim` | `test_fx01_absent_typed_fields.py:371` (`assertTrue`) | same manifest as #3 | (a) |
| 5 | `test_fx_fr07_manifest_completeness.TestAttributableSuiteCompleteness.test_honest_manifest_with_attributable_evidence_is_claimable` | `test_fx_fr07_manifest_completeness.py:206` (`assertTrue`) | `_honest_chain` manifest at `:165-171` has **no `output_artifact_digests`** | (a) |
| 6 | `test_fx_fr07_manifest_completeness.TestAttributableSuiteCompleteness.test_honest_manifest_without_expected_total_tests_is_claimable` | `test_fx_fr07_manifest_completeness.py:217` (`assertTrue`) | same manifest as #5 | (a) |
| 7 | `test_fx_fr07_manifest_completeness.TestShippedEntryPointBindsManifest.test_entry_point_consumes_the_persisted_run_manifest_by_default` | `test_fx_fr07_manifest_completeness.py:345` (`assertEqual(exit_code, 0, …)`) | production-workspace manifest at `:325-333` has **no `attempt_id`** and **no `output_artifact_digests`** | (a) |
| 8 | `test_receipt.T.test_persisted_chain` | `test_receipt.py:14` (`assertTrue(rc['m3_would_be_claimable'], rc['evidence_errors'])`) | manifest has **no `input_revision_refs`** (candidate `"x"` == `idempotency_key`), **no `output_artifact_digests`**; resource record `{'resource_failure':None,'observed_max_heavy_children':1}` has **no `ceilings`** and **no observed wall/disk/concurrency** | (a) |

These three modules were explicitly named as high-risk ground by the packet and are reported
precisely here; they were **not edited**. `test_fr07_receipt_claimability.py` (which also hand-writes
a manifest at `:180-187`) is **green**: it contains no positive claimability control, so every
attack still blocks for its intended axis.

## 12. Anti-over-rejection evidence

1. **GREEN gen-2 modules' own positive controls** (all pass): `test_honest_suite_record_stays_claimable`,
   `test_complete_recompute_consistent_inventory_stays_claimable`, `test_exact_input_revision_ref_stays_claimable`,
   `test_honest_resource_evidence_stays_claimable`, `test_honest_chain_through_shipped_entry_point_is_claimable`
   — built through the shipped primitives `build_run_manifest` / `persist_run_manifest`.
2. **`test_fr09_resource_recovery.py:362` with an authority-shaped manifest** (probe, test not
   edited): the `_honest_chain` shape rebuilt with `build_run_manifest` (complete 123-entry
   inventory, explicit `attempt_id="a"` + `input_revision_refs=["x"]`) and the canonical
   `Lease.evidence()` resource record → `m3_would_be_claimable=true`, `m3_blocked_by=null`,
   `evidence_errors=[]`. Output: `{"inventory_entries": 123, "m3_would_be_claimable": true,
   "m3_blocked_by": null, "evidence_errors": []}`.
3. **The authoritative runner's real manifest** (§4.3): `manifest_inventory_errors → []`,
   `manifest_identity_errors → []` — the genuine FR-08 producer is not over-rejected, while its
   honestly recorded `failures` still block suite completeness (correct, not over-rejection).
4. **Controls all green:** `test_fx_d1c_attestation_attempt_binding` (9 OK),
   `test_fr08_run_manifest` (15 OK — `runmanifest.py` semantics intact), `test_fr07_receipt_claimability`
   (11 OK), `test_fr15_full_chain` (17 OK), `test_fr13_no_overlap_invariant`, `test_fr11_plan_chain`,
   `test_plan`, `test_fx02`, `test_fx05`, `test_fx06` all green.
5. **Honest `NOT_OBSERVED` preserved:** `Lease.evidence()` records
   `observed_max_heavy_children=None` when no heavy child ran; that honest record passes (proved in
   probe 2).

## 13. Risks / NOT_OBSERVED

- **BLOCKER-5 residual — NOT CLOSED (honest, do not claim otherwise).** An internally consistent but
  wholly **fabricated** manifest cannot be defeated inside `receipt.py` alone, because the
  authoritative runner persists no per-module execution record and `scripts/run-gate3-suite.sh` is
  ROOT-RESERVED. Root-reproduced against the real runner manifest: clearing `failures` and setting
  `{modules_executed: 47, tests_passed: 47}` yields
  `INVENTORY=[] IDENTITY=[] SUITE=[]` — i.e. `claimable` would be `true`. Everything the fix adds
  (`modules_executed >= 1`; `tests_passed <= modules_executed`; integer/not-bool typing; the
  `expected_total_tests` cross-check; the caller cross-check) is enforced, but **forgery resistance
  beyond internal arithmetic is not achieved by this lane**. Closing it requires a per-module
  execution record persisted by the authoritative runner (root-reserved integration work), not a
  `receipt.py` change.
- **Root resolution of the inventory recompute is `root="."` (cwd).** This matches the authoritative
  producer, which inventories relative to `pathlib.Path.cwd()` (`scripts/run-gate3-suite.sh:7`,
  `runmanifest.load_bearing_files(root=".")`), and is what makes both the library and the shipped-CLI
  paths work. A receipt invoked from a different working directory than the manifest was built in
  would report `RUN_MANIFEST_INVENTORY_INCONSISTENT`/`INCOMPLETE`. **NOT_OBSERVED:** no test or
  runner path exercises a divergent cwd.
- **`render_adapter.py` consumer half (lane G-D) is not present at this base SHA** (`git diff
  6a38c55..gen2/G-D` was empty at lane start), so the producer→render handshake could not be
  verified end-to-end here. **Handshake keyword adopted by G-B for the memo record:
  `resolved_placements`** (from G-D's accepted set `("placement_records","resolved_placements",
  "timeline_placements","placements")`. G-B did not edit `render_adapter.py`.
- **R8 / `evidence.py` seam:** routed to G-C; **NOT VERIFIED BY G-B** (§10).
- **A fully-green authoritative end-to-end receipt** (`bash scripts/run-gate3-suite.sh` then the
  shipped CLI against its persisted manifest) is **NOT_OBSERVED**: the runner currently records 5
  failing modules (the 8 pre-existing fixtures above), so the honest suite axis blocks by design.
  The claimable end-to-end receipt is instead proven through the GREEN positive controls and probe 2,
  which use the same shipped primitives.
- **Deeper identity binding of the plan chain to real media:** synthetic in-repo fixtures only;
  protected/real media was never used (`NOT_OBSERVED`).
- **`effective child model/reasoning identity`:** `NOT_OBSERVED`. This lane had no supported
  runtime/config/metadata surface available to verify its own effective child model and reasoning
  effort, so it cannot assert the repository-wide `gpt-5.6-luna` / `medium` requirement for itself.
  Recorded as a limitation, per `AGENTS.md` §21.
- **Superseded/duplicate digest semantics:** the inventory completeness requirement is a **superset**
  test against the current load-bearing surface; extra declared entries (e.g. the runner's
  `docs/gate3/evidence/staging-set.json`) are accepted, matching the producer.

## 14. Handoff

- **Status:** COMPLETE — all six in-scope defects closed; both gen-2 modules GREEN (`Ran 48 … OK`).
- **Verdict:** GREEN for owned scope. Full suite `Ran 534 … FAILED (failures=8, skipped=1)`; all 8
  are the (a)-judged pre-existing hand-written-fixture defects listed in §11, none edited.
- **Blockers:** none for G-B's scope. Cross-lane: G-D (`render_adapter.py` consumer half, handshake
  keyword `resolved_placements`) and G-C (`evidence.py:52` R8 seam, §10) remain.
- **Residual (must not be declared closed):** BLOCKER-5 fabricated-but-arithmetically-consistent
  manifest (§13).
- **Recommended next action:** root verifies this memo + the two commits on `gen2/G-B`; confirms the
  ROOT-AUTHORIZED `test_fr11_plan_chain.py` edit; decides the disposition of the 8 pre-existing
  hand-written-fixture tests (they must be re-shaped by a root-reserved integration edit to use the
  shipped `build_run_manifest` producer, not by weakening the receipt requirements).
