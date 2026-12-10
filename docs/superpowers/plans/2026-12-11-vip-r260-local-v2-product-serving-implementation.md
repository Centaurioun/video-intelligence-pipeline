# R260 Local V2 Product Serving Implementation Plan

> **For implementation agents:** execute this plan in order using the repository's TDD workflow. Keep each work package on the exact writable paths below, preserve the exclusive R193 execution-branch writer lease, and stop before any operational boundary listed at the end.

**Goal:** Implement owner-controlled offline local V2 video search with explicit operator intent, a separately pinned bounded model-execution session, independently admitted ordinary V2 indexes, one physical model load per session, repeated authorized queries, and shared CLI/MCP/desktop composition.

**Architecture:** Keep the existing qualification and physical loader as the source of checked model/runtime objects. Add a closed local product-serving session contract that verifies an independently supplied session-grant envelope and consumes its construction reservation once, then keeps separate query budget state alive until expiry/shutdown. Add a versioned ordinary V2 admission receipt whose expected commitments and source-rights evidence are supplied independently of the index builder; verify sealed output evidence before publication and again before reading. Compose both through a single product-serving session factory used by every transport. Existing operational pilot and exploratory grants, roles, qualification receipts, and fake/test paths remain distinct and cannot authorize this service.

**Technology:** Existing Python package and pytest suites; canonical JSON/SHA-256 identities, frozen dataclasses and `Mapping` schemas, injected clocks and model factories for deterministic tests; existing sealed verifiers, representation profiles, persistence readers/writers, `RealEG2SessionBundle`, and `search_admitted_video`.

**Approved baseline:** R260 directive issued against `7a53e38d76150872437902fc636db1fab2f24052` (tree `b69fa4d028eb4f0af79029ec18e55d8e5a4711dd`). R258 design is accepted; R259 authority design is adopted with the Owner amendments recorded in the Architect's R260 directive. Do not alter those historical documents.

## Frozen Contract Decisions

### Local session grant and state

Create a new versioned local-serving authority module; do not extend pilot role configuration or treat `VerifiedOperationalRelease` / `VerifiedLocalExploratoryGrant` as substitutes. The grant is an independently verified closed canonical envelope. The independently supplied pin is a digest provided by the local session launcher/configuration, never read from the grant file itself. The verified grant projection is immutable, has a distinct `test_only` classification, and binds:

`schema_id`, `grant_id`, `issuer_id`, `issued_at`, `expires_at`, `revoked`, `consumed`, `test_only`, `operator_id`, `application_commit`, `application_tree`, `implementation_digests`, `model_revision`, `model_inventory_sha256`, `weights_sha256`, `processor_digest`, `runtime_lock_sha256`, `package_set_sha256`, `representation_version`, `point_profile_fingerprint`, `video_profile_fingerprint`, `source_id`, `source_revision`, `source_rights_receipt_sha256`, `index_root_id`, `generation_id`, `revision_id`, `admission_receipt_sha256`, `max_model_loads`, `max_queries`, `max_encoded_inputs`, `max_wall_clock_seconds`, `max_rss_bytes`, `max_mps_driver_bytes`, `max_temp_bytes`.

Signature-level verification is supplied by one explicitly injected verifier callable whose identity is checked against the configured local verifier entrypoint; no general PKI or trust-store provisioning is introduced by implementation. The verifier returns only signed claims. The caller separately supplies the exact expected grant digest and expected application/model/runtime/index commitments. Reject unknown or missing keys, duplicate JSON keys, noncanonical digest forms, wrong types, expired/revoked/consumed claims, mismatched pins, test-only grants in the real constructor path, and any pilot/exploratory/qualification receipt presented as this schema.

