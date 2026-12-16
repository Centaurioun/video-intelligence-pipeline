# VIP-RUL-140 — Concrete Readiness Design Checkpoint

**Status:** `DESIGN_COMPLETE / AWAITING_ARCHITECT_ADJUDICATION / RUL140-A_AWAITING_OWNER_AUTHORIZATION`
**Controller:** `01a27cae-eb8f-72b1-901f-f27eb53a39a7`
**Design base:** `f214e4bd9ff6d87caa96ee9454d7d99f8d5db81a`, tree `b41dc6776dec51681de69966236d0000b20d6c94`.
**Scope:** Track B candidate-specific D3 harness design and Track C P3 study-run orchestration design. No code, test, host, network, interpreter, model, index, media or security operation was performed.

## Decision summary

- `INTERPRETER_IDENTITY_STATUS=NOT_OBSERVED`. The RUL-140-A exact-root approval has not been received. Do not inspect the runtime path until the Owner gives that approval in the Architect conversation.
- `D3_HARNESS_DESIGN=COMPOSABLE_WITH_EXTERNAL_BOUNDARY_PREREQUISITE`. Reuse the attempt runner, local V2 session supervisor and EG2 qualification ledger. Keep a single outer attempt/process-group deadline owner. The harness must refuse before launch unless a separately established applicable OS egress boundary and enforceable attempt-private scratch limit are evidenced.
- `D3_EGRESS_BOUNDARY_STATUS=NOT_EVIDENCED`. Offline flags, policy digests and the Linux Gate-0 bubblewrap path do not establish a macOS/MPS egress boundary for this candidate.
- `D3_EXTERNAL_DEPENDENCY=AN_APPLICABLE_MACOS_BOUNDARY_WITH_VERIFIABLE_EGRESS_DENIAL_AND_SCRATCH_ENFORCEMENT`. No host setting, firewall, entitlement, sandbox, VM or account change is authorized here.
- `P3_EXISTING_CALLER_SEARCH_RESULT=NO_STUDY_LEVEL_CALLER_FOUND_IN_TRACKED_REPOSITORY_SEARCH`. Existing retrieval and study-adapter components are reusable, but no caller composes the frozen query/arm universe, per-pair run ledger, paired artifacts, blinded export and frozen-label recomputation.
- `P3_REUSE_OR_MINIMAL_IMPLEMENTATION_DECISION=MINIMAL_PURE_ORCHESTRATION_DESIGN`. Preserve existing retrieval, ranker, temporal conversion, blinding, and metric implementations.
- `REMAINING_OWNER_AUTHORITY=RUL140-A_ROOT-CONTAINED_IDENTITY_INSPECTION; LATER_SEPARATE_D3_EXECUTION_AND_RUL130B_RIGHTS/RESOURCE/JUDGE/RETENTION AUTHORITY`.

## Evidence basis

This packet was prepared from the exact engineering base above. Read-only source review confirmed:

- `PilotAttemptRunner` in `src/vip_fvs/pilot_execution.py` reserves one attempt/workload and binds input, configuration, policy, command and evidence identity. It launches a new session and on timeout signals the process group, then waits and escalates. It is not an egress, memory-quota or disk-quota boundary.
- `LocalV2ServingSupervisor` in `src/vip_fvs/local_v2_session.py` owns IPC, a session deadline, a direct spawned child, termination and reaping. It does not establish the D3 candidate's external network policy or by itself prove process-tree containment.
- `EG2QualificationSession` and `EG2ResourceLimits` in `src/vip_fvs/eg2_runtime.py` enforce model-load/input budgets and terminal stop behavior. `check_resources` records supplied samples and trips its stop state on observed deadline/RSS/MPS/temp overages or invalid snapshots. The proposed harness must call it at each required operation boundary; the class does not ensure that sampling cadence. These samples are not continuous monitoring or OS quotas.
- `ordinary_v2_build.py` contains group-aware child termination/reaping logic, but its presence does not establish that the D3 candidate runs under that mechanism. Reuse would require an explicit compatibility seam; do not copy a second process supervisor by default.
- The tracked Gate-0 `bwrap --unshare-net` path is Linux-specific and belongs to a separate Gate-0 route. It is not a macOS/MPS D3 boundary.
- `retrieval_study_adapter.py` provides `StudyQuery`, `rank_metadata_videos`, metadata candidate conversion, temporal candidate conversion, deterministic moment clustering, `build_judgment_bundles`, and `recompute_metrics`. The latter accepts only `COMPLETED`, `FAILED`, `NOT_RUN`, and `MISSING` execution statuses and requires an explicit query × arm universe when statuses are supplied. An explicit abstention must be a `COMPLETED` pair with no results and is passed separately in `abstentions`.
- `retrieval_adapter.retrieve` composes source indexing and semantic querying for a bound source; `discover_multi_query` is an operational discovery/fusion call requiring a `DiscoveryExecutionContext`. Neither is a study-level coordinator that exports the accepted paired study artifacts.

