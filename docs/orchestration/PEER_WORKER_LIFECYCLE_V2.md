# Peer Worker Lifecycle v2

## Purpose

Make substantial peer-worker execution correct even when the Codex App returns only an unresolved `clientThreadId` and the Main Controller cannot reliably list, wait for, or resume the peer chat.

Chat/thread lifecycle is an acceleration mechanism, not authority.

Durable Git state is the completion transport.

## Applicability

Use this lifecycle for every substantial task that already requires a peer/top-level Luna Medium worker under `AREA_CONTROLLER_RUNTIME_POLICY.md`.

This includes:
- implementation writers;
- candidate-producing tasks;
- gating verifiers;
- gating reviewers;
- seam-resolution workers.

Native subagents remain limited to lightweight read-only helpers.

## Hard rule

After a peer task is successfully created, the Main Controller MUST NOT block on:
- `Waiting for chat`;
- repeated `list_threads` calls;
- resolving `clientThreadId` to a real thread ID;
- same-thread follow-up.

If a real thread ID is immediately available, it may be used for convenience, but it is not required for correctness.

## Required dispatch contract

Before creating a peer worker, the Main Controller writes a durable task packet that fixes:

- task_packet_id;
- exact base SHA/tree;
- exact candidate branch name;
- exact worktree/write domain;
- exact terminal receipt path;
- required tests/review scope;
- allowed/forbidden actions;
- requested model = Luna;
- requested reasoning = Medium.

The peer prompt MUST require the worker to:

1. work only on the assigned branch/worktree/write domain;
2. write the terminal receipt at the exact receipt path on the candidate branch;
3. commit every durable candidate/checkpoint;
4. non-force push the candidate branch before terminal return;
5. record exact candidate SHA/tree;
6. use one terminal status:
   - `DONE`
   - `NEEDS_CONTEXT`
   - `BLOCKED`
   - `FAILED`
7. never depend on the parent being able to resume the same thread.

## Worker terminal receipt namespace

Every substantial peer receives one unique append-only terminal receipt path:

`.orchestration/worker-receipts/<AREA>/<TASK_PACKET_ID>/<WORKER_GENERATION>.json`

Rules:
- the receipt path is added explicitly to that worker's operational write allowance;
- no other worker edits that receipt;
- receipt files are immutable after terminal commit;
- receipts are non-authoritative operational evidence until independently reviewed/verified as required;
- the namespace is never a substitute for canonical Atlas/controller state.

The receipt uses the existing area-receipt semantics plus a terminal `status` of:
`DONE|NEEDS_CONTEXT|BLOCKED|FAILED`.

## Codex App dispatch compatibility

Current repository evidence demonstrates that the Codex App wrapper may reject otherwise valid-looking **project-bound** `create_thread` requests with `create_thread received invalid arguments`.

This is not sufficient evidence that peer-thread creation is unavailable.

A proven recovery pattern exists from B-AUX and is authoritative for runtime compatibility:

1. pre-create or identify the isolated local candidate/review workspace and exact branch;
2. use a **projectless top-level thread** with that explicit local workspace/task packet;
3. omit the model/reasoning override on the initial `create_thread` call when the wrapper rejects creation-time routing arguments;
4. the initial prompt MUST be bootstrap-only and MUST forbid substantive implementation/review/verification work before routing correction;
5. once a real thread ID is returned, send a corrective follow-up using the same live thread with:
   - requested model `gpt-6-luna`;
   - requested reasoning `medium`;
   - the exact durable task packet / worktree / branch / receipt contract;
6. only after that corrective follow-up is accepted may the peer begin substantial work;
7. record:
   - project-bound attempts and exact error;
   - projectless creation result;
   - whether initial routing override was omitted;
   - whether corrective routing follow-up was sent;
   - requested versus observed model/reasoning separately.

The bootstrap-only initial thread MUST NOT:
- inspect or modify product files;
- perform a gating review;
- run exact verification;
- produce a candidate;
- mutate project authority.

If projectless creation succeeds but corrective model/reasoning follow-up cannot be sent, leave the peer inert and record `PEER_ROUTING_CORRECTION_BLOCKED`. Do not permit substantial work under unconfirmed routing.