`LocalV2ServingSession` is `init=False`, sealed by the verifying factory, and owns a shared lock-protected state. State transitions are `VERIFIED -> CONSTRUCTION_RESERVED -> ACTIVE -> CLOSING -> CLOSED`; any failed construction, verification, expiry or shutdown moves to `CLOSED` and never refunds construction/query reservations. Atomically reserve construction exactly once immediately before calling the existing loader. Successful construction leaves the session active; construction authorization consumption does not consume the distinct query allowance. Concurrent queries use one lock-protected reservation and deterministic single-flight policy: only one encoding/search request may be active; overlap returns `LOCAL_V2_SESSION_BUSY` without consuming query/input budgets. Reserve query and encoded-input budgets atomically before encoding, debit permanently once encoding begins, recheck expiry and session state before each encoding, and release only the in-flight marker in `finally`. A failed verifier, encoder, retrieval or index read closes the session and invalidates cached runtime access. Shutdown is idempotent and closes the session.

The only serving intent is an explicit local operator selection object created by the local launcher; it has no authority fields and cannot load a model or admit an index by itself. CLI, MCP and desktop transport payloads cannot manufacture, widen, refresh or replace a verified session.

### Ordinary V2 admission

Use a new closed `vip07.video-admission-receipt.v2` for ordinary V2 only; preserve v1 and all pilot readers/writers. `OrdinaryV2AdmissionCommitmentV1` is an immutable, separately supplied exact expectation containing source ID/revision, source-rights receipt digest, independent output-attestation receipt digest and verifier identity, representation/profile fingerprint, model/runtime digests, index generation/revision IDs, canonical inventory digest, and admission receipt digest. It is supplied from a local owner-approved manifest/config independent of the candidate index and output being checked. It cannot be derived from builder output in the admission call.

`verify_ordinary_v2_output_evidence(expectation, sealed_output_receipt, verifier) -> VerifiedOrdinaryV2OutputEvidence` accepts only the existing sealed output-verification evidence type and exact configured verifier identity; it binds expected representation, model, source, inventory, generation and revision. `publish_ordinary_v2_video_admission(paths, *, expectation, source_rights: VerifiedSourceRights, output: VerifiedOrdinaryV2OutputEvidence, index_snapshot) -> OrdinaryV2AdmissionReceipt` requires independently verified source-rights evidence and output evidence before writing the v2 receipt. The persistence layer verifies the independently pinned receipt digest and every expectation field before publication; reader `verify_ordinary_v2_video_admission(paths, *, expectation, source_rights_verifier, output_verifier) -> VerifiedOrdinaryV2Admission` rechecks rights, signed output evidence, receipt bytes, index inventory and identity before returning a sealed read capability. No v1 `AdmissionDecision`, builder-generated digest, synthetic qualification evidence, pilot BUILD release, or test double can satisfy these APIs.

Actual owner-approved commitment values, source rights and issuer/verifier material are operational prerequisites and are not created by software tests or by the index builder.

### Runtime composition and cache identity

`open_local_v2_serving_session(*, selection, grant_path, expected_grant_sha256, expected_commitments, admission_expectation, source_rights_verifier, output_verifier, model_root, qualification_receipt_path, expected_qualification_receipt_sha256, runtime_factory=load_real_eg2_session_bundle, clock=utc_now) -> LocalV2ServingSession` validates intent, grant, qualification identity and ordinary admission before model construction; checks all pinned application/model/runtime/profile/index identities; then calls the existing controlled V2 loader exactly once under the construction reservation. Reuse `RealEG2SessionBundle` and `search_admitted_video`; do not fork loader or scorer logic.

`LocalV2ServingSession.search(query, *, top_k=10)` revalidates expiry, authority and admission before each call; applies atomic accounting; uses the bundle's VIDEO_WINDOW runtime and the shared `search_admitted_video` service. Query results keep existing path-free projection and source-attributed evidence semantics.

The process-local cache key is a canonical domain-separated digest over the complete grant digest and immutable grant projection; local selection identity; application commit/tree and implementation digests; model revision, inventory, weights, processor, runtime/package lock and representation/profile fingerprints; qualification receipt digest; source ID/revision and rights receipt digest; ordinary admission expectation and receipt digests; index root identity, generation/revision and inventory digest. Cache only an active session in the creating process. Never reuse across grant, app, model, source, index, admission or profile change. Expiry, explicit close, shutdown, failed validation/search, or runtime error evicts and closes it. No cache entry itself constitutes authorization.

## Numeric nonqualifying fixture budgets

