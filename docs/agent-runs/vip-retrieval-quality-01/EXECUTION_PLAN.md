# VIP Retrieval Quality 01 — Executable Parallel Implementation Plan

> **For agentic workers:** REQUIRED: use `superpowers:executing-plans` or `superpowers:subagent-driven-development` to implement this plan task by task. Steps use checkbox (`- [ ]`). Independent READ-only/preparation tasks run concurrently under H0; code tasks use exclusive isolated worktrees. Do not treat a proposed task as permission to operate private data.

**Goal:** Measure authentic single-video useful-moment retrieval on the already accepted AC06 index, preserve failures, and ship the smallest justified enhancement with a verified draft PR.

**Architecture:** Reuse PR #300's exact stack and the existing immutable private attested generation; freeze exact query/label rules before new rankings, compute audited metrics in a distinct private evaluation root and use only a bounded read-only query window. Source-only code uses existing Gate-0 and VIP evaluation interfaces; no semantic vector/index/weight changes. H0 integrates independently reviewed changes from disjoint isolated worktrees.

**Tech stack:** existing Python/pytest, `src/gate0/evaluation.py`, `experiments/persistent_local_index`, `src/vip_fvs`, local FFprobe/PTS evidence as previously verified, git/GitHub, no new packages/cloud/model download.

**Spec:** Part I of this attached master document (`VIP_RETRIEVAL_QUALITY_01_MASTER_GOAL_2026-11-18.md`).

## Global constraints

- Immutable source/index; exact authentic schema-v2 model/revision and AC06 Owner-accepted attestation from the **prior private run only**. No different video/model/index.
- At most 12 frozen queries, two runs each, 8 specifically justified diagnostic executions: total 32, top-K <=10; no reindex, new decoder, model download, provider egress, exports, Gate promotion, source deletion or main merge.
- No private query text, source/model path, actual source/weights hashes, thumbnails, raw ranks, visual media, private attestation or rights records in Git.
- Separate `MATCHED` candidates from independently `MEASURED` PTS evidence; never derive VFR frames by seconds×nominal FPS, never assert a POINT is an edit interval.
- Evidence/acceptance status rules are those in the Spec. All source-only operations remain permitted even if authentic query lane becomes blocked.
- No remaking prior 54-query study, no speculative tokenizer correction or reranker; proposals requiring new architecture return to brainstorming.
- One integration H0, isolated Luna-medium workers where available, no fabricated effective-model metadata, native thread schema checked live; multiple READY tasks run in parallel.
- No force push, hard reset, git clean, history pruning, automatic branch/worktree disposal, private index mutation, protected source replacement or canonical-main merge.

## Review focus (failure cases that tests must cover)

1. Same-duration but different source revision/generation must not borrow historical labels.
2. Query text changed after seeing ranks must invalidate frozen experiment identity.
3. P@k/nDCG denominators and unjudged/no-positive pools cannot produce fabricated perfect metrics.
4. Reviewer disagreement, blind mapping or wrong source PTS must fail closed to `UNSCORED`, not silently certify human ground truth.
5. Authentic read-only query on accepted generation must require the current exact attestation and preserve indexed artifacts; input to real operations must be verified privately.

## Task routing and task dependencies

| ID | Role | Exclusive output | Dependencies | Accept/reject evidence |
|---|---|---|---|---|
| H0-0 | H0 baseline | goal ledger / resource registry | none | exact sha, main, PRs, file map, authority & offline preflight |
| Q1 | label protocol lead | query/label protocol doc; private frozen matrix | H0-0 | 12 or fewer predeclared texts + digest + judgment schema |
| Q2 | runtime lead | tokenizer/runtime memo | H0-0 | exact historically known vs fresh unknown comparisons; no unsupported correction |
| Q3 | metrics lead | test-only evaluator adapter if missing | H0-0 | failing test first if needed, correct metric cases, parity with Gate-0 definitions |
| Q4 | retrieval integrity lead | read-only search/index audit memo | H0-0 | exact trust/PTS/tie/input & metadata-baseline characterization |
| Q5 | private run lead | private immutable results only | Q1 + authority verified + accepted attestation | bounded ≤32 authentic queries and unchanged index; tracked budgets |
| Q6 | independent reviewers | private visual label/adjudication sheets | Q1 + private read grant | approved query-specific labels or explicit unscored status |
| Q7 | metrics adjudicator | private reproducible metrics + sanitized tables | Q5 + Q6 | exact frozen version join and denominator audit |
| Q8 | conditional product developer | source/test only | Q2 + Q4 + Q7 measured issue | at most one justified change, RED/GREEN/REFACTOR or `PASS_NO_CHANGE` |
| Q9 | H0 + independent native reviewer | public report, review, draft PR | Q1–Q8 terminal/limited | exact-head checks, privacy, remote-durable draft on #300 |

