# DeepSeek Harness — Root N Environment-Partitioned Certification Continuation

YOU ARE CONTINUING THE EXISTING ROOT-N EXECUTION FOR THE VIDEO INTELLIGENCE PIPELINE.

THIS IS NOT A NEW ROOT.
THIS IS NOT ROOT O.
THIS IS A BOUNDED OWNER-AUTHORIZED CERTIFICATION CONTINUATION OF ROOT N ONLY.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Canonical main must remain:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Existing Root-N branch:
`execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator`

Required starting Root-N remote head:
`7049270315261630f86545c93c53e21a56dbb0e3`

Owner-approved admin authority:
`execution/execution-portfolio-20260924-v1/bootstrap@97621d933920345a4ad0dbae6103dbcafc912314`

Environment-partitioned certification amendment:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-environment-partitioned-certification-amendment-20260926-v1.json`
blob:
`3cbafa8cb461dfa6ca8e77a48c6b660298bacdf1`

Amended Root-N task packet blob:
`c4aafff0d0d51bab72056a4c1d2fc1efd141f260`

Prior bounded-certification amendment remains in force for write authority:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-n-bounded-certification-amendment-20260926-v1.json`
blob:
`2921f1be7a667121c04903d9f4bc34f9c80223da`

Historical blocked software candidate:
`d0548b6a39c37e62e692394c3b6ec07bc4df449e`

Current blocked Root-N head:
`7049270315261630f86545c93c53e21a56dbb0e3`

======================================================================
1. AUTHORITY
======================================================================

The owner explicitly approved the Root-N environment-partitioned certification amendment.

This amendment changes VERIFICATION COMPOSITION ONLY.

It does NOT add any new product write authority.
It does NOT add any new test write path beyond the prior bounded amendment.
It does NOT waive any failing test.

Existing bounded authority remains:

RATIFY ONLY, DO NOT FURTHER EDIT:
- `tests/gate3/test_aprime_honest_path.py`
- `tests/gate3/test_third_continuation_honest_path.py`

NEWLY WRITABLE FROM THE PRIOR AMENDMENT:
- `tests/vip_fvs/adversarial/test_local_semantic_identity.py`

The only permitted semantic change in that file remains:

```text
SampleTarget coverage_status positional literal:
"SUCCEEDED" -> "SELECTED"
```

No other new test or product path is writable.

======================================================================
2. PROB-ROOT-N-003 RULING
======================================================================

Do NOT "fix" the seven Gate-0 failures.

Do NOT waive them as passing.

They are the result of running Gate-0's runtime-identity tests under the wrong proof environment:
Python 3.14 + project PYTHONPATH.

Gate-0 is intentionally bound to its sanctioned Python 3.11 runtime identity.

Final Root-N certification is therefore environment-partitioned:

PARTITION A — GATE-0 SANCTIONED RUNTIME:
- Python 3.11 `.venv-gate0`
- `PYTHONPATH` unset
- full `tests/gate0`
- complete Gate-0 verifier battery

PARTITION B — NON-GATE-0 WHOLE-TREE:
- project Python 3.14 `.venv`
- `--import-mode=importlib`
- experiment test directory explicitly on `PYTHONPATH`
- `tests/gate0` excluded
- persistent-index embedding test remains the already-sanctioned exclusion

BOTH partitions are mandatory.

Neither is a waiver or substitute for the other.

======================================================================
3. PROHIBITED ACTIONS
======================================================================

DO NOT:

- edit any `src/**` product source;
- edit the seven Gate-0 runtime-identity tests;
- edit `tests/gate1/conftest.py`;
- edit `experiments/persistent_local_index/tests/conftest.py`;
- add package `__init__.py` files;
- edit `scripts/verify-workspace.sh`;
- further edit either ratified Gate-3 test file;
- accept the seven wrong-environment Gate-0 failures as a waiver;
- mutate canonical main;
- begin Root O;
- call provider/cloud/model services;
- download or install dependencies/models;
- touch protected/archive media;
- perform production render/export;
- promote any Gate;
- force push;
- hard reset;
- git clean;
- rewrite accepted history.

Any need for an unlisted write:
`BLOCKED_AUTHORITY_SCOPE`

======================================================================
4. REQUIRED METHOD
======================================================================

Before mutation, use:

- systematic-debugging
- test-driven-development
- verification-before-completion

Unexpected result:
- preserve state;
- record evidence;
- diagnose;
- do not widen scope.

======================================================================
5. PRE-FLIGHT — EXACT INPUTS
======================================================================

