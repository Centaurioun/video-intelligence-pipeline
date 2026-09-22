# G0-R2 Independent Executability / TDD / Interface Review

Date: 2026-09-22
Reviewer: G0-R2
Review focus: executability, TDD falsifiability, interface integrity, commit/file ownership
Disposition: **BLOCKED — NEEDS_WORK**

## Frozen review subject

- Repository: `Centaurioun/video-intelligence-pipeline`
- Review launch freeze: `planning/chatgpt-first-remaining-work-v1@517506f5d76e345d4e0ce690f38afa5e120351f5`
- Gate-0 controller base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`
- Candidate head: `chatgpt/gate0-plan-revision-v1@1cf72c581286f3555a45b0ec2deda597d030ee42`
- Plan freeze: `372557d1b6632453f5d6590c84e68fac92aa111b`
- Verified plan blob at both plan freeze and candidate head: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`
- Governing Revision-7 design: `9c9d1f7e63b7015cf628aadfd493210a430c02f7`

The candidate head is a one-commit descendant of the plan freeze. That final candidate commit adds only the author review/lint artifacts; the implementation-plan blob is unchanged. No post-freeze plan edit was observed.

## Bottom line

The author's `PLAN_LINT=PASS` is falsified. File ownership and arithmetic are substantially correct, but the frozen plan is not executable by a fresh implementation agent without repairing test logic and inventing or redefining load-bearing interfaces. Several planned predicate implementations also under-implement the certified Revision-7 contract. Most critically, the planned Tier-1 gate accepts caller-supplied predicate statuses instead of deriving the named machine checks, and the orchestration methods can perform N7/package work without passing through that gate.

No implementation was performed. No Stage-B build/sign run, live probe, Generation-B execution, provider/network activity, dependency installation, or model download was performed.

## Blocking findings

### R2-B01 — Task 7 GREEN is unreachable as written

**Plan location:** Task 7, lines 2196-2231 and implementation lines 2398-2421.

**Technical reason:** Two assertions disagree with the proposed implementation.

1. Line 2202 asserts `kinds[-2] == "ELIDED_WITH_DIGEST"`, but `build_projection()` creates no `ProjectionMember` for slot -2. The -2 Requirements value exists only in `projection.elided_digests` at lines 2416-2417. The test therefore raises `KeyError(-2)` after the module exists.
2. Line 2231 asserts `member.bundle_path is None` after a generator expression. Under CPython 3.11 the generator variable `member` does not leak into the enclosing scope, so the test raises `NameError`.

These are not intended RED failures; they survive the proposed implementation and prevent Task 7's stated GREEN command from succeeding.

**Smallest bounded correction:** Correct the Task-7 tests to inspect the actual elision representation (`elided_digests`) and replace the leaked-variable assertion with an explicit quantified assertion over the appropriate members. Do not widen the projection schema merely to make the test pass.

### R2-B02 — Task 8 P5b RED/GREEN case cannot fail for the reason claimed

**Plan location:** Task 8, lines 2653-2667 and `evaluate_p5b` at lines 2781-2791.

**Technical reason:** The adversarial test writes the *original* seal commit SHA into `self.json`, then creates a new `tampered` commit and calls `evaluate_p5b` with a record whose `commit_sha` and `tree_sha` have been replaced by the *tampered* identities. The evaluator searches for the tampered SHA/tree; the payload contains neither. The added `self.json` path is also absent from the old `member_blob_ids`, so the member-oid branch cannot fail it. The proposed evaluator therefore returns SATISFIED while the test requires `SEAL_IDENTITY_HOME_INCOMPLETE`.

**Smallest bounded correction:** Replace this falsifier with one that actually drives a reachable P5b failure branch, or use a bounded fake/stub store to test the post-creation self-identity scan. Keep a separate real-Git positive test.

### R2-B03 — P11 checks only bundle identifier and omits signing-policy drift

