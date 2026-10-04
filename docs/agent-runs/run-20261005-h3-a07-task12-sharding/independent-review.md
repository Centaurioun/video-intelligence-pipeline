# Independent Review — H3-A07 Task12 Shard Plan

**Review mode:** second-pass adversarial check of the proposed plan against the user task and frozen core; planning review only, not a separate agent certification or an execution result.

## Check performed

Reviewed the design against the five requested shards, frozen H3-A07 core `h3-a07-core-v1.0.0` / SHA-256 `999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7`, the repository's Task12 H4 decomposition guidance, exact focused test commands, candidate invalidation rule, durable receipt expectations, and current no-review-loop execution policy.

## Findings and dispositions

1. **A–D concurrency and single-candidate binding — covered.** Dispatch is gated on Task11 green and a captured immutable candidate identity. Every receipt names the same generation, commit, tree, product/test manifest digest, and contract fingerprints. The candidate is read-only while the four shards run.
2. **Broad regression multiplicity — covered.** D is explicitly the broad `tests/gate0/unit` run, with one accepted invocation per candidate generation. The aggregation predicate requires exactly one D receipt and rejects shard A/B results or historical counts as a substitute.
3. **Mutation and post-evidence documentation commits — covered, with explicit boundary.** Any product/test change invalidates all A–D evidence and requires a new candidate. Later evidence-only commits may contain the receipt/handoff only if the product/test path manifest remains byte-identical; both the candidate commit and later evidence commit are retained as separate identities.
4. **Shard ownership and logs — covered.** Verification shards have no product/test write permission and unique receipt/log paths. Receipt replacement preserves prior bytes and creates a new attempt reference.
5. **Failure classification — covered.** Assertion failures, static/scope failures, infrastructure/collection errors, contract deltas, and evidence-binding failures have different routes. Environment failures are not behavioral RED; the frozen core's no-install/no-download limit remains in force.
6. **Review process — covered.** The plan excludes a reviewer after each shard and retains only the frozen core's asynchronous feature-level VERIFY review after `BUILD_GREEN`.
7. **Potential implementation ambiguity — resolved in contract.** Task12's frozen-core receipt contract is preserved; the aggregate receipt adds tree and manifest binding fields without changing product interfaces. Changed-path and static command details are taken from the exact launch overlay/frozen core at execution, not invented here.

## Review disposition

`READY_FOR_TASK12_EXECUTION_PLANNING`. This is not a `BUILD_GREEN`, test pass, candidate freeze, feature review, or Gate promotion. At actual launch, the controller must bind exact candidate, environment, commands, and current contract fingerprints; a stale contract or changed product/test tree invalidates this plan's applicable evidence assumptions.