The bounded search covered tracked repository source/tests for study-run callers, the study-adapter entrypoints, paired/success@5 terms, and retrieval orchestration references, followed by focused reads of the matching functions. Only `retrieval_study_adapter.py` and its unit test module provide the study adapter surface; no study runner/caller was found. This is an implementation-search result, not a claim that a current end-to-end run was attempted.

## Track B — Candidate-specific D3 harness design

### Approaches considered

1. **Compose existing VIP controls and require an external boundary — recommended.** Use `PilotAttemptRunner` as the outer attempt/deadline/process-group owner, `LocalV2ServingSupervisor` for its existing session/IPC contract only where the D3 launcher is compatible, and `EG2QualificationSession` for one model load, at most three synthetic inputs, and operation-bound resource ledger/stop checks. Keep launch gated on verified egress denial and a hard attempt-private scratch limit supplied by a separately authorized OS boundary. This reuses existing code and leaves the true blocker visible.
2. **Build a new general-purpose sandbox/process manager.** Rejected for this bounded synthetic qualification: it duplicates infrastructure, expands the security surface, and would still need authorization for host-level enforcement.
3. **Treat offline flags, supervisor deadlines and directory-size sampling as containment.** Rejected: those controls do not establish OS egress denial, continuous resource enforcement or a hard aggregate scratch quota.

### Proposed flow

1. Before any child launch, bind the exact current source commit/tree, model profile and artifact inventory digest, v2 lock digest, runtime executable identity (once separately authorized), D3 configuration/policy digests, fixed synthetic workload digest, attempt ID, and candidate command. Validate the dedicated attempt reservation. Refuse on any mismatch, missing identity, missing boundary evidence, or expired/invalid authority.
2. Require an externally established, candidate-applicable OS egress-denial boundary. The harness records its mechanism identity, policy digest, scope, and boundary evidence reference; a configuration string or offline flag is not evidence that traffic is blocked. If no qualifying boundary exists, emit `BLOCKED_EGRESS_BOUNDARY` before starting the model child.
3. Require an attempt-private scratch/cache root and a separately enforceable total-byte limit. Route every declared temp/cache path to that root and refuse path escape. A sampled byte count is only an abort observation; it cannot stand in for a hard quota. If the OS layer cannot enforce the agreed cap, emit `BLOCKED_SCRATCH_BOUNDARY` before launch.
4. Run one outer child under `PilotAttemptRunner` with a single total wall-time deadline and process-group escalation. Inside that bounded attempt, use the existing `LocalV2ServingSupervisor` only if its launcher and nested process behavior match the frozen command. Always close/reap it in `finally`. `PilotAttemptRunner`'s timeout/error cleanup does not prove that descendants have exited after normal `communicate()` completion. Therefore, if this selected path is used, require a bounded group-empty check before recording success; its implementation seam belongs in `pilot_execution.py` and must be reviewed as a narrowly scoped addition, not inferred from the separate `ordinary_v2_build.py` cleanup logic.
5. Route construction and each synthetic text/image encode through `EG2QualificationSession`. Preserve per-operation ledger entries and resource samples. Explicitly call `check_resources` at every required operation boundary. Abort terminally on observed wall-time, RSS, MPS-driver or temp-byte limit violations; missing/invalid MPS evidence fails closed through snapshot validation. These observations remain operation-bound; `PilotAttemptRunner` remains the independent total-time kill path if an operation stops responding.
6. Record boundary identity, attempt identity, exit/status, failure/abort reason, elapsed time, sample sequence and units, observed peaks, scratch quota evidence, and provenance digests in a sanitized attempt receipt. Treat RSS and MPS driver allocation as overlapping unified-memory views, not additive physical memory.

### Exact future source/test ownership proposal (not implementation authority)

