# Runtime-lock lane memo

run_id: run-20260913-macos-stage-a-py314-continuation
lane_id: runtime-lock
base_sha: 4908ae37725e5e4428152db9fc77470424337e83
model: gpt-5.6-luna
reasoning_effort: medium
write_scope: requirements/gate0-macos-stage-a.in; requirements/gate0-macos-stage-a.lock; docs/gate0/macos-stage-a-py314-runtime-receipt.md; this memo; run-scoped runtime root

## Mandatory preflight tuple (recorded before substantive work)

- requested_path: `/opt/homebrew/bin/python3`
- sys_executable: `/opt/homebrew/opt/python@3.14/bin/python3.14`
- resolved_realpath: `/opt/homebrew/Cellar/python@3.14/3.14.7/Frameworks/Python.framework/Versions/3.14/bin/python3.14`
- python_version: `3.14.7`
- machine: `arm64`
- sysconfig_platform: `macosx-26.0-arm64`
- formula: `python@3.14 3.14.7`
- brew_prefix: `/opt/homebrew/opt/python@3.14`
- executable_sha256: `87d4df53fd91304be5bac391fb204643c36b7df2023c04a0953bcbc7d4fdf634`
- file_architecture: `Mach-O 64-bit executable arm64`

The accepted runtime identity assertions passed. No Homebrew mutation was performed.

## Resolution and verification

- runtime root: `/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation`
- venv: `$runtime_root/venv`
- resolver report SHA-256: `91df265a4b910b252481582421419e8a1bc5d81354476b4ccea715a6de48614d`
- authoritative lock: `requirements/gate0-macos-stage-a.lock`
- lock SHA-256: `d20752c0a55fa9552303bce6372fdb2172934bd95ec21e26463af997d77adfbc`
- closure: 41 exact-version distributions, deterministic case-normalized ordering
- artifact acquisition: `pip download --only-binary=:all: --require-hashes`; 41 wheels
- install: `pip install --no-index --find-links <wheelhouse> --no-deps --require-hashes`
- `pip check`: `No broken requirements found.`
- protobuf selected artifact: `protobuf-7.36.1-cp310-abi3-macosx_10_9_universal2.whl`
- protobuf SHA-256: `3cf2ee25d006cee57294a1196ea43b37feb78e0dcd1e8af5c1aeddb777655aca`
- protobuf wheel tag: `cp310-abi3-macosx_10_9_universal2`
- source-build evidence: none; all resolved/downloaded artifacts are wheels

The lock and receipt are candidate artifacts for controller review. This lane
did not load the model, access media, or claim Stage-A certification.

## Disposition

Status: `READY_FOR_CONTROLLER_REVIEW`

Changed paths are exclusive to the assigned requirements, runtime receipt,
and this lane memo. Candidate commit is recorded in the handoff message.
