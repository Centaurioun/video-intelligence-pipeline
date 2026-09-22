# G0-R2 Task / Interface / Ownership Audit

Review branch: `review/nw-g0-plan-executability-v1`
Frozen plan: `95b0b9361807e5921c9b45a6b1bfd82cbd687ea7`
Candidate: `1cf72c581286f3555a45b0ec2deda597d030ee42`
Gate-0 base: `246bc4abadbc74a7ff0690cd45b7b606c5354bbc`

This audit reviews every Task 1-17. It distinguishes path/commit ownership correctness from behavioral/interface correctness.

## Task-by-task audit

| Task | Static path/order | RED/GREEN | Interface/behavior | Result | Finding |
|---:|---|---|---|---|---|
| 1 | Create paths absent at base; consumed later | Coherent | Closed constants / predicate ids usable downstream | PASS | — |
| 2 | Create paths absent; consumed from Task 3 onward | Coherent | Recursive tree creation is bottom-up; content SHA-256 and Git OID domains are distinct | PASS | — |
| 3 | New module/test absent; shared `tests/gate0/conftest.py` exists and is owned here before later use | Coherent | Revised synthetic signed-image offsets/widths are internally coherent for planned tests | PASS | — |
| 4 | Create paths absent; no forward module dependency | Coherent | Shared generation derivation removes predecessor mismatch | PASS | — |
| 5 | Create paths absent | Tests can run, but do not falsify governing acceptance/provenance obligations | P3b ignores provenance/unique-root evidence; P24 does not execute governing envelope acceptance | FAIL | R2-B05 |
| 6 | Create paths absent | Coherent in isolation | Anchor/additive helpers use Task-2 Git layer and content hashes | PASS | — |
| 7 | Create paths absent | **GREEN unreachable**: -2 is absent from `projection.members`; leaked `member` is undefined | P11 omits signing-policy drift | FAIL | R2-B01,R2-B03 |
| 8 | Create paths absent | **GREEN unreachable** in P5b tampered test | P5a lacks parent/exact-additions closure; P5b is not tied to S10 | FAIL | R2-B02,R2-B04 |
| 9 | Create paths absent | Coherent in isolation; capture failure maps fail-closed | Exact-byte S8 helper is usable, but no valid N5 source is wired later | PASS in isolation / blocked downstream | R2-B12 |
| 10 | Create paths absent | Coherent | Four reference classes/arms are represented; arm-c reachability exists here | PASS | — |
| 11 | Create paths absent | **GREEN unreachable** because test uses nonexistent `digest=` field | P20 is not total over artifacts; object reachability/P12 binding can be bypassed | FAIL | R2-B06,R2-B07 |
| 12 | Create paths absent | Local tests can pass but do not cover cross-task S11 obligations | S11 cannot satisfy Task-9 P9 and omits required `tier1_gate_state` | FAIL | R2-B08 |
| 13 | Create paths absent | P21 falsifiers are coherent and additions are allowed | P25 can silently omit the tracked ledger | FAIL | R2-B09 |
| 14 | Create paths absent | Registry count tests are coherent; row-21 test proves less than claimed | Tier-1 accepts caller-authored statuses; row 21 depends on external image/digest | FAIL | R2-B10,R2-B11 |
| 15 | Four create paths absent | Method-set/CLI tests are syntactically coherent but bless the caller-status gate | N4b/N5 seam missing; stage state is advisory; N7 package bypasses gate and omits P19/P20 | FAIL | R2-B10,R2-B12,R2-B13 |
| 16 | Three Modify paths exist at base; new sealed-destination test absent | Shim-based unit route avoids real Swift/codesign | Actual shell performs entitlement extraction before N4b; no later verifier-owned N5 extraction seam exists | FAIL | R2-B12 |
| 17 | Test path absent; test-only commit boundary | Falsifiers are coherent relative to intended fixed predecessors | Properly refuses production repair in Task 17, but cannot rescue prior blockers | PASS_WITH_FINDINGS | upstream blockers |

## Path existence / introduction ordering

Independent tree inspection at `246bc4...` found:

- Every Task 1-15 Create/Test path is absent at the Gate-0 base.
- Task 17's test path is absent at the Gate-0 base.
- Task 16's new test path is absent.
- Task 3's Modify target `tests/gate0/conftest.py` exists.
- Task 16's Modify targets `scripts/stage-b-build-app.sh`, `.gitignore`, and `tests/gate0/unit/test_stage_b_build_script.py` exist.
- Shared `signed_image_builder` is introduced in Task 3 before Tasks 7, 8, 14, and 17 consume it.
- No created module is consumed before its owning task.

No stale-path blocker was found.

## Commit ownership audit

For Tasks 1-15 and 17, the declared Create/Modify/Test files match the task's `git add` set exactly.

Task 16 also matches after normalizing the human explanatory suffixes on the three Modify bullets:

- `scripts/stage-b-build-app.sh`
- `.gitignore`
- `tests/gate0/unit/test_stage_b_build_script.py`
- `tests/gate0/unit/test_stage_b_build_sealed_destination.py`

No task lists the same path as both Leave unchanged and Modify in the revised plan. No new test file is changed by an unowning later task. The only shared fixture modification is Task 3's deliberate `tests/gate0/conftest.py` ownership. The existing build-script test is deliberately edited only by Task 16.

**File/commit ownership verdict: PASS.**

That pass does not cure interface ownership defects: several functions have a single file owner but do not implement the certified contract that their names claim.

## Interface producer/consumer audit

### Tasks 1-4

The constants → Git plumbing → signed-image parser → authority chain is ordered correctly. The recursive Git tree algorithm descends nested mappings, creates child trees first, and passes only leaf names to each `git mktree` call. `ContentSHA256` remains separate from `GitBlobOID`/`GitTreeOID`/`GitCommitOID`.

### Tasks 5-7

Task 5 produces S1-S4 bytes for later tasks, but P3b and P24 are narrower than their certified consumers expect (R2-B05).

Task 7's projection interface is structurally inconsistent with its own tests (R2-B01). Its P11 producer also has no signing-policy verifier interface, while Tier-1 row 10 consumes that behavior (R2-B03).

### Tasks 8-10

Task 8's seal creation can produce a Git commit, but its predicate interfaces do not certify the commit topology/S10 identity home (R2-B04). Task 10's reference resolver is the strongest part of this region and includes arm-(c) object reachability, but Task 11 does not reuse that property.

### Tasks 11-13

Task 11 takes a caller-selected list of recorded values; no upstream module produces the complete list from S8/S9/S11/S12/S10. Therefore its downstream P20 consumer lacks a total input set (R2-B06).

Task 9's P9 consumes a `baseline_entitlement_identity` record that Task 12 never produces (R2-B08). This is a direct producer/consumer signature mismatch despite both modules having internally plausible unit tests.

Task 13 accepts `ledger_path` but does not establish a tracked ledger as part of the P25 scan domain (R2-B09).

### Tasks 14-16

Task 14 owns the predicate registry, but registry population is only a name/function mapping. No planned component turns the 18 capability-row specifications into verifier-owned row executions. Instead `evaluate_tier1_gate` accepts pre-decided tuples (R2-B10).

Task 15 owns the complete `EvidenceDagRun` public method set exactly once, satisfying the narrow ownership count. However:
- `seal(projection, ...)` consumes a caller-built projection rather than the Task-16 destination;
- `measure(capture, embedded_payload)` consumes caller bytes rather than S9;
- `results(...)` accepts already-built bytes without enforcing N6 substage predicates;
- `package(...)` does not require the gate or N7 P19/P20;
- none of these methods requires the state machine to have entered the corresponding stage.

Task 16 produces a real app path and performs codesign operations only under future Mac-local/owner-gated execution, but there is no owned function that converts that destination to the Task-7 projection after N4a. Its final `codesign -dvvv --entitlements` occurs before any N4b seal, so it cannot lawfully be the load-bearing N5 S8 source (R2-B12).

## Exact TDD reachability defects

### Task 7

Planned implementation creates:
- retained projection members for code region, Info.plist, CodeResources, structural index, CodeDirectory, Entitlements, DER-Entitlements;
- a separate `elided_digests` mapping for Requirements and CMS.

