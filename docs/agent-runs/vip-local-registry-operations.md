# VIP local registry operations

The registry database belongs under the canonical repository's `.git/vip-local/` directory. Set `VIP_CONTROL_REGISTRY_PATH` and `VIP_CONTROL_GIT_COMMON_DIR` from H0; the CLI verifies the path, stored Git common directory, and exact `origin` URL before opening or migrating the database.

Use `vip-registry inventory` to inspect records and `vip-registry plan-remove --completed --plan-id <id> --observed-utc <utc>` to produce a read-only removal plan. The plan preserves every candidate pending separate authority.

The repository's `.codex/hooks.json` wires trusted `SessionStart` and `SessionEnd` hooks to `scripts.vip_controller.codex_registry_hook`. The start hook records the native session ID, the current title from a read-only `codex app-server thread/read` when available, and the canonical Git worktree path, branch and HEAD. The end hook records activity as `idle`. Both write the event source and observation time locally. Start events also fire on resume, clear, compact and fork; repeat observations are idempotent when the same event and time are replayed.

Before enabling hooks on this Mac, H0 must create `.git/vip-local/codex-hook-config.json` in the canonical Git common directory with the exact local `git_common_dir`, `origin_url`, and `registry_path` keys:

```json
{
  "git_common_dir": "<absolute H0 Git common directory>",
  "origin_url": "https://github.com/Centaurioun/video-intelligence-pipeline.git",
  "registry_path": "<absolute H0 Git common directory>/vip-local/registry.sqlite3"
}
```

Its values must point to the already-existing H0 registry; the hook refuses a missing or mismatched pin and never creates another database. The file and database stay inside Git metadata and are not published. Do not copy actual paths, titles or identifiers into this guide, PRs, or other tracked evidence.

Project-local hooks load only when the repository's `.codex` settings are trusted. Review and trust the current hook definition through Codex's supported trust flow, then verify the hook is loaded in the running Codex client; installing the files alone does not prove activation. Never bypass trust review. A hook exception returns success to avoid blocking the session and emits only a sanitized diagnostic, so that event may need recovery through history reconciliation.

Tracking mode is `HOOK_DRIVEN_REGISTRATION_WITH_RECONCILIATION`. `SessionEnd` means the session reported ending; it records activity as `idle` and does not prove process termination, archival, or deletion. Archive state and worktree presence remain separate observations. A title that app-server has not materialized is stored as `NULL` until a later observed hook or history reconciliation provides it. Subagent hooks are not treated as thread records because their `agent_id` is distinct from the parent `session_id`; subagent lifecycle coverage remains partial and requires reconciliation. No hook marks a worktree disposable or removes any worktree.

History listing remains the recovery mechanism for missed hooks and separately initiated archive changes. A history-listing timestamp is the time of observation; never infer exact creation, archive, or termination times from list order. Use `UNKNOWN` or `NOT_OBSERVED` when current state or event time is unavailable.

Use `vip-registry reconcile --observed-source codex_app.list_threads --observed-utc <UTC>` to import a local JSON observation envelope from standard input. The required envelope is `{ "threads": [...], "archived_threads": [...] }`; either list may be empty. Each row uses the Codex thread-list shape: `id` (required native ID), `kind: "codex"`, `projectId` (must equal the registry's bound repository ID), `status` (`active`, `idle`, or `notLoaded`), and optional `title`, `hostId`, and `cwd`. Rows in `archived_threads` are explicitly observed as archived; regular rows do not imply unarchived state. `notLoaded` remains an activity observation and never means terminated. Optional fields are updated only when present and non-null. A `cwd` creates or links an unmanaged worktree observation; an existing row's classification and status are preserved. Duplicate IDs, invalid rows, repository mismatches, or conflicts with an existing `codex:<id>` key reject the batch without changing registry state. Validation and all event/projection writes share one SQLite write transaction, so concurrent registry writers cannot interleave a partial reconciliation. CLI output contains only observed thread/worktree counts. The importer does not query a Codex client or remove worktrees.

Removal execution is disabled in this candidate with `TRUSTED_OWNER_APPROVAL_PROVIDER_UNAVAILABLE`. A free-form instruction reference and caller-supplied safety booleans cannot establish Owner authorization. Do not add approval events or remove worktrees until a trusted approval and evidence provider is available. No real worktree is removed by registry inventory or planning.
