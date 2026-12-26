# Persistence Atomicity Implementation Plan

> **For agentic workers:** Future execution requires a separately authorized task. Follow the repository's current execution protocol and use test-driven development. This plan grants no implementation or migration authority. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish complete immutable objects and their provenance through one durable transactional reference update, with deterministic recovery.

**Architecture:** Stage and synchronize content-addressed objects before committing the complete reference graph and active pointer in one database transaction. Readers hold a consistent snapshot and a compatible pin until object use ends. Collection is a separate, fenced operation.

**Tech Stack:** Python, SQLite, supported local filesystem primitives, pytest and disposable generated subprocess fixtures.

**Spec:** [Accepted persistence atomicity design](../specs/2026-12-25-vip-persistence-atomicity-design.md), staged design tree `f93f29cbd6444fccf66534df9935ecb90eaafb8f`. Integrate that exact reviewed design before execution. This plan changes documentation only.

## Global Constraints

- Preserve immutable source media and source revision, stream, original PTS,
  rational timebase, origin, coordinate domain and evidence class.
- No real media, model/provider calls, downloads, production operation or Gate
  promotion. Any schema migration, deployment or rollback requires separate
  authority and backup validation.
- Never expose an incomplete generation. A durable database commit is the
  sole publication point. Do not acknowledge success before commit.
- Use supported filesystem locking and durability primitives. Fail closed if
  synchronization or integrity checks fail. Never collect source media.
- Proposed files and interfaces below are future work. Confirm the owning
  storage boundary before adding code. Do not mutate existing schemas in place
  without separately approved compatibility and migration decisions.

## Review Focus

- A failed database transaction leaves the prior generation visible.
- A process dies immediately before or after commit and retry resolves by attempt.
- File or directory fsync fails and publication never advances.
- A referenced object is absent or corrupt and readers refuse the generation.
- Collection races a pinned reader or pending writer and cannot remove its objects.

## Dependency order

Tasks 1 and 2 establish contracts and durable staging. Task 3 consumes both.
Task 4 consumes the transaction boundary. Task 5 consumes reader pins and
attempt ownership. Task 6 exercises the assembled path after Tasks 2–5.
Compatibility fixtures may be prepared alongside staging after Task 1.

### Task 1: Define the isolated store contract

**Files** Future `src/vip_fvs/immutable_publication.py` and
`tests/vip_fvs/unit/test_immutable_publication_contract.py`.

**Interfaces** Define immutable `PublicationBinding` carrying generation,
source revision, stream, typed PTS/timebase, origin, evidence class, policy and
artifact digest. Define `PublicationRequest` with attempt ID, expected
predecessor and complete bindings. Reject duplicate or inconsistent bindings,
nonpositive timebase denominators and missing required provenance.

- [ ] Write tests for valid rational source coordinates, mismatched stream or
  revision, invalid timebase, duplicate bindings and unsupported schema.
- [ ] Run `python -m pytest -q tests/vip_fvs/unit/test_immutable_publication_contract.py`
  and confirm behavioral failure after the test environment imports successfully.
- [ ] Implement the closed immutable types and validation, retaining exact
  source values and refusing semantic/proxy coordinates as source evidence.
- [ ] Run the same test command and confirm all cases pass.

### Task 2: Stage and synchronize immutable objects

**Files** Future `src/vip_fvs/immutable_publication.py` and
`tests/vip_fvs/unit/test_immutable_publication_staging.py`.

**Interfaces** Consume validated bindings. Produce
`stage_object(store_root: Path, content: bytes, expected_sha256: str) -> Path`.
Return only after digest verification, file fsync, no-replace installation and
directory fsync, including new parent entries. Verify existing content before reuse.
Acquire the store's writer fence before staging or starting a database
transaction. Hold it through commit or abandonment, then release it. Collection
takes the exclusive fence, so it cannot race the installation gap.

- [ ] Write tests for identical reuse, conflicting existing bytes, short write,
  file fsync failure and directory fsync failure. Inject errors at each boundary.
- [ ] Run `python -m pytest -q tests/vip_fvs/unit/test_immutable_publication_staging.py`
  and confirm the new behavior is absent.
- [ ] Implement owned temporary files and immutable installation. Clean up only
  owned temporary files; leave installed unreferenced objects for collection.
- [ ] Run the staging tests and confirm no failure returns a publishable object.

### Task 3: Commit references atomically

**Files** Future `src/vip_fvs/immutable_publication.py` and
`tests/vip_fvs/integration/test_immutable_publication_transactions.py`.

