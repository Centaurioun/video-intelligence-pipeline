# Shared Contract Epoch Protocol for Multi-Controller Execution

**Status:** planning-only process design.  
**Branch:** `planning/superpowers-orchestration-v2`

Purpose: prevent multiple controller branches from independently changing the same semantic contract and producing merge-clean but behaviorally incompatible candidates.

Git path isolation alone is insufficient. This protocol adds semantic ownership and contract epochs.

---

## 1. Shared contract definition

A **shared contract** is any artifact whose semantics are consumed by more than one controller/gate and whose change can invalidate downstream code without necessarily touching the same files.

Likely examples in this project include:

- occurrence/revision/artifact identity rules;
- assertion/evidence envelopes;
- typed intervals and time domains;
- policy decision/authorization records;
- provider-neutral capability descriptors;
- common status namespaces;
- shared task/receipt schemas;
- common test utilities that define normative fixture semantics.

Not every shared helper is a contract. The test is: **can changing this alter what another controller's accepted output means?**

---

## 2. Contract registry

Before multi-controller implementation begins, the Portfolio Integrator owns a registry under:

`docs/portfolio-runs/<portfolio_run_id>/shared-contract-registry.md`

Each entry contains:

```text
contract_id
canonical_paths
owner_controller
epoch
owner_base_sha
frozen_contract_sha
consumers
status = FROZEN | CHANGE_REQUESTED | UPDATING | SUPERSEDED
```

Only the Portfolio Integrator edits the registry.

---

## 3. One-owner rule

For one portfolio epoch, every shared contract has exactly one writer/controller owner.

Consumer controllers:

- may read the frozen contract;
- record the exact `contract_id@epoch` and `frozen_contract_sha` in task packets;
- treat contract paths as read-only;
- may propose a change but cannot edit the contract directly.

If two controllers both require contract redesign, parallel implementation of dependent behavior pauses until ownership/change is resolved.

---

## 4. Contract change request

A consumer needing a shared contract change writes a controller-owned request:

```text
REQUEST_ID
REQUESTING_CONTROLLER
CONTRACT_ID
CURRENT_EPOCH
PROBLEM
MINIMUM_REQUIRED_CHANGE
AFFECTED_PACKET_IDS
EXPECTED_CONSUMERS
TEST/COMPATIBILITY_IMPACT
```

Request path:

`docs/portfolio-runs/<portfolio_run_id>/controllers/<controller_id>/contract-requests/<request_id>.md`

The request does not authorize the consumer to patch the contract.

---

## 5. Owner change process

The contract owner:

1. reads all open change requests for the contract;
2. if the change is architectural/new semantics, routes through `superpowers:brainstorming` and the appropriate approval gate;
3. if design is already approved and change is implementation-level, uses the relevant implementation plan/TDD flow;
4. publishes one immutable candidate SHA;
5. runs contract-specific tests/review;
6. hands off to Portfolio Integrator.

Portfolio Integrator either rejects it or accepts it as the next epoch.

Accepted update:

```text
contract_id: X
epoch: N → N+1
old_sha: ...
new_sha: ...
compatibility: BACKWARD_COMPATIBLE | BREAKING
```

---

## 6. Consumer invalidation rule

When a contract epoch advances, every active consumer is checked.

If consumer packet binds the old epoch:

### Backward-compatible change

Consumer may continue only after its declared compatibility/relevant tests are rerun against the new epoch.

State:

`STALE_REVALIDATION_REQUIRED`

### Breaking change

Consumer cannot be integrated from its old candidate without rebase/adaptation/retest.

State:

`STALE_REIMPLEMENTATION_REQUIRED`

No “the branch still merges” shortcut is allowed.

---

## 7. Dependency-path intersection is necessary but not sufficient

Controller stale checks still compare changed paths with `dependency_paths` and `write_paths`.

Shared-contract epoch checks add a semantic layer:

```text
path intersection clean
AND
all shared_contract_bindings current
```

Both must be true before normal integration verification.

This protects cases where a contract changes through a generated schema, registry, semantic version, or owner path not listed directly in a consumer's narrow file dependencies.

---

## 8. Contract freeze timing

Do not freeze every possible future interface before work starts.

Freeze only contracts required by currently authorized concurrent packets.

YAGNI rule:

- if only one controller consumes a concept, it remains controller-local;
- promote to shared-contract registry only when at least two active/near-term controllers depend on its semantics.

This prevents the registry from becoming architecture bureaucracy.

---

## 9. Contract owner selection

Choose owner by semantic authority, not by which controller asks first.

Default examples:

- identity/evidence/time contracts → `shared-contracts` controller or the gate that currently owns the authoritative spec;
- Gate-specific result schema → that Gate controller unless another Gate consumes it normatively;
- portfolio/task receipt schema → Portfolio Integrator.

If ownership is ambiguous, resolve before concurrent consumers start.

---

## 10. Certification rule

Before accepting a breaking shared-contract epoch:

- contract owner tests pass;
- all currently affected consumers are identified;
- at least one compatibility/revalidation plan exists per consumer;
- no consumer candidate is silently accepted against superseded semantics;
- Portfolio Integrator records epoch transition in integration ledger.

Final whole-project certification inspects the registry for:

- multiple owners in one epoch;
- consumer binding to superseded epoch;
- missing frozen SHA;
- change request integrated without owner/integrator disposition.

---

## 11. Relationship to Superpowers

- `brainstorming`: required when a contract change alters architecture/interface semantics.
- `writing-plans`: required after approved contract redesign before multi-step implementation.
- `dispatching-parallel-agents`: may analyze independent consumer impacts in parallel.
- `test-driven-development`: required for behavior-changing contract implementation.
- `requesting-code-review`: required for owner candidate review.
- `receiving-code-review`: governs change feedback.
- `verification-before-completion`: required before declaring a contract epoch accepted.

The contract registry itself remains a repository process artifact, not a custom skill.

---

## 12. Terminal states

Contract update attempt ends in one of:

```text
CONTRACT_EPOCH_ACCEPTED
CONTRACT_CHANGE_REJECTED
CONTRACT_CHANGE_NEEDS_WORK
CONTRACT_CHANGE_BLOCKED_<reason>
```

Consumers remain on the last accepted epoch until a new epoch is explicitly accepted by the Portfolio Integrator.
