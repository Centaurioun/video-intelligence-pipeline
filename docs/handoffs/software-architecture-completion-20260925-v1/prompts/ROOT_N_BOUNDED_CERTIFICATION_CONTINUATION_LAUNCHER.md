# DeepSeek Harness — Root N Bounded Certification Continuation

YOU ARE CONTINUING THE EXISTING ROOT-N EXECUTION FOR THE VIDEO INTELLIGENCE PIPELINE.

THIS IS NOT A NEW ROOT.
THIS IS NOT ROOT O.
THIS IS A BOUNDED OWNER-AUTHORIZED CONTINUATION OF ROOT N ONLY.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Canonical main must remain:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Existing Root-N remote branch:
`execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator`

Required starting Root-N remote head:
`c14e17c5a55095f7106512f9e182c10a87692b38`

Owner-approved admin authority amendment:
`execution/execution-portfolio-20260924-v1/bootstrap@b8f869f1c740983a976bd59ae1ad9ca4427b9eed`

Authority amendment record:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-bounded-certification-amendment-20260926-v1.json`
blob:
`2921f1be7a667121c04903d9f4bc34f9c80223da`

Amended Root-N task packet blob:
`dc9773926945fb192ba3800361fa41a1bcbe9345`

Owner-approved bounded continuation plan:
`docs/superpowers/plans/2026-09-26-root-n-bounded-certification-continuation-plan.md`
planning commit:
`0813cf440802c9487011585b805fced077e2a48e`
blob:
`dd5a42e97095c7e8f4e993f322e25cd3b1ffcebf`

Blocker adjudication/design:
`docs/handoffs/software-architecture-completion-20260925-v1/ROOT_N_BLOCKER_ADJUDICATION_AND_BOUNDED_CONTINUATION_DESIGN.md`
commit:
`76fa21e711a1319eb5e686f2dc4e9e67c400ee89`
blob:
`a610a0b102f2361a714c2542f609243b71d1fca5`

Historical blocked candidate:
`d0548b6a39c37e62e692394c3b6ec07bc4df449e`

Historical blocked closeout head:
`c14e17c5a55095f7106512f9e182c10a87692b38`

======================================================================
1. AUTHORITY
======================================================================

The owner explicitly approved the bounded certification continuation plan.

You ARE authorized to:

1. continue the existing Root-N worktree/branch from exact head `c14e17c5...`;
2. consume the exact admin amendment `b8f869f1...`;
3. RATIFY, but NOT further edit, the exact existing Root-N diffs in:
   - `tests/gate3/test_aprime_honest_path.py`
   - `tests/gate3/test_third_continuation_honest_path.py`
4. newly edit only:
   - `tests/vip_fvs/adversarial/test_local_semantic_identity.py`
5. in that file, make only the stale fixture correction:
   ```text
   SampleTarget coverage_status positional literal:
   "SUCCEEDED" -> "SELECTED"
   ```
6. update already-authorized Root-N evidence/handoff JSON records;
7. use the amended whole-tree pytest command in the approved continuation plan;
8. rerun the complete Root-N certification battery;
9. non-force push/fetch-back the existing Root-N branch.

You are NOT authorized to:

- modify any product source;
- edit either ratified Gate-3 test file further;
- edit `tests/gate1/conftest.py`;
- edit `experiments/persistent_local_index/tests/conftest.py`;
- add any package `__init__.py`;
- edit `scripts/verify-workspace.sh`;
- mutate canonical main;
- start Root O;
- call providers/models/cloud services;
- download models or dependencies;
- install pip/Homebrew packages;
- touch protected/archive media;
- perform production render/export;
- promote any Gate;
- use destructive Git or force push.

======================================================================
2. REQUIRED SUPERPOWERS METHOD
======================================================================

Before mutation, read/use:

- systematic-debugging
- test-driven-development
- verification-before-completion

Do not improvise beyond the approved continuation plan.

Unexpected failure:
- preserve exact state;
- record evidence;
- debug systematically;
- STOP if a fix needs authority outside the amendment.

======================================================================
3. FIRST ACTION — VERIFY CONTINUATION INPUTS
======================================================================

Before editing anything:

```bash
git fetch origin \
  main \
  execution/execution-portfolio-20260924-v1/bootstrap \
  execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator

test "$(git rev-parse origin/main)" = "72c71b7474968fa2dc88ecf9145489226a4cc986"

test "$(git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap)" = \
  "b8f869f1c740983a976bd59ae1ad9ca4427b9eed"

test "$(git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator)" = \
  "c14e17c5a55095f7106512f9e182c10a87692b38"
