# Proposed owner decision: adopt documentary tree and issue future Task 4/5 grants

**State:** `PROPOSED_NOT_ADOPTED — NO_IMPLEMENTATION_AUTHORITY`.
**Grant that authorized this preparation only:** `VIPV2-T45-SOURCE-EXCEPTION-DOC-PREP-01`.

## Decision requested after independent review

1. Review and, only if acceptable, explicitly adopt the exact coordinated documentary candidate identified by candidate commit SHA and tree in its completion receipt. Canonical adoption is a distinct owner action; this branch is not canonical authority.
2. If Task 4 is desired before applicable Gate B acceptance, issue a separate exact Task 4 source/test grant. Bind it to the adopted exception, exact current main/source/base SHA, source and test paths below, allowed operations and test commands, environment, isolated branch, expiry, supersession, and stop-on-stale rules.
3. If Task 5 is desired before applicable Gate B acceptance, issue a separate Task 5 grant with the same bindings. It must name its new integration-test path, bind accepted Task 2 and Task 3 interface fingerprints to the exact base (or cite an exact already-accepted immutable source snapshot whose receipt explicitly binds both), and require final verification against the independently accepted Task 4 interface SHA.

Adoption and either grant do not imply the other grant, Gate B `GO`, acceptance of a Task 0 predicate, or permission for runtime/model/media activity.

## Proposed exclusive paths

- Task 4: `experiments/persistent_local_index/siglip2_native.py`; `experiments/persistent_local_index/tests/test_siglip2_native.py`.
- Task 5: `experiments/persistent_local_index/embedding.py`; `src/vip_fvs/cli.py`; `tests/vip_fvs/integration/test_native_base_cli_contract.py` (new; absent from frozen source ref).
- Neither task writes `model_profile.py`, V1 `local_model.py`, the other's paths, or `main`. No other existing tests are included unless a new reviewed contract and exact grant names them.

## Method and claim boundary to include in any later grants

Fake-injected model-free TDD and static checks only. For Task 4, the proposed claim is guarded native Base local loader/adapter code without opening a model, processor, asset, cache, or device. For Task 5, require accepted Task 2/3 interface fingerprints at the exact base or an exact already-accepted immutable source snapshot whose receipt binds them, accepted Task 4 interface consumption, source authorization before factory construction, preservation of existing V1 no-flag behavior, and distinct V1 768-D and V2 Base 768-D semantic-space/generation identities. Test screening must prove no model/processor/assets/cache/network/media/device access. No authentic tokenizer, preprocessing, mask/pooling, MPS/device, or retrieval-quality claim is allowed.

## Exclusions and continued gates

No dependency/environment mutation, model/processor/cache/asset read or download, provider/cloud/network egress, device probe, protected/real media, benchmark, production/default-model promotion, Gate B promotion, Task 6+, canonical-main write, or destructive Git. Task 0/Gate B retain `NO_GO_BLOCKED`; H, all 56 A01–G05 identities/statuses, all refresh Steps 1–13, Gate A Task 1-only scope, historical receipts, and old T4-SYN/T5-SYN wording remain unchanged.

## Rejected alternatives and reconsideration triggers

- **Treat old T4-SYN/T5-SYN as native authority:** rejected; those slices explicitly test mocked behavior and cannot authorize genuine native wiring.
- **Treat documentary grant or candidate branch as implementation authority:** rejected; the current grant covers preparation/review only, and adoption is separate from source grants.
- **Treat matching 768-D dimensions as one semantic space:** rejected; V1 and V2 Base identities and generations remain distinct.
- **Broaden tests opportunistically to existing CLI/service suites:** rejected absent fresh side-effect inventory and an exact grant naming each path.
- **Reconsider this narrow route** only if the owner changes the desired implementation scope, approved Atlas/interface assumptions change, a frozen base/path fingerprint changes, review finds a cross-contract conflict, or Task 5 cannot preserve authorization ordering/no-flag behavior on its exact paths. Such a change requires a new recorded owner decision; it is not inferred here.
