# VIP-RUL-129 — Discovery-first decision packet

**Status:** `PLAN_COMPLETE / IMPLEMENTATION_NOT_AUTHORIZED`
**Prepared:** 2026-12-16
**Evidence baseline:** certified product `c3442fee04ad0f80fae7c28f6d5e4fa3a4e140cf` / tree `5335c84ddc9d327cf12fe56ec29ebcf2efb9789e`; additive records are on its authorized recovery lineage.
**Current published engineering head at preparation:** `39ccbdec58aafdfc2e533b698e3494dc1018dd91` (remote verified after acceptance reconciliation).
**Product acceptance:** `NOT_GRANTED`. **Native operational qualification:** `NOT_ESTABLISHED`. **Real-media retrieval utility:** `NOT_ESTABLISHED`. **Gate promotion:** `NOT_GRANTED`.

## 1. Authority and reconciliation

RUL-127 code integration and RUL-128B custody transfer are accepted by the Principal Architect, per the RUL-129 authority message. A signed additive acceptance record was committed and fast-forward published as `39ccbdec58aafdfc2e533b698e3494dc1018dd91` (tree `9b22a4831f4e996a736e3fa456a7f17173c0bd9f`). Direct remote readback observed engineering branch `codex/vip-ui-04-native-visual-media-20261215` at the same commit; canonical `main` remains `8b726fdb38835b808deddf6a654b22575abb3889`.

All six product blobs at certified product SHA were compared against the accepted backend/native candidate blobs and remain identical. The original RUL-127 receipt was left unchanged. The predecessor worktree remains on its original local branch and HEAD, and all nine reported local records retain their previously captured SHA-256 identities. The earlier workspace verifier scope exceptions remain: it requires `main` and the sparse checkout lacks external reference sources. Development source-authorization enforcement remains `DISABLED_BY_OWNER`.

Durable acceptance reconciliation: `.orchestration/goals/VIP-UI04-D6-20261215/RUL129-ARCHITECT-ACCEPTANCE-RECONCILIATION-20261216.json`.

## 2. Track A — AI-first retrieval utility pilot

### Decision

Prepare a new, paired, human-judged multi-video study of whether semantic search finds useful moments better than a transparent metadata-only baseline. This is retrieval-utility evidence for a bounded sample, not Gate 0 certification, Gate 1 promotion, archive-scale performance, or product acceptance.

The current Owner-approved AI-first design says broad setting and descriptive visual cues from prior EmbeddingGemma 2 work are promising but exact movement discrimination and expert accuracy are unestablished (`docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md`, §§2,4,6). The EmbeddingGemma research pack names EmbeddingGemma 2 as the preferred local retrieval candidate and MediaPipe as complementary geometric evidence, while explicitly withholding media/model execution authority (`docs/research/embeddinggemma2-cookbook-2026-12-01/README.md`, §§1,3). Do not revive SigLIP 2 migration/comparison, the former Reels objective, the one-recording RQ study, or an old Gate 0/1 run as a substitute for this question. Existing Gate contracts and evidence remain unchanged.

### Proposed candidate profile — not yet executable

Use the existing **EmbeddingGemma 2 text-to-image retrieval path** (`google/embeddinggemma-2`) with the existing Sentence Transformers / PyTorch local MPS runtime approach and the pinned spike source lineage `78a34995af8521955924200ae314b7d474107b02`; use the existing MediaPipe sampling/pose path only as documented supporting evidence, not as a ballet classifier. Candidate unit is a sampled visual window. Report this honestly as text-to-sampled-visual retrieval; do not claim continuous motion understanding.

This is the best-supported reuse candidate under current product direction, but **the exact immutable checkpoint/processor artifact revision and installed runtime versions are `NOT_OBSERVED`** in the inspected canonical records. The source repository commit does not pin those binary identities. Before any scored execution, a separately authorized preflight must freeze and verify checkpoint digest/revision, processor/tokenizer and code identity, package/runtime lock, device/backend, frame sampling/preprocessing, profile/config digest, and license. No hash or package version is invented here. LiteRT is not selected: the cookbook notes that its RAG sample does not establish video encoding or same-space compatibility (`CAPABILITY_REPORT.md`, §3.8).

### Proposed study protocol

