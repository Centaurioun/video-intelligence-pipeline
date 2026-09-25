# DeepSeek Prompt — Root H Implementation Plan Bounded Correction

## TARGET SESSION

Send this to the **same existing DeepSeek Root-H session**.

Root:
`root-workspace-verifier-authorization`

Branch:
`execution/execution-portfolio-20260924-v1/workspace-verifier-authorization`

This turn is **PLAN-ONLY DOCUMENTATION CORRECTION**.

NO SPEC EDIT.
NO PRODUCT CODE.
NO TEST CREATION OR EDIT.
NO `scripts/verify-workspace.sh` EDIT.
NO README EDIT.
NO CONFIG/SCHEMA/GOVERNANCE EDIT.
NO ADMIN/PORTFOLIO EDIT.
NO MAIN MUTATION.
NO MERGE.
NO PROVIDER/MODEL ACTIVITY.
NO PROTECTED/ARCHIVE MEDIA.
NO GATE PROMOTION.
NO FORCE PUSH.
NO DESTRUCTIVE GIT.

## 1. READ THE OWNER/COORDINATOR PLAN REVIEW

Repository:
https://github.com/Centaurioun/video-intelligence-pipeline

Continuation branch:
`handoff/chatgpt-continuation-20260925-v2`

Read:

`docs/handoffs/2026-09-25-chatgpt-continuation-v2/root-g-h/phase-2/ROOT_H_IMPLEMENTATION_PLAN_OWNER_REVIEW_ADJUDICATION.md`

Then freshly verify:

- canonical main;
- Root H remote;
- bootstrap/admin;
- frozen spec blob;
- current plan blob;
- current script blob;
- Root-H test allocation blob.

At coordinator review time:

```
main=d3b477db97541d7cd2775e7c42381eb4875de519
Root-H=0f7e351491eb684ccbb8a13a026897b1777fbd70
admin=41b5db6e677787ec88e0355dd70ea8fff10177db
spec=14a0419091a88282059b7e4fa345a13f2e91e0d8
plan=b96e63178e0a2da437ae875b05f70ee43e926ff9
script=7b681fd60408b39b48f15f148e4247a142865b20
test-allocation=2359336adb2e4b0f434a206edc16bcfd1897595f
```

Do not assume these remain unchanged.

If the spec or script target changed materially, return:

`STATUS=ROOT_H_PLAN_CORRECTION_BLOCKED_STALE_TARGET`

and STOP.

## 2. PRESERVE THE APPROVED DESIGN

Do not reopen or alter:

- fixed canonical bootstrap/admin trust root;
- no caller/env authority-ref/root-id/manifest/freshness injection;
- historical presence vs current write as distinct predicates;
- exact frozen baseline semantics;
- exact observed post-baseline semantics;
- untracked source always unauthorized;
- remote freshness always NOT_OBSERVED inside the verifier;
- exact two implementation paths only;
- unrelated verifier checks remain independent;
- no README writes;
- unsupported future authority shapes fail closed;
- no implementation authority from plan approval.

This is a plan correction only.

## 3. CORRECTION A — EXACT CITED BLOB IDENTITY

Replace the proposed `post_baseline()` citation resolution.

Do NOT use:

```python
_blob_sha(admin_commit, citation_path)
_blob_text(admin_commit, citation_path)
```

as the authority source for `recorded_write_domain_citation`.

Instead:

1. require a valid cited `blob_sha`;
2. verify that exact object exists as a Git blob;
3. read it directly by object id:
   - `git cat-file -e <blob_sha>^{blob}`
   - `git cat-file blob <blob_sha>`
4. treat `path` only as provenance/diagnostic metadata;
5. resolve the JSON pointer/value against the exact cited blob.

Add a RED test where:

- the cited blob is created;
- the branch-relative path is then changed or removed;
- the exact blob remains in the object database;
- the canonical admin ref points to the later commit.

Required result: the cited historical preimage remains consumable by blob identity.

This must explicitly discharge frozen spec §17 case 11.

## 4. CORRECTION B — PRESERVE SOURCE-LOCAL OBSERVED-PATH / DOMAIN PAIRING

