# Video Intelligence Pipeline — ChatGPT Session Continuity Handoff (2026-10-14)

> **Audience:** the successor ChatGPT instance in this same Project, working with the user in Turkish.
> **Role:** durable, comprehensive session handoff and situational index; **not** a new authorization, executable Goal, acceptance receipt, override of frozen contracts, or claim of background persistence.
> **Snapshot date:** 2026-10-14. The active Codex Coordinator can progress after this snapshot. Reverify live facts before conclusions or interventions.
> **Publication:** isolated documentation branch `docs/chatgpt-session-handoff-20261014`, separate from canonical `main` until independently reviewed and explicitly approved for merge.
> **Evidence legend:** **GITHUB_VERIFIED** = fetched or compared in this ChatGPT session; **USER_RELAYED** = exact user-provided Coordinator report or screenshot, not independently verified live; **HISTORICAL** = accepted within its period/scope; **PENDING** = a decision or verification has not been established; **NOT_OBSERVED** = information not available; **INFERENCE** = reasoned recommendation, not evidence.

## At-a-glance: what is happening now?

**GOAL STATUS:** A new bounded **execution** Goal, *not* another audit, was actually started in Codex. Five pre-existing native H3 roots (A03, A05, B05, E02, F03) accepted concurrent second READ_ONLY turns; do not restart or duplicate them. No exact code-write, task acceptance or downstream-unlock result was observed in this ChatGPT session. **USER ACTION MAY BE PENDING:** E02 asks whether to reject unpaired Unicode surrogates at its decision boundary; recommended UI option 1, not yet reported selected. **NEXT CHAT ROLE:** read live user update, decide that concrete question if still pending, otherwise assess new Codex results. Never assume a stale screenshot reflects the current state.

## 0. Your first response in the new ChatGPT chat

Continue the user's existing conversation rather than restarting a consultancy. Read this document, then follow `docs/project/00_PROJECT_CHARTER.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`, `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md` and `docs/project/STATE_MAINTENANCE_PROTOCOL.md` on current canonical GitHub `main`. Verify current GitHub SHA and current relevant repository authority. Distinguish this snapshot from live Codex progress. Do **not** tell the user to repeat information here, launch new workers as a side effect, or propose a new broad Goal by reflex. Ask the user what happened after the last screenshot if needed; usually analyze their next message directly.

The user primarily communicates in **Turkish** and wants technically rigorous, practical, decisive answers. Write ready-to-copy **English Codex Goal/steer** messages when requested. Prefer **one complete and actionable prompt**, not serial cycles of “ask old Coordinator → summarize → new prompt.” The user values fast genuine **parallelism**, autonomous remediation and rolling-frontier refill; rejects serial instance scheduling, duplicated audits, artificial task creation and repeated owner questions for routine engineering. Challenge false success claims and protect immutable Git evidence.

### Immediate attention — latest observed interactive Codex question

**USER_RELAYED SCREENSHOT (last observed, not a live query):** the active Coordinator reports five pre-existing native roots accepted continuation messages and started their second read-only turns **before it waited**. Their isolated worktrees were bound to the authorized base; A05 remained detached and not write-admitted. The E02 independent review found a **contract conflict**:

> “E02 review found that v1.2.3 uses strict UTF-8 while the current identifier validator accepts Python strings with unpaired surrogates. Which versioned contract behavior should be required? This gates only E02 design acceptance and later synthetic-only implementation; independent lanes continue.”

The Codex UI presented:
1. **Recommended:** “Reject non-scalar Unicode input at the decision boundary.”
2. “Revise canonical encoding to support escaped surrogate values.”

**PENDING OWNER CHOICE at last observation.** The user did not state a selection in this conversation. Technical recommendation, subject to exact frozen contract and security review: choose option 1 (strict UTF-8 / reject unpaired surrogate and all non-scalar identifier input at the decision boundary, fail-closed; ensure existing validator compatibility is handled explicitly with tests), not ad hoc surrogate escaping. Explain this if the user asks; do not assert the user already approved it. This choice gates **E02 only**. Other independent fronts should continue. F03 activity at that instant was labeled “Creating F03 resource lease”; do not infer a lease actually passed or measurement authority.

