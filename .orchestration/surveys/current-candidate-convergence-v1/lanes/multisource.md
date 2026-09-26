# Candidate convergence lane: multi-source operational path

## Snapshot

- Survey base: `72c71b7474968fa2dc88ecf9145489226a4cc986` (`origin/main` at this lane's fetch); lane branch `survey/ccv1-multisource` was clean before this memo.
- Current accepted FVS evidence is the bounded local/synthetic vertical-slice lineage, not a multi-source milestone. The mainline integration audit names candidate `2c4f4cae49c24e25485bbf4e76974c12c12b0d87`; project handoff preserves the real-source preview as local, non-production and explicitly not archive-scale.
- Prior portfolio packet `goal-20260924-multisource-path` is `PARKED_UPSTREAM`, with hard dependency on a stable semantic-core lifecycle/API outcome and exact accepted milestone SHA. Packet: `.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260924-multisource-path/task-packet.json` in the semantic-core candidate worktrees. Its root was `NOT_MATERIALIZED`; it has no assigned execution head.
- No multi-source implementation/receipt is present on this survey base. Multi-source archive behavior, incremental update/resume through VIP-FVS, and end-to-end multi-source provenance remain `NOT_OBSERVED`.

## Existing contract shape and gap

- `src/vip_fvs/source_adapter.py` exposes `inventory_source(...) -> SourceBinding` for one local file and one logical revision. It requires an already-issued `PolicyDecision`, hashes the source read-only, and keeps `revision_id` distinct from the byte digest. There is no batch adapter or durable run-level source manifest API here.
- Gate-0 `src/gate0/inventory.py::build_inventory` accepts multiple `SourceOccurrence`s, but requires unique revision IDs and an authorization whose `revision_scope` exactly equals their ordered revisions. `inventory_source` currently invokes its inventory boundary with a single occurrence. A deterministic multi-source coordinator must preserve these exact scope checks rather than widening policy or inventing per-source authorization.
- `src/vip_fvs/retrieval_adapter.py::retrieve` accepts one binding, calls `index_inputs` with its one `source_path`, and then queries one generation. The visible API is single-input despite the lower-level indexer's directory discovery support. `src/vip_fvs/coordinator.py::SyntheticVerticalSliceServices.run` similarly inventories and retrieves a single source and persists a synthetic-only receipt. CLI/coordinator work would need stable lifecycle operations and source-to-revision mapping, not just replacing a file path with a directory.
- The persistent indexer already has deterministic directory discovery, a one-writer invocation lock, per-source commit/resume, and digest-based skip/reuse behavior. Those behaviors establish reusable lower-level machinery, but by themselves do not establish authorized multi-source inventory, revision attribution, or a VIP-FVS run receipt covering the selected source set.
- Temporal boundaries remain separate: retrieval candidates are semantic evidence and non-binding; exact edit intervals require source-native measured PTS/timebase evidence. Do not imply a semantic timestamp is a frame-accurate cut.

## Candidate branches and shared-surface convergence

The following sibling candidate worktrees were clean when inspected; their heads are local code candidates, not parent-accepted milestones, and no remote tracking branch was shown:

| Candidate | Exact HEAD | Relevant changed paths | Relation |
|---|---|---|---|
| `codex/semcore-index-core` at `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/semantic-core-index-core` | `763365565811e64f88d9c916b34d994fb156560d` | `experiments/persistent_local_index/{indexer,search,storage}.py` and tests | Adds source revision attribution to indexed locations/search and rejects one revision ID for a directory input. This is a direct lifecycle/data-contract dependency for multi-source revision mapping. |
| `codex/semcore-vip-api` at `/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/semantic-core-vip-api` | `00093fe1af92733554cffa05dd259877080f0cf5` | `src/vip_fvs/{local_semantic,retrieval_adapter}.py`, tests | Adds product-facing local semantic/index lifecycle API. `retrieval_adapter.py` and `tests/vip_fvs/` overlap the multisource packet's broad test ownership; coordinator/source-adapter/CLI remain outside this diff. |

Both branches derive from portfolio bootstrap `62a32680` / anchor `b54f6e2d19cb8b080477669705c115865553034c`. They are separate candidate heads and must not be treated as integrated with one another or with survey base. At the observed snapshot, the semantic-core packet handoff was `PREPARED_NOT_LAUNCHED`, open problem IDs empty; its index-core and VIP API commits exist but acceptance disposition and an accepted semantic-core milestone SHA were not observed. The portfolio open-problems registry lists no open IDs. No active process state was independently observable; clean worktree status only establishes no uncommitted file edits at inspection.

## Convergence recommendation

Keep multisource parked until semantic-core disposition supplies one exact accepted API/lifecycle head and specifies: per-source logical revision propagation; input-set / generation identity; deterministic directory-vs-explicit-file behavior; restart semantics; and receipt/provenance returns. Then launch multisource from that exact head. Its exclusive source adapter/coordinator/CLI paths can remain separate, but retrieval and tests must be partitioned around the accepted API contract: do not concurrently write `src/vip_fvs/retrieval_adapter.py` or overlapping `tests/vip_fvs` files.

Expected dependency is a convergence handshake, not a merge of the two semantic-core branches. If accepted API continues to take one `source_revision_id` and rejects directory inputs with that value, multisource needs a batch per-location revision interface or explicit binding list before it can meet the packet acceptance outcome. Keep source identity/revision, run/attempt, policy, evidence state and artifact provenance explicit. No source rewriting, canonicalization, exclusion, provider/model activity, protected/archive media, or production export is implied.

## Deferred problems / limits

- No numbered open Problem IDs were present in the inspected packet/registry; this is a missing accepted milestone dependency, not a registered implementation Problem.
- `inventory_source` is a one-source API; multi-source batching/policy-envelope semantics are not implemented on survey base.
- `retrieve` is one-binding oriented. Directory indexing does not by itself bind each path to its Gate-0 revision/policy provenance.
- Semantic-core interfaces are unaccepted and have exact path/test overlap with the planned multisource lane; concurrency against these shared surfaces is unsafe until disposition.
- No tests were run in this read-only survey lane. Existing test evidence is cited only from the preserved lane/run records.
