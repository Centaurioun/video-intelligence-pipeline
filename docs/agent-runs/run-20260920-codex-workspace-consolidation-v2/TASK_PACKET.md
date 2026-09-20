# TASK PACKET — Workspace Consolidation Audit v2

**Packet ID:** `VIP-WORKSPACE-CONSOLIDATION-AUDIT-V2-20260920`  
**Executor:** fresh Codex main orchestrator  
**Mode:** diagnostic only; no product implementation  
**Process authority:** `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`  
**Report branch:** `transition/workspace-consolidation-v2`

---

## 1. Why v2 exists

The first audit returned:

```
WORKSPACE_AUDIT_DISPOSITION=BLOCKED
PRIMARY_ACTIVE_ROOT=/Users/yusuf/Repos/video-intelligence-pipeline
GATE0=BLOCKED_DIRTY_OR_UNDURABLE
GATE1=ARCHIVE_CANDIDATE_AFTER_INTEGRATION
GATE2=ARCHIVE_CANDIDATE_AFTER_INTEGRATION
GATE3=READ_ONLY_REFERENCE_UNTIL_INTEGRATED
REPORT_COMMIT=NONE
```

Root cause of the audit failure:

The v1 packet coupled **durable report writing** to the existing Gate-0 worktree. Gate-0 was dirty and behind, so an otherwise read-only workspace audit could not complete.

v2 removes that coupling.

The Gate-specific folders are now inspection targets only.

A dirty Gate worktree may affect its lifecycle classification, but MUST NOT block the overall audit.

---

## 2. Objective

Determine, from actual local Git/worktree and remote evidence:

1. Which one local folder should become the **single active root** for future project development?
2. What exact lifecycle should apply to the existing Gate-0/1/2/3 folders?
3. Which executable assets still exist only on Gate/experiment branches and must be integrated before any historical folder can be retired?
4. Which folders contain dirty/local-only/undurable state?
5. What non-destructive transition sequence will leave the owner with one normal project root usable by either Codex or DeepSeek?
6. After transition, can both executors use the same GitHub task packets without Gate-folder-specific prompts?

Do not begin product implementation.

---

## 3. Expected remote state

Repository:

`Centaurioun/video-intelligence-pipeline`

Expected canonical main at packet design time:

`e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`

This audit packet is on:

`transition/workspace-consolidation-v2`

Its launcher supplies the exact immutable packet commit.

Verify that exact commit before substantive work.

Do not assume current branch heads beyond what fresh fetch proves.

---

## 4. Primary local inspection root

Start from:

`/Users/yusuf/Repos/video-intelligence-pipeline`

This is the **inspection/orchestration root**, not yet an adjudicated future active root.

Historical folders likely include:

- `/Users/yusuf/Repos/video-intelligence-pipeline`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate1`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`

Discover reality with:

`git worktree list --porcelain`

and filesystem/Git evidence.

Do not assume all historical paths still exist or are registered worktrees.

---

## 5. Superpowers routing

Use the installed Superpowers plugin directly.

At task start use:

- `systematic-debugging` — diagnose why the workspace split exists and why v1 blocked;
- `dispatching-parallel-agents` — independent evidence collection;
- `brainstorming` — synthesize the one-root transition design;
- `verification-before-completion` — verify the final classification/report.

Do NOT use:
- `subagent-driven-development`;
- `test-driven-development`;
- `writing-plans`.

This is diagnosis/design only.

---

## 6. Main/child operating model

### Main Codex

- effective model/reasoning: **GPT-5.6 Luna / Medium**;
- role: orchestrator, adjudicator, integrator, verifier;
- after bootstrap, do not perform substantive lane analysis yourself if it can be delegated.

### Children

Every child:
- GPT-5.6 Luna / Medium;
- clean context (`fork_turns: "none"` where supported);
- no nested delegation;
- receives only its lane-specific evidence scope;
- detailed scratch findings go to local file-backed scratch;
- main receives only compact terminal pointer handoffs.

