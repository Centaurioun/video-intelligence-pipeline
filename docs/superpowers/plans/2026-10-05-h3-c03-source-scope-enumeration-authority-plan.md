# H3-C03 Source-Scope Enumeration Authority Implementation Plan

> **For agentic workers:** This is a gated future plan. Do not execute it from this design task. Use the repository's current execution-first lane protocol for any later authorized work; stock `subagent-driven-development` is not the repository's ordinary executor.

**Goal:** Establish a local trusted producer, scope-policy, immutable receipt, and independent verifier contract so C03 can accept either populated or EMPTY source-scope snapshots only after complete exact-scope enumeration is proven.

**Architecture:** A registered local enumerator reads an immutable source view of an exact versioned scope and writes a canonical result plus immutable terminal attempt through trusted stores. A separate scope-policy authority issues exact-definition `ENUMERATE_SOURCE_SCOPE` decisions. A service-owned resolver verifies the receipt, artifact bytes, attempt, pinned producer/config registry, trusted issuer principals, current expiry/revocation generation, and exact entry-set binding before C03 constructs either snapshot variant.

**Tech Stack:** Existing Python local pipeline, canonical UTF-8 JSON/SHA-256 conventions, a C03-specific closed enumeration artifact envelope, local trusted provenance/policy stores, and repository-pinned trust registry. Reuse Gate-0 digest conventions without widening its artifact registry. No PKI, network service, provider call, or package addition is proposed.

**Spec:** [2026-10-05-h3-c03-source-scope-enumeration-authority-design.md](../specs/2026-10-05-h3-c03-source-scope-enumeration-authority-design.md)

## Preconditions and authorization gates

1. Owner approves the design spec above. This plan does not count as that approval.
2. Before contract/core work, resolve the exact task-supplied C03 core v1.0.2 bytes and SHA-256 and reconcile the accepted C03 design, C02 candidate, B02 removal contract, and current shared authority references. The supplied v1.0.2 bytes were `NOT_OBSERVED` in the design checkout.
3. Owner separately approves the successor enumeration-authority contract and any C03 successor core/dependency fingerprint changes.
4. Product implementation, schema files, Frozen Core, Atlas, controller, archive-wide execution, provider/cloud use, model downloads, and Gate promotion are outside the authority of this plan until separately authorized.
5. The composition root, trust-store threat boundary, owner registration authority, and trusted-store writer identity must be accepted explicitly before building production paths. If same-host store/registry rewriting is in scope, stop for a separate trust-platform decision.

## Global Constraints

- The canonical local issuer/producer trust registry is pinned by exact digest in the accepted application release.
- The public `MultiSourceSnapshotService` boundary never accepts resolver, registry, clock, verifier result, issuer proof, or trusted boolean from a request, CLI, or plugin.
- `COMPLETE` is emitted only after explicit normal exhaustion of the exact source scope and durable canonical result readback.
- `PARTIAL`, `FAILED`, `CANCELLED`, `RUNNING`, missing attempts, and absent errors cannot yield current snapshot authority.
- Existing `MultiSourceManifest` bytes/digest and non-empty invariant remain unchanged.
- Populated `entry_set_digest` is the exact existing manifest digest; EMPTY uses only the fixed canonical zero-entry commitment.
- Scope decisions bind one exact scope definition and stable source view under `ENUMERATE_SOURCE_SCOPE`; no revision substitution or wildcard scope is accepted.
- Expiry, revocation, issuer/producer status, and registry pin are re-resolved at each use.
- A mutable source scope without an immutable view/version or equivalent stable-mutation guarantee cannot yield `COMPLETE`; its completeness remains `NOT_OBSERVED`.
- Producer identity is derived from trusted execution context. Receipt/policy issuer identity is assigned by the trusted authority/store and is never producer/request input.
- Registry and policy/revocation records are read at one serializable authority generation and atomically compare-and-admitted immediately before service use.
- Content digest integrity is never described as issuer authentication.
- Preserve source media and exact locator strings; this plan adds no deletion, rewriting, or path canonicalization authority.
- No Gate promotion, archive-wide enumeration, provider/cloud request, model download, or production product orchestration.

## Review Focus

- Empty output after a permission or iterator error: a failure injection must produce `PARTIAL`/`FAILED` and no receipt, even when `entry_count == 0`.
- A mutable artifact store returning different bytes for the same artifact ID: verification must fail on payload digest and trusted-store identity checks.
- A valid receipt replayed for a different scope definition, source-view token, snapshot revision, manifest digest, or entry count: exact tuple mismatch must fail before snapshot construction.
- Source mutation during enumeration or no stable source view: no complete receipt may be issued, even if the adapter reaches end-of-iterator without an exception.
- Expiry/revocation or registry drift after evidence resolution but before service admission: generation compare-and-admit must deny; load and reconciliation must resolve current trust state.
- A caller attempting to pass resolver, trust registry, fake clock, or a fabricated verified capability through Python/CLI/plugin API: no public input path may accept it.

