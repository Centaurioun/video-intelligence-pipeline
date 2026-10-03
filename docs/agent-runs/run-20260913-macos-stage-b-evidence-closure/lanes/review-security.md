# Security review lane

repository_root=/private/tmp/vip-stage-b-evidence-closure-reviews/security
worktree_path=/private/tmp/vip-stage-b-evidence-closure-reviews/security
branch=agent/run-20260913-macos-stage-b-evidence-closure/review-security
base_sha=0f55e661d9b14cb213237f69a7792120727ec276
head_sha=0f55e661d9b14cb213237f69a7792120727ec276
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260913-macos-stage-b-evidence-closure/lanes/review-security.md

## Scope

Review App Sandbox signing, entitlements, network/filesystem/lifecycle implementation and repeat-4 evidence.

## Findings

### [P1] Controller has an unconditional metadata initialization bug

At `scripts/stage-b-signed-controller.py:214-225`, `metadata` is read in `if metadata:` before it is initialized at line 222. Invoking `main()` therefore raises `UnboundLocalError` before repeat execution. Add initialization before the optional metadata comparison and a regression test for the controller entry path without metadata options.

### [P1] Required network evidence is not closed in repeat-4

`/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-b-evidence-closure/output/repeats4/repeat-1/worker.json` is `NEEDS_WORK`; four probes are OS-denied with zero bytes, while `provider_shaped` is `boundary=NOT_OBSERVED`, `outcome=NOT_OBSERVED`, `errno=8`. Only repeat-1 exists; no assembled `receipt.json` or verifier PASS is present. The fail-closed contract correctly rejects this state. Do not weaken it or claim PASS.

### [P1] Signal cleanup may be starved by the main-thread wait

`ChildLifecycleController.installSignalHandlers` uses `DispatchQueue.main`, while `waitForCompletion` synchronously blocks on `process.waitUntilExit()` on that thread (`Lifecycle.swift:82-94,131-148`). SIGINT/SIGTERM are ignored at process level and cleanup is queued to the blocked main queue, so interruption/forced cleanup has no demonstrated execution path. Retained evidence covers normal completion only; add a real interruption test/evidence or correct the queueing model before claiming no-orphan closure.

### [P2] Attestation mislabels the child executable

`RunnerAttestation.swift:16-20` sets `childExecutablePath` to `executableURL.path`, which is the Stage-B parent runner. The actual child is the configured Python executable launched by `ChildLauncher`. This provenance field is false/misleading; record the actual child path or rename the field.

## Positive evidence

Fresh `/usr/bin/codesign --verify --deep --strict --verbose=4` passes for the retained arm64 app. Direct inspection shows `com.apple.security.app-sandbox=true`, no network client/server/inherit entitlement, and path-scoped read/read-write exceptions. This is positive signing/entitlement evidence only and does not close the missing runtime observations.

## Checks and blockers

- `codesign --verify --deep --strict --verbose=4`: PASS.
- Repeat-4 artifact inspection: NEEDS_WORK as above; repeats2/repeats3 similarly contain only repeat-1 worker evidence.
- Targeted pytest: NOT_OBSERVED because `pytest` is not installed (`command not found`).
- No product files changed; only this memo is authorized.

## Verdict

`NEEDS_WORK`: signing and static entitlement shape are positive, but controller execution, five-probe evidence, lifecycle interruption closure, and child identity provenance remain unresolved.
