# R258 — Qualified Runtime Product Entrypoint and Lifecycle Design

**Goal:** `VIP07-R193-REAL-WORLD-QUALIFICATION`
**Task:** `VIP07-R258-SHARED-CORE-QUALIFIED-RUNTIME-PRODUCT-ENTRYPOINT-DESIGN`
**Base:** `3f917a766d7ae506d3c7f65f23b2ed44bd8fcf71`
**Status:** Proposed for Principal Architect adjudication
**Scope:** One design document; no implementation, test-source, model, media, trust, or admission operation.

## 1. Decision summary

R257's reachability gap is real, but it is not closed by adapting `PilotRuntime` directly into ordinary product startup. The current pilot runtime is constructed under an attempt-specific BUILD release, a verified phase authority, a bounded `PilotRunBudget`, and a supervised child deadline. Its output then passes a distinct attestation and pilot-only admission step before retrieval under the same attempt. Ordinary product search instead accepts a checked representation runtime plus an independently admitted index identity. The legacy process-local product cache can serve a reusable process session, but explicitly refuses `direct-modality-v2`.

**Recommended disposition:** preserve the V2 refusal and keep the qualified pilot composition isolated until an existing product-serving authority can authorize V2 runtime construction and ordinary search over independently admitted V2 output. Reuse the qualified model, encoder, scoring and PTS/timebase components after that boundary is established; do not reuse the attempt's BUILD release, budget, consumed reservation, pilot-only admission or retrieval authority as ordinary serving authority. Current repository evidence does not establish the required V2 product-serving construction/admission contract. Record this as a concrete prerequisite for R258 implementation adjudication rather than inventing a new authorization mechanism here.

This is an architectural proposal for review, not an implementation release. R256 remains deferred by the Owner; retrieval usefulness and ground truth remain unestablished. All R257 holds continue.

## 2. Intent and boundaries

The intent is to make the already qualified direct-modality runtime reachable through the product's shared CLI, MCP and desktop VIDEO search path while preserving repeated ordinary searches, independent authorization phases and the existing model/scoring core.

Goals:

- Establish the right lifecycle boundary between one supervised pilot attempt and reusable product serving.
- Reuse the existing shared search and transport paths if an applicable authority contract exists.
- Define precise fail-closed behavior and future acceptance criteria without activating any capability.

Non-goals and anti-goals:

- Do not expose or cache the current `PilotRuntime` in ordinary startup.
- Do not let a normal search initiate BUILD, reuse an expired or consumed attempt grant, or treat pilot-only admission as ordinary admission.
- Do not add a second model loader, encoder, ranker, retrieval framework, database, general PKI, issuer registry, persistent runtime manager, or orchestration subsystem.
- Do not infer source rights, operational trust, product admission, retrieval usefulness, or production readiness from R193/R254 evidence.
- Do not change synthetic/default-disabled behavior, source immutability, source-native PTS/timebase attribution, or evidence classifications.

## 3. Current contracts and lifecycle

| Existing component | Contract evidenced in source | Lifecycle / limitation relevant to R258 |
|---|---|---|
| `resolve_process_local_real_eg2_bundle()` in `trusted_discovery_context.py` | Product startup's process-local cache keyed by explicit real-EG2 startup identity; stale cache is cleared on identity change or loader failure. | Reusable for the supported product profile; deliberately refuses `direct-modality-v2` with `REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE`. It has no V2 serving authority input. |
| `load_receipt_first_pilot_runtime()` in `pilot_runtime.py` | Validates the pinned qualification receipt, direct-modality identity, pre-call binding, authority and run budget before runtime construction. Operational mode requires an exact non-test operational BUILD release and matching preconstruction proof. | Issues an attempt-bound `PilotRuntime`, not a product-serving session. It does not accept an independent product-serving authority contract. |
| `PilotRunBudget` and `run_actual_pilot_lifecycle()` | Shared budget is authority-issued, query/scope-bound, bounded and terminal on expiry/termination. The supervised execution path requires a live `RUNNING` reservation and deadline. | One supervised BUILD-to-RETRIEVAL attempt. The release/reservation/budget are not a reusable entitlement for arbitrary later user queries. Child process termination bounds the pilot process lifetime; no general V2 serving-session lifetime contract is established. |
| `build_actual_pilot_index()`, output verification and pilot admission | BUILD output is sealed, independently attested and published as `ACTUAL_PILOT_ONLY_ADMITTED`; retrieval revalidates the same release, build, output, admission and budget. | Preserves proof continuity inside that pilot attempt. Pilot-only admission is not evidence of ordinary product admission. |
| `retrieve_actual_pilot_video_windows()` | Uses the same `PilotRuntime` and a verified retrieval authority bound to the BUILD authority, release, budget and exact admitted output. | Correct for supervised pilot retrieval; it cannot silently be detached from the pilot attempt lifecycle. |
| `search_admitted_video()` / product handlers | Accepts a checked synthetic or controlled real `VIDEO_WINDOW` runtime and an existing generic admission receipt plus generation/revision identity. | Ordinary serving contract is admission-first. It does not itself authorize V2 construction, run BUILD, or convert pilot-only admission into ordinary admission. |
| CLI, MCP, desktop bridge | Share existing VIDEO search handlers; startup resolves the runtime before requests. | The V2 pilot composition is not wired into normal startup. Desktop currently omits the real-EG2 startup tuple and retains its synthetic default. |

