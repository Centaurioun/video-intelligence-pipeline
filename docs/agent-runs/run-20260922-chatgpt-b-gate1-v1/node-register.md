# Gate-1 Capability Node Register

## Current preparation nodes

| ID | Node | Capability class | Status |
| --- | --- | --- | --- |
| B-N01 | Fresh authority/main/controller reconstruction | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |
| B-N02 | Gate-0 prerequisite identification | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |
| B-N03 | FVS-to-prerequisite assertion cross-check | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |
| B-N04 | Benchmark readiness/fairness/leakage audit | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |
| B-N05 | Neutral metric contract | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |
| B-N06 | Evidence templates/candidate matrix | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |
| B-P01 | Exact-snapshot Linux runtime materialization | `CHATGPT_PORTABLE_EXECUTABLE` | `NOT_OBSERVED` — sandbox transport/materialization unavailable |
| B-P02 | Frozen Gate-1 candidate Linux synthetic rerun | `CHATGPT_PORTABLE_EXECUTABLE` | `NOT_OBSERVED` — runnable exact candidate snapshot unavailable |
| B-N07 | Residual/owner handoff + self-check | `CHATGPT_NATIVE` | `CHATGPT_COMPLETE` |

## Exact un-park event

Real Gate-1 execution remains parked until **both**:

1. an exact accepted terminal, validity-bearing Gate-0 result/receipt SHA becomes authoritative; and
2. the owner gives new authorization for the specifically preregistered real Gate-1 work.

The existing `865c55c30147eb5320a80b70344f6201f98332f8` Gate-0 continuation base and the real-source FVS preview milestone do not satisfy item 1.

## Residual execution nodes after un-park

| ID | Node | Capability class | Trigger / boundary |
| --- | --- | --- | --- |
| B-O01 | Approve first real research question/estimand/changed axis | `OWNER_REQUIRED` | after eligible Gate-0 evidence |
| B-O02 | Assign corpus authority and two label reviewers | `OWNER_REQUIRED` | before real prereg/execution |
| B-O03 | Authorize exact real corpus/source access | `OWNER_REQUIRED` | required for any real/protected input |
| B-O04 | Approve real preregistration and execution scope | `OWNER_REQUIRED` | exact arms/metrics/budgets/policy/dependencies frozen |
| B-O05 | Authorize model download/change if needed | `OWNER_REQUIRED` | no implicit acquisition |
| B-O06 | Authorize any provider/API arm, endpoint/model, policy and egress scope | `OWNER_REQUIRED` | provider activity remains prohibited until this exists |
| B-N08 | Verify repository-statically that the supplied Gate-0 SHA resolves to the accepted terminal validity-bearing result/receipt and correct provenance | `CHATGPT_NATIVE` | after accepted Gate-0 receipt exists; no local runtime needed |
| B-C01 | Bind the already-verified accepted Gate-0 identity into the exact owner-local execution packet and verify the local packet carries that identity unchanged | `CODEX_MAC_LOCAL_REQUIRED` | only the local packet/runtime binding is local |
| B-C02 | Verify exact Mac/local model/runtime identities for authorized local arm(s) | `CODEX_MAC_LOCAL_REQUIRED` | no model substitution |
| B-C03 | Materialize authorized real corpus/query package locally | `CODEX_MAC_LOCAL_REQUIRED` | exact source/split/query digests |
| B-C04 | Execute frozen local arm(s), seal local output identities, and capture runtime/resource evidence | `CODEX_MAC_LOCAL_REQUIRED` | real local inference; currently unauthorized |
| B-P03 | Verify schemas/contracts, artifact closure, and label-firewall constraints over an exact benchmark artifact snapshot | `CHATGPT_PORTABLE_EXECUTABLE` | after exact artifacts/snapshot are safely materializable |
| B-P04 | Deterministically replay ranking/evaluation/report/verifier logic over frozen benchmark artifacts | `CHATGPT_PORTABLE_EXECUTABLE` | after measured inputs exist; execution logic itself is not Mac-specific |
| B-N09 | Assemble the durable comparison evidence package and perform repository-static provenance/failure/coverage cross-checks | `CHATGPT_NATIVE` | consumes measured inputs without reclassifying packaging as local measurement |
| B-O07 | Decide whether supported evidence merits broader study / promotion-like next step | `OWNER_REQUIRED` | human decision after measured evidence |

"Mac local required" means the residual evidence itself depends on the owner's exact authorized local environment. It does not make historical Codex use itself a requirement.

## Provider execution boundary

The legacy mixed B-C05 classification is retired. Provider/API authorization remains B-O06 (`OWNER_REQUIRED`). If a provider arm is later authorized, its execution environment and executor are selected from the then-authorized provider-capable environment; it is **not intrinsically macOS-specific**, is **not preassigned to Codex**, and this ChatGPT lane is not authorized to call the provider.

## Legacy mixed-node mapping

- legacy B-C01 → B-N08 (repository-native accepted-receipt provenance) + B-C01 (local execution-packet binding);
- legacy B-C06 → B-P03/B-P04 for deterministic contract/evaluation/verifier work; local-origin artifact identity capture remains with B-C04;
- legacy B-C07 → B-N09 plus B-P04; locally measured facts remain inputs originating from B-C04 or a separately authorized provider executor;
- legacy B-C05 → B-O06 authorization plus later execution-environment selection, with no current provider executor authorized.

## Portable residual

If an exact frozen Gate-1 candidate snapshot becomes materializable in a future ChatGPT Linux sandbox, B-P02 can run there without Codex. Likewise B-P03/B-P04 are portable when their exact snapshots/artifacts are available. A Linux PASS remains Linux-portable evidence and does not replace Mac-local evidence for Mac-specific runtime claims.
