# Controller Task Packet Contract

**Status:** planning-only template for future Codex controller tasks.  
**Branch:** `planning/superpowers-orchestration-v2`  
**Related:**
- `docs/plans/2026-09-12-superpowers-skill-routing-matrix.md`
- `docs/plans/2026-09-12-multi-controller-execution-topology.md`
- `docs/plans/2026-09-12-gate-controller-task-catalog.md`

A task packet is the smallest durable unit that can be independently authorized, implemented, tested, reviewed, accepted/rejected, and integrated without requiring the worker to reconstruct the entire project history.

It is **not** a percentage slice of the project and is **not** merely a prompt.

---

## 1. Required packet metadata

Every executable packet must start with a closed metadata block containing:

```yaml
packet_id: Gx-NN
title: <short title>
gate: 0|1|2|3|portfolio|shared
controller_id: <assigned controller>
status: DRAFT|READY|ACTIVE|BLOCKED|COMPLETE|NEEDS_WORK
maturity_from: M0_NOT_STARTED|M1_CONTRACTED|M2_SCAFFOLDED|M3_SYNTHETIC_READY|M4_OUTCOME_GATED_READY|M5_GATE_EVIDENCE_COMPLETE
maturity_target: <same enum>
design_state: APPROVED|NEEDS_BRAINSTORMING
plan_state: READY|NEEDS_WRITING_PLAN
authorization_state: AUTHORIZED|PLANNING_ONLY|OUTCOME_GATED|FORBIDDEN
outcome_gate: <none or exact condition>
critical_path_class: CRITICAL_UNLOCKER|BLOCKER|INDEPENDENT|SUPPORT|FUTURE_PREP
resource_class: READ_ONLY_COGNITIVE|LIGHT_LOCAL|HEAVY_TEST|FFMPEG_MEDIA_SYNTHETIC|GIT_INTEGRATION|NETWORK_SCOPED
```

No free-form synonym is accepted for these fields once execution begins.

---

## 2. Authority section

Every packet names exact authority in precedence order:

```text
USER_AUTHORIZATION
ARCHITECTURE_DECISIONS
SPEC / ERRATUM
DESIGN_DOC
IMPLEMENTATION_PLAN
TASK_PACKET
```

The packet cannot widen higher-level authority.

Required fields:

```yaml
authority:
  user_authorization: <path/issue/comment>
  architecture: [<paths>]
  spec: [<paths>]
  design: <path or NONE>
  plan: <path or NONE>
```

If any required authority is missing, packet status is `BLOCKED` or `PLANNING_ONLY` rather than guessed.

---

## 3. Objective and non-objectives

Every packet includes:

### Objective

One sentence describing the independently testable deliverable.

### Non-objectives

A short closed list of adjacent work explicitly excluded from the packet.

The non-objective list is mandatory because high-concurrency agents otherwise expand scope while trying to be helpful.

---

## 4. Dependency graph

Packets must distinguish:

```yaml
hard_dependencies:
  - packet_id
soft_dependencies:
  - packet_id
shared_contract_dependencies:
  - contract_id@epoch_or_sha
```

Definitions:

- **hard dependency:** packet cannot start implementation before dependency reaches its required state;
- **soft dependency:** useful context, but implementation can proceed against a frozen interface;
- **shared contract dependency:** exact contract owner/epoch/SHA must be known and read-only to the consumer.

A packet is ready only when all hard dependencies and shared-contract bindings are satisfied.

---

## 5. File and semantic ownership

Every candidate-writing packet declares:

```yaml
write_paths:
  - exact/path/or/glob-with-repository-approved-semantics
dependency_paths:
  - exact/path/or/frozen-interface-surface
shared_readonly_paths:
  - exact/path
```

Rules:

- two active candidate writers cannot own overlapping `write_paths`;
- a consumer cannot edit a `shared_readonly_path`;
- missing dependency declarations fail safe as stale/ambiguous during integration;
- write ownership applies to generated fixtures and docs, not just production code.

For review-only/planning packets, `write_paths` should normally be limited to unique memo/design paths.

---