### Task H0-0 — Freeze current state and admissible work
**Files:** H0 writes `docs/agent-runs/vip-retrieval-quality-01/ledger.md` (new); no other worker writes this file.
- [ ] `git fetch` relevant refs non-destructively; confirm main, exact heads PR #291, #293, #298, #299, #300 and PR #300 ancestry. If any differ from design anchors, investigate exact diff before dispatch; never silently run stale source.
- [ ] Read governing docs and ADR-0003 plus original historical Y1/Y2/Y3 report, 54-query and frame-label dataset. Record which historic assumptions are unsupported for the new private generation.
- [ ] Read project-local `AGENTS.md` and relevant subordinate instructions; confirm one H0, existing private artifacts' custody and authorized access, separate worktrees and current native-thread create schema. Do not open private records outside authorized role.
- [ ] Freeze exclusive write paths, private-output root, source-only base SHA and owner resource/lease policy. Launch Q1/Q2/Q3/Q4 concurrently when READY, not one by one. Record true worker overlap without claiming measured speedup.
- [ ] Independently verify that the current accepted attestation and private rights bind the exact source/model/index, no revocation, permitted retention and egress-deny. `BLOCKED` the private-run lane on mismatch; other READY lanes continue.

### Task Q1 — Preregister queries, relevance and usefulness
**Files:** Create `docs/agent-runs/vip-retrieval-quality-01/QUERY_AND_LABEL_PROTOCOL.md` (sanitized); freeze actual texts/IDs and source-bound mapping only in private folder.
- [ ] Read historical Y2 query methods and 3 Owner alpha baselines; separate historical labels from current generation.
- [ ] Before inspecting new rankings, write ≤12 exact texts, expected intent/family, baseline-vs-variant pairing, language, query IDs, grades, privacy boundary and a canonical digest. No post-hoc substitution.
- [ ] Define graded strict/broad relevance and distinct editorial-usefulness questionnaire, reviewer-blind protocol and per-query `NO_POSITIVE_IN_POOL`/unjudged statuses.
- [ ] Predeclare metric calculations, denominator handling, ties, missing judgments, meaningful report structure and the rule prohibiting Gate promotion/generalization. Freeze private version artifact.
- [ ] Human Owner or appointed independent human must explicitly accept any **final gold labels**; do not mislabel a Codex visual judgment as human approval. If unavailable, use `UNSCORED`/provisional.

### Task Q2 — Investigate warnings only to the evidenced extent
**Files:** Create `docs/agent-runs/vip-retrieval-quality-01/TOKENIZER_AND_RUNTIME_RECONCILIATION.md`. Read-only: `experiments/persistent_local_index/{siglip2_native.py,model_profile.py,cli.py}` and historical study.
- [ ] Compare historic Y1/Y3 `49406/49407` origin, tokenizer IDs, padding, mask and fixed profile with **current private runtime evidence if access is authorized**. If private evidence inaccessible, record `NOT_OBSERVED` rather than claim current benign/wrong.
- [ ] Static review source-loader order, contract revision, model/processor digest validation, offline and FP32 constraints. No weights/model loading by this lane.
- [ ] Identify one reproducible testable mismatched-runtime hypothesis only if direct contrary evidence; otherwise `PASS_NO_CHANGE`. Do not silence warnings or modify tokenizer without reproduced defect.

