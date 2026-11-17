# VIP Local Registry + GitHub Code Health Portfolio — Design v1

**Status:** APPROVED_OWNER_DIRECTION_CAPTURED / IMPLEMENTATION_NOT_YET_VERIFIED. Authoritative code/deployment evidence is the current GitHub repository, not this proposal.
**Design baseline:** `main@c40a9336b86b70330fcda317155daa8f6b94dc4a`; existing controller candidate `PR #295@ce78d7137223a089ae08cd8d6087175f5e981c70`, not integrated into main; prior quality evidence `PR #283@047959f09a772e089ebe110c60bb366a15e7444d` (analysis IDs 8439487 and 8440649).
**Owner scheduling direction:** [successor decision](../../project/15_2026-11-17_OWNER_DEVELOPMENT_SCOPE_AND_QUALITY_PROGRAM.md). Original freeze remains historical; alpha acceptance does not follow merely from lifting the schedule restriction.
**Related:** `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`, `docs/superpowers/specs/2026-11-17-vip-autonomous-controller-brave-chat-bridge.md` at PR #294, `scripts/vip_controller/worktree_lifecycle.py` at PR #295.

## 1. Alternatives and selection

| Storage option | Benefit | Failure mode | Selection |
|---|---|---|---|
| Shared CSV | Easy to inspect | Inconsistent multi-process updates, weak state model | Reject |
| One mutable JSON or JSONL | Simple to inspect/diff | Needs custom locking/replay for concurrent Codex instances | Not for active local state |
| **Private SQLite** | Transactions, indexed queries, multi-reader/single-writer durability with standard Python library | Requires schema/ownership and one path across clones | **Local instance/worktree registry** |
| Git-tracked SQLite for CodeScene | One format | Binary diffs and inaccessible local history for ChatGPT/PR reviews | Reject |
| **Git-tracked immutable JSON snapshots** | SHA-bound, reviewable, portable, machine-readable and reachable by ChatGPT | Needs single aggregate writer/contract | **Code Health portfolio** |

Do not build a database server, UI or network sync service. The User does not need to operate SQLite; Codex owns its integration.

## 2. Local registry identity, path and privacy

Default owner is the *canonical admin checkout's* `git rev-parse --path-format=absolute --git-common-dir` + `/vip-local/registry.sqlite3`. It is local Git metadata, never tracked/pushed. Existing cloned worktrees may have different git common-dirs; all workers MUST receive one stable `VIP_CONTROL_REGISTRY_PATH` resolved by H0 from the canonical admin checkout. Do not recompute the DB path independently within each worker. Validate all workers' `repo_id`/origin before writing, and refuse mismatched mounts. If the H0 source is an isolated clone without a verified shared admin registry, record `REGISTRY_UNBOUND` and stop registry mutations; do not create multiple silent registries. Local-only `.git/info/exclude` or a repository-local ignored `.vip-local/` is a fallback only with exact owner selection; no redundant tracked `.gitignore` entry is needed for files inside `.git`.

Create parent dir with permission 0700, db with 0600 where supported. Enable `PRAGMA foreign_keys=ON`, `journal_mode=WAL`, bounded `busy_timeout`, explicit schema version/migrations, transactional event + materialized state update. Never copy private full paths, browser conversation URL, usernames, local environment secrets or raw transcript content into GitHub. Back up schema/DB before destructive migrations; never automatically delete a corrupted database.

### Proposed schema

