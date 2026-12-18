# VIP Recovery V2 — Lane F Integration Register

**Purpose:** concise generated-verification run sheet and delivery readiness register. This is a coordinator record; it does not authorize protected runtime, model/provider activity, real-media operations, native app/Bridge execution, or canonical-main integration.

## Candidate and accepted evidence

- **Published product integration:** `origin/integration/vip-recovery-v2` at `33562cca690630fab84825ff5c48b71c64486b3d`, tree `d7b5bf55a28eade5b73143c4fd199249fb2ef6b6`. This is a manifest-only descendant of code candidate `243e8b2467ec948e7edf1d443ff6448875bd6e95`, tree `b10bdea4e132735091d8b83a9214eab8327fad97`.
- The published tip ancestry includes C helper `cb78562995d774d45fd8c966caf86863b28c1d66`, E signed-PTS `d688e7b879e34166c53a877cf0b8e56aee415cb5`, and E preview custody `a8090f9c18fb927fca615b91b40c6857f24502de`.
- **Accepted generated composition:** B records 76 passing tests in 9.45s on the combined code candidate. Scope covers MCP server/startup and consumers, Personal Local MCP, shared parity/desktop retrieval, C transport unit+integration, E signed-PTS composition, and E preview-cache custody. This result is accepted evidence and was not rerun for this register. Full standalone C and E suites were not repeated.
- The manifest records one external reference-source check as `SKIPPED / NOT_OBSERVED`. Do not upgrade that status or infer external-source verification.
- The accepted F23 composition anchor remains `78246b60a6dfa66eeadee02918872b866e5f2568` (tree `0ba27c95008c17f5250a130e946b0da582a9825d`); it does not establish operational readiness.

## Dependency and blocker register

| Gate | Minimum acceptance | Current state / blocker |
|---|---|---|
| **B12 (A1 mechanism)** | Preserve RUL-291 exact artifact acceptance and RUL-292's inert preparation disposition. A1 is preparing the consolidated final activation submission; operational activation requires exact binding and an Architect release ID. | RUL-291 accepts commitment SHA-256 `b2346b459f5ecae465c5c2c5361e7bbd536ab35c78e3c75b4930c6668cde62ed` and receipt SHA-256 `2ef7a9957feaa5b223473f594c3996474f19b777417e02c7a59a74ee667c4428`; 67 Python 3.13.18 tests passed and exact-hash independent review is PASS as reported. RUL-292 accepts the proposal as inert preparation and rejects a separate Phase 0 for now. Operational activation/execution remains **HELD** pending exact binding and Architect release ID. Synchronous `fsync` and calls already in progress cannot be preempted. No protected runtime attempt is established. |
| **A22 (real library indexing)** | Admitted library scope, accepted source identity/coverage, and an indexing receipt on the selected released route. | Not established. B12 is a prerequisite only if the selected route invokes its protected local model. E signed PTS is generated integration evidence, not real indexing. |
| **B23 (repeatable retrieval)** | On an admitted A22 generation, repeat direct retrieval with a negative control and source-native timing preserved; no reindexing during this check. | Depends on A22 and B22/search acceptance. C's exact B22 hit-keyset precision remains open. E12 MCP response/availability behavior is separate; it does not call C's B22 serializer. |
| **E21 (independent headless MCP)** | With E12 and B23 accepted, verify supported-client setup, direct/assisted/unavailable behavior, disclosure, and local fallback under the applicable release. | No live client session observed. Do not block E21 on native F12 absent a verified technical dependency. |
| **D24 (native desktop)** | With B23 and D23 accepted, verify startup and library/search, preview/playback, save, and reopen in the native route under its applicable release. | D remains incomplete; no native app or Bridge operation observed. The A2 implementation packet remains pending verification. F12 applies if the selected route uses native T10-B1; it does not gate headless MCP by default. |
| **Useful Pilot / Discovery v1** | Useful Pilot: declared supported scope and useful repeatable retrieval; Discovery v1 additionally needs measured supported size, restart/offline, installable candidate, and explicit Owner acceptance. | C11/C12 are closed. Frozen C12 judge authorization gates human utility scoring only; it does not gate ordinary engineering or separately authorized functional qualification. Do not claim positive utility without its required result. |

