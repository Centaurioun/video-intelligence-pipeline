# Gate-0 Revision-18 Implementation Plan v4 — Moderator Convergence and v5 Remediation Direction

Date: 2026-09-23

## Frozen v4 subject

Reviewed subject:

`3eda880caf261569c5bb2cad385ec0b9cda481a2`

Plan:

`docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v4.md`

Plan blob:

`fc5599caeaabe32878e1b56de75207265bad3b59`

Approved Revision-18 authority remains:

- design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current evidence state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Implementation remains unauthorized.

## Reviewer integrity

All three v4 review branches were independently verified.

V4R-1:
- head `e6e4f04e57d1065b8288252890a252100e2a6a6c`
- memo blob `3972e4bd687b28761a0f0bac1a2e23bfaba96e18`
- exactly one commit ahead / zero behind the frozen subject
- exact merge base
- only authorized memo changed
- verdict BLOCKED, four material findings

V4R-2:
- head `c07772418423f58918be4a6e60b5b2297ee96a4d`
- memo blob `fc7837f9cb63dcdefe5b06a0a5bf9484645b1bf2`
- exactly one commit ahead / zero behind
- exact merge base
- only authorized memo changed
- verdict BLOCKED, five material findings

V4R-3:
- head `6d5bbbc0fa44ffd01e27a80a45422c7ac3115998`
- memo blob `51ab97ba398752dcda3237aa618a571c39e1b356`
- exactly one commit ahead / zero behind
- exact merge base
- only authorized memo changed
- verdict BLOCKED, three material findings

No reviewer mutated plan/spec/ruling/code.

## Moderator verdict

`PLAN_V4_VERDICT = NEEDS_WORK`

After reading all memos in full and checking the exact v4 plan, current repository, historical conftest behavior, and binding v3 convergence:

- unique material plan blockers = 12
- nonblocking findings = 0
- architecture-decision findings = 0

All twelve findings are technically valid and are:

`PLAN_REMEDIATION_WITHIN_APPROVED_REV18`

Revision 18 remains final and owner-approved.

## Preserved closures

V5 must not regress the following accepted closures:

- final Rev18 authority and final owner approval
- v1/v2/v3 historical-plan preservation
- V4-N01 Tier-1 ordering correction
- P2 malformed/overflow closure
- P6/N5 stale/wrong-generation negative closure
- row-21 retained-only/no-reobservation closure
- P1–P25 traceability and Tier-1 1–21 phase semantics
- task graph acyclicity / rolling-frontier safety / zero duplicate writer paths
- empty-origin deterministic build environment
- anchored S1 production direction
- exact-instance opaque-handle production direction
- VerifiedRepositoryContext production direction
- exact 32-hop precedence
- M1R one-argument parser-nonselection
- RR18-2-N01 exact 0/1/2/3
- exact native serialization
- Mach-O 8/54/43 closure
- exact five-field N4a retained primitive
- P20 exact closed two-key set
- capability/event honesty
- NOT_OBSERVED baseline
- implementation non-authorization

## Accepted v5 blockers

### V5-01 — Task-1 RED has an unbound plan-contract fixture

Source: `V4R1-F01`.

The exact Task-1 test body uses `evidence_dag_plan_contract` but does not bind it as a pytest fixture parameter.

Repair: every concrete RED/GREEN snippet must be directly executable as written. Bind the fixture parameter explicitly or create an exact local with one manifest-owned construction path. No executor invention.

### V5-02 — temp-Git S7 fixture and VerifiedRepositoryContext are not one authority lineage

Source: `V4R1-F02`.

The S7 anchor is created in `evidence_dag_tmp_git_repo`, while `evidence_dag_verified_repository_context` does not consume that repo and production `verify_repository_context` derives root from module location.

Repair without widening production authority:

- production keeps a fixed private no-argument repository-root discovery leaf, e.g. `_discover_repository_root_from_module_location() -> Path`
- `verify_repository_context` always uses that fixed leaf and exposes no raw-root selector
- test-process-only fixture monkeypatches that exact fixed private call site to the same `TmpGitRepo.root`
- the fixture then calls the real production `verify_repository_context`
- `evidence_dag_s7_anchor`, verified context, anchored S1 and build context all share the exact same temp repository and Git commit lineage
- monkeypatch is test-only, non-retained and not a production selector

### V5-03 — CensusFS protocol is outside FV8 machine truth

Source: `V4R1-F03`.

Repair: add a plan-owned protocol/interface manifest record family, such as `ExpectedProtocol`, and include `CensusFS` plus every exact method/signature. FV8 must compare protocol method names, parameter order/types, return types and protocol classification. Prose-only protocol truth is insufficient.

### V5-04 — shell sink classification remains implementation-selectable

Source: `V4R1-F04`.

Repair: freeze an exact governed command grammar and command/argv-to-sink extraction table.

