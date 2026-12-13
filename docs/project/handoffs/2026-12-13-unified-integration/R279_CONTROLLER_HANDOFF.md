# R279 Controller Technical Handoff

**SOURCE: R279 CONTROLLER — LEAD VIDEO PIPELINE EXECUTION**
**Receiving authority:** Principal Architect, conversation `6b1e4920-edf8-83eb-bc4c-3f56bb7d3b17`
**Prepared:** 2026-12-13
**Disposition:** `HANDOFF_DOCUMENTATION_ONLY`; `R279_PRODUCT_IMPLEMENTATION=HELD`; `UNIFIED_INTEGRATION_CONTROLLER_ACTIVATION=NOT_AUTHORIZED`

## Evidence vocabulary and scope

This handoff uses `VERIFIED_LOCAL` for directly inspected local Git/worktree facts, `VERIFIED_REMOTE` for direct remote ref reads, `ACCEPTED` for an explicit recorded Architect acceptance, `CONTROLLER_REPORTED` for execution evidence reported by the Controller but not independently rerun here, `REVIEWER_REPORTED` for reviewer evidence, `PENDING` for an unmet dependency, `NOT_OBSERVED` for evidence not collected, and `BLOCKED` for a stopped lane or missing authority. A historical receipt can establish what was accepted then; mutable refs and ownership state below are rechecked at handoff time.

This document is a technical transfer record, not an implementation grant, merge request, Gate promotion, runtime qualification, UI-03 publication, ownership transfer, or declaration of product completion. The Owner paused product implementation. R279 product-writing authority is now `SUSPENDED_PENDING_UNIFIED_HANDOFF`.

## 1. Current repository and lane identity

**VERIFIED_LOCAL / VERIFIED_REMOTE at handoff preparation:**

| Ref or worktree | Observed identity | State |
| --- | --- | --- |
| R279 execution branch `codex/vip07-r279-product-completion-20261213` | HEAD `de6a106b973b222d9911b9036b748c42c5fd8a98`; tree `bfc6883d5a401b0da1c5435b81438a48b59e7b36` | Clean; local HEAD equals `origin` branch SHA |
| Canonical `main` | `8b726fdb38835b808deddf6a654b22575abb3889` | Local `main` and `origin/main` equal; observational only |
| UI-03 frozen N4 branch `codex/vip-ui-03-native-presentation` | `d4cc470c3e4b9d4f56d98393b1052f75ae6dad4f`; tree `02cbe87c8dbee32882dd0cb3512f84b2433af0c5` | Local worktree clean; commit signature verifies good; current remote ref was absent on direct `ls-remote` read |
| Documentation branch | Based on exact `de6a106…` as required | This handoff’s separate branch; publication evidence is to be appended after push |

The R279 Controller worktree is `/Users/yusuf/.codex/worktrees/vip07-r279-product-completion-20261213/video-intelligence-pipeline`. Its current status is clean. `git fetch --prune origin` followed by a direct `git ls-remote` read confirmed execution-ref parity. Canonical main was not changed. No discrepancy from the stated R279 checkpoint was found.

The N4 local tree is not adopted into R279. An earlier Owner authorization concerned only the exact N4 commit and destination ref; this closeout does not exercise another lane’s publication authority. Directly observed N4 remote-ref absence is a time-stamped observation, not proof of later remote state. No UI-03 lease is released here.

## 2. Product objective and Gate context

The current Owner-approved product is local-first video and useful-moment discovery: quality-first reusable video indexes, natural-language retrieval, source-attributed native temporal results, an independently usable MCP interface, a shared retrieval core, a dedicated desktop library/search experience, and original-media inspection, preview and playback. Source media remains immutable. PTS and timebase must stay source-native and typed; a semantic or model timestamp is not frame-accurate edit authority. Evidence classes and provenance remain explicit.

Automated cutting, montage/Reels generation, edit plans/timelines, NLE work, render/export and output QC remain preserved but parked. Gate 3 is not in the active product finish line. R279 adds Personal Local reusable-library access and adapter reachability; it does not alter Gate maturity or promote a Gate.

The repository’s historical four-Gate architecture remains: Gate 0 diagnostic retrieval; Gate 1 representation/capability benchmarking; Gate 2 reliability/scale; Gate 3 editing/QC. At the last canonical-main observation, Gate 0/1/2 synthetic maturity records and Gate 3’s parked functional prototype remain as described in the current project handoff; they are separate from this R279 execution branch. No Gate promotion, real archive/media execution, actual model inference, provider activity, production operation, or canonical-main integration is established by R279.

## 3. Preceding decisions and R279 frontier

The latest Owner product-scope override (2026-12-01) supersedes older Reels-oriented finish-line language. Historical R-series work (R275–R278) established Personal Local preparation/build/query operations and bounded runtime/authority evidence. R278 was explicitly closed; its accepted real-source Personal Local BUILD+query workflow and model-free synthetic delegated-execution qualification are historical evidence, not work to repeat or broaden here. R279’s assessment A01 then identified three practical reachability gaps around existing capability: reusable query over an existing Personal Local generation, an independent MCP adapter, and a desktop discovery journey. A01 did not authorize media/model activity.

R279 was authorized as a product-completion frontier in a sequence of immutable candidate lanes and controlled assembly. M1–M4 built and qualified the aggregate library substrate, shared session/accounting, retrieval executor and trusted local CLI. S1 fixed the shared reopen-only session contract. M5 added MCP and desktop adapters over those contracts. A bounded M4 CLI correction then repaired two projected provenance fields. The final remote execution checkpoint is `de6a106…`, not the earlier A01 or M5 portfolio checkpoints.

The current freeze supersedes all earlier “next code task” wording in R279 receipts. No R279 product source write, N4 route insertion, app launch, model/media work, or Gate task is currently authorized. The future unified Integration Controller does not yet exist and its activation is not authorized.

