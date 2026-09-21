# V4 evidence/probe cross-binding RED lane

- Lane: `v4_evidence_red`
- Base SHA: `3c7582ff325115129ad58f7baf9e8da149417f69`
- Executor policy: `gpt-5.6-luna`, reasoning `medium`
- Write scope: `tests/vip_fvs/adversarial/test_v4_refinement_evidence.py` and this memo only

## Scope

Added adversarial RED contracts for `build_real_edit_plan`:

1. A post-review mutation of an evidence-bearing refinement projection (`method.derivation`) must not remain valid under the sealed `evidence_digest`.
2. Mutations of the authoritative refinement's `source_probe_digest` or `source_probe_artifact_ref` must be refused because the source probe must remain cross-bound to the reviewed bundle.

The tests use the existing generated MP4 fixture and sealed review-bundle helper; they do not access archive media or providers.

## Verification

Command:

```text
PYTHONPATH=/tmp/vip-v4-evidence-red/src:/tmp/vip-v4-evidence-red:/tmp/vip-v4-evidence-red/experiments uv run --with pytest --with numpy --with pillow pytest -q tests/vip_fvs/adversarial/test_v4_refinement_evidence.py
```

Observed result at the V3 base: `3 failed` (all newly added tests), each failing with `Failed: DID NOT RAISE ValueError`. This is the intended RED state demonstrating the current implementation accepts each forged/mutated artifact.

