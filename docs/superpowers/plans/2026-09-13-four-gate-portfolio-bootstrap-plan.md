# Four-Gate Portfolio Bootstrap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` to implement this plan task-by-task. Use `superpowers:using-git-worktrees` before creating implementation worktrees; use `superpowers:test-driven-development` for behavior changes; use `superpowers:systematic-debugging` for unexpected failures; use `superpowers:requesting-code-review`, `superpowers:receiving-code-review`, and `superpowers:verification-before-completion` before completion claims. If the installed Superpowers package is unavailable, follow the repository-equivalent isolation/TDD/review/verification contracts and record that limitation.

**Goal:** Safely bootstrap one admin/canonical worktree plus four isolated Gate controller worktrees/branches and durable Gate-local control surfaces without disturbing the active Gate-0 diagnostic or canonical `main`.

**Architecture:** The existing `/Users/yusuf/Repos/video-intelligence-pipeline` worktree remains admin/reconciliation-only. Four sibling linked Git worktrees are created from explicitly resolved Gate execution bases, each on a long-lived controller branch. All controllers bind to one verified `PORTFOLIO_AUTHORITY_SHA`, immutable shared-contract refs, Gate-local ledgers, and conservative first-epoch resource limits. Actual Gate implementation begins only after bootstrap verification and later Gate-local authorization.

**Tech Stack:** Git linked worktrees; GitHub remote `origin`; Markdown/YAML/JSON control artifacts; shell verification; existing repository verifier/secret checks; existing Codex/Luna-Medium subagent lane protocol.

**Spec:** `docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design.md`

## Global Constraints

- One repository and one remote only: `Centaurioun/video-intelligence-pipeline`.
- Admin worktree remains `/Users/yusuf/Repos/video-intelligence-pipeline` and is not used as a Gate implementation scratch space.
- Gate worktrees must be exactly:
  - `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
  - `/Users/yusuf/Repos/video-intelligence-pipeline-gate1`
  - `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
  - `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`
- First-epoch controller branches must be exactly:
  - `controller/gate0/portfolio-v1`
  - `controller/gate1/portfolio-v1`
  - `controller/gate2/portfolio-v1`
  - `controller/gate3/portfolio-v1`
- No manual repository-file copying between Gate directories. Use `git worktree add`.
- No controller writes canonical `main`.
- Gate 0 must not be bootstrapped from a stale execution base. Its current provider-probe diagnostic must be terminal and independently reconciled first.
- Gate 1/2/3 may not be activated for implementation by bootstrap alone; bootstrap creates the isolated control surfaces only.
- Shared contracts remain immutable during portfolio epoch v1.
- Cross-Gate dependencies bind to exact SHAs/receipts, never symbolic `latest` refs.
- Initial simultaneous candidate-writer controller budget is at most 2. Heavy local execution remains separately bounded/serialized until measured resource evidence authorizes expansion.
- Repository subagents remain verified `gpt-5.6-luna` with reasoning `medium` unless explicit later user authority overrides that policy.
- No protected/archive media, scored/held-out Gate-0 execution, Issue #17 activation, Gate promotion, MPS/CUDA, provider/cloud inference, model download/change, Linux preservation mutation, Network Extension/system filtering, destructive cleanup, force push, hard reset, `git clean`, reflog destruction, or private-key export.
- Preserve all existing historical/preservation refs.
- If a required precondition is not proven, stop with an explicit blocked disposition rather than guessing.

---

## File Structure Created by Bootstrap

The bootstrap creates only control-plane artifacts needed to recover and operate the four Gate streams. It does not create Gate implementation code.

### Shared portfolio control artifacts

Create on a dedicated bootstrap/controller-initialization branch, never directly on `main`:

- `docs/portfolio/portfolio-v1/authority.yaml` — exact portfolio authority SHA, bootstrap run ID, design/plan refs, activation state.
- `docs/portfolio/portfolio-v1/shared-contracts.yaml` — immutable first-epoch shared-contract bindings and owners.
- `docs/portfolio/portfolio-v1/resource-policy.yaml` — conservative first-epoch controller/resource budgets.
- `docs/portfolio/portfolio-v1/worktrees.yaml` — worktree paths, controller branches, execution bases, creation verification.
- `docs/portfolio/portfolio-v1/bootstrap-receipt.md` — commands, measured refs, verification, terminal disposition.

### Gate-local control artifacts

Create one file per Gate on that Gate controller branch:

- `docs/gates/gate0/COORDINATOR_STATE.md`
- `docs/gates/gate1/COORDINATOR_STATE.md`
- `docs/gates/gate2/COORDINATOR_STATE.md`
- `docs/gates/gate3/COORDINATOR_STATE.md`

Each Gate state file must record:

- coordinator identity and exact scope;
- `PORTFOLIO_AUTHORITY_SHA`;
- `GATE_EXECUTION_BASE_SHA`;
- controller branch/worktree path;
- current maturity and evidence state;
- active authorization refs;
- exact shared-contract/dependency bindings;
- READY/BLOCKED/PARKED summary;
- latest milestone/receipt pointers;
- current blockers;
- next Gate-local action;
- explicit forbidden actions.

