# ChatGPT Continuity Handoff — Post-Alpha Retrieval, VDF Experiment and GitHub Reconciliation

**Prepared:** 2026-11-15 (Europe/Istanbul). **Purpose:** allow a new ChatGPT conversation to continue without replaying the long prior conversation.
**Authority:** orientation/continuity document, not a new implementation grant, Gate promotion, or merge authorization.
**Canonical repository:** https://github.com/Centaurioun/video-intelligence-pipeline (PRIVATE).
**GitHub state verified during preparation:** canonical main = **cbf07d575e12eb39765d8e5b7cbe758021c130fe**, the standard merge commit of PR #270. This is a snapshot, not a promise about future main. Re-verify when opening a new conversation.
**Related execution brief:** [VDF 130-video empirical experiment](2026-11-15_VDF_130_VIDEO_EMPIRICAL_EXPERIMENT_BRIEF.md).

## 0. How to resume (READ FIRST)

The Owner is continuing a conversation about the local-first Video Intelligence Pipeline (VIP), a performing-arts video retrieval/indexing and editing-support project. Their immediate concern is to keep the alpha outcome and subsequent experimental evidence durable, understand what is already merged, and run an evidence-rich comparison with Video Duplicate Finder (VDF) on 130 ballet files. Do not launch unrelated work simply because older roadmaps contain it.

1. Read this handoff, then re-read repository **AGENTS.md**, **docs/INDEX.md**, **docs/project/00_PROJECT_CHARTER.md**, **01_CURRENT_STATE_AND_HANDOFF.md**, **02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md**, and **STATE_MAINTENANCE_PROTOCOL.md** on live main.
2. Verify live main, the alpha branch, PRs #269–#272, new VDF-related branches/PRs, and any new terminal experiment report BEFORE asserting current status.
3. Distinguish **VERIFIED_GITHUB**, **OWNER_REPORTED**, **HISTORICAL_EVIDENCE**, **NOT_OBSERVED**, **PROPOSED**, **BLOCKED**, and **DEFERRED**. Do not launder an old agent statement into independent current proof.
4. Be concise and action-oriented with the Owner. Prefer a complete, paste-ready Codex prompt when delegation is appropriate. The Owner has moved from Antigravity to Codex because of Antigravity allowance limits.
5. New ChatGPT should not assume it can access the Owner's local Mac paths. Codex/Antigravity may have local filesystem access; repository GitHub links are the shared long-term memory.

## 1. Owner goal, style, and working preferences

- The Owner urgently wanted a **usable single-video alpha**, not another endless beta/feature-expansion cycle. They established an explicit Alpha Feature Freeze on 2026-11-14 to finish only A00–A06 and AC-01–AC-07. They subsequently **accepted the authentic SigLIP2 Base single-video alpha** despite transparently documented retrieval limitations.
- Post-alpha they authorized studying SigLIP2 SO400M, the three-model benchmark, and selectively using additional videos. This did **not** automatically promote Gate 0/1/2/3, make a model winner, or authorize arbitrary unrelated features.
- They dislike repetitive approvals, excessive bureaucracy, endless planning, duplicated subagent work, unproductive CodeScene/GitGuardian blocking, and assistants confusing historic planning work with a finished product.
- They want actual measured experiments rather than endlessly assessing external repos theoretically. Specifically, they want to **run VDF** on the 130-video archive, store every available score, thresholds, comparisons, JSON+CSV, high-resolution visual evidence, and publish derived evidence to the PRIVATE VIP GitHub repo.
- They want GitHub to contain durable reports, visuals, exact commits, clear statuses, and reproducible instructions, so a fresh chat can resume without a manual ZIP upload.
- They are willing to have separate Codex sessions/subagents work on genuinely independent work, with exclusive writer ownership. Superpowers skills are trigger-based; use brainstorming for architecture, TDD for code changes, debugging for tool failures, independent review before claims, and six explicit refinement cycles when requested.
- The Owner prefers a candid, technically rigorous, critical evaluation. Challenge speculative ideas, but avoid delaying an explicitly authorized bounded experiment with redundant theory.
- Owner said all 130 videos are **distinct recordings**, including some extremely similar ballet sequences; do not relabel them duplicate footage based on mere visual resemblance. Their prior originals were much larger and the current HEVC MP4s are compressed/transcoded versions intended for the project; the current MP4 files are the tested source revisions.