---

## Target file map (subject to successor-contract approval)

The contract task must confirm final names/ownership before implementation. Proposed narrow targets are:

- Create `src/vip_fvs/enumeration_contracts.py`: immutable closed domain values and canonical digest helpers for attempt, scope policy, receipt, registry entry, revocation record, and C03-specific enumeration artifact envelope/ref.
- Create `src/vip_fvs/enumeration_store.py`: trusted append-only local persistence/resolution for attempts, receipts, policy decisions, revocations, and content-addressed enumeration artifacts.
- Create `src/vip_fvs/source_scope_view.py`: exact versioned scope resolution and immutable point-in-time view acquisition; no member enumeration.
- Create `src/vip_fvs/source_scope_enumerator.py`: registered source-view enumerator; explicit exhaustion/result protocol and immutable terminal attempt publication.
- Create `src/vip_fvs/scope_enumeration_policy.py`: exact-scope-definition/source-view policy issuance before member enumeration.
- Create `src/vip_fvs/enumeration_authority.py`: private resolver/verifier and ephemeral verified capability; exact use-time trust checks.
- Modify `src/vip_fvs/source_adapter.py`: only the existing C03 snapshot service boundary consumes the verified capability internally; preserve current manifest schema/body.
- Create `tests/vip_fvs/unit/test_enumeration_contracts.py`.
- Create `tests/vip_fvs/unit/test_source_scope_enumerator.py`.
- Create `tests/vip_fvs/unit/test_enumeration_authority.py`.
- Create `tests/vip_fvs/integration/test_source_scope_enumeration_authority.py`.
- Create an approved trust-registry data file only after its exact path, pin, owner, and update process are accepted in the successor contract. No registry/schema file is created by this current design task.

## Task 1: Reconcile exact contract authority and freeze the successor contract

**Files:**
- Read: accepted C03 core v1.0.2 bytes and accepted design inputs named in the preconditions.
- Create: `docs/superpowers/specs/2026-10-05-h3-c03-source-scope-enumeration-contract.md` (only after design approval).
- Update: successor C03 Frozen Core/contract registry only if separately approved for that exact change.
- Test: no product test; exact-hash and cross-reference checks only.

**Interfaces:**
- Consumes: this design, exact accepted C03/C02/B02 contracts, current authority refs, repository sync and lane protocol.
- Produces: approved closed field lists, semantics, trust boundary, exact file ownership, and frozen consumed-contract fingerprints.

- [ ] Retrieve the exact task-supplied C03 v1.0.2 bytes and verify SHA-256 equals `b31eee142da0f4609d079e969904d5d27edf47b579edb420a645386456c4aa2c`; if unavailable, record a precise authority blocker.
- [ ] Reconcile C03 accepted empty-snapshot design and exact C02/B02 accepted candidates; record exact SHAs, statuses, and contract deltas.
- [ ] Write the successor contract with the exact record fields, digest preimages, store/API behavior, failure codes, concurrency/immutability rules, and explicit exclusions from the approved design.
- [ ] Cross-check every spec attack case against a future named oracle and scan for unresolved placeholders, duplicate ownership, contradictory meanings, or unpinned authority.
- [ ] Obtain owner approval of the successor contract before any Frozen Core, registry, or implementation change.

## Task 2: Add closed contract values and canonical bindings

**Files:**
- Create: `src/vip_fvs/enumeration_contracts.py`.
- Create: `tests/vip_fvs/unit/test_enumeration_contracts.py`.

**Interfaces:**
- Consumes: approved contract from Task 1; existing canonical serializer and digest functions.
- Produces: typed immutable `CompletedEnumerationAttempt`, `ScopePolicyDecision`, `CompletedEnumerationReceipt`, producer/issuer registry entries, and revocation record values; canonical body/digest functions.

- [ ] Add contract tests first for exact fields, scope-definition/view bindings, ID/digest/timestamp types, unknown-key rejection, canonical byte equality, self-digest exclusion, and create-once identity semantics.
- [ ] Add digest-preimage oracles proving populated entry-set digest equals unchanged `MultiSourceManifest.manifest_digest` and EMPTY equals the specified exact canonical empty body digest.
- [ ] Add count rules: populated count equals exact entry count; EMPTY count is zero; `COMPLETE` is a terminal enum distinct from all failure/incomplete states.
- [ ] Implement only fields and validation frozen by Task 1; do not modify the existing manifest encoding.
- [ ] Run the focused contract tests and the existing source-adapter unit test; verify existing populated canonical bytes/digest are byte-identical.

## Task 3: Implement trusted immutable persistence and local trust registry resolution

