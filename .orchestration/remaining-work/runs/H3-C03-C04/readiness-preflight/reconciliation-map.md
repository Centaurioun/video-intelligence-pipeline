# H3-C03/C04 Successor Reconciliation Readiness Preflight

TASK=H3-C03-C04-SUCCESSOR-RECONCILIATION-READINESS-PREFLIGHT
TYPE=READ_ONLY_PREPARATORY
STATUS=PREPARED_CONDITIONAL_PACKETS_NOT_DISPATCHED
CONTROLLER_HEAD=59e8a4795d03b733e67d799215f617bed81c5e93
CONTROLLER_REMOTE=origin/integration/h3-a07-verified-adoption-20261005
C03_CURRENT_STATE=DIRTY_BY_CONTRACT_DELTA; candidate_generation=null
C04_CURRENT_STATE=PLANNED; hard dependency H3-C03

## Evidence and authority boundary

- Current controller branch/head was fetched from `origin/integration/h3-a07-verified-adoption-20261005`; local HEAD equaled remote HEAD at the stated controller head at preflight start.
- B-Minimal+ design and plan/map artifacts were read from `planning/h3-e02-c01-c02-b-minimal-plus-20261005`, especially design commit `1f91b53a982b6efa5d5941cb2abf3c8a5f036b9c` and plan commit `23ed5b36...` (the latter records the planning task synchronization receipt; its tree carries the durable plan/map files).
- The B-Minimal+ design status says `APPROVED ARCHITECTURAL DIRECTION — WRITTEN SPEC AWAITING OWNER REVIEW`; the plan receipt says `B_MINIMAL_PLUS_IMPLEMENTATION_PLAN_READY` and `NEXT_ACTION=owner review of implementation plan before any implementation`. Neither is owner authorization to implement or cut over. No B-Minimal+ owner authorization was found in the requested lineage.
- Canonical-main observation at start: `main` and `origin/main` both `9f95b25f93cf6e5011b966209d882bc0fb2e60e6` (equal); no canonical-main mutation.

## C02 accepted state

- Atlas C02 is `VERIFIED` against candidate `44a7d4d931d5219efc781f8da54fab850ba8bcc1`, tree `5206b1f5c326596a02ec2295202db374f8d42ce5`, core `h3-c02-core-v1.0.2`, exact verification receipt `.orchestration/remaining-work/runs/H3-C02/verification/p008-staging-repair/verification-receipt.md`, status `VERIFIED_PASS`; controller adoption receipt `.orchestration/remaining-work/runs/H3-C02/controller-adoption-p008-verified-20261005.json` says `C02_VERIFIED_ADOPTED`.
- Accepted consumed fingerprints: `persistent_index_terminal=3a799fdc1c928a7b04a8f55c05ad098a80878bcd`, `vip_fvs_retrieval_adapter=348bf9979e5c2e0a77e338e7cb5ff84910db2ad6`, `vip_fvs_real_source_service=f90ec1430a83e125f42e88d8a76e7c9d4910fb0f`, `vip_fvs_semantic_index=e81fd15ee243b59b02bace14131c9d6b39b66701`, `locator_source_observation_semantics_v1=8dcbaaff709457652c9bc46ccf627f3854ae4f66`.
- The C02 successor map on the B-Minimal+ planning branch proposes, conditionally, `h3-c02-core-v1.0.3`, consuming service fingerprint `0649d75ef004bf164407d3e69b4b3fe0334f118d` and hard-depending on adopted VERIFIED C01-vNext exact SHA/tree. That is proposed future authority only; C02-vNext has no verified/adopted candidate here.

## C03 stale contracts and semantic validity

Current Atlas C03 consumed snapshot (from `h3-c03-core-v1.0.2`, sha256 `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c`):

