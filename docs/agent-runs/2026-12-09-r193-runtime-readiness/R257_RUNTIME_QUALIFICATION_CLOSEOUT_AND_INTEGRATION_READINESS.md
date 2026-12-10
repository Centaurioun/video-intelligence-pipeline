# R257 — Runtime Qualification Closeout and Product Integration Readiness

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R257-RUNTIME-QUALIFICATION-CLOSURE-AND-PRODUCT-INTEGRATION-READINESS`
**Disposition:** `R256_DEFERRED_BY_OWNER / R193_RUNTIME_EVIDENCE_PRESERVED / PRODUCT_ENTRYPOINT_GAP_CONFIRMED`

## 1. Scope and repository identities

This bounded readiness assessment uses the existing accepted R193 review, implementation, verification, and execution records plus read-only source inspection. It does not rerun the 86-commit history as a certification campaign.

| Ref | Branch / role | Commit | Tree | Observed state |
|---|---|---|---|---|
| Execution candidate | `codex/vip07-r193-runtime-readiness-20261209` | `f7e0f10fa6739e575a2314fac540c0e125550e4f` | `9bc3af1b31976cd90d695e1a6190bba266a51104` | Clean, signed; direct `origin` ref equals candidate |
| Engineering recovery baseline | `antigravity/vip07-shared-product-retrieval-recovery-20261206` | `009da153779fd9a6d77bf08d3335d6bf8bb9457a` | `74d5886cedf1c1e9748d3b2da994e806048c21a4` | Direct `origin` ref confirmed |
| Canonical main | `main` | `8b726fdb38835b808deddf6a654b22575abb3889` | — | Local, tracking, and direct remote observations agree; unchanged |

The execution candidate is a verified fast-forward descendant of the engineering recovery baseline: 86 commits ahead, zero behind. Its three-dot delta contains 121 paths, 25,694 insertions and 215 deletions, including 71 R193 run documents and changes across 18 `src/vip_fvs` files and 22 VIP tests. Git ancestry makes a future fast-forward mechanically possible; it does not make the whole branch a reviewed product integration candidate. The existing writer lease remains with this execution lane. No ref was moved.

## 2. Accepted evidence reused

- R233 accepted the qualified direct-modality POINT / VIDEO_WINDOW runtime and phase-separated, model-free pilot lifecycle. Its accepted contract states that the historical R223 loader binding is not current operational permission and that safe actual-pilot loader reuse required a distinct operational boundary.
- R240 was adopted at R244 as a model-free software-contract result. It did not establish operational issuer trust, source-specific rights, actual-pilot admission, production use, or real-world retrieval usefulness. No further R240 review or implementation reopening is required.
- R254 produced one successful, separately authorized `LOCAL_EXPLORATORY` real-source execution. R255 preserved and adopted that evidence. It demonstrates a bounded real-source model execution and ranking; it does not establish human relevance, retrieval usefulness, generalizable accuracy, operational admission, or product-path reachability.
- The Owner deferred R256 human relevance evaluation. Preserve the frozen local worksheet and private candidate mapping unchanged. `RETRIEVAL_USEFULNESS` and `GROUND_TRUTH` remain `NOT_ESTABLISHED`.

These are distinct claims: technical runtime qualification and one real-source exploratory execution are achieved at their recorded scopes; product workflow integration, usefulness, and operational qualification are not thereby established.

## 3. Product reachability matrix

| Surface | Existing relevant route | R193 qualified-runtime reachability | Readiness finding |
|---|---|---|---|
| CLI | `query-video` selects an explicit `vip07-real-eg2-video-direct-modality-v2` profile in `src/vip_fvs/cli.py` and asks `resolve_process_local_real_eg2_bundle` for the runtime. | **Not servable.** `src/vip_fvs/trusted_discovery_context.py` explicitly rejects this version with `REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE`; the R240 `load_receipt_first_pilot_runtime` is not the CLI product startup path. | A flag/profile branch exists, but it cannot reach the accepted V2 runtime through the ordinary query path.
| Native MCP | `src/vip_fvs/mcp_server.py` constructs existing read-only product handlers and can expose `search_video` from trusted startup configuration. | Startup calls the legacy process-local real-EG2 bundle resolver, which defaults to `p13-v1`; the V2 pilot runtime and its operational release validation are not wired into this entrypoint. | Existing tool surface is reusable; qualified V2 startup is not connected.
| macOS desktop | `VIPDesktopApp.swift` exposes VIDEO search through its Python bridge, which dispatches to the same product handler family. | The UI startup-settings projection does not forward the real-EG2 fields; absent those fields, bridge launch selects `--fake-embedder`. The displayed status explicitly describes a local synthetic runtime. | VIDEO search is present for the synthetic path; no user-facing path reaches qualified V2.
| Shared pilot core | `pilot_runtime.py`, `pilot_execution.py`, `pilot_index.py` and `pilot_retrieval.py` implement receipt-first qualification, authority checks, indexing and retrieval. | Actual pilot startup is invoked from the supervised pilot-execution lane. Product CLI/MCP/bridge startup does not construct this `PilotRuntime`. | Qualified component exists separately from the product's normal startup adapters.
| R254 exploratory lane | `vip_fvs.local_exploratory` runs the named bounded exploratory workload through its supervised execution identity and consumed reservation. | This is not invoked by CLI, MCP or desktop product entrypoints. | Preserve as evidence; do not treat `LOCAL_EXPLORATORY` as ordinary product admission.

Source anchors inspected: `src/vip_fvs/cli.py` (`_product_runtime`); `src/vip_fvs/trusted_discovery_context.py` (`validate_real_eg2_startup_flags`, `resolve_process_local_real_eg2_bundle`); `src/vip_fvs/mcp_server.py` (`_build_server`); `src/vip_fvs/mcp_tools.py` (`build_video_search_tool`, `build_product_handlers`); `src/vip_fvs/pilot_runtime.py` (`load_receipt_first_pilot_runtime`); `src/vip_fvs/pilot_execution.py`; `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift`.

The existing `video_serving.search_admitted_video` remains the shared product search surface for admitted `VIDEO_WINDOW` data; its `CheckedRealEG2Runtime` contract is not itself a bridge to the new receipt-first pilot runtime. The desktop detail view also states that preview/playback and collection actions are unavailable for VIDEO_WINDOW results, so the current UI is not yet the complete approved discovery workflow.

## 4. Default safety and acceptance gaps

The desktop's current configuration selects the synthetic embedder when no real-EG2 startup tuple is supplied, and its UI does not pass that tuple. CLI/MCP real-runtime construction requires explicit startup evidence and does not happen by loading R193 state as an ambient default. The R254 route is separately supervised, has a consumed one-run grant, and is classified `LOCAL_EXPLORATORY`.

The safety gap is at integration: the product's legacy direct-modality resolver refuses V2, while the receipt-first pilot loader with operational-release and phase-authority checks is not used by the normal product entrypoints. Reusing the legacy startup tuple or the R254 exploratory grant would not close that gap. Preserve fail-closed defaults and require any future V2 product startup to select an explicit, independently validated runtime/authority mode. No trust or admission control is to be bypassed or activated by this receipt.

Concrete remaining acceptance gaps:

1. One shared, explicit product-startup adapter must connect CLI, MCP and desktop/bridge to the accepted receipt-first V2 runtime while preserving their common VIDEO_WINDOW core and authorization checks.
2. Model-free reachability tests must prove ordinary defaults remain synthetic/disabled and test-only authority cannot be represented as actual admission.
3. The desktop workflow needs a separately scoped path to use authorized VIDEO_WINDOW results for the approved inspection/playback experience; existing detail behavior explicitly leaves these actions unavailable.
4. Human usefulness remains unverified because R256 was deferred. No accuracy, relevance, ground-truth, or Gate claim is supported.

## 5. Integration decision

| Alternative | Assessment |
|---|---|
| Integrate the entire accepted branch into the engineering baseline now | Not recommended. Fast-forward ancestry is real, but it would bring 121 changed paths and would leave the qualified V2 runtime unreachable from ordinary product startup. It would risk presenting a large qualification/exploration branch as usable product integration without closing the demonstrated route gap. |
| Retain the accepted runtime qualification as an isolated component until a specific product-entry gap is closed | **Recommended.** Preserve the clean, signed execution branch and its adopted evidence. The known V2 resolver refusal and missing receipt-first startup wiring are concrete, narrow gaps; no branch move or canonical-main merge is needed to record them. |
| Defer integration because a material compatibility or authorization regression has been established | Not selected. The current evidence shows an explicit protective refusal and an incomplete adapter, not a newly demonstrated regression in the accepted branch. If future exact-candidate review finds a regression, reassess then. |

Thus R257 recommends **no engineering-branch integration at this checkpoint**. This is a readiness disposition, not a rejection of the accepted runtime component.

## 6. Proposed next executable task

Propose `VIP07-R258-SHARED-CORE-QUALIFIED-RUNTIME-PRODUCT-ENTRYPOINT` for a separate Architect-issued implementation grant. Its narrow purpose should be to connect the existing receipt-first V2 `PilotRuntime` to the shared product startup boundary, then route the existing CLI `query-video`, independent MCP `search_video`, and desktop bridge VIDEO mode through that boundary. Keep the desktop's synthetic/default-off behavior explicit and make operational mode require the complete, freshly verified release/authority contract. Begin with model-free synthetic contract tests; they must prove one shared runtime path and fail-closed behavior when proofs, identities, or release status are missing or test-only.

The implementation packet should identify exclusive changed paths, a test plan, and an exact base before writes. It should not include additional actual model execution, real/protected media inspection, source downloads, trust-root activation, operational admission, production activation, canonical-main integration, or Gate promotion. Only after the adapter and independent verification are accepted should a new separately bounded real-workload decision be considered; this document grants none of those operations.

## 7. Closeout and binding limits

R193 has accepted technical qualification and preserved one bounded real-source exploratory execution. R256 human evaluation is `DEFERRED_BY_OWNER`; retrieval usefulness and ground truth remain unestablished. Product-entrypoint integration readiness is **not ready for branch integration** because qualified V2 is not reachable through normal product startup. The larger R193 Goal remains open.

No code, tests, runtime, model, source media, issuer status, trust, admission, or provider operation was changed or executed for R257. No engineering recovery or canonical-main ref was moved. This document is the sole authorized R257 path.

```text
R256_HUMAN_EVALUATION = DEFERRED_BY_OWNER
R256_WORKSHEET_PRESERVATION_REQUIRED = TRUE
R254_REAL_SOURCE_EXECUTION = ACCEPTED_AT_LOCAL_EXPLORATORY_SCOPE
R255_EVIDENCE_ADOPTION = ACCEPTED
R193_TECHNICAL_RUNTIME_QUALIFICATION = ACHIEVED_AT_RECORDED_SCOPE
R193_RETRIEVAL_USEFULNESS = NOT_ESTABLISHED
R193_GROUND_TRUTH = NOT_ESTABLISHED
R257_PRODUCT_V2_REACHABILITY = NOT_ESTABLISHED
R257_INTEGRATION_DISPOSITION = RETAIN_ISOLATED_PENDING_PRODUCT_ENTRYPOINT_GAP_CLOSURE
R258_IMPLEMENTATION = PROPOSED_ONLY
IMPLEMENTATION_CHANGES_AUTHORIZED = FALSE
ADDITIONAL_MEDIA_ACCESS_AUTHORIZED = FALSE
ADDITIONAL_MODEL_LOAD_AUTHORIZED = FALSE
ADDITIONAL_INFERENCE_AUTHORIZED = FALSE
OPERATIONAL_TRUST_ACTIVATION_AUTHORIZED = FALSE
OPERATIONAL_ADMISSION_AUTHORIZED = FALSE
CANONICAL_MAIN_INTEGRATION_AUTHORIZED = FALSE
GATE_PROMOTION_AUTHORIZED = FALSE
EXISTING_WRITER_LEASE_RETAINED = TRUE
R193_GOAL_COMPLETE = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
```