These are software-test fixtures only; do not copy them into an operational grant. Inject the monotonic/UTC clock and constructor counters. Positive session fixture: TTL 60 seconds; exactly one model load; maximum 3 queries; maximum 16 encoded inputs total; per query at most 4 encoded inputs; one concurrent in-flight query; wall time 60 seconds; RSS 6 GiB; MPS driver memory 8 GiB; temp storage 64 MiB. Test one-over each ceiling, exact boundary, expiry just before/at/after boundary, model load count 0/1/2, query/input concurrency races, shutdown during a request and every failed verification. The six resource fields retain the existing strict names and integer typing. These fixture numbers prove accounting semantics only and establish no runtime or actual-operation grant.

## Exact File Map and Exclusive Path Ownership

All files are relative to the repository root. A single serialized integrator owns shared `src/vip_fvs/__init__.py`, shared contracts, and the execution branch. Implementation lanes may start W1/W2 concurrently only after the following interfaces and schemas are frozen in a reviewed contract note/commit and exclusive paths are rechecked against `git status`.

| Work | Create or modify | Test paths owned |
|---|---|---|
| W1 session authority | Create `src/vip_fvs/local_v2_authority.py`; modify `src/vip_fvs/__init__.py` only during serialized integration | `tests/vip_fvs/unit/test_local_v2_authority.py` |
| W2 ordinary admission | Modify `experiments/persistent_local_index/video_persistence.py`; create `src/vip_fvs/ordinary_v2_admission.py` | `experiments/persistent_local_index/tests/test_ordinary_v2_admission.py`; extend `tests/vip_fvs/unit/test_representation_admission.py` only for V2 decision refusal regressions |
| W3 runtime lifecycle | Create `src/vip_fvs/local_v2_session.py`; modify `src/vip_fvs/trusted_discovery_context.py` only for scoped session-bundle integration if needed | `tests/vip_fvs/unit/test_local_v2_session.py`; extend `tests/vip_fvs/unit/test_trusted_discovery_context.py` only for session cache lifecycle |
| W4 shared product composition | Modify `src/vip_fvs/cli.py`, `src/vip_fvs/mcp_tools.py`, `src/vip_fvs/mcp_server.py`, `src/vip_fvs/bridge.py` | `tests/vip_fvs/integration/test_local_v2_product_serving.py`; extend `tests/vip_fvs/integration/test_product_index_query.py`, `tests/vip_fvs/integration/test_mcp_server.py`, `tests/vip_fvs/unit/test_bridge.py` only for preserved transport/refusal contracts |
| W5 integrated qualification | Modify no production code absent a reviewed regression | `tests/vip_fvs/integration/test_local_v2_product_serving.py`; focused regressions listed under W5 |

Before implementation, confirm the named paths exist or create only the listed files; keep W1 and W2 tests owned by their work packages. No new dependency, trust root, key-generation facility, configuration secret, actual model fixture, or media fixture is permitted. Do not edit historical operational binding schemas or pilot trust roles.

## Work Packages and Executable TDD Steps

### W1 — Local session and execution authorization

**Dependencies:** Frozen contract review; no dependency on W2 implementation. Exclusive ownership: `local_v2_authority.py`, `test_local_v2_authority.py`.