- `repositories(repo_id PRIMARY KEY, git_common_dir, origin_url, canonical_admin_checkout, observed_at)` — values are local/private and exact when observed.
- `controllers(controller_id PRIMARY KEY, role, status, started_at, last_seen_at, run_id)`.
- `threads(thread_key PRIMARY KEY, native_thread_id UNIQUE NULL, provisional_client_key NULL, parent_thread_key NULL, controller_id, actual_title NULL, project_id NULL, host_kind NULL, worktree_id NULL, activity_state, archive_state, archive_evidence, last_observed_at)`. `archive_state` is `ARCHIVED` only when verified with an actual native tool; otherwise `UNKNOWN`.
- `worktrees(worktree_id PRIMARY KEY, repo_id, absolute_canonical_path UNIQUE, git_common_dir, branch_ref, base_sha, head_sha, kind, status, creation_run_id, disposable_registered, retention_reason, bytes_allocated NULL, last_observed_at)`. Unique absolute path is not an identity substitute for repo/common-dir/HEAD validation.
- `tasks(task_id PRIMARY KEY, controller_id, worker_thread_key NULL, worktree_id NULL, owned_paths_fingerprint, status, candidate_sha NULL, pr_url NULL, last_observed_at)`.
- `events(event_id PRIMARY KEY, event_type, object_type, object_key, observed_utc, recorder, evidence_kind, details_json)`; append-only, idempotent per event ID, no raw personal payload.
- `admin_leases(lease_id PRIMARY KEY, resource, owner_id, acquired_utc, expires_utc, fencing_token)`; serialized writer/worktree administration with compare-and-swap. A lease expiry is not proof a worker stopped; stale live threads remain protected.

Use `*_UNKNOWN`/`NOT_OBSERVED` instead of inventing native identities, titles or archival states. One Codex conversation can predate a worktree, one worktree may outlive a thread, and a Codex thread can have no worktree. Never assume a title is unique. Separate `THREAD_ARCHIVED`, `THREAD_TERMINATED`, `WORKTREE_REMOVED` and `BRANCH_RETIRED`.

### Event lifecycle

1. **Before dispatch:** atomic `THREAD_CREATE_INTENT` with run/task/request identity; deduplicate ambiguous native calls.
2. **Creation response:** save provisional ID; resolve native ID through real supported inventory; no duplicate launch if unresolved.
3. **Worktree binding:** record exact canonical full path and Git common-dir, `git worktree list --porcelain`, branch/HEAD/tree, path ownership, controller ID and native thread title when observed.
4. **During work:** record meaningful status changes and verified milestones, not every token/message.
5. **On completion/archive:** record separate task/worker/archive observations; keep path and history queryable. Archiving a Codex chat is not filesystem deletion.
6. **On operator request \"remove completed worktrees\":** print candidate inventory/reasons; refresh local Git, process/thread/lease and remote reachability evidence; perform only separately authorized registered-disposable non-force removal, one safe candidate at a time; verify path gone and log receipt. Unknown, dirty, ignored/untracked, protected, historical or active states are `PRESERVED`, not blindly cleaned. Do not auto-purge caches, git branches, commits, refs or worktrees.

Initial import may register pre-existing worktrees as `DISCOVERED_UNMANAGED` without granting disposable status. Keep agent lifetime and worktree lifetime decoupled. A removal request is a grouped action, not a request for per-worktree prompts.

## 3. Code Health as a Git-backed portfolio

**Scope:** include first-party production modules, relevant verification/operational scripts, and their tests that materially affect Video Intelligence Pipeline. Exclude vendored third-party libraries, caches, generated build artifacts, model weights and sample/media assets. The exact CodeScene analysis scope must be captured for every scan; never silently treat a partial PR delta as full repository coverage.

**Repo files (proposed):**
- `docs/quality/code-health/snapshots/<analysis-id>-<source-shortsha>.json` immutable one-per-actual scan; file IDs link to exact CodeScene report, tool profile/version when observed, branch and source SHA, observed timestamp/timezone and completeness.
- `docs/quality/code-health/backlog.json` one single-writer current triage ledger pointing back to immutable snapshots. It is NOT the full history; changing a priority creates a reviewed Git commit, and history remains available.
- `docs/quality/code-health/README.md` definitions, query instructions for Codex/ChatGPT, known scoring limitations. No need for a UI.

**Snapshot entry minimum:** `repo_path`, `file_type` (production/test/tool), `health_score` (display value), `analysis_id`, `scan_kind` (FULL_REPO/PR_DELTA), `scanned_commit`, `scanned_branch`, `scan_timestamp`, `code_scene_url`, `code_health_findings`, `observed_last_git_change`, `observed_file_size_bytes`, `source_provenance`, `confidence`, `limitations`. File *last opened* is not reliably available in Git and is NOT_OBSERVED; use last Git change and analysis time, not filesystem atime. Additional score history is reconstructed from immutable snapshots; never rewrite the old scan with new values.