## 2. Immutable architecture and evidence discipline

Source media is immutable by default. Canonical source identity/provenance is not a path, UI group ID, vector ID, provider ID or VDF group ID. The pipeline is:
source/archive → deterministic inventory/provenance → semantic candidate retrieval → source-native temporal refinement → measured PTS/frame evidence → human editorial decision → versioned edit plan → render/export → technical/editorial QC.

Evidence classes: **MEASURED, MATCHED, VISUALLY_OBSERVED, AUDIO_OBSERVED, EDITORIAL_INFERENCE**. **NOT_OBSERVED** is a state/availability marker, not an evidence class. Semantic similarity/model timestamps yield **POINT candidates**, not measured source-native cut start/end. For VFR never infer frame coordinates from seconds × nominal FPS. Preserve Gate boundaries, authorization, immutable source identities, report digests, and model/semantic-space identities.

Gate 0 = diagnostic improvement over metadata baseline; Gate 1 = representations/capability benchmark; Gate 2 = reliability/scale; Gate 3 = editing/QC. The source repository's Gate dispositions remain authoritative; alpha acceptance does not automatically change them.

## 3. VERIFIED live repository and PR state (2026-11-15)

- **main:** cbf07d575e12eb39765d8e5b7cbe758021c130fe.
- **PR #266:** MERGED 2026-11-13; merge commit f581d4001e31d9b7730bdee561d786c69cfc0750. Product-completion integration. PR-head CodeScene failure was accepted by Owner as a one-PR maintenance exception; GitGuardian incident 40049386 was closed by Owner as a false positive and is advisory/non-blocking by Owner policy. Neither failure should be rebranded as an original PASS.
- **PR #267:** MERGED 2026-11-13; merge commit 1ee07c65215aa94e1ca0e236597fc6aaa00b662b. Post-#266 handoff reconciliation.
- **PR #269:** **MERGED** 2026-11-15 04:54 UTC; head 144d5199dcfd45ca44aca6ec0a2022e28b6350be, merge commit **b29b8f8da3cf25dfa30388044f223eb83dbaee0a**. Published post-alpha evidence registry.
- **PR #270:** **MERGED** 2026-11-15 04:57 UTC; final head **fd97b6a07f47e78e0387be65a389840c0a25356e**, merge commit **cbf07d575e12eb39765d8e5b7cbe758021c130fe**. Published corpus visual triage, provenance, Owner's transcoding clarification and a unified five-study registry.
- **PR #271:** **OPEN**, not merged at check; head **5c45fae6b2e863cdb3e12dcd372e70a8d7a33dcc**. 21-file VDF/upstream code-reuse static audit: https://github.com/Centaurioun/video-intelligence-pipeline/pull/271.
- **PR #272:** **OPEN**, not merged at check; head **bee7a6a37c2ff767406ab46393321ae1726670c5**. Static audit of the other 14 historically studied, TwelveLabs-related upstream repositories: https://github.com/Centaurioun/video-intelligence-pipeline/pull/272.
- Many older unrelated draft PRs remain open; do not infer they are approved or on the current critical path.
- **IMPORTANT CORRECTION:** End-of-conversation Codex status said PRs #269/#270 were BLOCKED by native review-tool problems. They have **since merged**. The old review blocker is historical, **not an active #269/#270 task**. Do not reattempt their merge or index-conflict fix.
- The current main handoff file **01_CURRENT_STATE_AND_HANDOFF.md** still has a prominent stale 2026-11-14 main anchor and older Alpha Freeze emphasis; treat those as historical until reconciled against this fresh GitHub observation.
- Exact PR/branch state may change after publication; re-verify via GitHub before acting.

