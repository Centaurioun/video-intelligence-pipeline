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

## Motion and similarity

For fine inspection call library_inspect_frame with the same identifiers as
context, max_frames=4 and motion_offset_ms relative to the indexed window
start. Omit timestamp_ms. Repeat at offsets 0, 2000, 4000 as needed while
within bounds. The server samples up to four half-second slots from a verified
staged source and returns actual decoded PTS. Check missing_slots. A short or
variable-rate source can have fewer samples. Do not interpolate missing frames.

For an automatic review point pass motion_peak=true with the same arguments,
or use `vip-discovery motion "$LIB" "$GEN" "$OCC" "$WINDOW" --peak`.
Up to 16 half-second bins are inspected inside the indexed window, beginning at
motion_offset_ms. The returned peak_pair_pts brackets the largest residual change
between adjacent sampled bins. scan_slot is relative to the scan, slot is relative
to the four-bin result. With no changing consecutive samples the tool reports
unavailable. Review the images for camera effects before classifying an action.

For adjacent samples, mean_rgb_delta measures pixel change. shift_64px is
the estimated horizontal and vertical translation on a padded 64x64 grid
within +/-4 pixels. Compare unaligned_luma and residual_luma on the same
central crop. Camera rotation, zoom, occlusion, lighting or a large moving
subject can confound the estimate. Inspect the images before describing action.

For library_shortlist, pass similar_to equal to a review_ref from the same
query and libraries. With frame access the server ranks 8, 16 or up to 24 other
candidates for one, two or three-plus alternatives respectively. It attempts at
most twice the comparison limit, capped at 32 candidates plus the reference.
Remaining candidates keep their semantic order. The server scores matches using thumbnail layout and saturation-weighted hue. Lower
visual_distance means closer appearance. The example is excluded.
visual_unavailable counts missing comparisons. Use reviewed_refs to restrict
the comparison pool. Similarity is not an identity, duplication or action label.

CLI examples:

```sh
vip-discovery motion "$LIB" "$GEN" "$OCC" "$WINDOW" --motion-offset-ms 2000
vip-discovery shortlist "$LIB" --english-query "$QUERY" --similar-to "$REF"
vip-discovery shortlist "$LIB" --english-query "$QUERY" --reviewed-refs "$A" "$B" --save trial
vip-discovery recall trial
```

For variety use library_shortlist with diverse=true or CLI shortlist --diverse.
This reorders batches of eight thumbnails (up to 24) using appearance distance with a penalty
for lower original rank. It keeps the first match and every candidate. Strong
seeds are distributed across groups by indexed duration when this preserves
the number of complete groups. It
cannot be combined with an explicit review order or reference ranking.

CLI saves reviewed query arguments locally in the private workspace selections
directory. No frame bytes are persisted by this command. Recall repeats the
authorized search, so changed generations can invalidate references. Existing
names cannot be overwritten with different data. This does not write desktop
collections or grant any MCP write authority.

## Remaining implementation and acceptance work

- Evaluate fine timing and action relevance on independently labelled clips,
  including camera pans, zooms and occlusion. Compare visual rankings on held-out
  examples and measure near-duplicate precision before automatic suppression.
- Expand collection management to mixed legacy selections. Exercise new
  folder creation and offline recovery against an isolated installation.
- Desktop parity. Reuse shared contracts for comparison and shortlist review.
  Retain the original UI query and make any English rewrite visible and editable.
- Scale. Measure cold and warm latency, memory, incremental indexing and storage
  before drawing conclusions about 400 hours or 1,000 videos. Evaluate rank
  interleaving against independent relevance labels. Keep editing parked.

## Sharing selections and managing local libraries

The private workspace file `config/management.json` is optional, owned by the
current user and mode 0600. Missing grants disable management. Restart the MCP
session after adding capabilities. Existing files without session_capabilities
keep management disabled until explicitly configured. Each session flag also
requires the matching folder or collection grant. Revocation is checked on each management call.

```json
{
  "session_capabilities": {
    "allow_library_management": true,
    "allow_collection_read": true,
    "allow_collection_write": true
  },
  "collection_read": true,
  "collection_write": true,
  "folders": {
    "studio": {
      "path": "/absolute/approved/directory",
      "device": 123,
      "inode": 456,
      "register": true,
      "discover": true,
      "index": true
    }
  }
}
```

Use the actual directory device and inode. Registration accepts only a configured
alias. The private launcher can use personal_management.discover_registered at
startup to include explicitly opted-in roots within the installation boundary.
Freshly registered libraries require a new session and a discovery grant.
Index and job controls require both session access and a matching folder grant.
They use the installed personal-desktop stdio backend. No graphical window is
needed. Poll library_status after starting or retrying. On an unknown bridge
response, check status before retrying. Active job cancellation is cooperative.
Never infer completion from acceptance of a request.

- collection_save replays library_ids, english_query and ordered reviewed_refs
  with a title. Repeating the same selection is idempotent. No overwrite.
  The shared desktop database commits all references together.
- collection_list returns pages of 50, with offset. collection_detail accepts
  collection_id. Only collections with 1–100 authorized personal window
  references are exposed. Legacy selections and raw paths are not returned.
- library_folders lists aliases. library_register takes folder. library_index
  takes library_id. library_cancel and library_retry require library_id and
  the latest job_id. Registration and indexing are separate actions.

```sh
vip-discovery collect trial --title 'Practice'
vip-discovery collections
vip-discovery collection "$COLLECTION_ID"
vip-discovery folders
vip-discovery register studio
vip-discovery index "$LIB"
vip-discovery status "$LIB"
vip-discovery cancel "$LIB" "$JOB"
vip-discovery retry "$LIB" "$JOB"
```
