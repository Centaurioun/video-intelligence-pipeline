# Retrieval and baseline audit (RQ4)

**Run/lane:** VIP/RETRIEVAL-QUALITY/01, RQ4  
**Base:** `50a92a3f743a14a3c73c07ab8115a10757d88c65`  
**Scope:** read-only source and test inspection of persistent-local-index retrieval and Gate-0 ranking/evaluation. No index, model, source media, or ranking artifact was opened or changed.

## Findings

### Persistent-index exact top-k

`experiments/persistent_local_index/search.py` defines the exact hit ordering as descending cosine score, then UTF-8 bytes of `source_sha256`, then exact rational presentation instant `Fraction(pts * timebase_num, timebase_den)`, then `row_id` (`_sort_key`, `pts_instant`). Thus tied scores across sources resolve deterministically by content identity; within the same source, earlier exact presentation time precedes later time, with row ID as final disambiguator. `exact_top_k_indexed` selects score cohorts including all ties at a top-k boundary, fetches metadata for those candidate rows, expands to lower score cohorts only when missing/inactive metadata leaves too few results, then sorts by the full key. This is consistent with the reference `exact_top_k` ordering.

The hit retains raw integer PTS and timebase numerator/denominator, source hash/path, stream index, and a human timestamp. Ordering computes exact rational time rather than trusting the human timestamp or lossy `pts_time`. The persisted sample schema declares PTS/timebase integers `NOT NULL`; zero timebase denominator is explicitly rejected by `pts_instant` with `ZERO_TIMEBASE_DENOMINATOR`. Metadata resolution rejects stream disagreement, missing source locations, and multiple source locations (`SAMPLE_SOURCE_STREAM_MISMATCH`, `SOURCE_LOCATION_MISSING`, `SOURCE_OCCURRENCE_AMBIGUOUS`) rather than returning an ambiguously attributed hit. Search-hit metadata currently uses `int(...)` conversion before sorting, so malformed SQLite values may coerce; valid stored schema/ingestion is relied upon for integer correctness.

### Gate-0 ranking and evaluation

`src/gate0/ranking.py::rank_candidates` ranks successful normalized finite vectors by `(-score, revision_id UTF-8 bytes, exact rational window start, window_id UTF-8 bytes, candidate_id UTF-8 bytes)`. It rejects missing vectors, invalid vectors, duplicate candidate IDs, malformed starts, and any collision in the full ordering key. Non-success representations are emitted as failed status rows with no rank. A missing start currently defaults to rational zero; if missing temporal provenance must be distinguished from an actual zero start, callers must validate that before invoking the ranker.

`src/gate0/evaluation.py::evaluate` computes hit-at-10 for `metadata-floor` and `offline-development-arm`, paired semantic-minus-metadata lift, family metrics, and absent-query diagnostics. When ranked candidates/gold events are supplied, candidate/gold joins require `mapping_ref`, valid rational origin and time base, explicit gold uncertainty, and exact half-open interval intersection; malformed or absent temporal mapping raises rather than guessing. Evaluation requires exactly 24 positive evaluation queries, six per family; coverage totals must reconcile when supplied. The `baseline_digest` is included in metric identity, but this function does not itself validate or construct the baseline artifact.

### v2 attestation before text embedding; fake/authentic separation

For schema v2, `query_generation` requires an expected attestation digest (`GENERATION_ATTESTATION_REQUIRED`). `_query_generation_with_verifier` holds shared creation and generation locks, verifies the attestation and its receipt/artifact consistency, and only then invokes the deferred `text_embedder()` factory. Invalid digest, missing/corrupt attestation, generation mismatch, or receipt/artifact mismatch raises before the text embedder is constructed. CLI authentic SigLIP2 query wiring supplies a deferred loader and attestation digest; synthetic/fake mode uses schema v1 and fake text embedding, with tests asserting fake inputs do not claim authentic text preprocessing semantics. The attestation establishes byte/digest consistency and records reviewer evidence; the code explicitly does not authenticate the reviewer identity itself.

This ordering is covered by `experiments/persistent_local_index/tests/test_search.py` cases including `test_v2_attestation_failure_precedes_deferred_text_embedder`; related CLI tests exercise fake-mode labeling. No tests were executed for this audit.

### Read-only and locking behavior

Query opens SQLite using `mode=ro`; v2 adds `immutable=1`. The vector prefix is memory-mapped with mode `r`. Query path verifies SQLite committed row/byte geometry, refuses a manifest mirror ahead of SQLite and a vector file shorter than committed length, tolerates a stale-lower manifest mirror without repair, and reads active rows only. It does not open source media. For attested v2 queries, shared advisory locks on the generations creation lock and generation writer lock remain held through verification, encoder construction, and retrieval, preventing a writer from changing the attested view during the operation. Missing lock files fail closed. SQLite immutable mode assumes the indexed DB is quiescent/no WAL state; provenance verification explicitly rejects WAL/SHM ambiguity.

## Missing or ambiguous temporal evidence

- Missing/null PTS should be represented as an explicit failed/omitted coverage outcome upstream; it cannot be a valid persisted retrieval sample under the `NOT NULL` schema. Do not synthesize timestamps or substitute frame rate. Gate-0 fixture expectations likewise make missing PTS an explicit failed coverage status.
- A zero timebase denominator raises on exact ordering. Gate-0 interval consumers reject invalid denominator/timebase values. Ambiguous source-location attribution raises during metadata materialization; no hit should be promoted with a guessed path or occurrence.
- Equal PTS values are legal in the persistent index: the final `row_id` tie-break makes their ranking deterministic, but it does not imply distinct frames. Gate-0 temporal sampling has its own duplicate-PTS policy and decoder ordinal rules; these must not be conflated with search ranking.

## Is a frame-level metadata baseline informative for a single-source generation?

Potentially, but only as a narrow metadata floor. If a single-source generation contributes many frames/windows, the baseline can test whether timestamp, source/revision identity, window placement, or other permitted metadata alone retrieves judged-positive windows. It is informative only when candidates have comparable coverage and the same query/gold/judgment protocol as the semantic arm. It cannot establish cross-source discrimination, generalization across videos, or whether semantic similarity improves retrieval on a diverse corpus; one source also makes source identity constant and highly correlated neighboring frames can inflate apparent coverage. Interpret paired lift only as within-source evidence, report coverage/failures, and label the baseline construction and ranking artifact explicitly. The evaluator's `metadata-floor` identifier and paired metric provide a comparison slot, but source inspection alone does not establish that any specific baseline candidate generation is valid or informative.

## Verification and limits

Inspected the named implementation modules, targeted call sites, and relevant persistent-index test names. No tests or runtime query were run. No private/current ranking, real archive, model, index, or source media were inspected. This is a source-level audit, not runtime validation or a formal release decision. `graft ask` could not run because the `graft` executable is unavailable in this shell; both repository learning files were read directly.