The test nevertheless indexes `kinds[-2]`, although no -2 `ProjectionMember` exists. Later it references `member` outside a generator expression. Both defects remain after implementation and therefore falsify the author's GREEN-reachability lint.

### Task 8

The P5b negative test embeds the pre-tamper commit SHA but then changes the record's subject to a new commit. The evaluator looks only for the new commit/tree values, so the planned failure cannot occur.

### Task 11

The test constructs `RecordedValue(digest=...)`; the dataclass has no `digest` parameter.

These are deterministic plan-text contradictions; no implementation run is needed to establish them.

## Test arithmetic audit

The plan was independently parsed by Task section using the same *definition* criterion but not the author's reported totals.

Observed declarations:

| Task | New `def test_...` declarations |
|---:|---:|
| 1 | 11 |
| 2 | 8 |
| 3 | 8 |
| 4 | 4 |
| 5 | 9 |
| 6 | 5 |
| 7 | 11 |
| 8 | 6 |
| 9 | 7 |
| 10 | 5 |
| 11 | 9 |
| 12 | 4 |
| 13 | 6 |
| 14 | 7 |
| 15 | 7 |
| 16 | 3 |
| 17 | 7 |
| **Total** | **117** |

Additional checks:
- all 117 names are unique across the frozen plan;
- no `@pytest.mark.parametrize` declaration occurs in the plan;
- no planned fixture is itself double-counted as a test;
- Task 16 modifies an existing test function but the 117 total counts only the three new tests in its newly created file;
- the plan correctly labels `1028 + 117 = 1145` as **nominal**, conditioned on one definition mapping to one collected node and no baseline collection change;
- the plan explicitly makes future pytest collection authoritative and requires reconciliation rather than claiming 1145 as measured future proof.

**PLAN_ARITHMETIC=PASS.**

The arithmetic pass does not imply executable tests: R2-B01/R2-B02/R2-B07 prevent the proposed suite from reaching the nominal passing state.

## Environment / tooling audit

### Portable tasks

Tasks 1-15 and 17 are classified `CHATGPT_PORTABLE_EXECUTABLE`. Their proposed unit-test commands use CPython/pytest, standard-library code, tmp-path Git repositories, and synthetic bytes. Nothing in those commands requires provider/network access, model downloads, protected media, or a live Stage-B run.

### Python / pytest

The plan requires exact CPython 3.11.9 and pytest 8.3.3 and says STOP if the worktree-local environment is absent or mismatched. The Gate-0 lock file at the base contains `pytest==8.3.3`. Environment creation/installation is explicitly outside authorization.

### Git

The Git CLI is a declared prerequisite for object plumbing. The tests create temporary repositories. This is consistent with the portable classification.

### Mac signing/build seam

Task 16 is correctly separated as `MAC_LOCAL_IMPLEMENTATION`, with actual build/sign runtime still separately owner-gated. Its unit tests supply absolute executable shim paths for Swift and codesign, remove the literal `/usr/bin/codesign`, and reject missing/relative command seams. Therefore the **unit test path itself** does not need to reach the real signer.

The problem is not unit-test binary safety; it is the missing/incorrect N4b/N5 handoff (R2-B12).

## Required bounded corrections before another independent plan review

The owner/author need not redesign Revision 7. The corrections can remain bounded to the plan:

1. Repair the three statically unreachable GREEN cases.
2. Complete P3b/P5a/P5b/P11/P20/P24/P25 exactly to the certified predicate definitions.
3. Make S11 schema satisfy P9 and carry `tier1_gate_state`.
4. Replace caller-authored Tier-1 status injection with verifier-owned named row evaluators.
5. Rework row 21 to derive only from retained evidence.
6. Specify the actual N4a destination → N4b bundle reread/projection/seal → N5 post-seal S8 extraction seam.
7. Bind the EvidenceDagRun operations to the stage/substage state and require the Tier-1 reassertion plus P19/P20/P21 at N7.
8. Add falsifiers for these corrections while preserving existing task/file ownership boundaries (or explicitly revise those boundaries if necessary).

Until those are frozen and independently reviewed, the plan is not ready for owner implementation approval.
