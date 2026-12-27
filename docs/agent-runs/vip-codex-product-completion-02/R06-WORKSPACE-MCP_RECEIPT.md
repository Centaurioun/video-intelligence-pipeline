# R06 Workspace and MCP synthetic discovery receipt

**Campaign:** `VIP-CODEX-PRODUCT-COMPLETION-02`
**Milestone:** `VIP-COMP-MILESTONE-R06-WORKSPACE-MCP`
**Evaluated candidate:** `38b2e5b71f5f95cff3d850cf1c9b81d08d88b29b`
**Candidate tree:** `89b5717d75b96626d2c55eb422347abd1e543fc0`
**Scope:** One generated-only Workspace journey plus independent local stdio MCP retrieval. This receipt is not product-wide or real-model acceptance.

## Build and generated state

- Swift package built from the evaluated candidate with Xcode Swift 6.4.4 using an isolated debug build path. The app was assembled under a unique test bundle identifier and passed strict ad-hoc code-signature verification. The executable SHA-256 was `6a652ea4f2da5da2369cdc72259eebfd1feb760af744a715f248a24aea1d6aa6`.
- Four existing generated synthetic MP4s were treated read-only. Their byte digests, sizes, and stream metadata were checked before use. The set included constant-frame-rate, edit-list, nonzero stream-start PTS, and variable-frame-rate sources; all were H.264 at 320x180. No real or protected media was used.
- A new isolated state admitted and indexed the four sources with generated synthetic admission records and a deterministic fake embedder. The resulting generation was `d4b6f3be32c99f949459394dc1ebbf813a846e0285f1f8062dd8c98d1f03bb66`, with eight indexed rows. No prior mutable database, authority receipt, or cached result was reused as current evidence. No model weights or provider were accessed.
- The app ran in Workspace mode against this isolated state. A generated-only source-playback policy was explicitly scoped to the four generated revisions for the authorized positive playback observation.

## Native Workspace observations

1. A genuine SwiftUI Search submitted `generated synthetic clip` and displayed eight results. This query used deterministic fake embeddings; it does not establish semantic usefulness.
2. The selected result identified its source occurrence and revision as verified and available. Its source-native target was PTS `69120`, timebase `1/15360`, stream index `0`.
3. The native preview initially reported unavailable before preview artifacts existed. After generating the opt-in synthetic cached previews, the UI visibly presented the cached image. Requested preview offsets were not treated as native media timestamps.
4. With no playback policy, the native playback action returned `SOURCE_PLAYBACK_UNAVAILABLE`. With the explicit generated-only policy, the original-source player opened.
5. The user-facing collection flow saved the selected POINT. After closing and cold-restarting the app, the collection reopened and displayed the same source PTS, rational timebase, and stream. The native saved-reference action reported `Source seek completed` at PTS `69120`, timebase `1/15360`; the player timeline showed approximately 4.498 seconds of a six-second source.

The successful operation establishes source attribution, authorization, and native temporal-target handoff in the exercised synthetic Workspace context. The displayed-player timeline is not a measured source-frame correspondence. Player-consumed byte identity, decoded displayed-frame correspondence, VFR frame identity, and exact editing-boundary assurance remain `NOT_OBSERVED` or not established. The nonzero-start and VFR sources were present in the generated set, but their temporal edge cases were not each separately exercised through the native player.

## Independent stdio MCP parity

After closing the GUI, an ordinary local MCP stdio client initialized a separate `vip_fvs.mcp_server` process and called `search`. The independent CLI `query-multi` call used the same manifest, index root, model profile, verified source manifests, deterministic fake embedder, query `generated synthetic clip`, and `top_k=8`. The redacted command shapes were `python -m vip_fvs.cli query-multi --manifest <same-manifest> --index-root <same-index-root> --model-profile-json <same-profile> --source-manifest-json <verified-source-manifest> ... --fake-embedder --attribute-verified-occurrences --response-version discovery-v1 --query "generated synthetic clip" --top-k 8` and `python -m vip_fvs.mcp_server --manifest <same-manifest> --index-root <same-index-root> --model-profile-json <same-profile> --source-manifest-json <verified-source-manifest> ... --fake-embedder --attribute-verified-occurrences`, with the server launched by the MCP client's stdio transport. The client sequence was initialize, `tools/call` for `search`, then one `tools/call` to `candidate_detail` for each returned candidate reference.

