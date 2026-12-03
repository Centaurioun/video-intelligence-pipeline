# VIP T2d Metadata Filtering and T2c Reference Similarity Implementation Plan

> **Execution:** Root coordinator, inline in the isolated source snapshot. Keep one writer for the shared search engine and discovery service. Do not publish or replace the controlled branch until exclusive remote writer ownership is established.

**Goal:** Add pre-ranking metadata filtering and reference-based similar-moment/video retrieval through the existing persistent index and shared discovery boundary.

**Architecture:** Preserve text search and its existing callers. Add a validated MetadataFilter to DiscoveryRequest and a separate SimilarityRequest that accepts only an opaque candidate reference. Keep vectors internal; resolve a seed from the current reference store and rank against the same guarded generation, semantic space, and attestation view. Use real generated index fixtures and existing ranking/storage paths.

**Tech Stack:** Existing Python 3.14 runtime, pytest 9.2.0, NumPy 2.5.5, SQLite generation store. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-12-01-vip-ai-first-mcp-retrieval-design.md`; implementation constraints from VIP Goal 02 and Architect rulings VIP-G02-ADR-001, VIP-G02-ADR-002 and VIP-G02-ADR-003.

## Global Constraints

- Canonical input baseline: integration head `137fb38de6527ddfda81a7fef52f3676560322a2`; all source changes remain candidate-only in `the isolated candidate source snapshot`.
- First filter vocabulary: exact codec; inclusive min/max width and height; exact non-negative stream index. Reject unknown fields, booleans as integers, non-positive dimensions, empty codec and inverted ranges.
- Filter source/sample eligibility before candidate selection and top-k; preserve unfiltered behavior and the existing exact ranking order.
- Missing required metadata is explicit partial coverage; never count it as a verified negative or as a complete zero-match result.
- Similarity accepts only candidate_ref, mode and top_k. No raw vector, row id, locator, index path, or caller attestation.
- CLI similarity selects a bounded candidate rank from text discovery and uses its transient reference in the same invocation/context; no persisted/cross-process reference token.
- Resolve exact committed row identity and rank in one guarded generation view. Do not embed text/image or decode source media.
- Similar moment excludes the seed sample. Similar video excludes the seed occurrence and ranks the maximum eligible sample score per occurrence before the final video result bound.
- Preserve native PTS, rational timebase, selected stream, occurrence identity, exact tie ordering and duplicate-content occurrences. Do not compare unrelated raw PTS integers.
- Keep editing, model execution/downloads, private media, production operations and branch publication out of scope.
- Verification uses synthetic fixtures only. Existing pytest and NumPy installation must not be modified.

## Review Focus

1. Missing source/sample metadata: return any fully evaluated matches with explicit incomplete coverage; distinguish complete zero matches.
2. Invalid filter input: refuse before query execution and do not broaden the search.
3. Stale or incompatible candidate references: return a sanitized unavailable/error result without mixing generations or spaces.
4. Duplicate content at distinct verified occurrences: preserve each occurrence and exclude only the seed occurrence in video mode.
5. Equal cosine scores and rational native timing: preserve deterministic tie order without float-based PTS comparison.

---

### Task 0: Repair the existing synthetic occurrence fixture

**Files:**
- Modify: `tests/vip_fvs/integration/test_multi_source_retrieval.py`
- Test: `tests/vip_fvs/integration/test_multi_source_retrieval.py::test_verified_multi_occurrence_expansion_preserves_all_occurrences_in_stable_order`

**Interfaces:**
- Consumes: current `SourceManifestEntry.__post_init__` validation.
- Produces: a fixture with `occurrence_id` and `occurrence_identity_state="VERIFIED"` set together.

- [x] Set `occurrence_identity_state="VERIFIED"` in the existing dataclasses.replace call that adds occurrence_id.
- [x] Run the named test; it passed after the fixture's occurrence ID and identity state were made consistent.

### Task 1: Add the typed filter and pre-ranking eligibility path

**Files:**
- Modify: `experiments/persistent_local_index/search.py`
- Modify: `experiments/persistent_local_index/tests/test_search.py`
- Test: `experiments/persistent_local_index/tests/test_search.py`

**Interfaces:**
- Consumes: existing generation opening, active mask, metadata fetch and exact ranking helpers.
- Produces: frozen `MetadataFilter(codec: str | None = None, min_width: int | None = None, max_width: int | None = None, min_height: int | None = None, max_height: int | None = None, stream_index: int | None = None)`; frozen `MetadataFilterCoverage(state: Literal["COMPLETE", "PARTIAL"], evaluated_rows: int, unknown_rows: int)`; and frozen `FilteredSearchResult(hits: tuple[SearchHit | LocatedSearchHit, ...], coverage: MetadataFilterCoverage)`. Add `query_generation_filtered(...)` and `query_generation_with_locations_filtered(...)`, each returning `dict[str, FilteredSearchResult]`.

- [x] Add a RED test using a real synthetic generation; filtered high-score rows do not consume top_k.
- [x] Confirm initial API absence, then pass the synthetic filter regression after implementation.
- [x] Add validated SQL metadata selection and combine it with the active mask before exact candidate selection; leave unfiltered query unchanged.
- [x] Expose coverage state through shared discovery and CLI/MCP responses; generated-index regression returns valid matches with partial unknown coverage.
- [x] Run the complete persistent-index suite; 134 tests pass, including search, materialization, storage and source lifecycle.

### Task 2: Integrate filtering through the shared discovery and client surfaces

**Files:**
- Modify: `src/vip_fvs/semantic_index.py`
- Modify: `src/vip_fvs/multi_source_retrieval.py`
- Modify: `src/vip_fvs/discovery_service.py`
- Modify: `src/vip_fvs/cli.py`
- Modify: `src/vip_fvs/mcp_tools.py`
- Modify: `tests/vip_fvs/unit/test_discovery_service.py`
- Modify: `tests/vip_fvs/unit/test_mcp_tools.py`
- Modify: `tests/vip_fvs/integration/test_multi_source_cli.py`
- Test: above tests plus `tests/vip_fvs/integration/test_multi_source_retrieval.py`

**Interfaces:**
- Consumes: Task 1 MetadataFilter and FilteredSearchResult.
- Produces: additive `DiscoveryRequest.metadata_filter: MetadataFilter | None = None`; `DiscoveryResult.metadata_filter_state: Literal["COMPLETE", "PARTIAL", "NOT_APPLICABLE"] = "NOT_APPLICABLE"` and `DiscoveryResult.metadata_unknown_rows: int = 0`; `--codec`, `--min-width`, `--max-width`, `--min-height`, `--max-height`, `--stream-index` flags on `query-multi`; MCP search accepts one `metadata_filter` object with only those six keys. Existing positional `DiscoveryRequest(query, top_k)` and unfiltered responses remain compatible.

- [x] Add service and MCP tests for filter coverage, typed inputs, unknown filters, response shaping and duplicate occurrence attribution. Some cases were added after the implementation, so RED-first evidence is incomplete.
- [x] Wire typed filter through the existing engine and shared discovery path; preserve sanitized errors and candidate_ref registration.
- [ ] Complete end-to-end CLI integration. One test passes; generated workflow stops during existing fixture setup because `jsonschema` is unavailable. Dependencies were not installed.

### Task 3: Add guarded reference-vector similarity to the persistent engine

**Files:**
- Modify: `experiments/persistent_local_index/search.py`
- Modify: `experiments/persistent_local_index/tests/test_search.py`
- Modify: `experiments/persistent_local_index/tests/test_search_materialization.py`
- Test: those persistent-index tests

**Interfaces:**
- Consumes: existing attested generation opening, committed vector matrix, source metadata validation and deterministic ordering.
- Produces: `query_generation_similar(..., seed_row_id: int, mode: Literal["MOMENT", "VIDEO"], top_k: int, expected_attestation_sha256: str | None) -> tuple[LocatedSearchHit, ...]`. The internal shared-service binding carries row_id, source digest, stream, PTS/timebase, generation_id and space_id; row id is never public. The method returns the seed's content candidates, while shared occurrence attribution excludes the seed occurrence so duplicate-content occurrences remain eligible.

- [x] Add and pass a generated-index MOMENT test for stored-vector use and exact seed-row exclusion.
- [x] Add generated-index cases for inactive/out-of-range seed rows, stored-vector ranking, seed exclusion, VIDEO best sample per content and duplicate content locations.
- [ ] Schema-v2 attestation mismatch and exact wrong-generation/space adversarial fixtures remain unverified because no trustworthy attested generated fixture was available in this snapshot.
- [x] Retrieve and rank stored vectors through the guarded generation path; no embedding or media decoding is used.
- [x] Implement MOMENT and VIDEO ranking primitives; shared service expands verified occurrences and applies VIDEO bounds after occurrence aggregation.
- [x] Run the full persistent-index suite: 134 passed.

### Task 4: Add typed similarity through shared discovery, CLI and MCP

**Files:**
- Modify: `src/vip_fvs/semantic_index.py`
- Modify: `src/vip_fvs/multi_source_retrieval.py`
- Modify: `src/vip_fvs/discovery_service.py`
- Modify: `src/vip_fvs/cli.py`
- Modify: `src/vip_fvs/mcp_tools.py`
- Modify: `tests/vip_fvs/unit/test_discovery_service.py`
- Modify: `tests/vip_fvs/unit/test_mcp_tools.py`
- Modify: `tests/vip_fvs/integration/test_multi_source_cli.py`
- Test: above tests and retrieval integration tests

**Interfaces:**
- Consumes: Task 3 query_generation_similar and Task 1 public candidate bindings.
- Produces: `SimilarityMode(str, Enum)` values MOMENT and VIDEO; frozen `SimilarityRequest(candidate_ref: str, mode: SimilarityMode, top_k: int = 5)`; shared `discover_similar(request, *, context) -> DiscoveryResult`. Similarity responses carry `operation="SIMILARITY"`, `similarity_mode`, and `seed_candidate_ref`; their candidate `query` is `None`, while text-search candidate query strings remain unchanged.

- [x] Add service/client tests for unknown/stale references, missing identity, occurrence preservation, seed exclusion and post-expansion bounds. Exact schema-v2 attestation failure coverage remains open.
- [x] Add context-scoped candidate_ref resolution, generation/space checks, typed similarity service, MCP handler and bounded same-invocation `similar-multi` CLI flow.
- [x] Aggregate VIDEO by verified occurrence before final result bounds; stored vectors are used without embedding.
- [x] Run focused VIP discovery/retrieval/MCP/engine/CLI-helper suite: 61 passed and 13 subtests passed.
- [ ] End-to-end CLI integration remains blocked at fixture import by missing `jsonschema`; native MCP protocol is untested.

### Task 5: Review and exact-snapshot verification

**Files:**
- Inspect: all source and test files above plus the applicable existing synthetic workflow selectors.
- Record: isolated snapshot execution ledger and blob manifest; no canonical repository or remote write.

- [x] Verify copied/modified source files against the exact integration-head tree and record base plus candidate blob identities in `source-blob-manifest.json`.
- [x] Audit relevant callers and fixtures for filter, similarity, discovery and client surfaces.
- [x] Run complete persistent-index suite and focused VIP tests; results are recorded below.
- [x] Inspect applicable workflow selectors; none explicitly runs the newly touched search/discovery/MCP/similar-CLI paths. No hosted workflow run was claimed.
- [x] Complete coordinator self-review; this was not independent review. No publication or PR mutation occurred.

## Architect rulings and execution evidence

- VIP-G02-ADR-001: accepted isolated candidate preparation; no local Git recovery; remote publication requires exclusive writer ownership.
- VIP-G02-ADR-002: approved additive filter and opaque-reference similarity contracts and TDD implementation.
- VIP-G02-ADR-003: approved single-invocation CLI seed-rank flow; persistent sessions deferred.
- Baseline after completing focused dependency closure: persistent index 129 passed; VIP retrieval + discovery 35 passed and 7 subtests passed; named fixture repair passed.
- Candidate work: typed metadata filter and pre-ranking mask; coverage counts; CLI/MCP filter paths; context-scoped similarity service, MCP handler and `similar-multi` invocation.
- Verification: persistent-index suite 134 passed; VIP retrieval/discovery/MCP/engine/CLI-helper suite 61 passed with 13 subtests; compileall passed. Generated-index tests cover pre-top-k filtering, partial coverage, MOMENT seed exclusion and VIDEO content/occurrence ranking.
- Remaining: CLI integration has one pass and one failure at existing fixture setup because `jsonschema` is unavailable; schema-v2 attestation adversarial cases, native MCP protocol, independent review and hosted CI remain unverified. No dependency installation occurred.
- Exact CLI source dependencies were fetched from the pinned checkpoint into the isolated snapshot only.
- Graft is not available in the execution environment; targeted source reads were used instead. No graft token-savings tally applies.

## Execution boundary

This plan is approved by VIP-G02-ADR-002. It covers T2d/T2c only. Source revision and native-time filter fields, T2b interval construction, new model/dependency installation, real data, native MCP protocol qualification, UI implementation and remote publication remain outside this plan.
