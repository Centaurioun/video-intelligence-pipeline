# DeepSeek Harness — Root N Final Handoff Normalization

YOU ARE CONTINUING THE EXISTING ROOT-N EXECUTION FOR THE VIDEO INTELLIGENCE PIPELINE.

THIS IS A DOCS-ONLY CURRENT-STATE NORMALIZATION.
THIS IS NOT A NEW ROOT.
THIS IS NOT ROOT O.
DO NOT RERUN OR MODIFY THE CERTIFIED SOFTWARE CANDIDATE.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Canonical main must remain:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Admin authority must remain:
`97621d933920345a4ad0dbae6103dbcafc912314`

Existing Root-N branch:
`execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator`

Required starting Root-N remote head:
`6b60f8016768b60b3f26e609d6356598bd2b1820`

Certified software candidate — MUST NOT CHANGE:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

First certified closeout-evidence commit:
`4227eb0434f022040b68f2dbb1b3a7bc145c5a58`

Owner-approved normalization plan:
`docs/superpowers/plans/2026-09-26-root-n-final-handoff-normalization-plan.md`

Planning commit:
`17138e5d7ecf90db5e8d7caebc990628896d5c7e`

Plan blob:
`b1bec52323bb152b6ef34cde51065a12d8408444`

======================================================================
1. AUTHORITY
======================================================================

The owner explicitly approved:

`Root-N final handoff normalization`

The current Root-N task packet already authorizes both target files.

You may modify ONLY:

```text
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json
.orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json
```

You may NOT modify:

- any `src/**`;
- any `tests/**`;
- any `scripts/**`;
- any schema/config;
- admin authority;
- planning artifacts from the Root-N execution branch;
- canonical main.

No new certification run is required.
No certified candidate SHA may change.
No historical blocker chronology may be erased.

======================================================================
2. REQUIRED METHOD
======================================================================

Read and execute the full approved normalization plan exactly.

Use verification-before-completion before any success claim.

This is a mechanical evidence normalization, not a behavior-change task.
Do not invent new architecture.

======================================================================
3. PRE-FLIGHT
======================================================================

Run:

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
  "6b60f8016768b60b3f26e609d6356598bd2b1820"
```

In the existing Root-N worktree:

```bash
test "$(git rev-parse HEAD)" = \
  "6b60f8016768b60b3f26e609d6356598bd2b1820"

git status --short
```

Require clean status.

Any mismatch:
`BLOCKED_STALE_NORMALIZATION_INPUT`

Do NOT reset, clean, rebase, or reconstruct.

======================================================================
4. ANCESTRY
======================================================================

Require:

```bash
git merge-base --is-ancestor \
  458960a855800ff915a7ab26f7f511f6dcfbf557 \
  4227eb0434f022040b68f2dbb1b3a7bc145c5a58

git merge-base --is-ancestor \
  4227eb0434f022040b68f2dbb1b3a7bc145c5a58 \
  6b60f8016768b60b3f26e609d6356598bd2b1820
```

Both must exit 0.

======================================================================
5. NORMALIZE handoff.json — CURRENT STATE ONLY
======================================================================

Preserve all historical chronology, especially:

- bounded_certification_continuation;
- pre-fix RED evidence;
- historical blocked candidate/closeout;
- original blocker reproductions.

Do NOT rewrite history to make earlier blocked runs look successful.

Normalize current-state projection exactly as the approved plan requires.

At minimum:

### Identity

```text
identity.software_integration_candidate_sha =
458960a855800ff915a7ab26f7f511f6dcfbf557

identity.closeout_head_sha =
4227eb0434f022040b68f2dbb1b3a7bc145c5a58

integration.checkpoints.SOFTWARE_INTEGRATION_CANDIDATE =
458960a855800ff915a7ab26f7f511f6dcfbf557