Observed comparison:

- Both calls returned eight candidates in the same order. Rank, candidate type, score, source PTS, rational timebase, selected stream, evidence class, and interval-availability value matched for every rank.
- CLI source `revision_id` and `occurrence_id` values and MCP `source_revision_ref` and `source_occurrence_ref` values are intentionally different representations. The candidate implementation creates the two source identity-reference maps within each discovery operation; it does not establish their stability across later searches. Candidate references are separately bound in an in-memory context store, where they remain resolvable while the binding remains in the active scope and has not been evicted. Scope changes clear those bindings; a newly started server process refuses old candidate references. Durable saved references have a separate lifecycle and are not these transient MCP tokens.
- MCP returned nonempty revision and occurrence references for all eight results. The sanitized rerun verified that all eight candidate-detail calls resolved, each detail candidate reference matched its corresponding search candidate, and both detail identity references matched the references in that same search result.
- The authorized rerun used the still-present generated state and unchanged executable candidate. The sanitized machine-readable comparison at [`R06-A2-COMPARATOR.json`](R06-A2-COMPARATOR.json) contains all eight rows, per-surface ranks, compared values and equality results, normalized revision/occurrence partition labels, candidate-detail resolution and identity-consistency outcomes, query, generation, exact code candidate, and comparison summary. Its SHA-256 is `6b2d4a0e892681e7032c8242659b8b251dcab7f4372f434f719a2cf3ef8614c3`. It omits source paths and raw opaque references. The procedure compares each scalar field and rank per row; independently assigns deterministic integer labels to each surface's revision-ref and occurrence-ref groups by first appearance; compares labels rank by rank; and checks each candidate-detail status, candidate reference, and identity-reference consistency against its corresponding search result. All fields and ranks matched at all eight ranks, both normalized partitions matched, and 8/8 details resolved with identity references preserved from their search results.
- The response fields above establish current-query identity and temporal parity for this synthetic slice. They do not establish real-model retrieval quality, broad-query parity, persistent MCP reference validity across server restarts, or playback authority. MCP source availability may differ from Workspace because the server did not receive playback-policy observation context.

The initial parity run was controller-reported without retained normalized rows. The authorized rerun makes the described field comparison, grouping, and search-to-detail consistency mechanically auditable from sanitized evidence; it still does not independently prove that each opaque identity reference maps to its canonical source identity. The artifact preserves differences and does not disclose private state.

The CLI invocation and ordinary-client parity comparator ran with Python 3.13 from the primary checkout's existing project environment, with `PYTHONPATH=src:experiments` resolved to the evaluated worktree. The MCP server was launched as a subprocess with the same environment and exact synthetic generation configuration. The GUI was closed throughout this MCP check.

## Disposition and remaining scope

RUL-012 accepts the reported native Workspace journey for its demonstrated synthetic scope and releases R06-A1, R06-C, R03-B, R06-B, and R06-D. RUL-012 did not accept Personal Local, representative native refusal coverage, assembled-product recovery, real-model retrieval utility, player-byte identity, displayed-frame correspondence, production readiness, or product-wide completion.

Next work is the connected generated-only Personal Local journey and the coordinated delivery/recovery rehearsal. Maintain separate evidence for Workspace and Personal Local. Preserve the prior 38-test headless refusal evidence and add materially distinct native stale/replaced source, corrupt preview, incompatible reference/generation, and missing/incompatible authority observations where supported.

## Evidence integrity

This receipt omits local source paths, private media paths, and raw runtime logs. The source files were treated read-only and are not copied into this repository. The generated state and app build remain isolated local qualification artifacts. The observations above are controller-reported; RUL-012 accepted them within the stated slice. Independent review of this receipt is required before publication.
