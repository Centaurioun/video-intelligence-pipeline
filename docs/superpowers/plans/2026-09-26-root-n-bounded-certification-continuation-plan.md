# Root N Bounded Certification Continuation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Close the two remaining Root-N certification defects without widening product scope: ratify the two already-existing Gate-3 expectation corrections, fix the single stale VIP-FVS `SampleTarget.coverage_status` fixture literal, prove the command-only whole-tree collection hypothesis, and rerun full Root-N certification to a new remotely durable candidate.

**Architecture:** Continue from the existing durable Root-N branch at `c14e17c5a55095f7106512f9e182c10a87692b38` under the owner-approved additive admin amendment `b8f869f1c740983a976bd59ae1ad9ca4427b9eed`. Make no new product-code change. First falsify the proposed no-write pytest command; only if it resolves collection exactly as predicted may the single test-fixture correction be applied. Then rerun the complete certification battery and issue a new Root-N handoff only if every mandatory proof is green.

**Tech Stack:** Git; Python 3.14 project environment; Python 3.11 Gate-0 environment where already required; pytest; repository verifiers; stdlib JSON; existing local FFmpeg/ffprobe only through already-authorized synthetic/generated tests.

**Spec:** `docs/handoffs/software-architecture-completion-20260925-v1/ROOT_N_BLOCKER_ADJUDICATION_AND_BOUNDED_CONTINUATION_DESIGN.md`

## Global Constraints

- Frozen canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- Continuation input Root-N remote head is `c14e17c5a55095f7106512f9e182c10a87692b38`.
- Existing software candidate is `d0548b6a39c37e62e692394c3b6ec07bc4df449e`; it is historical evidence, not the future certified candidate.
- Owner-approved admin amendment: `b8f869f1c740983a976bd59ae1ad9ca4427b9eed`.
- Amendment record blob: `2921f1be7a667121c04903d9f4bc34f9c80223da`.
- Amended task-packet blob: `dc9773926945fb192ba3800361fa41a1bcbe9345`.
- Existing product code is read-only in this continuation. No new `src/**` mutation is authorized.
- Exact ratified existing diffs only:
  - `tests/gate3/test_aprime_honest_path.py`
  - `tests/gate3/test_third_continuation_honest_path.py`
- Exact newly writable test path:
  - `tests/vip_fvs/adversarial/test_local_semantic_identity.py`
- The only newly authorized semantic change is the fixture's `coverage_status` positional literal `"SUCCEEDED" -> "SELECTED"`.
- The later `RepresentationRecord.representation_status == "SUCCEEDED"` assertion must remain unchanged.
- No `tests/gate1/conftest.py` edit.
- No `experiments/persistent_local_index/tests/conftest.py` edit.
- No package `__init__.py` addition.
- No `scripts/verify-workspace.sh` edit.
- No canonical-main mutation, provider/model activity, downloads/installations, protected media, production export, Gate promotion, Root-O work, destructive Git, force push, reset/clean/rebase-history rewrite.
- If the command-only import hypothesis fails on the real Root-N branch, STOP. Do not self-authorize test-infrastructure edits.
- Every success claim requires fresh verification on the exact candidate SHA.

## Review Focus

- The amended whole-tree command must resolve both duplicate test-module basenames and the experiment suite's bare `conftest` helper imports without file edits.
- The stale `SampleTarget` fix must change only coverage vocabulary, not representation-stage vocabulary or product behavior.
- The two Gate-3 files are ratified only at their already-existing Root-N diff; no new edit may hide additional behavior changes.
- Full `tests/vip_fvs` must become zero-failure; inherited provenance is no substitute once the narrow fixture correction is authorized.
- Certification evidence must distinguish the new tested software candidate from later evidence-only closeout commits.

---

### Task 1: Re-enter the blocked Root-N state under the amended authority

**Files:**
- Read: Root-N evidence files and amended admin authority
- Modify later only: Root-N evidence files already authorized

**Interfaces:**
- Consumes: Root-N remote `c14e17c5...`; admin `b8f869f1...`.
- Produces: verified continuation starting state.

- [ ] **Step 1: Read required Superpowers skills**