- **Corpus:** 5–10 Owner-selected, rights-cleared videos chosen for varied scene/context/action and known discovery difficulty. Each source needs an attributable admission record covering identity/revision, owner and permitted local analysis; rights to read/process the source, extract temporary frames, create/retain embeddings/indexes, show candidate evidence to named human judges, and retain/delete judgments; scope, expiry, approved operators, revocation, and deletion procedure. Do not infer rights from public availability or duplicate/match status. If fewer than five pass admission, record `INCONCLUSIVE` and stop.
- **Baseline:** deterministic metadata-only search over a frozen allowlist of existing title/filename, supplied description/tags, and admitted catalog fields. Freeze normalization, matching, ranking/tie-breaking and Top-K. Do not add generated descriptions or other model-derived metadata.
- **Candidate:** frozen natural-language queries searched over the one candidate EG2 profile above. Pair both arms on identical videos, candidate units and queries. Do not re-index or add a second model. Freeze frame/window sampling and all retrieval settings before rankings are inspected.
- **Queries:** prepare 24–30 English queries before execution, stratified across metadata-obvious requests, semantic paraphrase, visual appearance/context/action, ambiguous/underspecified, and deliberate no-match cases. Include cross-video requests and 2–3 queries per source where feasible. Freeze query text, intent, expected evidence and no-match status. Do not write queries from model output.
- **Judgment:** at least two independent judges; blind arm and randomized candidate order. Label each result `USEFUL`, `PARTLY_USEFUL`, `NOT_USEFUL`, or `CANNOT_JUDGE`; judge a no-match query for false positives. Preserve independent labels and adjudicate disagreements without replacing the originals. A model score or AI-generated description is not human gold.
- **Metrics:** pre-register K=5 and K=10. Report per-query and per-arm useful-result rate at K, query coverage (at least one useful candidate), admitted-video coverage, no-match false-positive rate, judge agreement/adjudication, and paired candidate-minus-baseline differences. Publish counts and intervals as descriptive uncertainty; do not claim population significance from 5–10 videos. Failure labels: missed target, wrong video, related but wrong event, weak rank, poor temporal localization, metadata baseline advantage, ambiguous query, insufficient evidence, and no-match false positive.
- **Provenance/time:** source occurrence/revision/hash, query ID, arm/profile/configuration, run/attempt, candidate/window ID, and derived artifact identity accompany every judged result. Preserve source stream index, integer source PTS and rational timebase (frame identity only when actually known). A semantic timestamp stays an estimate. Never derive frame claims from nominal FPS.
- **Resources/privacy:** before execution, Owner sets video count/duration/bytes, runtime, scratch/index disk, compute and retention limits. Keep private source paths, frames, vectors, source hashes, query text and source-bound labels out of public Git. Require offline/egress-denied controls and reproducible tool/config receipts. Abort on missing/revoked rights, integrity/identity mismatch, unexpected egress, budget breach, lost PTS/provenance, unauthorized data exposure, or inability to dispose of derivatives. Preserve an abort receipt; do not widen authority.
- **Proposed decision threshold (Owner decision needed):** consider a bounded positive result only if the semantic arm improves useful-result rate at K=5 by at least 10 percentage points and query coverage by at least 10 points, gains occur across multiple sources/strata, and no-match false positives do not materially rise. Treat near-zero/source-specific gain as no demonstrated improvement, material regressions as fail, and inadequate corpus/judgments/provenance as inconclusive. These are proposal thresholds, not established Gate requirements.

### Prior work reconciliation and approvals

The existing Gate 0 contract already freezes diagnostic questions, a transparent metadata floor, queries/gold, native timing and evaluation artifacts; changing arm/model/purpose creates a distinct experiment and must not be relabeled as the old run (`docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`). Gate 1 remains the separate representation/capability question defined in `docs/project/00_PROJECT_CHARTER.md`; historical studies are evidence inputs, not an implicit comparative rerun grant. The old approved RQ study is one recording, existing SigLIP2 and at most 32 local text-query operations (`docs/agent-runs/vip-retrieval-quality-01/APPROVED_DESIGN.md`); it is materially different and must not be repeated or substituted for this multi-video EG2 pilot.

Before execution, Owner must separately authorize exact sources and rights, local media/frame processing, the exact EG2 artifact/runtime and inference, any required acquisition/installation, queries and human judging, offline boundary, compute/resource ceiling, and retention/deletion. RUL-129 itself authorizes design only.

**Confidence:** high on strategic and authority boundaries; moderate on pilot design and provisional thresholds; exact artifact/runtime availability is `NOT_OBSERVED`.

## 3. Track B — Native application isolation feasibility

### Decision

