# R201 Actual-Model Preflight Report

## Disposition

`BLOCKED_R201_ACTUAL_MODEL_PREFLIGHT`

The single authorized offline invocation reached the pinned EmbeddingGemma 2 weight-loading path, then failed during processor construction because the locked runtime does not contain Torchvision. The CLI recorded one model-load attempt, `model_loaded: false`, zero encoded inputs, and terminal stop. No embedding, synthetic indexing, retrieval, qualification, or semantic-quality result was produced. No second model-loading attempt was made.

## Binding and execution identity

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Task: `VIP07-R201-BOUNDED-SYNTHETIC-EG2-PREFLIGHT`
- Authorization: Architect R206, `OWNER_OPERATIONAL_GRANT_VERIFIED / ACTUAL_MODEL_PREFLIGHT_AUTHORIZED`
- Repository: `Centaurioun/video-intelligence-pipeline`
- Worktree: `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`
- Branch / commit / tree: `codex/vip07-r193-runtime-readiness-20261209` / `009da153779fd9a6d77bf08d3335d6bf8bb9457a` / `74d5886cedf1c1e9748d3b2da994e806048c21a4`
- Model: `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`
- Runtime: pinned CPython 3.13.18, macOS arm64, existing runtime ID `eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`
- Backend configuration: local MPS and `torch.bfloat16` as configured. MPS built/available and bfloat16 symbol presence were freshly observed before invocation; actual model parameter dtype/device execution was not established.
- Network: `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and restricted `env -i` environment.
- Attempt ID: `vip07-r200-synthetic-eg2-preflight-001`; attempt path `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_eg2_synthetic_preflight/attempt-001`.
- The prescribed Python qualification command was invoked exactly once. A preceding shell launch failed before starting Python because the external log parent directory did not yet exist; after creating that directory, the exact command ran once. The first shell failure did not load a model.

## Pre-invocation checks

The restricted offline bootstrap returned `READY_MODEL_FREE`, `ENV_READY_MODEL_FREE`, and `MODEL_ARTIFACT_VERIFIED`; inference and model load remained `NOT_PERFORMED` during bootstrap. It matched the exact lock SHA-256 `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000` and model inventory SHA-256 `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`. Immediate pre-invocation checks matched all 48 installed package versions, all 12 model artifacts, tokenizer and processor digests, interpreter digest, and the prior R200 identity record. MPS availability was freshly checked using the pinned interpreter. The campaign attempt path was absent and no other qualification process was observed.

A successor identity record binding this exact source commit/tree is preserved locally at `/Users/yusuf/VIP-Workspace/evidence/vip07_r201_preflight_identity.json` (SHA-256 `85b9a2a9193c7ed988704eda632ca2f4000aceab50a61c5799455d151a407dcf`). The original R200 identity was preserved unchanged at `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_preflight_identity.json` (SHA-256 `7f18012c9ef466c0deb2af15de5d8ca72b9a2a437dfabcf3b42d70bc212e52e7`).

## Failure evidence

The raw external evidence is preserved outside Git:

- Failure receipt: `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_eg2_synthetic_preflight/attempt-001/eg2_failure_receipt.json`; SHA-256 `8fef76b254b5bb705fbcf01bb994b053ac753527106d12e104f1c3ec68164a4b`.
- Stdout: `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_eg2_synthetic_preflight/r201.stdout.log`; SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty).
- Stderr: `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_eg2_synthetic_preflight/r201.stderr.log`; SHA-256 `52ca4c6377461a7a263c39d043767ff32b8797c147356dfe7f9185b1cd93b46a`.
- Pre-invocation successor identity and preserved R200 identity: paths and digests above.
- Process exit status: `1`.

The failure receipt records `model_loads: 1`, `model_loaded: false`, `encoded_inputs: 0`, `terminal_stopped: true`, and `stop_reason: EG2_MODEL_LOAD_FAILED:ImportError`. Its two resource samples were taken at 0.394 s and 0.991 s: sampled process RSS 217,038,848 and 226,361,344 bytes; sampled MPS driver bytes 458,752; sampled MPS allocated bytes 0; temporary bytes in attempt root 0. These are actual samples only, not a continuous peak measurement across the attempted weight loading. No resource-ceiling breach was recorded in the receipt.

Relevant complete diagnostic text and attribution:

> EmbeddingGemma2VideoProcessor requires the Torchvision library but it was not found in your environment. Check out the instructions on the installation page: https://pytorch.org/get-started/locally/ and follow the ones that match your environment. Please note that you may need to restart your runtime after installing it.
>
> To install the required dependencies, run:
> `pip install -U "sentence-transformers[image]"`

The exception came from the locked Transformers `AutoProcessor` / `EmbeddingGemma2VideoProcessor` loading path called by Sentence Transformers while constructing the local model. Weight-loading progress reported `1376/1376`, but construction failed before a usable controlled runtime returned. The pinned dependency lock and package inventory contain 48 packages and do not include Torchvision. This identifies a concrete lock/runtime processor dependency mismatch; it does not establish a fix or authorize installing/changing dependencies.

## Evidence limits and scope

- The attempted input was the qualification CLI's generated synthetic fixture path only; no real video, archive, or protected media was opened.
- No text/image/video embedding completed; no POINT or VIDEO_WINDOW index was written; no retrieval result or incompatible-route refusal was observed.
- The six ceilings were 1 model load, 16 encoded input units, 60 seconds, 6 GiB sampled peak RSS, 8 GiB sampled MPS driver memory, and 64 MiB temporary campaign storage. The receipt's observed samples remained below the recorded ceilings, with the sampling limitation above.
- No provider/cloud/network request, installation, dependency edit, product-source edit, model change, production operation, Gate promotion, or canonical-main integration occurred.
- This is failure evidence, not actual-model qualification or readiness for the real ballet retrieval scenario.

## Requested next disposition

The qualification session terminally stopped after its single allowed model-load attempt. Further model loading is not authorized by this report. The Architect should adjudicate the missing Torchvision requirement against the exact R201 dependency constraints and issue a new bounded directive if a separately authorized repair and fresh attempt are appropriate.