| Contract | Atlas/core fingerprint | Reconciliation |
|---|---|---|
| `persistent_index_terminal` | `3a799fdc1c928a7b04a8f55c05ad098a80878bcd` | No delta evidenced in the C02 successor map; retain pending launch-time recheck. |
| `persistent_index_indexer` | `8400a3fb52945a539995b041f72f1c1370f64d40` | Current B02 contract value; C03 Task13 receipt shows its prior `b61db24259cf53f76b687ea572c24bee0037295b` snapshot was reconciled to this value. It is not stale relative to v1.0.2, but must be revalidated against exact adopted heads. |
| `persistent_index_storage` | `c95c180dc44abc59590249880d3162cc8aab7b56` | No delta evidenced in current C02 successor map; retain pending launch-time recheck. |
| `locator_source_observation_semantics_v1` | `8dcbaaff709457652c9bc46ccf627f3854ae4f66` | No delta evidenced; retain pending launch-time recheck. |
| `H3-C02 hard dependency` | Atlas names C02 node, not an adopted exact dependency candidate in C03 launch evidence | Historical C02 SHA/tree is accepted; any future C02-vNext transition makes this C03 dependency stale and requires exact SHA/tree reconciliation. |

Separate exact-verification contract-identity issue: the C03 Task3+Task4 combined verification receipt (`.orchestration/remaining-work/runs/H3-C03/task3-task4-exact-verification/verification.json`, exact receipt also present in verification commit `c0cf128e155d7131690f006405e654b620fb955c`) states candidate checkout core identity `h3-c03-core-v1.0.0` / sha256 `4acfcc8ba04c8f7dcf8c26ba3f6f6d9905204552302efec18651fdf7b287dc02`, whereas its packet declares v1.0.2 / `b31eee...`. Verification explicitly says this does not invalidate exact-candidate behavioral verification but blocks broader C03 readiness. C03 Task13 v1.0.1 history also documents an Atlas-vs-frozen-core consumed-contract mismatch and was intentionally left dirty. The identity mismatch is a real controller/core reconciliation, not a finding that the tested code is behaviorally invalid.

Semantically still usable, subject to fresh exact-head confirmation:

- C03’s deterministic exact-locator add/change/remove plan; same-digest move must add/reuse new location before removing old; failed required replacement defers that removal; unrelated safe removals may proceed.
- C03’s use of C02 indexing for ADDED/CHANGED and B02 exact location-removal lifecycle for REMOVED; changed locator is indexed in place, not pre-removed.
- Task3+4 behavior concerning immutable enumeration persistence, strict registry parsing/pin verification, source-scope view and policy checks is supported by exact 105/105 focused verification for the combined candidate. This does not establish controller adoption or authorize Task5.
- Locator observation semantics remain observation-only; digest-bound verified bytes remain content authority.

## Candidate preservation

Exact candidate: `d9d37c616ba38d30b3981af6123e81c5f881ca58`; tree `60061a680c4b94853383edd5d8827bca856972d6`.
Exact verification: `c0cf128e155d7131690f006405e654b620fb955c`; `VERIFIED_PASS` for Task3+Task4 combined candidate only; 105 focused tests passed; no Task5 verification.

The verification receipt mechanically confirmed these source candidate blobs; these are the exact bytes to preserve from the candidate object if later reconciliation authorizes reintegration:

- `src/vip_fvs/enumeration_store.py` — `a87f5d0d13f5029a54fb8dd89e9a93f0e705426b`
- `tests/vip_fvs/unit/test_enumeration_store.py` — `1c821cb49ed1873a9daad2ad36204936dd96009c`
- `src/vip_fvs/source_scope_view.py` — `cffdcba13668d28240a9c41426910e7d2c18af8e`
- `src/vip_fvs/scope_enumeration_policy.py` — `0454dda9506d0b65ee1b6c07995054d13b2c81cc`
- `tests/vip_fvs/unit/test_source_view_and_policy.py` — `15a3c3cd7c89abe243a837c75ba10d3303dd74ac`

These blobs are preserved byte-for-byte by commit `d9d37c...` and its verification lineage. They are **not present in the current controller tree**: all five candidate paths are absent at `59e8a47` (the candidate tree differs from current controller tree). Therefore they are preservable from the immutable candidate object, not already adopted/current-controller content. Candidate integration or adoption is not authorized by this preflight.

## Task5 blockers

