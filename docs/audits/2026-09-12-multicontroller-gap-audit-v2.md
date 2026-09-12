# Multi-Controller Gap Audit v2 — Isolation, Toolchains, Git Contention, and Shared Contracts

**Status:** planning-only second-pass audit. This intentionally looks for flaws in the current preferred multi-controller design before any controller prompt is issued.

## Executive result

The preferred topology remains viable, but four previously under-specified risks are load-bearing:

1. multiple controller worktrees sharing one `.git` administrative area can contend on refs/worktree metadata;
2. the exact ignored test environment (`.venv-gate0/`) does not automatically appear in new worktrees/clones;
3. an untracked local project skill (`.agents/...`) cannot be assumed available in independent controller clones;
4. “one controller per gate” is sometimes the wrong partition if gates need to write the same shared contract surface.

The design should therefore prefer **controller-level clone isolation**, an explicit offline toolchain bootstrap contract, tracked/shared process authority that does not depend on untracked skill state, and controller assignment by write-coupling rather than gate label alone.

---

## Gap 1 — controller worktrees may still share Git administrative contention

### Problem

Separate worktrees isolate working trees but share the parent repository's object database, refs, worktree registry, and lock files. Two independent Codex controllers can both create/remove child worktrees, branches, and refs at the same time. Git handles many concurrent reads well, but our orchestration would be creating exactly the class of administrative operations where lock contention or accidental cleanup scope can matter.

### Refinement

For the first multi-controller pilot, prefer **separate local controller clones** created from the exact freeze SHA/tag:

```text
canonical repo / portfolio integrator
controller clone A
controller clone B
(optional later C/D)
```

Each clone owns its own `.git` administration and may create child worktrees locally without touching another controller's worktree registry.

Controller milestone branches are pushed explicitly to remote controller namespaces for portfolio intake. Child lane branches remain local to the controller clone.

### Trade-off

More disk/object duplication and setup time, but much stronger failure containment. Use ordinary clones for the pilot; optimize storage only if measured disk cost becomes meaningful. Avoid clever `--shared`/alternates schemes in the first experiment because they weaken independence and complicate backup/recovery.

---

## Gap 2 — exact test environments are local/ignored and not automatically replicated

### Problem

Gate-0's exact environment exists locally at `.venv-gate0/` and its bootstrap/wheel artifacts are local/ignored. A new controller clone will not receive them from Git. Reusing a venv by copying it can also be unsafe because Python virtual environments may embed absolute paths/shebangs.

### Refinement

Before the pilot, create a **local offline toolchain manifest** outside controller clones:

```text
toolchain_id
python_executable_path
python_version
python_executable_digest
wheelhouse_path
wheel_sha256s
requirements_lock_digest
bootstrap_provenance
```

For each Gate-0 controller clone:

1. create a fresh repo-local `.venv-gate0` using the exact existing Python 3.11.9 executable;
2. install only from the verified local wheelhouse with `--no-index --find-links` and exact lockfile;
3. verify Python/pytest/package versions and `pip check`;
4. record the clone-specific environment receipt;
5. keep network disabled.

Do not relocate/copy the old venv as the default method.

Later-gate environments may need different dependencies and therefore separate authorization/lock plans; do not silently reuse or mutate the Gate-0 environment.

---

## Gap 3 — untracked project skills do not travel to controller clones

### Problem

The local `.agents/` directory has intentionally remained untracked. A controller clone from GitHub will not contain that state. A Goal that requires `$video-intel-orchestrator` could therefore behave differently by clone or fail entirely.

### Refinement

Before making any local project skill mandatory for multi-controller execution:

1. inspect the live skill after current work ends;
2. evaluate and pressure-test it;
3. decide whether it should remain machine-local, be promoted to a reviewed tracked repo skill, or be replaced by tracked project instructions/scripts;
4. record the decision and exact digest/version available to each controller.

The first pilot should be able to run from **tracked authority + installed Superpowers** even if the project-specific local skill is absent. This keeps the pilot reproducible.