Detailed execution evidence continues under existing `docs/agent-runs/` conventions once Gate execution begins.

---

## Bootstrap Terminal Dispositions

Exactly one bootstrap terminal disposition must be emitted:

- `FOUR_GATE_PORTFOLIO_BOOTSTRAP_PASS`
- `FOUR_GATE_PORTFOLIO_BOOTSTRAP_NEEDS_WORK`
- `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_GATE0_DIAGNOSTIC_NONTERMINAL`
- `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_REPOSITORY_STATE`
- `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_WORKTREE_CONFLICT`
- `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_AUTHORITY_AMBIGUITY`

Bootstrap PASS means only that the controller worktrees/control surfaces are safely provisioned. It does not mean any Gate outcome passed.

---

### Task 1: Preflight Repository and Moving-State Gate

**Files:**
- Read: `AGENTS.md`
- Read: `docs/INDEX.md`
- Read: `docs/project/00_PROJECT_CHARTER.md`
- Read: `docs/project/01_CURRENT_STATE_AND_HANDOFF.md`
- Read: `docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md`
- Read: `docs/project/STATE_MAINTENANCE_PROTOCOL.md`
- Read: `docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design.md`
- Read: `docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design-approval.md`
- Read: this plan

**Interfaces:**
- Consumes: canonical Git/GitHub state and current Gate-0 handoff.
- Produces: exact `PORTFOLIO_AUTHORITY_SHA`, Gate-0 terminal/reconciliation readiness verdict, clean bootstrap preconditions.

- [ ] **Step 1: Enter only the admin worktree and inspect state without mutation**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
printf 'BRANCH=' && git branch --show-current
printf 'HEAD=' && git rev-parse HEAD
printf 'STATUS\n' && git status --short
printf 'REMOTE=' && git remote get-url origin
printf 'WORKTREES\n' && git worktree list --porcelain
```

Expected: repository is `Centaurioun/video-intelligence-pipeline`; existing local changes are preserved and reported, never auto-stashed/cleaned/reset.

- [ ] **Step 2: Fetch remote refs non-destructively**

```bash
git fetch --prune origin
printf 'LOCAL_MAIN=' && git rev-parse main
printf 'ORIGIN_MAIN=' && git rev-parse origin/main
if git merge-base --is-ancestor main origin/main; then
  echo LOCAL_MAIN_IS_ANCESTOR_OF_ORIGIN_MAIN
elif git merge-base --is-ancestor origin/main main; then
  echo ORIGIN_MAIN_IS_ANCESTOR_OF_LOCAL_MAIN
else
  echo MAIN_DIVERGED
fi
```

Do not fast-forward/merge/rebase here if the admin worktree has pre-existing state that makes synchronization unsafe. Record the state and use the verified remote canonical SHA as authority when allowed by repository protocol.

- [ ] **Step 3: Bind the current remote canonical authority**

```bash
PORTFOLIO_AUTHORITY_SHA="$(git rev-parse origin/main)"
printf '%s\n' "$PORTFOLIO_AUTHORITY_SHA"
git show --no-patch --format='%H%n%ci%n%s' "$PORTFOLIO_AUTHORITY_SHA"
```

Persist this exact value in the bootstrap receipt later. Never substitute a stale SHA supplied in a prompt.

- [ ] **Step 4: Verify the four-Gate design and plan are remotely durable**

```bash
git ls-remote --heads origin design/four-gate-portfolio-orchestration-20260913
git ls-remote --heads origin planning/four-gate-portfolio-bootstrap-20260913
```

Expected: both refs resolve. If the planning branch does not yet exist remotely, this task is running before the approved plan is durable; stop `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_REPOSITORY_STATE`.

- [ ] **Step 5: Determine whether the Gate-0 provider-probe diagnostic is terminally reconciled**

Read current `origin/main:docs/project/01_CURRENT_STATE_AND_HANDOFF.md` and the latest reconciliation pointer it names. Verify against the actual diagnostic branch/receipt.

Required condition for bootstrap execution:

```text
Gate-0 provider-probe diagnostic = terminal
AND
independent reconciliation = present on canonical main
AND
latest accepted Gate-0 continuation/execution base = unambiguous exact SHA
```

If any condition is false, make no branch/worktree/control-file changes and terminate:

`FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_GATE0_DIAGNOSTIC_NONTERMINAL`

This is an expected safe stop, not a failure of the design.

- [ ] **Step 6: Verify no conflicting Gate controller refs or filesystem paths exist**

```bash
for ref in \
  controller/gate0/portfolio-v1 \
  controller/gate1/portfolio-v1 \
  controller/gate2/portfolio-v1 \
  controller/gate3/portfolio-v1; do
  git show-ref --verify --quiet "refs/heads/$ref" && echo "LOCAL_REF_EXISTS $ref" || true
  git ls-remote --exit-code --heads origin "$ref" >/dev/null 2>&1 && echo "REMOTE_REF_EXISTS $ref" || true
done

