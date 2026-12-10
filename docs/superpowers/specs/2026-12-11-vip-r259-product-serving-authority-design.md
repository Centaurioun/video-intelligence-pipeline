# R259 — Minimum Qualified V2 Product-Serving Authority Design

**Goal:** VIP07-R193-REAL-WORLD-QUALIFICATION
**Task:** VIP07-R259-MINIMUM-QUALIFIED-V2-PRODUCT-SERVING-AUTHORITY-DESIGN
**Base:** 87233968b59e6d942d9e74b12027d6d32eacfa0e
**Status:** Proposed for Principal Architect adjudication
**Scope:** One design document; no implementation, tests, trust provisioning, model/media operation, admission, or integration.

## 1. Decision summary

Adopt two deliberately different authorization cases rather than extending the pilot's operational trust roles into a generic product entitlement:

1. **Local owner-controlled product session:** a real-model session may be selected only by an explicit local operator action at product startup. The selection is process-local, short-lived, bound to one qualified model/runtime identity and one independently admitted index identity, and grants query over already admitted VIDEO_WINDOW output only. It cannot build or admit an index, access a source, or persist beyond the process. This is a local use decision, not an operational trust proof, issuer credential, or product/source-rights claim.
2. **Production or remotely managed serving:** require an independently delegated, narrowly scoped PRODUCT_SERVING authority and existing independent admission for the exact index. The current operational trust V2 role set is closed and has no such role; it must not be silently widened. If this deployment mode is later needed, introduce a versioned extension through an explicit issuer/trust decision and review. No enterprise PKI or second trust subsystem is justified.

For the immediate local product objective, the recommended target is case 1. The local interactive launch is the authority event; a historical qualification receipt remains technical qualification evidence only. Independent admission remains a separate necessary condition. The product stays fail-closed for explicit real V2 selection until its implementation is separately approved and ordinary V2 admission evidence is available. This design authorizes no runtime operation.

## 2. Intent, goals, and boundaries

The goal is to use the already qualified EmbeddingGemma 2 V2 runtime for repeated local search without loading it on every query, while keeping model construction, source rights, index admission, and retrieval permission separate. CLI, MCP, and desktop should converge on one shared serving boundary.

### Goals

- Specify the smallest local session authority and its finite lifecycle.
- Reuse the existing qualified loader, model identity checks, process-local session cache, signed evidence primitives, ordinary admission verifier, and shared VIDEO search path where their semantics fit.
- State precisely what a local explicit selection does and does not authorize.
- Keep the pilot's supervised BUILD-to-RETRIEVAL lifecycle independent from ordinary product search.
- Give a later implementation planner executable positive and negative predicates without claiming operational trust is provisioned.

### Non-goals and anti-goals

- No actual model load/inference, source/media access, trust activation, admission, provider call, production activation, canonical-main integration, or Gate promotion.
- No conversion of qualification evidence, LOCAL_EXPLORATORY, BUILD release, consumed reservation, pilot budget, pilot output attestation, or pilot-only admission into product-serving authority.
- No silent addition of PRODUCT_SERVING to the existing operational issuer's role set.
- No general-purpose PKI, issuer registry, persistent credential service, runtime manager, or second retrieval stack.
- No inference of source rights or useful retrieval from local ownership, a local selection, a synthetic test, or technical model qualification.

## 3. Existing evidence and reusable contracts

