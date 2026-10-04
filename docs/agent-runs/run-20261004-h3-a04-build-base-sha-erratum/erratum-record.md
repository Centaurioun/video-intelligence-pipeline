# H3-A04 Build Evidence Base SHA Erratum Record

- **Task ID:** `H3-A04`
- **Task Name:** `H3-A04-BUILD-EVIDENCE-BASE-SHA-ERRATUM-20261004`
- **Erratum Type:** Forward-only metadata reconciliation of candidate base SHA
- **Status:** `ERRATUM_DURABLE_VERIFIED`
- **Source Branch:** `codex/h3-a04-v102-build-resume-20261004`
- **Source Branch HEAD:** `191af2aa963686e26b12ebf624493e002e8ab6be`
- **Erratum Branch:** `codex/h3-a04-build-base-sha-erratum-20261004`
- **Date:** 2026-10-04

---

## 1. Executive Summary

During verification of the H3-A04 build artifacts, a discrepancy was detected in the recorded `base_sha` metadata within `.orchestration/remaining-work/runs/H3-A04/build-evidence.json` and `.orchestration/remaining-work/runs/H3-A04/handoff.json`.

Specifically, those evidence files record:
```text
"base_sha": "f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b"
```

Inspection of the Git object store reveals that object `f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b` does not exist (`git cat-file: could not get object info`). Instead, the exact, true Git parent of the product candidate commit `56e6b975840a067c9ee66e15086d24d1a660d78e` is:
```text
f688cd74a6a2614dcac4d3199ad70c5586618155
```

This commit is the two-parent dependency materialization merge commit:
`"Merge commit 'e37cdf509823add860fa2eb0d64b68a94ee1fba1' into codex/h3-a04-v102-build-resume-20261004"` combining canonical main `0f5b2c22965870578a4f57bd5fdcf84569c07a89` and the H3-A03 candidate dependency `e37cdf509823add860fa2eb0d64b68a94ee1fba1` with clean merge tree `0852d51ced8c7876a88425c1cbbbb131e21c26b3`.

This erratum establishes the immutable, forward-only record of this correction without altering historical evidence files.

---

## 2. Affected Historical Evidence Files

The historical evidence files created at branch HEAD `191af2aa963686e26b12ebf624493e002e8ab6be` are preserved unchanged in accordance with repository audit protocols:

| File Path | Immutable Git Blob ID | Defect Observed |
|---|---|---|
| `.orchestration/remaining-work/runs/H3-A04/build-evidence.json` | `c25cbfc0ae7cfd377683cf9786689664e3f7a2f7` | `"base_sha": "f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b"` (transcription error) |
| `.orchestration/remaining-work/runs/H3-A04/handoff.json` | `701d249799929b2d10a4adc3afad3f46aedc3938` | `"base_sha": "f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b"` (transcription error) |
| `.orchestration/remaining-work/runs/H3-A04/feature-review.json` | `a16648db290c463cce330539b53640c4f9584800` | `"base_sha": "f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b"` |
| `.orchestration/remaining-work/runs/H3-A04/h4-evidence.json` | `d2749fcc73c16eaaf7b6ffe28a1b807cbed0a328` | `"base_sha": "f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b"` |

Historical preservation policy:
**NO historical files are amended, rewritten, or deleted.**

---

## 3. Git Object Evidence & Parentage Verification

### 3.1 Nonexistence of Erroneous Object
```bash
$ git cat-file -t f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b
fatal: git cat-file: could not get object info
```

### 3.2 Product Candidate Commit Object
```bash
$ git cat-file -p 56e6b975840a067c9ee66e15086d24d1a660d78e
tree ec8b12370f72d1dce351860e612614304987fb50
parent f688cd74a6a2614dcac4d3199ad70c5586618155
author Centaurioun <86323645+Centaurioun@users.noreply.github.com> 1791084893 +0300
committer Centaurioun <86323645+Centaurioun@users.noreply.github.com> 1791084893 +0300

feat(gate0): attach verified N4A seal handoff (H3-A04)
```

- **Candidate Commit SHA:** `56e6b975840a067c9ee66e15086d24d1a660d78e`
- **Candidate Tree SHA:** `ec8b12370f72d1dce351860e612614304987fb50`
- **Actual Git Parent:** `f688cd74a6a2614dcac4d3199ad70c5586618155`

### 3.3 True Parent Commit Object (Dependency Materialization Merge)
```bash
$ git cat-file -p f688cd74a6a2614dcac4d3199ad70c5586618155
tree 0852d51ced8c7876a88425c1cbbbb131e21c26b3
parent 0f5b2c22965870578a4f57bd5fdcf84569c07a89
parent e37cdf509823add860fa2eb0d64b68a94ee1fba1
author Centaurioun <86323645+Centaurioun@users.noreply.github.com> 1791084069 +0300
committer Centaurioun <86323645+Centaurioun@users.noreply.github.com> 1791084069 +0300

Merge commit 'e37cdf509823add860fa2eb0d64b68a94ee1fba1' into codex/h3-a04-v102-build-resume-20261004
```

- **Tree:** `0852d51ced8c7876a88425c1cbbbb131e21c26b3` (exactly matches `computed_merge_tree` in `build-evidence.json` line 10)
- **Parent 1 (Canonical Main):** `0f5b2c22965870578a4f57bd5fdcf84569c07a89`
- **Parent 2 (A03 Dependency):** `e37cdf509823add860fa2eb0d64b68a94ee1fba1`

