# Root N Final Handoff Normalization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Normalize the two Root-N current-state evidence projections so a fresh Root-O reviewer sees one mechanically consistent certified state while all historical blocked runs remain preserved.

**Architecture:** Continue from the remotely durable Root-N evidence head `6b60f8016768b60b3f26e609d6356598bd2b1820`. Modify only `handoff.json` and `VERIFICATION_LEDGER.json`; do not rerun or alter the certified software candidate `458960a855800ff915a7ab26f7f511f6dcfbf557`. Current-state fields become consistent with the environment-partitioned certification, while historical continuation/test-command records remain unchanged and explicitly historical.

**Tech Stack:** Git, JSON, Python stdlib JSON parser, existing Root-N evidence schema conventions.

**Spec:** Owner-approved Root-N final handoff normalization following independent verification of `root-n@6b60f8016768b60b3f26e609d6356598bd2b1820`.

## Global Constraints

- Starting Root-N remote head: `6b60f8016768b60b3f26e609d6356598bd2b1820`.
- Certified software candidate remains exactly `458960a855800ff915a7ab26f7f511f6dcfbf557`.
- First certified closeout-evidence commit remains exactly `4227eb0434f022040b68f2dbb1b3a7bc145c5a58`.
- Canonical main must remain exactly `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- Admin authority remains exactly `97621d933920345a4ad0dbae6103dbcafc912314`.
- Existing Root-N task packet already authorizes both normalization files.
- Modify only:
  - `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json`
  - `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json`
- No `src/**`, `tests/**`, `scripts/**`, schema, config, admin-authority, or planning-source mutation from the Root-N execution branch.
- Do not change `SOFTWARE_INTEGRATION_CANDIDATE_SHA`.
- Do not relabel any docs-only descendant as the tested software candidate.
- Do not delete or rewrite historical blocker chronology. Historical `BLOCKED_*` records remain inside explicitly historical continuation/test-command sections.
- Do not begin Root O.
- No canonical-main merge, provider/model activity, protected media, production export, Gate promotion, dependency installation, destructive Git, or force push.

## Review Focus

- Fresh readers must not see an active blocker in the current-state projection while the terminal state says success.
- Historical blocker records must remain attributable rather than being erased to make the handoff look clean.
- The certified candidate SHA must never drift to a docs-only evidence commit.
- The closeout-evidence SHA must be `4227eb04...`; the current remote evidence head is branch-resolved and must not create a self-referential SHA field.
- No normalization commit may change product/test/script bytes.

---

### Task 1: Reverify the normalization base

**Files:** Read only.

- [ ] **Step 1: Verify exact refs**

Run:

```bash
git fetch origin \
  main \
  execution/execution-portfolio-20260924-v1/bootstrap \
  execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator

test "$(git rev-parse origin/main)" = "72c71b7474968fa2dc88ecf9145489226a4cc986"
test "$(git rev-parse origin/execution/execution-portfolio-20260924-v1/bootstrap)" = "97621d933920345a4ad0dbae6103dbcafc912314"
test "$(git rev-parse origin/execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator)" = "6b60f8016768b60b3f26e609d6356598bd2b1820"
```

Any mismatch: STOP with `BLOCKED_STALE_NORMALIZATION_INPUT`.

- [ ] **Step 2: Verify worktree exact and clean**

```bash
test "$(git rev-parse HEAD)" = "6b60f8016768b60b3f26e609d6356598bd2b1820"
git status --short
```

Expected: empty status.

Do not reset/clean if not clean; preserve and stop.

- [ ] **Step 3: Verify candidate and closeout ancestry**

```bash
git merge-base --is-ancestor 458960a855800ff915a7ab26f7f511f6dcfbf557 4227eb0434f022040b68f2dbb1b3a7bc145c5a58
git merge-base --is-ancestor 4227eb0434f022040b68f2dbb1b3a7bc145c5a58 6b60f8016768b60b3f26e609d6356598bd2b1820
```

Expected: both exit 0.

---

### Task 2: Normalize `handoff.json` current-state projection

**Files:**
- Modify: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/handoff.json`

- [ ] **Step 1: Preserve historical sections before editing**

Do not change the semantic content of:
- `bounded_certification_continuation`;
- historical pre-fix RED evidence;
- historical blocked candidate/closeout records;
- original blocker reproduction details.

Those remain chronology, not current state.

- [ ] **Step 2: Normalize identity and checkpoint fields**

Set:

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

Add/update a non-self-referential normalization note:

```text
normalization_base_evidence_head =
  6b60f8016768b60b3f26e609d6356598bd2b1820

current_remote_head_resolution =
  resolve execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator at review time
```

Do not store the normalization commit as a self-referential fixed final-head field.

- [ ] **Step 3: Normalize top-level verification summary**

Set current summary to the final certified state:

```text
gate0_suite =
  721 passed, 0 failed, 0 errors

gate0_verifier_battery =
  exit 0; 20/20 axes PASS; 0 FAIL

gate1_suite =
  556 passed, 0 failed

gate2_suite =
  231 passed, 0 failed

gate3_suite =
  1629 passed, 0 failed

vip_fvs_suite =
  726 passed, 11 xfailed, 0 failed, 0 errors

persistent_local_index =
  329 passed, 10 skipped; sanctioned embedding exclusion only

whole_tree_combined =
  ENVIRONMENT_PARTITIONED: Gate-0 721 passed under sanctioned Python 3.11/PYTHONPATH-unset + non-Gate-0 3538 passed, 10 skipped, 11 xfailed under Python 3.14/importlib; both mandatory partitions green

root_g_132_regression =
  132 passed, exact expected count

three_formerly_red_cfr_nodes =
  3 passed after observed 3-failure SUBJECT_AUTHORITY_NOT_BOUND RED

def8_bridge =
  30 passed after observed 30-failure missing-helper RED

aprime_negative_controls =
  535 passed, 0 failed

source_auth_test =
  67/67 passed

source_auth_runtime =
  RESOLVED:root-n-software-torrent-integrator, unauthorized-count=0, no DENY, complete output

local_remote_equality =
  certified candidate 458960a8... and certified closeout 4227eb04... were each proven local==remote; later evidence-only descendants do not relabel the candidate
```

Keep canonical-main, compile/import, K digest, changed-path, protected-path, and secret/prohibited success projections consistent with the existing final environment-partitioned section.

- [ ] **Step 4: Normalize active blocker projection without deleting history**

Set the current active blocker projection to:

```json
"blockers": []
```

Move/preserve the former `PROB-ROOT-N-002` blocker object under an explicitly historical key such as:

```text
historical_blockers
```

and append its final resolution:

```text
CLOSED_BY_COMMAND_ONLY_COLLECTION_REPAIR_AND_ENVIRONMENT_PARTITIONED_CERTIFICATION
```

Also include `PROB-ROOT-N-003` historical blocker/resolution by reference to the preserved bounded/environment-partitioned sections; do not erase its chronology.

- [ ] **Step 5: Normalize closed/deferred problem projection**

Remove only this closed item from the current deferred list:

```text
PROB-ROOT-N-001 stale SampleTarget literal
```

Add a current closed-problem summary:

```text
PROB-ROOT-N-001 = CLOSED_BY_OWNER_AUTHORIZED_FIXTURE_ALIGNMENT
PROB-ROOT-N-002 = CLOSED_BY_COMMAND_ONLY_COLLECTION_REPAIR_AND_ENVIRONMENT_PARTITIONED_CERTIFICATION
PROB-ROOT-N-003 = CLOSED_BY_ENVIRONMENT_PARTITIONED_CERTIFICATION
```

Do not remove unrelated I/J/L/M/O/Chapter-2 deferred residuals.

- [ ] **Step 6: Normalize current authority/path projection**

Update the top-level current SOURCE-AUTH projection to admin commit:

```text
97621d933920345a4ad0dbae6103dbcafc912314
```

Update current protected-read-only comparison to the certified candidate:

```text
e346ebce66a7dc1655b9a1c5d4a447b66174e028
..
458960a855800ff915a7ab26f7f511f6dcfbf557
```

Normalize current authorized test-path presentation so it reflects:
- original three Root-N test-write paths;
- the two exact existing diffs later owner-ratified;
- the one authorized fixture-fix path.

Preserve a separate historical note that the two Gate-3 paths were initially outside scope and later ratified; do not rewrite that history.

---

### Task 3: Normalize `VERIFICATION_LEDGER.json` current-state projection

**Files:**
- Modify: `.orchestration/software-architecture-completion-20260925-v1/goals/root-n/VERIFICATION_LEDGER.json`

- [ ] **Step 1: Preserve chronological records**

Do not rewrite:
- `test_commands` historical runs;
- `bounded_certification_continuation`;
- pre-existing baseline reproductions;
- historical wrong-environment results;
- historical blocked states embedded in chronology.

These are evidence history.

- [ ] **Step 2: Normalize mandatory proof status**

Set current `mandatory_proof_status` to final truth:

```text
gate0_tests = PRESENT
gate0_verifier_battery = PRESENT
gate1_tests = PRESENT
gate2_tests = PRESENT
gate3_tests = PRESENT
vip_fvs_tests = PRESENT
persistent_local_index_tests = PRESENT
whole_tree_combined_invocation = PRESENT_VIA_ENVIRONMENT_PARTITIONED_CERTIFICATION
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

Remove the stale `PRESENT_WITH_ONE_EXPLAINED_INHERITED_RESIDUAL` and `BLOCKED_PROB-ROOT-N-002...` current values.

- [ ] **Step 3: Normalize candidate completeness**

Set:

```text
candidate_completeness =
  COMPLETE: every mandatory Root-N proof is present under the owner-approved environment-partitioned certification; SOFTWARE_INTEGRATION_CANDIDATE_SHA=458960a855800ff915a7ab26f7f511f6dcfbf557 is ready for independent Root-O cold review. Root O has not been performed.
```

- [ ] **Step 4: Normalize current local/remote and protected-read-only projections**

Keep the tested candidate distinct from evidence commits.

Top-level current proof must identify:
- software candidate = `458960a855800ff915a7ab26f7f511f6dcfbf557`;
- first certified closeout evidence = `4227eb0434f022040b68f2dbb1b3a7bc145c5a58`;
- normalization base evidence head = `6b60f8016768b60b3f26e609d6356598bd2b1820`;
- current remote evidence head is resolved from the branch at review time.

Set protected-read-only current comparison to:

```text
e346ebce66a7dc1655b9a1c5d4a447b66174e028..458960a855800ff915a7ab26f7f511f6dcfbf557
```

- [ ] **Step 5: Keep final terminal state**

Require:

```text
terminal_state = ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O
software_integration_candidate_sha =
  458960a855800ff915a7ab26f7f511f6dcfbf557
closeout_head_sha =
  4227eb0434f022040b68f2dbb1b3a7bc145c5a58
```

Do not alter the final environment-partitioned certification section except for mechanical references needed to keep current projection consistent.

---

### Task 4: Mechanically prove normalization only

**Files:** No additional files.

- [ ] **Step 1: Parse both JSON files**

Run a stdlib JSON parse on both exact paths.

Expected: exit 0.

- [ ] **Step 2: Run current-state semantic assertions**

Use a short read-only Python assertion script that requires at least:

```text
handoff.terminal_state == ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O
handoff.identity.software_integration_candidate_sha == 458960a8...
handoff.identity.closeout_head_sha == 4227eb04...
handoff.blockers == []
handoff.verification_summary.vip_fvs_suite contains "726 passed"
handoff.verification_summary.whole_tree_combined contains "ENVIRONMENT_PARTITIONED"
handoff.remaining_deferred_residuals.from_root_i does not contain PROB-ROOT-N-001
ledger.terminal_state == ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O
ledger.software_integration_candidate_sha == 458960a8...
ledger.closeout_head_sha == 4227eb04...
ledger.candidate_completeness starts with COMPLETE
ledger.mandatory_proof_status.vip_fvs_tests == PRESENT
ledger.mandatory_proof_status.whole_tree_combined_invocation == PRESENT_VIA_ENVIRONMENT_PARTITIONED_CERTIFICATION
```

Expected: all assertions pass.

- [ ] **Step 3: Prove product/test/script tree unchanged by normalization**

Before commit record parent as:

```text
NORMALIZATION_BASE_SHA=6b60f8016768b60b3f26e609d6356598bd2b1820
```

After edit:

```bash
git diff --name-status "$NORMALIZATION_BASE_SHA"..HEAD
git diff "$NORMALIZATION_BASE_SHA"..HEAD -- src tests scripts
```

Expected after normalization commit:
- changed paths are exactly the two Root-N JSON evidence files;
- `src tests scripts` diff is empty.

- [ ] **Step 4: Reprove candidate ancestry and canonical identities**

Require:
- candidate `458960a8...` ancestor of normalization head;
- closeout `4227eb04...` ancestor of normalization head;
- main still `72c71b74...`;
- admin still `97621d93...`.

- [ ] **Step 5: Commit docs-only normalization**

Suggested commit:

```text
docs(root-n): normalize final Root-O handoff projection
```

Commit exactly the two JSON files.

- [ ] **Step 6: Push/fetch back non-force**

Push existing Root-N branch, fetch it back, require local SHA == remote SHA.

- [ ] **Step 7: Terminal state**

Report:

```text
ROOT_N_HANDOFF_NORMALIZATION_COMPLETE
```

with:
- unchanged software candidate `458960a8...`;
- unchanged certified closeout evidence `4227eb04...`;
- new docs-only normalization head;
- main/admin unchanged;
- exactly two JSON files changed;
- product/test/script diff empty;
- JSON and semantic assertions passing;
- Root O NOT performed.

Do not begin Root O.