| Blocker | Class | Consequence |
|---|---|---|
| No current C03 contract identity that agrees across Atlas node, frozen core metadata, exact Task3+4 verification packet, and current candidate lineage | `CONTRACT_RECONCILIATION_REQUIRED` | Resolve whether v1.0.2 is the governing core and bind its exact consumed list/hash, or version a new core only if actual contract changes require it. Keep state dirty/candidate null until reconciled. |
| C02 exact adopted dependency is historical while B-Minimal+ successor proposes C02-vNext after producer transition | `CONTRACT_RECONCILIATION_REQUIRED` | After any authorized C02-vNext adoption, reconcile C03 to its exact SHA/tree and actual produced contracts before readiness. |
| B-Minimal+ design/plan lacks owner authorization to execute its shared-contract transition | `OWNER_DECISION_REQUIRED` | No C01/C02 successor transition, registry/controller cutover, or authority-pointer implementation may be assumed from “approved architectural direction” / “plan ready”. |
| Existing C03 build evidence only covers Task3+Task4; Task5 has no build or verification receipt, and Atlas C03 candidate generation is null | `IMPLEMENTATION_REQUIRED` then `VERIFY_REQUIRED` | Do not dispatch Task5 until governing core/dependencies/writer ownership are reconciled and a bounded Task5 packet is authorized/READY; then build and exact-verify as a new candidate generation. |
| Broad Atlas write domain overlaps C02 on `src/vip_fvs/real_source_service.py`; C03 Task4/C04 and C03/C04 also overlap shared lifecycle/storage files | `CONTRACT_RECONCILIATION_REQUIRED` | Define packet-level exclusive ownership and serial ordering before any overlapping writers. |
| Exact Task3+Task4 code/tests already have candidate-scoped pass evidence | `ALREADY_SATISFIED` | Reuse evidence only for exact d9d37c tree and named tests; it does not satisfy C03 whole-node readiness or Task5. |

## B-Minimal+ dependency boundary

The B-Minimal+ C01 successor map proposes `h3-c01-core-v1.0.1` consuming new service fingerprint `0649d75ef004bf164407d3e69b4b3fe0334f118d`, with a new candidate SHA/tree (no historical identity reuse). The C02 successor map proposes `h3-c02-core-v1.0.3`, same new service fingerprint, hard dependency on adopted VERIFIED C01-vNext exact SHA/tree, also with a new candidate SHA/tree. Both maps say product delta status is unresolved pending fresh tests.

Owner authorization is needed for the B-Minimal+ producer/registry/controller authority transition described in its plan, especially any E02 successor write authority, registry advancement, controller candidate cutover, and authoritative-pointer/CAS semantics. Until authorized and completed, no C01/C02 successors exist for this preflight and current accepted C02 remains historical VERIFIED under its old fingerprint. A C03 Task5 packet may not assume the proposed service fingerprint, C01/C02 successors, or their adoption.

Dependency-safe work independent of that owner decision: preserve the d9d37c candidate and verification evidence; resolve/read-only audit current C03 core metadata and consumed-fingerprint equality; define exact packet-level write boundaries; prepare conditional packets; and later execute Task5 only if its final exact dependency check still resolves to the currently accepted C02/B02 contracts and its own authority is otherwise satisfied. These tasks do not change Atlas/controller or product files.

## C03 reconciliation strategy

Do not generate a new frozen core merely because the session is fresh or because B-Minimal+ exists. First reconcile the exact intended C03 core version, its metadata hash, Atlas consumed_contracts, task packet declaration, and Task3+4 verification’s recorded identity. If the C03 functional contract and consumed fingerprints remain unchanged, a narrow reconciliation amendment/overlay plus exact provenance reconciliation can close the identity delta without changing the semantic core. If the approved C03 consumed contract or deliverables must change (for example exact C02-vNext output materially changes interface assumptions), create a versioned successor core with a new hash, and update the Atlas/metadata/overlay under authorized controller ownership. In either case leave DIRTY until verifier/preflight, dependencies, ownership, evidence, and state agree. Do not resolve the disagreement by rewriting prior receipts.

## Conditional C03 successor packet (NOT DISPATCHABLE)

Trigger only after: (a) explicit owner decision resolves B-Minimal+ authorization if the transition is to be used; (b) exact current controller is freshly fetched and accepted; (c) C02 dependency is VERIFIED/adopted at exact SHA/tree, whether historical or successor; (d) C03 core/Atlas/verification identity is reconciled; (e) Task3+4 receipt/problem status and five blobs are rechecked; (f) Task5 write ownership is narrowed and disjoint from any active C02 writer.

