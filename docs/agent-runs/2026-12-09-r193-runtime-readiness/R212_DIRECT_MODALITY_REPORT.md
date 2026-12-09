# R212 — Direct-Modality EG2 Experiment Report

## Disposition

`BLOCKED_R212_DIRECT_MODALITY_INFERENCE / ARCHITECT_DISPOSITION_REQUESTED`

The single authorized physical model load completed under V2 on local MPS with bfloat16 parameters. Text, image, and ordered-video encode calls returned and were accounted as three executed input units. The runner then stopped because its forward pre-hook captured no video model arguments (`R212_VIDEO_FORWARD_OBSERVATION_MISSING`). It did not write validated embedding summaries or the required model-consumed video grouping/order record. No second model load, retry, or fourth attempt was made. The attempt is terminal under R212.

The immediate prior invocation had exited before model loading because the parent process resolved the V2 `bin/python` symlink and launched the base interpreter without NumPy. That invocation has no attempt directory or model load. The narrowly scoped runner correction preserves the V2 interpreter path and adds a regression test. The corrected source was signed and published before attempt-003.

## Binding execution identity

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`.
- Task: `VIP07-R212-EG2-DIRECT-MODALITY-EXPERIMENT`.
- Architect disposition: `R211_DIAGNOSTIC_ACCEPTED / LEGACY_REPRODUCIBILITY_NOT_ESTABLISHED / NEW_ISOLATED_REPRESENTATION_EXPERIMENT_AUTHORIZED`.
- Repository/worktree: `Centaurioun/video-intelligence-pipeline`, `/Users/yusuf/.codex/worktrees/vip07-r193-runtime-readiness-20261209/video-intelligence-pipeline`.
- Branch: `codex/vip07-r193-runtime-readiness-20261209`.
- Signed source candidate: `20515baa1cb58803173c78bbc84ce9995b839760`; tree `27d46c87dec5eb71ebcd38cf20a0fc0938e91fab`. Its direct remote branch readback matched before model execution.
- Candidate delta from R212 base `d27c45eea4994d15765b41c7a5291bd967250f9d`: the design, isolated runner, focused tests and subsequent interpreter-path correction/test only.
- Model: pinned native EmbeddingGemma 2 revision `f9972ac22e696a105c482202646979e33e4b5a1e`, inventory commitment `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`.
- Runtime: verified V2 CPython 3.13.18 macOS arm64, 49 packages, lock SHA-256 `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- Representation: `vip07-eg2-direct-modality-experimental-v1`, identity SHA-256 `a884b4c5f15a8c48289330d763c1d8c08b77320b3e61876f5bf1f4338ab85865`. This is experimental and not a product profile.
- Execution identity file: `/Users/yusuf/VIP-Workspace/evidence/vip07_r212_direct_modality/attempt-003-identity-corrected.json`; SHA-256 `8f9390db3fd57a1ab26545fe05f77b95891ce235ba8c2550b8f7693a2418f813`.
- Attempt path: `/Users/yusuf/VIP-Workspace/evidence/vip07_r212_direct_modality/attempt-003`; campaign `vip07-r212-eg2-direct-modality-003`.
- Launch was offline under restricted `env -i` with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.

## Observations

The processor-only preflight succeeded with zero model loads and zero inference operations. It preserved the named `Retrieval-query` prompt `task: search result | query: `. Four distinct synthetic frames produced `num_frames_per_video=[4]`, four pixel/position rows and row hashes in input order; two videos of two frames produced `[2,2]`; reversing the input reversed the row hashes. This establishes preprocessing behavior only.

In attempt-003, the runtime receipt records one model load, actual MPS execution, bfloat16 transformer parameters and three executed encode calls (text, image, video). The video hook was installed on the underlying auto model with `with_kwargs=True`; the experiment observed zero hook entries and raised `R212_VIDEO_FORWARD_OBSERVATION_MISSING`. This means the actual model-consumed video tensors and grouping/order are `NOT_OBSERVED`. While each encode call returned to the runner, the failure occurred before `summarize_embedding` and the receipt contains no finite/unit-norm vector summaries. Treat actual vector properties and embedding success criteria as `NOT_OBSERVED` in durable qualification evidence.

The failure receipt's five point samples were all below ceilings: elapsed 0.00004–6.645 seconds, sampled peak RSS 458,260,480–1,342,439,424 bytes, MPS driver memory 458,752–2,685,713,408 bytes, and campaign temporary storage 0 bytes. These are sampled observations, not continuous peak guarantees. The attempt recorded three encoded units against the maximum sixteen and one physical model load against the maximum one. No breach is recorded.

## Failure evidence

The immutable local artifacts remain outside Git:

| Artifact | SHA-256 |
| --- | --- |
| Failure receipt | `41d44e2b45fbe94b3d6ce1189160ab964e333d6b298ff3ab5364e4b33477d233` |
| Corrected invocation stderr | `d804e60622e529b6435db99281ed65994d6b03778b9208a6594c47f319d1412a` |
| Corrected invocation stdout (empty) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Immutable execution identity | `8f9390db3fd57a1ab26545fe05f77b95891ce235ba8c2550b8f7693a2418f813` |
| Candidate-bound processor preflight | `c11d7777eb61a3ec730cd5337771344e591e50d0a6a689d8b6495e5cfa0f5dd4` |

The initial pre-child import failure remains separately preserved as `attempt-003.stderr` and `attempt-003.stdout`; it did not create the attempt directory, load the model, or run inference. The initial and corrected records have not been overwritten.

## Verification and boundaries

The final source candidate was signed, signature-verified, pushed fast-forward and directly read back before execution. Nine focused `unittest` cases pass, including the child-interpreter path regression. The workspace verifier passes with its expected external reference-pack integrity check `SKIPPED / NOT_OBSERVED`; development source authorization is `DISABLED_BY_OWNER`. The staged-change gitleaks scan for the interpreter fix found no leaks. A broad working-tree scan reports existing repository findings and is not treated as a clean scan of the R212 delta.

No real/archive media, external provider, network retrieval, product index, production profile, Gate promotion, or canonical-main integration was used. No POINT/VIDEO_WINDOW indexing or retrieval occurred. Canonical main remained `8b726fdb38835b808deddf6a654b22575abb3889`; the R202 continuity branch remained at `d27c45eea4994d15765b41c7a5291bd967250f9d` after its authorized R212 reconciliation.

## Requested Architect disposition

R212 authorizes one physical model load and states that any attempt-003 failure is terminal, with no fourth attempt. That load has occurred. Please adjudicate the missing forward-bound hook observation and provide the next exact bounded directive. No further model inference is initiated here.
