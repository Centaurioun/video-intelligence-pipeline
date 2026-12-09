# R222 — Actual Synthetic EG2 Qualification Report

## Disposition

`BLOCKED_R222_ACTUAL_SYNTHETIC_QUALIFICATION`

The one R222-authorized actual-mode CLI invocation loaded the pinned local model, processed five input units, then exited 1 while building the final qualification receipt with `ValueError: REAL_EG2_QUALIFICATION_INCOMPLETE` at `src/vip_fvs/eg2_runtime.py:581`. The immutable failure receipt marks the attempt terminal. R222 authorized one model load and one invocation; no retry or further model call was made.

## Binding execution identity

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`.
- Task: `VIP07-R221-OBSERVER-AND-EXECUTION-CONTROL-REMEDIATION`.
- Architect disposition: R222, `ATTEMPT_006_ACTUAL_SYNTHETIC_QUALIFICATION_AUTHORIZED`.
- Campaign / attempt: `vip07-r221-eg2-shared-retrieval-006` / `attempt-006`.
- Repository: `Centaurioun/video-intelligence-pipeline`.
- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`.
- Branch / candidate commit / tree: `codex/vip07-r193-runtime-readiness-20261209` / `6b33d1113f3235027d96a1ee720196fa7691f2a3` / `6a8942ebdbfdff4d313095e8a0223d7dd32be465`.
- Model: pinned local `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`, weights SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`.
- Runtime: V2 CPython 3.13.18, macOS arm64, local MPS, configured bfloat16; lock SHA-256 `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- Operational scope: `SYNTHETIC_ONLY`; isolated synthetic POINT and VIDEO_WINDOW indexes/retrieval. No archive media, provider, network inference, production operation, or Gate promotion.

## Authorization and invocation

R222 accepted the R221 model-free preflight and its commitments. The preflight binding canonical SHA-256 is `44d39cee224084f8c92186e87811ca0547f4f0447b54b9067b985736c5c4e8bd`; its immutable file SHA-256 is `7adfc94e21d2a55605d65529d876b172f6a195a65c456ca6f55f55847a56cda1`. The preflight result SHA-256 is `eb5454d1fc796ab112f47dc7dc50f2cb0d529005cb77f6f88ebfbb4b858d8db7` and recorded zero model loads, inference calls and index writes.

A separate actual-mode binding and release, plus the R222 authority record, were created under the external evidence root before invocation. Actual binding canonical SHA-256: `0658e9a9eb97d18a3f7586f75adf1c1138275b9f42825c774744f6c8bef9c934`; actual binding file SHA-256: `9d4c4aa2c107a87c853190979f1c191c42502c772e5de877d595da80c5d817c8`; actual release SHA-256: `f7b83fe04762972e01bdada932e72bc90bf6fcc2d7a7b5cca37012dbdd13577d`; authority record SHA-256: `5f97e9e0b060a411b46c5b9ff6fcddda6db8e4e6b907e760cf1be56232478607`. The accepted preflight files were rechecked unchanged. One normal supervised parent CLI invocation used the bound V2 interpreter and restricted offline environment; no child invocation was issued separately.

## Result and evidence

The failure receipt at `evidence/vip07_r221_shared_retrieval/attempt-006/eg2_failure_receipt.json` (SHA-256 `afa0ea2a386d9aff501ea49b57fcaedeef58860fdc464f397f06aa7b46989d61`) records `model_loaded=true`, `model_loads=1`, `encoded_inputs=5`, `terminal_stopped=true`, `stop_reason=REAL_EG2_QUALIFICATION_INCOMPLETE`, and `internal_model_consumption=NOT_OBSERVED`.

The ledger records five executed units: one text, one preflight image, one preflight video with four retained frames, and two further text units. The five units are accounting units, not a claim of five successful embeddings. Five model-entry observations were recorded. Video correspondence observed expected count four with ordered pixel-row and video-position-id commitments matching at model entry, as represented in the failure receipt. No model-consumption claim is made.

The exception occurred during final receipt construction after the persistence/retrieval routine returned. Source control flow would raise earlier if the POINT or VIDEO_WINDOW lookup were empty or returned an invalid top-hit identity. Thus those preliminary guards were passed; exact retrieved IDs, scores, final qualification predicates and compatibility-refusal evidence were not persisted and are `NOT_OBSERVED`. The specific missing predicate behind `REAL_EG2_QUALIFICATION_INCOMPLETE` is not recorded, so no root cause is inferred.

Observed sampled maxima were 6.026912583 seconds wall time, 1,249,755,136 bytes RSS, 1,494,520,320 bytes MPS allocated, 2,685,714,432 bytes MPS driver, and 184,067 bytes campaign temporary data. Against R222 limits of 60 seconds, 6 GiB RSS, 8 GiB MPS driver, and 64 MiB temporary data, these samples were within limits. One model load and five input units were within the 1-load and 16-unit caps. These are the receipt's sampled observations, not continuous peak guarantees.

Partial provisional synthetic artifacts are preserved under the attempt directory, including POINT and VIDEO_WINDOW generations, SQLite state, vectors, manifests, video seal/admission evidence and the failure receipt. The video seal/admission records indicate complete synthetic coverage and provisional qualification only. They do not establish successful final qualification, production admission, real retrieval quality or the intended ballet-query relevance. Artifact hashes and sizes are recorded in the accompanying portable JSON manifest. No attempt files were deleted or rewritten.

Raw supervised stdout is empty (SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`). Complete stderr SHA-256 is `819188f4c3cd8ed4ceca5c089b111af6645f9954c6c51e97ad0fd9e5d947604a` and includes the traceback and model weight-loading completion. The execution record and complete attempt file manifest are in `R222_ACTUAL_SYNTHETIC_QUALIFICATION_RECEIPT.json`.

## Verification and limits

The exact R221 candidate had a clean worktree and matched the execution branch before invocation; it is also independently reviewed at the exact commit/tree by native thread `01a25cef-383b-7681-bd93-035efe491ab0` with PASS / no findings. This R222 outcome report adds no production source changes. Canonical main remains separately observed and untouched.

- One actual-mode invocation and one model load occurred; no retry.
- No complete qualification receipt was produced.
- Retrieval values, exact final failed predicate, and compatibility refusal evidence are `NOT_OBSERVED`.
- The intended ballet retrieval quality remains `NOT_OBSERVED`.
- No protected/archive media, provider, cloud inference, or production data was used.
- No canonical-main integration, production activation, or Gate promotion occurred.

## Requested Architect disposition

Please adjudicate the terminal `REAL_EG2_QUALIFICATION_INCOMPLETE` result and specify any next bounded action, repair scope, execution identity, limits and evidence requirements. R222 does not authorize another model invocation; no retry has been made.