**Files:**
- Create: `src/vip_fvs/enumeration_store.py`.
- Create: `tests/vip_fvs/unit/test_enumeration_store.py`.
- Create: `tests/vip_fvs/unit/test_enumeration_store.py`.
- Create: the exact registry file/path and digest pin named in the approved contract.

**Interfaces:**
- Consumes: Task 2 contract values; trusted application configuration and local storage root.
- Produces: composition-root-only store methods to create-once/write and independently resolve attempt, result artifact, receipt, scope decision, revocation status, and pinned registry generation.

- [ ] Write store tests for immutable create-once IDs, duplicate identical-write idempotency, changed-payload rejection, canonical durable bytes, fresh-instance resolution, artifact digest verification, trusted execution/principal binding, and writer/issuer metadata.
- [ ] Test that caller-writable artifact locations cannot create a trusted receipt or terminal attempt; trusted receipt lookup must fail for absent/untrusted writer identity.
- [ ] Test registry pin match, unaccepted producer/issuer, producer configuration mismatch, issuer-role mismatch, forged writer metadata, producer-selected issuer, registry byte drift, unknown registry version, and revoked registry entry.
- [ ] Test that receipt issuer identity is assigned by the trusted receipt authority/store principal, while producer identity is derived from the registered executing entrypoint; neither is selected from request fields or the producer's terminal record.
- [ ] Implement minimal local persistence following the approved existing repository storage pattern; do not add a network resolver or PKI.
- [ ] Run store/registry focused tests and inspect only the owning paths for secret or out-of-scope artifacts.

## Task 4: Resolve a stable source view and issue exact-view policy

**Files:**
- Create: `src/vip_fvs/source_scope_view.py`.
- Create: `src/vip_fvs/scope_enumeration_policy.py`.
- Create: `tests/vip_fvs/unit/test_source_scope_view_and_policy.py`.

**Interfaces:**
- Consumes: exact immutable scope definition/version, source adapter capable of acquiring a stable view token, policy issuer identity, trust registry and store from Task 3.
- Produces: a `source_view_ref`/digest and exact `ScopePolicyDecision` for the source-scope definition plus that view. The decision is published before enumerating members.

- [ ] Add view tests for exact scope-definition resolution, immutable source-view acquisition, source membership mutation during acquisition, unavailable snapshot token, and mismatched scope/view digest.
- [ ] Add policy tests for exact source scope, scope-definition digest, source-view ref/digest, `ENUMERATE_SOURCE_SCOPE`, accepted issuer role, and denial of revision substitution/wildcards.
- [ ] Assert no source members are enumerated before the view-bound ALLOW decision is durably resolved.
- [ ] If the source cannot provide a stable view or prove relevant membership cannot mutate during enumeration, record completeness `NOT_OBSERVED`; do not create a COMPLETE attempt or receipt (a durable diagnostic attempt, if created, must be terminal PARTIAL/FAILED).
- [ ] Run against synthetic source adapters only; real archive access remains separately gated.

## Task 5: Implement the registered enumerator and explicit terminal semantics

**Files:**
- Create: `src/vip_fvs/source_scope_enumerator.py`.
- Create: `tests/vip_fvs/unit/test_source_scope_enumerator.py`.

**Interfaces:**
- Consumes: exact scope definition and stable `source_view_ref`/digest plus effective `ScopePolicyDecision` from Task 4, registered producer/configuration and trusted store.
- Produces: canonical result artifact and exactly one immutable terminal `CompletedEnumerationAttempt` per invocation; a receipt is requested only for `COMPLETE` after durable readback.

- [ ] Add tests for complete populated output, complete zero-entry output, partial page, timeout, permission failure, iterator exception, malformed member, duplicate member, missing exhaustion signal, source mutation during a scan, unsupported stable-view source, and process interruption.
- [ ] Assert every entry, scope definition, scope decision, and result digest belongs to the one returned immutable source view; if no stable view exists, record `NOT_OBSERVED` and issue no receipt.
- [ ] Assert zero entries plus any failure is `PARTIAL`/`FAILED`, never `COMPLETE`; no exception-free implicit-completion rule is allowed.
- [ ] Assert retries create distinct attempt IDs, and a terminal record cannot be rewritten from PARTIAL/FAILED to COMPLETE.
- [ ] Implement one exact registered scope adapter path that validates all members and publishes the canonical result before the terminal COMPLETE record.
- [ ] Run enumerator tests against synthetic source adapters only; real archive access remains separately gated.

## Task 6: Implement scope policy resolution, revocation, and use-time verifier

**Files:**
- Create: `src/vip_fvs/enumeration_authority.py`.
- Create: `tests/vip_fvs/unit/test_enumeration_authority.py`.
- Create: `tests/vip_fvs/adversarial/test_source_scope_authority_fail_closed.py`.

