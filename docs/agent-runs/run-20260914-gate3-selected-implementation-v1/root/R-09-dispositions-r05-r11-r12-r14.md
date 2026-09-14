# Root Ruling R-09 — dispositions for R05, R11, R12, R14 (schema-free resolutions)

**Owner:** Gate-3 root controller (Root Epoch 1)
**Status:** BINDING on W1, W3, W4, W9, W10, W11, W14 and the root.
**Principle applied throughout:** where a lane's need can be satisfied by an **existing**
Appendix-A-declared property or by a **runtime** rule, the root prefers that over any schema change.
This keeps A.13's exact-required-set and closed-token checks green and honours R-03.2.

---

## R-09.a — FR-14 (R14): A.9 does NOT declare the new fields; keep them out of `to_record()`

R14's flag is **confirmed**: the root read Appendix A.9 (plan lines 8026-8052). Its `properties` are
exactly `report_id`, `artifact_id`, `qc_scope`, `edit_qc_status`, `checks`, `supporting_evidence_refs`,
`verifier_attestation_ref`, `render_artifact_ref`. Neither `support_records` nor
`source_content_digest` is declared, and `additionalProperties` is `false`.

**Ruling:** R-02.b is amended so that `support_records` and `source_content_digest` are
**constructor inputs consumed only for `status` derivation** and are **never emitted by
`to_record()`**. `to_record()` continues to emit exactly the A.9-admissible fields. Consequences:

- no schema change is needed for FR-14, so W1/W14 touch nothing for it;
- R14's interface RED (`'support_records' not found in {...}`) is satisfied by the dataclass field
  existing — it does not require the field to be persisted;
- the durable evidence remains the attestation plus `supporting_evidence_refs`, which is what A.9 and
  FR-14 actually require; the per-item admissibility is a *verdict* rule, not a record shape.

Note for W1 and W13: A.9 **already declares `render_artifact_ref`**, which is the sanctioned hook for
FR-15's technical-QC reference. W13 must use it rather than adding a field.

---

## R-09.b — FR-12 (R12): absent coordinate metadata defaults to one legacy comparable space

R12 flagged that the root-reserved `tests/gate3/test_relations.py` supplies records with **no**
coordinate metadata and expects `OVERLAP`; R12's unconditional proof requirement would break it.

**Ruling:** both must hold, and they are distinguishable:

- records that declare **no** coordinate metadata are treated as belonging to a **single legacy
  comparable space** (metadata absent ⇒ no *incompatibility* is asserted), so
  `tests/gate3/test_relations.py` stays green unchanged;
- records that **do** declare coordinate metadata and are **incompatible** (different
  `source_revision_id`, different `stream_index`, different `time_domain`, or different time base)
  must **not** become `DUPLICATE`/`OVERLAP` Match relations without a validated mapping. This is
  exactly R12's RED surface and FR-12's contract clause: *"numerically equal incompatible-domain
  intervals cannot become Match relations without proof."*

R12's `INTERFACE_ASSUMED` is **endorsed**: `determine_relations(records, mappings=None)`; each
relation record gains `coordinate_space` (a non-empty space string, or a mapping dict carrying a
non-empty `mapping_artifact_ref`); a cross-space relation is licensed only by a mapping artifact whose
`reconstruction` is false, whose `residual` is not `None`, and whose `validated_sample` is non-empty;
non-comparability is reported as `"NO_DETERMINATION"`. W9 consumes Appendix A.8's
`from_domain`/`to_domain` as the coordinate-space surface (R-06.c.4). `relations.py` still needs **no**
schema file.

---

## R-09.c — FR-11 (R11): `policy_decision_ref` is the authorization surface

R11 probed three candidate authorization inputs. **Ruling:** the production-authorization surface is
the **already-declared** optional `policy_decision_ref` on the plan revision (Appendix A.6). W4 must
implement R-02.h as:

```
export_eligible  is True  iff  plan_scope == "REAL"
                          and  policy_decision_ref is present, non-empty,
                          and  resolves to a non-fixture authorization decision
```

`real_authority_eligible` stays a **separate** property (a real human decision may make a plan
real-authority-eligible without making it export-eligible). `plan_scope == "SYNTHETIC_FIXTURE"` is
never export-eligible. R11's control probes already accept any of the three spellings, so no schema
change is required; if W4 finds A.6 does **not** declare `policy_decision_ref`, it raises a gap to the
root instead of adding a property.

R11's other two assumed interfaces are **endorsed**:

- `supersedes` must equal a known prior revision digest (for `new_revision`, `prev.digest`), and the
  computed digest must **cover** `supersedes` so two different chains differ;
- `decided_on_revision` must name an existing revision.

---

## R-09.d — FR-05 (R05): interface names confirmed; rank/score assigned as a bounded W3 sub-task

1. **Interface names: CONFIRMED** exactly as R05 encoded them, matching R-04.d:
   `observation_group_key(producer_kind, invocation_ref, config_digest, input_digests, *, stage_idempotency_key=None) -> str`
   and `validate_candidate(raw, *, stage_idempotency_key=None) -> dict`. The identity is **not**
   persisted into the A.1 record.

2. **`invocation_ref` type guard: confirmed RED.** W3 must reject a non-string `invocation_ref`
   deterministically instead of letting the `join` raise `TypeError`.

3. **rank/score unreachability: ASSIGNED to W3 as a bounded sub-task.** R05 correctly declined to
   widen FR-05's literal acceptance clause on its own. The root rules it **in scope**, because
   Appendix A.1 declares `invocation_provenance.properties.rank` and `.score` (plan lines 7830-7831)
   as optional members of an `additionalProperties:false` object, while
   `src/gate3/ingress.py:20` `INVOCATION_PROVENANCE_SHAPE` is compared with **exact set equality** in
   `_valid_provenance`. Therefore an A.1-conformant candidate carrying `rank`/`score` is currently
   **rejected as `INVOCATION_PROVENANCE_INVALID`**, and design §6's rank/score demotion is
   unreachable. That is a genuine conformance defect inside FR-05's own file and inside its required
   result *"preserve A's canonical ingress model"*.

   **Required W3 behaviour:** `_valid_provenance` requires the four mandatory members
   (`method_kind`, `tool`, `derivation`, `config_digest`) and **admits** the optional `rank`/`score`;
   `_recorded_provenance` carries `rank`/`score` through so the A.1 record can express the demotion.

   **TDD requirement:** W3 first authors a **new, file-disjoint** RED module
   `tests/gate3/test_fr05_invocation_provenance.py`, observes it failing for the exact reason above,
   records the observed failure, and only then implements. A sub-task without an observed RED is not
   acceptable.

4. `scripts/run-gate3-suite.sh:34`'s hard-coded `attempt_id`/`idempotency_key` remain **FR-08's**
   (W6) to derive; W3 defines the input contract only.

---

## R-09.e — Non-claims

No authority added. Every rule derives from the frozen Appendix A.1/A.6/A.9/A.13 bodies, the
contract's FR-05/FR-11/FR-12/FR-14 acceptance clauses, and frozen invariants T1/T2. No T1–T11
semantics change; no canonical contract touched; no schema change is authorized by this ruling.