**Plan location:** Task 7, interface lines 2146-2149; tests lines 2291-2299; implementation lines 2506-2510.

**Certified requirement:** Revision-7 P11 requires both pre-build declared values in S4 — bundle identifier **and signing policy** — to equal the verifier's own re-read of the sealed bundle, with post-build derived values living only in `identity.json`.

**Technical reason:** `evaluate_p11(s4_bytes, image)` parses only `bundle_identifier`. It never consumes or verifies `signing_policy`, and the only P11 negative test mutates the bundle identifier. A signing-policy substitution can therefore satisfy the planned P11 implementation.

**Smallest bounded correction:** Extend the verifier-derived sealed-bundle interface to expose the certified signing-policy value/class, compare both S4 declarations, and add a signing-policy-drift RED case plus the post-build-in-S4 negative case required by Tier-1 row 10.

### R2-B04 — P5a/P5b do not implement their certified identities

**Plan location:** Task 8, lines 2541-2552, 2772-2798; Task 12 result-manifest builder lines 3688-3699.

**Certified requirement:** P5a requires `parent(B)=S7`, B's tree to equal S7 plus exactly the projection paths, and every projection member re-read from B to equal the sealed bytes. P5b requires S10 to record B's commit SHA, tree SHA and all member blob IDs.

**Technical reason:** `evaluate_p5a` checks only that each caller-provided `sealed_bytes` value equals the corresponding bytes in a supplied commit. It does not check B's parent, exact added-path set, or extra/missing projection members. `evaluate_p5b` accepts only an in-memory `SealRecord`; it never reads S10 and therefore cannot establish the required post-seal identity home. Task 12 writes seal identities into S10, but no predicate compares those fields with the actual B record.

**Smallest bounded correction:** Make P5a consume the anchor identity and closed expected projection path set and verify parent + exact additions + byte reread. Make P5b consume parsed S10 plus the actual SealRecord and compare commit/tree/member-blob identities. Add wrong-parent, extra-path, omitted-S10-field, and mismatched-S10-field RED cases.

### R2-B05 — Task 5 under-implements P3b and P24

**Plan location:** Task 5, `evaluate_p3b` lines 1855-1859 and `evaluate_p24` lines 1868-1874.

**Certified requirement:** P3b includes unique effective-root resolution and agreement with both S3's declared root and provenance token. P24 requires S3's `execution_mode` and `target_safety_validation_ref` to be accepted by the governing C² rev-6 / rev-9 envelope checks, not merely present.

**Technical reason:** P3b compares only the declared root string and ignores the provenance token/unique-resolution obligation. P24 checks only membership in `EXECUTION_MODES` plus truthiness of the reference. It never invokes or reproduces the governing envelope acceptance semantics. A syntactically non-empty but rejected target-safety reference can therefore pass the planned P24.

**Smallest bounded correction:** Bind P3b to the existing provenance-resolution evidence and bind P24 to the governing envelope validators/acceptance contract, with negative fixtures that are present-but-rejected.

### R2-B06 — P20 is caller-scoped rather than total over this generation's recorded values

**Plan location:** Task 11, lines 3436-3488.

**Certified requirement:** P20 is a total verifier assignment over **every** recorded evidence value in S8/S9/S11/S12/S10; Mode A commit/tree objects must resolve through the applicable retained-object arm, including durable reachability; Mode B additionally requires the corresponding lawful P12 elision binding.

**Technical reason:** The planned evaluator accepts an arbitrary caller-supplied `Sequence[RecordedValue]`. Passing an empty or incomplete sequence can return SATISFIED, so totality is not derived from the artifacts. For `commit_oid`/`tree_oid`, `assign_retention_mode` checks only object existence/type, not durable reachability. For Mode B, equality with a caller-supplied `elision_bindings` mapping substitutes for proving P12 over the sealed projection. Thus a caller can omit values or manufacture the classification inputs.

