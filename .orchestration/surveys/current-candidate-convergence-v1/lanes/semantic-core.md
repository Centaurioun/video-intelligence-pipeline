# Semantic-core convergence survey

## Lane identity and scope

- Lane: `semantic-core`
- Base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Worktree/branch: `/Users/yusuf/.codex/worktrees/ccv1-semantic-core/video-intelligence-pipeline` / `survey/ccv1-semantic-core`
- Scope: read-only candidate/head/handoff/dependency survey. This memo is the only authored file; no candidate branch, implementation, test, or Problem record was changed.
- At inspection, worktree was clean; `origin/main` was `72c71b7474968fa2dc88ecf9145489226a4cc986`, and the base is its ancestor.

## Candidate inventory and disposition

| Candidate | Exact remote branch head | Tested/code head | Handoff/disposition | Survey disposition |
|---|---|---|---|---|
| Semantic lifecycle productization | `execution/execution-portfolio-20260924-v1/semantic-core` @ `c308fe2b8e2a942bbe995e454c044c284de1b1f4` | capability code `52c4ffdeadf16fd3b35289b9fff91eef43e3fbfd`; the terminal branch head adds test coverage/handoff records | `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-semantic-core/handoff.json`; `GOAL_COMPLETE_WITH_DEFERRED_PROBLEMS` | Preserve as a successful API/lifecycle candidate and evidence source. Do not treat as an independent merge candidate until compared with Root-K, because both share the `b54f6e2d` divergence base and overlap in persistent-index provenance/search code. |
| Semantic + multi-source operational closure (Root-K) | `execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure` @ `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` | code terminal `ba4e0f84d957c048fd77f6b48e32506fd5975b73` (handoff explicitly distinguishes code terminal from terminal bookkeeping head) | `.orchestration/software-architecture-completion-20260925-v1/goals/root-k/handoff.json`; `TERMINAL_COMPLETE`; base exactly `72c71b74...` | Stronger candidate substrate for semantic-core plus multi-source behavior: 912 passed, 10 skipped, 12 xfailed, 0 failed in its reported whole-tree run. Carry its residual Problems and shared-contract deltas into convergence; its handoff is not blanket acceptance of cross-root seams. |
| Persistent exact-search experiment | `experiment/persistent-local-semantic-index-v1` @ `93f5d362091555937bf00ed221bb8dc24d656573` | same recorded experiment terminal | `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md` and related persistent-index evidence/terminal reconciliation | Historical evidence, not a direct integration candidate. It establishes exact-search/materialization performance evidence; retain its measured claim and non-claims without importing its old branch wholesale. |
| Local semantic real-pilot | `experiment/local-semantic-real-pilot-v1` @ `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9` | code fixes at `0a1c1a0218643b05d6c3652d1d08ac6d201d7094`; report-only terminal successor | `docs/audits/2026-09-21-local-semantic-real-pilot-completion-reconciliation.md`; `LOCAL_SEMANTIC_REAL_PILOT_PASS` | Bounded one-file real-media evidence and two pilot-discovered fixes; not a productization merge candidate or general-quality claim. It depends on the frozen model/source pilot context in the reconciliation. |
| Earlier local semantic implementation | `integration/local-semantic-pilot-v1` @ `ca3e1785b8a590f0952bf1760260be5f9eeb0866` | implementation authority | `docs/agent-runs/run-20260921-local-semantic-pilot-implementation/LOCAL_SEMANTIC_IMPLEMENTATION_RECEIPT.md` | Superseded as integration substrate by Root-K and the semantic lifecycle candidate; keep as provenance/test lineage only. |

The Root-K commit sequence is recorded in its handoff: `8ca80b96` ported semantic/multi-source surfaces from historical C; `cafb54b7` recorded survey/partition/interface digest; `38f2c75b` fixed 13 confirmed operational defects; `ba4e0f84` converted defect pins to mandatory assertions. Root-K’s branch head is `0c76c8fc`, while `ba4e0f84` is the product/test code terminal.

## Shared code and convergence cost

The semantic lifecycle branch and Root-K have merge base `b54f6e2d19cb8b080477669705c115865553034c`; neither code terminal is an ancestor of the other. Both deliver the separate local index/search lifecycle and location-scoped `source_revision_id` support. Their semantic API signatures match at `src/vip_fvs/local_semantic.py` in the tested heads.

The direct code-terminal comparison (`52c4ffde` vs `ba4e0f84`) has four overlapping product files, with 162 insertions and 13 deletions of delta in aggregate:

- `experiments/persistent_local_index/indexer.py`: Root-K records the row-producing location and reports post-commit thumbnail publication failure as `INDEXED` with a diagnostic, rather than `FAILED` after durable rows have committed.
- `experiments/persistent_local_index/storage.py`: Root-K adds nullable `samples.source_location_path` with a writable-open migration, allowing row-level producing-location attribution.
- `experiments/persistent_local_index/search.py`: Root-K resolves source path and revision from the row’s producing location; legacy rows without that location only receive a revision when location records agree. It also checks persisted generation identity/space on query open and rejects invalid `top_k` before embedding/scoring.
- `src/vip_fvs/retrieval_adapter.py`: Root-K accepts Root-G’s `source_revision_id` binding shape and makes the synthetic image embedder content-keyed, while retaining existing Gate-0 binding shapes.

The identical shared API paths are not the only integration surface. Root-K also adds/changes `src/vip_fvs/{cli,coordinator,source_adapter}.py`, including `run_multi_source`, per-source authorization recheck, source identity refusal, and additive `MultiSourceResult` output. These callers and result/schema contracts must converge together with the persistent-index changes. Root-K states it changed no Gate-0/Gate-3 refinement or real-plan files.

