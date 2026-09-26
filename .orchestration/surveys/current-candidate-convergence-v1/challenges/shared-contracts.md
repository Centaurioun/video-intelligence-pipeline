# Goal C challenge: shared contract convergence

**Lane:** `SHARED-CONTRACTS`
**Base:** `4d0b01b075a47cb3b012b3af6a91d1ae3ac3961e`
**Branch:** `challenge/ccv1-shared-contracts`
**Scope:** challenge whether pairwise convergence accounts for all shared API/schema/CLI/storage/source-resolution/receipt/provenance/evidence/temporal producers and consumers across the named candidate lineages. Read-only code/ref inspection; this memo is the only authorized change. No tests run.

## Finding

Pairwise path overlap is a useful conflict detector, but it undercounts shared-contract dependencies when producer and consumer are in different modules, a schema is consumed by a subset validator, a receipt API has multiple callers, or a persisted field changes lifecycle semantics without changing a public signature. The convergence record should carry explicit producer → persisted representation → consumer/verifier → receipt/claimability edges with exact candidate SHA and disposition. A path intersection or matching signature is not enough to show contract convergence.

## Specific omissions / unresolved edges

### 1. Gate-3 schema constraints do not all reach their runtime consumer

Root-M's terminal handoff records `M-DELTA-05`: `src/gate3/schema_subset.py:26-51` ignores `$ref`, `anyOf`, `pattern`, and `maxLength`, leaving constraints in four schemas as no-ops; it notes that `human_decision.json` became load-bearing and its `$ref`-free coupling is enforced. It also records `M-DELTA-06`: 11 repository references point to absent Gate-3 runner/verifier/receipt/docs/schema/test surfaces (including `scripts/verify-gate3.py`, `scripts/make-gate3-receipt.py`, and `schemas/gate3`). These are not ordinary path conflicts: the producer can emit a schema-valid-looking artifact while the runtime consumer applies only a subset, and some named downstream consumers do not exist on that candidate. Keep each schema constraint and each named consumer as an explicit edge; label absent surfaces `NOT_OBSERVED`, not “covered” by Root-M completion. Evidence: Root-M candidate `b6265e3d758b7d66937852165f7432f78b22a170`, `.orchestration/software-architecture-completion-20260925-v1/goals/root-m/handoff.json`, fields `PRODUCED_CONTRACT_DELTAS` M-DELTA-05/06.

### 2. Receipt capability and receipt call-site wiring are separate convergence items

Root-M records authoritative-subject binding in Gate-3 receipt construction, but its handoff marks Root-N wiring `FROZEN_PENDING_ROOT_N` and identifies another unmodified functional-prototype caller. `gate3-editorial.md` §“Root-M produced deltas” separately states that `EditPlanRevision` in `src/gate3/plan.py` remains an independent produced delta (M-DELTA-01); Root-M's `src/vip_fvs/editorial_plan.py` fresh-construction check is not equivalent to the Gate-3 predicate or Root-G REAL-plan rule. Thus at least three edges must be adjudicated separately: receipt constructor → coordinator call site; receipt constructor → preserved prototype caller; and decision/revision binding → each plan API. Count only wired, exact-subject consumers as converged. Evidence: `b6265e3d...` handoff fields `PRODUCED_CONTRACT_DELTAS` M-DELTA-01/02 and `gate3-editorial.md:22-24`; exact call-site and rule symbols above.

### 3. Root-K persistence adds a reader/writer and provenance-restamping contract beyond API overlap

Root-K `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` changes `experiments/persistent_local_index/storage.py` by adding nullable `samples.source_location_path` with writable-open migration. This field is distinct from `source_locations.source_revision_id`; query hits resolve revision/path from the producing location. That adds a persisted writer → migration → read-only query compatibility → hit-projection chain, not merely an overlap with semantic-core's `index_local_semantic` / `search_local_semantic` signatures. More critically, Root-K `DEF-11` pins `SKIPPED_UNCHANGED` resume restamping persisted producing policy/inventory references from the current request. A convergence table should expose persisted provenance owner/time and define whether an unchanged row retains original producer authorization or gets a new one; signatures and row-level location identity do not answer that. Existing `persistent-index.md:24-38` and `semantic-core.md:30-43,54-57` mention the details, but the cross-branch pairwise matrix should include them as unresolved persisted-contract edges rather than treating shared API signatures as sufficient evidence.

