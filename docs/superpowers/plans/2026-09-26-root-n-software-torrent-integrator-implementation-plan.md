# Root N Software Torrent Integrator Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Integrate the exact accepted Roots I–M into one remotely durable Root-N software candidate, close only DEF-8 and the frozen A-prime coordinator convergence delta, preserve Root-H authority semantics, and produce a complete cold-review handoff for Root O.

**Architecture:** Start from frozen `main@72c71b7474968fa2dc88ecf9145489226a4cc986`, first create a separately pinned additive Root-N authority projection on the existing admin branch, then create an isolated Root-N execution worktree. Merge immutable durable heads in the diagnostic order `I → J → K → L → M`, proving each boundary. After the pre-repair union, use TDD to add the narrow G→K cross-binding helper and the one-keyword coordinator A-prime repair while keeping `gate3.functional_prototype` diagnostic-only.

**Tech Stack:** Git/Git worktrees; Python 3.14-compatible project runtime plus the pre-existing Gate-0 Python 3.11 environment where required; pytest; stdlib JSON; repository verifiers; local FFmpeg/ffprobe only where existing synthetic/generated tests invoke them; no dependency installation, provider/model execution, protected media, or production export.

**Spec:** `docs/superpowers/specs/2026-09-26-root-n-software-torrent-integrator-design.md`

## Global Constraints

- Frozen canonical base: `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- Frozen Root-I durable head: `9a71350365d94e296255991d9628aeaf213bf459`.
- Frozen Root-J durable head: `5cc12163cb251b3fc0b48d5785f5690a1701342e`.
- Frozen Root-K durable head: `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`.
- Frozen Root-L durable head: `10d496d723fcee601fe6e274e5325a3591fb74a9`.
- Frozen Root-M durable head: `b6265e3d758b7d66937852165f7432f78b22a170`.
- Accepted Root-L product terminal is `a04daad5a6494328d06561c8984fcb28a841d220`; ignore stale top-level `a951...` handoff metadata.
- Frozen K public-interface digest: `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`.
- Root-N identity: `root-n-software-torrent-integrator`.
- Root-N goal: `goal-20260925-root-n-software-torrent-integrator`.
- Root-N branch: `execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator`.
- Preserve merge history; no squash, tree overlay, accepted-history rewrite, silent rebase, hard reset, git clean, force push, reflog expiration, worktree destruction, or object pruning.
- `scripts/verify-workspace.sh` is read-only in Root N.
- `src/gate3/functional_prototype.py` is read-only and remains diagnostic-only/nonclaimable.
- Root-N product source writes are limited to `src/vip_fvs/source_adapter.py` and `src/vip_fvs/coordinator.py`.
- Root-N test writes are limited to `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`, `tests/gate3/test_receipt_authoritative_subject_binding.py`, and `tests/gate3/test_receipt_honest_path_preservation.py`.
- No provider/model calls, model downloads, protected/archive media, production render/export, Gate promotion, or canonical-main mutation.
- Source media remains immutable.
- Evidence classes remain exactly `MEASURED`, `MATCHED`, `VISUALLY_OBSERVED`, `AUDIO_OBSERVED`, `EDITORIAL_INFERENCE`; `NOT_OBSERVED` remains status only.
- Exact temporal work uses source-native PTS/timebase only; never infer VFR frames with seconds × nominal FPS.
- Any need to modify a path outside the exact task-packet surface is a STOP condition.
- Any move of canonical main from the frozen base before or during Root-N execution is a STOP condition.
- GitHub fetch/push is authorized only for this repository's source-control verification/durability during the later owner-approved execution; no other network egress is implied.
- No dependency installation. If a required pre-existing runtime is absent, record `BLOCKED_ENVIRONMENT_PREREQUISITE` and stop.
- On any unexpected failure, preserve the current commit/worktree, append the observed state to `PROBLEMS.json`, invoke systematic-debugging, and do not mutate further until the cause is classified. Recovery is additive only: successor commit/revert-style correction or a separately authorized successor worktree from the last accepted checkpoint. Never discard the failing evidence state.
- Every logical checkpoint name is metadata only. Shell commands must resolve the recorded SHA from `MERGE_CHECKPOINTS.json`; never assume a logical checkpoint label is a Git tag/ref.

## File Structure

**Admin-branch writes**
- Modify: `.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`
- Create: `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-software-torrent-integrator-authorization-20260926-v1.json`
- Create: `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260925-root-n-software-torrent-integrator/task-packet.json`

**Root-N product writes**
- Modify: `src/vip_fvs/source_adapter.py`
- Modify: `src/vip_fvs/coordinator.py`

**Root-N test writes**
- Create: `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`
- Modify: `tests/gate3/test_receipt_authoritative_subject_binding.py`
- Modify: `tests/gate3/test_receipt_honest_path_preservation.py`

**Root-N durable evidence**
- Create: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/CONTEXT.md`
- Create: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json`
- Create: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/REPAIR_EVIDENCE.json`
- Create: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json`
- Create: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/PROBLEMS.json`
- Create: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json`

**Always read-only**
- `scripts/verify-workspace.sh`
- `src/gate3/functional_prototype.py`
- `src/gate3/receipt.py`
- `src/gate3/evidence.py`
- `src/gate3/refinement.py`
- `src/gate3/qc.py`
- Roots I/J/K/L/M
- canonical `main`

## Review Focus

- A prepared Root-G result paired with the wrong but individually valid Gate-0 policy/inventory must refuse rather than form a `SourceBinding`; Task 7 pins cross-source pairing.
- A source whose bytes change after Root-G preparation but before binding must refuse on byte-count/SHA mismatch; Task 7 pins live rehash.
- Revision IDs that differ only because one looks like a content digest must still refuse; Task 7 pins no-normalization behavior.
- A-prime coordinator wiring must pass the existing `authoritative` object itself, not reconstruct/reload a lookalike; Task 8 pins AST/call-shape behavior.
- Functional-prototype CFR/VFR runs must remain diagnostic/nonclaimable after the coordinator fix; Task 8 pins the deliberate Lane-D boundary.

---

### Task 1: Freeze execution authority and materialize Root N

**Files:**
- Modify on admin branch: `.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`
- Create on admin branch: `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-software-torrent-integrator-authorization-20260926-v1.json`
- Create on admin branch: `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260925-root-n-software-torrent-integrator/task-packet.json`
- Create on Root-N branch: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/CONTEXT.md`

