# ChatGPT Branch Integration and Review Protocol

## 1. Isolation

A–E use distinct branches. No concurrent writes to a shared branch.

F is fresh and starts only after A–E outputs are durable.

## 2. Durable outputs

Each lane records:
- exact canonical/main base;
- exact additional authority refs;
- files read;
- files written;
- claims by status: VERIFIED / PENDING / NOT_OBSERVED / BLOCKED / inference;
- portable test commands/results;
- environment labels;
- owner boundaries;
- rejected alternatives.

## 3. Candidate code

ChatGPT may author candidate code/tests on lane branches after the governing design/plan permits it.

Candidate code is not automatically accepted because a lane completed.

## 4. Review

Load-bearing lane outputs receive fresh Sol/High cold review.

Review findings are external candidate evidence. The original lane or later integrator verifies them before modification.

## 5. Synthesis

F reads all durable A–E artifacts and raw reviews. It must preserve contradictions and produce:
- unified remaining-work dependency graph;
- capability partition;
- accepted ChatGPT-complete nodes;
- portable-but-needs-more-work nodes;
- Codex residual nodes;
- owner decision nodes;
- integration ordering.

## 6. Integration

After owner approval of the resulting detailed plans, an integration branch may be created. Do not mechanically merge all lane branches. Integrate accepted artifacts deliberately with provenance.

## 7. Runtime closure

Codex validates Mac-local/runtime nodes only after ChatGPT-preparable work is exhausted or a dependency makes earlier local validation useful.

## 8. Failure behavior

Codex intermediate failures use the repository bounded autonomous failure-remediation loop. A single failed attempt is not a user-return boundary.

## 9. Branch/base rule

Every A–E and F work branch is created from the freshly verified canonical main, not from the planning branch.

The launch prompt supplies an immutable planning ref. The worker reads the approved spec/plan from that ref and records it in its run manifest.

## 10. Review branch topology

Use isolated review branches. Recommended first-wave topology:

- `review/chatgpt-a-c-e-v1`
- `review/chatgpt-b-d-v1`

A fresh reviewer owns each review branch exclusively. Review branches contain review evidence only; they do not mutate lane product code.

After F synthesis, use a separate fresh review branch such as:

- `review/chatgpt-f-synthesis-v1`

## 11. Portable snapshot rule

Portable tests run against an exact repository commit snapshot materialized into the ChatGPT sandbox.

The lane records:
- repository SHA;
- acquisition/materialization method;
- OS/architecture/Python/tool identities;
- commands and outputs.

Failure to materialize or execute the exact snapshot is `NOT_OBSERVED`, not PASS.

## 12. Candidate implementation rule

A lane may implement candidate code/tests only when:
- the governing behavior is already authorized by approved repository authority; or
- the change is diagnostic/test coverage for existing behavior.

A new architecture/interface/subsystem stops at design and requires owner approval before implementation planning.

## 13. Standard lane terminal contract

Each A–E lane returns only:

`LANE_STATUS=<READY_FOR_COLD_REVIEW|BLOCKED>`

`LANE_ID=<A|B|C|D|E>`

`PLANNING_REF=<sha>`

`BASE_MAIN=<sha>`

`BRANCH=<name>`

`HEAD=<sha>`

`PORTABLE_EXECUTION=<summary|NOT_OBSERVED>`

`CHATGPT_COMPLETE_NODES=<short ids>`

`CODEX_RESIDUAL_NODES=<short ids>`

`OWNER_REQUIRED_NODES=<short ids>`

`DURABLE_RUN_PATH=<path>`

`CANONICAL_MAIN_CHANGED=NO`

F has an analogous synthesis terminal contract defined in its plan.
