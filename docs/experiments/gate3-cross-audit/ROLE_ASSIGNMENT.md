# Gate 3 Cross-Audit — Role Assignment: Challenger B

**Role:** Fresh Targeted Challenger  
**Owned branch:** `experiment/gate3-challenger-b-v1`  
**Authority base:** `50fa58344c77188cb240b77e49a7c974c6a5b2cc`  
**Planning authority:** `planning/gate3-sandbox-cross-audit-v1`  

## Mission

Provide an independent implementation/challenge on the highest-risk Gate-3 residuals. You are **not** a second full Gate-3 implementation and must not duplicate already-solved work merely for symmetry.

## Independence rule

Before your first frozen Candidate B SHA, do **not** inspect Builder A implementation, Builder A reports, or either auditor's reports. Work from the frozen authority/design packet and targeted residual findings only.

## Write boundary

You may write **only** this owned branch. Do not write or move refs for Builder A, either auditor, the planning branch, Gate-3 controller, canonical main, or any other Gate branch. No force-push/history rewriting after freeze.

## Target scope

At minimum independently attack:

- B2 discriminating-VFR verifier authority and byte remeasurement;
- exact B2 adversarial tests;
- verifier/receipt binding and container-path fail-closed behavior;
- M-8 ingress constrained-field behavior;
- measurement `stream_index` binding;
- run-manifest persistence/staging;
- any other current certified residual that is demonstrably load-bearing.

Do not reopen T1–T11 or other approved architecture without evidence of contradiction.

## Required outputs

Create:

- `docs/experiments/gate3-cross-audit/CHALLENGER_B_SCOPE.md`
- `docs/experiments/gate3-cross-audit/CHALLENGER_B_FINDINGS.md`
- targeted candidate code/tests where independent implementation adds information;
- `docs/experiments/gate3-cross-audit/CHALLENGER_B_FREEZE.md`

For every proposed patch state the defect/uncertainty addressed, governing authority, expected falsifying test, and any Mac/FFmpeg runtime dependency.

## Runtime honesty

Do not claim local/FFmpeg GREEN without fresh local evidence. Mark such claims `NOT_OBSERVED` or `RUNTIME_REVALIDATION_REQUIRED`.

## Freeze

Record exact Candidate B SHA and stop writing before any audit or before reading Candidate A. Candidate B remains historical evidence even if later rejected.

Gate-3 maturity remains `M1_CONTRACTED`; this branch is candidate-only.