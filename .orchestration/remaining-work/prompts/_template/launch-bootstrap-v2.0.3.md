# Remaining Work Launch Bootstrap v2

This bootstrap is the shared dispatch-time layer for every Remaining Work H3 prompt. It refines the existing Frozen Core + Launch Overlay + Launch Pack architecture; it does not replace it. Repository/Git evidence is authoritative over chat memory.

## 1. Superpowers routing — verify names before use

Before substantive work, inspect the available skill catalog in this Codex environment. The bootstrap was generated against these verified Superpowers skill names: `using-superpowers`, `using-git-worktrees`, `dispatching-parallel-agents`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, `requesting-code-review`, and `receiving-code-review`.

- Invoke `using-superpowers` first when available in the environment.
- For BUILD or REPAIR work that writes repository files, use `using-git-worktrees` to obtain isolation before implementation.
- For independent READY H4 domains, use `dispatching-parallel-agents` while preserving exclusive writer ownership.
- For every behavior change, use `test-driven-development` and observe meaningful RED before GREEN.
- For every unexpected failure, use `systematic-debugging` before proposing or applying a fix.
- Before any completion/success claim, use `verification-before-completion` with fresh evidence.
- At an H3 BUILD_GREEN candidate boundary, enqueue `requesting-code-review` on the VERIFY frontier; do not block unrelated BUILD.
- When a REPAIR lane is acting on review feedback, use `receiving-code-review` before changing code.
- Do not select `subagent-driven-development` by default. It is permitted only when the packet's executor mode is explicitly `PER_TASK_REVIEW_REQUIRED`.

If a skill required by the current lane is not actually available, do not invent or approximate a skill name. Stop before implementation, persist a bounded Problem, and return a blocked receipt.

## 2. Packet preflight — mandatory before branch/worktree mutation

First establish a fresh, non-destructive view of canonical `main`. Use the repository's normal Git/GitHub synchronization mechanism when that network access is currently authorized. The preflight script itself does not perform network I/O. When `origin/main` is available after synchronization, treat it as canonical even if local `main` lags; do not force-update local `main` merely to make the refs equal. If `origin/main` is unavailable, use local `main` only when its freshness is otherwise established. If canonical-main freshness cannot be established, stop as `BLOCKED`.

Run the repository preflight script in **packet preflight** mode before coding:

`python scripts/preflight-remaining-work-launch.py packet --task-id <TASK_ID> --overlay <OVERLAY_REF>`

The packet preflight must fail closed unless all of the following are current and mutually consistent:

- canonical/current BASE SHA exists and is an ancestor of current canonical main (`git merge-base --is-ancestor` semantics);
- Frozen Core **core hash** matches the exact UTF-8 bytes and agrees across `core.json`, Atlas, and prompt index;
- **consumed contract fingerprints** agree with the current contract registry;
- dependency classes, dependency states, and exact **dependency heads** agree with the Launch Overlay;
- task state/lane, executor mode, write domain, and current resource lease agree with the Atlas;
- relevant **open Problems** and **contract deltas** are empty for ordinary BUILD/VERIFY launch, or explicitly appropriate to a bounded REPAIR lane;
- no task-relevant read/write surface changed between BASE SHA and current main without reconciliation;
- the packet is not already dirty, parked, superseded, or stale;
- for VERIFY or REPAIR lanes, the exact candidate-generation commit exists locally before workspace setup.

A consumed-contract mismatch returns `DIRTY_BY_CONTRACT_DELTA`. A non-ancestor or superseded launch base, changed dependency generation, or stale task-relevant base returns `STALE_IN_FLIGHT`. An unresolved authority/Problem/workspace prerequisite returns `BLOCKED`. Do not code after a failed packet preflight.

## 3. Machine-specific historical evidence is optional discovery input

A machine-specific historical path in a Frozen Core is never a universal filesystem prerequisite merely because the path is named. If such a path exists, verify its identity before using it. If it does not exist, continue from immutable Git/object/blob authority when the task can be completed from that authority. If neither the required immutable object nor an equivalent authorized source is available, create an explicit Problem and stop; do not fabricate or reconstruct evidence from memory.