Read:
- `systematic-debugging`
- `test-driven-development`
- `verification-before-completion`

- [ ] **Step 2: Fetch and verify exact mutable refs**

Run:

```bash
git fetch origin   main   execution/execution-portfolio-20260924-v1/bootstrap   execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator

test "$(git rev-parse origin/main)" = "72c71b7474968fa2dc88ecf9145489226a4cc986"
test "$(git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap)" = "b8f869f1c740983a976bd59ae1ad9ca4427b9eed"
test "$(git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator)" = "c14e17c5a55095f7106512f9e182c10a87692b38"
```

Expected: all equalities succeed.

Any mismatch: STOP with `BLOCKED_STALE_CONTINUATION_INPUT`.

- [ ] **Step 3: Verify the local Root-N worktree is exactly at the remote head and clean**

Run in the existing Root-N worktree:

```bash
test "$(git rev-parse HEAD)" = "c14e17c5a55095f7106512f9e182c10a87692b38"
git status --short
```

Expected: exact head and empty status.

If not: preserve state and STOP; do not reset/clean.

- [ ] **Step 4: Verify amended task-packet authority**

Run the existing source-authorization contract test and workspace verifier.

Required SOURCE-AUTH:
- `current-root-identity=RESOLVED:root-n-software-torrent-integrator`
- `current-write-root=root-n-software-torrent-integrator`
- `unauthorized-count=0`
- no DENY
- complete output.

Confirm the three amendment paths classify as current-authorized exact paths.

---

### Task 2: Falsify the no-write whole-tree command hypothesis

**Files:**
- Modify: none.

**Interfaces:**
- Consumes: current blocked Root-N head.
- Produces: either validated command-only collection strategy or terminal blocker.

- [ ] **Step 1: Run the amended whole-tree command before any new file mutation**

Run exactly:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:.   /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   --import-mode=importlib   tests/ experiments/persistent_local_index/tests   -q -p no:cacheprovider   --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Expected diagnostic state before the fixture correction:
- no `import file mismatch`;
- no `ModuleNotFoundError: No module named 'conftest'`;
- collection succeeds;
- exactly the four known `PROB-ROOT-N-001` nodes fail;
- no other failure/error appears.

- [ ] **Step 2: Stop if the hypothesis is falsified**

If any collection error or additional failure appears:
- preserve the exact output;
- append evidence to `PROBLEMS.json`;
- run systematic-debugging;
- STOP with `BLOCKED_VERIFICATION` or `BLOCKED_AUTHORITY_SCOPE`;
- do not edit conftests or create `__init__.py` files.

- [ ] **Step 3: Record the successful diagnostic if the hypothesis holds**

Append to `VERIFICATION_LEDGER.json`:
- command;
- exact pre-fix counts;
- explicit evidence that both prior collection failure classes disappeared;
- the four remaining node IDs;
- `chronological_pre_fix_observation=OBSERVED`.

Commit evidence only if needed before the test fix, then push/fetch-back non-force.

---

### Task 3: Ratify the two existing Gate-3 test diffs without changing them

**Files:**
- Read-only in this task:
  - `tests/gate3/test_aprime_honest_path.py`
  - `tests/gate3/test_third_continuation_honest_path.py`

**Interfaces:**
- Consumes: existing candidate `d0548b6a...` diffs and owner amendment.
- Produces: ratification proof, no new test mutation.

- [ ] **Step 1: Verify the current blobs/diffs equal the already-reviewed Root-N candidate state**

Compare each file at current head against `d0548b6a39c37e62e692394c3b6ec07bc4df449e`.

Expected: byte-identical.

If either differs: STOP with `BLOCKED_RATIFICATION_DRIFT`.

- [ ] **Step 2: Record ratification evidence**

In `REPAIR_EVIDENCE.json` / `VERIFICATION_LEDGER.json`, record:
- path;
- current blob SHA;
- candidate blob SHA;
- equality true;
- authority source = admin amendment `b8f869f1...`;
- classification = `RATIFIED_EXISTING_DIFF_ONLY`;
- no additional edit made.

Do not touch either test file.