## 4. Accepted M1–M5 candidates and controlled integration

These are distinct predicates: candidate acceptance, signed assembly, execution-branch publication, synthetic tests, and product/runtime completion are not interchangeable.

| Milestone | Accepted candidate / tree | Accepted base or parent | Controlled assembly / evidence |
| --- | --- | --- | --- |
| M1 immutable aggregate library snapshot | `090ffff610272b3b077acde213995c14beb18018` / tree `6d98614977bc01b80952ce24965b2ebd71ff479b` | C0 base `d3a0e02c83a66914d086a8cc26079c8efc704af2`; immediate parent `1b789d1ccf2d4264e7f175391f770cbb199141f9`; branch `codex/vip-r279-m1-library-snapshot-20261213` | Architect accepted; six exact paths; focused 36-test acceptance and static review approval are recorded in `R279_M1_ARCHITECT_ACCEPTANCE_RECORD.md`. |
| M2 aggregate session and durable budget | `0dacabda9522689e7bab1a333f37e4759078b951` / tree `7510fd49311fd922d06bfeacd1ff8083ffc89647` | immediate parent `206197264c99da88f64eb08bbd19d2c08819ea46`; branch `codex/vip-r279-m2-library-session-20261213` | Assembly `168793773f100e32cc03f790466f4cee0fe76c9a`; candidate is descendant of M1. Exact assembled selection: 119 passed across nine files; earlier 72/62 results are separately reconciled, not added as distinct tests. |
| M3 shared retrieval executor | `a518c75a86a9c210a405662f6cfb01868ef47d76` / tree `1592a455ec3861bc5e4d74f8a19056830433cd99` | accepted assembly base `500c336952423b9739d0b8f81a15ba7b20bf5b59`; immediate parent `91af5d00121d550918c832e07c81d777a09caa87`; branch `codex/vip-r279-m3-library-search-20261213` | Assembly `edcee7fee938cac3057aa9c4654a7ed498017a32`; acceptance record `097db0d03e544b2dcf334e778b53b759e997a043`; exact final-successor selection 37 passed. |
| M4 trusted local CLI | `72c45845ee05832172012cf66033deb8a6c50dd8` / tree `b143bcaa908d77963b155b63aabef6835e9439d2` | accepted base `be1e81fb94470cb27c0f22c711a8963fca83905a`; immediate parent (historical candidate `NEEDS_WORK`) `c7c21ed8a480592ba55103acf355fa10b9364a0f`; branch `codex/vip-r279-m4-trusted-cli-20261213` | Assembly `6488e8d3f553cebc0d486a43c322fda3440dee46`; Architect acceptance record `9bdee10d4b17fd835e10873ba0d921685c1fa13f`; accepted successor closes bounded review findings. Original 260-pass exact selection is unrecovered and not repeated. |
| M5-P2 MCP adapter | `4e55be7edf46fc4c52ca446163d13170dd6b3af1` / tree `4ebd4fa64d30f581853c00f495a2c0c253c06a1e` | parent `9439b27c3253c67a8affb0c7a2517206e29f53bd`; branch `codex/vip07-r279-m5-p2-mcp-20261213` | Controlled merge `c043c5083f51fe94ad068467118207702fa22ae6`; accepted synthetic adapter, four paths. |
| M5-P3 desktop adapter | `675fa0ea814ba668acc96e107a30fe3e4d81d1ed` / tree `1bf4df2ee49f23a260e6bf4501ec25d9b893c154` | parent/base `da5a6346ad7f495452064f918950c72b8361b2fe`; branch `codex/vip07-r279-m5-p3-desktop-20261213` | Controlled merge `a2a9e0654c4d702c919c65f64f26280b38baf5eb`; accepted synthetic adapter, six paths. |
| Historical single-revision portfolio | `edfa890df3031e1e64f9c2b5acf5024ab3862aec` / tree `aeb669f8f79022bd544a682dc65d32302e6624c3` | P2 assembly `ae8c28b7fd9b67deffab68a01d00df0b838e8cdb` then P3 candidate `6e5e4c6a…` | Earlier P1/S1/P2/P3 portfolio assembly; it is not the final multi-source M5 assembly. |
| Final multi-source M5 assembly | `94ff04933991c77d24aec3895ae4dd4159875608` / tree `aca5eb535b08e5bc58c75c9280b30fe34cc67ff3` | parent `a2a9e0654c4d702c919c65f64f26280b38baf5eb` | Signed controlled assembly of the accepted multi-source adapters with additive receipts; exact final CLI correction follows this checkpoint. |
| M4 CLI provenance correction | `253d693f41864d32502c35ce54260d1ea7673de5` / `82277cfc7ad33b539a7017a8db012bc0b8119f37` | parent `94ff04933991c77d24aec3895ae4dd4159875608` | Signed merge `9b97fa666ad3f950f13d433548452067bbe3019f`; acceptance record `56d5eeccc8cab4cfe4d22e8e237f067efe5ccbfe`. `expected_ordinal` and `window_fingerprint` are directly projected from shared-core hits and checked for equality. |
| Final execution checkpoint | `de6a106b973b222d9911b9036b748c42c5fd8a98` / `bfc6883d5a401b0da1c5435b81438a48b59e7b36` | parent `9b97fa666ad3f950f13d433548452067bbe3019f` | Signed, published execution-branch tip; direct remote parity observed at handoff preparation. |

