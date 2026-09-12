# Gate-0 implementation-planning lane: CLI, repeatability, and verifier

## Identity and scope

- Run/lane: `run-20260912-gate0-plan/cli-verifier`
- Assignment: CLI stage order, identity/idempotency, integration/repeatability,
  verifier commands, checkpoint/rollback, and operational handoff; prevent
  later-gate leakage.
- Model/reasoning: `gpt-5.6-luna`, medium. No child delegation.
- Base SHA: `84dfb6c37bcc25a5e20a022c3b30af0771fa6311`
- Branch/worktree: `lane/cli-verifier`, sibling worktree
  `/Users/yusuf/Repos/video-intelligence-pipeline-cli-verifier`
- Write mode: `REVIEW_ONLY`; only this lane memo is writable.
- Authorization: planning only. No production code, tests, fixtures, schemas,
  runtime artifacts, media processing, provider/model/network activity, or
  canonical-plan edits.

## Evidence inspected

Primary contract sources:

- `AGENTS.md` §§14, 17, 20–36: Gate-0 boundary, local-only policy, durable
  lane evidence, main-only integration, and synchronization rules.
- `docs/INDEX.md`: current-authority reading order and historical-report
  boundary.
- `docs/audits/GATE0_IMPLEMENTATION_PLANNING_TASK.md`: issue-6 authorization,
  required implementation-plan content, six-cycle verification, and prohibited
  execution.
- `docs/implementation-spec-v1.1.md` §§1–2, 3, 5–9 and annex §9.4: command
  order, exit/status namespaces, 13-artifact ownership, deterministic ranking,
  repeatability, retry/target conservation, rollback/invalidation, security,
  verifier boundary, and the CLI matrix.
- `docs/architecture/GATE_0_EXPERIMENT_CONTRACT.md`: Gate-0 hypothesis,
  two-arm bounded experiment, repeatability and rollback limits, and prohibited
  dependencies.
- `docs/architecture/CANONICAL_CONTRACTS.md` §§1, 3, 5–6: opaque identity,
  immutable evidence/rebuildable projections, namespaced status, effective
  policy, and idempotent attempt semantics.
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`: review-only write scope,
  durable memo requirements, compact handoff, and branch lifecycle.
- `docs/audits/GATE0_SPEC_NORMALIZATION_REVIEW.md`,
  `docs/audits/luna-review/cycle6-testability.md`,
  `docs/audits/POST_ASTRA_SIX_CYCLE_REFINEMENT.md`, and
  `docs/audits/LUNA_GATE0_SPEC_TASK.md`: accepted normalization rulings,
  implementation-test gaps, verifier limitations, and no-runtime boundary.
- GitHub issue #6 (`Luna — Draft Gate-0 Implementation Plan with Durable
  Subagent Lanes`): confirms this lane is part of the planning-only run.

Observed repository state before memo work:

- `main` and `origin/main` were fetched and equal at the required base SHA.
- Existing untracked `.agents/`, `docs/agent-runs/run-20260912-gate0-plan/`,
  and `video-intelligence-pipeline-prompt.md` on the canonical worktree were
  preserved; they were not copied or modified by this lane.
- `src/` contains only `src/README.md`; no Gate-0 implementation exists.
- `bash -n scripts/verify-workspace.sh` passed. The current verifier is a
  documentation/repository-hygiene verifier and must not be presented as
  runtime Gate-0 verification.

## Findings and implementation-plan recommendations

### 1. CLI lifecycle and legal stage order

The only legal production command sequence is:

```text
prepare → inventory → split → label → preflight → extract → embed → rank
         → evaluate → report