## 4. SigLIP1/V1 and accepted SigLIP2 Base single-video alpha

- Historical SigLIP1 v1 engineering preservation/ref exists; M3 real one-video SigLIP1 receipt is **PASS_WITH_LIMITATIONS**, executed code SHA **5e5006f628569a79bbef6a972f2e8ffe77e3a6c3**. Do not claim later refactors re-ran that real media or that SigLIP1 vectors must migrate into SigLIP2.
- The Owner explicitly accepted the **authentic SigLIP2 Base single-video alpha** as the first personal-use product milestone. The test video was **/Users/yusuf/Movies/kolaj-1-uzun.mp4**, with reported immutable SHA-256 **3834a376ecdb0358377fbc62f914f651a21e8486f9a23c179b22a1b889fae139**, 841,521,389 bytes.
- Model **google/siglip2-base-patch16-224**, pinned revision **75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2**. Model-weight SHA-256 **612923381c76ec5a9bed335d1c48827e3f2e506ac31b044b63b2031fadee6a0b**; owner-local checkpoint (not published in Git).
- Accepted **tested application code SHA = addb7aa78ceb0a20582af286ef8824ca6022b20a**. Subsequent **documentation-only alpha branch HEAD = e9f793c97dd8cfb3a82587624441e5d4aba57ae1** (live alpha ref verified during this handoff).
- The alpha produced a persisted index from the one approximately 265.33 s video: **59 sampled frames** at 4.5 s policy, **768-D float32** vectors, **181,248 bytes** vector file, 59 thumbnails, native PTS/timebase **1/600**. Cold creation and fresh-process querying without video re-indexing were demonstrated.
- **AC-05 remains PASS_WITH_LIMITATIONS**: baseline natural-language ranking had wrong top results (studio Q1 true hits at ranks 7–10; relevant Q2 moments lower than some irrelevant shots). Do not relabel the baseline as an all-positive semantic quality result.
- **Strong IMPORTANT DISTINCTION:** The tested SigLIP2 alpha application code is **NOT an ancestor of verified main cbf07d575...** according to prior registry/handoff; its technical implementation remains on the alpha branch. Verify ancestry independently before claiming integration. There is no observed corresponding open alpha integration PR. This is a separate future integration decision, not proof that the Owner-accepted personal alpha was incomplete.
- Alpha receipt: https://github.com/Centaurioun/video-intelligence-pipeline/blob/e9f793c97dd8cfb3a82587624441e5d4aba57ae1/docs/receipts/alpha-candidate-acceptance-receipt-20261114.json.
- Alpha Mac runbook: https://github.com/Centaurioun/video-intelligence-pipeline/blob/e9f793c97dd8cfb3a82587624441e5d4aba57ae1/docs/runbooks/OWNER_MAC_CLI_RUNBOOK_SIGLIP2_BASE_ALPHA.md.
- Current main's alpha freeze/plan docs: docs/project/13_2026-11-14_OWNER_ALPHA_FEATURE_FREEZE.md and docs/project/14_2026-11-14_ALPHA_MUST_DO_AND_BACKLOG.md. These record the former scheduling scope; the Owner later accepted the alpha and authorized specific post-alpha experiments.

## 5. Alpha retrieval-quality investigation — historical exploratory evidence

The three-track Y1/Y2/Y3 diagnostic used that SAME video and frozen 59-frame index:
- **Y1:** model corruption, missing stage/city candidates, preprocessing mismatch were investigated; the stage/city frames existed but some semantically natural queries ranked them badly. Stage dark lighting and subject/action dominance were plausible contributors.
- **Y2:** 54 predeclared setting- and action-focused queries. Setting/architecture-focused wording substantially improved stage and city-square retrieval; syntactic negation was unreliable. E.g. strict stage P@1 1.0 and all 8 strict stage candidates within top 10 were reported for good setting descriptions, versus stage baseline P@10=0. Avoid treating this as generalization to unseen videos.
- **Y3:** examined sampling, contrastive reranking and alternative models. Dense sampling alone was not proven to repair semantic ranking. Unapproved runtime reranking and SO400M should not be reported as implemented.
- Study evidence is now linked on **main**, not only a Desktop ZIP, through https://github.com/Centaurioun/video-intelligence-pipeline/blob/cbf07d575e12eb39765d8e5b7cbe758021c130fe/docs/experiments/video-retrieval-evidence/INDEX.md.
- Historical query/candidate findings are **single-video exploratory** evidence, not a 3-model result, a Gate promotion, or a validated retrieval quality claim.