**Interfaces:**
- Consumes: owner-approved Root-N spec and implementation plan; canonical admin branch; frozen main and I–M refs.
- Produces: one pinned admin-authority SHA, one isolated Root-N branch/worktree at exact base, exact task-packet write authority.

- [ ] **Step 1: Read the implementation-time Superpowers skills before any Git mutation**

Read:
- `using-git-worktrees`
- `test-driven-development`
- `systematic-debugging`
- `verification-before-completion`

Expected: execution follows those skills; unexpected failures are debugged before proposing repairs.

- [ ] **Step 2: Verify every frozen remote input before writing anything**

Run from the canonical repository:

```bash
git fetch origin   main   execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure   execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure   execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure   execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion   execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure   execution/execution-portfolio-20260924-v1/bootstrap
git rev-parse origin/main
git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-i-gate0-runtime-closure
git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-j-gate1-framework-closure
git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure
git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-l-gate2-reliability-completion
git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-m-editorial-render-qc-closure
git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap
```

Save the final line as `ADMIN_BASE_SHA`; it is the admin head this execution inspected. Before any admin commit/push, require the admin worktree HEAD and freshly fetched remote admin head to still equal `ADMIN_BASE_SHA`.

Expected exact outputs for main and I–M, in order:
- `72c71b7474968fa2dc88ecf9145489226a4cc986`
- `9a71350365d94e296255991d9628aeaf213bf459`
- `5cc12163cb251b3fc0b48d5785f5690a1701342e`
- `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`
- `10d496d723fcee601fe6e274e5325a3591fb74a9`
- `b6265e3d758b7d66937852165f7432f78b22a170`

The admin SHA is intentionally not hard-coded here because the approved additive projection is created during execution; it must remain byte-for-byte the same fetched head until Step 7 begins.

Any main/I–M mismatch: STOP with `BLOCKED_STALE_IMMUTABLE_INPUT`. Any admin movement before the projection commit: STOP with `BLOCKED_STALE_ADMIN_AUTHORITY`.

- [ ] **Step 3: Verify product-terminal ancestry and K→L ancestry**

Run:

```bash
git merge-base --is-ancestor 49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f 9a71350365d94e296255991d9628aeaf213bf459
git merge-base --is-ancestor bf861a9de7925f91aecdb9c88ffda026864f0c55 5cc12163cb251b3fc0b48d5785f5690a1701342e
git merge-base --is-ancestor ba4e0f84d957c048fd77f6b48e32506fd5975b73 0c76c8fc7bc59985da4ab732fd64b9b3305cec9f
git merge-base --is-ancestor a04daad5a6494328d06561c8984fcb28a841d220 10d496d723fcee601fe6e274e5325a3591fb74a9
git merge-base --is-ancestor ead6206a449c39ed8396220f1a6340ba56dc4f87 b6265e3d758b7d66937852165f7432f78b22a170
git merge-base --is-ancestor 0c76c8fc7bc59985da4ab732fd64b9b3305cec9f 10d496d723fcee601fe6e274e5325a3591fb74a9
```

Expected: all commands exit 0. Any failure: STOP with `BLOCKED_ANCESTRY_MISMATCH`.

- [ ] **Step 4: Confirm required pre-existing runtimes without installing anything**

Run:

```bash
/Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -VV
/Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -VV
command -v ffmpeg
command -v ffprobe
```

Expected:
- project `.venv` reports Python 3.14.x for exact K digest proof;
- Gate-0 environment exists for the frozen Gate-0 verifier/suite;
- local ffmpeg/ffprobe are already installed.

If not: STOP with `BLOCKED_ENVIRONMENT_PREREQUISITE`; do not install.

- [ ] **Step 5: Create the additive Root-N authority record on the canonical admin branch**

In the existing serialized admin worktree, create:

```text
.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-software-torrent-integrator-authorization-20260926-v1.json
```