## 6. Non-file resource ownership

File isolation does not prevent local execution conflicts. Every packet declares mutable resources:

```yaml
resource_leases:
  temp_root: <unique or NONE>
  output_root: <unique or NONE>
  cache_root: <unique/read-only/shared-lease/NONE>
  local_ports: [<numbers or NONE>]
  heavy_exec_slots: <integer>
  ffmpeg_slots: <integer>
  network_scope: NONE|BOOTSTRAP_EXPLICIT|NAMED_PROVIDER_EXPLICIT
```

Portfolio/controller schedulers must respect both path ownership and resource leases.

---

## 7. Superpowers routing block

Every packet declares methods by lifecycle rather than pasting all skills into every prompt.

Example:

```yaml
skills:
  entry:
    - superpowers:using-superpowers
  design:
    when: design_state == NEEDS_BRAINSTORMING
    use: superpowers:brainstorming
  planning:
    when: plan_state == NEEDS_WRITING_PLAN
    use: superpowers:writing-plans
  workspace:
    when: behavior-changing execution begins
    use: superpowers:using-git-worktrees
  scheduler:
    when: 2+ independent ready subpackets
    use: superpowers:dispatching-parallel-agents
    fallback: superpowers:subagent-driven-development
  behavior_change:
    use: superpowers:test-driven-development
  failure:
    use: superpowers:systematic-debugging
  review_request:
    use: superpowers:requesting-code-review
  review_reception:
    use: superpowers:receiving-code-review
  completion:
    use: superpowers:verification-before-completion
```

A packet may explicitly mark a skill `NOT_APPLICABLE`, but may not silently omit a mandatory triggered skill.

---

## 8. Test-driven implementation contract

For each behavior-changing deliverable, the packet must contain exact executable commands.

```text
RED_COMMAND:
EXPECTED_RED_EXIT:
EXPECTED_RED_REASON:
GREEN_COMMAND:
REGRESSION_COMMAND:
FULL_RELEVANT_SUITE:
```

No placeholders such as “write appropriate tests” or “run relevant checks.”

The durable lane memo records actual observed command output summary and exit state.

If the packet contains several independent behaviors, either:

- list multiple RED/GREEN cycles explicitly; or
- split the packet.

---

## 9. Debugging contract

Unexpected failures do not immediately become fix tasks.

Packet/controller must first persist a debugging record with:

```text
REPRODUCTION
ERROR/STACK/EXIT
RECENT_RELEVANT_CHANGE
BOUNDARY_EVIDENCE
ROOT_CAUSE_HYPOTHESIS
MINIMAL_HYPOTHESIS_TEST
CONFIRMED_ROOT_CAUSE
```

Only after root cause confirmation does the packet return to TDD for the fix.

Three failed fix hypotheses trigger architecture/design review rather than a fourth speculative patch.

---

## 10. Review contract

Each packet names independent review scopes before implementation begins.

Example:

```yaml
review_scopes:
  - SPEC_COMPLIANCE
  - CODE_QUALITY
  - DETERMINISM
  - SECURITY_POLICY
```

Reviewers receive:

- exact packet path;
- immutable base SHA;
- immutable candidate SHA;
- diff/review package;
- exact review scope.

They do not receive accumulated session history unless explicitly necessary.

Review findings are evaluated under `receiving-code-review`; external reviewer suggestions are not automatically authoritative.

---

## 11. Completion evidence

Every packet defines exact completion evidence before execution.

Required shape:

```yaml
completion_evidence:
  tests:
    - <command>
  static_checks:
    - <command>
  verifier_checks:
    - <command>
  artifact_assertions:
    - <exact assertion>
  forbidden_side_effect_checks:
    - <check>
```

Completion states are:

```text
OBSERVED_PASS
OBSERVED_FAIL
NOT_OBSERVED
BLOCKED_AUTHORIZATION
BLOCKED_OUTCOME_GATE
```

`verification-before-completion` governs every positive claim.

---

## 12. Durable evidence paths

Each packet predeclares where evidence lives.