integration.checkpoints.CLOSEOUT_HEAD =
4227eb0434f022040b68f2dbb1b3a7bc145c5a58
```

Record:

```text
normalization_base_evidence_head =
6b60f8016768b60b3f26e609d6356598bd2b1820
```

For current evidence head, use a branch-resolution note.
Do NOT create another self-referential fixed final-head field.

### Current verification summary

It must reflect the final environment-partitioned certification:

- Gate-0: 721 passed, 0 failed/errors;
- Gate-0 verifier: exit 0, 20/20 PASS, 0 FAIL;
- Gate-1: 556 passed;
- Gate-2: 231 passed;
- Gate-3: 1629 passed;
- VIP-FVS: 726 passed, 11 xfailed, 0 failed/errors;
- persistent index: 329 passed, 10 skipped, sanctioned embedding exclusion only;
- whole-tree: environment-partitioned proof, BOTH partitions green;
- Root-G protected: 132 passed;
- CFR frozen nodes: 3 passed after observed RED;
- DEF-8: 30 passed after observed RED;
- A-prime controls: 535 passed;
- compile/import: exit 0;
- K digest exact;
- SOURCE-AUTH 67/67 + unauthorized-count=0/no DENY;
- changed/protected/secret audits pass;
- canonical main frozen.

### Active blockers

Current:

```json
"blockers": []
```

Preserve the old PROB-ROOT-N-002 blocker object under an explicitly historical field and attach its final resolution:

`CLOSED_BY_COMMAND_ONLY_COLLECTION_REPAIR_AND_ENVIRONMENT_PARTITIONED_CERTIFICATION`

Preserve PROB-ROOT-N-003 history through the existing historical continuation sections and final resolution.

### Deferred/closed problems

Remove ONLY the already-closed current deferred entry:

`PROB-ROOT-N-001 stale SampleTarget literal`

Add current closed-problem summary:

```text
PROB-ROOT-N-001 = CLOSED_BY_OWNER_AUTHORIZED_FIXTURE_ALIGNMENT
PROB-ROOT-N-002 = CLOSED_BY_COMMAND_ONLY_COLLECTION_REPAIR_AND_ENVIRONMENT_PARTITIONED_CERTIFICATION
PROB-ROOT-N-003 = CLOSED_BY_ENVIRONMENT_PARTITIONED_CERTIFICATION
```

Do not remove unrelated deferred I/J/L/M/O/Chapter-2 items.

### Current SOURCE-AUTH projection

Use final admin authority:

`97621d933920345a4ad0dbae6103dbcafc912314`

Historical old admin commits inside chronological sections stay historical.

### Current protected-read-only proof

Current comparison must reference:

```text
e346ebce66a7dc1655b9a1c5d4a447b66174e028
..
458960a855800ff915a7ab26f7f511f6dcfbf557
```

### Current authorized test-path projection

Reflect all final authority honestly:
- original three Root-N test-write paths;
- two Gate-3 exact existing diffs later owner-ratified;
- one SampleTarget fixture-fix path.

Keep an explicit historical note that the two Gate-3 paths were initially outside exact scope and later ratified.

======================================================================
6. NORMALIZE VERIFICATION_LEDGER.json — CURRENT STATE ONLY
======================================================================

Preserve:
- test_commands chronology;
- bounded_certification_continuation;
- wrong-environment historical evidence;
- baseline reproductions;
- earlier blocked states in historical sections.

Do not delete them.

Normalize current projection.

### Mandatory proof status

Require:

```text
gate0_tests = PRESENT
gate0_verifier_battery = PRESENT
gate1_tests = PRESENT
gate2_tests = PRESENT
gate3_tests = PRESENT
vip_fvs_tests = PRESENT
persistent_local_index_tests = PRESENT
whole_tree_combined_invocation =
  PRESENT_VIA_ENVIRONMENT_PARTITIONED_CERTIFICATION
root_g_132_node_regression = PRESENT
three_formerly_red_cfr_nodes_green = PRESENT
def8_focused_bridge_tests = PRESENT
aprime_negative_controls = PRESENT
compile_import_sanity = PRESENT
exact_k_interface_digest = PRESENT
workspace_source_auth_tests = PRESENT
workspace_source_auth_runtime_proof = PRESENT
changed_path_audit = PRESENT
protected_read_only_path_proof = PRESENT
secret_prohibited_checks = PRESENT
local_remote_sha_equality = PRESENT
canonical_main_still_frozen = PRESENT
```

### Candidate completeness

Set current:

```text
COMPLETE: every mandatory Root-N proof is present under the
owner-approved environment-partitioned certification;
SOFTWARE_INTEGRATION_CANDIDATE_SHA=
458960a855800ff915a7ab26f7f511f6dcfbf557
is ready for independent Root-O cold review.
Root O has not been performed.
```

### Identities

Keep:

```text
terminal_state =
ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O

