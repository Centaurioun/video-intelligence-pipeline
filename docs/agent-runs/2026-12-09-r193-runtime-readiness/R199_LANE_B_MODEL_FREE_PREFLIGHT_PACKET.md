# R199 Lane B — Model-Free Preflight Preparation

## Disposition

Preparation only. This packet records a proposed command and the source-backed boundaries for a later synthetic-only EG2 preflight. It does not authorize execution. The proposed command loads model weights and runs inference; do not execute it until the Controller supplies the required operational authorization. No model, inference, media, provider, or resource operation was performed while preparing this packet.

## Binding observed

- Project/worktree: `/Users/yusuf/.codex/worktrees/ced2-1736/video-intelligence-pipeline`
- Branch: `codex/vip07-r199-lane-b-preflight`
- Preparation base: `636695f21a023a19d1c107b58b5dd89085783a1e`, tree `cf745e2e80748eb498be659e37a249fe4a201d1e`
- Checkout was clean before this packet was created.

## Prepared identity

Tracked profile: `config/runtime/eg2-mps-py313-darwin-arm64.json`.

- Model: `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e`.
- Native model root observed in the machine-local discovery registry: `/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors`.
- Model inventory commitment: `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; weight SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`; processor-config SHA-256 `168f6a08522f3ce5dea596d94d003af2fd691742d4f41f9d8cce76bfbf69c`.
- Runtime ID: `eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`; lock SHA-256 `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`.
- Runtime directory observed in the machine-local discovery registry: `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`; proposed interpreter: `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000/bin/python`.
- R197/R198 report CPython 3.13.18, Darwin arm64, PyTorch 2.15.0, MPS built/available, Transformers 5.27.0, Sentence Transformers 6.3.0, and Pillow 13.0.0. These are prior recorded model-free readiness observations, not a fresh bootstrap result for this packet.
- Loader source selects `device="mps"` and `torch.bfloat16`. Actual load compatibility, bfloat16 execution, semantic quality, and current runtime state are NOT_OBSERVED here.

## Proposed command (not run)

From the verified active worktree, after the exact pre-invocation identity record is revalidated and the applicable Owner grant is received:

```sh
env -i \
  PATH=/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin \
  HOME=/Users/yusuf \
  HF_HUB_OFFLINE=1 \
  TRANSFORMERS_OFFLINE=1 \
  PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline/src:/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline/experiments \
  /Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000/bin/python \
  -m vip_fvs.eg2_qualification \
  --model-root /Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors \
  --work-root /Users/yusuf/VIP-Workspace/evidence/vip07_r200_eg2_synthetic_preflight/attempt-001 \
  --campaign-id vip07-r200-synthetic-eg2-preflight-001 \
  --timeout-seconds 60
```

The loader requires both `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`, and the CLI's watchdog subprocess inherits this restricted environment. `PATH` includes the already installed `/opt/homebrew/bin/uv` used by the readiness check; no environment mutation or dependency acquisition is needed. The qualification command loads weights and runs inference. It is not a model-free command and has not been run. The dedicated `attempt-001` output path was checked absent during preparation. The CLI persists its synthetic POINT and VIDEO_WINDOW indexes, retrieval outputs, PNG and receipts only below this `--work-root`.

## Synthetic-only route and limits

`src/vip_fvs/eg2_qualification.py::_main` creates a solid-color 224×224 PIL image and four solid-color 224×224 ordered frames with PTS `0, 1000, 2000, 3000`, in a single synthetic window `[0,4000)` at timebase `1/1000`. It supplies the text fixtures `("arabesque", "pirouette")`; it does not open a video file. Persistence evidence labels the generated source as `synthetic_ordered_frame_sequence`.

`EG2ResourceLimits` defaults mechanically enforce: at most 16 encoded input units, one model load, 60 seconds wall time, 6 GiB peak RSS, 8 GiB MPS driver memory, and 64 MiB temporary data in the campaign work root. The wrapper supervises a child with a 60-second timeout; the qualification session also sets a main-thread 60-second timer when `setitimer` is supported. Resource snapshots are sampled around operations. This is bounded synthetic preflight behavior, not an archive evaluation or an estimate of corpus-scale capacity.

## Preconditions and exclusions

- A fresh bootstrap using the persistent interpreter, `--offline`, restricted environment and `uv` on PATH returned `READY_MODEL_FREE`; model inventory `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`, lock `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`. It explicitly reports model load and inference `NOT_PERFORMED`.
- The external model-free identity record is `/Users/yusuf/VIP-Workspace/evidence/vip07_r200_preflight_identity.json`, SHA-256 `7f18012c9ef466c0deb2af15de5d8ca72b9a2a437dfabcf3b42d70bc212e52e7`. It binds source commit/tree `5334ecc4981e58798ea6ba15ba964c8f9aa9c413` / `e410f9a78756e9dcbe5c7d16287c51aa42c0da7f`, the exact interpreter and all 48 locked package versions, the lock and 12-file model inventory, tokenizer and processor digests, model-free MPS availability and loader-configured bfloat16, full command, deterministic synthetic image/frame identities, and resource ceilings.
- The record reports MPS built/available and `torch.bfloat16` present; it does not establish actual model load, bfloat16 execution, or embedding behavior. Recompute/compare it against the active source and local artifacts immediately before any later authorized invocation; it is evidence, not an authorization root.
- No real/protected media, archive, provider/cloud endpoint, download, package installation, or model execution was used in preparation. The future CLI route includes its generated synthetic image and ordered frames plus synthetic POINT and VIDEO_WINDOW persistence/retrieval, confined to the dedicated campaign work root.
- No claim of model authenticity, route qualification, semantic quality, ballet-query effectiveness, real retrieval, production readiness, or Gate promotion follows from bootstrap readiness or this packet.

## Source basis

Static inspection and model-free verification: `src/vip_fvs/eg2_qualification.py`, `src/vip_fvs/eg2_runtime.py`, `src/vip_fvs/eg2_model_loader.py`, `scripts/vip-runtime-bootstrap.py`, `config/runtime/eg2-mps-py313-darwin-arm64.json`, R195–R198 readiness receipts in this directory, and the external identity JSON. No tests, model loading, inference, or media operations were performed while preparing this R200 correction.
