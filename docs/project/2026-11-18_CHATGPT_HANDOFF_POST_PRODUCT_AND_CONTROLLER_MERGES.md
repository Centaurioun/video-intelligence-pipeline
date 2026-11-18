# Video Intelligence Pipeline — ChatGPT Continuity Handoff: Product + Controller Merges Complete

**Prepared:** 18 November 2026, Europe/Istanbul.  
**Purpose:** Full-context continuity into a new ChatGPT Project conversation after the previous chat reached its maximum length. This is a **dated, self-contained handoff**. The Owner should be able to resume without recounting the prior decisions, goals, branches, acceptance boundaries or Codex working method.  
**Repository:** https://github.com/Centaurioun/video-intelligence-pipeline  
**Earlier transition:** https://github.com/Centaurioun/video-intelligence-pipeline/blob/7b6504ab6c1af88b7774dcc31e8f8f86ef551691/docs/project/2026-11-16_CHATGPT_HANDOFF_POST_RS01_MERGE_ALPHA_A00_CONTINUITY.md  
**Latest independently verified canonical main during preparation:** **8fc4569b95ed4cde7e30111176806c9722531c4a**, Git tree **c5bc356206314a2eb8e55d58738c175d348f8d26**. This final main is the ordinary merge of PR #297 with parent SHAs **1fe7f0b7d7d76d3455d7e90cdffb8bd68b7730fe** and **19f55e8aaff33b7e8873db584957db5b974645d4**. The reconciliation candidate has the **same tree** as final main.  
**Status:** **CONTINUITY_ONLY / REPOSITORY-SNAPSHOT_VERIFIED**. No new implementation/merge/real-media/model/provider/Gate/production/destructive-operation authority is created by this document. Fresh repository verification must precede all mutable claims.

> **FIRST AND MOST IMPORTANT FACT:** The previously pending **VIP/REMAINING-FIVE-INTEGRATION/01 has reached its GitHub merge objective.** PRs **#292, #294, #295, #296 and #297 are ALL MERGED**, after the already-completed nine-PR product stack (#291, #293, #298–#304). Do **not** start another PR #297 conflict-repair or merge Goal. The next logical task is **independent post-merge global-state/handoff reconciliation**, followed by evidence-backed product-quality and human-review priorities. The 177 actual relevance judgments and authentic retrieval usefulness are still NOT accepted.

## 0. New ChatGPT instance: how to resume

- Speak **Turkish** with the Owner. Be technically rigorous, direct, concise when possible, and willing to challenge weak assumptions without condescension. The Owner expects the same continuing project collaborator, not a new architecture discussion or repetitive permission requests.
- The Owner's Turkish messages are direct Owner instructions. Lengthy **English technical questions and closeouts** are often forwarded from **Codex H0**, which communicates with this ChatGPT conversation through the Owner's Brave browser. Distinguish technical advice from new Owner authority. Answer Codex questions with **DECISION / EVIDENCE / CONDITIONS / STOP / AUTHORITY_LIMIT** and exact SHAs when materially necessary.
- The prior ChatGPT conversation URL is specific to the expired chat. A new conversation will have a **new URL**, so the Codex/Brave tab binding must be verified or updated when the Owner wants direct H0 consultation to continue. Do not copy private conversation URLs, local user paths, media/query text, model-run artifacts, secrets, full Codex titles or local registry IDs into public GitHub evidence. ChatGPT itself does not have autonomous control over the Brave tab; Codex must use actual supported browser capabilities, and a successful consultation must be observed.
- The Owner values **milestone-sized Goals**, meaningful **parallel native Codex threads**, isolated clean worktrees, an H0 orchestration/controller role rather than H0 doing all code, fresh independent exact-candidate reviews, and continuous dependency-safe BUILD / VERIFY / REPAIR frontiers. Do **not** create redundant workers or repeat completed research. Never require the Owner to copy nearly identical long prompts for every small step.
- Ordinary implementation/review decisions within an existing Owner-approved Goal should be made by H0 with ChatGPT consultation. Only truly new scope, mandatory gate bypass, real/protected media/model/provider or production/Gate actions, destructive Git, and changes to Owner-controlled constraints require a new explicit Owner decision. ChatGPT advice cannot widen authority.
- The Codex model preference in current AGENTS.md is **Luna family, medium reasoning**, but distinguish requested configuration from actually observed effective model/reasoning. If a specifically required independent reviewer is unavailable, record the limitation rather than silently substituting a different one.
- The Owner wants genuine progress, not indefinite CodeScene score-chasing. Investigate real defects; write bounded tests/fixes when justified. One or two focused attempts at routine small blockers are enough before parking that lane and continuing other safe tasks. Safety, authority and independent evidence requirements cannot be waived to save time.

