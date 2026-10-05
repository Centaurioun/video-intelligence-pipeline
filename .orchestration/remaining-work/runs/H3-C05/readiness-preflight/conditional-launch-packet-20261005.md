# H3-C05 Conditional Readiness Preflight — 2026-10-05

## TASK / STATUS

- TASK: `H3-C05-CONDITIONAL-READINESS-PREFLIGHT`
- STATUS: `BLOCKED_CONDITIONAL_PREPARATION_ONLY`; C05 was not launched or built.
- Scope: read-only inspection plus this authorized preflight artifact.
- Model policy: LUNA, reasoning=medium.

## CONTROLLER_SNAPSHOT

- Start snapshot supplied and observed: `7c598e82a3713290613456c9cbf411b0114ef96a` (`integration/h3-a07-verified-adoption-20261005`).
- Start-of-turn fetch: `origin/main=9f95b25f93cf6e5011b966209d882bc0fb2e60e6`, local `main` equal; active branch equals its configured remote-tracking tip `origin/integration/h3-a06-verified-adoption-a07-ready-20261005` at `7c598e82…`.
- Workspace had pre-existing unrelated untracked files; preserved.
- Controller state says `BATCH_008_GENERATED_NOT_DISPATCHED`; H3 Atlas remains the current scheduler state.

## C04_STATUS

- Current Atlas: `H3-C04=PLANNED`, `candidate_generation=null`, no verification receipt or launch overlay.
- Its hard dependency `H3-C03` is `DIRTY_BY_CONTRACT_DELTA`, with no candidate. Therefore C04 is not eligible.
- The current C04 core is `h3-c04-core-v1.0.1`, SHA-256 `329f8d03235b0c705a7bde4dee0d867cd58a5ac286d071dac1df886c6991bb5f`. It consumes the pinned persistent-index terminal/storage, resource-policy-v5, and locator semantics contracts. No C04 product candidate exists to test against these pins.
- B-Minimal+ downstream map says C03 must remain dirty until exact C02-vNext is VERIFIED and adopted, then reconcile exact C02 SHA/tree, accepted C03 Task3/Task4 repair+verification receipts, open Problems, and packet-level writer ownership. Its ownership warning excludes `real_source_service.py` from C03 Task3/Task4 unless an exact task demonstrates need.
- Required before C04 launch: finish/adopt the exact C03 successor after that reconciliation; bind C04 overlay to those exact dependencies and current contract fingerprints; resolve any overlapping shared-service ownership; then build and exact-verify C04. C04 itself must have an exact VERIFIED candidate, tree, receipt and controller disposition before it can satisfy C05's hard dependency.
- C04's and C05's exclusive domains both include `src/vip_fvs/real_source_service.py`; the dependency ordering makes these sequential ownership epochs. C05 must start only after C04's candidate is closed/adopted and its write is durable.

## B05_STATUS

- Current Atlas B05 remains `VERIFY_READY`, candidate `b9e81b72142754d253ea845201eab243fbea46a7`, tree `9e4ae0bb9410c3c15d96a630adea25b2112c8dcd`, verification `NEEDS_REPAIR` on `H3-B05-PRIMARY-001`.
- Exact blocker from `.orchestration/remaining-work/runs/H3-B05/primary-exact-verification/receipt.json`: query authorization fails to bind `top_k`, allowing a larger `--top-k` than the digest-bound authorization permits.
- A repair candidate exists on `repair/h3-b05-primary-top-k-authorization-20261005`: `31c195f1437815b351a5a555927c9edf7a2fc4f1`, tree to be rechecked at launch. Its receipt records behavioral RED (authorized top_k=3 accepted with CLI top_k=10), 27 focused tests passing, compileall/diff/secret checks passing, and feature review PASS. It explicitly leaves exact verification unlocked. It is not yet exact VERIFIED and has not been adopted in Atlas.
- Repair changed paths are only `src/vip_fvs/cli.py`, `tests/vip_fvs/integration/test_product_index_query.py`, and B05 repair evidence under the B05 run directory. It does not change `src/vip_fvs/coordinator.py`.