```yaml
evidence:
  controller_ledger: docs/portfolio-runs/<portfolio_run>/controllers/<controller>/ledger.md
  lane_memo_root: docs/portfolio-runs/<portfolio_run>/controllers/<controller>/lanes/
  packet_receipt: docs/portfolio-runs/<portfolio_run>/controllers/<controller>/packets/<packet_id>-receipt.md
```

Raw long logs should remain local/attached where appropriate; the durable receipt stores commands, results, hashes, decisions, and pointers without transcript dumping.

---

## 13. Stop conditions and verdicts

A packet defines explicit stop conditions before work begins.

Common stop reasons:

```text
BLOCKED_AUTHORIZATION
BLOCKED_OUTCOME_GATE
BLOCKED_SHARED_CONTRACT
BLOCKED_ENVIRONMENT
BLOCKED_SECURITY
BLOCKED_DESTRUCTIVE_ACTION
BLOCKED_PLAN_AMBIGUITY
BOUNDED_REMEDIATION_EXHAUSTED
```

Packet terminal verdict is exactly one of:

```text
PACKET_COMPLETE
PACKET_NEEDS_WORK
PACKET_BLOCKED_<reason>
```

No controller should report a fake “partial success” without naming what remains and why.

---

## 14. Candidate handoff contract

Every completed candidate packet hands off an immutable Git commit, not a moving branch.

```text
STATUS: COMPLETE | NEEDS_WORK | BLOCKED
PACKET: <packet_id>
CONTROLLER: <controller_id>
BASE_SHA: <sha>
CANDIDATE_SHA: <sha>
BRANCH: <branch>
RECEIPT: <path>
WRITE_PATHS: <list>
DEPENDENCY_PATHS: <list>
SHARED_CONTRACT_BINDINGS: <list>
RESOURCE_LEASES: <summary>
TESTS: <summary>
REVIEWS: <summary>
MATURITY_REACHED: <M-state>
BLOCKERS: <none or list>
DETAILS_PERSISTED: YES
```

The Portfolio Integrator verifies the exact `CANDIDATE_SHA`. Newer controller-branch commits are unrelated until separately handed off.

---

## 15. Rollback/reversibility block

Every packet states:

```yaml
reversibility:
  source_mutation: NEVER|EXPLICITLY_AUTHORIZED
  external_side_effects: NONE|EXPLICITLY_LISTED
  rollback_unit: <candidate commit / generated artifact / configuration>
  irreversible_actions: <none or exact action requiring user gate>
```

If an irreversible/destructive action appears unexpectedly, stop for explicit user approval.

---

## 16. Packet self-review before READY

Before a task packet can become `READY`, its author verifies:

1. no `TODO`, `TBD`, or vague “appropriate/relevant” placeholders;
2. every interface/field/path referenced later is defined earlier or by authority;
3. every behavior change has an exact RED/GREEN path;
4. every hard dependency is explicit;
5. every shared contract has an owner/binding;
6. write paths are exclusive and reviewable;
7. resource leases prevent non-Git collisions;
8. skills match trigger conditions rather than being listed decoratively;
9. success and stop verdicts are closed;
10. the packet does not exceed its authorization.

If the packet fails this self-review, it remains `DRAFT`.

---

## 17. Packet sizing rule

Split a packet when any of these are true:

- two parts could be independently accepted/rejected by a reviewer;
- they have different authorization or outcome gates;
- they require different shared-contract owners;
- they require overlapping writer ownership that would benefit from serialization;
- one part can be executed while the other is blocked;
- the task brief becomes too large for a fresh worker to hold as one coherent problem.

Do **not** split solely to increase agent count.

---

## 18. Controller Goal semantics

A controller Goal points to a set of READY packets and says:

> Advance every authorized dependency-safe packet assigned to this controller to its declared maturity target. Use the packet's Superpowers routing block and the repository rolling-frontier protocol. Do not widen scope, bypass evidence/authorization gates, or infer missing outcomes. Persist every packet and lane result. Stop only when all assigned packets are complete or genuinely blocked.

The controller Goal is therefore a scheduler instruction; the packet files remain the substantive requirements authority.