## Minimal path-triggered verification

Reuse the accepted 76-test result while its consumed paths/contracts are unchanged. Run only affected checks on a changed candidate; the following are planned checks, not commands executed by Lane F.

| Changed surface | Minimum relevant verification |
|---|---|
| MCP consumers or shared search transport | Focused MCP server/tools/Personal Local tests, C transport unit+integration, and direct shared-parity case. Preserve B22 versus E12 contract separation and ordered hit identity. |
| Signed PTS persistence/runtime/playback | Three signed-PTS suites for runtime, playback link, and persistence; add identity/index regression only if its consumed code changes. Confirm signed i64 round-trip, timebase, half-open range, and separation from player seek seconds. |
| Preview custody/cache | `test_preview_cache.py` custody cases and only the changed cache consumer case; verify symlink/root substitution refusal and bounded-file/digest checks. |
| D desktop Swift/UI or shared Bridge files | Run the affected `MediaWorkspaceIntegrationTests` cases for discovery/playback and saved seek/reopen; run the relevant desktop/shared-retrieval parity check if that boundary changes. Python-only edits do not trigger Swift reruns. |
| Assembled candidate after D integration | Validate exact consumed blobs against component receipts; run one cross-route direct-result parity check, one affected persistence/playback check if E paths changed, and Swift checks only when D/shared Bridge paths changed. This is generated regression, not native journey acceptance. |

## Technical readiness versus held authority

Generated verification and integration can proceed on the published candidate. RUL-291's prospective preparation is accepted as inert by RUL-292; a separate Phase 0 is rejected for now. A1 is preparing the consolidated final activation submission. B12 operational activation/execution remains held pending exact binding and an Architect release ID. D remains incomplete and the A2 implementation packet remains pending verification. Operational evidence remains separate: A22 real-media indexing, B23 real-generation retrieval, E21 live-client use, D23/D24 native execution, and any provider/network operation require their applicable release and bounded evidence. No real media was accessed or indexed; no protected model/runtime or provider was invoked; no native app/Bridge was launched in this Lane F update. `SKIPPED / NOT_OBSERVED` remains the external-source state.

**Lane F action:** this update records accepted evidence and current blockers only. No tests or runtime/operational actions were performed.

## A22 MPS telemetry reachability (static trace)

At exact integration commit `33562cca690630fab84825ff5c48b71c64486b3d` (tree `d7b5bf55a28eade5b73143c4fd199249fb2ef6b6`), planned batch indexing enters `cli_personal_local_library.py::_batch_run` (lines 272–330), then `run_personal_local_batch` (lines 338 onward), which invokes `prepare_personal_local_video_inputs` at lines 403–407 and proceeds through the ordinary V2 build path. In `ordinary_v2_build.py`, `before_physical_constructor()` calls `sample_budget()` at lines 1513–1516; `sample_budget()` queries `torch.mps.driver_allocated_memory()` for production at lines 1476–1493. The callback is passed to `load_controlled_local_eg2_runtime` at lines 1518–1532. In `eg2_model_loader.py`, Torch import and MPS availability check precede the callback at lines 362–366 and 570–571; SentenceTransformer construction follows at lines 572–577. Thus ordinary V2 MPS telemetry is reachable on the A22 indexing path and sampled before the physical model constructor. The inspected source contains no explicit MPS initialization call before the sampler; static inspection cannot establish backend internals or runtime initialization behavior.

`local_v2_session.py` resource sampling at lines 458–477 is not on this batch-indexing call chain. Its callers are configured local V2 serving/query-session startup paths. This is source-level reachability only; no indexing, model/runtime, media, or backend operation was run.

## RUL-296 / RUL-295 current checkpoint