S1 was separately accepted at synthetic scope: candidate `024b26f12dae96837d42e00dd494d55178308531`, tree `fd37c325cb678fdd68e6f59f9c5d73f7e2cdd31b`, parent `542642d3d9982cfe1a7f1671391eec064b490846`, durable implementation receipt checkpoint `45c5b6dfb908366861c5fc69ffce2067a26d1aaa`. The historical single-revision `PersonalLocalSearchSession.search(query, *, top_k)` and aggregate M2 `PersonalLocalLibrarySearchSession.execute_authorized_query(query, *, top_k, executor)` are related but distinct contracts. The S1 contract was explicitly released for adapter implementation; this is not actual-model or production acceptance.

The M4 correction is not a second M4 retrieval implementation. It changes only the CLI projection and its integration test; loader, authorization, session and shared core remain unchanged. Its exact five CLI integration tests passed in the assembled tree under registered Python 3.13.18 / pytest 8.3.3. The 26 accepted product blobs were independently compared with their owning accepted candidates in the assembly receipt: 24 were unchanged from their prior accepted versions, while the two CLI paths match the accepted correction candidate exactly.

## 5. The 26-path accepted implementation inventory

Blob IDs below are from the final accepted R279 execution tree and match the accepted candidate record for each path. The two M4 correction replacements are marked `*`.

| Owner | Path | Final blob |
| --- | --- | --- |
| M1 | `src/vip_fvs/ordinary_v2_output_evidence.py` | `2473cbedc8a6d66b0696c5fee55770f4792ddd5c` |
| M1 | `src/vip_fvs/personal_local_library_artifacts.py` | `671a469865b6e45aeac278f58c942ae9d38a9a47` |
| M1 | `src/vip_fvs/personal_local_library_snapshot.py` | `2adc12c1a559e4092bd93081fd3009322de8cd3b` |
| M1 | `tests/vip_fvs/integration/test_personal_local_library_snapshot.py` | `4bf035e75b7640cf222fbb73b6bb61ce53596e95` |
| M1 | `tests/vip_fvs/unit/test_personal_local_library_artifacts.py` | `5284159e93b99e6cbc385b9db3cab9f3d5337edc` |
| M1 | `tests/vip_fvs/unit/test_personal_local_library_snapshot.py` | `e3e9f0d9acb9af24a3f294f9508b7ce1d09239fe` |
| M2 | `src/vip_fvs/personal_local_library_session.py` | `ece17a4e5f0699d5eac98caf5b79507af2202611` |
| M2 | `tests/vip_fvs/unit/test_personal_local_library_session.py` | `1760a8994e2a2fd752c7582d7f77fdb3b6d18d38` |
| M3 | `src/vip_fvs/eg2_model_loader.py` | `3408dccc81acdfb4f42f43ed9ec1cc5716653c26` |
| M3 | `src/vip_fvs/personal_local_library_search.py` | `8e69b4e678cc6e07f470bcb68cb0c323a8f0df00` |
| M3 | `tests/vip_fvs/unit/test_personal_local_library_loader.py` | `79916cba56f19a3fc56e9692277f9a7cf711ba86` |
| M3 | `tests/vip_fvs/unit/test_personal_local_library_search.py` | `d0b2331ea23e975fa498acca4253e58fc840054b` |
| M4* | `src/vip_fvs/cli_personal_local_library.py` | `baf5ac49aad4a1391dd6736e306aa6ee23cf3a3e` |
| M4 | `tests/vip_fvs/integration/test_personal_local_library_cli.py` | `78334f4fcbcb162d226d3534aedcfd934d940026` |
| M4* | `tests/vip_fvs/integration/test_personal_local_library_search.py` | `785bad132d6dfffe650699a0a4b67b6dfffd5d12` |
| M4 | `docs/INDEX.md` | `a877a6bdb2ffed994878f09722a26278e8df26aa` |
| P2 | `src/vip_fvs/mcp_server.py` | `d9b391da74002b227a0c07bc4b61b65ca4cff998` |
| P2 | `src/vip_fvs/mcp_tools.py` | `201e2cb69241ee03d137ab68204b31831c37d548` |
| P2 | `tests/vip_fvs/integration/test_personal_local_mcp.py` | `6a6179681b60f769d3683c599b5392432f7335a3` |
| P2 | `tests/vip_fvs/unit/test_personal_local_mcp.py` | `681ce790b4e5c3d228dab022bbf901c451f5d088` |
| P3 | `src/vip_fvs/bridge.py` | `2de0dc45181fc74027b62bbf7f127330e0021b62` |
| P3 | `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryModel.swift` | `2c4ea775e26bbae8acbbfb166cad0e4fae23c73e` |
| P3 | `apps/macos/VIPDesktop/Sources/PersonalLocalDiscoveryViews.swift` | `e09eccb7ab25e225e4df00f644ee0701d86f96b6` |
| P3 | `apps/macos/VIPDesktop/Tests/VIPDesktopTests/PersonalLocalDiscoveryTests.swift` | `7c1f5ceb6e13fd22d9b1fa5302bab83db991cfeb` |
| P3 | `tests/vip_fvs/integration/test_personal_local_bridge.py` | `84c026fdc0ed985fdb896398f3ce2170010157cb` |
| P3 | `tests/vip_fvs/unit/test_bridge_personal_local_search.py` | `8f0e76e0b5fa4625103f0cddfa5cf8ce3fdd77cc` |

**Inventory reconciliation:** the M4 assembly receipt supplies 14 of the 16 M1–M4 path/blob rows verbatim. The M4 correction receipt establishes exact accepted-source equality for the two changed CLI blobs. The M5 assembly receipt establishes 4/4 P2 and 6/6 P3 accepted blob equality. The remaining 12 hashes above were read directly with `git rev-parse de6a106:<path>`. The list contains 26 unique paths.

## 6. Shared-core contracts and invariants

### Aggregate snapshot and identity (M1)