**Fresh-source reading order:** This whole handoff at its immutable GitHub URL; then current main's **AGENTS.md**, **docs/INDEX.md**, **docs/project/00_PROJECT_CHARTER.md**, **01_CURRENT_STATE_AND_HANDOFF.md**, **02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md**, **STATE_MAINTENANCE_PROTOCOL.md**, governing ADR/spec/plan for the next task, and current remote PR/CI. Previous top-of-file 'current' sections in 01/02 and docs/INDEX.md contain outdated date-anchored alpha/process labels. Read them as historical evidence alongside later Owner successor policy; verify actual Git and implementation first.

**Authority precedence:** explicit current Owner approval > governing source/contracts/current independently verified GitHub facts > approved designs > plans > task packets > controller rulings > worker reports > historical handoffs/conversation memory.

## 1. Mission and nonnegotiable technical invariants

Video Intelligence Pipeline builds a **local-first / selectively hybrid video-intelligence and editing-support workflow** for ballet, dance, music and performing-arts archives:

**source/archive → deterministic inventory/provenance → semantic useful-moment retrieval → source-native refinement → measured PTS/frame evidence → real human editorial decision → versioned edit plan → render/export → technical and editorial QC**.

- Source media is **immutable by default**. Source digest, revision, occurrence, stream, generation, model, timebase and tool/policy identity remain attributable; filename, local path, vector ID, provider ID or result ID is not canonical source identity.
- Assertion-level evidence classes are **MEASURED**, **MATCHED**, **VISUALLY_OBSERVED**, **AUDIO_OBSERVED**, **EDITORIAL_INFERENCE**. **NOT_OBSERVED is not an evidence class**, only a state marker. No silent promotion of claim strength.
- Semantic/model/provider timestamps and retrieved **POINT candidates** are not edit start/end boundaries. Editing boundaries must come from explicit refinement and independently **MEASURED source-native integer PTS/rational timebase**. For VFR media NEVER use seconds × nominal FPS to infer frame identity. Proxy, display, semantic, source-PTS and render coordinates are distinct.
- Technical refinement is not an editorial decision. **SYNTHETIC_HUMAN** is only an explicit test fixture, not a real reviewer/Owner approval. No generated preview/QC receipt grants production export eligibility.
- Persistent vectors/SQLite/search backend/possible future Qdrant are derived and reproducible candidate-retrieval projections, never the canonical provenance or temporal authority.
- **Gate 0**: measurable diagnostic retrieval vs transparent metadata baseline. **Gate 1**: representations, models, modality capability benchmark. **Gate 2**: reliability/scale measures justified by observed deficits. **Gate 3**: deterministic editorial evidence/refinement/plan/render/QC. Gate acceptance is separate from source code merge or synthetic test success.

No source/archive/model/provider/Gate/production/destructive action is inferred from having 'all PRs merged'.

## 2. GitHub verification: all fourteen authorized PRs merged

### A. The nine-PR product chain (historical completion)