for path in \
  /Users/yusuf/Repos/video-intelligence-pipeline-gate0 \
  /Users/yusuf/Repos/video-intelligence-pipeline-gate1 \
  /Users/yusuf/Repos/video-intelligence-pipeline-gate2 \
  /Users/yusuf/Repos/video-intelligence-pipeline-gate3; do
  if [ -e "$path" ]; then echo "PATH_EXISTS $path"; fi
done
```

If any existing ref/path is not already proven to be the exact intended bootstrap artifact, stop `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_WORKTREE_CONFLICT`. Do not delete, rename, reuse, or overwrite it automatically.

- [ ] **Step 7: Commit nothing in Task 1**

Task 1 is read-only preflight. If it passes, proceed to Task 2.

---

### Task 2: Resolve and Freeze the Four Gate Execution Bases

**Files:**
- Create later: `docs/portfolio/portfolio-v1/authority.yaml`
- Create later: `docs/portfolio/portfolio-v1/worktrees.yaml`
- Read current Gate-specific terminal/reconciliation evidence.

**Interfaces:**
- Consumes: `PORTFOLIO_AUTHORITY_SHA` from Task 1 and accepted Gate evidence.
- Produces: exact `GATE0_EXECUTION_BASE_SHA`, `GATE1_EXECUTION_BASE_SHA`, `GATE2_EXECUTION_BASE_SHA`, `GATE3_EXECUTION_BASE_SHA`.

- [ ] **Step 1: Resolve Gate 0 from terminally reconciled evidence**

Gate 0 must continue from the latest independently accepted substantive/closeout lineage named by current canonical handoff after the provider-probe diagnostic reconciliation.

Verify ancestry and remote existence:

```bash
git cat-file -e "${GATE0_EXECUTION_BASE_SHA}^{commit}"
git branch -r --contains "$GATE0_EXECUTION_BASE_SHA"
git show --no-patch --format='%H%n%ci%n%s' "$GATE0_EXECUTION_BASE_SHA"
```

Do not invent `GATE0_EXECUTION_BASE_SHA`. Resolve it from current evidence first, then execute the commands.

- [ ] **Step 2: Resolve Gate 1, 2 and 3 bases**

For each later Gate, inspect canonical architecture/handoff and search existing accepted Gate-specific implementation history. Use an existing accepted lineage only if repository evidence explicitly establishes one.

If no accepted Gate-specific implementation lineage exists, bind that Gate to:

```bash
GATE1_EXECUTION_BASE_SHA="$PORTFOLIO_AUTHORITY_SHA"
GATE2_EXECUTION_BASE_SHA="$PORTFOLIO_AUTHORITY_SHA"
GATE3_EXECUTION_BASE_SHA="$PORTFOLIO_AUTHORITY_SHA"
```

Record the evidence reason for each binding as either `EXISTING_ACCEPTED_LINEAGE` or `NO_PRIOR_ACCEPTED_LINEAGE_USE_PORTFOLIO_AUTHORITY`.

- [ ] **Step 3: Verify every base is a commit and is remotely recoverable**

```bash
for sha in \
  "$GATE0_EXECUTION_BASE_SHA" \
  "$GATE1_EXECUTION_BASE_SHA" \
  "$GATE2_EXECUTION_BASE_SHA" \
  "$GATE3_EXECUTION_BASE_SHA"; do
  git cat-file -e "${sha}^{commit}"
  git branch -r --contains "$sha"
done
```

If a base exists only as an unpushed local commit, stop `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_REPOSITORY_STATE`.

- [ ] **Step 4: Freeze a bootstrap run identifier without mutating `main`**

Use:

```bash
BOOTSTRAP_RUN_ID="run-$(date +%Y%m%d)-four-gate-portfolio-bootstrap-v1"
printf '%s\n' "$BOOTSTRAP_RUN_ID"
```

The exact observed ID is persisted in portfolio authority/receipt files.

---

### Task 3: Create the Bootstrap Evidence Branch and Shared Portfolio Contracts

**Files:**
- Create: `docs/portfolio/portfolio-v1/authority.yaml`
- Create: `docs/portfolio/portfolio-v1/shared-contracts.yaml`
- Create: `docs/portfolio/portfolio-v1/resource-policy.yaml`
- Create: `docs/portfolio/portfolio-v1/worktrees.yaml`
- Create: `docs/portfolio/portfolio-v1/bootstrap-receipt.md`

**Interfaces:**
- Consumes: exact SHAs/run ID from Tasks 1–2.
- Produces: immutable first-epoch portfolio control contract used by all Gate controller branches.

- [ ] **Step 1: Create one bootstrap evidence branch from current portfolio authority**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
git branch --no-track portfolio/bootstrap-v1 "$PORTFOLIO_AUTHORITY_SHA"
git worktree add /Users/yusuf/Repos/video-intelligence-pipeline-portfolio-bootstrap portfolio/bootstrap-v1
cd /Users/yusuf/Repos/video-intelligence-pipeline-portfolio-bootstrap
```

If branch/path already exists unexpectedly, stop rather than deleting it.

- [ ] **Step 2: Create `authority.yaml` with measured exact values**

Content schema:

```yaml
schema_version: 1
portfolio_epoch: portfolio-v1
bootstrap_run_id: <measured BOOTSTRAP_RUN_ID>
repository: Centaurioun/video-intelligence-pipeline
portfolio_authority_sha: <measured PORTFOLIO_AUTHORITY_SHA>
design:
  branch: design/four-gate-portfolio-orchestration-20260913
  approved_design_head: <verified current approved design head>
  spec_path: docs/superpowers/specs/2026-09-13-four-gate-portfolio-orchestration-design.md
plan:
  branch: planning/four-gate-portfolio-bootstrap-20260913
  plan_head: <verified remote plan head>
  path: docs/superpowers/plans/2026-09-13-four-gate-portfolio-bootstrap-plan.md
activation_state: BOOTSTRAP_ONLY
gate_execution_bases:
  gate0: <GATE0_EXECUTION_BASE_SHA>
  gate1: <GATE1_EXECUTION_BASE_SHA>
  gate2: <GATE2_EXECUTION_BASE_SHA>
  gate3: <GATE3_EXECUTION_BASE_SHA>
```

Replace angle-bracket values with measured exact values before writing. Angle brackets are schema notation here, not permitted in the committed file.

- [ ] **Step 3: Create `shared-contracts.yaml` from current canonical contracts**

Read `docs/architecture/CANONICAL_CONTRACTS.md`, Gate contracts, artifact/evidence schemas and any other contract explicitly consumed by more than one Gate. Record only actual cross-Gate contracts found in current authority.

Every entry must use:

```yaml
- contract_id: <stable descriptive id>
  owner: PORTFOLIO
  exact_ref_type: blob_or_commit
  exact_ref: <measured SHA>
  path: <repository path>
  consuming_gates: [<gate numbers>]
  policy: IMMUTABLE_PORTFOLIO_V1
```

Do not add speculative contracts. If ownership is ambiguous, record the ambiguity in the bootstrap receipt and stop `FOUR_GATE_PORTFOLIO_BOOTSTRAP_BLOCKED_AUTHORITY_AMBIGUITY` before activating controller worktrees.

- [ ] **Step 4: Create `resource-policy.yaml` with conservative first-epoch limits**

Commit exactly:

```yaml
schema_version: 1
portfolio_epoch: portfolio-v1
logical_controller_count: 4
max_simultaneous_candidate_writer_controllers: 2
canonical_integration_budget: 1
heavy_local_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
ffmpeg_or_model_heavy_exec:
  policy: SERIAL_OR_EXPLICIT_LEASE
  max_concurrent_without_new_measurement: 1
reasoning_subagents:
  policy: ADAPTIVE_READY_WORK
  repository_model: gpt-5.6-luna
  reasoning_effort: medium
writer_expansion:
  allowed_sequence: [2, 3, 4]
  requirement: MEASURED_ACCEPTED_MILESTONE_THROUGHPUT_WITHOUT_UNACCEPTABLE_CONTENTION_OR_REWORK
```

- [ ] **Step 5: Initialize `worktrees.yaml` before worktree creation**

Write intended mappings plus exact execution bases with state `PLANNED`:

```yaml
schema_version: 1
portfolio_epoch: portfolio-v1
worktrees:
  gate0:
    path: /Users/yusuf/Repos/video-intelligence-pipeline-gate0
    branch: controller/gate0/portfolio-v1
    execution_base_sha: <exact SHA>
    state: PLANNED
  gate1:
    path: /Users/yusuf/Repos/video-intelligence-pipeline-gate1
    branch: controller/gate1/portfolio-v1
    execution_base_sha: <exact SHA>
    state: PLANNED
  gate2:
    path: /Users/yusuf/Repos/video-intelligence-pipeline-gate2
    branch: controller/gate2/portfolio-v1
    execution_base_sha: <exact SHA>
    state: PLANNED
  gate3:
    path: /Users/yusuf/Repos/video-intelligence-pipeline-gate3
    branch: controller/gate3/portfolio-v1
    execution_base_sha: <exact SHA>
    state: PLANNED
```

- [ ] **Step 6: Create a bootstrap receipt skeleton containing only already-measured facts**

The receipt must contain sections for authority, preflight, Gate bases, shared contracts, resource policy, worktree creation, isolation verification, remote durability, non-actions, and terminal disposition. Do not pre-fill future checks as PASS.

- [ ] **Step 7: Validate control artifacts mechanically**

Use the repository Python if PyYAML is already available; otherwise use Ruby's standard YAML parser if present. Do not install a dependency solely for parsing these small YAML files.

```bash
python3 - <<'PY'
from pathlib import Path
try:
    import yaml
except ImportError:
    raise SystemExit(77)
for path in Path('docs/portfolio/portfolio-v1').glob('*.yaml'):
    yaml.safe_load(path.read_text())
    print('OK', path)
PY
status=$?
if [ "$status" -eq 77 ]; then
  ruby -e 'require "yaml"; Dir["docs/portfolio/portfolio-v1/*.yaml"].each { |p| YAML.load_file(p); puts "OK #{p}" }'
elif [ "$status" -ne 0 ]; then
  exit "$status"
fi
```

- [ ] **Step 8: Commit the portfolio control contract**

```bash
git add docs/portfolio/portfolio-v1
git diff --cached --check
git commit -m "chore: initialize four-gate portfolio authority"
```

