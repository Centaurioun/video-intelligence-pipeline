# V4R-3 — Gate-0 Revision-18 Plan V4 Security / Provenance / Census / Oracle / Adversarial Review

Date: 2026-09-23

Lane: `V4R-3`  
Role: `PLAN_V4_SECURITY_PROVENANCE_CENSUS_ORACLE_ADVERSARIAL`

## 1. Frozen review subject and authority

Reviewed exactly:

- plan review subject: `3eda880caf261569c5bb2cad385ec0b9cda481a2`
- plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v4.md`
- plan blob: `fc5599caeaabe32878e1b56de75207265bad3b59`
- approved Revision-18 subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- Revision-18 spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- V3-review moderator convergence: `637d0c6b219ca3c1ab2fbde5b96d923357be4589`
- V3 convergence blob: `138e1ac64839d76a1177baae6f05ac39523d27ba`
- V4 review intake: `93ad8b2b75d428ff4efb97a69597c62c5cee1f22`
- V4 intake blob: `3722c6b8a1cf7072f3a898eb611461f14cf75bb6`

Independent GitHub verification established:

- all four supplied load-bearing blobs above resolve exactly;
- V3 review subject `753a98f59e9f1e7ca3f3772de1b6b6dee80e410b` to V4 subject is exactly one commit ahead / zero behind;
- exact merge base is the V3 subject;
- the V4 subject adds only the V4 plan and author-verification memo;
- the later candidate-freeze/intake commits are not substituted for the review subject.

No implementation/runtime evidence was inferred from the author memo.

## 2. Verdict

`LANE_VERDICT = BLOCKED`

Material findings:

- `V4R3-F01` — V4-11 stable-census tests remain expectation-echoable and CENSUS-19 does not mechanically prove each mutation independently.
- `V4R3-F02` — V4-12 oracle tests are directly expectation-echoable; at least one declared mechanism cannot derive its forbidden property.
- `V4R3-F03` — V4-13 strips expectations only from the final executor request; builder/action/probe still receive the expectation-bearing descriptor, while per-row mutation semantics remain implementation-owned.

No architecture decision is required by these findings. They are failures to close V3-review findings already classified by moderator convergence as `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`.

## 3. Target A — V4-08 Anchored S1

**CLOSED = YES**

The plan contract is materially stronger than V3:

- `resolve_anchored_s1(repository_context, anchor)` is the only lawful origin path described for a registered `AnchoredS1Handle`;
- it verifies the registered repository context and S7, reads exact `S1.json` plus its Git blob identity, constructs the immutable `FrozenArtifact` internally, and registers the exact handle instance;
- the handle binds S7 commit, S1 repository path, S1 blob id, the internally constructed S1 object, generation identity, repository-context provenance and registration token;
- `measure_and_handoff_n4a` accepts `AnchoredS1Handle`, not raw caller S1;
- extraction is through `_extract_registered_anchored_s1` with exact registered-instance and parent-context validation;
- equal-value caller S1, shallow/deep copies, exact-type reconstruction, copied guard/token, changed path, changed generation, stale lifecycle and replay are required to fail before renderer/filesystem/process leaves.

A newly constructed exact-type object carrying all lawful field values is still a different instance and is rejected by the required verifier registry. No new retained Evidence-DAG field/node/class is introduced.

## 4. Target B — V4-09 Exact opaque-handle instance provenance

**CLOSED = YES**

The exact-instance rule is explicitly applied to:

- `VerifiedRepositoryContext`;
- `AnchoredS1Handle`;
- `VerifierOwnedSealedDestination`;
- `VerifierOwnedSigningIdentity`;
- `VerifierOwnedBuildContext`;
- `N4ASealCapability`;
- `N4ATransientApplication`.

Validation requires exact type, exact registered instance, parent-context identity, current generation and valid lifecycle, plus unused state where applicable. Tokens/guards are defense-in-depth only and cannot independently confer authority.

The plan-owned forgery matrix contains seven handle kinds × eight mutation classes, including shallow/deep copy before first consumption, manual reconstruction, copied guard, changed path/private subject, changed generation, stale lifecycle and replay after consumption. N5 separately requires leaf count zero for stale/copied/reconstructed/substituted application subjects.

No plan-level path was found by which a fresh exact-type object with copied lawful fields can become the registered original.

## 5. Target C — V4-10 VerifiedRepositoryContext

**CLOSED = YES**

`verify_repository_context(authority, evaluation_commit)` has no caller root argument. The plan requires it to:

1. derive candidate root from the installed module location rather than a caller path;
2. bind bounded Git top-level/git-dir/object evaluation;
3. require normalized module-derived root == Git top-level and reject symlink root/components;
4. bind device/inode and revalidate at declared checkpoints;
5. bind evaluation commit, base-controller commit and generation identity;
6. register the exact returned context instance.

N4a/build/path factories accept the registered context and derive `.stage-b-build/<generation>`, private S2 and destination from it; raw root/destination/application/signing seeds are forbidden. The exact test inventory includes no-raw-root-selector, copy/reconstruction, alternate-clean-root substitution, symlink root, root replacement and path escape/replacement failures before governed filesystem/process leaves.

Revision 18 does not make remote URL identity an authority primitive, so this review does not invent that requirement.

## 6. Target D — V4-11 21 stable-census behavioral descriptors

**CLOSED = NO**

The V4 plan does contain exactly 21 immutable `CENSUS-01..21` records with case id, builder id, action id, governing callable id, expected trace, expected success and exact failure code. The records cover the required lstat-before-follow, zero directory-symlink traversal, both roots, independent A/B enumeration, classifier identity, Census-A byte ownership, native/non-native transitions, retarget, transient state and no-atomic-snapshot surfaces.

That structural completeness does not close the V3 finding.

### V4R3-F01

- **class:** MATERIAL / BEHAVIORAL TEST ORACLE COUPLING
- **exact V4 section:** §§5.2, 6, 8.3; Task 3
- **governing evidence:** V3 convergence V4-11 requires builder → action → real production census → independent observed trace/result and states that no row may be satisfiable by merely returning the declared PASS/failure. Rev18 §14.2.1 requires the stable-census mutation behaviors themselves.
- **adversarial construction:** `execute_stable_census_case(case: StableCensusExecutableCase)` receives the complete descriptor, including `expected_trace`, `expected_success` and `expected_failure_code`. The declared test contract only requires its returned `StableCensusObservation` trace/result to match those values. A conforming-shaped helper can therefore return:
  `StableCensusObservation(case.case_id, case.expected_trace, case.expected_success, case.expected_failure_code)`
  without calling `capture_stable_census` at all. There is no plan-owned call-count/sentinel or anti-echo meta-test for this helper analogous to V4-13's executor meta-tests.
- **additional falsifier:** CENSUS-19 gives one action id `INSERT_REMOVE_RENAME_KIND_SEQUENCE`, one governing callable and one derived trace token `EACH_MUTATION_INDEPENDENTLY_FAILS=1`. Nothing in the plan-owned executable contract forces four independent production invocations proving insert, remove, rename and kind mutation each fail separately. A single combined mutation/failure or a synthesized trace token can satisfy the declared result.
- **consequence:** the 21-row table can be structurally complete while the implementation tests remain self-attesting; V4-11 is not mechanically closed.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision.

## 7. Target E — V4-12 exact 30 oracle inspection records

**CLOSED = NO**

Mechanical inspection confirms exactly 30 records with exact IDs A01–A07, B01–B16 and C01–C07. Each record carries production paths, mechanism, forbidden form and expected outcome. The inventory covers the requested CLI/env/schema/runtime-policy, producer/build config, feature switch, signature/constructor/DI, setter/mutator/factory, registry/provider map, callback/hook/strategy, helper API, loader/import hook, mutable global, callable config, dynamic dispatch, source/package/dependency manifest, sys.path/import resolution/ordinary import/re-export surfaces.

### V4R3-F02

- **class:** MATERIAL / ORACLE EXPECTATION ECHO + INSTRUMENT UNDERBINDING
- **exact V4 section:** §§5.1–5.3, 6, 8.7; Task 8
- **governing evidence:** V3 convergence V4-12 requires each exact record's mechanism to inspect the declared forbidden property; count/id equality alone is insufficient. Rev18 Tier-1 row 5/V-10 requires the programmatic and package/import selector falsifiers to be mechanically inspected.
- **adversarial construction 1:** `OracleInspectionRecord` contains `expected`; `inspect_oracle_record(record)` receives the full record; Task-8 RED is exactly `assert inspect_oracle_record(record) is record.expected`. Therefore the implementation `return record.expected` passes all 30 declared record tests without reading a production path or executing the declared mechanism. No oracle anti-echo meta-test is specified.
- **adversarial construction 2:** B11 declares mechanism `AST_SIGNATURE` for the forbidden property “second production-reachable measurer/helper API besides the fixed private leaf.” A signature inspection by itself cannot establish production reachability. The same underbinding is visible in B03/B09/B10, whose forbidden properties depend on whether DI/callback/hook/strategy surfaces can select or intercept N4a behavior, not merely on their local signature spelling.
- **consequence:** an implementation can report the expected ABSENT/IMPORT_FAILS outcomes while failing to inspect the property the record claims to prove; V4-12 is not mechanically closed.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision.

## 8. Target F — V4-13 316 externally observed behaviors

**CLOSED = NO**

The exact Rev18 spec blob contains 316 literal `TABLE-TIER1-ADVERSARIAL-MATRIX` data rows. V4 binds them in table order to `REV18-ADV-001..316`, hashes normalized domain/case/outcome, freezes a domain → builder/callable/probe map, defines an expectation-free `AdversarialExecutionRequest`, installs probes before the governing call, compares observations outside the executor, and names no-op/unconditional-PASS/expectation-echo/never-reaches-callable meta-tests plus builder/action/callable/probe/expected-result single-field mutations.

Those protections do not close the construction surface before the executor.

### V4R3-F03

- **class:** MATERIAL / CRITICAL ADVERSARIAL-MAPPING SEMANTIC UNDERBINDING
- **exact V4 section:** §§5.2–5.3, 6, 8.9; Task 13
- **governing evidence:** V3 convergence V4-13 requires a plan-owned mapping independently checkable from the frozen normative matrix and not selectable/reinterpretable by implementation code; a row that can satisfy tests without exercising its normative behavior is blocking. Rev18 §14.2.1 makes the 316 deterministic cases themselves the required falsifier surface.
- **adversarial construction:** `AdversarialExecutableCase` contains `expected_kind`, `expected_failure_code` and `expected_detail`. Yet the plan-owned signatures are:
  - `build_adversarial_fixture(descriptor: AdversarialExecutableCase)`;
  - `apply_adversarial_action(descriptor: AdversarialExecutableCase, fixture: AdversarialFixture)`;
  - `install_observation_probe(descriptor: AdversarialExecutableCase)`.
  Thus the builder/action/probe receive the expectation-bearing descriptor even though only the later `AdversarialExecutionRequest` strips expected fields. This directly contradicts §8.9's statement that the action “cannot receive/read expected fields.”
- **semantic gap:** for row N, V4 freezes only `mutation_action_id = mutation.REV18-ADV-NNN`; it does not freeze the action's transformation semantics from the normative `case_text`. The shared domain builder likewise receives the descriptor. A conforming implementation can branch on row id or expectation, construct an already-targeted fixture, make the action a no-op or a different mutation, then invoke the real governing callable. The independent probe will truthfully record a real call and its engineered result, so the no-op/unconditional/echo **executor-replacement** meta-tests do not detect this attack. ID mutation tests prove identity consistency, not that the ID performs the normative mutation.
- **consequence:** all 316 rows can retain exact IDs/hashes, execute the named real callable and satisfy the external comparator without exercising the deterministic case behavior frozen by Rev18. This is precisely the blocking condition in the review mission.
- **repair authority:** `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`; no architecture decision.

## 9. Target G — security regression

No regression was found in the previously accepted closures reviewed by this lane:

- **M1R single-argument classifier:** PASS — exact manifest is one `data: bytes` parameter.
- **RR18-2-N01 0/1/2/3 / parser count zero:** PASS — Task 3 freezes ids 0/1/2/3 and asserts native parser call count zero.
- **exact native-manifest serialization:** PASS — §8.4 retains exact tag/NUL/count/row encoding, sort, duplicate and terminal-byte rules.
- **exact 32-hop precedence:** PASS — project ceiling remains 32 and competing hop-limit-before-repeat test is explicit.
- **direct Mach-O 8/54/43:** PASS — exact Header64/numeric/accepted-structural counts retained with parser tests.
- **exact five-field N4a primitive:** PASS — exact ordered five-field schema retained; no expansion.
- **empty-origin deterministic build env:** PASS — starts from `{}` and adds only seven approved values.
- **P20 exact two-member closed key set:** PASS — exactly `requirements_blob_sha256` and `cms_signature_blob_sha256`.
- **row21 no-reobservation:** PASS — retained-only signature and exact five forbidden production call sites are patched/counted zero.
- **capability/event honesty:** PASS — synthetic capabilities do not claim N4a/N5/Generation-B event evidence.
- **NOT_OBSERVED baseline:** PASS — `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED` and Generation B remains blocked.

These regression PASS results do not override the three material V4 closure failures above.

## 10. Activity and mutation honesty

`PLAN_MUTATED=NO`  
`IMPLEMENTATION_CODE_MUTATED=NO`  
`PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO`  
`HOST_SCAN_EXECUTED=NO`  
`OTOOL_FILE_HOMEBREW_PIP_EXECUTED=NO`  
`BUILD_SIGN_EXECUTED=NO`  
`GENERATION_B_EXECUTED=NO`  
`LIVE_STAGE_B_EXECUTED=NO`  
`PROVIDER_MODEL_ACTIVITY=NO`  
`PROTECTED_MEDIA_TOUCHED=NO`  
`RUNTIME_ACTIVITY_EXECUTED=NO`

Only this lane memo is writable by this review.