---

### Task 4: Correct the single stale VIP-FVS fixture literal with TDD

**Files:**
- Modify: `tests/vip_fvs/adversarial/test_local_semantic_identity.py`
- Update: Root-N evidence JSON files.

**Interfaces:**
- Consumes: Root-I frozen `VALID/SELECTED` coverage vocabulary.
- Produces: corrected test fixture only; no product change.

- [ ] **Step 1: Reproduce the four known failures immediately before edit**

Run:

```bash
PYTHONPATH=src:experiments:.   /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/vip_fvs/adversarial/test_local_semantic_identity.py   -q -p no:cacheprovider
```

Expected: exactly 4 failed, 4 passed for the already-recorded stale fixture reason.

Any different result: STOP and debug.

- [ ] **Step 2: Make the one semantic fixture correction**

Change only:

```python
SampleTarget(..., "VALID", "SUCCEEDED", "frame_0")
```

to:

```python
SampleTarget(..., "VALID", "SELECTED", "frame_0")
```

Do not alter the later assertion:

```python
assert first.representation_status == second.representation_status == "SUCCEEDED"
```

No other line in the file may change except unavoidable formatting caused by the exact literal edit; prefer a one-token diff.

- [ ] **Step 3: Run the affected module to GREEN**

Use the Step-1 command.

Expected: 8 passed.

- [ ] **Step 4: Run full VIP-FVS suite**

```bash
PYTHONPATH=src:experiments:.   /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/vip_fvs -q -p no:cacheprovider
```

Expected: 0 failed/errors. Record pass/xfail/xpass counts exactly.

- [ ] **Step 5: Commit the narrow fixture correction**

Commit only:
- `tests/vip_fvs/adversarial/test_local_semantic_identity.py`;
- associated Root-N evidence ledger updates.

Suggested message:

```text
test(root-n): align semantic identity fixture with selected coverage
```

Push non-force, fetch back, require local==remote.

---

### Task 5: Prove the amended whole-tree requirement

**Files:**
- Modify: evidence only.

**Interfaces:**
- Consumes: the corrected Root-N test state.
- Produces: mandatory whole-tree proof.

- [ ] **Step 1: Run the amended whole-tree command**

Run exactly:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:.   /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   --import-mode=importlib   tests/ experiments/persistent_local_index/tests   -q -p no:cacheprovider   --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Expected:
- exit 0;
- 0 failed;
- 0 errors;
- no duplicate-basename collection failure;
- no bare-`conftest` import failure;
- skips/xfails/xpasses explicitly reconciled.

Any failure: STOP and debug; no automatic scope expansion.

- [ ] **Step 2: Record closure of PROB-ROOT-N-002**

Update `PROBLEMS.json` without rewriting history:
- prior blocker remains recorded;
- append resolution state `CLOSED_BY_COMMAND_ONLY_CERTIFICATION_AMENDMENT`;
- record the exact passing command and candidate SHA;
- state explicitly that no conftest/package file was edited.

---

### Task 6: Rerun complete Root-N final certification on the new candidate

**Files:**
- Update: `VERIFICATION_LEDGER.json`, `PROBLEMS.json`, `MERGE_CHECKPOINTS.json`

**Interfaces:**
- Consumes: post-fixture-fix branch.
- Produces: new exact `SOFTWARE_INTEGRATION_CANDIDATE_SHA`.

- [ ] **Step 1: Freeze the new candidate SHA and clean status**

Record `git rev-parse HEAD` and require clean status before the certification battery.

- [ ] **Step 2: Rerun Gate-0 tests and complete Gate-0 verifier battery**

Use the exact commands from the approved Root-N implementation plan Task 9 Step 2.

Expected: 0 failed/errors and verifier exit 0.

- [ ] **Step 3: Rerun Gate-1, Gate-2, Gate-3, VIP-FVS**

Use the exact four commands from original Task 9 Step 3.

Expected: 0 failed/errors in every suite.

- [ ] **Step 4: Rerun persistent local index**

Use original Task 9 Step 4 command with only the already-sanctioned embedding exclusion.

Expected: 0 failed/errors; reconcile skips.