- **A1 / B12:** RUL-296 successor release `B12-RUL292-PROSPECTIVE-RELEASE-v2.json` has SHA-256 `cad1bdeab645687faa274bcaa22a25e7a2a14318d6cb7b7931be5354f039da2b`; reconciliation JSON SHA-256 is `7b74a037b0e3cb0c63467980094a01e0994b5d48f827d3c287aefd91153a3bf3`. `validate_release` is PASS. Independent parent-stall observer is `NOT_ESTABLISHED`. Attempt `b12-rul292-prospective-01` is uncreated and unconsumed. Reserved release ID is not activated; activation/execution remains **HELD**.
- **D:** Candidate `117fe6b235c13b4f25ededd081b29749259e46e6` has accepted static review and eight Swift tests. The additional generated shutdown test is blocked at import because PIL is missing; existing environment inventory found no compatible interpreter and package installation is not authorized. B integration remains paused. Do not count the blocked test as a candidate failure or acceptance.
- **A2 dispatch:** Branch `codex/vip-recovery-v2-runtime-lifecycle` remains available/unclaimed at base `33562cca690630fab84825ff5c48b71c64486b3d`, tree `d7b5bf55a28eade5b73143c4fd199249fb2ef6b6`, with no source changes. Fresh native `create_thread` on the exact branch failed twice with invalid arguments; the earlier preflight-only root is terminal. No alternate executor is authorized. This is a dispatch limitation, not an implementation failure; no integration occurred.

These updates do not change the A22 static reachability finding or its runtime/backend limitations above. Operational and activation holds remain in force.

## RUL-297 current checkpoint and next verification

- **D:** offline generated shutdown test now PASS on candidate `117fe6b235c13b4f25ededd081b29749259e46e6`. This closes the previously blocked generated-test item only; no native application operation is implied.
- **B:** authorized and integrating on its own branch. No B candidate is asserted by this register update.
- **A1:** observer preparation is active and repairing one generated stalled-child test error. No protected operation occurred; A1 release remains unactivated.
- **A2:** authorized fallback subagent attempts failed because repository tools were unavailable; no files changed. **A3:** exact-base worktree is created, but native `create_thread` still returns invalid arguments; no source changes. These are dispatch limits, not implementation results.

| Lane/candidate acceptance | Minimum next verification before branch checkpoint | Separate evidence/hold |
|---|---|---|
| A1 observer candidate | Re-run only the repaired generated stalled-child case and directly affected focused tests; confirm exact source/test/artifact hashes, static checks, secret scan, and workspace verifier. Keep independent review separate and tied to exact hashes. | Release remains unactivated; actual B12, protected model/runtime, and MPS execution held. |
| A2 fallback candidate, if dispatched successfully | Verify exact base and changed paths; focused generated tests for those paths; static review, secret scan, and workspace verifier before checkpoint. | Current fallback attempts made no changes; do not infer implementation or rerun completed parent investigation. |
| A3 exact-base worktree | After compliant worker binding and source changes, verify exact base/diff, only path-triggered generated tests, static/secret/workspace checks, then independent review on exact candidate. | Thread creation blocker remains; no source candidate exists. |
| B integration candidate | Once B publishes a tip, verify ancestry, exact changed paths and recorded focused generated suite; run only regressions triggered by changed paths/contracts, then static/secret/workspace checks and independent review separately. | B integration is in progress; do not repeat accepted broad suites. |

### B integration failure disposition

Merge `ece65580238bf01984f769cc5d2cf2b4bead7f08` remains local and unpublished. Its focused check recorded 2 passing and 2 failing cases. Both failures show `MediaAcceptedHitRegistry.stage_response` declining to stage the D Bridge result/hits, with `MEDIA_ACK_NOT_STAGED` and `COLLECTION_WINDOW_HIT_UNACKNOWLEDGED`. B's baseline retains the older E12 projection; B22 staging behavior entered through D. The exact rejected keyset predicate remains unresolved. The observed root-cause surface and smallest likely repair path are D-owned `src/vip_fvs/bridge.py` adapter/tests; Architect decision is requested before any D repair. Do not push the B merge. The Lane F generated plan should resume only after that disposition: preserve the two failing cases as the focused regression, add only the directly affected Bridge adapter contract case after the Architect decision, then require exact candidate/static/secret/workspace checks and a separate independent review. Do not broaden to the accepted 76-test suite without a path/contract trigger.

This diagnosis does not change the A2/A3 worker dispatch blockers above or authorize source repair, operational/model/media/native/provider work, release activation, or canonical-main integration.

## RUL-304 coordination checkpoint

