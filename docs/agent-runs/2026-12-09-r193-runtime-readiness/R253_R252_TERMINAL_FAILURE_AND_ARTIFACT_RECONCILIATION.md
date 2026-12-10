# R253 — R252 Terminal Failure and Artifact Reconciliation

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`\
**Task:** `VIP07-R253-BOUNDED-QUALIFICATION-ARTIFACT-RECONCILIATION`\
**Disposition:** `WRONG_HISTORICAL_BINDING_SELECTED / MODEL_FREE_TECHNICAL_IDENTITY_VERIFIED / NEW_EXECUTION_AUTHORIZATION_HELD`

## 1. Scope and checkpoint

This receipt records the read-only R252-A05 diagnosis. The accepted execution candidate remains `e27625782e76bf95219ee888516557fefb8bfdfe`, tree `a164e03b5e24f5ea229d448b996efede87636a3e`, on `codex/vip07-r193-runtime-readiness-20261209`. No implementation or test-source file changed. The failed R252 reservation, grant, binding, command, and captured stderr remain preserved and unchanged.

R253 authorized only exact-artifact reconciliation, direct model-free invocation of `verify_qualified_technical_identity()`, and this document. No model, source video, frame derivative, contact sheet, audio, or model tensor was accessed. No inference, retry, reservation reset, grant reuse, trust activation, or new execution occurred.

## 2. Terminal R252 attempt

The one supervised attempt, `r251-attempt-001`, started at `2026-12-10T18:09:47.358993Z` and terminated `FAILED`, exit code `1`, elapsed `0.108832` seconds. The retained supervisor record reports first failure `PILOT_PRECALL_BINDING_FILE_DIGEST_MISMATCH` from `verify_qualified_technical_identity()`.

The failed R252 execution binding supplied `attempt-007-preflight-binding.json` as its `--qualification-binding` argument. The verifier compares that file's raw bytes with the actual qualification-binding file digest committed by the accepted R233 preflight. It failed before receipt reconciliation, workload-manifest reading, frame access, session creation, or model-loader entry. Model loads and encoded inputs were both reported as zero; retrieval remains `NOT_OBSERVED`. The early failure produced no result or child failure sidecar; the supervisor record retains the terminal status and captured stderr.

R252-A05 classifies the supervised attempt as terminal and the execution authorization as consumed. The original grant cannot be reused. No automatic retry, reservation reset, or replacement attempt is authorized by R252-A05.

## 3. Read-only artifact reconciliation

The accepted R233 preflight records these historical commitments:

| Artifact | R233 commitment | Reconciled result |
|---|---|---|
| Actual-mode R223 qualification-binding file | Raw SHA-256 `f7efb625637359158f4534b66032b9f4dfa27c91425efc905ca0918560bd3443`; canonical binding SHA-256 `a2aa601bfe5e82409fc6dae8f96027939f8b067a7cdab93aa1e719df052b5e7d` | Matched the unique corrected binding entry in the R223 evidence inventory. Its campaign is `vip07-r223-eg2-shared-retrieval-007`, attempt is `attempt-007`, and its operational scope is `SYNTHETIC_ONLY`. |
| Preflight-only R223 binding | Canonical binding SHA-256 `3f6ada2ca1dc349da3b8061f6ca707c2b0651576c2e623eb9dbdd6e678e9f2f0` | This is the binding R252 actually passed. Its raw file SHA-256 is `085371922ca83bc4bc98bb61925c4d8010a03fe8c168561a55d71a34bb7e361d`; it is not the actual-mode binding committed by R233. |
| Accepted R223 qualification receipt | Raw SHA-256 `54fbfecc4e7137d75bc45c2f69dfabd3584dab03fce3a328d886b23ddd8a1bb7`; canonical SHA-256 `32076766becc96861cbcfa542e8b0b586a3a889eb5b89ff163eff2c4dd68fcb0` | Both matched the R233 preflight and the receipt entry in the independently verified R223 evidence inventory. |
| R223 evidence inventory | SHA-256 `e6dcaf4ba38bbbf8cba341f439e776f6947629a78d1add33f6984db9413e27ba` | Matched the R233 commitment; the inventory contains 31 entries and identifies the corrected actual-mode binding and accepted qualification receipt. |

The R252 argument and corrected R223 binding share the same historical campaign and attempt identifiers, but they are different artifacts and have different canonical digests. The failure was therefore **wrong historical binding selected**, not a reserialization of the correct binding. The corrected binding is present at the exact location identified by the verified inventory; neither artifact corruption nor unavailability was observed.

## 4. Full model-free verifier result

The existing `verify_qualified_technical_identity()` was invoked directly with the R252-bound R233 preflight and receipt paths and the corrected R223 actual-mode qualification-binding artifact identified above. It returned a sealed `VerifiedEG2TechnicalIdentity` successfully.

The verifier matched the R233 preflight raw binding digest, canonical binding digest, R223 receipt raw and canonical digests, technical model/runtime identity claims, prompt identity, and POINT / VIDEO_WINDOW profile fingerprints. Returned profile dimension was `768`. This function reconciles historical technical identity; it does not load model weights or access media.

```text
R252_ATTEMPT_001 = FAILED / TERMINAL
FIRST_FAILURE = PILOT_PRECALL_BINDING_FILE_DIGEST_MISMATCH
ROOT_CAUSE = WRONG_HISTORICAL_BINDING_SELECTED
R223_EVIDENCE_INVENTORY = MATCHED
R223_RECEIPT_RAW_AND_CANONICAL_DIGESTS = MATCHED
R223_ACTUAL_BINDING_RAW_AND_CANONICAL_DIGESTS = MATCHED
VERIFY_QUALIFIED_TECHNICAL_IDENTITY = PASS (MODEL_FREE)
MODEL_LOADS = 0_REPORTED
ENCODED_INPUTS = 0_REPORTED
MEDIA_ACCESS = NONE
RETRIEVAL_RESULT = NOT_OBSERVED
R252_GRANT_REUSE_OR_RETRY = PROHIBITED
```

## 5. Root cause and minimum proposed correction

The verifier correctly failed closed on a raw-file mismatch. The preventable omission was in pre-execution reconciliation: the frozen R252 command bound the preflight-only R223 binding rather than the corrected actual-mode qualification binding already identified by the accepted R233/R223 commitments. The full model-free verifier was not run with the accepted historical artifacts before the one-shot reservation was consumed.

For any future, separately authorized attempt, the minimum correction is to bind the corrected actual-mode qualification-binding artifact identified by the R223 inventory, then recompute the affected command, configuration, binding, and grant commitments. Before creating a new reservation, run the full model-free technical identity verifier with the exact corrected artifact paths and require success. Use a new unique attempt ID, dedicated unused namespace, and newly issued grant with a separately pinned digest. The already consumed R252 authorization does not permit that attempt; no new attempt or grant is issued by this receipt.

The corrected historical artifact is technical qualification evidence with `operational_scope=SYNTHETIC_ONLY`; it does not itself grant source rights, operational trust, admission, production use, or any additional model execution.