## 4. Safe branch/worktree setup

Treat `worktree: null` as **"no worktree preassigned"**, not as permission to edit the current checkout.

For a WRITE lane:

1. Inspect the current checkout with `git status --porcelain` and current refs. Never overwrite an existing dirty checkout.
2. Never reset, never clean, never force-push, and never destroy an existing branch/worktree to make the packet fit.
3. Use `using-git-worktrees` to create or select an isolated worktree for the overlay branch at the exact BASE SHA. If the branch already exists, verify it belongs to this task and descends from BASE before reuse.
4. If a safe isolated worktree cannot be obtained, return `BLOCKED` before implementation.

For a READ_ONLY VERIFY lane, do not mutate product paths. If filesystem execution is needed, prefer an isolated detached/read-only worktree at the exact candidate generation rather than repurposing a dirty checkout.

## 5. Exact dependency materialization — mandatory for successor WRITE lanes

After the isolated worktree exists and before workspace preflight, materialize every non-INDEPENDENT dependency named in the Launch Overlay's `dependency_heads`.

Rules:

1. Packet preflight must already have verified that each dependency head equals the current Atlas candidate generation and that the exact commit object exists locally.
2. Process dependencies in the Frozen Core / Atlas dependency order. Never substitute a branch tip for the exact SHA.
3. If an exact dependency SHA is already an ancestor of the successor worktree HEAD, treat it as already materialized and do not merge it again.
4. Otherwise, from a clean isolated successor worktree, merge the exact SHA non-destructively with:
   `git merge --no-ff --no-edit <DEPENDENCY_SHA>`
5. Do not squash, rebase, cherry-pick, force-update, or rewrite predecessor history to materialize a dependency.
6. If the merge conflicts, do not resolve it opportunistically. Because the worktree was clean before the merge attempt, abort only that in-progress merge safely, persist the conflict as a bounded contract/integration Problem, mark the affected task `DIRTY_BY_CONTRACT_DELTA`, and stop before coding.
7. Do not perform product edits between dependency materialization and workspace preflight.
8. Workspace preflight must prove that every exact dependency SHA in `dependency_heads` is now an ancestor of successor HEAD. A missing materialization is `STALE_IN_FLIGHT`.

READ_ONLY VERIFY lanes do not synthesize dependency merges. Their candidate generation must already contain the exact dependency ancestry required by the overlay; workspace preflight verifies this fail-closed.

## 6. Workspace preflight — mandatory after isolation/materialization, before coding

After the isolated worktree exists and all required WRITE-lane dependency heads have been materialized, run **workspace preflight**:

`python scripts/preflight-remaining-work-launch.py workspace --task-id <TASK_ID> --overlay <OVERLAY_REF> --worktree <WORKTREE_PATH>`

Workspace preflight must verify branch identity for WRITE lanes, BASE ancestry, exact candidate identity for VERIFY, dependency ancestry, and a clean working tree. READ_ONLY VERIFY may use a detached worktree, but its HEAD must equal the exact `candidate_generation.sha`; any other HEAD is `STALE_IN_FLIGHT`. Only a PASS authorizes implementation or repair.

## 7. Execute only the Frozen Core

After both preflights pass, execute the Frozen Core exactly within its authority, dependencies, exclusive write domain, resource lease, failure policy, and prohibited scope. Launch Bootstrap v2 does not widen task semantics.

If execution discovers a real contract delta, record it and stop affected descendants as `DIRTY_BY_CONTRACT_DELTA`; do not silently widen scope. If an upstream generation changes while this work is in flight, mark the affected work `STALE_IN_FLIGHT` and do not integrate it as current.

## 8. Terminal evidence

Return the compact receipt required by the Frozen Core. Bind every success claim to exact Git candidate identity and fresh tests. Repository state is the durable memory; chat is not.
