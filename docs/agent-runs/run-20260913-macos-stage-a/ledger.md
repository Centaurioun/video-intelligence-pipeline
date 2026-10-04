# Stage-A Run Ledger — run-20260913-macos-stage-a

## Controller preflight

- Authorization: user Stage-A native macOS CPU feasibility only; Stage B/protected/scored execution excluded.
- Start authority: `origin/main` `805e1e555185c3bde97e7a2cfe2b8efd31718465`; design `09df2c82e860dbe9f6137471fe98b523b43026c8`; planning `78c6b5ab8533b7f7ede2194f1a6077c2984e064a`.
- Frozen planning/acquisition anchor: `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.
- Implementation branch/worktree: `implementation/macos-stage-a-20260913` at `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a`.
- Wave-1 base SHA: `4710eceb67fd42ee251077593989d6497d30ab30` (controller ledger/root commit).
- Preservation gate: verified at start; must be repeated before final push.
- Pre-existing controller checkout state preserved: branch `research/macos-native-transition-codex-20260913`, tracked clean, untracked `.agents/` and `video-intelligence-pipeline-prompt.md`.

## External run-scoped roots


- `STAGE_A_RUNTIME_ROOT`=/tmp/gate0-stage-a.FogrF4/runtime
- `STAGE_A_EVIDENCE_ROOT`=/tmp/gate0-stage-a.FogrF4/evidence
- `STAGE_A_SYNTHETIC_ROOT`=/tmp/gate0-stage-a.FogrF4/synthetic
- `STAGE_A_CACHE_ROOT`=/tmp/gate0-stage-a.FogrF4/cache
- Classification: unique run-scoped external roots; retained for this run; not Git artifacts.

## Lane table

| lane | branch/worktree | model/reasoning | write scope | status | disposition |
|---|---|---|---|---|---|
| runtime | `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/runtime` | gpt-5.6-luna / medium (explicit) | requirements/*stage-a*, runtime receipt, lane memo, runtime/tool roots | BLOCKED | PARKED — `BLOCKED_NATIVE_PYTHON_3119`; runtime receipt integrated |
| runtime-profile | `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/runtime-profile` | gpt-5.6-luna / medium (explicit) | runtime_profile.py, unit test, lane memo | BLOCKED | PARKED — historical `.venv-gate0` unavailable in lane; no production implementation |
| siglip | `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/siglip` | gpt-5.6-luna / medium (explicit) | siglip_local.py, unit test, lane memo | PARKED | REJECTED_FOR_INTEGRATION_PENDING_RUNTIME — candidate preserved only in lane history |
| ffmpeg | `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/ffmpeg` | gpt-5.6-luna / medium (explicit) | ffmpeg_native.py, unit/integration tests, lane memo | HANDOFF_READY | INTEGRATED — pure adapter tests 8 passed under shared historical `.venv-gate0` |
| ffmpeg-review | `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/review-ffmpeg` | gpt-5.6-luna / medium (explicit) | review memo only | COMPLETE | PARKED — architecture measurement and exact PTS oracle findings retained; no remediation under Python blocker |

## Verification / certification

Wave-1 terminal blocker: exact native Python 3.11.9 could not be made executable without privileged system installation. No Stage-A venv, lock, SigLIP real load, harness, clean-process smoke, or certification wave was authorized or run. Historical regression under the canonical read-only `.venv-gate0` passed 187 tests; platform-neutral verifier modes passed.

## Closeout state

- CERTIFIED_CANDIDATE_SHA: NOT_CREATED (certification wave not authorized after hard runtime blocker)
- CLOSEOUT_HEAD_SHA: `b5e7bb4a139c4545c944328949f0dbc9d9c25b88`
- REMOTE_DURABILITY: `origin/implementation/macos-stage-a-20260913` equals `b5e7bb4a139c4545c944328949f0dbc9d9c25b88` after fresh fetch/push.
- Final review finding disposition: PARKED, not silently fixed; receiving-code-review gate recorded as not applied because fixing would require a new bounded implementation generation after runtime acquisition.
- Fresh verification: historical `tests/gate0` regression `187 passed`; both required platform-neutral verifier commands exited 0; `git diff --check` exited 0; tracked-secret scan/workspace secret checks passed.
- `scripts/verify-workspace.sh` had three failures: expected implementation-branch `local branch is not main`; pre-existing `reference-pack source/map integrity check failed`; pre-existing `prototype .env.local is absent or not ignored`. These were not changed because they are outside Stage-A authority and the verifier explicitly documents the branch check as non-applicable on implementation branches.
- Final preservation gate rechecked: branch tips, four anchor tag dereferences, and both manifest blobs match expected identities.
