# T2c/T2d — Eligibility from the verified source slice

## Source evidence

The verified partial snapshot exposes `SemanticIndexEngine.query(index_root, spec, texts, text_embedder, *, top_k)` and a located multi-source retrieval path. The shared `DiscoveryRequest` carries only query text and `top_k`. The included engine adapter exposes no candidate-reference query or metadata-filter parameter. The underlying persistent-index implementation and its metadata schema are outside this verified snapshot.

## Disposition

- **T2c similar video/moment:** not implemented. A typed reference-based query needs an established operation that can query a compatible vector space from a resolved candidate. The current public slice does not expose that operation; inventing one without the engine/storage contract risks mixing spaces or losing native source attribution.
- **T2d metadata filters:** not implemented. The required filter vocabulary and indexed metadata schema are unavailable here. Filtering already-ranked `top_k` results would violate filter-before-ranking semantics and can silently omit eligible candidates.

Both remain eligible only after verifying the persistent-index implementation, schema, and source-attribution contract from a complete pinned repository snapshot. No substitute search engine or post-ranking filter was added.

## Limits

This is a source-slice assessment, not proof that the full canonical repository lacks these capabilities. No index, records, model, or media were opened; no tests or queries were run.