Source anchors inspected: `src/vip_fvs/trusted_discovery_context.py`, `pilot_runtime.py`, `pilot_authority.py`, `pilot_execution.py`, `pilot_index.py`, `pilot_retrieval.py`, `video_serving.py`, and the existing R240 composition and R228 readiness tests. This document records source inspection only; it is not a new test result.

## 4. Approaches considered

| Approach | Trade-off | Disposition |
|---|---|---|
| Cache/expose the current `PilotRuntime` through ordinary CLI/MCP/desktop startup | Reuses a working object and minimizes wiring, but carries BUILD authority, a one-attempt budget, release/reservation identity and pilot phase state into a repeated-search surface. It risks reuse after expiry/consumption and blurs pilot-only admission. | **Rejected.** No demonstrated contract makes this safe. |
| Invoke the complete supervised pilot lifecycle as the product search path | Reuses the current composed pilot flow and keeps its phase checks, but turns ordinary search into a one-attempt supervised BUILD-to-RETRIEVAL operation with reservation/deadline requirements. It does not provide normal repeated search over already admitted data. | Candidate only for a separately named bounded pilot workflow; **not** the ordinary product route and not authorized here. |
| Reuse the qualified technical runtime components through product serving's distinct authority and existing ordinary admission contract | Keeps one model/scoring core and aligns with repeatable search over admitted data. It is preferred if the existing authority can authorize V2 construction and bind the runtime to independently admitted V2 output. | **Preferred target, conditional on a contract that current evidence does not establish.** No implementation can proceed on assumption alone. |
| Add a new persistent operational trust/runtime-management subsystem | Could define reusable authority and lifetime, but creates a new security/control plane beyond the identified gap. | **Rejected for R258.** Existing evidence does not justify it; no such authority is authorized. |
| Preserve the current V2 refusal and keep the route parked | Maintains fail-closed behavior and avoids reusing pilot permissions. Product reachability stays incomplete. | **Selected interim disposition** because no present V2 product-serving authority/admission composition is evidenced. |

The recommended direction is reuse of qualified technical components without conflating BUILD authority with product-serving authority. Until the missing product-serving contract is established, the selected executable behavior is the existing refusal, not an invented adapter.

## 5. Authority and lifecycle mapping

