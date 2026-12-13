# R279 Multi-Source Retrieval Architecture Preparation

**Status:** `READ_ONLY_PREPARATION_COMPLETE`  
**Prepared at:** `edfa890df3031e1e64f9c2b5acf5024ab3862aec`  
**Implementation/inference authority:** none

This proposal uses controller-read repository inspection, then an independent read-only architectural critique. It does not claim delegated native-root research; native root `01a26d43-4810-7bc1-b626-0ef97484fac3` stopped before source inspection because effective model/reasoning settings could not be verified. No inference or source-media workload was run.

## Six-cycle decision refinement

### 1. Evidence and intent

The product objective is useful multi-source natural-language retrieval with source attribution, reusable local indexing, persistent generations and deterministic native temporal results. The existing product requirements prefer local-first shared retrieval and do not authorize adding an architecture layer just to enable theoretical cross-generation search.

- `src/vip_fvs/multi_source_index.py:index_multi_source_manifest` accepts one explicit manifest, index root and semantic space. It processes entries through the existing engine operation, records each source outcome, and binds the manifest to a generation/space only after all entries are accepted (`:401–439`, `:450–552`).
- `src/vip_fvs/multi_source_retrieval.py:retrieve_multi_source` accepts one manifest, root, runtime, semantic space and generation spec, verifies space/runtime and manifest/generation binding, then submits all query texts in one `query_multi_locations` call (`:252–345`). It preserves source revision, content, exact path and digest, generation/space, occurrence, stream, inventory and source-native PTS/timebase provenance in results.
- `experiments/persistent_local_index/search.py:_query_generation_with_locations_locked` embeds the complete query list once and ranks rows from one opened generation (`:1452–1518`). This supports reuse of one query embedding batch across sources already represented in that compatible generation.
- `MultiSourceManifest` requires canonical entry order and unique revision IDs and exact locators; schema v1.1 also requires verified unique occurrence IDs (`src/vip_fvs/source_adapter.py:427–458`). Hit binding uses exact locator and byte digest; it intentionally does not normalize paths (`multi_source_retrieval.py:135–164`).
- Multi-source index results preserve per-source `INDEXED`/failure outcomes, but completed manifest publication occurs only when every result has an accepted disposition and no error (`multi_source_index.py:450–552`). This is an all-or-nothing searchable snapshot today.
- The Personal Local query authorization names one `generation_id`, one `revision_id`, and `query_budget == 1` (`src/vip_fvs/personal_local_search.py:257–324`). Preparation verifies the path is exactly that generation/revision (`:211–239`). Its execution boundary therefore does not authorize multi-source aggregate search by composing transport adapters.
- In the verified multi-occurrence retrieval path, candidate sorting is deterministic: descending score, source digest, rational source time, revision, exact path, then row ID (`multi_source_retrieval.py:241–249`, `:449–563`). That ranking is coherent within the one generation’s score space; the code does not calibrate scores from separate generations.

### 2. Alternatives and rejected approaches

**Preferred first path:** use one explicit immutable manifest and one shared generation for sources compatible with the same checked semantic space/runtime. Reuse existing persistence, indexing, query embedding and source-binding behavior. This provides a true global top-k in one score space and avoids repeating query encoding across per-source indexes.

**Separate generation per video/source:** retain as a future option only if measured source lifecycle/update costs or incompatible representation spaces require it. It introduces unresolved encoder reuse, score calibration, cross-generation top-k and snapshot completeness. Current implementation does not show that these costs are necessary.

**New vector database or parallel retrieval engine:** reject for the current frontier. Existing persistence already indexes manifest entries into a shared generation and supports multi-location querying. A second engine would duplicate responsibilities without evidence of a product blocker.

**Partial-success searchable generations:** keep current all-or-nothing publication for now. Partial failures are observable per entry, but exposing a successful subset as a valid library snapshot would require explicit completeness and aggregate budget semantics. No demonstrated requirement currently justifies weakening snapshot publication.