## 6. 130-video ballet corpus, provenance, benchmark readiness

- Folder: **/Users/yusuf/Movies/ballet**. Previous local read-only FFprobe inventory: **130 MP4s**, aggregate **3,105,175,664 bytes** and **6,466.177328 seconds** (107.77 min); all files probed, zero byte-identical pairs. These numbers are in the merged main registry and are historical measured results; recalculate if the archive changed.
- Owner confirms **130 distinct recordings**, none is a trim/re-export of another in the present collection. Some look extremely similar (same ballet pose/studio/choreography) but are different captures. Source-level perceptual/near-duplicate semantic relationships and shared recording sessions are not the same as byte-identity.
- Owner explains current MP4s were compressed/transcoded from much larger originals (possibly HEVC), to save space; image dimensions reported unchanged and perceived quality high. Exact original camera-file lineage/transcode settings are **NOT_OBSERVED**. All measurements apply to the current MP4 source revisions.
- Sparse triage extracted **3 PTS-attributed frames per source = 390 images** for local contact sheets. 8,385 unordered possible source pairs, but **not** all pairwise visually rated; do NOT claim exhaustive similarity testing from triage. A provisional 18-video candidate pool exists, not an accepted 6-development/12-holdout split.
- Session provenance is **NOT_OBSERVED**. Three *plausible* capture series were DJI (59), X-H2S (59), X-H2 (12); camera labels and filename sequences do not prove independent sessions. Owner cannot reconstruct dates/events/sessions and does not see that metadata as crucial to simple video indexing.
- Under the repository's then-current Gate 0 experiment contract: duration and 130 current source revisions suffice, but ≥3 independently established sessions and 2 independent human relevance reviewers were not satisfied. Gate 0 remains **BLOCKED_PREREQUISITE** for that particular formal experiment, unless an explicitly approved successor design changes it. Gate 1 three-model benchmark is **not started**, and the 18-video pool is not a frozen 6/12 split.
- **Do not treat missing session metadata as a universal blocker to VDF's explicitly authorized read-only exploratory experiment.** It blocks only formal experiments that actually require that evidence.
- Registry on main: https://github.com/Centaurioun/video-intelligence-pipeline/blob/cbf07d575e12eb39765d8e5b7cbe758021c130fe/docs/experiments/video-retrieval-evidence/INDEX.md.

## 7. Third-party reuse audits and current VDF experiment priority

