# Event-Driven Portfolio Orchestration Protocol

**Status:** OWNER-APPROVED DESIGN; PROPOSED CURRENT PROCESS AMENDMENT  
**Scope:** long-lived Portfolio/Area controller orchestration for repository development.  
**Core law:** **Messages wake; Git proves.**  
**Does not authorize:** product-scope expansion, protected/archive-media execution, provider/cloud activity, model downloads, production export, Gate promotion, destructive Git, or canonical-main integration.

## 1. Why this protocol exists

Two coordination patterns were observed during Remaining-Work execution.

### RED — polling/manual-relay pattern

The earlier pattern used one or both of:

- user-visible side quests that returned after each bounded task, requiring the owner to copy the result into the next controller;
- recurring five-minute dependency watchers that fetched remote refs even when no useful state transition existed.

This caused unnecessary context/tool rebilling, token consumption, UI clutter, repeated WAITING responses, and avoidable owner relay latency.

### GREEN — event-driven portfolio pattern

The successful pattern used:

- one long-lived Portfolio Controller as global control plane;
- durable Git handoffs from Area Controllers;
- direct runtime task/resume messaging between controller contexts when supported;
- fresh Git verification after wake-up;
- automatic dependency derivation and downstream dispatch;
- owner return only for genuine hard boundaries.

Observed 2026-10-07 evidence included:

- Portfolio authority advancing to `e969d430284422a322778888c64d36ad40aa17ca`;
- Area-E publishing H3-E05 v1.0.1 requalification at `0d24ffba0d939c9ab7ee0187b9e29e5fdb49dcd7`;
- source-authority admin advancing to `8bd7db6c03e0f65e8c6bae9386a673f0022d2431`;
- Portfolio directly resuming Area-G, which fresh-fetched authority and continued G01/G02 work without owner copy/paste relay;
- Area-G checkpointing verified G01 Gen005 at `1e109556a715c6bbde13804055fbe7a8a537df76`.

The owner had removed recurring runtime schedulers. The durable Area-G state still contained historical watcher metadata, proving that watcher metadata is not runtime authority.

## 2. Core law

> **Messages wake; Git proves.**

Use runtime messaging/events to wake or resume work. Use Git only to establish durable truth.

A chat message, child success message, or runtime wake is never sufficient evidence for acceptance. The receiving controller fresh-fetches the relevant refs and independently validates exact SHA/tree, authority, dependency and handoff state before acting.

Git is durable memory and evidence transport. Git polling is not the default notification mechanism.

## 3. Controller topology

### Portfolio Controller

The Portfolio Controller is the global control plane and the exclusive writer for shared scheduling/authority state.

It owns:

- global dependency/frontier derivation;
- global authority/Atlas reconciliation;
- cross-area handoff consumption;
- direct downstream dispatch/resume;
- canonical-adoption coordination when separately authorized;
- convergence routing.

It should not duplicate Area product work.

### Area Controller

An Area Controller owns one durable area ref and its product frontier.

It:

- executes all currently authorized work in its area;
- fans out independent H4/worker lanes;
- persists a compact handoff;
- sends or exposes a completion event to Portfolio;
- remains resumable for bounded repair.

It does not mutate global authority.

### Worker / child

Workers perform bounded implementation, verification, debugging or analysis. They do not become durable knowledge stores. Code, receipts and Problems live in Git.

### Owner

The owner is not a message bus.

Return to the owner only for genuine authorization/architecture/destructive/external boundaries or bounded technical exhaustion.

## 4. Cross-controller handoff

A normal dependency transition is:

1. Area finishes a candidate or reaches a material state transition.
2. Area commits and non-force publishes its durable handoff.
3. Area emits a compact runtime event/message to Portfolio when the runtime supports direct communication.
4. Portfolio wakes and fresh-fetches Git.
5. Portfolio validates the exact handoff and updates global authority if justified.
6. Portfolio mechanically derives newly executable descendants.
7. Portfolio directly resumes the responsible existing controller, or spawns a replacement controller bound to the same durable identity when necessary.
8. The receiving controller fresh-fetches authority before product mutation.

The owner does not copy/paste ordinary handoffs between controllers.

## 5. No recurring polling scheduler

Recurring timers, cron-like automations, or five-minute Git-ref watchers are **not** a normal orchestration primitive.

Do not create them merely because a controller is waiting on another controller.

### Allowed wait behavior

- **Local useful work exists:** do not wait; continue it.
- **Known child/agent is active:** use the runtime's event/mailbox subscription primitive when available. In Codex multi-agent runtimes, `wait_agent` is an event subscription, not a poll.
- **No child is active and only an external controller dependency remains:** persist `WAITING_EXTERNAL_DEPENDENCY` and yield. Do not install a recurring watcher.
- **A direct resume/follow-up primitive exists:** Portfolio uses it to wake the downstream controller when the dependency becomes durable.
- **The runtime cannot address/resume the downstream controller:** surface that runtime limitation; do not silently replace it with a polling scheduler.

