# R183 Trusted VIDEO_REFERENCE Startup Closure Receipt

## Assignment and immutable base

- Assignment: `VIP07-R183-TRUSTED-STARTUP-CLOSURE`
- Existing Goal: `VIP07-R164-POST-INTEGRATION-COMPLETION-PLANNING`
- Branch: `codex/vip07-r183-trusted-startup-closure-20261209`
- Authorized base: `6bf82551a4389eb49581e08db071ffaa9dd33be7` (tree `f66e2cc13ca1fa905c6079ad4f6d16cafd559e94`)
- Writable scope: `src/vip_fvs/mcp_server.py`, `tests/vip_fvs/integration/test_mcp_video_reference_stdio.py`, and this receipt only.
- R183 disposition: `ACCEPTED_WITH_BINDING_AMENDMENTS / IMPLEMENTATION_AUTHORIZED`.

## Change and authority boundary

- Ordinary `_build_server` now resolves context in order: explicit keyword, pre-existing `args.video_reference_context`, then the existing CLI startup loader only when real EG2 authority is absent and the already resolved runtime is fake/synthetic.
- No loader, retrieval handler, public schema, response contract, dependency, trust subsystem, or test-owned bootstrap behavior changed.
- A partial startup environment (config path but no independent commitment) remains disabled; its nonexistent config sentinel is not opened.
- An incompatible registry commitment is refused during normal startup with exit code 2, empty stdout, and only `MCP_SERVER_STARTUP_FAILED` on stderr.
- Explicit test-bootstrap injection continues to work with incompatible ambient VIDEO_REFERENCE startup values.
- The real-EG2 restriction was verified with a stubbed validated-runtime boundary and no model load or execution.

## Corrected B1 evidence attribution

R183-A1 correction: accepted B1 synthetic evidence **does** exercise actual MCP image-byte decoding and SHA-256 verification against the independently frozen PNG digest `26660bd8ce9f697a4f5674cc5fa5577dd3bfc0ad6501572c745b172191f3a063`. The older initial B1 `NOT_OBSERVED` note was superseded; historical receipts were not edited. Actual source-native frame extraction and real visual observation remain `NOT_OBSERVED`. Existing B1 byte, metadata-only and disclosure-refusal assertions were retained and passed.

## RED/GREEN and tests

- RED command used the existing cached interpreter and ran the strengthened stdio path plus the real-EG2 isolation check before the source change. Result: `1 failed, 1 passed`; the expected failure was that ordinary configured stdio did not advertise `search_by_video` (tools were only `candidate_detail`, `search`, `search_hybrid`, `search_intelligence`, `similarity`). No production behavior failed unexpectedly.
- GREEN after the minimal source binding: the same command returned `2 passed`.
- Required focused suite:

  `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/vip07-p5-101a-compatibility-closure/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_mcp_video_reference_stdio.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/integration/test_video_reference_compatibility.py`

  Result: `26 passed in 7.24s`.

- This focused run retains checks for ordinary stdio retrieval (`OK`, nonempty hits, `VIDEO_REFERENCE` modality and matching reference ID), partial-authority default disablement, commitment mismatch exit/diagnostic, injected-context precedence, decoded synthetic artifact-byte digest, metadata-only response, and disclosure refusal.
- No broad 923-execution campaign, real media, real EG2 model, provider, native GUI, desktop or Bridge process was run.

## Publication and independent review

Pending final scoped verification, immutable-candidate review, signed commit and remote readback. No canonical-main merge or Gate promotion is authorized.

## Remaining limits

This closes synthetic normal-MCP startup only. It does not establish real-media usefulness, production provisioning, desktop playback/inspection, W06, B3, P6-T4, P7, archive-scale behavior or Gate promotion. No real runtime was loaded. R164 remains active pending Architect adjudication.
