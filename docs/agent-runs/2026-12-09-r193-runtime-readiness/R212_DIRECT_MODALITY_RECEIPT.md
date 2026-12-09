# R212 Direct-Modality Experiment Receipt

## Disposition

`BLOCKED_R212_DIRECT_MODALITY_INFERENCE / ARCHITECT_DISPOSITION_REQUESTED`

The R212 attempt-003 authorization was exercised once. The pinned model loaded once; text, image and video encode calls were recorded as executed. The experiment stopped because the forward hook did not capture model-consumed video arguments. No vector summary, forward-bound video grouping/order evidence or synthetic similarity result was written. R212 declares the attempt terminal and does not authorize a fourth attempt.

## Immutable binding

- Goal/task: `VIP07-R193-REAL-WORLD-QUALIFICATION` / `VIP07-R212-EG2-DIRECT-MODALITY-EXPERIMENT`.
- Source candidate: signed `20515baa1cb58803173c78bbc84ce9995b839760`, tree `27d46c87dec5eb71ebcd38cf20a0fc0938e91fab`, branch `codex/vip07-r193-runtime-readiness-20261209`.
- Runtime/model: V2 49-package lock `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`; pinned EmbeddingGemma 2 revision `f9972ac22e696a105c482202646979e33e4b5a1e`.
- Representation: `vip07-eg2-direct-modality-experimental-v1`; identity `a884b4c5f15a8c48289330d763c1d8c08b77320b3e61876f5bf1f4338ab85865`.
- Attempt: `vip07-r212-eg2-direct-modality-003`; path `/Users/yusuf/VIP-Workspace/evidence/vip07_r212_direct_modality/attempt-003`.
- Execution identity SHA-256: `8f9390db3fd57a1ab26545fe05f77b95891ce235ba8c2550b8f7693a2418f813`.
- Model loads: 1 of 1. Encoded units: 3 of 16. Configured backend/dtype: local MPS / bfloat16; observed first transformer parameter: `mps:0` / `torch.bfloat16`.
- Failure: `R212_VIDEO_FORWARD_OBSERVATION_MISSING`.

## Evidence and verification

The detailed measurements, five resource samples, evidence classes, hashes, verification limits and non-qualification boundaries are in [R212 report](R212_DIRECT_MODALITY_REPORT.md). The raw failure receipt, invocation logs, immutable identity and processor preflight are preserved outside Git at their recorded paths and hashes in that report.

The signed source candidate was pushed fast-forward and directly verified before model execution. Nine focused regression tests passed. The workspace verifier passed with one external reference-pack check `SKIPPED / NOT_OBSERVED`; development source authorization was `DISABLED_BY_OWNER`. No real media, provider, product index, production profile, Gate promotion or canonical-main change occurred.

This receipt claims no established embedding-vector validity, forward-bound video retention, synthetic retrieval quality, POINT/VIDEO_WINDOW indexing or retrieval, historical equivalence, real-world qualification or production readiness. The attempt is terminal under R212. Await the Principal Architect's next directive; no further model load is performed under this assignment.
