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
| B-O06 | Authorize provider/API arm if proposed | `OWNER_REQUIRED` | exact provider/model/policy/egress scope |
| B-C01 | Verify exact accepted Gate-0 receipt binding in local execution packet | `CODEX_MAC_LOCAL_REQUIRED` | provenance, not only SHA syntax |
| B-C02 | Verify exact Mac/local model/runtime identities for authorized local arm(s) | `CODEX_MAC_LOCAL_REQUIRED` | no model substitution |
| B-C03 | Materialize authorized real corpus/query package locally | `CODEX_MAC_LOCAL_REQUIRED` | exact source/split/query digests |
| B-C04 | Execute frozen local arm(s) and capture runtime/resource evidence | `CODEX_MAC_LOCAL_REQUIRED` | real inference; currently unauthorized |
| B-C05 | Execute provider arm iff separately authorized | `CODEX_MAC_LOCAL_REQUIRED` | provider activity otherwise forbidden |
| B-C06 | Run deterministic ranking/evaluation/verifier with label firewall | `CODEX_MAC_LOCAL_REQUIRED` | labels enter evaluation only |
| B-C07 | Preserve failures/coverage and emit exact real benchmark package | `CODEX_MAC_LOCAL_REQUIRED` | no auto-promotion/winner |
| B-O07 | Decide whether supported evidence merits broader study / promotion-like next step | `OWNER_REQUIRED` | human decision after measured evidence |

"Mac local required" means the residual evidence depends on the owner's exact authorized local environment. It does not make historical Codex use itself a requirement.

## Portable residual

If an exact frozen Gate-1 candidate snapshot becomes materializable in a future ChatGPT Linux sandbox, B-P02 can run there without Codex. A Linux PASS would remain Linux-portable evidence and would not replace Mac-local evidence for Mac-specific runtime claims.
