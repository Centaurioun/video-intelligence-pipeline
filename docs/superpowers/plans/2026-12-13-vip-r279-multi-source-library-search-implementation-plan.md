# R279 Multi-Source Personal Local Library Search Implementation Plan

> **Execution status:** `ACCEPTED_FOR_BOUNDED_MODEL_FREE_SYNTHETIC_IMPLEMENTATION`
> **Design base:** signed accepted amendment checkpoint `2367591273ec1e63863aa8994420155e89544ad7`; this plan also incorporates the later `OPTION_C=SELECTED` feasibility ruling recorded in the [design](../specs/2026-12-13-vip-r279-multi-source-personal-local-library-design.md) §13 and published alongside this plan.
> **Design disposition:** `MULTI_SOURCE_ARCHITECTURE_B=ACCEPTED`; `MULTI_SOURCE_DETAILED_DESIGN=ACCEPTED_WITH_BINDING_AMENDMENTS`; feasibility amendment `OPTION_C=SELECTED`. Exact successor and feasibility direction are recorded in the design and authoritative Architect conversation.
> **Plan authority:** The Principal Architect accepted this plan at `82ef45647aa49b09be7036b633c6dcbb40e30d8b` and authorized C0 plus parallel M1/M2 bounded model-free synthetic implementation. M3 activates only after M1/M2 verification and review; M4 after verified M3 integration. M5 remains held until core acceptance. Actual model loading/inference, protected or real-source access, dependency/model downloads, provider activity, production, Gate promotion and canonical-main integration remain held.
> **REQUIRED SUB-SKILL:** `superpowers:executing-plans` for a later authorized implementation run. This document was prepared using the current published `superpowers:writing-plans` instructions; that skill is not installed in the local skill directories.
> **Requested executor family:** Codex GPT-6 Luna, Medium. Resolve and freeze the currently supported concrete Luna model at the future implementation Goal start; verify effective settings where available. No agent is launched by this planning document.

## Global constraints

- Preserve the accepted P1 one-query and S1 one-generation/one-revision contracts and their historical authorization evidence. Preserve Strict Authority semantics, immutable BUILD artifacts, source-native timing and existing result attribution.
- Narrowly evolve the shared loader in `src/vip_fvs/eg2_model_loader.py` with a distinct exact-type aggregate gate; constructor callbacks alone are not admission authority. Recompute affected P1/S1, BUILD and Strict/runtime commitments. New grants use the successor digest; historical grants with a different digest fail closed under successor code. Preserve the old executable at immutable accepted checkpoint `edfa890df3031e1e64f9c2b5acf5024ab3862aec`; there is no in-process legacy dispatch, historical digest allowlist, automatic grant migration/reissue or duplicate loader. A separately authorized historical execution must use that exact checkout, environment and original authorization.
- Add bounded actual reads/materialization at the existing descriptor-owning reader in `src/vip_fvs/ordinary_v2_output_evidence.py`. Do not duplicate the verifier or claim the caller retains descriptors owned and closed by that reader. Preserve P1 behavior when aggregate bounds are not supplied and recompute affected implementation commitments.
- Do not broaden current Personal Local BUILD: one sealed member has exactly one source occurrence. Represent a multi-source library with multiple independently sealed members. Equal source bytes with different occurrence IDs remain separate.
- Keep independent source-dependent generation IDs and historical startup/workload identities; compare each member against one pinned common VIDEO_WINDOW query-runtime compatibility projection.
- Enforce finite member, row, vector-byte, total-artifact-byte, per-file-byte, candidate-count, `top_k`, resource, expiry and debit caps before allocation, expansion, constructor entry or result publication as appropriate. Never treat missing limits as zero or unlimited.
- Fail closed for the whole selected snapshot. No subset fallback, silent member pruning, authorization replenishment, debit refund, cross-domain calibration, adapter-local ranking, output export, or playback authority from relevance alone.
- Model-free synthetic qualification only. No real or protected media, model downloads, provider access, model loading/inference, production operation or Gate promotion.
- Use isolated worktrees and immutable candidate commits. Do not write canonical `main`; publish verified checkpoints only to the authorized R279 execution branch using non-force fast-forward pushes. Reconcile exact remote ref before each push.
- Native desktop routing remains separately held. Do not modify `VIPDesktopApp.swift` until its current owner provides the explicit release and routing ownership is reconciled.