- New orchestration module: `src/vip_fvs/d3_qualification_harness.py`.
- Focused tests: `tests/vip_fvs/unit/test_d3_qualification_harness.py`.
- If the selected runner/supervisor path cannot prove group-empty on normal completion (the current `PilotAttemptRunner` contract does not): add a minimal, separately reviewed process-group completion seam in `src/vip_fvs/pilot_execution.py` with focused regression tests in its existing test module.
- No changes to loader/model code, retrieval code, Gate-0 sandbox code, host settings, firewall, entitlements or runtime environment are proposed.

### Future synthetic verification cases

- Identity, reservation, command, policy or boundary evidence mismatch refuses before child construction.
- Missing egress boundary or missing hard scratch-cap evidence returns a blocked pre-launch result; offline environment flags do not satisfy either prerequisite.
- One authorized-size synthetic run records exactly one construction and no more than one text plus two generated images, all bound to the frozen attempt/configuration.
- Wall deadline kills and reaps a child plus descendant; normal completion refuses success if a descendant remains.
- Exceeding each observed RSS/MPS/temp cap trips a terminal stop; missing MPS observation also stops; a non-returning child is stopped by the outer deadline.
- Attempt-private path escape and quota-boundary refusal are rejected; byte-count polling alone cannot produce an enforced-quota status.
- Receipt binds exact policy and runtime/model identities and reports RSS/MPS separately.

These tests would establish synthetic harness behavior only. They cannot establish a live macOS egress boundary, actual runtime/model compatibility, MPS behavior or operational qualification.

### Residual dependency and authority

No applicable macOS/MPS OS-level egress-denial or hard scratch-quota mechanism is evidenced in this repository record. The existing Linux bubblewrap path is not portable evidence. A future run requires an Owner-authorized, technically enforced boundary whose actual scope can be independently identified and verified without relying solely on the harness's own assertion. Until that exists, `D3_READINESS=NOT_READY` and D3 execution remains unauthorized. Any host configuration/provisioning path would need its own specific Owner authorization; this packet requests none.

## Track C — P3 study-run orchestration design

### Approaches considered

1. **Manual caller composition only — rejected for the study artifact contract.** Existing APIs can be invoked separately, but no single caller freezes the query/arm universe, records every pair including completed-empty and explicit abstention, binds all provenance, separates public/private judgment records, and recomputes labels deterministically.
2. **One pure study-run coordinator over injected arm executors — recommended.** Add only a pure module which accepts immutable study inputs and explicit arm executors/results, delegates ranking/candidate conversion/blinding/metrics to the current adapter, and returns immutable artifact records/bytes. Synthetic and future authorized operational executors remain separately typed/injected. No hidden file, media, network, index, provider or model operations occur inside the coordinator.
3. **Extend shared retrieval, model loading, temporal or metrics implementations — rejected.** Those components already provide the required lower-level contracts; changing them would widen the design and re-open accepted work without evidence of a defect.

### Proposed pure contract

Candidate module: `src/vip_fvs/retrieval_study_run.py`. Candidate test module: `tests/vip_fvs/unit/test_retrieval_study_run.py`. These are design paths only.

The module should expose immutable inputs/results (exact Python names remain for the implementation plan):