Do not union all observed paths and all domains independently.

The current proposed shape creates an invalid cross-product.

For each source entry independently:

1. validate that source's citation;
2. obtain that source's own cited domains;
3. verify each path admitted from that source is:
   - exact member of that source's `observed_src_paths_beyond_baseline`;
   - inside that same source's cited domain set.

Prefer:

`post_baseline_authorized_paths(record) -> set[str]`

that already contains only fully validated source-local historical paths.

If a source claims observed paths but lacks a valid required citation, DENY rather than silently skip.

Add a RED adversarial test:

- source A observes `src/gate2/x.py` but cites only `src/gate1/**`;
- source B cites `src/gate2/**` but does not observe `src/gate2/x.py`.

Required: `src/gate2/x.py` is not historical.

## 5. CORRECTION C — VALIDATE AMENDMENT RECORDS, NOT ONLY MANIFEST ENTRIES

Current real amendment shape:

```
schema_version=portfolio-authority-normalization-amendment.v1
record_type=OWNER_AUTHORIZED_AUTHORITY_NORMALIZATION_AMENDMENT
status=OWNER_AUTHORIZED
/amends/amended_record_blob_sha=<base blob>
```

The current manifest amendment entry carries:

`amends_record_blob_sha=<base blob>`.

For every amendment require:

1. actual `admin_commit:record_path` blob equals manifest `record_blob_sha`;
2. manifest schema/type/status are supported;
3. loaded amendment record schema/type/status are supported and match manifest declarations;
4. manifest `amends_record_blob_sha == base_blob`;
5. record `amends.amended_record_blob_sha == base_blob`;
6. record id/ordinal are coherent with the manifest entry sufficiently to block substitution;
7. unknown/new amendment schema/type -> DENY.

Add RED tests for:

- unsupported amendment schema;
- unsupported amendment record type;
- internal record base-link mismatch while manifest link remains correct;
- manifest/record metadata disagreement.

Do not claim spec case 20 is covered until these tests exist.

## 6. CORRECTION D — CURRENT WRITE MUST USE A REAL POSITIVE AUTHORITY CHAIN

Do not invent this synthetic normalization shape as the positive source:

```json
{
  "implementation_authorized": true,
  "exclusive_write_paths_or_domains": [...]
}
```

inside `current_implementation_write_authority.roots[]` unless you can prove that exact shape is a supported owner record.

Re-read the current admin authority.

Existing real positive Gate-0 authority evidence includes:

- process authority refs:
  `.orchestration/portfolios/execution-portfolio-20260924-v1/authority/process-authority-refs.json`
  blob `70fa11e542ab0726023feb18e95b87d115faf61c`;
- Gate-0 task packet:
  `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-g0-rev18/task-packet.json`
  blob `c2f02997e1ca1ac15a818b454baff31a9f942319`;
- owner implementation authorization blob:
  `470d39c734e71aa32b7c82804e8ed5d73847bdf7`;
- task-packet/manifest `gate0_authority` bindings;
- exact Gate-0 write domains.

Freeze the smallest real mechanically supportable positive current chain using existing owner artifacts.

The corrected plan must specify:

- exact authority artifacts consumed;
- exact blob identities/pointers checked;
- how the positive implementation authorization is proven;
- how exact/current write domains are resolved;
- how the uniquely resolved root is bound to that chain;
- how explicit current false remains a hard denial;
- how absence remains NOT TRUE.

Use test fixtures that mirror those real shapes.

Add a genuine positive test that reaches:

`AUTHORIZED_CURRENT`

for a tracked path on a uniquely mapped branch with a valid positive current chain.

If no generic positive rule can be proven without inventing a schema, return:

`STATUS=ROOT_H_PLAN_CORRECTION_BLOCKED_CURRENT_AUTHORITY_MODEL`

with the exact unresolved point and STOP. Do not fabricate a permissive format.

## 7. CORRECTION E — FIX THE BASELINE TREE TEST HARNESS

The current harness feeds nested names such as:

`gate0/a.py`

directly to `git mktree`, which Git rejects with:

`fatal: path gate0/a.py contains slash`.