The plan must define all allowed simple command families in the final shell and exact sink positions/semantics, at minimum for:
- Swift build/show-bin-path
- mkdir
- cp
- codesign sign
- codesign verify
- echo if retained

Unknown simple command, unknown option affecting output, unsupported redirection, or unclassified path-bearing argv must fail closed.

The static parser must mechanically derive every `ShellSink`; implementation code cannot decide which argv becomes a sink. Source→sink closure then runs over that complete derived sink set.

### V5-05 — FV1 outcome model does not distinguish ERROR

Source: `V4R2-F01`.

Repair: freeze exact recorder semantics.

At minimum:
- call-phase assertion/test failure => FAILED
- setup/teardown failed report => ERROR
- failed collection => collection error / ERROR
- ordinary skip => SKIPPED
- xfail => XFAILED
- xpass => XPASSED
- successful call => PASSED
- deselected => DESELECTED

FV1 must require exact executed ids and:
`passed == expected_count`;
FAILED/ERROR/SKIPPED/XFAILED/XPASSED/DESELECTED all zero for the new suite.

The recorder implementation/command itself must be plan-owned and exact, not merely “run with recorder.”

### V5-06 — historical baseline collection is pytest-hook-order dependent

Source: `V4R2-F02`.

Current historical conftest has its own `pytest_collection_modifyitems` and deselection behavior.

Repair: freeze an ordering-independent or explicitly ordered recorder.

A permissible implementation-plan closure is:
- recorder hook declared through `pytest.hookimpl(tryfirst=True)` to snapshot pre-deselection items
- exact `pytest_deselected` callback records later deselection
- exact hook-order semantics are tested against a synthetic second hook that mimics the historical conftest
- baseline JSON distinguishes pre-deselection collection from final executed/deselected outcomes

No mutation of historical conftest.

### V5-07 — FV3 effect taxonomy/scanner is not itself frozen

Source: `V4R2-F03`.

Repair: create one plan-owned effect-policy manifest and one exact test-support scanner interface/algorithm.

The plan must freeze:
- exact production roots scanned
- exact safe stdlib/module import allowlist
- exact effect-module rules
- exact local-call graph resolution rules
- exact permitted process leaves
- exact permitted bounded traversal leaf
- no network leaves
- fail-closed treatment for dynamic/unresolved local edges
- fail-closed treatment for unknown external imports

Avoid vague “equivalent APIs.”

Use closed families mechanically, e.g.:
- any `subprocess.*` call is PROCESS unless exact allowed leaf
- importing forbidden network/client modules is NETWORK
- `os.spawn*`, `os.exec*`, `os.system`, `os.popen` are PROCESS
- `asyncio.create_subprocess_*` is PROCESS
- disallow `multiprocessing` process-creation surfaces unless explicitly and narrowly classified
- traversal APIs are exactly enumerated and only the bounded CensusFS leaf is allowed
- local repository wrappers are resolved transitively

FV3 truth must come from frozen v5 policy, not scanner-author discretion.

### V5-08 — FV4 runtime honesty is receipt-only self-attestation and temporally undefined pre-receipt

Source: `V4R2-F04`.

Repair with corroborated, scoped execution-compliance verification rather than an impossible claim about all external reality.

Define an implementation-run audit mechanism explicitly NOT part of Gate evidence:
- before Task 1, controller-owned untracked command ledger under `.git/`
- every plan implementation/test/verification command executed by the authorized implementation controller is recorded with canonical argv/cwd/selected environment/start/end/exit
- plan-owned command/effect allowlist is checked against that ledger
- VCS/working-tree scan verifies no prohibited generated runtime artifacts, venv, build tree, profile-freeze output, provider/protected-media artifacts
- FV3/FV7 independently corroborate production/static surfaces
- pre-review FV4 evaluates ledger + VCS/artifact/static checks, without requiring a receipt
- post-receipt FV4 additionally requires receipt fields to agree exactly with those independent checks
- a receipt saying NO cannot override contradictory ledger/artifact/static evidence

Scope statement must be explicit: FV4 verifies compliance of the controlled implementation run and repository/worktree evidence; it does not claim metaphysical proof about unobserved out-of-band host activity.

### V5-09 — FV5 changed-path proof is subset-only and phase-ambiguous

Source: `V4R2-F05`.

Repair: freeze exact phase-specific path sets.

Derive from the final writer manifest:
- `PRE_RECEIPT_REQUIRED_CHANGED_PATHS` = every Task 1–15 writer path, exactly
- `POST_RECEIPT_REQUIRED_CHANGED_PATHS` = PRE set plus exact Task-16 receipt path

At each applicable phase require exact set equality, not subset.

If the final v5 writer manifest changes, recompute/freeze these exact sets from v5 itself. No optional missing writer path unless the plan explicitly reclassifies that path before review.

### V5-10 — stable-census descriptor executor can echo expectations

