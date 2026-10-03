# Runtime lane — Stage-A native macOS feasibility

run_id=run-20260913-macos-stage-a
lane_id=runtime
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/runtime
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-stage-a-lanes/run-20260913-macos-stage-a/runtime
branch=agent/run-20260913-macos-stage-a/runtime
base_sha=4710eceb67fd42ee251077593989d6497d30ab30
head_sha=4710eceb67fd42ee251077593989d6497d30ab30
write_mode=CANDIDATE_WRITE
allowed_write_paths=requirements/gate0-macos-stage-a.in,requirements/gate0-macos-stage-a.lock,docs/gate0/macos-stage-a-runtime-receipt.md,docs/agent-runs/run-20260913-macos-stage-a/lanes/runtime.md

## Scope

Runtime/dependency/tool closure only. External mutation is restricted to the assigned run-scoped runtime root and bounded native prerequisite installation.

## Preflight

The tuple above was observed before substantive work. The worktree is isolated from canonical main and the observed starting HEAD equals the assigned base SHA.

## Findings and evidence

- Existing candidates: `/opt/homebrew/bin/python3` = 3.14.7 arm64;
  `/usr/bin/python3` = 3.9.6 arm64. Neither is acceptable.
- Official Python 3.11.9 universal2 package was downloaded and signature checked:
  URL `https://www.python.org/ftp/python/3.11.9/python-3.11.9-macos11.pkg`,
  SHA-256 `b6cfdee2571ca56ee895043ca1e7110fb78a878cee3eb0c21accb2de34d24b55`.
- User-home installer completed but the executable cannot start because its
  absolute framework reference points to missing `/Library/Frameworks/...`.
  System target requires root; non-interactive sudo has no credential.
- Bounded Homebrew FFmpeg install completed. `/opt/homebrew/bin/ffmpeg` and
  `ffprobe` are native arm64, version 9.0.1, with hashes recorded in the
  runtime receipt.
- No accepted Python means no venv, wheelhouse, pip report, deterministic lock,
  or package installation. The authorized terminal blocker is
  `BLOCKED_NATIVE_PYTHON_3119`; no alternate interpreter was substituted.

## Commands/results

Exact command transcripts and exit observations are persisted in
`docs/gate0/macos-stage-a-runtime-receipt.md`. `git diff --check` passed before
commit. No RED/GREEN code test cycle applies: this lane produced runtime
evidence only and no production behavior change.

## Candidate output

- Changed paths: `requirements/gate0-macos-stage-a.in`,
  `docs/gate0/macos-stage-a-runtime-receipt.md`, and this memo.
- Candidate commit (memo evidence): `0994ba637f0a9a088da3d6d70c954ff99fa8d01b`.
- Verdict: `BLOCKED` — exact native Python 3.11.9 cannot be established with
  current non-interactive privileges; FFmpeg tooling is available.