All these merged via ordinary merge commits at the exact approved source SHAs. The **historical final product-only main** was **7cb01d4d9df77deda88f41e9af58974166ee9f27**, tree **0c4e110b380249eb03154c0632fcbbbec3202d61**, identical to source-only certified candidate tree **dbfb07123ecd3b1cbb96c0ccc6e4c826f6bc1157**. Main subsequently advanced through the five-PR controller/doc programme, so the historical product-only tree is **not** today's main tree.

| PR | Approved head | Actual merge commit |
|---|---|---|
| **#291** A02 synthetic/authentic SigLIP2 isolation | ef3a4eb1b7f2763fcfa319332d1a44b4ed540412 | 9302504fb16fb45611fb329e6392dad2cc9ad244 |
| **#293** AC06 trust/provenance | eb77ea9074ee228eed9d411189594db152a25b18 | 4054f8aa0cbe75a97c23f486ea8cad6b7c8b3b1f |
| **#298** generated persistence | a3b3509378f965ec8e6e6978a99a95506b4428bc | afe196fc02d7e8c2d1c1695daea5860ad41eadb9 |
| **#299** source-only product slices | 57b01d8d13b5892f8f27aa32d17605c11b42f920 | 5f637fc80baa1b921535264bf7fac620fc135d01 |
| **#300** bounded real-validation evidence handoff | 50a92a3f743a14a3c73c07ab8115a10757d88c65 | 03db45df5a2952bdc342bcf2b7c388e7c5d3e184 |
| **#301** exploratory retrieval quality | 3a56bb756289e3cb44d3e3b7e959b4c22ee64813 | 7a44d9e8ad5daa9c4ecbbae9da663e03ae41d2ac |
| **#302** generated nonhuman completion | 4b11a139ca0dcaa060ea2752668e4ccd4a04a10d | 0c6f921de741279f4e5c76ba25a4b54c65faa8bb |
| **#303** product code gaps | c6e951db896917066b772b38e500808976e76a11 | 2a2c7380008683869f55a5c112a670ce9b8298e7 |
| **#304** three test-fixture contract repairs | dbfb07123ecd3b1cbb96c0ccc6e4c826f6bc1157 | **7cb01d4d9df77deda88f41e9af58974166ee9f27** |

Previous H0-reported clean source-only post-product-merge suites on the historic product-only main: **374 stabilization passed; 4,089 Gate 0–3/product passed plus 1 strict xfailed; 28 retrieval-quality passed**. Eight hosted Actions succeeded on that historic product merge. These test numbers were not independently rerun by ChatGPT and must **not** be misrepresented as test results on the later all-14-merge main. The full product stack is merged, not thereby production-ready.

**Unresolved strict expected failure:** test_duration_inconsistent_source_must_not_bind, because v1 authority binding currently does not refuse every inconsistent declared source duration. DC-BIND refusal, IT-6 terminal/tail policy and A-12 composed-evidence verification remain distinct questions. A green suite containing a strict xfail does not mean this policy was solved.

### B. The separate five-PR controller/design/quality programme — NOW ALSO MERGED

In the final minutes of the prior long ChatGPT conversation, the active Codex H0 integrated PRs #292, #294, #295, #296 and #297. The first four were independently checked while main was moving; the fifth was independently checked after the main-anchored reconciliation. **Do not re-run any of those merges.**

| PR | Original approved head | Merge commit | Description |
|---|---|---|---|
| **#292** | 0e89bf83096a17f172a49a2fd649d8e31a59ceed | a2da4f4a5683f145b7aa2e0b59da1797af282e27 | AC06 legacy generation trust design and plan |
| **#294** | 76377cc9a9bf05c9a2d659148ba36ac152568237 | 92112d7f10d3cab17a47a38baf725911cbe48e48 | Codex autonomous controller / Brave–ChatGPT interface design |
| **#295** | ce78d7137223a089ae08cd8d6087175f5e981c70 | 0849c1121e6afa4db2eb9c84a4a54ed6b9e29973 | Bounded controller pilot, scheduling/protocol and worktree lifecycle |
| **#296** | a657bf3678d2dd6bec7491e96625bb9d42ea00b4 | 1fe7f0b7d7d76d3455d7e90cdffb8bd68b7730fe | Owner scheduling-policy successor, SQLite registry/quality programme design |
| **#297** | frozen original head 2737115975ff3690f067fba1603ea73d95aa3e1f; reconciled head **19f55e8aaff33b7e8873db584957db5b974645d4** | **8fc4569b95ed4cde7e30111176806c9722531c4a** | Local VIP thread/worktree SQLite registry, Codex hooks, JSON CodeScene portfolio and final main-anchored merge |