Source: `V4R3-F01`.

Repair by separating construction/execution from expectations.

Define:
- `StableCensusConstructionSpec`: case id, builder id, action/subaction ids, governing callable id, probe/trace spec id; NO expected success/failure/trace fields
- `StableCensusExpectation`: expected trace/result/failure only
- executor receives only construction spec + independent probe
- comparator outside executor compares observed result/trace with separate expectation

Add anti-echo/no-op meta-tests.

For CENSUS-19, require four independent fresh-fixture production invocations for:
- insert
- remove
- rename
- kind mutation

Each must independently fail with exact required failure and trace. A single combined mutation or synthesized token is insufficient.

### V5-11 — oracle inspection can return its expected field and some mechanisms cannot prove reachability

Source: `V4R3-F02`.

Repair by separating inspection request from expectation.

Define:
- `OracleInspectionRequest`: domain/id/paths/mechanism/forbidden pattern or property; NO expected outcome field
- `OracleInspectionExpectation`: ABSENT/IMPORT_FAILS/etc.
- inspector returns an observation record, not the expected enum
- comparator outside inspector applies expectation

Freeze exact mechanism semantics.

Properties involving production reachability/selection must use a call/import/reachability graph mechanism, not local `AST_SIGNATURE` alone.

For each mechanism family add a positive synthetic falsifier that injects the forbidden property and proves the inspector detects it. Add anti-echo meta-test.

Retain exact 30 plan-owned records.

### V5-12 — adversarial builder/action/probe still receive expectation-bearing descriptors and row mutation semantics remain underbound

Source: `V4R3-F03`.

Repair with a hard split:

- `AdversarialConstructionSpec`: row id/hash, domain, builder id, concrete action kind, concrete typed action args, governing callable id, probe id; NO expected fields
- `AdversarialExpectation`: expected kind/code/detail only
- builder receives only builder/action construction inputs needed to construct pre-mutation fixture
- action receives only closed action kind/typed args + fixture
- probe receives only probe id/governing-callable identity needed for independent observation
- governing call request contains no expectations
- comparator alone sees expectations

V5 must freeze an independently checkable mapping for all 316 rows that binds concrete mutation semantics, not `mutation.REV18-ADV-NNN` placeholders.

Preferred closure: embed a compact but explicit plan-owned 316-record mapping containing at least:
- row id
- exact normative row hash
- builder id
- concrete closed action kind
- typed action arguments
- governing callable id
- observation probe id
- expected kind/code/detail
- independent post-mutation observation/invariant sufficient to show the requested mutation actually occurred

No helper may branch on expected result to create a matching fixture.

Add meta-tests replacing builder/action/probe/executor independently with no-op/echo variants and require failure.

## Required v5 strategy

V5 is a final mechanical-closure plan, not another general redesign.

It should centralize:
- one exact helper/fixture manifest
- one complete enum/dataclass/protocol/callable manifest
- one exact shell command/sink grammar
- one exact pytest recorder contract
- one exact historical-baseline hook-order contract
- one exact effect-policy/scanner manifest
- one exact phase-specific changed-path manifest
- one controlled implementation-run audit-ledger contract
- expectation-free census/oracle/adversarial execution requests with external comparators
- one explicit 316-row concrete action mapping

Do not alter Revision-18 architecture.

## Required disposition

The v4 plan is failed and remains historical.

Create one v5 successor plan on a new branch from exact v4 review subject.

Do not mutate v1/v2/v3/v4.

After author self-verification STOP at:

`READY_FOR_INDEPENDENT_PLAN_REVIEW`

A new independent review must focus only on V5-01 through V5-12 and regression of preserved closures.

## Preserved state

```
REV18_DESIGN_STATUS                         = OWNER_APPROVED
FAILED_PLAN_V4_SUBJECT                      = 3eda880caf261569c5bb2cad385ec0b9cda481a2
FAILED_PLAN_V4_BLOB                         = fc5599caeaabe32878e1b56de75207265bad3b59
PLAN_V4_VERDICT                             = NEEDS_WORK
UNIQUE_MATERIAL_PLAN_FINDINGS               = 12
ARCHITECTURE_DECISION_REQUIRED              = NO
IMPLEMENTATION_AUTHORIZED                   = NO
IMPLEMENTATION_EXECUTED                     = NO
PYTHON_NATIVE_CLOSURE_BASELINE              = NOT_OBSERVED
GENERATION_B_ELIGIBILITY                    = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE
PROFILE_FREEZE_MEASUREMENT_AUTHORIZED       = NO
BUILD_SIGN_AUTHORIZED                       = NO
GENERATION_B_AUTHORIZED                     = NO
LIVE_STAGE_B_AUTHORIZED                     = NO
PROVIDER_MODEL_ACTIVITY_AUTHORIZED          = NO
PROTECTED_MEDIA_AUTHORIZED                  = NO
```