## 1. Mission, safety and project philosophy

Primary repository: https://github.com/Centaurioun/video-intelligence-pipeline
Superpowers upstream: https://github.com/obra/superpowers
Related mirror: https://github.com/openai/plugins/tree/main/plugins/superpowers

Build a local-first / selectively hybrid video-intelligence and editing-support pipeline for a large ballet/dance/music/performing-arts archive:

`source/archive → deterministic inventory/provenance → semantic useful-moment retrieval → source-native temporal refinement → measured PTS/frame evidence → human editorial decision → versioned edit plan → render/export → technical/editorial QC`.

Semantic/provider timestamps are **candidates**, never exact edit boundaries. Use source-native PTS/timebases; never derive VFR frame indexes with seconds × nominal FPS. Source media is immutable by default. Evidence classes: `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` is a state/availability marker, not a sixth class.

Gates:
- Gate 0: bounded local semantic visual retrieval vs transparent metadata baseline.
- Gate 1: representation/model/modality capability benchmark.
- Gate 2: reliability/scale mechanisms justified by measured workload/failure evidence.
- Gate 3: deterministic editorial refinement/edit plans/render/QC evidence.

Gate promotion, protected/archive execution, real media editing/export, provider/model calls/downloads, production authentication/authority and destructive repository operations always need separately sufficient explicit owner authorization. Ordinary engineering authorization does not confer them.

Execution philosophy: dependency-safe, adaptive, continuous **rolling-frontier** parallelism; disjoint worktrees and exclusive path writers; exact immutable candidate/tree SHAs, durable append-only handoffs, stale-base checks, independent review, bounded remediation; one controlled non-main integration path. Never create fake work to fill slots.

## 2. Verified repository state and canonical authority

**GITHUB_VERIFIED as of this handoff creation:**
- Canonical `main` HEAD: `1ae60a9b7f0860910b40780016b55ae4372ea874`.
- PR #79 **merged**: https://github.com/Centaurioun/video-intelligence-pipeline/pull/79 ; merge commit exactly `1ae60a9b7f0860910b40780016b55ae4372ea874`.
- Its exact reviewed candidate: `93bfd98b0c9f86266febe57d0099c04827256bb3`, independent owner-relayed disposition `ACCEPT_WITH_LIMITS`, zero blocking findings; formal GitHub review list was empty (owner-relayed external Codex review, **not** a platform GitHub “APPROVED” review).
- PR #79 changed only `AGENTS.md`, `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `.orchestration/remaining-work/CONTROLLER_START_HERE.md` and `docs/goals/vipv2-portfolio-controller-goal-template.md`.
- The merged policy is **NATIVE_PARALLEL_DISPATCH_REQUIRED** and **FRESH_NATIVE_THREAD_REQUIRED**. H3 independent workers use genuine native Codex `create_thread`, not H4 `spawn_agent`, serial `subagent-driven-development`, or historical `fork_thread`.
- `get_worktree_creation_status` resolves worktree-operation IDs, **not** pending `create_thread` `clientThreadId` keys; the policy explicitly forbids this misuse. A pending client key is never a native `threadId`; only a resolver whose schema expressly accepts that key may provide an attributable native ID. On ambiguity: BLOCK that lane, do not guess/retry or send/wait/read against the client key.
- Exactly verified worktree/project/branch/base/HEAD/ownership/lease before any write. Detached clean worktrees can be bound only by authorized serialized Worktree Admin; never fall back to dirty shared checkout.
- Actual observed overlap is required; five thread IDs alone do not prove concurrent engineering. Aggregate concurrency evidence goes in terminal Goal/milestone handoff; append-only dispatch-event schema retains per-lane fields.

Current authority order: explicit current owner decision > frozen architecture/governing contracts > approved design > approved implementation plan > task packet > controller ruling > worker discretion. A lower layer cannot enlarge higher authority.

Read current repository bootstrap on `main` before interpreting history:
1. `docs/project/00_PROJECT_CHARTER.md`
2. `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
3. `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
4. `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
5. `AGENTS.md`
6. `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
7. `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`
8. `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`
9. `docs/goals/vipv2-portfolio-controller-goal-template.md`