Push this branch normally and verify fetched remote equality before Task 4.

---

### Task 4: Create the Four Controller Branches and Linked Worktrees

**Files:**
- Modify later in bootstrap branch: `docs/portfolio/portfolio-v1/worktrees.yaml`
- Gate-local state files are created in Task 5.

**Interfaces:**
- Consumes: four exact execution bases and durable portfolio contract.
- Produces: four isolated controller branches/worktrees.

- [ ] **Step 1: Return to admin repository and fetch the newly durable bootstrap branch**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
git fetch --prune origin
```

- [ ] **Step 2: Create Gate 0 controller branch/worktree**

```bash
git branch --no-track controller/gate0/portfolio-v1 "$GATE0_EXECUTION_BASE_SHA"
git worktree add /Users/yusuf/Repos/video-intelligence-pipeline-gate0 controller/gate0/portfolio-v1
```

- [ ] **Step 3: Create Gate 1 controller branch/worktree**

```bash
git branch --no-track controller/gate1/portfolio-v1 "$GATE1_EXECUTION_BASE_SHA"
git worktree add /Users/yusuf/Repos/video-intelligence-pipeline-gate1 controller/gate1/portfolio-v1
```

- [ ] **Step 4: Create Gate 2 controller branch/worktree**

```bash
git branch --no-track controller/gate2/portfolio-v1 "$GATE2_EXECUTION_BASE_SHA"
git worktree add /Users/yusuf/Repos/video-intelligence-pipeline-gate2 controller/gate2/portfolio-v1
```

- [ ] **Step 5: Create Gate 3 controller branch/worktree**

```bash
git branch --no-track controller/gate3/portfolio-v1 "$GATE3_EXECUTION_BASE_SHA"
git worktree add /Users/yusuf/Repos/video-intelligence-pipeline-gate3 controller/gate3/portfolio-v1
```

- [ ] **Step 6: Lock long-lived Gate worktrees against accidental pruning**

```bash
git worktree lock --reason 'four-gate portfolio-v1 controller' /Users/yusuf/Repos/video-intelligence-pipeline-gate0
git worktree lock --reason 'four-gate portfolio-v1 controller' /Users/yusuf/Repos/video-intelligence-pipeline-gate1
git worktree lock --reason 'four-gate portfolio-v1 controller' /Users/yusuf/Repos/video-intelligence-pipeline-gate2
git worktree lock --reason 'four-gate portfolio-v1 controller' /Users/yusuf/Repos/video-intelligence-pipeline-gate3
```

- [ ] **Step 7: Verify exact folder/branch/HEAD identities**

```bash
for n in 0 1 2 3; do
  path="/Users/yusuf/Repos/video-intelligence-pipeline-gate${n}"
  echo "=== gate${n} ==="
  git -C "$path" rev-parse --show-toplevel
  git -C "$path" branch --show-current
  git -C "$path" rev-parse HEAD
  git -C "$path" remote get-url origin
done

git -C /Users/yusuf/Repos/video-intelligence-pipeline worktree list --porcelain
```

Expected: each path maps to exactly its controller branch and previously frozen execution-base SHA; all remotes are the same repository.

- [ ] **Step 8: Do not push empty controller branches yet**

A controller branch becomes remotely durable when Task 5 adds and commits its Gate-local coordinator state. This avoids remote refs with no Gate-local bootstrap identity.

---

### Task 5: Initialize Gate-Local Coordinator State on Each Controller Branch

**Files:**
- Create: Gate 0 `docs/gates/gate0/COORDINATOR_STATE.md`
- Create: Gate 1 `docs/gates/gate1/COORDINATOR_STATE.md`
- Create: Gate 2 `docs/gates/gate2/COORDINATOR_STATE.md`
- Create: Gate 3 `docs/gates/gate3/COORDINATOR_STATE.md`

**Interfaces:**
- Consumes: portfolio authority/shared-contract/resource contract and Gate execution bases.
- Produces: one independently recoverable durable state file per Gate.

- [ ] **Step 1: Create Gate 0 state file**

Required first lines:

```text
# Gate 0 Coordinator State

I AM THE GATE-0 COORDINATOR.
I MAY COORDINATE ONLY GATE 0 — DIAGNOSTIC RETRIEVAL.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 0, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.
```

Then record measured `PORTFOLIO_AUTHORITY_SHA`, `GATE_EXECUTION_BASE_SHA`, branch/worktree, current Gate-0 maturity/disposition from canonical reconciliation, current Gate-0 diagnostic/receipt pointers, shared-contract bindings, resource policy pointer, READY/BLOCKED/PARKED summary and next action. Do not invent a post-diagnostic action not supported by current reconciliation.

- [ ] **Step 2: Create Gate 1 state file**

Required first lines:

```text
# Gate 1 Coordinator State

I AM THE GATE-1 COORDINATOR.
I MAY COORDINATE ONLY GATE 1 — REPRESENTATION / CAPABILITY BENCHMARK.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 1, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.
```

Initial work state must distinguish authorized bootstrap from later implementation authority. Preparatory possibilities may be listed, but no benchmark/model/provider winner may be asserted without evidence.

- [ ] **Step 3: Create Gate 2 state file**

Required first lines:

```text
# Gate 2 Coordinator State

