# Controller Isolation and Offline Toolchain Design

**Status:** DRAFT / planning-only. This refines the multi-controller pilot architecture; it does not create clones, environments, controller branches, or new authorization.

## 1. Controller isolation choice

For the first multi-controller pilot, use **separate local clones per Codex controller**, not multiple controller roots as worktrees of the canonical repo.

Rationale:

- controller clones get independent `.git` administrative state;
- child worktree lifecycle in one controller cannot remove/corrupt another controller's worktree registry;
- branch/ref lock contention is reduced;
- controller failure can be discarded/rebuilt from remote milestone branches and Git receipts;
- the Portfolio Integrator's canonical checkout remains small and stable.

Avoid `git clone --shared`, alternates, or object-pool optimizations in the first pilot. They reduce storage but complicate recovery and weaken the isolation experiment.

## 2. Directory model

Illustrative only; exact parent directory is selected at activation time:

```text
/Users/yusuf/Repos/video-intelligence-pipeline/          # canonical / portfolio
/Users/yusuf/Repos/video-intelligence-controller-g0/    # controller clone A
/Users/yusuf/Repos/video-intelligence-controller-g3/    # controller clone B
```

Each controller may then create its own local child worktrees under an ignored directory in that clone.

## 3. Branch policy

Controller branch namespace:

```text
controller/<scope>/<run_id>
```

Examples:

```text
controller/g0/run-20260913-g0-residual
controller/g3/run-20260913-g3-prep
controller/shared/run-20260913-time-contract
```

Rules:

- branch starts from the exact frozen/accepted canonical SHA specified by Portfolio Integrator;
- controller never pushes to `main`;
- child lane branches are local-only unless an explicit recovery emergency requires otherwise;
- controller milestone branch may be pushed to origin;
- once a milestone SHA is published in a receipt, do not force-move history behind it;
- later progress appends commits or starts a new controller branch.

## 4. Controller clone bootstrap

Before a controller starts substantive work:

1. clone/fetch repository normally;
2. verify remote URL and exact expected base SHA/tag;
3. create controller branch from that exact SHA;
4. record clean `git status` and pre-existing clone-local state;
5. verify required tracked authority files exist;
6. establish controller run ledger;
7. establish exact offline toolchain/environment for that controller;
8. run baseline tests for the controller's authorized scope;
9. only then spawn child lanes.

A baseline failure is not silently accepted. Use systematic debugging or stop with a named environment/blocker state.

## 5. Gate-0 exact offline toolchain

Issue #11 established exact Python 3.11.9 and `requirements/gate0.lock`/pytest 8.3.3 environment under a temporary network authorization. Multi-controller work must not repeat network bootstrap unless separately authorized.

Create a **toolchain manifest** outside controller repos, for example:

```text
controller-toolchains/gate0/toolchain-manifest.json
controller-toolchains/gate0/wheels/
```

Manifest fields:

```json
{
  "toolchain_id": "gate0-python3119-lock-<digest>",
  "python_executable_path": "<absolute path to verified Python 3.11.9>",
  "python_version": "3.11.9",
  "python_executable_sha256": "<digest>",
  "requirements_lock_sha256": "<digest>",
  "wheelhouse_path": "<absolute local path>",
  "wheels": [
    {"filename": "...", "sha256": "..."}
  ],
  "network_required": false,
  "provenance_receipt": "<Issue #11 ledger path>"
}
```

The manifest itself must contain no credentials or mutable download endpoints needed at runtime.

## 6. Per-controller Gate-0 environment bootstrap

In each controller clone:

```text
1. verify toolchain manifest and file digests;
2. verify Python executable reports 3.11.9;
3. create fresh `.venv-gate0/`;
4. install with `--no-index --find-links <verified wheelhouse> -r requirements/gate0.lock`;
5. verify pytest 8.3.3 and exact lock conformance;
6. run `pip check`;
7. record receipt in controller ledger;
8. keep network disabled.
```

Do not copy or relocate an existing venv as the default because virtual environments may embed absolute paths.

## 7. Later-gate toolchains

Gate 1–3 may eventually need dependencies not present in the Gate-0 lock. Their preparatory task definitions must state whether they require only standard-library/current approved dependencies or a new lock/toolchain.

A new dependency/toolchain is a separate authorization/planning event. Controllers may not install packages simply to avoid an idle slot.

## 8. Heavy-test coordination

Parallel focused tests are desirable. Parallel full suites may contend for CPU/RAM/disk.

Classify verification commands in task records:

```text
FOCUSED      — expected lightweight; controller-local
REGRESSION   — medium; controller-local unless contention observed
HEAVY_FULL   — full-suite/certification; globally lease-limited during pilot
```

Initial pilot heavy-test lease budget:

```text
max_concurrent_heavy_full = 1
```

Raise to 2 only if measurements show enough host headroom and lower wall-clock time. This is a pilot control, not a permanent architecture rule.

The lease can initially be coordinated through the portfolio/controller ledgers; do not build a scheduler service unless manual coordination becomes a measured bottleneck.

## 9. Project skill availability

Independent clones cannot rely on untracked `.agents/` content being present.

Pilot requirement:

- core operation must be possible with tracked repository docs + installed Superpowers;
- a project-specific local skill is optional until its distribution/versioning decision is made;
- if a skill becomes mandatory, each controller records its exact skill version/digest and source path in the run ledger.

## 10. Controller recovery

A controller is recoverable from:

- remote controller branch milestone SHA(s);
- controller run ledger and lane memos committed/pushed on the controller branch;
- governing task files/specs on Git;
- shared-contract epoch registry;
- local toolchain manifest/digests;
- current Portfolio Integrator disposition ledger.

A resumed controller never asks old children to restate completed work if durable receipts already exist.

## 11. Cleanup

Do not delete controller clones immediately after milestone acceptance. Preserve through pilot postmortem and final verification.

Cleanup only after:

- all milestones have explicit accepted/rejected/parked disposition;
- required durable evidence exists on remote branches/canonical main;
- backup/freeze remains verified;
- no open review/rollback requires the controller clone.

Never use `git clean`, hard reset, force-push, reflog expiry, or branch deletion as routine cleanup while unresolved controller evidence exists.
