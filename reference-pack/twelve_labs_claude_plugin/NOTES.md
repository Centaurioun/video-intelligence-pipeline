# Source identity

- **Logical ID:** `twelve_labs_claude_plugin`
- **Repository:** [twelvelabs-io/twelve-labs-claude-code-plugin](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin)
- **Source URL / local checkout:** `https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin.git` / `external/twelve_labs_claude_plugin`
- **Relationship:** public upstream repository (`isFork: false`, no GitHub parent observed). A matching Centaurioun fork was **NOT_OBSERVED** in the visible namespace lookup on 2026-09-11.
- **Default branch:** `main`; GitHub-reported repository size: about 114 KB; observed sparse checkout: about 380 KB including Git metadata.
- **Capture date:** 2026-09-11. The checkout is deliberately shallow and sparse; it is a research snapshot, not a vendored dependency.

# Exact analyzed revision

- **Commit:** `c9d4936dbee87ecfd4fb8c54f7369d9b83439f14`
- **Observed commit subject/date:** `Merge pull request #3 from twelvelabs-io/fix/update-for-mcp-1.0.0` / 2026-05-15.
- **Sparse scope observed:** README, plugin/MCP metadata, local-state helper, command contracts, and lifecycle hooks.

# Purpose

This is a Claude Code plugin that exposes TwelveLabs indexing, search, analysis, embeddings, asset, and entity workflows through slash-command instructions, an MCP-server declaration, and tool-event hooks.

# Why it matters to this project

It is a high-value **agent-tool-interface reference**: it makes an asynchronous video-provider workflow legible to an agent through explicit commands, task status, local state, and post-tool provenance capture. It is not evidence that TwelveLabs should be a production dependency here.

# Relevant architecture

`Claude Code command/natural-language request -> twelvelabs-mcp stdio server -> TwelveLabs API`.

The plugin itself is a thin integration layer. `.mcp.json` launches the separately distributed `twelvelabs-mcp` package with an environment-supplied API key. Pre/PostToolUse hooks validate indexing requests and persist lightweight local state for pending index/embedding tasks, completed videos, a default index, and cached analysis results.

# Data flow

1. A local path, URL, or Google Drive link is supplied to an index command.
2. The MCP server starts an asynchronous provider task.
3. A post-tool hook records the task ID and source in `.twelvelabs/config.json`-style local state.
4. Polling updates task status; ready tasks become indexed-video records.
5. Text, image, composed, and entity searches operate against a provider index; sync/async analysis and embedding retrieval remain provider operations.

The observed local state is useful for job observability, but it is not a canonical archive/provenance database and does not establish deterministic frame/PTS precision.

# Relevant interfaces

- `.mcp.json`: stdio MCP boundary and environment-variable credential handoff.
- `commands/index-video.md`: local/URL/Drive ingestion and asynchronous status contract.
- `commands/search.md`: text, image/composed, and entity-search interaction contract.
- `commands/sync-analyze.md` and `commands/async-analyze.md`: short/long analysis, structured-output, and polling concepts.
- `commands/async-analyze.md`: documents time-based metadata and JSON-schema options.
- `commands/embed.md` (inspected externally): async embedding lifecycle; retrieved segments are described with `startSec`, `endSec`, embedding scope, and option.
- `hooks/hooks.json`, `pre-index-video.py`, and `post-index-video.py`: explicit precondition and post-task lifecycle boundary.

# Reuse hypothesis

**PRELIMINARY CLASSIFICATION: ADAPT / OPTIONAL / BENCHMARK ONLY.**

Adapt the interface ideas—explicit asynchronous job states, source/task association, bounded commands, and status polling—into a provider-neutral future CLI or MCP surface. Keep TwelveLabs optional as a benchmark/fallback candidate. Do not import this Claude-specific plugin or make its npm MCP server a core runtime dependency before architecture approval.

# Key files

The selection manifest identifies 12 compact source snapshots for `reference-pack/twelve_labs_claude_plugin/source/`:

- `LICENSE`, `README.md` — declared MIT license, stated capabilities, supported input types, and operational limits.
- `.claude-plugin/plugin.json` and `.mcp.json` — plugin identity and provider/MCP boundary.
- `.twelvelabs/config_helper.py` — local pending-task, completed-video, embedding-task, and analysis-cache state.
- `hooks/hooks.json`, `hooks/pre-index-video.py`, `hooks/post-index-video.py` — lifecycle interception, validation, and task provenance pattern.
- `commands/index-video.md`, `commands/search.md`, `commands/sync-analyze.md`, `commands/async-analyze.md` — agent-facing ingestion, retrieval, and analysis contracts.

# What was intentionally omitted from the curated pack

- The external `twelvelabs-mcp` npm implementation; this repository only declares how Claude Code launches it.
- Credentials, local runtime configuration/state, generated caches, package installs, media, and provider results.
- Other command/hook variants whose behavior is redundant for the architecture review.
- Full Git history and all non-sparse paths.

# Known limitations / outdated assumptions

- The hook model is coupled to Claude Code event names and an externally versioned MCP package; it is not a provider-neutral API specification.
- Provider models, quotas, task limits, and command behavior can change independently of this pinned snapshot.
- The local state helper is a convenience cache, not durable, cross-provider provenance or retry/idempotency infrastructure.
- Static inspection did not execute TwelveLabs calls; any advertised search/analysis quality or timestamp behavior is **NOT_OBSERVED** here.
- API credentials are required at runtime and must remain environment-only.

# Open architecture questions

1. Should the future local-first workflow expose a CLI, MCP server, or both—and what stable provider-neutral contracts should they share?
2. Which task fields must be durable provenance versus disposable UI cache?
3. How should externally supplied semantic time windows be labeled and passed to deterministic frame/PTS refinement?
4. Is TwelveLabs best retained only for benchmark/fallback use, or does a narrowly scoped adapter earn a later PoC?

# Verification state

| Item | State | Evidence |
|---|---|---|
| Source identity and public upstream metadata | VERIFIED | GitHub metadata and the origin remote were inspected. |
| Default branch and pinned analyzed SHA | VERIFIED | `main` and `c9d4936d...39f14` were read from the local sparse checkout. |
| Matching Centaurioun fork | NOT_OBSERVED | Visible-namespace lookup returned no matching reference name on capture date. |
| Curated selection | VERIFIED | `reference-pack/selection-manifest.json` names 12 relevant files. |
| Curated source snapshots | VERIFIED | Scoped `build-reference-pack.py --check` verified all 12 selected snapshots. |
| End-to-end provider/plugin behavior | NOT_OBSERVED | No API key was configured and no external task was run. |