Required identity fields:
- `schema_version = "portfolio-root-expansion-authorization.v1"`
- `portfolio_id = "execution-portfolio-20260924-v1"`
- `record_type = "OWNER_AUTHORIZED_ROOT_EXPANSION"`
- exact Root-N `root_id`, `goal_id`, branch, and base SHA;
- additive/non-rewrite semantics;
- `IMPLEMENTATION_AUTHORIZED=true` only because this task executes after explicit owner approval of this plan;
- `CROSS_ROOT_MERGE_AUTHORIZED=true` only for exact I/J/K/L/M durable heads into Root N;
- `CANONICAL_MAIN_INTEGRATION_AUTHORIZED=false`;
- `GATE_PROMOTION_AUTHORIZED=false`;
- prohibited provider/model/protected-media/production/destructive-Git scope.

Do not modify any older authority record.

- [ ] **Step 6: Add the exact Root-N root slot and exact task packet**

Modify admin `manifest.json` by appending one Root-N slot whose identity exactly matches the authority record.

Create task packet:

```text
.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260925-root-n-software-torrent-integrator/task-packet.json
```

Use `schema_version="execution-root-task-packet.v1"`.

Its `exclusive_write_paths_or_domains` must be exact paths, not wildcards:

```text
src/gate1/schema_validator.py
src/gate2/artifacts.py
src/gate2/decision.py
src/gate2/faults.py
src/gate2/recovery.py
src/gate2/verify.py
src/vip_fvs/source_adapter.py
src/vip_fvs/coordinator.py
tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py
tests/gate3/test_receipt_authoritative_subject_binding.py
tests/gate3/test_receipt_honest_path_preservation.py
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/CONTEXT.md
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/REPAIR_EVIDENCE.json
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/PROBLEMS.json
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json
```

Explicitly prohibit `scripts/verify-workspace.sh`, `src/gate3/functional_prototype.py`, all other product paths, canonical main, provider/model/protected-media/production/Gate-promotion activity.

- [ ] **Step 7: Validate, commit, push, fetch back, and pin the admin projection**

Immediately before committing, run:

```bash
git fetch origin execution/execution-portfolio-20260924-v1/bootstrap
test "$(git rev-parse HEAD)" = "$ADMIN_BASE_SHA"
test "$(git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap)" = "$ADMIN_BASE_SHA"
```

Any failed equality: STOP with `BLOCKED_STALE_ADMIN_AUTHORITY`.

Run JSON parsing over all three changed admin files, inspect the diff, then:

```bash
git status --short
git diff --check
git diff -- .orchestration/portfolios/execution-portfolio-20260924-v1/
git add   .orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json   .orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-software-torrent-integrator-authorization-20260926-v1.json   .orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260925-root-n-software-torrent-integrator/task-packet.json
git commit -m "chore(root-n): authorize exact convergence integration"
git push origin HEAD:execution/execution-portfolio-20260924-v1/bootstrap
git fetch origin execution/execution-portfolio-20260924-v1/bootstrap
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap)"
```

Expected: fast-forward push; equality true. Record this exact SHA as `ROOT_N_ADMIN_AUTHORITY_SHA`.

- [ ] **Step 8: Create the isolated Root-N branch/worktree from exact frozen main**

Use `using-git-worktrees`. The branch must start at:

```text
72c71b7474968fa2dc88ecf9145489226a4cc986
```

Expected worktree naming family:

```text
/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-n
```

Do not reuse a dirty worktree.

- [ ] **Step 9: Create and commit Root-N context**

Create `CONTEXT.md` with:
- spec path/blob;
- plan path/blob;
- `ROOT_N_ADMIN_AUTHORITY_SHA`;
- frozen base;
- I–M durable/product-terminal SHAs;
- K digest;
- exact write set;
- prohibited scope;
- Lane-D ruling.

Commit:

```bash
git add .orchestration/software-architecture-completion-20260925-v1/goals/root-n/CONTEXT.md
git commit -m "chore(root-n): freeze convergence context"
```

- [ ] **Step 10: Prove Root-N SOURCE-AUTH before any builder merge**

Run:

```bash
python3 tests/scripts/test_verify_workspace_source_authorization.py
bash scripts/verify-workspace.sh 2>&1 | tee /tmp/root-n-workspace-premerge.log
grep '^SOURCE-AUTH' /tmp/root-n-workspace-premerge.log
```

Expected SOURCE-AUTH facts:
- `current-root-identity=RESOLVED:root-n-software-torrent-integrator`
- `current-write-root=root-n-software-torrent-integrator`
- `unauthorized-count=0`
- no SOURCE-AUTH DENY
- non-truncated output.

Do not require the whole verifier to exit 0.

---

### Task 2: Integrate Root I and prove Gate-0 preservation

**Files:**
- Create/update: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json`
- No Root-I file may be manually rewritten during this task.

**Interfaces:**
- Consumes: exact Root-I durable head.
- Produces: `AFTER_I` history-preserving checkpoint.

- [ ] **Step 1: Merge the exact Root-I durable head**

Run:

```bash
git merge --no-ff --no-edit 9a71350365d94e296255991d9628aeaf213bf459
```

Expected: clean merge. Any conflict: STOP with `BLOCKED_INTEGRATION_CONFLICT_ROOT_I`; do not resolve opportunistically.

- [ ] **Step 2: Run the frozen Root-I suite**

Run:

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q -p no:cacheprovider
```

