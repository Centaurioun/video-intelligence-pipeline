# Task 7 analysis — real-source receipt, CLI, and resume boundaries

## Identity and preflight

```text
run_id=run-20260921-real-fvs-integration-implementation
lane_id=task7-analysis
task=Inspect CLI/coordinator/verifier/QC/receipt primitives and define minimal real receipt/CLI/resume integration boundaries.
model=gpt-5.6-luna
reasoning=medium
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-task7-analysis/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-task7-analysis/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/task7-analysis
base_sha=d19908380d2fd33ecb629b2bf7666f424473216a
head_sha_at_preflight=d19908380d2fd33ecb629b2bf7666f424473216a
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-fvs-integration-implementation/lanes/task7-analysis.md
```

The worktree is isolated from canonical `main`, is on the assigned branch, and
starts at the requested base SHA. No product files, media, providers, models,
or network resources were used.

## Files and primitives inspected

- `src/vip_fvs/cli.py`: one `run` subcommand; synthetic mode is explicit via
  `--fake-embedder`, while non-fake mode accepts authorization/model parameters
  but does not have a real-source service dispatch or resume command.
- `src/vip_fvs/coordinator.py`: `SyntheticVerticalSliceServices` is the only
  concrete default service. It imports `gate3.receipt.build_receipt`, runs the
  checked-in synthetic Gate-3 test modules, creates synthetic render/control
  artifacts, and writes `vip_fvs.receipt.v1` with
  `scope=LOCAL_SYNTHETIC_ONLY`. `run_vertical_slice` can construct a real
  runtime, but its automatic service path is still the synthetic service and
  does not implement a real-source lifecycle.
- `src/vip_fvs/real_source_probe.py` and `real_source_service.py`: measured
  local `ffprobe` and explicit local semantic runtime boundary; source bytes are
  rechecked around probing/retrieval; a semantic hit remains `MATCHED` and a
  source-PTS interval is `MEASURED`; publication ends at an immutable,
  editorial-awaiting `ReviewBundle`.
- `src/vip_fvs/review_bundle.py`: sealed `vip_fvs.review_bundle.v1` envelope,
  dependency digest, source/model/policy/query/candidate/refinement pins, and
  atomic idempotent publication.
- `src/vip_fvs/human_decision.py`: sealed `vip_fvs.human_decision.v1`, pins
  bundle record/dependency digests and reviewed refinement/source identities;
  ACCEPT alone requests `BUILD_REAL_PLAN`, while REJECT/MODIFY are planless.
- `src/vip_fvs/real_plan.py` and `editorial_plan.py`: current real-plan bridge
  and exact source-PTS-to-timeline mapping. The real-plan artifact remains
  export-ineligible; this is the first valid resume target after a human ACCEPT.
- `src/gate3/receipt.py`, `gate3/verify.py`, `gate3/qc.py`, and
  `gate3/functional_prototype.py`: Gate-3 receipt/verifier/QC are synthetic
  chain primitives with module-suite/resource/discriminating-axis assumptions.
  They must not be used to represent a real-source preparation or resume.
- `src/vip_fvs/pilot_report.py`: explicitly synthetic-only
  (`synthetic=True` is required), so it cannot be promoted as a real receipt.
- Existing acceptance tests (`test_cli_acceptance.py`,
  `test_editorial_resume.py`, `test_real_source_prepare.py`) cover synthetic
  CLI and in-process object seams, but no real CLI dispatch or persisted
  preparation/decision/plan receipt lifecycle.

## Findings

### F1 — Current non-fake CLI is not a real-source integration (blocking)

`cli.py` does validate the real authorization/model flags and lazily creates a
checked model runtime. However, it always calls `run_vertical_slice`. The
coordinator's built-in default only configures `SyntheticVerticalSliceServices`
for fixture-looking `.source.json` paths, and that service performs synthetic
Gate-3 rendering, verification, QC, and receipt generation even when a real
runtime is supplied. A real media path therefore either fails with
`CoordinatorNotConfigured` or risks being routed to a synthetic receipt if it
matches the fixture-name condition. The real path must have an explicit service
dispatch that cannot import or call `gate3.receipt.build_receipt`.

### F2 — Real preparation currently has a bundle, but no lifecycle receipt

`prepare_real_source` returns and persists `review-bundle.json`, which is the
correct editorial hand-off artifact. It does not persist a run manifest/receipt
that summarizes measured probe/retrieval outcome, artifact references, current
status, and refusal state. A new real receipt should be a separate schema and
builder (for example `vip_fvs.real_receipt.v1`) under `vip_fvs`, with no
`gate3_receipt`, `m3_would_be_claimable`, synthetic fixture, synthetic render,
module-suite, or Gate-3 claimability fields.

### F3 — Resume must be a sealed-artifact consumer, not a rerun shortcut

The existing `ReviewBundle` and `HumanDecisionArtifact` support exact,
digest-pinned readback. A `resume-real` path should load the sealed bundle and
decision, check all bundle/dependency/source/refinement pins, and then either:

1. record REJECT/MODIFY as terminal planless disposition;
2. for ACCEPT, call `real_plan.build_real_edit_plan` with the selected bundle
   and decision, persist the real-plan artifact and a real lifecycle receipt;
3. refuse when artifacts are missing, altered, supersession rules are violated,
   source digest changes, or a decision does not target the exact reviewed
   refinement.

It should not probe/retrieve again implicitly, mutate the original bundle, or
  call the synthetic coordinator. A new attempt should be an explicit fresh
  preparation with a new attempt/bundle identity.

## Minimal implementation boundary proposed to the main agent

### Real receipt contract

Add a small real-only envelope (schema and Python validator/builder) with:

- `schema`, `receipt_id`, `run_id`, `attempt_id`, `status`, `scope`;
- source identity: revision, path/reference (redacted as policy requires),
  source SHA-256/byte count, selected stream, timebase;
- authorization/policy digest and local-runtime/model/generation identity;
- query/retrieval invocation and measured-artifact references/digests;
- `review_bundle_ref` plus bundle record/dependency digests;
- optional `decision_ref` plus decision digest and disposition;
- optional `real_plan_ref` plus plan/mapping/placement digests;
- `export_eligible=false`, `network_allowed=false`,
  `model_download_allowed=false`, and explicit `NOT_OBSERVED` items;
- refusal/failure records with stable reason codes.

Statuses should be lifecycle statuses (`PREPARED`/`AWAITING_EDITORIAL_DECISION`,
`DECISION_RECORDED`, `PLAN_BUILT`, `REJECTED`, `MODIFICATION_REQUESTED`,
`REFUSED`), not Gate-3 `PASS`/`CLAIMABLE`. Receipt publication must be atomic,
canonical, digest-bound, and idempotent like the existing sealed artifacts.

### CLI surface

Keep existing `vip-fvs run --fake-embedder` as the synthetic developer surface.
Add an explicit, separately dispatched real command (suggested names:
`prepare-real` and `resume-real`; alternatively a `run --mode real` subparser)
with no mode inference from file suffixes:

- `prepare-real`: requires source, query, authorization, model/runtime
  identity, index/output/run roots, source revision/attempt identity, and
  explicit ffprobe executable; invokes only `probe_real_source` + local checked
  semantic retrieval + `prepare_real_source`; writes probe artifacts, review
  bundle, and real receipt in AWAITING state.
- `resume-real`: requires bundle and decision paths (and output/run root); does
  readback validation, writes a planless decision receipt for REJECT/MODIFY, or
  builds/persists a `REAL` plan and corresponding real receipt for ACCEPT. It
  must not accept `--fake-embedder`, synthetic scenarios, or Gate-3 receipt
  paths.

Each command emits one canonical JSON summary with artifact paths and receipt
digest. Errors are stable, fail-closed reason codes; no traceback or hidden
fallback is required for user-facing output.

### Verification/QC boundary

The first real receipt only attests to local measured preparation and sealed
editorial hand-off. Existing Gate-3 verifier/QC should remain untouched and
unreferenced by this path. If a later authorized real-plan/render/QC gate needs
verification, it needs a distinct real verifier/QC contract that consumes real
source-native evidence and never claims that the synthetic Gate-3 suite ran.
For this task boundary, `NOT_OBSERVED` should explicitly include editorial
acceptance (until resume), rendering/export, frame-accurate editorial
suitability, provider inference, and archive-wide quality/coverage.

## Required tests for implementation (no real archive/provider/model execution)

- CLI dispatch test proving real command never invokes
  `SyntheticVerticalSliceServices` or `gate3.receipt` and writes a real
  preparation receipt with `AWAITING_EDITORIAL_DECISION`.
- Receipt validator tests rejecting synthetic scope, Gate-3 fields, fake model
  identity, digest mismatch, altered bundle/decision, and export eligibility.
- Resume tests for ACCEPT, REJECT, and MODIFY, including exact pin checks,
  idempotent readback, and refusal on a changed source/bundle/decision.
- Static search/monkeypatch test that fails if the real CLI path imports or calls
  `gate3.receipt.build_receipt`, `SyntheticRenderAdapter`, or synthetic module
  execution.
- Keep all fixtures generated/local; no real media, model download, provider,
  cloud, or network request.

## Unresolved / explicitly not authorized

- No real archive execution, model download, provider request, cloud egress,
  export/render, or later Gate authorization was used or is implied.
- Exact public schema filename/version and whether the command is split into
  two subcommands are implementation choices for the main integrator; the
  non-negotiable boundary is separate real receipt/lifecycle dispatch with no
  synthetic Gate-3 receipt reuse.

## Verdict

`NEEDS_EXPLICIT_REAL_BOUNDARY`: current primitives are sufficient to implement
local real preparation and sealed editorial resume, but the existing CLI and
coordinator cannot safely serve real-source execution. Add a real-only receipt
and explicit prepare/resume dispatch; keep Gate-3 receipt/verifier/QC and
synthetic test-suite execution strictly behind the synthetic command.