- A frozen study specification with study/run ID, corpus-admission manifest digest/reference, ordered unique `StudyQuery` tuple, fixed arm universe, K=5 primary and K=10 secondary, exact arm configuration digests, evidence policy, model/tool identity references, and source snapshot identities. This module stores references/digests; it does not read the manifest or video bytes.
- A fixed arm universe containing `semantic`, primary `metadata` (`MATCHES_ONLY`), and the distinct `metadata_forced_top_k_sensitivity` arm (`FORCED_TOP_K`). Pairing is by the frozen `(query_id, arm_id)` set; no result may add, remove or reorder that universe.
- An explicit injected executor interface. A synthetic executor is the only allowed dependency in synthetic tests. A future operational executor is a separate adapter requiring separate source/build/retrieval/model authority; it cannot be selected implicitly by environment or import side effect.
- One result row for every frozen query × arm pair, with study-ledger status `COMPLETED_WITH_RESULTS`, `COMPLETED_EMPTY`, `EXPLICIT_ABSTENTION`, `FAILED`, `NOT_RUN`, or `MISSING`, plus bounded error/abort code when applicable. A failed or missing pair never becomes an empty success. For `recompute_metrics`, map the first three ledger states to API status `COMPLETED`; pass only explicit abstentions in its separate `abstentions` set, while completed-empty remains outside that set. Map `FAILED`, `NOT_RUN`, and `MISSING` to those exact API status strings. The adapter rejects results attached to incomplete statuses and treats absent status records as `MISSING`.
- Paired video rankings and moment slots with exact query/arm/rank and candidate IDs; exact source occurrence, revision, stream, rational timebase and half-open integer PTS interval for temporal candidates; exact model/tool/config and source snapshot references. Preserve source-native PTS; never synthesize frame/time coordinates.
- Initial label-free public judgment records produced through `build_judgment_bundles`, separated from private resolver/rank mapping artifacts. The public bundle carries `judge_id`, `query_id`, query text, kind, and empty label fields; it excludes source IDs, candidate IDs, ranks, scores, paths and private temporal locators. The private resolver/rank mapping holds identities and locators. The private artifact has a separately authorized destination/retention path outside this pure module.
- A deterministic post-label function that accepts frozen, immutable labels and passes explicit slots, video rankings, query/arm statuses, answerability, confirmed no-match IDs and abstention pairs to the existing `recompute_metrics`. Preserve fixed-K denominators, video primary success@5, moment usefulness as a separate absolute endpoint, answerability/no-match separation, judgeability and uncertainty, and the existing weighted-kappa designation. No calibrated false-positive assertion metric is introduced.

The module performs no filesystem reads/writes, process launch, index build, retrieval invocation, model import/initialization, provider/network access or media decode. Its injected callbacks return immutable execution records; a separate future operational driver would own authorized effects and artifact persistence.

### Concrete synthetic vectors and exact oracles

Use two frozen queries, four primary pairs, and top K=5:

| Query | Truth | Semantic arm | Primary metadata arm | Expected paired result |
|---|---|---|---|---|
| `q-answerable` | `ANSWERABLE` | rank 1 candidate judged `USEFUL`; rank 2 `NOT_USEFUL` | rank 1 candidate judged `NOT_USEFUL`; rank 2 `PARTLY_USEFUL` | semantic success=1; metadata success=0; paired difference=+1 |
| `q-no-match` | `CONFIRMED_NO_MATCH` | `COMPLETED_EMPTY` | one rank 1 `NOT_USEFUL` result; remaining ranks empty | semantic any-result=0/1; metadata any-result=1/1; both judged-useful no-match counts=0; paired difference=0 |

The metric call includes all four pairs as API status `COMPLETED`; the two-query primary `paired_video_difference` oracle is numerator `1`, denominator `2`, exact value `1/2`. Its denominator is queries where both arms completed; the no-match query contributes paired difference zero, not a judged-success comparison. For the no-match query, `confirmed_no_match_any_result_rate` is semantic `0/1` and metadata `1/1`; `confirmed_no_match_judged_useful_rate` is `0/5` for each arm, where five is the fixed-K slot denominator. These are separate measures. If an additional case marks semantic `q-no-match` as explicit abstention, the study ledger stores `EXPLICIT_ABSTENTION`, the metrics adapter receives API status `COMPLETED` and the pair in `abstentions`, and completed-empty and abstention outputs are reported separately; neither may be inferred from result-row absence.

For a separate temporal fixture, use one semantic `TemporalCandidate` with occurrence/revision/stream/timebase `occ-1/rev-1/stream-0/1/25` and PTS interval `[250, 300)`, with a frozen moment label `USEFUL`. Preserve that exact interval in private resolver data. If the metadata arm has no localization, `paired_moment_lift` remains `NOT_APPLICABLE`; semantic absolute utility remains separate and its adapter denominator is frozen query-arm moment slots (`top_k` slots per frozen query-arm pair, including incomplete pairs in the fixed denominator). This does not imply a frame-accurate cut or continuous-motion understanding.

### Proposed exact implementation scope (requires later approval)

- Add only `src/vip_fvs/retrieval_study_run.py` and `tests/vip_fvs/unit/test_retrieval_study_run.py`.
- The new module owns study input validation, query × arm completion ledger, result pairing, artifact record assembly, blinded/private artifact separation, status mapping to existing metrics API, and deterministic metric recomputation call composition.
- It does not own retrieval algorithms, metadata rank behavior, model loading, source admission/trust, PTS conversion, clustering policy, label interpretation changes, persistence destinations, UI/MCP behavior or any host/network behavior.
- If repository search finds a concrete existing compatible caller during implementation planning, stop and reduce to reuse; do not implement a duplicate.

