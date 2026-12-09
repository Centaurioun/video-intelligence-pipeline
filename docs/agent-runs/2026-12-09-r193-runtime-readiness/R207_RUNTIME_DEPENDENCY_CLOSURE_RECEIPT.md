# R207 Runtime Dependency Closure Receipt

## Disposition

`READY_FOR_R207_DEPENDENCY_CLOSURE_AND_MODEL_RETRY_REVIEW`

The R207 processor-dependency closure is complete within its exact scope. The successor runtime is registered under a separate v2 key after all model-free checks passed. No model load or inference was performed.

## Candidate and repository readback

- Active Goal: `VIP07-R193-REAL-WORLD-QUALIFICATION`.
- Task: `VIP07-R207-EG2-PROCESSOR-DEPENDENCY-CLOSURE`.
- Exact base: `39dc6860304848af2bcfa24040c71638261f15e6`.
- Candidate commit: `72cb1e9e2bf4b0d9e7c06a4041e29bb1fc85227a`.
- Candidate tree: `51b235dffe749b3af82404412d5ca57d553a65fc`.
- The candidate is signed; `git verify-commit` passed. It changes only the eight R207-authorized paths listed in the report.
- Before receipt creation, a direct `git ls-remote` readback confirmed `refs/heads/codex/vip07-r193-runtime-readiness-20261209` at the candidate SHA above. The push was a fast-forward from `39dc6860304848af2bcfa24040c71638261f15e6`; no force push was used.
- Canonical `main` remained `8b726fdb38835b808deddf6a654b22575abb3889` locally and remotely. It was not changed or merged.

## Runtime and processor evidence

- V2 runtime: `eg2-mps-py313-macos-arm64-v2-f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- Dependency lock SHA-256: `f2cc0cf598d2f9c27d193a6f8717612687e3d5b2a7990da1e554475254628b8b`.
- `torchvision==0.29.2` is the only added locked package; all previous 48 package versions are unchanged.
- Official TorchVision release compatibility and exact PyPI wheel metadata are linked in the [R207 report](R207_RUNTIME_DEPENDENCY_CLOSURE_REPORT.md).
- Bootstrap: exit `0`, `READY_MODEL_FREE`; environment `ENV_READY_MODEL_FREE`; `uv pip check` reported 49 packages compatible; TorchVision native ops and MPS built/available checks passed.
- Offline local processor: `PROCESSOR_READY_MODEL_FREE`; synthetic image shape `[1, 2520, 768]`; four ordered synthetic frames shape `[4, 1260, 768]`; outputs finite and `torch.float32`.
- Machine-local v2 registry readback: key `eg2_runtime_v2`, status `ENV_READY_MODEL_FREE`, exact lock digest above. Existing `eg2_runtime` v1 entry was unchanged.
- Model load: `NOT_PERFORMED`. Inference: `NOT_PERFORMED`. Media/provider access: `NOT_PERFORMED`.

## Verification and audit

- `python -m unittest tests.scripts.test_vip_runtime_bootstrap -q`: 37 passed.
- `python -m py_compile scripts/vip-runtime-bootstrap.py tests/scripts/test_vip_runtime_bootstrap.py`: passed.
- `git diff --check`: passed.
- `bash scripts/verify-workspace.sh --feature-worktree --expected-head 72cb1e9e2bf4b0d9e7c06a4041e29bb1fc85227a`: passed with one reference-source integrity check `SKIPPED / NOT_OBSERVED` because sources are unavailable in this isolated worktree; development source-authorization control reported `DISABLED_BY_OWNER`.
- `gitleaks git --no-banner --redact --log-opts='HEAD~1..HEAD' .`: one candidate commit scanned; no leaks found.
- Full bootstrap JSON, attempt history, and incomplete-attempt markers remain outside Git. Their commitments are recorded in [R207 resource manifest](R207_RUNTIME_RESOURCE_MANIFEST.json).

## Boundary and next action

R207 does not establish actual EG2 model loading, MPS/bfloat16 inference, embeddings, POINT or VIDEO_WINDOW indexing/retrieval, semantic quality, real-media qualification, or Gate readiness. R201's failed actual-model attempt remains terminally closed and is not repeated here. Await the Principal Architect's next directive.
