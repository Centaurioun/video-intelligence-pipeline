# DeepSeek Harness — Root N Software Torrent Integrator Execution Prompt

YOU ARE THE DEEPSEEK HARNESS EXECUTOR FOR ROOT N OF THE VIDEO INTELLIGENCE PIPELINE.

USE THE LOCAL MAC WORKSPACE AND GIT REPOSITORY.

THIS IS NOW AN OWNER-AUTHORIZED IMPLEMENTATION RUN FOR THE APPROVED ROOT-N PLAN ONLY.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

Canonical frozen main:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Planning branch carrying the approved Root-N artifacts:
`planning/software-architecture-torrent-completion-v1@12fe5063ddf5851e8fe40311eec5bb2df01304af`

Approved Root-N written spec:
`docs/superpowers/specs/2026-09-26-root-n-software-torrent-integrator-design.md`
blob:
`004bbc7e37a9ff0edfb9dc1269283e171552bee5`

Approved Root-N implementation plan:
`docs/superpowers/plans/2026-09-26-root-n-software-torrent-integrator-implementation-plan.md`
blob:
`57721d79ea9bf9ad787bb3a8f56c027eb1fca510`

Lane-D adjudication:
`docs/handoffs/software-architecture-completion-20260925-v1/ROOT_N_LANE_D_ADJUDICATION.md`
blob:
`6bdc95c6860338930b83cde7d06d8193641f8534`

Immutable inputs manifest:
`docs/handoffs/software-architecture-completion-20260925-v1/root-n/IMMUTABLE_INPUTS.json`
blob:
`b9501ae504c77329a4fefd8da159800871327429`

Root-N identity:
- root_id: `root-n-software-torrent-integrator`
- goal_id: `goal-20260925-root-n-software-torrent-integrator`
- execution branch: `execution/software-architecture-completion-20260925-v1/root-n-software-torrent-integrator`

Execution method:
- local DeepSeek Harness
- isolated Git worktree
- TDD for behavior changes
- systematic debugging before any fix to unexpected failures
- non-force remote durability at every accepted checkpoint
- exact evidence-backed verification before any completion claim

======================================================================
1. FIRST ACTIONS — READ AUTHORITY, DO NOT IMPROVISE
======================================================================

Before any mutation:

1. Read:
   - AGENTS.md
   - docs/INDEX.md
   - docs/project/00_PROJECT_CHARTER.md
   - docs/project/01_CURRENT_STATE_AND_HANDOFF.md
   - docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md
   - docs/project/STATE_MAINTENANCE_PROTOCOL.md
   - the approved Root-N spec above
   - the approved Root-N implementation plan above
   - the immutable inputs manifest above
   - the Lane-D adjudication above

2. Apply Superpowers methodology:
   - using-git-worktrees before implementation isolation;
   - test-driven-development for every behavior change;
   - systematic-debugging for unexpected failure;
   - requesting-code-review before final integration acceptance if your harness supports it;
   - verification-before-completion before any terminal success claim.

3. Treat the APPROVED IMPLEMENTATION PLAN as executable authority.
   Do NOT widen it.
   Do NOT rewrite architecture.
   Do NOT substitute your own merge topology.
   Do NOT add “helpful” fixes outside the plan.

======================================================================
2. OWNER AUTHORIZATION — EXACT SCOPE
======================================================================

The owner has explicitly approved the Root-N written spec and implementation plan.

You ARE authorized to execute the approved plan, including:

- the exact additive Root-N admin authority projection described in Task 1;
- creation of the Root-N execution branch/worktree from the frozen main SHA;
- history-preserving integration of the exact accepted I/J/K/L/M durable heads;
- Root-N orchestration/evidence records listed in the plan;
- the DEF-8 bridge implementation exactly within:
  `src/vip_fvs/source_adapter.py`;
- the A-prime coordinator wiring exactly within:
  `src/vip_fvs/coordinator.py`;
- the exact Root-N test files listed in the plan;
- local/synthetic/generated test execution already authorized by the plan;
- non-force pushes of the admin branch and Root-N execution branch required for durability.

This authorization does NOT include:

- canonical-main mutation or merge;
- provider/cloud/model calls;
- model downloads;
- dependency installation;
- Homebrew/pip;
- protected/archive media;
- real archive execution;
- production render/export;
- Gate promotion;
- runtime-policy expansion;
- executable allow-list architecture;
- hostile whole-manifest trust-anchor architecture;
- Chapter-2 benchmark/scientific protocol work;
- Root-O cold review;
- destructive Git;
- force push;
- hard reset;
- git clean;
- rebase of accepted history;
- reflog expiration;
- pruning;
- deletion of failed evidence states.

======================================================================
3. FROZEN BUILDER INPUTS
======================================================================

Require exact remote heads:

Root I:
`9a71350365d94e296255991d9628aeaf213bf459`

Root J:
`5cc12163cb251b3fc0b48d5785f5690a1701342e`