**PR #297 actual final Git evidence:**
- PR: https://github.com/Centaurioun/video-intelligence-pipeline/pull/297 ; GitHub state **closed, merged=true**, draft=false.
- Before reconciliation the source head was 2737115975ff3690f067fba1603ea73d95aa3e1f, based on the old #295 branch. H0 had found a sole **add/add** conflict at docs/quality/code-health/backlog.json versus #296. Reverse order did not eliminate it.
- Source-verified **reconciliation commit 19f55e8aaff33b7e8873db584957db5b974645d4** has parents **2737115975ff3690f067fba1603ea73d95aa3e1f** and actual post-#296 main **1fe7f0b7d7d76d3455d7e90cdffb8bd68b7730fe**; tree **c5bc356206314a2eb8e55d58738c175d348f8d26**.
- The final ordinary PR merge has exact parents **1fe7f0b7d7d76d3455d7e90cdffb8bd68b7730fe** and **19f55e8aaff33b7e8873db584957db5b974645d4**, with the **same c5bc3562 tree**. Thus current-main tree equivalence with the reconciled source was independently established.
- The conflict result was independently inspected on GitHub: main's **docs/quality/code-health/backlog.json** has blob **cf2708599b3347423defaa72f2c2ead89316f69e**, identical to frozen #297's 14-finding/5-snapshot version. The #296 file contained 10 findings/2 snapshots. **All ten prior JSON finding objects remain present unchanged**, with four additional findings and three additional snapshot references. No evidence loss was observed in that known conflicting file.
- GitHub showed **eight successful hosted Actions** on the final main SHA. These are synthetic/receipt CI checks; no claim of authentic inference or full product acceptance follows. Source branch **codex/vip-master-goal-2-combined** was observed retained at 19f55e8a...; the repository has **delete_branch_on_merge=false**.
- Final source-only broad test counts, independent reviewer receipts, private SQLite runtime and actual hook activation **were not independently observed in this handoff turn**. The old PR #297 description records 120 controller tests / 46 focused registry tests and READY targeted old-candidate review, but they are **historical old-head evidence**, not proof of fresh tests on merged main. New ChatGPT should inspect a fresh H0 closeout receipt if one appears.

## 3. What the merged code does — and what is NOT proved

### Actual product engineering merged

- Authentic-vs-fake SigLIP2 semantic-space identity separation; fail-closed AC06 generation-provenance requirements (without trusting a self-labelled authentic field).
- Generated persistent index and fresh-process text query; multi-source generated fixture manifest, equal-byte occurrence attribution and ambiguity refusal; source-native PTS/timebase VFR coverage.
- Additive **ReviewBundle v4** where retrieval **MATCHED/nonbinding POINT** provenance is separately digest-bound, never coerced to edit boundaries. Independently requested E01 **MEASURED** source interval; explicit SYNTHETIC_HUMAN fixture; reopened versioned plan; generated FFmpeg/FFprobe preview, QC and receipt, export-ineligible.
- Gate-2 stage artifact writer path containment/replay tests, CLI generated operator recipes, synthetic reviewer-grid validation. Historical v1–v3 ReviewBundle schemas and semantics must remain compatible.
- These are **source-only/generated-fixture test and engineering capabilities**. They are not proof of an operationally accepted multi-archive search quality, real human editorial acceptance or production export.

### SigLIP2 Base history and bounded authentic diagnostics

