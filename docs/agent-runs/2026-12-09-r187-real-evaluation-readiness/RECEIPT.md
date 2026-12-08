# R187 Real-Evaluation Readiness Receipt

**Disposition:** `READY_FOR_R187_REAL_EVALUATION_READINESS_ADJUDICATION`

**Run:** `VIP07-R187-REAL-EVALUATION-READINESS-DESIGN`

**Frozen base/tree:** `007c25186501ae9e0d047733686315e66c1deced` / `e8936d1187727c2ec1311db23247a54442aa7b10`

**Branch:** `codex/vip07-r187-real-evaluation-readiness-20261209`

**Detailed design:** [`READINESS_DESIGN.md`](READINESS_DESIGN.md)

## Reconciliation

- R187's exact immutable base and branch were verified. A fresh dedicated worktree was created at `/Users/yusuf/.codex/worktrees/vip07-r187-real-evaluation-readiness-20261209/video-intelligence-pipeline` and attached to this Codex chat. Initial worktree was clean at the exact base/tree.
- Canonical local `main` and `origin/main` were both `988d89d8ba31d5cc87e393b1a13d04699c51bc81` at start; no canonical-main merge was made.
- Initial fetch exposed a stale `origin/antigravity/...` remote-tracking ref at `6dbdc3c4...`. Per R188, direct `git ls-remote --refs origin refs/heads/antigravity/vip07-shared-product-retrieval-recovery-20261206` returned `007c25186501ae9e0d047733686315e66c1deced`. `origin` resolves to the requested repository; its fetch refspec contains only the unrelated `codex/vip07-evidence-first-discovery` branch. `007c251...` is therefore the observed engineering head and R187 frozen base. The stale tracking ref was not forced or reset; engineering was not changed.
- Repository source confirms that `QueryMetricInput.__post_init__` accepts only `SYNTHETIC_CONTRACT_VERIFICATION`; the real enum member does not enable real-domain input. Existing V3 metric authority verification rechecks partition, annotation and query-specific judgment/pool roots, gallery and membership, rank-prefix support and policy. `compose_route_execution` already binds actual route builder/context identity and actual invocation query provenance, but query content is not included in the `QueryMetricInput.input_commitment` or result scope. The runner marks a nonempty returned prefix truncated and does not claim exhaustion.
- `EvalRightsRecord`, `EvalAssetRecord`, partition quarantine/group leakage rules, `MetricValue`, `RankPrefixSupport` and `compute_query_metrics` are existing reusable controls. `verify_judgment_authorities` verifies manifest/pool/record consistency, but no reviewer qualification is encoded there; `EvalJudgmentRecord.establishes_real_human_gold()` always returns false. The frozen pilot protocol explicitly requires separate rights, lineage, query/pool freeze, qualified human judgment for confirmatory claims, denominator/missingness handling, runtime applicability and separate run authorization.
- Accepted R176 A route-composition evidence covers the four actual route builders only in synthetic fixtures. It does not qualify actual real routes, real runtime/model identity, source rights, candidate-pool completeness, retrieval quality, or human relevance. No 923-test campaign was repeated.

## Outcome and recommendation

The smallest scientifically defensible path is not to broaden all synthetic routes or launch a run. Keep the current guard and metrics; prepare one selected natural-language route for a separately authorized, rights-cleared, group-disjoint real pilot, after a narrow authority-bound extension binds exact query content and actual run/route/runtime identity to existing P6 corpus, partition, annotation, pool and judgment authorities. Text→VIDEO_WINDOW is a candidate first slice because it matches natural-language moment discovery, but it is not yet selected or qualified. Confirmatory human-gold use additionally requires qualified independent reviewers and adjudication; absent that, evidence remains exploratory only.

The design compares current-contract reuse/defer, narrow P6 extension, and unsafe guard removal/parallel evaluator; rejects the latter; and specifies six refinement cycles, acceptance criteria, dependencies and stop conditions in `READINESS_DESIGN.md`. A software closure is necessary for an accepted real-domain P6 metric run, but its shared metric-contract source/test scope needs Architect adjudication. Therefore no executable implementation plan is authored yet; no code/test edits, tests, media/model/provider/dependency use, or pilot activity occurred.

## Verification and remaining gates

- `git diff --check`: passed for the documentation changes.
- No tests were run; no product code changed.
- R187 documentation is local and uncommitted pending Architect review. No push was made. Exact path set is limited to this task's authorized folder.
- Engineering advancement, real media/runtime, pilot activation, P6 route qualification, P6-T4, P7, canonical-main product integration, Gate and production remain held. If the authority-bound extension is declined or cannot bind all required evidence, preserve the synthetic-only contract and defer the pilot.

**Return:** `READY_FOR_R187_REAL_EVALUATION_READINESS_ADJUDICATION` — Architect decision requested on the recommended narrow authority-bound extension and whether the first authorized pilot should qualify one route or another protocol-defined route. No Owner clarification is requested.