## Six-Cycle planning record

1. **Evidence and intent:** accepted Personal Local BUILD/reader and P1/S1 establish one sealed revision per existing search authorization; the amended design admits multiple individually verified, compatible revisions in an immutable logical library snapshot.
2. **Alternatives:** preserve the manifest-over-sealed-revision design; do not consolidate/rebuild unchanged embeddings, add a vector database, construct one model per member, or calibrate scores across incompatible spaces.
3. **Assumptions and authority:** all physical members are single-occurrence Personal Local artifacts, each with separately pinned historical startup/workload/completion. One exact shared query-runtime compatibility commitment governs scoring. Planning is released; implementation is not.
4. **Dependencies, contracts and verification:** freeze the snapshot, authorization/session, constructor-gate, query/result and CLI interfaces below before any independent writer starts. Use focused existing P1/S1/Strict/P2/P3 regressions plus new model-free aggregate tests.
5. **Adversarial failure/recovery:** bounded no-follow reads at the descriptor-owning boundary, whole-snapshot rejection, finite preallocation caps, no-replace publication, durable debit-before-constructor, explicit unknown crash outcomes and retention expiry are mandatory. Historical grants must never validate against a successor digest; an authority or identity conflict stops the affected lane without weakening or migrating old grants.
6. **Integration and stop conditions:** build M1–M4 to a shared-core acceptance candidate; M5 adapters remain dependency-held until M4 is accepted. Each candidate must pass its specified verification, receive the required feature review on the VERIFY frontier, and be reconciled against exact base/contract fingerprints before integration. Return the signed plan for Architect adjudication before source work.

## Frozen public contract proposals

The following interfaces are the planning baseline. Implementation may refine private helpers, but changes to these shared signatures, schemas, persisted commitments, output meaning or ownership require pausing affected descendants and obtaining contract adjudication before integration.

```python
publish_library_snapshot(
    *, state_root, members: tuple[LibraryMemberRef, ...],
    compatibility: VideoWindowCompatibility,
    preparation_bounds: PersonalLocalLibraryPreparationBounds,
) -> PublishedLibrarySnapshot

read_library_snapshot(
    *, state_root, expected_snapshot_sha256: str,
    preparation_bounds: PersonalLocalLibraryPreparationBounds,
) -> VerifiedLibrarySnapshot

initialize_new_authorized_library_session(
    *, trusted_local_preview, stable_authorization_record,
) -> PersonalLocalLibrarySearchSession

open_existing_authorized_library_session(
    *, stable_authorization_record, expected_authorization_sha256: str,
) -> PersonalLocalLibrarySearchSession

PersonalLocalLibrarySearchSession.search(query: str, *, top_k: int)
    -> PersonalLocalLibrarySearchResult

PersonalLocalLibrarySearchSession.close() -> None

read_persistent_personal_local_video_snapshot(
    paths, *, ..., aggregate_read_bounds: PersonalLocalLibraryReadBounds | None = None,
) -> tuple[ProfileNeutralVideoSnapshot, ObservedPersonalLocalOutput]

load_controlled_local_eg2_runtime(
    *, ..., personal_local_library_search_gate: PersonalLocalLibrarySearchConstructionGate | None = None,
) -> tuple[CheckedRealEG2Runtime, CheckedRealEG2Runtime]
```

Contract rules:

- `LibraryMemberRef` identifies one artifact by `(attempt_id, video_generation_id, video_revision_id)` and carries its own startup/workload, reservation, completion, terminal, inventory, seal, single occurrence, source revision and digest commitments. The runtime derives paths from the verified per-member startup output root; caller-provided arbitrary paths are never accepted.
- `VideoWindowCompatibility` is a closed canonical projection of the checked query runtime and every score-relevant `VIDEO_WINDOW` representation/policy field. It excludes source-dependent generation and historical startup identities.
- Snapshot membership is canonical and ordered; digest is the identity. Successor membership changes publish a new immutable digest. Same-digest existing bytes must match exactly.
- `PersonalLocalLibrarySearchSessionAuthorization` is closed and canonical; it pins exact snapshot membership, each member’s independent historical evidence, common current query-runtime compatibility, aggregate implementation/direct-modality identity, delegated authorization reference, time/deadline, finite resource/row/vector/artifact/candidate/top-k caps, and cumulative query/constructor budgets. Its implementation commitment is resolved from the verified assembled successor at trusted preparation time; M2 must not hard-code a premature digest.
- A new exact `PersonalLocalLibrarySearchConstructionGate` binds the aggregate authorization, snapshot, common runtime and successor aggregate implementation digest. The shared loader accepts it only through a separate exact-type argument, mutually exclusive with P1, BUILD and Strict/precall gates. It claims constructor entry before physical model construction and records completion separately. No callback-as-authority, generic gate, mixed authority or fallback path.
- The additive `aggregate_read_bounds` is optional and exact-type checked. When absent, the current P1 reader path retains its accepted behavior. When present, the descriptor-owning reader applies committed per-file byte caps, aggregate checked arithmetic and member/row/candidate/vector bounds during actual reads and materialization, while retaining its existing authentication, seal, completion, retention and provenance checks.
- The old accepted executable at `edfa890df3031e1e64f9c2b5acf5024ab3862aec` is preserved as an immutable Git version, not duplicated or dispatched from successor code. Successor code uses exact current-digest checks. Old-digest grants fail closed under successor code; only a separately authorized run on the exact historical checkout/environment/state can execute historically. No old authorization is run in this Goal.
- The core embeds the submitted query once, uses the existing normalized VIDEO_WINDOW vector-scoring kernel, and globally sorts flat occurrence-attributed candidates with the design’s exact deterministic tie key. It returns no partial candidate list.
- CLI v1 is a separate module entrypoint (`python -m vip_fvs.cli_personal_local_library`) so no existing P1 digest-covered `cli.py` modification is needed. The command displays the exact member set and retention preview before trusted local authorization preparation, then requires a stable prepared authorization record for execution. It cannot invent consent or access arbitrary protected media.

## C0 — Frozen ownership and execution handoff

The following details implement the Architect's C0 directive and are frozen for M1/M2 dispatch. A signature, serialization schema, persisted commitment, externally visible result meaning or ownership change pauses affected descendants for reconciliation; private helper refactoring does not.

- **M1 owns** `LibraryMemberRef`, `VerifiedLibrarySnapshot`, `PublishedLibrarySnapshot`, `VideoWindowCompatibility`, canonical snapshot publication/reopen, and the optional bounded-read extension at the existing descriptor-owning reader. M1 cannot choose arbitrary artifact paths or widen Personal Local single-occurrence authority.
- **M2 owns** the canonical `PersonalLocalLibrarySearchSessionAuthorization`, trusted prepared authorization consumption/reopen, session state and debit ledger, `PersonalLocalLibrarySearchConstructionGate`, and the M2-to-M3 `AuthorizedLibraryQuery` lease. It does not read member artifacts or encode queries, construct runtimes, rank candidates, or implement retrieval.
- **M3 owns** the sole production consumer of `AuthorizedLibraryQuery`: shared-loader admission, one compatible checked runtime, one query encoding per lease, deterministic global ranking, typed result construction and completion reporting back through the M2 lease API.
- **M4 owns** trusted local preview/authorization composition and the separate CLI adapter. It cannot fabricate consent, source rights, or an authorization record.

### M2-to-M3 query lease

`PersonalLocalLibrarySearchSession.execute_authorized_query(query, *, top_k, executor)` is the frozen orchestration seam. Before calling `executor.execute(lease)`, M2 validates the stable authorization, exact snapshot and member commitments, expiry/deadline and finite caps, then atomically reserves one query-budget unit and one constructor-budget unit in the durable ledger under the same query identity. It issues one immutable `AuthorizedLibraryQuery` containing `query_id`, exact authorization and snapshot digests, ordered member references, `query`, `top_k`, monotonic deadline, per-query resource/read bounds, and the exact `PersonalLocalLibrarySearchConstructionGate`. The gate carries that already-reserved constructor debit identity and exact runtime/implementation commitments. M3's pre-constructor claim durably transitions the existing reservation to claimed before physical entry; it does not reserve or debit a second constructor unit. The executor is an injected M3-owned implementation; M2 owns no retrieval fallback.

