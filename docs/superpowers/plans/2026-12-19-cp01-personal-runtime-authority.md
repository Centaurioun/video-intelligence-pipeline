# CP01 Personal Runtime Authority Simplification Plan

**Authorization:** `VIP-RUL-386`, disposition `CP01_TDD_IMPLEMENTATION_AUTHORIZED`.
**Base:** `e65ab0646f10cce21e588e0d331049effad1046a`.
**Seam ruling:** `VIP-RUL-387`, disposition `OPTION_A_APPROVED / CP01_IMPLEMENTATION_CONTINUATION_AUTHORIZED`.
**Integrity ruling:** `VIP-RUL-388`, disposition `MATERIAL_COMPATIBILITY_FINDING_ACCEPTED / CAPABILITY_AND_READER_SPLIT_APPROVED / CP01_CONTINUATION_AUTHORIZED`.
**Stop-marker ruling:** `VIP-RUL-389`, disposition `EXISTING_LOCAL_STOP_MARKER_REUSE_APPROVED / CP01_CONTINUATION_AUTHORIZED`.

## Goal and scope

Add an explicitly selected, deterministic personal-product runtime mode that can use the existing admitted generation and retrieval engine without cumulative query/session/model-load entitlements, pilot-policy expiry, mandatory Secure Enclave/helper/trust setup, or pilot TTL. Preserve all fixed-query and hardware-backed historical behavior. Keep per-query validation, model/resource bounds, cancellation, emergency stop, offline containment, index integrity/provenance, and clean teardown. Reuse the existing retrieval/runtime and transport code; do not add a model, database, authentication system, policy language, daemon, or UI rewrite.

## Inspected seams

- Desktop and MCP startup share `src/vip_fvs/actual_pilot_search_transport.py` through `bridge.py` and `mcp_server.py`; the selected transport is explicit in `validate_actual_pilot_retrieval_ambiguity`.
- Existing `LOCAL_POLICY` open-query path has bounded per-session state plus cumulative `max_queries`, `max_campaign_model_loads`, durable ledger, policy expiry and configured session TTL in `ActualPilotRetrievalSession`, `_compute_open_query_budgets`, and config loader. These contracts must stay unchanged for historical mode.
- The current ordinary personal APIs (`personal_local_search.py`, `personal_local_search_session.py`, and `personal_local_library_session.py`) require finite, signed session/query authorization and are not a valid unlimited personal-mode seam without replacing their contract.
- `VIP-RUL-387` specifically selects Option A: extend `ActualPilotRetrievalSession` and its Desktop/MCP startup config with a closed explicit `PERSONAL_LOCAL` runtime mode. Do not implement the separate personal library session in CP01.
- Historical test fixtures in `tests/vip_fvs/test_open_query_local_policy.py` cover expired policy, TTL, durable budgets, emergency stop and transport parity. Preserve these assertions.

## Historical contracts to keep unchanged

`LOCAL_POLICY` schema, expiry and operation/workspace checks; `HARDWARE_SE` contracts; fixed-query digests and budgets; existing pilot run-budget/canonical-ledger semantics; admitted-generation identity and immutable artifact checks; B12 protected files; source PTS/timebase and source hashes; RC01 backup, local checkpoint, source corpus and admitted index.

## Minimal implementation path (binding Option A)

1. Extend the existing explicit transport selector with closed `PERSONAL_LOCAL` mode; fail on missing/unknown/conflicting modes. Do not infer it from missing pilot authority or fallback between modes.
2. Add a personal authority context that authenticates the existing admitted generation, BUILD/admission/seal/provenance commitments, model/runtime identity and user-level configuration, without requiring an active pilot grant, local policy expiry, hardware signature, or root trust.
3. Reuse `ActualPilotRetrievalSession` retrieval/model lifecycle/scoring/projection. Isolate authority/lifecycle handling at entry and session boundaries; do not scatter bypasses through historical validators. Personal results carry an explicit marker, retain all hit identity and source-native timing, and never claim pilot authority.
4. Remove cumulative personal query/session/model-load entitlements; retain useful diagnostics. Keep bounded per-operation resource limits, one resident model, MPS exclusive lock, emergency stop, validated input, offline containment, index/source integrity, cancellation and deterministic teardown.
5. Wire both Desktop and MCP startup to select this same mode explicitly. Preserve historical mode defaults and all contracts.
6. Do not expand indexing or source corpus, rebuild the admitted generation, download packages/models, or modify the RC01 handover/checkpoint.