Expected: 0 failed/errors. Record exact pass/skip counts; do not hard-code historical counts as current proof.

- [ ] **Step 3: Run the complete Gate-0 verifier battery**

Run:

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py   --config --digests --schemas --repeatability --repeat-comparison-closure   --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts   --no-provider --sampling --target-conservation --selected-stream --representations   --ranking --determinism --metrics --decision-precedence --retention --rollback --invalidation
```

Expected: exit 0.

- [ ] **Step 4: Record, push, and fetch back `AFTER_I`**

Append exact parent/input/output/test evidence to `MERGE_CHECKPOINTS.json`, commit the evidence if needed, then push Root N non-force and fetch back.

Require local SHA == remote SHA.

---

### Task 3: Integrate Root J and prove Gate-1 preservation

**Files:**
- Update: `MERGE_CHECKPOINTS.json`

**Interfaces:**
- Consumes: `AFTER_I`, exact Root-J durable head.
- Produces: `AFTER_J`.

- [ ] **Step 1: Merge exact Root-J durable head**

```bash
git merge --no-ff --no-edit 5cc12163cb251b3fc0b48d5785f5690a1701342e
```

Conflict: STOP with `BLOCKED_INTEGRATION_CONFLICT_ROOT_J`.

- [ ] **Step 2: Run Gate-1 and Gate-0 regressions**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate1 -q -p no:cacheprovider
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q -p no:cacheprovider
```

Expected: both 0 failed/errors.

- [ ] **Step 3: Record/push/fetch-back `AFTER_J`**

Require remote SHA equality before continuing.

---

### Task 4: Integrate Root K and freeze the operational interface

**Files:**
- Update: `MERGE_CHECKPOINTS.json`

**Interfaces:**
- Consumes: `AFTER_J`, exact Root-K durable head.
- Produces: `AFTER_K`, exact K interface proof.

- [ ] **Step 1: Merge exact Root-K durable head**

```bash
git merge --no-ff --no-edit 0c76c8fc7bc59985da4ab732fd64b9b3305cec9f
```

Conflict: STOP with `BLOCKED_INTEGRATION_CONFLICT_ROOT_K`.

- [ ] **Step 2: Run K/VIP-FVS/persistent-index regressions**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   experiments/persistent_local_index/tests -q -p no:cacheprovider   --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Expected: no unexplained failure. Reconcile all skip/xfail/xpass counts.

- [ ] **Step 3: Run the protected Root-G 132-node regression surface**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider   tests/vip_fvs/unit/test_real_source_temporal_authority.py   tests/vip_fvs/unit/test_real_plan.py   tests/vip_fvs/unit/test_real_plan_revision_binding.py   tests/vip_fvs/unit/test_refinement_adapter.py   tests/vip_fvs/adversarial/test_temporal_authority.py   tests/vip_fvs/adversarial/test_v4_refinement_evidence.py   tests/vip_fvs/adversarial/test_real_plan_authority.py   tests/vip_fvs/adversarial/test_provenance_authority.py
```

Expected: 132 passed. Any different collection or failure count is a blocker until explained.

- [ ] **Step 4: Verify exact K interface digest in Python 3.14 environment**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python   .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py
```

Expected:

```text
K_PUBLIC_INTERFACE_DIGEST=ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18
MISSING_SYMBOLS=none
```

- [ ] **Step 5: Record/push/fetch-back `AFTER_K`**

Do not proceed to L until remote equality is proven.

---

### Task 5: Integrate Root L as the downstream K descendant

**Files:**
- Update: `MERGE_CHECKPOINTS.json`

**Interfaces:**
- Consumes: `AFTER_K`; exact Root-L durable head whose accepted product terminal is `a04daad5...`.
- Produces: `AFTER_L`.

- [ ] **Step 1: Re-prove K is ancestor of L immediately before merge**

```bash
git merge-base --is-ancestor 0c76c8fc7bc59985da4ab732fd64b9b3305cec9f 10d496d723fcee601fe6e274e5325a3591fb74a9
```

Expected: exit 0.

- [ ] **Step 2: Merge exact Root-L durable head**

```bash
git merge --no-ff --no-edit 10d496d723fcee601fe6e274e5325a3591fb74a9
```

Conflict: STOP with `BLOCKED_INTEGRATION_CONFLICT_ROOT_L`.

Do not manually replay K/L overlapping paths.