### 3.4 Authority HEAD and Dependency Alignment
- **Exact Authority HEAD:** `53bea4feb3b64ab009b1ccfce5ad8167ff838018`
  - Tree: `f041fe52a74ea50f1ba8c5e81dcdc27c6f8b4dbd`
  - Branch: `codex/h3-a04-v102-one-path-authority-reconciliation-20261004`
- **Exact A03 Dependency Candidate:** `e37cdf509823add860fa2eb0d64b68a94ee1fba1`
  - Tree: `01a17a500283c5f50f3545aba02ff3df49a064f2`

---

## 4. Invariance & Lineage Proofs

### 4.1 Proof that Product Candidate Source Bytes are Unchanged
Comparison between product candidate `56e6b975840a067c9ee66e15086d24d1a660d78e` and branch HEAD `191af2aa963686e26b12ebf624493e002e8ab6be`:

```bash
$ git diff 56e6b975840a067c9ee66e15086d24d1a660d78e 191af2aa963686e26b12ebf624493e002e8ab6be -- ':!.orchestration/remaining-work/runs/H3-A04'
# Output: (empty - exit code 0)
```

Exact blob verification on product and test files:
- `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`:
  - Candidate: `2f4155ea8ee1e399ea9769b9fcbea4edcac42c5b`
  - Branch HEAD: `2f4155ea8ee1e399ea9769b9fcbea4edcac42c5b`
  - Match: **IDENTICAL**
- `src/gate0/feasibility/macos_stage_b_evidence_constants.py`:
  - Candidate: `2147f3b879c101a58202fc403d9e380cb72d7bf2`
  - Branch HEAD: `2147f3b879c101a58202fc403d9e380cb72d7bf2`
  - Match: **IDENTICAL**
- `tests/gate0/unit/evidence_dag_interface_manifest.py`:
  - Candidate: `89aeef455d55fc84cb085fcdf82d0770185f6666`
  - Branch HEAD: `89aeef455d55fc84cb085fcdf82d0770185f6666`
  - Match: **IDENTICAL**
- `tests/gate0/unit/test_evidence_boundary.py`:
  - Candidate: `dc27a2c8be70cf3ce53062b92d5e60f0aa872b46`
  - Branch HEAD: `dc27a2c8be70cf3ce53062b92d5e60f0aa872b46`
  - Match: **IDENTICAL**

### 4.2 Proof that Branch HEAD is One Evidence-Only Commit After Product Candidate
```bash
$ git log --oneline 56e6b975840a067c9ee66e15086d24d1a660d78e..191af2aa963686e26b12ebf624493e002e8ab6be
191af2aa docs(h3-a04): record H3-A04 BUILD_GREEN candidate evidence and feature review
```

Git diff name-status:
```text
A .orchestration/remaining-work/runs/H3-A04/build-evidence.json
A .orchestration/remaining-work/runs/H3-A04/canonical-launch-reconciliation-001.json
A .orchestration/remaining-work/runs/H3-A04/canonical-main-dependency-materialization-reconciliation-001.json
A .orchestration/remaining-work/runs/H3-A04/dependency-materialization-reconciliation.json
A .orchestration/remaining-work/runs/H3-A04/feature-review.json
A .orchestration/remaining-work/runs/H3-A04/h4-evidence.json
A .orchestration/remaining-work/runs/H3-A04/handoff.json
```
All added files are strictly metadata and orchestration evidence records under `.orchestration/remaining-work/runs/H3-A04/`. No source or test bytes were modified.

---

## 5. Test Verification Record

All tests run cleanly against the worktree:
1. **Python Compilation:**
   ```bash
   python3 -m compileall -q src tests
   # Exit code: 0
   ```
2. **Focused Frozen-Core Tests:**
   ```bash
   PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py -k '...'
   # 5 passed, 129 deselected in 1.46s
   ```
3. **Boundary Suite:**
   ```bash
   PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_boundary.py
   # 134 passed in 12.84s
   ```
4. **Git Diff Syntax/Whitespace Check:**
   ```bash
   git diff --check
   # Exit code: 0
   ```

---

## 6. Disposition & Guidance for Downstream VERIFY / Controller Adoption

1. **BUILD_GREEN Verdict Remains Valid:**
   The product candidate `56e6b975840a067c9ee66e15086d24d1a660d78e` was legitimately built upon parent `f688cd74a6a2614dcac4d3199ad70c5586618155` with merge tree `0852d51ced8c7876a88425c1cbbbb131e21c26b3`. All implementation contracts and tests pass.
2. **VERIFY / Reviewer Guidance:**
   Independent reviewers and automated verification workflows must check ancestry against the actual parent `f688cd74a6a2614dcac4d3199ad70c5586618155`, not the erroneous literal `f688cd748722b5aa5ab9122fb74bbbbd8cfdf46b`.
3. **Controller Adoption:**
   When integrating candidate `56e6b975840a067c9ee66e15086d24d1a660d78e`, the controller must consume this erratum to resolve the parentage and reconcile the base SHA.
4. **Historical File Integrity:**
   No retroactive rewrite or force-push is performed. Historical records remain as written.