Also, the current helper eventually stages baseline files into the current commit, making the same repo-relative path impossible to test as truly untracked.

Replace that harness mechanism.

Build the frozen baseline tree object independently from current worktree tracked status.

Acceptable approaches:

- recursive `git mktree`; or
- a temporary alternate index / plumbing workflow producing the `src` tree object without making those baseline members current tracked files.

Then derive path count and both listing digests from actual `git ls-tree` output over the generated tree.

Add harness tests for:

1. nested baseline path `src/gate0/a.py` works;
2. a path may be present in the frozen baseline tree while the current worktree copy is untracked;
3. that current untracked path is still `UNAUTHORIZED`.

Do not merely document this as a “known risk”; make the harness executable.

## 8. CORRECTION F — RESTORE REAL TDD ORDER

The current plan is not actually RED → GREEN.

Examples to eliminate:

- Task 2 implements baseline/post-baseline before Task 3 adds their RED tests;
- Task 2 implements enumeration/JSON reporting/untracked denial before later RED tests;
- “may fail” is not a RED contract;
- unknown CLI rejection already passes before implementation and must be labeled GUARD.

Reorder tasks so every behavior-changing production step is preceded by a named failing test.

A valid bounded sequence is:

1. Task 0 — read-only preflight;
2. Task 1 — test harness + RED trust-root/digest/amendment-integrity tests; pre-existing unknown-CLI rejection is GUARD;
3. Task 2 — minimal GREEN authority resolver only;
4. Task 3 — RED baseline/historical/exact-blob/source-pair/untracked/enumeration/reporting tests;
5. Task 4 — GREEN historical/enumeration/classification;
6. Task 5 — RED current-root/current-positive-chain tests;
7. Task 6 — GREEN current-write logic;
8. Task 7 — CLI/unrelated-check guards, code review, verification, durability.

An equivalent ordering is acceptable if mechanically true.

Do not call a test RED if it passes before its corresponding production change.

## 9. CORRECTION G — IMPLEMENT AND TEST EMPTY-DERIVED-AUTHORITY DENIAL

Frozen spec §11.3:

`An empty derived authority set is a failure condition, not a pass.`

Add a named RED test using a valid supported authority record that derives no admissible historical/current source authority.

Required: DENY.

Define the exact implementation predicate and update the coverage map.

At minimum, an authority configuration with:

- empty frozen baseline;
- no valid post-baseline historical paths;
- no positive current authorization;

must not result in source-boundary PASS merely because no source path happened to be enumerated.

## 10. CORRECTION H — NO REAL GH / NETWORK IN TESTS

The current “no network” test sets:

`PATH=/usr/bin:/bin:/usr/local/bin`

and can therefore find a real `gh`.

That is forbidden.

Every temp-repo execution must put the deterministic fake `gh` shim first in PATH.

For the no-network test:

- keep the fake gh shim;
- exercise the full script;
- prove SOURCE-AUTH resolver output is present;
- optionally inspect the embedded resolver source/commands to confirm it uses no fetch/ls-remote/gh;
- do not call a real remote.

## 11. CORRECTION I — FIX IMPLEMENTATION DELTA AUDIT BASE

Do not use:

`git diff --name-only d3b477...HEAD`

and expect only two implementation files.

The branch already contains approved spec+plan docs after that historical root base.

Implementation-only changed-path audit must use:

`AUTHORIZED_IMPLEMENTATION_START_SHA`

as its base and require exactly:

- `scripts/verify-workspace.sh`;
- `tests/scripts/test_verify_workspace_source_authorization.py`.

A separate cumulative audit from `d3b477...` may report:

- frozen spec;
- approved implementation plan;
- two implementation paths.

Do not classify the approved docs as implementation scope violations.

## 12. CORRECTION J — FIX REVIEW / REMEDIATION / PUSH / DURABILITY ORDER

The current plan has no push command and allows a remediation commit after remote durability verification.

Replace final order with:

1. request code review;
2. receive/adjudicate review;
3. make only authorized two-path remediation if needed;
4. commit remediation;
5. fresh focused/full verification;
6. implementation-only changed-path audit;
7. normal non-force push of the Root-H branch;
8. fetch;
9. verify local HEAD equals remote Root-H HEAD;
10. independently re-read final script/test blobs;
11. verify main/admin/spec remain unchanged;
12. only then completion claim.

