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
