# Root N — Lane D Adjudication and Design Ruling

Status: **OWNER-ACCEPTED DESIGN RULING; IMPLEMENTATION NOT AUTHORIZED**

Scope: Root N Gate-3 A-prime receipt caller convergence only.

This record is additive. It preserves the original Lane D review and prior Root-N design discussion; it does not rewrite historical review artifacts, authorize Root-N implementation, authorize protected/real-media work, or promote any Gate.

## 1. Trigger

Independent Root-N reviewer Lane D returned:

`LANE_D_VERDICT=NEEDS_DESIGN_REVISION`

The disputed point was not the Root-K-owned VIP-FVS coordinator repair. Lane D verified that coordinator convergence requires exactly one additional keyword argument at the existing receipt call:

```python
authoritative_subject_record=authoritative
```

The disputed point was whether `src/gate3/functional_prototype.py` should also be wired to an authoritative refinement record during Root N.

## 2. Six-cycle adjudication

### Cycle 1 — VERIFY / SURVEY

Repository evidence establishes two different receipt-caller roles:

1. `src/vip_fvs/coordinator.py` is the claimability-capable synthetic integration consumer. Root M intentionally left the K-owned caller unwired so Root N can supply the already-held authoritative refinement.
2. `src/gate3/functional_prototype.py` is a synthetic/local functional harness. Its exit gate requires receipt completion, verifier/QC health, and other chain checks; it does not require `m3_would_be_claimable == True`.

The functional-prototype audit records a deliberate two-artifact separation: the inline chain-scoped harness receipt may remain blocked on suite-completeness while a separately produced authoritative receipt can be claimable.

### Cycle 2 — MAP / PARTITION

The two callers therefore have different semantics:

- **VIP-FVS coordinator:** claimability-capable consumer; Root N must bind the exact authoritative subject record it already owns.
- **Gate-3 functional prototype:** diagnostic chain harness; Root N does not need to make its inline receipt claimability-capable.

Shared use of `build_receipt()` does not imply identical authority semantics.

### Cycle 3 — THREAT / RISK

Passing `authoritative_subject_record` into the functional prototype would remove one fail-closed authority gate from a harness whose production suite-completeness contract intentionally rejects its `harness-local:*` execution records.

That change is not required to close any current Root-N failure. It would nevertheless widen the harness's latent semantic capability: a later independent change to suite-completeness could move the harness closer to `m3_would_be_claimable=True` without a separately reviewed claimability design.

Root N must not create that latent expansion merely because the matching refinement record is locally available.

### Cycle 4 — DESIGN / COUNTEREXAMPLE

Three alternatives were considered:

**A. Keep the functional prototype diagnostic-only.**  
Do not pass `authoritative_subject_record` in Root N. Preserve the deliberate authority blocker. Repair only the coordinator. This is the selected design.

**B. Wire the record but add a new diagnostic-only flag.**  
Rejected. This creates a new receipt API/contract solely to recreate a boundary already provided by omission of authority.

**C. Make the functional prototype claimability-capable.**  
Rejected for Root N. This is a separate architecture change affecting suite-completeness, harness semantics, receipt lifecycle, tests, and authority scope.

### Cycle 5 — REFINE / RE-ATTACK

Counterargument: the functional prototype already holds a valid refinement record, so omitting it looks incomplete.

Ruling: evidence availability is not authority consumption. The project's fail-closed authority model permits a diagnostic caller to possess measured evidence without consuming it as claimability authority. The harness's current success criteria support that separation.

Counterargument: leaving the caller unwired is an accidental compatibility omission.

Ruling: after this adjudication it is no longer accidental. Root N will explicitly document and test the omission as a deliberate diagnostic-only boundary.

### Cycle 6 — PROVE / HANDOFF

Root N implementation proof must distinguish the callers:

1. After M enters the integrated pre-repair union, observe the exact three frozen CFR VIP-FVS integration failures with the documented `SUBJECT_AUTHORITY_NOT_BOUND` causal path.
2. In `src/vip_fvs/coordinator.py`, add only:
   ```python
   authoritative_subject_record=authoritative
   ```
   while preserving `subject_ref=authoritative["refinement_id"]`, strict default authority behavior, and all A-prime negative controls.
3. Prove those exact three CFR nodes become GREEN for the intended cause.
4. Do **not** add `authoritative_subject_record` to `src/gate3/functional_prototype.py` in this Root-N epoch.
5. Add/retain explicit diagnostic-only locks showing the functional-prototype receipt remains nonclaimable and names the missing subject-authority boundary rather than silently gaining claimability.
6. Preserve all existing A-prime validation in `src/gate3/receipt.py`, evidence/refinement/QC code, and source-native PTS/timebase authority.

## 3. Future claimability mapping

If a later, separately owner-approved architecture epoch intentionally makes `functional_prototype.py` claimability-capable, the authoritative record must follow the actual receipt subject:

- CFR path: `subject_ref = rec["refinement_id"]` pairs only with `authoritative_subject_record=rec`.
- VFR receipt-axis path: `subject_ref = crec["refinement_id"]` pairs only with `authoritative_subject_record=crec`.

Cross-pairing `rec` and `crec` is invalid and must fail closed.

This future mapping is a constraint on any later design; it is **not** Root-N implementation authorization.

## 4. Normative Root-N ruling

```text
ROOT_N_D_RESOLUTION = ACCEPTED

VIP_FVS_COORDINATOR:
  CLAIMABILITY_CAPABLE = YES
  ROOT_N_CHANGE = authoritative_subject_record=authoritative
  NEW_RESOLVER = NO

GATE3_FUNCTIONAL_PROTOTYPE:
  ROOT_N_DISPOSITION = DIAGNOSTIC_ONLY_NONCLAIMABLE
  ROOT_N_AUTHORITY_WIRING = PROHIBITED
  FUTURE_CLAIMABILITY_REQUIRES_SEPARATE_ARCHITECTURE_APPROVAL = YES
  FUTURE_CFR_MAPPING = rec
  FUTURE_VFR_RECEIPT_AXIS_MAPPING = crec

A_PRIME_SEMANTICS:
  WEAKENING = PROHIBITED
  ADVISORY_BYPASS = PROHIBITED
  NOMINAL_FPS_EQUIVALENCE = PROHIBITED
  EVIDENCE_TAXONOMY_CHANGE = PROHIBITED
```

## 5. Scope and authority

This ruling resolves the Lane D design objection only.

It does **not** authorize:

- Root-N code implementation;
- creation or mutation of the Root-N execution branch;
- admin authority projection;
- I/J/K/L/M integration;
- provider/model/network activity;
- protected or archive media;
- production export;
- Gate promotion;
- canonical-main mutation;
- Root-O work.

The ruling must be incorporated into the forthcoming Root-N written specification and implementation plan before any DeepSeek execution prompt is authorized.
