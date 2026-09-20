# Local model inventory lane — local semantic pilot design

## Identity and preflight

- run_id: `run-20260921-local-semantic-pilot-design`
- lane_id: `local-model-inventory`
- task: read-only inventory of the historically recorded local SigLIP asset
- model/reasoning: `gpt-5.6-luna` / `medium` (VERIFIED EFFECTIVE)
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline`
- worktree_path: `/Users/yusuf/Repos/vip-lane-local-model-inventory`
- branch: `agent/run-20260921-local-semantic-pilot-design/local-model-inventory`
- base_sha: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff`
- write_mode: `REVIEW_ONLY`
- allowed_write_path: this memo only
- preflight: PASS; starting HEAD matched the assigned base and the worktree was
  clean. No tracked or untracked state was changed before this memo.

## Scope and observation method

Inspected only the recorded local model root and filesystem metadata, using
`stat`, `find`, `du`, and `shasum`. No model was loaded, no runtime inference
was run, and no network, provider, cloud, download, install, repair, or media
operation was performed.

Recorded root:

`/Users/yusuf/.codex/model-acquisition/gate0/google--siglip-base-patch16-224/7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`

Expected model identity is `google/siglip-base-patch16-224` at revision
`7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed`. Expected weights digest from the
task packet is
`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`.

## Findings

### Classification: `VERIFIED_PRESENT_MATCHING`

The root exists and contains the expected single model directory. The
`model.safetensors` file exists, is 812,672,320 bytes, and its current
SHA-256 is exactly:

`2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8`

This is a digest match to the recorded frozen asset. The model directory uses
778M of disk space (`du -sh`, filesystem rounded). The weights mtime is
`2026-09-13T10:53:53+0300`; the model directory mtime is
`2026-09-13T10:54:10+0300`.

The expected supporting assets are all present:

| asset | size | mtime | SHA-256 (where recorded) |
|---|---:|---|---|
| `config.json` | 432 B | 2026-09-13T10:53:29+0300 | `cd85b3d28829722820bcb89a2cfbb4160e55fd359249a3044da724166a8d9688` |
| `preprocessor_config.json` | 368 B | 2026-09-13T10:53:30+0300 | `d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a` |
| `tokenizer.json` | 2,399,357 B | 2026-09-13T10:53:32+0300 | `c6e405cb7c670d56636a9402c81023a55bc6c3c53d89cf02b92f5c5005bfe920` |
| `tokenizer_config.json` | 711 B | 2026-09-13T10:53:30+0300 | `d6423dae508cc3a129d22ea443841c111832a1a73125b8f25ea8736951698bcb` |
| `special_tokens_map.json` | 409 B | 2026-09-13T10:53:30+0300 | `2b6a1ff67a27e0df9ac0c7d93250fc0d87431c7b366b3d5669217104f9088a26` |
| `spiece.model` | 798,330 B | 2026-09-13T10:53:31+0300 | `1e5036bed065526c3c212dfbe288752391797c4bb1a284aa18c9a0b23fcaf8ec` |

The directory also contains `README.md` (4,116 B, mtime
`2026-09-13T10:53:29+0300`) and `BIG_VISION_LICENSE.txt` (11,356 B, mtime
`2026-09-13T10:54:10+0300`). No unexpected nested model directory or shard was
observed by the bounded `find` inspection.

## Design implication for the parent

The historical model-asset prerequisite is currently satisfied at the exact
recorded path and digest. The pilot may therefore define an explicit local
asset contract against this absolute root and frozen revision/digest, while
still requiring fail-closed validation of every required asset before model
loading. This observation does not authorize real-media execution or imply
that the runtime is compatible; runtime/package/MPS usability must be decided
by the separate runtime-inventory lane.

The model root is outside the repository and was not modified. If a future
run finds the root absent, incomplete, or digest-mismatched, the specified
classification must become `MODEL_ASSETS_NOT_OBSERVED`, `PARTIAL_ASSETS`, or
`PRESENT_DIGEST_MISMATCH` respectively; no substitute/download path should be
introduced implicitly.

## Verification

- `git rev-parse HEAD`: `f33080d6562b8d7ff0a3e72c712a8e7379d056ff` before memo.
- Model weights SHA-256 recomputed read-only and matched the packet digest.
- Required config, processor, tokenizer, and vocabulary assets enumerated and
  metadata captured read-only.
- No repository product code, tests, fixtures, model files, or media changed.

## Handoff

- changed path: `docs/agent-runs/run-20260921-local-semantic-pilot-design/lanes/local-model-inventory.md`
- verdict: `VERIFIED_PRESENT_MATCHING`
- blockers: none for asset existence/digest inventory; runtime compatibility is
  outside this lane.
