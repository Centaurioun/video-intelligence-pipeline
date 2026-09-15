# RC1-C — Integration / Completeness / Regression Certifier Memo

- **Lane:** RC1-C (integration / completeness / regression)
- **Run id:** `run-20260915-gate3-static-recert-v1`
- **Base / CERTIFICATION_SHA / PRODUCTION_CODE_SHA:** `32eb36438149ed307f8044425005838bf0c2c1f3`
- **Lane branch:** `recert1/C-integration-completeness`
- **Lane worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-static-recert-v1/lanes/RC1-C-integration-completeness`
- **Memo path:** `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/memos/C-C-integration-completeness.md`
- **memo_commit:** `887452d5bb49eb4a6e1748cd29db256fe4ca5351` — the commit that added this memo
  plus `lane-C/**`; the lane tip is the follow-up amend that substitutes only this header field.
- **lane_tip_commit:** reported in the lane handoff (a commit's own hash is not embeddable in the
  bytes whose hash it determines).
- **Certifier identity:** fresh sealed static certifier RC1-C — not the implementer, not the remediator.
- **Output-root correction:** per the root correction, this lane writes under
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/static-recertification-1/`.
  **Zero** paths exist under `docs/agent-runs/run-20260915-gate3-static-recert-v1/` in this tip tree.

## 1. Entry conditions (verified first)

```
$ git rev-parse HEAD
32eb36438149ed307f8044425005838bf0c2c1f3
$ git status --porcelain
            (empty)
$ git rev-parse --abbrev-ref HEAD
recert1/C-integration-completeness
```

`TMPDIR` was set lane-local before every run, so the Gate-3 heavy lease lock could not
collide with sibling lanes. Python `/opt/homebrew/bin/python3` (3.14.7), `PYTHONPATH=src`.

## 2. Independently observed inventory

I did not accept any reported number. Independent commands and results:

| Axis | Command | Observed |
| --- | --- | --- |
| test modules on disk | `ls tests/gate3/test_*.py \| wc -l` | **65** |
| test modules actually loaded | `grep -oE '\(test_[A-Za-z0-9_]+\.' full-run-verbose.txt \| sed 's/[.(]//g' \| sort -u` | **65** (0 modules silently uncollected) |
| `def test_` methods | `grep -rhoE '^\s+def (test_[A-Za-z0-9_]+)' tests/gate3/test_*.py \| wc -l` | **486** |
| TestCase classes loaded | distinct `module.Class` ids in verbose output | **75** |
| executed | full-suite run #1 | `Ran 486 tests in 2.588s` / `OK (skipped=1)` |
| executed | full-suite run #2 | `Ran 486 tests in 2.656s` / `OK (skipped=1)` |

The 486 statically counted methods reconcile **exactly** with the 486 tests executed and the
65 modules on disk reconcile exactly with the 65 modules the loader collected. Raw evidence:
`lane-C/full-run-verbose.txt`, `lane-C/full-run-2.txt`, `lane-C/loaded-modules.txt`.

### 2.1 The single skip, resolved

Only one skip exists in the whole suite (`grep -rn "skipTest\|@unittest.skip\|expectedFailure\|xfail" tests/gate3/*.py`
returns exactly one hit):

```
test_persisted_evidence_if_present (test_suite_budget.T.test_persisted_evidence_if_present) ... skipped 'authoritative runner not executed in this workspace'
```

This is the **legitimate conditional-evidence skip, not a weakened or disabled assertion**:

- `tests/gate3/test_suite_budget.py:6-8` guards on `docs/gate3/evidence/lease-evidence.json`.
  I confirmed the file is absent, and in fact the whole directory `docs/gate3/` is absent
  (`ls docs/gate3/evidence/lease-evidence.json` -> No such file or directory), so the
  authoritative runner was never executed in this frozen tree.
- When the file *is* present the method still asserts `resource_failure is None`,
  `observed_peak_disk_mib <= 256` and `observed_max_heavy_children <= 1`. No assertion was
  removed, loosened, or converted to a no-op.
- There are no `@unittest.skip`, `skipIf`, `expectedFailure` or xfail decorators anywhere in
  `tests/gate3`.

The two sibling assertions in the same module (`test_runner_exists`, `test_limits`) do execute
and pass.

## 3. Integration findings

Severity vocabulary: BLOCKER = falsifies the lane-C certification question or contract §10;
MAJOR = a real cross-repair/schema-consumer incoherence that does not by itself break a green
test; MINOR = quality/coverage observation.

### RC1C-01 — BLOCKER — FR-03 tail refinement record violates its own A.3 schema

- **Anchors:** `schemas/gate3/refinement.json:3` (`"additionalProperties": false`), `:8-29`
  (`properties`), `src/gate3/refinement.py:371-382` (tail record construction).
- **Contract clauses:** §4 FR-03 (*Affected: `temporal.py`, `refinement.py`, **refinement
  schema**/tests*); §4 FR-03 required result ("explicit tail marker, measured derivation,
  uncertainty/assertion state and measurement references remain distinct from last-frame
  extent"); §6 ("**FR-10 must reflect repaired record shapes from FR-03**/04/06/08/11/14");
  §4 FR-10 acceptance ("required/optional fields, vocabularies, conditionals and record shapes
  match frozen authority including repaired record shapes"); §10.
- **Observed:** for any request whose end boundary is not a retained presentation-PTS member,
  `refine()` returns a stream-tail record that adds three fields —
  `extent_state`, `last_frame_extent`, `tail_measurement_ref` (`refinement.py:372-374`). The A.3
  schema closes unknown properties and does **not** declare any of the three. The producer
  therefore emits a record its own normative schema rejects.
- **Reproduction** (`lane-C/probe_schema_chain.py`, `lane-C/probe_integration.py`):

```
TAIL refine blocked?: None
TAIL refine keys: [..., 'extent_state', 'last_frame_extent', 'tail_measurement_ref', ...]
TAIL schema errors: ["$: additional property 'extent_state' not admitted",
                     "$: additional property 'last_frame_extent' not admitted",
                     "$: additional property 'tail_measurement_ref' not admitted"]
```

- **It is a live integrated path, not a dead branch:** the tail record is accepted by the FR-11
  plan chain and re-exported through `to_record()`:

```
PLAN accepted tail refinement: YES
plan pinned_refinements tail schema errors: [same three additional-property errors]
```

- **Why existing tests miss it:** `tests/gate3/test_fr03_tail_state.py` asserts the three fields
  are present on the producer output but never validates that output against
  `schemas/gate3/refinement.json` (`grep -n "validate\|schema" tests/gate3/test_fr03_tail_state.py`
  returns nothing), and the FR-10 positive/negative matrices only exercise hand-built
  non-tail payloads.
- **Effect on the lane question:** the "every `schemas/gate3/*.json` record shape matches what
  its producer emits" property is false for the FR-03 repaired shape, so FR-03 and FR-10 are
  not integrated on the schema surface.

### RC1C-02 — MAJOR — A.6 `placements` element type is incoherent across schema, producer and consumer

- **Anchors:** `schemas/gate3/edit_plan_revision.json:12` (`"placements": {"type":"array","items":{"type":"string"}}`),
  `src/gate3/plan.py:84` (`"placements":_thaw(self.placements)` — verbatim pass-through),
  `src/gate3/render_adapter.py:32` (`_require(isinstance(placement,dict),"unrecognized placement shape")`),
  `render_adapter.py:107-109` (renders `plan["placements"]`, requiring each element to be a dict).
- **Contract clauses:** §4 FR-10 (record shapes match frozen authority); §6 ("FR-01/02/04/06/07/11/13/14
  precede FR-15"); §4 FR-13 (no-overlap enforced at construction over real placement records);
  §4 FR-15 (render → mapping chain).
- **Observed three-way contradiction:**
  - FR-13/FR-11 construction *requires* real placement records, so `EditPlanRevision` is built
    with dict placements and `to_record()` then emits dicts -> A.6-invalid.
  - The FR-15 render consumer *requires* dict placements and explicitly refuses the
    A.6-conformant string form.
  - Therefore no single placement element representation satisfies schema + plan construction +
    render consumer.

```
string-placement plan schema errors: []
object-placement plan schema errors: ["$.placements[0]: expected ['string'], got dict"]
adapter REFUSES string-placement A.6 plan: ValueError unrecognized placement shape
adapter accepts object-placement plan: YES
```

- **Evidence of the seam being worked around in the chain test:** `tests/gate3/test_fr15_full_chain.py:325-333`
  builds the plan with `placements=["p1"]`, but the renderer is then fed a *separately hand-built*
  dict at `:366` (`adapter.render({"placements": [_plan_segment()], "plan_scope": "SYNTHETIC_FIXTURE"})`).
  The A.6 plan record is never actually consumed by the renderer; the two are linked only by the
  literal id `"p1"`/`"FR15_PLAN"`.
- **Effect on the lane question:** "matches what its producer emits and its consumer requires" is
  false for `gate3.edit_plan_revision.placements`.

### RC1C-03 — MAJOR — FR-12 consumes mapping evidence that the FR-04 authoritative predicate refuses

- **Anchors:** `src/gate3/relations.py:26-44` (`_mapping_proof` / `_licensing_proof`);
  `src/gate3/mapping.py:120-133` (`_computed_status` = the FR-04 authority rule),
  `mapping.py:147-152` (`computed_exactness`, `may_support_binding`).
- **Contract clauses:** §6 ("**FR-04 precedes FR-12** and FR-15 mapping use"); §4 FR-04 required
  result ("exact/quantized/unverified status is computed from exact-rational transform
  eligibility and actual sampled round-trip evidence, not caller-declared residuals") and
  acceptance ("forged zero residual cannot manufacture `exact`"); §4 FR-12 required result
  ("...or validated mapping").
- **Observed:** `_mapping_proof` accepts any mapping with `reconstruction is False`,
  `residual is not None`, a truthy `validated_sample`, and a non-empty ref. It never calls
  `MappingArtifact.computed_exactness`, `validate_hop` or `may_support_binding`. Consequently:
  - a `MappingArtifact` whose FR-04 computed status is `unverified` (and whose
    `may_support_binding()` is `False`) still licenses a cross-coordinate-space `DUPLICATE`
    Match relation;
  - a bare caller dict with **no** mapping-authority fields at all
    (`{"mapping_id":"m","reconstruction":False,"residual":0,"validated_sample":[0]}`) also
    licenses one.
- **Reproduction** (`lane-C/probe_fr12_fr04.py`):

```
FR-04 computed_exactness: unverified
FR-04 may_support_binding: False
FR-12 _mapping_proof accepts it as licensing: True
FR-12 relations with an FR-04-'unverified' mapping: [{'relation': 'DUPLICATE', ..., 'carrier': 'match_relation', ...}]
FR-12 relations with a bare caller dict: [{'relation': 'DUPLICATE', ..., 'carrier': 'match_relation', ...}]
```

- **Why existing tests miss it:** `tests/gate3/test_fr12_match_comparability.py` only proves that
  a mapping with `residual=None` **and** empty `validated_sample` (`unvalidated_mapping()`,
  `:119-134`) does not license a relation, and its own docstring names
  `may_support_binding`/`validate_hop` as the admissibility surface (`:28-31`) — which the
  producer of that surface is never asked to enforce.
- **Effect on the lane question:** FR-12 is a downstream consumer that reads a *weaker* authority
  than the FR-04 repair it is contractually required to depend on; a caller-declared zero
  residual can still manufacture a typed Match, which is the exact class FR-04 was repaired to
  stop (cross-repair interaction defect).

### RC1C-04 — MINOR — FR-15 `test_c3` assertion is satisfied by the FR-01 gate, not the rule it names

- **Anchor:** `tests/gate3/test_fr15_full_chain.py:456-484`, specifically the bare refinement at
  `:458-464` and `assertRaises(ValueError)` at `:476`.
- **Observed:** the refinement literal at `:458-464` has no `validation_results` byte-authority
  entry, so `is_binding_eligible` is `False` and `plan.py:51` raises
  `"not an authoritatively binding-eligible gate3 refinement (FR-01 byte-bound evidence required)"`
  **before** the REAL-scope synthetic-principal rule at `plan.py:59` is reached:

```
structurally eligible: False
binding eligible: False
raised: not an authoritatively binding-eligible gate3 refinement (FR-01 byte-bound evidence required)
```

- **Not a coverage hole:** the intended rule *is* properly proven with a genuinely binding
  refinement in `tests/gate3/test_fx06_principal_authority.py:148-156`, which asserts the exact
  message `"real plan requires real human"`. This is recorded as a test-precision observation
  only, not a blocker.

## 4. Integration axes checked and found coherent

- **Dependency integration per §6** — FR-01 -> FR-02/03 byte-bound authority is enforced by
  `refinement.is_binding_eligible` (byte re-measurement) and is the predicate consumed by
  `plan.py:51`; FR-02 source-frame ordinals are separate from source-PTS and pin
  `ordering="presentation"`/`dedupe_policy="RETENTION"`; FR-11 -> FR-13 is enforced at
  construction (`plan.py:43` -> `placement.validate_placement_set`); FR-06/10 -> FR-14 is
  consumed in `qc.QCReport.status`. Exceptions found are RC1C-01 (FR-03 -> FR-10) and RC1C-03
  (FR-04 -> FR-12).
- **Verifier -> attestation -> receipt identity chain** — `verify.run_verification` ->
  `build_verifier_attestation_from_re_derivation` -> `evidence.is_verifier_produced` ->
  `receipt.verify_verifier_report` is consistent: `attestation_id`, `verifier_attempt_id`,
  `verifier_entry_point_id`, `producing_entry_point_ids` disjointness, `named_input_digest` and
  `subject_assertion_refs` are all re-derived or re-checked, and `expected_verifier_attempt_id`
  is mandatory (`receipt.py:92-95,157-158`). A full honest chain built by me (probe
  `probe_honest_receipt.py`) is claimable and internally consistent:

```
claimable: True blocked_by: None
evidence_errors: []
named_input_digest==container_source: True
claimed_subject_ref==refinement_id: True
verifier_subject_refs: ['ref_410496c2f5f4461c']
discriminating_vfr_verified: True
```

- **Refinement -> plan(pinned decisions) -> QC -> receipt chain** — cross-links are exact:
  pinned-decision key == `refinement_id` == `decided_on_refinement`, and `export_eligible`
  resolves `policy_decision_ref` through `pinned_decisions` only. A tail refinement and a
  `source_frame` refinement both flow through the plan chain (the tail one with the RC1C-01
  schema defect).
- **Mapping semantics / reverse round trip** — `render_adapter.SyntheticRenderAdapter.render`
  produces a `timeline_to_rendered` identity `MappingArtifact` whose T10 status is *computed*
  (`exact` for the single-segment uniform sample) and `resolve_output_frame` refuses a mapping
  that contradicts the rendered segments (`render_adapter.py:146-160`). `mapping._measured_residual`
  distinguishes `source_pts_to_frame` (ordinal-based) from the other hops. The only
  mapping-authority defect is RC1C-03.
- **Fixture validity** — fixtures are built from named synthetic ISO-BMFF bytes generated
  deterministically in-process (`fixturegen.build_mp4` has no clock/random input). Two builds of
  `ctts_reorder_signed` produced byte-identical output (`sha 1e2e5d47bd1588ea`); the
  `tests/gate3/fixtures/catalog.json` recipes all resolve in `fixturegen.RECIPES`, and
  `attestation.build_fixture_attestation` hard-bars `production_eligible`/`real_authority_eligible`.
  No fixture leaks into real authority: every render/adapter/plan path is scope-checked
  (`render_adapter.py:33,105-106`; `plan.py:44,59-60`).
- **Schema/producer/consumer consistency** — all twelve A.1-A.12 producers except the two below
  validate cleanly against their schemas (`probe_schema_chain.py`, `probe_integration.py`):
  ingress (admitted shape), prerevision, non-tail refinement, `source_frame` refinement,
  timeline_placement, mapping_artifact, qc_report, editorial_decision, fixture_attestation,
  verifier_attestation, run_manifest, presentation_manifest.
- **No destructive interaction between repairs beyond RC1C-01/02/03** — I searched for a repair
  whose fixture assumed the weaker pre-repair behaviour and found none that changes a verdict:
  the one masked assertion (RC1C-04) is masked *by* the FR-01 repair, and the rule it names is
  independently proven elsewhere.

## 5. Test integrity

- **No weakened or removed assertions.** No skip/xfail/expectedFailure decorators; no trivially
  true assertions (`grep -rn "assertTrue(True)\|assertEqual(1,1)\|self.assertTrue(1)" tests/gate3/*.py`
  -> nothing); no swallowed exceptions (`except ...: pass` -> nothing in `tests/gate3` or
  `src/gate3`).
- **Adversarial authority cases are present and asserted at the *outcome* level, not at the
  label level** — e.g. `receipt.verifier_observation_errors` re-derives every observation's
  outcome from its own typed fields (`receipt.py:31-75`), and
  `verify.observation_identity_errors` does the same for the verifier self-check
  (`verify.py:54-81`). `qc.py` re-measures the attestation's named bytes rather than trusting the
  attestation's own stream claim (`qc.py:5-33`).
- **The historical B2 wrong-byte regression is preserved** as normative across
  `test_fr01_source_authority.py`, `test_fx02_authoritative_binding.py`, `test_verify.py`
  (`test_same_pts_wrong_bytes_disagree`) and `test_m3_discriminating_vfr.py`.
- **No test reshaped into asserting its own exploit** was found. The single precision defect is
  RC1C-04 (an assertion that passes for a stronger, earlier reason than the one it names), and it
  does not remove coverage because the named rule is proven in `test_fx06`.

## 6. Determinism / static reproducibility

- Focused double-run of `tests.gate3.test_fr01_source_authority` + `tests.gate3.test_fr04_mapping_authority`
  was **identical** across two runs after normalising only the elapsed-time field
  (`Ran 15 tests in 0.002s / OK` both times; `diff` -> IDENTICAL). Evidence: `lane-C/det-run-1.txt`,
  `lane-C/det-run-2.txt`.
- Full-suite double-run produced identical summaries: `Ran 486 tests / OK (skipped=1)` both times.
- No order dependence or shared mutable state was observed; the suite passes from a cold start
  and after a prior in-process run, and `tests/gate3/fixtures/` holds only a static catalog.
- **Deliberate, contained non-determinism (not a defect):** `verify.py:107` mints a
  `verifier_attempt_id` from `time.time_ns()` when the caller supplies no attempt, and
  `runmanifest.generate_attempt_id` uses `secrets.token_hex`. This is required so repeated runs
  have distinct attempt identities (FR-08), and it cannot create authority: the receipt refuses
  an unbound attempt (`receipt.py:92-95`) and demands the run manifest's exact `attempt_id`.
  `mapping`, `placement`, `refinement` and `container` contain no clock/random input.

## 7. Hygiene: challenger package, stale references, scope

- **Hidden challenger package:** absent. `ls -d src/gate3_challenger_b tests/gate3_challenger_b`
  -> both No such file or directory; `find . -name "*challenger*"` outside `.git` -> nothing.
  The only occurrences are provenance citations in `src/gate3/runmanifest.py:10,104,131`
  documenting the DIRECT-adopted Candidate-B primitives — no second authority namespace.
- **No stale freeze/reference confusion:** `b8af3378` (selected base) and `79b8b526` (final
  reconciliation) do not appear in `src/`, `schemas/`, or `scripts/`; the read-only handoff ref
  `f7f809d` appears nowhere in the frozen production/test/schema surfaces. `1ef3d1c8...` appears
  only inside test docstrings as the declared remediation *base* provenance, and `5a983d14`
  only as the cited Candidate-B source revision. These are provenance annotations, not authority
  claims.
- **Unauthorized scope expansion:** none observed. `src/gate3/**` contains exactly the 30
  tracked modules plus `AGENTS.md`/`__init__.py`; no new top-level package, no gate0/1/2 import
  (`gate_guard.find_forbidden_gate_imports` is exercised by the passing suite), and no
  `scripts/run-gate3-suite.sh` invocation was made by this lane (root holds the single
  authoritative-runner permit).
- **Circular-dependency check:** `plan.py` imports `editorial`/`placement`/`refinement`;
  `editorial.py` deliberately does not import `plan.py` (avoids a cycle); `receipt.py` imports
  `discriminating`/`evidence`/`lease`; `qc.py` imports `evidence`/`verify`. No import cycle was
  triggered by the full suite.

### 7.1 Process notes / NOT_OBSERVED

- **The static scope/conformance gate is not in this frozen tree.** The root correction cites
  `scripts/gate3_static_checks.py` at base `f6b4df2638273bcf10140551573fd90b5110b0b9`, but that
  file does not exist at `32eb3643` (only `bootstrap-references.py`, `build-reference-pack.py`,
  `gate0-run.sh`, `make-gate3-receipt.py`, `reference-sources.json`, `run-gate3-suite.sh`,
  `verify-gate0.py`, `verify-gate3.py`, `verify-workspace.sh` are present). I therefore could not
  independently verify its scope-prefix check or its marker-token check
  from the certified bytes. I complied with both corrections as directed and confirmed
  my own added files are free of any single unfinished-work marker token. This is a
  **NOT_OBSERVED** limitation, not a finding about the candidate.
- **Process disclosure (no content read):** one repo-wide `grep -rl "gate3_static_checks\|check_scope"`
  returned *filenames* including a path under
  `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/certification-round-1/`.
  No file under that directory was opened, read, cat'ed or grepped for content; only the path
  string was emitted by `grep -l`. All substance in this memo derives from the frozen tree and
  my own probes.

## 8. Non-claims

- **RT-01, RT-02, RT-03 and RT-04 were NOT executed.** This is a static/synthetic certification
  only; no runtime matrix, no target-Mac runtime.
- No real or protected media was read, edited, or exported. No provider/model inference, no
  network egress, no model download, no cloud call.
- No maturity or gate promotion: the tree remains at its contracted maturity; nothing here
  authorizes M4, protected media, production export, provider use, or a Gate promotion.
- I did not modify `src/`, `tests/`, `schemas/`, `scripts/`, or any other tracked path; I did not
  repair anything I found.
- The full Gate-3 suite result (`486 executed / 486 passed / 1 legitimate conditional skip`) is
  *my* independent observation of the frozen bytes; it is not a runtime or target-Mac claim.
- Findings RC1C-01/02/03 are static integration defects; whether they are load-bearing for a
  runtime claim was not evaluated.

## 9. Verdict

Three integration defects are reproducible from the frozen bytes: a producer that emits a record
its own normative schema rejects for a mandated repaired shape (RC1C-01, BLOCKER), a placement
element type that the A.6 schema and the FR-15 render consumer contradict each other on
(RC1C-02, MAJOR), and an FR-12 consumer that licenses cross-space Match relations on mapping
evidence the FR-04 authority predicate calls `unverified` (RC1C-03, MAJOR). Test collection is
complete and honest (65/65 modules, 486/486 methods, one explained conditional skip), the suite
is deterministic across repeated runs, and no weakened, dropped or self-exploiting assertion was
found. The candidate is nevertheless **not internally coherent as one integrated system** on the
schema/producer/consumer axis.

CERT_C_VERDICT: BLOCKERS

Blockers: 1 (RC1C-01). Additional non-blocking integration defects: 2 (RC1C-02, RC1C-03).
Minor observations: 1 (RC1C-04). NOT_OBSERVED limitations: 1 (§7.1 static scope/conformance gate not
present in the certified tree).
