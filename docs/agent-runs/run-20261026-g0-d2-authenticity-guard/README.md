# Gate-0 D-2 owner-declaration authenticity fail-closed correction (2026-10-26)

## Baseline, issue and authority

Baseline `main@0c9e0ea2eb9399bda256d6372698dc2bf3c13d77` after PR #209. Its D-2 report correctly said `authenticity=DECLARED_NOT_AUTHENTICATED`, `owner_approval_claimed=false` and `execution_authorized=false`. However, a caller-authored `attester_kind=OWNER_SIGNED` string yielded seven per-field `VERIFIED` statuses whenever text-only validators passed. This violates the governing `docs/gate0/D2_OWNER_INPUT_INTAKE_CHECKLIST_2026-10-25.md` Part C invariant: **VERIFIED only with authentic evidence and a passing deterministic validator**. Text cannot authenticate its own purported signatory. No trusted attestation verifier exists on this D-2 source-only path.

## Conservative correction

- New RED test commit `8fdc6f248a42d8c516f18fefc33ef606bc4428c5` asserts an otherwise well-formed, claimed `OWNER_SIGNED` package still has `0 VERIFIED / 7 PENDING / 21 BLOCKED / 2 NOT_OBSERVED` and an explicit `DECLARED_EVIDENCE_NOT_AUTHENTICATED` reason.
- Following implementation commit `17c56d4b72368d49d0e06aa2a256d3f8afca0ada`: `src/gate0/d2_intake.py` leaves synthetic and untrusted Owner-declared rows at `PENDING`. The deterministic validator still reports `VALID` and preserves digests, attribution and all 30 stable IDs. It does **not** add an attestation verifier, execution mode, real source capability or frozen-contract field.
- Historical PR #209 `.orchestration/goal-d2-intake-20261025/evidence/synthetic-declared-report.json` remains a preserved **pre-correction artifact**, not an applicable current acceptance report: it contained seven `VERIFIED` rows only because of the now-remediated self-attestation bug. Do not cite it as current D-2 acceptance evidence; regenerate read-only examples with the current module when needed. The *real* Owner-input count remains zero authenticated fields.
- `attestation_state` remains metadata about the input claim, **not** a sixth canonical assertion evidence class. `NOT_OBSERVED` remains an availability marker only.
- No real media, host probing, model execution, network/provider call, production operation, Gate promotion or destructive repository action authorized or attempted.

## Verification obligation

Run `tests/gate0/unit/test_verify_gate0_d2_inputs.py` RED before/at the change and GREEN after; run the complete `tests/gate0` matrix on Linux Python 3.11/3.14 in CI, plus existing D-1/smoke/Gate-2 workflows. Historical RED and generated sample receipts are preserved by Git history. Only claim integrated completion after the final SHA and CI have been independently checked.

## Residual (not silently discharged)

A genuinely accepted `VERIFIED` state requires a **separately governed, independently authenticated Owner-input artifact/attestation trust root**, with a bounded implementation and its own tests. This PR deliberately does not define or open that trust root. D-2 completeness and D-3 execution remain blocked/pending, as before.
