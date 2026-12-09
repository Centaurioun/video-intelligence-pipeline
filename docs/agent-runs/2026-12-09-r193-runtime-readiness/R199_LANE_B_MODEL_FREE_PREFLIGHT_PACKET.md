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

From the repository root, after Controller authorization and after a fresh model-free bootstrap reports `READY_MODEL_FREE`:

```sh
PYTHONPATH=src:experiments \
  /Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000/bin/python \
  -m vip_fvs.eg2_qualification \
  --model-root /Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors \
  --work-root /Users/yusuf/VIP-Workspace/evidence/vip07_r199_synthetic_preflight \
  --campaign-id vip07-r199-synthetic-preflight \
  --timeout-seconds 60
```

The executable path was assembled from the observed registry runtime directory plus `/bin/python`; the file's current existence was not checked. The command invokes the module's CLI, whose built-in fixtures are synthetic; it is not a model-free command. The separate model-free readiness check is `python scripts/vip-runtime-bootstrap.py`; its current result is NOT_OBSERVED by this lane.

## Synthetic-only route and limits

`src/vip_fvs/eg2_qualification.py::_main` creates a solid-color 224×224 PIL image and four solid-color 224×224 ordered frames with PTS `0, 1000, 2000, 3000`, in a single synthetic window `[0,4000)` at timebase `1/1000`. It supplies the text fixtures `("arabesque", "pirouette")`; it does not open a video file. Persistence evidence labels the generated source as `synthetic_ordered_frame_sequence`.

`EG2ResourceLimits` defaults mechanically enforce: at most 16 encoded input units, one model load, 60 seconds wall time, 6 GiB peak RSS, 8 GiB MPS driver memory, and 64 MiB temporary data. The wrapper supervises a child with a 60-second timeout; the qualification session also sets a main-thread 60-second timer when `setitimer` is supported. Resource snapshots are sampled around operations. This is bounded synthetic preflight behavior, not an archive evaluation or an estimate of corpus-scale capacity.

## Preconditions and exclusions

- First run the model-free bootstrap from this worktree and require `READY_MODEL_FREE`; R198 reports a past successful readiness result, but no current rerun was made here.
- Confirm the runtime registry's exact interpreter path and the tracked profile/lock digests immediately before any authorized invocation. Resource identity should be revalidated; the registry is discovery data, not an authority source.
- R191/R193 report the need for trusted exact model, processor, tokenizer, and complete environment identity before invocation. The current CLI source statically binds model revision, weights digest, and processor digest, but this inspection did not establish a pre-invocation tokenizer digest or trusted complete identity envelope. Treat that closure as NOT_OBSERVED / unresolved until the Controller confirms its authority and evidence.
- No real/protected media, archive, video files, provider/cloud endpoint, download, package installation, or inference is authorized by this preparation packet. The only input route described here is the CLI's generated synthetic fixture route.
- No claim of model authenticity, route qualification, semantic quality, ballet-query effectiveness, real retrieval, production readiness, or Gate promotion follows from bootstrap readiness or this packet.

## Source basis

Static inspection only: `src/vip_fvs/eg2_qualification.py`, `src/vip_fvs/eg2_runtime.py`, `src/vip_fvs/eg2_model_loader.py`, `scripts/vip-runtime-bootstrap.py`, `config/runtime/eg2-mps-py313-darwin-arm64.json`, and R195–R198 readiness receipts in this directory. No tests or model-free bootstrap were run during packet preparation.