---

## Gap 4 — gate labels do not guarantee disjoint write ownership

### Problem

A “Gate-1 controller” and “Gate-3 controller” can still want to touch shared identity/time/policy/evidence interfaces. Gate-oriented partitioning is conceptually clear but not sufficient to guarantee low integration conflict.

### Refinement

Controller selection is a **graph partitioning problem**:

- nodes = ready task records;
- edges = shared write paths / shared-contract change requirements / strong data dependencies;
- controller assignment should minimize cross-controller write edges.

Default naming may remain gate-oriented when ownership is naturally separated, but the Portfolio Integrator may instead create:

- `controller/shared-contracts/...`
- `controller/gate3-editing/...`
- `controller/gate1-benchmark/...`

or another domain split that reduces coupling.

A shared-contract task is never duplicated in two controllers.

---

## Gap 5 — full test suites can become a host-resource barrier

### Problem

Even with independent code, four controllers running CPU/disk-heavy full suites simultaneously can make every suite slower and erase wall-clock gains.

### Refinement

Distinguish test classes:

- **focused tests:** controller-local, may run freely;
- **medium regression slices:** may run concurrently subject to observed host load;
- **heavy/full-suite certification:** use a small global semaphore (initially 1–2 concurrent heavy runs) controlled operationally by the Portfolio Integrator/pilot ledger.

Do not build a daemon for the first pilot. A documented lease/slot convention is enough; automate only if manual coordination becomes the bottleneck.

---

## Gap 6 — remote controller branches need explicit policy

### Problem

Existing subagent protocol says per-agent branches remain local by default. Controller branches are different: the Portfolio Integrator may run in a separate clone/session and needs durable access to exact milestone SHAs.

### Refinement

Create a separate rule:

- child/lane branches remain local to controller clone;
- **controller milestone branches are permitted and expected to be pushed** under `controller/<scope>/<run_id>`;
- only milestone commits with receipts are portfolio candidates;
- controllers never push to `main`;
- force-push is prohibited after a milestone SHA has been published; later work appends new commits or uses a new controller run branch.

This is a controlled exception to the normal no-remote-agent-branch default.

---

## Gap 7 — Portfolio Integrator could become a hidden third implementation controller

### Problem

When integration is difficult, the integrator may be tempted to “just fix” controller patches on main, bypassing task ownership/review and polluting its coordination context.

### Refinement

Portfolio Integrator owns only:

- integration adapters required purely to reconcile accepted milestones when pre-authorized;
- registry/receipt updates;
- verification and conflict rulings.

A substantive product-code fix becomes a new task routed back to an appropriate controller or dedicated remediation controller. Main is not a scratchpad.

---

## Gap 8 — branch success must not equal task/gate success

### Problem

A controller can have green local tests while still being stale against newer shared contracts or unauthorized for the next maturity step.

### Refinement

Separate statuses:

```text
CONTROLLER_CODE_GREEN
MILESTONE_REVIEWED
PORTFOLIO_ACCEPTED
MATURITY_TRANSITION_ACCEPTED
GATE_EVIDENCE_COMPLETE
```

Only the Portfolio Integrator can assign `PORTFOLIO_ACCEPTED`; only the gate's governing evidence/owner decision can assign `GATE_EVIDENCE_COMPLETE`.

---

## Updated recommendation after v2 audit

**Preferred pilot topology:**

```text
freeze SHA/tag/bundle
      │
      ├── canonical Portfolio Integrator clone
      ├── controller clone A → local lane worktrees/subagents
      └── controller clone B → local lane worktrees/subagents
```

Controllers push only milestone branches, not main. Each clone builds its own exact offline environment from a verified local toolchain/wheelhouse. Shared contract changes are centralized. Heavy test runs are globally throttled if measured contention appears.

This topology is more isolated than multiple worktrees under one shared repo and is recommended for the first real multi-controller experiment.