- D resumed on its existing thread for RUL-302 exact-predicate isolation and the conditionally authorized Bridge repair, with exclusive ownership of `bridge.py` and affected generated-only tests. B integration stays paused at unpublished merge `ece65580238bf01984f769cc5d2cf2b4bead7f08`, tree `0fcf7154…`, with 2 PASS / 2 FAIL until D's reviewed successor is available.
- A1 resumed on its existing thread for final invocation details only; observer generated-scope acceptance stands, while activation and B12 remain held.
- A2/A3 remain clean at base `33562cca690630fab84825ff5c48b71c64486b3d` on their isolated branches. Prior subagent attempts are terminal and made no edits.
- Owner instruction currently forbids Orchestrator product-code authorship, conflicting with RUL-304's direct implementation exception. Architect has been informed and reassignment requested. Do not author or integrate the Bridge repair until that ownership conflict is resolved.

No accepted tests or audits were repeated for this checkpoint. The B merge remains unpublished; operational, activation, provider, real-media, native execution, and canonical-main holds remain unchanged.

## RUL-305 material state update

- **D Bridge repair:** conditional repair completed at `dc126b35932966359ba99f2eff99a19cc11f621b`, tree `b51d6ffb48b58d1af93805017ec0857ce62116c7`. The reported fix accepts a validated `HitKey` or dict in `resolve_window_reference`, addressing the exact failing predicate. Generated synthetic end-to-end result: 1 passed. D reports its remote branch matches and worktree is clean. Exact independent review remains pending; B integration stays held until that review/disposition.
- **A1/B12:** final invocation package submitted to Architect. Final binding and trusted digest are absent; the attempt remains uncreated. Operational activation/execution remains held.
- **A2/A3:** existing C/E instances were reused for read-only target-worktree preflights. Implementation remains pending access/ownership confirmation. This updates the earlier dispatch state without changing the no-source-change status or authorizing alternate execution.

No code, tests, or operations were performed by Lane F for this update. All model/MPS, media, provider, native app/Bridge operation, B12 activation, and canonical-main integration holds remain in force.

## RUL-307 checkpoint

- **A4:** controlled EG2 initialization boundary is read-only design preparation only. Loader modification and A4 implementation are not authorized. A2/A3 implementation remains dependency-held. A3 requires owner-assisted binding at the exact existing worktree `/Users/yusuf/.codex/worktrees/vip-a3/video-intelligence-pipeline`; no further native dispatch attempts. Preserve `vip-a3` and the stopped `7fdf` worktree/thread.
- **B / D integration:** local merge `3086cbacd5b69fc5a02c4d977fd075d1c844503c`, tree `d4ad59de573fbc2a18fc07e276580e3dead32d93`, preserves parents B merge `ece65580238bf01984f769cc5d2cf2b4bead7f08` and reviewed D `dc126b35932966359ba99f2eff99a19cc11f621b`. Focused Bridge integration recorded 1 failure / 3 passes; aggregate search acknowledgement returned `ERROR`. Work stopped before verifier/publication; read-only focused diagnosis continues. The merge remains local and unpublished.
- **A1 / B12:** A1 continues RUL-306 preparation. B12 operational attempt remains uncreated and unconsumed; activation/operation held.

No implementation, tests, runtime, or media operation was performed by Lane F. Preserve all existing operational, provider, native execution, activation, and canonical-main holds.

## RUL-308 consolidated checkpoint

- **A4/A2/A3:** A4 remains read-only design preparation; implementation/loader modification is held. A2/A3 remain dependency-held. A3 still requires owner-assisted binding at `/Users/yusuf/.codex/worktrees/vip-a3/video-intelligence-pipeline`; no further native dispatch attempts. Preserve `vip-a3` and the stopped `7fdf` worktree/thread. Any future A4 proposal must state identity impact explicitly; do not infer this from the design-only boundary.
- **B diagnosis and integration:** existing read-only diagnosis remains authorized; source remediation is not. Both unpublished milestones remain preserved: `ece65580238bf01984f769cc5d2cf2b4bead7f08` (2 PASS / 2 FAIL) and `3086cbacd5b69fc5a02c4d977fd075d1c844503c` (3 PASS / 1 FAIL, as reported). B reports the newer result; publication of either milestone remains held. No source repair or publication by Lane F.
- **A1/B12:** A1 continues RUL-306 preparation. B12 operational activation/execution remains **HELD**.