The first four main handoffs include historical notices; current immutable Git and frozen records win on conflicts. This handoff documents this session; it is not a substitute for live Git inspection. **Remote Git absence** of reported local-only commits is not proof that the local Git objects or test receipts do not exist. Prefer exact local worktree inspection by the active Coordinator for those identities.

## 3. Critical: TWO DISTINCT control-plane/Atlas universes

**Do not merge or conflate these.**

**(A) Remaining-Work Execution Atlas:** `.orchestration/remaining-work/atlas/atlas.json`; contains **33 H3 nodes**, A through G in the canonical main snapshot (main had 18 VERIFIED / 3 READY / 1 VERIFY_READY / 11 PLANNED at last inspection). A separately reported **local controlled branch** has a 57-total-node Atlas, with 19/33 H3 VERIFIED, A03/A05/B05 PARKED, E02/F03 DIRTY_BY_CONTRACT_DELTA, 9 PLANNED, **zero implementation READY**, as of the reported `1c33…` tree. Source version/snapshot matters; main's stale Atlas status is not authoritative for that local controlled Goal. H3 execution is governed by exact Frozen Cores, overlays, grant and lineage, not chapter order.

**(B) Separate VIP V2 v0.4 dual-executor 28-node DAG/Portfolio:** `.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json`. **GITHUB_VERIFIED main manifest**:
- `control_plane_state = NON_OPERATIVE_DOCUMENTARY_CONFIGURATION`.
- `atlas.node_count=28`.
- `atlas.dag_recorded_status=REVISED_CANDIDATE_AWAITING_INDEPENDENT_REVIEW`; `dag_later_independent_acceptance=NOT_OBSERVED`.
- `frontier.ready_authorized_nodes=[]`, `frontier.active_workers=[]` (manifest snapshot, not proof that no unrelated Remaining-Work Codex worker exists).
- Task0/Gate B dependent work blocked; plan-register planning base does **not** confer task-dispatch authority; no hidden automatic activation.
- Pin/source identities and exact blob checks live in `docs/goals/vipv2-portfolio-controller-goal-template.md`; source-ref `docs/vipv2-dual-executor-portfolio-owner-intent-20261012` and pinned commit `2ea14e17ca9795ab3dcf703d3652f20814afc98e`.
- A v0.4 architecture review `ACCEPT_WITH_LIMITS` does not by itself mean owner architectural approval or independently accepted DAG JSON.

The active five-lane recovery Goal is intended to continue the **Remaining-Work Atlas** under its existing authority. Do not claim it activates the separate nonoperative 28-node DAG; do not invent another Portfolio/H0 or replay historical Root.

## 4. Historical accepted baseline vs current work

**HISTORICAL, verified in repo:** terminal controller `a81104f47667a7f9ee1f47a86e1bfe711bfa2dd4` (tree `5fd36ed4bdc5a3b1dd2b45520531b0ce2e0c26f5`), with **33/33 H3 VERIFIED** for the **previously authorized local-first/synthetic scope**, and separate G03 area handoff `988b8790cc45ad1c1093f0d1ebbae15ab0716f38` (tree `430f692a8c6ff3ff4c2fa68f12c056a636de89bd`). Historical G02 product candidate `e956722a0fc2109eb4651ce728e919e691162511` (tree `2996b4cca1164ba7b145145dbfe0b908a1010f82`) was adopted through PR #57; its commit subject is “Repair G02 Gen006 persisted refinement fixtures.” Do not confuse Git ancestry of separate controller/area refs with `main`. PR #58 preserved inventory/strategy, not a general destructive-cleanup grant.

Historical VERIFY 33/33 **does not** transfer automatically to changed source ancestry, consumed-contract fingerprints, later overlays, current core bytes, provenance receipts or new task grants. Some nominal same-version core files contain **different normative bytes**. Neither a dirty Atlas label nor an assistant's report is sufficient for adoption. No generalized product/benchmark/Gate production readiness follows.

## 5. Last known local execution state (user-relayed; verify before action)

