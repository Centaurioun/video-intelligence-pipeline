# R279 Regression Execution Instructions

Use the already registered VIP Python test interpreter. Do not create an environment or install packages for this regression selection.

```sh
export VIP_TEST_PYTHON=/Users/yusuf/VIP-Workspace/runtime/environments/vip07-r215-test-py313/bin/python
export PYTHONPATH="$PWD/src:$PWD/experiments:$PWD/tests/vip_fvs/unit"
```

Run the MCP unit and protocol integration files in separate pytest processes. They share the basename `test_personal_local_mcp.py`, and existing fixture modules are imported by flat module names. The integration fixture helpers live under `tests/vip_fvs/unit`; `--import-mode=importlib` lets the integration test coexist with those helpers without pytest treating the unit file of the same basename as the integration test module.

```sh
"$VIP_TEST_PYTHON" -m pytest tests/vip_fvs/unit/test_personal_local_mcp.py -q
"$VIP_TEST_PYTHON" -m pytest --import-mode=importlib tests/vip_fvs/integration/test_personal_local_mcp.py -q
```

At Controller checkpoint `e798922258be5f4c1294c8ac76f47ca066e73eea`, the exact selection above passed **7 unit tests** and **2 MCP protocol integration tests**. These results predate the authorized provenance correction; rerun both commands against its final candidate. Confirm `vip_fvs.__file__` resolves under the active worktree before trusting results.

Do not combine these files into one pytest invocation or refactor their fixture modules to avoid the basename collision. The earlier import-only failure with no `PYTHONPATH` and default integration import mode did not reach product behavior; the corrected invocations above pass.

## VIPDesktop playback tests

The system `swift` on `PATH` is Swiftly Swift 6.3.3, which does not support the `-target-arch-variant` flag supplied by the Xcode 27.2 SDK. Use the already installed Xcode toolchain for this SwiftPM package, scoped to the test process, and use an isolated scratch directory so the P3 writer's existing `.build` remains untouched. No toolchain installation or global selection is needed.

```sh
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcrun swift --version
xcrun --sdk macosx --show-sdk-version
xcrun swift test \
  --scratch-path /tmp/vip-r279-p3-swift64-<unique-run-id> \
  --disable-automatic-resolution \
  --filter PersonalLocalDiscoveryTests
```

The verified compiler was Xcode Swift 6.4.2 with SDK 27.2. On candidate `49fb9b62dc578e6bd34b76ac95792863cbbe6f2d`, this selection compiled and passed **7 tests**. The Python bridge selection `PYTHONPATH=src:experiments "$VIP_TEST_PYTHON" -m pytest -q tests/vip_fvs/unit/test_bridge_personal_local_search.py` passed **8 tests**, with `vip_fvs.__file__` under the active P3 worktree. The P3 exact-candidate review then identified a missing positive end-to-end playback-state assertion; the writer is adding it, so repeat the Swift selection on the resulting successor before treating the evidence as final.
