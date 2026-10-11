# Remote evidence verification — amendment candidate and review

- **Run/lane:** `vip-v2-execution-portfolio-20261009-v1 / V2-PRE-GATEB-REMOTE-EVIDENCE-VERIFY-001`
- **Exact-base root checkpoint:** `9c9a54c89ad16734b092ee9537123ef49c2d17a3`
- **Verification checkout:** isolated branch `codex/vip-v2-remote-evidence-verify-20261011` based on that checkpoint.
- **Method:** fetched the four named branch refs directly from `origin` (GitHub), then used fetched object IDs for all SHA/tree/ancestry/path/content checks. No source, test, canonical-main, model, or media operation was performed. `git diff --check` was read-only and passed.

## Fetched remote refs

| Ref | Fetched commit | Tree | Result |
|---|---|---|---|
| `refs/heads/main` | `c9d8edcbac8ed5afe93a00a36db79c43af2f720a` | fetched and resolved | Current fetched main identity |
| `refs/heads/codex/vip-v2-execution-portfolio-root-20261011` | `9c9a54c89ad16734b092ee9537123ef49c2d17a3` | root checkpoint | Exact expected checkpoint |
| `refs/heads/codex/vip-v2-pre-gateb-amendment-candidate-20261011` | `e85f7e70ed169179eb7e202ef4a301763a67ff12` | `c7c140999dc7107212c70196554c2fa79b16cc2b` | Exact expected candidate SHA/tree |
| `refs/heads/codex/vip-v2-amendment-review-20261011` | `921f3e8358867ebf059f8301171d7c53ef59f92c` | `5728ed8ce015208eded2eebfd993627e3fe3aaf0` | Exact expected review SHA/tree |

Both candidate and review descend from fetched `main` and the exact root checkpoint. Candidate `e85f7e7` parent is `5653cacc703716b38926830078ec55dda28f4c10`; review `921f3e8` parent is `753a7d7f74ef010ad29d1190d4e6ef5e57527d65`. Review parent `753a7d7` is itself based on initial proposal `5653cacc`; the review branch does **not** include candidate commit `e85f7e7` as an ancestor. The review text explicitly names and checks that exact successor candidate.

## Commit path and ancestry findings

Candidate head commit `e85f7e7` changes exactly one path:

- `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md`

Its parent proposal commit `5653cacc` changes eight coordinated governance/plan paths and adds the original review memo:

- `docs/decisions/ADR-0002-post-completion-siglip2-migration-and-benchmark.md`
- `docs/migrations/siglip2-post-completion/00_README_AND_ENTRYPOINT.md`
- `docs/migrations/siglip2-post-completion/01_AUTHORITY_SCOPE_AND_ACTIVATION.md`
- `docs/migrations/siglip2-post-completion/19_POST_COMPLETION_REFRESH_PROTOCOL.md`
- `docs/migrations/siglip2-post-completion/24_FUTURE_CODEX_LAUNCH_PACKET.md`
- `docs/migrations/siglip2-post-completion/25_FUTURE_CHATGPT_ORCHESTRATOR_HANDOFF.md`
- `docs/migrations/siglip2-post-completion/26_COMPLETION_AND_MIGRATION_READINESS_CHECKLIST.md`
- `docs/superpowers/plans/2026-10-09-vip-v2-siglip2-migration-implementation-plan.md`
- `docs/agent-runs/run-20261011-vip-v2-amendment-review/review.md` (added in that proposal commit)

Review head `921f3e8` changes exactly:

- `docs/agent-runs/run-20261011-vip-v2-amendment-review/review.md`

Relative to fetched `main`, candidate ancestry changes 29 paths, including Task 1 product source/tests (`experiments/persistent_local_index/model_profile.py`, `experiments/persistent_local_index/tests/test_model_profile.py`), operational root state, Task 0 receipts/matrices, prior Task 1 reviews, and the amendment material. Therefore the candidate branch/head is **not safe to merge wholesale into main**. The one-path candidate head commit does not remove the unrelated inherited diff. Use a clean-main documentary adoption branch/PR that cherry-picks or reconstructs only the coordinated amendment plus necessary review/provenance evidence, followed by an exact-content independent review.

## Independent review findings and disposition

The remote review contains the original `NEEDS_WORK` disposition for initial proposal `5653cacc` because the T5 test manifest omitted the directory for `test_cli_acceptance.py`. Its successor-candidate addendum then records **`ACCEPT`** specifically for candidate `e85f7e70...`, tree `c7c140...`, and the exact base `9c9a54c...`. It verifies the corrected path as `tests/vip_fvs/integration/test_cli_acceptance.py`, says that path exists, and reports `git diff --check` passing against the base.

The ACCEPT findings are conditional and do not authorize adoption or execution. They cover eight coordinated append-only governance/plan docs; synthetic, disjoint T2/T3/T4 slices with separate grants; T5 serial only after accepted and verified interfaces with a separate grant and side-effect/negative guards; no READY state before exact acceptance/adoption/grant; and preservation of Task 0 and Gate B `NO_GO_BLOCKED`, H, all 56 predicate IDs/statuses, 13 refresh steps, Gate A Task 1-only scope, Tasks 6+ Gate B restriction, and authentic model/runtime/media limits. The reviewer compared the integration design spec and found no conflict. The review says its disposition does not approve, adopt, grant, or activate work.

**Verification conclusion:** Remote publication and exact identities verified; the independent review's final disposition is ACCEPT for the exact portfolio-branch candidate. The candidate lineage includes unrelated execution artifacts and Task 1 code, so it must not be merged directly. Exact documentary adoption content must be isolated from clean main and reviewed as a distinct candidate before any exact-candidate acceptance/merge decision.
