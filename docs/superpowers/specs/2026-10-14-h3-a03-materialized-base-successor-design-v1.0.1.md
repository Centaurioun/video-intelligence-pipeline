# H3-A03 Materialized-Base Successor Design v1.0.1

**Status:** proposed; design/review only

**Applies to:** Remaining-Work Atlas H3-A03 / successor Task 5

**Design base:** controlled `codex/vipv2-control-plane-integration-20261014` HEAD `5bf57f357653adf3f887ec5d7b81f4b2e6117797`, tree `2ddc6ed0ea1216ccb3f84ac9e8430b3bfe363799`

## Decision

Add an opt-in, exact-identity `H3_A03_MATERIALIZED_BASE_V1` profile to `scripts/remaining_work_materialized_base.py`. The profile admits a current A03 overlay only when an immutable reconciliation record proves that a two-parent materialization commit contains both the current controller base and the exact required A02 candidate as parents, preserves the exact H3-A02 commit in candidate ancestry, and records a reviewed resolution for the three named product/test paths. It never converts blob equality into ancestry, changes H3-A03's Frozen Core, or transfers a historical review to changed bytes.

The A03 build candidate will be reconstructed on that materialized base. Reuse the historic candidate's production source blob only where the final candidate has the exact historic blob. The final tests and fixtures are reviewed and rerun as new candidate evidence. The original candidate, tests, verification, and review records remain immutable historical evidence.

## Governing identities and current failure

- H3-A03 Frozen Core: `.orchestration/remaining-work/prompts/H3-A03/core.md`, version `h3-a03-core-v1.0.0`, SHA-256 `17799539525c6f9c4f213ebbabe0e6cd77b636447259acfaf8bd0233456b54db`; JSON SHA-256 `58e9a8884a800bfe9171dd8a0a7f50d8446fb079ef213423dc705e15f32e2e87`.

- Existing launch overlay `overlay-authority-reconciliation-001.json` is based on `d6309b247a4336c65484d00c3c5a530aa7c3fe64`; it is stale.

- Required H3-A02 candidate: `49b62f27fa70f499fac3cab3c3c9dded1054bd2a`, tree `88d420d9948929252dec740a4f0eeeca07d39856`.

- Historical H3-A03 candidate: `db7b5c665e985727913f991621b105f5ac5a615e`, tree `6cc7e58511fd1b05c2f46c8cdf6cb9eb7c2deede`, parent exactly the required A02 candidate. Historical verification reported 7 focused and 148 module tests passing. Its supplemental review is `ACCEPT_WITH_LIMITS`, source-candidate-only; neither is current materialization or admission evidence.

- Historical candidate blobs: projection `a4c00ba984d0950a0686a6fbcc0bd8ef28598ce2`; fixtures `dd5666c369acafdef9ffd18280e80be0bd88b4b5`; test `6a10f80b23b8d5db6df50b541d982a1f29d3bcef`.

- Current controller-base blobs (at the prior exact reconciliation): projection `a4c00ba984d0950a0686a6fbcc0bd8ef28598ce2`; fixtures `dd5666c369acafdef9ffd18280e80be0bd88b4b5`; test `b6fd06d73d8ef9984d105402793598a7b160e052`.

- Problem: `.orchestration/remaining-work/runs/H3-A03/problems/H3-A03-LAUNCH-LINEAGE-001.json`, status `OPEN_RECONCILIATION_REQUIRED`. Preflight found the required A02 commit is not current-main ancestry and the three files have no common path ancestor in the examined merge.

- Existing owner authorization: `docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json`, SHA-256 `ce17ee6c3bc4952c48c308fbf6789a0a20bb329674e120c3b4e84c4aadecb6f6`. It authorizes the A02–A07 product chain and reuse of exact candidates only when current preflight/controller reconciliation pass. It excludes canonical-main integration and does not grant edits to the shared materialized-base verifier/control plane.

The prior route failed because it had no A03 materialized-base verifier profile, its overlay was tied to the stale base, exact ancestry was absent, the test blob differed, and the historical feature-review receipt was malformed (supplemental exact review repairs the review binding for the historical candidate only). The current controller base must be re-read when implementing; identities above are pinned design inputs, not a future launch grant.

## Versioned profile and reconciliation record

The profile is selected by the exact overlay profile id and schema version, not inferred from matching metadata. The record schema is `remaining-work-dependency-materialization-reconciliation.v1`; profile id `H3_A03_MATERIALIZED_BASE_V1` is an explicit validator branch.