**Interfaces** Consume staged objects and validated requests. Define
`publish(connection, request) -> PublicationResult`. Store attempt identity
and request digest, all bindings and the active pointer in one transaction.
Use a conditional predecessor update and a supported SQLite FULL durability
configuration. Same attempt and same request returns the committed result.

- [ ] Write disposable SQLite tests for failure during reference insertion,
  or pointer update before commit. Assert rollback leaves the old pointer and
  no partial references. Separately simulate an ambiguous commit error after
  durable success and verify a fresh connection resolves the committed attempt
  and complete new pointer. Test stale predecessor and conflicting attempt reuse.
- [ ] Run the transaction test file and confirm the expected behavioral failures.
- [ ] Implement transaction handling, compare-and-swap and post-commit
  acknowledgment. Inspect durable attempt state after an ambiguous commit
  error using a fresh connection; never infer success from an exception.
- [ ] Run `python -m pytest -q tests/vip_fvs/integration/test_immutable_publication_transactions.py`
  and confirm all cases pass.

### Task 4: Pin readers and validate compatibility

**Files** Future `src/vip_fvs/immutable_publication.py` and
`tests/vip_fvs/integration/test_immutable_publication_readers.py`.

**Interfaces** Consume committed references from Task 3. Define
`open_generation(connection, store_root) -> PinnedGeneration` with explicit
close/context-manager lifetime. Validate schema before dereferencing and verify
all referenced object digests before serving a complete generation.

- [ ] Write tests for no generation, old/new snapshots, missing and corrupt
  objects, unsupported schema and source PTS/timebase round trips.
- [ ] Run the reader test file and confirm the expected behavioral failures.
- [ ] Acquire the store fence before opening the database snapshot. Establish
  the reader pin under that fence and retain it until all object use ends.
  Release the pin on close or failure. Refuse corruption without guessing
  missing evidence. Include a previously supported schema fixture and refuse
  newer unsupported versions.
- [ ] Run `python -m pytest -q tests/vip_fvs/integration/test_immutable_publication_readers.py`
  and confirm all cases pass.

### Task 5: Fence collection and recovery

**Files** Future `src/vip_fvs/immutable_publication.py` and
`tests/vip_fvs/integration/test_immutable_publication_recovery.py`.

**Interfaces** Consume committed attempts, reader pins and staged-writer
ownership. Define `recover(connection, store_root, request)` and
`collect_orphans(connection, store_root)`. Recovery returns a committed
matching attempt, retries an uncommitted request with its original predecessor,
or refuses conflicting identity. Collection protects committed references,
pinned readers and live staging attempts under the same fence.

- [ ] Write deterministic barrier tests for collection against a pinned reader
  and a staged writer, abandoned objects, retry after lost acknowledgment,
  and rollback as a new authorized pointer transaction.
- [ ] Run the recovery test file and confirm expected behavioral failures.
- [ ] Implement fenced collection and idempotent recovery. Keep uncertain
  ownership and corrupt committed references for explicit repair. Retain
  generations required by rollback policy.
- [ ] Run `python -m pytest -q tests/vip_fvs/integration/test_immutable_publication_recovery.py`
  and confirm all cases pass.

### Task 6: Qualify generated process interruption

**Files** Future `tests/vip_fvs/integration/test_immutable_publication_interruptions.py`
and a generated-only subprocess helper under `tests/vip_fvs/fixtures/`.

**Interfaces** Consume Tasks 2–5. Use temporary directories, generated bytes,
explicit synchronization barriers and a child process. No source media or
network access. The parent terminates only the test-owned child at a named
barrier and opens the store in a fresh process.

- [ ] Write cases for interruption during staging, after object installation
  and before commit, and after commit before acknowledgment. Assert the old
  or new complete generation as appropriate, then retry the same attempt.
- [ ] Run `python -m pytest -q tests/vip_fvs/integration/test_immutable_publication_interruptions.py`
  and confirm failures expose missing interruption handling.
- [ ] Complete the generated helper and exercise the assembled store. Record
  child exit status, reached barrier and recovered identity for each case.
- [ ] Run all six focused test files and `git diff --check`. Record exact
  interpreter, SQLite version, filesystem and observed results. Process
  interruption establishes process-crash behavior only. It cannot establish
  device power-loss durability. Obtain separate platform evidence before any
  power-loss claim.

## Plan review

The design's four alternatives and six refinement cycles remain the decision
record. Tasks 1–3 cover identity, durability and the commit point. Tasks 4–5
cover compatibility, readers, collection, rollback and recovery. Task 6 covers
generated process interruption and the limits of that evidence. No task
authorizes execution, migration, production access, signing or push.