No code or operational actions were performed. The prior RUL-307 checkpoint remains preserved; this section consolidates the RUL-308 delta without changing earlier evidence.

### RUL-308 read-only diagnosis: B merge acknowledgement

B's result and per-hit keysets match. The generated fixture supplies `window_fingerprint='window-a'`; `HitKey.from_dict` requires a lowercase 64-character SHA-256 and raises `MEDIA_WINDOW_FINGERPRINT_INVALID`. `MediaAcceptedHitRegistry.stage_response` catches that `ValueError`, leaves the hit unstaged, and leads to `MEDIA_ACK_NOT_STAGED` / `COLLECTION_WINDOW_HIT_UNACKNOWLEDGED`. This is a distinct fixture-contract violation, not D's typed-`HitKey` issue. The minimum likely repair is fixture-only: use a valid synthetic digest and preserve production registry validation. B made no edits; local merge `3086cbacd5b69fc5a02c4d977fd075d1c844503c` remains unpublished. Source remediation and publication remain held pending Architect ruling. This entry records static diagnosis only; no tests or operations were run.

## RUL-311 A1 blocker and bounded authorization

The read-only trace found the observer controls a supervisor group while the accepted executor starts its worker in a separate session (`start_new_session=True`), with no attributable worker handle/control channel. Termination begins only at the full 120s bound, leaving no termination/reap reserve within the 90s active + 30s finalization envelope. A1 made no edits or tests; no attempt was created or consumed.

RUL-311 authorizes a bounded successor limited to the accepted executor, observer, directly affected generated tests, and inert successor commitments. Preserve accepted artifacts byte-for-byte: prospective release SHA-256 `cad1bdeab645687faa274bcaa22a25e7a2a14318d6cb7b7931be5354f039da2b`; prepared authority binding SHA-256 `c7361010ba13aae825ca7a2111ef9c86ae8f71e647047eaaa3a7b0fcd51c1e81`; accepted executor SHA-256 `4a4ac32046648ebffc723c7047acdb0421a856b516e682ae9232b462178615d9`; activation derivative SHA-256 `2c3db9d099e90a8ed6129d447dcfa85955d4b75a4430212f2a311cf8b8a389bf`. The prior prepared binding and derivative are superseded for prospective activation only. This authority does not permit a new binding, attempt creation/consumption, protected execution, or activation. Worker ownership and identity must be attributable across the supervisor/worker boundary. All B12 operational holds remain.

No model or MPS execution, media indexing/decoding/retrieval, native app/Bridge operation, provider/network operation, or actual B12 qualification is authorized by this register. Reserved release remains unactivated; canonical-main integration remains held.

## RUL-312 A4/A2 worker ownership transfer

Prior worker `01a2886e-9387-7502-8406-e7854563863e` relinquished write ownership. The existing `fcd0` worktree identity remains preserved at branch `codex/vip-recovery-v2-runtime-lifecycle`, HEAD `33562cca690630fab84825ff5c48b71c64486b3`, tree `d7b5bf55a28eade5b73143a9214eab8327fad6b6`, clean. One replacement worker is authorized, but exact directory-bound replacement creation is pending Owner-assisted dispatch. No replacement has been created or granted write authority. All operational holds remain.

## RUL-320 A1 generated-engineering closure and B12 disposition

- **A1 engineering:** accepted and frozen. The final manifest SHA-256 is `9f44b5a09dc5f03eea7b3baa77b6ecc47a57d9984fd042d012a4a260a4ec38ff`; the receipt SHA-256 is `c3ad2ae3be42dcdb35f83c84f9a1d07d5bdea685e70b111c56b4570008c2dfef`. Reported generated result: 74 passes (4 executor, 12 observer, 58 supervisor). Independent review of the exact artifacts is `PASS_AS_REPORTED`; it did not rerun tests. Synchronous filesystem operations remain non-preemptible. Frozen private artifacts were not modified.
- **B12 qualification:** `NOT_ESTABLISHED`. No attempt was created or consumed. New binding is **HELD**; activation is **HELD**; attempts are **PROHIBITED**; automatic retry is prohibited. Do not transfer qualification to the changed A4 loader identity.
- **RUL-306 lineage:** preserve its binding and derivative as historical artifacts; they are superseded for activation only. This does not alter prior evidence or authorize a replacement binding.
- **RUL-320 disposition:** a bounded, inert B12 release-readiness reconciliation is **ELIGIBLE**. This entry records A1 closure and the disposition only; no reconciliation result is claimed.
- All other operational, provider, real-media, native-app/Bridge, publication, canonical-main integration, and cleanup holds remain in force.