Local controlled source, last reported:
- Worktree/branch: `codex/vipv2-control-plane-integration-20261014`
- HEAD: `1c33d1f84c203803ea21cdd4ddaa0cffad403c15`
- Tree: `0c6fc3cccf3f3ae30df8c01d5efd1904f4d737ce`
- Clean at report, stage `RECONCILED_NO_CURRENT_READY_FRONTIER` before current new Goal started; its state may already have advanced.
- Five open Problem records:
  - `.orchestration/remaining-work/runs/H3-A03/problems/H3-A03-LAUNCH-LINEAGE-001.json`
  - `.orchestration/remaining-work/runs/H3-A05/problems/H3-A05-SOURCE-001.json`
  - `.orchestration/remaining-work/runs/H3-B05/problems/H3-B05-DEP-001.json`
  - `.orchestration/remaining-work/runs/H3-E02/problems/H3-E02-CORE-001.json`
  - `.orchestration/remaining-work/runs/H3-F03/problems/H3-F03-CORE-INPUT-001.json`
- Shared different checkout: `integration/h3-a07-verified-adoption-20261005`, HEAD `98ce26c71cb0776027a3431d18df27bedcb3ffff`; **dirty**, including conflicting uncommitted Atlas/controller files. Never clean/reset/move it. Treat those records as supplementary evidence, not current controlled adoption.
- User-relayed local `main` remained at `49da45ed…` while remote `origin/main` was at `1ae60a9…`. 447 dirty entries in an earlier main worktree prevented safe fast-forward; do not force synchronization. PR #79's remote advancement was intentional.
- This ChatGPT session could fetch some later candidates from GitHub but **could not independently fetch the local controlled HEAD `1c33…` or every local design commit**. Treat remote absence/404 as NOT_OBSERVED, not proof the local object does not exist.

### Most recent active Goal — actually underway, not another proposed Goal

The user pasted the comprehensive English **“OWNER EXECUTION GOAL — Continuous Parallel Recovery and Autonomous Frontier Advancement”** into Codex, with 13 sections. Earlier successive *read-only Owner Decision Packets* were historical diagnostics, not a current instruction to stop; do **not** tell the user to launch the entire Goal again just because you see an older BLOCKED report.

The Goal:
- Starts **five separate native roots A03/A05/B05/E02/F03**, or safely **resumes eligible existing roots** with same identity/worktrees instead of manufacturing duplicate threads.
- All initial turns READ_ONLY and concurrently started before waiting; writes only after independent current authority/base/lease/exclusive-path checks.
- A03 and A05 prefer pre-existing verified candidates/evidence; B05 diagnoses the adoption verifier rather than reimplements the feature; E02 reviews exact v1.2.3 contract and existing race fix before gated local implementation; F03 reconciles six inputs and a synthetic-only documentary successor.
- Automatically re-evaluates and dispatches *all truly READY* downstream tasks immediately after each verified acceptance; does not wait for all five initial roots:
  - A03 → A04 → A05 → A06 → A07
  - B05 → C05 (current v1.0.1) → D02 → D05
  - F02 → F03 (subject to gates)
  - E02/E03 exact consumer/dependency reconciliation
  - G01 → G02 → G03 **only** after all required A07/B05/C05/D05/E05/F03 and review predicates pass.
- Continuous BUILD/VERIFY/REPAIR, adaptive concurrency, serialized shared Atlas/integration writer; no fake tasks.
- Autonomous ordinary technical remediation, exact receipts, systematic debugging/TDD/independent review, no recurring owner requests for routine steps.
- New owner-level design/contract/gate changes remain hard gates; block only dependent lane, continue all others.
- No canonical-main write, remote push, destructive Git, protected media, model/download/provider, production authority, unauthorized measurement/Gate promotion.
- Controller live-loop only; **NOT** an independent persistent scheduler after its turn ends.

**Last Codex screenshot — USER_RELAYED:** Active ~6–7 minutes into execution, five *existing* native roots accepted continuation messages and started second read-only turns before the coordinator waited, isolated worktrees bound to assigned base SHA/tree. **Do not claim all five have verified native ID evidence from this screenshot**: the Coordinator did not display thread IDs in the provided image. Its claimed worktree verification and native status are reports until exact IDs/worktree evidence are read. A05 detached/READ_ONLY. E02 strict UTF-8 vs Python unpaired-surrogate owner question appeared. Coordinator was working on an F03 resource lease. **No later terminal handoff, actual root IDs, source writes, accepted candidate or newly unlocked task were independently observed here**. The screenshot is not a claim the Goal completed.

