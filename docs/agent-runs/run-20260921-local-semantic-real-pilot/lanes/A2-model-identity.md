# Lane A2 — model identity

run_id=run-20260921-local-semantic-real-pilot
lane_id=A2-model-identity
task=read-only verification of the authorized local SigLIP model root, weights digest, and required assets
effective_model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-real-pilot-v1
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-local-semantic-real-pilot-v1
branch=experiment/local-semantic-real-pilot-v1
base_sha=c74a5206bb234b4168a4058d081a7d7bc6d827cf
head_sha=c74a5206bb234b4168a4058d081a7d7bc6d827cf
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A2-model-identity.md

## Scope and evidence

The owner authorization artifact
`docs/authorizations/2026-09-21-kolaj-1-uzun-local-semantic-pilot.json` names
the model root as:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

It binds revision `7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed` and expected
`model.safetensors` SHA-256
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.
The repository model-space contract (`experiments/persistent_local_index/model_space.py`)
requires these processor/config assets:

`config.json`, `preprocessor_config.json`, `tokenizer.json`,
`tokenizer_config.json`, `special_tokens_map.json`, and `spiece.model`.

## Checks run

All checks were read-only; no model loader, runtime, download, network request,
or inference was executed.

```text
root_exists=True
model.safetensors exists=True size=812672320
model.safetensors sha256=2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8
weights_match=True
config.json exists=True size=432
preprocessor_config.json exists=True size=368
tokenizer.json exists=True size=2399357
tokenizer_config.json exists=True size=711
special_tokens_map.json exists=True size=409
spiece.model exists=True (regular file)
```

The root also contains `README.md` and `BIG_VISION_LICENSE.txt`; no repository
copy or mutation of the model bundle was made.

## Findings and disposition

- Authorized model root: **PRESENT**.
- Frozen revision directory: **PRESENT** and matches the authorization path.
- Required processor/config assets: **ALL PRESENT** as regular files.
- `model.safetensors` digest: **MATCHES** the authorized expected SHA-256.
- Model identity verification: **PASS** for this read-only preflight.
- Model loading/execution: **NOT OBSERVED** by design; this lane only verifies
  filesystem identity and asset presence.

candidate_files_changed=docs/agent-runs/run-20260921-local-semantic-real-pilot/lanes/A2-model-identity.md
blockers=NONE
verdict=COMPLETE: authorized local SigLIP root and required assets are present; model.safetensors matches the expected SHA-256; no load/download performed.

candidate_head_sha=c74a5206bb234b4168a4058d081a7d7bc6d827cf
evidence_commit_sha=reported in compact handoff below
