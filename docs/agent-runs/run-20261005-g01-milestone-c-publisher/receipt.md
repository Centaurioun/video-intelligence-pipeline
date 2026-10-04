# G01 Milestone C Publisher Receipt

TASK=G01-ROOT-CANDIDATE-HANDOFF-V1-MILESTONE-C-PUBLISHER
STATUS=G01_MILESTONE_C_PUBLISHER_GREEN
BASE_HEAD=9a6923ee95ea9a455552108c6092a72d0529ef94
IMPLEMENTATION_CANDIDATE_SHA=d7444ee27eea013c88a93ab5638bb8da3f851a27
IMPLEMENTATION_CANDIDATE_TREE=044a45f3ff7bd45ec032958e078a5ae8653c428c
SCHEMAS_UNCHANGED=true (both frozen orchestration schemas byte-identical to BASE_HEAD)

LOCK_MODEL=Atomic per-root directory lock under git-common-dir/g01-handoff-locks/<TASK_ID>.lock; lock record includes task, run/lane, expected prior ledger head, tuple digest, and creation time. Linked worktrees share the lock. No age expiry or stealing. Approved-target ref lock is held across publication/recovery, remote verification, and checkpoint append.
ORDINAL_MODEL=Complete pinned history/checkpoint validated under lock; next ordinal is max accepted ordinal + 1; canonical path g01-root-generation/<TASK_ID>/<8-digit-ordinal>/handoff.json; no ordinal reuse.
IDEMPOTENCY=Exact six-field tuple: task_id, candidate_sha, tree_sha, base_sha, disposition_ref, closure_evidence_set_digest. Exact bytes required; changed disposition/evidence receives a new ordinal. Remote-authorized retries verify accepted tip and endpoint binding.
TARGET_RERESOLUTION=Identity binds to the exact literal refs/heads/<identity> branch. Symbolic refs and revision expressions are rejected. Target is re-resolved under lock for fresh publication and crash recovery; target movement fails closed.
REMOTE_CAS=Resolve one fetch/push endpoint and require equality; bind endpoint plus branch by SHA-256 in publication commit metadata and controller checkpoint. Fetch and require expected exact prior tip, prove fast-forward ancestry, push with explicit expected-old lease and --no-force, fetch again, and verify exact resulting tip. No force update is enabled.
LOCAL_ONLY_MODE=LOCAL_ONLY_NOT_REMOTE_DURABLE; no remote durability claim. Controller checkpoint remains required for governed acceptance.
CHECKPOINT_MODEL=Append-only commit at .orchestration/goals/<authorized-goal-id>/publication-checkpoints/<TASK_ID>/<ordinal>.json. Binds task/generation, candidate SHA/tree, handoff commit, resulting ledger head, prior checkpoint/history identity, handoff digest, and remote binding digest or null. Unsafe goal IDs are rejected before publication.
CRASH_RECOVERY=Exact single pending tuple/path/direct-child only. Recovery verifies the successor tree adds only the expected regular handoff blob, verifies remote binding/tip where applicable, rechecks target under lock, then appends checkpoint. Multiple successors, tuple/history/remote/checkpoint mismatch fail closed without cleanup.
RACE_TESTS=Covered same-root lock contention and linked worktree sharing; direct target-ref and symbolic-ref races; target movement on fresh and recovery paths; mutable remote alias and mismatched push URL; remote advancement/replacement/non-fast-forward; exact retry vs changed evidence/disposition; checkpoint/history rollback; ordinal reuse; crash before push, after push, and before checkpoint; candidate-tree tampering during recovery; unsafe checkpoint goal path.
FOCUSED_TESTS=61 Milestone-B validator tests passed.
REGRESSIONS=180 passed total: 61 validator, 73 frozen-schema, 46 publisher/CLI tests. Command: PYTHONPATH="$PWD:$PWD/tests/scripts" .venv/bin/pytest -q tests/scripts/test_g01_root_candidate_handoff.py tests/scripts/test_g01_root_candidate_handoff_schema.py tests/scripts/test_g01_root_selection_manifest_schema.py tests/scripts/test_create_g01_root_candidate_handoff.py
COMPILEALL=PASS for publisher module, CLI, validator test module, and publisher test module.
CODE_REVIEW=APPROVE, no material findings, exact candidate d7444ee27eea013c88a93ab5638bb8da3f851a27; two independent read-only reviewers (GPT-6 Luna Medium).
CONTRACT_DELTAS=No schema or Milestone-B validator changes. Additive publication metadata binds remote endpoint/branch identity across retries and crash recovery. Synthetic Git test repos disable workstation signing to keep tests local and deterministic.
PROBLEMS=Workspace verifier reports two pre-existing environment/repository findings: active execution branch is not main; reference-pack source/map integrity is INPUT_NOT_AVAILABLE. Verifier high-confidence tracked-file secret scan passed with unauthorized-count=0; repo visibility is private.
REAL_ROOT_HANDOFFS_CREATED=false
REAL_CHECKPOINTS_CREATED=false
CHANGED_PATHS=Implementation candidate: scripts/create-g01-root-candidate-handoff.py; scripts/g01_root_candidate_handoff.py; tests/scripts/test_create_g01_root_candidate_handoff.py; tests/scripts/test_g01_root_candidate_handoff.py. Evidence: this receipt.
PUSH_STATUS=SUCCESS; non-force push to implementation/g01-root-candidate-handoff-v1-milestone-c-20261005; post-push fetch confirmed exact remote tip equals local HEAD (receipt commit a92b7f1c7bd52a92e3f305ed3ff0046daee3d13a; final receipt update is being pushed separately)
NEXT_ACTION=Milestone D only after independent receipt verification