### 4. Multi-source input resolution has separate CLI, policy-scope, and receipt identities

At the Gate-0/VIP-FVS boundary, `inventory_source` is single-source while `gate0.inventory.build_inventory` accepts multiple occurrences only when authorization `revision_scope` exactly equals their ordered revisions; Root-K `run_multi_source` and directory-capable index discovery do not make those scopes equivalent. Persistent-index lineage also records relative source paths resolving against CWD rather than manifest directory (`DEF-2`), and argparse errors without JSON summaries; these are source-resolution/output contracts even when the underlying operation safely returns nonzero. Multi-source convergence therefore needs an explicit resolution base (CLI CWD vs manifest root), ordered occurrence/revision mapping, per-source policy decision identity, generation identity, and run/attempt receipt mapping. Keep the Root-K directory-discovery capability distinct from an authorized multi-source batch contract. Evidence: `multisource.md` “Existing contract shape and gap”; `persistent-index.md:35-38`; Root-K handoff refs in `semantic-core.md:16,34`.

### 5. Temporal domain normalization is still a schema and consumer issue

The temporal lane correctly identifies lowercase canonical domains (`semantic_seconds`, `source_pts`, `source_frame`, `timeline_time`, `rendered_output`) versus Gate-0 uppercase label domains (`SOURCE_PTS`, `NORMALIZED_PTS`, `TIMELINE`, `TECHNICAL_WINDOW`), plus the `labels.py` default of `SOURCE_PTS`, `1/1`, and `semantic-interval`. The gap is broader than an enum mismatch: annotation producer defaults, serialized schema, matcher interpretation, VIP-FVS locator adapter, and Gate-3 byte-bound remeasurement each consume the numeric value under different authority assumptions. The eventual convergence relation must record domain mapping/version and precision per producer/consumer edge; integer/rational shape does not establish equivalence. `semantic_seconds` → source PTS is not a cast, and indexed locator PTS is not a measured interval endpoint. Evidence: `temporal-evidence.md` “Specific seams / conflict risks” items 1–4 and its Evidence references.

## Pairwise matrix adjustment

Add a contract-edge inventory alongside any path-pair matrix, with rows for (a) artifact/schema producer, (b) durable form and version/migration, (c) every executable reader/verifier/receipt/call site, (d) authority/evidence interpretation, (e) candidate SHA and actual tested SHA, and (f) disposition (`wired`, `produced-delta`, `absent`, `unverified`). Require each edge to have an owner and exact source symbol or schema pointer. This catches the omissions above without conflating an unchanged public signature, an absent referenced script, or a passing upstream suite with downstream acceptance.

## Frozen protocol boundary

The supplied survey evidence does not identify which “Chapter 2” protocol artifact or a separately frozen “2B” unit is in scope; that identity is `NOT_OBSERVED` in this lane. Do not activate 2B or reinterpret its frozen contract based on this challenge. If the parent convergence inventory maps a Chapter-2/2B producer or consumer, first record its exact frozen artifact, SHA, and referenced symbols, then add only the corresponding read-only contract edge here. The repository orchestration protocol requires frozen shared-contract references before dispatch (`docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md:135`), which supports carrying the identity explicitly, not guessing it.

## Limits

Findings above are based on the recorded survey memos and the cited candidate handoff/ref identities. No candidate code was changed, no tests or runtime behavior were executed, and no conclusion here accepts or promotes a branch. Missing call-site presence at a cited candidate remains a static observation, not proof about other refs or current worktree liveness.