Root K:
`0c76c8fc7bc59985da4ab732fd64b9b3305cec9f`

Root L:
`10d496d723fcee601fe6e274e5325a3591fb74a9`

Root M:
`b6265e3d758b7d66937852165f7432f78b22a170`

Accepted product terminals:

I:
`49a4ad780a3e6791ea34bc5e6ddb6c009e40a22f`

J:
`bf861a9de7925f91aecdb9c88ffda026864f0c55`

K:
`ba4e0f84d957c048fd77f6b48e32506fd5975b73`

L:
`a04daad5a6494328d06561c8984fcb28a841d220`

M:
`ead6206a449c39ed8396220f1a6340ba56dc4f87`

IMPORTANT:
The old stale Root-L top-level handoff field `a951...` is NOT authoritative.
Use the accepted Root-L product terminal above.

Frozen K public-interface digest:

`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`

======================================================================
4. REQUIRED INTEGRATION ORDER
======================================================================

Perform history-preserving merges in this exact order:

`I → J → K → L → M`

Preserve K-before-L ancestry.

Do not squash.
Do not tree-overlay.
Do not cherry-pick a substitute history.
Do not manually replay K changes from L.

Create and durably record these logical checkpoints:

- N_BASE
- AFTER_I
- AFTER_J
- AFTER_K
- AFTER_L
- AFTER_M_PRE_REPAIR_UNION
- AFTER_DEF8_REPAIR
- AFTER_APRIME_COORDINATOR_REPAIR
- SOFTWARE_INTEGRATION_CANDIDATE
- CLOSEOUT_HEAD if later docs-only commits exist

Each accepted checkpoint must be:
- verified;
- committed where appropriate;
- pushed non-force;
- fetched back;
- proven local SHA == remote SHA before consuming it as a dependency.

======================================================================
5. DEF-8 — EXACT ARCHITECTURE
======================================================================

Implement the approved narrow bridge in:

`src/vip_fvs/source_adapter.py`

Conceptual API:

```python
bind_prepared_real_source(
    prepared: RealSourcePreparationResult,
    *,
    inventory: InventoryPayload,
    policy: PolicyDecision,
    inventory_envelope: ArtifactEnvelope | None = None,
) -> SourceBinding
```

This is a cross-binding seam only.

Root G provides measured preparation evidence.
Gate 0 provides canonical inventory/policy/custody authority.
Root K consumes SourceBinding.

You MUST NOT:

- fabricate PolicyDecision;
- reinterpret Root-G authorization as Gate-0 policy;
- mint inventory;
- normalize revision IDs;
- turn content digests into revisions;
- change SourceBinding fields;
- change K public signatures;
- add this helper to K_INTERFACE_SURFACE;
- use semantic/provider timestamps as exact temporal authority.

Use the existing sealed ReviewBundle reader:
`vip_fvs.review_bundle.load_review_bundle`

Rehash live source bytes.
Cross-bind:
- source path/locator;
- SHA-256;
- byte count;
- revision ID;
- content ID;
- selected stream;
- probe artifact/ref/digest;
- timebase;
- source/discovery record digests;
- inventory digest;
- policy identity;
- custody;
- optional authoritative inventory envelope.

Finish the honest path through:
`order_source_bindings((binding,))[0]`

Retain later use-time policy recheck.

TDD is mandatory.

======================================================================
6. A-PRIME — EXACT ROOT-N REPAIR
======================================================================

After M is integrated, BEFORE any coordinator repair, run the exact three frozen CFR nodes from the plan.

You must observe exactly the documented behavioral RED:
`SUBJECT_AUTHORITY_NOT_BOUND`

If any of the three:
- passes,
- skips,
- xfails,
- collection-errors,
- import-errors,
- or fails for another reason,

STOP with:
`BLOCKED_EXPECTED_RED_MISMATCH`

Do not patch first.

After RED evidence is durably recorded, modify ONLY the existing receipt call in:

`src/vip_fvs/coordinator.py`

by adding:

```python
authoritative_subject_record=authoritative
```

No resolver.
No reload.
No reconstruction.
No A-prime weakening.

======================================================================
7. LANE-D RULING — DO NOT “FIX” FUNCTIONAL PROTOTYPE
======================================================================

`src/gate3/functional_prototype.py` is READ-ONLY for Root N.

It remains intentionally:
`DIAGNOSTIC_ONLY_NONCLAIMABLE`

Do NOT pass `authoritative_subject_record` into its receipt calls.

This is a deliberate authority boundary, not a missing fix.

Future-only rule, NOT authorization:
- CFR would pair `rec` with `rec["refinement_id"]`;
- VFR receipt-axis would pair `crec` with `crec["refinement_id"]`.

Do not implement that future architecture now.

======================================================================
8. EXACT ROOT-N PRODUCT/TEST WRITE SURFACE
======================================================================

Root-N product source mutation:

- `src/vip_fvs/source_adapter.py`
- `src/vip_fvs/coordinator.py`

Root-N test mutation:

- create `tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py`
- modify `tests/gate3/test_receipt_authoritative_subject_binding.py`
- modify `tests/gate3/test_receipt_honest_path_preservation.py`

Root-N source-presence/current-root authority must explicitly include:

- `src/gate1/schema_validator.py`
- `src/gate2/artifacts.py`
- `src/gate2/decision.py`
- `src/gate2/faults.py`
- `src/gate2/recovery.py`
- `src/gate2/verify.py`

These six are presence/current-authority paths.
They are NOT blanket permission to redesign those modules.

Read-only at minimum:

- `scripts/verify-workspace.sh`
- `src/gate3/functional_prototype.py`
- `src/gate3/receipt.py`
- `src/gate3/evidence.py`
- `src/gate3/refinement.py`
- `src/gate3/qc.py`
- canonical main
- all I/J/K/L/M builder branches

If you need any unlisted product/test/admin/orchestration path:
STOP with `BLOCKED_AUTHORITY_SCOPE`.

======================================================================
9. WORKSPACE AUTHORITY
======================================================================

Reuse Root-H source-authorization logic unchanged.

Do NOT edit `scripts/verify-workspace.sh`.

The admin projection must be additive and exact:
- one Root-N root slot;
- one Root-N task packet;
- one Root-N owner expansion authority record.

No wildcard `src/**`.
No wildcard `tests/**`.
No “whatever exists is authorized.”
No branch-is-main weakening.

Required Root-N SOURCE-AUTH result:

```text
current-root-identity=RESOLVED:root-n-software-torrent-integrator
current-write-root=root-n-software-torrent-integrator
unauthorized-count=0
```

No SOURCE-AUTH DENY.
Output must be complete/non-truncated.

Whole `verify-workspace.sh` exit 0 is NOT the objective.
Any unrelated nonzero classification must be reproduced on untouched frozen main in the same environment before being called baseline/applicability noise.

Secret, integrity, or SOURCE-AUTH failures are never waivable noise.

======================================================================
10. VERIFICATION
======================================================================

Follow the approved plan task-by-task.

At final candidate, mandatory proof includes:

- Gate-0 tests;
- complete Gate-0 verifier battery;
- Gate-1 tests;
- Gate-2 tests;
- Gate-3 tests;
- VIP-FVS tests;
- persistent-local-index tests with only the already sanctioned embedding exclusion;
- whole-tree combined invocation;
- protected Root-G 132-node regression surface;
- exact three formerly RED CFR nodes now GREEN;
- DEF-8 focused bridge tests;
- A-prime negative controls;
- compile/import sanity;
- exact K interface digest;
- workspace SOURCE-AUTH tests;
- workspace SOURCE-AUTH runtime proof;
- changed-path audit;
- protected read-only path proof;
- secret/prohibited-artifact checks;
- local/remote SHA equality;
- canonical main still frozen.

Record pass/fail/skip/xfail/xpass counts.
A green exit without reconciliation is insufficient.

======================================================================
11. RECOVERY / FAILURE POLICY
======================================================================

On unexpected failure:

1. preserve current worktree/commit;
2. record the problem in Root-N PROBLEMS.json;
3. invoke systematic-debugging;
4. distinguish:
   - integration-caused;
   - environment prerequisite;
   - stale authority/input;
   - pre-existing reproducible baseline;
   - true new product defect;
5. do not widen write scope without owner approval.

Allowed recovery:
- successor commit;
- normal revert-style correction;
- separately authorized successor branch/worktree from last accepted checkpoint.

Never:
- hard reset;
- git clean;
- force push;
- destroy evidence state;
- silently rebase accepted history.

======================================================================
12. TERMINAL OUTPUT
======================================================================

If successful, terminal state must be:

`ROOT_N_COMPLETE_CANDIDATE_READY_FOR_ROOT_O`

Report:

- exact `SOFTWARE_INTEGRATION_CANDIDATE_SHA`;
- exact `CLOSEOUT_HEAD_SHA` if different;
- exact admin authority SHA;
- Root-N remote branch;
- every merge/checkpoint SHA;
- test commands and counts;
- exact three-node RED-before/GREEN-after evidence;
- DEF-8 RED/GREEN evidence;
- K digest result and Python version;
- SOURCE-AUTH result;
- Root-G 132 result;
- changed-path/protected-path audit;
- canonical main final SHA;
- remaining deferred issues;
- explicit statement that Root O has NOT been performed.

Do NOT merge to main.
Do NOT begin Root O.
Do NOT claim Gate promotion or production readiness.

If blocked, return the exact blocker state and preserve all evidence.

======================================================================
13. START
======================================================================

Begin by verifying the approved spec/plan/blob identities and all remote SHAs.

Then execute the approved implementation plan exactly.

Do not ask the owner to repeat information already contained in the approved spec/plan.
Do not skip gates for convenience.
