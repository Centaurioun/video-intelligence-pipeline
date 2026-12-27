# OP05-D1 B12 entrypoint receipt

**Disposition:** Engineering candidate prepared; B12 remains unexecuted pending a fresh independent Critic review and parent preflight.

## Lane identity

- Lane: `OP05-D1`
- Branch: `codex/op05-d1-b12-entrypoint`
- Authorized base: `c477a524154095be8a1f256351588beb9529a895`
- Base tree: `d03bc325071c5d097fb7889a7d253c25cf4eb78b`
- Base parent: `aebc291418d66e65934ab5739f57d356d2d341cb`
- Authority: Co-Owner release `VIP-CODEX-OP05-RUL-004`

## History finding

`git log --all -- scripts/vip-eg2-direct-modality-qualification.py` found the entrypoint in `ea9578747`, followed by changes through `50544d419`. The latest historical file is an R212/R213 experimental runner: its own receipt status is `EXPERIMENTAL_EMBEDDINGS_GENERATED_NOT_QUALIFIED`, and its CLI uses the retired identity path. It is not suitable to restore as the R221/R223 qualification entrypoint. The lane implements a small offline wrapper around the current `vip_fvs.eg2_qualification` authority path instead.

## Independent Critic finding and correction

The first D1 candidate received **REVISE**; RUL-006 confirmed this was a HIGH/P1 gap. The Critic confirmed that the direct qualification loader closure passed `precall_binding` and its digest but omitted `b12_qualification_binding`; the B12 one-shot consumer therefore existed only as a separate helper test and could not guard that path's constructor.

The correction keeps candidate validation in `run_bounded_eg2_qualification` and passes only the separate B12 binding to the exclusive model loader. The runner now requires externally pinned B12 binding and authority digests for actual qualification, checks that the B12 harness digest equals the candidate observer bytes, and wraps the qualification call in the B12 authority scope. The existing loader consumes the durable one-shot marker immediately before its physical constructor call. Ordinary V2 build authority code was not changed.

## Changes

- `scripts/vip-eg2-direct-modality-qualification.py` forwards arguments unchanged to the qualification module and sets child-process offline flags.
- `src/vip_fvs/eg2_qualification.py` now verifies the exact four-file implementation digest set, including the observer, and refuses missing, symlinked, or changed files before qualification proceeds.
- `tests/scripts/test_vip_eg2_direct_modality_qualification_entrypoint.py` covers forwarding, offline flags, and failure propagation without starting the child process.
- `tests/vip_fvs/unit/test_r221_source_binding.py` covers exact source bytes, digest mismatch, missing observer, one-shot B12 claim consumption, replay refusal, and release mismatch refusal.
- `tests/vip_fvs/unit/test_eg2_candidate_identity.py` now checks `source_tree` mismatch as well as `source_commit` mismatch before loader entry.
- `tests/vip_fvs/unit/test_r221_source_binding.py` now proves direct-runner wiring, B12 binding digest/harness matching, one-shot marker presence at a stub constructor, mismatch/replay refusal before construction, and no model entry.

## Verification

- Python: 3.13.18, invoked through `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python`.
- Pytest: 8.3.3 from `/Users/yusuf/Repos/video-intelligence-pipeline/.venv/lib/python3.13/site-packages/pytest/__init__.py`.
- Imported implementation paths resolved to this lane: `src/vip_fvs/eg2_qualification.py` and `src/vip_fvs/eg2_candidate_identity.py`.
- Entry-point and new source/claim tests: **5 passed**.
- Focused candidate identity tests: **16 passed, 29 deselected**.
- After the Critic correction, entrypoint/source-binding, candidate identity, and ordinary-build loader suites: **72 passed**.
- `git diff --check`: passed.
- RED command (1 expected failure: `precall_binding` was present and the B12 loader keyword was absent):
  `PYTHONPATH=/private/tmp/vip-op05-d1-b12-entrypoint/src:/private/tmp/vip-op05-d1-b12-entrypoint/experiments:/private/tmp/vip-op05-d1-b12-entrypoint/scripts PYTHONDONTWRITEBYTECODE=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider -q tests/vip_fvs/unit/test_r221_source_binding.py::test_actual_direct_modality_path_passes_b12_claim_to_exclusive_loader_boundary`
- GREEN command (72 passed):
  `PYTHONPATH=/private/tmp/vip-op05-d1-b12-entrypoint/src:/private/tmp/vip-op05-d1-b12-entrypoint/experiments:/private/tmp/vip-op05-d1-b12-entrypoint/scripts PYTHONDONTWRITEBYTECODE=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -p no:cacheprovider -q tests/vip_fvs/unit/test_r221_source_binding.py tests/scripts/test_vip_eg2_direct_modality_qualification_entrypoint.py tests/vip_fvs/unit/test_eg2_candidate_identity.py tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py`

The tests use synthetic files, authority records, and constructor doubles; they performed no real model load, MPS probe, protected-media access, network/provider call, or environment installation/mutation. The physical loader code is unchanged and still passes `local_files_only=True`. The prior OP05-D ledger records effective `trust_remote_code=False` for the locked SentenceTransformer 6.3.0 constructor; this test environment does not have SentenceTransformers installed, so this lane did not repeat that runtime-signature check. No B12 binding or authority files were supplied to this lane, so the new actual-qualification command path was not launched.

## Boundary

No qualification was launched. No merge, push, canonical branch update, or CodeScene run occurred. The candidate still requires independent review and parent preflight before any B12 execution.