**T10-B1 remains HELD.** Static evidence does not establish a defensible isolation boundary for the native app plus inherited Python Bridge. No app, Bridge, protected media or test environment was launched or accessed in RUL-129.

The RUL-122 design closure record (`.orchestration/goals/VIP-UI04-D6-20261215/RUL122-IMPLEMENTATION-QUALIFICATION-PACKET.md`, §§3–5) records `ISOLATION_NOT_ESTABLISHED`: inspected app signing was ad hoc, lacking `com.apple.security.app-sandbox`; the plist had no sandbox declaration; configured paths were arguments, not OS policy. `BridgeTransport.swift` uses Foundation `Process`; `VIPDesktopApp.swift` constructs a narrowed child environment but selected `PATH`/`TMPDIR`/locale/offline variables are not filesystem or network containment. App preferences use `UserDefaults.standard`; current records do not establish disposable app/system state. No host-level network denial was evidenced. The accepted receipt also records historical Contacts/CoreData connection attempts without proof VIP read or changed Contacts, and seven physical Bridge-process Swift tests skipped; these are not positive isolation evidence.

RUL-059/RUL-060 remain unresolved historical incidents; do not infer either harm or absence of side effects. The historical T4 qualification/lease records remain preserved and do not establish T10 isolation. The exact earlier failing T4 attempt inputs/root causes remain `NOT_OBSERVED` in RUL-122; do not replay. The stale T4 lease was administratively reconciled as not effective during RUL-128B, but the technical qualification and incident questions were not resolved.

### Minimal future inert qualification protocol

Only after separate Owner release and an already-provisioned, authorized isolated macOS test environment exists:

1. Freeze app build/source/toolchain/signing identity, effective entitlements, Bridge executable/arguments/environment and permitted synthetic roots. **Abort** on identity mismatch or unresolved prerequisite.
2. Verify the signed candidate actually has the released App Sandbox profile. Launch only under the released inert protocol; record parent/child identity and effective child boundary. **Fail** on escape/undeclared authority; **abort** if inheritance cannot be evidenced.
3. Exercise only predeclared harmless synthetic file read/write and denied-access cases. Verify network denial with an enforced boundary, not offline environment variables alone. **Fail** on unexpected access; **abort** if private/user data or host/security changes would be needed.
4. Use only a disposable test resource/bookmark and disposable app state. Verify scope, access, revocation and cleanup without touching unknown/user state. **Fail** on lingering or overbroad access; **abort** if safe cleanup cannot be proved.
5. Preserve per-check commands, outcomes and logs; untested dimensions remain `NOT_OBSERVED`. A pass covers only that exact candidate and tested boundary. It does not qualify production, real media, Gate or product acceptance.

No user/VM provisioning, security changes, weaker `/tmp`/`HOME` probes, app/Bridge launch, or RUL-059/RUL-060 replay is authorized. Exact unresolved incident contents were not independently audited in these planning lanes; their current unresolved disposition is inherited from RUL-122 custody evidence.

**Confidence:** high that current authorization and available evidence keep T10-B1 held; medium on static blocker summary from RUL-122; detailed historic incident resolution remains unobserved.

## 4. Track C — Daily workflow capability gaps

The statuses below describe code/component evidence, not current production usability. None is `OPERATIONALLY_VERIFIED`; real retrieval usefulness and product acceptance remain unestablished.