Successive prompts drafted during the chat evolved from read-only audit packets to fully authorized parallel execution. The last 13-section Goal is the applicable one. Avoid sending more broad Goals while current Codex runs; prefer a **small targeted answer/steer** to an actual blocker.

## 6. Five active recovery lanes — exact identities and dispositions

These are **USER_RELAYED** detailed technical packets plus GitHub cross-checks noted below. Always re-read current authoritative Problem, candidate, receipt and branch before use.

### A03: candidate reuse and source collision

- Preferred *later* candidate `e37cdf509823add860fa2eb0d64b68a94ee1fba1`, tree `01a17a500283c5f50f3545aba02ff3df49a064f2`; **GITHUB_VERIFIED** commit exists. `49b62f27fa70f499fac3cab3c3c9dded1054bd2a` is an exact A02 ancestor of `e37…`: GitHub compare `status=ahead`, zero behind.
- Review/test evidence **reported**: 7 focused + 148 full tests, independent exact review `NO_FINDINGS`; acceptance receipt reportedly exists outside controlled Atlas. Verify SHA/tree and receipt attachment.
- GitHub compare check: https://github.com/Centaurioun/video-intelligence-pipeline/compare/49b62f27fa70f499fac3cab3c3c9dded1054bd2a...e37cdf509823add860fa2eb0d64b68a94ee1fba1 .
- Older historical A03 candidate `db7b5c665e985727913f991621b105f5ac5a615e` is a separate source line; do not substitute.
- Three exact conflicting A03 path/blob identities against earlier `main`. Need controlled, bounded, **forward-only** materialization with versioning and independent verification, not arbitrary blob choice or repeat feature work.
- When accepted in controlled Atlas, evaluate A04 promptly. A04 itself requires exact receipt/base/admission checks.

### A05: two evidence-seal files, A05 output interpretation

- Preferred candidate `805dfc07c5813a44d2ae211622f59edc3bf3f704`, tree `4f9437b53f99e53d73a7678a863c812f5e59b23a`; **GITHUB_VERIFIED** commit exists.
- Reported receipt: 346 focused tests and `code_review: PASS`; exact A04 `56e6…` ancestor reported (not independently verified by this ChatGPT).
- Two files `macos_stage_b_evidence_seal.py` and `test_evidence_seal.py` are within A05's authorized write domain. Historical overlay `expected_output_paths` conflicts with `inherited_inputs_present: true` and a Problem that expects them from A04.
- **Owner direction already given:** treat them as **A05-generated outputs**, *conditional on governing Frozen Core/deliverable compatibility*, no fabricated A04 origin. Version forward-only clarification/independent review as necessary; if higher frozen authority truly requires inherited A04 input, hold that lane for exact owner decision.
- Keep dirty shared A05 worktree untouched. A05 adoption still depends on accepted current A04 and exact lease/ownership.

### B05: reviewed source candidate; Atlas verifier provenance bug

- Preferred later candidate `31c195f1437815b351a5a555927c9edf7a2fc4f1`, tree `386c3cdd5ad14fa79632ddcb123d64dace3604f4`; **GITHUB_VERIFIED** commit exists.
- Required B04 `73959e08ce962d9d21d294b29a703afc69e54009` is an exact ancestor: **GITHUB_VERIFIED** compare `status=ahead` zero behind. Older candidate `7daf80e7acac7ef33ff5958dde753415992e578f` fails current ancestry and must not be mistaken for `31c…`.
- Candidate source/test/review: **reported** 27 focused tests and independent feature review `PASS`.
- Adoption preparation reportedly failed: `ADOPTION_PREPARED_VERIFIER_CONSTRAINT_UNRESOLVED` / `NOT_PUSHED_BLOCKED_ATLAS_VERIFIER`. The verifier attributes unchanged coordinator contract provenance to an earlier source revision. An uncommitted dirty Atlas labelled B05 VERIFIED contradicts that failure and cannot be trusted.
- **Owner already authorized a narrowly versioned verifier correction**, allowing a proven unchanged, attributable coordinator contract to retain its exact prior source revision **only if exact blob and frozen fingerprint match**, and while requiring B04 ancestry, rejection of changed/unattributed blobs, full source attribution and existing security guarantees. Debug first, RED-GREEN-REFACTOR tests (positive and negative), independent review, run actual verifier; no bypass.
- When accepted B05, evaluate C05 current **v1.0.1** (historical **v1.0.4** candidate is incompatible), then D02 → D05. Also removes only **one** prerequisite from G01/G03.

