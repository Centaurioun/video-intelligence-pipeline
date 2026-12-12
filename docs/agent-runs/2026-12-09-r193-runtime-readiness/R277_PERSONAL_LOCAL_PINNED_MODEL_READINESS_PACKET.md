# R277 Personal Local Pinned-Model Readiness Packet

**Disposition:** `READY_FOR_R277_SYNTHETIC_MODEL_EXECUTION_ADJUDICATION`
**Authority:** Principal Architect directive `R277-A01` — readiness preparation only.
**Active Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION` (continuing; no new Goal created).

## Execution-lane reconciliation

- Accepted R276 publication/base: `e3a38489705d7e078480c6274922e5995ce4ac01`, tree `ce378fb02e7d5c118bb3eac24b1a86f1fd049ef1`.
- R277 branch/worktree: `codex/vip07-r277-personal-local-readiness-20261212` at `/Users/yusuf/.codex/worktrees/vip07-r277-personal-local-readiness-20261212/video-intelligence-pipeline`; created from that exact base, clean at lane creation.
- The accepted R276 writer worktree remains at the published R276 commit. The R276 A02 immutable baseline and independent-review worktrees/threads remain preserved. No existing R277 branch, packet, worktree or active R277 native thread was found. The current controller is the sole active writer for this R277 lane.
- Canonical `main` and `origin/main` were both observed at `8b726fdb38835b808deddf6a654b22575abb3889`. The shared canonical checkout remains untouched on its pre-existing branch/state. R193 baseline is preserved at `adc769806f22d392e6102294bb94045053cd5e95` / tree `64811cc833dd1dac55dfc87fde440fc8cf63d203`.

## Offline technical readiness evidence

All observations below were read-only and offline. No model object was constructed; no inference was run.

| Identity | Current observation | Prior pinned commitment |
|---|---|---|
| Model | `google/embeddinggemma-2`, revision `f9972ac22e696a105c482202646979e33e4b5a1e` | Exact revision match |
| Model root | `/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors` | Same root as R223 attempt-007 binding |
| Weights | `model.safetensors`, 1,488,915,288 bytes, SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79` | Exact match |
| Complete artifact inventory | 12 expected files, no missing or extra files; each file digest and size matches `config/runtime/eg2-mps-py313-darwin-arm64-v2.json`; inventory SHA-256 `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50` | Exact match |
| Processor | `EmbeddingGemma2Processor`; processor-config digest `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c` | Exact match |
| Tokenizer inventory | SHA-256 `6a3339cb670785c1c3107342f9d82bc56895a4efe27bab7c87732b7bbf4eb753` | Exact match |
| Runtime lock | `requirements/vip-eg2-mps-py313-darwin-arm64-v2.lock`, SHA-256 `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b` | Exact match |
| Selected interpreter | `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`; CPython `3.13.18`, binary SHA-256 `747ca8797fea0949368e9e39d0f75b1eeadbae6c24edadda792ae22299e47a01` | Exact path, version and digest match |
| Installed package set | 49 packages; SHA-256 `84e2c0f6bc42133e2b567925e989ba1771f17541f4636871a2a89fb9b220885b`; Torch `2.15.0`, TorchVision `0.29.2`, Transformers `5.27.0`, Sentence Transformers `6.3.0` | Exact package-set match |
| Device backend probe | MPS built and available in the selected runtime | Read-only Torch backend query; no model load |

The R276 test `.venv` is a separate environment: Python `3.14.9`, 23 packages, package-set SHA-256 `858603ab7c511027f1a24721a1c980c0fed4e21a0d21248b150923c87db7a549`. It is not the selected EG2 runtime and will not be used for the attempt.

### Current candidate and profile binding

- R277 candidate source is the accepted R276 code at `e3a38489705d7e078480c6274922e5995ce4ac01` / tree `ce378fb02e7d5c118bb3eac24b1a86f1fd049ef1`.
- Current `src/vip_fvs/eg2_model_loader.py` SHA-256: `5c0ff8889e2ae180048206023f8ccdb438fec5619ad81aedb8258edba2652d97`.
- Current Personal Local application implementation commitment, computed through `current_personal_local_application_implementation_sha256()` at the R277 candidate: `26be5b8e293d73a91813d166420a0c795547eaa4b7dac90d76f51ab5dc7dfe5f`.
- Current source-derived profile fingerprints, computed offline using the actual pinned model/runtime identity and R276 code:
  - POINT: `6095bea6086cdb7bacaef451f8061470a20fffc91e33fb05460e25a2baafdb11`
  - VIDEO_WINDOW: `969b90cc19123ff2f6cf57e12c3a7ff87c8ca3c99bd3f9da3fbdf1829edfe72b`
- These differ from the older R223 profile fingerprints because the R276 model-loader implementation is part of profile identity. The readiness packet binds the current fingerprints; it does not reuse R223's code-bound profile IDs.
- Compatibility evidence is source-level and model-free: the current loader/profile builder resolves the two direct-modality profiles; the prepared workload parser and Personal Local input preparation accepted the current profile-bound manifest; the accepted R276 synthetic workflow uses the controlled-loader and prepared-input seams. R223's historical actual-model run is preserved as prior evidence, not treated as qualification of the changed R276 application code. Actual model construction, encoding and complete R276 workflow qualification remain pending the Architect's attempt-specific execution release.
- Historical R223 artifact metadata records upstream authenticity as unestablished. Local bytes match the pinned inventory; no new upstream authenticity claim is made.

