# DeepSeek Harness — Root-O Authority 002 Remediation

YOU ARE THE DEDICATED ADMIN/GOVERNANCE EXECUTOR FOR PROB-ROOT-O-002.

USE A FRESH DEEPSEEK HARNESS INSTANCE.

THIS IS ADMIN/GOVERNANCE REMEDIATION ONLY.
DO NOT MODIFY PRODUCT OR TEST CODE.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

======================================================================
1. FROZEN INPUTS
======================================================================

Canonical main:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Root-O cold evidence:
`execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer@df100616ed292c4e0b546bbbb080ea26913749be`

Admin/bootstrap starting head:
`e8ed3d38abffeae604575a84bf5b49fb4fbba6b2`

Planning ref:
`planning/software-architecture-torrent-completion-v1@2c4bd72609a9947967604e55cd313dca9107e0a2`

Remediation design:
`docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`
blob:
`d237ac84079a1c38915a5fe977c3fb3d40c0c6fb`

Authority-002 implementation plan:
`docs/superpowers/plans/2026-09-26-root-o-remediation-authority-002-plan.md`
blob:
`b0b1ad3228e1f124a1b45e1aabbb79ab27c257f7`

Package authorization:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-remediation-package-v1-authorization-20260926-v1.json`
blob:
`7622c7ea9a62b53df6c60287ccc4c18d1e7f9be6`

Authority-002 task packet:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-remediation-authority-002/task-packet.json`
blob:
`52b779bba781677921b46add1f91378ff2983d75`

Current manifest at starting admin:
blob:
`48a55aa26843e79c988ac5d7bf920f1c73ce8973`

Current source-presence normalization base record:
path:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`
blob:
`166667bb224b46a7f97c51304bb1723424b896dd`

======================================================================
2. OWNER AUTHORITY
======================================================================

The owner has pre-authorized this bounded remediation package and routine
bounded/reversible continuation steps.

This DOES authorize exactly the admin/governance remediation in the task packet.

This DOES NOT authorize:
- canonical-main mutation/merge;
- product or test changes;
- editing scripts/verify-workspace.sh;
- Gate promotion;
- provider/cloud/model activity;
- dependency/model downloads or installs;
- protected/archive media;
- production render/export;
- destructive Git or force push.

======================================================================
3. EXACT WRITE SURFACE
======================================================================

Modify exactly:

1.
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/source-presence-and-g-test-ownership-normalization-20260925-v1.json`

2.
`.orchestration/portfolios/execution-portfolio-20260924-v1/manifest.json`

Create exactly:

3.
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-post-baseline-source-presence-amendment-20260926-v1.json`

Do not write any other path.

======================================================================
4. PRE-FLIGHT
======================================================================

Read:
- systematic-debugging
- verification-before-completion

Fetch and verify:

```bash
git fetch origin   main   execution/execution-portfolio-20260924-v1/bootstrap   execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer   planning/software-architecture-torrent-completion-v1
```

Require:

```text
origin/main =
72c71b7474968fa2dc88ecf9145489226a4cc986

origin/execution/execution-portfolio-20260924-v1/bootstrap =
e8ed3d38abffeae604575a84bf5b49fb4fbba6b2

origin/execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer =
df100616ed292c4e0b546bbbb080ea26913749be

origin/planning/software-architecture-torrent-completion-v1 =
2c4bd72609a9947967604e55cd313dca9107e0a2
```

If any mismatch:
`BLOCKED_STALE_INPUT`

Do not reset/clean/rebase.

If the local admin ref is behind exact remote admin, update it only by
non-destructive fast-forward / compare-and-swap.

======================================================================
5. HISTORICAL PROVENANCE TO ADD
======================================================================

The six paths are NOT one Root-L group.

They are:

ROOT-J / Gate-1:
```text
src/gate1/schema_validator.py
```

ROOT-L / Gate-2:
```text
src/gate2/artifacts.py
src/gate2/decision.py
src/gate2/faults.py
src/gate2/recovery.py
src/gate2/verify.py
```

Use accepted software-completion evidence:

Root-J durable head:
`5cc12163cb251b3fc0b48d5785f5690a1701342e`

Root-J accepted product terminal:
`bf861a9de7925f91aecdb9c88ffda026864f0c55`

Root-J handoff:
`.orchestration/software-architecture-completion-20260925-v1/goals/root-j/handoff.json`

Its own handoff records J-DELTA-2 for `src/gate1/schema_validator.py`.

Historical positive Gate-1 write-domain preimage already present in the base
normalization record:

```text
path:
.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate1-framework/task-packet.json

blob:
dcff7bc5fa64e184149f7b7d909a6dc02ba8b648

pointer:
/exclusive_write_paths_or_domains

