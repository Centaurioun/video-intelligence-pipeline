# VIP Autonomous Development Controller — Brave/ChatGPT Bridge Design

**Status:** PROPOSED_FOR_OWNER_REVIEW — DESIGN ONLY, NOT EXECUTION AUTHORITY.
**Baseline:** canonical main `c40a9336b86b70330fcda317155daa8f6b94dc4a`, checked 2026-11-17.
**Related active candidates:** A02 PR #291 at `ef3a4eb1b7f2763fcfa319332d1a44b4ed540412`; AC06 design PR #292 at `0e89bf83096a17f172a49a2fd649d8e31a59ceed`; AC06 implementation stacked PR #293 at `eb77ea9074ee228eed9d411189594db152a25b18`.
**Existing governing contracts:** `docs/architecture/THROUGHPUT_FIRST_DEVELOPMENT_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md`, `docs/architecture/CODEX_NATIVE_THREAD_OPERATIONS_RUNBOOK.md`, `docs/architecture/NESTED_NATIVE_CODEX_COORDINATOR_RUNBOOK.md`, `docs/portfolio/portfolio-v1/resource-policy-v5.yaml`, `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`, Owner alpha freeze and ordered A00–A06 backlog.
**Owner intent:** one ongoing Codex orchestration Goal, independently running genuine READY tasks, no repeated giant prompts or human arbitration for routine work, communication with the existing ChatGPT Project conversation through Brave when feasible, GitHub durability, bounded repairs and safe reclamation of newly created temporary worker worktrees.

## Approaches and selection

- A. Single Codex thread plus in-process subagents: cheapest for small tasks; does not replace genuine isolated independent H3 roots or robust restart.
- B. One logical H0 coordinator, native fresh Codex worker threads, opportunistic H4 subagents, serialized administrators, Git-backed recovery, browser consultation: **preferred**; uses existing repository protocols and native capability when observed.
- C. New unattended daemon/distributed queue: defer; would require durable process/scheduler verification, host security and maintenance. Do not promise background execution merely because a live controller can dispatch workers.

This is not a redesign of the existing Portfolio, a four-permanent-Gate-controller mandate, or a new Gate/task skill family. H0 is orchestration-only: scheduling, dispatch, verification, conflict resolution, release and durable reporting, NOT product source implementation.

## Control plane and roles

1. **H0 logical controller:** owns dependency-DAG resolution, admission, exact grants, shared contracts, global resource/path leases, dynamic BUILD/VERIFY/REPAIR frontiers, PR/evidence monitoring and one non-main integration owner. It can resume in a fresh native thread from Git-backed state; a thread itself is not assumed persistent.
2. **Area leads:** optional, only for a sustained independent domain that benefits from nested native delegation. Otherwise flatten the hierarchy.
3. **H3 workers:** fresh native thread plus verified unique branch/worktree and one narrowly bounded source ownership domain; first turn read-only, then authorized TDD implementation. The worker writes code, not H0.
4. **H4 subagents:** in-process bounded diagnostics within an H3 writer's already owned scope; never substitutes for a mandatory independent native H3 root.
5. **WORKTREE_ADMIN:** single serialized allocator/retirer, not an always-running agent by default.
6. **ENV_ADMIN and INTEGRATION:** separate serialized ownership and read/verify evidence. Only one non-main portfolio integration path. A clean Git merge is not semantic certification.
7. **ChatGPT adviser:** supplies reasoned recommendations and reviews via the exact conversation, not a general-purpose execution authority or human Owner impersonation.

A worker packet contains only task ID, base/commit/contract identities, path ownership, hard/soft dependencies, tests, evidence links, resource class, applicable permission scope, and stop conditions. It references governing contracts rather than copying hundreds of repeated prompt lines.

## Brave–ChatGPT message bridge

**Target:** the existing, user-specified ChatGPT Project conversation. The exact conversation URL is runtime configuration (for example `VIP_CHATGPT_CONVERSATION_URL`) in local, nontracked configuration. Never commit the private conversation identifier, browser cookies, access tokens, credentials or full personal tab inventories to GitHub.

Preferred transport: first-party Brave Browser integration in a supported ChatGPT desktop **Codex/Work** environment, after a read-only capability probe. Browser tooling observed by this ChatGPT conversation on 2026-11-17 supports listing/reading tabs, NOT typing or submitting. Opening the requested URL in a tab proves visibility only; **write/response automation is NOT_OBSERVED**. Codex CLI/IDE extension must not be assumed to expose desktop browser actions. No silent fallback to CDP, copied profile, OS accessibility, Playwright, credential extraction or unapproved remote-debugging port.

**Pilot gates:**

- Confirm the actual Codex host and tools can select Brave, address only the exact allowed conversation, type one harmless tagged consultation, submit exactly once and identify its corresponding assistant reply.
- Confirm the bridge can recover from missing tab, signed-out page, user consent prompt, timeout, partial stream, duplicated response, changed chat context and network interruption without guessing success or resending indefinitely.
- If the browser needs a user to approve website access/sign in, stop that operation for the user; do not bypass prompts. If unavailable, record `BRIDGE_UNAVAILABLE`, persist the request to GitHub and proceed with all unrelated READY work. A GitHub queue is persistence/recovery, **not** a magically active ChatGPT API.

**VIP-CONTROL/1 envelope:** a request has `request_id`, `controller_run_id`, `sequence`, `type=DECISION_REQUEST`, `question`, `options`, `recommended`, `sha_bound_evidence`, `risk`, `requires_owner`, and `reply_format`. The reply must repeat `request_id` and `controller_run_id` and state `DECISION`, `RATIONALE`, `CONDITIONS`, `AUTHORITY_LIMIT`. H0 treats unmatched text and unrelated user messages as untrusted and cannot promote them into decisions. Use one outstanding browser request per conversation; short capped retries only after definitive non-submission evidence. The returned advice may guide routine implementation inside an existing grant; it cannot authorize real media, model acquisition, destructive cleanup, Gate promotion or canonical-main merge.

