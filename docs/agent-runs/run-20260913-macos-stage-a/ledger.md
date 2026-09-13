# Stage-A Run Ledger — run-20260913-macos-stage-a

## Controller preflight

- Authorization: user Stage-A native macOS CPU feasibility only; Stage B/protected/scored execution excluded.
- Start authority: `origin/main` `805e1e555185c3bde97e7a2cfe2b8efd31718465`; design `09df2c82e860dbe9f6137471fe98b523b43026c8`; planning `78c6b5ab8533b7f7ede2194f1a6077c2984e064a`.
- Frozen planning/acquisition anchor: `fd72fe2ad4401d64f50457dcb9c6b3ff6a106299`.
- Implementation branch/worktree: `implementation/macos-stage-a-20260913` at `/Users/yusuf/Repos/video-intelligence-pipeline-stage-a`.
- Wave-1 base SHA: `78c6b5ab8533b7f7ede2194f1a6077c2984e064a` (controller ledger commit pending).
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
| runtime | pending | gpt-5.6-luna / medium | requirements/*stage-a*, runtime receipt, lane memo, runtime/tool roots | PLANNED | pending |
| runtime-profile | pending | gpt-5.6-luna / medium | runtime_profile.py, unit test, lane memo | PLANNED | pending |
| siglip | pending | gpt-5.6-luna / medium | siglip_local.py, unit test, lane memo | PLANNED | pending |
| ffmpeg | pending | gpt-5.6-luna / medium | ffmpeg_native.py, unit/integration tests, lane memo | PLANNED | pending |

## Verification / certification

Pending Wave-1 completion.
