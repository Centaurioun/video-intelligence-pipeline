# H3-E04 — Frozen Core h3-e04-core-v1.0.1

This is the launch-stable H1-E task contract. It is **not launch-complete by itself**. A controller-generated Launch Overlay supplies current BASE SHA, exact dependency heads, branch/worktree, open Problems, contract deltas, resource leases, resolved tool/model identity where applicable, and reconciliation head.

## Authority reading order

- `AGENTS.md`
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/atlas/atlas.json`
- this task's Launch Overlay
- all exact evidence/code refs below

Repository/Git evidence wins over chat memory. The already-verified FVS chain is the regression baseline; generalize it without upgrading its non-production authority.

## Goal

Generalize the edit plan into a safe local NON_PRODUCTION_PREVIEW render path and verify generated/synthetic fixture outputs with source-native timing, immutable inputs, and digest-bound tool authorization.

## Required deliverables

- Preserve current LocalPreviewAdapter single-placement behavior and add a generalized plan-preview path for E03 plan revisions on generated/synthetic fixture media only in automated tests.
- PreviewAuthorization remains closed and digest-bound to NON_PRODUCTION_PREVIEW scope, exact plan digest, placement/mapping digests (or deterministic aggregate digests for multi-placement preview), source revision/digest set, absolute output root, tool digests/config, limits, and sealed review/decision lineage. It can never grant production/export.
- For a multi-placement preview, require one timeline domain/timebase and deterministic timeline order. Current generalized preview supports contiguous video-only placements; gaps, overlaps, incompatible timeline timebases, unsupported stream layouts, or ambiguous audio policy fail closed rather than inventing production semantics.
- Use source-native measured PTS intervals from the plan. Never recompute cuts from seconds or nominal FPS. Every source is hashed before and after render and must match the plan/authorization digest.
- Pin ffprobe/ffmpeg executable digests and argv/configuration; render through non-shell argv, bounded timeout/output bytes, private staging, and non-overwriting atomic publication inside the authorized output root.
- Measure rendered output independently with ffprobe in the render stage for basic stream count/timebase/duration sanity and persist a PreviewArtifact with exact output SHA-256/byte count plus all input/source/tool identities. E05 performs the independent verifier/QC/receipt closure.

## Dependencies

- HARD_BUILD_DEPENDENCY: H3-E03

Reconcile exact dependency heads at launch. A material consumed-contract/interface delta yields `DIRTY_BY_CONTRACT_DELTA`; do not silently bypass the predecessor or create a parallel truth model.

## Consumed contract fingerprints

- gate3_functional_candidate: `1eddef9e31c705f3e07bf55b3de95f8807d1a1ab`
- real_source_fvs_reconciliation: `18f4817073e24a24661bdb8e8f49fb0c5fdf2d22`
- vip_fvs_real_plan: `117d78eec5f01c315ba06a92e72ade8e4a917b9f`
- vip_fvs_local_preview: `65b99260c220ff9f0b8de132b1a104589572a43c`

## Consumed contract addition

- locator_source_observation_semantics_v1: `8dcbaaff709457652c9bc46ccf627f3854ae4f66`

## Source-consumption authority

- ffprobe and ffmpeg used for preview must consume bytes from a verified private snapshot, or an equivalent mutation-protected source mechanism, such that the actual bytes consumed remain bound to the authorized source SHA-256. A stable descriptor alone is insufficient if in-place mutation can change bytes consumed.
- The external source path remains locator/occurrence identity and may be used for change detection. It is not continuous byte authority for tool consumption. Hash-before/hash-after checks on a mutable external locator alone do not prove which bytes ffprobe/ffmpeg consumed and do not satisfy this requirement.

## Read scope

- AGENTS.md
- .orchestration/remaining-work/CONTROLLER_START_HERE.md
- .orchestration/remaining-work/atlas/atlas.json
- docs/architecture/CANONICAL_CONTRACTS.md#blob=c0b665d70b311dd98b7ff9f4f564b2d5750ed17b
- docs/project/03_CODEX_EXECUTION_BOOTSTRAP_HANDOFF.md#blob=ce96d0cead988a48fa3b3387fac029309f8baf62
- docs/audits/2026-09-21-functional-vertical-slice-completion-reconciliation.md
- docs/audits/2026-09-21-real-source-fvs-mainline-integration-reconciliation.md#blob=18f4817073e24a24661bdb8e8f49fb0c5fdf2d22
- docs/portfolio/portfolio-v1/resource-policy-v5.yaml
- src/gate3/render_adapter.py#blob=95a2e4ab3de2d3cfb479bd650b3e25eaa4fade8a
- src/vip_fvs/local_preview.py#blob=65b99260c220ff9f0b8de132b1a104589572a43c
- src/vip_fvs/real_plan.py#blob=117d78eec5f01c315ba06a92e72ade8e4a917b9f
- H3-E03 exact dependency head at launch
- tests/vip_fvs/integration/test_local_preview_real_tools_generated.py

## Exclusive write domain

- src/gate3/render_adapter.py
- src/vip_fvs/local_preview.py
- tests/vip_fvs/integration/test_local_semantic_synthetic.py
- tests/vip_fvs/integration/test_local_preview_real_tools_generated.py
- .orchestration/remaining-work/runs/H3-E04/

Persist detailed child findings under `.orchestration/remaining-work/runs/H3-E04/`; root context receives compact synthesis only.

## Mandatory parallel execution contract

- `DISPATCH_INDEPENDENT_H4_CONCURRENTLY`.
- `ROOT_IS_CONTROL_PLANE`.
- `RECYCLE_TERMINAL_CHILD_SLOTS`.
- `EXCLUSIVE_WRITER_OWNERSHIP`.
- `NO_STOCK_SUBAGENT_DRIVEN_DEVELOPMENT_DEFAULT`.
- Behavior changes use TDD; unexpected failures use systematic-debugging; success uses verification-before-completion.
- `ASYNC_FEATURE_REVIEW_ON_VERIFY_FRONTIER`: BUILD_GREEN queues one feature-level review against the exact candidate generation.
- `VERIFY_DOES_NOT_BLOCK_UNRELATED_BUILD`: verification/repair blocks only dependent convergence, not unrelated READY BUILD.

## H4 decomposition guidance

- Dispatch lightweight lanes first for authorization schema, path/output-root safety, argv/tool binding, multi-placement timeline validation, source-immutability checks, and fake-runner unit behavior.
- Acquire FFMPEG_HEAVY leases only for actual generated-fixture ffmpeg/ffprobe integration shards. Start with policy-v5 lease max 2; calibration may raise to 3 only under the resource policy.
- Use exclusive writers for local_preview.py and render_adapter.py; split generated-fixture tests by single-placement regression vs generalized multi-placement path.
- A safety critic must test path escape, existing output collision, shell injection-shaped values, tool digest substitution, timeout/oversize output, source mutation, and unauthorized scope.

## Task-specific frozen contract

- Scope is NON_PRODUCTION_PREVIEW only.
- Automated real-tool tests use generated/synthetic non-protected fixtures only.
- Source-native PTS/timebase from the plan is the sole cut authority.
- Rendering cannot confer editorial, production, export, or Gate authority.
- E04 may perform producer-side output sanity measurement, but independent verification/QC is E05.

## Focused TDD / verification hooks

- RED: authorization rejects non-preview scope, production/export flags, unsafe output root, malformed/mismatched plan/source/tool digests.
- RED: renderer refuses nonbinding/non-MEASURED plan inputs, gaps/overlaps/incompatible timeline domains, unsupported stream/audio policy, path escape, and pre-existing output collisions.
- RED: ffmpeg argv derives only from measured source PTS intervals and pinned stream/timebase; no seconds×FPS arithmetic exists.
- RED: source bytes/digests unchanged before/after; changed source during render refuses and no successful artifact is published.
- Adversarial source-consumption oracle: mutate the external locator before tool open; replace the locator after authorization; mutate then restore it between digest observations; and make a tool consume bytes different from the digest authority. Each case must fail closed or remain unable to publish successful preview authority. Path hash-before/hash-after alone does not pass this oracle.
- RED: output is nonempty, one supported video stream, expected timeline timebase/duration, exact SHA-256/byte count persisted.
- Generated real-tool integration: synthesize tiny non-protected fixtures locally, render single- and supported multi-placement preview, verify deterministic structural facts; do not use archive/protected media.
- PYTHONPATH=src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_local_semantic_synthetic.py
- Run tests/vip_fvs/integration/test_local_preview_real_tools_generated.py under FFMPEG_HEAVY lease.
- git diff --check

Meaningful behavioral RED first; environment/tool absence is not a behavioral RED. Run disjoint lightweight test shards concurrently. Heavy FFmpeg work must use the task's declared resource lease and must not serialize unrelated lightweight work.

## Failure policy

- Unexpected failures use systematic-debugging before repair.
- Maximum three evidence-supported failed remediation generations per load-bearing root-cause family.
- PARK only affected descendants after bounded exhaustion; unrelated READY work continues.
- Temporal authority, source integrity, human-decision lineage, evidence-class, and receipt-integrity failures fail closed.
- Do not widen to protected media/production/provider/model authority to rescue a test.

## Prohibited scope

- production export, publication, distribution, or any production_eligible/export_eligible grant
- protected/archive-media execution without separate current exact-source authorization
- provider/cloud inference or transport
- model/checkpoint download/change
- semantic/model timestamps used as exact edit boundaries
- seconds × nominal FPS conversion for VFR/frame authority
- source mutation, rewrite, replacement, deletion, or cleanup
- automatic editorial ACCEPT/PASS by model/tool
- fabricated principal authority, policy authority, visual/audio observation, or Gate promotion
- canonical-main integration
- destructive Git operations

## Terminal receipt

Persist detailed state under `.orchestration/remaining-work/runs/H3-E04/`.

Return exactly:
`TASK, STATUS, BASE_SHA, HEAD_SHA, CHANGED_PATHS, FOCUSED_TESTS, CANDIDATE_GENERATION, CONTRACT_DELTAS, PROBLEMS, DURABLE_HANDOFF, UNLOCKS, PUSH_STATUS`.

Allowed terminal statuses include `BUILD_GREEN`, `PARKED`, `BLOCKED`, and `DIRTY_BY_CONTRACT_DELTA`. Every completion claim requires exact candidate Git identity plus observed verification evidence.
