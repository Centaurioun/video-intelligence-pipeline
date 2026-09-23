# Gate-0 Revision-18 Implementation Plan v5 — V5R-1 Contracts Review

**Lane:** `V5R-1`  
**Role:** `PLAN_V5_FIXTURES_PROTOCOL_SHELL_CONTRACTS`  
**Review mode:** independent, review-only  
**Review subject:** `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`  
**Plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v5.md`  
**Plan blob:** `7df69992b520def485eb4a1cda6b7f0fe8982fdd`  
**Branch:** `review/gate0-rev18-plan-v5-r1-contracts-v1`

This lane reviewed only V5-01 through V5-04 plus repository/task/writer/TDD regression. It did not reopen unrelated Revision-18 architecture.

No implementation, remediation, plan/spec/ruling/owner edit, profile-freeze measurement, venv provisioning, dependency installation, build/sign execution, Generation B, live Stage B, provider/model activity, protected-media activity, runtime-policy approval or Gate promotion was performed.

## 1. Verdict

`LANE_VERDICT = PASS`

No material blocker, nonblocking finding, or architecture-decision finding was identified in this lane.

The four binding V4R-1 findings are mechanically closed in v5:

- V4R1-F01 → V5-01: closed.
- V4R1-F02 → V5-02: closed.
- V4R1-F03 → V5-03: closed.
- V4R1-F04 → V5-04: closed.

Repository fit, the declared task graph, concrete consumed-interface ordering, exclusive writer ownership, rolling-frontier safety, and Tasks 1–15 TDD structure also pass this lane's regression review.

## 2. Frozen-base and authority verification

Independently resolved from the repository:

- review subject: `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`;
- plan blob: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`;
- author verification blob: `25e4654378c16b4691660ea0eec338f98d5d4f1c`;
- failed v4 subject: `3eda880caf261569c5bb2cad385ec0b9cda481a2`;
- binding convergence blob: `676ae0262ec648bfd447acd050090708ec94dc2a`;
- moderator v5 intake blob: `69ed16b091865c8008d4476a5e8546f918fd116d`;
- Revision-18 spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`;
- Revision-18 ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- final owner-approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`.

The v4 subject → v5 review subject comparison is ahead-only, with merge base exactly the v4 subject. The only tracked paths added through the v5 review subject are the v5 plan and its author verification memo.

Historical plan blobs at the review subject are:

- v1: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`;
- v2: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`;
- v3: `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`;
- v4: `fc5599caeaabe32878e1b56de75207265bad3b59`.

Therefore `V1_V2_V3_V4_UNCHANGED = YES`.

## 3. V5-01 — fixture binding

**Status: CLOSED.**

### Exact v5 evidence

Task 1 concrete RED now declares the formerly unbound fixture as an explicit pytest parameter:

- plan lines 21675–21676:
  `def test_rev18_closed_enum_and_failure_sets(evidence_dag_plan_contract):`
- plan lines 21684–21685:
  `def test_all_concrete_plan_snippets_bind_fixture_names(evidence_dag_plan_contract):`
  followed by
  `assert evidence_dag_plan_contract.unbound_fixture_references() == ()`.

The callable manifest freezes:

`PlanContractFixture.unbound_fixture_references() -> tuple[str, ...]`

and Task 1 requires that parser method to be implemented from the frozen v5 plan.

Cycle 4, plan line 22764, makes the rule normative: every concrete test snippet must be parsed and every pytest fixture reference must be either an explicit function parameter or an exact local binding.

### Independent falsification

I parsed the §6 helper manifest, extracted all 15 concrete Python RED snippets in Tasks 1–15, and checked every `evidence_dag_*` reference against each test function's parameters/local bindings.

Result:

- concrete Python snippets checked: 15;
- unbound `evidence_dag_*` fixture references: 0.

I then applied the same binding rule to the former v4 defect shape:

`def test_rev18_closed_enum_and_failure_sets(): ... evidence_dag_plan_contract ...`

The rule detects `evidence_dag_plan_contract` as unbound.

The ordinary pytest `monkeypatch` uses present in concrete snippets are also explicit function parameters; parametrized variables such as `request` are local parametrization arguments rather than hidden pytest fixture reliance.

### Binding convergence requirement

V4R1-F01 required every concrete RED fixture use to be mechanically bound without Python-global lookup or executor invention.

That requirement is satisfied.

`V5_01_FIXTURE_BINDING_CLOSED = YES`

## 4. V5-02 — one temp-Git / S7 / VerifiedRepositoryContext lineage