The M1 library is a bounded, integrity-checked aggregate over existing Personal Local generations. It preserves per-member occurrence identity, source revision identity, source digest, physical generation/revision identity and member retention deadline in canonical member order. Reopening validates the aggregate manifest and member commitments before exposing queryable material. Reads are bounded and descriptor-relative; source data is immutable. M1 does not invent display-name or catalog identity, widen source authority, or change old generation schemas.

### Authorization and session contracts (S1/M2)

The S1 receipt records the historical single-revision `PersonalLocalSearchSession.search(query, *, top_k)` and `close()` interface. The aggregate M2 contract is `PersonalLocalLibrarySearchSession.execute_authorized_query(query, *, top_k, executor)`. M2 owns aggregate authorization, session and accounting; M3 supplies its executor behind the authorized lease. These are related but distinct session contracts. An adapter must not create a parallel session, loader, index, or trust path. Aggregate historical startup evidence is not an aggregate search grant. M4's synthetic aggregate fixture composes independently sealed single-occurrence members and uses the existing M2 aggregate authorization fixture.

The lease binds the accepted library implementation commitment and authorization digest. A stale or incompatible historical implementation-digest grant fails closed before loader entry; successor-matching synthetic P1/S1 authorization is required. Authorization is exact to the configured generation/session scope and remains separate from BUILD consent. No real grants or historical automatic migration are implied.

### Durable accounting and admission

M2 reserves one query-budget unit and one constructor-budget unit atomically under one query identity before executor entry. The exact gate claims that existing constructor reservation before physical entry; it must not double reserve or debit. Both units remain charged for failure and unknown crash outcome; there is no refund or lease retry. Only an explicit successful `COMPLETED` outcome yields an executor result. Ledger and event growth are bounded (64 MiB and 1,024 events); reservation/query caps are finite. This is a shared operation-admission/accounting contract, not a UI-local busy flag.

### Retrieval, ranking and provenance (M3)

M3 loads through the controlled runtime loader only after lease/authorization checks. The accepted query implementation commitment is `61e38b4b301ff7e98b8c255e1aac41ed7567821816740908714a9c0fd1ad272d`; library commitment is `d80585884db94a1a9d64b8152c6f3126c17a3051d450f14235513d25d707866a`. Retrieval maps accepted generation rows back to source members and preserves source attribution and timing. Ranking is deterministic under the accepted scorer/order; UI and adapters must display the returned order and must not regroup by partial identity. Source PTS is integer-valued, timebase is rational, and source digest/revision/occurrence remain distinct identity elements. A semantic time is not a PTS, frame index, cut point, or seek-accuracy claim.

### CLI (M4)

The trusted local CLI exposes aggregate preview and search without making search a BUILD/consent action. Preview reuses existing member identities and emits physical generation/revision identity and per-member retention. Query passes through the shared session, authorization and executor. CLI result projection preserves exact `expected_ordinal` and `window_fingerprint` directly projected from shared-core hits (accepted correction); it does not replace core ranking or identity. The CLI is synthetic-qualified only.

### MCP P2

P2 adds an independently callable Personal Local discovery tool using the same session/result contract. It is read-only: MCP search cannot trigger BUILD or consent. It preserves pinned generation/revision identity and complete result provenance; adapter-specific projection cannot invent identities or timing. P2 does not by itself prove the desktop route or production MCP deployment.

### Python bridge and Swift P3 adapter

The Python bridge and Swift `PersonalLocalDiscoveryModel` consume typed aggregate query/result contracts and perform the accepted original-source resolution. BUILD and consent are a separate workflow; the P3 adapter does not manage consent authority or turn search into a BUILD action. Backend owns authoritative result identity, provenance, temporal values, capability/eligibility and safe source playback mapping. The adapter presents results and uses the existing authorized boundaries; it cannot create another retrieval/session engine or invent playback identity. P3 tests cover synthetic envelopes and model behavior; source-level playback mapping does not prove real-media identity continuity, native playback reliability, or end-user reachability from the accepted app shell.

## 7. Qualification and review evidence

The controlling sources are the receipts under `docs/agent-runs/2026-12-13-r279-product-completion-frontier/`. Status labels below intentionally preserve who ran what.

| Scope | Evidence | Runtime / review | Limits |
| --- | --- | --- | --- |
| M1 | 36 focused tests passed (acceptance record); immutable snapshot/open/member validation | Registered macOS arm64 CPython 3.13.18 test profile; independent feature review approved | Synthetic fixtures only; no real source access |
| M2 | Exact nine-file assembled regression: 119 passed; historical selections 72 and 62 are reconciled, not summed as unique | Registered EG2 v2 CPython 3.13.18, with test packages supplied from registered test profile and imports pinned to exact worktree | No model execution; no fabricated green from earlier run |
| S1/P1 | P1/S1 exact accepted regression selection 29 passed in the historical first portfolio receipt; S1 contract and M2 session remain shared owner | Architect acceptance records and synthetic implementation receipt | No actual media/model qualification |
| M3 | Exact successor selection 37 passed; stale digest rejection and successor matching covered | Registered EG2 v2 CPython 3.13.18; independent review APPROVE, reviewer did not run tests | Model-free; no actual inference |
| M4 | Original 260-pass report retained as `CONTROLLER_REPORTED — EXACT_SELECTION_NOT_RECOVERED`; separate bounded 44- and 57-pass selections; post-correction five CLI integration tests passed | Registered Python 3.13.18, pytest 8.3.3; static feature review approved | Do not repeat unrecovered 260 suite absent invalidating change; no model/media |
| M5 P2 | Accepted synthetic MCP adapter; receipt reports integrated P2 seven-file 56 passed and assembled P2 13 unit + 3 protocol integration | Registered project Python; independent static review approved and did not rerun | No deployed MCP/runtime account evidence |
| M5 P3 | Controller reported 34 Python and 8 Swift on initial portfolio; later assembled selection 10 unit + 2 integration Python and a bounded Swift decoder probe passed; candidate-level 9 Swift tests remain Controller-reported | Xcode 6.4.2 / macOS arm64 for bounded decoder; independent review accepted | No app launch, real playback, or identity continuity |
| Combined portfolio | Initial P1/S1 29 + P2 56 + P3 Python 34 + Swift 8 reported as 127 executions; later receipts carry distinct assembled selections | Workspace verifier and redacted Gitleaks passed per receipts; verifier skipped unavailable reference-pack integrity (`SKIPPED / NOT_OBSERVED`) | Counts are executions, not necessarily unique test identities; do not sum overlapping runs |