### RUL-388 authority-reader constraint

`PersonalLocalRetrievalAuthority` and `PersonalLocalAdmissionTrustExpectation` are distinct sealed capabilities. Do not construct or impersonate a pilot retrieval authority, budget, or release. Verify pinned generation/revision, manifest/artifact/SQLite/vector/seal/admission digest chain, original BUILD/admission evidence identities, model/representation compatibility, and source temporal provenance. Historical records remain read-only. Expected anchors come from the selected config or independent local reference, not only from the artifact being verified. A digest chain is integrity relative to those anchors, not adversarial cryptographic authenticity; this is accepted for the single-owner threat model. Use explicit type dispatch and keep historical validators mandatory. Additional required tests are CP01-T18…T30 from RUL-388.

### RUL-389 emergency-stop enforcement

Check the canonical home-relative `VIP-Workspace/policy/EMERGENCY_STOP` marker independently of historical policy validation. Cover startup, model construction, active inference, idle residency, marker inspection failure and clean lock/runtime teardown. Cancellation and session closure remain separate controls. A revoked session never resumes after marker removal; a subsequent fresh session may start. Additional required tests are CP01-T31…T38.

## Rejected alternatives

- Raising numeric budgets or repeatedly renewing pilot policy: still creates artificial cumulative entitlements and preserves pilot expiry semantics.
- Globally weakening `LOCAL_POLICY`/`HARDWARE_SE`: breaks historical evidence and fixed-query contracts.
- Removing existing signed personal APIs: risks unrelated compatibility; retain them unless focused integration shows an unavoidable use.
- Extending `PersonalLocalLibrarySearchSession` (Option B): rejected by `VIP-RUL-387` because the RC01 delivered application currently uses `ActualPilotRetrievalSession`; revisit in CP05 only for documented retrieval-path consolidation.
- New model daemon/shared runtime/UI framework: outside CP01, reserved for CP04/CP06 and requires separate design evidence.

## TDD and acceptance

Before production edits, add generated-fixture tests for explicit mode selection/rejection; >64 queries; >2 session restarts and model loads; clock beyond pilot TTL and policy expiry; missing hardware/helper/root trust; invalid query rejection before expensive work; emergency stop; resource ceiling; corrupted index fail-closed; unchanged fixed-query and hardware-backed behavior; Desktop/MCP provenance parity; source/vector integrity; and ordinary launch without signing/Touch ID/sudo. Use deterministic clocks and runtime doubles, not many real model queries or waiting 30 minutes.

Run the exact eight CP03 baseline node IDs against current production before implementation and retain signatures. After each behavior change run the narrowest meaningful tests, then all CP01 acceptance tests, relevant historical suites, Swift Desktop tests if startup wiring changes, workspace verifier and secret audit before push. Once synthetic checks pass, run the separately authorized live verification only within VIP-RUL-386 bounds: existing eight-video corpus and EG2 runtime, <=3 serialized sessions, <=12 text queries total, one resident model per session, no embedding/index rebuild/source mutation/network/download. Verify source and index integrity and worker teardown. Keep a durable acceptance matrix for T01–T38, distinguishing synthetic, historical, and bounded live evidence.

## Review and integration

Freeze a candidate commit before a cold-start review. If native isolated review binding remains unavailable, label the review Controller-performed and report that limitation. Keep all CP01 changes and records on `codex/vip-personal-product-completion-20261219`; never push to canonical main or the RC01 backup. Reverify ancestry and exact remote state before every non-force push.
