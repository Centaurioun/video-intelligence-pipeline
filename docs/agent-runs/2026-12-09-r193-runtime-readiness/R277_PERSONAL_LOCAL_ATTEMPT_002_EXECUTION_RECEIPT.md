# R277 Personal Local Synthetic Attempt 002 Receipt

**Release:** `R277-A03-PERSONAL-LOCAL-SYNTHETIC-ATTEMPT-002`

**Disposition:** `READY_FOR_R277_EXECUTION_ADJUDICATION`

**Execution candidate/tree:** `a1818695533e4fed361266b146bc23b4063a37ca` / `350003b58908f9cd2e8d60266c90c9c55bc4a8bb`

**R277 branch:** `codex/vip07-r277-personal-local-readiness-20261212`

## Entrypoint and consent

Attempt 001 remains preserved and closed as a preconstruction launch failure. Before attempt 002, the exact pinned CPython 3.13.18 interpreter ran `-m vip_fvs.cli personal-local-run --help` from the reconciled R277 repository root with the released `PYTHONPATH`, `PYTHONDONTWRITEBYTECODE=1`, `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` environment. `collections` resolved to the Python standard library, the Personal Local argument interface was present, and the check exited successfully without entering the workload handler, constructing the model or reserving an attempt.

Fresh canonical startup and preview records were created for `attempt-002` and its separate output namespace. The original direct-modality identity and immutable synthetic workload were reused at their exact released digests. Final technical identity verification passed. The new output root was absent before launch. The application displayed its real one-time confirmation prompt; the Owner selected “Yes — confirm this one BUILD + query,” and that explicit response was entered into the waiting application prompt. The application then generated and consumed its consent record. No consent was fabricated or inferred from the standing execution release.

## Execution result

The approved `personal-local-run` workflow returned exit status `0` and `SUCCEEDED`. The CLI output reported status `OK`, two hits and generation `5e0df5c90df590cca929f50648342e774f7058b2d6a9c606e55b10dadbccea74`.

The runtime identity remained `eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b` with CPython `3.13.18`; model `google/embeddinggemma-2` revision `f9972ac22e696a105c482202646979e33e4b5a1e`; weights SHA-256 `197a32965d4b1105faf060417baa899e193fb73cd401f42ec9295234d5553d79`; model inventory SHA-256 `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`; processor digest `168f6a08522f3ce5dea596d94d003af2fd691742d4f41fe1f9d8cce76bfbf69c`; and POINT / VIDEO_WINDOW profile fingerprints `6095bea6086cdb7bacaef451f8061470a20fffc91e33fb05460e25a2baafdb11` / `969b90cc19123ff2f6cf57e12c3a7ff87c8ca3c99bd3f9da3fbdf1829edfe72b`.

| Pre-call record or commitment | SHA-256 |
|---|---|
| Startup | `a08c249cd545abf45318f7bd3d1e335f924ceffe30a2b757612e69fd24026095` |
| Fresh attempt-002 preview | `4b9ff87402ddfe527c3bee03df7ad99e6ccb34dabc929a26562de628a85fd70b` |
| Direct-modality identity | `27dc43309392ae5f31711c480cb912c6f776e5fef372e7300a1910443a591952` |
| Prepared workload manifest | `d1dadebc9ea8c1c07ee1f29df0a5ca2cc5a66b2309e2e3eefb64194337681700` |
| Prepared input | `4d8bf1058825b116e510f931600a2282fe9429ae9b51a49e19abdc49616c7ce1` |
| Ordered coverage | `ff2abf1b0673197c16b6dd442fee6aceb68e85ccd4061d024a2afe2d5c9551bc` |
| Temporal binding | `db769c3b7df00cc80fa4c6fe43b33c38a5d3de88e38c44132503bdc3591dcdca` |
| Consent record digest | `99db065b6602ce0f5afcecaf82b70697eedd44b2ff6d744d0c603def5d78de0f` |
| Attempt reservation | `c599314b57c8879b06b05ffc8eebd6d3429c22a951d5d7abf1a5904ee385ab7a` |
| Completion receipt | `4f19d2da44171a16232e805d62719634c1f43b9e6aaa7e0570f8ac7377d05752` |

