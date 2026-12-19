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

At the RUL-391 design stage, static inspection found the production opener still loaded EG2 in-process and registered no worker; the integrated blocked-operation behavior was `NOT_OBSERVED` then. VIP-RUL-392 subsequently approved the existing supervised-process seam, and commit `17437d0` wires the PERSONAL_LOCAL loader through `PersonalLocalModelWorker`. Current generated verification and remaining limits are recorded in `CP01_F02_AND_CP02_DESIGN.md`.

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
- **Test invocation guidance:** when explicitly collecting the unit and integration MCP files together, use `pytest --import-mode=importlib` to avoid their duplicate `test_personal_local_mcp.py` module basename. Include `src`, `experiments`, `tests/vip_fvs/unit`, and (for those MCP selections) `tests/vip_fvs/integration` on `PYTHONPATH` so the application imports and test helper imports resolve deterministically. Example: `PYTHONPATH=src:experiments:tests/vip_fvs/unit:tests/vip_fvs/integration python -m pytest --import-mode=importlib -q <selected test paths>`. This is the documented targeted collection contract, not a claim that every repository test passes under one invocation.
- The inherited `_completed_receipt` helper collision is corrected by importing a uniquely named helper module from the unit test directory, rather than relying on whichever `test_personal_local_search` module wins `sys.path` ordering. This is a narrow helper extraction, not a general test package reorganization.
- No production code changed for these three inherited CP03 failure families. Expiry validation remains untouched; the semantic-index test asserts both forwarded source identity kwargs; helper data remains structurally identical.

## VIP-RUL-392 CP02 release design packet (2026-12-19)

### Observed import and launch graph

The Desktop bridge launch builder in `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` currently receives `pythonPath` and `projectRoot` from persisted startup settings and sets `PYTHONPATH` to `<projectRoot>/src:<projectRoot>/experiments`. The transport then launches `vip_fvs` Python modules. That contract makes any configured checkout a runtime dependency. The code import roots are split: application modules live under `src/vip_fvs` and `src/gate0`; persistent index support is imported as `persistent_local_index` from `experiments/persistent_local_index`. Retrieval also reaches `ordinary_v2_output_evidence`, model loader/identity/runtime modules, and admission/authority modules. MCP is an independent Python process using `vip_fvs.mcp_server`; it has no Desktop process sharing and needs the same stable source roots, Python environment and model assets. The import contract therefore includes both `src` and `experiments`; shipping only the `vip_fvs` package is insufficient unless the `persistent_local_index` dependency is separately packaged.

### Packaging alternatives

| Alternative | Advantages | Costs / risks | Disposition |
|---|---|---|---|
| Versioned source tree (`application/src`, `application/experiments`) | Minimal build transformation; naturally preserves namespace roots and licenses; easiest parity with repository imports | Runtime remains a source checkout layout; must include the complete runtime dependency closure; manifests must cover all shipped files | Viable fallback and best first implementation if wheel boundaries fail |
| Wheel(s) | Standard Python install/metadata; content hashes and dependency metadata are straightforward | No repository packaging metadata currently defines VIP and `persistent_local_index`; creating that boundary risks missing experiment modules or widening packaging scope | Preferred only after proving a narrow, reproducible package boundary, otherwise not selected |
| Fully bundled standalone application | Self-contained Python/dependencies; strongest interpreter stability | Duplicates large ML/runtime dependencies, complicates notarization/native libraries, adds updates and storage costs, and conflicts with reusing existing qualified environment | Reject for this personal runtime iteration |

Recommendation: ship a versioned immutable source release under `~/VIP-Workspace/runtime/releases/<release-id>/application/{src,experiments}` and use the already-qualified Python environment by explicit path. Keep existing model assets, indexes, configs and user state outside releases. This is not a full clone: CP02 must materialize an allowlisted source/runtime closure and hash every copied file. Reconsider wheels only if a local packaging experiment demonstrates a clean import-complete boundary without broad package refactors or downloads.

### Runtime selection, lifecycle and rollback

Use a small user-owned runtime locator/configuration shared by Desktop and MCP. It resolves `current` once at launch to a canonical immutable release directory, validates the release manifest and required entrypoints, then passes that absolute resolved path to child processes. Desktop's stable launcher must derive Python, source roots and `projectRoot` from this resolver; MCP's documented invocation must call the same resolver and retain its resolved release for process lifetime. Neither launch surface may import from a repository checkout. Preserve the existing configured Python 3.13 environment and local model root by reference; verify their versions and required imports before activation. Resolve FFmpeg/FFprobe from configured or standard user PATH candidates, fail with actionable diagnostics when unavailable, and avoid embedding `/opt/homebrew` as a runtime assumption.

