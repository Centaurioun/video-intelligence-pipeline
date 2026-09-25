# Root N — Blocker Adjudication and Bounded Continuation Design

**Status:** PROPOSED OWNER AMENDMENT — NOT YET AUTHORIZED  
**Date:** 2026-09-26  
**Root-N remote head independently observed:** `c14e17c5a55095f7106512f9e182c10a87692b38`  
**Software integration candidate:** `d0548b6a39c37e62e692394c3b6ec07bc4df449e`  
**Root-N admin authority head:** `da477b047d6e3904437479ba4772fbff6581c54d`  
**Canonical main independently observed:** `72c71b7474968fa2dc88ecf9145489226a4cc986`

This record adjudicates the reported Root-N blocker without authorizing any new mutation. It preserves the blocked state until the owner explicitly approves the bounded amendment below.

## 1. Current disposition

Root N is **not complete** under the approved implementation plan.

The correct current terminal state remains:

```text
BLOCKED_AUTHORITY_SCOPE
```

The Root-N branch is remotely durable, and the product candidate is separately identifiable, but mandatory certification is not complete.

Three owner-attention items exist:

1. `PROB-ROOT-N-002`: the exact whole-tree command in Task 9 Step 5 cannot collect the accepted test roots under pytest's default import mode.
2. `PROB-ROOT-N-001`: four `tests/vip_fvs` failures are inherited from Root I, but the approved Root-N plan still requires the final VIP-FVS suite to have zero failures.
3. Two Gate-3 test files were changed outside the exact Root-N task-packet write set as consequential assertion corrections for the owner-authorized coordinator repair.

## 2. Independent verification of durable state

Independent repository inspection confirms:

- Root-N remote head: `c14e17c5a55095f7106512f9e182c10a87692b38`.
- Admin branch head: `da477b047d6e3904437479ba4772fbff6581c54d`.
- Canonical main remains `72c71b7474968fa2dc88ecf9145489226a4cc986`.
- `d0548b6a...` → current Root-N head changes only Root-N verification/handoff evidence.
- Pre-repair union `e346ebce...` → candidate `d0548b6a...` contains the approved product repairs plus Root-N tests/evidence and the two additional Gate-3 assertion-correction files named below.

The current task packet authorizes exactly these Root-N test mutations:

```text
tests/vip_fvs/unit/test_root_n_real_source_binding_bridge.py
tests/gate3/test_receipt_authoritative_subject_binding.py
tests/gate3/test_receipt_honest_path_preservation.py
```

It does **not** authorize:

```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
tests/vip_fvs/adversarial/test_local_semantic_identity.py
```

## 3. A-prime consequential assertion corrections

The two out-of-scope Gate-3 files are:

```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
```

Independent commit inspection shows their changes are test-only expectation corrections caused directly by the already-authorized coordinator delta:

```python
authoritative_subject_record=authoritative
```

The changed assertions replace the historical Root-M premise "coordinator is unwired / SUBJECT_AUTHORITY_NOT_BOUND" with the Root-N-approved post-repair state:

- CFR honest slice becomes claimable;
- VFR remains nonclaimable on its pre-existing candidate-identity/discriminating axis;
- no receipt/A-prime product contract is weakened;
- the functional prototype remains the separate diagnostic-only/unwired caller.

### Ruling

The changes are **technically consistent with the owner-approved Root-N design**, but they were outside the exact task-packet write authority at the time they were made.

Recommended owner action:

```text
RATIFY_EXACT_EXISTING_DIFFS_ONLY
```

for those two files.

Ratification must be explicit and recorded. It must not be rewritten as if the paths were authorized beforehand.

No additional change to those files is authorized by this proposed ruling.

## 4. PROB-ROOT-N-001 — stale SampleTarget test literal

Independent source inspection confirms:

`tests/vip_fvs/adversarial/test_local_semantic_identity.py` currently constructs:

```python
SampleTarget(..., "VALID", "SUCCEEDED", "frame_0")
```

where the Root-I frozen temporal vocabulary uses:

```text
pts_status      = VALID
coverage_status = SELECTED
```

and `embed_windows` accepts a sample only when:

```python
row.coverage_status == "SELECTED"
```

The test's later assertion that the representation stage itself is `"SUCCEEDED"` remains correct. The stale value is only the positional **coverage_status** fixture literal.

### Ruling

Under the approved Root-N plan this cannot be classified non-blocking, because Task 9 requires the final `tests/vip_fvs` suite to have zero failures.

Recommended narrow repair authority:

```text
tests/vip_fvs/adversarial/test_local_semantic_identity.py
```

with one semantic correction only:

```diff
- SampleTarget(..., "VALID", "SUCCEEDED", "frame_0")
+ SampleTarget(..., "VALID", "SELECTED",  "frame_0")
```

No product code change is authorized for PROB-ROOT-N-001.

The required TDD proof is:

1. preserve the already-recorded four-failure reproduction;
2. apply only the stale fixture-literal correction;
3. run the affected test module;
4. run full `tests/vip_fvs`;
5. require zero failures before final certification.

## 5. PROB-ROOT-N-002 — root cause accepted, proposed file-repair claim rejected as premature

The reported root cause is independently consistent with the repository:

- `tests/gate1/conftest.py` exists and is an otherwise empty Gate-1 conftest;
- `experiments/persistent_local_index/tests/conftest.py` contains fixture helpers;
- five experiment test modules use explicit bare imports such as `from conftest import make_image_embedder`;
- `tests/gate1/unit/test_artifacts.py` and `tests/gate2/unit/test_artifacts.py` share the same basename;
- the test roots are not conventional packages.