values include exactly:
src/gate1/**
```

Root-L durable head:
`10d496d723fcee601fe6e274e5325a3591fb74a9`

Root-L accepted product terminal:
`a04daad5a6494328d06561c8984fcb28a841d220`

Root-L handoff:
`.orchestration/software-architecture-completion-20260925-v1/goals/root-l/handoff.json`

Its handoff records the five Gate-2 paths as the workspace-verifier/source-presence
delta routed to N/O.

Historical positive Gate-2 write-domain preimage already present in the base
normalization record:

```text
path:
.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-gate2-reliability/task-packet.json

blob:
6551eda56b66e90b845933ba6fcee95dd165468a

pointer:
/exclusive_write_paths_or_domains

values include exactly:
src/gate2/**
```

Verify every cited blob/pointer/value before mutation.

======================================================================
6. ADVANCE THE BASE NORMALIZATION RECORD
======================================================================

At the SAME base-record path, append exactly two new
`historical_source_presence.post_baseline_authority_sources` entries.

### Root-J entry

It must:
- identify Root-J software-completion closure;
- list only `src/gate1/schema_validator.py`;
- cite exact Root-J accepted/durable evidence;
- reuse/cite the exact positive `src/gate1/**` domain preimage;
- state that historical presence does not grant current write authority;
- make no acceptance claim beyond the already accepted Root-J record.

### Root-L entry

It must:
- identify Root-L software-completion closure;
- list exactly the five Gate-2 paths;
- cite exact Root-L accepted/durable evidence;
- reuse/cite the exact positive `src/gate2/**` domain preimage;
- state that historical presence does not grant current write authority.

Do not alter:
- frozen baseline;
- prior historical sources;
- current implementation write authority;
- hard denials;
- reservation semantics;
- Root-G/Root-H historical allocations.

Parse JSON after edit.

======================================================================
7. ADDITIVE TRANSITION AMENDMENT
======================================================================

Create:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-post-baseline-source-presence-amendment-20260926-v1.json`

Schema/type must match the verifier-supported amendment shape:

```text
schema_version =
portfolio-authority-normalization-amendment.v1

record_type =
OWNER_AUTHORIZED_AUTHORITY_NORMALIZATION_AMENDMENT

status =
OWNER_AUTHORIZED
```

Current existing normalization amendment ordinals are 1 and 2.

Use:
`amendment_ordinal = 3`

Record:
- PROB-ROOT-O-002;
- previous base record blob
  `166667bb224b46a7f97c51304bb1723424b896dd`;
- the NEW base-record blob after your edit;
- exact 1 Root-J + 5 Root-L path groups;
- exact historical write-domain citations;
- no current-write grant;
- no verifier edit;
- no history rewrite.

IMPORTANT:
The existing embedded SOURCE-AUTH resolver validates each amendment's
`amends.amended_record_blob_sha` against the manifest's CURRENT base blob.
Therefore this new amendment's internal base link and the manifest declaration
must be mechanically coherent with the NEW base-record blob.

Do not invent a schema the verifier cannot consume.

======================================================================
8. UPDATE MANIFEST
======================================================================

Update:

`authority_normalization_20260925.record_blob_sha`

from:
`166667bb224b46a7f97c51304bb1723424b896dd`

to the NEW exact base-record blob.

Append one entry to:

`authority_normalization_amendments_20260925`

with:
- record_path;
- exact amendment blob;
- schema;
- type;
- record_id;
- status;
- amendment_ordinal 3;
- `amends_record_blob_sha` equal to the NEW base-record blob;
- accurate relationship/authorization metadata.

Do not mutate the prior ordinal-1 or ordinal-2 amendment records.

Update only manifest metadata required to bind this transition.

======================================================================
9. SOURCE-AUTH PROOF
======================================================================

After the admin edit, test the exact verifier behavior from the existing
Root-O worktree/branch.

If needed, fast-forward the local canonical admin ref non-destructively to your
new admin commit.

Run the SOURCE-AUTH contract suite and workspace verifier.

Required under Root-O identity:

```text
SOURCE-AUTH current-root-identity=RESOLVED:root-o-cold-software-closer
SOURCE-AUTH current-write-root=root-o-cold-software-closer
SOURCE-AUTH unauthorized-count=0
```

No SOURCE-AUTH DENY.

Each of the six paths must classify:
`AUTHORIZED_HISTORICAL`

They must NOT depend on Root-O current write authority.

The already-observed unrelated generic workspace-verifier baseline failures may
remain separately reported only if they are reproduced and are not SOURCE-AUTH
failures.

======================================================================
10. SCOPE / INTEGRITY PROOF
======================================================================

Before completion require:

- exactly the three authorized admin paths changed;
- `scripts/verify-workspace.sh` byte-identical;
- `src/**` diff empty;
- `tests/**` diff empty;
- canonical main unchanged;
- Root-O evidence branch unchanged;
- no current product-write authority added to Root O;
- old base-record blob remains resolvable in Git history;
- all changed JSON parses.

Commit with an admin-only message.

Push bootstrap branch non-force.
Fetch back.
Require local == remote.

======================================================================
11. TERMINAL STATE
======================================================================

Only if all proofs pass:

`ROOT_O_AUTHORITY_002_REMEDIATION_COMPLETE`

Report:
- new admin SHA;
- new base normalization blob;
- new amendment blob;
- new manifest blob;
- Root-J and Root-L exact historical path groups;
- SOURCE-AUTH result;
- generic unrelated verifier failures separately;
- scripts/src/tests unchanged;
- main unchanged;
- local == remote.

Otherwise preserve evidence and return the exact blocker.

Do not begin R1/R2 product remediation in this instance.
