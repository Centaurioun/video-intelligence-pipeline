# Authority Pointer / CAS Audit

**Task:** H3-E02-C01-C02-B-MINIMAL-PLUS-IMPLEMENTATION-PLAN
**Audit base:** approved design HEAD `1f91b53a982b6efa5d5941cb2abf3c8a5f036b9c`
**Disposition:** no existing single Remaining-Work authority pointer or repository adoption CAS receipt was found; the approved design authorizes defining one narrow pointer/adoption contract.

## Findings

- `.orchestration/remaining-work/controller-state.json` names Atlas, registry, prompt index, launch pack and reconciliation paths, but no authoritative Git ref. Its `launch_base_sha` is historical metadata, not a mutable root pointer.
- `.orchestration/remaining-work/atlas/atlas.json` is controller content, not a pointer to its root commit.
- Historical `controller/gate1/portfolio-v1` and `controller/gate2/portfolio-v1` refs are Gate-specific and do not govern Remaining Work.
- Current E02/A06 adoption receipts record accepted branch commit/candidate/verification identities, but no designated root ref or expected-old CAS result. Branch naming plus receipts has acted as convention only.
- E02 reconciliation uses base/proposal branch names as lineage/push targets; it does not establish a unique authoritative root.
- The snapshot and approved design identify base `7c598e82a3713290613456c9cbf411b0114ef96a`, tree `b486ea879e082391db511edefe479626567b9b1f`. Candidate controller `5fe47047671d928614325f7a9fff954751a58f48` is an earlier commit (author date 06:33 +0300 versus 7c at 07:22 +0300) and has the same target-node state; it does not supersede the approved base. Branch labels alone are not authority.

## Narrow planned contract

Use exactly one Remaining-Work authority ref: `refs/heads/controller/remaining-work/authoritative`. Initialize it once at the fresh-transition-base complete controller root if absent. A proposal is a commit descending directly from the recorded old root. Adopt it only with one standard non-force Git ref update; the update must be conditional on the server's advertised old OID still matching the expected-old SHA, and the ref must be read back. This uses Git's existing ref update protocol rather than a separate registry service or generic transition ledger. The disposable bare-remote concurrency fixture must prove stale competing updates reject. If the remote hosting/update path cannot enforce the exact old OID without a force push or unconditional read-then-write race, stop and request an owner architecture decision.

Receipt minimum: authority ref, expected-old SHA, proposal SHA/tree, P5 whole-root PASS receipt, actual update result, resulting ref SHA, readback SHA, timestamp/actor, and `STALE_NOT_ADOPTED` when rejected. A proposal push alone never changes authority.

## Recovery

The snapshot ref `snapshot/pre-h3-e02-c01-c02-b-minimal-plus-20261005` remains at `7c598e82a3713290613456c9cbf411b0114ef96a` and is never moved. Before cutover, failures leave the prior authority untouched. After cutover, correction is a new forward generation and CAS; no rollback/reset.

## Evidence paths

- `AGENTS.md` sections 31–36, 44–50
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`
- `.orchestration/remaining-work/controller-state.json`
- `.orchestration/remaining-work/atlas/atlas.json`
- `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`
- `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`
- `.orchestration/remaining-work/runs/H3-A06/controller-adoption-verified-20261005.json`
- `.orchestration/remaining-work/runs/H3-E02/reconciliation/controller-reconciliation.json`
- `docs/agent-runs/run-20261005-h3-e02-c01-c02-b-minimal-plus-design/snapshot-manifest.json`
