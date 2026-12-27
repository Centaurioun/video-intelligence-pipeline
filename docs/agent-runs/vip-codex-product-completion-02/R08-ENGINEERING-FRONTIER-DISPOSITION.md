# R08 engineering frontier disposition

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`
**Ruling:** RUL-014, authorized packets R08-A / R08-B / R08-C
**Evaluated executable candidate:** `38b2e5b71f5f95cff3d850cf1c9b81d08d88b29b` (`89b5717d75b96626d2c55eb422347abd1e543fc0`)
**Evidence basis:** bounded generated/headless checks and the reviewed prior native Workspace evidence cited below.

This reconciles the seven VIP-FIN-26 rows named in RUL-014 against the current candidate and focused generated evidence. It does not close operational, real-model, real-corpus or product-wide acceptance.

## Full 31-row current-candidate crosswalk

| Task | Current disposition on `38b2e5b…` | Remaining action / boundary |
|---|---|---|
| A11 | Generated admission, indexing and persisted generation were observed in the R06 Workspace slice. | Full supported delivery and independent occurrence/revision matrix remain partial; continue R03-B synthetic lifecycle. |
| A12 | Native POINT cold-reopen was accepted for the R06 Workspace slice. | Full publication compatibility and stale/incompatible generation cases remain open. |
| A21 | Generated ingest components exist; complete current-candidate interruption/reconciliation journey not accepted. | Cover through bounded generated R03-B; no real ingest. |
| A22 | Real/private generation remains `NOT_OBSERVED`. | Held for rights, private-source admission and runtime authority. |
| B11 | Runtime identity and bounded routes exist; current installed real-runtime qualification is absent. | Carry pinned identity/refusal checks in synthetic delivery; no real model. |
| B12 | Fake-runtime and identity/refusal implementation exists. | Real weights, MPS, execution and qualification held. |
| B21 | Retrieval/fallback layers exist; semantic usefulness has no current human/real evidence. | Preserve current route and generated contract checks; utility study held. |
| B22 | One named synthetic query has accepted source and temporal parity. | Broader query/relevance and real archive evidence remain unobserved. |
| B23 | Live admitted-generation route is not qualified. | Held behind live source/model authority. |
| C11 | No Owner-selected private corpus admission. | Held; no corpus selection or media read. |
| C12 | Protocol readiness template is `PREPARED_ONLY`; no human gold. | Generated dry-run use only; no joint freeze or real study execution. |
| C21 | Generated retrieval-to-scorer composition exists; focused synthetic tests pass. | No human relevance or real utility claim. |
| C22 | No paired study has been frozen or executed. | Held behind admitted corpus, B12 and C12 joint freeze. |
| C23 | No human panel judgments. | Held. |
| C24 | No human/real study outputs or utility decision. | Held. |
| D11 | Native generated search was observed; full counts/pages/stale/missing-index matrix is open. | Cover supported states during R03-B; keep real libraries out. |
| D12 | Visible cached preview was accepted in the R06 Workspace slice. | Corrupt/missing and broader source-specific preview refusal cases remain open. |
| D13 | Generated POINT save, cold reopen and PTS/timebase/stream handoff were accepted. | WINDOW and full validity matrix remain partial; player frame correspondence is not established. |
| D21 | Headless refusal matrix and one native missing-policy refusal are accepted in their tested scopes. | Representative native stale/replaced, corrupt preview, incompatible ref and authority refusals remain open. |
| D22 | Genuine SwiftUI Search, preview, playback, save/reopen and target seek accepted for the R06 synthetic Workspace slice. | Personal Local context remains blocked; no product-wide or real-media claim. |
| D23 | P1/P2 generated-source behavior was reported/accepted within the R06 slice. | P3/P4 byte/frame correspondence remains `NOT_OBSERVED`; W06 sandbox remains held. |
| D24 | A complete Workspace synthetic search-to-saved-reference journey is accepted in bounded scope. | Personal Local and full end-user operating contexts remain open; no exact-frame claim. |
| E11 | Ordinary local stdio MCP retrieval was observed with GUI closed. | Full delivered startup, shutdown, interruption and restart rehearsal remains open. |
| E12 | CLI-to-MCP same-query parity was accepted for one generated query. R07-A2 now preserves normalized rows. | No broad-query parity; keep capability/availability differences explicit. |
| E21 | Ordinary local MCP client retrieval exists for the same synthetic slice. | Assisted/fallback and complete delivered-client route remain partial; cloud/provider route held. |
| F11 | W06 sandbox harness is not qualified. | Held; no sandbox bypass. |
| F12 | Sandboxed native startup path is not qualified. | Held pending F11; no sandbox mutation. |
| F21 | Focused unchanged/changed/missing-source recovery cases pass. | Full assembled delivery interruption and restart remains open. |
| F22 | Small generated CLI process latency and sampled RSS recorded; no archive-scale measurement. | Keep R08-B bounded; no stress workload or extrapolation. |
| F23 | Applicable GitHub Actions workflows passed 6/6 on the published slice; CodeScene failed. | R06-D remains open; no canonical merge. |
| F24 | Temporary generated packaging/restart/rollback test and component lifecycle tests pass. | Full integrated delivery evidence is partial; production release/signing remains held. |

This crosswalk is a current evidence delta against the older published `R03-C / current-evidence-03` register, whose evaluated candidate is `0badbea…`. It preserves the distinctions among implementation, synthetic qualification, operational qualification and acceptance rather than rewriting historical evidence as current.

| Task | Current implementation and evidence | Current disposition | Dependency-ready work |
|---|---|---|---|
| **B12** bounded EG2 model pass, MPS and teardown | Loader/runtime contracts are in `src/vip_fvs/eg2_model_loader.py` and `src/vip_fvs/eg2_runtime.py`; Personal Local transport has a deterministic fake text runtime. Existing fake-runtime, identity and refusal cases are in `tests/vip_fvs/unit/test_eg2_model_loader_ordinary_v2_build.py` and `tests/vip_fvs/integration/test_personal_local_mcp.py`. | Real weights, MPS, model execution and qualification remain **HELD**. Test-only fake construction does not qualify a real model or issue Personal Local authority. | Reuse fake-runtime, binding and refusal tests. No model operation is part of this packet. |
| **C12** independent paired-study protocol | `docs/superpowers/specs/2026-12-26-vip-c12-study-protocol-readiness.md` is an extensive readiness audit and protocol template. It declares `PREPARED_ONLY`, `GOLD_ACCEPTED=false`, `human_gold_accepted=false`, and study execution unauthorized; it requires joint C11/C12/B12 freeze at C22. | Preparation exists; no joint freeze, human gold, real-corpus study or utility claim. | Use only its preregistered input/output, missingness, abstention and blinding rules in generated dry runs. Do not freeze or execute a real study under R08-A. |
| **C21** connect results to PairResult scorer | `src/vip_fvs/retrieval_study_run.py` and `src/vip_fvs/retrieval_study_adapter.py` contain adapters, `PairResult`, `run_study` and metric recomputation. `tests/vip_fvs/integration/test_c21_personal_local_retrieval_to_study.py` composes generated Personal Local hits with the scorer. | Model-free composition is present and focused generated tests passed. The test supplies synthetic labels and does not establish human relevance or real retrieval utility. | Reuse existing composition and tests. No duplicate scorer implementation is justified by current evidence. |
| **F21** interrupted build recovery | Recovery and checkpoint logic are in `src/vip_fvs/personal_library_indexing.py` and `src/vip_fvs/multi_source_recovery.py`. Existing focused tests cover unchanged-source resume, changed/missing-source refusal and multi-source interruption. | Component recovery is implemented and covered; complete assembled native delivery/recovery remains open. | Continue integration in R03-B using isolated generated data and existing recovery cases. |
| **F22** workload, performance, resource and recovery limits | Resource sampling is available in `src/vip_fvs/personal_model_resources.py`; a generated process-level measurement was recorded in [`R08-B-GENERATED-PROCESS-MEASUREMENT.json`](R08-B-GENERATED-PROCESS-MEASUREMENT.json). | One eight-row deterministic fake-embedder query on three fresh CLI processes was measured. This is not in-process throughput, real-model behavior or archive-scale evidence. Full F22 acceptance remains open. | Preserve the bounded measurement and its limitations. Further generated workload measurement must remain small and attributable; no stress run is authorized. |
| **F23** model-free convergence and cross-route tests | PR #522 contains the evaluated candidate; RUL-012 accepted the native Workspace synthetic slice and RUL-013 accepted CLI-to-MCP parity for one query. Applicable GitHub Actions checks on the published candidate passed 6/6; CodeScene separately failed. | The named synthetic slice is accepted; integration and CodeScene findings are not closed, and canonical-main merge is not authorized. | Continue only scoped corrections on the controlled PR #522 path after the receipt review gate and candidate-bound verification. |
| **F24** attributable setup/restart/rollback/release evidence | `tests/vip_fvs/integration/test_vip_runtime_packaging_rehearsal.py::test_full_packaging_install_restart_and_rollback_rehearsal` passed, along with Bridge shutdown and MCP clean-EOF/refusal tests. R06 Workspace and MCP evidence is in [`R06-WORKSPACE-MCP_RECEIPT.md`](R06-WORKSPACE-MCP_RECEIPT.md). | Generated test rehearsal and one Workspace-plus-MCP slice exist. Connected Personal Local is blocked by its authority prerequisite; complete assembled-product delivery and production release remain unaccepted/held. | Continue reproducible synthetic assembly, runtime identity, lifecycle, interruption/recovery and refusal reconciliation. Do not claim F24 complete from the component test or synthetic demonstration alone. |

## Verification record

- `tests/vip_fvs/integration/test_c21_personal_local_retrieval_to_study.py`, `tests/vip_fvs/unit/test_retrieval_study_run.py`, `tests/vip_fvs/unit/test_retrieval_study_adapter.py`, and two focused F21 cases: **72 passed** in 1.11 seconds.
- Packaging, Bridge shutdown/partial-initialization teardown, and MCP startup refusal/clean EOF: **4 passed** in 3.25 seconds.
- Python was 3.13 from the existing primary checkout environment; `PYTHONPATH=src:experiments` resolved to this exact worktree. These are generated/headless checks.
- No model, provider, real/private media, operational Personal Local library, sandbox bypass, production install, canonical merge or Gate promotion was exercised.

## Separate blocked authority path

RUL-014 released read-only R07-C reconciliation and did not authorize construction of a generated-only Personal Local authorization record or trust anchor. The connected Personal Local journey is therefore `BLOCKED_BY_AUTHORITY_PREREQUISITE`; current source presence and test-only direct authorization fixtures do not establish an application-supported admission workflow.

- `src/vip_fvs/personal_local_search_transport.py` reopens an existing canonical authorization record, verifies its digest and model identity, and constructs an executor. Its fake embedder is injected only after that authority opens.
- `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` parses a preexisting authorization-record path, SHA-256 and pinned model fields and forwards them on launch. The desktop code inspected here does not issue those records.
- `src/vip_fvs/cli_personal_local_library.py::_run_query` reads and checks an authorization record supplied on the command line. `--initialize` initializes a session from that already supplied record; this function does not issue it.
- `tests/vip_fvs/integration/test_personal_local_mcp.py::test_mcp_stdio_subprocess_fake_embedder_runs_library_search_end_to_end` builds a generated library and directly creates an authorization fixture through test helpers before launching the MCP process. This verifies the test-only route, not an application-level generated admission workflow.

Focused verification of the fake model gate, fake-embedder subprocess MCP path and reopen-only transport passed 3/3 tests. No operational library or session was opened or changed. The first transition required for R06-C remains blocked, while R03-B Workspace delivery work continues independently.