The initial M4 CLI candidate `c7c21ed8a480592ba55103acf355fa10b9364a0f` received `NEEDS_WORK` for a preview gap and synthetic fixture gap; its accepted successor is `72c45845ee05832172012cf66033deb8a6c50dd8`. A separate reviewer concern noted that the functional CLI query can reach the controlled loader. The Architect rejected source-level loader disablement: the functional controlled-loader path was intentionally retained, while actual model construction/inference remained outside the synthetic qualification and unauthorized. This was a contract/qualification-boundary ruling, not an instruction to remove the loader. A low finding about local filesystem path exposure was addressed in the accepted CLI projection. The later accepted correction candidate `253d693…` directly projects `expected_ordinal` and `window_fingerprint` from shared-core hits. Do not reopen or repeat those reviews. The earlier single-revision portfolio `edfa890…` predates the final multi-source assembly `94ff049…`; final M5 includes accepted multi-source P2/P3 successors `4e55be7…` and `675fa0e…`, and is not merely `edfa890…` plus the CLI correction. Preserve historical review notes and superseded assemblies as evidence, not current blockers.

No accepted synthetic test set proves actual model behavior, real-content retrieval usefulness, playback identity continuity, UI reachability, provider/network operation, production readiness, Gate qualification, or Gate promotion.

## 8. Native UI integration gap and provisional N4 evidence

### What is accepted and what is not

N4 is locally accepted and frozen at `d4cc470c3e4b9d4f56d98393b1052f75ae6dad4f`, tree `02cbe87c8dbee32882dd0cb3512f84b2433af0c5`, on `codex/vip-ui-03-native-presentation`. It adds an adaptive native workspace and presentation components. Its independent review and synthetic acceptance are not an application integration grant. Architect preflight accepted a three-tree manifest for planning only; N4 remains in the UI-03 owner’s exclusive protection. The route remains held.

The provisional manifest compared common ancestor `adc769806f22d392e6102294bb94045053cd5e95` (B), R279 `de6a106…` (R), and N4 `d4cc470…` (U). Architect’s prior source inspection reported R==B for the eleven N4 paths and confirmed 11/11 B/R blob parity. Local inspection confirms U adds/changes exactly these eleven paths relative to B, with no overlap against R279’s 26 accepted paths:

| N4 path | U blob at `d4cc470…` | B/R status |
| --- | --- | --- |
| `apps/macos/VIPDesktop/Sources/AdaptiveWorkspaceViews.swift` | `f8bfd0c245230c9637fac292d87860d16e666cfd` | absent in B and R |
| `apps/macos/VIPDesktop/Sources/DiscoveryQueryPresentation.swift` | `00be1cec6eb2d5238faf72ee92250f0c791c9a87` | absent in B and R |
| `apps/macos/VIPDesktop/Sources/LibraryPageState.swift` | `c6395fb1712730f9f5768b4ee272c669100f527e` | absent in B and R |
| `apps/macos/VIPDesktop/Sources/LibraryWorkspaceViews.swift` | `2edcf0be179e39e290639d1c0632f70afd5cadbd` | B=R `01f0d542b22266cbb6fb4b5a85ae7ff7e176538e` |
| `apps/macos/VIPDesktop/Sources/ResearchFocusPresentation.swift` | `bb048464798fba80fd0ff9f18326bb8f7a133f6e` | absent in B and R |
| `apps/macos/VIPDesktop/Sources/VIPDesktopApp.swift` | `187f98ad66808585278ac72831bff8d13c9fcd04` | B=R `9d01d1a291c2f98a70c27066c1c927fd03771705` |
| `apps/macos/VIPDesktop/Sources/WorkspacePresentation.swift` | `bdddfd743567e3f2a897fa38ba01be139047b0e7` | absent in B and R |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/DiscoveryQueryPresentationTests.swift` | `d8eef7e95d431245bf58693c5f80e8925524ebbc` | absent in B and R |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/LibraryPageStateTests.swift` | `c8a6976d84de8ae753990474eb66a59f9fe706a4` | absent in B and R |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/ResearchFocusPresentationTests.swift` | `dd15916bdc8603d4451eae7009974f6f83643d99` | absent in B and R |
| `apps/macos/VIPDesktop/Tests/VIPDesktopTests/WorkspacePresentationTests.swift` | `8dafe0d0dc23645c86ebeb2bc40ccf94e5708a39` | absent in B and R |

The R-vs-U path inventory above is **VERIFIED_LOCAL**. The B/R equality and planning acceptance are **ARCHITECT_REPORTED** in the recorded preflight. N4’s destination branch remote ref was absent at the latest direct read in this assignment; therefore this handoff cannot claim current remote N4 parity. The Owner previously gave exact N4 publication authorization, but this Controller’s current task prohibits publishing another lane. Do not conflate local candidate acceptance, remote durability, application adoption, and route integration.

### Why M5 does not complete the native application journey

M5-P3 adds `PersonalLocalDiscoveryModel.swift` and `PersonalLocalDiscoveryViews.swift`, but the accepted P3 candidate does not change `VIPDesktopApp.swift` or create a verified route from the existing N4 Discover workspace. M5 acceptance explicitly leaves `R279_NATIVE_ROUTING=OWNERSHIP_HANDOFF_PENDING`. The UI-03 Controller retains protection of `VIPDesktopApp.swift`; no lease release or route handoff exists in this closeout. Thus “accepted desktop adapter” means a tested adapter source candidate, not that a user can reach it in the application.

Native integration also retains previously identified prerequisites: operation-specific envelope decoding compatibility must be resolved; aggregate startup configuration is not yet wired into the native application; the transport boundary is 65,536 bytes; and the stale-callback qualification must exercise an A→B→A request sequence. These are handoff risks to reconcile in a later authorized integration plan, not grounds to modify accepted candidates during this documentation-only task.

## 9. Proposed future convergence architecture (design only)

Prior Architect direction for a future convergence is to reuse the existing N4 Discover workspace and compose the accepted M5 adapter with the shared M2/M3 contracts, subject to a new exact integration directive and explicit UI lease release. Proposed invariants:

1. One native `DiscoveryModel` owns query admission, submitted-query identity, result state, cancellation/drain and callback lifecycle.
2. One `PythonBridge` is the desktop-to-Python boundary. No competing bridge or second retrieval/session controller.
3. One request identity binds the submitted query, pinned snapshot/generation and response. Stale or duplicate callbacks cannot overwrite a newer operation; completion, failure and unknown states follow durable M2 accounting.
4. One playback owner is responsible for the active AVPlayer/VideoPlayer presentation. Source-safe mapping uses the full accepted occurrence/revision/generation identity and exact source-native temporal provenance. Playback identity/seek continuity remains separately qualified.
5. UI presents typed DTOs and explicit capabilities. It does not regroup on partial identity, synthesize time fields, create authorization, trigger MCP BUILD, or expose an export/edit path.

This architecture is **PROPOSED / Architect-directed design constraints**, not a source lease. The previously discussed provisional five-path convergence ceiling was: `VIPDesktopApp.swift`, `PersonalLocalDiscoveryModel.swift`, `PersonalLocalDiscoveryViews.swift`, `BridgeEnvelopeTests.swift`, and `PersonalLocalDiscoveryTests.swift`. `SharedRetrievalViews.swift` or additional tests were optional and would require a scope amendment. The UI-03 ownership lease still protects the shell path; no write can start until that owner explicitly releases it and the receiving Architect authorizes a task. No route is included in the frozen N4 checkpoint.

## 10. Native threads, worktrees and ownership

Native thread registry facts were read at handoff. A thread marked `notLoaded` is inactive/not currently loaded in the app registry; it is not proof its worktree was deleted. Worktree existence is not proof a thread is still running. Completed/accepted status derives from its candidate and receipt, not the thread’s UI status.

| Thread / lane | Thread ID; worktree and branch | Handoff disposition / lease |
| --- | --- | --- |
| R279 Controller | `01a26c87-7a22-7c81-90af-86d718f7cc36`; execution worktree above, branch `codex/vip07-r279-product-completion-20261213` | This Controller; writer authority suspended; no product edits authorized |
| Initial assessment A — core/runtime | `01a26c8d-0c69-77f1-aea5-d6f50ea2f964`; `/Users/yusuf/.codex/worktrees/efdf/...`; `codex/vip07-r279-a-core-20261213` | Assessment complete/read-only at `0660a490…`; no lease |
| Initial assessment B — product access | `01a26c8d-0ec3-7b90-a5ab-577a8b093b61`; `/Users/yusuf/.codex/worktrees/1095/...`; `codex/vip07-r279-b-product-access-20261213` | Assessment complete/read-only at `0660a490…`; no lease |
| Initial assessment C — integration frontier | `01a26c8d-0ebd-72a3-b232-273924ba3dd5`; `/Users/yusuf/.codex/worktrees/cea3/...`; `codex/vip07-r279-c-integration-20261213` | Assessment complete/read-only at `0660a490…`; no lease |
| P1 persistent search | `01a26ca1-a612-7681-8262-3aa0406b5ee2`; `/Users/yusuf/.codex/worktrees/07d2/...`; `codex/vip07-r279-p1-persistent-search-20261213` | Candidate accepted/integrated; no current write |
| P1 expiry/startup review | `01a26d22-69af-7720-a218-23b301a85625`; `/Users/yusuf/.codex/worktrees/a744/...` | Review evidence preserved in receipt; terminal/inactive |
| M3 review | `01a26e59-fc7d-7b91-b8f1-032262c82672`; `/Users/yusuf/.codex/worktrees/a991/...` | Review accepted; no current review request |
| M4 feature review | `01a26e7f-0d06-7af3-97dc-156f5513b394`; `/Users/yusuf/.codex/worktrees/3291/...`; `codex/vip-r279-m4-feature-review-20261213` | Historical review; later accepted successor/correction controls |
| P2 implementation | `01a26d16-dc57-7f23-bb2f-c8af5575095c`; `/Users/yusuf/.codex/worktrees/7449/...`; `codex/vip07-r279-p2-mcp-20261213` | Accepted predecessor candidate `360d72a…`; superseded by accepted M5 successor |
| P2 focused-plan and candidate reviews | `01a26ce4-ca7c-7452-bee9-3b6f388ce7dd`, `01a26d29-5c0f-7001-af2b-ef0a212a78fa`, `01a26d28-d8cb-7620-856d-3b45341fbd66`, `01a26d28-01e8-7541-a7d6-b756e28f698f` | Historical plan/reviews; terminal/inactive; preserve their evidence |
| P3 focused plan / implementation / reviews | `01a26ce4-c3c8-7df0-b1f0-1b26e25c3cbb`, `01a26d16-ddab-7be3-a1d7-5f9213296ec9`, `01a26d29-5c27-7f81-91a1-3deaf2826bfd`, `01a26d28-d996-7df0-a6f3-e81641579dbd`, `01a26d28-05da-7eb3-9814-70c53b7e5db8` | Accepted M5 P3 work is durable; no current writer |
| P3 playback repair review | `01a26d2f-9408-74f3-9ce1-fdbf0f2f2cdd`; `/Users/yusuf/.codex/worktrees/9879/...` | Review evidence preserved; no real playback continuity qualification |
| UI N4 query-context / N4 reviews | `01a26cd4-d2d5-7100-af7a-6750e44c74f8`; `01a26ce1-9120-7f20-937f-1b63ca99a0fb`; `01a26ce1-8c60-7761-9ef5-5ac5970651b5` | UI lane evidence only; ownership remains with UI-03; do not use as a lease release |
| UI-03 Controller | `01a26c47-cd59-7b11-b203-650f3aa95f19`; `/Users/yusuf/.codex/worktrees/vip-ui-03-native-presentation/...`; `codex/vip-ui-03-native-presentation` | Registry showed idle; frozen N4 worktree clean; retains exclusive protection—no transfer requested or made |

M1/M2 were implemented under the Architect’s direct Controller-writer exception after native M1/M2 create-thread attempts failed with `invalid arguments`; root cause/platform defect were not established. The durable ledger records zero native M1/M2 worker concurrency. Do not claim those tasks were native worker execution. This handoff does not recover every historical short-lived diagnostic/reviewer thread ID; authoritative known IDs and lane status above are corroborated by the native thread registry plus the native-dispatch and acceptance ledgers. Other inactive worktrees may exist beyond this relevant R279 inventory and are not cleaned up.

The future unified Integration Controller may not assume or release the UI-03 owner’s `VIPDesktopApp.swift` lease. That release, and any remaining owner/Architect authority boundary, requires a separate explicit decision. The R279 Controller’s own product-writing authority is suspended; evidence gathering and the one documentation publication were the scope here.

## 11. Preserved generated and untracked state

The R279 execution worktree and frozen N4 worktree are clean. The old P3 implementation worktree `/Users/yusuf/.codex/worktrees/6c76/video-intelligence-pipeline` is on `codex/vip07-r279-p3-desktop-20261213` at `6e5e4c6a…`; direct status shows a large untracked `apps/macos/VIPDesktop/.build/` tree (Swift module cache, indexes, object files and build metadata). This is generated and untracked; it is intentionally preserved, not added, cleaned, or treated as product source. Other R279 lane worktrees exist for M1–M5 and review branches; their exact accepted candidates are recorded above. No additional untracked state was observed in the inspected M4 correction worktree. Do not run cleanup over these historical worktrees.

## 12. Remaining work and dependency-ordered continuation recommendation

The following is a **recommendation for future Architect adjudication**, not authorization:

1. **Confirm freeze and handoff scope.** Architect accepts or corrects this record. Keep R279 implementation held; do not activate a new Controller by implication.
2. **Resolve durability of N4.** The receiving Architect/Owner must decide whether the already frozen N4 commit should be published by its designated owner under the exact existing authorization. This Controller did not publish it. Verify remote parity at that time.
3. **Reconcile UI ownership.** Obtain an explicit release or a newly assigned exact path lease for `VIPDesktopApp.swift` from the UI-03 owner; identify the single future integration owner. Until then shell routing is blocked.
4. **Freeze adapter-facing contract and assembly plan.** Bind M1–M5 accepted commits, the P1/S1 API, DTO identities, M2 operation accounting and playback constraints to the exact future base. Resolve any contract delta before editing; do not recreate accepted M1–M5 work.
5. **Implement one bounded native composition.** If separately authorized, integrate the M5 adapter into N4 Discover with one model/bridge/admission-drain owner/playback owner. Keep changes to the approved path set and preserve N4 presentation.
6. **Verify synthetic app integration.** Run only the directed affected Swift/Python selections using the registered runtime, then inspect the built app behavior if an app launch is separately authorized. Synthetic tests are not real-media playback evidence.
7. **Separately qualify real-source usefulness/playback.** Requires source-specific rights, defined workload and proper independent release; preserve source-native PTS/timebase and assess useful-moment quality and player identity/seek continuity. This is outside the present freeze.
8. **Keep MCP qualification distinct.** Verify independent startup/tool behavior only under a separately issued task; do not make MCP search trigger BUILD/consent or claim production readiness.
9. **Leave Gate 3 and Gate promotion parked.** Any Gate rebaseline/promotion, canonical-main merge, provider/model operation or production use requires its own authority and evidence.

### Outstanding states

| Item | State at handoff |
| --- | --- |
| M1–M5 accepted synthetic core/adapters | `ACCEPTED`; do not repeat absent material invalidation |
| M4 original 260-test exact selection | `CONTROLLER_REPORTED — EXACT_SELECTION_NOT_RECOVERED`; not a current blocker and not to be repeated automatically |
| UI-03 N4 route/adoption | `PENDING`; N4 frozen and local; no R279 route and no lease release |
| R279 desktop app reachability | `BLOCKED` on explicit shell lease/route handoff and authorized integration |
| Actual-model inference on accepted M1–M5 path | `NOT_OBSERVED` / held |
| General real-media retrieval usefulness | `NOT_OBSERVED` / held pending specific authority and study |
| Real playback identity/seek continuity | `NOT_OBSERVED` |
| N4 remote publication | Last read absent; current task did not publish another lane |
| Canonical main integration | Not authorized; no changes |
| Gate promotion / production | Not authorized; no changes |
| External reference-pack integrity in recorded feature verifications | `SKIPPED / NOT_OBSERVED` where stated |

## 13. Governing records and recovery pointers

All paths below are at final R279 checkpoint `de6a106…` unless noted. Start from `docs/INDEX.md`, `PRODUCT.md`, and `docs/project/00_PROJECT_CHARTER.md`; use the current handoff and receipts, not historical chat summaries, to re-establish exact claims.

- `docs/agent-runs/2026-12-13-r279-product-completion-frontier/R279_A01_COMPLETION_FRONTIER.md` — evidence-based completion gaps, initial P1/P2/P3 plan, Gate/R278 boundaries.
- `R279_NATIVE_DISPATCH_AND_CONTROLLER_ISOLATION_LEDGER.md` — native thread creation failure, direct-writer exception, isolated paths/runtime and dispatch status.
- `R279_M1_ARCHITECT_ACCEPTANCE_RECORD.md`, `R279_M2_ARCHITECT_ACCEPTANCE_RECORD.md`, `R279_M3_ARCHITECT_ACCEPTANCE_RECORD.md`, `R279_M4_ARCHITECT_ACCEPTANCE_RECORD.md`, `R279_M5_ARCHITECT_ACCEPTANCE_RECORD.md`, `R279_S1_ARCHITECT_ACCEPTANCE_RECORD.md` — exact acceptance decisions and candidate identities.
- `R279_M2_CONTROLLED_ASSEMBLY_RECEIPT.md`, `R279_M3_CONTROLLED_ASSEMBLY_RECEIPT.md`, `R279_M4_CONTROLLED_ASSEMBLY_RECEIPT.md`, `R279_M5_CONTROLLED_ASSEMBLY_RECEIPT.md`, `R279_M4_CLI_CORRECTION_ASSEMBLY_RECEIPT.md` — signed merge ancestry, accepted blob checks, tests, runtime and limits.
- `R279_M3_ACTIVATION_AND_OWNERSHIP.md`, `R279_M5_ACTIVATION_AND_OWNERSHIP.md` — task leases and disjoint adapter ownership.
- `R279_S1_SHARED_SESSION_PLAN.md`, `R279_S1_SHARED_SESSION_IMPLEMENTATION_RECEIPT.md`, `R279_P1_EXPIRY_AND_TRANSPORT_STARTUP_RECEIPT.md` — shared session semantics, implementation and P1 qualification.
- `R279_MULTI_SOURCE_ARCHITECTURE_PREPARATION.md` and `R279_REGRESSION_EXECUTION_INSTRUCTIONS.md` — design/runtime context; use the existing registered profile and import-origin checks only for an authorized future test task.
- `docs/superpowers/specs/2026-12-13-vip-r279-multi-source-personal-local-library-design.md` and `docs/superpowers/plans/2026-12-13-vip-r279-multi-source-library-search-implementation-plan.md` — governing multi-source design and implementation sequence.
- Prior comprehensive historical handoff: commit `c0c6d6b076d775c783192d5f9603f69821323a56`, `docs/project/2026-12-12_FRESH_SESSION_HANDOFF_R275_R276.md`; useful for orientation, superseded wherever current accepted repo evidence differs.
- Historical PR #344 is a preserved investigation and closed root-cause campaign; PR #345 is a proposal and is not canonical policy unless repository evidence establishes adoption. Neither is reopened here.

## 14. Six-cycle refinement and completion check

1. **Evidence and intent.** The objective is a durable transfer of the current technical state, not another product iteration. Re-verified the R279 local/remote ref, tree, clean state, canonical main and N4 local identity before drafting; sourced candidate, test, review and contract claims from committed receipts.
2. **Alternatives.** Kept immutable accepted candidate identities and separately named assemblies rather than collapsing all evidence into a “green” milestone. Used the final 26-path ownership inventory. Did not re-run accepted tests, reopen M4 findings, create an N4 adoption candidate, inspect real media, or infer runtime behavior from source.
3. **Assumptions, invariants and authority.** Marked verified facts separately from Controller/Reviewer reports, accepted decisions and missing observations. Preserved source immutability, authorization separation, durable budget accounting, PTS/timebase integrity, parked Gate 3, global freeze, UI lease and no canonical-main authority.
4. **Dependencies, ownership, interfaces and checks.** Traced M1 snapshot → M2 session/accounting → M3 executor → M4 CLI and M5 P2/P3 adapters. Identified M5-to-N4 route as an ownership/integration dependency, not an adapter defect. Kept the UI-03 paths and R279 accepted product paths distinct.
5. **Adversarial failure and recovery.** Explicitly retained the M4 `NEEDS_WORK` history and accepted successor, unrecovered M4 test identity, native dispatch `invalid arguments` with root cause not established, unverified N4 remote ref, missing route, preserved `.build` artifacts, unknown real utility and playback continuity, and skipped reference-pack checks. Avoided converting absence of evidence to a defect or PASS.
6. **Integration and stop conditions.** Continuation is ordered by authority and dependencies, with each future step marked recommendation only. The current Controller’s product authority is suspended. No code, route, ownership transfer, main mutation, app/model/media action or PR is included in this handoff. The handoff is complete only when all inventory placeholders have been replaced by exact object IDs and the sole-file documentation commit is signed, safety-checked and remotely verified.

## 15. Handoff publication record

The published document’s own commit identity is supplied in the Architect delivery message and pinned URL, avoiding a self-referential commit hash inside the file. The exact pinned commit is the authority for signature and remote parity evidence:

- Documentation branch: `docs/vip-unified-handoff-r279-20261213`
- Base: `de6a106b973b222d9911b9036b748c42c5fd8a98`
- Commit / tree: reported with the pinned URL in the Architect delivery message
- New committed path count: exactly one (`docs/project/handoffs/2026-12-13-unified-integration/R279_CONTROLLER_HANDOFF.md`)
- Commit signature: verified result reported with delivery
- Publication: normal non-force push; remote SHA parity reported with delivery
- Pinned document URL: supplied with delivery
- Architect adjudication: `PENDING`
