# Controller Packet Template

**Status:** DRAFT template for future exact plans after user approval and post-Issue-12 reconciliation.

This template is not an executable Goal by itself. It defines the minimum structure every future controller packet must contain before it can be handed to Codex.

---

# `<PACKET_ID>` — `<Title>`

## 1. Authority

```text
governing_issue:
design_spec:
implementation_plan:
base_main_sha:
controller_id:
controller_branch:
gate_or_subsystem:
authorization_state = AUTHORIZED | PLANNING_ONLY | OUTCOME_GATED | FORBIDDEN
maturity_target = M1 | M2 | M3 | M4 | M5
```

State explicitly what this packet **does not authorize**.

## 2. Objective

One sentence describing the independently auditable deliverable.

## 3. Dependencies and stop gates

```text
requires_packets:
requires_shared_contracts:
requires_evidence:
outcome_gate:
user_approval_gate:
```

If any required gate is unsatisfied, the packet stops without speculative implementation.

## 4. Ownership

### Read/dependency surface

```text
dependency_paths:
```

### Exclusive writable surface

```text
write_paths:
```

Two active candidate writers may not own the same path.

### Shared-contract ownership

```text
shared_contracts_consumed:
shared_contract_owner:
shared_contract_owner_sha:
```

## 5. Resource claims

```text
cpu_class = light | medium | heavy
heavy_test_slots = <integer>
ffmpeg_slots = <integer>
output_roots = [...]
temp_roots = [...]
ports = [...]
cache_mode = none | read_only | exclusive
toolchain_mode = immutable_shared | controller_local
```

No packet may mutate a shared exact toolchain unless environment mutation is its explicit authorized objective.

## 6. Skill routing

```text
planning_trigger:
execution_mode = PARALLEL_DOMAINS | SDD | INLINE_PLAN
```

### When architecture/design is unresolved

**REQUIRED:** `using-superpowers` → `brainstorming`.  
After user approval, **REQUIRED:** `writing-plans` before implementation.

### Approved behavior-changing implementation

**REQUIRED:**

- `using-git-worktrees`
- `test-driven-development`

Then:

- `PARALLEL_DOMAINS` → `dispatching-parallel-agents`
- `SDD` → `subagent-driven-development`
- `INLINE_PLAN` → `executing-plans`

### Conditional

- unexpected failure → `systematic-debugging`
- review gate → `requesting-code-review`
- reviewer feedback → `receiving-code-review`
- any pass/complete/fixed claim → `verification-before-completion`
- completed controller branch disposition → `finishing-a-development-branch`

Do not invoke brainstorming again merely because implementation is difficult; trigger it only if the approved design/interface is genuinely insufficient.

## 7. Task decomposition

Each child task/domain gets:

```text
task_id
objective
base_sha
role = writer | test_oracle | reviewer | planner | certifier
write_mode = CANDIDATE_WRITE | REVIEW_ONLY
write_paths
dependency_paths
resource_claims
required_inputs
produces
RED command
expected RED reason
GREEN command
regression command
review scope
report path
stop verdict
```

## 8. TDD contract

For every behavior change:

1. write the minimal failing test;
2. run exact RED command and observe intended failure;
3. implement minimal behavior;
4. run GREEN command;
5. refactor without new behavior;
6. run focused regression;
7. commit code + durable report;
8. do not claim completion until fresh verification passes.

Configuration-only/generated-code exceptions require explicit packet-level approval; they are not silently inferred.

## 9. Parallelism contract

For `PARALLEL_DOMAINS` mode:

- task domains must be independent in both path and resource ownership;
- all ready independent tasks are dispatched in the same scheduling turn where the harness permits;
- when a task completes, its handoff is dispositioned promptly and the ready frontier is recomputed;
- do not wait for an unrelated coarse wave barrier;
- do not duplicate tasks just to fill child slots.

For `SDD` mode:

- follow the upstream SDD single-implementer task loop;
- do not dispatch multiple implementation writers and call it SDD.

## 10. Stale-base check

Before accepting any candidate based on older canonical state:

```text
changed_since_base = git paths changed in base_sha..current_target
```

Intersect with:

- candidate `write_paths`;
- candidate `dependency_paths`;
- consumed shared-contract paths.

If any relevant intersection exists:

`STALE_REVALIDATION_REQUIRED`

No blind integration.

## 11. Review contract

Minimum:

- implementer self-review/report;
- fresh scoped task reviewer;
- verified disposition of findings;
- bounded remediation/re-review;
- controller milestone review;
- portfolio integration review/certification according to risk and governing plan.

Review findings are evaluated against code/spec before implementation; external review is neither blindly accepted nor ignored.

## 12. Milestone verification

Before publishing controller milestone:

```text
focused_tests:
full_packet_tests:
static_checks:
security_checks:
workspace_checks:
```

Use `verification-before-completion` and record exact command outputs/exit state in the receipt.

## 13. Milestone handoff

```text
STATUS: READY | BLOCKED | NEEDS_WORK
CONTROLLER: <controller_id>
PACKET: <packet_id>
BASE_MAIN_SHA: <sha>
CONTROLLER_BRANCH: <branch>
CANDIDATE_SHA: <immutable sha>
RECEIPT: <path>
WRITE_PATHS: <paths>
DEPENDENCY_PATHS: <paths>
RESOURCE_CLAIMS: <summary>
TESTS: <fresh evidence summary>
MATURITY_REACHED: <M1-M5>
OUTCOME_GATE: <none/description>
AUTHORIZATION_BLOCKERS: <none/description>
DETAILS_PERSISTED: YES
```

The Portfolio Integrator reviews only the exact `CANDIDATE_SHA`; later controller commits are outside that milestone.

## 14. Allowed stop verdicts

Packet must define narrow terminal states, for example:

```text
<PACKET_ID>_COMPLETE
<PACKET_ID>_NEEDS_WORK
<PACKET_ID>_OUTCOME_GATED
<PACKET_ID>_AUTHORIZATION_BLOCKED
<PACKET_ID>_RESOURCE_BLOCKED
<PACKET_ID>_STALE_REVALIDATION_REQUIRED
```

## 15. Durable record rule

Detailed reasoning, commands/results, alternatives, and findings live in Git-backed reports/ledgers. Controller/child chat handoffs remain compact pointers.

Rejected/deferred design ideas are recorded under `docs/research/` or `docs/audits/`, not silently forgotten.
