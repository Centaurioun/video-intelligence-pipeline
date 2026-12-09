# R221 Execution Control and Observer Remediation Receipt

## Task record

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Task: `VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION`
- Candidate campaign reservation: `vip07-r221-eg2-shared-retrieval-006`
- Reserved attempt: `attempt-006`
- Actual qualification authorization: `NOT_ISSUED`
- Actual model loads and inference during this remediation: `0`
- Attempt-005 disposition: `TERMINAL`

## Implemented

- Scalar-safe detached tensor serialization for full and per-row byte commitments.
- Video model-entry correspondence for expected per-video counts, exact ordered
  pixel rows and position IDs, explicit supported pixel dtype conversion and
  per-window attribution.
- Fail-closed receipt validation for missing, reordered, duplicate, ambiguous,
  incomplete or incompatible video-entry evidence.
- Failure receipts preserve partial processor and model-entry observation
  snapshots while keeping `internal_model_consumption=NOT_OBSERVED`.
- Direct-modality R221 campaign and mode-bound pre-call identity. The CLI
  propagates explicit mode through its supervised child. Model-free preflight
  returns before the weight factory and qualification runner. A preflight
  binding/release pair cannot be relabelled for actual qualification; a later
  actual run requires a separate actual-mode binding and independently issued
  actual-mode release. Historical attempt-005 is not an executable current
  identity.
- Processor tensors are cloned before the model call; entry comparison uses
  that detached snapshot, not mutable processor output references.
- Direct-modality-v2 refuses to load unless a model-entry observation sink is
  supplied; omission is rejected before model imports or construction.

## Verification

The following affected suites passed in the exact pinned V2 Python/Torch
runtime with the existing test-only site-packages path:

```text
tests/vip_fvs/unit/test_eg2_qualification.py
tests/vip_fvs/unit/test_eg2_candidate_identity.py
tests/vip_fvs/unit/test_eg2_runtime.py
tests/vip_fvs/integration/test_eg2_runtime_persistence.py
76 passed
```

Coverage includes the original scalar serialization failure, scalar and nested
tensor types, bfloat16, empty and noncontiguous tensors, mutation after entry,
pixel-row reorder refusal, correspondence order/duplication/completeness
refusals, permitted and invalid dtype conversion, and real subprocess CLI mode
propagation with fail-closed refusal of conflicting release mode. The initial
independent review found mutable processor-output aliases and a binding that
hardcoded preflight mode. The successor snapshots expected tensors before
`model.encode` and requires the CLI, binding and release modes to agree.
The follow-up review found that optional model-entry observation could bypass
video correspondence capture. The loader now rejects direct-modality-v2 before
imports or construction when the observation sink is absent. A further exact-
candidate review is required before Architect adjudication.

The final candidate-bound native preflight evidence is kept outside Git at:

`/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/attempt-006-preflight-result-<candidate-sha>.json`

The result binds its candidate commit/tree and records zero loads, zero
inference calls, zero index writes, and no qualification-runner invocation.
The reserved attempt-006 work root is not created by preflight. This receipt
does not represent actual-model qualification or release approval.

## Attempt-005 evidence references

- Failure receipt SHA-256:
  `45f4d046367ac72cdf889b77a641857fda2876f10a2605d7221e651073c5cb0a`
- R220 interception failure SHA-256:
  `df378f10f909ad681b607c765039dc099c9545d2eec5846276ae5c9a954109c3`
- R220 release supplement SHA-256:
  `402663f826a00d9acca8a7c5798a0b18ee735c4a8828b0bcbdd3cdc03ada982d`

Complete raw stdout/stderr was not preserved for attempt-005; no missing log
content was reconstructed.

## Candidate and remote disposition

The signed execution-branch commit, exact tree, changed paths, final workspace
verifier result, secret audit, and direct remote readback are reported to the
Principal Architect with the candidate-bound preflight result. Canonical main
is observed separately and is not modified.