Persist compact sanitized messages in an append-only Git-backed `decision-requests` / `decision-replies` ledger, with terminal receipt SHA. The browser UI need not and must not receive full source logs or secrets. Do not publish the user's conversation URL in the ledger.

## Scheduling and progress

Maintain continuously recomputed BUILD / VERIFY / REPAIR frontiers. Admit work only if a task is genuinely READY, current scope and exact grant permit it, dependencies and consumed contracts match, writable paths are exclusive and resource leases are available. Start all useful independent native roots before waiting; measure actual overlap rather than counting thread IDs. When one child finishes, verify Git/evidence, disposition the result, close the thread, release its leases and immediately refill the frontier. Feature-level review can run asynchronously from independent BUILD, but integration must honor hard VERIFY dependencies. An unexpected failure invokes systematic-debugging; after bounded evidence-based repairs, park affected descendants and continue other READY work. No work manufactured merely to fill agent slots.

**Superpowers skill router (triggered, not ritualized):**
- New architecture/behavior/interface → brainstorming; accepted design → writing-plans before implementation.
- Isolated implementation → using-git-worktrees.
- Two or more genuinely independent eligible tasks → dispatching-parallel-agents and native-thread dispatch contract.
- Feature/bugfix/refactor → test-driven-development.
- Unexpected failure → systematic-debugging; review feedback → receiving-code-review as warranted.
- Exact feature review on VERIFY frontier before convergence → requesting-code-review, not a redundant review after every micro-step.
- Any completion/acceptance assertion → verification-before-completion.
- Creating/modifying a Superpowers/project skill → writing-skills and its RED/GREEN/REFACTOR requirement. Do not create a new skill just to store project-specific rules.

## Worker and worktree lifecycle

Use state transitions: `PLANNED → ADMITTED → ACTIVE → HANDOFF_READY → VERIFIED → REMOTE_DURABLE → THREAD_CLOSED → REMOVAL_ELIGIBLE → WORKTREE_REMOVED`. A blocked or parked candidate has a distinct preserve/quarantine terminal outcome.

- Close/mark terminal inactive the *thread* as soon as its handoff is verified; thread closure is distinct from filesystem removal.
- Reclaim only **new, explicitly designated disposable worker worktrees created under a future bounded cleanup grant**. Never assume an existing historical worktree, branch, PR head, archive/recovery object, protected media or user directory is disposable.
- Before non-force removal, serialized WORKTREE_ADMIN confirms canonical path is under managed worktree root, no active native thread/process/lock/lease, exact Git top-level/common-dir/worktree identity, no unknown dirty or untracked files, candidate commits and unique evidence are remotely reachable, and independent recovery evidence passes. Check worktree again immediately before removal; record exact path/HEAD/disposition/size-before and size-after.
- An unknown/untracked state, unresolved ref or failed proof causes `QUARANTINED_PRESERVED`, not deletion. No `git clean`, `reset --hard`, `worktree remove --force`, `branch -D`, reflog expiration or object pruning. Branch deletion is a separate scoped decision.
- Prefer one shared compatible project environment and pinned local model asset store over worker-local full copies. Do not copy model weights. Audit disk use by worktree, environment, cache and large temporary output before selecting measured quotas. Tentative alerts: free disk <20%; admission hold for disk-heavy work <10%, subject to real calibration.

## Durable restart and delivery

Durable records include: exact source/main/PR SHA, Portfolio/node/Goal, task admission/release events, thread/native IDs only when truly observed, worktree path/lease, file ownership, delivered commit/tree, tests, open Problems, review and decision evidence, cancellation reason, cleanup receipt and next READY frontier. Keep a small Git-backed controller state and append-only event log on an exclusive control branch; coalesce/merge through the authorized non-main integration path. No full browser transcript or hidden model reasoning in GitHub.

On controller interruption: read governing repository contracts and current main; fetch branches; reconcile ledgers/leases/native thread inventory without guessing; do not recreate an ambiguously pending native worker; park uncertain state and resume only verified READY nodes. One logical H0 may be restarted as a new session; uninterrupted unattended execution after the session ends is NOT_OBSERVED and requires a separate supported runner design.

## Alpha-first exit

Do not build a generic orchestration platform instead of finishing the product. Prioritize current A02/AC06 review/integration evidence and only actual remaining A03–A06 work under the existing Owner alpha freeze. Historical SigLIP2 acceptance evidence is not automatically current artifact proof. The first pilot should prove two genuinely independent workers overlap; one terminal slot is refilled; one managed temporary worktree is safely preserved/retired when eligible; a controller restart reconstructs state; and the Brave decision request is honestly recorded as SUCCESS or BLOCKED. Publish results to GitHub.

## Restrictions and decision boundaries

This design does NOT authorize protected/real-media execution, model/checkpoint downloads, cloud/provider calls, production exports, destructive historical Git cleanup, canonical-main merge, Gate promotion, unrelated scope expansion or an indefinite background daemon. One future explicit Owner grant may cover multiple **bounded routine** operations, including non-force PR publication and safe removal of newly created managed disposable worktrees; it cannot silently widen higher-level policies. An Owner decision is still required when the task crosses a genuine restricted boundary. NEVER relabel ChatGPT advice as Owner approval.

**Unverified at design time:** Brave write-and-read operation from Codex, real native parallel dispatch under current host, durable background scheduler, local disk/worktree inventory, disk reclamation metrics, exact final alpha acceptance.
