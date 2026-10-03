# TASK PACKET — Local Workspace Consolidation Audit

**Packet ID:** `VIP-WORKSPACE-CONSOLIDATION-AUDIT-20260920`  
**Executor:** Codex main orchestrator  
**Mode:** diagnostic / read-mostly; one durable report write only  
**Owner intent:** converge from five local project folders to one future active execution root without losing any Gate branch work.  
**Process authority:** `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`

---

## 1. Objective

Inspect the owner's actual local Video Intelligence Pipeline Git/worktree topology and current remote branch state, then answer:

1. Which local folder should be the **single active project root** for future Codex/DeepSeek execution?
2. Are the Gate-0/1/2/3 folders still needed as active worktrees?
3. Which Gate folders can be marked `ARCHIVE_CANDIDATE`, which must remain `READ_ONLY_REFERENCE`, and which contain unique/unintegrated work that must be preserved until reused?
4. What exact non-destructive transition sequence should move the project to one active root?
5. After consolidation, how should Codex and DeepSeek consume the same GitHub task packets without depending on Gate-specific local folders?

This task does **not** perform the consolidation itself.

---

## 2. Expected remote state at packet creation

Repository:

`Centaurioun/video-intelligence-pipeline`

Expected canonical main:

`e551bec3b8ec3444e09a2a36f6ad1b5f6b5a9a9b`

Expected transition/controller lineage before this packet:
- throughput-first brainstorming commit: `b7cbcd52b3c992b8f693342133d993aa0abd5ea8`
- throughput-first protocol commit: `bdf1903485f5366ebc05fd3bfcd8a5d9d5d84c3a`
- AGENTS activation commit: `09e069905bc57756675ad0c131136a4dfa0b5cce`

The launcher supplies the exact immutable packet commit. Verify it before work.

---

## 3. Likely local folders — verify, do not assume

Historical paths include:

- `/Users/yusuf/Repos/video-intelligence-pipeline`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate1`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
- `/Users/yusuf/Repos/video-intelligence-pipeline-gate3`

Use:

`git worktree list --porcelain`

and filesystem/Git evidence to discover the actual current topology.

Do not create a conclusion from these historical path strings alone.

---

## 4. Superpowers routing

Use installed Superpowers skills directly.

### At task start
Use:
- `systematic-debugging` to diagnose the current workspace/branch fragmentation before proposing changes.
- `dispatching-parallel-agents` to split independent evidence collection.
- `brainstorming` when synthesizing the future one-root operating design.
- `verification-before-completion` before the terminal report.

Do **not** use `subagent-driven-development`; this is not product implementation.

---

## 5. Codex orchestration contract

### Main agent
- effective model/reasoning: **GPT-5.6 Luna / Medium**
- role: orchestrator / integrator / adjudicator / verifier only.

After bootstrap and base verification, substantive inspection/analysis MUST be delegated.

### Children
- every child: **GPT-5.6 Luna / Medium**
- clean context / no inherited full transcript where supported;
- no nested delegation;
- detailed findings persist to compact scratch/report artifacts, not giant chat handoffs;
- return only compact status + evidence pointers + blockers.

Reject child evidence if effective model/reasoning is not verified.

---

## 6. Safe synchronization

Start in the primary local repository folder if it exists.

Follow `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`.

Permitted:
- inspect status/branches/worktrees;
- `git fetch --prune origin`;
- fast-forward local `main` only if clean and safely behind-only;
- inspect remote/local refs and ancestry.

Forbidden:
- hard reset;
- `git clean`;
- force push;
- rebase;
- silent merge;
- auto-stash;
- branch/worktree deletion;
- worktree removal;
- folder rename/move;
- destructive cleanup.

If primary main is dirty/diverged, preserve it and report the blocker.

---

## 7. Required parallel lanes

Dispatch these independent lanes after synchronization/base recording.

### Lane A — Local topology / dirty-state inventory

Inspect every actual project worktree/folder.

For each record:
- absolute path;
- Git common dir;
- branch or detached state;
- HEAD;
- upstream;
- clean/dirty/untracked state;
- whether it is registered as a Git worktree;
- whether any local-only commits exist;
- whether any uncommitted work would be endangered by retirement.

### Lane B — Remote durability / ancestry

Inspect:
- `main`;
- Gate-0 controller;
- Gate-1 controller;
- Gate-2 controller;
- Gate-3 controller;
- Gate-3 functional prototype;
- persistent local semantic index branch;
- other directly relevant integration/experiment refs discovered from current handoffs.

For each material branch record:
- remote SHA;
- merge-base with main;
- ahead/behind;
- unique commits;
- whether its important code is present on main;
- remote durability.

Do not infer "safe to delete" merely because a remote branch exists.

### Lane C — Functional asset map

Determine which unique executable assets relevant to the target end-to-end workflow live on:
- main / Gate 0;
- Gate 1;
- Gate 2;
- Gate 3 functional branch;
- persistent semantic-index branch.

Focus on code/tests/interfaces, not governance history.

Produce a concise reuse map:
`asset -> source branch -> needed for vertical slice? -> integration approach`.

### Lane D — One-root transition design

Using A–C evidence, design the minimum-risk transition to one active root.

For each historical Gate folder assign exactly one proposed lifecycle:

- `ACTIVE_ROOT`
- `READ_ONLY_REFERENCE_UNTIL_INTEGRATED`
- `ARCHIVE_CANDIDATE_AFTER_INTEGRATION`
- `BLOCKED_DIRTY_OR_UNDURABLE`

Do not physically archive/remove anything.

Explicitly answer whether the future active root should be the primary
`video-intelligence-pipeline` checkout and, if not, why not.

---

## 8. Decision principles

Prefer one active root if evidence permits.

Do not continue Gate-by-Gate merely because historical worktrees exist.

Do not throw away Gate branches merely because the project is switching to integrated development.

The future active root should support:

`inventory -> semantic retrieval -> temporal refinement -> human decision -> edit plan -> render -> QC`

without requiring the owner to remember which Gate folder to open.

Gate-specific branches may remain as remote/read-only source lineages while useful code is integrated.

Canonical-main mutation is **not** authorized by this audit.

---

## 9. Throughput-first process check

Verify that the active repository evidence contains the owner-approved:

`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`

and the corresponding AGENTS amendment.

The report must explicitly state:

- routine certification default is now OFF under that approved development mode;
- no new certification/review campaign is recommended for workspace consolidation;
- future progress should be measured by integrated executable workflow readiness.

If current repository evidence conflicts, report the conflict rather than silently choosing.

---

## 10. Output

Write exactly one durable report:

`docs/agent-runs/run-20260920-codex-workspace-consolidation/report.md`

Write it on:

`controller/gate0/portfolio-v1`

as a direct descendant of the immutable packet commit, using the existing Gate-0 worktree **only if** that worktree is clean, on the expected branch, and can be safely fast-forwarded to the packet commit.

This report commit is an administrative transition artifact, not continued Gate-0 product execution.

Do not modify any other repository path.

Push the report commit to:

`origin/controller/gate0/portfolio-v1`

with a normal non-force push.

If that write path is unsafe, do not improvise. Return `REPORT_WRITE_BLOCKED` with the exact reason and preserve all local state.

---

## 11. Report content

The report should be concise but sufficient for the next ChatGPT instance.

Required sections:

1. `EXECUTIVE_DECISION`
2. `PRIMARY_ACTIVE_ROOT_RECOMMENDATION`
3. `LOCAL_WORKTREE_TABLE`
4. `REMOTE_BRANCH_DURABILITY_TABLE`
5. `UNIQUE_FUNCTIONAL_ASSET_MAP`
6. `GATE_FOLDER_LIFECYCLE_RECOMMENDATIONS`
7. `ONE_ROOT_TRANSITION_SEQUENCE`
8. `WHAT_MUST_BE_INTEGRATED_BEFORE_RETIREMENT`
9. `CODEX_AND_DEEPSEEK_SHARED_PACKET_MODEL`
10. `BLOCKERS_OR_UNCERTAINTIES`
11. `NEXT_PRODUCT_GOAL_RECOMMENDATION`

Preserve positive and negative findings.

---

## 12. Hard stops

Stop instead of modifying state if any action would require:
- destructive Git;
- deleting/removing a worktree;
- moving/renaming a project folder;
- merging/rebasing Gate branches;
- canonical-main write;
- protected media;
- provider/cloud/network activity beyond Git origin synchronization;
- model download;
- dependency installation;
- product build/sign/live probe;
- Gate promotion.

---

## 13. Terminal envelope

Return to the user only a compact envelope:

```
WORKSPACE_AUDIT_DISPOSITION=<COMPLETE|BLOCKED>
PRIMARY_ACTIVE_ROOT=<path or NOT_DECIDED>
GATE0=<lifecycle>
GATE1=<lifecycle>
GATE2=<lifecycle>
GATE3=<lifecycle>
REPORT_BRANCH=controller/gate0/portfolio-v1
REPORT_COMMIT=<sha or NONE>
REPORT_PATH=docs/agent-runs/run-20260920-codex-workspace-consolidation/report.md
TOP_BLOCKERS=<none or concise list>
NEXT_PRODUCT_GOAL=<one sentence>
```

Do not paste the full report into chat.

