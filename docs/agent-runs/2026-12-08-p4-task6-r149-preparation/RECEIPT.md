# P4 Task 6 Session-Provenance Receipt — R155

## Disposition

`TASK6_SYNTHETIC_ADAPTER_VERIFICATION_COMPLETE`; the overall P4 composition and candidate adjudication remain pending controller review and Task 7 disposition. This receipt does not claim production qualification. Work is based on the dependency-complete assembly `6da327abd217e5212026ed586c93c542a3604511` (tree `1f8ff7fcf320e049b1534a103b2d7382ad3715d7`), which includes accepted R145/R147 inputs.

## Actual synthetic composition exercised

- MCP tests use actual `build_product_handlers` and `build_trusted_discovery_context` construction, a real validated `VideoReferenceServingContext`, P3's checked synthetic runtime and admitted local synthetic index, actual MCP dispatch/JSON serialization, and the actual visual-evidence resolver with its production history-refresh callback.
- Bridge tests use an actual `DiscoveryExecutionContext`, actual `BridgeServer` VIDEO_REFERENCE dispatch and serialization-controlled commit, actual P3 synthetic retrieval, and the actual visual-evidence resolver/refresh path. No inspection test double refreshes session history.
- Successful flows assert complete candidate identity matches retained provenance, registered reference/query digest and rank/score provenance are retained, caller-forged provenance fields are ignored, and a forged generation identity is refused. A second MCP handler/session and a new Bridge instance return `NOT_OBSERVED`; repeat retrieval is `AMBIGUOUS`.
- Both transports preserve the actual synthetic candidate's half-open PTS interval and rational timebase through inspection. Metadata-only disclosure returns `REDACTED` with no image content, even when the request asks for images.
- Actual synthetic MCP serialization failure and Bridge response-budget failure both abstain from history commit; subsequent actual inspection returns `NOT_OBSERVED`. Session unit tests cover per-field full-identity mismatch, absent identity, reconnect, expiry, count/byte overflow, duplicate/cross-modality ambiguity, and incomplete identity.

## Repairs and TDD evidence

- Initial actual MCP composition exposed that the resolver projection omitted the retained `reference_id`. Adapter-side refresh now enriches a matched projection from a fresh full-identity `resolve()` result, including the trusted reference ID and processor receipt fields.
- Initial actual Bridge composition exposed successful JSON serialization failing the history-commit comparison because JSON normalizes tuples to lists. Commit now requires the same request ID/status and equality with the JSON-normalized result. Serialization errors and response-budget errors still discard pending history.
- The assigned-path tests failed on both observations before the adapter fixes and passed after them.

## Checks

- Exact cached-environment command: `PYTHONPATH=src:experiments /Users/yusuf/.codex/worktrees/4c01/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs/integration/test_video_reference_adapters.py tests/vip_fvs/unit/test_video_reference_session.py tests/vip_fvs/unit/test_video_reference_context.py tests/vip_fvs/integration/test_video_reference_retrieval.py -q` — **37 passed**. The last file is the frozen R145/P3 synthetic retrieval acceptance suite; no frozen test was modified.
- Test environment: pre-existing cached venv; observed pytest 8.3.3, NumPy 2.5.5, Pillow 13.0.0, and importable `mcp`. No package was installed or updated during this R155 lane; no networked runner was used.
- Prior-turn dependency-acquisition evidence: local Codex command records show `uvx --with numpy --with pillow --with mcp --from pytest ...` and the tool output `Installed 35 packages in 47ms`. Those records contain no network traffic/process telemetry and do not establish whether bytes came from cache or external egress. **External egress for that prior command remains `NOT_OBSERVED`; no policy violation is inferred.**
- Final source/diff checks and `scripts/verify-workspace.sh --feature-worktree --expected-head <candidate SHA>` are recorded after the signed checkpoint. The workspace verifier's external reference-pack integrity subcheck may remain `SKIPPED / NOT_OBSERVED` because external reference sources are unavailable in this isolated worktree. Development source-authorization enforcement remains `DISABLED_BY_OWNER`.

## Evidence boundary and remaining work

P3 retrieval is real code execution against model-free, generated synthetic fixtures and a synthetic admitted local index. It is not real/archive media evidence, a real-model/provider run, production provisioning, external trust activation, or production operation. Source-native PTS values are preserved from the synthetic admitted candidate; this does not qualify real-media source attribution. No Gate promotion, media/archive access, provider/model activity, or production action occurred. Changes are limited to `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/bridge.py`, `tests/vip_fvs/integration/test_video_reference_adapters.py`, and this receipt.