**Smallest bounded correction:** Derive the complete RecordedValue set from the generation's retained artifacts inside the verifier; reuse the certified arm-(c) reachability rule; and derive Mode-B bindings from a validated S9 projection/P12 result rather than accepting an unconstrained mapping.

### R2-B07 — Task 11's own RED/GREEN test uses a nonexistent constructor field

**Plan location:** Task 11, lines 3337-3344 versus `RecordedValue` definition lines 3436-3440.

**Technical reason:** The test constructs `RecordedValue(..., digest=...)`, but the dataclass fields are `key`, `value`, and `kind`. The proposed GREEN run therefore raises `TypeError: unexpected keyword argument 'digest'` before the intended retention behavior is tested.

**Smallest bounded correction:** Change the test to use `value=` and keep the rest of the intended falsifier unchanged.

### R2-B08 — Task 12's S11 schema is incompatible with P9 and omits the required Tier-1 gate record

**Plan location:** Task 9 `evaluate_p9` lines 2996-3002; Task 12 `build_verification_record` lines 3663-3674; Revision-7 §14.2 requires `tier1_gate_state` in S11.

**Technical reason:** P9 reads `s11_record["baseline_entitlement_identity"]` and requires `constant`, `measured_sha256`, and `applied`. Task 12's sole S11 builder emits only `anchored_digests`, `predicate_results`, `authority_tuple`, and `design_record`. Therefore an S11 built by the plan cannot satisfy its own P9 evaluator. The builder also has no `tier1_gate_state`, although the certified design requires the gate result to be recorded in S11.

**Smallest bounded correction:** Add the B1 application record and verifier-derived Tier-1 gate state to the S11 builder contract and tests; wire Task 15 to provide those values from the actual verifier evaluations.

### R2-B09 — P25 fails open over the tracked run ledger

**Plan location:** Task 13, `create_evidence_package` lines 3946-3961 and `evaluate_p25` lines 3979-3995.

**Certified requirement:** P25 scans every tracked artifact of the generation **including the tracked run ledger**.

**Technical reason:** `create_evidence_package(..., ledger_path=None)` accepts but ignores `ledger_path`. `evaluate_p25` looks for an optional ledger only inside the package commit; if that path is absent it appends `b""` and still permits SATISFIED. No task establishes the tracked ledger as a resolvable P25 subject. The exact surface singled out by the certified privacy rule can therefore escape scanning.

**Smallest bounded correction:** Give the ledger a concrete verifier-owned tracked reference and require it to resolve; scan its bytes as a mandatory P25 subject for a generation that has a ledger. Missing/unresolvable ledger must not silently become an empty clean input.

### R2-B10 — The Tier-1 gate can be passed with caller-authored SATISFIED tuples

**Plan location:** Task 14 tests lines 4069-4083; evaluator lines 4213-4228; Task 15 stage test and `enter` path lines 4444-4451.

**Certified requirement:** Revision-7 §14.2 states that each row is evaluated by a named command with an expected result and that a producer-authored boolean/prose value/caller-supplied path satisfies no row.

**Technical reason:** `evaluate_tier1_gate(capability_results)` directly copies caller-provided `PredicateResult` tuples into rows 1-18 and aggregates them. Task 15 explicitly manufactures `{1..18: ("SATISFIED", None, None)}` and uses it to enter N7/N8. The 29-function REGISTRY proves name coverage but is never executed to derive these row outcomes. No row runner or named machine-check command exists.

This is a structural gate bypass, not merely missing integration.

**Smallest bounded correction:** Replace status injection with verifier-owned row evaluators that execute/derive each named Tier-1 machine check from retained inputs and repository objects. The public gate may consume artifacts/references, not pre-decided status tuples.

### R2-B11 — Tier-1 row 21 is not reverified from B's tree alone

**Plan location:** Task 14 test lines 4098-4125; implementation lines 4230 onward.