**Interfaces:**
- Consumes: Task 2 contract values, Task 3 trusted resolver/registry, Task 4 view-bound policy, Task 5 terminal attempt/artifact, trusted clock from the composition root.
- Produces: private `verify_source_scope_enumeration(...) -> VerifiedSourceScopeEnumeration` capability.

- [ ] Add tests for exact scope/definition/view `ALLOW`, `DENY`, wrong purpose, revision-scoped substitution, wrong issuer, not-before, expiry boundary, revoked/unresolved revocation, stale registry digest, and no caller time injection.
- [ ] Add mismatch tests for receipt, attempt, artifact, producer, config, scope definition, source-view token/digest, snapshot revision, entry-set digest/count, registry record digests, and canonical bytes.
- [ ] Inject a registry/revocation generation change after evidence resolution but before snapshot-build admission and before reconciliation admission; both must deny/re-resolve rather than use stale evidence.
- [ ] Add forgery tests proving caller-created attempt/receipt/capability objects cannot substitute for resolver-loaded durable records.
- [ ] Implement the verification sequence from the approved contract and return no capability on any unresolved, stale, expired, revoked, or mismatched evidence.
- [ ] Run focused verifier and adversarial tests; check that all false/missing states deny before a C03 snapshot is returned.

## Task 7: Bind both C03 snapshot variants to the service-owned verifier

**Files:**
- Modify: `src/vip_fvs/source_adapter.py` only at the exact service boundary accepted by the C03 successor contract.
- Create: `tests/vip_fvs/unit/test_enumeration_snapshot_binding.py`.
- Create: `tests/vip_fvs/integration/test_source_scope_enumeration_authority.py`.

**Interfaces:**
- Consumes: existing `MultiSourceManifest`; durable receipt reference; composition-root-created service/verifier.
- Produces: `SCOPED_POPULATED` or `EMPTY` only after independent resolution and exact scope-definition, source-view, and entry-set binding. The successor snapshot envelope adds `scope_definition_digest`, `source_view_ref`, and `source_view_digest`; reconcile that delta with the accepted empty-snapshot design before implementation.

- [ ] Add tests proving both variants require a trusted resolver-loaded receipt and that no public builder accepts resolver, registry, clock, verifier result, or trusted boolean parameters.
- [ ] Add tests that mismatch any scope-definition or source-view field between policy, attempt, artifact, receipt, and snapshot envelope; every mismatch must fail before admitting either variant.
- [ ] Add populated tests that preserve existing manifest body/digest and reject swapped manifest bytes/digest.
- [ ] Add EMPTY tests that accept only the exact empty-set commitment and reject missing, failed, partial, or cross-scope evidence; continue to reject `MultiSourceManifest(entries=())`.
- [ ] Add load/reconciliation tests that re-resolve policy, expiry, revocation, producer/config, source view, and registry state at use rather than trusting an earlier capability.
- [ ] Assert authority-store reads are one serializable generation and service admission uses compare-and-admit immediately before the operation; changed generation fails closed.
- [ ] Run the focused snapshot/integration tests plus existing `tests/vip_fvs/unit/test_source_adapter.py`; compare golden populated bytes/digests.

## Task 8: Verify attack coverage, ownership, and handoff

**Files:**
- Read: all files in the accepted successor-contract file map and task-specific test outputs.
- Create: compact implementation receipt and Problem records only at paths named by the later authorized task.

**Interfaces:**
- Consumes: exact candidate SHA, owner-approved contract/core, verifier/store test results, and path ownership map.
- Produces: evidence-based disposition for the upstream authority contract; no automatic C03 build or Gate promotion.

- [ ] Map every row in the design's fail-closed matrix to a test name and record any untested case explicitly.
- [ ] Verify no service caller or CLI/plugin path accepts resolver/registry/verifier injection.
- [ ] Verify only approved writer paths changed and there are no overlapping child owners or stale contract fingerprints.
- [ ] Run the repository-required task verifier and secret/path checks after an authorized implementation task; preserve exact command/output and remote synchronization facts.
- [ ] Return a compact handoff with exact base/head SHAs, paths, test entrypoints/results, open Problems, and state path. Do not authorize C03 BUILD from upstream contract success alone.

## Plan self-review

- The current task creates no code, schema, Frozen Core, Atlas, or controller; those are explicitly gated future steps above.
- Producer execution/completion, issuer/policy resolution, trust storage, and C03 consumption are separate reviewable tasks with durable focused tests.
- Every required fail-closed class has an assigned future oracle in Tasks 2–6; remaining review focuses are named above.
- Exact C03 v1.0.2 bytes and accepted C02/B02 candidates are prerequisites, not assumptions.
- Approval of the design or successor contract alone does not authorize real archive enumeration, provider/cloud use, Gate promotion, or canonical-main integration.
