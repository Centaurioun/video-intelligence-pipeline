# Signing lane — Stage-B Task 5

- **Run/lane:** `run-20260913-macos-stage-b-app-sandbox-feasibility` / `signing`
- **Assigned base:** `033ef0370e1367d8736007712ff2a3814f09c9a8`
- **Effective model:** `gpt-5.6-luna`, reasoning `medium`
- **Disposition:** `IMPLEMENTED`; final signed-app feasibility remains dependent on the controller's host evidence and a stable Apple Development identity.

## Scope and changes

Implemented only the assigned Task 5 paths:

- deterministic minimal `macos/stage_b/Info.plist` with the fixed bundle identity;
- observation-only host discovery (`scripts/stage-b-discover-host.py`) with signer/tool digests, symlink resolution, exact versioned Homebrew formula-root reduction, and model-root extraction from a receipt;
- deterministic entitlement rendering (`scripts/stage-b-render-entitlements.py`) with App Sandbox only, no network/inherit entitlements, narrow read-only roots, and output-root-only write access;
- fail-closed build/sign wrapper (`scripts/stage-b-build-app.sh`) that blocks without `STAGE_B_SIGN_IDENTITY` and persists codesign inspection output;
- focused entitlement/unit tests.

The deny-sentinel is not included in rendered roots. The scripts do not mutate
or re-sign the certified Python/FFmpeg/runtime inputs.

## Verification

Passed:

```text
/Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest -q tests/gate0/unit/test_stage_b_entitlements.py
3 passed
bash -n scripts/stage-b-build-app.sh
git diff --check
```

No final signing claim is made: this lane did not fabricate an identity and
the build wrapper exits with `BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY` when one
is not supplied.