software_integration_candidate_sha =
458960a855800ff915a7ab26f7f511f6dcfbf557

closeout_head_sha =
4227eb0434f022040b68f2dbb1b3a7bc145c5a58
```

Normalize top-level local/remote proof so it no longer presents
`d0548b6a...` as current.

Record separately:
- tested software candidate = `458960a8...`;
- certified closeout evidence = `4227eb04...`;
- normalization base evidence head = `6b60f801...`;
- current remote evidence head is resolved from the branch at review time.

Current protected-read-only comparison:

```text
e346ebce66a7dc1655b9a1c5d4a447b66174e028
..
458960a855800ff915a7ab26f7f511f6dcfbf557
```

======================================================================
7. MECHANICAL VERIFICATION
======================================================================

Parse both JSON files with Python stdlib.

Then assert at minimum:

```text
handoff.terminal_state ==
  ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O

handoff.identity.software_integration_candidate_sha ==
  458960a855800ff915a7ab26f7f511f6dcfbf557

handoff.identity.closeout_head_sha ==
  4227eb0434f022040b68f2dbb1b3a7bc145c5a58

handoff.blockers == []

handoff verification summary contains:
  VIP-FVS 726 passed
  environment-partitioned whole-tree green

handoff current deferred Root-I list does NOT contain PROB-ROOT-N-001

ledger.terminal_state ==
  ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O

ledger.software_integration_candidate_sha ==
  458960a855800ff915a7ab26f7f511f6dcfbf557

ledger.closeout_head_sha ==
  4227eb0434f022040b68f2dbb1b3a7bc145c5a58

ledger.candidate_completeness starts with COMPLETE

ledger.mandatory_proof_status.vip_fvs_tests ==
  PRESENT

ledger.mandatory_proof_status.whole_tree_combined_invocation ==
  PRESENT_VIA_ENVIRONMENT_PARTITIONED_CERTIFICATION
```

All must pass.

======================================================================
8. DIFF-SCOPE PROOF
======================================================================

Normalization base:

`6b60f8016768b60b3f26e609d6356598bd2b1820`

After edits, before completion:

```bash
git status --short
git diff --check
git diff --name-status
git diff -- src tests scripts
```

Require:
- only the two exact Root-N JSON evidence files changed;
- `src tests scripts` diff empty.

Do NOT modify MERGE_CHECKPOINTS.json, PROBLEMS.json, REPAIR_EVIDENCE.json, CONTEXT.md, or any other file.

======================================================================
9. COMMIT / REMOTE DURABILITY
======================================================================

Commit exactly the two JSON files:

```text
docs(root-n): normalize final Root-O handoff projection
```

Push non-force to the existing Root-N branch.

Fetch back.

Require:

```bash
test "$(git rev-parse HEAD)" = \
     "$(git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator)"
```

Re-fetch main/admin and require:

```text
main  = 72c71b7474968fa2dc88ecf9145489226a4cc986
admin = 97621d933920345a4ad0dbae6103dbcafc912314
```

Prove again:

```bash
git diff \
  6b60f8016768b60b3f26e609d6356598bd2b1820..HEAD \
  -- src tests scripts
```

Expected: empty.

======================================================================
10. TERMINAL OUTPUT
======================================================================

If and only if all mechanical proofs pass:

`ROOT_N_HANDOFF_NORMALIZATION_COMPLETE`

Report:

- software candidate remains
  `458960a855800ff915a7ab26f7f511f6dcfbf557`;
- certified closeout evidence remains
  `4227eb0434f022040b68f2dbb1b3a7bc145c5a58`;
- new docs-only normalization head;
- exactly two JSON files changed;
- JSON parse PASS;
- semantic assertion PASS;
- product/test/script diff empty;
- main/admin unchanged;
- local==remote;
- Root O NOT performed.

Do NOT begin Root O.