Suggested scratch root:

`/tmp/vip-workspace-audit-v2/<lane-id>/`

Scratch is not a durable project artifact.

### Terminal child lifecycle

When a child finishes:
- verify its compact handoff;
- remove it from active scheduling;
- if `close_agent` exists, close it immediately;
- otherwise mark `TERMINAL_INACTIVE` and never reuse it.

Do not keep completed agents active merely because the UI lists them.

---

## 7. Durable-report worktree

The audit report must NOT depend on any of the five historical project folders being writable.

After `git fetch --prune origin`, create a temporary administrative worktree **solely for this audit report** from:

`origin/transition/workspace-consolidation-v2`

Suggested path:

`/tmp/video-intelligence-pipeline-workspace-audit-v2`

Suggested branch:

`transition/workspace-consolidation-v2-local`

Requirements:

- the temporary worktree starts exactly from the immutable packet commit;
- it writes only the report path specified below;
- normal non-force push goes to `origin/transition/workspace-consolidation-v2`;
- it is not a product execution root.

After a verified successful push, this task is explicitly authorized to remove **only the temporary worktree it created in /tmp** and delete **only its temporary local branch**.

This authorization does NOT extend to any pre-existing project/Gate worktree or branch.

If the temporary report worktree cannot be created safely, the audit may continue read-only, but the terminal disposition becomes `REPORT_PERSISTENCE_BLOCKED`.

---

## 8. Required parallel lanes

Dispatch all four after recording fresh fetch/worktree evidence.

### Lane A — local topology and dirty-state inventory

For every actual project worktree/folder record:

- absolute path;
- common Git dir;
- registered worktree yes/no;
- branch/detached state;
- HEAD;
- upstream;
- ahead/behind;
- tracked modifications;
- untracked files;
- local-only commits;
- stale lock/worktree metadata if any;
- whether retirement today would lose anything.

Do not modify any inspected worktree.

Compact handoff only.

### Lane B — remote durability and ancestry

Inspect the fresh remote refs relevant to:

- main;
- Gate-0 controller;
- Gate-1 controller;
- Gate-2 controller;
- Gate-3 controller;
- Gate-3 functional prototype;
- persistent-local-semantic-index branch;
- any directly relevant branches discovered from current repository handoffs.

For each:
- remote SHA;
- ancestry/merge-base with main;
- ahead/behind where meaningful;
- whether unique commits exist;
- whether executable code is already present on main;
- whether remote durability is adequate.

Compact handoff only.

### Lane C — executable asset map

Focus on **code/tests/interfaces**, not governance history.

Map important executable assets relevant to:

`inventory -> semantic retrieval -> temporal refinement -> human decision -> edit plan -> render -> QC`

For each asset record:

`asset -> branch/ref -> code paths -> needed for integrated vertical slice? -> likely reuse/integration action`

At minimum inspect:
- Gate-0 runtime;
- Gate-1 implementation;
- Gate-2 implementation;
- Gate-3 functional implementation;
- persistent local semantic index.

Compact handoff only.

### Lane D — local-folder lifecycle analysis

Using direct local evidence, classify each of the five historical folders into exactly one:

- `ACTIVE_ROOT`
- `READ_ONLY_REFERENCE_UNTIL_INTEGRATED`
- `ARCHIVE_CANDIDATE_AFTER_INTEGRATION`
- `BLOCKED_DIRTY_OR_UNDURABLE`

This lane does not decide alone; main adjudicates against A–C.

Explicitly test the hypothesis:

> `/Users/yusuf/Repos/video-intelligence-pipeline` should become the sole future active root.

Return evidence for and against it.

---

## 9. Main adjudication

After all four compact handoffs:

1. read detailed scratch reports only where lane conclusions conflict or evidence is insufficient;
2. independently verify decisive Git claims;
3. determine the single active-root recommendation;
4. define what must be integrated before each Gate folder can be retired;
5. distinguish:
   - folder lifecycle;
   - branch/history preservation;
   - code integration.

