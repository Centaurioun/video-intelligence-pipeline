# Gate-3 Test Instructions

Scope: `tests/gate3/**`.

Read repository root `AGENTS.md` and `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`.

- TDD is mandatory for every behavior-changing repair.
- A repair RED test must be run on the pre-fix candidate and fail for the intended authority-derived reason.
- Do not weaken, delete, skip, xfail, loosen, or rewrite a test merely to make Candidate A pass.
- Preserve the exact historical B2 wrong-byte-with-real-wrong-digests regression as normative.
- Candidate-B B2 and M-8 contributions classified TEST_ONLY are supplementary; they do not create a second authority path.
- Include malformed scalar/container and adversarial authority cases required by the repair contract.
- Keep synthetic fixtures deterministic and local. Do not use the protected archive or external providers.
- Record exact commands, SHA, expected outcome and observed outcome in the lane memo.
- Unexpected failures trigger systematic debugging; do not patch by guessing.

## Gate-3 Evidence-Origin Authority Protocol (Gen-3)

Run: `run-20260915-gate3-authority-protocol-v1`.
Design spec: `docs/superpowers/specs/2026-09-15-gate3-evidence-origin-authority-protocol-design.md`.
Implementation plan: `docs/superpowers/plans/2026-09-15-gate3-evidence-origin-authority-protocol-implementation.md`.

**One shared Gate-3-local admission protocol** (`src/gate3/authority.py`) derives authority for a
consuming context through five obligations. Domain artifact types stay distinct; there is no
universal record, no stored authority flag, and no sixth evidence class. Authority is always
*derived by the consumer*; missing/unresolved/mismatched provenance fails closed.

### New test modules and their purpose

| Module | Purpose |
| --- | --- |
| `test_authority_protocol.py` | Protocol substrate: typed origins, reason vocabulary, canonical JSON. |
| `test_authority_traversal.py` | Bounded origin traversal (depth 2), cycle refusal, totality. |
| `test_authority_evidence_identity.py` | `evidence_digest` canonical projections and recomputation. |
| `test_gen3_measured_authority.py` | MEASURED admission emits/composes `evidence_digest`. |
| `test_gen3_measured_authority_preserved.py` | FR-01 preserved-gain lock; fails if `is_binding_eligible` is swapped for `is_structurally_eligible`. |
| `test_gen3_t8_both_domains.py` | T8 reorder evidence enforced in BOTH binding domains (R-6). |
| `test_gen3_matched_authority.py` | MATCHED requires subject AND match-artifact origins (R-9). |
| `test_gen3_mapping_authority.py` | FR-12 requires an attributable mapping artifact plus recomputed T10 (R-P18: re-derivable identity only). |
| `test_gen3_verifier_evidence.py` | Verifier observations name the evidence they verified. |
| `test_gen3_qc_laundering.py` | FR-14 closed, per-item, per-evidence admission; real-fixture QC chain. |
| `test_gen3_export_authority.py` | `export_plan_structurally_valid` vs authority-bearing `export_eligible`. |
| `test_gen3_plan_pinning.py` | Authority pins bind `(refinement_id, evidence_digest)` (Spec §16). |
| `test_gen3_attack_origins.py` | Permanent negatives N1,N3,N4,N9-N12,N49,N50. |
| `test_gen3_attack_identity.py` | Permanent negatives N13-N19 (same-ID / different-evidence). |
| `test_gen3_attack_temporal.py` | Permanent negatives N20-N26 (T8 both domains, temporal bounds). |
| `test_gen3_attack_qc.py` | Permanent negatives N27-N33 (QC laundering and coercion). |
| `test_gen3_attack_run.py` | Permanent negatives N34-N44 (run evidence, receipt derivation, typed identity). |
| `test_gen3_run_evidence.py` | Attempt-bound per-module execution collection; aggregates derived. |
| `test_gen3_receipt_derivation.py` | Receipt completeness/success derived from persisted module records. |
| `test_gen3_cli_identity.py` | The shipped CLI consumes the runner's persisted attempt identity. |
| `test_gen3_full_chain.py` | Honest synthetic end-to-end chain through the protocol. |
| `test_gen3_historical_compat.py` | Historical Gen-1/Gen-2 records stay readable but confer no authority. |
| `protocol_fixtures.py` | Single-writer shared honest-chain construction helpers (built through `refine`, never hand-built). |

### Re-shaping authority (binding)

A frozen control that encodes **superseded under-specification** is **re-shaped** or converted into
an explicit documented **negative control** under owner authority. It is **never** deleted, weakened,
`skip`ped, or marked `expectedFailure` to hide a defect.

Re-shaping rulings applied in this epoch (each recorded in the run ledger with its rationale):
owner ruling **R-6** (T8 applies in both binding domains), **R-9** (a relabelled byte-bound MEASURED
record is not authoritative MATCHED evidence), the final **export naming ruling** (B55:
`export_plan_structurally_valid` is structural only; `export_eligible` is actual production/export
authority and is gated on the §20.4 `principal_authority_evidence` capability boundary), and
**R-P18** (a mapping artifact's declared digest must be a re-derivable identity of that artifact).

### Non-vacuous evidence (mandatory)

Every regression must identify the production behaviour whose change would make it fail, execute
real production behaviour, fail for the intended reason during RED, and pass only after the intended
GREEN. Return-before-assertion controls, always-passing guards, vacuous mocks, and `xfail` used to
conceal a required behaviour are forbidden. Where a refusal is deterministic, assert the **specific**
reason token or refusal path rather than a bare falsiness.
