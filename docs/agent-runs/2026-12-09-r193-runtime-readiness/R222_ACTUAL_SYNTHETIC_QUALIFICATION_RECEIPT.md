# R222 Actual Synthetic EG2 Qualification Receipt

## Task and disposition

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Task / campaign / attempt: `VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION` / `vip07-r221-eg2-shared-retrieval-006` / `attempt-006`
- Architect release: R222, `ATTEMPT_006_ACTUAL_SYNTHETIC_QUALIFICATION_AUTHORIZED`
- Result: `BLOCKED_R222_ACTUAL_SYNTHETIC_QUALIFICATION`
- Invocation / model loads: one / one; no retry
- Exit / terminal reason: 1 / `REAL_EG2_QUALIFICATION_INCOMPLETE`
- Qualification receipt: not produced; incomplete predicate: `NOT_OBSERVED`

## Candidate, authorization, and evidence

- Candidate commit/tree: `6b33d1113f3235027d96a1ee720196fa7691f2a3` / `6a8942ebdbfdff4d313095e8a0223d7dd32be465`.
- Actual binding canonical digest: `0658e9a9eb97d18a3f7586f75adf1c1138275b9f42825c774744f6c8bef9c934`.
- Actual binding file / release / R222 authority file SHA-256: `9d4c4aa2c107a87c853190979f1c191c42502c772e5de877d595da80c5d817c8` / `f7b83fe04762972e01bdada932e72bc90bf6fcc2d7a7b5cca37012dbdd13577d` / `5f97e9e0b060a411b46c5b9ff6fcddda6db8e4e6b907e760cf1be56232478607`.
- Failure receipt SHA-256: `afa0ea2a386d9aff501ea49b57fcaedeef58860fdc464f397f06aa7b46989d61`.
- Complete stderr SHA-256: `819188f4c3cd8ed4ceca5c089b111af6645f9954c6c51e97ad0fd9e5d947604a`; stdout is empty, SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`.
- Full portable commitment and attempt artifact manifest: `R222_ACTUAL_SYNTHETIC_QUALIFICATION_RECEIPT.json`.

## Outcome

Five input units were accounted; all six ceilings were respected (max sampled elapsed 6.026912583 seconds; RSS 1,249,755,136 bytes; MPS driver 2,685,714,432 bytes; temp 184,067 bytes). Video entry correspondence was recorded with four expected retained frames and matching ordered pixel-row/position-id commitments. Partial provisional synthetic POINT and VIDEO_WINDOW artifacts exist and remain preserved. Exact lookup values, final predicate, final qualification, compatibility-refusal evidence, and model consumption are `NOT_OBSERVED`. Real ballet relevance is `NOT_OBSERVED`.

Exact-candidate independent native review: thread `01a25cef-383b-7681-bd93-035efe491ab0`, PASS / no findings. No production source changes, canonical-main change, provider, archive media, or retry occurred.

## Evidence locations

Attempt evidence and immutable authorization material are under `/Users/yusuf/VIP-Workspace/evidence/vip07_r221_shared_retrieval/`. This receipt and the companion report/JSON are documentation-only additions to the execution branch. See the report for interpretation, boundaries and requested Architect disposition.
