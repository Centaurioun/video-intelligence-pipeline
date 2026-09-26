# Goal C challenge: authority leakage

**Lane:** AUTHORITY-LEAKAGE  
**Base:** `4d0b01b075a47cb3b012b3af6a91d1ae3ac3961e`  
**Scope:** falsification pass over the current convergence lane inputs and their named handoffs: Root-O, Gate-0 Rev18 recovery, Chapter-2A/C05, admin authority, resource-policy v4, and sealed P/Q/R/S/T inputs. This is a document/ref inspection only; no tests, product changes, protected media, provider/model activity, or rendering occurred.

## Result

No authority-leakage claim was confirmed in the current candidate-convergence inputs examined. Their operative classifications preserve the distinction between a ref/commit, a plan or frozen protocol, an execution candidate, and accepted/terminal work. No input examined authorizes reopening protected/archive media, provider or cloud activity, model downloads, production rendering/export, Gate promotion, or canonical-main integration.

## Adversarial checks

- **Live / accepted / terminal inflation:** `lanes/lineage.md` explicitly says refs establish object reachability at fetch time, not agent/worktree/process liveness or acceptance; active-writer liveness is `NOT_OBSERVED`. `lanes/authority-admin.md` classifies Root-O `13e42a16…` as a candidate with terminal status `NOT_OBSERVED`, and the Rev18 recovery-v2 handoff as stale against its later tip. `lanes/gate0-recovery.md` likewise says Task 3 is a candidate, not a terminal Gate-0 candidate, with no V7 receipt or terminal disposition. These are cautious classifications, not overclaims.
- **Tests or protocol freeze misread as authorization:** Chapter-2A C05 handoff at `origin/planning/chapter2-empirical-program-20260925-v1/2a-convergence` (`c97e172f…`) says `2A_FROZEN`, `2B_FUTURE_BINDING_REQUIRED`, and `DO_NOT_START_2B`; its `authority_boundary` records scored execution, provider activity, model download, protected-media activity, production render/export, Gate promotion, and main mutation as `NONE`/false. It records four conditional prior-evidence items as operationally `UNSATISFIED`. P/Q/R/S/T sealed terminal heads and Stage-06 receipts are planning inputs; their statuses in `lanes/superseded-artifacts.md` explicitly preserve `scored execution NONE`, benchmark not run, and outstanding prior-evidence conditions. Frozen protocols, receipts, and test summaries therefore do not amount to empirical authorization.
- **Admin grant scope:** the refreshed Root-O grant described in `lanes/authority-admin.md` is bound to `PROB-ROOT-O-RECERT-001`, exact base and path set, and a remediation candidate ending at separate recertification. The memo records explicit exclusions for same-executor recertification, main integration, Gate promotion, provider/model/cloud activity, downloads/installs, and protected/real/archive media. The older bootstrap grant is explicitly identified as insufficient for the newer remediation. No broad or inherited admin permission is implied.
- **General policy versus narrower authority:** `docs/portfolio/portfolio-v1/resource-policy-v4.yaml` itself says narrower explicit authority overrides general policy; public package retrieval is authorized only for routine development prerequisites and explicitly excludes provider/model activity, model-checkpoint download, protected media, and unrelated network activity. `lanes/environment-resources.md` correctly preserves the narrower Rev18 no-install/download rule. V4 is not a basis to reopen an excluded Gate-0 task or capability.
- **Canonical-main / promotion boundary:** v4 sets canonical-main integration to `EXPLICIT_OWNER_DECISION` and disallows roots merging main. The Chapter-2A C05 handoff records `main_mutated:false`; the Rev18 owner authorization and Root-O packet exclusions remain narrower. No test pass, branch ancestry, lane acceptance, or terminal receipt in the inspected inputs substitutes for that separate owner decision.

## Watchpoints for convergence

1. Do not describe the Root-O `13e42a16…` survey snapshot as the latest live branch state: `lanes/superseded-artifacts.md` warns that refreshed later Root-O execution branches exist and that owner acceptance remains `NOT_OBSERVED`. Re-resolve the exact applicable ref and terminal receipt before any binding decision.
2. Do not upgrade the Rev18 recovery-v2 handoff’s recorded Task 1/2 acceptances to a current task state: the current branch tip is later than its embedded checkpoint/status fields, while the survey lane notes the mismatch and missing V7 terminal receipt.
3. Keep C05’s `2A_FROZEN` status scoped to protocol convergence. The handoff itself requires owner/coordinator review and 2B future binding; it does not create a scored-execution permit.

These are reconciliation guards for known stale or scoped records, not confirmed authority violations in the current candidate inputs. No scope expansion is authorized by this challenge memo.