I AM THE GATE-2 COORDINATOR.
I MAY COORDINATE ONLY GATE 2 — RELIABILITY / SCALE.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 2, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.
```

Record that reliability mechanisms require measured deficit evidence; no Redis/Kafka/vector-service/durable-scheduler adoption is authorized by bootstrap.

- [ ] **Step 4: Create Gate 3 state file**

Required first lines:

```text
# Gate 3 Coordinator State

I AM THE GATE-3 COORDINATOR.
I MAY COORDINATE ONLY GATE 3 — EDITING / QC.
I MAY READ ALL PROJECT AUTHORITY.
I MAY NOT WIDEN GATE 3, ALTER SHARED CONTRACTS UNILATERALLY, PROMOTE ANOTHER GATE, OR MERGE DIRECTLY TO CANONICAL MAIN.
```

Record that synthetic temporal/edit/QC preparation may later be separately authorized, while protected-media editing/export and production promotion remain prohibited.

- [ ] **Step 5: Commit and push each Gate state independently**

For each Gate:

```bash
git -C <gate-path> add docs/gates/gateN/COORDINATOR_STATE.md
git -C <gate-path> diff --cached --check
git -C <gate-path> commit -m "chore(gateN): initialize portfolio-v1 coordinator state"
git -C <gate-path> push -u origin controller/gateN/portfolio-v1
```

In execution replace `<gate-path>` and `N` with the exact Gate-specific values. Do not run the literal placeholders.

- [ ] **Step 6: Fresh-fetch and verify all four remote controller refs equal local heads**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
git fetch --prune origin
for n in 0 1 2 3; do
  local_sha="$(git -C "/Users/yusuf/Repos/video-intelligence-pipeline-gate${n}" rev-parse HEAD)"
  remote_sha="$(git rev-parse "origin/controller/gate${n}/portfolio-v1")"
  printf 'gate%s local=%s remote=%s\n' "$n" "$local_sha" "$remote_sha"
  test "$local_sha" = "$remote_sha"
done
```

---

### Task 6: Verify Physical and Semantic Isolation

**Files:**
- Read-only verification across admin and four Gate worktrees.
- Modify later: portfolio bootstrap receipt/worktrees manifest.

**Interfaces:**
- Consumes: created worktrees/controller refs.
- Produces: measured isolation evidence.

- [ ] **Step 1: Verify each controller has a distinct Git index/worktree identity**

```bash
for n in 0 1 2 3; do
  path="/Users/yusuf/Repos/video-intelligence-pipeline-gate${n}"
  echo "=== gate${n} ==="
  git -C "$path" rev-parse --git-dir
  git -C "$path" rev-parse --git-common-dir
  git -C "$path" rev-parse --show-toplevel
done
```

Expected: distinct linked-worktree git dirs and top-level paths; common Git object store is shared.

- [ ] **Step 2: Verify no Gate branch is checked out in more than one worktree**

```bash
git -C /Users/yusuf/Repos/video-intelligence-pipeline worktree list --porcelain
```

Review all `branch` entries and reject duplicates for the four controller branches.

- [ ] **Step 3: Verify a Gate-local uncommitted sentinel cannot appear in sibling worktrees**

Use an untracked file inside each Gate's already-created `docs/gates/gateN/` directory, then remove only that exact sentinel after observation:

```bash
for n in 0 1 2 3; do
  own="/Users/yusuf/Repos/video-intelligence-pipeline-gate${n}/docs/gates/gate${n}/.worktree-isolation-sentinel"
  printf 'gate%s\n' "$n" > "$own"
  for m in 0 1 2 3; do
    candidate="/Users/yusuf/Repos/video-intelligence-pipeline-gate${m}/docs/gates/gate${n}/.worktree-isolation-sentinel"
    if [ "$m" -eq "$n" ]; then
      test -f "$candidate"
    else
      test ! -e "$candidate"
    fi
  done
  rm "$own"
done
```

This is a controlled bootstrap-only temporary artifact. Do not use `git clean`.

- [ ] **Step 4: Verify admin worktree was not used for Gate-local commits**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
git status --short
```

Compare with the Task-1 preflight status. Bootstrap must not erase or silently absorb pre-existing admin state.

- [ ] **Step 5: Verify controller branch scope**

For each Gate compare its controller base to HEAD and require that bootstrap additions are Gate-local control files only. Any production implementation edit is a bootstrap scope violation.

---

### Task 7: Finalize Shared Bootstrap Evidence and Remote Durability

**Files:**
- Modify: `docs/portfolio/portfolio-v1/worktrees.yaml`
- Modify: `docs/portfolio/portfolio-v1/bootstrap-receipt.md`

**Interfaces:**
- Consumes: measured worktree/controller verification.
- Produces: durable bootstrap closeout evidence.

- [ ] **Step 1: Return to bootstrap evidence worktree**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-portfolio-bootstrap
```

- [ ] **Step 2: Update every worktree state from `PLANNED` to `VERIFIED` only after measurement**

For each Gate record:

- exact path;
- controller branch;
- original execution-base SHA;
- final controller bootstrap HEAD SHA;
- remote ref SHA;
- common remote URL;
- state `VERIFIED`.

- [ ] **Step 3: Complete bootstrap receipt from observed evidence**

Receipt must include:

- bootstrap run ID;
- `PORTFOLIO_AUTHORITY_SHA`;
- four `GATE_EXECUTION_BASE_SHA` values and evidence reasons;
- design/approval/plan branch and commit/blob refs;
- shared-contract bindings;
- resource policy;
- admin preflight state;
- all worktree paths/branches/HEADs;
- isolation-test evidence;
- remote controller-branch equality checks;
- explicit statement that no actual Gate implementation was begun;
- explicit forbidden/non-actions;
- terminal disposition.

- [ ] **Step 4: Validate YAML and Markdown diff**

```bash
git diff --check
python3 - <<'PY'
from pathlib import Path
try:
    import yaml
except ImportError:
    raise SystemExit(77)
for path in Path('docs/portfolio/portfolio-v1').glob('*.yaml'):
    yaml.safe_load(path.read_text())
    print('OK', path)
PY
status=$?
if [ "$status" -eq 77 ]; then
  ruby -e 'require "yaml"; Dir["docs/portfolio/portfolio-v1/*.yaml"].each { |p| YAML.load_file(p); puts "OK #{p}" }'
elif [ "$status" -ne 0 ]; then
  exit "$status"
fi
```

- [ ] **Step 5: Run repository workspace verifier and high-confidence secret scan using current repository commands**

Read `AGENTS.md`/`docs/INDEX.md` for the exact current verifier and secret-scan commands. Execute them from the bootstrap evidence worktree. Classify unrelated pre-existing failures separately; do not relabel them as bootstrap PASS.

- [ ] **Step 6: Commit closeout evidence**

```bash
git add docs/portfolio/portfolio-v1/worktrees.yaml docs/portfolio/portfolio-v1/bootstrap-receipt.md
git diff --cached --check
git commit -m "docs: close four-gate portfolio bootstrap"
```

- [ ] **Step 7: Push and verify remote durability**

```bash
git push -u origin portfolio/bootstrap-v1
git fetch --prune origin
local_sha="$(git rev-parse HEAD)"
remote_sha="$(git rev-parse origin/portfolio/bootstrap-v1)"
printf 'LOCAL=%s\nREMOTE=%s\n' "$local_sha" "$remote_sha"
test "$local_sha" = "$remote_sha"
```

- [ ] **Step 8: Re-fetch canonical main without modifying it**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline
git fetch --prune origin
printf 'ORIGIN_MAIN_AFTER_BOOTSTRAP=' && git rev-parse origin/main
```

If canonical main advanced during bootstrap, record `PORTFOLIO_BASE_ADVANCED_RECONCILIATION_REQUIRED`. Do not silently rebase the Gate controller branches.

---

### Task 8: Independent Bootstrap Certification

**Files:**
- Create on `portfolio/bootstrap-v1`: `docs/portfolio/portfolio-v1/bootstrap-certification.md`

**Interfaces:**
- Consumes: frozen bootstrap closeout candidate.
- Produces: independent evidence that worktree/control-plane bootstrap matches the design without Gate implementation leakage.

- [ ] **Step 1: Freeze the substantive bootstrap candidate SHA**

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-portfolio-bootstrap
BOOTSTRAP_CANDIDATE_SHA="$(git rev-parse HEAD)"
printf '%s\n' "$BOOTSTRAP_CANDIDATE_SHA"
```

No control-plane semantics may change after this SHA without recertification.

- [ ] **Step 2: Run three independent certification lanes in parallel if the harness supports verified Luna Medium**

Certifier A — authority/isolation:
- admin worktree preserved;
- exact four Gate worktrees/branches;
- no Gate implementation started;
- no main writes;
- no preservation mutation;
- current Gate-0 continuation base is terminally reconciled and correctly bound.

Certifier B — contracts/dependencies:
- portfolio authority/bases exact;
- shared-contract set actual, not speculative;
- dependency refs immutable;
- Gate-local state files match Gate scopes/maturity ceilings;
- Gate 1/2/3 have no unauthorized outcome claims.

Certifier C — durability/resources/recovery:
- controller refs remotely durable;
- bootstrap branch remotely durable;
- worktree locks/paths match manifest;
- resource policy enforces 2-writer ramp and bounded heavy execution;
- recovery claims do not exceed observed durability.

Each certifier must review the same `BOOTSTRAP_CANDIDATE_SHA` and return exactly `PASS`, `NEEDS_WORK`, or `BLOCKED` with a committed memo under a bootstrap run/certification directory. If the harness cannot verify Luna Medium, do not spawn uncertified children; perform equivalent clearly labeled main-controller certification and record the limitation.

- [ ] **Step 3: Resolve findings without changing production/Gate implementation**

Only bootstrap control-plane/documentation defects may be remediated. Any need to change Gate production code, current Gate-0 diagnostic evidence, shared scientific contracts, or canonical main is out of bootstrap scope and returns `NEEDS_WORK`/`BLOCKED`.

- [ ] **Step 4: Write certification closeout**

Record:

```text
BOOTSTRAP_CERTIFIED_CANDIDATE_SHA=<exact substantive bootstrap SHA>
BOOTSTRAP_CLOSEOUT_HEAD_SHA=<later documentation-only SHA>
REMOTE_DURABILITY=PASS|FAIL
```

Also record all certifier verdicts and any canonical-main drift disposition.

- [ ] **Step 5: Commit/push certification evidence and fresh-verify remote equality**

After a fresh fetch, non-force push only if fast-forward-safe. Fetch again and require local bootstrap branch HEAD equals `origin/portfolio/bootstrap-v1`.

---

### Task 9: Stop Before Gate Execution and Hand Off to the User

**Files:**
- No new production files.

**Interfaces:**
- Consumes: certified bootstrap state.
- Produces: compact terminal report and exact Codex-project folder mapping for manual UI setup.

- [ ] **Step 1: Emit one terminal disposition**

On successful certification:

`FOUR_GATE_PORTFOLIO_BOOTSTRAP_PASS`

Otherwise use the most specific blocked/needs-work disposition defined above.

- [ ] **Step 2: Report the four Codex project roots**

```text
Video Intelligence Pipeline — Gate 0
/Users/yusuf/Repos/video-intelligence-pipeline-gate0

Video Intelligence Pipeline — Gate 1
/Users/yusuf/Repos/video-intelligence-pipeline-gate1

Video Intelligence Pipeline — Gate 2
/Users/yusuf/Repos/video-intelligence-pipeline-gate2

Video Intelligence Pipeline — Gate 3
/Users/yusuf/Repos/video-intelligence-pipeline-gate3
```

Codex project creation in the UI is a user action unless the current Codex harness explicitly provides a safe supported project-registration action. Do not invent undocumented UI automation.

- [ ] **Step 3: Report exact evidence pointers**

Include:

- current canonical `origin/main` SHA;
- `PORTFOLIO_AUTHORITY_SHA`;
- four Gate execution-base SHAs;
- four controller branch bootstrap HEAD SHAs;
- bootstrap certified candidate SHA;
- bootstrap closeout SHA;
- portfolio bootstrap remote SHA;
- remote durability;
- any canonical-main drift disposition;
- exact Gate state file paths;
- confirmation that Gate implementation has not begun.

- [ ] **Step 4: STOP**

Do not automatically issue or execute Gate 0/1/2/3 implementation tasks. The next phase is four fresh ChatGPT Gate coordinator bootstraps plus separately authorized Gate-local planning/execution.

---

## Dependency Graph / Parallelism

Bootstrap administrative mutations are intentionally serialized until the controller worktrees exist:

```text
Task 1 preflight
  -> Task 2 exact bases
  -> Task 3 portfolio authority
  -> Task 4 four linked worktrees
  -> Task 5 Gate-local state commits
  -> Task 6 isolation verification
  -> Task 7 closeout evidence
  -> Task 8 parallel certification
  -> Task 9 stop/handoff
```

Within Task 5, the four Gate-local state-file authoring/verification steps are independent once the shared portfolio contract is frozen and may be prepared in parallel by four verified Luna Medium lanes with exclusive ownership, while the main/admin controller remains the sole integrator of bootstrap-wide evidence. Task 8 certification lanes should run in parallel from one immutable candidate SHA.

Do not parallelize Git worktree add/remove/lock/prune operations; serialize them because they mutate shared Git administrative state.

---

## Plan Self-Review Results

### Spec coverage

Covered design requirements:

- one repository/admin worktree + four sibling linked worktrees;
- four controller branches;
- two-base authority/execution model;
- Gate-0 nonterminal diagnostic hard prerequisite;
- Gate scopes/maturity ceilings;
- Gate-local durable state;
- immutable first-epoch shared contracts;
- exact cross-Gate dependency bindings;
- resource ramp and heavy-exec bounds;
- serialized Git administration;
- remote durability/recovery evidence;
- temporary portfolio bootstrap/reconciliation surface;
- no canonical-main writes;
- no Gate implementation during bootstrap;
- final independent certification.

No design requirement was intentionally omitted.

### Placeholder scan

The plan contains angle-bracket tokens only inside schemas/examples that explicitly require runtime substitution with measured values, or in explanatory pseudo-command sections that explicitly state not to execute literal placeholders. No committed bootstrap artifact may retain those tokens.

### Interface consistency

The exact names are consistent across tasks:

- `PORTFOLIO_AUTHORITY_SHA`
- `GATE0_EXECUTION_BASE_SHA`
- `GATE1_EXECUTION_BASE_SHA`
- `GATE2_EXECUTION_BASE_SHA`
- `GATE3_EXECUTION_BASE_SHA`
- `portfolio/bootstrap-v1`
- `controller/gate0/portfolio-v1` through `controller/gate3/portfolio-v1`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` through `...-gate3`
- `docs/portfolio/portfolio-v1/*`
- `docs/gates/gateN/COORDINATOR_STATE.md`

### Scope correctness

This plan provisions control-plane Git/worktree state only. It explicitly stops before Gate implementation. The still-running Gate-0 provider-probe diagnostic is a hard activation precondition rather than an inferred execution base.
