# P4-POINT 096A coexistence receipt

## Candidate and scope

- Authorized by Principal Architect Ruling 096, task 096A.
- Starting candidate: `e7c600a0cdc9fd49a8f54c1cd21e6fe8d6e27a12` on `codex/vip07-p4-point-094`.
- Local canonical main and `origin/main` at start: `92788977033515770c58444592dbcc65fde31ae6`.
- The remote candidate ref was at `873583da7d258572f84d9f94014096124e3a3417` at start; the local accepted e7 candidate was not then contained by any fetched remote ref. This is recorded for publication reconciliation.
- No integration to the established Antigravity engineering branch or canonical main. No P1/P2 changes, P5 qualification, model/provider activity, protected archive access, or Gate promotion.

## Change

- MCP and Bridge now always initialize their ordinary POINT discovery runtime independently of image-reference config presence. Disabled image config is not resolved into a serving runtime.
- Enabled image serving can load its own explicit v2 serving binding (manifest, index root, hybrid metadata config and expected attestation digest), building a separately trusted synthetic image serving context. Legacy v1 image config creates an independent image runtime/context copy and does not mutate the shared discovery context.
- The expected POINT revision is taken from the selected serving context. Invalid v2 bindings fail closed.
- Added normal-server coexistence regressions for MCP and Bridge, including text and hybrid retrieval before and after image retrieval, disabled capability behavior, independent runtime startup, and invalid-binding refusal.
- Frozen P4 AC94 test blob remains `aa0272ff602b81e77fbaec1ed240ae3dccb326e2`.

## RED/GREEN and verification

- RED was observed before implementation: 4 focused failures showed image-config-driven replacement of Bridge’s ordinary runtime for both `enabled=false` and `enabled=true`, unwanted resolver invocation for disabled config, and rejection of the explicit isolated v2 binding. The initial follow-up fixture then exposed unverified occurrence attribution because a v1 manifest intentionally omits occurrence IDs. The fixture was corrected to persist the supported v1.1 manifest commitment; product hybrid admission was not weakened.
- Focused 096A regressions, CPython 3.13.18 / cached MCP 2.3.0: `tests/vip_fvs/integration/test_p4_ruling_096_coexistence.py` — **10 passed**, exit 0.
- Frozen AC94 + F94 interfaces, CPython 3.13.18 / cached MCP 2.3.0: `test_reference_interfaces.py` and `test_reference_interfaces_supplementary.py` — **31 passed**, exit 0.
- Full previous CLI/MCP/Bridge text/hybrid/video compatibility inventory, CPython 3.13.18 / cached MCP 2.3.0: `test_mcp_tools.py`, `test_bridge.py`, `test_mcp_server.py`, `test_bridge_discovery.py`, `test_mcp_shared_parity.py` excluding only the separately run persistent-process case — **36 passed, 1 deselected**, exit 0.
- F95 regressions: `test_p4_ruling_095_regressions.py` — **10 passed**, exit 0.
- P1/P2 contract regression group, existing CPython 3.14.9 qualification environment: `test_reference_consumption_integration.py` and `test_image_reference_retrieval.py` — **58 passed**, exit 0.
- Persistent Bridge subprocess, existing CPython 3.14.9 qualification environment: complete `test_bridge_discovery.py` — **1 passed**, exit 0.
- Directly affected visual-evidence unit tests: contracts, grounding and evidence modules — **11 passed**, exit 0.
- Broader `test_visual_rag_interfaces.py`: **14 passed, 2 failed**, exit 1. Both failures are test harness uses of `CallToolResult.isError`; the installed MCP 2.3.0 object exposes `is_error` and raised `AttributeError`. They do not implicate the 096A runtime-isolation paths. The result is retained as a compatibility limitation, not counted green.
- A bare `pytest` invocation was unavailable (`zsh: command not found`, exit 127); verification continued with the repository’s existing cached CPython 3.13 environment. No installs or network activity were used.
- `git diff --check` passed after the implementation and focused regressions.

## Disposition requested

Request Architect review of the 096A candidate for `READY_FOR_P4_POINT_COEXISTENCE_ACCEPTANCE`, including disposition of the two unrelated MCP visual-interface harness failures and the observed remote candidate-ref lag. No canonical-main or established engineering-branch integration is requested.