- [ ] **Step 5: Rerun the amended whole-tree proof**

Use Task 5 command.

Expected: exit 0, 0 failed/errors.

- [ ] **Step 6: Rerun Root-G protected 132-node surface**

Use original Root-N plan command.

Expected: exactly 132 passed.

- [ ] **Step 7: Reprove three CFR nodes, DEF-8 bridge, and A-prime controls**

Expected:
- 3 formerly RED CFR nodes: 3 passed;
- DEF-8 bridge: all pass;
- A-prime control set: 0 failed.

- [ ] **Step 8: Re-run compile/import sanity**

Use original plan Task 9 Step 8.

Expected: exit 0.

- [ ] **Step 9: Re-run exact K interface digest under Python 3.14**

Expected:
- exact digest `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`;
- `MISSING_SYMBOLS=none`.

- [ ] **Step 10: Re-run SOURCE-AUTH**

Required:
- exact Root-N identity/write-root;
- unauthorized-count=0;
- no DENY;
- complete output;
- all six original Root-N current-authority source paths plus all six Root-N test paths classify as authorized under the amended task packet.

- [ ] **Step 11: Re-audit changed paths and protected files**

Require:
- no new product change after the prior candidate;
- only the one newly authorized fixture path changed in this continuation;
- two ratified Gate-3 test paths are byte-identical to `d0548b6a...`;
- `scripts/verify-workspace.sh`, `src/gate3/functional_prototype.py`, `src/gate3/receipt.py`, `src/gate3/evidence.py`, `src/gate3/refinement.py`, `src/gate3/qc.py` unchanged from the pre-repair union as required;
- no conftest/package edits.

- [ ] **Step 12: Re-run secret/prohibited-artifact checks**

Expected: no new Root-N-authored secret/prohibited artifact.

- [ ] **Step 13: Re-observe canonical main**

Expected exact `72c71b7474968fa2dc88ecf9145489226a4cc986`.

Any movement: STOP with `BLOCKED_CANONICAL_MAIN_MOVED`.

- [ ] **Step 14: Record the new tested candidate SHA**

The exact commit tested by all certification commands becomes the new:

```text
SOFTWARE_INTEGRATION_CANDIDATE_SHA
```

Later evidence-only commits must be separately recorded as closeout heads.

---

### Task 7: Close out Root N for Root O

**Files:**
- Update: Root-N evidence/handoff JSON files only.

**Interfaces:**
- Consumes: fully certified new candidate.
- Produces: `ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O` or exact blocker.

- [ ] **Step 1: Update historical problem dispositions honestly**

`PROB-ROOT-N-001`:
- preserve inherited-origin evidence;
- append `CLOSED_BY_OWNER_AUTHORIZED_FIXTURE_ALIGNMENT`;
- cite exact fix commit/test results.

`PROB-ROOT-N-002`:
- preserve original blocker evidence;
- append `CLOSED_BY_COMMAND_ONLY_CERTIFICATION_AMENDMENT`;
- cite exact command/results;
- state no conftest/package edits.

- [ ] **Step 2: Update handoff**

Include:
- new `SOFTWARE_INTEGRATION_CANDIDATE_SHA`;
- new `CLOSEOUT_HEAD_SHA` if later evidence commit differs;
- original candidate `d0548b6a...` retained as historical blocked candidate;
- admin amendment SHA `b8f869f1...`;
- ratified Gate-3 paths and blob-equality evidence;
- single fixture-fix diff;
- amended whole-tree command and result;
- full rerun certification counts;
- K digest/Python;
- Root-G 132;
- SOURCE-AUTH;
- protected-path proof;
- canonical main;
- no provider/model/protected media/production/Gate promotion;
- Root O not performed.

- [ ] **Step 3: Parse all Root-N JSON artifacts**

Expected: all valid JSON.

- [ ] **Step 4: Push/fetch-back final closeout head**

Non-force only. Require local==remote.

- [ ] **Step 5: Terminal state**

Only if every mandatory proof above is present:

```text
ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O
```

Otherwise return the exact blocker and preserve evidence.

Do not merge to main. Do not begin Root O.
