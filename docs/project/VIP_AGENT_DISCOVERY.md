# Using VIP discovery from an AI client

Keep the conversation in the user's language. The calling AI should translate
each visual brief into concise English before a semantic search. Preserve names,
visible actions, relationships and exclusions. Never send local frames to a
translation service. The offline server does not translate or detect language.
Existing direct library_search calls remain compatible with other languages.

1. Discover authorized IDs with library_list. Check coverage with library_status.
2. Use library_search in VIDEO mode for distinct sources or MOMENT for local
   windows. For 1–8 libraries use library_shortlist with library_ids, english_query,
   seconds (30 or 45) and alternatives (1–15). Read unavailable and shortfall.
   It interleaves local ranks, deduplicates by source SHA and caps the pool at
   100 sources. These are candidate windows. No guarantee of semantic fit.
3. For each candidate call library_inspect_frame with library_id, source_ref
   from occurrence_id, window_fingerprint, context_generation from generation
   and max_frames=3. Check position, missing_positions and native timebases.
   Before and after are the nearest non-overlapping indexed windows on the same
   occurrence, revision and stream. Inspect actual times. Three sparse samples
   cannot establish continuous motion. A missing hit fails the request.
4. Review subject, action, framing, occlusion and duplicates. Repeat shortlist
   with the same libraries and query, passing only accepted review_ref values
   in descending preference order as reviewed_refs. A stale reference requires
   fresh search and review. The agent supplies this judgment. The server cannot
   establish whether the agent actually looked. Group indices are zero-based.
   available_seconds measures indexed coverage. Report remaining gaps.
5. Call library_open_moment only when explicitly asked to show a particular hit.
   Never automatically open, edit, export or render media.

## CLI

Run with the MCP SDK environment. The default launcher is
`$VIP_WORKSPACE/codex-mcp/vip.sh` under the private workspace, default
`~/VIP-Discovery`. The installed local shortcut is vip-discovery. Source invocation
is `python -m vip_fvs.personal_mcp_cli` with src on PYTHONPATH.

```sh
vip-discovery list
vip-discovery status "$LIB"
vip-discovery search "$LIB" --english-query 'ballet class at the barre' --mode VIDEO --page 1
vip-discovery shortlist "$LIB" "$OTHER" --english-query 'ballet class at the barre' --seconds 30 --alternatives 10
vip-discovery context "$LIB" "$GEN" "$OCC" "$WINDOW"
vip-discovery inspect "$LIB" "$OCC" "$WINDOW"
```

Context and inspect output includes private base64 images. Avoid shared logs.
Use --reviewed-refs with shortlist to filter. Page navigation replays the
preceding pages in a single session. The explicit open subcommand takes the
same identifiers as context plus --show.

## Remaining implementation and acceptance work

- Fine timing and action verification. Decode closely spaced samples inside a
  hit, measure actual PTS gaps and compare with independent movement labels.
  Distinguish camera movement and subject movement. Keep the sparse option.
- Reference similarity and comparison. Use authorized example frame IDs with
  generation checks. Measure near-duplicate suppression separately from exact
  file duplication. Provide side-by-side inspection with revocation tests.
- Persistent selection and folder management. Give write operations separate
  capabilities. Qualify idempotent collection saves, index cancellation and
  retry, offline recovery, and revocation without modifying originals.
- Desktop parity. Reuse shared contracts for comparison and shortlist review.
  Retain the original UI query and make any English rewrite visible and editable.
- Scale. Measure cold and warm latency, memory, incremental indexing and storage
  before drawing conclusions about 400 hours or 1,000 videos. Evaluate rank
  interleaving against independent relevance labels. Keep editing parked.