### E02: normative bytes, integrated race fix, v1.2.3 review and Unicode open choice

- Historical candidate `e18984fb747b1afba81bbd9eedf6c934aa47d240`, tree `21804c960b27bd7a6e0102b0e965e4fa96bf6270`. Its version-labelled v1.0.1 normative core SHA-256 starts `014187b9…`; controlled current same-label v1.0.1 core starts `f545fe1b…`. Same version string ≠ same contract; historical VERIFIED label is inconsistent, not transferable.
- Proposed versioned v1.2.3 design commit `731703170e26a251e455ab6b0df27fda824ffd3b` was reported locally, not fetched from remote during the last ChatGPT checks. Exact design core.md Git blob reportedly `54115009ebfd1b4db1f13f250da597d806d875c5`; SHA-256 `0df2b977ba68334ff72517829058b3c9e7bf8d3805a5bc1af28bc9da17c3debd`.
- Independent v1.2.3 design review `ACCEPT_WITH_LIMITS` was **reported by earlier Coordinator** but its **durable exact-byte review receipt was missing from clean controlled branch**. Later independent review now spotted strict UTF-8/non-scalar Unicode mismatch; thus **DO NOT assume v1.2.3 final design accepted**.
- Concurrency/decision-save race fix already integrated in controlled source/test (various reported commits `8565eb5c…`, `744d3444…`, test `007f33b02…`). Do not start another speculative “fork_thread race” repair; `fork_thread` (history copy) and concurrent decision-save fork are unrelated. Exact independent review of current integrated source/test bytes was still missing. Reported review of different candidate `7d79ad…` cannot be silently transferred.
- Conditional source work granted by latest Goal **only after exact design independent review + applicable explicit owner design acceptance**: fail-closed deterministic decision context, injected verifier boundary, synthetic/test-only mocks, TDD and independent review. No real human auth, provider/trust bootstrap, operational grants, production authority or Gate promotion.
- **Latest open owner question** described in `0`: strict UTF-8 contract vs Python unpaired-surrogate handling. Recommended fail-closed reject non-scalar at boundary, but pending user's choice. If selected, ensure the contract specifies rejection before signing/canonical serialization, deterministic error semantics and negative regressions for lone high/low surrogates; independently review cross-runtime canonicalization. No silent change of existing frozen contract. Other lanes must not wait.
- Existing E03 may already be VERIFIED but should be reconciled against E02's exact consumer identity without automatically rewriting E03.

### F03: Gate-2 input vector and documentary v1.1.0

- Historical candidate `c9973e1e59217c0b51d52d58422d8908219e2a77`, tree `99676eb6187809ce28ae7829b19246e52288caec`, source commit `88bff2…`; incompatible with current exact F02 `4c182b…` ancestry and current Gate-2 input bytes.
- Reported six required source identities: **four changed blobs** (decision `83e2260d…`, verify `9fa4a0ef…`, CLI `4e79a1b7…`, disposition schema `b0d87817…`) and **two absent** `src/gate2/experiments.py`, `src/gate2/discrimination.py`. Do not conjure the missing inputs.
- A reviewed synthetic-only documentary successor `v1.1.0` reportedly at commit `ba44ee76215bc62df2c61933d11c957a56601c2f` with `ACCEPT_WITH_LIMITS`; not available via remote GitHub fetch during this conversation, so reverify locally. Adoption is **documentary only**, not measurement approval.
- Invariants `production_eligible=false`, `gate_promotion=false`, `mechanism_adopted=false`.
- Separate **F01 independent `REVISE`** finding, F02 lineage, exact preregistration, eligible synthetic measurement grant, fresh `HEAVY_CPU` lease and independent reviews gate any later measurement; the Goal itself does NOT confer new measurement authority. “Creating F03 resource lease” was a progress label, not lease success.
- G01/G03 require many other A/B/C/D/E predecessors.