No commit after final remote durability verification.

## 13. SELF-REVIEW REQUIREMENTS

Before committing the corrected plan, mechanically verify:

- exact cited blob identity test exists and uses blob object lookup;
- source-local historical pairing test exists;
- amendment internal schema/type/status/base-link tests exist;
- spec case 20 has a real named test;
- a real-shape positive current-authority test reaches `AUTHORIZED_CURRENT`;
- no invented positive-current schema shape remains;
- nested baseline tree harness runs;
- baseline-member/current-untracked test is mechanically possible;
- every behavior-changing GREEN has a preceding RED;
- guards are labeled GUARD;
- empty derived authority has a named RED test;
- all test invocations use fake gh/no real network;
- implementation delta audit uses future `AUTHORIZED_IMPLEMENTATION_START_SHA`;
- final plan contains an explicit normal `git push`;
- no remediation commit occurs after durability;
- only the two future implementation paths are writable;
- spec remains untouched;
- implementation remains unauthorized;
- all Python/Bash blocks parse;
- no placeholder/TODO remains;
- `git diff --check`;
- changed path for this correction is exactly the plan file.

## 14. AUTHORIZED WRITE THIS TURN

Modify exactly:

`docs/superpowers/plans/2026-09-25-root-h-workspace-source-authorization-implementation-plan.md`

No other file.

## 15. COMMIT / PUSH

If all corrections pass:

- commit only the corrected plan;
- normal non-force push Root-H branch;
- re-read remote plan;
- verify spec remains blob `14a0419091a88282059b7e4fa345a13f2e91e0d8`;
- verify script remains `7b681fd60408b39b48f15f148e4247a142865b20`;
- verify test file still absent;
- verify main/admin unchanged.

STOP after documentation durability.

## 16. REQUIRED TERMINAL OUTPUT

Return:

```
STATUS=ROOT_H_IMPLEMENTATION_PLAN_V2_READY_FOR_OWNER_REVIEW

CURRENT_MAIN_SHA=
START_ROOT_H_SHA=
FINAL_REMOTE_ROOT_H_SHA=
CURRENT_ADMIN_SHA=
CURRENT_SCRIPT_BLOB=

SPEC_BLOB_SHA=14a0419091a88282059b7e4fa345a13f2e91e0d8
PLAN_BLOB_SHA=

EXACT_BLOB_CITATION=FIXED
SOURCE_LOCAL_HISTORICAL_PAIRING=FIXED
AMENDMENT_RECORD_VALIDATION=FIXED
REAL_POSITIVE_CURRENT_CHAIN=FIXED
NESTED_BASELINE_HARNESS=FIXED
TRUE_TDD_ORDER=FIXED
EMPTY_DERIVED_AUTHORITY=FIXED
NO_REAL_GH_NETWORK=FIXED
IMPLEMENTATION_DELTA_BASE=FIXED
REMOTE_DURABILITY_ORDER=FIXED

PLAN_SELF_REVIEW_COVERAGE=
CODE_BLOCK_PARSE_CHECK=
CHANGED_PATHS=

SPEC_STATUS=APPROVED
PLAN_STATUS=READY_FOR_OWNER_REVIEW
IMPLEMENTATION_AUTHORIZED=false

PRODUCT_OR_TEST_PATHS_MUTATED=NO
SPEC_MUTATED=NO
MAIN_MUTATED=NO
ADMIN_MUTATED=NO
FORCE_PUSH_USED=NO
GATE_PROMOTION=NONE
REMOTE_DURABILITY_VERIFIED=YES/NO

OPEN_PROBLEMS=
NEXT_SAFE_ACTION=
```

Expected next safe action if all blockers are closed:

- owner/coordinator performs final plan review;
- only after plan approval may a separate explicit Root-H implementation authorization bind:
  - exact final Root-H start SHA;
  - approved spec blob;
  - approved plan blob;
  - exactly the two authorized implementation paths.

STOP.