Packet would authorize only the next explicitly defined C03 Task5 implementation and its tests/unique `.orchestration/remaining-work/runs/H3-C03/` evidence. It must bind exact base SHA/tree, core version+hash, C02 and B02 dependency SHA/tree plus consumed fingerprints, candidate-generation policy, output interfaces, tests, prohibited scope, Problems, and non-force execution-branch push expectations. Preserve d9d37c blobs as references; do not silently cherry-pick/rebase or claim adoption. Task5 remains blocked pending that new packet.

## Conditional C04 launch contract (NOT DISPATCHABLE)

After C03 has a new exact candidate SHA/tree, exact verification PASS, current controller adoption/reconciliation, and declared produced contracts, regenerate C04 launch overlay against that whole current root. Retain `h3-c04-core-v1.0.1` only if its journal semantics and consumed fingerprints still match exact C03/B02/storage/resource-policy/locator heads; otherwise version/reconcile the C04 core before launch. Bind exact C03 SHA/tree and every consumed contract fingerprint; validate the C03 deterministic operation-plan API, stable operation semantics, generation/space identity, failure/deferred dispositions, and SQLite-authoritative tail recovery. No C04 work before this gate.

## Serial write conflicts

C03 Atlas write domain: `src/vip_fvs/real_source_service.py`, `src/vip_fvs/multi_source_lifecycle.py`, `experiments/persistent_local_index/indexer.py`, `experiments/persistent_local_index/storage.py`, `tests/vip_fvs/integration/test_multi_source_lifecycle.py`, `experiments/persistent_local_index/tests/test_source_lifecycle.py`, `.orchestration/remaining-work/runs/H3-C03/`.

C04 Atlas write domain: `src/vip_fvs/real_source_service.py`, `src/vip_fvs/multi_source_recovery.py`, `experiments/persistent_local_index/storage.py`, `experiments/persistent_local_index/indexer.py`, `tests/vip_fvs/integration/test_multi_source_recovery.py`, `experiments/persistent_local_index/tests/test_source_lifecycle.py`, `.orchestration/remaining-work/runs/H3-C04/`.

Same-path overlaps that require serial exclusive ownership: `src/vip_fvs/real_source_service.py`, `experiments/persistent_local_index/storage.py`, `experiments/persistent_local_index/indexer.py`, `experiments/persistent_local_index/tests/test_source_lifecycle.py`. C03 and C04 are already HARD_BUILD_DEPENDENCY ordered, so run C03 to exact verified/adopted terminal state before C04 writes these shared paths. Their unique modules, unique integration tests, and per-task run directories are disjoint but are not independently launchable because of that dependency.

C02/C03 additional overlap: `src/vip_fvs/real_source_service.py`; B-Minimal+ write map requires narrowing/rescoping the concrete C03 packet before any C02 writer touches it. Current revised C03 Task3/Task4 plan itself owns enumeration_store and its unit test; the d9 candidate also touches scope view/policy paths, not real_source_service.py.

## Problem classification register

- `H3-C03-CORE-IDENTITY-DELTA` — `CONTRACT_RECONCILIATION_REQUIRED`.
- `H3-C02-VNEXT-OWNER-AUTHORITY` — `OWNER_DECISION_REQUIRED` for B-Minimal+ cutover; not authorization to use proposed outputs.
- `H3-C03-TASK5-NOT-BUILT` — `IMPLEMENTATION_REQUIRED`, then `VERIFY_REQUIRED` after its prerequisites are satisfied.
- `H3-C03-C04-SHARED-WRITER-PATHS` — `CONTRACT_RECONCILIATION_REQUIRED` / exclusive serial packet ownership.
- `H3-C03-TASK3-TASK4-CANDIDATE-VERIFICATION` — `ALREADY_SATISFIED` only for `d9d37c...` tree and its exact focused test set.

PROBLEMS=No new Problem ID written into controller catalog; the five labels above are preflight issue identifiers only.
DURABLE_HANDOFF=.orchestration/remaining-work/runs/H3-C03-C04/readiness-preflight/
PUSH_STATUS=PENDING after artifact verification and pre-push fetch.
NEXT_ACTION=Review these conditional packets; obtain explicit B-Minimal+ owner decision before any transition; then resync current accepted controller and regenerate non-dispatchable/READY status from exact evidence.