## RUL-323 / RUL-324 A2/A3 checkpoint

- **A2 / RUL-323:** successor `4c6cd2782cfb20898e2d4c10eb0c864d616f6c67` (tree `81e42f104b1df523fef2897e9e7428aa2cb79e23`, parent `e5c9e1`) reports generated fail-on-premature-MPS-sampler RED/GREEN evidence and 12 focused passes. Root independently reports 12 focused passes. Exact independent review is **PENDING**; do not treat this candidate as accepted.
- **A3 / RUL-324:** status **EXECUTION_AT_RISK**. The original writer relinquished ownership without changes at `d9cf7723` (tree `7be8c7a`, clean). Replacement adjudication is pending Architect; no replacement is authorized by this checkpoint.
- This checkpoint does not change the accepted/frozen A1 disposition or the existing A4 disposition. B12 qualification remains `NOT_ESTABLISHED`; no attempt was created or consumed; new binding and activation remain **HELD**, attempts remain **PROHIBITED**, and no automatic retry is allowed. All other operational, publication, canonical-main integration, and cleanup holds remain in force.

## RUL-325 A2/A3 bounded continuation

- **A3 replacement:** the prior writer relinquished ownership at clean exact base `d9cf7723` (tree `7be8c7ad`). RUL-325 authorizes exactly one replacement in the same existing worktree and branch. That replacement is dispatched; execution/result is not yet observed. No new worktree or further automatic replacement is authorized.
- **A2:** candidate `4c6cd2782cfb20898e2d4c10eb0c864d616f6c67` received independent review confirming process-only pre-loader sampling, MPS-aware sampler refusal before loader construction, and post-loader enforcement. Focused generated tests independently passed 12. Acceptance remains **HELD** pending generated evidence for explicit `None`, zero, and over-limit cases. RUL-325 authorizes a test-only successor; production changes are authorized only for a concrete defect.
- **Authority and holds:** A1 remains closed; A4 is accepted/frozen. B12 remains inert with qualification `NOT_ESTABLISHED`; activation and attempts remain **HELD/PROHIBITED**. B remains unpublished. All main, publication, Gate, operational, and cleanup restrictions remain in force.

## RUL-328 through RUL-333 consolidated recovery checkpoint

