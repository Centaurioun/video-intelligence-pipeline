# R195 Persistent Runtime Foundation — Controller Report

- Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`
- Directive: Owner R195-C; Architect release R195-D (`LOCAL_ASSET_DISCOVERY_ACCEPTED / PHASES_2_TO_4_AUTHORIZED`)
- Date: 2026-12-09
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`
- Candidate base at start: `0afee4a10c706405293d27984042872e75ce3fd0` (tree `3e55ee95ab933025081dc496f317d1561efe7982`)
- Live refs observed: canonical `main` and `origin/main` `8b726fdb38835b808deddf6a654b22575abb3889`; authorized recovery engineering branch `007c25186501ae9e0d047733686315e66c1deced`; execution branch `0afee4a10c706405293d27984042872e75ce3fd0`.
- Writable repository scope: this directory only. Runtime resources are outside Git worktrees.

## Disposition

**`READY_FOR_R195_PERSISTENT_RUNTIME_ADJUDICATION`** — the exact native EG2 artifacts and an isolated model-free CPython 3.13.18 / PyTorch-MPS environment are now discoverable from a persistent machine-local registry. The local bootstrap recovers a missing routine dependency into a new versioned environment, verifies before publication, and preserves the previous registry target on failed provisioning. The Architect still adjudicates permanent repository adoption. This disposition does not claim a current model load, retrieval pilot, video route, semantic quality, or real-media qualification.

## Artifact recovery

The Owner-supplied `/Users/yusuf/embeddinggemma-2-onnx` directory was preserved. Its manifest identifies `onnx-community/embeddinggemma-2-ONNX@daa72c51243991dfcaf9f9137d2c573d8f7790c0`, Q4 ONNX, text-only, 768 dimensions. Its ten manifest-listed files were independently checked against local size/SHA-256; official pinned-revision metadata was checked for the repository files. It is registered in place as `ARTIFACT_VERIFIED`, separately from the native serving route. Its prior CPU-only synthetic smoke is manifest evidence, not a current check or VIP route qualification; WebGPU remains unverified.

The native route uses `google/embeddinggemma-2@f9972ac22e696a105c482202646979e33e4b5a1e`. The official Hugging Face revision API returned that exact repository and commit and enumerated all twelve allowlisted paths. The four exact P1.3-matching local files were reused: `config_sentence_transformers.json`, `processor_config.json`, `tokenizer.json`, and `tokenizer_config.json`. Eight files were fetched from the pinned revision: `config.json`, `model.safetensors`, `modules.json`, `preprocessor_config.json`, `sentence_bert_config.json`, `tokenizer.model`, `1_Pooling/config.json`, and `2_Normalize/config.json`. Each file size and SHA-256 matched its preserved P1.3 observed digest; the two pinned SHA-256 commitments also matched. The actual repository canonicalizer produced the required twelve-file digest `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`. Publication was a same-volume rename from staging to the immutable revision path. No historical receipt, digest, revision pin, or admission check was modified.

Persistent native model path: `/Users/yusuf/VIP-Workspace/runtime/models/embeddinggemma-2/f9972ac22e696a105c482202646979e33e4b5a1e/safetensors`. The model inventory is 1,525,786,076 bytes: four reused files (32,175,462 bytes) and eight fetched files (1,493,610,614 bytes). This is exact-artifact acquisition evidence; it does not establish independent upstream authenticity or runtime qualification.

## Runtime and recovery

The exact existing CPython 3.13.18 interpreter was used. A first 47-package model-free environment exposed a missing project import prerequisite: importing `vip_fvs` from the current worktree consistently stopped at `ModuleNotFoundError: PIL`. Rather than mutate that environment, Pillow was added to the input and a second immutable 48-package hash-locked environment was built. The first environment and pre-existing Python 3.14 environments remain preserved.

Selected environment identity:

- Interpreter: CPython 3.13.18, Darwin arm64.
- Environment: `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`.
- Runtime stack: torch 2.15.0, Sentence Transformers 6.3.0, Transformers 5.27.0, tokenizers 0.23.3, safetensors 0.8.0, Pillow 13.0.0, NumPy 2.5.5, huggingface-hub 2.6.0.
- Dependency lock SHA-256: `e9800cde9a91ece783cc2eb3aff57b7fa999167cb923309e5fb7f2363437b000`; 48 resolved packages and supported artifact hashes are recorded in the local lock and portable manifest.
- Model-free imports passed; `uv pip check` reports all packages compatible. PyTorch reports MPS built and available. No model weights were loaded and no inference or bfloat16 operation was run.

The persistent local root is `/Users/yusuf/VIP-Workspace/runtime/`, with versioned models/environments, uv cache, registry, staging, bootstrap, and the serialized `ENV_ADMIN` lock directory. Existing environments and model sources were preserved. The root was not added to Git. The portable resource manifest avoids machine-specific absolute paths; the local registry holds resolved paths.

`runtime/bin/vip-runtime-bootstrap.py` was invoked from the runtime root and from `/tmp`. Repeated invocations returned `ENV_READY_MODEL_FREE` with the same resource IDs and did not change the registry. A disposable configuration pointing at the preserved pre-Pillow environment recovered offline into a separate versioned runtime using the exact 48-package lock and `UV_OFFLINE=1`; the disposable registry was atomically advanced only after verification. A bad expected artifact digest was rejected without recovery. An x86_64 runtime declaration on arm64 was rejected. A deliberately malformed lock left its prior registry target unchanged and recorded an `INCOMPLETE` candidate under disposable staging. No shared qualified environment was damaged.

A fresh offline reconstruction of the selected environment from the persistent uv cache installed all 48 packages and passed `uv pip check`. Two separate worktree invocations imported `vip_fvs` from their own `src` trees while sharing the persistent interpreter; neither used an editable package install. The worktrees were the original checkout and the current execution worktree.

## Tokenizer-warning applicability

With Hugging Face and Transformers offline flags set, the selected local files loaded a `GemmaTokenizer` (no model weights) with vocabulary size 262,144, BOS ID 2, EOS ID 1; IDs 49,406 and 49,407 resolved to valid tokens, and no tokenizer warning was emitted. The historical PR #325 BOS/EOS discrepancy belongs to the SigLIP2 context and is not evidence of an EG2 warning. Its effect on the historical SigLIP2 retrieval result remains `NOT_OBSERVED`.

## Remaining adjudication and limits

The Architect's path-specific grant is still required before repository-level bootstrap automation or portable governance changes. The local bootstrap demonstrates environment discovery, exact-lock dependency recovery, idempotent checks, artifact/runtime mismatch rejection, failed-candidate isolation, and offline environment reconstruction. Missing-model recovery is not implemented in this local bootstrap; the exact approved native model is currently present and verified. Any future missing/corrupt artifact condition must stop rather than substitute; recover only from the same approved revision and commitments under the Owner's standing authority.

The current MPS availability check is not proof that the EmbeddingGemma model loads or operates in bfloat16. No model loading/inference, real/protected media access, indexing, provider/cloud call, real retrieval, or evaluation occurred. The ballet query and `Text → VIDEO_WINDOW` route remain unqualified. R191 real-evaluation-authority blockers remain separate from this runtime work.