| Question | Current evidence | R258 design disposition |
|---|---|---|
| **W1 — Construction authority** | Product startup has an existing process-local real-EG2 configuration/cache for its supported profile. V2 is refused there. Pilot V2 construction requires the verified operational BUILD release, matching preconstruction evidence, phase authority and bound run budget. R240 test snapshots and R254 `LOCAL_EXPLORATORY` do not establish product-serving authority. | **Unresolved prerequisite:** identify an existing, independently verifiable product-serving authority that permits V2 construction while remaining distinct from BUILD. None is evidenced by this inspection. Do not reuse BUILD, local-exploratory, test-only, or historical qualification authority. Preserve the V2 refusal. |
| **W2 — Runtime lifetime** | Pilot runtime and budget are created inside the supervised attempt; budget expiry/termination is terminal, and pilot retrieval is reconciled to the same attempt. The process-local product cache has process scope for its supported configuration, but no equivalent V2 serving session contract exists. | If a valid serving authority is established later, serving runtime lifetime must be explicitly process/session-bound to its independently pinned identity, become unavailable on authority expiry/revocation or identity change, and be recreated only through that serving authority. Do not extend an attempt budget or one-shot release. Exact TTL/revalidation and shutdown mechanics remain for a separately granted implementation contract. |
| **W3 — Retrieval admission** | Pilot execution attests output and creates pilot-only admission before same-attempt retrieval. Ordinary search verifies the existing ordinary admission identity and qualification mode. R244/R247 retain that distinction. | Ordinary search must consume a generic independently established admission receipt for the exact V2 generation/revision and artifact commitments. It must not treat `ACTUAL_PILOT_ONLY_ADMITTED`, a pre-run release, test proof, or R254 result as ordinary admission. No conversion or bypass is defined here. |
| **W4 — Shared transport** | CLI, MCP and desktop bridge use the existing shared VIDEO search/handler family; current runtime startup differs and does not resolve V2. | Keep one startup/serving composition boundary for all three surfaces, with transport adapters supplying no authority. The shared boundary must consume the same validated serving context and ordinary admission contract. Do not place separate proof logic in CLI, MCP or Swift bridge. This boundary is a design constraint; no new API or class is authorized by R258. |
| **W5 — Failure behavior** | Existing boundaries use typed proof classes, closed identity checks, explicit mode classification, refusal codes, cache invalidation and terminal budgets. Pilot and product serving use different admission readers. | Refuse before V2 construction or query encoding on absent, malformed, expired, revoked, consumed, mismatched, test-only or wrong-purpose authority; stale model/index/source/application identity; absent/nonordinary admission; or failed output verification. Do not fall back from failed actual V2 startup to a fake runtime silently. Preserve explicit synthetic/default-disabled behavior when no real serving selection was made. Exact public error mapping is implementation work. |

## 6. Proposed lifecycle, conditional on authority adjudication

The target separation is:

```text
Ordinary product request (CLI / MCP / desktop)
  -> shared VIDEO serving boundary
  -> independently verified product-serving construction authority
  -> qualified shared V2 technical runtime (reusable only inside that authority lifetime)
  -> ordinary admission verifier for an independently attested V2 index revision
  -> shared admitted-window search with existing PTS/timebase attribution
```

The existing pilot lifecycle remains separate:

```text
one supervised pilot attempt
  -> BUILD release + one-shot reservation + bounded run budget
  -> build and seal exact index output
  -> independent output verification / attestation
  -> pilot-only admission
  -> retrieval authority bound to that same attempt and budget
  -> terminal phase evidence
```

No arrow converts pilot authority into product-serving authority. The first diagram describes a required future composition only if the Architect identifies an existing contract for its authority and admission edges. If no such contract exists, the current refusal remains the only supported route until a separately reviewed architecture/authority decision.

## 7. Future acceptance criteria

These criteria are for a possible later implementation grant; they do not authorize implementation now.

1. A single shared CLI/MCP/desktop startup boundary selects synthetic/default-disabled or explicitly authorized V2 serving. Transport-specific code cannot mint, alter or broaden authority.
2. V2 construction requires a non-test proof whose verified purpose is product serving, whose identity matches the pinned model/runtime/processor/profile/application commitment, and whose validity is checked before construction and each serving session boundary. A pilot BUILD release or `LOCAL_EXPLORATORY` grant cannot satisfy it.
3. The V2 serving lifetime is defined and bounded independently of a pilot attempt. Expiry, revocation, mismatch, shutdown or terminal authority state makes the runtime unavailable; consumed pilot reservations/budgets are never reused or refunded.
4. Ordinary search requires an independently verified ordinary admission for the exact V2 index generation, revision, profile, source/window inventory and output commitments. Pilot-only admission, R240 fixtures and R254 evidence are rejected.
5. Output is independently reconciled and attested before ordinary admission. A process-authored digest or pre-run proof alone cannot authorize its output.
6. CLI `query-video`, MCP `search_video`, and desktop VIDEO search use the same serving and admission contracts. Existing source-native PTS/timebase and evidence-class behavior remains unchanged.
7. Missing, expired, revoked, consumed, wrong-purpose, mismatched and test-only proof cases refuse before model construction or serving; no unauthorized path silently selects the real model or downgrades an explicit real selection to fake/synthetic.
8. Model-free synthetic tests demonstrate the positive shared composition only with nonqualifying test doubles and demonstrate all relevant fail-closed cases. Such tests establish software behavior only, not operational trust, rights, actual model qualification, usefulness or production readiness.

## 8. Anticipated implementation paths and separate prerequisites

If a later Architect directive authorizes implementation, likely inspection/ownership paths are:

