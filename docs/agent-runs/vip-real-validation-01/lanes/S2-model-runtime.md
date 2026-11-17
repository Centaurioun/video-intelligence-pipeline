# S2 — SigLIP2 Base profile and runtime assessment

## Checkout verification

- Branch: `codex/vip-real-validation-01-s2-model-runtime`
- HEAD/base: `cfac9b02b9e4f90c40a68e4570e188023232422f`
- HEAD tree: `c2825e38837eb0cf88eed021f4aef3fb1cd8c156`
- Requested base is the merge base; worktree was clean at inspection.

## Static profile findings

The tracked profile contract identifies `vip-v2-siglip2-base-224` as `google/siglip2-base-patch16-224`, family `siglip2`, loader `siglip2-auto`, image size 224, patch size 16, embedding dimension 768, float32 output, and L2 normalization (`experiments/persistent_local_index/model_profile.py`). The authentic loader pins a model revision and a SHA-256 digest for `model.safetensors`; it constructs the profile only after checking local weights and processor-asset digests (`experiments/persistent_local_index/siglip2_native.py`). The authentic open path accepts explicit CPU or MPS, validates the profile/device, checks assets, and loads AutoProcessor/AutoModel with local-only files, remote code disabled, safetensors enabled, and float32 compute. Its runtime identity is derived from profile revision and selected device.

The source therefore provides a closed identity and guarded local loading contract. These static declarations do not prove that installed assets, the active runtime, or any earlier real run matched that contract. The recorded alpha acceptance criteria require exact identity and authentic offline/local behavior; the criteria are not runtime evidence themselves (`docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md`).

## Evidence limits

- Local model weights and processor assets were not read, hashed, loaded, or inferred with.
- Source media and private authorization/output records were not read.
- Current runtime identity, actual device, asset match, and runtime behavior: `NOT_OBSERVED` by this lane.
- No code or test execution was performed; this is a static source assessment only.