## 7. Directed downstream task graph / automatic dispatch

Canonical 33-H3 Atlas has A01–A07, B01–B05, C01–C05, D01–D05, E01–E05, F01–F03, G01–G03 (not an H3 H chapter on main at last check). Discover current Atlas before assuming an H area or unseen tasks.

Recorded key dependencies:
- A03 depends on A02; A04 on A03; A05 on A04; A06 on A05; A07 on A06.
- B05 on B04.
- C05 on C04 **and** B05.
- D02 on C05; D05 on D02, D03 and D04.
- F03 on F02; F02 on F01/C04/E05 in main snapshot.
- G01 on A07, B05, C05, D05, E05, F03.
- G02 on G01.
- G03 on G02 plus HARD_VERIFY_DEPENDENCY checks for A07, B05, C05, D05, E05 and F03.
- E02 on E01; E03 on E01/E02; E04 on E03; E05 on E04. Current local status may differ.

**Goal's central scheduler rule:** after EACH verified accepted task/review/receipt/Problem disposition, recalculate all READY predicates; dispatch new independent native H3 roots immediately under grants, isolation and leases. Do not wait for all initial five; keep BUILD/VERIFY/REPAIR overlapped. Do not promote a task because it is “next” without actual exact checks. Review another running root independently; release/refill capacity when useful. Never duplicate already accepted work.

## 8. Superpowers use: trigger-based, not mechanical

Use installed Superpowers skill contents/current tool schemas, especially:
- `using-superpowers` — entry/routing.
- `brainstorming` — **new** architecture, behavior, interface, normative-contract decision; approval before implementation. Do not reopen frozen decisions without cause.
- `writing-plans` — after approved design for executable multi-step plan.
- `using-git-worktrees` — use verified native isolation first.
- `dispatching-parallel-agents` — genuinely independent shards; for H3 the repository additionally **mandates native `create_thread`**, not H4 `spawn_agent`.
- `systematic-debugging` — reproduce failures/root cause before changes, especially B05 verifier.
- `test-driven-development` — any feature/bugfix/refactor/behavior change: observed RED, GREEN, REFACTOR.
- `requesting-code-review` / `receiving-code-review` — independent exact candidate review, respond by checking claims against source.
- `verification-before-completion` — fresh commands and evidence before any VERIFIED/completion claims.
- `finishing-a-development-branch` — branch completion within approved integration choices; this Goal does NOT authorize main/remote write or destructive cleanup.
- `writing-skills` — only when actually creating/changing skills.

Superpowers stock `subagent-driven-development` is **not** the default H3 scheduler even though its own skill reference recommends it in other contexts. User project authority `AGENTS.md` supersedes this for the native execution portfolio. Codex skill reference may discuss V2 `spawn_agent`/`wait_agent`: those are in-process H4, NOT H3 `create_thread`/`wait_threads`. Do not assume native workspace client-key resolver exists.

Six-cycle iterative refinement was requested for creating THIS handoff; its self-check is recorded below. No external reviewer or runtime test has been implied by it.

## 9. Communication patterns and human-in-the-loop boundary

The user wants to send only essential decisions, not nurse the Coordinator with serial prompts. If active Coordinator asks a legitimate design/owner choice, analyze alternatives and recommend a bounded selection; do not reopen all five Problems or resend 13-section Goal.

If a screen shows a pending Codex “Question”, say precisely which area it gates and whether others continue. The current E02 Unicode question gates E02 design only. Suggest the selected UI option in plain Turkish and, if useful, a one-paragraph English justification to send. Do not claim to have clicked an option.

For future state checks, use:
- **User's actual live Codex report/screenshot** → strongest evidence of *what UI reported*, but not independently verified Git state.
- GitHub/ref/object comparisons and local immutable receipts → source and contract attribution.
- Exact current controller/worktree verification → authority to promote a task.
- Do not silently treat a worker success summary as accepted.