**Certified requirement:** Tier-1 row 21 must rederive from B's tree alone, with no codesign re-execution.

**Technical reason:** `reverification_row_21` accepts both a caller-provided `SignedExecutableImage image` and a caller-provided `expected_s8_sha256`. The test constructs the image from the same external synthetic byte buffer and computes the expected S8 digest from the supplied S8. The function therefore does not establish that the expected slot/code metadata or S8 identity comes from B/S13 retained evidence.

**Smallest bounded correction:** Parse/derive all re-verifiable CodeDirectory fields and slots from the retained seal members themselves; source the S8 expected identity from the governed retained record/normative B1 binding, not a free expected-digest argument.

### R2-B12 — The N4a → N4b → N5 load-bearing seam is undefined and violates the seal-before-measurement order

**Plan location:** Task 15 `seal` lines 4489-4496 and `measure` lines 4511-4519; Task 16 shell lines 4790-4800.

**Certified requirement:** N4b is N4a's terminal act; it re-reads every governed field from the produced bundle, constructs B, then precedes any entitlement extraction used as evidence. N5 measurement is bound to S9/B and no caller-supplied subject may select it.

**Technical reason:**
- `EvidenceDagRun.seal()` accepts an already-constructed caller-supplied `SealProjection`; no task owns the adapter that takes Task-16's verifier-created destination, re-reads the real produced bundle, parses it, builds the projection, and seals it.
- `EvidenceDagRun.measure()` accepts arbitrary `capture: bytes` and `embedded_payload: bytes`; it does not read S9 or call P6.
- Task 16 runs `codesign -dvvv --entitlements :- "$APP"` **inside N4a** before any N4b seal. If this file is the intended S8 source, it violates the certified order. If it is not, the plan contains no post-N4b operational S8 extraction path.

A fresh implementation agent must make a new architecture/interface decision to connect the real build output to N4b and N5.

**Smallest bounded correction:** Define one verifier-owned handoff from `prepare_sealed_destination`/Task 16 into an N4b bundle rereader that constructs S9, then define the post-N4b N5 extraction against that sealed subject. Remove the pre-seal evidence extraction or explicitly classify it as non-evidence and add the real post-seal extraction seam.

### R2-B13 — The stage state machine and N7 gate are advisory; operations bypass them

**Plan location:** Task 15, `enter` lines 4444-4451 versus operational methods lines 4462-4553.

**Certified requirement:** Gate evaluation is re-asserted before N7; stage/substage order is load-bearing.

**Technical reason:** The operational methods do not require or update the `completed`/`substages` state. `package()` can create S13 directly once the artifact dictionary has the expected keys; it never checks the Tier-1 gate. `results()` does not enforce N6a≺N6b≺N6c or P14-P17. `verify_package()` checks only P21/P25, omitting N7's P19/P20. Thus a caller can avoid `enter("N7", ...)` entirely and still perform the N7 work.

**Smallest bounded correction:** Make the orchestration operations themselves enforce their required stage/substage and predicate preconditions, with the N7 package operation requiring the internally derived Tier-1 re-assertion and P19/P20/P21 closure. Add direct-call bypass RED cases.

## TDD assessment

`TDD_VALIDITY=FAIL`.

The plan correctly uses RED-before-GREEN structure in form, and most RED reasons are specific. However R2-B01, R2-B02 and R2-B07 prove that at least three planned GREEN targets cannot pass the code shown in the plan. Other tests are weaker than the behavior claimed: P11 does not falsify signing-policy drift; P5a does not falsify wrong parent/extra projection paths; P20 does not falsify omitted recorded values or unreachable object identities; P25 does not falsify a missing/tainted external tracked ledger; and the Tier-1 tests explicitly bless caller-authored pass tuples.

No test execution of the proposed implementation was required or performed; these defects are statically derivable from the frozen plan text.

## High-risk surface conclusions

