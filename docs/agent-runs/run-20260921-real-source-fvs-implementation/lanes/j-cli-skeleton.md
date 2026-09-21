# Lane j-cli-skeleton — Task 7 CLI/parser and resume seam review

## Identity and preflight

run_id=run-20260921-real-source-fvs-implementation
lane_id=j-cli-skeleton
task=Task 7 parser/resume seam review (no product edits)
repository_root=/Users/yusuf/.codex/worktrees/real-fvs-j-cli-skeleton/video-intelligence-pipeline
worktree_path=/Users/yusuf/.codex/worktrees/real-fvs-j-cli-skeleton/video-intelligence-pipeline
branch=agent/run-20260921-real-source-fvs-implementation/j-cli-skeleton
base_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
head_sha=b1784038e3f5a3e648ce5c8d5470c41fd286e2a9
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260921-real-source-fvs-implementation/lanes/j-cli-skeleton.md
effective_model=gpt-5.6-luna
reasoning=medium

Preflight checks passed: the lane is not `main`, the worktree is the assigned
isolated path, and the observed HEAD equals the exact assigned base. No real
media, provider, model, or network execution was attempted.

## Read scope and evidence

Read:

- `docs/INDEX.md`, `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`,
  `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`;
- `docs/agent-runs/run-20260921-real-source-fvs-integration-implementation/TASK_PACKET.md`
  from approved commit `1cd71d61` (the packet names Task 7's CLI contract);
- approved implementation-plan Task 7 from `cc55653e`;
- `src/vip_fvs/cli.py`, `src/vip_fvs/coordinator.py`;
- `experiments/persistent_local_index/cli.py`, `experiments/persistent_local_index/storage.py`,
  and `experiments/persistent_local_index/indexer.py` for existing persistence/resume behavior;
- existing CLI/coordinator tests and the real local-pilot report.

Baseline command:

```text
PYTHONPATH=src:experiments:. /Users/yusuf/.codex/runtime-roots/run-20260913-macos-stage-a-py314-continuation/venv/bin/python -m pytest tests/vip_fvs/unit/test_coordinator.py tests/vip_fvs/integration/test_cli_acceptance.py experiments/persistent_local_index/tests/test_cli_e2e.py -q
```

Observed: `20 passed in 2.59s`.

## Current seams

1. `src/vip_fvs/cli.py` has one `run` subcommand only. Its parser currently
   owns synthetic/local FVS flags (`--source`, `--query`, `--index-root`,
   `--fake-embedder`, `--scenario`, `--run-dir`) and real model metadata, but
   does not have a `real` command branch or prepare/decide/preview verbs.
   Errors are flattened into one JSON line with exit `1`; this is useful for
   the existing acceptance contract but is too lossy for durable real-workflow
   stale/refusal codes. Preserve the synthetic `run` shape and add a sibling
   `real` parser rather than changing its output/error semantics.

2. The approved Task 7 command surface is three explicit commands:

   ```text
   vip-fvs real prepare --source PATH --query TEXT --index-root DIR \
     --model-root DIR --model-identity ID --model-revision REV \
     --weights-sha256 HEX --run-dir DIR
   vip-fvs real decide --review PATH --decision-file PATH --output PATH
   vip-fvs real preview --plan PATH --preview-authorization PATH --output DIR
   ```

   Required arguments must be explicit and validated before any dependency
   factory, model open, probe, media decode, or preview tool call. Do not infer
   model identity/revision from directory names, and do not add an
   environment-controlled production bypass.

3. Tests need injectable *default factories* for the real service and preview
   adapter so in-process dispatch can monkeypatch them. Callable doubles must
   not be serialized or smuggled into fresh subprocesses. Fresh subprocesses
   should only reload persisted ReviewBundle, HumanDecisionArtifact,
   RealPlanArtifacts, preview evidence, and receipt artifacts.

4. `run_vertical_slice()` currently authorizes real mode before source
   validation/runtime construction and routes a checked runtime into the
   configured service. Task 7 should preserve that gate ordering. If the CLI
   needs coordinator changes, keep them minimal and avoid making the synthetic
   `SyntheticVerticalSliceServices` a real service or importing the synthetic
   `gate3.receipt.build_receipt` path.

5. Existing persistent-index storage provides the useful resume pattern:
   SQLite committed row/vector byte counts are authoritative, vector bytes
   beyond the committed tail are uncommitted and recoverable only by the
   controlled writer-resume path; generation manifests are compatibility
   mirrors. The real FVS CLI should apply the analogous artifact rule: sealed
   persisted records are authoritative, repeated commands read terminal
   artifacts only when their dependency/decision digests match, and stale or
   partial records fail closed rather than being repaired or silently replaced.

## Recommended parser contract

- Build `vip-fvs` with the existing `run` parser plus a `real` subparser with
  exactly `prepare`, `decide`, and `preview`. Reject unknown command/verb and
  missing/duplicate required options through argparse before factories run.
- Keep command-specific output compact JSON on stdout with durable paths,
  status, and digest identities; write diagnostics to stderr. For a successful
  prepare, report `review_status=AWAITING_EDITORIAL_DECISION` and the sealed
  ReviewBundle path/digest. Do not emit a HumanDecisionArtifact from prepare.
- `decide` loads the persisted review bundle and decision artifact, verifies
  the bundle is fresh and `AWAITING_EDITORIAL_DECISION`, and returns a durable
  disposition. ACCEPT may resolve and persist plan, placement, and mapping
  together; REJECT/MODIFY must persist the editorial outcome without plan
  artifacts. A repeated identical decision returns existing terminal artifacts;
  a changed decision against the same sealed review is a stale/conflict error.
- `preview` must load the complete persisted `RealPlanArtifacts` set rather
  than reconstructing authority from a bare placement ID. Validate exact plan,
  source, placement, mapping, authorization scope/expiry/revocation, and
  preview output attribution before invoking the adapter. Production/export
  scope, path escape, URL/network input, timing-domain mismatch, digest
  mismatch, missing/stale authorization, and ambiguous stream are refusals
  with no tool call.
- Use stable, machine-checkable refusal labels (`STALE`, `QUARANTINED`,
  `MISSING_REQUIRED_INPUT`, `INVALID_SCOPE`, etc.) in JSON and a nonzero exit;
  do not collapse them into the existing synthetic `error` string. Never
  “resume” by mutating a sealed record in place.

## Resume/idempotency matrix

| Command | Matching repeat | Changed dependency/input | Partial/interrupted state |
|---|---|---|---|
| `real prepare` | Return the sealed ReviewBundle when source/policy/model/index/candidate/refinement dependency digest matches | Refuse as `STALE`/quarantine; require a new run directory or explicit new dependency identity | Ignore incomplete/unsealed output; atomically publish a new sealed bundle, never treat partial JSON as authority |
| `real decide` | Return the same decision/plan artifact set for same bundle + decision digest | Refuse conflict/stale; never overwrite decision or plan | Refuse incomplete artifacts; recover only from complete sealed records |
| `real preview` | Return/read the prior preview/receipt only when plan + authorization + output attribution digests match | Refuse `STALE` or `QUARANTINED`; do not rerender with changed authorization/plan | Do not claim success from a partial output; verify output digest and persisted evidence before receipt |

The digest comparison must be exact and persisted. Paths alone are not
identities. Source mutation between prepare, review, or resume must quarantine
the binding; no automatic recopy or source rewrite is allowed.

## Findings / blockers

- **P1 implementation seam:** current CLI has no real parser or persisted
  resume dispatch. This is expected Task 7 work, not a regression.
- **P1 correctness seam:** preserve separate artifact authority for review,
  decision, plan/placement/mapping, preview, verifier/QC, and receipt. A
  summary JSON or bare plan ID cannot serve as resume authority.
- **P1 safety seam:** do not route real CLI through synthetic scenario auto-
  configuration (`config.scenario in {cfr_4s_shape,vfr_nonuniform}`) or the
  synthetic probe/receipt path.
- **P2 compatibility seam:** retain `python -m vip_fvs.cli run` and its exact
  one-line synthetic acceptance behavior while adding real commands.
- **NOT_OBSERVED:** no real-source execution, production preview/export,
  provider/cloud request, model download, visual/audio observation, or OS-level
  egress enforcement was performed in this review.

## Verdict

`READY_WITH_GUARDRAILS` — Task 7 can implement the real parser and resume
dispatch as an additive `real prepare|decide|preview` branch. The critical
guardrails are explicit required inputs, factory injection only in-process,
fresh-process persisted artifact readback, digest-bound idempotency, immutable
sealed records, fail-closed stale/refusal outcomes, and unchanged synthetic
CLI behavior.

candidate_files_changed=NONE (review-only; memo only)
unresolved_blockers=NONE beyond the implementation work assigned to Task 7