Short polling loops are prohibited. Repeated Git fetches without a state-transition reason are prohibited.

## 6. Runtime thread/agent handles

For future portfolios, prefer a topology in which Portfolio creates or otherwise owns addressable Area Controller runtime handles.

Where supported:

- spawn with clean context;
- retain the ephemeral runtime handle in controller-local state;
- resume an existing controller with direct follow-up instead of starting a duplicate;
- let evicted/terminal children be reconstructed from Git;
- never treat the runtime handle as durable project memory.

**Runtime handle = wake-up address. Git ref + handoff = durable identity.**

## 7. Waiting is not completion

A long-lived controller must not mark its Goal complete merely because no node is currently executable.

Use:

- `WAITING_EXTERNAL_DEPENDENCY` when another durable controller/authority transition is required;
- a true terminal state only when the controller's authorized frontier is exhausted or a genuine owner boundary exists.

A waiting controller may yield execution. It does not need a scheduler to remain logically active.

## 8. Single-writer authority

To prevent duplicate work:

- Portfolio is the sole global authority/Atlas writer.
- Each Area Controller is the sole writer of its area controller ref.
- Product writers have exclusive path/domain ownership.
- Cross-area state travels through immutable candidate identities and durable handoffs.
- A downstream controller never infers acceptance from another controller's prose response.

## 9. Event-driven rolling frontier

On every wake/event, Portfolio performs one bounded reconciliation cycle:

1. fresh-fetch authority and relevant area refs;
2. consume new durable handoffs;
3. close or resolve Problems supported by evidence;
4. derive READY / VERIFY / REPAIR nodes;
5. dispatch/resume all useful dependency-safe work;
6. checkpoint durable scheduler facts;
7. yield or event-wait when no nondelegable work remains.

Do not wait for whole-wave barriers. Do not manufacture work to occupy slots.

## 10. Parallelism

Use maximum useful dependency-safe concurrency.

Parallelize disjoint:

- implementation lanes;
- test families;
- read-only audits;
- review/verification;
- contract/path checks.

Serialize:

- shared authority mutation;
- overlapping writers;
- worktree/ref administration;
- canonical-main transport.

Resource leases still govern heavy jobs. This protocol removes coordination latency; it does not override resource or safety policy.

## 11. Owner-return boundaries

Continue autonomously through:

- ordinary child completion;
- ordinary test failure;
- ordinary review finding;
- bounded systematic repair;
- newly READY dependency-safe work;
- routine handoff consumption.

Return only for:

- new authorization requirement;
- architecture/spec contradiction beyond bounded existing authority;
- destructive/irreversible action;
- external credential or human interaction;
- technical-exhaustion budget;
- final canonical-adoption decision.

## 12. Historical watcher metadata

Fields such as `watch_automation_id`, `watch_interval`, or historical polling timestamps are not runtime authority.

If a runtime watcher has been removed, stale durable watcher metadata must not cause a controller to recreate it.

Future controller-state schemas should prefer:

- `wake_mode: DIRECT_MESSAGE | CHILD_EVENT | OWNER_RETURN`;
- `last_event_source`;
- `last_reconciled_ref`;
- `waiting_on`.

Do not persist periodic polling as the default coordination model.

## 13. Recovery

A fresh controller reconstructs from:

- current governing instructions;
- exact controller/authority ref;
- durable handoffs;
- candidate SHAs/trees;
- open Problems;
- current dependency graph.

It does not ask old child threads to retell history.

If a runtime controller thread is unavailable, spawn/resume a replacement from Git state rather than installing a watcher.

## 14. Acceptance tests for this protocol

A controller system conforms only if all are true:

1. A completed Area handoff can cause downstream work to start without owner copy/paste.
2. No recurring polling scheduler is created by default.
3. Every runtime wake is followed by fresh Git validation.
4. Portfolio is the only global authority writer.
5. Duplicate controller/product execution is prevented by durable identity and ownership.
6. Ordinary review/test/repair cycles do not return to the owner.
7. A real owner boundary still fails closed.
8. Terminal children can disappear without losing project knowledge.
9. A stale watcher field cannot reactivate polling.
10. Canonical-main integration remains separately owner-authorized.

## 15. Current-project migration

For the current Video Intelligence Pipeline wave:

- do not interrupt active Portfolio/G convergence merely to rewrite controller metadata;
- treat existing five-minute watcher fields as historical/non-authoritative;
- do not recreate deleted scheduler automations;
- use the current Portfolio -> durable handoff -> direct Area resume pattern through G03;
- apply schema/metadata cleanup only in a later bounded process-doc/state-maintenance change.

This protocol changes orchestration mechanics only. It does not change any Gate evidence rule, temporal authority, source immutability rule, product scope, or integration authority.