- Original VDF upstream: **https://github.com/0x90d/videoduplicatefinder**, upstream research SHA **4ab0e821e941acebffefcc18484e9e1ca406e6cb** (historically examined September SHA **657605427548d37f4b49402cd57b152588671c0a**). Owner's fork was NOT behind upstream master at audit time; the historical reference was 35 commits older. VDF has macOS builds and CLI; don't assume .NET means Windows-only.
- VDF static audit: PR #271, https://github.com/Centaurioun/video-intelligence-pipeline/pull/271. Existing VDF features reportedly include grayscale/pHash, optional DINOv2/ONNX visual matching, Chromaprint audio, dense partial clips, duration-tolerance policies, caches and visual review. THESE ARE SOURCE-AUDIT FINDINGS, **NOT** measured on the Owner's corpus yet.
- Other 14 original upstreams and Google AI Studio prototype: PR #272, https://github.com/Centaurioun/video-intelligence-pipeline/pull/272. Higher-value future ideas include RRF multimodal fusion, temporal localization metrics, user comparison interface; they are *suggestions*, not required alpha components or approved VIP code changes.
- Existing VDF CLI macOS executable: **/Users/yusuf/Repos/videoduplicatefinder-CLI/vdf-cli**; nearby **VDF.Core.pdb**, **vdf-cli.dSYM** and **libMonoPosixHelper.dylib** are debugging/runtime adjuncts, not substitute executables. Actual installed CLI option support/version must be verified on the Mac; this chat does not have Mac filesystem access.
- Owner reports VDF performed quickly on thousands of videos and he routinely tuned thresholds near 100%→85%; below 85% he observed many irrelevant visual matches. Treat these as **OWNER_REPORTED** hypotheses; do not manufacture fresh precision/recall claims.
- Current focus: detailed empirical VDF comparison of all 130 videos on **100, 98, 96, 95, 90, 85, 80 percent thresholds**, with independent algorithm identities and safe cache reuse. Explore classic grayscale, pHash, combined, duration-tolerance sensitivity, optional local AI, audio and visual partial matching only where supported, with all measured output. Preserve 130 choose 2 = **8,385** as **possible** pairs, not claim all have computed/exported VDF scores.
- Owner specifically approved storing **both native/derived JSON and CSV**, configuration/version/provenance/score coverage, source pair IDs, raw original data locally, all usable VDF thumbnails and additional readable PTS-attributed contact/comparison sheets. **Derived performer/dancer comparison images may be published in the PRIVATE VIP GitHub repository**, after verifying privacy and destination, because Owner explicitly approved it. **Do not upload full videos, credentials, model weights or absolute local-path crosswalk.**
- The previously drafted large executable Codex prompt was prepared in the preceding conversation; **its actual execution is NOT_OBSERVED** in current GitHub state. No new VDF empirical branch was found in the quick remote branch search during this handoff. Do not claim scans happened. A condensed, durable specification is linked at top of this handoff. If Owner has a new Codex run report, read and verify it first.
- Any algorithm adapted from VDF/other languages into VIP must maintain independent canonical source identity, PTS/timebase, method-specific uncalibrated scores, immutable relation evidence, and uncertainty. Owner does **not** want deletion or forced canonicalization. Whole-code copying, licensing/compliance and actual integration are separate decisions; research authorization does not silently grant code integration.
- Prefer a dual-layer conceptual investigation: (1) semantic moment retrieval embeddings and (2) VDF-style video/window visual relationships. DO NOT blindly add VDF percentages to SigLIP cosine similarity.

## 8. Outstanding work: distinguish current next action vs future

**Already completed:** authentic SigLIP2 Base alpha demonstrated and accepted by Owner; source-immutable 59-row persisted index; exploratory three-track investigation; inventory/triage; PR #269 and #270 integration.

**Most immediate, if not already executed elsewhere:**
1. Ask only for the latest Codex output **if the Owner says a run has already started**, else prepare/send the approved VDF empirical execution prompt based on the linked task brief. Verify local VDF version/settings before scan; run bounded experiments under the Owner's prior explicit authorization.
2. Keep per-algorithm, per-threshold, per-effective-config numerical data and high-resolution comparison visual artifacts. Publish derived evidence to a **new private-repo research branch/PR**, with source pseudonyms and checksums; leave the PR unmerged until review. Reconcile the results against VIP to decide whether a separate visual similarity relation index has practical value.
3. PRs #271/#272 still require evaluation/review and eventual merge decisions, but should not block the VDF experiment. Avoid conflicting writes to the already-merged evidence registry index.
4. A separate **alpha-code-to-main integration** decision remains; don't automatically merge the alpha branch merely because Owner accepted the local alpha. Inspect current ancestry, integration risks, tests and authorization when the Owner asks.
5. Formal Gate 0 human relevance/session resolution and Gate 1 frozen 3-model benchmark/SO400M execution are separate later work with explicit current task-specific authority and credible split/holdout evidence.

