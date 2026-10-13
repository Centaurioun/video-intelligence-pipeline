# Rolling-frontier / permanent readiness matrix

| Capability or gate | Required evidence | Current result | Classification / next condition |
|---|---|---|---|
| Existing logical Portfolio preserved | Same H0 identity and adopted DAG; no duplicate/root replay | **VERIFIED** | Existing identity `vip-v2-execution-portfolio-20261009-v1`; no Portfolio create or Root replay. |
| PR #76 canonical adoption | Canonical main contains exact merge/adopted contract | **VERIFIED** | `origin/main` observed at `58484ffeebe893aa3717bb2f73bd7e26d66ae481`; PR #76 merged there. Exact source-only/Task 4/5 governance remains distinct from execution grant. |
| Native peer creation | Two separately addressable native Codex IDs | **VERIFIED** | `fork_thread` IDs recorded in `native-peer-dispatch-verification.md`; project-targeted `create_thread` attempt failed with invalid args. |
| Concurrent dispatch | Both separate turns active over an overlapping interval | **VERIFIED** | Same observed start timestamp, distinct turn IDs. |
| Independent completion/lifecycle | Each peer separately progresses and reaches terminal disposition | **PARTIAL** | Peer A complete; Peer B remained in progress at last captured result. |
| Independent result retrieval | `read_thread` retrieves each outcome, plus durable lane artifact where writing work occurs | **PARTIAL** | Peer A retrieved independently. No Git-backed receipt for read-only diagnostic; Peer B terminal output not observed. |
| Exact V1 creation/lifecycle recipe | Historical app calls plus evidence limits | **PARTIAL** | V1 `create_thread`/continuation/monitor/read pattern reconstructed; no proof of one persistent scheduler or C05 worker dispatch. |
| Effective model/reasoning | Supported app-visible effective attestation for each peer | **NOT_OBSERVED** | Requested Luna/medium contract exists; continuation override was sent, but effective first-turn model/medium not exposed in returned metadata. |
| Isolated branch/worktree in native peer dispatch | Exact branch/base and exclusive-path validation per lane | **NOT_OBSERVED** | Diagnostic peers were read-only; no write lane exercised. Required before future source grants. |
| Durable peer registry | Adopted manifest/event state binds IDs, leases, SHAs and handoffs | **NOT IMPLEMENTED** | Exact schema proposed; change requires owner approval and durable artifact adoption. |
| Automatic scheduler / cross-session continuation | Persistent dispatch wakes/refills after controller is inactive | **NOT_OBSERVED** | Current `wait_threads` is an active controller wait, not evidence of a persistent scheduler. Requires supported harness plus owner approval. |
| Rolling refill | Newly READY independent node actually launched into vacated slot | **NOT_OBSERVED** | No third task/peer authorized; no filler task permitted. |
| Independent review | Authorized reviewer disposition for durable candidate | **PENDING** | This diagnostic has no code candidate; review five-doc branch before publication/adoption. |
| Documentation durability | Authorized branch with exact docs-only commit and safe non-force remote checkpoint | **PENDING** | Must validate five paths, diff, secret safety, fetch/check ancestry and push. |
| Task 4 native Base code/test | Exact accepted frozen interface, accepted Task1 profile identity, source/test grant and current base | **BLOCKED** | Do not launch from diagnostic. Current exact conditions and owner decisions must be revalidated against governing packets at a future execution boundary. |
| Task 5 native Base code/test | Accepted Task2/3 interfaces; exact Task4 frozen interface for build and accepted Task4 implementation for final verify; separate Task5 grant | **BLOCKED** | Dependency and authority gate; no launch. |
| Persistent multi-instance V2 readiness | Native tools, accepted durable dispatch config, model/lifecycle evidence and permitted scheduler | **NO** | Native manual peer capability is verified; full persistent/automatic Portfolio readiness is not. |

## Terminal-state rules

- `READY`: exact authorization and all dependencies/fingerprints current, base bound, exclusive paths and lease allocated, native creation route available.
- `PENDING`: required evidence or owner decision has not yet been obtained; do not dispatch.
- `BLOCKED`: explicit unmet authority, dependency or capability condition; preserve exact blocker.
- `NOT_OBSERVED`: diagnostic did not exercise the behavior. Never upgrade this to PASS from policy text or a prompt proposal.
- `STALE_IN_FLIGHT`: a running descendant consumed a changed base, interface fingerprint, path set or grant; its success is non-integrable pending rebind.

## Required owner decisions before execution

1. Adopt/authorize the proposed permanent native dispatch changes to `AGENTS.md`, Controller start instructions, throughput protocol and a versioned Goal template/Portfolio manifest.
2. Specify whether “permanent” means controller-driven native manual dispatch or a separately supported persistent scheduler; no automatic service was observed.
3. For any source work, issue separate exact Task 4 and Task 5 grants and accept their required interfaces/fingerprints/dependencies against fresh canonical/source refs. This diagnostic grants neither.
4. Decide the Codex app/harness support path for effective Luna/medium verification and project-bound `create_thread` argument repair if those are required features.
5. Review and disposition the five-document proposal branch before adoption; a documentation checkpoint alone does not install the proposed contracts.
