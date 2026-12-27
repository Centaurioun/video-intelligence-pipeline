# R09-A assembled delivery receipt

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`  
**Packet:** R09-A, assembled synthetic Workspace delivery closure  
**Evaluated source:** `90473f7819276a3a707af42e3d3bec22a8be6d56`  
**Tree:** `74b5a36d64ca33c9b363e63903c1343edb95e5cd`  
**Scope:** Existing generated-only Workspace evidence plus current-candidate headless delivery checks. This receipt does not qualify Personal Local, production delivery, or product-wide completion.

## Evidence and provenance

The R06 native Workspace/MCP receipt evaluated commit `38b2e5b71f5f95cff3d850cf1c9b81d08d88b29b` (tree `89b5717d75b96626d2c55eb422347abd1e543fc0`). That commit is an ancestor of this R09-A source. R06 records controller-reported native observations accepted by RUL-012 for its bounded generated slice. This R09-A work did not repeat that GUI journey.

Current-candidate headless checks were run from this worktree with the existing Python 3.13 project environment at `/Users/yusuf/Repos/video-intelligence-pipeline/.venv`, and `PYTHONPATH=src:experiments` resolving imports to this worktree. The exact command was:

```text
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q tests/vip_fvs/integration/test_vip_runtime_packaging_rehearsal.py tests/vip_fvs/integration/test_personal_local_bridge.py::test_bridge_close_closes_all_owned_sessions_after_workspace_failure tests/vip_fvs/integration/test_mcp_server.py::test_startup_refusal_and_clean_eof_shutdown
```

Result: **5 passed in 16.67s**. The packaging module contains three tests; the other two cases exercise Bridge close behavior and MCP refusal/EOF shutdown. A first attempt with system Python 3.14 could not import `pytest`. A retry with the existing project environment but without the required `PYTHONPATH` failed collection (`vip_fvs` not found). The final command above supplied the repository's documented import path and passed. These failures were environment/collection setup issues, not behavioral RED results.

## Delivery transition record

| Transition | Evidence and class | Disposition |
|---|---|---|
| Reproducible assembly and upgrade/rollback | Current-candidate generated headless test builds v1/v2 release directories from temporary synthetic Git repositories, activates each, resolves the active release and verifies the delivery manifest. It rolls back to v1 and checks that generated collection data and MCP configuration remain byte-identical. **Direct test result.** | Demonstrated for the test fixture and release helper path. This is not a packaged macOS application installation or a user-host delivery rehearsal. |
| App executable and runtime identity | Current-candidate packaging tests inspect the app build script and plist contract; release tests launch generated desktop and MCP surfaces and verify version, release ID, executable path inside the active release and terminology resolution. **Direct headless test result.** R06 separately reports an assembled Swift executable digest and ad-hoc signature verification. **Controller-reported, RUL-012 accepted within R06 scope.** | Python release-surface identity is covered by the generated test. R06's executable identity belongs to its recorded build; no new native app binary was assembled here. |
| Isolated Workspace startup and generated-state restart | R06 reports an isolated generated Workspace startup, four generated synthetic sources, generation `d4b6f3be…`, eight rows, native search, preview, save, app cold restart, collection reopen and source-native PTS/timebase/stream handoff. **Controller-reported native GUI; accepted by RUL-012 for this slice.** The current packaging test independently activates/releases in temporary state and verifies generated state across restart/rollback. **Direct headless test result.** | Workspace evidence is bounded to R06's accepted scenario. It does not establish Personal Local behavior or broad generation compatibility. |
| Bridge connection, interruption and recovery | Current-candidate Bridge close test passes, including closure of owned sessions when workspace shutdown fails. **Direct headless test result.** R08 records separate component tests for unchanged-source resume and changed/missing-source refusal, and a synthetic multi-source interruption case. **Prior generated test evidence, as summarized in R08.** | Lifecycle teardown and component recovery have evidence. No assembled native Workspace Bridge interruption followed by reconnect/recovery was observed in this packet. |
| Missing or incompatible runtime refusal | Packaging tests exercise delivery verification and fail-closed release construction when a required pinned terminology artifact is absent. The MCP test exercises startup refusal. **Direct headless test results.** | These are specific helper and service refusal paths. A native Workspace missing/incompatible runtime presentation and recovery was not observed. |
| Independent MCP startup, retrieval and termination | R06 reports that, after the GUI was closed, an ordinary stdio client initialized an independent MCP process and compared an eight-result search against CLI; all eight detail lookups resolved and matched the search references within that process. **Controller-reported; RUL-012 accepted within the synthetic scope.** Current-candidate MCP test covers startup refusal and clean EOF shutdown. **Direct headless test result.** | Independent retrieval is established for one generated query in R06. R09-A did not rerun MCP retrieval from the assembled native delivery; restart-stable transient references and broader parity are not established. |
| Clean shutdown | The Bridge close test and MCP clean EOF test passed on the current candidate. **Direct headless test results.** R06's ordinary MCP client sequence is recorded, but its receipt does not provide a separate native Bridge disconnect/reconnect trace. | The named process/service cleanup cases passed. An end-to-end native Workspace shutdown trace was not added. |

## Result

The evidence supports a **partial generated delivery closure**: current-candidate release assembly, version activation, manifest verification, restart/rollback preservation, Bridge owned-session close, and MCP refusal/clean-EOF behaviors passed focused headless tests. The R06 native Workspace discovery journey and independent one-query MCP retrieval remain accepted inherited evidence for their exact generated scope.

The packet does **not** establish a single assembled native Workspace session spanning startup, Bridge interruption and recovery, runtime incompatibility presentation, independent MCP retrieval from that delivery, generated-state restart, and clean shutdown. The reconnect/recovery transition, native refusal presentation, and full assembled native lifecycle remain `NOT_OBSERVED`. Personal Local is a separate route and was not accessed or inferred from Workspace evidence. Real or protected media, real models, providers, operational libraries, production installation, and canonical-main integration were not used.