Pytest's documented default `prepend` mode requires unique standalone test-module basenames. `--import-mode=importlib` removes that basename requirement but does not make arbitrary test utility modules importable unless they are already on `sys.path`.

### Independent minimal reproducer

A local minimal pytest reproducer matching the repository structure produced:

```text
default mode:
  duplicate test_artifacts import mismatch
  + wrong/bare conftest import
  => collection failure

--import-mode=importlib with original PYTHONPATH:
  duplicate basename resolved
  but bare from conftest import ... not importable
  => collection failure

--import-mode=importlib
+ experiment test directory explicitly on PYTHONPATH:
  => 3 passed
```

Therefore the claim that package `__init__.py` or conftest file edits are necessarily required is **not established**.

### Preferred minimal hypothesis

Before authorizing any test-infrastructure file mutation, test this exact no-write whole-tree command on the current Root-N candidate:

```bash
PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. \
  /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest \
  --import-mode=importlib \
  tests/ experiments/persistent_local_index/tests \
  -q -p no:cacheprovider \
  --ignore=experiments/persistent_local_index/tests/test_embedding.py
```

Expected diagnostic result **before** the PROB-ROOT-N-001 fixture correction:

- collection succeeds;
- no duplicate-basename error;
- no `ModuleNotFoundError: conftest`;
- the only expected remaining failures are the four already-known `PROB-ROOT-N-001` nodes.

If collection still fails or new failures appear, STOP and return to systematic debugging. Do not edit conftests or add package files automatically.

If the command behaves as predicted, after the one-line PROB-ROOT-N-001 test-fixture correction the same combined command becomes the amended Task 9 Step 5 proof.

## 6. Why command amendment is preferred over package/test-infrastructure mutation

The command-only approach:

- changes no product code;
- changes no accepted builder file;
- preserves each accepted test root byte-for-byte;
- solves duplicate test-module names through pytest's purpose-built importlib mode;
- makes the experiment suite's intentionally bare `conftest` utility import visible by explicit `PYTHONPATH`;
- avoids creating a new repository-wide test-package architecture during Root N.

This is narrower than adding `__init__.py` throughout multiple test roots or rewriting conftest imports.

Therefore no conftest/package write expansion should be authorized unless the command-only hypothesis fails on the actual Root-N candidate.

## 7. Proposed bounded authority amendment

If owner-approved, create an additive Root-N authority amendment on the admin branch that records the historical violation honestly and extends the exact test-write set only by:

```text
tests/gate3/test_aprime_honest_path.py
tests/gate3/test_third_continuation_honest_path.py
tests/vip_fvs/adversarial/test_local_semantic_identity.py
```

Semantics:

1. The first two paths are **ratification of the exact existing d0548b6a test-only diffs** caused by the approved coordinator repair.
2. The third path permits only the stale `coverage_status` fixture correction required to restore the frozen Root-I vocabulary.
3. No product write-set expansion.
4. No `conftest.py` write authority.
5. No package `__init__.py` write authority.
6. No verifier mutation.
7. No canonical-main mutation.
8. No provider/model/protected-media/production/Gate-promotion expansion.

The amended plan also replaces Task 9 Step 5's exact pytest invocation with the command in §5, contingent on a read-only diagnostic run proving the hypothesis first.

## 8. Continuation verification

After the bounded amendment, the continuation must:

1. independently reverify Root-N remote/admin/main refs;
2. perform the no-write alternative-command diagnostic first;
3. stop if the import hypothesis fails;
4. create the additive admin authority amendment and update the Root-N exact task packet;
5. preserve/ratify the two existing Gate-3 diffs without silently rewriting history;
6. reproduce the four PROB-ROOT-N-001 failures;
7. change only `coverage_status="SUCCEEDED"` → `"SELECTED"` in the stale test fixture;
8. prove the affected module GREEN;
9. prove full `tests/vip_fvs` GREEN;
10. run the amended whole-tree combined invocation and require zero failures/errors;
11. rerun the complete Root-N final certification battery from Task 9 on the new exact candidate SHA;
12. re-prove K digest, Root-G 132, SOURCE-AUTH, protected/read-only diff, changed-path scope, canonical main, and remote durability;
13. issue a new Root-N handoff with a terminal success state only if every mandatory proof is present.

Root O remains forbidden until that closure is accepted.

## 9. Owner decision requested

Recommended amendment:

```text
ROOT_N_BOUNDED_CERTIFICATION_AMENDMENT

RATIFY_EXISTING_TEST_DIFFS:
  tests/gate3/test_aprime_honest_path.py
  tests/gate3/test_third_continuation_honest_path.py

AUTHORIZE_ONE_NEW_TEST_FIX:
  tests/vip_fvs/adversarial/test_local_semantic_identity.py
  change: coverage_status "SUCCEEDED" -> "SELECTED" only

AMEND_WHOLE_TREE_PROOF_COMMAND:
  use --import-mode=importlib
  add experiments/persistent_local_index/tests to PYTHONPATH
  no conftest edits
  no package __init__.py additions unless this command is falsified on the real candidate

PRODUCT_SCOPE_EXPANSION = NONE
CANONICAL_MAIN_MUTATION = NO
ROOT_O = NOT_AUTHORIZED
```

Until the owner explicitly approves this amendment, Root N remains durably blocked at `BLOCKED_AUTHORITY_SCOPE`.