Never infer authorization from “make it automatic.” Autonomy covers routine engineering inside already approved boundaries, not owner architectural/gate changes or external production actions.

## 10. Project-wide “do not” list

- Do not alter canonical `main` during planning or without explicit owner approval.
- Do not push remote branches/PRs for Codex product changes without separate authorization.
- No `git reset --hard`, `git clean`, `push --force`, reflog expiration, worktree/branch deletion, pruning recovery objects or dirty-shared-checkout cleanup by inference.
- No protected archive, model downloads, provider/cloud model calls, network egress beyond separately approved evidence retrieval, production edit/export or real-human authority activation.
- No Gate promotion, benchmark-winner adoption or claims of measured VFR frame accuracy from nominal FPS or semantic timestamps.
- No silent “same version means same core” acceptance, “33/33 historical means current V2 complete,” or treating draft documentation as dispatch authorization.
- No untrusted arbitrary tool-argument guesses for `create_thread` or `get_worktree_creation_status`.

## 11. What the successor ChatGPT should do NEXT

1. **First:** check the user's next message. If it concerns the pending E02 strict-UTF-8 question, recommend option 1 (reject non-scalar Unicode at decision boundary) with explicit fail-closed rationale and versioned review/tests, while stating owner must select it in Codex.
2. If asked “is the Coordinator progressing?” read new screenshot/live report and verify whether five native roots actually overlap, which lanes moved, whether A03/A05/B05 accepted and whether downstream A04/C05 were dispatched. Last observed: five second read-only turns started concurrently, **not** acceptance.
3. If asked to unblock a new Codex question, give only precise targeted decision and continue other fronts; do not initiate more long round-trip read-only audits.
4. If asked to publish or merge this handoff PR, independently review the exact branch/head, check no product/control-plane modifications, and seek explicit merge authorization if not already granted. This handoff publication alone is not canonical-main promotion. The branch URL is https://github.com/Centaurioun/video-intelligence-pipeline/blob/docs/chatgpt-session-handoff-20261014/docs/project/2026-10-14_CHATGPT_SESSION_CONTINUITY_HANDOFF.md . Treat it as a **dated snapshot**, not a living controller ledger.
5. If asked for a new Goal after current Goal TERMINAL, verify current branch and ledger first; reuse all accepted evidence. Prefer one well-scoped executable Goal and real native parallelism. Do not restart the same five workers without evidence that previous ones actually terminated.

Useful snapshot links:
- PR #79 native parallel policy: https://github.com/Centaurioun/video-intelligence-pipeline/pull/79
- Main project charter: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/00_PROJECT_CHARTER.md
- Living handoff: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/01_CURRENT_STATE_AND_HANDOFF.md
- Orchestration plan: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
- State maintenance: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/project/STATE_MAINTENANCE_PROTOCOL.md
- Native protocol: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md
- Existing VIP V2 28-node manifest: https://github.com/Centaurioun/video-intelligence-pipeline/blob/main/.orchestration/portfolios/vip-v2-execution-portfolio-20261009-v1/manifest.json

## 12. Handoff creation — six-pass iterative refinement checklist

The handoff author checks these six dimensions before publication; this is **self-review**, not a fabricated independent acceptance or Codex runtime verification:

1. **Intent and user experience:** One short next-chat link prompt, Turkish continuity, no redundant owner questions.
2. **Evidence accuracy:** Mark GitHub verification separately from user-relayed local/Codex snapshots; preserve uncertainty and exact immutable SHAs.
3. **Authority conflicts:** Separate 33-H3 Remaining-Work Atlas from nonoperative 28-node VIP V2; distinguish older terminal 33/33 historical evidence from current acceptance.
4. **Execution correctness:** Five concurrent native roots, conditional write admission, correct pending thread lifecycle, per-task ownership and nonstop readiness refill.
5. **Security/hard gates:** Preserve owner design gates, immutable sources, no production/model/provider/Gate/destructive Git expansions.
6. **Continuity/operability:** Latest screenshot and E02 owner question, current unresolved Problems, per-lane SHA/contract details, first next action, repo links and verification instructions.

**End of dated handoff snapshot. For all mutable facts, fetch live GitHub/Code Coordinator evidence before making a new claim.**
