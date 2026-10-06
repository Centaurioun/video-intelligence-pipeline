# H3-C02 P008 Staging Repair Exact Candidate Verification

TASK=H3-C02-P008-STAGING-REPAIR-EXACT-CANDIDATE-VERIFICATION
STATUS=VERIFIED_PASS
CANDIDATE_SHA=44a7d4d931d5219efc781f8da54fab850ba8bcc1
CANDIDATE_TREE=5206b1f5c326596a02ec2295202db374f8d42ce5
CANDIDATE_PARENT=9fda5902049a29da2f88425cad46e89a3196f373
CORE_VERSION=h3-c02-core-v1.0.2
CORE_AUTHORITY=2b4f098fc9d6870f83f8ec1f8f92ef2061f6bd41:.orchestration/remaining-work/prompts/H3-C02/v1.0.2/core.md
CORE_SHA256=13f0a14c07dc2cfc631ac65f55af22bc365f5ab3fcdefa5c5ac02b5c7c3ca247
CORE_JSON_SHA256=0342c1e1e1d336871850a2499c7c8f7de8757e44f0e25f2ce49e3d0645834410
SCOPED_CONTRACT=locator_source_observation_semantics_v1
SCOPED_CONTRACT_FINGERPRINT=8dcbaaff709457652c9bc46ccf627f3854ae4f66

CANDIDATE_HYGIENE=PASS; candidate object exists; exact tree and parent match; candidate commit changes only experiments/persistent_local_index/indexer.py and experiments/persistent_local_index/tests/test_indexer.py. Candidate is an ancestor of evidence HEAD 5157bd38fb0e8b861421ea6c9bdc4e05a05a6522. The candidate-to-evidence diff adds only .orchestration/remaining-work/runs/H3-C02/p008-staging-repair/build-green-receipt.md. No product or test path changed after candidate. Tests were executed with candidate SHA checked out, not evidence HEAD.

STAGING_FAILURE=PASS; synthetic Path.mkdir injection creates the per-source staging directory and then raises OSError; the single source returns FAILED, partial staging is removed, and the following source indexes successfully.
PRIMARY_ERROR_PRESERVATION=PASS; the injected failure recorder raises RuntimeError, while the returned FAILED result retains the primary OSError text, truncated at the documented 500-character limit.
LATER_SOURCE_CONTINUATION=PASS; index_inputs returns ordered FAILED then INDEXED results and reports one failure/one success.
PARTIAL_STATE_AUDIT=PASS; the failed source has no source_locations row, source_objects row, or samples; the mkdir failure is caught before snapshot, database, sample, or vector write paths. The later independent source has COMPLETE state and samples.

ORACLE_A=PASS; mutation after snapshot and before the final association guard returns FAILED, writes no false association for that locator, and leaves the unrelated source complete.
ORACLE_B=PASS; mutation immediately after the final guard preserves the captured snapshot digest, size, mtime_ns, and T_obs in the association row.
ORACLE_C=PASS; equal bytes at distinct locators produce distinct occurrence rows and one content/vector object; dispositions are deterministic across repeats.
ORACLE_D=PASS; removing a non-last occurrence retains active content; removing the last occurrence deactivates it; repeating removal is idempotent; reopening preserves historical observation metadata.
T_OBS_INTEGRITY=PASS; association uses the observation captured with the private snapshot, including when the locator changes after the final guard.

SNAPSHOT_MEDIA_BINDING=PASS for synthetic fixtures; probe and sampler consume the private snapshot; generated frame bytes derive from sampler input; thumbnail and embedding input derive from those staged frames. The external locator is used for occurrence identity/change detection. This verifies indexing inputs and lineage only; it makes no filesystem/SQLite atomicity claim.
EXTERNAL_CONSUMER_DISPOSITION=OUTSIDE_C02_PRODUCT_CLOSURE_BUT_REMAINS_OPEN_ELSEWHERE; exact Frozen Core Goal requires deterministic multi-source indexing and explicitly says no query/refinement/editorial/render work occurs here. Separately callable preview/refinement/Gate-3 consumer findings therefore do not block C02 verification; this disposition does not close those findings globally.

FOCUSED_TESTS=PASS; 59 passed in 5.06s. Ran the requested three-file pytest set against the candidate tree using the existing repository .venv-gate0 interpreter (the isolated worktree has no copied .venv-gate0; no installation performed).
EXPLICIT_CASES=PASS; staging failure injection and Oracle A/B/C/D named tests: 5 passed in 0.26s.
REGRESSIONS=PASS; compileall succeeded with pycache redirected to /tmp; git diff --check passed for candidate parent..candidate; Gitleaks 8.30.1 scanned both changed candidate files individually with no leaks.
WORKSPACE_VERIFIER=FAIL (scripts/verify-workspace.sh, exit 1); four checks are unrelated to this candidate: it requires the local branch name main, reports reference-pack source/map integrity, expects prototype .env.local to exist/be ignored, and flags pre-existing src/vip_fvs/multi_source_index.py plus src/vip_fvs/semantic_index.py as outside its source-authority paths. Candidate hygiene confirms none of these paths changed in this candidate. Its high-confidence tracked-file secret scan passed.
CODE_REVIEW=PASS; independent read-only reviewer found no blocking issues in exact candidate 44a7d4d931d5219efc781f8da54fab850ba8bcc1 against parent 9fda5902049a29da2f88425cad46e89a3196f373; review covered all requested attacks and the exact Frozen Core scope boundary.
CONTRACT_DELTAS=NONE observed; scoped contract fingerprint matches the supplied Frozen Core.
PROBLEMS=NONE found within this C02 verification; external consumer findings remain open elsewhere as stated above.
CONTROLLER_PROMOTION_ADMISSIBLE=true; verification status does not itself update controller state.
PUSH_STATUS=PASS; evidence branch was published by non-force push and its final receipt update is a fast-forward on that branch.
NEXT_ACTION=controller adoption and C03 dependency reconciliation if VERIFIED_PASS