Stage a new release in a unique sibling temporary directory, verify its manifest and import/startup smoke checks, then atomically replace the `current` symlink/pointer on the same filesystem. Existing processes keep their resolved old release. Rollback atomically restores the prior target; retain old releases until a later explicit cleanup mechanism can establish that no processes use them. Never edit an activated release in place. Runtime directories remain user-owned; no sudo or privileged installation. The manifest should bind source commit/tree, complete source-file inventory hashes, release ID, Python executable/version/architecture, imported dependency names/versions/origins, model reference and expected identity, app build/version, runtime config schema, launcher versions and FFmpeg/FFprobe resolution. Do not commit machine-private absolute paths in source or release metadata; runtime-generated manifests may contain local paths with user consent implied by local operation.

### CP04 coexistence and verification plan

Desktop and MCP remain independent processes, so a model-free runtime can serve both concurrently. F02 retains the existing global exclusive MPS lock around active model ownership. CP04, not CP02 or F02, will decide any shared model service or coordinated concurrency architecture. CP02 verification should stage two temporary releases, resolve the same release from both launchers, run model-free imports with the Antigravity and Codex worktrees omitted from `PYTHONPATH`, verify each imports `persistent_local_index` from the active release, prove already-started processes keep the old immutable path after pointer switch, and prove rollback selects the old release. Confirm index/config/model roots remain outside the release and unchanged. No actual application install, RC01 modification, model call, package download or archive operation is part of this design packet.

### Open CP02 implementation decisions

The repo has no root `pyproject.toml`, `setup.py` or `setup.cfg`; `apps/macos/VIPDesktop/Package.swift` only packages the native app. A versioned source release is therefore the lowest-risk initial shape. The native UI currently presents editable Project folder and Python executable fields; CP02 implementation must decide whether these remain as advanced overrides or become resolved diagnostics, while ensuring normal launches always use the durable runtime. Stable launcher/API details and build artifact ownership are to be frozen in CP02 implementation plan before edits.

### Existing compatible environment observed for the design

Read-only inspection of `/Users/yusuf/VIP-Workspace/environments/vip-eg2-v2-mcp-py313/bin/python` reports Python `3.13.18`, `arm64`, MCP/mcp-types `2.3.0`, NumPy `2.5.5`, PyTorch `2.15.0`, Transformers `5.27.0`, sentence-transformers `6.3.0`, and jsonschema `4.26.0`. The environment's `httpcore2 2.18.1`, `httpx2 2.18.1`, and `idna 3.21` match the EG2 lock, while `requirements/vip04-mcp.lock` pins `2.17.0`, `2.17.0`, and `3.20`. The existing combined environment is usable but the two locks cannot both be applied literally without reconciling this transitive drift. No packages were installed and no registry access occurred. The design recommends referring to this existing qualified environment and making the chosen dependency set and observed versions explicit in the installed-release manifest; do not mutate its packages as part of CP02 implementation without an approved dependency design.

### CP02 implementation acceptance sequence

1. Freeze an allowlisted runtime source manifest from the approved campaign commit/tree; prove it contains every application and `experiments/` import used by the Desktop and MCP production entrypoints.
2. Stage one model-free release under a temporary user-owned directory. Verify the source manifest hashes and release manifest identity without touching the existing RC01 installation.
3. Resolve one immutable release via the common locator from both Desktop and MCP launch construction, with the worktree roots excluded from `PYTHONPATH`, PATH and project-root selection.
4. Launch model-free import probes through each actual installed entrypoint and assert module `__file__` origins for `vip_fvs`, `gate0` and `persistent_local_index` point inside that release.
5. Confirm runtime Python executable/version/architecture and imported dependency origins match the existing compatible environment; confirm model identity is referenced without copying or loading model files.
6. Stage a successor release, atomically switch `current`, verify new launches resolve the successor while an already-started probe keeps the original immutable release, then atomically roll back and verify old release selection.
7. Inject missing Python/dependency/FFmpeg/FFprobe cases and verify actionable diagnostics and that activation leaves the previous selection intact.
8. Compare library/index/config/model roots and preserved RC01 handover identities before/after model-free staging; no file content under those roots may change.

These are design acceptance criteria only. No runtime staging, app launch or RC01 operation has been performed under CP02 yet.
