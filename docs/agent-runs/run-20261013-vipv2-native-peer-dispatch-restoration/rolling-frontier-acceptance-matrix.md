# Fresh-thread and rolling-frontier acceptance matrix (updated)

| Criterion | Current disposition | Evidence / exact limit |
|---|---|---|
| `NATIVE_PEER_CONCURRENCY` | **VERIFIED_PREVIOUSLY** | Prior two-peer test used native `fork_thread`; concurrent IDs A `01a13316-a3a4-7320-a484-b776ba21fbd3`, B `01a13316-a7cc-74a0-bbcd-0e4cb19463b7`. Peer B terminal final was independently read: completed/idle. Forks copied Coordinator context, so this is concurrency evidence only. |
| `FRESH_THREAD_CREATION` | **VERIFIED** | Current native `create_thread` succeeded; thread `01a13335-5344-70d2-b06b-6a0df6af6be9`. Earlier errors do not invalidate this success; exact reason for one class of prior well-formed request errors remains unknown. |
| `NO_HISTORY_INHERITANCE` | **VERIFIED_FOR_EXPOSED_SAVED_TURNS** | New thread was created with `create_thread`, not fork; its wrapper-visible history shows only its own first prompt/turn and no Coordinator turns. Wrapper does not expose `sessionId` or `forkedFromId`, so session-root identity and context outside exposed saved history remain `NOT_OBSERVED`. |
| `PROJECT_CWD_BINDING` | **VERIFIED** for project/root path; branch binding **NOT_OBSERVED** | App list reports VIP project ID `1c15c3b9-5df2-46fb-9d3b-285b8c2189ee`, cwd `/Users/yusuf/Repos/video-intelligence-pipeline`. Thread was on shared branch `integration/h3-a07-verified-adoption-20261005` at `98ce26c…`, not the named docs branch. Project target did not provide requested branch/worktree isolation. |
| `EFFECTIVE_MODEL_EVIDENCE` | **NOT_OBSERVED** | Request asked for `gpt-6-luna` / `medium`; thread metadata/read did not expose effective selection. Current wrapper description lists supported model/reasoning options, not an account-specific `model/list` response. |
| `FRESH_THREAD_LIFECYCLE` | **VERIFIED** | Native creation returned thread; first turn ID `01a13335-5606-7752-815a-0df2ab394478` completed; `wait_threads` saw idle; `read_thread` independently returned final text. |
| `DURABLE_PEER_REGISTRY` | **NOT IMPLEMENTED** | Versioned event/peer schema proposed; no persistent Portfolio registry changed or verified. |
| `CONTROLLER_DRIVEN_REFILL` | **NOT_OBSERVED** | No genuinely READY third task was authorized/launched into a released slot. No filler created. |
| `PERSISTENT_AUTONOMOUS_SCHEDULER` | **NOT_OBSERVED** | App exposes active-controller wait/read tools; no background scheduler was tested or discovered. |
| `PERMANENT_TEMPLATE_REVIEW` | **ACCEPT** | Reviewer `fresh_thread_doc_review2` independently reviewed immutable candidate `d614847e034b8d57e7d10ebf03cfeaa869be4185` read-only and accepted the correction: `VERIFIED_FOR_EXPOSED_SAVED_TURNS`, with session-root identity/context beyond exposed history left `NOT_OBSERVED`. Prior candidate `7cda7234f8e22582ada7e1dba34fe0b084f079f3` was `REVISE` and is preserved as history. |
| `APP_SERVER_ACCESS` | **NOT_AVAILABLE in current tool surface** | Official docs specify JSON-RPC `thread/start`, `turn/start`, `thread/read(includeTurns)`, `model/list` and root/history metadata. No already-connected App Server RPC tool/transport appears in current tool inventory. Do not start one. |
| `AGENTS_API_FUTURE_OPTION` | **SEPARATE_INTEGRATION_REQUIRED** | Official docs describe app/API-created agent sessions, asynchronous events and webhooks, a distinct application/session system—not a Codex desktop Recent Instance. Requires separate account/API/billing/infrastructure/security approval; no API calls made. |

## Operational status meanings

- `READY` requires exact task grant and current dependency/interface fingerprints, verified base and branch/worktree, exclusive path ownership, compatible resource lease, and working **fresh** native creation. A project root path alone is not isolation.
- `PENDING` means required evidence/owner decision has not arrived. Do not dispatch.
- `BLOCKED` means a specific grant, dependency, verified tool, branch binding or scheduler capability is absent.
- `NOT_OBSERVED` means not exercised or hidden by the wrapper; never promote it based on documentation alone.
- `STALE_IN_FLIGHT` means consumed source/interface/ownership/authorization changed; do not accept the stale success without exact rebind.
- Fresh creation, turn start/continuation, live-controller refill, and autonomous background scheduling are separately gated.

## Future execution gates

1. Independently review this revised documentation commit and adopt the fresh-thread template/Controller protocol changes under the correct governance authority.
2. Decide controller-driven scheduling vs a persistent background service. If the latter is necessary, evaluate a supported App Server client or separately designed Agents API application; do not conflate their identities or permissions.
3. Resolve project-target branch/worktree behavior. A write-capable lane requires an exact isolated branch/worktree from recorded base before source permission is granted.
4. Make model catalog/effective model evidence available or explicitly accept its limit under the repository policy; no effective attestation was exposed by current wrappers.
5. Only then dispatch independently READY and authorized Portfolio work. Task 4/5 source/test grants, interface acceptance, and other existing dependencies remain separate gates. This diagnostic does not activate them.
