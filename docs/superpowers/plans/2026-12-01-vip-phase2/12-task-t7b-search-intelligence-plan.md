# VIP T7b Search Intelligence Integration Plan

**Base:** `137fb38de6527ddfda81a7fef52f3676560322a2`  
**Workspace:** isolated candidate at `the isolated candidate source snapshot`; not a Git worktree.

## Contract

Connect the existing terminology resolver and bounded exact-query rank fusion to product-facing shared discovery, CLI and MCP handler surfaces. Keep the user's original query in every run. Only deterministic known aliases may add a canonical query; ambiguous aliases remain suggestions and open-vocabulary queries remain searchable as entered. Fusion remains Reciprocal Rank Fusion and is not represented as a quality winner.

Shared output retains each query's rank and raw score, deterministic fused rank, and path-free candidate evidence. The MCP handler's references remain context-bound and resolvable for that context's lifetime. CLI output does not promise post-process reference resolution. Query fan-out aborts to ABSTAIN on any retrieval failure or scope change, rather than treating a partial run as a complete result.

Deduplication requires verified occurrence and stream attribution. When either is missing, hits remain distinct across query branches so separate sources cannot be silently collapsed on weak identity evidence. Before returning, retain only bounded winner references in the context reference store to survive fan-out eviction.

## Files

- Modify `src/vip_fvs/multi_query.py`.
- Modify `src/vip_fvs/discovery_service.py` for reference-store capacity visibility.
- Modify `src/vip_fvs/cli.py` with opt-in `query-multi --expand-terminology` output.
- Modify `src/vip_fvs/mcp_tools.py` with a product-facing shared search-intelligence handler.
- Add unit coverage in `tests/vip_fvs/unit/test_multi_query.py` and `test_search_intelligence_surfaces.py`.

## Verification

- Alias query expansion preserves original and canonical query provenance.
- Ambiguous aliases are not automatically rewritten or fanned out.
- Missing occurrence/stream identity never causes cross-branch deduplication.
- Context scope changes and partial fan-out failures return ABSTAIN.
- Returned top candidates' MCP references remain resolvable after bounded reference-store eviction.
- CLI output reports per-query raw scores and explicitly does not promise cross-process reference resolution.
- MCP output returns context-bound references and per-query provenance.

## Limits

Terminology remains exact whole-query lookup from the existing deterministic table; this does not add general-language translation, external AI expansion, phrase decomposition, or retrieval-quality claims. The MCP surface here is an SDK-independent handler, not a native MCP server or protocol qualification. Generated-video CLI integration remains gated by the existing test fixture's unavailable `jsonschema` dependency.