Required overlay fields bind: task `H3-A03`; unchanged core fingerprints; current controller base SHA/tree; exact dependency SHA/tree; materialization commit/tree; candidate build base; generation head; profile id/version; record path and SHA-256; branch/worktree; exclusive path lease; active task grant; model/resource lease; open Problems; and exact current contract fingerprints.

Required record fields bind:

1. `controller_base_sha/tree`, `dependency_sha/tree`, and `materialization_commit/tree`.

2. Exact ordered parents `[controller_base_sha, dependency_sha]`; both parents must be commits and the required dependency commit must be an ancestor of the A03 candidate.

3. The simulated automatic merge tree, exact conflict-path list, and merge-base SHA computed from those immutable commits.

4. A path manifest limited to the A03 source, fixture, and test files in the frozen write domain. Each entry records base blob, dependency blob, result blob, disposition (`SAME_BLOB_RETAINED` or `REVIEWED_COMBINATION`), and rationale/review receipt identity. No unlisted conflict or path is admissible.

5. The manifest records both sides' exact blobs, selected result blob, and result disposition for every path. A02's exact source/fixture/test blobs differ from current-base blobs; the historical A03 candidate's projection and fixture blobs match current base, while its test blob differs. Retaining current-base source/fixture blobs is permitted only with those exact comparisons recorded and a fresh review that confirms the frozen Task-5 behavior remains satisfied. The test result must be a deliberate combination preserving all independently valid current and A02 tests; it receives a new semantic review and test verification. Its review receipt must bind the two exact input blob IDs, the resulting blob ID, the merge/materialization commit, the frozen core fingerprint, reviewer identity, and disposition. A review of any other inputs/result is rejected. Never silently select either side or claim the historic review covers the combined test blob.

6. `field_level_merge=false` unless a separately reviewed path-specific merge is explicitly recorded; default conflict behavior is STOP. No conflict deletion, fabricated common ancestor, or automatic preference rule.

7. Immutable preservation assertions: both parent commits retained; source/test history reachable; exact blob map verified at materialization and candidate commits; no historical receipt rewritten.

The validator recomputes all Git facts and record digest from the repository. It rejects unknown profile/version, unlisted conflict, modified record, incorrect parent ordering, stale controller base, wrong dependency tree, non-ancestor dependency, any blob mismatch, unresolved test conflict, missing review, overlay/record mismatch, stale contracts, missing task grant/lease, or any open blocking Problem. It does not trust a worker's booleans as proof.

## Minimal authorized implementation surface

After approval, the control-plane owner may add the profile to `scripts/remaining_work_materialized_base.py`, focused profile tests to `tests/scripts/test_materialized_base_validation.py`, and a versioned A03 record/overlay schema under `.orchestration/remaining-work/`. The A03 builder may write only the existing frozen paths:

- `src/gate0/feasibility/macos_stage_b_evidence_projection.py`

- `tests/gate0/unit/evidence_dag_fixtures.py`

- `tests/gate0/unit/test_evidence_projection.py`

- `.orchestration/remaining-work/runs/H3-A03/`

The control-plane paths require a distinct explicit write grant with exact paths, base SHA/tree, profile tests, and verifier-review obligation. The existing A03 grant does not silently expand to cover them. No change to Frozen Core v1.0.0 is needed if its consumed fingerprints remain exact; any fingerprint delta forces `DIRTY_BY_CONTRACT_DELTA` and a new core/authority decision.

## Admission and acceptance predicates

**Profile admission PASS** only if every identity, ancestry, conflict-manifest, review, current grant, current resource lease, exclusive ownership, unchanged-contract, and no-open-Problem check above passes against the exact current controller state.

**Profile REJECT** on any missing, unverifiable, stale, contradictory, extra, or caller-asserted field; a content-equivalent but non-ancestor dependency; a changed source blob; unresolved or unreviewed test merge; reviewer/candidate mismatch; or attempt to mutate old evidence.

**A03 acceptance** additionally requires a new candidate SHA/tree descending from the materialization commit, exact source/test blob manifest, required focused and full tests with observed results, fresh independent feature review bound to that candidate SHA/tree and all three paths, current task handoff, and independent Atlas adoption verification. Only then may A04 eligibility be recomputed; A04 is not READY by design approval.

## Exact remaining authorization

Owner decision required: approve the A03 profile/schema and grant a separate, bounded control-plane write domain for the verifier, its tests, and A03 versioned reconciliation records. This design does not authorize source implementation. After that approval, issue a current A03 task grant and resource lease, regenerate overlay against current controller state, and independently verify admission before any product write. Do not change canonical main, push, alter Gate/media/provider/production authority, or launch A05 ahead of A04.

**Proposed owner decision: APPROVE** this design only, with the bounded control-plane grant still required before verifier implementation.