### Task Q3 — Reuse the existing metric evaluator
**Files:** Read-only `src/gate0/evaluation.py`, `tests/gate0/`; if strictly necessary create `experiments/retrieval_quality/{__init__.py,offline_eval.py}` and `tests/retrieval_quality/test_offline_eval.py` (own writer; no other paths).
- [ ] Test existing Gate-0 evaluator on generated frozen query/ranking/label JSON to decide whether it already computes required metric definitions. Prefer zero new code if sufficient.
- [ ] If a narrow adapter is missing, first write failing tests for query/version digest mismatch, P@1/5/10, graded nDCG@10, no-positive pool, incomplete judgments/recall refusal and deterministic ties.
- [ ] Run targeted test to observe expected RED, implement a minimal adapter with pure functions/fixture data, confirm GREEN; refactor and rerun the same and adjacent Gate-0 tests. No model or media I/O.
- [ ] Never silently alter Gate-0 canonical `evaluate()` metric semantics. If necessary, propose distinct offline research tool with explicit labels `NOT_GATE_RESULT`.

### Task Q4 — Read-only retrieval integrity review
**Files:** Create `docs/agent-runs/vip-retrieval-quality-01/RETRIEVAL_AND_BASELINE_AUDIT.md`. Read-only query/storage/provenance and `src/gate0/{ranking.py,evaluation.py}`.
- [ ] Trace `exact_top_k`/`query_generation`, top-k tie policy and record attribution; trace source PTS/timebase, and accepted attestation validation-before-model loading.
- [ ] Determine whether the **frame-level** metadata-only baseline is informative within a one-video generation; if all frames tie, record `NON_INFORMATIVE`, do not claim a metadata comparison win.
- [ ] Record expected failures for missing/ambiguous PTS, fake-vs-authentic separation, stale v1 and receipt mismatch. Only synthetic tests; no mutations.

### Task Q5 — Bounded authentic read-only experiment
**Files:** Append to a **distinct private** experiment root, no tracked source/index changes.
- [ ] Verify current private grant, source/model/index/accepted attestation identity; ensure offline controls and no expired/revoked consent. H0 holds one query writer/runner lease; independent reviewers read snapshots, not live mutable index.
- [ ] Record frozen query matrix digest and first private index byte fingerprint. Run ≤12 declared queries, top-K≤10, at most 2 executions each. Use only accepted generation and local query; keep exact commands/query bytes/outputs privately. Any extra diagnostic run consumes from explicit 8-run reserve with reason and prior approval of packet scope.
- [ ] Validate ranked POINT metadata and use rational source timebase; record zero/negative/error/timeout/refusal cases without retrying beyond cap. Stop on egress or integrity mismatch.
- [ ] Re-verify pre/post index artifact fingerprints and no unexpected writes. Fail closed and preserve logs on mismatch.

### Task Q6 — Independent visual labeling/adjudication
**Files:** Private labels/judgment/ambiguity records, no public imagery.
- [ ] Review source-bound *existing* stored thumbnails/indexed frames only under private read permission, max 128 frames/reviewer. Establish exact native PTS identity and current generation; historical label bridge only on exact match.
- [ ] Require independent second reviewer where practical, record disagreements, confidence and explicit `VISUALLY_OBSERVED` vs `EDITORIAL_INFERENCE` and `NO_POSITIVE_IN_POOL`. Do not label frames seen only as query-ranked hits unless pooled-study bias is declared.
- [ ] Human-approved gold must be affirmed by real authorized Owner/designated person; otherwise leave provisional, do not fabricate `GOLD_ACCEPTED`.