- Pinned model: **google/siglip2-base-patch16-224**, revision **75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2**. Historical locally checked weights SHA-256 **612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b** and combined processor digest **81f8419440703cf4e84d4a4e32079c8a3cc756c6ba9aeec1faa1fa4222b09011**.
- A02 bounded offline native Mac CPU model open and synthetic paired image/text diagnostic reportedly returned finite FP32, L2-normalized **[2,768]** vectors and repeat-stable outputs. W1 BOS/EOS warning was investigated as a temporary-default Transformers configuration-serialization path and classified **WARNING_ONLY** for that bounded run; not a blanket model-quality acceptance.
- One separately authorised **real single-video** private diagnostic later reported successful authentic indexing, a receipt/AC06 operational attestation and five fresh-process PTS-attributable query results. But **retrieval relevance NOT_VALIDATED**: no accepted query-specific human ground truth and preliminary visual observations raised concerns. Private source/query/model paths and attestation artifacts are not in public GitHub.
- Historical acceptance receipts and one successful CPU session must not be upgraded to an exact-current-main Gate/alpha completion, broader benchmark or production readiness without matching accepted evidence.

### Outstanding human-review and retrieval evidence

- A **private local human review pack** on the Owner's Mac contains **59 thumbnails × 3 intents = 177 judgments**, still **PENDING**. The Owner approved retrospective exploratory review, **not** prospective benchmark/Gate acceptance. One reviewer cannot satisfy the historical two-independent-reviewer protocol.
- The generated offline review-grid validator has tests; it cannot fabricate labels, make GOLD_ACCEPTED true, or replace independent human decisions. Prior retrieval-quality Goal was **CLOSED_PARTIAL / AWAITING_HUMAN_REVIEW**. Other authorised work may proceed in parallel without treating these human ratings as completed.

### Controller/worktree registry after #297 merge

- Preferred design: one logical **H0** with Product Delivery and Code Quality areas under rolling BUILD/VERIFY/REPAIR scheduling; fresh native Codex threads, exclusive ownership of shared paths, isolated verified worktrees, immutable exact candidate SHAs and durable Git-backed handoffs.
- #295's pilot includes VIP-CONTROL/1 receipt/state discipline, scheduler state and managed-worktree protection. #297 introduces a **Mac-local SQLite database** for thread/worktree identity, full local paths/title/branch/HEAD when observed, migration and atomic reconciliation, and a GitHub-readable **JSON CodeScene quality portfolio**.
- **Actual hook activation remains PENDING_VERIFICATION** according to the old #297 source receipt. Installed definitions plus supported SessionStart/SessionEnd/app-server thread/read are not proof that hooks have been trusted and enabled in the Codex UI. Do not claim full automatic event capture until independently verified.
- Thread archival, process termination, Git worktree presence and physical removal are distinct states. Prunable historical paths should remain UNKNOWN/non-disposable; protected dirty statuses are preserved. No automatic worktree cleanup. Owner chose **manual later removal with explicit approval/recovery evidence**; plan-remove is read-only and the described actual remove path fails closed without trusted Owner approval.
- Historical H0 reports local registry integrity=ok, permission 0600 and hundreds of Git worktree observations, but those are **historical local evidence**. The actual DB, private paths/titles/IDs and raw thumbnails must not be committed.
- An unrelated shared primary checkout was historically dirty with 246 changes; preserve it and recheck the current local state rather than assuming it is clean.
- During the nine-PR merge, GitHub initially auto-deleted #291's source branch; H0 stopped, Owner authorised exact recovery and disabling auto-delete. Subsequent GitHub confirmed all source branches retained and repo **delete_branch_on_merge=false**. Do not silently re-enable it or destroy historical worktrees.

## 4. Owner decisions and authority as of this handoff