- [ ] **Step 3: Run Gate-2, VIP-FVS, persistent-index, and K digest proof**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate2 -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs -q -p no:cacheprovider
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   experiments/persistent_local_index/tests -q -p no:cacheprovider   --ignore=experiments/persistent_local_index/tests/test_embedding.py
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python   .orchestration/software-architecture-completion-20260925-v1/goals/root-k/interface_digest.py
```

Expected:
- 0 unexplained failures;
- exact K digest unchanged;
- `MISSING_SYMBOLS=none`.

- [ ] **Step 4: Prove Root-H current authority recognizes the integrated source surface**

```bash
python3 tests/scripts/test_verify_workspace_source_authorization.py
bash scripts/verify-workspace.sh 2>&1 | tee /tmp/root-n-after-l-workspace.log
grep '^SOURCE-AUTH' /tmp/root-n-after-l-workspace.log
```

Expected:
- exact Root-N identity;
- `unauthorized-count=0`;
- no SOURCE-AUTH denial.

The five L-added `src/gate2/{artifacts,decision,faults,recovery,verify}.py` paths must no longer appear as unauthorized.

- [ ] **Step 5: Record/push/fetch-back `AFTER_L`**

Require remote equality.

---

### Task 6: Integrate Root M and capture the mandatory pre-repair RED

**Files:**
- Update: `MERGE_CHECKPOINTS.json`
- Update: `REPAIR_EVIDENCE.json`

**Interfaces:**
- Consumes: `AFTER_L`, exact Root-M durable head.
- Produces: `AFTER_M_PRE_REPAIR_UNION` and causal RED evidence.

- [ ] **Step 1: Merge exact Root-M durable head**

```bash
git merge --no-ff --no-edit b6265e3d758b7d66937852165f7432f78b22a170
```

Conflict: STOP with `BLOCKED_INTEGRATION_CONFLICT_ROOT_M`.

- [ ] **Step 2: Commit/record the pre-repair union before changing product code**

Record `AFTER_M_PRE_REPAIR_UNION` in `MERGE_CHECKPOINTS.json`, commit the ledger if needed, push/fetch-back the checkpoint.

- [ ] **Step 3: Run the exact three frozen CFR nodes**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider   'tests/vip_fvs/integration/test_cli_acceptance.py::test_cli_run_emits_success_summary_and_artifacts[cfr_4s_shape]'   tests/vip_fvs/integration/test_vertical_slice.py::test_cfr_vertical_slice_preserves_provenance_and_digest_stability   tests/vip_fvs/integration/test_vertical_slice.py::test_receipt_readback_is_independent_of_in_process_coordinator
```

Expected: exactly 3 failed, with the causal path ending in `SUBJECT_AUTHORITY_NOT_BOUND`; no collection/import/environment failure.

If any node passes/skips/xfails or fails differently: STOP with `BLOCKED_EXPECTED_RED_MISMATCH`.

- [ ] **Step 4: Run Gate-3 baseline around the expected RED**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate3 -q -p no:cacheprovider
```

Expected: 0 failed. Record exact count.

- [ ] **Step 5: Run the protected Root-G regression again**

Use the eight-file command from Task 4.

Expected: 132 passed.

- [ ] **Step 6: Persist causal RED evidence**

`REPAIR_EVIDENCE.json` must store:
- exact pre-repair candidate SHA;
- exact three node IDs;
- exit code;
- failure reason excerpts;
- explicit `chronological_red="OBSERVED"`;
- no claim that unrelated historical failures were reproduced.

Commit only the evidence ledger; do not repair yet.

---

### Task 7: Close DEF-8 with TDD in `source_adapter.py`

**Files:**
- Create: `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`
- Modify: `src/vip_fvs/source_adapter.py`
- Update: `REPAIR_EVIDENCE.json`

**Interfaces:**
- Consumes: `RealSourcePreparationResult`, `InventoryPayload`, `PolicyDecision`, optional `ArtifactEnvelope`, existing `SourceBinding`, `order_source_bindings`.
- Produces:
  ```python
  bind_prepared_real_source(
      prepared: RealSourcePreparationResult,
      *,
      inventory: InventoryPayload,
      policy: PolicyDecision,
      inventory_envelope: ArtifactEnvelope | None = None,
  ) -> SourceBinding
  ```

- [ ] **Step 1: Write the positive and five Review-Focus RED tests first**

Add tests with these exact behaviors:
- `test_bind_prepared_real_source_accepts_exact_cross_bound_authorities`
- `test_bind_prepared_real_source_refuses_cross_source_policy_inventory_pairing`
- `test_bind_prepared_real_source_refuses_source_mutation_after_preparation`
- `test_bind_prepared_real_source_refuses_revision_mismatch_without_normalization`
- `test_bind_prepared_real_source_preserves_semantic_timestamp_as_non_authoritative`
- `test_bound_source_still_rechecks_policy_at_use_time`

Assertions must require:
- returned type is `SourceBinding`;
- `order_source_bindings((binding,))[0] == binding` on honest inputs;
- no policy/revision rewriting;
- refusal on each mismatch;
- no exact-boundary field derived from semantic/display timestamps;
- changing effective policy after construction is refused by the normal K use-time path.

- [ ] **Step 2: Run the new tests and verify behavioral RED**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py -q -p no:cacheprovider
```

Expected: tests fail because `bind_prepared_real_source` does not exist; collection/import must otherwise succeed.

- [ ] **Step 3: Add the remaining fail-closed matrix before implementation**

Add tests for:
- missing/invalid `prepared`;
- missing policy;
- missing inventory;
- Root-G authorization object is not accepted as Gate-0 policy;
- source path/locator mismatch;
- SHA mismatch;
- byte-count mismatch;
- content-ID mismatch;
- selected-stream mismatch;
- probe-ref mismatch;
- probe-digest mismatch;
- missing/unreadable canonical probe artifact;
- timebase mismatch;
- duplicate/missing matching source record;
- duplicate/missing matching discovery authorization;
- source-record digest tamper;
- discovery-record digest tamper;
- inventory-digest tamper;
- supplied policy differs from `inventory.policy_decision`;
- `policy_decision_ref` mismatch;
- custody not `PRESERVED`;
- optional envelope wrong policy/inventory/unavailable;
- no envelope supplied: still no fabricated envelope;
- ReviewBundle reload/digest/dependency mismatch.

