# Issue #8 fresh certification — process and authority lane

## Identity and preflight

- run_id: `run-20260912-issue8-dispatch-repair`
- lane_id: `cert-process`
- task: certify process/authority closeout after the native-dispatch remediation
- repository_root: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-process`
- worktree_path: `/Users/yusuf/Repos/video-intelligence-pipeline-cert-process`
- branch: `agent/run-20260912-issue8-dispatch-repair/cert-process`
- base_sha: `3c6b67baca22d829e614ec851b2014ddc470dbbb`
- head_sha: `3c6b67baca22d829e614ec851b2014ddc470dbbb`
- write_mode: `REVIEW_ONLY`
- allowed_write_paths: `docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/cert-process.md`
- effective model/reasoning: `gpt-5.6-luna` / `medium` (Luna Medium)
- preflight: `PASS`; clean isolated lane, exact assigned branch and SHA, and no pre-existing changes observed.

## Read scope and checks

Read `docs/INDEX.md`, `AGENTS.md`,
`docs/architecture/SUBAGENT_LANE_PROTOCOL.md`,
`docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md`,
`docs/agent-runs/run-20260912-issue8-dispatch-repair/ledger.md`,
`docs/agent-runs/run-20260912-issue8-dispatch-repair/lanes/canary.md`,
`docs/implementation-spec-v1.1.1-erratum.md`, and
`docs/plans/2026-09-12-gate0-implementation.md`. Inspected the current commit
and its remediation diff, searched for stale dispatch/SHA and repeatability
wording, and ran `bash scripts/verify-workspace.sh`.

## Certification findings

### PASS — effective model policy and native dispatch evidence

`AGENTS.md` and `SUBAGENT_LANE_PROTOCOL.md` use the required **VERIFIED
EFFECTIVE** `gpt-5.6-luna` / `medium` wording and require rejection of unknown
or other models. Repository-local `.codex/config.toml` sets the same defaults.
The current ledger records explicit native `collaboration.spawn_agent` dispatch
with `model`, `reasoning_effort`, and `fork_turns`, and the canary memo records
an isolated worktree, effective Luna Medium, durable memo, and
`COMPLETED_INACTIVE` closure. This is current native evidence; the older
`create_thread` failure is correctly retained as historical diagnosis in the
ledger, but the closeout audit still needs to reflect that current state.

### BLOCKER (P1) — closeout audit is inconsistent with the current ledger

`docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md:11-17` reports the old
start/sync and ledger checkpoint (`e8994ba5`, `018bf7f4`, `585b635`), and
`:72-75` says certification could not proceed because the child harness
rejected pinned Luna lanes. The current ledger instead records a successful
native canary, a native concurrent review wave, and the post-remediation base
`3c6b67baca22d829e614ec851b2014ddc470dbbb` is now the certification base.
The stale narrative and final receipt reference (`:82-85`) cannot serve as a
current closeout audit. Update the audit with current ledger/run evidence and
the fresh certification disposition before declaring READY.

### BLOCKER (P2) — `docs/INDEX.md` reading-order ordinals are not unique

The architecture/provenance list ends at ordinal 24 (`docs/INDEX.md:35`), then
the reference-source section starts again at ordinal 24 (`:39`). This makes
the requested reading order ambiguous. Renumber the reference section (or
explicitly make it a separate sequence) while retaining the Issue #8 closeout
pointer at `:50-52`.

### PASS — authority chain and narrow scope

The plan now explicitly names the v1.1.1 erratum as the narrow current overlay
and v1.1 as authority for unrelated behavior (`docs/plans/2026-09-12-gate0-implementation.md:26-30,38`).
The erratum makes `policy_decisions.jsonl` the sole serialized PolicyDecision
owner, binds `gate_owner_id` through config/manifest/T08 report, and prohibits
other stages from publishing `gate_decision.md`
(`docs/implementation-spec-v1.1.1-erratum.md:17-24,111-124`). No competing
authority or duplicate discovery-decision owner was found in the targeted
search.

### PASS — repeat changed-identity rule

The plan explicitly treats changed source/config/policy/model/threshold inputs
as invalidating the old run (`docs/plans/2026-09-12-gate0-implementation.md:137`),
requires identity mismatches never to pass (`:141-143,236`), and the erratum
requires exact repeat mode, predecessor, and frozen-input digest bindings
(`docs/implementation-spec-v1.1.1-erratum.md:94-109`). No stale repeat wording
was found in the current plan/erratum pair.

### PASS — no-later-gate and no-implementation scope

The closeout, plan, and index all preserve the documentation/planning-only
boundary: no production code, tests, fixtures, schemas, real media, model
downloads, providers, cloud egress, or later gates. The plan explicitly lists
later-gate capabilities as forbidden (`docs/plans/2026-09-12-gate0-implementation.md:13-18,67`)
and the closeout repeats the prohibition (`docs/audits/ISSUE8_GATE0_V1_1_1_ERRATUM_CLOSEOUT.md:5-9,39-40`).

## Verification results and boundaries

`bash scripts/verify-workspace.sh` completed but reported three unrelated
workspace failures: the lane branch is not `main`, reference-pack source/map
integrity, and prototype `.env.local` absence/ignore state. The first is
expected for an isolated review lane; the latter two predate and exceed this
lane's write authority. No production/runtime/test/provider execution was
performed, and runtime enforcement/model feasibility remain `NOT_OBSERVED`.

## Verdict

`NEEDS_WORK` — process/authority certification is blocked by the stale closeout
audit and duplicate `docs/INDEX.md` ordinal. Native Luna Medium dispatch,
authority precedence, repeat changed-identity handling, and no-later-gate scope
pass in the inspected artifacts; no canonical edits were made in this lane.

- candidate files changed: this memo only
- unresolved blockers: stale closeout audit/current-ledger mismatch; duplicate INDEX ordinal
- disposition recommendation: remediate both canonical documentation issues, then rerun the fresh certification wave.
