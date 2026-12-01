# VIP Phase 2 execution ledger

**Canonical baseline:** `3b38104ce2de00bedfae6fc4aa0c5dd4ef5c475d`  
**Controlled candidate branch:** `codex/vip-phase2-continuous-implementation`  
**Current disposition:** campaign ACTIVE; not terminal.

| Area | State | Evidence / next prerequisite |
|---|---|---|
| T0-A remote canonical identity | VERIFIED | GitHub branch endpoint returned canonical main at the exact baseline; root tree `43f0677bea9689419f2997025a3796cf6d22f57a`. |
| T0-B local Git/worktree | BLOCKED | Read-only local Git failed with `missing config key GIT_CONFIG_KEY_0`; no retry or override. Existing checkout status remains unknown and both are untouched. |
| T0-C isolated source workspace | VERIFIED, PARTIAL | Query-modality source copied separately and checked against its exact Git blob; it is explicitly not a Git worktree or full repository snapshot. |
| T0-D synthetic runtime | AVAILABLE, LIMITED | System Python 3.14.9, standard-library unittest and py_compile work. `pytest` is not installed. |
| T0-E dependency eligibility | VERIFIED FOR T7a ONLY | T7a adds no external dependency. Broader project test/runtime dependencies remain unqualified. |
| T0-F model/protected index compatibility | DEFERRED | Not needed for synthetic T7a; model and protected index were not accessed. |
| T0-G remote candidate publication | VERIFIED | Isolated branch started at the exact base; current head is `80bffbf7f0f4c288525af388927d32d1c2a59e54`; draft PR #331 is open. |
| T7a deterministic terminology | PUBLISHED, UNVERIFIED_CANDIDATE | Code commit `95c78b12fd3ac7c50b3d43d6467fb5f6e5f6dec9` on PR #331; remote source/test/doc blob identities were read back and matched. Focused partial-snapshot tests and syntax check pass; independent review closed one NFC-classification finding. Full package regressions remain unverified. |
| T1–T3 retrieval/MCP | NOT STARTED | No local canonical worktree or executable dependency closure yet; source-only analysis identifies existing shared retrieval contracts. |
| T4 quality protocol | READY FOR BOUNDED GAP CHECK | Existing metrics and review fixture protocol exist; compare their decision rules to R1 before proposing any minimal addition. No experiment is authorized. |
| T5 lifecycle/representation | READY AFTER TASK BRIEF | Reuse canonical identity, attestation, storage and lifecycle code; local test/runtime closure needed. No real inference or indexing. |
| T6 visual product | DEFERRED BY FRAMEWORK/DEPENDENCY EVIDENCE | No dedicated desktop/MCP package found in the canonical tree; preview/view-model contracts remain eligible when a concrete seam is established. |
| T7b multi-query fusion | DEFERRED | Requires shared retrieval candidate/result contracts and valid judgments for quality comparisons. |