M3 calls the shared loader with only that lease's exact gate and executes the query once. M2 records a typed terminal outcome in a `finally`-safe completion call: completed, refused-before-constructor, failed-before-constructor, failed-after-constructor, or unknown-after-crash. Constructor claim occurs durably before physical entry and completion is recorded separately. Both budgets remain consumed after claim, refusal, failure or unknown outcome; there is no refund, retry using the lease, or replenishment. Unknown outcomes remain charged. M2's tests use an explicit fake executor that records lease contents/outcome; they do not implement embedding, scoring, artifact reads or another retrieval route. The M3 integration test consumes the M2-issued lease and returns the M3 typed result through the same seam.

### Mandatory preparation and read bounds

Snapshot publication, snapshot reopen, and trusted membership/retention preview require a closed exact-type `PersonalLocalLibraryPreparationBounds` on every call before parsing member records or materializing vectors. Every field is a positive finite integer: maximum members, manifest bytes, per-member artifact bytes, aggregate consumed artifact bytes, rows, candidate count, and vector bytes. Checked arithmetic is used before allocation; absent, zero, negative, overflowed, or over-member-ceiling bounds are rejected. Bound values are pinned into the prepared preview and, for query execution, cannot exceed the aggregate authorization or each verified member's applicable startup/resource commitment. The descriptor-owning reader enforces the byte ceilings on bytes actually read and bounds record/vector materialization before allocation. Snapshot and preview code may not use an unbounded default, trust declared row counts as the sole check, or rely on post-allocation resource samples. The same preparation bounds are revalidated at publish/reopen; no subset fallback is allowed.

This contract defines finite per-operation ceilings selected and pinned by trusted local preparation and capped by each existing verified member commitment; it does not assert an unmeasured universal numeric workload maximum. M1/M2 may not silently raise a bound. Any need to enlarge a ceiling must remain within the source's verified limits and be explicitly visible in the exact trusted preview and authorization.

## C0 disposition

`MULTI_SOURCE_IMPLEMENTATION_PLAN=ACCEPTED`; `C0_CONTRACT_FREEZE=AUTHORIZED`. The Principal Architect authorizes M1 and M2 in parallel from the exact common base `82ef45647aa49b09be7036b633c6dcbb40e30d8b`. The later native-dispatch adjudication clarifies that each authorized query atomically reserves one query and one constructor unit before executor entry; the gate claims that existing reservation and cannot debit again. Native dispatch is currently blocked; the Controller has a narrow explicit exception to execute directly in dedicated isolated M1/M2 worktrees, M1 first and M2 after M1 BUILD_GREEN plus immediate review dispatch. This is not native or observed parallel execution. M3 and M4 remain dependency-conditional releases as specified by the Architect; no additional routine approval is required when their conditions are verified. M5 remains held until M4 core acceptance. This C0 record changes no product code and grants no actual-model, real-source, provider, production, Gate or canonical-main authority.

## Dependency graph and writer boundary

```mermaid
flowchart LR
  C[Freeze shared schemas and interfaces] --> M1[M1 snapshot + bounded member reader]
  C --> M2[M2 aggregate authorization + session ledger]
  C --> G[Freeze exact aggregate gate contract]
  M1 --> M3[M3 controlled runtime + one query + global ranking]
  M2 --> M3[M3 controlled runtime + one query + global ranking]
  G --> M3
  M3 --> M4[M4 CLI composition + combined qualification]
  M4 --> A[Shared-core acceptance]
  A --> M5[M5 MCP and desktop adapters]
```

No code workers start until a later implementation directive, shared interfaces are frozen, all actual base SHAs and worktrees are verified, exclusive file ownership is recorded, and a native Codex dispatch capability is verified. The following is the planned ownership map, not a current write grant:

| Milestone | Exclusive candidate-writer paths | Must not write |
|---|---|---|
| M1 — snapshot and member reader | New `src/vip_fvs/personal_local_library_snapshot.py`, `src/vip_fvs/personal_local_library_artifacts.py`; narrow bounded-read changes in `src/vip_fvs/ordinary_v2_output_evidence.py`; new `tests/vip_fvs/unit/test_personal_local_library_snapshot.py`, `tests/vip_fvs/unit/test_personal_local_library_artifacts.py`, `tests/vip_fvs/integration/test_personal_local_library_snapshot.py` | P1/S1 semantics, BUILD evidence/authority, `cli.py`, `eg2_model_loader.py`, P2/P3 adapters |
| M2 — aggregate authorization and session | New `src/vip_fvs/personal_local_library_session.py`; new `tests/vip_fvs/unit/test_personal_local_library_session.py` | M1/M3 files, P1/S1 modules, `cli.py`, loader and adapters |
| M3 — aggregate loader and shared query core | Narrow additive exact-type aggregate-gate path in `src/vip_fvs/eg2_model_loader.py`; new `src/vip_fvs/personal_local_library_search.py`; aggregate gate type owned in `src/vip_fvs/personal_local_library_session.py` by M2; new `tests/vip_fvs/unit/test_personal_local_library_search.py`, `tests/vip_fvs/unit/test_personal_local_library_loader.py` | M1/M2 non-owned paths, `cli.py`, MCP, bridge, native desktop; no legacy fork, allowlist or second constructor |
| M4 — CLI composition and end-to-end synthetic qualification | New `src/vip_fvs/cli_personal_local_library.py`; new `tests/vip_fvs/integration/test_personal_local_library_cli.py`, `tests/vip_fvs/integration/test_personal_local_library_search.py`; add separate entry documentation in `docs/INDEX.md` only at integration/checkpoint | Existing `src/vip_fvs/cli.py`, `VIPDesktopApp.swift`, P2/P3 adapter modules; model/media execution |
| M5 — adapters, only after M4 acceptance | P2: `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, `tests/vip_fvs/unit/test_personal_local_mcp.py`, `tests/vip_fvs/unit/test_mcp_tools.py`, and `tests/vip_fvs/integration/test_personal_local_mcp.py`. P3: `src/vip_fvs/bridge.py`, `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift`, `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift`, `tests/vip_fvs/unit/test_bridge_personal_local_search.py`, `tests/vip_fvs/integration/test_personal_local_bridge.py`, and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift`. These remain separately owned adapter candidates. | Shared-core M1–M4 files; adapter-local authorization/ranking; all currently N2-owned native presentation paths; `VIPDesktopApp.swift` route until explicit release |

If path overlap or shared-contract ownership emerges, stop only the conflicting descendants. Do not have a coordinator or peer make an unreviewed “small” shared source edit.

## Implementation tasks

### M1 — Immutable snapshot and bounded authenticated member reader