| Predicate | Observed result |
|---|---|
| Physical model constructor entries | 1 |
| VIDEO_WINDOW BUILD attempts / successes | 2 / 2 |
| Text query attempts / successes | 1 / 1 |
| Total successful encoded inputs | 3 |
| Persisted windows / vectors | 2 / 2; 6,144 vector bytes |
| Workflow elapsed time | 6,001 ms of 60,000 ms |
| Sampled RSS | 1,258,913,792 bytes of 6,442,450,944 |
| Sampled MPS driver memory | 2,665,086,976 bytes of 8,589,934,592 |
| Sampled temporary storage | 108,488 bytes of 67,108,864 |
| Vector values | 1,536 finite float32 values; L2 norms 0.9999999844 and 0.9999999962 |
| Terminal readback | `SUCCEEDED` |

Output verification rederived the video generation identity from the pinned workload, confirmed unchanged source and prepared-input commitments, validated the persisted seal and database read-only, checked the closed six-artifact inventory against the completion receipt, and read the durable terminal state. The independently recomputed output inventory SHA-256 is `cdc5dd88252fe53251b8809e1ea61052b51d6b85880ce9962fb827a2174c4c8e`. Completion SHA-256 is `4f19d2da44171a16232e805d62719634c1f43b9e6aaa7e0570f8ac7377d05752`.

The ordered source-native hit intervals were `[90,120)` and `[120,150)` on stream `0`, with timebase `1/30`. Both hits retained occurrence `occ-p13`, source revision `rev-p13`, and the committed synthetic source digest. Playback-link evidence was constructed from the returned Personal Local hit projection. Both links preserve source PTS and report `seek_available=false`; there is no player mapping, player-relative seek coordinate or native-player operation evidence.

## Evidence and limits

The postflight reconciliation and playback-link records are preserved outside Git at `/Users/yusuf/VIP-Workspace/evidence/vip07_r277_personal_local_synthetic/attempt-002/postflight/`. The immutable pre-call binding SHA-256 is `a2b425cc9bb1f82eea8a90e58e568fab00c3ebd33b8f27c5943358f6cfbdb6a3`; the independent reconciliation record SHA-256 is `341a0f9eecbbbaa7689c875b2182b437c4c1649061ff63203c22cd1c0db12e93`.

The interactive PTY transcript showed the model-weight loading progress and final CLI JSON result. PTY output combined stdout and stderr, so separate raw stdout/stderr files are `NOT_OBSERVED`. Raw model-entry observations were not persisted by the CLI and are `NOT_OBSERVED`. Persisted processor receipts retained ordered frame IDs and input-frame digests but had `evidence_scope=preflight` and no processor-tensor digest; raw processor observations are therefore `NOT_OBSERVED`. The workflow’s internal accounting and completion receipt are present. Resource values are sampled observations, not a continuous peak guarantee.

This qualifies one actual pinned-model Personal Local BUILD-plus-query on deterministic synthetic inputs only. It does not establish semantic retrieval quality, real-media performance, native-player operation, production readiness, Strict trust, or Gate promotion. Attempt 002 used no external provider, model download, dependency replacement or product-source write. No retry or model reload occurred.

```text
R277_A03_ATTEMPT_002 = SUCCEEDED
ACTUAL_MODEL_SYNTHETIC_WORKFLOW = OBSERVED
REAL_MEDIA_QUALIFICATION = NOT_OBSERVED
SEMANTIC_QUALITY = NOT_ASSESSED
NATIVE_PLAYER_OPERATION = NOT_OBSERVED
MODEL_ENTRY_RAW_OBSERVATION = NOT_OBSERVED
PROCESSOR_RAW_OBSERVATION = NOT_OBSERVED
RETRY_OR_SECOND_MODEL_CONSTRUCTOR = NOT_PERFORMED
PRODUCT_SOURCE_WRITES = NOT_AUTHORIZED
STRICT_TRUST / PRODUCTION / GATE / MAIN_INTEGRATION = NOT_AUTHORIZED
END_TURN_AUTHORIZED = FALSE
```
