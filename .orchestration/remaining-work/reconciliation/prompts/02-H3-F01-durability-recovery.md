# H3-F01 — remote durability / verifier-classification recovery only

This is a bounded recovery task for the already-executed H3-F01 candidate. It does NOT authorize product reimplementation, verifier-policy edits, acceptance, successor launch, or canonical-main integration.

Repository: /Users/yusuf/Repos/video-intelligence-pipeline

Observed local receipt:
- build status: BUILD_GREEN
- candidate: cf8567cbbba321e79059b5e029e58c326dee9d01
- final local head: f578a1e7e1581250dbb1f029b0c684638ee9e044
- focused tests: 34 passed
- push withheld because legacy workspace verifier classified task-authorized src/gate2/measure.py as unauthorized
- remote candidate/object was NOT observed by the controller

Goal:
1. Locate the exact existing H3-F01 local branch/worktree/object non-destructively.
2. Verify candidate cf8567cbbba321e79059b5e029e58c326dee9d01 and head f578a1e7e1581250dbb1f029b0c684638ee9e044 still exist and match the prior H3-F01 run.
3. Compare every product/test change against the H3-F01 Frozen Core write_domain. Do not use the legacy workspace source-authorization map as a substitute for Frozen Core authority.
4. Re-run focused tests, compile/diff checks, and secret scan as practical.
5. Do NOT edit scripts/verify-workspace.sh, source-authorization maps, Atlas, Frozen Cores, product code, or canonical main in this recovery task.
6. If the only remaining push blocker is the already-observed legacy verifier-authority drift, and the exact changes are within the Frozen Core write_domain with no secret/integrity failure, push the existing execution branch non-force solely to establish remote durability. This push is evidence publication, not verification/promotion.
7. If any new product, provenance, secret, or authority problem is found, stop BLOCKED.
8. Return whether candidate SHA and final head are fetchable from origin.

Return:
TASK: H3-F01-DURABILITY-RECOVERY
STATUS: <REMOTE_DURABILITY_ESTABLISHED | BLOCKED>
CANDIDATE_SHA:
FINAL_HEAD_SHA:
REMOTE_BRANCH:
FROZEN_CORE_WRITE_DOMAIN_CHECK:
FOCUSED_TESTS:
SECRET_SCAN:
LEGACY_VERIFIER_FINDING:
PRODUCT_CHANGES_MADE: NO
PUSH_STATUS:
PROBLEMS:
NEXT_ACTION: Return this receipt to ChatGPT/controller; do not launch H3-F02.
