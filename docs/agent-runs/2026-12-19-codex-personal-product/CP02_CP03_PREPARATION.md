# CP02 Runtime Dependency Map and CP03 Baseline Reproduction

**Authority:** CP02 read-only investigation and CP03 test reproduction authorized by `VIP-RUL-386`.
**Candidate base:** `e65ab0646f10cce21e588e0d331049effad1046a` (production source unchanged at time of reproduction).

## CP03 — Exact baseline test reproduction

Executed the eight exact F23 node IDs with:

```text
PYTHONPATH=/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/lib/python3.13/site-packages:src:experiments:tests/vip_fvs/integration:tests/vip_fvs/unit
TMPDIR=/tmp/vip-cp03-baseline
/Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313/bin/python -m pytest -q --tb=short <eight F23 node IDs>
```

Result: **8 failed**, all reproduced on the campaign's production-identical CP00 base.

- Seven nodes under `tests/vip_fvs/unit/test_personal_local_search.py` share one failure family. The fixture `_authorization()` hard-codes `issued_at=2026-12-13T10:00:00Z` and `expires_at=2026-12-13T10:05:00Z`; the check `PersonalLocalSearchConstructionGate.check_boundary()` compares against current UTC and returns `PERSONAL_LOCAL_SEARCH_AUTHORIZATION_EXPIRED` before the intended resource/deadline/gate assertions. The six first nodes fail with this error. The controlled-loader node also fails on the same expiry before its model-loading assertions.
- `tests/vip_fvs/unit/test_semantic_index.py::test_protocol_and_adapter_delegate_without_loading_models` has a separate stale test-double contract: `PersistentLocalSemanticIndexEngine.index_source()` forwards `expected_source_sha256` and `expected_stream_index`, while the test double `index(path, root, got_spec, embedder)` accepts neither keyword, producing `TypeError: unexpected keyword argument 'expected_source_sha256'`.
- F23's claim that these are inherited from `d8cf5ab9` is consistent with their documented baseline identity, but this run occurred on the campaign's production-identical CP00 base, not on a separately checked-out historical `d8cf5ab9` tree. No failure is asserted as a production defect yet.

### Environment evidence

- System Python 3.14 and the qualified Python 3.13 EG2 environment both initially lacked pytest. Python 3.14 had pytest 9.2.0 but lacked torch and its Pillow extension was incompatible with Py3.13 code imports; it produced six expiry failures, one missing-torch import failure and the semantic-index signature failure.
- Read-only environment inventory found no compatible Py3.13 pytest environment. Created isolated user-scoped `/Users/yusuf/VIP-Workspace/environments/vip-codex-cp01-py313` from the qualified Python 3.13 interpreter and installed `pytest==9.2.0` with public package registry access. It reuses the existing EG2 environment's site-packages explicitly via `PYTHONPATH`; package paths and versions to report again on final qualification.
- The corrected run imported torch 2.15.0 and Pillow from the qualified environment and reproduced the complete 8/8 result.

No production or test files were modified for this investigation. CP03 test-fixture corrections and any production changes require the separate root-cause/remediation authorization promised by `VIP-RUL-386`.

## CP02 — Runtime dependency map (preliminary)

| Surface | Current dependency | Observation / next package |
|---|---|---|
| Desktop launcher | Handover `.command` injects Antigravity worktree `src` and `experiments` into `PYTHONPATH`, with same worktree as `--project-root` | Confirmed CP02 runtime blocker; packaging/install changes not yet authorized |
| Desktop bridge | Swift `VIPDesktopApp.swift` supplies transport arguments, bridge launches Python child | Reuse existing transport; inspect build/output and executable discovery during CP02 design |
| MCP | `mcp_server.py` starts an independent process; handover runbook's copied launch config uses same Antigravity `PYTHONPATH` | Confirmed CP02 runtime blocker and separate process lifecycle |
| Python runtime | Existing external EG2 venv at `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` | Python 3.13.18 arm64, torch 2.15.0, NumPy 2.5.5; not installed into app bundle |
| Model | Existing local EG2 model / runtime identity in handover evidence | No model download/duplicate authorized; exact installed path remains in private handover/runbook |
| FFmpeg | Handover runbook records `/opt/homebrew/bin/ffmpeg` and `ffprobe` | Machine-local absolute dependency; confirm launcher discovery/failure handling under CP02 |
| Previews | Existing bridge operations and Python FFmpeg path | No changes made; retain source immutability and generated preview boundaries |
| Persistence | Admitted index under private evidence root; policy and retrieval config separate | Collection SQLite absent from handover root; don't claim RC01 collection DB is shipped |
| Trust/authority | RC01 uses local policy and legacy optional hardware path | CP01 defines ordinary-mode split; CP02 must avoid implicit fallback and preserve pilot mode |
| Worktree references | Antigravity path is embedded in Desktop launcher and MCP instructions | Runtime must work if Antigravity worktree disappears; replacement must not depend on temporary Codex worktree |

This is an investigation snapshot, not a CP02 implementation proposal or install qualification. No production edits, app launch, or installation occurred.