- Owner expressly authorised the controlled source-only merges of the nine product PRs and subsequently the five doc/controller PRs. **Those merges are now completed**, not a standing blank cheque for other PRs.
- Owner accepted known **exact-SHA CodeScene maintainability failures** as technical debt for those merges, avoiding score-driven refactoring. Hosted failure remains failure. A real functional/authority/security defect still warrants bounded test-first repair; mandatory GitHub check enforcement cannot be bypassed.
- A later Owner policy **docs/project/15_2026-11-17_OWNER_DEVELOPMENT_SCOPE_AND_QUALITY_PROGRAM.md** is on main through PR #296: prospective relaxation of old **alpha-only scheduling freeze** for justified authorised reversible development, plus parallel quality work. Preserve 2026-11-14 freeze/alpha files as historical decisions. New policy is **not** Gate promotion, a model/media/provider grant, or production approval.
- Ordinary development source-authorisation enforcement in scripts/verify-workspace.sh was removed by prior Owner decision (ADR-0003) to prevent unrelated worktree/branch blocking; media, identity, secrets, source-native timing, real-source and production safeguards remain distinct and active.
- Current protected-main policy is the **protect-main-canonical** ruleset. Historically it required pull requests, ordinary **merge commits only** and resolution of review threads, with 0 approving reviews and no listed required status check; always re-fetch before acting. No force push, git clean, hard reset, destructive worktree/branch cleanup, ref-history rewrite, or bypass without a separate explicit, bounded Owner decision.
- CodeScene data are GitHub versioned snapshots/backlog with different analysis/baseline identities potentially noncomparable. Scores must not be used as performance or correctness metrics.

## 5. WHAT IS NEXT — do not start another integration Goal automatically

**Recommended next work, in order:**

**(1) Independent post-merge state reconciliation.** The next new conversation should verify current main/tree, #297 final state and any fresh final H0 test/review receipts. Then propose or prepare a **small, reviewable documentation PR** that updates the top of **docs/project/01_CURRENT_STATE_AND_HANDOFF.md**, and **docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md only if the preferred orchestration truly changed**. Preserve old historical sections and rejected alternatives rather than rewriting history. The top of **docs/INDEX.md** still has an older alpha freeze headline; reconcile by adding an accurate newer successor pointer rather than erasing the dated decision. Follow **STATE_MAINTENANCE_PROTOCOL**. An execution controller should not self-certify global state; an independent ChatGPT reconciliation is preferred.

**(2) Distinguish ready code from unproven product quality.** Source-only full pipeline code has been merged, but **relevance is not accepted**. The 177 human judgments remain a human task. When the Owner chooses, use the existing private review UI/CSV and review protocol. No fabricated labels or real-video experiments as a substitute. If there is no human data, identify the independently READY non-human tasks, but do not invent new infrastructure projects.

**(3) Record the deliberate unresolved temporal xfail.** test_duration_inconsistent_source_must_not_bind remains strict expected failure; DC-BIND and IT-6 require a separately governed policy decision if advanced. Do not automatically modify source merely to achieve a superficially 100% green suite.

**(4) Evaluate any separately approved product next-step only from measured evidence.** No automatic SigLIP2 SO400M move, provider/cloud model, archive expansion, new vector DB, production edit/export or Gate promotion. External candidate technologies from past research (Qdrant, LanceDB, OTIO, FiftyOne, Essentia, Chromaprint, FFmpeg QC metrics) are **reconsideration candidates**, not adopted dependencies; measured utility and explicit applicable permission control.

**(5) Leave older unrelated PRs alone absent separate instruction.** Historical open drafts can include #289 (alpha A00 audit), #290 (previous ChatGPT handoff), #283 (CodeScene audit), #277 (source authority), dependency bots and other preserved history. The current fourteen authorized merge PRs are complete; no bulk cleanup/close/rebase.

## 6. Superpowers methodology and Six-Cycle Iterative Refinement

