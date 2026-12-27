# OP05-D1 B12 entrypoint receipt

**Disposition:** Engineering candidate prepared; B12 remains unexecuted pending independent review and parent preflight.

## Lane identity

- Lane: `OP05-D1`
- Branch: `codex/op05-d1-b12-entrypoint`
- Authorized base: `c477a524154095be8a1f256351588beb9529a895`
- Base tree: `d03bc325071c5d097fb7889a7d253c25cf4eb78b`
- Base parent: `aebc291418d66e65934ab5739f57d356d2d341cb`
- Authority: Co-Owner release `VIP-CODEX-OP05-RUL-004`

## History finding

`git log --all -- scripts/vip-eg2-direct-modality-qualification.py` found the entrypoint in `ea9578747`, followed by changes through `50544d419`. The latest historical file is an R212/R213 experimental runner: its own receipt status is `EXPERIMENTAL_EMBEDDINGS_GENERATED_NOT_QUALIFIED`, and its CLI uses the retired identity path. It is not suitable to restore as the R221/R223 qualification entrypoint. The lane implements a small offline wrapper around the current `vip_fvs.eg2_qualification` authority path instead.

## Changes

- `scripts/vip-eg2-direct-modality-qualification.py` forwards arguments unchanged to the qualification module and sets child-process offline flags.
- `src/vip_fvs/eg2_qualification.py` now verifies the exact four-file implementation digest set, including the observer, and refuses missing, symlinked, or changed files before qualification proceeds.
- `tests/scripts/test_vip_eg2_direct_modality_qualification_entrypoint.py` covers forwarding, offline flags, and failure propagation without starting the child process.
- `tests/vip_fvs/unit/test_r221_source_binding.py` covers exact source bytes, digest mismatch, missing observer, one-shot B12 claim consumption, replay refusal, and release mismatch refusal.
- `tests/vip_fvs/unit/test_eg2_candidate_identity.py` now checks `source_tree` mismatch as well as `source_commit` mismatch before loader entry.

## Verification

- Python: 3.13.18, invoked through `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`.
- Pytest: 8.3.3 from `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/lib/python3.13/site-packages/pytest/__init__.py`.
- Imported implementation paths resolved to this lane: `src/vip_fvs/eg2_qualification.py` and `src/vip_fvs/eg2_candidate_identity.py`.
- Entry-point and new source/claim tests: **5 passed**.
- Focused candidate identity tests: **16 passed, 29 deselected**.
- `git diff --check`: passed.
- The new entrypoint and digest tests first failed because the required script/helper were absent, then passed after implementation.

The tests use synthetic files and authority records. They performed no model load, MPS probe, protected-media access, network/provider call, or environment installation/mutation. The loader remains unchanged at `local_files_only=True`. The prior OP05-D ledger records effective `trust_remote_code=False` for the locked SentenceTransformer 6.3.0 constructor; this test environment does not have SentenceTransformers installed, so this lane did not repeat that runtime-signature check.

## Boundary

No qualification was launched. No merge, push, canonical branch update, or CodeScene run occurred. The candidate still requires independent review and parent preflight before any B12 execution.