repeat (read-only, after a frozen run)
```

The later implementation plan should assign one small command/orchestration
module to the CLI boundary and one state-machine service to stage transitions.
The CLI must require `run`, canonical config, input root, output root, and an
explicit `run_id` or a documented deterministic creation rule. It must reject
an illegal predecessor as `BLOCKED`/exit 20, without creating downstream
artifacts. `repeat` must resolve a frozen manifest and never invoke a mutable
stage or rewrite an artifact.

The plan should include a table-driven test matrix for every legal edge,
every illegal predecessor, duplicate invocation, missing option, and repeat.
Human stdout is limited to the summary; machine-readable stderr emits exactly
one failure/control event for a failed invocation. The implementation must not
add a scheduler, queue, daemon, service, UI, or durable orchestration layer.

### 2. Exit/status projection

The CLI should preserve the normative distinction between stage execution,
benchmark validity, and process outcome. The required projection is:

| Condition | Stage / benchmark projection | Exit |
|---|---|---:|
| valid successful run; diagnostic criteria may then be evaluated | `SUCCEEDED`; `VALID`; `PASS` or `FAIL` | 0 / 10 |
| quality/resource failure with complete accounting | `FAILED`; `VALID`; `FAIL` | 10 |
| missing corpus/model/reviewer/fixture before a valid attempt | `BLOCKED`; `NOT_RUN`; `NOT_RUN`; stop `BLOCKED_PREREQUISITE` | 20 |
| identity/policy/leakage/coverage/invalidation violation | `FAILED`; `INVALID_PROTOCOL`; `INVALID_PROTOCOL` | 30 |
| unexpected local operational error | `FAILED` or `PARTIAL`; `NOT_RUN`; `NOT_RUN` | 40 |

Do not collapse `NOT_OBSERVED` into a failure or benchmark result. Do not map a
blocked prerequisite to a negative retrieval result. Keep stage, provider,
assertion, review, benchmark, and availability namespaces separate. Gate 0 has
no provider dispatch; any provider-like field is a logical seam/invocation
record only.

### 3. Identity, idempotency, and changed-input behavior

The implementation plan must make identity-bearing fields immutable and
path-independent:

- Use opaque lowercase IDs for occurrences, revisions, content, relations,
  intervals, windows, spaces, representations, runs, attempts, invocations,
  artifacts, assertions, policies, and tombstones. A path is only a locator;
  a digest proves byte equality, not ownership or canonicality.
- Define the stage idempotency key as
  `run_id + stage + input_digest + config_digest`, with effective policy and
  relevant version digests included in the input/config projection.
- On the same terminal input/configuration and output digest, return the prior
  output without creating a new stage attempt.
- A changed source/input digest, configuration, policy, arm/model, query or
  gold version, threshold, or sampling/profile digest starts a new run and
  cannot mutate the earlier run.
- Attempts are immutable. A retry gets a new `attempt_id`, links `retry_of`,
  seals the failed attempt, and records the unchanged-equivalence basis.
- Atomic publication must make an incomplete artifact unavailable; manifest
  stage transitions and artifact availability must not expose a partially
  written success.

The test plan should assert that changed-digest reruns leave the old manifest
and artifacts byte-for-byte unchanged, and that a path relocation with the
same declared revision/content identity does not silently create a new content
identity. Any digest/identity mismatch is protocol invalid, not a quality
failure.

### 4. Checkpoint, interruption, retry, and operational handoff

Each stage boundary is a durable checkpoint expressed in `run_manifest.json`
and the failure ledger, not an external scheduler state. A stage must publish
only after its immutable inputs, output digests, policy decision, attempt, and
terminal status are sealed. On interruption, project the stage as `PARTIAL`,
seal the failure/control event and any target accounting already observed, and
resume only through a new attempt against the same frozen run inputs. Never
resume by mutating an attempt or appending ambiguous rows to a published
artifact.

Retry rules are deliberately narrow:

1. permit one new attempt only for transient local I/O;
2. require identical input/config/tool/environment digests, target set, and
   error class;
3. link the new attempt with `retry_of` and record both attempts;
4. treat a second failure as operational failure/exit 40; and
5. preserve one terminal disposition for every target:
   `planned = succeeded + failed + omitted + quarantined`.

The operational handoff should be a compact run summary pointing to the frozen
run manifest, artifact digests, failure ledger, stop reason, and next permitted
action. It must distinguish `NOT_RUN` prerequisites from valid negative
evidence. The handoff must not recommend cloud fallback, model substitution,
archive expansion, or a later gate merely because a local run failed.

### 5. Repeatability and integration strategy

Plan two separately identified replays over frozen inputs:

- frozen-index query replay; and
- full-pipeline replay.

Compare a canonical identity/coverage projection containing source revision,
window and target mapping, selected frame identity/PTS, vector hashes or
canonical values, complete candidate identity/order, exact finite scores,
failure/omission ledger, and primary/secondary metrics. Runtime, host, RSS,
thermal, and timing observations may differ; absent thermal data is
`NOT_OBSERVED`. The first differing identity-bearing record blocks a
repeatability PASS. The candidate tie tuple remains score descending, bytewise
revision ID, normalized rational window start, bytewise window ID, then
bytewise candidate ID; a collision is an error, not implementation sort
stability.

Integration should use bounded checkpoints in the future implementation plan:

1. CLI/state machine and canonical config/identity projection;
2. prepare/inventory and policy/discovery boundary;
3. split/label/preflight frozen-input gate;
4. extract sampling and target conservation;
5. embed/rank deterministic projections;
6. evaluate/report and decision/status projection;
7. repeatability/retry/invalidation/rollback integration; and
8. final local-only verifier and prohibited-artifact checks.

Each checkpoint should have RED tests first, GREEN implementation, then
regression verification. Integration must be single-writer on the main agent;
no production implementation belongs in this lane or in the planning memo.

### 6. Rollback, invalidation, and retention

Policy expiry/revocation, source digest mismatch, or policy change must close
the complete dependency chain: source manifest → sample targets →
representations/vectors → rankings → metrics/gate decision, including caches
and projections. Mark enclosing artifacts `QUARANTINED`, append an
`INVALIDATION` event with the sorted affected-artifact membership digest, block
reads and rebuilds, and require a new authorized revision/run.

Rollback is idempotent and follows:

```text
AVAILABLE → QUARANTINED → CLEANUP_PENDING → CLEANED | TOMBSTONED
```

The implementation plan must test transition guards, repeated rollback calls,
cleanup failure, and blocked reads while cleanup is incomplete. Never restore a
quarantined artifact in place and never alter/delete source media. Tombstones
retain only policy-permitted audit data and no raw pixels, query text,
credentials, or unredacted locator unless explicitly permitted.

### 7. Verifier commands and what they may claim

Current planning-time checks should remain bounded to repository/documentation
state:

```bash
bash -n scripts/verify-workspace.sh
git status --short --branch
git rev-parse HEAD
git fetch --prune origin
git rev-list --left-right --count HEAD...origin/main   # canonical main only
find src -type f ! -name README.md -print                 # must be empty
git grep --cached -nE '(AIza|AKIA|ASIA|gh[pousr]_...)'   # secret audit pattern
```

The existing `scripts/verify-workspace.sh` should continue to verify lifecycle,
architecture-document integrity, reference-pack integrity, tracked secrets,
and absence of production source. It currently requires `main`; do not weaken
that guard to make a child lane appear green. Runtime Gate-0 behavior is
`NOT_OBSERVED` at planning time.

After separate implementation approval, the canonical plan should add a
narrow Gate-0 verifier/test entrypoint (recommended: `scripts/verify-gate0.sh`
or an equivalent explicitly versioned command) rather than pretending the
current workspace verifier validates runtime behavior. Its checks should cover
the future schema/fixture validator, CLI stage/order/idempotency matrix,
repeatability projection, no-network/provider sentinels, secret/redaction
failure-closed behavior, source preservation, target conservation, rollback /
invalidation, and prohibited later-gate artifacts. Any such verifier must run
with synthetic/fake adapters only and must not process real media, download
weights, or call providers.

The final implementation plan should require, at minimum:

```bash
bash -n scripts/verify-workspace.sh
bash -n scripts/verify-gate0.sh                  # future implementation file
bash scripts/verify-workspace.sh                 # canonical main worktree
bash scripts/verify-gate0.sh --offline --no-network
python -m pytest tests/gate0 -q                  # future approved test tree
git grep --cached -nE '<approved secret patterns>'
find src -type f ! -name README.md -print
```

These are planned commands, not commands run in this lane. The plan should
also require a clean-network sentinel proving DNS/proxy/provider calls are
denied and an artifact scan proving no Gate-1/2/3 dependencies (ASR, VDF,
cloud adapters, vector service, Drive, scheduler, UI, edit/export/render/QC,
or full-archive indexing) are present.

## Risks, blockers, and `NOT_OBSERVED`

- No CLI implementation, test tree, fixture catalog, machine-readable schema,
  or Gate-0 verifier exists at this base. All runtime behavior, atomicity,
  interruption recovery, retry equivalence, and repeatability remain
  `NOT_OBSERVED`.
- The future implementation plan must resolve exact module/file ownership and
  schema/test paths without creating them during this planning task. It must
  not invent a fourteenth artifact: attempts, invocations, relations,
  intervals, representations, rollback, invalidation, and tombstones remain
  records in their canonical owner files.
- The current repository verifier is intentionally not a Gate-0 runtime
  verifier. Extending it prematurely would create a false completion signal;
  use a separately scoped future verifier after implementation approval.
- No real corpus, two-reviewer label set, offline model feasibility result,
  target-machine resource result, or egress-enforcement runtime evidence was
  observed.

## Lane verdict

The approved specification is sufficiently explicit for the main agent to map
CLI/state, idempotency, repeatability, rollback, and verifier work into a
bounded implementation plan, provided the plan preserves the exact status/
exit matrix and keeps runtime claims as `NOT_OBSERVED`. No architecture change
or Gate-0 widening is recommended by this lane.

## Durable handoff evidence

- Initial memo commit: `501168579f975cda52f6936bd7ab6192d5f66e91`.
- Final lane commit is reported in the compact handoff envelope; it contains
  this memo and no production, test, fixture, schema, or runtime artifact.