If both project-bound and this proven projectless compatibility path fail, then record `PEER_THREAD_DISPATCH_BLOCKED`.

### Proven repository evidence

The compatibility pattern is grounded in durable B-AUX evidence:

- project-bound `create_thread` attempts were recorded as `REJECTED_INVALID_ARGUMENTS`;
- recovery was recorded as `PROJECTLESS_TOP_LEVEL_THREAD_WITH_EXPLICIT_LOCAL_PROJECT_WORKTREE`;
- successful B-AUX F4R review and verifier task packets record `initial_create_thread_model_override = OMITTED` followed by a corrective `gpt-6-luna / medium` follow-up.

This evidence establishes a transport compatibility workaround only. It does not widen project/product authority.

## Parent behavior after dispatch

Once create-thread accepts the task:

1. record the returned client/thread handle as observational metadata;
2. record the candidate branch and expected receipt path;
3. immediately return to area scheduling;
4. continue independent dependency-safe work;
5. at bounded reconciliation checkpoints, fresh-fetch the candidate branch;
6. if the expected receipt exists, consume it and verify the exact candidate;
7. if no receipt exists, do not short-poll and do not block the whole Area unless no independent work remains.

## Terminal discovery

A peer task is terminal only when one of these durable conditions is observed:

### DONE

Remote candidate branch exists and the terminal receipt says `DONE` with exact candidate SHA/tree.

Parent then dispatches required independent peer review/verification from that exact candidate.

### NEEDS_CONTEXT

Remote candidate branch/receipt records `NEEDS_CONTEXT`.

Parent creates a new task packet version containing:
- previous durable checkpoint;
- exact missing context;
- unchanged authority boundaries.

A NEW peer worker may continue from that durable state.

Same-thread recovery is optional.

### BLOCKED

Receipt records an exact blocker and evidence refs.

Parent decides whether it is:
- internal bounded remediation;
- external dependency;
- deferred seam;
- owner boundary.

### FAILED

Receipt records terminal technical failure with preserved evidence.

Parent applies systematic debugging before retrying.

## No-receipt / unresolved peer

An accepted peer creation with no resolvable thread ID and no durable receipt is `PEER_EXECUTION_UNOBSERVED`, not failure and not success.

The parent must not create a second writer for the same write domain until writer quiescence can be established.

It may continue independent read-only/non-conflicting work.

## Rescue procedure for pre-v2 peers

For a peer created before this lifecycle became authoritative:

1. inspect the known provisioned local worktree once;
2. verify expected branch/base/write domain;
3. if the worktree is clean and has committed progress ahead of the task base:
   - record the checkpoint SHA/tree;
   - independently inspect changed paths;
   - if no active writer evidence is observed, non-force push that exact candidate branch;
   - create a migration receipt marking `RECOVERED_PRE_V2_CHECKPOINT`;
4. if the worktree is dirty, changing, locked, or writer activity is ambiguous:
   - do not modify or replace it;
   - record `PEER_WORKTREE_OWNERSHIP_AMBIGUOUS`;
   - continue only independent work;
5. never discard committed work merely because the chat cannot be resolved.

## Verification and review peers

Gating review and exact verification peers use the same lifecycle:
- exact immutable candidate SHA/tree;
- dedicated peer branch or evidence branch;
- exact receipt path;
- commit + non-force push terminal evidence;
- parent consumes Git evidence, not chat text.

## Waiting policy

`Waiting for chat` is prohibited as an Area-level scheduling state.

An Area may wait only on:
- an explicit external dependency;
- a durable cross-area seam;
- owner action;
- a bounded technical blocker after independent work is exhausted.

An unresolved peer chat alone is none of these.

## Model policy

Main Controller: Luna High.

Every peer worker: Luna Medium.

Requested versus observed routing remains separately recorded.

## Authority

This lifecycle changes only worker transport/lifecycle semantics.

It does not widen:
- product scope;
- write domains;
- Frozen Cores;
- shared Atlas/controller authority;
- protected/archive/provider/model/export/Gate permissions.