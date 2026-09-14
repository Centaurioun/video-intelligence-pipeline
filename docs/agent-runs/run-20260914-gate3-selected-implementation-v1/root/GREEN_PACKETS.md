# GREEN wave packets — remaining frontier (W3, W5, W7–W14)

**Owner:** Gate-3 root controller (Root Epoch 1)
**Why this file exists:** the repository, not conversation memory, is this run's recovery source. If the
root is replaced or its context is lost, these packets plus `ledger.md` and `root/R-0*.md` are enough
to continue the frontier without reconstructing anything.

**Standing rules for every wave:** the child reads
`docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` first (standing
rules, environment, GREEN requirements, memo format), then its listed rulings, then its RED module —
which **is** its specification — plus that RED lane's memo for the proven-failure detail.
All Python commands run as `cd <worktree> && PYTHONPATH=src python3 -m unittest ...`.

**Universal acceptance per wave (root-verified, never taken from the lane's self-report):**
1. the wave's RED module(s) green and the controls still green;
2. `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'` — report honestly;
   other FRs' REDs may still fail until their waves land;
3. `bash scripts/run-gate3-suite.sh` — report exit code, modules, failure count;
4. `PYTHONPATH=src python3 docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/checks/gate3_static_checks.py --repo . --base f6b4df2638273bcf10140551573fd90b5110b0b9 --check scope,blob,schemas,inventory` → `scope` must PASS;
5. no weakening/skipping/xfailing; commit only owned paths.

---

## W3 — FR-05 ingress
- **Base:** after W1 integrates. **Branch:** `green/W3-fr05-ingress`.
- **Owns:** `src/gate3/ingress.py`, plus ONE new RED module
  `tests/gate3/test_fr05_invocation_provenance.py`.
- **RED:** `tests/gate3/test_fr05_ingress_constrained.py` (35 failures at freeze).
- **Rulings:** `R-04.d`, `R-09.d`.
- **Required:** (a) guard `invocation_ref` as a string so no container form can reach the `join` at
  `ingress.py:25` — 14 measured `TypeError` escape routes; (b) make `observation_group_key` total;
  (c) add the keyword-only `stage_idempotency_key` and thread it from the single call site
  `ingress.py:93`, NOT persisted into the A.1 record; canonical logical identity is
  `attempt.idempotency_key`, never `producer_attempt_id`; (d) reject a non-mapping `raw`
  deterministically; (e) **R-09.d.3 sub-task:** `_valid_provenance` must require the four mandatory
  members and *admit* the optional `rank`/`score` (currently exact set equality rejects an
  A.1-conformant candidate), and `_recorded_provenance` must carry them through so design §6's
  rank/score demotion is reachable. The sub-task needs its own **new observed RED** first.
- **Do NOT:** edit `schemas/gate3/**` (W1), or any pre-existing test.

## W5 — FR-04 mapping
- **Base:** after W2. **Branch:** `green/W5-fr04-mapping`. **Owns:** `src/gate3/mapping.py`.
- **RED:** `tests/gate3/test_fr04_mapping_authority.py` (5 failures).
- **Rulings:** `R-06` (binding), `R-02.f.2`.
- **Required:** implement R-06's status table exactly — `exact` needs exact-rational eligibility **and**
  measured zero residual; empty `params` defaults to identity for `identity`/`affine` (keeps the
  root-reserved `test_mapping.py:5` green) but is **never** `exact` for `piecewise`/`frame_list`;
  caller-declared `exactness` non-authoritative; residual with no evaluable transform ⇒ `unverified`;
  bounded residual with an evaluable transform ⇒ `quantized`, still binding-eligible; `residual=None` ⇒
  `unverified`; `reconstruction=True` never binding. **Also make `to_record()` include `params`** (A.8
  declares it). The tolerance bound lives inside `params`; add no schema property.

## W7 — FR-09 lease/resource
- **Base:** after W6 (runner single-writer edge). **Branch:** `green/W7-fr09-resource`.
- **Owns:** `src/gate3/lease.py`; the `receipt.py` resource-consistency hunk is **root-applied**.
- **RED:** `tests/gate3/test_fr09_resource_recovery.py` (12 failures).
- **Required:** `Lease(attempt_id=, run_id=)` + `phase_enter/phase_exit`; lock JSON carrying
  `owner_pid`/`attempt_id` plus run/acquisition identity; `evidence()` gaining owner attribution,
  `suite_completed` and `phases`, and refusing to claim completed timing while the lease is held;
  recompute resource consistency from observed fields against policy ceilings instead of trusting the
  written blob; wall/disk/concurrency overage as explicit negative evidence; bounded deterministic
  recovery of a **provably dead** stale owner while a live owner still blocks (concurrency = 1).
  New lease-evidence keys are additive-optional only.
- **Runner side (W6 already owns the script):** raise any further ordering need to the root.

## W8 — FR-06 verifier
- **Base:** after W1 + W2. **Branch:** `green/W8-fr06-verifier`.
- **Owns:** `src/gate3/verify.py`, `src/gate3/evidence.py` (verifier parts), `src/gate3/attestation.py`,
  `scripts/verify-gate3.py`.
- **RED:** `tests/gate3/test_fr06_verifier_attestation.py` (10 failures).
- **Rulings:** `R-08` (binding), `R-04.a` (the wrapper fix is FR-06's), `R-04.e` (report
  `UNLISTED-SCOPE-TOUCHED` for `attestation.py`).
- **Required:** complete frozen verifier representation bound to the attestation; independence
  **attestation-bound** (never a report-level channel — Candidate-B REJECT row); `mandatory_checks_passed`
  must actually inspect the attestation and reject a missing/bare/contradictory report; the report's
  top-level `verifier_entry_point_id` is **retained and cross-bound** (R-08.b); unique per-attempt
  `verifier_attempt_id`; require `tool_and_runtime_identity`; carry `residual` and a tolerance key inside
  `observations`; add the mandatory `canonical_contract_blob_unchanged` check against blob
  `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; and make `scripts/verify-gate3.py` reach a subject-bearing
  path and **exit non-zero** when checks are not all PASS or agreement is not AGREE (fixes the confirmed
  false GREEN — the root's `--check verify` reproduces it today).

## W9 — FR-12 relations
- **Base:** after W5. **Branch:** `green/W9-fr12-relations`. **Owns:** `src/gate3/relations.py`.
- **RED:** `tests/gate3/test_fr12_match_comparability.py` (8 failures + 2 interface errors).
- **Rulings:** `R-09.b` (binding), `R-06.c.4`.
- **Required:** `determine_relations(records, mappings=None)`; a relation record carries
  `coordinate_space` (non-empty space string, or a mapping dict with a non-empty `mapping_artifact_ref`);
  a cross-space relation is licensed only by a mapping artifact with `reconstruction` false, `residual`
  not `None`, non-empty `validated_sample`; non-comparability reported as `"NO_DETERMINATION"`;
  **records with absent coordinate metadata are one legacy comparable space** so the root-reserved
  `test_relations.py` stays green. Use A.8's `from_domain`/`to_domain` as the coordinate-space surface.
  No schema file exists for relations and none is to be created.

## W10 — FR-14 technical QC
- **Base:** after W8. **Branch:** `green/W10-fr14-qc`. **Owns:** `src/gate3/qc.py` and the QC-consumption
  parts of `src/gate3/evidence.py`.
- **RED:** `tests/gate3/test_fr14_technical_qc_coverage.py` (7 failing methods).
- **Rulings:** `R-02.b` as amended by `R-09.a` (binding).
- **Required:** `QCReport` gains `support_records: dict[str, dict]` and `source_content_digest:
  str | None` as **constructor inputs used only for `status` derivation**, and **`to_record()` must not
  emit them** (A.9 does not declare them). `status` must return `BLOCKED` unless, for **every** ref in
  `supporting_evidence_refs`, a record exists and `gate3.evidence.may_consume_for_pass(record,
  attestation, source_content_digest=<digest>)` is `True` (explicit digest if given, else
  `named_input_digest`; an explicit digest disagreeing with the attestation blocks). The existing
  whole-report conditions are retained and the set-intersection coverage test is **replaced**, never kept
  as a fallback. `may_consume_for_pass` must be **called**, not reimplemented.

## W11 — FR-13 no-overlap
- **Base:** after W4 (contract §6: FR-11 precedes FR-13). **Branch:** `green/W11-fr13-no-overlap`.
- **Owns:** `src/gate3/placement.py`, `src/gate3/plan.py` (validation path only).
- **RED:** `tests/gate3/test_fr13_no_overlap_invariant.py` (6 failures).
- **Required:** same-track no-overlap enforced by **construction/validation** on both entry paths
  (`EditPlanRevision.__post_init__` and `new_revision`), not by an optional helper; domain-awareness for
  same-track intervals across different `TimelineDomain`s (R13's open question — resolve from authority
  or fail closed, do not invent); half-open adjacency `[0,100)`/`[100,200)` stays valid; different tracks
  may overlap.

## W12 — FR-07-A receipt binding (source side)
- **Base:** after W7 + W8. **Branch:** `green/W12-fr07a-receipt`. **Owns:** `src/gate3/receipt.py`,
  `scripts/make-gate3-receipt.py`.
- **RED:** `tests/gate3/test_fr07_receipt_claimability.py` (7 failures) = FR-07-A scope.
- **Rulings:** `R-04.c` Cycle 1 (FR-07 split into A/B), `R-02.a` (receipt.py joint ownership).
- **Required:** the receipt consumes the exact persisted run manifest for the exact selected
  candidate/attempt and derives completeness/success from attributable evidence — never a caller scalar.
  Wrong SHA, `UNBOUND`, a fake pass count with no attributable suite record, an unbound B2 attempt, and
  self-inconsistent resource evidence must all block; the attacked binding axis must be reported in
  `m3_blocked_by`/`evidence_errors`. Candidate-B's digest/subject/observation/stream equality checks are
  **ADAPT**, placed behind full attestation and exact run/candidate binding; B's report-level
  independence channel is **REJECT**. Drop `--candidate-sha`'s `UNBOUND` default.

## W13 — FR-15 full synthetic chain
- **Base:** after W5, W8, W10, W11, W12. **Branch:** `green/W13-fr15-chain`.
- **Owns:** `src/gate3/render_adapter.py`, `mapping.py`, `placement.py`, `qc.py`, `receipt.py`.
- **RED:** `tests/gate3/test_fr15_full_chain.py` (11 failures + 6 controls + 7 `BLOCKED_ON` items).
- **Rulings:** `R-02.g` (binding) — **R-02.g.1** digest the emitter's **own output bytes** and make
  `production_eligible=False` a **checked** admission condition; **R-02.g.2** create **no thirteenth
  schema** (attribution rides the `mapping_artifact` for hop `timeline_to_rendered`, the render return
  record, and A.9's existing `render_artifact_ref`); **R-02.g.3** the verifier subject model **does not
  widen** — attested subjects stay refinements and the rendered artifact must be **traceable** to them
  through the mapping artifact's `parents` chain.
- **Required:** execute the full chain source refinement → decision → plan → placement → render →
  mapping → reverse mapping → verifier → technical QC → receipt; keep rendering strictly
  synthetic/non-production; wrong mapping/source/stream, incomplete verification/QC and production
  leakage fail closed. Now also author the 7 previously `BLOCKED_ON` cases, since their prerequisites
  exist by this point.

## W14 — FR-10 tail reconciliation + FR-07-B final closure
- **Base:** after W10 + W13. **Branch:** `green/W14-fr10tail-fr07b`.
- **Owns:** `schemas/gate3/*.json` (reconciliation only), and the FR-07-B closure in `receipt.py`.
- **Rulings:** `R-03.3` (tail phase), `R-04.c` (FR-07-B), `R-07.b`.
- **Required:** (a) publish the three FR-03 tail-state properties W2 emits — `extent_state`,
  `last_frame_extent`, `tail_measurement_ref` — as **additive optional properties with no `enum`/`const`**
  (A.13's token vocabulary is closed, R-07.a); (b) audit every producer schema delta against A.1–A.12 and
  the canonical vocabularies; (c) confirm A.13's `test_required_key_sets_are_exact` still holds and the
  canonical blob is still `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`; (d) author FR-07's six
  dependency-blocked claimability cases (manifest missing/mismatched, manifest digest recompute,
  QC/round-trip evidence refs, receipt schema validation) and close FR-07-B.
- **This is the last wave before Task 16.**

---

## Root-reserved integration work (the root does these, never a lane)

Pending from W2 (`ROOT_RESERVED_EDIT_REQUEST`), W4's legacy-regression requests, and W6's runner hunks:
`tests/gate3/test_verify.py`, `test_receipt.py`, `test_m3_end_to_end.py`, `test_refinement.py`,
`test_container_timing.py`, `tests/gate3/test_relations.py` if needed, and script hunks not owned by a
lane. Each is applied with the **existing assertions preserved**; a request that would require weakening
an assertion is rejected and re-scoped.

---

## W8c — FR-06 verifier: SOLVED specification (root-extracted from the RED module)

Append to the W8 packet. The wrapper/false-GREEN half of FR-06 is **already DONE by the root**
(`scripts/verify-gate3.py` now reaches a subject-bearing path and exits non-zero unless all mandatory
checks PASS and `agreement == AGREE`; the root's `--check verify` gate is **PASS**). Do **not** redo it.
`tests/gate3/test_fr06_verifier_attestation.py` still has **10 failures**; these are the exact
observables it asserts:

- `MANDATORY_VERIFIER_CHECKS` **must include** `'canonical_contract_blob_unchanged'` (the RED pins it as
  `CONTRACT_CHECK_NAME`). Implement it as a real read-through-`pathlib.Path.read_bytes` check of
  `docs/architecture/CANONICAL_CONTRACTS.md` against git-blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`.
- **`is_verifier_produced(att)` must require a non-empty `tool_and_runtime_identity` dict** (A.10's
  single normative property name). With it stripped, `is_verifier_produced` must be **False**.
- **`mandatory_checks_passed(report)` must inspect the attestation**, returning `(False, [non-empty])`
  for: (a) each attestation field removed in turn; (b) a bare forged report whose `checks` are all PASS
  but which has **no** attestation; (c) a **top-level vs nested** `verifier_entry_point_id`
  contradiction; (d) a tampered attestation with `tool_and_runtime_identity` removed. The honest report
  must return `(True, [])`.
- `rep` must **retain** a top-level `verifier_entry_point_id` equal to the attestation's (R-08.b) — do
  not delete it.
- **Same-path producer/verifier** (subject carries `producer_entry_point_id=VERIFIER_ID`, same value in
  `method.tool.name`) ⇒ `attestation['independent_of_producer'] is False`,
  `attestation['agreement'] == 'DISAGREE'`, `may_consume_for_pass(...) is False`,
  `mandatory_checks_passed(rep)[0] is False`.
- **Wrong stream** ⇒ `may_consume_for_pass(...) is False`; **forged `named_input_digest`** ⇒
  `may_consume_for_pass(...) is False` (both at the evidence/verifier layer, not only in `receipt.py`).
- **`verifier_attempt_id` must be unique per attempt** (today two attempts collide on
  `vatt_a23f26e5d154ff50`).
- **`observations` must carry `residual` and a key whose name contains `tolerance`** (A.10 declares no
  `tolerance` property, so `observations` is the legal home).
- Positive control: honest re-derivation from named bytes ⇒ `AGREE`, `independent_of_producer is True`,
  all mandatory checks PASS, `may_consume_for_pass(...) is True`.

**Preserve exactly:** `src/gate3/evidence.py`'s `may_consume_for_binding` byte-binding predicate and its
R-13 `collections.abc`-tolerant record handling. `tests/gate3/test_fr06_verifier_attestation.py` is
READ-ONLY (its caller fix is already integrated).

---

## W12 — FR-07-A receipt binding: SOLVED specification (root-derived, implementation NOT landed)

The root derived this from `tests/gate3/test_fr07_receipt_claimability.py` and reverted its partial
attempt so the selected branch stays green. **Implement exactly this.** Key discovery: FR-07-A's RED has
**no positive control** — all 11 cases are not-claimable — but each case requires its **specific attacked
axis** to appear in `[m3_blocked_by] + evidence_errors`, so a generic "blocked" is insufficient.

Axis/synonym tuples pinned in the RED (a reported name must be in the matching tuple):

| Attack | Admissible reported names |
| --- | --- |
| `candidate_sha="0"*40` | `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`, `RUN_MANIFEST_FILE_ABSENT`, `NO_RUN_MANIFEST`, `RUN_MANIFEST_REQUIRED` |
| `candidate_sha="UNBOUND"` | `CANDIDATE_SHA_UNBOUND`, `CANDIDATE_SHA_NOT_BOUND` |
| fake `passed` (10**6) with no suite record | `SUITE_COMPLETENESS_NOT_DERIVED`, `SUITE_EVIDENCE_ABSENT`, `SUITE_COMPLETENESS_UNATTRIBUTABLE`, `RUN_MANIFEST_FILE_ABSENT`, `NO_RUN_MANIFEST` |
| B2 control over a container that is not the selected candidate | `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`, `DISCRIMINATING_EVIDENCE_NOT_BOUND_TO_SELECTED_CANDIDATE`, `DISCRIMINATING_CONTROL_NOT_SELECTED_CANDIDATE`, `B2_CONTROL_NOT_SELECTED_CANDIDATE` |
| `expected_verifier_attempt_id=None` | `B2_EVIDENCE_ATTEMPT_UNBOUND`, `DISCRIMINATING_ATTEMPT_UNBOUND`, `B2_ATTEMPT_NOT_BOUND`, `DISCRIMINATING_ATTEMPT_NOT_BOUND` |
| resource self-inconsistency | (already fixed by W7's hunk — `resource_consistency_errors`) |
| absent measurement path | `CONTAINER_MEASUREMENT_FILE_ABSENT`, `NO_CONTAINER_MEASUREMENT` |
| one-sided digest tamper | `NAMED_INPUT_DIGEST_MISMATCH`, `VERIFIER_REPORT_INVALID` |
| B2 attempt mismatch | `WRONG_RUN_ATTEMPT`, `NO_DISCRIMINATING_VFR` |

**Required implementation (all four parts, or none):**

1. `receipt.py`: add a keyword param `run_manifest_path=None`; load it with `load_persisted_json`.
   **Use the name `RUN_MANIFEST_FILE_ABSENT` when the manifest is absent/missing** — that single name
   satisfies BOTH the wrong-SHA tuple and the suite tuple, which is why a generic `RUN_MANIFEST_REQUIRED`
   fails two tests.
2. `receipt.py`: sentinel check first — `candidate_sha` in (`"UNBOUND"`, `"0"*40`) ⇒ `CANDIDATE_SHA_UNBOUND`
   reported and the identity gate **blocking** (`not cid_errors`). Then, when a manifest IS present, bind
   `candidate_sha` against its `idempotency_key`/`attempt_id`/`input_revision_refs`; a mismatch ⇒
   `CANDIDATE_SHA_NOT_RUN_MANIFEST_SHA`. Suite completeness must come from the manifest's `failures` +
   `tool_runtime_observations.modules_executed`, never the `passed` scalar.
3. `receipt.py`: add the two B2 axes **as reported errors** (not only as gates, so they survive another
   gate firing first): `expected_verifier_attempt_id is None` ⇒ `B2_EVIDENCE_ATTEMPT_UNBOUND`; and
   `disc.get("control_source_sha256") != measured_sha` ⇒
   `DISCRIMINATING_CONTROL_DIGEST_NOT_SELECTED_CANDIDATE`. Both were derived but not landed.
4. Root plumbing (authorized, assertions byte-identical): `tests/gate3/test_receipt.py` and
   `tests/gate3/test_fr09_resource_recovery.py` `_honest_chain` must write a small persisted run manifest
   (with `idempotency_key == candidate_sha`, a `failures` list and
   `tool_runtime_observations.modules_executed`) and pass `run_manifest_path=`; otherwise their
   claimable assertions block. `scripts/make-gate3-receipt.py` must `return 0 if
   rc["m3_would_be_claimable"] else 1` (the RED asserts a non-zero exit for `UNBOUND`).

**Gate polarity trap the root hit:** the `gates` tuples are `(name, ok)`, so a blocking condition is
`not errors`, not `bool(errors)`. Inverting it silently makes every receipt claimable.

---

## W13 — FR-15 render attribution + full chain: SOLVED specification (root-extracted)

FR-15 is the LAST open FR (11 failures + 1 error). All its prerequisites are integrated
(FR-01/02/04/06/07-A/11/13/14). Owned files: `src/gate3/render_adapter.py` (whole file, FR-15-only),
plus `mapping.py`/`placement.py`/`qc.py`/`receipt.py` where the chain needs hooks.

**Constants the RED pins** (`tests/gate3/test_fr15_full_chain.py`): `RENDER_KIND`, `ADAPTER_ID`
(module constants — read their values from the RED), `artifact_type == "rendered_output"`,
`CANDIDATE_SHA = "1ef3d1c8…"`, `SUITE_COMMAND` as given.

**A. `render_adapter` public surface the RED looks for.**
- `render_synthetic(*, source_path, out_path, placement, mapping_artifact_ref, producer_attempt_id)`
  keeps its keyword signature.
- An integrity re-measurement callable, resolved by trying these names **module-level first, then as a
  method on the adapter class**: `verify_rendered_output`, `validate_rendered_output`,
  `revalidate_rendered_output`, `re_measure_rendered_output`, `verify_output`, `validate_output`.
  The intended canonical name is **`verify_rendered_output(artifact)`**. A tampered output must fail
  closed with **`ValueError`** (the module's existing convention).
- **`SyntheticRenderAdapter`** — Task 35's class; **its absence at the base SHA IS the FR-15 gap**, so it
  must exist.

**B. `render_synthetic` must record the MEASURED output bytes (R-02.g.1).** Today it hashes
`b"G3RENDER\0" + sha256(source) + metadata` — inputs plus metadata, not the emitted bytes — so a tampered
file is still accepted. Required: `digest` = sha256 of the bytes **actually written**,
`digest_algorithm == "sha256"`, a `byte_count`, `artifact_type == "rendered_output"`, and the digest must
NOT equal the old input-derived value. Also emit `render_kind == RENDER_KIND`,
`adapter_id == ADAPTER_ID`, `production_eligible is False`, a `scope` field carrying the **checked**
synthetic scope, and `parents` linking the consumed source so the artifact is traceable.

**C. `render_synthetic` must REJECT (raise `ValueError`) — these are R-02.g.1/R-02.g.2 "checked
production admission", not self-declared literals:**
1. non-fixture / arbitrary bytes are not admitted as a source;
2. an inverted interval (`start >= end`);
3. empty provenance refs (`mapping_artifact_ref` / `producer_attempt_id`);
4. an unrecognized placement shape;
5. a **production-scoped** plan/placement is refused (and a `render(plan)`-shaped entry point must refuse
   REAL scope).

**D. Reverse resolution.** A rendered coordinate must resolve back to its source coordinate under T10,
and it must **reject a mapping that contradicts the rendered output**
(`test_a1_reverse_resolution_rejects_mapping_contradicting_rendered_output`).

**E. Technical QC / attestation coupling (R-02.g.3 — the verifier subject model does NOT widen).**
- Technical QC keyed on the rendered artifact must require a verifier attestation whose subjects
  actually match: a mismatched subject (`test_a2`), a wrong-stream attestation (`test_a3`), and a
  fabricated attestation (`test_a4`) must all fail to produce a technical PASS. `QCReport` now enforces
  per-item admissibility (FR-14), and A.9 declares `render_artifact_ref` — use it.
- `test_a5_t10_exactness_requires_sample_and_zero_residual` — reuse FR-04's computed status
  (`MappingArtifact.computed_exactness`), never a caller-declared residual.
- `test_c3_real_plan_cannot_pin_a_synthetic_principal` — a REAL-scoped plan cannot pin a synthetic
  principal (FR-11's plan validation already enforces the principal/scope pairing; the chain must not
  bypass it).

**F. Full chain.** Execute source refinement → decision → plan → placement → render → mapping → reverse
mapping → verifier → technical QC → receipt, keep rendering strictly synthetic/non-production, and
create **no thirteenth schema** (R-02.g.2). Also author the 7 cases the RED lane recorded as
`BLOCKED_ON` now that their prerequisites exist.

**Ordering note:** `mapping.py`/`placement.py`/`qc.py`/`receipt.py` are now owned by closed FRs, so
FR-15 may extend them, but any change there must keep every closed FR's RED module green — the root
verifies that set on integration.

### FR-15 — LAST REMAINING CASE (1 of 13)

`test_a3_wrong_stream_attestation_cannot_support_a_technical_pass` is the only FR-15 failure left.
Its body requires ALL FOUR of:

```python
self.assertEqual(attestation["agreement"], "DISAGREE")                       # already true
self.assertFalse(attestation["observations"][0]["stream_identity_matches"])   # already true
self.assertFalse(may_consume_for_pass(record, attestation, source_content_digest=generated["sha256"]))  # already true
self.assertTrue(attestation_covers(attestation, record, generated["sha256"])) # <-- FAILS
```

where `record = dict(wrong, method_kind="deterministic", replay_availability="replayable")` and `wrong`
is the refinement built by `_ChainFixture.build(d, stream_index=7)`.

**Root cause:** `refine()` returns a **bare blocked dict** (`{"blocked": ...}`) for the stream-mismatch
case, so `subject_identity(wrong)` is `None` and cannot appear in the attestation's
`subject_assertion_refs`, so `attestation_covers` is False. The test's own comment states the intent:
*"The attestation does cover this subject/digest; it is agreement that fails."*

**Required change (FR-01's contract, so it needs care):** when `refine()` refuses a caller-declared
digest/stream against the named bytes, it must still return a **non-binding record that carries
`refinement_id`** (plus `blocked` and no `produced_by_gate3_refinement_attempt`), rather than a bare
`{"blocked": ...}`. `is_binding_eligible` must remain False for it, and the tail-refusal paths
(`TAIL_REQUIRES_MEASURED_CONTAINER`, `TAIL_NOT_BINDING_ELIGIBLE`) may keep their current shape — but note
`test_fr03_tail_state` asserts `record.get("blocked") == ...` on those, so the change must not remove the
`blocked` key from this path either.

**Must stay green:** all of `test_fr01_source_authority` (5 forgery cases + 1 positive control),
`test_fr03_tail_state`, `test_fr15_full_chain`'s other 12 cases, and `test_verify`/`test_receipt`.
Verify the whole closed-FR set after the change; if R01 asserts a bare blocked dict anywhere, re-shape
that assertion deliberately (it is a run-authored RED module, not legacy) rather than reverting.
