# Root Rulings R-02 — cross-FR interface and sequencing decisions

**Owner:** Gate-3 root controller (Root Epoch 1)
**Authority:** `SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4 (affected lists), §5 (test discipline),
§6 (dependency constraints), §7 (required orchestration mechanics); `SELECTED_CANDIDATE_EXECUTION_AUTHORIZATION.md` §2 (authorized writes).
**Status:** BINDING on all lanes of this run.

These rulings resolve concrete ambiguities raised by discovery lanes. They do not widen scope: every
file named below is already inside the owning FR's authorized affected list.

---

## R-02.a — FR-08 and FR-09 must be SERIALIZED, not concurrent

L06 independently observed that `scripts/run-gate3-suite.sh` and `src/gate3/receipt.py` are jointly
load-bearing for FR-08 and FR-09 (runner timing close at :26, phase C at :30, digest inventory at
:33, manifest build at :34–35; receipt resource load at :31 and the `RESOURCE_FAILURE` gate at :38).

The implementation plan's Task 9 lists FR-06/08/09 as "preferred concurrent writers when ownership
permits". Ownership **does not** permit FR-08 ∥ FR-09. Ruling:

| Lane | Exclusive ownership | May run concurrently with |
| --- | --- | --- |
| FR-06 | `src/gate3/verify.py`, `src/gate3/evidence.py` (verifier/attestation functions only), `scripts/verify-gate3.py` | FR-08 |
| FR-08 | `src/gate3/runmanifest.py`, `scripts/run-gate3-suite.sh` (manifest/inventory/staging hunks) | FR-06 |
| FR-09 | `src/gate3/lease.py`, `scripts/run-gate3-suite.sh` (timing/phase-C/lease hunks), `src/gate3/receipt.py` (resource-consistency hunk only) | nothing in this group |

**`scripts/run-gate3-suite.sh` is a single-writer, root-serialized artifact within P3.** FR-08 lands
first; FR-09 branches from the SHA that already contains FR-08's runner changes. Two writers must
never hold that file simultaneously.

`src/gate3/receipt.py` remains FR-07-owned overall. FR-09 may propose its resource-consistency hunk,
but the root performs the edit as part of FR-09 integration or FR-07 integration — not as a
concurrent third writer.

---

## R-02.b — FR-14 QC per-item admissibility interface

L09 proved that `QCReport.status` (`src/gate3/qc.py:13-21`) can reach `PASS` with one covered subject
and arbitrarily many unverified supports, and that the correct per-item predicate already exists but
is unwired: `gate3.evidence.may_consume_for_pass` (`src/gate3/evidence.py:19`) has **zero callers** in
`src/` or `scripts/`. The obstacle is that a `supporting_evidence_refs` entry is only a string, so QC
has no record to pass to the predicate.

**Ruling — additive, backwards-compatible QC interface:**

1. `QCReport` gains an optional mapping of consumed support records,
   `support_records: dict[str, dict] = field(default_factory=dict)`, keyed by the same refs used in
   `supporting_evidence_refs`. Existing positional/keyword construction stays valid.
2. `QCReport` gains an optional `source_content_digest: str | None = None`.
3. `QCReport.status` for `qc_scope == "technical"` must return `BLOCKED` unless **for every** ref in
   `supporting_evidence_refs`:
   - a record exists in `support_records`, **and**
   - `may_consume_for_pass(record, verifier_attestation, source_content_digest=<digest>)` is `True`.
   The digest passed is the explicit `source_content_digest` when supplied, otherwise the
   attestation's `named_input_digest`. An explicit digest that disagrees with the attestation's
   `named_input_digest` is itself a blocking condition.
4. The existing whole-report conditions (non-empty checks, all `result == "PASS"`, verifier-produced
   attestation, `agreement == "AGREE"`, `independent_of_producer is True`) are retained **unchanged**.
5. The existing set-intersection coverage test is **replaced** by the per-item rule — it is
   strictly weaker and must not survive as a fallback. `may_consume_for_pass` is called; it is not
   reimplemented inline.

**Why this shape.** It reuses the already-correct frozen predicate instead of inventing a weaker
local test; it keeps byte-binding layered correctly (FR-06/FR-07 bind `named_input_digest` to measured
bytes, FR-14 then requires per-item coverage and admissibility); and it is additive so FR-15's
technical-QC endpoint is not forced into a signature break.

**Explicit prohibition.** A writer must not satisfy the FR-14 RED by loosening
`may_consume_for_pass`, by treating a missing `support_records` entry as verified, or by keeping the
intersection test as a fallback path. Any such change is rejected at review.

**Schema dependency.** `schemas/gate3/qc_report.json` is FR-10-owned (`additionalProperties: false`).
FR-14's GREEN must not edit it. FR-10 adds the corresponding coverage when it runs as the trailing
schema-sync FR (R-02.d).

---

## R-02.c — FR-01 changes the `refine()` contract; its callers are part of FR-01's lane

L01 observed that `refine()` currently reads no container bytes on the non-tail path
(`src/gate3/refinement.py:36-63`), and that existing callers pass no `container_path`
(`tests/gate3/test_verify.py`, `tests/gate3/test_receipt.py`, `tests/gate3/test_m3_end_to_end.py`,
`scripts/make-gate3-receipt.py`).

If FR-01 makes named-byte binding mandatory, those callers must be updated in the same integrated
change, otherwise FR-01's own GREEN breaks the suite. Ruling:

- FR-01's lane owns `src/gate3/refinement.py` **and** the caller updates required by its own contract
  change. Caller updates are limited to supplying the byte-bound measurement artifact / container
  path — no assertion may be weakened.
- Because pre-existing `tests/gate3/test_*.py` modules are root-reserved (ledger D2), FR-01's lane
  raises each required caller change to the root with the exact intended edit; the root applies it
  during FR-01 integration. This preserves the D2 guarantee that no lane silently edits a shared
  legacy test.
- `schemas/gate3/refinement.json` is FR-10-owned. FR-01 must not edit it; it records the required
  schema delta for FR-10.

**Serialization.** FR-01 → FR-02 → FR-03 is strictly serial for production edits to
`src/gate3/refinement.py`; all three share that file and the refinement record shape. RED authoring
for all three proceeds in parallel in distinct `tests/gate3/test_frNN_*.py` modules.

---

## R-02.d — FR-10 is a TRAILING schema-sync FR, not a leading one

L06 and L09 both hit `additionalProperties: false` on schemas that must gain fields for FR-08's run
identity/digest/staging and FR-14's QC coverage. `run_manifest.json` and `qc_report.json` cannot be
extended before the shapes they describe are decided.

Contract §6 already states it: *"FR-10 must reflect repaired record shapes from FR-03/04/06/08/11/14."*
Ruling:

- FR-10's **RED** (Appendix A.13 conformance, see root probe R-01) is authored and integrated early.
- FR-10's **GREEN** is the trailing schema-sync step, sequenced **after** FR-03, FR-04, FR-06, FR-08,
  FR-11, FR-14 production changes are integrated, and before final FR-07 claimability closure.
- FR-10 must not "restore" required-key sets: the root measured all 12 schemas against A.13's
  `EXPECTED_REQUIRED` and found **0 missing and 0 extra keys, `additionalProperties: false` on all
  12, `gate3.*` titles on all 12** (root probe R-01.a). FR-10's real work is the record-shape sync,
  the FR-01/FR-02 co-ordination, and the one producer-signature defect recorded in R-01.b.
- The R-01.b `PreRevisionRecord` signature defect lives in `src/gate3/prerevision.py` (FR-11's file)
  but is asserted by FR-10's acceptance test. The **FR-11** writer fixes the signature; the **FR-10**
  writer adopts A.13 as its acceptance test and treats that case as GREEN-pending on FR-11.

---

## R-02.e — Candidate-B harvest path

L06 confirms `git diff 50fa5834 5a983d14 -- src/gate3 tests/gate3 schemas/gate3` is **empty**: B
contributes nothing under A's namespaces. B lives only under `src/gate3_challenger_b/**` and
`tests/gate3_challenger_b/**`.

Therefore B is harvested as **verbatim function-level primitives adapted into A's files**. Ruling:

- B's `persist_run_manifest` and `durable_artifact_paths` (`src/gate3_challenger_b/runmanifest.py`
  @ `5a983d14`) are **DIRECT** adoptions into `src/gate3/runmanifest.py`, with digest-recompute
  coverage added (DIRECT is granted as a primitive, not as trust).
- B's `measurement.py` `ctts` / edit-list / multi-timing-track fail-closed behaviour is **ADAPT** into
  A's `src/gate3/container.py` + `src/gate3/refinement.py`; B's narrow parser does **not** replace A's
  container module.
- B's `receipt.py` identity comparisons are **ADAPT** behind FR-06 attestation and FR-08 run binding.
- B's test matrices are **TEST_ONLY** inputs to our RED packets, never production authority.
- The `src/gate3_challenger_b/**` and `tests/gate3_challenger_b/**` paths are **forbidden** on the
  selected branch. Their presence fails integration.

---

## R-02.f — Per-FR schema ownership, additive-only schema deltas, no FR-10 global barrier

L05 and L09 independently hit the same structural problem: several FRs must extend a
`schemas/gate3/*.json` record shape whose `additionalProperties` is `false`, while a naive reading of
contract §6 ("FR-10 must reflect repaired record shapes from FR-03/04/06/08/11/14") would block every
producer behind one trailing FR. L05 states FR-06 and FR-10 are "mutually blocking" as written. That
is a scheduling deadlock and the root removes it here.

### R-02.f.1 — Each FR owns its own schema file's delta

`schemas/gate3/*.json` files are Gate-3 record schemas, **not** the canonical shared contract
(`docs/architecture/CANONICAL_CONTRACTS.md`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b`, which
FR-10's acceptance requires to be unchanged). Editing them is inside §2 of the execution
authorization. Ownership map — **one writer per schema file, ever**:

| Schema file | Owner FR | Notes |
| --- | --- | --- |
| `refinement.json` | FR-01/02/03 (serialized as one lane chain) | FR-03 tail-state fields |
| `mapping_artifact.json` | FR-04 | FR-15 declares its delta to FR-04's owner instead of editing |
| `ingress_candidate.json` | FR-05 | |
| `verifier_attestation.json` | FR-06 | |
| `run_manifest.json` | FR-08 | |
| `prerevision.json`, `editorial_decision.json`, `edit_plan_revision.json` | FR-11 | |
| `qc_report.json` | FR-14 | |
| `timeline_placement.json` | FR-13 | |
| `presentation_manifest.json`, `fixture_attestation.json` | FR-10 (trailing) | unchanged by any producer FR |

`src/gate3/schema_subset.py` is FR-10-owned and touched by no other lane.

### R-02.f.2 — Schema deltas are ADDITIVE and OPTIONAL only

The root ran the authoritative A.13 acceptance test (root probe R-01) and separately measured all 12
required-key sets. A.13's `test_required_key_sets_are_exact` asserts **set equality** against the
Appendix-A sets, and all 12 already match exactly. Therefore:

- A producer FR may add **new optional `properties`** to its owned schema file.
- A producer FR may **never** add a key to `required`, remove a key from `required`, or remove/rename
  an existing property. Doing so breaks A.13 and is rejected at review.
- Presence of the new fields is enforced at runtime by the FR's own predicate
  (the established pattern: `observations` is not in A.10's `required` set yet
  `gate3.evidence.is_verifier_produced` demands it be a non-empty list). FR-06's
  runtime/tool identity, agreement/residual/tolerance and contract-blob fields follow exactly this
  pattern.
- `additionalProperties: false` stays `false`; new fields are declared, not admitted generically.

### R-02.f.3 — FR-10's actual role

FR-10 is the **trailing reconciliation and conformance** FR, not a gate in front of production:

1. adopt Appendix A.13 as the Gate-3 schema acceptance test (RED authored early, see R-02.d);
2. own `src/gate3/schema_subset.py` and restore any keyword the normative conditionals require;
3. audit the union of every producer FR's additive delta for vocabulary/conditional correctness and
   for A.13 exactness, after those FRs are integrated;
4. fix the one producer-signature defect recorded in R-01.b via the FR-11 owner (R-02.d);
5. confirm the canonical shared-contract blob is unchanged.

No producer FR waits on FR-10. FR-07's final claimability closure and Task 16 verification do wait
on FR-10, per contract §6.

---

## R-02.g — FR-15 render attribution: three controller decisions

L10 asked three specific questions before any FR-15 write. Rulings:

### R-02.g.1 — The rendered artifact must be attributed by digest of its OWN output bytes

L10 observed `render_adapter.render_synthetic` (`src/gate3/render_adapter.py:3-6`) computes
`artifact_id`/`digest` from `sha256(b"G3RENDER\0" + sha256(source) + metadata)` — a hash of **inputs
plus metadata**, not of the emitted output bytes — so a tampered output file is still accepted
(L10 probe `probeH2.py`: claimed `5b84cb0c…` vs actual file `beeb6b97…`).

**Ruling: re-measure the output bytes.** The render adapter must return an attribution whose digest
is computed over the bytes actually written, and FR-15's GREEN must include a tamper-detection RED
(R9) proving a mutated output file is not accepted. A declared `production_eligible=False` literal is
also insufficient: production leakage must be a **checked admission condition**, not a self-declared
constant (L10 probe `probeD/F` accepted arbitrary non-fixture bytes).

### R-02.g.2 — No thirteenth schema file

The contract's FR-15 affected list says "related schemas" and "Modify corresponding schemas/tests",
not "create". Appendix A.13's normative `REQUIRED` tuple is exactly twelve schemas, and
`test_all_twelve_exist_parse_and_close_unknown_fields` is denominated on twelve.

**Ruling: FR-15 creates no new `schemas/gate3/*.json` file in Epoch 1.** The rendered-output
attribution is carried by the existing `mapping_artifact` record for hop
`timeline_to_rendered` (whose `parents` must link the consumed placement/refinement artifacts) plus
the render adapter's return record and the receipt's existing digest fields. If — and only if — the
FR-15 writer demonstrates with concrete evidence that no existing record can carry the required
attribution, it raises a stop condition to the root. Inventing a thirteenth normative schema is not
pre-authorized, and a new non-normative schema would create a second record authority path, which the
contract forbids.

### R-02.g.3 — The verifier subject model does NOT widen

L10 asked whether the verifier's subject model may widen from refinements to rendered artifacts so
technical QC can attest the render directly. **Ruling: no widening in Epoch 1.** Widening the
verification subject model is an architecture change, and the mission forbids reopening architecture
that higher authority has frozen. Specifically:

- The verifier's attested subjects remain refinement records (`src/gate3/verify.py`
  `build_verifier_attestation_from_re_derivation`).
- Technical QC for the rendered output is expressed through the refinement-shaped attestation plus
  the mapping artifact that connects the rendered hop back to the attested source subjects.
- FR-15 must therefore make the rendered artifact traceable: the `timeline_to_rendered` mapping
  artifact's `parents` chain must reach the attested refinement/placement artifacts, so a QC report
  keyed on the rendered artifact cannot be satisfied by an unrelated refinement.
- FR-14's R-02.b per-item admissibility rule blocks the "re-point `supporting_evidence_refs` at a
  refinement and still PASS" hole that L10 found, because each consumed support must now be a record
  that `may_consume_for_pass` accepts **and** that the attestation covers.
- If the FR-15 writer concludes that traceability cannot be achieved without widening the subject
  model, that is a **stop condition**, not a licence to widen. It must persist the blocker and stop.

---

## R-02.h — FR-11 `export_eligible` violates a frozen rule (highest-severity FR-11 finding)

L08 found that `src/gate3/plan.py:20-22` defines

```python
@property
def real_authority_eligible(self): return self.plan_scope=="REAL"
@property
def export_eligible(self): return self.real_authority_eligible
```

so a plan that is merely REAL-*scoped* — with no production-authorization record at all —
reports `export_eligible=True`. This directly violates the frozen rule in contract §2:

> "no production eligibility from synthetic or merely REAL-scoped structural records"

and FR-11's required result:

> "structural scope never implies production authorization"

**Ruling.** `export_eligible` must not be a function of `plan_scope` alone. It must additionally
require an explicit production-authorization record that does not exist in the current schema/API.
FR-11's GREEN must:

1. make `export_eligible` false for every plan that lacks an explicit authorization reference,
   including all `REAL`-scoped structural plans that have none;
2. keep `real_authority_eligible` distinct from `export_eligible` (a real human decision may make a
   plan real-authority-eligible without making it export-eligible);
3. add the corresponding additive-optional property to `edit_plan_revision.json` under R-02.f.2 —
   **optional**, never a new `required` key, since A.13 pins that schema's required set exactly;
4. carry a RED that fails today for the observed reason, whose assertion text is the frozen-rule
   violation, and a positive control proving a plan WITH the authorization record may become
   export-eligible.

`plan_scope == "SYNTHETIC_FIXTURE"` must remain non-export-eligible and non-production-eligible in all
cases. This ruling applies to every other FR-11/FR-13 plan path that reads `export_eligible`.
