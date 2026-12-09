# R211 — EG2 Query Processor Contract Investigation

## Disposition

`BLOCKED_R211_QUERY_PROCESSOR_CONTRACT`

The R208 error is reproducible in the pinned V2 runtime through the installed Sentence Transformers preprocessing implementation, without constructing a weight-bearing model or running inference. The immediate condition is established: the saved model configuration declares a `message` modality, so Sentence Transformers routes text, image, and video inputs into `processor.apply_chat_template`; both processor and tokenizer have no chat template, so preprocessing raises the same `ValueError` for all three modalities.

The historical/current discrepancy and a semantics-preserving correction are not established. The historical model metadata records older libraries, but the P1.3 run receipt does not record the actual runtime, and the exact historical Transformers development build or any local customization is unavailable. The inspected published Sentence Transformers 6.1.0 source already contains the same automatic message conversion. A control that removes `message` from the modality config in memory makes the current processor preprocess the three direct modalities, but it is not an approved fix: it does not compare model embeddings or establish representation equivalence, and its video processor result requires further adjudication. No source or dependency correction and no third model load were made.

## Binding identity and scope

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`.
- Task: `VIP07-R211-EG2-QUERY-PROCESSOR-CONTRACT-CLOSURE`.
- Architect directive: R211, `R208_ACCEPTED_BLOCKED / MODEL_INITIALIZATION_OBSERVED / QUERY_ENCODING_CONTRACT_INVESTIGATION_AUTHORIZED`.
- Exact base: `b821837f279c35d3960ce991571308feae34ec9b`; tree `eb3b0fe5e46e4c248515eca216c80ef9ecbdfa28`.
- Branch: `codex/vip07-r193-runtime-readiness-20261209`.
- Runtime used for model-free checks: registry key `eg2_runtime_v2`; pinned V2 Python 3.13.18 / arm64 environment, Sentence Transformers 6.3.0, Transformers 5.27.0. No model weights were loaded.
- The preserved V2 lock/config, V1 lock/config, model assets, and prior attempts were not changed. No inference was run. No external service or real/protected media was accessed.
- Writable repository changes are limited to this report, the R211 receipt, and the explicitly authorized standing-delegation amendment in the continuity protocol.

## Historical versus current evidence

The preserved P1.3 qualification receipt establishes a successful historical synthetic run with text, image, and ordered-video execution against the same 12-file artifact inventory commitment. Its colocated `config_sentence_transformers.json` records `sentence_transformers: 6.1.0`, `transformers: 5.18.0.dev0`, and `pytorch: 2.14.0+cu130`. These are checkpoint build/version metadata, not a captured `pip freeze`, runtime path, installed-source digest, or proof of the exact libraries loaded by that campaign. Historical Python version, actual TorchVision version, Transformers source identity, editable/patched install, custom processor registration, and effective installed prompt execution are `NOT_OBSERVED` in the durable P1.3 receipt.

The current machine-local registry has only the retained CPython 3.13 environments for V1 and V2. Both locks name Sentence Transformers 6.3.0 and Transformers 5.27.0; V2 adds TorchVision 0.29.2. No exact P1.3 environment directory or historical installed library source was found among the registered environments or package cache. The checkpoint's version metadata therefore cannot establish that either retained runtime is the historical successful environment.

For source-level comparison, the official PyPI Sentence Transformers 6.1.0 wheel was downloaded to `/tmp` for inspection only; it was not installed. Its `base/modules/transformer.py` SHA-256 is `895603634b3b63325cb7e5eaa2e8e2cdbc708b3b0e31a5c8b277ecd711a24be4`. Its `preprocess()` source contains the same `if "message" in self.modality_config` conversion and delegates to `_process_chat_messages()`/`processor.apply_chat_template()`. This shows that simply restoring the checkpoint-recorded Sentence Transformers 6.1.0 is not, by itself, an evidence-supported fix. The historical `transformers==5.18.0.dev0` build was not available from the configured public PyPI index, and its exact source could not be inspected. No library was installed or changed.

The current installed source identities observed by the R211 probe are:

| Module | SHA-256 |
| --- | --- |
| `sentence_transformers.base.modules.transformer` | `e8de322b60c9a358cd5919c30635a1abc09360987006feec039e56ca32c60f3f` |
| `sentence_transformers.base.modality` | `f4fcb3726d978e8001a5d5fab5a229a52c19bc4a5788aadc04503a93da194926` |
| `sentence_transformers.sentence_transformer.model` | `3f635fa03297225329c5a8565c8277a79344d6f0e498e7c86e724498dca7972c` |

The R208 traceback and the current source agree on the failing path. Current `encode_query()` resolves `Retrieval-query` and calls `encode(..., task="query")`. `Transformer.preprocess()` parses modality inputs and, because `message` is declared, converts them with `InputFormatter.batch_to_message()` before `_process_chat_messages()` calls the processor template method. The local `processor_config.json` and `tokenizer_config.json` both lack a chat template.

## Model-free reproduction and modality observations

The repeatable local probe is `/Users/yusuf/VIP-Workspace/evidence/vip07_r211_query_processor_contract/probe.py`. It uses the pinned V2 interpreter, exact local processor and checkpoint configs, current installed `Transformer.preprocess()`, synthetic inputs matching the loader call shapes, and a weight-free harness object that supplies only the config/module state needed by preprocessing. The run records zero model loads and zero model inference operations.

Probe results:

| Route | Saved config path | In-memory direct-modality control |
| --- | --- | --- |
| Text `encode_query` preprocessing with resolved `Retrieval-query` prompt `task: search result \| query: ` and task `query` | `ValueError: Cannot use apply_chat_template because this processor does not have a chat template.` | Preprocessing succeeds; input IDs and attention mask are `[1,11]`. This is tokenizer evidence only, not an embedding. |
| Image dict input | Same `ValueError` | Preprocessing succeeds; pixel values `[1,2520,768]`, input IDs/mask `[1,260]`. |
| Ordered video dict input with four synthetic frames and the loader's options (`do_sample_frames=false`, `max_frames=4`, `max_soft_tokens=140`, `add_timestamps=false`) | Same `ValueError` | Preprocessing succeeds with four-frame pixel tensor `[4,1260,768]`, video position IDs `[4,1260,2]`, input IDs/mask `[1,494]`; `num_frames_per_video` is `[1]` in this API output and is not treated as independent four-frame retention evidence. |

The direct-modality control exists only in the probe: it removes the `message` key from an in-memory copy of `modality_config`. It does not edit the pinned checkpoint, runtime, source, or repository profile. Its preprocessing outputs show that the template boundary is the immediate failure point, but they do not show which tokens/tensors the historical campaign consumed or whether direct routing preserves the historical embedding representation. The historical receipt records successful embeddings and a four-frame video preflight observation, but does not preserve consumed model tensors, input token IDs, or library runtime identity. Therefore the control is not accepted as a compatibility adapter and the existing profile fingerprints must not be reused on its basis.

The raw local probe outputs and identities remain outside Git:

| Artifact | SHA-256 |
| --- | --- |
| Probe source | `39979e5749ac462d99cea1dfea8f1f20ce2e161e13bffe32b945c55069f1e215` |
| Probe stdout JSON | `cb579021659b004a2bbc73b2c48753c7e1c4ef7c4e3e87572c322e26af079355` |
| Probe stderr (empty) | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| Inspected official Sentence Transformers 6.1.0 wheel | `eb8122f4d180f552eda26dc3d77e84e8c11dc2b1d456a406b9f24abb70ceeadd` |

The probe emitted a video metadata warning for the synthetic in-memory frames; the loader explicitly supplies sampling/timestamp options, which the probe passed as recorded above. The warning and complete machine-readable outputs remain in the local files.

## Remediation decision

No remediation was applied because the historical implementation/runtime that completed P1.3 is not recoverable from the preserved evidence, and the direct-modality control has not demonstrated embedding-level equivalence or the exact historical preprocessing contract. Generic template injection, dropping `Retrieval-query`, arbitrary `encode()` substitution, checkpoint mutation, and speculative whole-stack upgrades remain rejected by R211. A V3 lock is not justified by these findings alone.

The next evidence needed to justify a correction is a reproducible comparison of the actual historical library/custom-processor contract against the current runtime, including effective prompt, tokenization, image/video preprocessing, and ordered-frame retention. If that contract cannot be recovered, return the compatibility evidence for Architect adjudication rather than labeling the in-memory control as a fix. No third model load is authorized under R211.

## Owner delegation amendment

As explicitly directed by R211, the permanent [Lead Controller Continuity Protocol](../../project/LEAD_CONTROLLER_CONTINUITY_PROTOCOL.md) now records Yusuf's standing prospective delegation. The Principal Architect may issue exact bounded offline qualification and justified remediation releases for the already pinned local model without seeking another personal Owner confirmation. This does not authorize an operation by itself, remove attempt-specific scope/identity/ceilings/evidence requirements, or expand unrelated operational boundaries.
