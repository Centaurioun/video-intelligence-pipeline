# Root-O SOURCE-AUTH Contract Ordinal Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remove the stale fixed amendment-count assumption from the real SOURCE-AUTH contract test while preserving all manifest/record identity and ordinal-order guarantees.

**Architecture:** This is a test-only remediation. The production verifier and authority records are already correct. The real-manifest contract test must validate the manifest's current amendment set generically rather than hard-code that there are exactly two amendments.

**Tech Stack:** Python, pytest, existing Git-backed SOURCE-AUTH test harness.

**Spec:** Current admin authority at `6f954a59584ae994b33d60cb20c3c7ce5ddd10f6` plus the Codex parallel execution profile.

## Global Constraints

- Software base: `458960a855800ff915a7ab26f7f511f6dcfbf557`.
- Current admin authority: `6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`.
- Writable test path only:
  - `tests/scripts/test_verify_workspace_source_authorization.py`
- No product code, verifier script, schema, config, admin, or canonical-main mutation.
- Preserve every negative contract test and all real-manifest identity checks.
- Do not replace the stale `[1, 2]` assertion with another fixed `[1, 2, 3]` assertion.
- No main merge, Gate promotion, provider/model activity, downloads/install, protected/archive media, production export, destructive Git, or force push.

## Review Focus

- Real manifest may gain additional valid amendments later without requiring a test rewrite.
- Amendment ordinals must remain positive and strictly increasing.
- Manifest entry identity must still match the loaded amendment record.
- Internal base link must still match the manifest-declared base link.
- Negative tests for duplicate/non-monotonic/mismatched amendment metadata must remain effective.

---

### Task 1: Reproduce the stale real-manifest contract failure

**Files:**
- Read/Test: `tests/scripts/test_verify_workspace_source_authorization.py`

- [ ] **Step 1: Pin current admin authority**

Require admin ref resolves exactly to `6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`.

- [ ] **Step 2: Run the exact real SOURCE-AUTH contract suite before edit**

Expected:
- 66 passed;
- exactly 1 failure;
- failure is `test_real_amendment_records_match_manifest_identity`;
- observed amendment ordinals are `[1, 2, 3]`;
- failure is caused by the final stale assertion `seen == [1, 2]`.

Any different failure set: STOP and debug before editing.

### Task 2: Remove only the stale cardinality assumption

**Files:**
- Modify: `tests/scripts/test_verify_workspace_source_authorization.py`

- [ ] **Step 1: Preserve the existing per-entry real-manifest assertions**

Do not weaken:
- schema/type/status checks;
- non-empty record_id;
- integer ordinal >= 1;
- strictly increasing ordinal order;
- manifest/record record_id equality;
- manifest/record ordinal equality;
- internal/base-link equality.

- [ ] **Step 2: Replace/remove the fixed two-amendment assertion**

Do not hard-code three amendments.

The test must accept any non-empty real amendment sequence that satisfies the existing generic identity/order checks.

A concise explanatory comment may state that amendment cardinality is authority-data-driven and therefore intentionally not fixed by this test.

- [ ] **Step 3: Keep synthetic ordinal tests untouched**

The dedicated fixture tests for:
- duplicate ordinals;
- non-monotonic ordinals;
- manifest/record ordinal mismatch;
- missing ordinal;
- accepted `[1, 2]` fixture

must remain unchanged.

### Task 3: Verify the contract remains strong

**Files:** No additional writes.

- [ ] **Step 1: Run the formerly failing real-manifest node**

Expected: PASS.

- [ ] **Step 2: Run the complete SOURCE-AUTH contract suite**

Expected: 67 passed, 0 failed.

- [ ] **Step 3: Run focused negative ordinal tests**

Require every duplicate/non-monotonic/mismatch/missing-ordinal negative control still passes as a test of refusal behavior.

- [ ] **Step 4: Run workspace SOURCE-AUTH runtime proof under the R1 identity**

Using current admin authority:
- current-root identity resolves;
- unauthorized-count=0;
- no SOURCE-AUTH DENY.

This closes the R1 verification blocker but does not relabel or modify R1 product code.

### Task 4: Review and durability

- [ ] **Step 1: Use fresh sub-agents in parallel**

At minimum, when the harness supports it:
- one fresh read-only agent checks test intent and whether removing the fixed count weakens the contract;
- one fresh read-only agent checks admin-manifest amendment semantics/current ordinals;
- one fresh reviewer checks the final one-file diff.

Do not create duplicate implementations.

- [ ] **Step 2: Audit diff**

Exactly one product/test path may change:
`tests/scripts/test_verify_workspace_source_authorization.py`

plus this root's exact evidence paths.

- [ ] **Step 3: Push non-force and fetch back**

Require local == remote.

- [ ] **Step 4: Terminal state**

Success:
`ROOT_O_SOURCE_AUTH_CONTRACT_ORDINAL_REMEDIATION_COMPLETE`

Otherwise preserve evidence and return the exact blocker.
