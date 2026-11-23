# G3.2.1 Cross-Gate Corpus Separation: Reference Baseline Verification Receipt

**Document ID:** `docs/agent-runs/2026-10-27-teamwork-g3-321/03-reference-baseline-receipt.md`
**Goal Reference:** G3.2.1 — Cross-Gate Corpus Separation Baseline Verification
**Base Commit:** Canonical `main` (`e98660b32078ac163b7b74655651bc55ad8315d3`)
**Worktree Path:** `.worktrees/g3-321-corpus-separation-20261027`
**Execution Timestamp:** `2026-10-27T12:34:00Z`
**Overall Result:** **PASS (92 passed, 0 failed, 0 skipped in 0.24s)**

---

## 1. Execution Environment & Configuration

All reference test executions were conducted directly inside the clean isolated worktree anchored to canonical `main`:

- **Operating System:** macOS (Darwin 24.6.0, arm64)
- **Python Version:** Python 3.14.9
- **Pytest Version:** pytest 8.3.3, pluggy 1.6.0
- **Virtual Environment:** `/Users/yusuf/Repos/video-intelligence-pipeline/.venv`
- **Environment Flags:** `PYTHONPATH=src:experiments`
  *(Note: Supplying `experiments` on `PYTHONPATH` is mandatory because `vip_fvs.semantic_index` imports `persistent_local_index` located in `experiments/persistent_local_index/`)*.
- **Git Commit:** `e98660b32078ac163b7b74655651bc55ad8315d3` (`origin/main`)
- **Git Tree Cleanliness:** Clean worktree (`git status` reported `nothing to commit, working tree clean` prior to documentation creation).

---

## 2. Summary of Reference Test Suites

| Suite # | Test File Path | Tests Passed | Duration | Key Architectural Mechanism Verified |
|---|---|---|---|---|
| 1 | `tests/gate0/unit/test_split_labels.py` | 30 | 0.03s | Transitive `relation_components` grouping, `freeze_relation_split` zero-leakage enforcement (`LEAKAGE_DETECTED`), post-freeze invalidation, query blinding. |
| 2 | `tests/gate0/integration/test_inventory_policy.py` | 9 | 0.02s | Source byte preservation, `PolicyDecision` authentication, fail-closed revocation, atomic inventory commit. |
| 3 | `tests/vip_fvs/unit/test_source_adapter.py` | 16 | 0.10s | Canonical `MultiSourceManifest` serialization, `manifest_digest` computation, duplicate ID/locator rejection, destination anti-aliasing. |
| 4 | `tests/vip_fvs/unit/test_pilot_authorization.py` | 26 | 0.07s | Fail-closed pilot and prepare authorization, non-content path/scope verification prior to source byte hashing. |
| 5 | `tests/vip_fvs/unit/test_source_snapshot.py` | 11 | 0.07s | Digest-bound private store capture (modes `0o400`/`0o700`), symlink rejection, quota enforcement, consume re-validation. |
| **TOTAL** | **5 Test Suites** | **92** | **0.24s** | **Full Baseline Regression Protection Verified** |

---

## 3. Verbatim Execution Evidence

### 3.1 Suite 1: `tests/gate0/unit/test_split_labels.py` (30 Tests)

```text
$ cd .worktrees/g3-321-corpus-separation-20261027
$ PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest tests/gate0/unit/test_split_labels.py
============================= test session starts ==============================
platform darwin -- Python 3.14.9, pytest-8.3.3, pluggy-1.6.0
rootdir: /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-321-corpus-separation-20261027
collecting ... collected 30 items

tests/gate0/unit/test_split_labels.py ..............................     [100%]

============================== 30 passed in 0.03s ==============================
```

**Architectural Takeaway:** Confirms that `gate0.split.relation_components` accurately computes transitive connected components over arbitrary revision IDs and undirected edges using union-find, proving it is directly reusable for cross-gate transitive relation clustering without modification.

---

### 3.2 Suite 2: `tests/gate0/integration/test_inventory_policy.py` (9 Tests)

```text
$ cd .worktrees/g3-321-corpus-separation-20261027
$ PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest tests/gate0/integration/test_inventory_policy.py
============================= test session starts ==============================
platform darwin -- Python 3.14.9, pytest-8.3.3, pluggy-1.6.0
rootdir: /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-321-corpus-separation-20261027
collecting ... collected 9 items

tests/gate0/integration/test_inventory_policy.py .........               [100%]

============================== 9 passed in 0.02s ===============================
```

**Architectural Takeaway:** Confirms source byte immutability (`source.read_bytes() == before`), fail-closed behavior on expired authorization, and canonical inventory record digest generation.

---

