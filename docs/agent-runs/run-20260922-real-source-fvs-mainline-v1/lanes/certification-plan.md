# Final certification plan — real-source FVS mainline reconciliation

## Identity and preflight

- `run_id`: `run-20260922-real-source-fvs-mainline-v1`
- `lane_id`: `certification-plan`
- task: design the final broad pre-certification and three independent certifier checks for the mainline candidate; review only
- effective executor: Codex `gpt-5.6-luna` / `medium` (verified in spawn contract)
- expected base SHA: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- initial attached checkout observed: `/Users/yusuf/Repos/video-intelligence-pipeline`, `main@aed09ca6404c20609d6d14bd11e46e8392254fb9`; this did not satisfy the child isolation gate and was not used for writes
- corrected isolated checkout: `/private/tmp/goal-real-fvs-certification-plan`
- branch: `agent/run-20260922-real-source-fvs-mainline-v1/certification-plan`
- observed isolated head: `aed09ca6404c20609d6d14bd11e46e8392254fb9`
- write mode: `REVIEW_ONLY`
- allowed write path: `docs/agent-runs/run-20260922-real-source-fvs-mainline-v1/lanes/certification-plan.md`

## Evidence basis

The plan is grounded in the candidate and accepted evidence refs, not in an assumption that either divergent branch can be merged wholesale:

- canonical main and requested integration base: `aed09ca6404c20609d6d14bd11e46e8392254fb9`;
- intended implementation branch: `integration/real-source-fvs-integration-v1@63551cd23bf507338256f3af8f01435fa8757769`;
- implementation receipt: `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/IMPLEMENTATION_RECEIPT.md` and its ledger; it reports the seven real-source boundaries and baseline suites (`tests/vip_fvs` 188, `tests/gate0` 179, persistent-index 179 + 10 skipped), with all real/provider/model/network activity absent;
- remediation receipt: `remediation/real-preview-autonomous-v1@29d79d0c5ea63fe1fe1fe0096d92d862b9d9d504` and `docs/agent-runs/run-20260921-real-source-fvs-compliance-remediation/REMEDIATION_RECEIPT.md`; it records the sealed REAL plan → authorized local preview → independent verifier/QC → digest-bound non-production receipt boundary, and later evidence of 203/179/179+10/16/19 suites;
- repository-process policy commit: `5565e14e091d7937a3cf46137586390c3b1c4ca9`; only the policy files and their provenance should be promoted, not unrelated remediation history;
- diagnostic portfolio: `origin/diagnostic/real-preview-failure-portfolio-v1@be773e75fb6f2257a63b0cd049d066b3b4fce332`, to be used as a negative-control and known-failure checklist;
- the implementation branch exposes isolated `prepare-real`, `resume-real`, and `preview-real` CLI commands in `src/vip_fvs/cli.py`; the synthetic `run` path must remain separate.

## Required gate order before certifiers

The main integrator should freeze one candidate SHA after selecting the minimum coherent surface. No certifier starts until the following gates are recorded in the run ledger.

### 1. Provenance and surface closure

1. Re-fetch all expected refs and record exact observed SHAs, merge base, and ahead/behind counts. Do not accept stale labels or a whole-branch merge.
2. Produce an explicit selected-path manifest: implementation modules, schemas, tests/fixtures, receipt/evidence docs, current handoff updates, and the autonomous-remediation policy files. Every selected path must be attributable to an accepted commit or an explicit main-agent reconciliation; every omitted path from the remediation/diagnostic branches must be named as rejected, experimental, or historical.
3. Verify no source media, model weights, caches, credentials, generated outputs, or external checkout is selected. Confirm no third-party source mutation and no changes to preserved prototype snapshots.
4. Verify the mainline candidate is based on current synchronized `origin/main`; no history rewrite, reset, rebase, or force-push is permitted.

### 2. Static and schema preflight

Run on the frozen candidate (with the approved existing Python runtime, no install):

```text
python3 -m compileall -q src/vip_fvs src/gate3 experiments/persistent_local_index
git diff --check <candidate-base>..<candidate>
python3 -m pytest tests/vip_fvs -q
python3 -m pytest tests/gate0 -q
python3 -m pytest experiments/persistent_local_index/tests -q
python3 -m pytest tests/gate3 tests/vip_fvs -q
```

Run the focused adversarial surface explicitly, including `tests/vip_fvs/adversarial/`, integration CLI/prepare/resume tests, receipt/verifier/QC tests, source-probe boundary tests, and the existing Gate-3 synthetic FVS regression. Require closed schemas to validate actual emitted records, including the sealed `record_digest`; require no unexplained count drift from the selected implementation evidence.

Run `bash scripts/verify-workspace.sh` and the tracked-secret scan. The verifier's known pre-existing scope failures (non-main branch while testing, reference-pack integrity, prototype `.env.local`, and legacy authorized-path allowlist if still present) may be accepted only when reproduced independently, recorded verbatim, and proven unrelated to the selected milestone. A new failure is a blocker. `git diff --check` and secret scan must pass.

### 3. Boundary and policy pre-certification

Use generated fixtures only; do not access real/archive media. Check all of the following as executable behavior, not prose claims:

- `prepare-real` requires explicit local authorization, source identity, checked local runtime, and measured source PTS/timebase; absent/malformed observations fail closed.
- Source and output digests are captured before/after; source mutation is refused; argv-only ffprobe/ffmpeg and pinned tool/config identities are used; no provider/cloud/network/model-download path is reachable.
- ReviewBundle, HumanDecision, REAL plan, local preview, verifier/QC, and REAL receipt are closed, immutable, digest-bound, and publication-race safe. Same-lineage editorial supersession remains exact and arbitrary supersession is refused.
- Semantic timestamps cannot become binding cuts; measured source-native PTS/timebase is the only temporal authority. Unsupported stream tails, missing PTS, multi-stream contradictions, and fabricated MATCHED evidence fail closed.
- `resume-real` consumes only the sealed REAL lineage. `preview-real` cannot enter synthetic Gate-3 rendering, synthetic receipts, production export, or a cloud fallback. `export_eligible` remains false.
- Evidence classes and status markers remain distinct; absent visual/audio human inspection remains `NOT_OBSERVED`, not an observed claim.
- Policy is present and current: bounded autonomous remediation, isolated lane ownership, compact handoffs, explicit disposition/closure, branch durability, and final main/origin equality requirements. Policy presence does not authorize later Gate, production, archive, or provider activity.

### 4. Broad adversarial pre-certification

The main agent should run one deterministic broad pass before the three certifiers, deduplicate against the diagnostic portfolio, and remediate only load-bearing findings. Required probes include:

- source identity/path substitution and post-publication source mutation;
- unauthorized, expired, wrong-scope, wrong-digest, and replayed authorization;
- malicious/contradictory ffprobe output, missing or non-representable PTS, wrong stream/timebase, malformed rationals, and semantic-vs-measured timestamp substitution;
- output digest substitution, producer/verifier attempt confusion, stale receipt/plan/bundle cross-links, receipt schema omission, partial/duplicate concurrent writes, and cross-lineage supersession;
- synthetic/REAL CLI cross-contamination, network/provider/model fallback, arbitrary executable/config injection, production/export flag leakage, and temp-file lifecycle races;
- clean fresh-process CLI acceptance for prepare/resume/preview, plus negative-control cases from `be773e75fb6f2257a63b0cd049d066b3b4fce332`.

The pre-cert result must be a compact matrix with command, expected outcome, observed outcome, evidence path, and disposition. Any failure introduced by the selected surface blocks certification. If a fix is required, freeze a new candidate and rerun all pre-cert gates; do not certify a moving tree.

## Three independent certifier lanes

All three lanes start from the same frozen candidate SHA, use `gpt-5.6-luna/medium`, have distinct review questions, write only their own lane memo, and do not modify product files. Each must report PASS, PASS_WITH_FOLLOWUPS, or BLOCKED with exact commands and evidence. A final PASS requires all three PASS or non-blocking follow-ups with no unioned blocker.

### Certifier A — integration/provenance and policy reconciliation

Review the selected-path manifest against `main`, the implementation receipt, remediation receipt, diagnostic portfolio, and policy commit. Verify minimum coherent surface, current handoff consistency, no rejected/experimental lane leakage, no dropped accepted fixes, source/model/network non-claims, and policy-file presence/content. Recompute `git diff --name-status` and inspect all selected commits. Block on unauthorized scope, missing provenance, hidden deletion, stale handoff, or policy contradiction.

### Certifier B — executable boundary, temporal authority, and adversarial behavior

Run the full focused adversarial/integration matrix and inspect the implementation seams in source probe, local semantic/retrieval adapter, preparation, editorial decision, REAL plan, refinement, preview adapter, verifier, QC, and CLI. Independently exercise digest, PTS/timebase, authorization, stream, lineage, race, CLI-isolation, and fail-closed negative controls. Block on any way semantic timestamps bind, source bytes mutate, claims upgrade, REAL mode reaches synthetic/export/cloud paths, or independent verifier evidence can be substituted.

### Certifier C — regression, reproducibility, and release/sync readiness

Run the broad suites and fresh-process checks from a clean environment using only existing dependencies; compare counts with accepted receipts and explain skips/failures. Verify schemas against emitted records, deterministic/idempotent readback, `git diff --check`, secret scan, workspace verifier classification, and clean-tree/branch provenance. Confirm final integration can be pushed fast-forward and that the post-push verifier can establish local `main == origin/main`. Block on unexplained drift, non-reproducibility, new environment failures, secret/sensitive artifact exposure, or inability to produce exact final SHA evidence.

## Acceptance and remediation rules

- The main agent unions the three memos and fixes justified blockers once. Do not ask certifiers to patch shared files.
- At most one additional remediation/certification generation is allowed by the governing goal. A residual material blocker yields `REAL_SOURCE_FVS_MAINLINE_INTEGRATION_NEEDS_WORK`; preserve the candidate and all evidence without mutating remote main.
- Certifier follow-ups must be dispositioned explicitly as `INTEGRATED`, `REJECTED`, or `PARKED`; completed lanes are closed after memo verification.
- Terminal success requires accepted milestone state on main, current handoff docs updated, policy present, all tests/pre-cert/certifiers passing, fast-forward-safe canonical push, fresh fetch, and `local main == origin/main`. A good candidate branch or stale remote observation is insufficient.

## Checks not authorized by this goal

Do not turn certification into real/archive execution, production export/render, Gate promotion, provider/cloud/network requests, model downloads, dependency installation, source-media modification, destructive cleanup, branch rewriting, or force push. These remain `NOT_OBSERVED` or unauthorized and must be preserved as explicit non-claims.

## Verdict

`PLAN_READY_FOR_MAIN_AGENT_INTEGRATION_AND_CERTIFICATION`; no product changes were made in this review lane.

