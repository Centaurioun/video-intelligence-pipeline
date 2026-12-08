# R167 B1 Synthetic MCP VIDEO-reference stdio Receipt

## Scope and identity

- Authorized branch: `codex/vip07-r167-b1-mcp-video-stdio-20261208`
- Run base / HEAD at start: `6a028877790a68e80cac340ea361a1fe2b7599a9`
- Base tree: `b7b3a32645371c2b86811ba9f0194a884ffd699d`
- Engineering contract anchor: `6dbdc3c4c76ee40780fd6a221624e6d33708caa3`
- Scope: test-only MCP stdio bootstrap and regression test; no product source changes.

## Execution

- Python: `/Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python` (cached project environment; no installation or dependency acquisition).
- Focused command: `PYTHONPATH=src:experiments <cached-python> -m pytest -q tests/vip_fvs/integration/test_mcp_video_reference_stdio.py` — **1 passed**.
- Owning regressions: `PYTHONPATH=src:experiments <cached-python> -m pytest -q tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/integration/test_video_reference_compatibility.py tests/vip_fvs/integration/test_p5_visual_generation_binding_100a.py` — **13 passed**.
- MCP client sessions run under 20-second asyncio timeouts and exit through the MCP stdio context manager.
- Test creates a synthetic fixture and a temporary point manifest/index root. Child environment removes all `VIP_FVS_*` variables and explicitly sets repository source paths. Ordinary MCP startup does not advertise `search_by_video`; the test-owned bootstrap loads the trusted synthetic context with static imports and injects it into `_build_server`; actual stdio `tools/list` and `search_by_video` succeed.

## Byte-inspection result and blocker

No artifact bytes were returned or hashed. The injected `_build_server` configuration provides the trusted video-reference context but no trusted visual evidence configuration. Consequently `inspect_visual_evidence` is absent from the injected server's advertised tools. The synthetic VIDEO_REFERENCE fixture creates query frame files for retrieval, but does not provide a trusted candidate-bound native-PTS visual artifact binding/disclosure context for returned candidates. A metadata digest cannot substitute for hashing returned bytes.

Per the task stop condition, no product provisioning, shared-code changes, or extra trust path was added. Independent expected-vs-returned image-byte digest verification therefore remains **NOT OBSERVED**. Ordinary product startup remains default-disabled; this synthetic injected test does not qualify ordinary provisioning, real-media behavior, GUI/native readiness, P6, or any Gate.

Disposition: `BLOCKED_ON_TRUSTED_CANDIDATE_BOUND_VISUAL_EVIDENCE_CONFIGURATION`; do not claim B1 synthetic stdio acceptance until a separately authorized fixture/configuration supplies permitted candidate-bound bytes through the existing implementation.