## CONSUMED_CONTRACT_STATUS

C05 frozen core: `h3-c05-core-v1.0.3`, SHA-256 `d9444931fe54abda8827b1a7b470d70d38ce214a5217fba46af28dc53ef3f511`.

| Contract | C05 expected fingerprint | Current evidence | Status |
|---|---|---|---|
| `vip_fvs_retrieval_adapter` | `348bf9979e5c2e0a77e338e7cb5ff84910db2ad6` | Atlas registry source blob and start snapshot match | MATCH |
| `vip_fvs_coordinator` | `7af1f96758ea11b9ec358c2e5b1ef4d431c3ef8c` | B05 candidate source blob matches; top-k repair leaves coordinator unchanged | MATCH for known B05 repair candidate; recheck exact verified head |
| `canonical_contracts` | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | Start snapshot source blob matches | MATCH |
| `vip_fvs_semantic_index` | `e81fd15ee243b59b02bace14131c9d6b39b66701` | Atlas registry pins exact blob from `73959e08…`; C05 pin agrees | MATCH by pinned blob; recheck in launch base |
| `locator_source_observation_semantics_v1` | `8dcbaaff709457652c9bc46ccf627f3854ae4f66` | Start snapshot source blob matches | MATCH |

B05's CLI fingerprint is not a C05 consumed contract. C05 uses the B05 CLI as an implementation extension point, but its declared contract list has no `vip_fvs_cli` entry. The repair's new CLI blob therefore does not itself create a C05 consumed-contract delta. If any accepted B05 candidate changes the coordinator blob from `7af1f967…`, it does create a C05 delta and the frozen core must be reconciled/versioned before launch. No such coordinator change is present in the current top-k repair candidate.

## EXPECTED_CONTRACT_DELTAS

- Known B05 top-k repair delta against C05: `NONE` (CLI only; coordinator unchanged; CLI not consumed by C05).
- B05 exact verification/adoption is still required; do not convert the repair receipt to VERIFIED by inference.
- C03/C04/B-Minimal+ transition impact remains unadjudicated against C05's exact consumed surfaces. Recheck all five fingerprints and C01 manifest semantics against exact adopted dependency heads before launch. If any one of the five fingerprints changes, mark C05 `DIRTY_BY_CONTRACT_DELTA` and create an authorized versioned successor/reconciliation first. If fingerprints remain identical and the C01 manifest/query assumptions remain compatible, retain v1.0.3.
- The B-Minimal+ `downstream-reconciliation-map.json` names C03/E03 and unrelated work, but does not adjudicate C04/C05. It cannot be treated as a C05 reconciliation receipt.

## CONDITIONAL_BASE

No future SHA can be truthfully named yet: C04 has no candidate and B05 exact repair verification/adoption is pending. Do not use `7c598e82…`, `9f95b25…`, or the repair branch head as an assumed C05 base.

When gates pass, set `BASE_SHA` to the exact immutable controller launch-base commit produced/resolved after both dependency dispositions are accepted and their exact verified candidate SHAs/trees are materialized into the C05 launch topology. Record that literal SHA and tree in the launch overlay and require both dependency commits to be ancestors or exact tree inputs of that base. If the controller uses a merge/materialization commit, that commit—not a dependency's standalone candidate SHA—is the C05 base. Fetch and CAS/reconcile the controller immediately before launch; any head movement requires a regenerated overlay. Never infer or fabricate the future SHA.

## CONDITIONAL_LAUNCH_PACKET

**IF** C04 exact candidate is `VERIFIED` and accepted, **AND** the repaired B05 exact candidate is `VERIFIED` and accepted, **AND** all five C05 consumed contracts plus C01 manifest semantics match or have explicit reconciliation, **THEN**:

- Frozen core: retain `h3-c05-core-v1.0.3` / `d9444931…` unless a true consumed-contract delta required a versioned successor.
- Exact dependency identities: write the exact accepted C04 and B05 candidate SHA+tree from their receipts; B05 is expected to be the verified successor to repair candidate `31c195f…`, not the old `b9e81b7…` candidate unless verification instead explicitly dispositions that old generation.
- Exact base: use the post-disposition immutable launch-base SHA/tree described above; record the literal resolved values in the generated overlay before dispatch.
- Branch: `execution/h3-c05-conditional-20261005` (create only at actual launch from the resolved base; no branch created by this preflight).
- Overlay: bind C04/B05 exact heads, C05 core hash, five fingerprints, current reconciliation head, no open predecessor Problems, model `gpt-6-luna`, reasoning `medium`, resource class `LIGHTWEIGHT_CPU_TEST`.
- Exclusive writers: `src/vip_fvs/multi_source_retrieval.py`; `src/vip_fvs/real_source_service.py`; `src/vip_fvs/cli.py`; `tests/vip_fvs/integration/test_multi_source_retrieval.py`; `.orchestration/remaining-work/runs/H3-C05/`. One writer per overlapping file. `cli.py` is sequentially available only after B05 is accepted; do not overlap active C04/B05 writers.
- Focused tests: all seven C05 RED/GREEN behaviors in v1.0.3 core; `PYTHONPATH=experiments:src:. .venv-gate0/bin/python -m pytest -q tests/vip_fvs/integration/test_multi_source_retrieval.py`; B05 product index/query integration regression; current retrieval/local-semantic unit regressions; `git diff --check`.
- Forbidden scope: exactly the C05 Frozen Core prohibited scope, including no archive/protected media, provider/cloud, model download/substitution, render/export, Gate promotion, source mutation, new service/queue/vector DB, canonical-main integration, or destructive Git.

## BLOCKERS

1. C04 is `PLANNED`, with no candidate; its hard dependency C03 is `DIRTY_BY_CONTRACT_DELTA` with no candidate.
2. B05 top-k repair is not exact VERIFIED or adopted; current Atlas still shows the prior B05 candidate as `VERIFY_READY`/`NEEDS_REPAIR`.
3. C05 launch-base SHA and exact C04 dependency SHA/tree do not yet exist.
4. The B-Minimal+ downstream map does not reconcile C04/C05. C05 must be checked against exact post-transition C01/C02/C03/C04 outputs before declaring all fingerprints matched.

## DURABLE_HANDOFF / PUSH_STATUS / NEXT_ACTION

- Durable handoff: this file, authorized path `.orchestration/remaining-work/runs/H3-C05/readiness-preflight/conditional-launch-packet-20261005.md`.
- Push status: pending pre-push checks and final remote synchronization.
- Next action: finish/adopt B-Minimal+ C01/C02 transition; reconcile and verify C03; only then make C04 eligible, build and exact-verify C04; exact-verify/adopt B05 repair; resolve C05 contract fingerprints/manifest compatibility and produce a fresh exact launch overlay. Do not issue/build C05 before all gates pass.

## DOWNSTREAM_AFTER_C05

- Current Atlas records C05 as an unlock for `H3-D02`, `H3-G01`, and `H3-G03`; it does not mean those tasks become READY automatically.
- `H3-D02` has a hard C05 dependency; after C05 is accepted, its own current contracts and other status gates still require reconciliation before launch. `H3-D05` follows D02.
- `H3-G01` also requires A07, B05, D05, E05, and F03; C05 alone cannot unblock it. `H3-G03` additionally requires G02 and verified prerequisites A07/B05/C05/D05/E05/F03. These remain blocked/planned until each exact hard dependency is accepted.
- `H3-F02` is also downstream of C04 (plus F01 and E05), not C05; it remains separately blocked until those dependencies pass.

## LIVE_STATE_RECHECK

- A07's concurrent controller adoption changed only A07/progress/controller fields; live Atlas re-read still reports C03 `DIRTY_BY_CONTRACT_DELTA`, C04 `PLANNED`, C05 `PLANNED`, and B05 `VERIFY_READY` on `b9e81b7…`.
- Second fetch kept `origin/main=9f95b25f93cf6e5011b966209d882bc0fb2e60e6` and the active branch tip at `7c598e82a3713290613456c9cbf411b0114ef96a`. No canonical-main movement was observed.
