# Synthetic retrieval review fixture protocol

`review_input.py` is for synthetic fixtures only. Do not give it actual human
judgments, private review artifacts, thumbnails, or production rankings. The
synthetic fixture ID and caller-supplied reviewer/generation values declare the
intended scope; the adapter does not authenticate who supplied them or prove
that data is synthetic.

## Pinned inputs

Pass the exact CSV bytes and their externally pinned raw-byte SHA-256 digests to
`validate_review_csv`. CSV encoding is UTF-8; the file bytes, including line
endings, are hashed as received. These are fixture-input hashes, not the
provisional B18 benchmark canonical digests.

- Pool header: `frame_id,source_id,source_revision_sha256,occurrence_id,frame_sha256`.
  Frame and occurrence IDs are unique. Source revision and frame content values
  are lowercase 64-character SHA-256 hex strings. A source ID maps to one source
  revision within the pool.
- Intent header: `intent_id,query_sha256`. Intent IDs are unique. `query_sha256`
  is the lowercase SHA-256 of the exact frozen query text bytes. The pinned
  intent CSV binds the ID to that query revision.
- The caller supplies `expected_generation_sha256` from the separately frozen
  synthetic generation and a `synthetic-fixture-...` ID.
- Review header is exactly `frame_id,intent_id,reviewer_id,grade`. Every row
  must match the expected reviewer ID and a pool-frame/intent pair. Duplicate
  and foreign rows are refused. Missing pairs produce `INCOMPLETE`; only a full
  unique grid is scoreable. Rank, score, model, and candidate fields are not
  accepted in review CSVs.

The adapter returns SHA-256 of the exact review bytes plus the pinned fixture
digests. Each later ranking row must carry exactly the frozen frame, source,
source revision, occurrence, frame content, intent query digest, and generation
digest with its positive integer rank. A changed query revision, generation,
or sample identity is refused before scoring.

## Synthetic score assumptions

Binary relevance for `Success@1/5/10` is grade **>= 2**. `pooled_nDCG@10` keeps
the ordinal 0–3 grades, gain `2^grade - 1`, and logarithmic rank discount; IDCG
uses the complete synthetic pool for each intent. A zero IDCG returns `None`.
This adapter does not compute true recall, make benchmark winner decisions, or
set human/Owner gold acceptance. Existing `metrics.evaluate` behavior is not
changed.