| User capability | Status | Evidence and limit |
|---|---|---|
| Discover/browse indexed videos | `COMPONENT_VERIFIED` | `src/vip_fvs/bridge.py`, `src/vip_fvs/media_catalog_projection.py`, and native `LibraryPageState.swift` / `LibraryWorkspaceViews.swift`; regression evidence in `tests/vip_fvs/unit/test_media_catalog_projection.py`, `tests/vip_fvs/integration/test_media_daily_use_bridge.py`, and `BridgeEnvelopeTests.swift`/`LibraryPageStateTests.swift`. The accepted combined run passed 26 Python and 195 Swift tests. This is metadata-only synthetic/component evidence; catalog reports `CURRENT_MANIFEST` and `archive_coverage_state=NOT_OBSERVED`, not full archive coverage. |
| Natural-language search | `COMPONENT_VERIFIED` | Search/MCP adapters exist in `src/vip_fvs/mcp_tools.py` and `mcp_server.py`; desktop/shared paths include `VIPDesktopApp.swift`, `DiscoveryQueryPresentation.swift`, and `PersonalLocalDiscoveryTests.swift`. Existing unit/integration tests include `test_mcp_tools.py`, `test_mcp_server.py`, `test_mcp_shared_parity.py`, and shared-retrieval tests. This verifies code contracts, not human usefulness or current mounted operation. |
| Retrieve relevant videos/candidate moments | `COMPONENT_VERIFIED` | `src/vip_fvs/video_retrieval.py`, `hybrid_product_serving.py`, `video_serving.py`, and retrieval adapters plus `test_video_retrieval_persistence.py`, `test_hybrid_retrieval.py`, and video-reference tests. Synthetic/component contracts exist; older local retrieval reports are bounded/historical. No current human-judged multi-video relevance evidence establishes utility. |
| Inspect candidate evidence and provenance | `COMPONENT_VERIFIED` | Native `MediaPresentationContracts.swift` and backend `src/vip_fvs/media_presentation.py` preserve identity, source scope and source-native PTS/timebase; `MediaPresentationContractsTests.swift`, `MediaWorkspaceIntegrationTests.swift`, and Bridge contract tests exercise these boundaries. App usability and real source evidence are not operationally established. |
| Filter results and navigate large catalogs | `COMPONENT_VERIFIED` | Accepted RUL-127 server catalog filter-before-pagination and native server-result acceptance are covered by `test_media_catalog_projection.py`, `test_media_daily_use_bridge.py`, and Bridge tests for Unicode, offset reset, stale responses and failed filters. Test data is synthetic; large-catalog latency/scale is `NOT_OBSERVED`. |
| Preview eligible moments where authorized | `PARTIAL` | Playback/preview/media-presentation contracts and UI components exist (`media_presentation.py`, Bridge `media_manifest`/`media_image`, native `MediaPresentationContracts.swift`, workspace views); synthetic tests cover manifest/image admissions and source timing. Real-media authorization, mounted app behavior, playback and operational qualification are not established. |
| Independent MCP interface | `PARTIAL` | Stdio MCP server and tools exist (`src/vip_fvs/mcp_server.py`, `mcp_tools.py`) with `test_mcp_server.py`, `test_mcp_tools.py`, parity and personal-local MCP tests and historical MCP receipts in `docs/agent-runs/2026-12-06-wp-nt3-*`. The December 13 R279 M4 receipt still states shared-core final acceptance pending Architect and M5 MCP/desktop adapters held. Historical traces are not current operational verification. |

Evidence anchors include `docs/agent-runs/2026-12-14-vip-d01-integrated-qualification/RECEIPT.md` (focused synthetic component qualification), RUL-127 combined test receipt, and `docs/agent-runs/2026-12-13-r279-product-completion-frontier/R279_M4_CONTROLLED_ASSEMBLY_RECEIPT.md`. Older December 6 handoffs that say MCP had not started are superseded by later MCP receipts; the later receipts still do not grant operational qualification.

**User-value conclusion:** catalog and query contracts are already materially implemented and component-tested. The largest evidence gap is whether semantic retrieval returns moments people actually find useful. The next product choice should be driven by the paired human-judged pilot rather than by another infrastructure cycle or an unmeasured ranking tweak.

## 5. Recommended next bounded execution wave (not authorized here)

**Recommendation:** after separate Owner authorization, run the bounded EG2 retrieval-utility pilot in §2. Do not start an unrelated feature implementation before its result identifies a concrete retrieval gap. If evidence shows a product defect, open a separate narrowly scoped shared-core implementation packet; if it shows no lift, preserve results and reconsider the representation/query path rather than ship speculative code.

### Dependency graph and boundaries

| Task | Boundary / owner | Dependency | Verification / user value |
|---|---|---|---|
| P0 — Rights and source admission | Owner selects 5–10 sources and approves per-source rights, access, derived artifacts, judges, retention and deletion; no repository source edit | First | Admission ledger validates every source; no unapproved media enters. |
| P1 — Exact profile/runtime freeze | Orchestrator prepares identity record for `google/embeddinggemma-2` + Sentence Transformers/PyTorch local MPS and existing sampler; exact weights, processor and package/runtime versions must be verified before authorization; no model action during prep | P0 in parallel with P2, then gate | Reproducibility and correct candidate selection; fail closed on any unpinned/unavailable artifact. |
| P2 — Query/rubric/baseline freeze | Human study owner writes 24–30 queries, baseline fields, rubric, randomization, K and pre-registered thresholds; raw source-bound mapping stays private | Independent of P1; both before P3 | Prevents query leakage and makes semantic-vs-metadata benefit interpretable. |
| P3 — Paired index/query run | One serialized, exclusive media/index writer under exact Owner grant; immutable sources, one model profile, no providers, offline controls | P0+P1+P2 | Same corpus/query/windows for both arms; complete provenance, resource and abort receipts. |
| P4 — Blind human judgments and analysis | Independent judges own separate private labels; analyst recomputes metrics from frozen result IDs; no access to arm labels until judgments freeze | P3 results; labels can be collected blind immediately after each query batch | Human Top-K utility and failure categories; source-specific evidence, not broad generalization. |
| P5 — Product decision | Orchestrator consolidates outcomes; independent reviewer read-only | P4 complete | Select one measured product change or record no-change/inconclusive; no Gate/product acceptance implied. |

