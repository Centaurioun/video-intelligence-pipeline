# Code Review: G01-TASK09-PROBLEM-001 Evidence Binding Bounded Repair

- **Task**: `G01-TASK09-PROBLEM-001-EVIDENCE-BINDING-BOUNDED-REPAIR`
- **Base Commit**: `cd3f5febff3bfaf2cb0aefe58bd13aa77710c3d9`
- **Reviewer**: Independent Code Reviewer
- **Status**: `PASS_NO_REMAINING_FINDINGS`

---

## 1. Review Scope & Boundary Verification

### Touched Paths
- `scripts/remaining_work_convergence.py`
- `tests/scripts/test_remaining_work_convergence.py`
- `tests/scripts/test_remaining_work_convergence_consumer.py`

### Task 8 Paths Confinement
Confirmed **ZERO** touches to Task 8 owned paths:
- `scripts/preflight-remaining-work-launch.py`: UNTOUCHED
- `tests/scripts/test_preflight_remaining_work_launch.py`: UNTOUCHED
- `.orchestration/remaining-work/CONTROLLER_START_HERE.md`: UNTOUCHED

### Core & Product Confinement
- Atlas specifications/plans: UNTOUCHED
- Frozen Cores: UNTOUCHED
- Real G01 matrix artifact: UNTOUCHED (zero real matrix generated)
- Root candidate commits/trees: UNTOUCHED
- Product/runtime code: UNTOUCHED

---

## 2. Attack Vector Verification & Analysis

The reviewer evaluated the semantic verifier (`scripts/remaining_work_convergence.py::_verify_candidate_bindings`) against each specific bypass vector:

### Vector 1: Same-ID Problem Substitution
- **Attack Scenario**: An attacker mutates a Problem record's state, summary, or classification while keeping `problem_id`, `task_id`, and `candidate_generation` identical. The attacker commits the modified Problem as a new git blob and updates the matrix reference/digest. The terminal receipt is left unmodified.
- **Verification**: `_verify_receipt_evidence_collection` inspects the candidate receipt's `problems` collection and cross-binds each entry's `sha256` and `ref` to the candidate's `problems` entry. Because the receipt recorded the original immutable digest/ref, the candidate's substituted digest fails closed with `PROBLEM_EVIDENCE_MISMATCH`.
- **Regression**: Covered by `test_same_identity_problem_state_substitution_is_refused_by_receipt_binding`.

### Vector 2: Same-ID Contract Delta Substitution
- **Attack Scenario**: Mutating contract-delta payload (`contract_id`, `status`, `summary`, `disposition`) while retaining `delta_id`, `task_id`, and `candidate_generation`. Substituted as a new git blob and pointed to by the matrix.
- **Verification**: `_verify_receipt_evidence_collection` checks `deltas` / `contract_deltas`. The receipt's recorded digest/ref does not match the substituted blob's digest/ref, failing closed with `DELTA_EVIDENCE_MISMATCH`.
- **Regression**: Covered by `test_same_identity_contract_delta_state_substitution_is_refused_by_receipt_binding`.

### Vector 3: Changed Semantic State with Fresh Correct Digest
- **Attack Scenario**: Rather than corrupting the digest, the attacker provides a cryptographically correct SHA-256 for the newly forged blob so that self-consistency checks (`_binding_json`) pass.
- **Verification**: Previously, `_verify_candidate_bindings` checked only that `problem_doc` matched `problem_id`, `task_id`, `candidate_generation`, and that the blob's digest matched the matrix entry. Now, the candidate terminal receipt acts as the authoritative immutable witness. A newly forged blob with a correct digest fails closed because the receipt does not attest to that SHA-256.

### Vector 4: Candidate Generation Replay
- **Attack Scenario**: Replaying an older or different generation's Problem, contract-delta, or receipt into the current candidate.
- **Verification**:
  1. Receipt generation must match `candidate["candidate_generation"]`.
  2. Each Problem and delta payload generation must match `candidate["candidate_generation"]`.
  3. Consumer verification checks matrix generation against requested generation (`test_valid_matrix_for_another_generation_is_rejected_against_requested_generation`).
  Any mismatch fails closed as `CANDIDATE_GENERATION_MISMATCH`.

### Vector 5: Path / Ref Replacement
- **Attack Scenario**: Pointing the matrix Problem/delta reference to an alternate path or external ref while retaining matching content/digest.
- **Verification**: `_verify_receipt_evidence_collection` verifies `rec_item.get("ref") == cand_item["ref"]` when `ref` is present in the receipt. Tampering with the ref fails closed with `PROBLEM_EVIDENCE_MISMATCH` / `DELTA_EVIDENCE_MISMATCH`.

### Vector 6: Receipt Unchanged Attack vs Receipt Mutation Attack
- **Attack Scenario**:
  - If receipt is unchanged: state substitution of Problem/delta is rejected by receipt binding.
  - If receipt is omitted: `_verify_receipt_evidence_collection` refuses because candidate items are present without receipt binding (`test_receipt_missing_problem_evidence_collection_is_refused_when_problems_present`).
  - If receipt contains unanchored entries (no sha256 or ref): refused (`test_receipt_problem_entry_without_ref_or_sha_is_refused`).
  - If receipt itself is mutated: receipt is referenced by `candidate["evidence_refs"]`, and the terminal receipt SHA-256 is checked against git tree/blob. Any change to the receipt changes the commit's tree SHA, which invalidates the signed/recorded `candidate_sha` and `tree_sha`.

---

## 3. Test Suite & Verification Results

1. **Focused Regressions**:
   - `test_same_identity_problem_state_substitution_is_refused_by_receipt_binding` -> PASS
   - `test_same_identity_contract_delta_state_substitution_is_refused_by_receipt_binding` -> PASS
   - `test_receipt_missing_problem_evidence_collection_is_refused_when_problems_present` -> PASS
   - `test_receipt_missing_delta_evidence_collection_is_refused_when_deltas_present` -> PASS
   - `test_receipt_problem_entry_without_ref_or_sha_is_refused` -> PASS

2. **Full Convergence Test Suite**:
   - Total: 168 passed in 214.48s with real `jsonschema.Draft202012Validator`.
   - Files:
     - `tests/scripts/test_convergence_matrix_schema.py`
     - `tests/scripts/test_remaining_work_convergence_canonical.py`
     - `tests/scripts/test_remaining_work_convergence_git.py`
     - `tests/scripts/test_remaining_work_convergence.py`
     - `tests/scripts/test_remaining_work_convergence_pairs.py`
     - `tests/scripts/test_create_remaining_work_convergence.py`
     - `tests/scripts/test_verify_remaining_work_convergence_cli.py`
     - `tests/scripts/test_remaining_work_convergence_consumer.py`

3. **Atlas Regression**:
   - `tests/scripts/test_verify_remaining_work_atlas.py` -> 50 passed in 5.10s.
   - CLI verification `ATLAS-VERIFY` -> status=PASS.

4. **Static Quality**:
   - `python3 -m compileall -q`: clean.
   - `git diff --check`: clean.
   - `gitleaks`: 0 leaks detected.

---

## 4. Review Disposition

**Disposition**: `ACCEPT`
The repair is strictly bounded, adheres to approved specifications without introducing unauthorized contract extensions, and makes same-identity Problem/delta state substitution fail closed.