Recommended convergence approach: use Root-K’s code terminal as the semantic + multi-source candidate for a fresh integrator decision, and use the 2024 semantic branch as an API/test comparison source rather than cherry-picking both whole branches. Preserve the earlier branch’s independently verified public-boundary lifecycle regression (199 passed) as corroboration. Re-run focused semantic-index/VIP-FVS verification on the eventual integrated head; Root-K’s whole-tree result is branch evidence, not current-head verification.

## Contracts and dependencies to bind

- **API boundary:** `index_local_semantic` and `search_local_semantic` in `src/vip_fvs/local_semantic.py`, adapter `index_source`/`search_index`, and compatibility composition through `retrieve_local_semantic`. Root-K adds multi-source coordination/CLI APIs; keep their invocation/results additive and deterministic.
- **Persistent schema/recovery:** SQLite `source_locations.source_revision_id` and Root-K’s `samples.source_location_path` are separate identity dimensions: content digest identifies bytes; logical revision belongs to the producing source location/revision binding. Writable open may apply additive migrations; read-only query must tolerate older schemas and never migrate. Preserve repeat-index/resume semantics and exact-search ordering.
- **Source identity/policy:** Gate-0 `SourceBinding`, `RevisionRef`, inventory, source identity/digest, policy decision and use context are upstream inputs. Root-K checks discovery policy again per source. Do not synthesize policy/inventory authority to bridge the prepared real-source binding seam.
- **Temporal/evidence:** indexed/search hits retain measured source PTS/timebase and provenance; semantic timestamps remain candidate-only. Exact refinement remains source-native in the existing refinement adapter and Gate-3 temporal/PTS types. The approved assertion classes remain distinct (`MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`); retrieval ranking is not a visual/audio observation or frame-accurate cut.
- **Known downstream/adjacent surfaces:** `src/vip_fvs/real_source_service.py`, `coordinator.py`, `cli.py`, `source_adapter.py`, the prepared-real-source/refinement boundary, and future reliability work. Root-K itself identifies Root-G binding conversion and Root-L writer lifecycle as unresolved cross-root seams.

## Verification, Problems, and residual decisions

**Semantic lifecycle candidate** reports 199 passed in 2.68s for combined persistent lifecycle + VIP-FVS unit + public-boundary synthetic integration, including actual persistent storage, reopen search, source revision/digest, PTS/timebase, and unchanged-source skip. Its full persistent-index suite reported 178 passed, 10 skipped, 5 failed; all five unchanged embedding tests failed because `torch` was unavailable. It records `PROB-SEMCORE-PYTORCH-TEST-RUNTIME` as deferred/LOW, not a lifecycle blocker. This was a task-constrained environment observation and should be re-evaluated only if the accepted integration requires those embedding tests.

**Root-K** reports 912 passed, 10 skipped, 12 xfailed, 0 failed whole-tree; 212 passed, 10 skipped for K-owned suites; 103 passed, 12 xfailed in falsification-lane suites. It records the same inherited PyTorch runtime Problem. Its workspace verifier had one expected execution-branch/main-only failure; secret, artifact, changed-path, and source-authorization checks were reported as passing. No verification was rerun in this survey lane.

Material Root-K residuals for convergence (from its `OPEN_PROBLEM_IDS`):

- `DEF-4` (MAJOR, Root-L owner): index generation state/schema initialization occurs before acquiring `WriterLock`; no corruption was demonstrated, but writer-lock refusal can leave created/mutated generation state.
- `DEF-8` (HIGH, cross-root): no conversion exists from Root-G’s prepared real-source result to the strict Gate-0 SourceBinding/policy/inventory required by Root-K’s coordinator. It must not be solved by fabricating Gate-0 authority.
- `DEF-9` (MEDIUM): revision-ID domain differs: Root-K requires membership in policy revision scope and rejects 64-hex IDs; Root-G accepts any non-empty string.
- `DEF-11` (MAJOR provenance): `SKIPPED_UNCHANGED` multi-source results can restamp persisted rows’ producing policy/inventory refs with the current request’s re-issued decision. A persisted producing-policy identity/schema decision is needed before treating this provenance as settled.
- `DEF-6` (MINOR reliability): missing committed thumbnails are reported honestly but are not regenerated on resume.
- `DEF-10` is a program/root-registration issue for Root-N/O; Root-K added no new `src/` paths and does not own its resolution.

Root-K also lists lower-priority CLI/ergonomics/design residuals `DEF-1`–`DEF-3`, `DEF-5`, `DEF-7`, `DEF-12`, and pre-repair test-efficacy gaps; see its handoff for exact scope. The repaired defect register reports no architecture-reconsideration trigger. Do not silently fold these residuals into a semantic-core integration without assigning ownership and capturing any required contract delta.

## Compact handoff

- STATUS: `SURVEY_COMPLETE`
- BASE_SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- BRANCH/HEAD: `survey/ccv1-semantic-core` / to be recorded by lane commit
- CHANGED_PATHS: `.orchestration/surveys/current-candidate-convergence-v1/lanes/semantic-core.md`
- PUBLIC_INTERFACES_CHANGED: none
- SHARED_SURFACES_TOUCHED: none (read-only comparison)
- TEST_ENTRYPOINTS: none (survey only; candidate results cited from durable handoffs)
- OPEN_PROBLEM_IDS: `PROB-SEMCORE-PYTORCH-TEST-RUNTIME`; Root-K `DEF-4`, `DEF-8`, `DEF-9`, `DEF-11` plus remaining `DEF-*` listed above
- BLOCKER: none for this survey
- STATE_PATH: `.orchestration/surveys/current-candidate-convergence-v1/lanes/semantic-core.md`