- [ ] **Step 4: Implement the minimal additive helper**

Modify only `src/vip_fvs/source_adapter.py`.

Implementation constraints:
- preserve `from __future__ import annotations`;
- use a `TYPE_CHECKING` import or function-local import for `RealSourcePreparationResult` if needed to avoid a runtime import cycle;
- do not add the helper to `K_INTERFACE_SURFACE`;
- re-read the sealed `prepared.bundle_path` with the existing `vip_fvs.review_bundle.load_review_bundle` reader/validator rather than trusting a caller-crafted dict;
- rehash live source bytes;
- verify canonical probe artifact bytes/digest;
- recompute Gate-0 record/inventory digests with existing canonical helpers;
- compare exact revision/path/content/stream/timebase/policy/custody identities;
- construct the existing `SourceBinding`;
- finish with `return order_source_bindings((binding,))[0]`;
- do not call `inventory_source()` to fabricate a second inventory;
- do not mint a policy;
- do not rewrite revision IDs;
- do not modify `SourceBinding` fields or any K public signature.

- [ ] **Step 5: Run the focused DEF-8 tests to GREEN**

Use the Task-7 test command.

Expected: all tests pass.

- [ ] **Step 6: Run existing source/multisource regressions**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider   tests/vip_fvs/unit/test_source_adapter.py   tests/vip_fvs/integration/test_multisource_operational_path.py   tests/vip_fvs/adversarial/test_k_multisource_falsify.py   tests/vip_fvs/adversarial/test_k_semantic_source_revision_identity.py
```

Expected: 0 failed.

- [ ] **Step 7: Re-run K digest**

Use Task-4 digest command.

Expected exact frozen digest and `MISSING_SYMBOLS=none`.

- [ ] **Step 8: Commit and durably checkpoint DEF-8**

```bash
git add   src/vip_fvs/source_adapter.py   tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py   .orchestration/software-architecture-completion-20260925-v1/goals/root-n/REPAIR_EVIDENCE.json
git commit -m "feat(root-n): cross-bind prepared real sources to gate0 authority"
```

Record `AFTER_DEF8_REPAIR`, push non-force, fetch back, require SHA equality.

---

### Task 8: Close the A-prime coordinator convergence delta with TDD

**Files:**
- Modify: `src/vip_fvs/coordinator.py`
- Modify: `tests/gate3/test_receipt_authoritative_subject_binding.py`
- Modify: `tests/gate3/test_receipt_honest_path_preservation.py`
- Update: `REPAIR_EVIDENCE.json`

**Interfaces:**
- Consumes: existing local variable `authoritative = dict(refined.measured_refinement)`; `build_receipt(authoritative_subject_record=...)`.
- Produces: same coordinator API, with the existing receipt call passing `authoritative_subject_record=authoritative`; functional prototype unchanged.

- [ ] **Step 1: Update the frozen Root-N caller-shape test before product code**

In `test_receipt_authoritative_subject_binding.py`, update the AST/current-caller expectation so it now requires:
- `authoritative_subject_record` is present;
- its AST value is the existing local name `authoritative`;
- `subject_ref` remains `authoritative["refinement_id"]`;
- no resolver/path/persistence lookup is added.

Keep all A-prime negative tests unchanged.

- [ ] **Step 2: Update honest-path preservation expectations before product code**

In `test_receipt_honest_path_preservation.py`:
- CFR vertical slice must now become claimable through coordinator wiring;
- VFR must remain temporal-only/nonclaimable on its existing candidate/discriminating boundary;
- all six `functional_prototype.run_chain` honest scenarios remain successful as harness runs but their receipt remains diagnostic/nonclaimable;
- assert the functional prototype source does not pass `authoritative_subject_record` to its receipt call.

- [ ] **Step 3: Run the two focused Gate-3 test files and confirm RED is only the unwired coordinator expectation**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider   tests/gate3/test_receipt_authoritative_subject_binding.py   tests/gate3/test_receipt_honest_path_preservation.py
```

Expected: the new coordinator-wiring expectations fail; unrelated A-prime/harness protections remain passing.

If failures expose a new receipt/functional-prototype defect, invoke systematic-debugging and stop before widening code scope.

- [ ] **Step 4: Apply the one-keyword coordinator repair**

In the existing `build_receipt(...)` call in `src/vip_fvs/coordinator.py`, add exactly:

```python
authoritative_subject_record=authoritative
```

Do not modify `build_receipt`, `authoritative`, `subject_ref`, the functional prototype, or any resolver.

- [ ] **Step 5: Run the two focused Gate-3 files to GREEN**

Use the Step-3 command.

Expected: 0 failed.

- [ ] **Step 6: Re-run the exact three formerly RED CFR nodes**

Use the Task-6 three-node command.

Expected: 3 passed.