1. **RED: canonical snapshot schema.** In the new snapshot unit test, reject unknown/missing fields, noncanonical JSON, invalid digests/IDs, unsorted members, duplicate member IDs, duplicate occurrence IDs, unsupported source occurrence cardinality, and inconsistent compatibility projection. Confirm no existing API has been changed.
2. **GREEN: closed schema and digest.** Implement immutable DTO/parser/serializer in `personal_local_library_snapshot.py`, with a canonical content digest and derived artifact paths only. Keep member historical startup/workload digests independent.
3. **RED: member preflight.** Test no-follow regular-file checks for each committed member file, checked sum/overflow arithmetic, maximum file and aggregate byte ceilings, row/vector limits and retention. Assert every required member is preflighted before materializing any member database, rows or vectors; every failure occurs before materialization and no failed member is skipped.
4. **GREEN: bounded authenticated reader extension.** Extend `read_persistent_personal_local_video_snapshot()` at its existing descriptor-owning boundary in `ordinary_v2_output_evidence.py` to accept a closed optional aggregate read-bounds commitment. It must enforce actual descriptor byte ceilings and bounded record/vector materialization while reusing the existing seal, completion, retention and provenance verifier. With aggregate bounds absent, existing P1 behavior is unchanged. New `personal_local_library_artifacts.py` preflights every selected member, calls that reader with the bound, retains returned immutable commitments (not the reader's closed descriptors), then reopens and revalidates the whole member set at pre-score/pre-result boundaries. No parallel verifier and no claim of external descriptor pinning.
5. **RED/GREEN: write-once publication.** In the snapshot integration test, exercise same-directory exclusive temporary creation, full write, file `fsync`, no-replace final link, directory sync and cleanup; recover correctly from temporary-only residue, final-link/directory-sync failure, same-digest identical bytes, mismatched existing bytes and concurrent same-digest publishers.
6. Reopen from the exact digest and prove that additions/removals/source revisions create a successor without mutating prior bytes. Verify duplicate source bytes with distinct occurrence IDs remain separate.
7. **Commit/verify:** candidate contains only M1-owned paths. Run the new M1 tests and `tests/vip_fvs/unit/test_ordinary_v2_output_evidence.py`, plus the selected sealed video persistence regression in `tests/vip_fvs/integration/test_video_retrieval_persistence.py`. Verify imports resolve to the candidate worktree; report exact candidate SHA/tree, paths, test commands/results, open Problems and remote checkpoint state. Recompute affected P1/BUILD/Strict commitments and prove historical evidence bytes are unchanged.

### M2 — Closed aggregate authorization and durable session ledger

M2 may proceed independently of M1 implementation once the shared canonical `LibraryMemberRef`/`VerifiedLibrarySnapshot` contract in this plan is frozen. M2's unit fixtures use verified snapshot DTOs and do not read or write M1 storage artifacts. M3 integration waits for both M1 and M2 candidates.

1. **RED: authorization format and scope.** Reject wrong snapshot digest/membership, altered member commitments, absent finite caps, expired grant, invalid monotonic deadline, invalid `top_k`, query/constructor overspend, wrong authorization reference, wrong direct-modality identity, changed state-root identity, and multi-occurrence members.
2. **GREEN: stable closed authorization.** Implement the aggregate authorization parser/serializer in `personal_local_library_session.py` or a private helper within that same owned module. Bind exact ordered snapshot member evidence, each historical startup/workload, common query-runtime commitment, aggregate implementation digest, finite caps, expiry and budgets.
3. **RED: debit/recovery.** Cover serialized concurrent callers, hash-chain/tampering, duplicate sequence, crash before constructor, after constructor claim, during query, before result outcome, restart/reopen, unknown observations and exhausted budget. No refund/retry/replenishment is allowed.
4. **GREEN: session lifecycle.** Add trusted one-time initializer and existing-record-only opener; one debit reserves one query and one constructor before loader entry. Reopen never creates or repairs authorization state. Preserve nullable observation values and historical ledger evidence.
5. Record that session budget/resource caps are effective minima of aggregate limits and every applicable verified member startup ceiling; retention ends no later than the earliest verified member retention/authorization expiry.
6. **Commit/verify:** M2 paths only. Run `tests/vip_fvs/unit/test_personal_local_search_session.py`, new M2 tests and relevant canonical-authorization helpers. Run an exact unchanged-path regression for existing `tests/vip_fvs/unit/test_personal_local_search.py` and S1 unit/integration tests. No source-media or model execution. Return immutable candidate and observed effective model/reasoning.

### M3 — Exact-type aggregate loader gate, one query encoding and global ranking

1. **RED: exact shared-loader gate.** In the new loader unit test, reject wrong gate types, P1/BUILD/Strict gate crossover, wrong snapshot/auth/runtime/digest/debit, expiry, replay and constructor double claim before physical constructor entry. Verify direct-modality-v2 requests without a valid authorized gate/precall still fail closed.
2. **GREEN: additive controlled-loader admission.** Add one optional exact aggregate gate parameter to `load_controlled_local_eg2_runtime()` in `eg2_model_loader.py`. Validate the exact sealed type, aggregate auth/snapshot/runtime/successor implementation digest and durable debit before the constructor. Enforce mutual exclusion with P1 gate, BUILD gate, Strict/precall bindings and any other incompatible admission mode. Claim immediately before physical entry; record completion on return. Preserve model/processor identity, offline mode, profiles, resource observations, and every existing gate path. No callback-as-authority, generic interface, alternate constructor or fallback.
3. **RED: one query and cross-member compatibility.** Test exact VIDEO_WINDOW compatibility across distinct physical generation IDs and independently started artifacts; reject differences in model, processor, encoder, D01, space, dimension, dtype, normalization, window, sampling, preprocessing, stream and source-time policy. Assert all members verify before one loader entry and exactly one `embed_texts((query,))` call.
4. **GREEN: query and global rank.** Implement aggregate core in `personal_local_library_search.py`; reuse `score_video_window_vectors()` on verified member vector matrices after the one query embedding. Flatten occurrence-attributed results, apply exact design tie key, then top-k. Preserve artifact IDs, occurrence/source identity, stream, source PTS interval, timebase, policy/processor evidence and `MATCHED`; semantic hits remain non-binding for playback.
5. **RED: preallocation and all-or-nothing behavior.** Ensure `max_result_candidates` is checked against committed expected rows before record/vector materialization and expansion. Inject a corrupt/missing/expired member, altered snapshot after query encoding, bad provenance, runtime boundary failure and scoring failure; assert no partial candidates escape and the consumed debit has accurate observed/unknown outcome.
6. **GREEN: revalidation.** Revalidate aggregate authorization, selected snapshot, each member and descriptors at pre-score and pre-result boundaries. No global lock manager is added; retain bounded authenticated reads and whole-member revalidation.
7. **Commit/verify:** M3-only paths. Run the new M3 tests, `tests/vip_fvs/unit/test_video_retrieval.py`, and relevant P1/S1 tests. Recompute the exact P1 digest after final assembly. Prove newly constructed synthetic matching-digest P1/S1 grants preserve the existing single-revision behaviors; prove old-digest P1/S1 grants fail closed under successor code; prove the accepted `edfa890df3031e1e64f9c2b5acf5024ab3862aec` historical implementation remains identifiable and behaves with synthetic authorities in its exact checkout; and do not execute real historical grants. Assess/recompute affected BUILD and Strict/runtime commitments without changing their historical evidence. Use model-free constructor doubles only; no actual model construction or inference.

### M4 — Trusted local preview, CLI composition and combined core qualification

1. **RED: preview and prepare boundary.** Test that the separate CLI preview displays exact ordered membership, source names/identities and per-member retention deadline before authorization preparation. A changed member set, stale preview, arbitrary path, or missing stable authorization reference is refused. Preview does not grant membership or synthesize consent.
2. **GREEN: CLI entry module.** Add `cli_personal_local_library.py` with snapshot inspect/publish, exact-membership preview and query/reopen command flows. Accept only stable authorization records created by trusted local composition. Use standard CLI output and return the shared-core typed result; add module invocation docs. Do not patch `cli.py` and do not acquire source rights or model access.
3. **RED/GREEN: combined model-free acceptance fixture.** Compose two independently sealed single-occurrence synthetic artifacts, distinct physical generation IDs, separate workload-bound startup records, duplicate source bytes with distinct occurrences, one snapshot, one aggregate auth, one runtime double and multiple queries within one authorized session. Verify one query embedding per call, global deterministic top-k, exact source-native provenance, no per-member constructor, debit persistence and all applicable caps.
4. Assert P1/S1 behavior remains unchanged for new successor-matching synthetic grants; historical old-digest grants fail closed under successor code and are never migrated. Confirm BUILD and Strict semantics, plus accepted P2/P3 DTO/adapter behavior, remain intact; record all affected implementation commitments.
5. **Commit/verify:** M4-only paths plus documentation pointer. Run all new library unit/integration tests and the focused P1/S1/P2/P3 compatibility selections specified above. No actual model load, inference or protected media. Candidate review is queued asynchronously on VERIFY before shared-core acceptance.

### M5 — MCP and desktop consumers, only after shared-core acceptance

1. Reconcile exact M4 accepted candidate, adapter branch bases and current shared result/session contract. Reuse one accepted result/session object; adapters only open or consume stable authorization and cannot prepare, widen or debit outside core.
2. P2 candidate modifies only `src/vip_fvs/mcp_server.py`, `src/vip_fvs/mcp_tools.py`, `tests/vip_fvs/unit/test_personal_local_mcp.py`, `tests/vip_fvs/unit/test_mcp_tools.py`, and `tests/vip_fvs/integration/test_personal_local_mcp.py`. RED/GREEN prove tool schema, reopen-only behavior, exact source-attributed result projection, failure mapping and that no adapter ranks candidates. Run those exact selections plus current MCP shared-parity tests if the consumed contract changes.
3. P3 candidate modifies only `src/vip_fvs/bridge.py`, `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift`, `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift`, `tests/vip_fvs/unit/test_bridge_personal_local_search.py`, `tests/vip_fvs/integration/test_personal_local_bridge.py`, and `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift`. RED/GREEN prove stable session consumption, result attribution and source-safe original playback mapping. No adapter-local retrieval/ranking.
4. Native routing to the shell remains held until an explicit release is recorded for `VIPDesktopApp.swift`, and N2’s current presentation path ownership has been reconciled. This does not block backend/MCP work.
5. Separate signed adapter candidates are reviewed and accepted after shared-core acceptance. No native desktop builds or GUI execution are included unless separately covered by the later implementation directive.

## Verification, integration and publication

- Before any future implementation Goal, synchronize canonical local and remote `main` and the authorized execution branch. Verify isolated worktree, exact base SHA, tree, exclusive path leases, current Architect directive and model/reasoning settings before dispatch. Native independent Portfolio roots require fresh native threads; in-process subagents do not replace those roots. If the supported runtime cannot bind roots/worktrees, record the exact blocker and keep source work held.
- Use TDD per behavior change: targeted failing test on preserved pre-change code, minimum fix, focused green selection. Environment/import/collection failures are fixed through the registered project runtime before any behavioral conclusion. Never use system Python by default.
- Feature review runs asynchronously for each BUILD_GREEN candidate; it does not block independent ready tasks unless a true dependency exists. The controller alone integrates accepted commits and verifies exact candidate, changed paths, no staleness, signature, tests, static checks and review disposition.
- Before every authorized push: fresh fetch, prove execution remote is ancestor, run required task/workspace/secret checks, sign commit and non-force fast-forward push. Fetch the exact execution ref again and compare local/remote SHA. Canonical `main` is never changed.
- Stop affected work for stale contracts, historical grant acceptance under a mismatched successor digest, missing reproducibility of the accepted historical implementation, any request to widen BUILD occurrence scope, unbounded reads/allocation, missing media rights/authorization, runtime gate mismatch, an unobserved active writer, or a third substantive non-progress repair generation in the same load-bearing root-cause family. Continue other authorized READY lanes if available.
- Overall implementation acceptance requires M1–M4 shared core verified and reviewed, with synthetic-only claims precisely bounded. MCP/desktop remain separate follow-ons. This plan returns for Architect adjudication and is not an implementation grant.

## Rejected implementation alternatives

- **Use constructor callbacks as aggregate admission:** rejected because the current loader performs direct-modality-v2 admission before invoking callbacks. Callbacks cannot satisfy the missing authorized binding.
- **Create a second aggregate EG2 loader or fork the existing constructor path:** rejected because it duplicates model validation, runtime construction and authority-sensitive behavior, creating drift risk.
- **Add aggregate mode as a generic gate union/boolean or borrow P1/BUILD/Strict bindings:** rejected because it blurs exact-type authority and either widens an existing scope or bypasses it.
- **Keep all digest-covered source byte-for-byte frozen:** rejected as the implementation contract because that makes the existing shared loader and descriptor-owning reader infeasible to evolve. Reconsider only if a later architectural proposal demonstrates a maintainable versioned shared-loader contract with equivalent evidence.
- **Automatically allow-list or rewrite historical grants:** rejected because that would let an old authorization bind changed executable code. Reconsider only by a new explicit authority decision; the present plan requires exact digest matching and immutable historical checkout preservation.
- **Duplicate the sealed-artifact verifier to gain read bounds:** rejected because two verifiers can diverge on seals and provenance. Reconsider only if the existing descriptor-owning reader cannot be extended without breaking P1 semantics; stop for adjudication first.

Reconsider physical consolidation or additional compatibility domains only on measured fanout/latency limits or a defensible score-calibration need, as recorded in the accepted design. No broad redesign or general security campaign is part of this plan.

## Targeted feasibility review

`/root/multi_source_design_critique` reviewed this plan read-only, with GPT-6 Luna Medium requested and effective model/reasoning observability `NOT_OBSERVED`. Its first pass rejected the callback-only loader route and identified the descriptor-retention claim; the Architect then issued the shared-loader and descriptor-owner directions in the design’s §13. The reviewer confirmed the revised exact-type shared-loader path, historical digest rejection/preservation, bounded reader ownership, and M5 separation from N2 paths. The first DAG placed M2 behind M1; the reviewer asked that they be independent after contract freeze. The DAG now has C unlocking M1, M2 and the gate contract separately, with M3 depending on all three. Final confirmation: `ACCEPT`, no remaining finding. No tests or edits were performed by the reviewer.

## Plan adjudication return

Return signed plan candidate SHA/tree, exact changed paths, signature and remote parity, current main observation, verifier/secret results, independent design review disposition, selected interfaces, M1–M5 ownership and dependencies, test commands/counts if any run (planning should run none), explicit unresolved questions/blockers, and `END_TURN_AUTHORIZED=FALSE`. Request `MULTI_SOURCE_IMPLEMENTATION_PLAN=ADJUDICATION`; continue executing the Architect’s next directive.