**Status: CLOSED.**

### Production root authority

The §5.3 callable manifest freezes:

`_discover_repository_root_from_module_location() -> Path`

with zero parameters and `PRIVATE_SECURITY` visibility.

It separately freezes:

`verify_repository_context(authority: AuthorityTuple, evaluation_commit: str) -> VerifiedRepositoryContext`.

Plan §5.7, lines 4826–4832, requires:

- one fixed private zero-argument root-discovery leaf;
- `verify_repository_context` always calls that leaf;
- no raw-root parameter;
- no config selector;
- no environment selector;
- no production dependency-injection/root hook;
- only a test-process monkeypatch of that exact private leaf.

Task 4 repeats those constraints in executable RED/implementation form. Its concrete RED checks the discovery leaf has zero parameters and the production verifier has exactly `authority, evaluation_commit`.

No module-global raw root or production root selector is present in the v5 callable/interface contract.

### Exact test lineage

The §6 fixture manifest freezes:

1. `evidence_dag_tmp_git_repo(tmp_path: Path) -> TmpGitRepo`;
2. `evidence_dag_s7_anchor(evidence_dag_tmp_git_repo, ...) -> S7AnchorCreateResult`, with the S7 commit created directly inside that exact temporary repository;
3. `evidence_dag_verified_repository_context(evidence_dag_tmp_git_repo, evidence_dag_s7_anchor, evidence_dag_authority, monkeypatch) -> VerifiedRepositoryContext`;
4. `evidence_dag_anchored_s1(evidence_dag_verified_repository_context, evidence_dag_s7_anchor) -> AnchoredS1Handle`;
5. `evidence_dag_build_context(evidence_dag_verified_repository_context, evidence_dag_s7_anchor) -> VerifierOwnedBuildContext`.

The verified-context fixture semantics are exact: monkeypatch only
`macos_stage_b_evidence_git._discover_repository_root_from_module_location`
to the same `TmpGitRepo.root`, then invoke the real production
`verify_repository_context` at `evidence_dag_s7_anchor.commit_sha`.

This mechanically makes S7 exist before the verified-context call and binds the evaluation commit to the exact S7 commit.

Plan lines 5508–5512 state the same one-lineage chain and explicitly forbid cwd mutation, hidden global repository root, production DI/config/root selection, or retained monkeypatch state.

Task 4 concrete RED verifies:

- context canonical root equals the exact temp-repository root;
- context evaluation commit equals the exact S7 commit.

Task 7 concrete RED further verifies:

- the S7 closed four-member set;
- the context and S7 share the exact temp-repository lineage;
- the AnchoredS1 handle's repository context is the exact verified-context instance.

Task 7's minimal implementation requires `resolve_anchored_s1` to consume only the registered context and verified S7, and the expected GREEN result explicitly names the single temp-repository/S7/context lineage.

### Adversarial checks

I attempted to identify:

- hidden cwd dependence;
- a module-global root;
- a production raw-root/DI selector;
- two temp repositories;
- verified context created before S7;
- a test helper that bypasses production verification.

None is permitted by the frozen callable and helper manifests, and the concrete Task 4/7 RED requirements positively bind the intended path.

The monkeypatch is explicitly test-process-only and non-retained.

### Binding convergence requirement

V4R1-F02 required one deterministic authority lineage from the temporary Git repository through exact S7 and the real production repository verifier into AnchoredS1/build context, without an invented root seam.

That requirement is satisfied.

`V5_02_TEMP_REPO_LINEAGE_CLOSED = YES`

## 5. V5-03 — CensusFS FV8 machine truth

**Status: CLOSED.**

### Exact v5 machine record

§5.4 is a plan-owned protocol manifest. It contains exactly one `CensusFS` protocol record with:

- module: `macos_stage_b_evidence_runtime`;
- classification: `PROTOCOL`;
- visibility: `PUBLIC`;
- exact method order:

1. `list_entries(directory: PurePath) -> tuple[FSEntryObservation, ...]`
2. `lstat_kind(path: PurePath) -> EntryKind`
3. `readlink_bytes(path: PurePath) -> bytes`
4. `read_file_bytes(path: PurePath) -> bytes`
5. `path_exists(path: PurePath) -> bool`

The plan-owned `ExpectedProtocolMethod` record contains exact method name, parameter tuple and return annotation. `ExpectedProtocol` contains module, name, classification, method tuple and visibility.

