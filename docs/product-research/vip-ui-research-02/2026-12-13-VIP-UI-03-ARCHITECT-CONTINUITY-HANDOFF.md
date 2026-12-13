# VIP — Principal Architect continuity handoff
## VIP-UI-03 / after EX-016 / before A+B acceptance and controlled assembly

**Snapshot date:** 2026-12-13, Europe/Istanbul (around 04:22; user conversation cutover).  
**Repository:** [Centaurioun/video-intelligence-pipeline](https://github.com/Centaurioun/video-intelligence-pipeline) (private repository, verified through the connected GitHub account).  
**Document role:** self-contained continuation packet for a fresh ChatGPT Principal Architect. It is NOT a new product design, implementation plan, global controller replacement, source publication, Gate promotion or operational grant.  
**Publication surface:** existing open draft [PR #346](https://github.com/Centaurioun/video-intelligence-pipeline/pull/346), branch `design/vip-ui-02-visual-exploration-plan`; document-only addition after `bc09baabdd7830d6959271d4ad3da4780a9cf58c`. Historical plans and decisions stay intact. Main and all engineering/prototype/candidate branches remain outside this write scope. Use the commit-pinned link of this document returned after publication.  
**Immediate state:** N3-R source artifact ACCEPTED at EX-016; A and B local candidates reported complete and separately under review, exact candidate artifacts/dispositions pending. N3 branch preserved, local assembly NOT AUTHORIZED yet. Parallel execution remains authorized within existing task scopes. R279-P1 new final review receipt is published and ready for adjudication, not an accepted shared consumer contract.  
**Instruction to successor:** Continue this project, not a restart. Read this entire document and the governing records, reconcile fresh refs and local reports, then act at the first unresolved frontier. Do not restart research, Figma, prototype import, pagination, N2, N3 or accepted N3-R to recreate familiarity.

---

## 0. Read-first: authority, resumption and the first action

### 0.1 Authority and evidence vocabulary

Explicit current Owner authorization > frozen architecture decisions/current governing repository specifications and verified facts > approved design > implementation plan > task packet > controller ruling > child choice. Uploaded project files and conversational recollection are orientation only. A later receipt may supersede a prospective instruction without erasing historical evidence. No lower layer may widen higher-level authorization. Ordinary delegated decisions are not new Owner authorization for protected actions.

Use separate statuses:
- **VERIFIED_REMOTE:** direct GitHub observation at exact ref/SHA, or exact published blob/commit/diff inspection.
- **VERIFIED_ARTIFACT:** actual transferred patch bytes reconstructed against pinned GitHub source; not proof of the local commit object's existence, runtime test execution or real usability.
- **EXECUTOR_REPORTED:** local Git identity, worktree, toolchain, test execution, native thread/model/ownership acknowledgement or review reported by executor. Do not silently relabel as independently observed.
- **ACCEPTED:** explicit scoped Architect disposition. Acceptance does not mean integrated, published, operationally qualified or promoted.
- **PENDING / HELD / BLOCKED / NOT_OBSERVED:** preserve the exact missing prerequisite. Unknown is not negative evidence.
- **PROPOSED / EDITORIAL_INFERENCE:** a decision hypothesis or inference, not a measured fact.

Canonical assertion-level evidence classes remain MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE. NOT_OBSERVED is an availability/state marker, NOT an evidence class. The administrative labels above are not replacements for these evidence classes.

### 0.2 Bootstrap in a fresh ChatGPT

1. Read this document fully at its immutable publication commit. Read live [AGENTS.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/AGENTS.md), [docs/INDEX.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/INDEX.md), and the current canonical main copies of:
   - [00_PROJECT_CHARTER.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/00_PROJECT_CHARTER.md)
   - [01_CURRENT_STATE_AND_HANDOFF.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/01_CURRENT_STATE_AND_HANDOFF.md)
   - [02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md)
   - [STATE_MAINTENANCE_PROTOCOL.md](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/project/STATE_MAINTENANCE_PROTOCOL.md)
2. Read controlling [2026-12-01 AI-first MCP retrieval design](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md), [R164 completion-first design](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8b726fdb38835b808deddf6a654b22575abb3889/docs/superpowers/specs/2026-12-08-vip-post-integration-completion-design.md), and [N4 parallel plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/bc09baabdd7830d6959271d4ad3da4780a9cf58c/docs/product-research/vip-ui-research-02/N4-PARALLEL-PREPARATION-PLAN.md); read PR #346 description, especially EX-009, EX-011, EX-013–EX-016. The links above pin the cutover baseline; retrieve actual live main equivalents if newer.
3. Check live GitHub refs, PR states and R279 receipts. Verify local-only candidates through the existing UI Lead and exact bounded artifacts. Do not assume remote availability of their SHAs. Reconcile new evidence without rewriting history.
4. Recover the **same existing Codex UI Lead Controller**. Do not start a competing UI coordinator, recreate its worktree, recreate A/B/R, or make the Owner relay every message. The original ChatGPT conversation reached length limit; the new conversation has a different URL. If the running Codex In-App Browser is still bound to the old conversation, the Owner may need to give the new URL once or use supported tool-permitted retargeting. A new ChatGPT cannot itself inspect local Codex threads/worktrees unless a supported authorized tool is available. Do not claim background monitoring or cross-thread actions that were not performed.
5. Continue from the next incoming A or B result. Ask for ONLY missing candidate evidence (exact base/head/tree, two-path delta, hash/bytes, resulting SHA-256s, actual RED/GREEN and independent review). Review each as soon as it is ready; do not wait for the other. R accepted; N3 evidence transfer resolved. If both accepted, release a bounded assembly plan on the existing UI branch after live preflight. Do not implement a new backend or prematurely claim R279 P1/P3 is accepted.

If asked for a status before another Codex report arrives, state exact last-known status and limitations. If a candidate has advanced, inspect its actual ancestry, path/delta and review, not just a message. No new broad research/plan campaign just because the chat changed.

---

## 1. Product mission, scope and completion definition

The Owner wants a fast, efficient, local-first video archive discovery product for a large personal performing-arts archive (ballet, dance, music, related footage; approximately 400 hours is a target, NOT measured indexed coverage). The practical job is finding useful videos and moments from natural-language intent (e.g., children performing a dance movement), browsing them visually, inspecting their context, and retrieving the original when safely available. External AI clients such as Codex and Claude should use the same local intelligence through independently runnable MCP, with direct local search remaining useful without an AI account or network. Image/video reference and other modalities are possible future evidence-driven extensions, not current mandatory additions.

Current finish line (Owner decision Dec 1; completion-first Dec 8): useful source-attributed discovery, reliable reusable quality-first indexing, practical visual library/search/inspection, independent MCP and shared core, guarded original viewing and durable selections. A disconnected original drive should not erase the catalog or pre-admitted cache. AI unavailability is not an empty catalog. Keep internal technical knobs, model generations, attestation configuration and diagnostic plumbing out of everyday UX; reveal meaningful independent statuses and contextual evidence, with advanced diagnostics/settings separate. Low unnecessary CPU/RAM/IO, responsive browsing, modular/reversible presentation, no duplicated engines. Quality of useful results can justify longer initial indexing; not maximum computation by default.

Long-term historical architecture is inventory/provenance -> semantic useful-moment retrieval -> source-native refinement -> measured PTS/frame interval -> human editorial decision -> versioned edit plan -> render/export -> technical/editorial QC. The November Reels/automatic cutting goal is superseded as current product scope, not deleted. Editing/clipping/montage, timelines/NLE, render/export and output QC are **DEFERRED/PRESERVED**. Do not revive as finish-line requirements without explicit Owner authorization.

Gate state from current canonical handoff: Gate 0 diagnostic retrieval, Gate 1 representation/capability benchmark and Gate 2 reliability/scale each M3_SYNTHETIC_READY; Gate 3 editing/QC M1_CONTRACTED, PARKED. Real usefulness and product acceptance are NOT established. Gates are evidence-dependent hard promotion boundaries, not a requirement that all reversible preparatory tasks run serially. Current maturity names: M0_NOT_STARTED, M1_CONTRACTED, M2_SCAFFOLDED, M3_SYNTHETIC_READY, M4_OUTCOME_GATED_READY, M5_GATE_EVIDENCE_COMPLETE. Never infer gate change from UI tests or Personal Local planning.

**Technical invariants:** source media immutable by default; canonical identity not a path, UI/vector/provider ID or match group. Use verified occurrence, revision, source SHA-256/content digest and selected stream; bind derived data to generation/model/space/config/provenance as applicable. Semantic timestamps are candidate regions, never exact edit boundaries. VFR must use measured source-native PTS/timebase/frame evidence, never seconds × nominal FPS. Integer PTS plus rational timebase and correct interval convention matter. A composite preview's requested sample offsets, width, crop or appearance are not evidence of exact native frame position, source duration or aspect. No silent strengthening of evidence or action permission.

## 2. Canonical engineering and live remote reconciliation

The following refs were freshly read in this handoff turn BEFORE its docs-only commit. They are independent GitHub observations, not local checkout observations. In the new chat check again; a moving ref is not an immutable candidate.

| Remote branch | SHA at cutover | Meaning |
|---|---|---|
| main | `8b726fdb38835b808deddf6a654b22575abb3889` | merged PR #337, R192 terminal R164 docs-only handoff; not product integration |
| codex/vip07-evidence-first-discovery | `7c94502fd168e903217728c5e89d5d772d238172` | original engineering checkout anchor; NOT UI write target |
| antigravity/vip07-shared-product-retrieval-recovery-20261206 | `009da153779fd9a6d77bf08d3335d6bf8bb9457a` | earlier engineering continuation |
| codex/vip07-r193-runtime-readiness-20261209 | `adc769806f22d392e6102294bb94045053cd5e95` | R275 Personal Local design and immutable native UI comparison base |
| codex/vip07-r202-controller-continuity-20261209 | `d27c45eea4994d15765b41c7a5291bd967250f9d` | controller continuity / R211 receipt |
| codex/vip07-r279-product-completion-20261213 | `816887f1dd899f6a5eae9aaf6844fdc9c80cab6e` | NEW since EX-016: P1 final-review receipt |
| codex/vip07-r279-p1-persistent-search-20261213 | `7cfd37f8f30200046a1fc8ff2c1030e7a6584d31` | published P1 candidate awaiting final adjudication |
| design/vip-ui-02-visual-exploration-plan | `bc09baabdd7830d6959271d4ad3da4780a9cf58c` | docs checkpoint immediately before this handoff; new handoff commit advances only this branch |
| prototype/vip-ui-02-synthetic-interaction | `16f17218411b6823466ddb47c9659c857d822aa6` | preserved mock prototype PR #347 |
| codex/vip-ui-03* | no matching remote branch observed | native candidates intentionally LOCAL ONLY; no push permission |

### 2.1 Main baseline and engineering history

The canonical main handoff includes historical prospective text with older SHAs, including pre-merge #337 wording. Current direct GitHub main confirms #337 merged documentation-only. R164 bounded work CLOSED_WITH_RECORDED_BLOCKERS (R192); do not resurrect the terminated R164 Goal, repeated 923 test-execution campaign, A/B1/startup remediation, W06 retry loop or R189 real evaluation just to resume. Prior synthetic A/B1 integrated `61a1e438e5f1de9029a47daf8c15c7ecd8c17562`, trusted synthetic MCP startup substantive `0f36db6865e45da833a62c696fa94dd33306d697` and receipt-only `007c25186501ae9e0d047733686315e66c1deced`. Earlier P4/P6 portfolio tests (923 aggregate executions, not deduplicated) belong to tested candidates, not later receipt-only heads. R185 write-canary evidence and R186 strict containment BLOCKED retained; W06 OPEN/PARKED, B3 HELD. R191 real-evaluation prerequisites unresolved (runtime/tokenizer/environment identity, per-query asset/judgment/pool binding, complete eligible coverage, authority and human-gold). C pilot protocol prepared only. No real-source qualification, no production, no Gate promotion. Reference-pack check has been SKIPPED/NOT_OBSERVED when external source absent; source authorization DISABLED_BY_OWNER in reported environments is not carte blanche.

R193/R275 base is not automatically the most recent complete engineering implementation. R279 includes subsequent Personal Local/video-serving work. Earlier direct comparison at R279 A01 (38 commits ahead / 0 behind R193) verified relevant UI/bridge/library/preview/MCP blobs unchanged; do NOT infer blanket compatibility with later R279 P1/P3 or silently rebase native UI onto that branch. Coordinate exact shared interfaces and integration base when needed.

**Stale reference pitfall:** `8997de4bdc0455cecadcdbd992228cc025ccf9a5` is eight commits BEHIND `adc769806f22d392e6102294bb94045053cd5e95` (executor and Architect reconciled `git rev-list --left-right --count 8997de4...adc7698` -> 0 8). The canonical checkout's restricted fetch refspec updates only its own tracking branch; fetch alone did not refresh another tracking ref. Require fresh server-side refs, e.g. `git ls-remote --heads origin refs/heads/codex/vip07-r193-runtime-readiness-20261209`, plus exact ancestry; do not reset/rebase the R193 working tree. Main synchronization before/after repo-working turns remains non-destructive.

### 2.2 R279 completion frontier — IMPORTANT FRESH UPDATE

Read [R279 A01 completion frontier](https://github.com/Centaurioun/video-intelligence-pipeline/blob/8fbafe21ae993a32b67f118d83ff4423d5b8906b/docs/agent-runs/2026-12-13-r279-product-completion-frontier/R279_A01_COMPLETION_FRONTIER.md) and [NEW R279 P1 final review receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/816887f1dd899f6a5eae9aaf6844fdc9c80cab6e/docs/agent-runs/2026-12-13-r279-product-completion-frontier/R279_P1_FINAL_REVIEW_RECEIPT.md), blob `af954351cc6c366e2c262b9e83e00afe73a1dc5a`. Direct compare from `8fbafe21ae993a32b67f118d83ff4423d5b8906b` to `816887f1dd899f6a5eae9aaf6844fdc9c80cab6e`: one commit ahead, zero behind; exactly one receipt file added (38 lines), no product changes on that controller branch in this delta. P1 branch itself independently observed at `7cfd37f8f30200046a1fc8ff2c1030e7a6584d31`.

The receipt states **READY_FOR_R279_P1_FINAL_ADJUDICATION**, not accepted final:
- Previous corrected checkpoint `7001a296f9b3a49613e1bc2a06191b4744eeff77` addressed F01–F03, 84 focused offline tests reported.
- Successor `7cfd37f8f30200046a1fc8ff2c1030e7a6584d31`, reported tree `e03bbbea116316f1af35bab001ff322b3bb5a70b`, exact seven-path P1 scope, 86 focused offline tests reported in registered CPython 3.13, model-free bootstrap READY_MODEL_FREE, no inference/model loading. Independent targeted reviewer APPROVE reported; verifier passed with reference-pack check skipped, redacted Gitleaks one-commit-range clean, not a whole-repository audit.
- F04 provenance distinct owner references bound by authorization digest; F05 incompatible p13-v1 rejected before loader constructor; F06 expiry tied to successful finished_at, scoped sampled temp storage, final resource/deadline recheck. Sampled resource observations are not continuous.
- P2 and P3 product-source work remain blocked on **P1 final acceptance AND shared session contract acceptance**. Do not treat the published receipt or independent local review as that adjudication. No cross-controller acceptance on behalf of separate Lead by default. Track a concrete accepted immutable consumer contract when available.

P1 is index-once/query-many over existing integrity-checked Personal Local generation, no unnecessary rebuild/re-encoding. P2 independent read-only MCP consumes P1; no implicit BUILD/consent. P3 native GUI/bridge consumes P1 and accepted shared session/identity/availability/playback contract; P2 and P3 may proceed in parallel once dependencies and ownership clear. P4 separately authorized representative real retrieval usefulness and native-player qualification. R275 is a CLI-first design, not an operational GUI grant; Strict and Personal Local authority distinct. No production/real/archive/provider actions inferred.

UI and R279 must converge on **one** native interface, one shared underlying retrieval/evidence core. P3 must reuse Adaptive Workspace, not build another Swift application or duplicate DiscoveryModel/PythonBridge/player. The UI Lead owns presentation; shared backend/session/bridge contract changes require explicit assigned writer, exact accepted interfaces, stale-base checks and assembly decision. Existing R279 Chain B is a read-only assessment; A01 records UI's sole five-path ownership. EX-009 continues that unchanged lease subject to fresh local conflict scan (not a new cross-thread acknowledgement at every milestone). New scope/owner/contract changes require reconciliation. Fresh N3-specific Lead acknowledgement NOT_OBSERVED; prior receipt plus explicit Architect ruling was sufficient for N3 presentation writes, not a shared-contract grant.

---

## 3. Completed product research and design (do NOT repeat)

User objected that the original ~1,200-line technical operator UI exposed pipeline internals rather than user jobs. Research was separated into independent outside-in product/source investigation and inside-out user requirements, then cross-reconciled. User chose modular **Adaptive Workspace**, one app with selectable layouts instead of four separate apps. The user delegated ordinary design/implementation choices and prefers the Architect to do what it can, use Codex for local execution, and only request Owner intervention when genuinely necessary. No framework was assumed by original research.

### 3.1 Preserved draft research and related PRs (fresh GitHub check: all open/draft/unmerged)

| PR | Scope | Exact head | Important contribution |
|---|---|---|---|
| [#339](https://github.com/Centaurioun/video-intelligence-pipeline/pull/339) | 01B Inside-Out | `359c91a178c703427bbfc48ddd53f2930e4c8eff` | frozen 45 requirements + R46 completion-first refinement, 8 cumulative passes, 5 docs; current UI technical, nine acceptance criteria, user journeys |
| [#340](https://github.com/Centaurioun/video-intelligence-pipeline/pull/340) | 01A Outside-In | `17e15b604ea5c3094ea107fd03106b1afa6fb704` | 7 docs; external findings frozen at 76c55a2bb837fd68b74ccb03a858104d17aa764d before VIP reconciliation; 22 pinned source/doc references, 16 visual refs, 8 passes |
| [#341](https://github.com/Centaurioun/video-intelligence-pipeline/pull/341) | 01C synthesis | `8d01d53deb6760a5f33293f4996585f9fd328c77` | consolidated research, Adaptive Workspace assessment |
| [#342](https://github.com/Centaurioun/video-intelligence-pipeline/pull/342) | 01D Antigravity mini-swarm | `7aa46c0e20981cd0a50376e2e61c01bbe72b69ed` | 3 docs, wireframe, accessibility, state matrix |
| [#343](https://github.com/Centaurioun/video-intelligence-pipeline/pull/343) | 01E Antigravity deep design | `d0beabba447a63ed10fb6c05e1b008f650e4f750` | 17 docs; four-destination rail alternative, five-axis state, typed IPC/native candidates, evidence badges |
| [#344](https://github.com/Centaurioun/video-intelligence-pipeline/pull/344) | R278 independent root-cause review (other lane) | `d8c5ea57d74917b26e7773574093f41998ab6217` | preserved; not UI authority |
| [#345](https://github.com/Centaurioun/video-intelligence-pipeline/pull/345) | fresh-context incident recovery governance | `1a9256d73a6762eb6715d902657bd633a1f1cf2b` | draft/unmerged; inspect if material, not automatically adopted canonical policy |
| [#346](https://github.com/Centaurioun/video-intelligence-pipeline/pull/346) | UI-02 design / native plans / Architect directives | pre-handoff `bc09baabdd7830d6959271d4ad3da4780a9cf58c` | governing design draft, existing directive receipts |
| [#347](https://github.com/Centaurioun/video-intelligence-pipeline/pull/347) | synthetic HTML prototype | `16f17218411b6823466ddb47c9659c857d822aa6` | stacked on design branch, 11 prototype files, unmerged/held |

Inside-Out freeze `ef69b7ce289e4fe0d615ebdbc933a32fa592c566`; baseline engineering snapshot `009da153779fd9a6d77bf08d3335d6bf8bb9457a`. Research artifacts are under `docs/product-research/vip-ui-research-01/` on their respective draft refs. Read [01A independent findings](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/01-INDEPENDENT-FINDINGS.md), [01A source reuse](https://github.com/Centaurioun/video-intelligence-pipeline/blob/17e15b604ea5c3094ea107fd03106b1afa6fb704/docs/product-research/vip-ui-research-01/01-outside-in/02-SOURCE-EVIDENCE-AND-REUSE.md), [01B final requirements/journeys](https://github.com/Centaurioun/video-intelligence-pipeline/blob/359c91a178c703427bbfc48ddd53f2930e4c8eff/docs/product-research/vip-ui-research-01/02-inside-out/02-FINAL-REQUIREMENTS-AND-JOURNEYS.md) only when a decision needs them. Research quality/coverage claims are historic published findings or reported research results, not newly rerun studies.

External reference decisions: Video Hub App visual density, offline catalog, cached filmstrips/hover scrub; Video Duplicate Finder packed JPEG cache/one-bitmap filmstrip and ownership patterns; Jumper local visual/reference search; TwelveLabs selected-source moment context; Adobe Premiere Media Intelligence reusable analysis; FiftyOne memory-aware visible/hidden/pending/frozen lifecycle; NeoFinder disconnected-volume catalog; VideoSeek grouping, MCP, byte-aware cache (path-based IDs and approximate time not VIP authority); FrameScout multiple conditions and evidence separation (fps×sec approximation rejected as native timing); Mosaic cancellable composites, orientation/aspect handling; Czkawka duplicate/similarity relationships. Learn mechanisms, not adopt whole apps. No live external applications installed or benchmarked in 01A/01B; licensing/file-level dependencies not comprehensively audited. Owner is not planning commercial distribution and prefers practical reuse; that does not establish legal permission, and current AGENTS reuse/license/provenance boundaries still apply. Don't make speculative license work a blocker for owned code; distinguish source reuse from behavioral inspiration and review actual terms before copying/distributing code. Preserve references/reconsideration triggers.

Old technology radar: Qdrant/LanceDB, FiftyOne evaluation projection, OTIO interop, Essentia/Chromaprint, PyAV, ffmpeg-quality-metrics and newer models/representations are conditional opportunities, not adopted product dependencies. Current completion-first rule overrides attractive optional additions. Historical exact mmap vectors.f32 + SQLite architecture and approximately 320k-row experiments are historical measured/synthetic records, not proof of current Personal Local runtime or archive-scale readiness. Do not switch storage, renderer, model or IPC without a demonstrated deficit and explicit scope. Preserve the Google video analyzer prototype snapshot; no browser-key coupling.

### 3.2 Figma / UI-02 design and qualification

[Editable Figma file VIP Adaptive Workspace](https://www.figma.com/design/eHIFbQvyNcGJhKP4lXfD3Q); key eHIFbQvyNcGJhKP4lXfD3Q. Saved v0.1 version 2432179065308410772 (13 original concept frames); selected v0.2 version **2432183248610343945** (17 additional frames, 297 instances, 18 component families / 24 main components / 20 variables). Design readback is historical as recorded in Git; this handoff did not reopen Figma. Use [component handoff](https://github.com/Centaurioun/video-intelligence-pipeline/blob/c230560db52bd0eaa68143da7ca3c9d53106479c/docs/product-research/vip-ui-research-02/COMPONENT-HANDOFF.md) and [design register](https://github.com/Centaurioun/video-intelligence-pipeline/blob/bc09baabdd7830d6959271d4ad3da4780a9cf58c/docs/product-research/vip-ui-research-02/DESIGN-REGISTER.md); no need to generate new mockups or compare initial concepts again. Figma and Product Design tools were useful for design exploration; no mandate to use them for ordinary native bug repair.

Approved selected composition: compact horizontal five-destination navigation Library / Discover / Collections / Index & System / Settings; Gallery, Discovery, Research presets are independent of destination and retrieval mode. Cards/list, grouping, inspector, theme, density and Focus independent presentation preferences; no second app/engine. Gallery browse-wide, Discovery balanced, Research context emphasis, optional inspector, later dedicated shortlist/Focus. Default fit, not forced crop; no fake metadata/preview, confidence percent, or exact semantic-window cut. Technical diagnostics contextual, everyday tasks primary. Rejected persistent left rail/all-three-panes on all widths, arbitrary docking, chat-only product, automatic original opening, broad multi-player comparison. Reconsider with measured task/width/resource deficit. Native stage uses system typography; Figma Inter was an exploration choice after SF Pro agreement prompt rejected, not a runtime font dependency.

T1 fixture / T2 concepts / T3 selection / T4 components / T5–T8 synthetic prototype completed with limitations. [Fixture](https://github.com/Centaurioun/video-intelligence-pipeline/blob/bc09baabdd7830d6959271d4ad3da4780a9cf58c/docs/product-research/vip-ui-research-02/FIXTURE-CONTRACT.md), [prototype receipt](https://github.com/Centaurioun/video-intelligence-pipeline/blob/bc09baabdd7830d6959271d4ad3da4780a9cf58c/docs/product-research/vip-ui-research-02/PROTOTYPE-RECEIPT.md), [qualification](https://github.com/Centaurioun/video-intelligence-pipeline/blob/bc09baabdd7830d6959271d4ad3da4780a9cf58c/docs/product-research/vip-ui-research-02/QUALIFICATION-AND-NEXT-FRONTIER.md). fixture-v1.1 = six invented sources/six ranks, 24 coarse + five H01-local requested offsets, no decoded frames. J1 metadata/offline; J2 explicit query/stale response; J3 grouping preserving ranks; J4 denied window/sample context; J5 mock save/return; J6 independent availability; J7 keyboard/viewport; J8 no automatic fallback. Earlier Architect-observed synthetic Chromium offline DOM J1–J8 8/8, 3 extra viewport/sample checks, Node 18/18. Synthetic design reference only; no real footage, search usefulness, native UI, persistence or measured performance.

Prototype ZIP VIP-UI-02-synthetic-prototype.zip SHA256 f7aa8ccc5e6529e0adfa39f5f6d469d9ab08cc4ab7cacb2639263e894df54298; offline artifact SHA256 9bb27d3eac4e84cbd7e841b3e274e45a645a997aad8af686caa843d2940bc6cb. Imported exact 11 files at `16f17218411b6823466ddb47c9659c857d822aa6`, reported tree 964296a4a226f10cdbd39047fb14c215b5bd4d27, authorized parent ce9bd14eda03dd69fab67f48211870e4f8fdd20f. Draft #347 initially targeted main; retargeted to #346 branch. GitHub metadata can report older base_sha (observed 6cea1862002de739f86c704e7fce93cc9d2c0672); compare actual live branch refs/merge base rather than alter candidate to satisfy stale metadata. Architect browser observations are distinct from executor's local CUA browser qualification NOT_OBSERVED (local file policy HTTP/HTTPS only, no installed matching Chromium/Playwright). No workaround/download permitted. Prototype import verified; **SYNTHETIC_DESIGN_REFERENCE_ONLY / INTEGRATION_HELD**. CodeScene failure (24 authored-source findings in fixture.mjs/main.mjs/state.mjs/views.mjs; not generated offline.html), not justification for more throwaway refactoring. No transplant HTML/JS or webview. Do not rerun or fix prototype to unblock native work.

---

## 4. Selected native architecture and accepted work

Reuse existing SwiftUI package (Swift tools 6.0/macOS14 floor) + one DiscoveryModel/PythonBridge + existing AVKit/AVFoundation player (one shared owner-bound player) + Python intelligence core under src/vip_fvs + independent MCP. No AppKit/Metal rewrite merely because 01E suggested it; no framework/engine/dependency replacement without evidence. Native modular components over existing DTOs, typed presentation state, existing backend routes, capability/authority guards. Keep retrieval modes Dense/Hybrid/Video separate from AI/client/authority routes and layout. Do not expose engineering knobs as everyday UX. Existing settings preserved; no implicit provider connection, startup/authority change or query when switching layouts. Source availability, indexed evidence, cache freshness/presence, playback/runtime, AI/disclosure and action eligibility separate. No source absent = deleted inference. Raw ranks immutable; grouping only if legally/technically established identity.

### 4.1 Exact governing plans (chronological, later EX rulings supersede only their affected parts)

- [N0/N1 Native reconciliation and plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/c230560db52bd0eaa68143da7ca3c9d53106479c/docs/product-research/vip-ui-research-02/NATIVE-RECONCILIATION-AND-NEXT-PLAN.md)
- [N2 Native Adaptive Workspace plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/80eb9917239b85999214658bab8ab75ca3adbfaa/docs/product-research/vip-ui-research-02/NATIVE-ADAPTIVE-WORKSPACE-PLAN.md)
- [N3 Native Visual Media Library plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/df6e3d09e63fc75b6d10008c82f9409bbd772bbd/docs/product-research/vip-ui-research-02/NATIVE-VISUAL-MEDIA-LIBRARY-PLAN.md)
- [N4 Parallel Preparation plan](https://github.com/Centaurioun/video-intelligence-pipeline/blob/bc09baabdd7830d6959271d4ad3da4780a9cf58c/docs/product-research/vip-ui-research-02/N4-PARALLEL-PREPARATION-PLAN.md), blob 3d00324b4408ca75ed6fcb12150810553029c30e.
- [PR #346 Architect receipts](https://github.com/Centaurioun/video-intelligence-pipeline/pull/346) EX-003–EX-016; those metadata-only adjudications contain exact acceptance and release/hold changes. Earlier "no additional agents" language in N0–N3 directives is superseded by EX-011/012/013/014 and the Owner's reiterated parallelism instruction. Earlier missing N3 attachment blocker superseded by EX-013, R provisional pass superseded by EX-016.

### 4.2 Local-only native checkpoint ledger

All following local SHA/tree/test identities are executor-reported. Prior Architect independently verified transferred source artifacts against exact GitHub base as specified, not local Git commit objects or macOS executions. No remote UI branch observed. Preserve all worktrees and commits; never treat absence of remote as missing work.

Current root branch `codex/vip-ui-03-native-presentation`; worktree `$HOME/.codex/worktrees/vip-ui-03-native-presentation/video-intelligence-pipeline`; original base `adc769806f22d392e6102294bb94045053cd5e95`. Canonical local checkout was `$HOME/Repos/video-intelligence-pipeline` at original engineering branch, not writable UI target. Exact root linear chain:

| Milestone | Local commit | Scoped outcome and recorded focused tests |
|---|---|---|
| N0 | no code commit | stale ref resolved; selected safe native tests 3/3 with correct toolchain |
| N1-PURE | temporary independent Swift package | reported RED/GREEN 7/7, no repository write |
| N1 | `085da33616026d9712971a9132d5032dcd9f23d3` | typed LibraryPageState and atomic page/rows, previous-offset bug, unknown vs empty, startup invalidation; 11 + 3 + 1 = 15 passed |
| N2-A | `abffc524ebede423f1a4c8539c00cde0fab8a6e3` | typed presentation state, five-destination shell, single entry dispatch |
| N2-B | `784d91a3316230d8643539fd2d1b3ae18e145c36` | real DTO-backed cards/list, shared split (Gallery .68 / Discovery .55 / Research .36, pane clamps), inspector independent |
| N2 follow-up | `2959232a034aa235671475533344d4d207e792b8` | source selection preview invalidation; N2 9 + 11 + 3 + 1 = 24 passed, static identity issues identified |
| N2-C | `31399cf7b5ff510e4a6185b18e61db51a34ae1a2` | request/context/full source identity, owner-bound playback display, guard busy navigation/selection, preferences usable; 13 + 11 + 3 + 1 = 28 passed |
| N3-A | `2638fec9c7a207b80701bfb233e1cbe9a072fca2` | page-local AND filters for occurrence/revision ID and independent availability, explicit contact sheet/filmstrip, paired metadata/image, requested-offset label, no background requests; 16 + 11 + 3 + 1 = 31 passed |
| N3-R | `c86aab067b79636cdcf107ec6e1156b044fc08a3` | **separate isolated repair branch** directly from N3, not root successor; wrong-stream/current invalid reply terminal unavailable, stale nonmutation, immutable requested kind; focused 17/17 reported; scoped source artifact ACCEPTED EX-016 |

Root N3 HEAD `2638fec9c7a207b80701bfb233e1cbe9a072fca2`, tree `f5bb3d0bf219468f4f9374e3da6764c7c3b33dfc`, direct parent N2-C, six commits above original engineering base, reported clean. N1 tree d489225dd033238e5810fe23bc45fae490fd3167; N2 follow-up tree 8a82da03ad287ad2e94f7b3dfe2f8600834bb72c; N2-C tree 7b8432181731d1c8bb1d7fe3e9cfe849c36303d6. Do not apply R or A/B to root until explicit assembly grant.

### 4.3 Evidence ledger (preserve accepted bytes; do not request retransmission as ritual)

All source paths below relative to `apps/macos/VIPDesktop/`. Full patch hashes and verified source postimages are preserved in the PR #346 receipts. Artifacts were transferred into previous chat and/or local scratch; this handoff does not attach/commit held source code. Do not assume a new ChatGPT has previous sandbox uploads. If exact bytes needed later, use existing local immutable commits and supported transfer of smallest direct-parent delta, verify against the pinned base; no external upload workaround or source push under hold.

| Artifact | Bytes / SHA-256 | Disposition |
|---|---|---|
| N1 final patch from R193 | 20,897 / 602e7feb3afa8950b1bddd0260e21e6b182d1f7efdb1c67e4009b8e4cb4d3cf4 | 4 paths, 7 hunks, 4/4 postimages matched, accepted |
| N2 cumulative | 60,213 / 969b3231f83a47acfc7d0916e0bea3d0bb4b3393a87706362c8562dfd7a78471 | 7 paths/17 hunks; bounded repair directed, preserved |
| N2-C cumulative | 88,521 / b59ca0018456128d1a86a3782d414335b7dfb7e44cb86cffb3402e5f6a1956da | 7 paths/31 hunks; accepted |
| N3 cumulative (executor local /tmp/vip-ui03-n3-cumulative.patch) | 100,630 / f8836edfdbc3ef89caac49f12d28bae2aba216453a93d022d7fc0d83a429fc30 | executor round-trip; not independently transferred in entirety, not needed |
| vip-ui03-n3-five-path-delta.patch | 21,957 / cd708dc5bb3606845c82ba9a0b757208534e711df04cbfa66a0104518ca62d57 | EX-013: applied all 17 hunks to verified N2-C reconstruction; 7/7 cumulative postimages matched; artifact transfer resolved |
| vip-ui03-n3-r-direct-parent.patch | 16,194 / ac83fbae897645c9d4f07654377d67b6c91f7940a963156e26203e2b334fb6d2 | EX-016: 3/3 paths, 10/10 hunks, all blob IDs and SHA256s matched, accepted |

Exact seven N3 source SHA-256s (VERIFIED_ARTIFACT at EX-013; compare future unchanged files):
| File | SHA-256 |
|---|---|
| Sources/AdaptiveWorkspaceViews.swift | cf5f8763f047a1189bd69bb15144ccc3fb0c13cf7e1bb3e6059971d545ce8ba7 |
| Sources/LibraryPageState.swift | af89af657f8ee53fb8377e5ce5ce976b902640325e318d2e35e456b819d634af |
| Sources/LibraryWorkspaceViews.swift | a9f3e2969f8d80a5da7c510e2461c9a42f70125de498f9424ffdf6a360604882 |
| Sources/VIPDesktopApp.swift | cb205995bab94233da385edf2c3c8310edeaf7c9eb0a22fb72641dfa7dc5028a |
| Sources/WorkspacePresentation.swift | dfd5bf845e2b114ee112816e01a18917304caabc278a74120cef2aed302276cb |
| Tests/VIPDesktopTests/LibraryPageStateTests.swift | f4dbbb285de3be89fb6041ab13dd7f73c983f9093f650a6a173abed34ca10f9c |
| Tests/VIPDesktopTests/WorkspacePresentationTests.swift | c43681019492d0430e0d96bfd350d86a9c0bd3718a77526e76a8a133c297bd7f |

The LibraryPageState.swift and LibraryPageStateTests.swift hashes are FROZEN N1; no changes in subsequent lanes. N3-R changes exactly WorkspacePresentation.swift, VIPDesktopApp.swift, WorkspacePresentationTests.swift; all other N3 files remain unchanged. R candidate tree `7238081e15808a7bce920ac291fa940d1eb85c00`, direct parent N3, reported clean. R postimage SHA-256 vs Git blob SHA-1 (do not confuse hash types):
| File | SHA-256 | Git blob SHA-1 |
|---|---|---|
| Sources/VIPDesktopApp.swift | 577966d0ab5c32b1c02a8006b92bf5a973a21824340a92f05f8e2df9373c7d51 | b3d5bce9976e749744a063145cc75b1d4a97c810 |
| Sources/WorkspacePresentation.swift | 54a2c9ef7f06d0b6f3bc0c0732d89ecc21a5aa991146fd0339d8cb244824b154 | bdddfd743567e3f2a897fa38ba01be139047b0e7 |
| Tests/VIPDesktopTests/WorkspacePresentationTests.swift | b11df0316340a32787bca4531ac14f44ffc1d52c3ddd95e15de9142ca96e9ac1 | 0635a4adcfb889080bbf03d00555b68f2546e32a |

N3-R prior static issue confirmed by independent Q: current wrong-stream response rejected without consuming active request, leaving Loading after isWorking false. Accepted correction distinguishes stale/noncurrent (no mutation) from invalid current (consume request, clear image+metadata, explicit unavailable); request freezes kind (immutable String instead of enum, explicitly accepted for whitelist/literal actions). Existing actual loader envelope/result OK, availability, exact kind/stream/layout 3x2 or 6x1, six finite nonnegative requested offsets, REQUESTED_OFFSETS_NOT_NATIVE_PTS, base64 and 40 KiB checks retained. Local binding is not full backend identity echo. Remaining test gaps: direct malformed bytes / oversized artifact / explicit late different-kind reply. Address at assembly qualification using focused synthetic tests; do not reopen R standalone. N3-A chronological behavioral RED NOT_OBSERVED; compile argument failures were corrected, not retrospective TDD proof. R actual prior-behavior RED reported; no independent macOS rerun. Native visual/keyboard/VoiceOver, real playback, useful retrieval and performance NOT_OBSERVED. No global test count summation across successive checkpoints.

### 4.4 Local development environment and safe test route

Executor reported macOS 27.0.1 arm64, Xcode 27.2 build 27B52 / SDK 27.2. PATH Swiftly Swift 6.3.3 targeting macOS28 conflicted with Xcode SwiftUI SDK/plugin flags: unknown argument -target-arch-variant. Installed Xcode Swift 6.4.2 worked with process-local PATH; xcrun swift/xcrun swiftc, explicit selected macOS SDK for direct type-check probes. No global developer/toolchain config change, install or manifest workaround. Reuse verified installed selection; verify actual effective version if needed. No need to redo toolchain investigation unless failure changes. Use unique external scratch dirs to avoid .build pollution; preserve unrelated existing untracked files.

Focused safe commands (run only when changed/dependent candidate requires it, not for a fresh-chat audit):

```sh
xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <unique-outside-worktree> --filter WorkspacePresentationTests
xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <unique-outside-worktree> --filter LibraryPageStateTests
xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <unique-outside-worktree> --filter SharedRetrievalTests
xcrun swift test --package-path apps/macos/VIPDesktop --scratch-path <unique-outside-worktree> --filter BridgeEnvelopeTests.testLibraryAndCollectionResponsesKeepAvailabilitySeparateFromSavedIdentity
```

Three SharedRetrievalTests and specific envelope case inspected model-free; exclude `BridgeEnvelopeTests.testPythonBridgeRetainsProcessOnUnchangedSettingsAndRestartsOnChange` (launches Python child). Do not run full native test suite blindly, launch executable or instantiate AVPlayer for current qualification. Model-free synchronous seam tests are not observed async/native lifecycle or visual evidence. No test results were rerun in this handoff turn.

---

## 5. CURRENT ACTIVE PORTFOLIO — exact resumption packet

### 5.1 Orchestration, bindings and dispositions

Existing Codex UI Lead Controller is the coordinator and sole intended shared native wiring owner. Original user-directed In-App Browser interaction: Codex communicates directly with Principal Architect in ChatGPT, supplies exact evidence, follows the current binding task; Owner does not need to copy every report. Only the explicit end-turn instruction closes a Goal turn. Respect actual tool policy and bounded completion (see §8). UI Lead is not replacement global Lead Controller. Global Lead thread last known `01a26a18-c8d3-7fc3-a4c5-6938cbb1cf49`; R279 Lead thread reported `01a26c87-7a22-7c81-90af-86d718f7cc36`. These local native identifiers are recorded for scoped continuity, not permission to inspect unrelated chats or send messages bypassing required user consent.

All A/B/Q/R branches are isolated on exact N3 base `2638fec9c7a207b80701bfb233e1cbe9a072fca2` (base tree f5bb3d0bf219468f4f9374e3da6764c7c3b33dfc), Luna family/Medium reported; exact concrete effective model metadata not independently inspected. Do not spawn replacements before checking actual state.

| Lane | Native thread / relative worktree | Branch | Last known status |
|---|---|---|---|
| A Discovery Query Context | `01a26cd4-d2d5-7100-af7a-6750e44c74f8` / `$HOME/.codex/worktrees/5ed1/video-intelligence-pipeline` | codex/vip-ui-03-n4-query-context | isolated local commit completed, independent review and candidate handoff pending; exact HEAD/tree/patch NOT_OBSERVED by Architect |
| B Research Focus | `01a26cd4-cc24-7ae1-9b98-c06f5008c3ce` / `$HOME/.codex/worktrees/7b55/video-intelligence-pipeline` | codex/vip-ui-03-n4-research-focus | isolated local commit completed, independent review and candidate handoff pending; exact HEAD/tree/patch NOT_OBSERVED |
| Q N3 independent review | `01a26cd4-d899-7a20-a53e-ebda959cc892` / `$HOME/.codex/worktrees/7d65/video-intelligence-pipeline` | codex/vip-ui-03-n3-review | read-only review returned, no tests/edits, concurred with preview issue + gaps, cannot certify full N2 contracts; release slot, preserve evidence |
| R N3 preview repair | `01a26cdb-acd1-7c91-8a7a-216360fe652b` / `$HOME/.codex/worktrees/194c/video-intelligence-pipeline` | codex/vip-ui-03-n3-preview-repair | EX-016 ACCEPTED exact `c86aab067b79636cdcf107ec6e1156b044fc08a3`; release writer allocation, retain immutable input; actual closure confirmation pending if not recorded |
| R independent review | `01a26ce1-1071-7a40-b281-d90ff44c4bfd` | read-only review | recommends ACCEPT, focused 17/17 reported; no live backend/media |

Executor reported A/B/Q actual native roots and overlapping first-turn preflights; R dispatched later. A/B plan-text access issue recovered from pinned GitHub blob above; don't repeat setup. A/B/R concurrent BUILD overlap was not yet independently confirmed at last update; distinguish reported creation, overlap of preflight and actual concurrent implementation. A/B/R all completed local work as reported later. No active work or closure is assumed merely from elapsed time. No actual nested child spawning verified here. Preserve local ledger/thread IDs and worker dispositions. Report actual overlap/resource capacity, not theoretical agent count.

### 5.2 Lane A binding assignment (EX-012/014) — submitted query context

Exclusive new paths only:
- apps/macos/VIPDesktop/Sources/DiscoveryQueryPresentation.swift
- apps/macos/VIPDesktop/Tests/VIPDesktopTests/DiscoveryQueryPresentationTests.swift

Interface from pinned N4 plan: DiscoverySubmission (UUID id, exact query String, existing RetrievalMode, contextID UUID); DiscoveryQueryPresentation Equatable, private(set) pending/accepted optional receipt. begin(query:mode:contextID:) returns nil for trimmed-empty, no mutation, otherwise freezes exact submitted text/new UUID, retains prior accepted while pending. accept(submission:mode:contextID:) only exact pending and matching current mode/context, clears pending and replaces accepted. fail(...) only matching pending/current context, clears pending+accepted according to existing current-failure result semantics. Stale success/failure no mutation. invalidate clears both; change-and-return cannot accept old token. Foundation only, existing RetrievalMode dependency, no I/O/model/bridge. Context ID is presentation identity, not backend proof. Do not treat original_query echo as authoritative without validated accepted contract. Similarity results must have distinct origin rather than inherit previous submitted query.

Expected tests: testExactSubmittedTextIndependentOfEdit, testEmptySubmissionDoesNotChangeState, testLateSuccessAndFailureDoNotReplaceNewerAcceptedReceipt, testWrongModeOrContextRejectedIncludingChangeAndReturn, testCurrentFailureClearsAcceptedReceipt, testPendingPreservesPreviousAcceptedContext (meaningful observed RED/GREEN using existing Xcode, filter DiscoveryQueryPresentationTests). Verify two-path scope, exact base, no existing-file changes, diff-check, local immutable checkpoint, source delta/hash/byte count/file hashes and independent review. No core wiring in worker. Do not demand a redesign based on unverified candidate; inspect actual evidence first.

### 5.3 Lane B binding assignment (EX-012/014) — reversible Research Focus

Exclusive new paths only:
- apps/macos/VIPDesktop/Sources/ResearchFocusPresentation.swift
- apps/macos/VIPDesktop/Tests/VIPDesktopTests/ResearchFocusPresentationTests.swift

Interface: ResearchFocusContent (.standard, .selectedDetail, .noSelection); ResearchFocusPresentation Equatable with isRequested default false and content(section:layout:hasSelection:). Active only Discover (.search) + Research layout (.research) and explicitly requested; with selection -> existing selectedDetail; without -> truthful noSelection; otherwise standard. Leaving relevant workspace makes focus inactive without changing presentation axes or refs. ResearchFocusControl binding, Focus / Exit Focus, accessibility selected/help; visible only relevant workspace. ResearchFocusContainer<Standard, Detail> with ViewBuilder closures renders one branch, noSelection explicit message, Exit Focus remains accessible outside. Not fourth layout/route/engine, not duplicate player or inspector. No operational callbacks on appearance/disappearance; no new authority or implicit search.

Expected tests: testDefaultAndIndependentResearchFocus, testFocusOnlyInDiscoveryResearch, testNoSelectionHasHonestEmptyState, testFocusRestoresStandardWithoutMutatingPreferences; meaningful RED/GREEN filter ResearchFocusPresentationTests, static absence of operational hooks, two-path exact scope, immutable commit and artifact evidence. UI mounting/playback NOT authorized.

### 5.4 Lane R and Q closure — no repeat work

R accepted EX-016. Do not ask for the R delta again, fix enum as ceremony, or run another isolated certification. Q completed review, release slot. Remaining focused coverage belongs to later assembly qualification. Preserve separate commits and worktrees, do not delete/force-push/clean them. If actual failure appears later, isolate concrete Problem with evidence and bound repair rather than resurrect entire lane.

### 5.5 Next message to Codex (only if needed to reconnect; no new implementation grant)

```text
VIP-UI-03 — Architect continuation after EX-016.
Preserve the existing UI Lead, N3 branch and accepted N3-R candidate.
Continue existing A/B independent qualification concurrently. Return the first
ready immutable candidate separately: exact base/HEAD/tree, exclusive two-path
direct-parent delta + byte count + SHA256 + two resulting file SHA256s,
actual RED/GREEN and targeted independent review. Do not regenerate N3/R
artifacts or rerun accepted tests merely for handoff. Retain current ownership,
local-only commits, and assembly/publication/runtime holds. Reconcile latest
R279 P1 final-review receipt as pending final adjudication + shared-session
contract, not an accepted dependency. Report actual thread/closure state.
No duplicate agent or Owner relay for routine work.
CONTINUE_EXECUTION=TRUE
SHARED_ASSEMBLY_AUTHORIZED=FALSE
REMOTE_PUBLICATION_AUTHORIZED=FALSE
END_TURN_AUTHORIZED=FALSE
```

This is a resumptive summary of current directives, not authorization to spawn new roots for completed tasks. Once A or B evidence arrives, review it directly. If transfer fails, use exact smallest permitted source delta in ordinary in-chat code blocks only when necessary; never bypass hidden-file-input/browser or cross-thread permission. Local candidate SHA/file hashes plus independent review alone are provisional acceptance, not Architect byte-level review.

---

## 6. Next bounded stage and dependency graph (proposal until released)

### 6.1 N4 controlled assembly — next actionable engineering stage

Prerequisites: A/B candidate dispositions with immutable exact source and accepted evidence; R accepted; current UI branch clean at N3, local exclusive ownership for shared files, actual worker releases, no stale or incompatible consumed contract. Confirm these with live worktree/branch and current R279. No additional broad design campaign. Once verified, Principal Architect should issue bounded **local** assembly grant to UI Lead, not ask Owner routine questions again. Existing permission does NOT already authorize assembly. Prefer one integrator and deterministic application of accepted disjoint changes, preserve each input and commit ancestry; choose exact merge/cherry-pick/patch strategy only after live local evidence, no rebase/force-push. If only one component ready, consider reversible isolated preparation only if it truly unlocks useful work; do not fake final assembly acceptance. Do not recreate accepted source; verify hash exactness and affected paths.

Dependency flow: A + B + R accepted -> one local N4 assembly -> model-free integration qualification -> focused independent review/adjudication -> separate publication decision (security hold) -> controlled integration with accepted engineering successor when authorized. In parallel, global controller progresses P1 adjudication -> shared session contract -> P2 MCP and P3 desktop, disjoint ownership; P3 reuses N4 foundation. Real native route/product usefulness requires separate authorization and evidence.

Exact wiring map already investigated (do not repeat):
- DiscoveryModel.search() captures query, retrievalMode, startupContextID -> applySearchResponse/applySearchFailure. Use actual guard-accepted response seam to accept helper receipt; stale success AND stale failure must not overwrite newer results. Invalidate on mode/startup change, including change-and-return. Display accepted submitted query independently from editable draft; similarity origin distinct; do not blindly trust backend original_query or treat receipt as authorization. Existing actual result clearing semantics remain.
- DiscoveryView.searchWorkspace: Focus preference/control beside WorkspacePresentationControls, visible only active search + Research. Container switches between existing results and same selected detail (or explicit no selection). Preserve selected ref, raw ranks, mode, startup, status and playback owner. Exit accessible. Never start/stop player or bridge just for layout/focus. No second player/controller.
- Test assembly against actual model/view callsites and pure seams: explicit entry load exactly once; no implicit route/search/reload/selection on preferences; retain busy navigation and source owner gates, N1 snapshot/unknown count and filters; R malformed/oversized/old-kind coverage; actual query lifecycle including mode/context return, similarity distinct origin, failure; Focus toggling retains state. Run focused changed/dependent safe suites plus justified integration regression, not repeat all prior campaigns. Native visual/accessibility/performance NOT_OBSERVED until separately authorized safe route. One independent scoped review; no reviewer swarm or ritual certification. Preserve exact tree, candidate hashes, actual test evidence/limitations and explicit disposition.

### 6.2 N3-B metadata and N4-R findings that remain contract-gated

The end-user app cannot finish with revision identifiers alone. Essential: human-readable labels, source-attributed cached visual previews, archive-wide catalog filtering. Duration and measured display aspect required when verified evidence exists. Do not add independent metadata database/UI authority. Shared canonical projection for desktop and MCP, not two search/index implementations.

| Capability | Current evidence / gap | Decision |
|---|---|---|
| Human label | SourceManifestEntry source_path locator; no approved label in library DTO | optional owner-approved human metadata, no automatic path/basename disclosure |
| Duration | VerifiedSourceTemporalBindingV2 in src/vip_fvs/source_snapshot.py has duration_ts and rational timebase, not joined to library row | only derive measured seconds with exact revision/digest/stream/snapshot binding |
| Display aspect | no measured geometry in library DTO; 320px cache output not source aspect | exact measured width/height/SAR/rotation + provenance, otherwise NOT_OBSERVED |
| Archive filter/count | desktop_workspace.py library returns manifest-wide total and pages (50 default, max100); current N3 only page-local | explicit filtered total/scope and bounded query contract; do not mislabel empty or partial count |
| Availability cost | _source_available full source hashes per page; index_manager status computes over default page (empty all-indexed vacuity risk) | static cost/truth risks, not measured bottlenecks; no per-keystroke hash/scan or weakened source validation; separately evidenced repair |
| Cache / preview | admitted composite, configured requested offsets; six current samples not meaningful whole-duration overview | independent cache provenance, no exact frame inference, no per-card fetch/prefetch/decoding/generation without contract and grant |
| POINT results | rank, occurrence/revision refs, incomplete digest identity | preserve raw rank/order; no false full-identity grouping |
| VIDEO_WINDOW | rank, revision/digest/stream, native PTS interval/timebase, no occurrence ID | distinct DTO/result type; explicit unavailable preview/playback/similarity/save as existing; no POINT conversion |
| Grouped results | source-diverse groups useful, complete identity not in both DTOs | await accepted full tuple/eligibility; group as presentation preserving ranks, no hidden rerank |
| Research shortlist | existing point saved-selection contract occurrence/revision/digest/stream/PTS/timebase/space/generation, candidate_ref required | reuse durable existing collections; VIDEO_WINDOW save requires explicit accepted capability and identity contract |
| Focus | presentation-only possible with current detail | B plus actual wiring, not dependent on backend contract |
| Personal Local | P1 final review published, no accepted session contract yet | P2/P3 after acceptance; keep Strict/Personal authority separate and explicit consent/build preview |

Current cached inspection is selected-source explicit CONTACT_SHEET/FILMSTRIP with metadata/availability. Do not present composite as thumbnail, frame stepping or original seek. Real thumbnails/hover scrubbing/duration-spread previews, meaningful friendly metadata, offline retained catalog and broader filter/count correctness should become real contract-backed increments, not UI fiction. No actual media/index/cache generation now. Existing source/native timing and authorization restrictions override attractive UX.

### 6.3 Longer-term route (not automatically executable)

1. Finish current N4 local assembly with necessary scope-correct tests; actual user-facing native composition remains partial until safe runtime.
2. Reconcile R279 P1 final acceptance/shared session contract; coordinate P2/P3 and shared catalog/identity/metadata/preview contracts with same UI rather than duplicate. Prioritize end-to-end useful source-attributed discovery, index-once/query-many, explicit consent, independent MCP, truthful offline library, guarded playback and saved references.
3. Authorize bounded native visual/keyboard/VoiceOver and resource/latency qualification only after new safe runtime basis, preserve W06/B3. Define representative user tasks and acceptance thresholds with actual evidence; no fake p95 or full archive inference.
4. P4 separately approved rights-cleared representative real workload, exact runtime/model/processor/input custody and useful-moment judgment protocol, explicit resource/disclosure/abort ceilings. Real useful retrieval and original playback, not just synthetic tests; Owner practical acceptance. Entire ~400-hour index not required merely to qualify bounded usefulness.
5. Only measured deficits reopen additional representations, audio, reference queries, new cache/index/storage/scale systems, quality evaluation or optional UI sophistication. Gate 3 editing/export remains parked until new Owner authorization. No "finish everything before useful result" creep.

---

## 7. Holds, known problems and publication discipline (DO NOT silently clear)

- **Native W06 OPEN/PARKED / B3 HELD.** R186 preflight failed strict containment, no exact process-bound GUI/Bridge attachment established. No rerun sandbox-exec, broaden allowlist or bypass policy absent materially new evidence or explicit authorized alternative. UI compile/model-free tests do not qualify runtime. Existing point playback inspection-only, admission identity not continuing player-byte identity; no exact candidate seek guarantee. No live native app, bridge subprocess, AVPlayer, actual media, cache/collection DB, ffmpeg, model loading/inference, provider or network egress under current UI grants. No dependency install/global config changes.
- **Publication/integration HELD for UI source.** EX-003/004 and following directives deliberately local-only despite ordinary repo remote durability policy. The Owner's current request authorizes this handoff doc commit only, not source upload. Do not auto-push existing local UI branches to satisfy general synchronization. No main product merge, release, Gate action, protected inputs or real-media export.
- **Baseline secret audit:** executor reported whole-worktree Gitleaks exit 1, 15 generic-api-key matches in seven pre-existing files, identical affected blobs/line-rule tuples in prototype base/candidate/main. Candidate path scan clean; high-confidence staged scan clean. Classification 9 confirmed synthetic/example, 4 probable false positives, **2 unresolved** in historical docs/agent-runs/2026-10-24-deepseek-pr-convergence/B/AUTHORITY_ANALYSIS.md (lines 36,37). No actual matched values transmitted. Do not infer genuine secret or harmlessness, add exclusions, delete history, expose credentials or pronounce whole audit clean. Separate custodian disposition before applicable publication/integration; prior scope holds remain. P1 one-commit-range Gitleaks clean does not resolve historical global audit. Full local workspace verifier, full secret audit and local app tests not run by this ChatGPT handoff.
- **Prototype CodeScene:** failure 24 findings, held; initial main-target failure and retargeted result 8863388 preserved. No suppression/refactoring required for mock-as-reference. Future native actual health evidence separately assess if justified, no metric-only cleanup.
- **Tool/artifact boundary:** prior CUA file attachment failed due hidden input not actionable; recovered via supported smaller N3 delta. Do not treat tool absence as reason to use alternate disallowed control. No unresolved N3 transfer blocker at cutover. A/B evidence pending, R accepted. A/B local work cannot be verified by GitHub alone; preserve actual local bytes.
- **No destructive operations:** no hard reset, git clean, force-push, reflog expiry, branch/worktree destruction, recovery-object pruning, unauthorized stash/reset/rebase/merge. Preserve untracked unrelated R193 artifacts and existing worktrees. Read-only snapshots/unique paths, exclusive writers. Current history and exact rejected alternatives are valuable.
- **No product-complete claim:** real footage, utility, native runtime/keyboard/VoiceOver, resource measurements, whole archive coverage, proper offline/persistence on real source, full P2/P3 shared integration and Owner practical acceptance still pending/NOT_OBSERVED. No estimated percent-complete or unqualified "ready".

---

## 8. Permanent Owner-directed work standard and collaboration

This is a durable Owner instruction, not a new custom skill and not a claim that canonical AGENTS has been modified. Store and apply at every substantial decision in this project. Owner's new instruction, preserved in original language:

> Her önemli mühendislik kararı, yeni geliştirme aşaması, kapsamlı görev paketi, uygulama planı veya Codex, Google AI Studio, Claude Code ve benzeri ajanlara yönelik teknik prompt hazırlanırken Superpowers Brainstorming, göreve uygun diğer Superpowers skills ve Six-Cycle Iterative Refinement kullanılmalıdır. Bu süreç yalnızca biçimsel bir kontrol değil; alternatifleri değerlendirmek, varsayımları sorgulamak, riskleri belirlemek ve ortaya çıkan görevin uygulanabilirliğini artırmak için gerçekten yürütülmelidir.
>
> Basit sorularda, günlük konuşmalarda veya küçük rutin işlemlerde bu metodolojileri gereksiz yere uygulama. Çalışmanın kapsamına ve riskine orantılı hareket et. Erişilemeyen skill veya çalıştırılmamış doğrulamalar konusunda şeffaf ol.

Operational interpretation: six successive cumulative analytical passes, each with actual challenge, changed decision/constraint/test or justified no change, and explicit remaining uncertainty; not six headings saying the same thing, not six fabricated independent agents, not mandatory six reviews of trivial work. Keep compact durable synthesis with alternatives/reconsideration triggers. Apply Brainstorming before major new design; user already delegated ordinary choices, do not reopen approved designs or ask unnecessary questions. New scope/architecture requiring approval follows governing design gate. Writing-plans for approved executable tasks; using-git-worktrees for isolation; dispatching-parallel-agents for genuine independent READY work; subagent-driven-development where fits project rolling frontier; TDD actual RED→GREEN for changes; systematic-debugging BEFORE guessing a fix; requesting/receiving-code-review for material review and grounded feedback; verification-before-completion before acceptance/commit claims; writing-skills only if actually creating/editing skills (RED/GREEN/REFACTOR), not for storing project-specific policy. Consult [Superpowers](https://github.com/obra/superpowers) / [OpenAI mirror](https://github.com/openai/plugins/tree/main/plugins/superpowers). Use available installed skill instructions, disclose unavailable ones. Methodology not authority to use prohibited tools or protected actions.

**Parallelism is default, not optional afterthought.** Owner explicitly corrected prior serial UI execution and wants multiple independent native Codex instances and nested sub-agents where supported, adaptive count, no artificial ceiling. Read [THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md), [CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md), [SUBAGENT_LANE_PROTOCOL](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/docs/architecture/SUBAGENT_LANE_PROTOCOL.md), [MAIN_AGENT_SYNC_PROTOCOL](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md), [REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL](https://github.com/Centaurioun/video-intelligence-pipeline/blob/adc769806f22d392e6102294bb94045053cd5e95/docs/architecture/REMOTE_DURABILITY_AND_TORRENT_ORCHESTRATION_PROTOCOL.md). Native H3 roots for independent READY tasks, H4 bounded delegation. Start all eligible independent roots before waiting, count descendants/global project capacity, assign exact immutable base, exclusive path set, contracts, write/readonly authority, acceptance and stop. Root→Area Lead→Worker where positively supported; flatten if not. Current Codex policy resolve supported concrete LUNA family once at Goal start, freeze Medium reasoning and verify actual effective model when supported; no silent fallback/change. Other executor policies as governing AGENTS. Continuous rolling BUILD/VERIFY/REPAIR: complete, verify, disposition, close/release, unlock descendants, refill. One shared integrator. No fixed quota/duplicate agents, no overlapping writers, no competing controllers, no excessive reviewer swarms. Bounded failure repairs (default max three evidence-supported failed generations, then reconsider/park affected area). Keep independent work moving under hard dependency holds. Record actual native IDs/bindings/overlap and tool blockers. Do not claim a spawn, nested delegation or parallel execution not observed.

User communication: Turkish for Owner-facing explanation, concise but technically rigorous; English self-contained binding technical directives for Codex as established. User wants Architect to lead, make routine calls, do available work directly, challenge weak assumptions, avoid idle approval loops. Ask Owner only for genuinely essential missing authorization/tool interaction/decision. User has delegated routine scope decisions, not unlimited operational consent. No promise of work outside current turn unless supported scheduling tool actually used. No "wait while I work" or future ETA. New chat should preserve exact roles.

Codex handshake: In-App Browser direct dialogue with Architect; Codex reports results/asks next directive and waits for complete response before action. A directive should identify EX number, exact task/base/ownership/paths/acceptance/expected evidence/holds. End with explicit machine-readable status. `END_TURN_AUTHORIZED=FALSE` means do not voluntarily close the still-active assigned Goal after intermediate report; use permitted interaction to await/respond/continue independently authorized READY work. `TRUE` only when Architect explicitly closes a bounded Goal after evidence and disposition. Do not interpret FALSE as a requirement to defeat platform turn limits, keep polling forever, fabricate background work, ignore a real blocker or circumvent consent. If a hard limit requires return, record exact recoverable state and blocker. `CONTINUE_EXECUTION=TRUE` is conditional on existing scope and safety. Owner may need once to retarget existing Codex In-App Browser to the new chat URL; not create new Codex or resend ZIP.

---

## 9. Six-cycle iterative refinement of THIS handoff (executed analytical review)

Brainstorming, writing-plans (continuation/acceptance structure), dispatching-parallel-agents (ownership/frontier reconciliation), and verification-before-completion skill instructions were actually loaded and applied to the handoff. No product implementation, new plan approval gate or fresh agent spawn needed for this documentation task. No standalone Six-Cycle skill found in available catalog; method applied as six cumulative self-review passes, not six independent agents or measured experiments. Existing approved choices preserved. The actual changes made by each pass:

| Cycle | Challenge / alternative tested | Amendment in this document / residual limit |
|---|---|---|
| 1 — intent and authority | Uploaded original charter emphasizes editing; a fresh instance could restart Reels or R164. Global main rewrite vs new standalone branch vs active design draft. | Use canonical Dec1/Dec8 completion-first discovery and explicit deferred Gate3, choose one doc-only commit in existing #346 so no merge/scope change. Preserve old records; branch-level handoff not canonical global mutation. |
| 2 — live state and stale anchors | Prior EX-016 R279 unchanged statement may be stale; local remote-tracking refs misleading. | Fresh direct GitHub check of eight refs and PRs found R279 new receipt at 816887f1dd899f6a5eae9aaf6844fdc9c80cab6e and P1 7cfd37f8f30200046a1fc8ff2c1030e7a6584d31. Read actual receipt, distinguish final adjudication pending from accepted P1; keep P2/P3 gated. Document 8997de4 stale ancestry and use ls-remote. |
| 3 — evidence identity | Local commit/tree, patch bytes, prior test runs, Figma and browser claims could be conflated. N3 missing attachment was a temporary blocker. | Separate VERIFIED_REMOTE, VERIFIED_ARTIFACT, EXECUTOR_REPORTED and acceptance; retain exact N3/R hashes and frozen N1; N3 transfer resolved, R accepted. Distinguish Git blob SHA-1 vs SHA-256; no local macOS reruns or requalification claims. |
| 4 — parallel scheduling and ownership | Prior no-agent directive, repeated new-message ownership requirements, or new context could serialize/duplicate active work. | EX-011–016 precedence; exact A/B/Q/R threads/worktrees/paths; report A/B heads pending, do not invent; Q/R slots release with evidence, continuous adaptive nested delegation; EX-009 continuing five-path lease, shared contract checks. |
| 5 — finish-line dependency and technical risk | Implementing more mock UI/metadata without backend, or waiting for all backend changes before pure UI, both wrong. | Preserve A/B/R independent candidates; next controlled assembly only after acceptance and grant; explicit model-free test coverage gaps; shared catalog and P1/P2/P3 dependencies; no fake grouping/metadata/authority, no duplicate app. |
| 6 — fresh-session adversarial recovery | New chat lacks old uploads, local Git and Codex browser binding. Could repeat tests, request full patches or claim remote source published. | Self-contained first action, immutable linked plans/receipts, exact minimal evidence request, one-time new URL retarget if needed, preserved existing holds, no source publication, actual doc readback/diff/commit verification. Residual local artifacts/active thread state must be checked by executor; cannot guarantee automatic retarget or full transcript recovery. |

Builder check as self-review (no independent reviewer spawned in this chat): a new Architect should be able to answer: which branch is writable? only expressly granted paths; where is current native root? N3 local; which repair is accepted? R EX-016; what is pending? A/B exact candidate evidence then assembly grant; what changed since last turn? R279 receipt only, final acceptance pending; what must not be repeated? prior accepted research/design/prototype/N1/N2/N3/R/test campaigns; what can be parallel? independent A/B review and contract-safe work; what stays held? §7. Confirmed against recorded directives and fresh repository evidence. Do not interpret the new methodology standard as permission to restart every completed task.

## 10. Publication and verification boundary

This continuity document is a docs-only addition to existing draft PR #346, not canonical main state maintenance or source integration. The Owner asked to add handoff to GitHub and verify file+commit; the chosen existing design PR avoids interfering with active execution or merging draft work. Before writing, checked PR head bc09baabdd7830d6959271d4ad3da4780a9cf58c, draft/open/unmerged, EX-016 present. Fresh GitHub main/bootstrap docs, PRs, refs, design component/qualification and N4 plan, R279 frontier and new P1 receipt retrieved. Live private repo and local-only branch absence observed. The publication operation must independently read back exact commit/path content and compare one-file addition, verify current branch/PR state and preserve other refs. Postpublication actual commit SHA/blob and result will be given to Owner as immutable link; this file cannot contain its own commit hash without recursion.

Scope limitations: this was GitHub connector-only documentation work; no local clone, workspace verifier or full secret audit, native tests, Figma reopening, new agent deployment, production runtime or protected data executed. Historical source-artifact verification is recorded from the actual prior Architect receipts, not newly repeated. Exact full past transcript and local candidate/source access are not guaranteed across a fresh chat; this document preserves required context and links rather than copying raw private logs. Current R279 readiness is new repository evidence, not final adjudication. A/B exact local commit IDs and full review reports await their handoff. If new facts supersede this snapshot, update a new durable receipt; do not rewrite historical acceptance, merge drafts or silently expand authority.

**Cutover state:** `VIP_UI_03_EX_016_N3_R_ACCEPTED_A_B_QUALIFICATION_PENDING`  
**CONTINUE_EXECUTION=TRUE** (only existing authorized lanes)  
**SHARED_ASSEMBLY_AUTHORIZED=FALSE**  
**REMOTE_SOURCE_PUBLICATION_AUTHORIZED=FALSE**  
**END_TURN_AUTHORIZED=FALSE** (existing Codex Goal; actual continuation requires a supported live conversation/tool route).