```

In the existing Root-N worktree:

```bash
test "$(git rev-parse HEAD)" = "c14e17c5a55095f7106512f9e182c10a87692b38"
git status --short
```

Require empty status.

Any mismatch:
`BLOCKED_STALE_CONTINUATION_INPUT`

Do NOT reset, clean, rebase, or reconstruct the worktree.

======================================================================
4. VERIFY AMENDED AUTHORITY
======================================================================

Run the existing Root-H source-authorization contract test and workspace verifier.

Required SOURCE-AUTH:

```text
current-root-identity=RESOLVED:root-n-software-torrent-integrator
current-write-root=root-n-software-torrent-integrator
unauthorized-count=0
```

No DENY.
Complete/non-truncated output.

The amended task packet must positively authorize these three exact paths:

```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
tests/vip_fvs/adversarial/test_local_semantic_identity.py
```

The first two are ratification-only.
The third is the only newly writable test file.

======================================================================
5. BEFORE ANY EDIT — FALSIFY THE COMMAND-ONLY HYPOTHESIS
======================================================================

Run exactly:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  tests/ experiments/persistent_local_index/tests \
  -q -p no:cacheprovider \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Required pre-fix diagnostic outcome:

- collection succeeds;
- NO `import file mismatch`;
- NO `ModuleNotFoundError: No module named 'conftest'`;
- exactly the four already-known `PROB-ROOT-N-001` failures remain;
- no other failure/error.

If this hypothesis is false:

STOP.

Do NOT edit conftests.
Do NOT add `__init__.py`.
Do NOT widen scope.

Return:
`BLOCKED_VERIFICATION`
or
`BLOCKED_AUTHORITY_SCOPE`
as appropriate, with preserved evidence.

======================================================================
6. RATIFICATION CHECK — NO NEW GATE-3 EDITS
======================================================================

Verify that current branch versions of:

```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
```

are byte-identical to their versions at:

`d0548b6a39c37e62e692394c3b6ec07bc4df449e`

If not identical:
`BLOCKED_RATIFICATION_DRIFT`

Do NOT edit them.

Record:
`RATIFIED_EXISTING_DIFF_ONLY`

======================================================================
7. TDD — FIX PROB-ROOT-N-001
======================================================================

Immediately before edit run:

```bash
PYTHONPATH=src:experiments:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  tests/vip_fvs/adversarial/test_local_semantic_identity.py \
  -q -p no:cacheprovider
```

Expected:
`4 failed, 4 passed`

Then change ONLY the stale `SampleTarget` fixture positional value:

```diff
- SampleTarget(..., "VALID", "SUCCEEDED", "frame_0")
+ SampleTarget(..., "VALID", "SELECTED",  "frame_0")
```

Do NOT change the later representation-stage assertion:

```python
assert first.representation_status == second.representation_status == "SUCCEEDED"
```

Run the affected module again.

Expected:
`8 passed`

Then run full:

```bash
PYTHONPATH=src:experiments:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  tests/vip_fvs -q -p no:cacheprovider
```

Required:
0 failed/errors.

Commit only the fixture correction plus Root-N evidence updates.

Non-force push, fetch back, local==remote.

======================================================================
8. WHOLE-TREE PROOF
======================================================================

Run the amended whole-tree command again:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  tests/ experiments/persistent_local_index/tests \
  -q -p no:cacheprovider \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Required:
- exit 0;
- 0 failures;
- 0 errors;
- no import-file mismatch;
- no bare-conftest import failure;
- skips/xfails/xpasses reconciled.

Record PROB-ROOT-N-002 as:
`CLOSED_BY_COMMAND_ONLY_CERTIFICATION_AMENDMENT`

Do not rewrite its historical blocker evidence.

======================================================================
9. COMPLETE CERTIFICATION RERUN
======================================================================

Follow Task 6 of the approved continuation plan exactly.

Re-run on the NEW exact candidate:

- Gate-0 tests;
- full Gate-0 verifier battery;
- Gate-1;
- Gate-2;
- Gate-3;
- VIP-FVS;
- persistent-local-index with only the already sanctioned embedding exclusion;
- amended whole-tree invocation;
- exact Root-G 132-node protected surface;
- exact three formerly RED CFR nodes;
- DEF-8 bridge;
- A-prime controls;
- compile/import sanity;
- exact K digest under Python 3.14;
- SOURCE-AUTH contract tests/runtime proof;
- changed-path/protected-path audit;
- secret/prohibited artifact checks;
- canonical-main re-observation;
- remote durability.

Required K digest:

`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`

Required Root-G protected result:
`132 passed`

Required SOURCE-AUTH:
`unauthorized-count=0`

No success from partial certification.

======================================================================
10. CHANGED-PATH REQUIREMENT
======================================================================

For THIS continuation specifically:

New product changes:
`NONE`

New test mutation:
```text
tests/vip_fvs/adversarial/test_local_semantic_identity.py
```

Ratified prior test diffs, unchanged in continuation:
```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
```

No conftest changes.
No package `__init__.py` additions.
No verifier changes.

If any unlisted new mutation is required:
STOP with `BLOCKED_AUTHORITY_SCOPE`.

======================================================================
11. HANDOFF / HISTORY
======================================================================

Preserve history honestly.

`PROB-ROOT-N-001`:
- retain inherited origin;
- append:
  `CLOSED_BY_OWNER_AUTHORIZED_FIXTURE_ALIGNMENT`

`PROB-ROOT-N-002`:
- retain original blocker/root cause;
- append:
  `CLOSED_BY_COMMAND_ONLY_CERTIFICATION_AMENDMENT`

Preserve:
- original blocked candidate `d0548b6a...`;
- original blocked closeout `c14e17c5...`;
- new certified candidate separately;
- later closeout docs head separately.

Do not rewrite the blocked run as if it never occurred.

======================================================================
12. TERMINAL STATE
======================================================================

Only if every mandatory continuation and original Root-N proof is present:

`ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`

Report:

- new exact `SOFTWARE_INTEGRATION_CANDIDATE_SHA`;
- exact `CLOSEOUT_HEAD_SHA` if later evidence-only descendant;
- admin amendment SHA `b8f869f1...`;
- fixture-fix commit;
- ratification blob-equality evidence;
- pre-fix command-hypothesis result;
- post-fix whole-tree result and counts;
- all final suite counts;
- Root-G 132;
- three CFR nodes;
- DEF-8;
- A-prime controls;
- K digest and Python version;
- SOURCE-AUTH result;
- changed/protected path audit;
- canonical main SHA;
- local/remote equality;
- explicit statement: Root O NOT performed.

If any proof fails:
return the exact blocker and preserve evidence.

DO NOT MERGE TO MAIN.
DO NOT BEGIN ROOT O.
