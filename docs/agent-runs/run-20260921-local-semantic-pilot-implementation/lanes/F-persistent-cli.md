# Lane F-persistent-cli — persistent local index/query CLI

run_id=run-20260921-local-semantic-pilot-implementation
lane_id=F-persistent-cli
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-pilot-lanes/F-persistent-cli
branch=agent/run-20260921-local-semantic-pilot-implementation/F-persistent-cli
base_sha=9e421c36f6fca144dd839a87843182a83e74c6d6
write_mode=CANDIDATE_WRITE
allowed_write_paths=experiments/persistent_local_index/cli.py,docs/agent-runs/run-20260921-local-semantic-pilot-implementation/lanes/F-persistent-cli.md

## Preflight

- `git status --short --branch`: clean branch at the assigned base before edits.
- Effective lane policy: VERIFIED EFFECTIVE `gpt-5.6-luna` / `medium`.
- Historical source used for restoration: commit `c860b92e` (`experiments/persistent_local_index/cli.py`).
- No model loading, media decoding, provider request, network access, or source-media mutation was performed.

## Changes

Restored the bounded `persistent_local_index` CLI with explicit `index` and
`query` subcommands. Indexing requires `--input`, `--index-root`, model root,
weights digest, device, and explicit identity/revision fields; it emits a JSON
summary and delegates source lifecycle behavior to `index_inputs`. Querying
enumerates persisted manifests, selects a compatible generation, uses its
pinned sampling policy, embeds text only, and emits JSON hits with measured PTS
provenance. The hidden fake embedder remains available only for synthetic tests.

The implementation preserves explicit identity and fails closed for missing
inputs/generations, incompatible spaces, unsupported devices, and unavailable
MPS; it does not infer input media or execute a model/media path when the fake
test seam is selected.

## Checks

- `python3 -m py_compile experiments/persistent_local_index/cli.py` — PASS.
- `git diff --check` — PASS.
- `pytest` collection — NOT RUN: `pytest` is not installed on this host (`zsh: command not found: pytest`).

## Verdict

COMPLETE — candidate changes are bounded to the assigned CLI and this memo,
ready for parent verification/integration after commit inspection.