- `src/vip_fvs/trusted_discovery_context.py` for the existing process-local startup boundary and its V2 refusal.
- `src/vip_fvs/cli.py`, `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, and `src/vip_fvs/bridge.py` for shared product startup/transport wiring.
- `src/vip_fvs/video_serving.py`, `src/vip_fvs/video_retrieval.py`, `src/vip_fvs/reference_admission.py`, and the relevant persistent video admission reader for ordinary serving and admission compatibility.
- `src/vip_fvs/pilot_runtime.py`, `pilot_execution.py`, `pilot_index.py`, and `pilot_retrieval.py` only for reusing qualified components while retaining the pilot boundary; avoid changing frozen or protected contracts without an explicit path grant.
- Focused CLI/MCP/bridge/product-serving tests plus the narrow authority/admission regressions identified by the implementation packet.

Before real product-serving V2 can be considered, an independently authorized authority contract must exist for reusable product-serving construction; product/source rights must be established for the data; V2 output must have independently verified ordinary admission; revocation/expiry semantics and runtime lifetime must be defined; and source/product workflow acceptance remains separate. No such prerequisites are created or activated by R258. R256's worksheet remains untouched.

## 9. Refinement record

Six focused review passes were used to challenge this boundary without reopening R257 or R240:

| Pass | Challenge | Result |
|---|---|---|
| 1 — Existing evidence | Could accepted R193 qualification or R254's real-source run prove ordinary V2 serving authority? | No; technical qualification and one exploratory execution remain distinct from operational serving and ordinary admission. |
| 2 — Construction authority | Could the pilot BUILD release be treated as a reusable product startup grant? | No; its purpose, workload, reservation, attempt and budget are bound to a supervised BUILD phase. |
| 3 — Lifetime | Could a process cache make the pilot runtime reusable for repeated queries? | No; caching changes object reachability, not authority lifetime. The pilot budget and reservation remain attempt-bound. |
| 4 — Data/output admission | Could pilot-only admission feed ordinary search directly? | Not established; ordinary search verifies its own admitted snapshot contract. Output attestation and ordinary admission must remain explicit. |
| 5 — Shared transport and failure | Could each surface wire the pilot loader independently and fail back to synthetic? | Rejected; duplicate authority logic risks divergence, while silent fallback can conceal a failed explicit V2 request. Keep one shared boundary and explicit mode behavior. |
| 6 — Minimum scope | Is a new persistent trust subsystem necessary to resolve the identified gap? | No evidence supports one. Preserve the V2 refusal and return the precise missing-contract blocker for Architect adjudication. |

## 10. Decision requested from the Principal Architect

Please adjudicate whether the next technical step should:

1. identify and pin a specific existing product-serving authority/admission contract that supports qualified V2, enabling a separately scoped shared-composition implementation; or
2. keep the V2 product route parked because no such contract exists, and direct any future Owner-delegated architecture decision needed to establish a separate serving authorization contract.

Until that ruling and a separate implementation packet, `PilotRuntime` remains confined to its supervised pilot/exploratory lifecycle, the normal process-local resolver continues to refuse V2, and no model/media/trust/admission/production/Gate operation is authorized.

```text
R257_FINAL_ADOPTION = ACCEPTED
R257_PRODUCT_ENTRYPOINT_GAP = CONFIRMED
R258_DESIGN = READY_FOR_ARCHITECT_ADJUDICATION
R258_DIRECT_PILOT_RUNTIME_PRODUCT_WIRING = REJECTED
R258_EXISTING_V2_PRODUCT_SERVING_AUTHORITY = NOT_ESTABLISHED
R258_CURRENT_V2_DISPOSITION = PRESERVE_FAIL_CLOSED_REFUSAL
R258_IMPLEMENTATION_PLANNING_AUTHORIZED = FALSE
R258_IMPLEMENTATION_AUTHORIZED = FALSE
R256_HUMAN_EVALUATION = DEFERRED_BY_OWNER
RETRIEVAL_USEFULNESS = NOT_ESTABLISHED
GROUND_TRUTH = NOT_ESTABLISHED
ADDITIONAL_MEDIA_ACCESS_AUTHORIZED = FALSE
ADDITIONAL_MODEL_LOAD_AUTHORIZED = FALSE
ADDITIONAL_INFERENCE_AUTHORIZED = FALSE
OPERATIONAL_TRUST_ACTIVATION_AUTHORIZED = FALSE
OPERATIONAL_ADMISSION_AUTHORIZED = FALSE
PRODUCTION_ACTIVATION_AUTHORIZED = FALSE
CANONICAL_MAIN_INTEGRATION_AUTHORIZED = FALSE
GATE_PROMOTION_AUTHORIZED = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
```