| Existing component | Established behavior | Design consequence |
|---|---|---|
| RealEG2StartupConfig and validate_real_eg2_startup_flags() | Require explicit startup inputs and pin receipt and, for V2, pre-call binding digests. | Reuse this explicit startup boundary; absence of selection continues to mean the existing default path. |
| resolve_process_local_real_eg2_bundle() | Caches a session bundle by startup identity and clears stale cache on identity change or loader failure. The V2 branch currently refuses with REAL_EG2_V2_SYNTHETIC_QUALIFICATION_NOT_SERVABLE. | Extend only behind a newly approved local-serving contract; retain that refusal until then. Cache identity must include the complete serving-session and admission identity. |
| load_controlled_local_eg2_runtime() | Constructs one physical model and both POINT and VIDEO_WINDOW encoders; V2 requires model-entry observations and a closed direct-modality identity. | Reuse the one model and qualified encoders; do not add another loader. Technical checks prove compatibility, not permission to use. |
| V2 pre-call binding / qualification receipt | Binds qualification and model/runtime commitments and is independently checked by the loader. | Treat as an immutable technical qualification input only. It is not an execution grant or issuer authorization. |
| search_admitted_video() / shared VIDEO handlers | Search receives a checked runtime plus an admission expectation and exact generation/revision identity. CLI, MCP, and desktop already share the VIDEO serving/handler family. | Keep one shared authority/admission boundary; transports pass user intent and cannot mint authority. Ordinary admission remains independent of local runtime selection. |
| pilot_trust_config.py V2 | Closed operational roles are BUILD, OUTPUT_ATTESTATION, and RETRIEVAL; root-protected config/helper are loaded only from fixed deployment paths. | Do not add a product-serving permission to those roles by implication. Those deployment assets are not assumed provisioned. |
| Pilot runtime / output admission | Bounded attempt-specific BUILD release, reservation, budget, output attestation, pilot-only admission, and same-attempt retrieval. | Keep the pilot chain unchanged and unusable as ordinary product authority/admission. |

The above are source-inspection findings from the R258-pinned repository revision, not new runtime or test observations. R258 already independently established that ordinary V2 serving authority and ordinary V2 output admission are not currently established.

## 4. Approaches considered

| Approach | Trade-off | Disposition |
|---|---|---|
| Route ordinary product search through the supervised pilot runtime and BUILD authority | Reuses an end-to-end composition, but makes a repeated query consume attempt-specific authority and budget, and couples search to BUILD and pilot-only admission. | **Rejected.** Wrong purpose and lifecycle. |
| Add a new local serving subsystem with its own keys, issuer registry, or PKI | Could centralize authorization but adds a second security control plane and provisioning/operations not required for a personally operated local product. | **Rejected.** No evidence supports this scale or dependency. |
| Treat the qualification receipt or existing operational roles as a reusable serving grant | Small code delta, but qualification says nothing about intent to serve and existing roles do not include product serving. | **Rejected.** It silently broadens authority. |
| Require an independently signed operational PRODUCT_SERVING role for every local interactive session | Strong independent delegation, but depends on the currently unprovisioned deployment root/helper and issuer decision. It prevents local development until that separate infrastructure is authorized and installed. | **Rejected as the local default; retained for production/remote management.** |
| Explicit local operator selection plus a process-local, identity-bound session, with independent ordinary index admission | Uses the existing local launch and process cache; leaves model construction visibly user-initiated and bounded; does not pretend to establish rights or admit output. | **Recommended for the local product target**, conditional on Owner/Architect adoption of local selection as the local authorization event and on ordinary V2 admission being separately established. |

This selects a local control contract, not a new cryptographic authority issuer. If the product's threat model requires protection against the same logged-in local operator who launches the application, local selection cannot satisfy it; then the independent signed production/remote authority is required.

## 5. Minimum local session contract

The design name is LocalProductServingSessionSelectionV1. It is an ephemeral, process-owned value created only from the explicit startup path; it is not a persisted signed credential and cannot be accepted by the pilot authority verifier.