1. **RED — closed grant validation.** Add `test_local_v2_authority.py::test_verified_grant_requires_exact_digest_and_closed_signed_schema`, `::test_grant_rejects_duplicate_unknown_missing_and_wrong_typed_claims`, `::test_grant_rejects_expired_revoked_consumed_and_mismatched_commitments`, `::test_test_only_grant_cannot_authorize_real_constructor`, `::test_pilot_exploratory_and_qualification_artifacts_do_not_authorize_local_serving`. Run `pytest -q tests/vip_fvs/unit/test_local_v2_authority.py`; confirm expected missing API/assertion failures, not collection/environment failure.
2. **GREEN — verified projection.** Implement frozen sealed `VerifiedLocalV2ServingGrant`, exact `verify_local_v2_serving_grant(raw_envelope: bytes, *, expected_sha256: str, expected: LocalV2ServingCommitments, verifier: Callable[[bytes], Mapping[str, object]]) -> VerifiedLocalV2ServingGrant`; verifier identity and exact output schema are enforced. Canonical JSON rejects duplicate keys; digest and claim schemas use distinct `vip07:LOCAL-V2-SERVING-GRANT:v1\0` domain. Test status, all committed fields and test-only classification.
3. **RED — one construction, durable session budget.** Add `::test_construction_consumption_does_not_consume_query_authority`, `::test_second_construction_is_denied_without_second_loader_call`, `::test_atomic_query_and_encoded_input_budgets_at_exact_and_over_limits`, `::test_overlapping_queries_return_busy_without_budget_debit`, `::test_expiry_and_shutdown_close_session_without_refund`, `::test_constructor_failure_consumes_construction_and_closes_session`. Run the same unit command.
4. **GREEN/REFACTOR — session scope.** Implement sealed `LocalV2SessionState` and `reserve_construction()`, `begin_query(encoded_inputs: int)`, `finish_query()`, `assert_active()`, `close(reason: str)`. State mutation and budget reservation are under one `threading.Lock`; permit one in-flight search; injected clock makes deadline deterministic. Keep grant verification pure and test fixture classification unable to enter external loader.
5. Run the unit file and existing `tests/vip_fvs/unit/test_eg2_candidate_identity.py`; review stable error codes and that neither pilot nor exploratory behavior changed.

### W2 — Independent ordinary V2 admission

**Dependencies:** Frozen cross-lane schema and expectation fields; may run with W1 only with exclusive persistence/admission paths. Exclusive ownership: `ordinary_v2_admission.py`, named persistence changes, and its test files.

1. **RED.** Add `test_ordinary_v2_admission.py::test_builder_digest_cannot_self_authorize_expected_admission`, `::test_v2_requires_independent_source_rights_and_sealed_output_evidence`, `::test_owner_commitments_are_supplied_independently_and_exactly_matched`, `::test_receipt_v2_reader_revalidates_bytes_inventory_and_all_commitments`, `::test_v1_pilot_and_synthetic_qualification_receipts_never_satisfy_ordinary_v2`, `::test_test_double_output_and_rights_evidence_are_nonqualifying`. Run `pytest -q experiments/persistent_local_index/tests/test_ordinary_v2_admission.py tests/vip_fvs/unit/test_representation_admission.py` and verify these assertions fail before implementation.
2. **GREEN.** Implement `OrdinaryV2AdmissionCommitmentV1`, `VerifiedSourceRights`, `VerifiedOrdinaryV2OutputEvidence`, and `VerifiedOrdinaryV2Admission` as exact immutable/sealed projections. Add `verify_ordinary_v2_output_evidence(expectation, sealed_output_receipt, verifier)` and `publish_ordinary_v2_video_admission(paths, *, expectation, source_rights, output, index_snapshot)`. Persist only after independent evidence has been verified and exact expectation equality holds.
3. **RED/GREEN.** Add and implement `verify_ordinary_v2_video_admission(paths, *, expectation, source_rights_verifier, output_verifier)` to reread receipt and index inventory atomically under existing generation lock; prove tampered, swapped, stale, symlinked or builder-created artifacts fail before retrieval. Never weaken `verify_admitted_video_revision()` v1 semantics.
4. Run both focused test files and `tests/vip_fvs/unit/test_video_serving.py`; verify old v1, pilot and synthetic refusal tests remain unchanged.

### W3 — Qualified runtime construction and lifetime

**Dependencies:** W1 sealed grant/session interfaces and W2 verified admission/expectation interfaces accepted. Exclusive ownership: `local_v2_session.py` and any narrowly needed session-cache integration.