Before any new edit:

```bash
git fetch origin \
  main \
  execution/execution-portfolio-20260924-v1/bootstrap \
  execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator

test "$(git rev-parse origin/main)" = \
  "72c71b7474968fa2dc88ecf9145489226a4cc986"

test "$(git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap)" = \
  "97621d933920345a4ad0dbae6103dbcafc912314"

test "$(git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator)" = \
  "7049270315261630f86545c93c53e21a56dbb0e3"
```

In the existing Root-N worktree:

```bash
test "$(git rev-parse HEAD)" = \
  "7049270315261630f86545c93c53e21a56dbb0e3"
git status --short
```

Require a clean worktree.

Any mismatch:
`BLOCKED_STALE_CONTINUATION_INPUT`

Do not reset/clean/rebase.

======================================================================
6. VERIFY AMENDED AUTHORITY
======================================================================

Verify:

- admin amendment blob =
  `3cbafa8cb461dfa6ca8e77a48c6b660298bacdf1`
- task packet blob =
  `c4aafff0d0d51bab72056a4c1d2fc1efd141f260`

Run source-authorization contract tests and workspace verifier.

Required SOURCE-AUTH:

```text
current-root-identity=RESOLVED:root-n-software-torrent-integrator
current-write-root=root-n-software-torrent-integrator
unauthorized-count=0
```

No SOURCE-AUTH DENY.
Output complete/non-truncated.

If the verifier resolves the local admin branch ref, update it only by non-destructive fast-forward/CAS to the verified remote admin head. Do not reset.

======================================================================
7. PARTITION A — GATE-0 SANCTIONED PROOF
======================================================================

Before any new test edit, run:

```bash
env -u PYTHONPATH \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  -m pytest tests/gate0 -q -p no:cacheprovider
```

Required:
- 0 failed;
- 0 errors.

Then run the complete Gate-0 verifier battery:

```bash
env -u PYTHONPATH \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  scripts/verify-gate0.py \
  --config --digests --schemas --repeatability --repeat-comparison-closure \
  --synthetic-only --deny-network --secrets --redaction --prohibited-artifacts \
  --no-provider --sampling --target-conservation --selected-stream --representations \
  --ranking --determinism --metrics --decision-precedence --retention --rollback --invalidation
```

Required:
- exit 0;
- all mandatory verifier axes PASS.

If either Gate-0 proof fails under this sanctioned environment:
STOP with `BLOCKED_VERIFICATION`.

Do not edit Gate-0 tests or product code.

======================================================================
8. PARTITION B — PRE-EDIT NON-GATE-0 WHOLE-TREE DIAGNOSTIC
======================================================================

Still BEFORE the SampleTarget edit, run exactly:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  tests/ experiments/persistent_local_index/tests \
  --ignore=tests/gate0 \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py \
  -q -p no:cacheprovider
```

Required pre-fix result:

- collection succeeds;
- `import file mismatch` count = 0;
- `No module named 'conftest'` count = 0;
- exactly the four known `PROB-ROOT-N-001` failures remain;
- no other failure/error.

If not:
STOP with `BLOCKED_VERIFICATION`.

Do NOT edit conftests or package files.

======================================================================
9. RATIFICATION INTEGRITY
======================================================================

Verify current branch versions of:

```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
```

are byte-identical to their blobs at:

`d0548b6a39c37e62e692394c3b6ec07bc4df449e`

If not:
`BLOCKED_RATIFICATION_DRIFT`

Do not edit them.

Record:
`RATIFIED_EXISTING_DIFF_ONLY`

======================================================================
10. TDD — PROB-ROOT-N-001
======================================================================

Immediately before edit:

```bash
PYTHONPATH=src:experiments:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  tests/vip_fvs/adversarial/test_local_semantic_identity.py \
  -q -p no:cacheprovider
```

Expected historical RED:
`4 failed, 4 passed`

Then make ONLY:

```diff
- SampleTarget(..., "VALID", "SUCCEEDED", "frame_0")
+ SampleTarget(..., "VALID", "SELECTED",  "frame_0")
```

Do NOT modify:

```python
assert first.representation_status == second.representation_status == "SUCCEEDED"
```

Re-run affected module.

Required:
`8 passed`

Then run full:

```bash
PYTHONPATH=src:experiments:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  tests/vip_fvs -q -p no:cacheprovider
```

Required:
0 failed/errors.

Commit only:
- the authorized fixture correction;
- already-authorized Root-N evidence updates.

Non-force push.
Fetch back.
Require local == remote.

======================================================================
11. PARTITION B — FINAL NON-GATE-0 WHOLE-TREE PROOF
======================================================================

Run again:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  tests/ experiments/persistent_local_index/tests \
  --ignore=tests/gate0 \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py \
  -q -p no:cacheprovider
```