**Not yet established:** 130-video VDF experimental measurements, any full-archive benchmark, confirmed recording sessions, 6/12 holdout allocation, native SO400M execution in VIP, full alpha-code merge to main, precise edit-cut functionality, production render/export and QC gate promotion.

## 9. Safety, authorization and process policy

- Source media is read-only; never delete, overwrite, normalize sources, force-push, hard-reset, git-clean, delete branches/worktrees or silently alter Gate labels.
- The previously reported GitGuardian incident 40049386 was classified a false positive by Owner and its GitHub check treated as **ADVISORY_NON_BLOCKING** by Owner policy. This is **not** a license to ignore real secrets or weaken local secret checks. CodeScene one-PR exception was for PR #266 only; its 17-file/23-finding maintenance debt remains historical and should not trigger pointless preventive refactors.
- Project uses a protected merge-only main ruleset; work on isolated branches and review changes before PR merge. Repo's **AGENTS.md** and current protocols control exact integration steps.
- An earlier Codex native review task failed to provide an attributable thread ID even though the model catalog accepted **gpt-6-luna / medium**; this temporarily blocked PRs #269/#270, which have **now merged**. Do not treat this old tool bug as an active integration blocker.
- A successful CI suite is synthetic evidence, not proof of real model inference on new SHA. Owner approval is a user decision, not a replacement for measured accuracy. Historic study labels must be preserved.
- No VDF scan or new VIP integration is deemed complete without exact artifact/branch SHA, manifests, independent verification, and a candid NOT_OBSERVED report.

## 10. Six-Cycle refinement performed on this handoff

1. **Objective Integrity:** preserve Owner's true next question (VDF empirical insight + continuity), not expand the product arbitrarily.
2. **Evidence Reconciliation:** replace the obsolete “PR #269/#270 blocked” story with fresh GitHub-verified merged commits.
3. **Version/Scope Separation:** label SigLIP1 historical receipt, SigLIP2 Base tested code, later doc HEAD, current main, and unrun SO400M/VDF work separately.
4. **Adversarial Reliability:** maintain source identity, PTS, evidence classes, semantic vs visual method score boundaries, benchmark label/split limitations, and private-media publication constraints.
5. **Feature Discipline:** preserve the finished alpha and avoid auto-starting unrelated benchmarks, backend rewrites, GUI or render/QC work from suggestions or stale historical plans.
6. **Delivery/Resume Verification:** use immutable GitHub blob/commit URLs, reference governing repo files, list current blockers and decisions, and explicitly require new chat to re-verify mutable statuses.

## 11. Fresh ChatGPT opening behavior and immediate response

Start by reading this file and the governing docs. Independently verify canonical main and active PRs. State in Turkish that PR #269/#270 are merged, PR #271/#272 remained open at this handoff, and accepted SigLIP2 Base alpha code remains on a separate branch. Then ask about the **latest VDF/Codex experiment outcome only if needed**; if no run exists, assist with the full approved VDF empirical experiment. Never demand that the Owner re-explain the full project history.

## 12. Useful exact links

- Main repo: https://github.com/Centaurioun/video-intelligence-pipeline
- Current merged evidence index at snapshot: https://github.com/Centaurioun/video-intelligence-pipeline/blob/cbf07d575e12eb39765d8e5b7cbe758021c130fe/docs/experiments/video-retrieval-evidence/INDEX.md
- PR #269: https://github.com/Centaurioun/video-intelligence-pipeline/pull/269
- PR #270: https://github.com/Centaurioun/video-intelligence-pipeline/pull/270
- PR #271: https://github.com/Centaurioun/video-intelligence-pipeline/pull/271
- PR #272: https://github.com/Centaurioun/video-intelligence-pipeline/pull/272
- Alpha branch: https://github.com/Centaurioun/video-intelligence-pipeline/tree/alpha/siglip2-base-single-video-20261114
- VDF upstream: https://github.com/0x90d/videoduplicatefinder
- Superpowers: https://github.com/obra/superpowers

**End of time-stamped continuity snapshot. Revalidate live state; never silently elevate a stale handoff to executable authority.**