1. **RED.** Add `test_local_v2_session.py::test_local_selection_is_intent_only`, `::test_session_validates_admission_before_construction`, `::test_one_loader_call_serves_repeated_video_window_queries`, `::test_cache_key_binds_complete_grant_application_runtime_source_index_and_admission`, `::test_changed_identity_expiry_shutdown_or_failure_evicts_session`, `::test_every_encoding_rechecks_session_and_admission`. Run `pytest -q tests/vip_fvs/unit/test_local_v2_session.py`.
2. **GREEN.** Implement `open_local_v2_serving_session(...) -> LocalV2ServingSession`, using the exact signature in Runtime Composition above. Validate all grants/admission/qualification identities before constructor; atomically reserve once, call `load_real_eg2_session_bundle()` once, and publish the bundle only after all checks pass. Inject runtime factory solely for nonqualifying unit tests; test doubles can never mint `Verified*` objects.
3. Implement `LocalV2ServingSession.search(query, *, top_k=10)`, `close()`, and `__enter__/__exit__`; use existing `search_admitted_video()` and VIDEO_WINDOW runtime. Reverify before each operation; account input count from the actual prepared encoder inputs, never caller-declared counts; close on any integrity or runtime error.
4. Add thread/race tests for construction reservation, budget contention, shutdown and cache invalidation; run new W1/W2/W3 unit suites plus `tests/vip_fvs/unit/test_trusted_discovery_context.py`, `tests/vip_fvs/unit/test_video_serving.py`, `tests/vip_fvs/unit/test_pilot_runtime.py`.

### W4 — Shared CLI, MCP and desktop bridge composition

**Dependencies:** W3 public session factory API frozen. Exclusive ownership: four transport entrypoints and integrated product test file.

1. **RED.** In `test_local_v2_product_serving.py` add `test_cli_mcp_and_bridge_share_local_session_factory`, `test_transport_payload_cannot_supply_or_widen_grant`, `test_explicit_v2_serving_requires_operator_selection_and_separate_grant`, `test_legacy_default_fake_and_pilot_routes_keep_existing_behavior`, `test_transport_refusal_precedes_model_constructor_and_source_access`, `test_search_reuses_one_model_load_for_multiple_queries`. Add bounded MCP and bridge cases in existing integration/unit files only if required by their transport-specific wire contracts. Run only those selected node IDs to establish RED.
2. **GREEN.** Add one `LocalV2ProductServingController` or equivalent thin shared composition in `local_v2_session.py`; all CLI/MCP/bridge routes call its same open/search/close functions. Operator selection is an explicit local-only command/config action; transport JSON cannot carry a grant, expected digest, rights proof or admission expectation. Keep startup and shutdown finite, sanitize unexpected errors, preserve defaults and all current refusals. No unattended background persistence or model-autoload on import.
3. Run the integrated product file plus `tests/vip_fvs/integration/test_product_index_query.py`, `tests/vip_fvs/integration/test_mcp_server.py`, `tests/vip_fvs/unit/test_bridge.py`.

### W5 — Integrated qualification and release candidate

**Dependencies:** W1–W4 integrated. Main Controller is sole integrator and retains exclusive writer lease; reviewers use read-only exact candidate snapshot and separate evidence lane.

1. Add final positive fixture case proving explicitly selected local intent + nonqualifying grant/evidence fixtures exercise the same complete policy path without invoking model weights/media. Mark every resulting artifact/test `test_only`; assert the sealed test fixture cannot pass admission, actual constructor, or retrieval as real evidence.
2. Add negative matrix for missing/wrong grant digest, wrong application/model/runtime/profile, wrong source rights, wrong output verifier identity, wrong admission digest, swapped revision, stale/expired/revoked/consumed grant, exhausted query/input budget, concurrent request, invalidation, test-double injection and each legacy/pilot/exploratory route.
3. Run focused suites from W1–W4, then `pytest -q tests/vip_fvs/unit/test_eg2_candidate_identity.py tests/vip_fvs/unit/test_representation_admission.py tests/vip_fvs/unit/test_pilot_runtime.py tests/vip_fvs/unit/test_trusted_discovery_context.py tests/vip_fvs/unit/test_video_serving.py tests/vip_fvs/unit/test_local_v2_authority.py tests/vip_fvs/unit/test_local_v2_session.py tests/vip_fvs/integration/test_local_v2_product_serving.py tests/vip_fvs/integration/test_product_index_query.py tests/vip_fvs/integration/test_mcp_server.py tests/vip_fvs/unit/test_bridge.py experiments/persistent_local_index/tests/test_video_persistence.py experiments/persistent_local_index/tests/test_ordinary_v2_admission.py`.
4. Run `scripts/verify-workspace.sh`; inspect full diff, schema closures, no new dependencies, no forbidden artifacts/secrets, every assertion's evidence class, writer ownership, exact base/head/tree, and current branch remote. Request one focused independent review of the immutable candidate covering grant/admission separation, concurrency/accounting, cache invalidation, test-only reachability, and exact scope. Resolve only authorized findings; reviewer does not edit implementation paths.
5. Commit/publish only an accepted milestone candidate through the current R193 execution branch, after required secret scan, signature, commit and remote fast-forward checks. No main/recovery integration or Gate change.