Required:
- exit 0;
- 0 failed;
- 0 errors;
- no collection defect;
- skips/xfails/xpasses explicitly reconciled.

PROB-ROOT-N-003 may be closed only after BOTH:
- Gate-0 sanctioned partition is green;
- non-Gate-0 partition is green.

Record closure as:

`CLOSED_BY_ENVIRONMENT_PARTITIONED_CERTIFICATION`

Preserve the historical blocked evidence. Do not rewrite it.

======================================================================
12. COMPLETE FINAL ROOT-N CERTIFICATION
======================================================================

After the fixture fix and both partition proofs, rerun all remaining original Root-N mandatory certification proofs on one NEW exact candidate SHA:

- Gate-1 suite;
- Gate-2 suite;
- Gate-3 suite;
- full VIP-FVS suite;
- persistent-local-index suite with only the sanctioned embedding exclusion;
- Root-G exact protected 132-node regression;
- exact three formerly RED CFR nodes;
- DEF-8 bridge tests;
- A-prime negative controls;
- compile/import sanity;
- exact K public-interface digest under Python 3.14;
- workspace SOURCE-AUTH contract tests;
- workspace SOURCE-AUTH runtime proof;
- changed-path audit;
- protected/read-only path audit;
- secret/prohibited-artifact checks;
- canonical-main re-observation;
- non-force remote durability.

Gate-0 suite/verifier must also be freshly recorded for the same tree/candidate under Partition A.

Required K digest:

`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`

Required Root-G protected result:
`132 passed`

Required SOURCE-AUTH:
`unauthorized-count=0`

No partial certification may become success.

======================================================================
13. CHANGED-PATH LIMIT
======================================================================

For this continuation:

NEW PRODUCT CHANGES:
`NONE`

NEW TEST MUTATION:
`tests/vip_fvs/adversarial/test_local_semantic_identity.py`

RATIFIED PRIOR TEST DIFFS, NO FURTHER EDIT:
- `tests/gate3/test_aprime_honest_path.py`
- `tests/gate3/test_third_continuation_honest_path.py`

No Gate-0 test edit.
No conftest edit.
No package `__init__.py`.
No verifier edit.

Any other required write:
`BLOCKED_AUTHORITY_SCOPE`

======================================================================
14. HANDOFF HISTORY
======================================================================

Preserve all prior blocked states:

- historical software candidate `d0548b6a...`;
- historical closeout `c14e17c5...`;
- PROB-ROOT-N-002 original collection blocker;
- PROB-ROOT-N-003 wrong-environment proof blocker;
- continuation evidence head `70492703...`.

Append closures; do not rewrite prior evidence.

Expected problem dispositions after successful completion:

`PROB-ROOT-N-001 = CLOSED_BY_OWNER_AUTHORIZED_FIXTURE_ALIGNMENT`

`PROB-ROOT-N-002 = CLOSED_BY_COMMAND_ONLY_COLLECTION_REPAIR_AND_ENVIRONMENT_PARTITIONED_CERTIFICATION`

`PROB-ROOT-N-003 = CLOSED_BY_ENVIRONMENT_PARTITIONED_CERTIFICATION`

======================================================================
15. TERMINAL STATE
======================================================================

Only if every mandatory proof passes:

`ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`

Report:

- new exact `SOFTWARE_INTEGRATION_CANDIDATE_SHA`;
- `CLOSEOUT_HEAD_SHA` if later evidence-only descendant;
- admin authority SHA `97621d933920345a4ad0dbae6103dbcafc912314`;
- fixture-fix commit;
- ratification blob-equality evidence;
- Gate-0 Python 3.11 suite count;
- Gate-0 verifier result;
- pre-fix non-Gate-0 whole-tree count;
- final non-Gate-0 whole-tree count;
- Gate-1/2/3/VIP-FVS/persistent-index counts;
- Root-G 132 result;
- three CFR result;
- DEF-8 result;
- A-prime result;
- K digest and Python version;
- SOURCE-AUTH result;
- changed/protected path proof;
- canonical main SHA;
- local/remote equality;
- explicit statement that Root O was NOT performed.

Otherwise return the exact blocker and preserve evidence.

DO NOT MERGE TO MAIN.
DO NOT BEGIN ROOT O.