**Triage ledger minimum:** `finding_id`, `repo_path`, `baseline_snapshot`, `current_snapshot`, `health_score`, `priority_band`, `hotspot_or_churn`, `product_criticality`, `verified_defects`, `runtime_profile_evidence`, `test_coverage_evidence`, `path_owner`, `status`, `remediation_pr`, `decision_reason`. The quality owner updates the ledger; independent scanner workers contribute only immutable evidence/PRs.

**Prior evidence:** import PR #283's historic scan 8440649 (six official target files; scores and date with recorded limitations). PR #295 CodeScene delta is a distinct PR-scope source and must remain distinct. Mark historical scores `HISTORICAL`, never represent them as freshly rescanned main. Scrape/browser use only if official export/API unavailable and directly supported; preserve exact CodeScene IDs, URLs, partial-coverage flags and actual inspection time.

### Proposed triage bands (not CodeScene's official diagnostic)

- 1.0–3.9: urgent independent assessment **if actively used**; a low score alone is not severity P0.
- 4.0–5.9: high-priority candidate in critical/change-heavy code.
- 6.0–7.9: medium-priority candidate; improve when touching or when measured benefit exists.
- 8.0–8.9: monitor or targeted simplification on demand.
- 9.0–10.0: healthy baseline; regression monitoring.

CodeScene Code Health is a maintainability indicator **not** a runtime-speed profiler, a test-passing receipt, a factual security vulnerability or a direct error probability. For performance claims run a representative profiler/benchmark; for correctness run relevant behavioral/negative/regression tests. Refactor proposals must preserve source immutability, canonical artifact bytes where contractually fixed, native PTS/timebase, output formats, relevant fail-closed authorization and Gate contracts.

## 4. Product–Quality orchestration

One **logical portfolio H0** retains admission, shared contract/path exclusivity and resource leases. It may have two sustained independent area leads: `PRODUCT_DELIVERY` and `CODE_QUALITY`; the quality lead can spawn bounded scanner/reviewer/refactor workers, not a third permanent root. Area leads never create their own conflicting authority. If native nested delegation unavailable, H0 brokers worker creation and verifies binding; do not claim successful Mode A without evidence.

- Product work owns current critical path and contested source paths; quality scanning is read-only and parallel by default.
- Quality source edits require independently READY, testable refactor packet, exact baseline and nonoverlapping exclusive ownership. No opportunistic edits to product-active paths. Prefer one coherent refactor PR per coupling domain, not dozens of one-file PRs.
- Use Superpowers **by trigger**: new architecture → brainstorming, approved design → writing-plans, isolated implementation → using-git-worktrees, truly independent domains → dispatching-parallel-agents, code changes → TDD, failures → systematic-debugging, review → requesting/receiving-code-review, success claims → verification-before-completion. Six-cycle refinement for material designs, not every 5-line fix.
- H0 receives short evidence pointers and may consult ChatGPT in Brave only where truly useful; no repeated full-context prompt templates. Published evidence lives in GitHub, never solely a worker's chat.

## 5. Verification and acceptance

Tests must prove: SQLite multi-process atomic event insertion and idempotency, version upgrade refusal/recovery, two controllers sharing one DB, creation crash/pending-ID reconciliation, safe absolute-path recording, archived-thread/worktree independence, pre-existing worktree import as unmanaged, manual-only cleanup with dirty/ignored/unpushed refusal, and no registry file tracked by Git. Quality tests must prove snapshot source/analysis identity, rejected stale/incomparable comparisons, immutable history, single-writer ledger ownership, priority score does not itself authorize refactoring and correct percent/score semantics. Integration tests use generated temporary repos; no protected media/model inference.

**Exit:** GitHub candidate and tests for local registry + CodeScene importer/ledger, verified manual inventory and no forced deletion; two area leads may consume the shared H0 grant/lease scheme, with honest capability observations. This is tooling readiness, **not** a full-product Gate or alpha acceptance verdict.