- [ ] **Step 7: Run A-prime negative-control modules**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest -q -p no:cacheprovider   tests/gate3/test_aprime_subject_identity_falsification.py   tests/gate3/test_aprime_byte_authority_falsification.py   tests/gate3/test_aprime_composition_falsification.py   tests/gate3/test_aprime_honest_path.py   tests/gate3/test_aprime_totality_and_evidence_identity.py   tests/gate3/test_receipt_authoritative_subject_binding.py
```

Expected: 0 failed.

- [ ] **Step 8: Prove the functional prototype did not gain authority wiring**

Run a static assertion/test from `test_receipt_honest_path_preservation.py` plus:

```bash
PRE_REPAIR_SHA="$(
  PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -c \
  'import json; p=json.load(open(".orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json")); print(p["AFTER_M_PRE_REPAIR_UNION"])'
)"
git diff "$PRE_REPAIR_SHA"..HEAD -- src/gate3/functional_prototype.py
```

Expected: empty diff.

- [ ] **Step 9: Commit and durably checkpoint the A-prime repair**

```bash
git add   src/vip_fvs/coordinator.py   tests/gate3/test_receipt_authoritative_subject_binding.py   tests/gate3/test_receipt_honest_path_preservation.py   .orchestration/software-architecture-completion-20260925-v1/goals/root-n/REPAIR_EVIDENCE.json
git commit -m "fix(root-n): bind coordinator receipt to authoritative refinement"
```

Record `AFTER_APRIME_COORDINATOR_REPAIR`, push/fetch-back, require SHA equality.

---

### Task 9: Certify the exact software integration candidate

**Files:**
- Create/update: `VERIFICATION_LEDGER.json`
- Update: `PROBLEMS.json`

**Interfaces:**
- Consumes: `AFTER_APRIME_COORDINATOR_REPAIR`.
- Produces: exact `SOFTWARE_INTEGRATION_CANDIDATE_SHA` or a named blocker.

- [ ] **Step 1: Freeze the candidate SHA before certification**

Record:

```bash
git rev-parse HEAD
git status --short
```

Expected: clean worktree. Save HEAD as proposed `SOFTWARE_INTEGRATION_CANDIDATE_SHA`.

- [ ] **Step 2: Run Gate-0**

```bash
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q -p no:cacheprovider
env -u PYTHONPATH /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python scripts/verify-gate0.py   --config --digests --schemas --repeatability --repeat-comparison-closure   --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts   --no-provider --sampling --target-conservation --selected-stream --representations   --ranking --determinism --metrics --decision-precedence --retention --rollback --invalidation
```

Expected: 0 failed/errors and verifier exit 0.

- [ ] **Step 3: Run Gate-1, Gate-2, Gate-3, and VIP-FVS**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate1 -q -p no:cacheprovider
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate2 -q -p no:cacheprovider
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/gate3 -q -p no:cacheprovider
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest tests/vip_fvs -q -p no:cacheprovider
```

Expected: 0 failed/errors in each command. Record pass/skip/xfail/xpass counts.

- [ ] **Step 4: Run persistent-index tests**

```bash
PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   experiments/persistent_local_index/tests -q -p no:cacheprovider   --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Expected: 0 failed/errors; every skip explained.

- [ ] **Step 5: Run the whole-tree combined invocation**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/ experiments/persistent_local_index/tests -q -p no:cacheprovider   --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Expected: 0 failed/errors. Record exact pass/skip/xfail/xpass counts.

- [ ] **Step 6: Run the Root-G 132-node protected regression again**

Use Task-4 command.

Expected: exactly 132 passed.

- [ ] **Step 7: Re-run the exact CFR and DEF-8 focused proofs**

Run:
- Task-6 exact three-node command: expected 3 passed;
- Task-7 new bridge file: expected all pass;
- Task-8 A-prime modules: expected all pass.

- [ ] **Step 8: Run compile/import sanity**

```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m compileall -q   src/gate0 src/gate1 src/gate2 src/gate3 src/vip_fvs experiments/persistent_local_index   tests/gate0 tests/gate1 tests/gate2 tests/gate3 tests/vip_fvs
```

Expected: exit 0.

- [ ] **Step 9: Re-run exact K interface proof**

Use Task-4 digest command.

Expected exact frozen digest and `MISSING_SYMBOLS=none`.

- [ ] **Step 10: Run workspace source-authorization proof**

```bash
python3 tests/scripts/test_verify_workspace_source_authorization.py
bash scripts/verify-workspace.sh 2>&1 | tee /tmp/root-n-final-workspace.log
grep '^SOURCE-AUTH' /tmp/root-n-final-workspace.log
```

Required:
- exact Root-N identity;
- exact Root-N write root;
- `unauthorized-count=0`;
- no SOURCE-AUTH denial;
- complete output.

If whole verifier is nonzero, reproduce each alleged unrelated failure on an untouched detached frozen-main worktree in the same environment before classifying it baseline/applicability noise. Never waive secret/integrity/source-auth failures.

- [ ] **Step 11: Audit changed paths against exact Root-N authority**

Run:

```bash
git diff --name-status 72c71b7474968fa2dc88ecf9145489226a4cc986..HEAD
git diff --check 72c71b7474968fa2dc88ecf9145489226a4cc986..HEAD
```

Classify each changed path as:
- accepted I/J/K/L/M history;
- approved Root-N repair/test;
- approved Root-N orchestration evidence.

Any other Root-N-authored path: STOP.

- [ ] **Step 12: Prove protected Root-N read-only files were not edited by Root N**

Compare `AFTER_M_PRE_REPAIR_UNION` to candidate:

```bash
PRE_REPAIR_SHA="$(
  PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -c \
  'import json; p=json.load(open(".orchestration/software-architecture-completion-20260925-v1/goals/root-n/MERGE_CHECKPOINTS.json")); print(p["AFTER_M_PRE_REPAIR_UNION"])'
)"
git diff --stat "$PRE_REPAIR_SHA"..HEAD -- \
  scripts/verify-workspace.sh \
  src/gate3/functional_prototype.py \
  src/gate3/receipt.py \
  src/gate3/evidence.py \
  src/gate3/refinement.py \
  src/gate3/qc.py
