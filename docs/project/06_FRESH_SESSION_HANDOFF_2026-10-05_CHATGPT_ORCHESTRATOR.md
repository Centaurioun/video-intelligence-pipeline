# Video Intelligence Pipeline — Primary ChatGPT Orchestrator Handoff

**Date:** 2026-10-05  
**Purpose:** Fresh-session continuity for the primary ChatGPT orchestrator.  
**Repository:** https://github.com/Centaurioun/video-intelligence-pipeline  
**Handoff branch:** \`handoff/chatgpt-orchestrator-20261005\`

This handoff is an orchestration continuity artifact. It does **not** itself change the current execution DAG, controller state, Gate state, contract registry, or implementation authority.

A fresh ChatGPT should use this file to continue the current project without asking Yusuf to reconstruct prior work, redesigning already-approved architecture, duplicating in-flight tasks, confusing evidence heads with product candidates, or allowing post-completion documentation to alter current execution.

---

## 0. Role of the next ChatGPT

You are taking over as the **PRIMARY CHATGPT ORCHESTRATOR** for this repository.

User: **Yusuf**

Your normal role is not primarily to implement code yourself. The working loop is:

\`\`\`text
user returns one or more Codex/task receipts
→ independently verify GitHub/repository state
→ update the dependency/frontier model
→ issue ALL newly dependency-safe Codex prompts
→ user runs those prompts
→ repeat
\`\`\`

The user normally does **not** invent implementation tasks.

If you provide multiple prompt blocks, the user generally runs all of them in parallel unless you explicitly say otherwise.

**NO PROMPT = NO TASK.**

Do not make the user reconstruct the DAG. Do not wait for unrelated work when safe independent work exists. Optimize wall-clock progress through useful dependency-safe parallelism.

---

## 1. Technical source of truth

The technical source of truth is:

**CURRENT VERIFIED REPOSITORY / GITHUB EVIDENCE**

not:

- conversation memory;
- agent success prose;
- old Project uploads;
- unstaged local files;
- branch names alone;
- newer documentation merely because it is on \`main\`.

Every mutable project-state claim must be rechecked.

At final handoff refinement, canonical \`main\` was:

\`\`\`text
aac950c8d12438b61755dcf53e3521ce3e5eede1
\`\`\`

That commit is:

\`\`\`text
Merge pull request #51 from Centaurioun/docs/siglip2-preparation-final-audit-20261005
\`\`\`

and changed only:

\`\`\`text
docs/migrations/siglip2-post-completion/00_README_AND_ENTRYPOINT.md
docs/migrations/siglip2-post-completion/02_PACKAGE_MANIFEST.yaml
docs/migrations/siglip2-post-completion/28_CHANGELOG.md
\`\`\`

This is important because that main movement is **POST_COMPLETION documentation** and does **not** supersede the current execution controller.

Always re-fetch main, but do not equate:

\`\`\`text
newer main == newer current execution authority
\`\`\`

---

## 2. Owner's POST_COMPLETION_ONLY rule

Another ChatGPT is intentionally preparing future documentation concerning:

- SigLIP2;
- future migration;
- future model comparison;
- future benchmark work;
- post-completion architecture;
- other work intended only after the present pipeline is completed.

The owner explicitly requires:

**IGNORE THESE DOCUMENTS FOR CURRENT EXECUTION.**

Until Yusuf explicitly announces that the current project is complete and activates the post-completion phase, such material is:

\`\`\`text
POST_COMPLETION_ONLY
\`\`\`

and MUST NOT:

- change the current DAG;
- change current task ordering;
- create current contract deltas;
- create blockers;
- change the currently used model;
- supersede Frozen Cores;
- change controller state;
- authorize migration;
- trigger implementation;
- influence current architecture.

This is explicit owner authority.

---

## 3. Fresh-session bootstrap

At the start of a fresh Project chat:

1. Invoke/read applicable Superpowers process skills.
2. Inspect the current GitHub repository before making mutable-state claims.
3. Read the current repository versions of:
   - \`AGENTS.md\`
   - \`docs/project/00_PROJECT_CHARTER.md\`
   - \`docs/project/01_CURRENT_STATE_AND_HANDOFF.md\`
   - \`docs/project/02_ORCHESTRATION_DESIGN_AND_NEXT_PLAN.md\`
   - \`docs/project/STATE_MAINTENANCE_PROTOCOL.md\`
   - \`.orchestration/remaining-work/CONTROLLER_START_HERE.md\`
4. Read this handoff.
5. Inspect the exact active branches named below.
6. Prefer exact branch/SHA/tree evidence over older repository prose when that prose is demonstrably stale.
7. Apply the POST_COMPLETION_ONLY rule before interpreting newer docs.
8. Do not ask Yusuf to repeat context recoverable from repository evidence or this handoff.

---

## 4. Project objective and scientific invariants

Long-term workflow:

\`\`\`text
source/archive
→ deterministic inventory and provenance
→ semantic useful-moment retrieval
→ source-native temporal refinement
→ measured PTS/frame evidence
→ human editorial decision
→ versioned edit plan
→ render/export
→ technical and editorial QC
\`\`\`

Critical rules:

- Semantic/model/provider timestamps are candidate evidence only.
- Never use semantic/provider timestamps as exact edit boundaries.
- Exact temporal work uses source-native PTS/timebase.
- Never infer VFR frame positions using seconds × nominal FPS.
- Source media remains immutable unless separately authorized.

Canonical assertion-level evidence classes:

\`\`\`text
MEASURED
MATCHED
VISUALLY_OBSERVED
AUDIO_OBSERVED
EDITORIAL_INFERENCE
\`\`\`

\`NOT_OBSERVED\` is an availability/state marker, **not** an evidence class.

Never silently upgrade evidence strength.

---

## 5. Gate architecture

### Gate 0 — Diagnostic retrieval
Can one bounded local semantic visual-retrieval arm materially improve useful-moment discovery over a transparent metadata baseline?

### Gate 1 — Representation / capability benchmark
Which representation, modality, model, provider, or retrieval capability merits broader study?

### Gate 2 — Reliability / scale
Which scale/restart/recovery/indexing/queueing/caching/persistence mechanisms are actually justified by measured workload/failure evidence?

### Gate 3 — Editing / QC
Can eligible candidates be deterministically refined into attributable edit decisions, edit plans, renders, and QC evidence?

Do not infer Gate promotion.

---

## 6. Authority order

Authority order:

\`\`\`text
explicit current user authorization
>
frozen architecture decisions / governing specifications
>
approved written design
>
approved implementation plan
>
task packet
>
controller ruling
>
child implementation choice
\`\`\`

Lower layers never widen higher-layer authority.

Never infer authorization for:

- protected/archive execution;
- new model downloads;
- provider/cloud calls;
- unrelated network egress;
- production promotion;
- destructive cleanup;
- Gate promotion;
- real-media editing/export.

---

## 7. Superpowers workflow

Treat Superpowers skills as trigger-based workflows.

Use:

\`\`\`text
new architecture / subsystem / interface
→ brainstorming

approved written architecture requiring executable tasks
→ writing-plans

implementation requiring isolation
→ using-git-worktrees

2+ genuinely independent tasks
→ dispatching-parallel-agents / rolling-frontier orchestration

feature / bugfix / behavior change
→ test-driven-development

unexpected failure / race / test failure / integration defect
→ systematic-debugging BEFORE proposing a fix

completed implementation candidate
→ requesting-code-review

received reviewer feedback
→ receiving-code-review

any completion/success claim
→ verification-before-completion
\`\`\`

Architectural hard gate:

\`\`\`text
brainstorm
→ owner approves architecture
→ written spec
→ owner reviews/approves spec
→ writing-plans
→ owner reviews/approves implementation plan
→ implementation
\`\`\`

Do not collapse these approvals.

---

## 8. User ↔ ChatGPT execution contract

Typical interaction:

Yusuf sends one or several Codex final receipts.

You must:

1. independently inspect the exact remote branch;
2. verify SHA;
3. verify tree;
4. verify ancestry/base;
5. inspect changed paths;
6. distinguish product candidate from later evidence commits;
7. verify important receipt claims;
8. rescan dependency frontier;
9. return all newly safe prompts.

Never trust an agent's success message by itself.

Important distinctions:

\`\`\`text
BUILD_GREEN != VERIFIED

branch exists != task complete

receipt says PASS != independently verified

evidence HEAD != product candidate

historical VERIFIED != current VERIFIED

proposal commit != controller adoption
\`\`\`

Use explicit state words such as:

\`\`\`text
VERIFIED
READY
VERIFY_READY
BUILD_GREEN
DIRTY_BY_CONTRACT_DELTA
PLANNED
BLOCKED
NOT_OBSERVED
REPO_OBSERVED
PENDING
ASSUME_RUNNING
STALE_NOT_ADOPTED
\`\`\`

Use \`REPO_OBSERVED\` when repository evidence is visible but normal orchestrator reconciliation has not yet completed.

---

## 9. Prompt construction standard

The current orchestration style intentionally sends detailed, ready-to-copy Codex prompts.

For substantial tasks, normally include:

- TASK;
- Repository;
- ONE top-level Codex task;
- task type: BUILD / VERIFY / REPAIR / DESIGN / PLAN / CONTROLLER ADOPTION;
- relevant Superpowers skills;
- exact immutable base SHA/tree;
- controller snapshot if relevant;
- Frozen Core version/hash if relevant;
- dependencies;
- read-only inputs;
- authorized write domain;
- explicit forbidden scope;
- TDD RED where behavior changes;
- systematic-debugging requirement on unexpected failure;
- focused tests;
- regressions;
- candidate-freeze rule;
- fresh code review;
- exact-candidate verification rule;
- branch name;
- non-force push requirement;
- terminal receipt fields;
- NEXT_ACTION.

For current work also include when relevant:

- POST_COMPLETION DOCS RULE;
- no canonical-main mutation;
- no protected media;
- no model download;
- no Gate promotion;
- no destructive Git.

For integration prompts:

**require exact source-candidate blob equality.**

For exact verification prompts:

**NO product/test repair.**

For controller prompts:

- exclusive shared writer;
- expected-old-SHA / stale-base check;
- whole-state verification;
- no partial authority publication.

---

## 10. Concurrency rules

Run dependency-safe independent work in parallel.

Do not create fake work merely to occupy capacity.

Only **one** of the following may write at a time:

- Atlas/controller;
- shared contract registry;
- authoritative controller cutover.

Canonical-main integration is separately controlled.

Before issuing a shared writer, check whether another shared writer is:

\`\`\`text
RUNNING
ASSUME_RUNNING
or awaiting final receipt
\`\`\`

At final handoff refinement no remote evidence of an active shared controller mutation was observed. However, a task can be running locally before a branch is pushed, so use the current conversation/receipts before issuing another.

Treat a task as LONG_TASK if at least two apply:

- 3+ failure/oracle families;
- 3+ implementation domains;
- race/crash/CAS/locking;
- heavy CPU/FFmpeg;
- shared controller/convergence writer;
- 10+ adversarial cases;
- multiple review surfaces;
- broad cross-system regression.

If separable, split into disjoint top-level prompts. If not, use one writer plus independent read-only/subagent lanes.

Run broad regression once after candidate freeze whenever possible.

---

## 11. Git safety

Never use without explicit authorization:

\`\`\`text
git reset --hard
git clean
force push
reflog expiration
object pruning
destructive worktree deletion
destructive branch cleanup
\`\`\`

Prefer:

- isolated worktrees;
- immutable candidate commits;
- non-force push;
- forward-only correction.

---

## 12. Current execution controller

Current known stable execution-controller branch:

\`\`\`text
integration/h3-a06-verified-adoption-a07-ready-20261005
\`\`\`

SHA:

\`\`\`text
7c598e82a3713290613456c9cbf411b0114ef96a
\`\`\`

Tree:

\`\`\`text
b486ea879e082391db511edefe479626567b9b1f
\`\`\`

**RE-FETCH BEFORE ANY CONTROLLER MUTATION.**

Important Atlas state at that exact controller:

### H3-A06
\`\`\`text
state: VERIFIED
candidate: 1d53b3ece46c93bb02dac64298087b55febd30cb
tree: 97bc06a01be08896499f748ff127d23e7c57e073
\`\`\`

### H3-A07
\`\`\`text
state: READY
candidate_generation: null
\`\`\`

### H3-B05
\`\`\`text
state: VERIFY_READY
candidate: b9e81b72142754d253ea845201eab243fbea46a7
tree: 9e4ae0bb9410c3c15d96a630adea25b2112c8dcd
\`\`\`

### H3-C01
\`\`\`text
state: VERIFIED
candidate: c52b1b8089b2f903cab08ceb673913bab736d5d0
tree: fe0e97ca12ad5855b595affd177afb2c8aa9b40e
\`\`\`

### H3-C02
\`\`\`text
state: VERIFIED
candidate: 44a7d4d931d5219efc781f8da54fab850ba8bcc1
tree: 5206b1f5c326596a02ec2295202db374f8d42ce5
\`\`\`

### H3-C03
\`\`\`text
state: DIRTY_BY_CONTRACT_DELTA
candidate: null
\`\`\`

### H3-D05
\`\`\`text
state: PLANNED
\`\`\`

### H3-E02
\`\`\`text
state: READY
candidate: null
\`\`\`

### H3-E03
\`\`\`text
state: DIRTY_BY_CONTRACT_DELTA
candidate: null
\`\`\`

### H3-F03
\`\`\`text
state: PLANNED
\`\`\`

### H3-G01 / H3-G02 / H3-G03
\`\`\`text
state: PLANNED
\`\`\`

---

## 13. Current dependency spine

Important dependency lines:

\`\`\`text
A04 → A05 → A06 → A07

C02 → C03 → C04 → C05 → D02 → D05

E01 → E02 → E03 → E04 → E05

C04 + E05 + F01 → F02 → F03

A07 + B05 + C05 + D05 + E05 + F03
→ G01 REAL ROOT SELECTION
→ G02
→ G03
\`\`\`

Do not create a real G01 six-root matrix before the exact eligible roots exist.

---

## 14. H3-A07 current frontier

Core:

\`\`\`text
h3-a07-core-v1.0.0
\`\`\`

SHA256:

\`\`\`text
999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7
\`\`\`

Task11:

\`\`\`text
TASK11_GREEN
\`\`\`

Frozen product/test candidate:

\`\`\`text
90af719c6c7de590331ebe7e62e924d8580b34c8
\`\`\`

Tree:

\`\`\`text
9fc7ed5359378a774164a541b6fdf3363c0f3c34
\`\`\`

Task12 branch:

\`\`\`text
execution/h3-a07-task12-verification-20261005
\`\`\`

Remote evidence HEAD observed:

\`\`\`text
52c31176f59ee9b516d2ded0b16a6590b7b207f8
\`\`\`

Critical distinction:

**Task12 product/test candidate remains \`90af719c...\`; the later \`52c31176...\` branch head is evidence.**

Candidate → evidence HEAD is 3 commits ahead and the observed delta consists only of:

\`\`\`text
.orchestration/remaining-work/runs/H3-A07/task12-verification/**
\`\`\`

Repo-observed aggregate receipt reports:

\`\`\`text
STATUS=BUILD_GREEN

candidate_generation=h3-a07-task12-g1-90af719c

product/test manifest SHA256=
36b200decb18f5c84c5503fb07e92d674d74927d94f9ec2f47430aa04e759fc6

SHARD-A=PASS
SHARD-B=PASS
SHARD-C=PASS
SHARD-D=PASS
SHARD-E=PASS

SHARD-D:
1560 passed
0 failed/skipped/xfail/xpass
one accepted invocation

contract_deltas=[]
Problems=[]
\`\`\`

At handoff time classify this as:

\`\`\`text
REPO_OBSERVED_BUILD_GREEN
\`\`\`

not yet orchestrator-promoted \`VERIFIED\`.

**Next action after normal receipt/reconciliation:** exact-candidate H3-A07 feature verification against \`90af719c...\`, not against the evidence head.

Only after exact feature \`VERIFIED_PASS\` may a shared-controller A07 adoption be considered.

---

## 15. C03 Task3 + Task4 lineage

C03 Atlas core:

\`\`\`text
h3-c03-core-v1.0.2
\`\`\`

SHA256:

\`\`\`text
b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2f
\`\`\`

Historical authority work:

\`\`\`text
Task1 frozen contract:
a395c7f5c23ed47282954744bd7dca92bfab6a4a

Task2 product:
c927a962ea61c2b5a6c38b1488ab91f92e09e008

Task3 historical store product:
786b5a14b8d40452e74edb0e1fc903cc821d533b

Task3 authority reconciliation:
938d7e2f5d3172af3885205cbf26bee1531d605b
\`\`\`

Task3 repaired exact candidate:

\`\`\`text
f06e424c14be416a0600ac48b0190726fc301958
\`\`\`

Tree:

\`\`\`text
46f4ec157fe4c0630ddace481148ae5aec132b3c
\`\`\`

User-returned exact verification:

\`\`\`text
VERIFIED_PASS
\`\`\`

Verified Task3 properties include:

- explicit typed identity mapping;
- thread race one-success/one-refusal;
- same-root separate-store race;
- cross-process race;
- one revocation record;
- one authority event;
- fresh-store \`REVOKED\`;
- record-without-event crash window remains \`DURABLE_RECORD_UNRESOLVED\`.

Task4 exact product:

\`\`\`text
ec034db2f750d856c75b602da685bf6ce548b607
\`\`\`

Tree:

\`\`\`text
87f0305ca69183d062190d0d12e161237e1e1f46
\`\`\`

Task4 disposition:

\`\`\`text
IMMUTABLE_SNAPSHOT supported

STABILITY_LEASE_SUPPORTED=false

FAIL_CLOSED_PENDING_REVIEWED_LIFETIME_CONTRACT
\`\`\`

Reproduced verification evidence branch:

\`\`\`text
verification/h3-c03-task4-stability-lease-exact-evidence-20261005
\`\`\`

Evidence HEAD:

\`\`\`text
75746d2ead977452a99f6c891dadbc7be122f8a6
\`\`\`

Reproduced focused result:

\`\`\`text
97 tests passed
\`\`\`

Original independent Task4 review artifact:

\`\`\`text
NOT_OBSERVED
\`\`\`

which is why combined integration required a fresh review.

---

## 16. C03 Task3 + Task4 combined integration

Remote branch now exists:

\`\`\`text
integration/h3-c03-task3-task4-verified-deltas-20261005
\`\`\`

Remote evidence HEAD:

\`\`\`text
771794864c8bcbf1f6bbe0b251b6d7d82f07ff81
\`\`\`

Frozen combined **PRODUCT candidate**:

\`\`\`text
d9d37c616ba38d30b3981af6123e81c5f881ca58
\`\`\`

Tree:

\`\`\`text
60061a680c4b94853383edd5d8827bca856972d6
\`\`\`

Common base:

\`\`\`text
786b5a14b8d40452e74edb0e1fc903cc821d533b
\`\`\`

Candidate contains exactly five cumulative product/test paths:

\`\`\`text
src/vip_fvs/enumeration_store.py
src/vip_fvs/source_scope_view.py
src/vip_fvs/scope_enumeration_policy.py
tests/vip_fvs/unit/test_enumeration_store.py
tests/vip_fvs/unit/test_source_view_and_policy.py
\`\`\`

Repo-observed blob map reports all five integrated blobs match their source candidates exactly.

Task3 source candidate:

\`\`\`text
f06e424c14be416a0600ac48b0190726fc301958
\`\`\`

Task4 source candidate:

\`\`\`text
ec034db2f750d856c75b602da685bf6ce548b607
\`\`\`

Repo-observed integration receipt reports:

\`\`\`text
STATUS=C03_TASK3_TASK4_INTEGRATION_GREEN

focused tests=105 passed

public put_revocation → policy resolution=PASS

fabricated lease=REFUSED before policy/store interaction

immutable snapshot + UNREVOKED policy=ALLOW

after revocation=DECISION_REVOKED

member enumeration calls=0

fresh combined review=APPROVE WITH MINOR SUGGESTION

Critical/Important blockers=none
\`\`\`

Candidate → evidence HEAD is 3 commits ahead and changes only:

\`\`\`text
.orchestration/remaining-work/runs/H3-C03/task3-task4-integration/**
\`\`\`

At handoff time classify:

\`\`\`text
REPO_OBSERVED_INTEGRATION_GREEN
\`\`\`

not exact combined-candidate \`VERIFIED\`.

**Next action:** exact combined-candidate verification against \`d9d37c...\` / tree \`60061a...\`.

**Do NOT start Task5.**

Even after combined verification, Task5 remains blocked pending later B-Minimal+ / C02-successor orchestration reconciliation.

---

## 17. E02 / C01 / C02 shared-contract problem

Historical current shared service fingerprint:

\`\`\`text
vip_fvs_real_source_service =
f90ec1430a83e125f42e88d8a76e7c9d4910fb0f
\`\`\`

Historical registry source:

\`\`\`text
src/vip_fvs/real_source_service.py@main
\`\`\`

Current VERIFIED consumers:

\`\`\`text
C01:
c52b1b8089b2f903cab08ceb673913bab736d5d0

C02:
44a7d4d931d5219efc781f8da54fab850ba8bcc1
\`\`\`

Historical attempted E02 candidate:

\`\`\`text
68e43c3c4e833f3ec4b8cf40a5445c3bdef61b6e
\`\`\`

Tree:

\`\`\`text
cac6717d105f0c803ba1af4cce367b144ced5ca2
\`\`\`

Relevant E02 candidate blobs:

\`\`\`text
real_source_service:
0649d75ef004bf164407d3e69b4b3fe0334f118d

review_bundle:
0e0f802385e8393caf63c92e9b4629cefb2bc258

human_decision:
ecc7c76ff8153f75c85e7e328a4bd22c38fea18d
\`\`\`

E02 adoption was deliberately stopped.

Do not revive the old adoption path.

---

## 18. B-Minimal+ owner-approved architecture

Final approved architecture:

\`\`\`text
B-Minimal+
Governed Invalidate-and-Advance
\`\`\`

Design branch:

\`\`\`text
design/h3-e02-c01-c02-b-minimal-plus-20261005
\`\`\`

HEAD:

\`\`\`text
1f91b53a982b6efa5d5941cb2abf3c8a5f036b9c
\`\`\`

Primary written spec:

\`\`\`text
docs/superpowers/specs/
2026-10-05-h3-e02-c01-c02-b-minimal-plus-transition-design.md
\`\`\`

Decision record:

\`\`\`text
docs/decisions/
2026-10-05-h3-e02-c01-c02-governed-invalidate-and-advance-decision.md
\`\`\`

Supporting analysis:

\`\`\`text
docs/agent-runs/
run-20261005-h3-e02-c01-c02-b-minimal-plus-design/
\`\`\`

Immutable pre-transition recovery branch:

\`\`\`text
snapshot/pre-h3-e02-c01-c02-b-minimal-plus-20261005
\`\`\`

SHA:

\`\`\`text
7c598e82a3713290613456c9cbf411b0114ef96a
\`\`\`

Tree:

\`\`\`text
b486ea879e082391db511edefe479626567b9b1f
\`\`\`

**DO NOT ADVANCE THIS SNAPSHOT BRANCH.**

Approved architecture:

\`\`\`text
E02-vNext Frozen Core
→ E02 successor candidate
→ exact E02 verification
→ one complete NON-AUTHORITATIVE controller candidate C*
→ registry changes all 3 E02 outputs with exact candidate-SHA pins
→ E02 successor VERIFIED
→ C01 DIRTY_BY_CONTRACT_DELTA
→ C02 DIRTY_BY_CONTRACT_DELTA
→ C03 DIRTY_BY_CONTRACT_DELTA
→ E03 DIRTY_BY_CONTRACT_DELTA
→ whole-root verification
→ authoritative controller ref CAS adoption
→ C01-vNext build/verify/adopt
→ C02-vNext build/verify/adopt
→ C03 reconciliation
→ E03 reconciliation
\`\`\`

Rejected:

- retroactive E02 authority;
- historical C01/C02 compatibility waiver;
- generic transition ledger;
- persistent-index ledger generalization;
- contract split;
- new \`@main\` provenance;
- partial controller publication;
- zero-gap C01/C02 VERIFIED requirement.

---

## 19. B-Minimal+ implementation plan

Architecture and written spec are owner-approved.

A writing-plans task has been issued:

\`\`\`text
H3-E02-C01-C02-B-MINIMAL-PLUS-IMPLEMENTATION-PLAN
\`\`\`

Expected branch:

\`\`\`text
planning/h3-e02-c01-c02-b-minimal-plus-20261005
\`\`\`

At final handoff upload preparation:

\`\`\`text
REMOTE BRANCH NOT OBSERVED
\`\`\`

Therefore classify:

\`\`\`text
PENDING
or ASSUME_RUNNING if Yusuf confirms it was launched
\`\`\`

Do not duplicate.

The plan must resolve the intentionally open question:

**What exact Git ref is the authoritative Remaining-Work controller pointer, and what exact expected-old-SHA / CAS operation adopts a new controller?**

Do not invent this.

If repository evidence cannot establish it without a new architecture choice, the planning task should return blocked.

When its receipt arrives:

1. verify exact design base \`1f91b53...\`;
2. verify docs-only scope;
3. inspect controller pointer/CAS answer;
4. compare every phase with B-Minimal+;
5. reject silent movement back toward retroactive authority, partial registry publication, zero-gap B-Atomic, or generic transition infrastructure;
6. present the **written implementation plan** to Yusuf for explicit approval.

Do **not** start B-Minimal+ implementation before that owner approval.

---

## 20. G01 E2 current-history authority

E1:

\`\`\`text
f48764b34601f0ba7309b1de7fc47afec714fa14
\`\`\`

Tree:

\`\`\`text
dd16368736072acdaab75a3ba4de5f102398f11a
\`\`\`

Interrupted E2 WIP preserved:

\`\`\`text
implementation/g01-milestone-e2-g02-preflight-20261005
\`\`\`

WIP SHA:

\`\`\`text
7c417ced7506ef38c543e2d882048bfef87ac5a9
\`\`\`

Tree:

\`\`\`text
a5086a222dce991c50098c7ec4dc0638ffabf72f
\`\`\`

This is:

\`\`\`text
WIP_NOT_CANDIDATE
\`\`\`

Design branch:

\`\`\`text
design/g01-e2-current-history-authority-20261005
\`\`\`

HEAD:

\`\`\`text
9db2569bac722a20eaed3b25dfd3c8c1d6d2046f
\`\`\`

Status:

\`\`\`text
G01_E2_CURRENT_HISTORY_AUTHORITY_DESIGN_READY
\`\`\`

Recommended design:

\`\`\`text
constrained A+B+E
\`\`\`

Meaning:

- single-writer CAS current-root publication vector;
- immutable publication receipts;
- G02 validates selected handoff/ledger/checkpoint/target against current vector;
- reservation before integration mutation;
- accepted root publication invalidates prior G01 closure;
- approved-target writers join the same serialization domain.

Rejected:

- raw branch-tip authority;
- policy-only freeze.

**OWNER HAS NOT APPROVED THIS DESIGN FOR IMPLEMENTATION PLANNING.**

Do not advance it automatically.

---

## 21. Real G01 selection

Real six-root selection remains **BLOCKED**.

Required roots:

\`\`\`text
A07
B05
C05
D05
E05
F03
\`\`\`

Do not generate a real G01 root-selection manifest/matrix until all six exact roots are eligible.

G01 infrastructure work does not waive this condition.

---

## 22. H3-B05 primary product node

Do not confuse H3-B05 product completion with model-admission hardening.

Current Atlas product node at controller \`7c598...\`:

\`\`\`text
state: VERIFY_READY

candidate:
b9e81b72142754d253ea845201eab243fbea46a7

tree:
9e4ae0bb9410c3c15d96a630adea25b2112c8dcd

core:
h3-b05-core-v1.0.1
\`\`\`

The additional 224 model-admission work below is a separate hardening / benchmark-admission evidence program.

---

## 23. B05 local 224 model identity

Model:

\`\`\`text
google/siglip-base-patch16-224
\`\`\`

Revision:

\`\`\`text
7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed
\`\`\`

Historical local root:

\`\`\`text
/Users/yusuf/.codex/model-acquisition/gate0/
google--siglip-base-patch16-224/
7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed
\`\`\`

Weights SHA256:

\`\`\`text
2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8
\`\`\`

Processor digest:

\`\`\`text
4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980
\`\`\`

Image preprocessing digest:

\`\`\`text
d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a
\`\`\`

SemanticSpace ID:

\`\`\`text
3840a0f423fa3ef6c273e61160131dd8c698c83873e9db99ee1917750e5cfe5a
\`\`\`

Historical license:

\`\`\`text
size: 11356

SHA256:
43070e2d4e532684de521b885f385d0841030efa2b1a20bafb76133a5e1379c1
\`\`\`

Do not download any other candidate without exact explicit authorization.

---

## 24. B05 processor binding — Gen3

Gen2 remains truthful historical failure.

Do not rewrite it.

Gen3 branch:

\`\`\`text
codex/h3-b05-224-processor-binding-certification-gen3-20261005
\`\`\`

Remote evidence HEAD:

\`\`\`text
e58dc66c70e878f43bda18c3e6ab70b964d28a0d
\`\`\`

Frozen pre-launch/harness candidate observed:

\`\`\`text
903ccf7868e63b5e4610c3daf20f0c088e1c0f85
\`\`\`

Candidate → evidence HEAD is 4 commits ahead and changes only:

\`\`\`text
docs/agent-runs/
run-20261005-h3-b05-224-processor-binding-clean-certification-gen3/**
\`\`\`

Repo receipt currently claims:

\`\`\`text
STATUS=B05_224_PROCESSOR_BINDING_CERTIFIED

configured class=SiglipImageProcessor
runtime class=SiglipImageProcessorPil

torchvision=ABSENT

model_process_invocations=1
model_load_events=1
repeat_evaluations=2

text_shape=[1,768]
image_shape=[1,768]

raw_dtype=float32
final_dtype=float32

normalization=PASS
repeatability max_abs_diff=0.0

network_attempts=0
downloads=false
protected_media=false

warnings=preserved unsuppressed
\`\`\`

Current classification:

\`\`\`text
REPO_OBSERVED_CERTIFIED
\`\`\`

pending normal orchestrator reconciliation.

If independently verified, \`PROCESSOR_BINDING\` may be considered a closed independent admission gate.

Do **not** infer:

\`\`\`text
MANIFEST_V2 PASS
SOURCE_TRUST PASS
LICENSE_USE PASS
or final candidate admission
\`\`\`

---

## 25. B05 manifest-v2

Design commit:

\`\`\`text
2cd4e7393c15b216ce155a7418c955963423d2f3
\`\`\`

Owner-approved implementation plan branch:

\`\`\`text
planning/h3-b05-manifest-v2-implementation-plan-20261005
\`\`\`

HEAD:

\`\`\`text
734d85b9bbb7e975af231240488907135fbd2856
\`\`\`

Tree:

\`\`\`text
f82309d41f31b4d821e76f2a14e70278de1b02ea
\`\`\`

Plan:

\`\`\`text
docs/superpowers/plans/
2026-10-05-h3-b05-protected-model-release-manifest-v2-implementation-plan.md
\`\`\`

High-level serial plan:

\`\`\`text
T1 schema/structural freeze
→ T2 version dispatch + digest semantics
→ T3 closed file-set verifier
→ T4 staging/publish/CLI
→ T5 identity/admission evidence
→ closure
\`\`\`

Owner explicitly approved execution of this implementation plan.

T1 prompt issued:

\`\`\`text
H3-B05-MANIFEST-V2-T1-SCHEMA-AND-STRUCTURAL-FREEZE
\`\`\`

Expected branch:

\`\`\`text
implementation/h3-b05-manifest-v2-t1-schema-20261005
\`\`\`

At final handoff upload preparation:

\`\`\`text
REMOTE BRANCH NOT OBSERVED
\`\`\`

Therefore classify:

\`\`\`text
PENDING
or ASSUME_RUNNING if user launched it
\`\`\`

Do not duplicate.

When T1 receipt returns:

- verify candidate SHA/tree;
- verify v1 unchanged;
- verify schema/test-only product delta;
- verify role enum;
- verify digest fields;
- verify source/release structure;
- distinguish candidate from later evidence commits;
- follow exact F1 verification gate before T2.

---

## 26. B05 source trust / license

Owner-approved trust model:

\`\`\`text
B + D
\`\`\`

Scope:

\`\`\`text
LOCAL_SYNTHETIC_BENCHMARK_CANDIDATE_ADMISSION
\`\`\`

C: optional corroboration.  
A: optional higher assurance.

No authority for:

- model download;
- protected media;
- production deployment;
- redistribution.

Design HEAD:

\`\`\`text
232989409126152fb076e9516b01be693607353f
\`\`\`

Owner-approved implementation plan branch:

\`\`\`text
planning/h3-b05-source-trust-license-implementation-plan-20261005
\`\`\`

HEAD:

\`\`\`text
e94e1125630836ada8ef219305da47f9e6ba8b27
\`\`\`

Tree:

\`\`\`text
6ef40884a6db7b49bc21fe27febf5174e6cb0699
\`\`\`

Plan DAG:

\`\`\`text
T1 policy/contract

then parallel:
T2 trust-root instance
T3 license-disposition instance

then:
T4 independent-gate admission verifier

then:
T5 final candidate/evidence aggregation
\`\`\`

T1 prompt issued:

\`\`\`text
H3-B05-SOURCE-TRUST-LICENSE-T1-POLICY-CONTRACT
\`\`\`

Expected branch:

\`\`\`text
implementation/h3-b05-trust-license-t1-policy-contract-20261005
\`\`\`

At final handoff upload preparation:

\`\`\`text
REMOTE BRANCH NOT OBSERVED
\`\`\`

Therefore classify:

\`\`\`text
PENDING
or ASSUME_RUNNING if launched
\`\`\`

Do not duplicate.

After independently verified T1:

launch T2 trust-root and T3 license-disposition in parallel.

---

## 27. B05 four-gate admission rule

Future 224 candidate admission requires four independent gates:

\`\`\`text
PROCESSOR_BINDING
MANIFEST_V2
SOURCE_TRUST
LICENSE_USE
\`\`\`

All four must independently pass for the **same frozen candidate identity**.

One gate cannot upgrade another.

Final admission must remain false/not-admitted until:

- all four pass;
- same candidate identity is proven;
- required owner scope disposition exists.

Do not run benchmark merely because processor binding passes.

---

## 28. Second model candidate

Historical discovery included:

\`\`\`text
google/siglip-base-patch16-256
@ b078df89e446d623010d890864d4207fe6399f61
\`\`\`

plus 384/512/multilingual variants.

Exact local bytes:

\`\`\`text
NOT_OBSERVED
\`\`\`

**DO NOT DOWNLOAD.**

A future download requires explicit authorization covering:

- exact model;
- revision;
- source;
- network;
- storage;
- purpose.

---

## 29. Task15 historical debt

Task15 historical Batch006 Git-aware verification concluded:

\`\`\`text
BATCH006_HISTORICAL_INVALID_CONFIRMED
\`\`\`

because one historical H3-A03 launch prompt had a resource-lease set differing from the other four prompts/Atlas.

36/36 immutable artifacts authenticated.

This cannot be silently waived.

Task15 final PASS remains blocked by the historical Batch006 condition unless governing authority changes.

Do not manufacture PASS.

---

## 30. Other important downstream state

D04 exact repaired candidate:

\`\`\`text
41aa675f3540dd496bfcadc596f729eaeba31734
\`\`\`

Tree:

\`\`\`text
c4d3ffda19d1b8e1ae4f1dfe85e92189afa266d8
\`\`\`

Controller state: D04 VERIFIED.

D05 is PLANNED and waits D02+D03+D04.  
D02 waits C05.

E01 VERIFIED candidate:

\`\`\`text
fe8bb575866522939d93a535ff1dab132bd25c4f
\`\`\`

Tree:

\`\`\`text
63688e31fb063509ad23c64551dee519e2997b14
\`\`\`

E02 is governed by B-Minimal+.  
E03 remains \`DIRTY_BY_CONTRACT_DELTA\`.  
E04 waits E03.  
E05 waits E04.

Verified digest-bound media-source repair:

\`\`\`text
16757ae626787d79a1dd08b92c72e2b44610ecb9
\`\`\`

Tree:

\`\`\`text
629dc98e799cae9d140c59849ddb82da6b0b35fe
\`\`\`

F01 VERIFIED candidate:

\`\`\`text
cf8567cbbba321e79059b5e029e58c326dee9d01
\`\`\`

F02 waits C04 + E05.  
F03 waits F02.

---

## 31. Expected incoming receipts / prompts already issued

This section is specifically for continuity when Yusuf pastes a receipt into the new chat without extra explanation.

Match the \`TASK\` field against this list.

### A. H3-A07-TASK12-IMMUTABLE-CANDIDATE-SHARDS-AND-AGGREGATION

Expected remote branch:

\`\`\`text
execution/h3-a07-task12-verification-20261005
\`\`\`

Current repo observation:

\`\`\`text
52c31176f59ee9b516d2ded0b16a6590b7b207f8
\`\`\`

Expected product candidate:

\`\`\`text
90af719c6c7de590331ebe7e62e924d8580b34c8
\`\`\`

If Yusuf pastes its final receipt, do not be surprised. Reconcile it, then prepare exact-candidate A07 feature verification if appropriate.

---

### B. H3-B05-224-PROCESSOR-BINDING-CLEAN-CERTIFICATION-GEN3

Expected remote branch:

\`\`\`text
codex/h3-b05-224-processor-binding-certification-gen3-20261005
\`\`\`

Current repo observation:

\`\`\`text
e58dc66c70e878f43bda18c3e6ab70b964d28a0d
\`\`\`

If Yusuf pastes its final receipt, independently reconcile the one-process certification and close only the PROCESSOR_BINDING gate if supported.

---

### C. H3-C03-TASK3-TASK4-VERIFIED-DELTA-INTEGRATION

Expected branch:

\`\`\`text
integration/h3-c03-task3-task4-verified-deltas-20261005
\`\`\`

Current repo observation:

\`\`\`text
771794864c8bcbf1f6bbe0b251b6d7d82f07ff81
\`\`\`

Expected product candidate:

\`\`\`text
d9d37c616ba38d30b3981af6123e81c5f881ca58
\`\`\`

If Yusuf pastes the receipt, independently reconcile it, then prepare exact combined-candidate verification if appropriate.

Do not start C03 Task5.

---

### D. H3-E02-C01-C02-B-MINIMAL-PLUS-IMPLEMENTATION-PLAN

Expected branch:

\`\`\`text
planning/h3-e02-c01-c02-b-minimal-plus-20261005
\`\`\`

Current remote observation:

\`\`\`text
NOT OBSERVED
\`\`\`

If Yusuf pastes its receipt later, evaluate it as a planning artifact. Do not implement automatically. The written plan must be presented to Yusuf for explicit approval.

---

### E. H3-B05-MANIFEST-V2-T1-SCHEMA-AND-STRUCTURAL-FREEZE

Expected branch:

\`\`\`text
implementation/h3-b05-manifest-v2-t1-schema-20261005
\`\`\`

Current remote observation:

\`\`\`text
NOT OBSERVED
\`\`\`

If Yusuf pastes the T1 receipt later, independently verify exact F1 candidate/structure. Do not jump to T2 unless the required exact verification gate is satisfied.

---

### F. H3-B05-SOURCE-TRUST-LICENSE-T1-POLICY-CONTRACT

Expected branch:

\`\`\`text
implementation/h3-b05-trust-license-t1-policy-contract-20261005
\`\`\`

Current remote observation:

\`\`\`text
NOT OBSERVED
\`\`\`

If Yusuf pastes the T1 receipt later, independently verify the T1 contract. Only after verified T1 may T2 trust-root and T3 license-disposition be launched in parallel.

---

## 32. Receipt processing rules

Process **all receipts in the user's message** before deciding the new frontier.

### A07 Task12 receipt
Verify:

- candidate \`90af719c...\`;
- tree \`9fc7ed...\`;
- candidate→evidence product/test delta empty;
- shard receipts/digests;
- product/test manifest digest;
- one broad-regression invocation.

Then launch exact A07 candidate feature verification. Do not adopt directly.

### C03 combined integration receipt
Verify:

- candidate \`d9d37c...\`;
- tree \`60061a...\`;
- exact five-path delta;
- Task3 blob equality;
- Task4 blob equality;
- fresh combined review.

Then launch exact combined-candidate verification. Task5 remains blocked.

### B05 Gen3 receipt
Verify:

- exact branch/evidence chain;
- one process invocation;
- one model load;
- two same-process repeats;
- no network;
- no downloads;
- no protected media;
- configured/runtime processor distinction;
- exact model/revision/digests.

If verified, PROCESSOR_BINDING may close. Do not admit 224 yet.

### B-Minimal+ plan receipt
Verify plan branch and content. If architecture has not changed, present the written implementation plan to Yusuf for explicit approval. Do not implement before approval.

### Manifest-v2 T1 receipt
Verify exact F1 candidate. Follow its exact verification gate. Only after verified F1 may T2 begin.

### Trust/license T1 receipt
Verify exact T1 candidate. Only after verified T1 may T2 trust-root and T3 license-disposition run in parallel.

---

## 33. Shared controller writers — likely future tasks

Potential future controller-writing tasks include:

- A07 VERIFIED adoption;
- B-Minimal+ transition cutover;
- C01-vNext adoption;
- C02-vNext adoption;
- later Atlas reconciliation.

Only one may run at a time.

Do not start a controller writer while another controller writer is \`ASSUME_RUNNING\` or awaiting final receipt.

---

## 34. Workspace-verifier baseline failures

Many tasks report generic repository workspace-verifier failures such as:

- current branch is not main;
- reference-pack input unavailable;
- prototype \`.env.local\` absent;
- legacy source-authorization allowlist rejects task-authorized paths.

These are not automatically candidate defects.

Always determine whether the finding is:

\`\`\`text
candidate-specific
\`\`\`

or:

\`\`\`text
baseline/repository/worktree policy noise
\`\`\`

Preserve truthful reports. Never waive genuine candidate-specific failures.

---

## 35. Main / local worktree discipline

Several receipts mention local main being behind origin/main or having unrelated staged changes.

Do not “fix” this destructively.

Do not branch-switch a dirty primary worktree.

Use isolated worktrees.

Use remote GitHub for independent verification.

Canonical main may contain POST_COMPLETION_ONLY commits that are deliberately irrelevant to current execution.

---

## 36. What to do first in the new chat

If this handoff is the starting point of a fresh chat:

1. invoke the relevant Superpowers process skill;
2. re-fetch current \`main\`;
3. re-fetch:
   \`integration/h3-a06-verified-adoption-a07-ready-20261005\`;
4. re-fetch every branch in Section 31;
5. apply POST_COMPLETION_ONLY filtering;
6. if Yusuf immediately provides a new receipt, process that receipt first;
7. independently verify it;
8. update the frontier;
9. give every newly dependency-safe prompt;
10. do not repeat already running/pushed work.

Do not respond with a generic project summary unless Yusuf asks.

Desired behavior:

\`\`\`text
continue orchestration
\`\`\`

---

## 37. Six-cycle refinement record for this handoff

This handoff itself was subjected to six refinement cycles.

### Cycle 1 — Authority / freshness
Canonical main had advanced. Verification showed current main \`aac950c8...\` was specifically a SigLIP2 post-completion documentation merge. The handoff therefore explicitly separates main freshness from current execution authority.

### Cycle 2 — Active-work / duplication
Earlier continuity state still treated C03 integration as branch-not-found. Fresh GitHub verification found:

\`\`\`text
integration/h3-c03-task3-task4-verified-deltas-20261005
=
771794864c8bcbf1f6bbe0b251b6d7d82f07ff81
\`\`\`

The handoff now records it as \`REPO_OBSERVED_INTEGRATION_GREEN\`.

### Cycle 3 — Candidate vs evidence
Rechecked A07 Task12, B05 Gen3, and C03 integration. All three have later evidence commits above their important product/harness candidate. Each section now explicitly separates PRODUCT CANDIDATE from REMOTE EVIDENCE HEAD.

### Cycle 4 — Architecture gates
Re-audited B-Minimal+, G01 E2, B05 manifest-v2, and B05 trust/license. The handoff distinguishes:
- owner-approved architecture;
- owner-approved implementation plans;
- plan prompt issued but awaiting receipt;
- design still awaiting owner approval.

### Cycle 5 — Failure / recovery / safety
Re-audited shared controller serialization, B-Minimal+ recovery snapshot, destructive-Git constraints, workspace-verifier baseline findings, and forward-only correction.

### Cycle 6 — Fresh-session usability
Added:
- prompt-construction methodology;
- expected incoming receipt map;
- receipt-processing rules;
- first-session sequence;
- status vocabulary;
- per-task next action.

Goal: a new ChatGPT can continue without asking Yusuf to reconstruct prior history and without launching duplicate or unauthorized work.

---

## 38. Final operating principle

The goal is not to make the repository look green.

The goal is:

\`\`\`text
verified
attributable
dependency-safe
forward progress
\`\`\`

Prefer:

- exact authority;
- immutable candidates;
- honest state;
- explicit evidence strength;
- safe concurrency;
- fail-closed transitions;
- non-destructive recovery;
- forward-only correction.

When uncertain:

**verify repository state.**

When architecture changes:

**brainstorm.**

When a failure appears:

**systematic-debugging.**

When success is claimed:

**verification-before-completion.**

When independent tasks are ready:

**give Yusuf all safe prompts.**

END OF HANDOFF
