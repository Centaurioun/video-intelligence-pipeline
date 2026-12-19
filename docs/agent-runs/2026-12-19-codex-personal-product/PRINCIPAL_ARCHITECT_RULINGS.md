# Principal Architect Rulings

## VIP-RUL-385 — Codex succession, campaign activation and CP00

**Disposition:** `HANDSHAKE_ACCEPTED / CONTROLLER_SUCCESSION_APPROVED / AUTONOMOUS_CAMPAIGN_ACTIVATED`\
**Effective:** 2026-12-19\
**Channel:** [Active Principal Architect conversation](https://chatgpt.com/g/g-p-6b1696ef34648191a92d6d9d757bfbfc-video-intelligence-pipeline/c/6b25eb7d-43ec-83eb-927d-13e2976eb8c3)

### Binding decisions

1. The Codex Lead Engineering Controller succeeds the closed Antigravity campaign from the accepted RC01; this is not a repository restart.
2. The campaign branch is `codex/vip-personal-product-completion-20261219`, based exactly on `f2829156b3250fdd2138636664ad9a2f1377114d` (`cdf07bf0da9504242c6af73e6abfb31cf20b080c`) in an isolated worktree outside Antigravity-managed directories.
3. Do not modify the prior Antigravity branch, RC01 backup branch or canonical `main`.
4. Routine engineering decisions are delegated to the Principal Architect. The delegation does not authorize unbounded archive processing, external media disclosure, destructive operations, scientific Gate promotion or fabricated Owner acceptance.
5. CP00 is authorized immediately for repository/bootstrap review, local RC01 preservation, campaign governance records and read-only investigations. No production behavior changes are authorized in CP00.
6. CP00 must return exact repository identity, local preservation and integrity, environment/method findings, four read-only investigation results, durable record/commit/remote identities, a proposed CP01 design frontier and explicit blockers.
7. After submitting CP00, await the actual CP01 ruling in the designated conversation.

### Campaign work packages

- CP00: bootstrap, preservation and repository succession.
- CP01: personal-use authority simplification.
- CP02: runtime independence from Antigravity and temporary paths.
- CP03: investigate and resolve eight documented baseline Python failures.
- CP04: concurrent Desktop/MCP architecture.
- CP05: general-purpose user-selected video folder management.
- CP06: durable user-level application delivery.
- CP07: independent comprehensive product audit.
- CP08: confirmed-defect remediation and final integrated qualification.

These packages are not blanket implementation authorization. Each package requires its own actual ruling.

## VIP-RUL-386 — CP00 acceptance and CP01 personal-use authority simplification

**Disposition:** `CP00_ACCEPTED / CP01_DESIGN_FRONTIER_APPROVED / BOUNDED_IMPLEMENTATION_AUTHORIZED`.

- Accepted immutable CP00 anchor `e65ab0646f10cce21e588e0d331049effad1046a`; CP00 is closed.
- CP01 adds a separate explicit personal mode (provisional `PERSONAL_LOCAL`), without cumulative query/session/model-load entitlements, pilot expiry, mandatory Secure Enclave, signing, root trust, privileged helper or sudo. Historical pilot contracts stay unchanged.
- Keep resource/input safeguards, bounded active model ownership, cancellation, emergency stop, offline containment, integrity/provenance and teardown.
- Reuse existing retrieval and model-loading infrastructure; do not create a second retrieval engine, daemon, auth system, model or broad UI rewrite.
- TDD must cover CP01-T01…T17. Generated fixtures and deterministic clocks for quotas/expiry; do not burn 65 live queries or wait 30 minutes.
- Conditional live verification after generated acceptance passes: existing C11 8-video generation and EG2 environment; maximum 3 serialized sessions and 12 total real text queries; one resident model/session; no embedding, rebuild, source mutation, network or downloads. These are verification-exercise limits, not product entitlements. Do not consume RC01 Owner-evaluation budget.
- CP02 runtime dependency mapping and CP03 reproduction of eight F23 nodes are authorized as preparation/investigation only; CP02 implementation and CP03 fixes await further ruling.

## VIP-RUL-387 — CP01 implementation seam confirmation

**Disposition:** `OPTION_A_APPROVED / CP01_IMPLEMENTATION_CONTINUATION_AUTHORIZED`.

- Use Option A: extend existing `ActualPilotRetrievalSession` with explicit `PERSONAL_LOCAL` mode, preserving `LOCAL_POLICY` and `HARDWARE_SE` contracts. Do not implement Option B (aggregate PersonalLocalLibrarySearchSession) during CP01.
- Closed startup selection; no implicit personal activation or fallback. Separate authority semantics from shared retrieval/session execution; do not scatter bypasses through historical validators.
- No personal dependency on active/expired pilot grant, remaining pilot entitlements, hardware signature or root-owned trust. Preserve historical BUILD/admission/seal/provenance evidence and verify the admitted generation under personal mode without reinterpreting pilot authorization as personal authorization.
- No cumulative personal query/session/model-load entitlements; diagnostic counters may remain. Preserve exclusive resident-model MPS ownership in CP01.
- Add explicit personal-runtime result marker while preserving hit identities, source-native PTS, rational timebases and scoring. Document CP05 future convergence seam without implementing it.
- The architect inspected campaign `actual_pilot_search_transport.py` and `pilot_authority.py`. Proceed with CP01 acceptance/live-verification requirements from RUL-386. No more general design review is requested; further design ruling only if implementation finds a material incompatibility with index integrity, historical admission verification or resource containment.

## VIP-RUL-388 — Personal index integrity and retrieval capability separation

**Disposition:** `MATERIAL_COMPATIBILITY_FINDING_ACCEPTED / CAPABILITY_AND_READER_SPLIT_APPROVED / CP01_CONTINUATION_AUTHORIZED`.

- Approved sealed `PersonalLocalRetrievalAuthority` and `PersonalLocalAdmissionTrustExpectation` as distinct capabilities; personal authority must never masquerade as `PilotRetrievalAuthority`, manufacture `PilotRunBudget`, or synthesize `VerifiedPilotOperationalRelease`.
- Keep three separate duties: historical BUILD/admission evidence unchanged; personal index integrity verification over pinned local generation/revision + manifest/artifact/SQLite/vector/seal/admission digests and original BUILD/admission/model/source/timebase identities; explicit personal retrieval capability with ordinary permissions/safeguards; then existing shared retrieval/scoring/result projection.
- Personal integrity checks may trust a digest chain relative to selected local expected anchors. This does not provide cryptographic authenticity against an adversary who modifies both artifacts and anchors; this limitation is acceptable in the single-owner threat model. Do not add security infrastructure for it.
- No active or expired pilot grant, current pilot policy, hardware signature, remaining entitlement or root-owned trust required. Preserve all historical reader/authority behavior. Use explicit variants and closed dispatch; do not add optional bypass booleans to mandatory historical validators.
- Additional CP01-T18…T30: valid generation without active grant; expired operational release and exhausted pilot budget remain searchable; missing hardware trust okay; integrity/generation/model mismatches fail closed; no capability crossing into historical entry; no fallback; no receipt mutation; equivalent results/provenance; explicit personal provenance without fabricated pilot authority.
- Prepared explicitly selected config is acceptable for CP01; automated generation/ordinary library selection remain CP05/06. Do not create a replacement signing system, authorization DB, manual hashing ceremony, new policy, fictional release, rebuild/re-embed or second scoring engine.
- RUL-386 live verification bounds remain unchanged. CP01 stays active until verified and returned.

## VIP-RUL-389 — PERSONAL_LOCAL emergency stop semantics

**Disposition:** `EXISTING_LOCAL_STOP_MARKER_REUSE_APPROVED / CP01_CONTINUATION_AUTHORIZED`.

- Use the existing canonical stop marker at `Path.home() / "VIP-Workspace/policy/EMERGENCY_STOP"` through existing path conventions. Check it independently of LOCAL_POLICY authority loading/validation; ordinary personal startup remains available without historical policy.
- Marker present before startup blocks model construction. A marker appearing during model construction, active inference or idle model residency revokes the session and releases resources. If marker inspection is unreliable, fail closed. Removing the marker permits a subsequent fresh ordinary session; do not resurrect a revoked session.
- Keep query cancellation, session closure and global emergency stop distinct. Reuse bounded worker teardown, model abort hooks, and MPS lock release; do not claim instant cancellation of blocked native work. No daemon, new policy system, sudo, signing, or Secure Enclave.
- Add CP01-T31…T38: no marker/no historical policy; pre-start marker; marker during construction; during inference; during idle residency; fresh session after removal; inspection failure; and historical behavior regression. Use only temporary marker fixtures in tests.
- RUL-389 accepts the finding and grants the adaptation; implementation acceptance remains pending.

## VIP-RUL-390 — CP01 live verification deviation and acceptance disposition

**Disposition:** `EXECUTION_DEVIATION_RECORDED / LIVE_EVIDENCE_RETAINED / CP01_ACCEPTANCE_PENDING / NO_FURTHER_LIVE_EXECUTION_AUTHORIZED`.

- Permanently record `CP01-DEV-001 — LIVE_SESSION_BUDGET_EXCEEDED`. Actual: 5 live session attempts (maximum 3), 4 sessions reaching model load (maximum 3), 5 text embeddings (maximum 12), 3 successful sessions and 2 failed sessions. Two sessions exceeded the authorization by attempt count; one exceeded model-load count. Failed attempts count.
- The observed functional results remain valid empirical observations, but the live exercise cannot be called compliant. A new live run is not automatically required. Engineering acceptance remains possible after all implementation/regression evidence is reviewed, with intended disposition `CP01_ENGINEERING_ACCEPTED_WITH_DOCUMENTED_QUALIFICATION_DEVIATION`; do not claim `CP01_FULLY_COMPLIANT_LIVE_QUALIFICATION_PASS`.
- No more real-model sessions, retries or supplementary live verification are authorized under RUL-386. Generated fixtures, model doubles, static checks, model-free regressions and independent review remain authorized.
- Before CP01 submission: investigate and record why session accounting was absent, whether failed attempts were excluded, whether ad hoc scripts bypassed accounting, teardown status of failed sessions, and any other boundary deviation. Future bounded verification must use a pre-execution attempt ledger; do not add a product entitlement system.
- Complete the T01–T38 matrix with `PASS`, `OBSERVED_WITH_DEVIATION`, `FAIL`, `NOT_OBSERVED` or `NOT_APPLICABLE`; include TDD evidence, broad historical regressions, emergency-stop tests, authority isolation, Desktop/MCP startup, absence of privileges/entitlements, frozen-candidate review, source/index/receipt integrity, CP02 findings, and CP03 root-cause evidence.
- RUL-390 does not close CP01. Persist the ruling/deviation and submit the consolidated acceptance packet after remaining verification.

## VIP-RUL-391 — Targeted acceptance remediation and parallel CP03 release

**Disposition:** `CP01_TARGETED_REMEDIATION_REQUIRED / CP03_IMPLEMENTATION_AUTHORIZED / CP02_DESIGN_PREPARATION_CONTINUES`.

- Correct the CP01-T01…T17 acceptance matrix to exactly match Architect criteria. The prior table incorrectly reassigned T01…T17; retain any uncovered or unobserved results honestly.
- Review marker supervision during blocked construction, inference and idle model residency. Add generated subprocess tests using the existing registered-worker termination and lock-release mechanism where needed; measure marker detection, process termination and lock-release latency. No actual EG2 runs, daemon, or shared runtime architecture.
- Diagnose Xcode/Swift selection, `xcodebuild -version`, `swift --version`, SDKs, `-target-arch-variant` origin and CryptoKit. Reproduce the previously reported MCP/test collection failures against immutable CP00 before classifying them as inherited. Do not download Xcode or use sudo.
- Permanently record `CP01-DEV-002 — UNAPPROVED_TEST_DEPENDENCY_NETWORK_ACCESS`, including package inventory, versions, available hashes, destination, and data-transmission assessment. Retain the environment, no more registry requests.
- Offline environment flags alone are insufficient evidence of network isolation. Use static/model-free checks and classify any unmeasured network containment as `NOT_OBSERVED`. No real-model execution.
- CP03 narrow TDD fixes authorized: deterministic clock-controlled fixtures for the seven expired authorization tests (preserve expiry-negative coverage); update the semantic-index test double to accept and assert source digest/stream identity arguments; narrow helper-import and duplicate-basename test harness corrections only after CP00 baseline reproduction. No production behavior changes for these test harness faults.
- CP02 remains at design preparation: assess a versioned user-level runtime that reuses existing environment/model assets, supplies one durable release path for Desktop and MCP, avoids worktree dependencies, supports atomic switch/rollback, and needs no sudo or duplicate downloads. No implementation/install launch authorized by this ruling.

## VIP-RUL-392 — F02 process isolation, CP03 acceptance and CP02 design release

**Disposition:** `F02_PROCESS_ISOLATION_APPROVED / CP03_ENGINEERING_ACCEPTED / CP02_BOUNDED_ARCHITECTURE_DESIGN_AUTHORIZED`.

- CP03 is closed on the exact eight-node 8/8 pass and selected baseline/candidate comparison (baseline 28 failures/36 passes, candidate 68 passes), using `--import-mode=importlib` as a documented deterministic collection contract. Do not claim the full Python suite is green. The invocation guidance is recorded in the completion handoff.
- F02 authorizes process-isolated PERSONAL_LOCAL model construction and text inference using existing worker teardown and session supervision infrastructure. Parent retains query validation, admitted index verification, scoring and provenance. Child owns the existing qualified EG2 runtime and text embedding. Keep one resident worker per ordinary session; preserve exclusive MPS ownership through CP01. No daemon, serving framework, shared service, automatic native retry or real EG2 execution.
- Register worker ownership before process start. Worker construction and inference must be terminable by the controlling session even when blocked. Failures invalidate the session and release resources only after the worker is confirmed dead. Preserve the old pilot path. Acceptance cases F02-A through F02-L are listed in the RUL-392 browser response and tracked in `CP01_F02_AND_CP02_DESIGN.md`.
- CP02 design is released. Prefer a versioned user-owned runtime; inspect and ship the complete `src` plus necessary `experiments` import closure, resolve the same immutable release for Desktop/MCP, reuse the compatible Python environment and existing models, support atomic activation/rollback, and require no sudo. Package alternatives and implementation acceptance tests are recorded in `CP02_CP03_PREPARATION.md`. Production installation changes remain pending design review.
- No further real-model execution or package downloads are authorized. The new process architecture cannot inherit live qualification from the prior in-process implementation.
- Next sequence: complete F02 and CP02 design evidence, submit to the Architect, then close CP01 only after evidence review; proceed to CP02 implementation after design approval.

## VIP-RUL-398 — Guardian A3 acceptance and continuation

RUL-398 accepts G01–G10 and repeated G03/G05b/G09 evidence with limits. G06 combined Controller+Guardian loss leaves an orphan worker holding its resource lock; resource exclusion is supported, automatic recovery is unresolved. CP04-R01 requires safe subsequent-start recovery; CP04-R02 requires a platform-backed process identity/signal authority. G06-R1–R7 and Waves B–E are authorized; CP05 remains read-only; CP04 production topology and implementation remain pending. See the live ruling in the active Architect conversation and the amended executable plan for the binding details.

## VIP-RUL-399 — Prototype checkpoint and decision-gate clarification

RUL-399 accepts the current prototype anchor while correcting P14 to PARTIAL, P15 to runtime NOT_OBSERVED, P17 to component PASS, and Wave E/G08 to partial/component evidence. It requires a coherent Controller–Guardian–worker–client integrated prototype and focuses remaining work on safe process ownership/termination, integrated behavior, independent RSS threshold enforcement and actual generated emergency-stop injection. It prohibits premature topology freeze and product implementation. CP05 read-only mapping continues. The full ruling was read in the active Principal Architect conversation; the detailed requirements and E01–E12 checklist remain available in that conversation. This file records the disposition, not a substitute for the complete ruling.

Current continuation adds generated P14/P15 component observations and source-only CP05 mapping. It does not establish E01–E12 integration or safe post-double-supervisor termination. The architecture decision remains open; see `CP04_DETAILED_ARCHITECTURE.md`.

## VIP-RUL-400 — bounded failure model and architecture convergence

Option B (fail-closed combined-supervisor availability boundary) approved with conditions; full launchd contract experiment deferred and persistent OS supervision not authorized. Automatic recovery required for ordinary individual process failures. Combined Controller+Guardian death may refuse new model admission while ownership is uncertain; preserve the lock, do not use unsafe signaling, provide clear diagnostics and bounded retry. The leading Controller–Guardian–single-worker topology is conditionally eligible pending coherent integrated E01–E12 and safe termination authority on Guardian loss. P14/P15 generated component evidence accepted with limits. CP05 detailed design authorized in parallel with final CP04 prototype; product implementation remains pending. See complete live ruling for detailed scenario priority, owner-facing diagnostic target, and CP05 workflow/boundaries.

## VIP-RUL-401 — CP05 architecture review and planning release

CP05 direction approved with binding amendments: verify sandbox/distribution and cross-process permission before choosing bookmarks; model library/occurrence/content/revision separately; detect source changes around processing; permit structurally verified partial-coverage generations with explicit per-item status; use artifact-specific dependency-aware reuse; reconcile durable job journal against live CP04 ownership; share one model-resource owner and bound embedding batches; restrict MCP root scope. Executable CP05 implementation planning is authorized; production implementation and real-media execution remain pending. CP04 E01–E12 continues. See amended architecture and executable plan for acceptance criteria, package dependencies and TDD/review strategy.

## VIP-RUL-402 — CP05 review remediation / CP04 continuity

RUL-402 accepts the three independent-review clarifications as binding, freezes CP05 architecture amendments, keeps CP05 implementation planning review pending and production implementation held, and prioritizes CP04 final E01–E12 integration. No new experiment scope; preserve RUL-400 stopping rule. Exact status: CP05 review remediation accepted; CP04 integrated execution continues. See the live ruling for its distinction between per-file partial coverage and unavailable root, uncertain execution reconciliation, and synthetic-only CP05-I.