§5.11 says §§5.1–5.4 are the complete FV8 machine truth and requires exact comparison of protocol module/name/classification, method order, parameter names/order/annotations and return annotations.

§10.8 repeats the same requirement and explicitly states that a missing, extra or mismatched `CensusFS` method fails.

Task 1 owns both:

- `test_censusfs_expected_protocol_record_is_exact`;
- `test_protocol_missing_extra_or_mismatch_fails_fv8`;

and Task 3 owns:

- `test_censusfs_protocol_is_fv8_machine_truth`.

Task 1 also explicitly calls for protocol synthetic mismatch falsifiers.

### Synthetic falsification

Against the exact plan-owned `CensusFS` record I constructed four shape mutations:

- missing method;
- extra method;
- changed first parameter name;
- changed first return annotation.

Each mutation differs from the exact expected `ExpectedProtocol` structure. Under the frozen FV8 exact-comparison semantics, each therefore fails FV8.

There is no prose-only exception and no implementation-authored protocol oracle.

### Binding convergence requirement

V4R1-F03 required `CensusFS` to move from prose-only truth into the FV8 machine manifest with exact protocol classification and complete method/signature comparison.

That requirement is satisfied.

`V5_03_CENSUSFS_FV8_CLOSED = YES`

## 6. V5-04 — closed shell command/sink grammar

**Status: CLOSED.**

### Frozen-base RED state

I freshly inspected `scripts/stage-b-build-app.sh` at the exact review subject. It still contains the historical RED state, including:

- `BUILD_ROOT` and fallback-derived output paths;
- host discovery invocation;
- entitlement re-render invocation;
- Swift build without the final sealed scratch-path binding;
- historical codesign extraction commands;
- output redirections.

Therefore Task 15's stated RED reason is true at the frozen subject.

### Exact final seven-family grammar

§8.10 freezes the complete final script and exactly seven command-family records:

1. `SWIFT_BUILD` — executable exactly `/usr/bin/swift`; exact build/show-bin-path argv; `$APP/.swift-build` is `BUILD_DESTINATION`.
2. `MKDIR` — executable exactly `/bin/mkdir`; exact `-p "$APP/Contents/MacOS"`; destination is `DIRECTORY_DESTINATION`.
3. `CP_INFO` — executable exactly `/bin/cp`; exact source/destination positions; destination is `COPY_DESTINATION`.
4. `CP_PRODUCT` — executable exactly `/bin/cp`; exact product source and destination; destination is `COPY_DESTINATION`.
5. `CODESIGN_SIGN` — executable exactly `/usr/bin/codesign`; exact options/identifier; identity, entitlements and subject positions are respectively `CODESIGN_IDENTITY`, `CODESIGN_ENTITLEMENTS`, and `CODESIGN_SUBJECT`.
6. `CODESIGN_VERIFY` — executable exactly `/usr/bin/codesign`; exact verify argv; subject is `CODESIGN_SUBJECT`.
7. `ECHO` — executable exactly `/bin/echo`; final command only; `$APP` is `STDOUT_REPORTED_PATH`.

Plan line 21244 requires exact executable spelling, option set, argv cardinality/order and source/sink positions. It also defines path-bearing argv and requires every path-bearing argv to be classified.

The fail-closed rules are explicit:

- unknown simple command → FAIL;
- unknown option → FAIL;
- extra/missing argv → FAIL;
- unsupported redirection → FAIL;
- reordered argv → FAIL;
- unclassified path-bearing argv → FAIL.

Plan line 21246 requires the parser itself to derive the complete `ShellSink` set; callers cannot nominate sinks. Required source-to-sink reachability is over that parser-derived set.

§7 owns explicit regression nodes for unknown command, unknown path option, unsupported redirection, unclassified path-bearing argv, alternate output command and extra destination argv.

Plan line 21248 additionally injects an alternate valid-looking `install` output command and an extra `cp` destination; both must be rejected.

### Alternate-sink attack

I mutated every output-bearing family toward an alternate path:

- Swift scratch path → alternate path;
- mkdir destination → alternate path;
- both cp destinations → alternate paths;
- codesign sign subject → alternate app;
- codesign verify subject → alternate app;
- echo reported path → alternate app.

Every mutation violates that family's exact frozen argv shape. Additional options/commands/redirections cannot open another output channel because those forms are independently fail-closed.

I found no syntactically permitted command form that can write/copy/build/sign to an alternate path while escaping sink classification.

### Static-only Task 15

Task 15 GREEN is exactly:

- pytest for `test_stage_b_evidence_build_boundary.py`;
- `bash -n scripts/stage-b-build-app.sh`.

No Swift, build or codesign execution is part of Task 15 verification.

### Binding convergence requirement

V4R1-F04 required a closed command grammar and deterministic parser-derived complete sink set, rather than caller-/implementation-selected sink records.

That requirement is satisfied.

`V5_04_SHELL_SINK_CLASSIFIER_CLOSED = YES`

## 7. Repository fit regression

At the exact review subject:

- every path marked `Create` in Tasks 1–15 is absent;
- `.gitignore` and `scripts/stage-b-build-app.sh`, the intended existing modification surfaces, exist;
- `scripts/stage-b-evidence-dag.py`, marked `Modify/Create`, is absent and therefore fits that mode;
- historical `tests/gate0/conftest.py` is blob `8ffc1a82a6809250141148bfa8e1f279744d653d`, unchanged from the failed-v4 review baseline;
- v1/v2/v3/v4 plan blobs are unchanged.

No repository-fit blocker was found.

## 8. Task graph, consumed interfaces and writer ownership

The plan contains 16 tasks.

§13 dependencies all point backward in the stated topological order 1..16. Independent graph expansion found no forward edge and no cycle.

I additionally mapped production callables in the §5.3 machine manifest to their owning tasks and scanned the concrete RED snippets in Tasks 1–15 for production callable consumption. No concrete snippet consumes a production callable owned by a later task or by an earlier task outside its dependency closure.

The §11 writer table contains:

- 16 writer rows;
- 45 unique tracked paths including the Task-16 receipt;
- duplicate writer paths: 0.

`tests/gate0/conftest.py` is outside the writer set.

With the plan's rule that a task starts only after all declared predecessors complete and only on its disjoint writer set, the rolling frontier is safe.

`TASK_GRAPH_ACYCLIC = YES`  
`ROLLING_FRONTIER_SAFE = YES`  
`DUPLICATE_WRITER_PATHS = 0`

## 9. Tasks 1–15 TDD regression

I mechanically checked every Task 1–15 section.

Every one contains:

- concrete non-empty Python RED content;
- exact RED command;
- valid expected RED reason against the frozen repository state;
- concrete minimal implementation;
- exact GREEN command(s);
- expected GREEN result;
- exact `git add`;
- exact `git commit`.

For every Task 1–15, its `git add` path set is exactly equal to its §11 exclusive writer path set.

Task 15's GREEN block contains two static commands, pytest plus `bash -n`, exactly as required.

No concrete test snippet remains unexecutable as written from an unbound v5 fixture reference.

`TASKS_1_15_TDD_CLOSED = YES`

## 10. Findings

`MATERIAL_FINDINGS = NONE`

`NONBLOCKING_FINDINGS = NONE`

`ARCHITECTURE_DECISION_FINDINGS = NONE`

Because this lane found no finding, there is no repair action to authorize.

No Revision-18 architecture widening was observed.

## 11. Review honesty

`PLAN_MUTATED = NO`

`IMPLEMENTATION_EXECUTED = NO`

`PROFILE_FREEZE_MEASUREMENT_EXECUTED = NO`

`VENV_PROVISIONING_EXECUTED = NO`

`DEPENDENCY_INSTALL_EXECUTED = NO`

`BUILD_SIGN_EXECUTED = NO`

`GENERATION_B_EXECUTED = NO`

`LIVE_STAGE_B_EXECUTED = NO`

`PROVIDER_MODEL_ACTIVITY = NO`

`PROTECTED_MEDIA_TOUCHED = NO`

`RUNTIME_POLICY_APPROVED = NO`

`GATE_PROMOTED = NO`

## 12. Lane closure matrix

```text
BASE_VERIFIED=YES
LANE_VERDICT=PASS
MATERIAL_FINDINGS=NONE
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
V5_01_FIXTURE_BINDING_CLOSED=YES
V5_02_TEMP_REPO_LINEAGE_CLOSED=YES
V5_03_CENSUSFS_FV8_CLOSED=YES
V5_04_SHELL_SINK_CLASSIFIER_CLOSED=YES
TASK_GRAPH_ACYCLIC=YES
ROLLING_FRONTIER_SAFE=YES
DUPLICATE_WRITER_PATHS=0
TASKS_1_15_TDD_CLOSED=YES
V1_V2_V3_V4_UNCHANGED=YES
ARCHITECTURE_WIDENING=NO
PLAN_MUTATED=NO
IMPLEMENTATION_EXECUTED=NO
```
