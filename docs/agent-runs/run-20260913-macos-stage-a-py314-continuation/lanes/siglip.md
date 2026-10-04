# SigLIP lane memo

repository_root=/tmp/vip-lane-siglip
worktree_path=/tmp/vip-lane-siglip
branch=agent/run-20260913-macos-stage-a-py314-continuation/siglip
base_sha=4908ae37725e5e4428152db9fc77470424337e83
head_sha=4908ae37725e5e4428152db9fc77470424337e83
write_mode=CANDIDATE_WRITE
allowed_write_paths=src/gate0/adapters/siglip_local.py,tests/gate0/unit/test_siglip_local.py,docs/agent-runs/run-20260913-macos-stage-a-py314-continuation/lanes/siglip.md

Run: run-20260913-macos-stage-a-py314-continuation
Lane: siglip
Model/reasoning: gpt-5.6-luna / medium

## Scope and evidence

Inspected the existing `EmbeddingAdapter`/`EmbeddingResult` seam and the
approved continuation plan. Historical SigLIP lane evidence was PARKED only
because the old 3.11 environment was unavailable; it was not reused as
certification evidence.

### TDD

RED: `PYTHONPATH=src python3 -m pytest tests/gate0/unit/test_siglip_local.py -q`
could not start because this lane's host interpreter has no pytest
(`No module named pytest`). This is a legitimate environment failure, not a
fabricated RED assertion. The tests were written before implementation.

GREEN/static: `python3 -m compileall -q src/gate0/adapters/siglip_local.py
tests/gate0/unit/test_siglip_local.py` passed; `git diff --check` passed. A
dependency-free seam smoke using a tensor fake passed, including exact
`.pooler_output` extraction and missing-output failure closure. Full pytest
GREEN remains to be run under the authoritative Stage-A CPython 3.14.7 venv.

### Implementation

`LocalSiglipEmbeddingAdapter` provides `load_cpu` and the existing
`embed(kind, value) -> EmbeddingResult` seam. Loading requires an absolute
local model root, verifies `model.safetensors` before construction, forces
offline/local-only Transformers loading with `trust_remote_code=False` and
`use_safetensors=True`, then moves/evaluates the model on CPU. Text and image
paths call the frozen 5.17 feature methods and extract only
`.pooler_output`; missing, non-tensor, non-CPU, non-finite, and zero outputs
fail closed with named reasons. Input kind/type validation is explicit.

### Candidate

Changed paths: `src/gate0/adapters/siglip_local.py`,
`tests/gate0/unit/test_siglip_local.py`, this memo. No runtime, model, wheel,
cache, or binary assets were created.
