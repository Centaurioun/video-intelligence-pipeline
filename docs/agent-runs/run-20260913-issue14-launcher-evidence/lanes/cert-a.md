# Issue #14 CERT-A — preservation/spec certification

## Preflight tuple

repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-cert-a
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-cert-a
branch=detached (HEAD)
base_sha=e9a51b955900e8a2d0bc4bd9d28c95cadda8a45b
head_sha=e9a51b955900e8a2d0bc4bd9d28c95cadda8a45b
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-issue14-launcher-evidence/lanes/cert-a.md

run_id=run-20260913-issue14-launcher-evidence
lane_id=cert-a
effective_model=gpt-5.6-luna
reasoning=medium

## Scope and evidence

Reviewed P0/R2/R3 preservation and specification surfaces at the immutable
base: `src/gate0/run_state.py`, `src/gate0/stages/lifecycle.py`,
`src/gate0/contracts/validator.py`, `scripts/verify-gate0.py`, the 13-file
semantic-closure fixture, the stage-order/semantic-closure tests, and the
approved `config/gate0/default.json` plus `schemas/gate0/registry.json`.

The Issue #14 delta relative to `origin/main` is limited to the launcher
evidence ledger, `src/gate0/launcher_attestation.py`, and its unit test. No
config, schema, source-media, external, provider, or later-gate surface was
changed. The registry enumerates exactly the approved 13 result owners, and
the T00 sandbox config remains a control input rather than a 14th result.

## Checks run

- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/unit/test_run_state.py tests/gate0/integration/test_cli_repeatability.py tests/gate0/integration/test_verifier_semantic_closure.py tests/gate0/integration/test_synthetic_acceptance.py -q` — **36 passed**.
- `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest -q` — **179 passed**.
- Approved verifier projection with `--config --digests --schemas --foreign-keys --artifact-count=13 --manifest-closure --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts --no-provider` against the checked-in semantic fixture — **PASS** for every requested projection, including `artifact_count=13`, `foreign_keys=PASS`, `manifest_closure=PASS`, and `schemas=PASS`.
- Direct stage-order probe over all immediate predecessor pairs — **PASS**; `repeat` remains outside `STAGE_ORDER`, malformed/cross-run/unfinished predecessors and terminal re-entry are fail-closed by tests.
- `py_compile` for run-state, lifecycle, semantic validator, and verifier plus `git diff --check` — **PASS**.

## Findings

### P0 preservation — PASS

The source-preservation/no-provider boundary is intact. The Issue #14 commit
does not alter source custody, external/reference-pack content, provider
selection, network policy, or later-gate surfaces. The launcher change remains
local and fail-closed; actual Linux sandbox execution is not claimed and stays
`NOT_OBSERVED`.

### R2 ordered-stage enforcement — PASS

`STAGE_ORDER` and `STAGE_PREDECESSOR` are a single shared authority. The CLI
consults durable manifest state before each non-repeat stage; only a successful
immediate predecessor permits advancement. Malformed/cross-run transitions,
unfinished predecessor states, terminal stage re-entry, and `prepare` history
re-entry are rejected. `repeat` is handled as a post-report read-only operation
and is not admitted as a pipeline stage.

### R3 semantic closure — PASS

The verifier requires a candidate-backed, typed closure for all 13 artifact
envelopes and dependency digests, sorted invalidation membership digests,
tombstone availability, target-slot uniqueness, representation-to-sampling
digest binding, and all four child-network sentinel protocols. Sentinel events
must join an existing `preflight` attempt, and the complete sandbox attestation
field set is required. The committed mutation tests for wrong dependency
digest, missing sentinel protocol, non-preflight sentinel attempt, incomplete
sandbox attestation, and extra result file all fail closed.

## Verdict

`PASS` — preservation/spec, P0/R2/R3, ordered-stage enforcement, semantic
closure, exact 13-artifact cardinality, approved unchanged config/schema, and
regression checks are certifiable at the supplied SHA.

## Blockers / NOT_OBSERVED

No in-scope blockers. Actual `/usr/bin/bwrap` + `/usr/bin/python3.11` child
execution remains `NOT_OBSERVED` by the approved local/synthetic scope and is
not a certification failure.

candidate_head_sha=e9a51b955900e8a2d0bc4bd9d28c95cadda8a45b
memo_commit_sha=reported in compact handoff after commit