## Dependency Graph and Integration Controls

```text
R260 plan approval + schema/file-scope freeze
                    |
          +---------+---------+
          |                   |
         W1                  W2
          +---------+---------+
                    W3
                     |
                    W4
                     |
                    W5 -> focused review -> disposition
```

W1/W2 can overlap only after a commit or immutable shared contract artifact fixes all shared type names, fields, digest domains and error codes, and `git status --porcelain` confirms disjoint paths. The Controller remains serialized integrator; every candidate must be based on current integrated parent or marked stale and rebased only by a safe, authorized process. Preserve candidate SHA and reviewer evidence. No child writes shared `__init__.py`, transport files, or another lane's paths.

## Protected Contracts and Review Focus

- Preserve source immutability, source-native PTS/timebase, evidence classes, path-free public results, offline-only local inference, and existing V2 direct-modality profile identity.
- Do not change qualification receipt meaning or use synthetic qualification as real-media evidence.
- Keep operational pilot BUILD/OUTPUT_ATTESTATION/RETRIEVAL and exploratory one-run schemas, verifiers, role separation and failure behavior byte-compatible.
- Never allow builder-generated inventory or receipt digests to become independent expected commitments.
- Reject transport-supplied authority, cache access without active session, post-expiry calls, replay, concurrent budget overspend and constructor count above one.
- Review exact serialization/canonicalization and digest domain separation, verifier identity, immutable projections, symlink/TOCTOU checks, atomic persistence, lock scope, exception/finally closure, test-only escape paths and shutdown races.
- No assertion may be promoted from `NOT_OBSERVED` to any evidence class without direct evidence. Software fixtures are not real retrieval quality or media admission.

## Acceptance Criteria

1. One explicitly selected local session cannot execute without a matching separately pinned bounded grant and independent ordinary V2 admission.
2. A verified real-authorized session constructs the physical model exactly once and supports multiple bounded VIDEO_WINDOW queries until expiry/shutdown; construction consumption and query allowance are separate.
3. Session/query/input/resource accounting is atomic under concurrency, fail-closed, nonrefundable after execution starts and deterministic at boundaries.
4. Ordinary V2 admission requires independent verified source rights, sealed output evidence and exact externally supplied commitments before publication and read; builder self-authorization and legacy/pilot/synthetic substitutions fail.
5. Cache identity covers every authority, application, model, runtime, source, profile, index and admission commitment and invalidates on any change or failure.
6. CLI, MCP and desktop bridge call one shared product boundary and preserve all existing defaults/refusals; no request transport can mint authority.
7. All specified focused model-free tests and workspace verification pass; full output and exact candidate identity are retained; focused independent review is accepted or its unresolved finding is recorded.
8. The published implementation plan is not itself evidence that operational grant, source rights, output issuer, approved admission commitments or actual-model budget exist.

## Operational Prerequisites — Separate From Software Completion

No implementation-plan acceptance, fixture, synthetic test, or successful software verifier authorizes actual model loading/inference, protected media access, real index construction, trust activation, source-rights claims, output-signature generation, admission, external providers/downloads, production activation, main integration or Gate promotion. Before an actual local retrieval pilot, the Principal Architect must issue a distinct exact one-run grant digest, scope, identity and resource ceilings; independently approved source rights and output-attestation evidence must exist; exact Owner-approved ordinary admission commitments must be independently supplied; and every retained boundary must be reverified. R256 human relevance evaluation remains deferred; retrieval usefulness, ground truth and real retrieval quality remain `NOT_ESTABLISHED` until a separately authorized, observed evaluation.