### 3. Assumptions, invariants and authority

- Sources included in one shared generation must be compatible with the exact checked semantic space and runtime; same embedding dimension alone is not evidence of score compatibility.
- A manifest digest and generation/space binding identify one membership snapshot. Membership changes must create a separately identified snapshot/generation, not silently mutate the old identity.
- Source bytes remain immutable. Candidate identity remains occurrence/revision/source digest plus native PTS/timebase and verified stream attribution where available.
- The current one-generation retrieval path does not imply cross-generation score comparability.
- Existing Personal Local single-generation, single-revision and one-query authority remains binding. Adapter composition cannot extend it.
- This is planning evidence only. It authorizes no source changes, index execution, model loading or inference, new source access, new dependency, provider use or Gate/production action.

### 4. Dependencies, ownership, interfaces and tests

The smallest justified next task is a read-only Personal Local multi-source query contract decision, before implementation. It should name:

1. Library membership semantics (user-curated immutable snapshot versus query-time subset).
2. One-generation compatibility requirements and how membership additions/removals publish a successor generation.
3. All-or-nothing versus explicit incomplete-result behavior; current evidence favors all-or-nothing.
4. Aggregate authorization fields: manifest/generation commitment, source-count cap, query-count semantics, deadline and total resource ceilings, runtime/model identity and expiry/replay handling.
5. Stable global ordering, preserving existing score ordering and tie-breaks within the same generation, plus exact occurrence/revision/source-native temporal provenance.

If approved, the first implementation should adapt the existing Personal Local authorization/session boundary to a one-manifest, one-generation query. It should not create a generation merger. Minimum synthetic verification should prove one query batch is encoded once, global top-k spans multiple manifest entries, deterministic ties, exact source/occurrence/PTS/timebase binding, refusal of a changed manifest/generation, refusal of incompatible spaces/runtimes, aggregate budget enforcement, and the existing all-or-nothing behavior when one source fails. The exact paths and test set should be assigned after contract approval.

### 5. Adversarial failure and recovery analysis

- **Embedding-space drift:** reject before querying unless the exact checked runtime and generation spec agree. Do not infer compatibility from dimensions or matching display names.
- **Changed or missing source after manifest creation:** the existing indexing preflight and exact digest binding should refuse the source; no partial generation should become queryable under the complete manifest identity.
- **Duplicate content at distinct locations:** preserve distinct occurrence identities; do not collapse by content digest or normalize exact path strings.
- **One source fails during batch indexing:** preserve the entry-level error and do not publish the complete manifest binding; retry must use an explicit valid successor attempt/snapshot rather than silently treating partial data as complete.
- **Cross-generation raw scores:** do not merge as a global rank until a future measured/contracted calibration method exists.
- **Budget exhaustion/expired authorization:** fail closed before loader entry or result publication; record consumed query/attempt state and do not refund authorization merely because later work failed.
- **Native time or stream evidence missing:** preserve `UNESTABLISHED`/`NOT_RECORDED` and point-locator semantics; never synthesize frame accuracy or interval boundaries.

### 6. Integration, verification and stop conditions

Independent critique agrees that the current architecture supports one shared compatible generation, a single query-batch encoding, global within-generation ranking and exact manifest provenance; it also confirms the Personal Local authorization limitation and all-or-nothing publication behavior. It found no evidence that separate generations or a new store are needed now.

**Stop condition:** request a bounded product-contract/implementation release only after the membership, completeness and aggregate Personal Local authorization choices above are settled. If user-facing requirements need unrelated per-source generations, park global merged ranking until score comparability is demonstrated. No implementation or inference should begin from this preparation alone.

## Independent critique provenance

Read-only critique was returned by a GPT-6 Luna Medium Software Architect subagent. It confirmed the source-path evidence and challenged cross-generation score merging, while recommending a one-generation Personal Local contract as the smallest next step. This critique is independent architecture review evidence, not Architect approval or implementation authorization.
