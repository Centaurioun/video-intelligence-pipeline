# Proposed owner decision: adopt documentary tree and issue future Task 4/5 grants

**State:** `PROPOSED_NOT_ADOPTED — NO_IMPLEMENTATION_AUTHORITY`.
**Grant that authorized this preparation only:** `VIPV2-T45-SOURCE-EXCEPTION-DOC-PREP-01`.

## Decision requested after independent review

1. Review and, only if acceptable, explicitly adopt the exact coordinated documentary candidate identified by candidate commit SHA and tree in its completion receipt. Canonical adoption is a distinct owner action; this branch is not canonical authority.
2. If Task 4 is desired before applicable Gate B acceptance, issue a separate exact Task 4 source/test grant. Bind it to the adopted exception, exact current main/source/base SHA, source and test paths below, allowed operations and test commands, environment, isolated branch, expiry, supersession, and stop-on-stale rules. Before launch, require an independently accepted Task 1 `ModelProfile` interface fingerprint bound to the exact Task 4 base, or an exact previously accepted immutable source snapshot whose acceptance receipt/contract records and binds that fingerprint. Missing acceptance/fingerprint, stale base, or mismatch blocks launch; plan approval does not count as interface acceptance.
3. If Task 5 is desired before applicable Gate B acceptance, issue a separate Task 5 grant with the same bindings. It must name its new integration-test path, bind accepted Task 2 and Task 3 interface fingerprints to the exact base (or cite an exact already-accepted immutable source snapshot whose receipt explicitly binds both), and before BUILD bind either (a) an independently accepted Task 4 interface fingerprint whose acceptance receipt binds it to Task 4's exact source SHA, with that same fingerprint bound to Task 5's exact consuming base, or (b), only for overlapping Task 4 BUILD, an exact frozen Task 4 interface fingerprint independently reviewed and bound to Task 4's exact source base and Task 5's exact consuming base. Final VERIFY must use the independently accepted Task 4 interface SHA matching that consumed fingerprint and retaining the Task 1 interface binding; any interface change makes Task 5 descendants stale and requires rebind/review.

Adoption and either grant do not imply the other grant, Gate B `GO`, acceptance of a Task 0 predicate, or permission for runtime/model/media activity.

## Proposed exclusive paths

- Task 4: `experiments/persistent_local_index/siglip2_native.py`; `experiments/persistent_local_index/tests/test_siglip2_native.py`.
- Task 5: `experiments/persistent_local_index/embedding.py`; `src/vip_fvs/cli.py`; `tests/vip_fvs/integration/test_native_base_cli_contract.py` (new; absent from frozen source ref).
- Neither task writes `model_profile.py`, V1 `local_model.py`, the other's paths, or `main`. No other existing tests are included unless a new reviewed contract and exact grant names them.

## Method and claim boundary to include in any later grants

Fake-injected model-free TDD and static checks only. For Task 4, require the independently accepted Task 1 `ModelProfile` interface fingerprint at its exact base (or the receipt-bound accepted-snapshot alternative above); Task 4's accepted interface SHA must retain that binding for Task 5 final VERIFY. Its proposed claim is guarded native Base local loader/adapter code without opening a model, processor, asset, cache, or device. For Task 5, require accepted Task 2/3 interface fingerprints at the exact base or an exact already-accepted immutable source snapshot whose receipt binds them, and before BUILD bind either an accepted Task 4 interface or the independently reviewed frozen Task 4 interface for overlapping BUILD, both to exact bases. Final VERIFY consumes the accepted Task 4 interface matching the frozen fingerprint and retaining Task 1 binding. Also check source authorization before factory construction, preserve existing V1 no-flag behavior, and retain distinct V1 768-D and V2 Base 768-D semantic-space/generation identities. Test screening must prove no model/processor/assets/cache/network/media/device access. No authentic tokenizer, preprocessing, mask/pooling, MPS/device, or retrieval-quality claim is allowed.

## Exclusions and continued gates

No dependency/environment mutation, model/processor/cache/asset read or download, provider/cloud/network egress, device probe, protected/real media, benchmark, production/default-model promotion, Gate B promotion, Task 6+, canonical-main write, or destructive Git. Task 0/Gate B retain `NO_GO_BLOCKED`; H, all 56 A01–G05 identities/statuses, all refresh Steps 1–13, Gate A Task 1-only scope, historical receipts, and old T4-SYN/T5-SYN wording remain unchanged.

## Rejected alternatives and reconsideration triggers

- **Treat old T4-SYN/T5-SYN as native authority:** rejected; those slices explicitly test mocked behavior and cannot authorize genuine native wiring.
- **Treat documentary grant or candidate branch as implementation authority:** rejected; the current grant covers preparation/review only, and adoption is separate from source grants.
- **Treat matching 768-D dimensions as one semantic space:** rejected; V1 and V2 Base identities and generations remain distinct.
- **Broaden tests opportunistically to existing CLI/service suites:** rejected absent fresh side-effect inventory and an exact grant naming each path.
- **Reconsider this narrow route** only if the owner changes the desired implementation scope, approved Atlas/interface assumptions change, a frozen base/path fingerprint changes, review finds a cross-contract conflict, or Task 5 cannot preserve authorization ordering/no-flag behavior on its exact paths. Such a change requires a new recorded owner decision; it is not inferred here.

## Current accepted Task 1 interface evidence to bind at Task 4 launch

The independent A6 review accepted with limits Task 1 candidate `7a11fe668c482cf929b8e97e52ef23cb727090fd`, tree `6b5908620ae36d5d3be11b9952a145fb73e17ce8`, including the six-path profile-asset continuation. Its exact `experiments/persistent_local_index/model_profile.py` Git blob fingerprint is `4c27550c417f7bdc85f3f87a62dee939ffd6d43b`; the review receipt is `docs/agent-runs/run-20261012-vipv2-profile-asset-task1-continuation/reviews/independent-a6-implementation-review.md` in the frozen source snapshot. The same blob is present at frozen source commit `1b55bea06dd580896cab3557ee3eaf47bec959b7`. A future Task 4 grant must verify this (or a newer independently accepted) fingerprint against its exact base and stop on any mismatch. The accepted scope is profile/identity plumbing only; it does not establish authentic tokenizer or runtime semantics.