### Future synthetic verification plan

- Frozen query/arm ordering and duplicate/unknown pair rejection.
- Four-state distinction at minimum: completed-empty, failed, missing/not-run, and explicit abstention; each produces the expected metric status and denominators.
- Partial arm failures never count as completed-empty or a paired success; ranked rows cannot appear on failed/missing pairs.
- Exact source provenance and source-native PTS/timebase survive adaptation without conversion or loss.
- Same event from both arms is pooled for blinded judging while arm/rank remain only in the private resolver; assert no private/source fields leak into the public artifact.
- Initial export is label-free; frozen labels can be supplied later; exact repeated recomputation produces byte-equivalent canonical outputs and the numeric oracles above.
- `MATCHES_ONLY` is the primary metadata arm and `FORCED_TOP_K` remains sensitivity-only; K=5 and K=10 remain separate frozen metric calls.
- No executor is selected by environment, no runtime import/model call occurs, and file/network calls are absent from pure orchestration tests.

## Six-cycle synthesis

1. **Live evidence and scope:** baseline f214 is accepted; RUL-137 and RUL-138 work is complete. RUL-139 is accepted. RUL-140-A remains pending explicit Owner authorization; only B/C design proceeds.
2. **Gap and authority audit:** existing D3 controls compose for attempt identity, deadline/session lifecycle and operation-bound budgets; enforceable egress and hard scratch limits are absent from evidence. Existing P3 components exist, but no study coordinator was found. No real execution authority follows.
3. **Alternatives and smallest solution:** reuse existing controls behind an evidenced external boundary; do not create a general sandbox. For P3, compose current adapter helpers in one pure orchestration module; do not modify ranking/retrieval/model/temporal/metrics implementations.
4. **Candidate task/file plan:** D3 candidate ownership is the new harness/test paths, with a narrow existing-runner seam only if descendant-empty completion cannot be proven. P3 candidate ownership is exactly the proposed new module and test. Both await Architect design adjudication before an implementation plan or product code.
5. **Adversarial cases:** fail closed on boundary absence, path escape, resource evidence absence, timeout/descendant survival, incomplete pair universe, hidden resolver leakage, partial execution and false-as-empty mapping. Future checks are synthetic only.
6. **Independent review and next frontier:** separate read-only design review is required before signed additive documentation publication. After review, return this design for Architect approval. Any implementation, local runtime inspection, D3 run, or RUL-130B pilot requires its own exact authority.

## Current disposition

`INTERPRETER_IDENTITY_STATUS=NOT_OBSERVED`
`ESCAPED_TARGET_IF_ANY=NOT_OBSERVED` (no RUL-140-A approval; no symlink operation performed)
`D3_HARNESS_DESIGN=PROPOSED / NOT_IMPLEMENTED`
`D3_EGRESS_BOUNDARY_STATUS=NOT_EVIDENCED`
`D3_EXTERNAL_DEPENDENCY_IF_ANY=MACOS OS-ENFORCED EGRESS DENIAL AND ATTEMPT-PRIVATE HARD SCRATCH QUOTA`
`P3_EXISTING_CALLER_SEARCH_RESULT=NO_CALLER_FOUND IN TRACKED SOURCE/TEST SEARCH`
`P3_REUSE_OR_MINIMAL_IMPLEMENTATION_DECISION=MINIMAL PURE ORCHESTRATION DESIGN`
`PROPOSED_EXACT_IMPLEMENTATION_SCOPE=NEW STUDY-RUN MODULE+UNIT TEST; NEW D3 HARNESS+UNIT TEST; POSSIBLE EXISTING RUNNER DESCENDANT CHECK ONLY IF REQUIRED`
`SYNTHETIC_VERIFICATION_PLAN=DESIGN ONLY; NOT RUN`
`REMAINING_OWNER_AUTHORITY=RUL140-A EXACT-ROOT INSPECTION; SEPARATE D3 HOST BOUNDARY/EXECUTION AUTHORITY; RUL-130B CORPUS RIGHTS, SOURCE/BUILD/RETRIEVAL, QUERY/JUDGE, RESOURCE/OFFLINE AND RETENTION AUTHORITY`

RUL-059 and RUL-060 remain unresolved. T10-B1 remains HELD. D2, D3 execution, RUL-130B, application/Bridge, security/host changes, canonical-main mutation, product acceptance and Gate promotion remain unauthorized.