| Field / property | Required value or rule |
|---|---|
| schema_id | Exact versioned value vip_fvs.local_product_serving_session.v1; unknown versions refuse. |
| purpose | Exact value LOCAL_PRODUCT_VIDEO_QUERY; no purpose aliases. |
| issuer | The currently logged-in local interactive operator, represented as an OS-local principal for audit. This identifies the intent source; it is not an independently trusted issuer or a cryptographic identity assertion. |
| selection_id | Fresh unpredictable process-session identifier; never used as a bearer token or written as a reusable grant. |
| model_identity | Exact qualification receipt digest, pre-call binding digest, model revision/weights digest, processor digest, direct-modality identity, runtime implementation digest, and POINT/VIDEO_WINDOW profile fingerprints. The qualification receipt remains non-authorizing evidence. |
| application_identity | Exact application source revision/tree and serving-entrypoint implementation identity captured at session construction. |
| operations | Closed singleton: QUERY_ADMITTED_VIDEO_WINDOW. Explicitly excludes model artifact acquisition, index BUILD/WRITE, source enumeration/opening, admission, attestation, export, and mutation. |
| index_identity | Exact independently verified ordinary admission receipt digest plus index generation/revision, profile, inventory/output commitments, and source/workload identity required by the ordinary admission verifier. Pilot-only admission is invalid. |
| issued_at / expires_at | Created at process startup; valid only while the creating process is alive and identities remain unchanged. An optional conservative maximum session age may be set by the product before release; no silent renewal. Expiry or any identity change invalidates the session. |
| process_binding | In-memory process nonce and PID/launch identity; not serialized to a cross-process transport and not accepted from a query request. Process exit destroys the session. |
| resource_limits | Reuse the established bounded local runtime configuration and one-model/two-encoder composition. No new general scheduler or unbounded query queue. Exact numeric budgets remain implementation configuration and are not invented here. |
| network_policy | Offline model/runtime operation. No external provider or model download. Source playback/network access is outside this authority and requires its existing separate policy. |
| revocation | Local operator stop, process shutdown, expiry, cache invalidation, runtime/model identity mismatch, admission revision change, or failed revalidation makes the session unavailable. Revoke by invalidating and releasing the process-local cache; no refund/reuse semantics. |

Creation requires all of the following before any V2 constructor call:

1. The local operator explicitly selects real V2 serving through the product startup interface. No ambient environment variable, request parameter, MCP tool argument, or default may make that choice.
2. The already approved technical qualification receipt and V2 pre-call binding validate against their pinned digests and exact runtime/model/processor/profile/application identities. They establish compatibility only.
3. A separately authorized execution envelope for the concrete model run is present where required by the governing operational policy. LocalProductServingSessionSelectionV1 does not replace that grant. Until such an envelope exists, model construction remains held.
4. The exact V2 index is independently admitted for ordinary search and its admission is revalidated at the serving boundary. A local session selection cannot create or upgrade admission.
5. Offline/resource constraints are checked before construction; failure to meet them refuses before the loader is called.

For subsequent queries, the shared serving boundary confirms the session is live and unchanged, then revalidates the exact ordinary admission and query scope. It accepts only a query over the bound VIDEO_WINDOW index. It does not reopen source media or initiate BUILD. Any failure after explicit V2 selection returns a typed unavailable/refusal result; it never silently downgrades to synthetic or pilot mode.

## 6. Trust and admission separation

The local session selection answers only: “Did the local operator explicitly ask this process to construct and use this exact qualified V2 runtime for admitted VIDEO_WINDOW queries during this process lifetime?”

It does **not** answer:

- whether the operator owns or has rights to source media;
- whether an index output was correctly produced or may be retained;
- whether an index is admitted for ordinary product search;
- whether serving is allowed on a shared machine, to other users, or in production;
- whether the model is retrieval-useful or suitable for the intended archive.

The ordinary admission proof is a separate prerequisite and must be independently verifiable by the existing admission authority. It must bind, at minimum, the exact admitted V2 generation/revision, model/profile and transformation identity, source inventory and rights/authorization references, output inventory/digests, and applicable policy. Admission is established only after independent output verification/attestation. A self-authored local digest or successful build is insufficient. No ordinary V2 admission issuer or admission artifact is presumed available by this design.

For a production or remotely managed session, replace the local interactive selection with a separately issued, non-test PRODUCT_SERVING grant. The grant must bind purpose, issuer/delegation, exact model/runtime/application identity, closed permitted operation set, exact ordinary admission/index identity, validity, revocation status, session limits and deployment audience. The existing V2 role configuration remains unchanged. If later approved, a narrowly versioned closed role-schema extension (for example, a new config schema with only PRODUCT_SERVING) may reuse the existing pinned configuration and signature verifier; it may not broaden BUILD/OUTPUT_ATTESTATION/RETRIEVAL or create an open-ended issuer registry. The current root-owned config, helper and issuer are NOT_OBSERVED as provisioned, so this production form is not presently executable.

## 7. Shared product composition and lifecycle