## Prepared deterministic workload

The offline-prepared inputs are preserved outside Git at:

`/Users/yusuf/VIP-Workspace/evidence/vip07_r277_personal_local_synthetic/attempt-001/workload/`

The exact canonical workload manifest was accepted by the current R276 prepared-workload parser and Personal Local input-preparation seam. No model/runtime loader or inference function was called.

- Source: `synthetic-source.bin`, 71 bytes, SHA-256 `2901640020f9a1684b4d97cebe5912708c7b42b2c7024248af4cb5931c724e5c`; source revision `27770000-0000-4000-8000-000000000001`.
- Workload manifest: `prepared-workload.json`, SHA-256 `d1dadebc9ea8c1c07ee1f29df0a5ca2cc5a66b2309e2e3eefb64194337681700`.
- PTS/timebase evidence: SHA-256 `9b3d54b438739c8189eed75e0327eaf6f88d80dc5386a84fbd6dc6707e75025c`.
- Prepared-input commitment: `4d8bf1058825b116e510f931600a2282fe9429ae9b51a49e19abdc49616c7ce1`.
- Ordered-coverage commitment: `ff2abf1b0673197c16b6dd442fee6aceb68e85ccd4061d024a2afe2d5c9551bc`.
- Temporal-binding commitment: `db769c3b7df00cc80fa4c6fe43b33c38a5d3de88e38c44132503bdc3591dcdca`.
- Model-code-bound video generation: `5e0df5c90df590cca929f50648342e774f7058b2d6a9c606e55b10dadbccea74`.
- Windows: stream `0`; half-open PTS `[90,120)` and `[120,150)`; timebase `1/30`. Each has two ordered synthetic 2×2 RGB PNG frames at PTS `91,92` and `121,122`, respectively. Per-frame digests, byte counts and artifact locators are recorded in `commitments.json`.
- `commitments.json` SHA-256: `e241e34930c45d840932ce3dadb4edb5a66caa64403cef4e4b72cafe770b6d47`.
- Query: `find the first source moment`; `top_k=2`. No relevance or real-video claim is implied.

## Proposed attempt envelope and adjudication predicates

- One physical pinned-model constructor and no retry.
- Exactly two VIDEO_WINDOW BUILD encoding attempts (one per ordered window) and one text query encoding attempt; total budget: three encoded inputs. Any count mismatch refuses or terminates the attempt.
- One workflow-wide deadline: 60 seconds.
- Sampled resource ceilings: RSS `6,442,450,944` bytes; MPS driver memory `8,589,934,592` bytes; temporary storage `67,108,864` bytes. Sampling remains point evidence and is not described as a continuous peak guarantee.
- Proposed attempt namespace: `/Users/yusuf/VIP-Workspace/evidence/vip07_r277_personal_local_synthetic/attempt-001/output/`, currently absent. Preserve the immutable workload, all attempt/resource/error receipts, index artifacts, completion receipt and logs. No automatic deletion or cleanup.
- Success requires exact pre-call technical/workload identity matches; one constructor, two BUILD encodings and one query encoding; terminal `SUCCEEDED`; persisted output reopens; returned synthetic hit(s) remain bound to the expected generation, occurrence/source revision/source digest and source-native PTS/timebase; completion bytes equal the canonical completion receipt; and all resource/deadline predicates pass. No semantic-accuracy claim is required.
- Refusal/stop requires zero constructors when any pre-call identity, artifact, runtime, app, profile or workload commitment mismatches. After the single constructor begins, any exception, budget/deadline/resource breach, identity drift, output-integrity failure or wrong terminal state is recorded as a terminal failed attempt with no retry. Preserve all evidence.
- Independent evidence expected: attempt-specific Architect release and immutable pre-call binding; constructor/input accounting; observed model entry and processor/frame correspondence; independent model/runtime/app/profile identity readback; sampled RSS/MPS/temp ledger; persisted-generation manifest/seal/admission and query evidence; completion receipt and terminal-state readback; and stdout/stderr/error receipts.

## Release boundary and known qualification limits

This packet requests adjudication for exactly one synthetic actual-model Personal Local BUILD-plus-query attempt on the named candidate, model, runtime, workload and ceilings. `R277-A01` authorizes preparation only. **Do not construct the model or execute inference until an exact attempt-specific Architect release is issued.**

R276 is accepted as model-free synthetic workflow qualification. Its A02 union remains **740 passed, 1 skipped, 3 subtests passed, 2 inherited baseline-reproduced expiry failures**; it was not all-green. This R277 readiness work did not rerun that suite. Real model qualification of R276 code, real-media quality, native-player operation, production operation, trust activation, canonical-main integration and Gate promotion remain `NOT_OBSERVED` or unauthorized as applicable.
