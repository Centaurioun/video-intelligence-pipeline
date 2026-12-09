# R213 — Direct Modality Evidence Closure

## Disposition

`READY_FOR_R213_EXPERIMENTAL_REPRESENTATION_REVIEW`

The one conditionally authorized R213 attempt ran once under the pinned V2 runtime. The model loaded once, text/image/video encoding returned normalized finite 768D embeddings, and the video model-entry arguments matched the expected same-runtime preprocessing in shape, grouping, and exact row order. The attempt stayed within all six resource ceilings. This is an experimental synthetic result only; it is not retrieval-quality evidence, a real-world qualification, or production approval. Internal model-layer consumption remains `NOT_OBSERVED`.

## Binding execution identity

- Goal/task: `VIP07-R193-REAL-WORLD-QUALIFICATION` / `VIP07-R213-DIRECT-MODALITY-EVIDENCE-CLOSURE`.
- Branch: `codex/vip07-r193-runtime-readiness-20261209`.
- Signed candidate: `4c15282aba6086ace2ddfc968b9af3d2d40dcb02`; tree `680aa43f2fdabe1f3e6ca50ae53e066122a74400`. The direct remote branch readback matched this SHA before the model invocation.
- Model: pinned EmbeddingGemma 2 revision `f9972ac22e696a105c482202646979e33e4b5a1e`; inventory commitment `2769fd6bf11808a068d036c5acc51a7a245a6dd6e77d00d7a0037960cc1f3e50`.
- Runtime: exact V2 environment; CPython 3.13.18; 49-package set matched exactly; lock SHA-256 `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`; MPS available; configured bfloat16 tensor verified on `mps:0`.
- Lexical interpreter: `/Users/yusuf/VIP-Workspace/runtime/environments/eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b-recovered-1796841074342524000/bin/python`.
- Representation: `vip07-eg2-direct-modality-experimental-v1`, identity SHA-256 `a884b4c5f15a8c48289330d763c1d8c08b77320b3e61876f5bf1f4338ab85865`; unchanged by this instrumentation/evidence correction.
- Campaign: `vip07-r213-eg2-direct-modality-004`; attempt directory `/Users/yusuf/VIP-Workspace/evidence/vip07_r213_evidence_closure/attempt-004`.
- Immutable attempt identity SHA-256: `a519cb1e94bf98c66992ba7de2d1458b9cb43f5a572ea974597fc1b521bc1a0e`.
- Raw experimental receipt SHA-256: `23b1467b24ea3d80a3e3c8aa8f53bc2d22754a05e9528ca3f54638f2a63329f6`.
- Model-free preflight output SHA-256: `3addbf4501bf490a9092701dab92fb4650a7f623bf8394fa3ec438cd43bda282` (zero loads and zero inference operations).
- Offline execution used `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` in a restricted environment. No archive media, provider, product index, persistence integration, production profile, or Gate promotion was used.

## R213 evidence-closure gates

All eight pre-invocation conditions were met:

1. Installed Sentence Transformers dispatch was inspected. `Transformer.forward` invokes the underlying model's bound `forward(**filtered_kwargs)` directly; the previous PyTorch module pre-hook therefore did not fire.
2. A weight-free harness using the installed `Transformer.forward` reproduced the missed hook and retained output with a deterministic stand-in backbone.
3. The corrected instance-level `forward` observer captured the direct call at the actual installed dispatch boundary, with the original arguments, return, and exception behavior preserved.
4. All 15 focused R213/R212 regression tests passed before execution.
5. Text and image embedding summaries are stored immediately after their counted encoder calls; regression coverage confirms earlier evidence survives a later route failure.
6. Frame-order checks compare expected preprocessing with model-entry tensors directly. Tests reject reordered, missing, and duplicated rows; hashing handles bfloat16. The actual run matched all four frame pixel rows and position IDs exactly, with grouping `[4]`.
7. The experimental representation identity remained unchanged. The interpreter, environment prefix, lock digest, exact package set, model inventory, MPS, and bfloat16 checks matched V2.
8. The signed candidate and fresh attempt identity were verified, the attempt directory was absent before launch, and the candidate SHA was confirmed remotely.

## Attempt observations

- Outcome: `EXPERIMENTAL_EMBEDDINGS_GENERATED_NOT_QUALIFIED`.
- Model loads: 1 of 1 allowed. Accounted input units: 4 of 16 (text, image, expected video preprocessing, video encode).
- Prompt: named `Retrieval-query`, effective text `task: search result | query: `.
- Text, image, and video returned finite float32 vectors of shape `[1, 768]`, each with L2 norm approximately 1.0; vector hashes are in the raw receipt.
- One `model_entry_arguments` video observation contained `num_frames_per_video=[4]`; `pixel_values_videos` shape was `[4,1260,768]` and `video_position_ids` shape was `[4,1260,2]`. Each ordered row hash exactly matched expected preprocessing.
- `internal_model_consumption=NOT_OBSERVED`: model-entry arguments establish the call boundary, not attention or deeper-layer use.
- Synthetic cosine diagnostics: text/image `0.5999011993408203`; text/video `0.6098871231079102`. These scores do not establish retrieval quality.
- Observed maximum sampled wall time: 3.43 seconds; peak RSS: 1,408,876,544 bytes; MPS driver memory: 2,685,713,408 bytes; temporary storage: 0 bytes. Limits were 60 seconds, 6 GiB RSS, 8 GiB MPS driver memory, and 64 MiB temporary storage.
- Sentence Transformers source inspected: installed `base/modules/transformer.py`, SHA-256 `e8de322b60c9a358cd5919c30635a1abc09360987006feec039e56ca32c60f3f`; the `auto_model` property is at line 1206 and direct bound-method dispatch at line 1692.

## Verification and evidence locations

- Focused test command: V2 Python with `PYTHONPATH="$REPO/src:$REPO/experiments"`, `-m unittest discover -s "$REPO/tests/scripts" -p 'test_vip_eg2_direct_modality_qualification.py' -v`; result 15/15 passed.
- Workspace verifier: `./scripts/verify-workspace.sh --feature-worktree --expected-head 4c15282aba6086ace2ddfc968b9af3d2d40dcb02`; passed with one `reference-pack source/map integrity` check `SKIPPED / NOT_OBSERVED`. Development source authorization reported `DISABLED_BY_OWNER`.
- Staged gitleaks scan and `git diff --cached --check`: passed before candidate commit.
- Raw receipt: `/Users/yusuf/VIP-Workspace/evidence/vip07_r213_evidence_closure/attempt-004/experimental_receipt.json`.
- Immutable identity: `/Users/yusuf/VIP-Workspace/evidence/vip07_r213_evidence_closure/attempt-004-identity.json`.
- Preflight JSON and logs: `/Users/yusuf/VIP-Workspace/evidence/vip07_r213_evidence_closure/preflight-output.json`, `preflight-stderr.log`.
- Attempt stdout/stderr: `/Users/yusuf/VIP-Workspace/evidence/vip07_r213_evidence_closure/attempt-004-stdout.log`, `attempt-004-stderr.log`.

No additional attempt is authorized by R213. Await the Principal Architect's review and next directive; do not interpret this report as permission for a fifth load or for product integration.
