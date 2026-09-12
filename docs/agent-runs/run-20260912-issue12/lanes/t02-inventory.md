# T02 inventory lane memo

## Preflight tuple

- RUN_ID: run-20260912-issue12
- LANE_ID: t02-inventory
- TASK: T02 inventory and authorization behavior
- BASE_SHA: 0c557d38723d953c6ef6091d1b141d18ab669d89
- BRANCH: agent/run-20260912-issue12/t02
- EFFECTIVE_MODEL: gpt-5.6-luna
- REASONING_EFFORT: medium
- WORKTREE: /private/tmp/issue12-t02
- WRITE_MODE: candidate-write
- EXCLUSIVE_WRITE_PATHS: src/gate0/inventory.py, src/gate0/policy.py, src/gate0/stages/prepare.py, src/gate0/stages/inventory.py, tests/gate0/integration/test_inventory_policy.py, tests/gate0/fixtures/golden/inventory.json, docs/agent-runs/run-20260912-issue12/lanes/t02-inventory.md
- NETWORK: forbidden
- MODEL_PROVIDER_CLOUD: forbidden
- REAL_ARCHIVE_MEDIA: forbidden
- DEPENDENCY_CHANGES: forbidden

## Status

COMPLETE

## Read scope and decisions

Read `docs/INDEX.md`, `AGENTS.md`, the T02 card in
`docs/plans/2026-09-12-gate0-implementation.md`, the shared policy/inventory
typed boundaries, `docs/implementation-spec-v1.1.1-erratum.md`, and the
source/discovery/policy schemas. T02 owns read-only local inventory and the
discovery-purpose policy record. Discovery HASH and PROBE are mapped to the
DISCOVER purpose; processing/cache/projection require a separate decision.

## TDD evidence

- RED: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_inventory_policy.py -q` failed at collection with `ModuleNotFoundError: gate0.inventory`.
- GREEN: same command passed `7 passed` after minimal implementation.
- REFACTOR/regression: removed non-schema inventory payload fields while retaining resolved stream metadata in typed `InventoryPayload`; `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` passed `48 passed`.
- Static checks: `git diff --check` passed; `compileall` passed.
- Exact verifier command attempted: `scripts/verify-gate0.py --inventory --source-immutable --selected-stream`; repository verifier rejected these flags because this checkout's script only exposes T01 checks (`--config`, `--digests`, `--schemas`, `--foreign-keys`, `--artifact-count`).

## Implemented behavior

`policy.py` defines immutable `PolicyDecision` and closed `PolicyUseContext`,
with fail-closed `require_allow`: operation-to-purpose mapping, decision,
expiry, revocation, scope, artifact, provider, retention, and egress digest
checks. `inventory.py` provides injectable synthetic `ProbeEvidence` and
`SourceOccurrence`, deterministic content/probe/record/inventory digests,
read-only source handling, custody preservation, and configured/unique versus
ambiguous selected-stream resolution. `stages/prepare.py` performs in-memory
initialization only. `stages/inventory.py` publishes policy first and then
discovery artifacts through atomic replacement when an output root is given.

## Candidate files

`src/gate0/inventory.py`, `src/gate0/policy.py`,
`src/gate0/stages/prepare.py`, `src/gate0/stages/inventory.py`,
`tests/gate0/integration/test_inventory_policy.py`,
`tests/gate0/fixtures/golden/inventory.json`.

## Blockers / NOT_OBSERVED

No real archive/media, model/provider, cloud, or network behavior was used.
The repository verifier has no T02 flags in this base, so the requested
inventory verifier result is NOT_OBSERVED. Cross-task artifact envelope and
shared `StageResult` integration remain for canonical T01/main integration.

## Handoff

Candidate implementation is ready for main-agent review and cherry-pick.

## Fix round 1 report

Review findings addressed:

1. Added typed `RevisionRef` with non-null resolved `selected_stream_index`
   and `selection_source`; `InventoryPayload.revision_refs` is the downstream
   handoff, while the schema-constrained source record remains closed.
2. Added fail-closed pre-publication checks for DISCOVER purpose, exact
   discovery artifact allowlist, complete ordered revision scope, and one
   scalar decision. Publication now stages policy/source/authorization files
   together and replaces them only after all are written, preventing partial
   discovery artifacts on validation/write failure.
3. Retained the exact typed result fields (`stage_status`, `exit_code`,
   `attempt_id`, `output_artifact_refs`, `failure_refs`, `payload`) and removed
   the prior ad-hoc stream-only handoff as the canonical downstream path.

Fix TDD evidence:

- RED: focused test run failed with missing `InventoryPayload.revision_refs`
  and failed non-discovery publication assertion.
- GREEN: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_inventory_policy.py -q` → `8 passed`.
- Regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → `49 passed`.
- `git diff --check` → clean.

## Fix round 2 report (final bounded round)

Addressed the remaining atomic-publication blocker. Replacements now use an
injectable `_replace` seam, snapshot prior destination contents, and restore
all replaced files on any replacement failure; newly created destinations and
directories are removed when the publication began from an absent state.
Pre-publication validation and staging remain before the first replacement.

- RED: focused test failed with `AttributeError` because the replacement seam
  did not yet exist.
- GREEN: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0/integration/test_inventory_policy.py -q` → `9 passed`.
- Regression: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q` → `50 passed`.
- `git diff --check` → clean.
