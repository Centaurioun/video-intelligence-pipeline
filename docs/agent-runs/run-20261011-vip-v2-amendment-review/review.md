# Independent review: proposed pre-Gate-B synthetic Tasks 2–5 amendment

- **Disposition:** `NEEDS_WORK`
- **Reviewed candidate:** commit `5653cacc703716b38926830078ec55dda28f4c10`, tree `2bbbd0c4d8dbcaf0a3c1250aedabfc8ba90565b6`
- **Exact base:** `9c9a54c89ad16734b092ee9537123ef49c2d17a3`
- **Review method:** read-only exact-base diff, focused contract/plan/entrypoint inspection, integration-design-spec comparison, static path existence check, and `git diff --check`. No product tests, implementation, model/runtime/media operation, network, fetch, or push.

## Blocking correction

The T5-SYN test manifest in the plan writes `test_cli_acceptance.py` without its directory. The repository path is `tests/vip_fvs/integration/test_cli_acceptance.py`. Because a worker grant must bind exact paths, this omission prevents the proposed test scope from being an exact grant as written. Correct the path in the coordinated candidate before owner approval. The other named existing test paths inspected here resolve; `test_siglip2_native.py` is explicitly a new file.

## Findings

- The candidate diff is append-only and limited to the stated eight governance/plan documents. No product source, test, checklist matrix, blocked receipt, or integration-design-spec path is changed.
- T2-SYN (storage/indexer), T3-SYN (search and explicitly optional retrieval adapter), and T4-SYN (new mocked adapter) have distinct path ownership, depend on the accepted Task 1 interfaces at a fresh exact base, and are concurrent only after separate exact grants. T5-SYN is explicitly serial after independent verification and joint acceptance of the three interfaces, with a separate later grant.
- Synthetic-only inputs and temporary outputs are bounded. The text excludes dependency/configuration changes, model/processor/checkpoint/cache access or acquisition, network/provider/cloud, real load/inference/MPS/hardware checks, real/protected media, benchmarks, full archive, production integration, Gate promotion, and worker writes to canonical main. T5 additionally requires side-effect screening of `tests/vip_fvs/unit/test_real_source_service.py` and negative no-open/no-asset/no-cache/no-network guards; otherwise its claim must narrow or T5 defer.
- Adoption is conditional on exact owner acceptance plus separate canonical-adoption authorization. Adoption alone is not a grant or READY state; fresh base/interface checks and per-slice grants remain mandatory. No launch/entrypoint text makes a worker READY before those conditions.
- The proposal expressly preserves Task 0 and Gate B `NO_GO_BLOCKED`, Gate A Task 1-only scope, H, the 56 A01–G05 identities/statuses, all 13 refresh steps, historical evidence, and Tasks 6 onward under Gate B. The additions do not edit those prior states or the blocked receipt/matrix.
- Compared `docs/superpowers/specs/2026-10-09-vip-v2-siglip2-integration-design.md`: it defines architecture and task interfaces, states that implementation is not authorized by design approval, and does not conflict with a conditional execution-entry amendment.
- `git diff --check` passed. No execution or readiness evidence was generated.

## Required disposition

Fix the T5 path to the exact repository-relative path above, produce the successor candidate SHA/tree, and obtain independent review of that exact successor before presenting it for owner decision. This review does not approve, adopt, or authorize the proposal.

## Successor-candidate re-review addendum (2026-10-11)

- **Disposition:** `ACCEPT`
- **Corrected candidate:** commit `e85f7e70ed169179eb7e202ef4a301763a67ff12`, tree `c7c140999dc7107212c70196554c2fa79b16cc2b`
- **Exact base:** `9c9a54c89ad16734b092ee9537123ef49c2d17a3`

The sole diff from reviewed candidate `5653cacc703716b38926830078ec55dda28f4c10` is the one-character-context path correction in the plan from bare `test_cli_acceptance.py` to exact `tests/vip_fvs/integration/test_cli_acceptance.py`; that path exists. `git diff --check` passes against the exact base. The original review's other scope/invariant findings remain applicable because no other candidate content changed: eight append-only coordinated docs; synthetic and disjoint T2/T3/T4 with separate grants; T5 serial after accepted/verified interfaces with separate grant and service-test side-effect/negative guards; no READY before exact acceptance/adoption/grant; Task 0 and Gate B remain `NO_GO_BLOCKED`; preserve H, all 56 IDs/statuses, 13 steps, Gate A Task 1-only scope, Tasks 6+ Gate B restriction, and authentic model/runtime/media limits. The integration design spec remains unchanged and non-conflicting. This disposition is review of the proposal only; it does not approve, adopt, grant, or activate work.