- **A1 / A2 / A4:** A1 remains accepted/frozen for generated engineering at final manifest `9f44b5a09dc5f03eea7b3baa77b6ecc47a57d9984fd042d012a4a260a4ec38ff` and receipt `c3ad2ae3be42dcdb35f83c84f9a1d07d5bdea685e70b111c56b4570008c2dfef`. A2 is closed/accepted/frozen at `67019e22e39d4ded056c85ece86af459c836bee2`, tree `4ac226e5be6b6e85678f3f291027c3ec1cbba334`; its writer released ownership. A4 remains accepted/frozen for generated engineering at `d9cf7723a731fe4b88031c2048d7059f980238e3`, tree `7be8c7ad69b1a72aa37efab7f0102724d245fb00`, loader blob `0e27fb23d9607af5e488557da92d091a9b5769df`. Earlier RUL-323/325 pending A2 wording is superseded by RUL-328.
- **A3 implementation and evidence:** preserved dirty candidate remains based on `d9cf7723a731fe4b88031c2048d7059f980238e3` / `7be8c7ad69b1a72aa37efab7f0102724d245fb00`; only `src/vip_fvs/ordinary_v2_build.py` (`316c712ecfae7009c8daefd52ab6bf78495790203c1f18682e6438c20712f33a`) and `tests/vip_fvs/unit/test_ordinary_v2_build.py` (`1632ee93b1ca471c2d698ee50303af12181db82c38ae25d16a29e5d270150557`) are modified. Their deterministic binary diff SHA-256 is `0a3fc7acfca5947d3ca7898a3d27066384d5558225dccc7edbf28fd6137c9a5b`; no staged changes were observed. The previous writer is terminal and released. Independent pre-commit review `01a28a11-028a-7a03-8c4b-28dbcf47f581` reported no findings. Reported full affected-module result is 57 passed / 1 skipped / 1 failed; the one pinned-tree acceptance assertion remains `NOT_OBSERVED` because the temporary-repository commit could not reach it. This is not a demonstrated product regression, but it is not a pass.
- **A3 signing and commit gate:** corrected classification is external SSH signing dependency via `/Applications/1Password.app/Contents/MacOS/op-ssh-sign`; inspected temporary repository had no active hook. Signer connection failed; root cause/authentication state is `NOT_ESTABLISHED`. The current execution approval policy is `never`: command-scoped escalation exists at the runner interface but is blocked in this session. Broad `--add-dir` shared-metadata access is rejected. No hook/signing bypass, global Git configuration change, stage, commit, or push occurred. A3 remains parked at S5; engineering acceptance is held. Do not dispatch another writer or repeat signer probes.
- **B12 inert readiness:** RUL-333 accepted/froze `/Users/yusuf/.codex/private/vip-fin-26/B12/recovery-v2-rul278-successor/B12-RUL332-INERT-DECISION-PACKET.json` (13,215 bytes, mode 600, SHA-256 `8e73f35a1ed030257b1a5f3033f74a90c75afb0119272a779a2338f627954967`). The future target family is selected as the exact composed A2+A3 candidate incorporating frozen A4; exact commit/tree and execution-path identities remain pending. Historical loader is rejected; isolated A4 qualification is deferred. B12 inert preparation is closed. Operational release is not authorized, qualification is not established, and no new binding or attempt exists.
- **Current frontier / limits:** A1, A2, A4 and B12 inert readiness are closed/frozen as above. A3 is parked at S5; exact composed portfolio candidate and integration remain held; B12 operational qualification remains unauthorized pending immutable target, current prerequisites and explicit authority. Keep runtime/model/MPS, protected preflight, attempts/retries, real media, provider/network, native application, publication, portfolio/canonical-main integration, Gate promotion and destructive cleanup holds unchanged. No runtime, model, media, provider, network, native application or test execution was performed for this checkpoint. The observations above retain the cited worker/controller reporting limits.

## RUL334–344 — Historical Checkpoint Reconciliation, A3 Acceptance and Recovery Composition

During the RUL343 read-only reconciliation, the preserved register matched the previously recorded SHA-256 08ed734ef2e80f9b87e840dd32f8348b2918d1edbf0e88ec9928602d6478f92f. Substantive RUL328–333 checkpoint content was present at lines 145–150, but no substantive RUL334 entry was located.

The earlier characterization of the preserved register as containing RUL328–334 content was therefore not substantiated by the preserved artifact. This is a historical reporting discrepancy; subsequent artifact alteration or corruption has not been established.

Under RUL344, this discrepancy is recorded prospectively. No historical entry has been reconstructed, inserted, replaced or backdated. All pre-existing register bytes are preserved.

- **Engineering closeout:** A1–A4 engineering is **CLOSED/FROZEN**. A3 independent S6 review is **PASS**.
- **Composition:** minimal composition is **APPROVED**. C0–C3 are **PASS AS REPORTED**. C4 signed commit is **CREATED AS REPORTED**: candidate `89abd2215714511826a29d41fbf11c7a7b8a52fd`, tree `3a476ffadcaa16fccee23993ce4612da936dbd0c`, ordered parents `67019e22e39d4ded056c85ece86af459c836bee2` and `bc0fa4835b0434d0b20ea9f8dd3729c11a705eec`. A4 shared ancestry is `d9cf7723a731fe4b88031c2048d7059f980238e3`; loader blob is `0e27fb23d9607af5e488557da92d091a9b5769df`.
- **Current composition state:** focused verification is **IN PROGRESS**; independent certification is **PENDING**; final composition acceptance is **PENDING**.
- **Preserved holds:** B remains unpublished. B12 inert packet is **CLOSED/FROZEN**; operational qualification is **NOT_ESTABLISHED**. F remote publication is **PENDING** until actually verified.
