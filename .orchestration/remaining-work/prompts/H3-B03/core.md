# H3-B03 — Frozen Core h3-b03-core-v1.0.0

This is the launch-stable H1-B task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved model identity, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- the exact evidence/code refs below

Repository/Git evidence wins over chat memory. Historical experiment evidence describes accepted behavior; this H3 must not silently upgrade it to archive-scale, production, provider, benchmark-winner, or Gate-promotion evidence.

## Goal

Freeze Attempt-4 exact search/materialization behavior as a stable engine contract while preserving exact ranking/provenance semantics and bounded metadata construction.

## Required deliverables

- Preserve exact_top_k_indexed equivalence with exact_top_k for scores, deterministic ordering, inactive-row exclusion, tie order, and boundary-tie expansion.
- Preserve compact active-row-mask loading and metadata fetch only for the union of returnable candidate row IDs; do not restore all-row SampleMeta/SearchHit materialization.
- Preserve query-generation fail-closed semantic/generation compatibility and read-only committed-prefix behavior.
- Pin query purity: no source-media open/decode, FFmpeg/ffprobe, image re-embedding, or index mutation on the query path.
- Keep the architecture local-file/serverless; do not optimize model process lifetime or introduce ANN/daemon/service work.

## Dependencies

- SOFT_BUILD_DEPENDENCY: H3-B01

## Consumed contract fingerprints

- persistent_index_attempt4: `279c585d62becee5d369077c063d634fe54524a5`
- persistent_index_search: `f44443703acd5fa2be30b99460bd4dfaf8e2c9d2`
- persistent_index_storage: `c95c180dc44abc59590249880d3162cc8aab7b56`

If a consumed fingerprint changes, mark this packet `DIRTY_BY_CONTRACT_DELTA` and reconcile it; do not silently rewrite the Frozen Core.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-terminal-implementation.md#blob=3a799fdc1c928a7b04a8f55c05ad098a80878bcd
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md#blob=279c585d62becee5d369077c063d634fe54524a5
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md
- experiments/persistent_local_index/search.py
- experiments/persistent_local_index/storage.py
- experiments/persistent_local_index/tests/test_search.py
- experiments/persistent_local_index/tests/test_search_materialization.py
- docs/experiments/2026-09-15-persistent-local-semantic-index-v1-attempt4-reconciliation.md

## Exclusive write domain

- experiments/persistent_local_index/search.py
- experiments/persistent_local_index/tests/test_search.py
- experiments/persistent_local_index/tests/test_search_materialization.py
- .orchestration/remaining-work/runs/H3-B03/

Persist high-volume findings and worker reports under `.orchestration/remaining-work/runs/H3-B03/` instead of flooding the root context.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`: launch all genuinely independent, dependency-safe H4 lanes in the same wave.
- `ROOT_IS_CONTROL_PLANE`: root schedules/integrates/verifies; delegate substantive work when ownership is clean.
- `RECYCLE_TERMINAL_CHILD_SLOTS`: close terminal children and refill useful capacity immediately.
- `EXCLUSIVE_WRITER_OWNERSHIP`: never assign the same path to two active writers; read-only agents may inspect shared immutable state.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`: do not create reviewer-after-every-inner-task loops merely because subagents are used.
- Behavior changes use TDD; unexpected failures use systematic-debugging; completion claims use verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: after BUILD_GREEN, persist exact candidate generation and enqueue one feature-level requesting-code-review job on VERIFY.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: review may block this candidate's convergence but must not stop unrelated Atlas BUILD.

## H4 decomposition guidance

- Dispatch concurrent lanes for exact-output equivalence/tie semantics, bounded materialization assertions, generation/manifest fail-closed behavior, and query-purity instrumentation.
- Use one product writer for search.py. Independent test writers may own test_search.py and test_search_materialization.py separately.
- Keep the frozen reference exact_top_k as an independent oracle; do not rewrite oracle and implementation together in a way that can false-green.
- If performance assertions depend on host timing, keep them evidence-only; behavioral completion must not require a fragile wall-clock threshold.

## Task-specific frozen contract

- Exact brute-force search remains the current contract; no ANN/vector database is justified by current evidence.
- The production indexed path must preserve the reference path's output semantics exactly.
- Unknown/missing metadata rows are unsearchable; rows outside committed prefix never participate.
- A stale-lower manifest mirror may be tolerated read-only because SQLite is authoritative; a manifest ahead of SQLite or vector file shorter than committed bytes fails closed.
- Model cold-load/process lifetime is outside this H3.

## Focused TDD / verification hooks

- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_search.py
- PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q experiments/persistent_local_index/tests/test_search_materialization.py
- Equivalence coverage must include all-active, mixed active/inactive, exact-query vector on inactive row, deterministic tie order, boundary ties, Top-K bounds, missing thumbnails, invalid inputs, and full-generation reference equivalence.
- Add/retain instrumentation proving fetch_metadata is bounded to candidate rows and that query_generation never decodes media, invokes ffmpeg/ffprobe, image-embeds, or mutates the index.
- git diff --check

For behavior changes: meaningful RED first, confirm it is a behavioral/API RED rather than environment/collection failure, implement the smallest authorized fix, then focused GREEN. Keep independent reference/oracle tests independent from production logic.

## Failure policy

- Routine project-local prerequisite recovery follows resource-policy v5 unless this narrower task forbids the activity.
- Do not add a new runtime dependency merely to avoid using the existing local-file design; any dependency change must be justified and recorded as a contract delta.
- Unexpected failures: systematic-debugging before a fix.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- After bounded exhaustion, PARK only affected descendants and continue unrelated READY work.
- Authority/provenance/evidence-integrity failures fail closed.
- Do not ask the owner to adjudicate ordinary implementation/test choices already fixed by this core.

## Prohibited scope

- canonical-main integration or merge
- protected/archive-media traversal or execution
- new real-media indexing/semantic execution unless an exact current source authorization is separately supplied
- provider/cloud inference or transport
- model/checkpoint download or silent model-family/runtime substitution
- production render/export/publication/distribution
- Gate promotion or benchmark-winner claims
- ANN/vector database, Redis/Kafka, durable queue, distributed writer, model daemon, or local service introduced without measured need and a separately approved design
- wholesale relocation/rename of experiments/persistent_local_index merely to make it look product-owned
- semantic timestamp promotion to exact edit boundary
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-B03/`.

Return only:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Bind any success claim to exact candidate Git identity and test evidence.