### 3.3 Suite 3: `tests/vip_fvs/unit/test_source_adapter.py` (16 Tests)

```text
$ cd .worktrees/g3-321-corpus-separation-20261027
$ PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest tests/vip_fvs/unit/test_source_adapter.py
============================= test session starts ==============================
platform darwin -- Python 3.14.9, pytest-8.3.3, pluggy-1.6.0
rootdir: /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-321-corpus-separation-20261027
collecting ... collected 16 items

tests/vip_fvs/unit/test_source_adapter.py ................               [100%]

============================== 16 passed in 0.10s ==============================
```

**Architectural Takeaway:** Confirms `MultiSourceManifest` enforces canonical lexicographical sorting, distinct logical `revision_id` vs content `source_sha256`, compute-and-bind of `manifest_digest`, and refusal to overwrite source or hard-link aliases.

---

### 3.4 Suite 4: `tests/vip_fvs/unit/test_pilot_authorization.py` (26 Tests)

```text
$ cd .worktrees/g3-321-corpus-separation-20261027
$ PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest tests/vip_fvs/unit/test_pilot_authorization.py
============================= test session starts ==============================
platform darwin -- Python 3.14.9, pytest-8.3.3, pluggy-1.6.0
rootdir: /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-321-corpus-separation-20261027
collecting ... collected 26 items

tests/vip_fvs/unit/test_pilot_authorization.py ......................... [ 96%]
.                                                                        [100%]

============================== 26 passed in 0.07s ==============================
```

**Architectural Takeaway:** Confirms fail-closed authorization discipline: `require_pilot_authorization` and `require_prepare_authorization` validate scope, permissions, roots, and metadata strictly before touching source media bytes.

---

### 3.5 Suite 5: `tests/vip_fvs/unit/test_source_snapshot.py` (11 Tests)

```text
$ cd .worktrees/g3-321-corpus-separation-20261027
$ PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest tests/vip_fvs/unit/test_source_snapshot.py
============================= test session starts ==============================
platform darwin -- Python 3.14.9, pytest-8.3.3, pluggy-1.6.0
rootdir: /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-321-corpus-separation-20261027
collecting ... collected 11 items

tests/vip_fvs/unit/test_source_snapshot.py ...........                   [100%]

============================== 11 passed in 0.07s ==============================
```

**Architectural Takeaway:** Confirms private, mode-protected snapshot storage (`0o400` files, `0o700` dirs), strict regular-file checks (no symlinks), finite quotas, and digest re-validation upon consuming from store.

---

### 3.6 Combined All-In-One Execution (92 Tests)

```text
$ cd .worktrees/g3-321-corpus-separation-20261027
$ PYTHONPATH=src:experiments /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/pytest \
    tests/gate0/unit/test_split_labels.py \
    tests/gate0/integration/test_inventory_policy.py \
    tests/vip_fvs/unit/test_source_adapter.py \
    tests/vip_fvs/unit/test_pilot_authorization.py \
    tests/vip_fvs/unit/test_source_snapshot.py
============================= test session starts ==============================
platform darwin -- Python 3.14.9, pytest-8.3.3, pluggy-1.6.0
rootdir: /Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/g3-321-corpus-separation-20261027
collecting ... collected 92 items

tests/gate0/unit/test_split_labels.py ..............................     [ 32%]
tests/gate0/integration/test_inventory_policy.py .........               [ 42%]
tests/vip_fvs/unit/test_source_adapter.py ................               [ 59%]
tests/vip_fvs/unit/test_pilot_authorization.py ......................... [ 86%]
.                                                                        [ 88%]
tests/vip_fvs/unit/test_source_snapshot.py ...........                   [100%]

============================== 92 passed in 0.24s ==============================
```

---

## 4. Invalidation & Independent Reproducibility

Anyone with read access to canonical `main` (`e98660b32078ac163b7b74655651bc55ad8315d3`) can independently reproduce this receipt by checking out the commit and running the command in §3.6.

This receipt is invalidated if:
1. Any of the 92 baseline tests fail on canonical `main`.
2. `persistent_local_index` is removed without updating `vip_fvs.semantic_index`.
3. Changes to `gate0.split` break `relation_components` determinism.

---

## 5. Historical scope clarification for the revised proposal

This receipt records the earlier reference suites and remains historical evidence only. Those 92 passes predate the revised A-1…A-9 decision packet and do not execute any of its 36 proposed acceptance cases, validate the revised trust/completeness chain, or establish Gate-3/Gate-0 separation. The current proposal files and their acceptance matrix remain `PROPOSED_NOT_ADOPTED` and `NOT_EXECUTED`. Do not reuse this receipt as evidence that the revised contract or any implementation is verified.