### Task Q7 — Separate numeric metric certification
**Files:** Private metrics and one sanitized summary; one numeric writer.
- [ ] Lock query/judgment/ranking/generation versions; independently recompute per-query P@1/P@5/P@10, RR, nDCG@10 and (only if exhaustive labels) Recall@k. Compare each run to its exact frozen baseline, preserve family strata and missing-label populations.
- [ ] Ensure negative/zero relevant and unjudged queries are not counted as successes, no cross-model raw cosine comparison, no post-hoc prompt swap. Record full confusion/failure categories without printing identifying query/media text publicly.
- [ ] Outcome may be `MEASURED_NO_IMPROVEMENT`, `UNSCORED`, or `RETRIEVAL_IMPROVEMENT_DEMONSTRATED` if justified. Write no success claims that an independent evaluator cannot reproduce.

### Task Q8 — At most one evidenced product correction
**Files:** Only if demonstrably needed: `src/vip_fvs/cli.py`, optionally new `src/vip_fvs/query_guidance.py` and corresponding `tests/vip_fvs/integration/test_product_index_query.py`, new `tests/vip_fvs/unit/test_query_guidance.py`. Exclusive one worker.
- [ ] State verified user-visible defect/opportunity and rejected non-code alternatives. If the existing CLI already supports explicit queries and variants, choose `PASS_NO_CHANGE` and deliver operator guidance instead of unnecessary code.
- [ ] Any proposed CLI guidance must be **opt-in**, preserve the exact original user query and user-visible chosen variant, avoid implicit negation rewriting, use the same accepted index and source-attributed POINT output, and never change underlying cosine scoring or semantic-space identity.
- [ ] Follow Superpowers brainstorming for genuinely new interface, then smallest approved plan. Write failing generated-fixture test (RED), minimal implementation (GREEN), refactor, run project-appropriate tests and exact independent review. A demonstrated upstream tokenizer/embedding bug requires **separate design approval** if it changes model semantics or invalidates existing AC06 artifacts.
- [ ] No speculative patch just to guarantee 'product changes' or CodeScene improvement. Do not repeat 54-query study or add alternative model.

### Task Q9 — Six-dimension review and remotely durable draft
**Files:** H0 owns `docs/agent-runs/vip-retrieval-quality-01/{RESULTS_SUMMARY.md,ledger.md,REVIEWS.md}`. Private raw artifacts remain separate.
- [ ] Complete six design challenges: outcome usefulness; source historical/actual fidelity; dependency-safe concurrency; quantitative failure/correctness; permission/privacy; reproducible delivery. Review rejected alternatives explicitly.
- [ ] Run exact changed-code unit/integration tests; PYTHONPATH must follow the existing project environment. Run compileall, `git diff --check`, candidate-range Gitleaks, privacy-path scan, and workspace verifier; label non-applicable external checkout checks skipped/NOT_OBSERVED and hosted CI accurately. Don't claim tests passing without running them.
- [ ] Dispatch a fresh independent native reviewer with current live schema (`target.projectId` nested under `target`, not duplicated top-level). Review exact source/head, all public path privacy and user-value assertions. No shared-checkout subagent pretending to be independent.
- [ ] Fix P0/P1 and consequence-bearing P2 findings within pre-authorized bounded scope; do not engage in endless CodeScene scores/reviews. Rerun changed tests and review after substantive edits.
- [ ] Non-force push exact integrated branch; publish one new **draft PR stacked on PR #300**. Confirm remote SHA, base, open/draft/unmerged status and unchanged `main`. Store human-readable private evidence index separately and sanitized GitHub result report; never publish private query/text/images/paths/digests.
- [ ] Close with compact `VERIFIED` vs `REPORTED` vs `NOT_OBSERVED` vs `BLOCKED` table; report genuinely observed parallel overlaps, scoped run counts, retrieval-quality verdict, false positives, next Owner decision. Incomplete human labels cannot be called an accepted benchmark.

## Goal completion conditions

Eligible deliverable: validated private frozen study and a remotely durable draft PR with product/measurement evidence and honest outcome (including `MEASURED_NO_IMPROVEMENT` or `UNSCORED`). A blocked private lane does not authorize H0 to falsify a product pass; close as `PARTIAL_BLOCKED_WITH_DELIVERABLES` if necessary, explaining exact next permission. Do not open a new Goal merely to change score, repeat tests or create more workers.