Follow **Superpowers** by trigger and repository precedence, not as a redundant checklist:
- **brainstorming** for real new architecture/interface/behavior design; record viable approaches/rejected alternatives, obtain Owner design approval before expanding scope;
- **writing-plans** for approved design and precise implementation tasks;
- **using-git-worktrees** for isolated tasks with verified base and exclusive file ownership;
- **dispatching-parallel-agents** and rolling frontiers where 2+ genuinely READY independent work items exist; no agent theatre;
- **test-driven-development** (behavioral RED → GREEN → REFACTOR) for actual code changes;
- **systematic-debugging** before fixing unexpected failures;
- **requesting-code-review / receiving-code-review** and independent exact-tree evidence rather than worker success claims;
- **verification-before-completion** for every completion or PASS claim.

This handoff was critically challenged through six independent refinement lenses; apply the same to consequential future rulings:
1. **Time and provenance:** verify fresh main/PR, not stale 1fe7 or historical 7cb states.
2. **Actual user goal / reuse:** no further integration work is needed after fourteen confirmed merges; prioritise real usable retrieval evidence and state continuity.
3. **Authority and evidence classes:** source-only code/CI and H0 local diagnostic do not grant Gate, production or human-review PASS.
4. **Dependency and data safety:** preserve exact merge chain, 14-record backlog superset, registry identity and non-destructive worktrees.
5. **Adversarial failures:** unknown hook activation, symlink/PTS/decision refusal, unexpected CodeScene material issue, xfail misclassification, private-data leakage.
6. **Independent acceptance and clear next action:** separate GitHub-verified tree from locally reported test suites; keep the living handoff updated after final terminal changes.

**Chosen handoff publication method:** a single new **dated standalone GitHub Markdown document in an isolated documentation branch with a draft PR**, preserving old handoffs and keeping canonical main untouched. Rejected: using this chat as the sole memory; overwriting historical handoffs; writing directly to protected main for convenience; marking a documentation commit as a fresh product certification. This handoff is durable orientation, not a new task grant.

## 7. The new ChatGPT's first response after opening this document

1. Read this file completely and verify live **main** and #297. If they remain **8fc4569b... / merged**, say the **14 authorized PR merges are complete** and no integration remains. If main advanced, inspect the later changes before proposing any task.
2. Identify that source-only GitHub CI (eight Actions) is observed, while post-all-merge full broad local tests, hooks, human relevance and future Gate readiness are **not** automatically verified.
3. In **short Turkish prose**, report VERIFIED accomplishments, important NOT_OBSERVED limitations and the **single next sensible task:** bounded independent global-state/handoff reconciliation, then revisit actual usefulness/human review evidence.
4. Continue technical advisory partnership with Codex via the **new** Brave conversation binding when the Owner uses that workflow; do not assume the old URL can be reused to reach the new chat.
5. Never ask the Owner to paste the prior 200+ messages or recreate old project prompts.

## 8. Essential links

- Repository: https://github.com/Centaurioun/video-intelligence-pipeline
- Current governing source: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/AGENTS.md
- Project reading order: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/INDEX.md
- Living state: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/01_CURRENT_STATE_AND_HANDOFF.md
- State maintenance protocol: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/STATE_MAINTENANCE_PROTOCOL.md
- Prospective Owner policy: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/15_2026-11-17_OWNER_DEVELOPMENT_SCOPE_AND_QUALITY_PROGRAM.md
- Final controller/registry merge: https://github.com/Centaurioun/video-intelligence-pipeline/pull/297
- Historic last product merge: https://github.com/Centaurioun/video-intelligence-pipeline/pull/304
- Previous ChatGPT handoff: https://github.com/Centaurioun/video-intelligence-pipeline/blob/7b6504ab6c1af88b7774dcc31e8f8f86ef551691/docs/project/2026-11-16_CHATGPT_HANDOFF_POST_RS01_MERGE_ALPHA_A00_CONTINUITY.md
- Superpowers methodology: https://github.com/obra/superpowers

**Final evidence rule:** this document's dated snapshot does not supersede **future live GitHub state or new Owner instructions**. Do not restart #297 work after its independently verified merge.
