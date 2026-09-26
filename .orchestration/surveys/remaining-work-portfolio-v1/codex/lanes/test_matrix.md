# Test architecture and verification matrix survey

## Identity

- PORTFOLIO_ID: `remaining-work-portfolio-v1`
- GOAL_ID: `codex-remaining-work-survey-v1`
- Lane: `test_matrix`
- Required base: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Observed branch/head: `planning/remaining-work-survey-codex-v1` / `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Write mode: memo only; only this lane report was written.
- Test execution: none. This was a read-only architecture/inventory survey; no broad or heavy tests were run.

## Question

What test and verifier surfaces exist at the survey base; which verification results, skips, and exclusions are actually documented; where can current verification yield a false-green or overbroad claim; and what should a remaining-work Goal account for?

## Inspected refs/files

- `docs/INDEX.md` — repository reading order and current-vs-historical evidence rule.
- `docs/project/01_CURRENT_STATE_AND_HANDOFF.md` — current process override and prior bounded functional evidence.
- `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/ledger.md` — later integration test counts/dispositions.
- `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/test-matrix-retry.md` — detailed commands, measured historical matrix, explicit exclusions.
- `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/certification-plan.md` — pre-cert boundary/test expectations (historical review plan).
- `docs/agent-runs/run-20260921-real-preview-autonomous-remediation-v1/ledger.md` — later suite counts, verifier failures, skips and environment failures.
- `scripts/verify-workspace.sh` — legacy repository integrity / policy / credential checks.
- `scripts/verify-gate0.py` — Gate-0 static fixture and artifact checks.
- Test inventory by path: `tests/gate0/{unit,integration}`, `tests/gate3`, `tests/vip_fvs/{unit,integration,adversarial}`, `tests/scripts`, and `experiments/persistent_local_index/tests`.

No independent ChatGPT survey paths were inspected or used.

## Verification matrix

| Surface | Evidence available | What it can establish | Current-base status |
|---|---|---|---|
| `tests/vip_fvs/unit`, `integration`, `adversarial` | Historical retry memo reports 254 passed at remediation head; later integration ledger reports 265 at a later integration candidate. | Local/synthetic behavior, generated-media adapter path when tools exist, and adversarial boundary behavior covered by those tests. | `NOT_OBSERVED` on this survey base; counts are historical and from different heads. |
| `tests/gate0`, `tests/gate3` | Retry memo and integration ledger report 180 passed at their candidates. | Gate-0 regressions and Gate-3 synthetic FVS regression on those historical candidates. | `NOT_OBSERVED` on survey base. |
| Persistent-index tests | Retry memo: 160 passed, 10 skipped with `test_embedding.py` excluded; later evidence reports 160/10 or older 179/10 depending candidate and test scope. | Deterministic persistence/search paths included by the command; skipped tests are not passes. | `NOT_OBSERVED` on survey base. |
| Workspace verifier | `scripts/verify-workspace.sh`; historical ledgers report known baseline failures while tracked-secret scan passed. | Repository presence, branch/remote, selected historical docs/reference checks, tracked-secret patterns, and source-boundary checks. | Not run here; historical failures are not verified current. |
| Gate-0 verifier | `scripts/verify-gate0.py` exposes config/digest/schema/artifact and named static fixture checks. | Narrow fixture/config/schema properties in code, not runtime feasibility or general network enforcement. | Not run here; static review only. |
| Compile/diff checks | Historical certification plan specifies compileall and `git diff --check`. | Syntax and whitespace checks for the selected candidate. | Not run here. |
| Generated-media adapter | Historical retry says included in 254 FVS tests; requires local `ffmpeg` and `ffprobe`, using disposable generated media. | Technical media-processing integration against generated fixtures only. | `NOT_OBSERVED` here; no tool presence or test execution checked. |
| Real/archive/provider/model/production behavior | Governing docs and historical matrix explicitly exclude these from ordinary FVS test matrix. | No claim from synthetic tests; visual/audio evidence requires corresponding observation. | `NOT_OBSERVED` / outside this survey. |

## VERIFIED (from inspected repository state)

- The test tree separates Gate-0 unit/integration tests, a Gate-3 synthetic test, FVS unit/integration/adversarial tests, verifier-script tests, and persistent-index tests. This is inventory evidence from file paths, not proof all are collected or passing.
- The historical retry memo records commands and results of **254 FVS passed**, **180 Gate-0/Gate-3 passed**, and **160 persistent-index passed / 10 skipped**, with a combined total of **594 passed / 10 skipped** while excluding `test_embedding.py`. These results are explicitly tied to the remediation head in that memo and cannot be promoted to the survey SHA.
- The later mainline integration ledger records **265 FVS**, **180 Gate-0/Gate-3**, and **160 persistent-index / 10 skipped**. Its workspace-verifier disposition was a known baseline exception; this is later historical evidence, not current-base execution.
- Historical excluded/skip reasons are explicit: `test_embedding.py` requires Torch unavailable in the referenced environment (five tests errored if run); ten persistent-index tests skipped because inherited fixture media at `/tmp/opt_media/cfr.mp4` and `/tmp/opt_media/vfr.mp4` were absent. These are not green results.
- Generated-media tests may skip when `ffmpeg` or `ffprobe` is unavailable. The documented policy says to report that surface `NOT_OBSERVED`, not substitute owner media or provider execution.
- The historical FVS matrix is local/synthetic and generated-media evidence only. It does not prove visual/audio inspection, real-source execution, archive behavior, production export, cloud/provider safety, or OS-enforced network isolation.
- `verify-workspace.sh` checks that the branch is `main`, meaning execution from an isolated candidate branch is expected to fail that check; the failure must be classified separately from product test status.
- `verify-gate0.py --deny-network` checks launcher text for `--unshare-net` and `--die-with-parent`; it is not an observed runtime sandbox/network-denial test. `--synthetic-only` currently prints PASS without its own corresponding validation branch in the shown implementation. Treat that output as a label, not evidence of a runtime synthetic-only guarantee.

## PENDING / NOT_OBSERVED

- No tests, verifier commands, static analyzers, or generated-media checks were run at base `72c71b7` during this survey.
- No current runtime dependency inventory, test collection count, test duration, skip behavior, or exact present-day `ffmpeg`/`ffprobe` availability was observed.
- It is not established that historical test counts apply to `72c71b7`, or that changed code paths since those historical heads are covered by the same tests.
- It is not established whether `test_embedding.py` now passes in another approved environment, whether Torch can be supplied under current resource policy for a future Goal, or whether the historical fixture-dependent tests have since been corrected.
- No coverage report, mutation testing, property/fuzz testing, typing/lint result, cross-platform result, or CI workflow was found/evaluated in this targeted survey. Absence from inspected inventory does not prove none exists elsewhere.
- No current verifier output, secret audit result, branch/reference freshness, or workspace-wide integrity result is claimed.

## Known skipped/excluded tests and stale/superseded evidence

- `experiments/persistent_local_index/tests/test_embedding.py` was explicitly excluded in the historical matrix because Torch was missing; five tests produced `ModuleNotFoundError` in that environment. This is an environment exclusion, not a successful test outcome. AGENTS.md resource-policy v4 now treats routine dependency recovery as ordinary ENABLE work, subject to its specific boundaries; the older certification plan's “existing dependencies/no install” language is historical task-specific guidance, not a general current prohibition.
- Ten persistent-index skips were tied to missing `/tmp/opt_media` CFR/VFR media fixtures. Preserve skip counts and reasons; do not convert to pass.
- A prior mainline integration attempt logged 254 FVS tests, followed by a later 265 count after strict-boundary remediation. Use candidate-SHA-specific results, not whichever count is most convenient.
- Older counts in 2026-09-21 docs (e.g., 42/83/188/203 FVS, 138/179 persistent-index) refer to earlier code/test snapshots and narrower suites. They are provenance, not present-day expectations unless a task's selected base explicitly matches.
- The root workspace verifier encodes historical Gate-0/reference-pack/prototype assumptions and branch-is-main expectations. Its failure is not equivalent to a test regression; inspect each named failing assertion against current authority before assigning a Problem or changing the verifier.

## False-green risks

**Fact — verifier checks are uneven in strength.** `verify-gate0.py` has real validators for config, digest, schema registry, and candidate artifact closure, but some command flags are static heuristics over source or checked-in fixtures. `--deny-network` checks for two launcher strings; `--no-provider` scans selected Python text for a few library patterns; `--secrets` scans tracked files for a finite regex set; `--prohibited-artifacts` checks only four named directories. A PASS is bounded to these predicates.

**Fact — one apparent PASS flag is not independently enforced.** In the inspected implementation, `--synthetic-only` contributes to accepted CLI flags and prints `synthetic_only=PASS`, but no specific predicate verifies runtime input provenance or that execution was limited to synthetic data. Do not use this line alone as proof of synthetic-only runtime behavior.

**Fact — tests and product verifiers are distinct.** Tests can validate producers and negative cases, while `verify-gate0.py` has optional `--candidate-root` checks. The verifier's static checks should not be described as end-to-end run verification unless the exact candidate artifacts are supplied and relevant checks invoked.

**Fact — skips and exclusions can disappear in summaries.** Historical aggregate counts can look complete while excluding the Torch module or including 10 fixture skips. Require exact command, candidate SHA, pass/fail/skip/error totals, and exclusion reason in any future result.

**Fact — legacy workspace verifier has unrelated fail conditions.** The branch check, legacy reference integrity requirements, prototype `.env.local` policy, and allowed-path exception have historically failed. A summary that reports only “verifier failed” can hide a clean secret scan; reporting only “secret scan passed” can hide other checks. Preserve per-check output and separate product tests from repository policy.

**Inference — stale test evidence is the largest immediate false-green risk for remaining work.** The available matrix was measured on earlier remediation/integration heads, while the requested survey base is distinct. A test inventory plus historical green result does not establish that current candidate behavior was exercised.

**Recommendation — matrix closure should be candidate-bound and assertion-bound.** For each changed behavior: map contract assertion -> test name/fixture -> command -> exact candidate SHA -> observed outcome. Run changed-surface and dependency regressions; retain explicit `NOT_OBSERVED` for expensive or unauthorized behaviors.

## Remaining-work / shared-contract / dependency / parallelism implications

- **Remaining work:** first derive the current intended milestone/path scope from the execution portfolio, then refresh focused and affected regression counts at its exact base. Resolve which synthetic fixtures and dependencies are available before interpreting collection or import errors as behavior. Do not begin with a broad/heavy run absent a Goal need and resource slot.
- **Shared contract:** future implementation/test work should preserve the evidence classes and typed time domains in AGENTS.md. Tests must ensure semantic/model timestamps never silently become frame-accurate cut authority; no synthetic green result may be upgraded into real-source, visual, audio, or production evidence.
- **Dependency graph:** tests for a module should land with its owning source shard or be an explicitly separate exclusive test path. A shared environment change requires serialized `ENV_ADMIN`; workers should not mutate the same environment concurrently. Current resource policy caps heavy local model/FFmpeg execution separately from logical concurrency.
- **Parallelism:** inventory and test-design shards can proceed in parallel if they write disjoint memo/artifact paths. Test executions that contend for FFmpeg, model runtime, shared fixtures, or environment administration should be serialized/leased. No need to run duplicate broad suites in parallel.
- **Candidate-Goal implications:** make test coverage a dependency of each behavioral implementation shard; include an independent integration seam for cross-module contracts; reserve final candidate-bound deterministic verification and workspace/secret checks for the root integrator. Ordinary development policy defers formal certifier swarms to a later owner-directed epoch.

## Open Problem IDs

- No Problem ID was assigned by this read-only survey. Potential issues below are observations for root adjudication, not opened Problems:
  - `verify-gate0.py --synthetic-only` may report PASS without a direct predicate (confirm against the selected implementation contract before changing it).
  - Candidate-bound current test coverage/results are absent from surveyed evidence (may simply be pending execution).
  - Legacy workspace-verifier expectations may be stale relative to current approved architecture.

## Follow-up questions

1. Which exact candidate SHA and behavioral shard set will the remaining-work Goal target, so the matrix can be bound to a candidate rather than historical heads?
2. Should the Gate-0 `--synthetic-only` flag be treated as a documented advisory label, or should the root create a separate bounded Problem to require a meaningful verifier predicate?
3. For a future run, should the persistent-index Torch tests be enabled through ordinary v4 prerequisite recovery, or remain explicitly excluded based on the owning Goal's narrower scope/resource authority?
4. Which current verifier checks are still authoritative, and which legacy `verify-workspace.sh` assumptions should be retained, amended under authority, or treated as historical baseline exceptions?

## Compact handoff

- Status: `SURVEY_COMPLETE_READ_ONLY`
- Base SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Head SHA: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- Report: `.orchestration/surveys/remaining-work-portfolio-v1/codex/lanes/test_matrix.md`
- Findings: test families are inventoried; prior execution evidence contains explicit Torch/fixture exclusions; verifier PASS signals are predicate-limited; current-base test execution and coverage are `NOT_OBSERVED`.
- Problems: none opened; three potential findings listed above for root triage.
- Blocker: none for this survey; test execution was explicitly outside requested read-only survey scope.
