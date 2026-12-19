# CP02 Runtime Dependency Map and CP03 Baseline Reproduction

**Authority:** CP02 read-only/design preparation and CP03 baseline reproduction authorized by `VIP-RUL-386`; narrow CP03-A/B/C test-only remediation authorized by `VIP-RUL-391`.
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

The original eight-node CP03-A/B defects were reproduced against immutable CP00; targeted test-only fixes are now authorized by RUL-391 and tracked separately from production behavior.

## RUL-391 independent findings

- **CP03-C baseline:** the exact combined command `pytest --import-mode=importlib ...test_personal_local_mcp.py ...test_personal_local_search_session.py ...test_personal_local_search.py` reproduced 28 failures / 36 passes at CP00. The 21 personal-search-session/MCP-related failures share an imported test-module name collision: `test_personal_local_search_session` imports `test_personal_local_search`, which resolves to the integration module without the `_completed_receipt` helper. The plain/default collection command including unit and integration files named `test_personal_local_mcp.py` fails collection with pytest's duplicate-module `import file mismatch`. `--import-mode=importlib` removes that collection collision but exposes the inherited missing-helper import. RUL-391 authorizes a narrow shared helper extraction and unambiguous collection mode; no production changes are appropriate.
- **Xcode/Swift inspection:** pending diagnostic capture under RUL-391; syntax parse alone remains weaker than XCTest or app execution.
- **Offline containment:** PERSONAL_LOCAL calls `_require_offline_containment` before loading and its standalone path requires `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `PYTHONNOUSERSITE=1`. These controls validate process environment values. The earlier runs set them, but no network-denial monitor or packet-level observation was recorded; network-level containment is `NOT_OBSERVED`.
- **Blocked-operation supervision:** pending static path determination and generated subprocess checks. Never characterize test-double abort or environment flags as native-process termination or network isolation.

### RUL-391 blocked-operation review

Generated blocked-subprocess tests demonstrate the existing session mechanism can detect the marker, terminate an explicitly registered child worker, unwind a blocked construction/inference call, and release the session's MPS lock. The tests use a spawned Python child blocked in `signal.pause()`; they load no model.

The production PERSONAL_LOCAL opener's static path differs: it constructs `personal_runtime_loader` in-process, returns `ActualPilotRetrievalSession` without `worker_handles`, and the caller invokes `load_controlled_local_eg2_runtime` in that session process. While construction is blocked, `_loaded_text_runtime` is still `None`, so the stop watcher has no runtime abort hook. During blocked native inference the runtime abort hook is best-effort, but the operation is still in the same process/thread. Thus registered-child mechanism tests do not establish that the actual production path can terminate blocked native construction/inference. Mark this integrated behavior `NOT_OBSERVED`; CP01 needs an Architect decision on the narrow process-supervision seam before acceptance. No unapproved self-kill, daemon or shared-runtime architecture was introduced.

## CP03 TDD disposition after RUL-391

- Before targeted fixes, the immutable CP00 run of the exact eight F23 nodes failed 8/8: seven expired timestamps before intended assertions; the semantic-index test double rejected two forwarded identity kwargs.
- The updated focused test module then exposed one additional test still using wall-clock expiry; after moving authorization fixtures onto the frozen clock, the complete personal-local-search + semantic-index files passed 32/32 on the candidate.
- The exact original eight node IDs passed 8/8 on the candidate after CP03-A/B changes.
- CP03-C helper correction is now in progress and must be verified against the same exact combined command in both baseline and candidate, using `--import-mode=importlib` to avoid the known duplicate-basename collection error.

## CP02 — Runtime dependency map (preliminary)

| Surface | Current dependency | Observation / next package |
|---|---|---|
| Desktop launcher | Handover `.command` injects Antigravity worktree `src` and `experiments` into `PYTHONPATH`, with same worktree as `--project-root` | Confirmed CP02 runtime blocker; RUL-391 authorizes design preparation only |
| Desktop bridge | Swift `VIPDesktopApp.swift` supplies transport arguments, bridge launches Python child | Reuse existing transport; inspect build/output and executable discovery during CP02 design |
| MCP | `mcp_server.py` starts an independent process; handover runbook's copied launch config uses same Antigravity `PYTHONPATH` | Confirmed CP02 runtime blocker and separate process lifecycle |
| Python runtime | Existing external EG2 venv at `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313` | Python 3.13.18 arm64, torch 2.15.0, NumPy 2.5.5; not installed into app bundle |
| Model | Existing local EG2 model / runtime identity in handover evidence | No model download/duplicate authorized; exact installed path remains in private handover/runbook |
| FFmpeg | Handover runbook records `/opt/homebrew/bin/ffmpeg` and `ffprobe` | Machine-local absolute dependency; confirm launcher discovery/failure handling under CP02 |
| Previews | Existing bridge operations and Python FFmpeg path | No changes made; retain source immutability and generated preview boundaries |
| Persistence | Admitted index under private evidence root; policy and retrieval config separate | Collection SQLite absent from handover root; don't claim RC01 collection DB is shipped |
| Trust/authority | RC01 uses local policy and legacy optional hardware path | CP01 defines ordinary-mode split; CP02 must avoid implicit fallback and preserve pilot mode |
| Worktree references | Antigravity path is embedded in Desktop launcher and MCP instructions | Runtime must work if Antigravity worktree disappears; replacement must not depend on temporary Codex worktree |

### CP02 design preparation under RUL-391

Recommended candidate for review, not a frozen filesystem contract:

- Resolve one versioned release from a stable user-level `~/VIP-Workspace/runtime/releases/<release-id>` location. Desktop and MCP should use the same `current` pointer at launch, resolve it once to an immutable release path, and keep that resolved path for the process lifetime.
- Prefer a packaged Python source distribution installed into an already compatible user-owned environment, or a versioned source release imported from the stable runtime root; select only after comparing compatibility and deployment behavior. Do not import Python modules from Antigravity or Codex worktrees.
- Reuse the existing qualified Python 3.13 environment and already-installed local model assets. Keep environments/models outside release directories; do not duplicate large model data or download packages/models during CP02 without a separate authorization.
- Update both launch surfaces through a single runtime locator/config contract. Verify executable/model/FFmpeg discovery with actionable failures and no privileged install.
- Switch `current` atomically only after staging and validating a release. Existing processes retain their resolved old path. Rollback atomically restores the prior pointer; retain previous releases until no process uses them.
- Keep persistent indexes/config/logs in stable user data paths, separate from code releases. The observed handover does not ship the independent library collection DB.

This is design preparation only. No production edits, application launch, installation, package operation or model activity occurred.

## CP03 exact reproduction/remediation evidence under VIP-RUL-391

- Baseline worktree: detached exact CP00 `f2829156b3250fdd2138636664ad9a2f1377114d`; all commands used Python 3.13.18 and the retained environment with pytest 9.2.0. The eight original F23 nodes failed 8/8 at baseline (seven expired-fixture failures, one stale adapter signature).
- Candidate exact eight nodes: **8 passed** after deterministic test clock and forwarding double corrections.
- Broader targeted command (unit + integration MCP and session/search files, plus semantic-index unit file) used `--import-mode=importlib`: baseline **28 failed, 36 passed**; candidate **68 passed**. On default pytest import mode, explicitly collecting the two files both named `test_personal_local_mcp.py` fails before tests with `import file mismatch`.
- The inherited `_completed_receipt` helper collision is corrected by importing a uniquely named helper module from the unit test directory, rather than relying on whichever `test_personal_local_search` module wins `sys.path` ordering. This is a narrow helper extraction, not a general test package reorganization.
- No production code changed for these three inherited CP03 failure families. Expiry validation remains untouched; the semantic-index test asserts both forwarded source identity kwargs; helper data remains structurally identical.