```

Expected: empty.

- [ ] **Step 13: Run secret/prohibited-scope scans using existing repository checks**

Use the checked-in workspace/Gate-0 secret and prohibited-artifact checks; do not invent new ignore rules.

Expected: no new Root-N-authored secret/prohibited artifact.

- [ ] **Step 14: Record the final verification ledger**

`VERIFICATION_LEDGER.json` must contain:
- candidate SHA;
- every command;
- exit code;
- pass/fail/skip/xfail/xpass counts;
- exact three-node RED-before/GREEN-after chronology;
- DEF-8 RED/GREEN chronology;
- K digest + Python version;
- SOURCE-AUTH output;
- protected-path diff;
- main observation;
- local/remote equality;
- any pre-existing baseline-only verifier failures with frozen-main reproduction.

If any mandatory proof is missing, the candidate is not complete.

- [ ] **Step 15: Commit only verification evidence and freeze the software candidate identity correctly**

If `VERIFICATION_LEDGER.json` is created after the tested product SHA, distinguish:
- `SOFTWARE_INTEGRATION_CANDIDATE_SHA` = exact tested product commit;
- later evidence/docs commit = closeout descendant.

Do not relabel a later docs-only SHA as the tested candidate.

---

### Task 10: Remote durability and Root-O handoff

**Files:**
- Create/update: `handoff.json`
- Update: `MERGE_CHECKPOINTS.json`, `VERIFICATION_LEDGER.json`, `PROBLEMS.json`

**Interfaces:**
- Consumes: certified `SOFTWARE_INTEGRATION_CANDIDATE_SHA`.
- Produces: remotely durable Root-N closeout and complete fresh-context Root-O input.

- [ ] **Step 1: Push and fetch back the final Root-N branch without force**

```bash
git push origin HEAD:execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator
git fetch origin execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator
```

Require the intended local closeout head to equal the remote Root-N head.

- [ ] **Step 2: Re-observe canonical main after the push**

```bash
git fetch origin main
git rev-parse origin/main
```

Expected exact:

```text
72c71b7474968fa2dc88ecf9145489226a4cc986
```

Any movement: terminal state `BLOCKED_CANONICAL_MAIN_MOVED`; do not integrate/rebase.

- [ ] **Step 3: Write `handoff.json`**

Include:
- `SOFTWARE_INTEGRATION_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA`, if different;
- remote branch;
- frozen main;
- admin-authority SHA;
- immutable manifest path/blob;
- I–M durable and product-terminal SHAs;
- acceptance-review blobs;
- integration order and all checkpoints;
- changed-path manifest;
- every verification command/result/count;
- expected three-node RED and GREEN evidence;
- DEF-8 RED/GREEN evidence;
- Lane-D disposition;
- K digest/Python identity;
- workspace SOURCE-AUTH proof;
- source-auth test result;
- protected/read-only diff proof;
- source-immutability/evidence/temporal non-claims;
- provider/model/protected-media/production/Gate-promotion activity = NONE;
- remaining deferred I/J/K/L/M residuals;
- statement that Root O was not performed/consumed.

- [ ] **Step 4: Parse every Root-N JSON artifact**

Run a stdlib recursive JSON parse over:

```text
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/**/*.json
```

Expected: 0 invalid JSON files.

- [ ] **Step 5: Commit closeout docs, push, fetch back**

```bash
git add .orchestration/software-architecture-completion-20260925-v1/goals/root-n/
git commit -m "docs(root-n): record integration candidate handoff"
git push origin HEAD:execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator
git fetch origin execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator)"
```

Expected: equality true.

- [ ] **Step 6: Terminal report without promotion**

Allowed terminal states:
- `ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`
- `BLOCKED_STALE_IMMUTABLE_INPUT`
- `BLOCKED_ANCESTRY_MISMATCH`
- `BLOCKED_ENVIRONMENT_PREREQUISITE`
- `BLOCKED_INTEGRATION_CONFLICT_<ROOT>`
- `BLOCKED_EXPECTED_RED_MISMATCH`
- `BLOCKED_AUTHORITY_SCOPE`
- `BLOCKED_VERIFICATION`
- `BLOCKED_CANONICAL_MAIN_MOVED`
- `BLOCKED_REMOTE_DIVERGENCE`

Do not claim:
- canonical-main integration;
- Gate promotion;
- archive-scale reliability;
- benchmark winner;
- provider/model execution;
- protected-media validation;
- production readiness.

Root O begins only in a new fresh ChatGPT context after the owner/coordinator accepts this Root-N handoff.
