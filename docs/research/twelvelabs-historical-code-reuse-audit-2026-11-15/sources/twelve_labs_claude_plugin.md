# twelve-labs-claude-code-plugin — original upstream source-to-VIP audit

**Date:** 2026-11-15 · **Classification:** OFFICIAL_TWELVELABS · **Historical provenance:** `CONFIRMED_HISTORICAL_SOURCE` by `reference-pack/manifest.yaml` captured 2026-09-11.  
**Original upstream:** [twelvelabs-io/twelve-labs-claude-code-plugin](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin)  
**Historical source revision:** [`c9d4936dbee87ecfd4fb8c54f7369d9b83439f14`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/commit/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14)  
**Current upstream branch HEAD:** [`c9d4936dbee87ecfd4fb8c54f7369d9b83439f14`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/commit/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14) (2026-11-15)  
**Owner fork:** NOT_OBSERVED; no verified Owner fork  
**Upstream delta:** NO branch HEAD delta from Sept historical pin  
**License:** MIT declared in LICENSE and curated license snapshot; dependency/server terms separate.

## Direct source evidence (pinned to current upstream)

| File / symbol | Actual code-observed behavior or explicitly labelled documentation |
|---|---|
| [`.mcp.json`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/.mcp.json) | Claude Code stdio MCP server launch declaration, not bundled MCP implementation |
| [`hooks/pre-index-video.py`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/hooks/pre-index-video.py) | source preconditions around provider task request |
| [`hooks/post-index-video.py::extract_task_info`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/hooks/post-index-video.py) | reads tool input/result task_id and source, records pending task |
| [`.twelvelabs/config_helper.py::add_pending_task`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/.twelvelabs/config_helper.py) | local JSON state of indexing tasks/videos and cached analysis |
| [`commands/search.md`](https://github.com/twelvelabs-io/twelve-labs-claude-code-plugin/blob/c9d4936dbee87ecfd4fb8c54f7369d9b83439f14/commands/search.md) | text, image, composed and entity search agent-facing command contract |

Source evidence is **static implementation inspection** at the pinned upstream SHA, except examples clearly identified as README/notebook documentation. It does not demonstrate a successful current provider execution, production correctness, ranking accuracy, or permitted code copying.

## Historical intent versus actual VIP incorporation

**Historical intended role:** Typed CLI/MCP task lifecycle and visible pending→complete states, distinct source/action IDs and helpful UX for eventual local agent tools.

**VIP present counterpart(s):** [`src/vip_fvs/multi_source_recovery.py::start_or_resume`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/multi_source_recovery.py); [`src/vip_fvs/semantic_index.py::PersistentLocalSemanticIndexEngine`](https://github.com/Centaurioun/video-intelligence-pipeline/blob/7d906c92993a51592d60467db7bfd3d215d1b3d9/src/vip_fvs/semantic_index.py).

**Adoption status:** 12 selected source files copied into reference-pack research snapshot; no verified import in VIP application. The historical presence of source notes, selected file snapshots, or architectural similarities is **not** verified functional import. The current VIP modules implement independent canonical provenance, model-space identity, local exact retrieval, reviewer artifacts and/or source-native PTS; do not silently infer code derivation.

## What to reuse, keep or reject

**Recommendation:** `USE_AS_DESIGN_REFERENCE; DEFER implementation until UX demand` · **Priority:** `P2`.

Technical value: Typed CLI/MCP task lifecycle and visible pending→complete states, distinct source/action IDs and helpful UX for eventual local agent tools.

**Key compatibility/failure risks:** Claude-specific hook event naming; externally distributed unpinned MCP runtime; local config not canonical durable source revision; provider credentials and egress.

**Discriminating test, only with new Owner authorization:** Mock task completion/failure/replay and compare with VIP durable source/recovery journal; no source-media path leak in task logs.

## Honest limits

**VERIFIED:** Sept historical manifest capture, upstream SHA(s), relevant file/symbol reading, existence of named VIP paths, and the code-level feature sketch above.  
**NOT_OBSERVED:** runtime or provider success, real archive relevance, benchmark win, whether any matching source logic was copied in uninspected earlier commits, complete third-party dependency license compliance, full source subtree test suite.  
**NOT AUTHORIZED:** modifying VIP application, real/protected archive runs, external provider egress, model downloads, replacing PTS/frame boundaries, automatically merging edits or sources.

See [parent audit index](../INDEX.md), [adoption audit](../05_VIP_ADOPTION_VS_RESEARCH.md), and [integration matrix](../priority-matrix.csv).
