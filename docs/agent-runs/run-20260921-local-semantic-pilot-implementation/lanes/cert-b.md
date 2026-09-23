# Certification lane cert-b — whole-branch adversarial review

## Identity and preflight

```text
run_id=run-20260921-local-semantic-pilot-implementation
lane_id=cert-b
task=adversarial whole-branch certification: offline/fail-closed model loading, exact authorization, no fake fallback, generation identity, source-native temporal authority
model=VERIFIED EFFECTIVE gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/cert-b
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/cert-b
branch=agent/run-20260921-local-semantic-pilot-implementation/cert-b
base_sha=08fbc67a0b32a1d6841b70809b904f0395948836
head_sha=08fbc67a0b32a1d6841b70809b904f0395948836
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/cert-b.md
```

Preflight passed: the assigned isolated worktree and branch were observed, the
starting HEAD equals the assigned base SHA, and no pre-existing worktree changes
were present. No canonical source, test, schema, fixture, ledger, model, media,
or network state was modified.

## Scope and evidence inspected

Read `docs/INDEX.md`, the current implementation receipt and run ledger, and the
following implementation/test surfaces:

- `experiments/persistent_local_index/local_model.py`, `embedding.py`,
  `model_space.py`, `storage.py`, `search.py`, and `cli.py`;
- `src/gate0/adapters/siglip_local.py`;
- `src/vip_fvs/pilot_authorization.py`, `coordinator.py`,
  `local_semantic.py`, `retrieval_adapter.py`, and `refinement_adapter.py`;
- the local semantic, authorization, model, identity, provenance, and temporal
  adversarial/unit/integration tests and prior run-lane evidence.

## Findings

### F1 — Real runtime loading has a processor/revision TOCTOU gap (P1, load-bearing)

`experiments/persistent_local_index/cli.py` derives a `SemanticSpace` (including
processor digest and a caller-supplied model revision) before calling
`embedding.load_session()`. However, `embedding.load_session()` verifies only the
weights digest before delegating to `gate0.adapters.siglip_local.LocalSiglipEmbeddingAdapter.load_cpu()`.
That adapter passes `revision=""` by default and records
`processor_digest="NOT_OBSERVED"`, `preprocessing_digest="NOT_OBSERVED"`; it does
not revalidate processor bytes or the frozen revision around model construction.
The stronger `local_model.LocalModelSpec`/`validate_local_model` boundary exists,
but is not wired into this real embedding path.

Consequently, a processor/config/revision change after `_build_space()` and
before/inside `load_session()` can leave the generation ID claiming the earlier
identity while the runtime consumes different local assets. This is not a fake
fallback and no mutation was executed here, but it weakens the required exact
generation identity for real local inference. Certification should remain
`NEEDS_WORK` unless the integrator either routes the real loader through the
complete identity boundary or adds an equivalent before/after processor,
revision, and preprocessing revalidation with those values carried into
`SemanticSpace`.

### F2 — OS-level offline/egress proof is not available in this lane (P2 evidence gap)

The reviewed runtime uses `local_files_only=True`, `trust_remote_code=False`,
explicit `HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE`, and has no provider/cloud
fallback branch. Device requests also fail rather than silently falling back from
MPS to CPU. These are structural pass signals. Runtime network denial and
poisoned-environment inheritance were not exercised in this review-only lane;
the earlier offline-analysis memo correctly records that such checks need the
actual launcher/sandbox boundary. Treat this as `NOT_OBSERVED`, not as a claim
that the operating-system egress guarantee was proven.

### F3 — Exact authorization and fake-fallback boundaries are structurally sound

Real-mode coordinator calls validate the owner-supplied authorization envelope
before runtime construction or service dispatch; source path and bytes,
model-root/revision/weights, index root, and output root are rechecked. Missing
or mismatched authorization cannot reach model/decode/index setup. Explicit real
embedding callables and semantic-space identity suppress the compatibility fake
flag, while real-mode runtime construction rejects `runtime.fake`; no provider
or synthetic fallback branch is present. The authorization `runtime_root` field
is retained as an exact required field but is currently not used as a processing
input, so no alternate runtime path is authorized by this code.

### F4 — Generation identity and temporal authority are otherwise well-bound

Generation IDs are deterministic over semantic-space identity and sampling
policy; manifests and SQLite state are checked before read-only query, and
different spaces/generations are rejected rather than mixed. Retrieval outputs
retain integer PTS/timebase/source digest metadata but are explicitly typed as
`semantic_seconds`/`semantic-window` and non-binding. Refinement rehashes the
named source before and after measurement, uses measured source-native PTS and
timebase, forwards selected stream identity, rejects non-integer requested PTS,
and refuses source mutation. No nominal-FPS conversion or semantic timestamp is
promoted to an editorial cut.

## Checks

- `python3 -m compileall -q src/vip_fvs experiments/persistent_local_index` — PASS.
- `git diff --check` — PASS.
- Targeted pytest invocation was attempted without adding dependencies; test
  collection stopped because this isolated environment lacks `numpy`. No model,
  media, provider, network, or dependency-install activity was performed. The
  parent’s already-green suite evidence is therefore not independently repeated
  here.

## Verdict

`NEEDS_WORK`: one load-bearing P1 identity integration gap remains in the real
local embedding path (F1). Authorization, no-fake-fallback structure, generation
separation, and source-native temporal authority pass static adversarial review;
OS-level offline denial remains `NOT_OBSERVED` rather than a failure.

candidate_files_changed=NONE
details_persisted=YES