A folder may become an archive candidate while its remote branch remains permanently preserved.

Do not equate "we no longer work from this folder" with "delete its branch/history."

---

## 10. Decision preference

Prefer one active root if evidence supports it.

Expected target, but NOT predetermined:

`/Users/yusuf/Repos/video-intelligence-pipeline`

A different answer requires concrete evidence.

Future Codex and DeepSeek should both operate from the same active root and consume the same immutable GitHub task packets.

Do not preserve Gate-specific active worktrees merely because they existed historically.

Do preserve unique executable work until explicitly integrated.

---

## 11. Throughput-first constraints

Verify the active repository evidence for:

`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`

and its AGENTS activation.

The final report must recognize:

- routine certification/recertification default = OFF;
- this audit does not trigger a certification wave;
- the next phase after workspace consolidation should be integrated executable product progress;
- documentation volume is not a progress metric.

---

## 12. No destructive consolidation in this Goal

Do NOT:

- delete any historical project folder;
- remove any historical Gate worktree;
- delete any existing local or remote Gate branch;
- merge or rebase Gate branches;
- reset/clean/stash inspected worktrees;
- write canonical main;
- integrate product code;
- run build/sign/live probe;
- touch protected/archive media;
- call providers/cloud services;
- download models/dependencies;
- promote any Gate.

Only the temporary audit-report worktree created by this task may be removed after successful report push.

---

## 13. Durable output

Write exactly one durable report:

`docs/agent-runs/run-20260920-codex-workspace-consolidation-v2/report.md`

on remote branch:

`transition/workspace-consolidation-v2`

Do not create per-lane GitHub memos.

Child details remain local scratch; the single final report is the durable synthesis.

Required report sections:

1. `EXECUTIVE_DECISION`
2. `PRIMARY_ACTIVE_ROOT`
3. `LOCAL_FOLDER_AND_WORKTREE_TABLE`
4. `REMOTE_BRANCH_DURABILITY_TABLE`
5. `UNIQUE_EXECUTABLE_ASSET_MAP`
6. `FOLDER_LIFECYCLE_DECISIONS`
7. `WHAT_MUST_BE_INTEGRATED_BEFORE_RETIREMENT`
8. `ONE_ROOT_TRANSITION_SEQUENCE`
9. `CODEX_DEEPSEEK_SHARED_EXECUTION_MODEL`
10. `RISKS_AND_NEGATIVE_FINDINGS`
11. `NEXT_PROJECT_PLANNING_INPUTS`

Keep it concise. Preserve material positive and negative findings.

---

## 14. Completion conditions

Audit is `COMPLETE` only if:

- all actual local project folders/worktrees are accounted for;
- dirty/local-only state is known;
- important remote branches are durability-checked;
- unique executable assets are mapped;
- one active-root recommendation is justified;
- every Gate folder has a lifecycle decision;
- no destructive consolidation occurred;
- final report is committed/pushed to the transition branch;
- report commit is freshly verified.

A dirty Gate worktree is **not by itself an audit blocker**.

---

## 15. Terminal envelope

Return only:

```
WORKSPACE_AUDIT_V2_DISPOSITION=<COMPLETE|REPORT_PERSISTENCE_BLOCKED|BLOCKED>
PRIMARY_ACTIVE_ROOT=<path or NOT_DECIDED>
GATE0=<lifecycle>
GATE1=<lifecycle>
GATE2=<lifecycle>
GATE3=<lifecycle>
REPORT_BRANCH=transition/workspace-consolidation-v2
REPORT_COMMIT=<sha or NONE>
REPORT_PATH=docs/agent-runs/run-20260920-codex-workspace-consolidation-v2/report.md
MUST_INTEGRATE_BEFORE_RETIREMENT=<compact list>
LOCAL_STATE_BLOCKERS=<none or compact list>
NEXT_STEP=<one sentence>
```

Do not paste the full report into chat.