Candidate existing code to inspect/reuse if P5 demonstrates a gap: `src/vip_fvs/personal_local_search.py`, `video_retrieval.py`, `hybrid_product_serving.py`, `mcp_tools.py`, and existing retrieval/MCP tests. **No exact source write-path ownership is released or justified now**; do not edit these paths merely to occupy the wave. Gate evaluator reuse may start with `src/gate0/evaluation.py` if its frozen semantics fit, otherwise propose a separate adapter with synthetic tests and request design adjudication before implementation. Query texts, private video paths, labels, embeddings and source-bound hashes stay outside Git.

Safe parallel work after Owner release: P1 static artifact/runtime identity reconciliation and P2 query/rubric freeze; after results, independent blinded judges may label separate result batches in parallel. Index generation remains single-writer. Track B is a separate lane and not a prerequisite for a headless local retrieval pilot; T10-B1 must not be smuggled into it.

### Explicit Owner authorization required

- Source list, rights and permission to read/process media and create/retain frames/index/embeddings.
- Exact model/checkpoint/processor acquisition and local inference; any package/model install or download requires its own scope.
- Query set, human judges, result disclosure to those judges, retention/deletion period and resource budget.
- Any real preview/playback: source-specific rights and operational release.
- Any mounted native app/Bridge isolation test: separate bounded release plus already-provisioned defensible isolated macOS environment; no VM/user/security configuration changes are included.
- Any product code modification after study: a separate exact implementation packet with source paths, dependencies and verification authority.

## 6. Six-cycle challenge and remaining blockers

1. **Value:** retrieval usefulness directly tests the user’s main discovery job; do not substitute pipeline throughput or successful inference.
2. **Evidence:** distinguish synthetic component tests, historical local runs, independent human judgments, and operational qualification. No one class upgrades another.
3. **Bias:** freeze semantic queries and metadata fields before results; blind and randomize judgment; include no-match queries and report every denominator.
4. **Time/provenance:** source-native stream/PTS/timebase and artifact lineage are mandatory; model time estimates do not become exact timestamps.
5. **Authority/privacy:** exact model and media rights, egress, judge access, retention and abort bounds are separate Owner decisions. Current RUL-129 forbids actual execution.
6. **Delivery:** run only the smallest paired pilot; publish no private artifacts; implement only a measured gap; no product acceptance, Gate promotion or broad archive claim.

**Remaining blockers / NOT_OBSERVED:** exact EG2 artifact/processor/runtime pin; named source rights and source list; current media availability; human labels; real retrieval gain; actual large-catalog performance; mounted native app/Bridge containment; T10-B1; resolution of RUL-059/RUL-060/T4 technical questions; current independently exercised MCP operation; independent global handoff reconciliation on canonical `main` (not authorized in RUL-129).

**Planning-agent provenance:** Track A `01a27cd9-3c93-76e1-b88a-288928464384`; Track B `01a27cd9-42cd-72f2-badc-d93fcb65f02b`; Track C `01a27cd9-3fb8-7c11-bc9e-6d71a5742f17`. All requested outputs were read-only planning; none accessed media/models, launched app/Bridge, or modified files.

**Execution-boundary note:** Track C’s native session reported issuing `git fetch --prune origin` from the primary checkout `/Users/yusuf/Repos/video-intelligence-pipeline`, outside the RUL-129 authorized recovery worktree. This can update/prune only that checkout’s remote-tracking refs; no product files or remote branches were written by that command. Its local tracking-ref delta was not verified in this planning packet and should remain `NOT_OBSERVED`; no corrective ref manipulation was attempted. Future work must stay in the authorized recovery worktree.
