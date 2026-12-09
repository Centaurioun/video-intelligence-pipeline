# R207 — EG2 Processor Dependency Closure

## Disposition

`READY_FOR_R207_DEPENDENCY_CLOSURE_AND_MODEL_RETRY_REVIEW`

The approved processor dependency is installed in a separate hash-locked successor runtime. The pinned local processor constructs and preprocesses synthetic image and video inputs offline. No model object was constructed, no model weights were loaded, and no inference was performed. This result does not qualify EmbeddingGemma 2 inference, POINT or VIDEO_WINDOW retrieval, semantic quality, real-media behavior, or the ballet query.

## Scope and authority

- Task: `VIP07-R207-EG2-PROCESSOR-DEPENDENCY-CLOSURE`.
- Active Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`.
- Exact R207 base: `39dc6860304848af2bcfa24040c71638261f15e6`.
- Execution branch: `codex/vip07-r193-runtime-readiness-20261209`.
- Writable paths are limited to the new v2 requirements/configuration, the runtime bootstrap and its focused tests, this runtime-foundation document, and the R207 report, manifest, and receipt.
- R207 authorizes a new isolated dependency environment, the pinned Python version and model checkpoint identity, official public PyPI retrieval, and a processor-only local synthetic probe. It explicitly does not authorize model loading or inference.

## Dependency decision

R201's one authorized EG2 model attempt stopped in `AutoProcessor` construction because the existing exact 48-package lock had no TorchVision dependency. R207 closes this processor dependency only in an opt-in v2 runtime; the v1 lock and registry binding remain intact.

- Added only `torchvision==0.29.2` to the inherited 48 locked package versions.
- The resulting lock has 49 packages; comparison against v1 confirmed every inherited version is unchanged.
- New lock SHA-256: `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- New runtime ID: `eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- Registry key: `eg2_runtime_v2`.
- Python remains CPython 3.13.18; PyTorch remains 2.15.0; the existing model revision and artifact identity are unchanged.
- Exact platform wheel metadata from PyPI identifies a `py3-none-macosx_14_0_arm64` wheel. The lock compiler used `MACOSX_DEPLOYMENT_TARGET=14.0` for v2 platform resolution and installation. No system-wide change was made.
- Primary compatibility evidence: [TorchVision 0.29.2 release notes](https://github.com/pytorch/vision/releases/tag/v0.29.2) state compatibility with PyTorch 2.14 and later; [official PyPI 0.29.2 metadata](https://pypi.org/pypi/torchvision/0.29.2/json) provides the exact macOS arm64 wheel metadata and artifact SHA-256. The installed lock itself remains the environment's package authority.

## Execution and verification

The persistent uv cache was reused. The controlled bootstrap ran from this execution worktree using the existing pinned CPython 3.13.18 interpreter and a restricted `env -i` parent environment. The invocation was `scripts/vip-runtime-bootstrap.py --profile v2 --recover`; its machine-local interpreter path and complete output remain outside Git.

Final command exit: `0`; result: `READY_MODEL_FREE`; environment result: `ENV_READY_MODEL_FREE`; processor result: `PROCESSOR_READY_MODEL_FREE`. The bootstrap's v2 verification passed exact lock/package identity, `uv pip check`, Python imports, TorchVision native extension availability, and MPS built/available checks. It used the exact existing locally verified model directory only as the processor-config source, with Hugging Face and Transformers offline flags and `local_files_only=True`.

Processor observations:

- One generated 224×224 RGB image was preprocessed to shape `[1, 2520, 768]`, dtype `torch.float32`.
- Four generated 224×224 RGB frames in input order were preprocessed to shape `[4, 1260, 768]`, dtype `torch.float32`.
- Both outputs were checked finite. No source media was opened.
- `SentenceTransformer(...)`, weight access, model construction, forward pass, and retrieval/indexing were not performed.

The machine-local v2 registry entry was atomically published only after environment and processor checks; the v1 key and entry were read back unchanged. The published v2 record is `ENV_READY_MODEL_FREE` and binds the exact v2 lock digest. Local full bootstrap JSON, stderr, and the failed-attempt markers remain outside Git; their SHA-256 commitments are in the manifest and local attempt-history file.

## Bounded debugging record

The first integration pass exposed three code-path defects before a completed processor probe: an absent v2 key was treated as a preexisting identity mismatch; a newly created environment lacked the lock identity when recorded; and the recovery result shape was missing the interpreter field. A subsequent ready run exposed that discovery of an already verified v2 environment did not publish its registry entry. Each defect was fixed within the authorized bootstrap/test paths. The successful repeated run now reuses the verified environment, completes processor checks, and publishes the separate v2 key with `ENV_READY_MODEL_FREE`. Incomplete attempt markers were preserved outside Git; no cleanup was performed.

## Verification and repository evidence

- `python -m unittest tests.scripts.test_vip_runtime_bootstrap -q`: 37 tests passed.
- `python -m py_compile scripts/vip-runtime-bootstrap.py tests/scripts/test_vip_runtime_bootstrap.py`: passed.
- `git diff --check`: passed.
- Final focused command: `READY_MODEL_FREE`, no model load or inference.
- Candidate source/config/docs and signed receipt are preserved in the execution branch; the receipt records exact candidate and publication readback SHAs.

## Boundaries that remain

This is a dependency and processor-preflight result only. It supplies no evidence for model forward execution, bfloat16/MPS model compatibility, embeddings, index persistence, POINT or VIDEO_WINDOW retrieval, ranking, usefulness, real-world qualification, protected archive access, production use, or Gate promotion. No model retry is included in this R207 work. A fresh Architect directive is required before any later model-load attempt.