- **Recursive Git trees:** PASS. Task 2 constructs nested trees recursively bottom-up and emits leaf names to each `mktree` call.
- **Git hash domains:** PASS for the explicit content-vs-OID helpers. Task 2 separates blob OIDs from content SHA-256, and P18b/P20 hash bytes for content comparison. P20 still has the reachability/totality defect in R2-B06.
- **Synthetic signed fixture:** PASS for the previously identified offset/width blocker; Task 3's revised fixture layout is internally coherent enough for the planned parser tests.
- **Generation identity:** PASS for the previous derivation mismatch; producer and verifier point to the same derivation function. No self-referential generation-identity cycle was found.
- **P21/additivity:** PASS. Task 13 uses MDRT filtering and separately checks inherited blob identities, so lawful additions remain permitted while modification/deletion/rename/type-change fails.
- **Build/sign unit seam:** PASS for *unit-test non-reachability of the real signer*: Task 16 injects absolute Swift/codesign shims and removes the literal `/usr/bin/codesign`. FAIL for real N4b/N5 interface ordering per R2-B12.
- **EvidenceDagRun method ownership:** The declared public method set has one Task-15 owner and bodies exist, but interface semantics are incomplete/bypassable (R2-B10/R2-B12/R2-B13).
- **CLI:** The three commands are wired to real methods and no `NOT_WIRED` sentinel remains. The Tier-1 command cannot derive capability rows and therefore does not make the overall gate executable.
- **N7/N8 structural bypass:** FAIL. Caller-supplied statuses can satisfy the gate and the N7 package method can bypass `enter` altogether.

## Environment/tool feasibility

- The plan pins CPython 3.11.9 and pytest 8.3.3 and explicitly requires STOP if the worktree interpreter/version preconditions are absent. It does not authorize installing them.
- `requirements/gate0.lock` at the Gate-0 base contains `pytest==8.3.3`.
- Git CLI is required only for local object plumbing in portable tests.
- Task 16 is explicitly MAC_LOCAL_IMPLEMENTATION and its tests inject absolute shim paths. The planned unit commands do not require a real `/usr/bin/codesign`, real signed application launch, provider/network access, or live Stage B.
- The preserved fixture is optional/read-only and absence is classified as a skip for the optional cross-check.
- The plan does not authorize dependency/model installation.

Environment classification itself is acceptable; the blockers are interface and verification defects, not a need to install or invoke prohibited tooling.

## Six-cycle review

1. **Current accuracy:** refs, plan blob, candidate ancestry and base were reverified. No post-freeze plan edit observed.
2. **Cross-task consistency:** FAIL — S11/P9, seal/N5 and stage/gate interfaces conflict across owning tasks.
3. **Interface/contract integrity:** FAIL — P5a/P5b/P11/P20/P24/P25 and Tier-1 behavior are under-specified or under-implemented relative to Revision 7.
4. **TDD falsifiability:** FAIL — multiple GREEN targets are statically unreachable, while several load-bearing behaviors are mocked/bypassed.
5. **Provenance/safety:** FAIL — caller-authored Tier-1 outcomes and caller-supplied projection/capture can stand in for verifier derivation.
6. **Fresh-agent executability:** FAIL — a fresh agent would have to invent the N4a→N4b→N5 adapter and the real Tier-1 row execution model.

## Verdict

`TASK_EXECUTABILITY=FAIL`
`TDD_VALIDITY=FAIL`
`INTERFACE_OWNERSHIP=FAIL`
`PLAN_ARITHMETIC=PASS`
`VERDICT=NEEDS_WORK`

Blocking findings: R2-B01,R2-B02,R2-B03,R2-B04,R2-B05,R2-B06,R2-B07,R2-B08,R2-B09,R2-B10,R2-B11,R2-B12,R2-B13.

No nonblocking finding is needed to qualify the verdict; the independently verified arithmetic and file/commit ownership results are recorded in the companion audit.
