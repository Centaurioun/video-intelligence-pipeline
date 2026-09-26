# Persistent index candidate survey

## Identity and basis

- Survey lane: `PERSISTENT-INDEX`.
- Assigned base: `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- Worktree branch: `survey/ccv1-persistent-index`.
- Start sync: local HEAD, `origin/main`, and assigned base all equaled `72c71b7474968fa2dc88ecf9145489226a4cc986`; `git fetch --prune origin` completed; worktree was clean.
- This is a read-only survey of product candidates. No product code, tests, media, models, or providers were run or changed.

## Candidate chronology and classification

| Candidate | Exact evidence head | Classification | What it contains / status |
|---|---|---|---|
| Persistent index experiment | `93f5d362091555937bf00ed221bb8dc24d656573` (`experiment/persistent-local-semantic-index-v1`) | Historical experimental implementation | Complete isolated package, SQLite lifecycle + append-only float32 vectors, committed-prefix recovery, one-pass measured PTS sampling, exact cosine query, lifecycle tests. Ledger reports 180 tests and Attempt-4 exact-query optimization. Historical branch remains reachable and must not be mistaken for current mainline. |
| FVS integration on main | `4c4d224a` (integration commit; current assigned mainline continues through `72c71b74`) | Current mainline baseline | Imports persistent-index closure and adds FVS adapters/CLI/model support. FVS lane B records byte-for-byte import of selected files from `93f5d362`; lane P records 138 passed/10 skipped for runnable subset, with earlier collection missing `cli.py` and `embedding.py` before the later pilot restoration. Mainline includes those modules. |
| Local semantic pilot lineage | `b1784038e3f5a3e648ce5c8d5470c41fd286e2a9` (historical pilot head, per current handoff) | Historical evidence, partly reconciled | One-file authorized local pilot and real-loader integration. Cert-B identified a processor/revision identity TOCTOU in an earlier candidate loader; later local-pilot reconciliation records bounded pass. Do not generalize pilot results to archive quality or runtime egress denial. |
| Root-K semantic + multisource operational closure | Code terminal `ba4e0f84d957c048fd77f6b48e32506fd5975b73`; branch terminal/handoff `0c76c8fc7bc59985da4ab732fd64b9b3305cec9f` (`execution/software-architecture-completion-20260925-v1/root-k-semantic-multisource-closure`) | Newest execution candidate; not integrated into assigned main | Based exactly on assigned base. Ports current semantic/multisource surfaces, fixes 13 confirmed operational defects, then adds adversarial tests converting repaired-defect pins to mandatory assertions. Handoff calls for downstream Root-L substrate binding and names public interface digest `ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`. |

Root-K reports remote durability at its own branch head, but it is not `origin/main` and is not present in the assigned mainline. Treat it as an execution candidate requiring parent disposition, not as accepted mainline code. The terminal handoff explicitly distinguishes the code terminal (`ba4e0f84`) from the durable-state-only handoff commit (`0c76c8fc`).

## Lifecycle and API overlap

- The original experiment package owns semantic-space/generation identity, source discovery and digest lifecycle, SQLite schema/commit authority, contiguous vector append, crash-tail reconciliation, thumbnails, exact query and query-time purity.
- Root-K extends that substrate through `vip_fvs` orchestration: multi-source policy checks, revision/location binding, per-source resume/failure accounting, retrieval provenance, CLI summaries, and adapter behavior. Its `storage.py` schema adds `source_location_path`; query hits resolve revision and path from the producing location; indexing reports post-commit thumbnail publication loss as an indexed result with explicit error.
- Existing upstream overlap is Gate-0 source identity/policy/inventory (`SourceBinding`, `PolicyDecision`, `require_allow`) and FVS real-source/probe/refinement interfaces. Root-K records no safe synthetic authority bridge from Root-G real-source preparation into its Gate-0-bound coordinator: DEF-8 is HIGH and requires an owner-visible contract delta. It also records a revision-ID domain mismatch (DEF-9). Do not resolve either by inventing Gate-0 authority or silently broadening identity syntax.
- Root-K's coordinator and public records are shared surfaces for a later reliability layer: `run_multi_source`, `MultiSourceResult`, source dispositions, `recheck_source_policy`, indexer lifecycle functions, `WriterLock`, append/reconcile primitives, and `query_generation`. Handoff says downstream work must preserve these signatures, result accounting and error codes, and bind both exact K code SHA and interface digest.

## Evidence-backed fixes and remaining problems

Root-K's defect register records D-K-1 through D-K-13 as repaired, including revision loss/alias attribution, pre-K generation query errors, changed-path revision conflicts, per-source failure isolation, SQLite errors escaping CLI summary handling, top-k validation, location provenance, duplicate digest handling, and policy/source rechecks. Its post-repair verification record reports 912 passed, 10 skipped, 12 xfailed whole-tree; K-owned suites 212 passed/10 skipped; falsification suite 103 passed/12 xfailed. These are recorded run results, not rerun in this survey.

The 12 strict xfails are not generic skips; their markers intentionally pin known conditions. The Root-K handoff classifies these residuals:

- **Lifecycle/recovery:** DEF-4 is the highest-priority residual: generation manifest/database/schema creation occurs before `WriterLock`, so a lock-refused writer may already create generation state. No corruption was demonstrated. DEF-5 leaves orphan directories on sibling-space refusal. DEF-6 does not regenerate thumbnails lost after commit. Strict xfail evidence also covers crash-window stale digest activity, thumbnail recovery, and generation creation before locking.
- **Multi-source integrity:** strict xfails pin legacy-generation read failure before schema migration, policy/inventory provenance being restamped from the current request on unchanged resume (DEF-11), and post-loop failure discarding a previously successful sibling result. DEF-8/9 remain cross-root contract/identity issues. The handoff says source hashing is whole-file in memory and archive-scale streaming is unmeasured/deferred.
- **CLI/source identity:** strict xfails pin argparse errors producing no JSON document and relative source paths resolving against CWD rather than manifest directory (DEF-2/3). These refusals are nonzero/safe, but the path behavior can bind different bytes under the same logical revision depending on CWD.
- **Other strict pins:** a source-lifecycle test comment marks F5-07 as fixed yet still decorates the case `xfail(strict=True)`; this contradicts the stated repair and should be adjudicated from current test execution before interpreting it as a live product defect. Two index-layer xfails concern pre-migration revision-column diagnostics and accepting an empty query string. The terminal handoff classifies top-k bool/query handling at coordinator/API boundaries as low-severity or unreachable, while query_generation itself now rejects bool.
- **Efficacy gaps:** pre-repair mutation tests showed substantial unpinned claims. Later Root-K adversarial tests and the whole-tree run improve evidence, but the terminal handoff still lists weak coverage for some disposition/error-accounting branches and in-scope candidate-selection mutation. Do not call all contracts mutation-pinned.
- **Hermeticity:** current local-only structural controls and pilot evidence exist, but OS/process egress denial remains `NOT_OBSERVED`; no evidence here establishes OS-level hermeticity. Real local model/runtime embedding tests were not run in Root-K because the five tests require `torch`; `PROB-SEMCORE-PYTORCH-TEST-RUNTIME` is inherited/deferred, and the package embedding module is non-K-owned.

The earlier prototype's documented last-location deletion gap remains a distinct v1 lifecycle limitation: no deletion command exists, and a last reference removed without indexing another source is not reconciled. Do not confuse that old CLI-unreachable gap with Root-K's newer lifecycle fixes or strict xfail cases.

## Convergence implications

1. Use Root-K code terminal `ba4e0f84` as the exact semantic/multisource candidate when comparing subsequent reliability work; use `0c76c8fc` only as its durable terminal handoff head.
2. Preserve Gate-0/FVS contracts and the experimental index's measured-PTS/exact-search behavior. Review K's intentional API/schema deltas before integrating, particularly persisted location provenance and source/policy identity.
3. Keep strict xfails and inherited runtime skips visible as unresolved evidence. The parent should adjudicate the stale “fixed but still xfailed” pin and decide whether DEF-4 is accepted as the primary reliability frontier.
4. Do not promote experimental performance, one-file pilot quality, or local configuration into archive-scale, Gate-promotion, or OS-level offline claims.

## Evidence pointers

- `docs/INDEX.md` experimental vertical-slice section and persistent-index record links.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-evidence.md`.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md`.
- `docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md`.
- `docs/agent-runs/run-20260921-functional-vertical-slice-milestone/lanes/B.md`, `L.md`, and `P.md`.
- Root-K branch `.orchestration/software-architecture-completion-20260925-v1/goals/root-k/handoff.json`, `defect_register.json`, and `lanes/v2_test_efficacy.json` at the exact heads above.
- Root-K strict xfails in `tests/vip_fvs/adversarial/test_k_{cli_falsify,multisource_falsify,resume_determinism,semantic_lifecycle_falsify}.py`.
