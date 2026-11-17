# VIP Local Codex Worktree Registry — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use Superpowers `using-git-worktrees` for isolated implementation and `test-driven-development` for behavior changes; use an independent exact-candidate `requesting-code-review` before publication, and `verification-before-completion` for claims. The project-native rolling-frontier and independent H3 policies govern instead of ritualized per-step subagent review.

**Goal:** allow Codex orchestrators to record, query and reconcile native threads and their complete local worktree paths and histories without the Owner ever handling SQLite, and without requiring automatic cleanup.

**Architecture:** one H0-owned SQLite registry pinned to the canonical Git admin checkout; append-only idempotent events and relational projections; worker hooks/CLI invoked at creation, native identity resolution, Git attachment, terminal observation and operator-requested bulk removal. Reuse the non-force gated removal logic from PR #295 rather than duplicating destructive operations.

**Tech stack:** Python 3.11+ stdlib `sqlite3`, subprocess Git read-only inventory, pytest/unittest, existing `scripts/vip_controller/worktree_lifecycle.py` candidate.

**Spec:** `docs/superpowers/specs/2026-11-17-vip-local-registry-code-health-portfolio-design.md`

**Implementation base:** PR #295 exact `ce78d7137223a089ae08cd8d6087175f5e981c70` after re-verification; main does not yet include that source. Refuse silent stale-base substitution.

## Global constraints

- Never publish actual local path, title containing sensitive data, private conversation URL, credentials or DB to GitHub; sanitized aggregate statistics only.
- One central path `VIP_CONTROL_REGISTRY_PATH`, resolved and frozen by H0 from the verified admin repo; all worker processes use the same path. SQLite database is under local Git metadata, not a tracked artifact.
- No automatic worktree removal. A grouped Owner remove instruction and exact eligible proof are prerequisites for non-force remove.
- A thread ARCHIVED does not mean worktree REMOVED. Local registry cannot invent unobserved native lifecycle state.
- Preserve source code history, original reviewer/repair receipts, normal Git semantics, single admin writer/lease and all historical/unmanaged worktrees.
- Do not write to canonical main. No model/media/network-provider execution.

## Review focus

1. Two Codex workers start simultaneously against a locked DB: both events survive, no duplicate native ID.
2. A child creation yields only pending client ID: reconnect without a second native create call.
3. Another clone/worktree has a different git-common-dir: it still uses H0's pinned registry or refuses.
4. Thread ARCHIVED but worktree has ignored `.trail` files: it stays PRESENT/PRESERVED.
5. DB is corrupted or schema version too new: preserve bytes and fail, never reset/overwrite.

### Task 1 — Registry location and database ownership

**Files:**
- Create `scripts/vip_controller/local_registry.py`
- Create `tests/vip_controller/test_local_registry.py`

**Interfaces:** `resolve_registry_path(admin_git_common_dir: Path, *, configured_path: Path | None) -> Path`; `open_registry(path: Path) -> Registry`; `Registry.initialize_schema() -> None`; `Registry.record(event: RegistryEvent) -> bool`.

- [ ] **RED:** invalid/mismatching central path, symlink escape, duplicate event changes payload, unsupported version, missing source binding, concurrent double-init.
- [ ] Run `python -m pytest tests/vip_controller/test_local_registry.py -q`; prove behavioral failing assertions rather than import/install failure.
- [ ] **GREEN:** minimal atomic schema, WAL/foreign keys/busy_timeout, safe permissions and migrations with no destructive downgrade. Test sqlite integrity and idempotent event commit.
- [ ] Verify DB is inside admin Git metadata and absent from `git status --untracked-files=all`.

### Task 2 — Native thread/physical worktree identity and audit trail

**Files:** modify `local_registry.py`; test `test_local_registry.py`.

**Interfaces:** `Registry.record_thread_create_intent(run_id, task_id, event_id)`; `Registry.bind_native_thread(thread_key, native_id, title, host, observed_source)`; `Registry.bind_worktree(thread_key, path, common_dir, branch, base, head, disposable_flag)`; `Registry.observe_archive(thread_key, source, status)`; `Registry.reconcile_observations(observations) -> ReconcileReport`.

- [ ] **RED:** provisional ID treated as native ID, duplicate native ID binding, title used as unique identity, archived thread removing a worktree, unobserved archive promoted to ARCHIVED.
- [ ] **GREEN:** preserve distinct identities, attach optional fields only when observed; append events and update projections in one transaction.
- [ ] Add two concurrent Python writer processes and crash-between-create/bind tests; ensure no lost update or phantom child.
- [ ] Import previously existing worktrees only as `DISCOVERED_UNMANAGED`; never upgrade disposable automatically.

### Task 3 — Agent-only commands and manual cleanup preparation

**Files:**
- Create `scripts/vip_controller/registry_cli.py`
- Create `tests/vip_controller/test_registry_cli.py`
- Modify `scripts/vip_controller/worktree_lifecycle.py` only if genuinely required to integrate a verified registry eligibility report (avoid score-driven refactor here).

**Interfaces:** `registry_cli record-*`, `inventory`, `reconcile`, `list --status completed`, `plan-remove --completed`, and `remove --approved-plan-id` (exact CLI names can be refined during implementation if tests and docs remain aligned). The default path is resolved from H0, not the caller's local git worktree.

- [ ] **RED:** accidental removal from `inventory` or normal terminal event, unknown/unmanaged removal, dirty/ignored/untracked candidate, active worker, stale HEAD, no remote reachability and prior-plan reuse.
- [ ] **GREEN:** only read-only inventory/plan by default; after an explicit Owner removal request apply serialized one-at-a-time non-force removal with immediate revalidation through existing `assess_removal/remove_eligible`, then record receipt.
- [ ] Test actual safe removal only in a generated temporary test repository/worktree; no real worktree is removed during this implementation task.
- [ ] Ensure known residual caches cause preservation, not automatic `git clean`, `rm -rf` or force removal.

### Task 4 — Integration, review and publication

- [ ] Dry-run a bounded import of current Codex worktree inventory on the actual Mac **without deleting or opening protected media** and prove full-path/native-ID cross-binding only from observed native tooling.
- [ ] RED/GREEN evidence and focused + entire `tests/vip_controller` regression suite; `compileall`, `git diff --check`, workspace verifier and secret/path leak check.
- [ ] Independent exact-candidate read-only review; publish code, tests and sanitized results to a non-force stacked draft PR based on the verified PR #295 dependency.
- [ ] Return usable Codex-owned commands and `REGISTRY_READY` / `REGISTRY_BLOCKED` with local DB path *only privately to Owner/Codex*, not a public GitHub artifact.

**No cleanup run required for completion:** successful automatic tracking is the milestone; the Owner will separately request an actual cleanup when desired.
