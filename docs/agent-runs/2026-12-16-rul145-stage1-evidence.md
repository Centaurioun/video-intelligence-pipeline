# VIP RUL-145 / RUL-146 — Stage 1 evidence receipt

**Status:** `STAGE1_ARTIFACTS_PREPARED / STATIC_REVIEW_READY`
**Authority:** Owner grants recorded by RUL-145; controller-only continuation adjudicated by RUL-146.
**Scope:** Static qualification artifact creation, build, ad hoc signing and read-only review. No app/helper launch or Stage 2 execution.

## Binding and custody

- Engineering base: `f0f2238a063a93f9da214907b0abcf28aef00896` / tree `ce1215cff5d84610b30f021184eeadf0d40f01bb`.
- Qualification branch: `codex/vip-rul145-sandbox-qualification-stage1-20261216`.
- Worktree: `/Users/yusuf/.codex/worktrees/vip-rul145-sandbox-qualification-stage1/video-intelligence-pipeline`.
- Final source candidate: `b0502cd3511351283f93d4c8a97eda951968799e` / tree `2207e751800ea497c799296351bac37b11840e99`.
- All source/receipt commits on the qualification branch are signed; `git verify-commit` passed for each source commit.
- Worktree status was clean after the final source commit. `.build/stage1/` is ignored and contains local build artifacts only.
- Controller-only writer continuation was authorized by RUL-146 after the single failed `create_thread` request. No native thread/worktree ID was returned; exact error: `create_thread received invalid arguments.` The root cause remains `NOT_OBSERVED`. Redacted argument summary: project `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, existing exact-base qualification branch, requested `gpt-6-luna` / `medium`. The exact serialized argument object was not retained in the task transcript and is therefore `NOT_OBSERVED`.
- A bounded read-only worktree/worker inventory found the target destination unused and no competing worker owning the qualification source root before writes. No native writer was retried.
- Exclusive qualification source root: `apps/macos/VIPSandboxQualification/`. Build output: `apps/macos/VIPSandboxQualification/.build/stage1/` only.

## Source and build evidence

- Xcode `27.3 (27C47)`; SDK `27.3`; compiler Swift `6.3.3`; host and target `arm64`; deployment target macOS `13.0`.
- App entrypoint: `Sources/App/VIPSandboxQualificationApp.swift`.
- Helper entrypoint: `Sources/Bridge/VIPSandboxQualificationBridge.swift`.
- Bundle identifier: `org.centaurioun.vip.sandbox-qualification`.
- App entitlements: `com.apple.security.app-sandbox=true`, `com.apple.security.files.user-selected.read-only=true`.
- Helper entitlements: `com.apple.security.app-sandbox=true`, `com.apple.security.inherit=true`.
- Both `swiftc` build commands exited `0` after the final source candidate. The exact command forms and output paths are frozen in [the Stage 1 implementation plan](../../apps/macos/VIPSandboxQualification/STAGE1_IMPLEMENTATION_PLAN.md).
- Ad hoc signing order: helper, then app, both with `codesign --force --sign -` and their respective entitlement files. No certificate, keychain, provisioning, dependency or network acquisition was used.
- Static signature verification passed for the helper (`codesign --verify --strict --verbose=2`) and app bundle (`codesign --verify --strict --deep --verbose=2`); both reported valid on disk and satisfied their designated requirements.
- Final signed app executable: `apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/MacOS/VIPSandboxQualification`, SHA-256 `0ebe85ee4064d6b14ffd7e32e5c9aa658fc90c3cf2c267b264101a5d76a38d07`.
- Final signed helper executable: `apps/macos/VIPSandboxQualification/.build/stage1/VIPSandboxQualification.app/Contents/Helpers/VIPSandboxQualificationBridge`, SHA-256 `6416a8f9f550a8006306e33946371d87ee4bac51daf6a6318171188d8c12d150`.
- Both executables are thin arm64 Mach-O `MH_MAGIC_64`, `EXECUTE`, `PIE`.
- Effective entitlement XML SHA-256: app `266f07f1f0cbe818aa41489ef1273c15e9cadfcb1885f827c4e056f7af818ee9`; helper `367fd06da553732455876f7e31bd0abc7862848d7f1464f41eeadb6121efb568`.
- Canonical bundle manifest uses sorted relative paths from `.build/stage1/`; manifest SHA-256 `c4662b4a64ff51af9ee16de2fef8ab2f02bc443576078fb70fc01a10bb82f118`.
- The final independent read-only source reviewer returned `READY` on the exact source SHA/tree. It confirmed descriptor-relative no-follow sentinel and scratch handling, shared monotonic deadline propagation, 256 MiB scratch write cap, and non-assertive network result labels. This is static source review only.
- A second reviewer independently reproduced hashes/signatures/entitlements/architecture for an earlier signed candidate. Final-candidate artifact hashes and signatures were rerun locally after the last source change; final artifact-only independent reproduction remains `NOT_OBSERVED`.

## Bounded fixture remediation

Following independent review, source-only changes within the qualification root:

- One fixed user sentinel root; component traversal uses descriptor-relative `openat` with `O_NOFOLLOW`, and the opened final target must be a regular file.
- Scratch mount traversal uses a no-follow directory descriptor; volume UUID is read through that opened descriptor. A fresh attempt directory is created with `mkdirat`; the scratch file is created with `openat`, `O_EXCL` and `O_NOFOLLOW`, capped at 256 MiB.
- One monotonic deadline is set before the synthetic MPS operation and passed to helper and descendant processes; each process arms an alarm against that shared deadline. The app terminates and reaps the helper when its remaining deadline expires.
- TCP reports reachability/error observations; UDP reports local datagram submission only. Neither is represented as proof of sandbox denial.

These safeguards have not been behaviorally exercised. The Owner must provision a fresh attempt-private 256 MiB scratch image and independently verify its exact volume identity/capacity before any future Stage 2 attempt. The code does not establish aggregate writable-state enforcement.

## Lane A — escaped runtime target

`ESCAPED_TARGET_NOT_INSPECTED`. The authorized venv entrypoints all resolve to `/Users/yusuf/.local/share/uv/python/cpython-3.13-macos-aarch64-none/bin/python3.13`, outside the authorized venv root. No metadata, hash, Mach-O inspection or execution of that external target occurred. A separate exact Owner grant is still required for even static inspection of that path. Python/PyTorch execution compatibility is `NOT_OBSERVED`.

## Authority and evidence limits

- No app/helper launch, MPS operation, helper probe, scratch image creation/mount, network listener/probe, runtime access, Python execution/import, model/media/provider operation, host/security configuration change, qualification integration, canonical-main mutation, product acceptance or Gate promotion occurred.
- Canonical main remains `8b726fdb38835b808deddf6a654b22575abb3889` by last direct observation; engineering baseline remains the frozen `f0f2238...` candidate by last direct observation. This turn did not perform a fetch because RUL-146 prohibits it during this worktree operation; final remote readback must be recorded separately.
- RUL-059 and RUL-060 remain unresolved.
- Stage 1 source/static evidence does not establish operational qualification, sandbox enforcement, network denial, filesystem denial, scratch capacity, lifecycle behavior, Metal/MPS compatibility, Python/PyTorch compatibility, security-scoped access or product acceptance.

## Next boundary

Submit the separate [Stage 2 Owner authorization request](2026-12-16-rul145-stage2-owner-authorization-request.md) for adjudication. Do not execute it under RUL-145/RUL-146. External runtime target inspection remains separately held pending the Owner grant in the Architect conversation.
