# T2c/T2d — Eligibility from the verified source slice

## Source evidence

The exact pinned canonical source was also read through GitHub. Its public generation query accepts text queries, a text embedder, and `top_k`; it exposes no candidate-vector query or metadata-filter parameter. The shared `DiscoveryRequest` likewise carries only query text and `top_k`.

The pinned SQLite schema has technical metadata in `source_objects` (source revision, codec, width, height, selected stream, rational timebase, duration, state and active status), `source_locations`, and `samples` (native PTS/timebase, stream, timestamp, thumbnail path and active status). The low-level exact cosine helper accepts a vector matrix, query vector, active-row mask and metadata fetch callback, but it is not a candidate-reference or filter API. The verified local snapshot still omits the index implementation and its tests.

## Disposition

- **T2c similar video/moment:** not implemented. A typed reference-based query needs an operation that retrieves the candidate vector from the same attested generation/space and ranks other active rows while preserving source attribution. The public generation API does not expose that operation; the low-level cosine helper alone does not establish safe candidate resolution or semantic-space binding.
- **T2d metadata filters:** not implemented. The stored fields are now known, but no public filter vocabulary, validation contract, or pre-ranking engine path exists. Filtering already-ranked `top_k` results would violate filter-before-ranking semantics and can silently omit eligible candidates. A future bounded field vocabulary can use the pinned schema; it must be applied to the active-row eligibility mask before score ranking.

Both remain eligible after incorporating the exact pinned index implementation and tests into a verified working source closure, then adding synthetic filter-before-rank and candidate-vector/identity regressions. No substitute search engine or post-ranking filter was added.

## Limits

The source review used pinned canonical `search.py`, `storage.py`, and `indexer.py` through the GitHub connector, alongside the local partial snapshot. No index, records, model, or media were opened; no tests or queries were run. The gap is in the observed public API/contract, not proof that no alternative internal helper exists elsewhere in the repository.