~~~
CLI / MCP / desktop explicit local selection
  -> shared product startup boundary
  -> validate technical qualification + separate execution grant
  -> verify exact ordinary V2 index admission
  -> construct one qualified EG2 model / POINT + VIDEO_WINDOW encoders
  -> process-local LocalProductServingSessionSelectionV1
  -> shared admitted VIDEO_WINDOW query and ranking
  -> source-native PTS/timebase attribution
  -> process exit / expiry / identity change invalidates session
~~~

The transports supply a query and explicit startup intent only. They do not select authority fields, extend expiry, choose an admission record, or mint a session. The same boundary is shared by CLI, MCP and desktop; presentation and playback remain separately governed.

~~~
Separate supervised pilot:
BUILD authority + one-shot reservation + bounded budget
  -> build -> output attestation -> pilot-only admission
  -> same-attempt retrieval -> terminal pilot evidence
~~~

There is no conversion edge from pilot BUILD authority or pilot-only admission into the ordinary product session or ordinary admission.

## 8. Failure behavior

Fail closed before model construction for absent/implicit selection, malformed or stale qualification identity, absent concrete execution grant, offline-policy violation, invalid/expired session, unverified/absent ordinary admission, pilot-only admission, rights/inventory mismatch, or wrong runtime/profile/application identity. Fail closed before query encoding for session expiry/revocation, cache key mismatch, changed index generation/revision, or failed admission revalidation. Preserve synthetic/default-disabled behavior only when no explicit real V2 selection was made. An explicit real selection failure is surfaced as a refusal and never hidden by fallback.

Test-only proofs and fixtures may exercise these branches but cannot create a session accepted by the real constructor and cannot mint operational trust. Tests must use spies/fakes to prove rejection occurs before model construction, without loading the checkpoint or touching media.

## 9. Acceptance criteria for a later implementation packet

1. Absent selection keeps current defaults and never loads V2; explicit V2 without each required proof refuses before constructor invocation.
2. The qualification receipt and pre-call binding are checked as technical identity evidence and are rejected wherever a serving or execution authority is required.
3. A separately scoped execution grant is checked under its own verifier; local session selection never constructs or substitutes that grant.
4. Local session identity is process-local, one-model, immutable, cache-key complete, and destroyed on exit, expiry, revocation, startup identity change, or model/admission mismatch.
5. Only QUERY_ADMITTED_VIDEO_WINDOW is possible through the session. BUILD, write, admission, source-open, attestation, and export attempts refuse.
6. Independent ordinary admission binds the exact V2 output/index revision and source rights; absent or pilot-only admission refuses. No code path promotes pilot output to ordinary admission.
7. CLI, MCP and desktop resolve through one shared composition; request/transport values cannot broaden authority or force fallback.
8. Positive and negative tests are model-free and media-free. Test trust never satisfies real operational admission or execution.
9. Tests preserve current PTS/timebase and evidence-class contracts. No claim of retrieval usefulness, source rights, model execution, production readiness, or real-media behavior follows from the synthetic tests.
10. Production/remote serving remains unavailable until an independent issuer/delegation and versioned PRODUCT_SERVING trust policy are approved and provisioned.

## 10. Anticipated implementation paths and remaining prerequisites

Likely later implementation ownership, subject to a separate plan and path grant:

- src/vip_fvs/trusted_discovery_context.py: explicit real V2 selection and process-local session lifecycle/cache identity.
- src/vip_fvs/eg2_model_loader.py: preserve frozen qualified construction/pre-call checks; add no authority bypass.
- src/vip_fvs/video_serving.py and existing product startup/handler composition: one shared session+ordinary-admission boundary.
- src/vip_fvs/cli.py, mcp_server.py, and bridge.py: transport intent/wiring only.
- Existing ordinary admission verifier and relevant persistent video index/admission reader: independently bind exact V2 outputs, rights and revision.
- Focused model-free unit and contract tests for fail-closed constructor boundary, process lifetime, stale cache, wrong-purpose and pilot/ordinary admission separation.

Remaining external/authority prerequisites are concrete:

1. **Owner/Architect product decision:** accept explicit local operator launch as sufficient local product-serving intent for a single-user, owner-controlled process. If not, name the independent authority expected for local launches. This design recommends the explicit local selection because it avoids imposing an unprovisioned production trust root on personal local development.
2. **Execution authority:** the governing one-run or equivalent grant must separately permit actual model construction/inference for any concrete run. This design grants none; current actual model operation remains held.
3. **Source rights and output admission:** identify an authorized issuer and exact policy/evidence needed to admit an actual V2 index for ordinary retrieval. No source rights or ordinary V2 admission issuer/artifact is established here. Until then, no real index may be served.
4. **Production/remote delegation:** only if that deployment is required, an independent issuer must expressly receive the new closed PRODUCT_SERVING purpose and an installed verifier/trust snapshot must be independently approved and provisioned. Current operational roles stay unchanged pending that separate decision.
5. **Retrieval evaluation:** R256 human evaluation and ground truth remain deferred/not established; authority design does not change them.

The design is viable for the intended local product as a minimal code contract, but its concrete actual use remains gated on items 2 and 3 and Owner/Architect adoption of item 1. If the only acceptable authority is an independent PRODUCT_SERVING issuer, the exact blocker is that the issuer/delegation and root-protected trust configuration/helper are not provisioned or authorized; no local proof can substitute. The ordinary V2 admission issuer and rights evidence are independently absent either way. No further architecture infrastructure is justified until those decisions/evidence exist.

## 11. Refinement record

Six focused passes pressure-tested the design against the R259 requirements:

| Pass | Challenge | Resolution |
|---|---|---|
| 1 — Prior authority | Can R193 qualification or R254 exploratory execution authorize repeatable serving? | No. Qualification is technical evidence; R254 is not an ordinary product grant. |
| 2 — Cheapest local authorization | Must a single-user local process require a separate cryptographic issuer? | Not by default. Explicit local operator selection can be the local intent event, subject to Owner/Architect adoption; it is not an operational trust proof. |
| 3 — Constructor safety | Could startup selection skip qualification or the separate execution grant? | No. Selection cannot replace either; both are checked before construction. |
| 4 — Admission and rights | Can local selection or a process-authored digest establish rights/admission? | No. Exact output/index admission and rights remain independent and unestablished until an authorized issuer/evidence path exists. |
| 5 — Process lifecycle | Can a process cache preserve authority after process exit or identity drift? | No. Binding is process-local; expiry, shutdown, revocation, and any identity/admission change invalidate it. |
| 6 — Deployment scaling | Should local work require production trust configuration, or should current operational roles be widened? | Neither. Keep local owner intent separate; reserve any production PRODUCT_SERVING role for an explicit, versioned independent delegation. |

## 12. Decision requested

Please adjudicate the recommended minimum contract: explicit local operator selection authorizes only construction/use of the specified qualified runtime for the creating local process, while a separate concrete execution grant and independent ordinary V2 index admission remain mandatory. Confirm whether the local product is within that single-user owner-controlled threat model. If so, issue the next implementation-planning directive only after separately confirming the ordinary V2 admission authority prerequisite and applicable execution boundary. If not, identify the required independent local issuer/delegation and the decision owner for establishing it.

~~~
R258_DESIGN = ACCEPTED
R259_MINIMUM_LOCAL_SESSION_AUTHORITY = PROPOSED
LOCAL_SELECTION_IS_OPERATIONAL_TRUST = FALSE
QUALIFICATION_RECEIPT_IS_EXECUTION_GRANT = FALSE
PILOT_BUILD_AUTHORITY_REUSED = FALSE
ORDINARY_V2_ADMISSION = INDEPENDENT_AND_REQUIRED
SOURCE_RIGHTS = NOT_ESTABLISHED
ORDINARY_V2_ADMISSION_ISSUER = NOT_ESTABLISHED
PRODUCTION_PRODUCT_SERVING_ROLE = NOT_PROVISIONED
IMPLEMENTATION_PLANNING_AUTHORIZED = FALSE
IMPLEMENTATION_AUTHORIZED = FALSE
ACTUAL_MODEL_OR_MEDIA_OPERATION_AUTHORIZED = FALSE
TRUST_ACTIVATION_OR_ADMISSION_AUTHORIZED = FALSE
MAIN_INTEGRATION_OR_GATE_PROMOTION_AUTHORIZED = FALSE
CONTINUE_EXECUTION = TRUE
END_TURN_AUTHORIZED = FALSE
~~~
