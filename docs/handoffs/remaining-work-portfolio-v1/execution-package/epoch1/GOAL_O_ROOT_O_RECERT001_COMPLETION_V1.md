# Epoch 1 — Goal O: Root-O RECERT-001 Completion V1

**Activation:** RUNNABLE_AFTER_FRESH_PREFLIGHT  
**Goal class:** Writer / existing-lineage continuation  
**Do not create a sibling Root-O implementation branch.**

Before doing anything, read the package's:
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/COMMON_GOAL_RUNTIME_CONTRACT_V1.md`
- `docs/handoffs/remaining-work-portfolio-v1/execution-package/EPOCH_REFINEMENT_MATRIX_V1.md`
- `docs/superpowers/specs/2026-09-27-remaining-work-rolling-frontier-design.md`

Use Superpowers. Nested delegation is not required; use a flat subagent swarm.

## Mission

Continue the existing Root-O RECERT-001 authority-boundary remediation from its exact checkpoint through:
1. stale intentional-RED test migration;
2. complete corrected verification;
3. fresh whole-candidate adversarial review;
4. candidate freeze;
5. evidence-only follow-up;
6. handoff to a DIFFERENT fresh executor for independent Root-O recertification.

Do NOT perform the fresh recertification in this Goal.

## Expected preflight snapshot

Freshly fetch and verify:

- canonical main: `72c71b7474968fa2dc88ecf9145489226a4cc986`
- execution-portfolio admin V4: `ec77cdc033b0917e9a214bb6cbb989f82868d592`
- launcher/planning V3: `9458721452ad525d56626da69420e9ecfdf525a8`
- software base: `79770e70472b261b94dd53acaf0b13a4ba720a57`
- execution checkpoint: `13e42a16aaae9ee117abd30059bf56079617695d`
- execution branch:
  `execution/software-architecture-completion-20260925-v1/root-o-recert-001-authority-boundary-remediation-v1`

The admin V4 authority record is expected at:

`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-recert-001-authority-boundary-remediation-v1-authorization-20260926-v4.json`

Verify mechanically that it still authorizes exactly:
- 3 product paths;
- 9 test paths;
- 6 evidence paths;
- 0 globs;

and includes:

`tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py`

as the added test path.

Do not amend admin authority in this Goal.

If an observed ref moved, determine whether it is the expected continuation of this Goal or an unexplained remote divergence. Do not overwrite unexpected remote work.

## Canonical blob correction

The target stale test at BOTH immutable software base and checkpoint is expected to have Git blob object:

`0d7a5432a35d6dacdcf25aecb9d604d49c094f72`

Verify ONLY with Git commit-tree identity, e.g.:

`git rev-parse '<COMMIT>:tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py'`

Optionally cross-check with `git ls-tree`.

Do not classify the input stale because raw file SHA-1 is:

`4b990535e98403a6e17c38502cdfc9579d266723`.

That value is the plain SHA-1 of the same bytes and is not the Git blob object ID.

## Governing historical plan

Read the immutable corrected implementation plan from ref:

`703b3aec110724872606958798f4320e5081079f`

Path:

`docs/superpowers/plans/2026-09-26-root-o-recert-001-authority-boundary-remediation-implementation-plan.md`

The current execution checkpoint already contains the completed Tasks 1–10 lineage. Do not redo them merely to create activity.

## Phase 1 — Reconcile checkpoint and authority

Use read-only subagents to independently verify:
- base -> checkpoint ancestry;
- checkpoint changed paths are within the prior authorized 3 product + 8 original tests;
- admin V4 expands only the ninth stale test;
- no evidence/admin path was mixed into the checkpoint code candidate;
- historical local evidence-only lineage is not being used as the software ancestor.

The main Goal adjudicates all lane claims against Git.

## Phase 2 — Migrate the stale intentional-RED V4 test

The old test intentionally represented a pre-V4 RED seam. Its header states that production CLI did not yet implement the required pre-runtime authorization ordering.

The checkpoint implementation now uses the prepare-artifact authority path.

Migrate:

`tests/vip_fvs/adversarial/test_v4_pre_runtime_authorization.py`

to the current contract WITHOUT weakening its behavioral intent.

Preserve at least these truths:
- invalid authorization is rejected before `_real_runtime`;
- valid authorization reaches `_real_runtime`;
- use actual generated temporary prepare-authorization JSON in the current closed schema;
- purpose is exactly `REAL_SOURCE_FVS_PREPARE_ACCEPTANCE`;
- stage sequence is exact/current;
- record/policy/scope digests use canonical current semantics;
- stream is strict;
- expiry is valid and future;
- source is synthetic;
- current `load_prepare_authorization_artifact` + Stage-A validation path is exercised;
- semantic tampering and digest tampering are separately covered;
- `_real_runtime` is a sentinel/mocked boundary, never a real model acquisition;
- no xfail/skip/deletion or mocking-away of authorization is accepted.

Use TDD: establish the current stale failure, migrate minimally, run focused GREEN.

If the migrated test exposes a genuine product defect inside the already authorized 3 product paths, reproduce with a focused RED, apply the minimum fix, and review it.

A defect outside current V4 write authority is a real authority blocker; do not widen scope silently.

## Phase 3 — Fresh task review

Use fresh read-only subagents to challenge:
- pre-runtime ordering;
- parser closedness;
- purpose/stage/stream exactness;
- canonical digest recomputation;
- source-touch timing;
- service direct-call bypass closure;
- CLI/service symmetry;
- pre-publication reload/revalidation;
- policy reference binding;
- legacy API preservation;
- false-green test patterns.

Verify findings before applying any change.

## Phase 4 — Corrected verification

Run the complete governing V4 focused matrix using the current sanctioned environments.

For Gate-0, DO NOT repeat the defective combined schema+semantic-closure command.

Use separated axes:

1. Gate-0 suite:
`env -u PYTHONPATH "$GATE0_PYTHON" -m pytest tests/gate0 -q`

2. config/digests:
`env -u PYTHONPATH "$GATE0_PYTHON" scripts/verify-gate0.py --config --digests`

3. schemas/count without the intentionally schema-invalid semantic-closure candidate:
`env -u PYTHONPATH "$GATE0_PYTHON" scripts/verify-gate0.py --schemas --artifact-count=13`

4. semantic structural closure:
`env -u PYTHONPATH "$GATE0_PYTHON" scripts/verify-gate0.py --foreign-keys --manifest-closure --synthetic-only --candidate-root tests/gate0/fixtures/semantic-closure`

If current governing verification requires candidate-instance schema validation, generate an EPHEMERAL untracked valid temporary candidate matching the schema contracts; do not mutate tracked Gate-0 fixtures/schemas/scripts.

Run the full non-Gate partition exactly as governed, including:

`PYTHONPATH=src:experiments:experiments/persistent_local_index/tests:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest --import-mode=importlib tests/ experiments/persistent_local_index/tests --ignore=tests/gate0 --ignore=experiments/persistent_local_index/tests/test_embedding.py -q -p no:cacheprovider`

Also run all V4-required focused matrices, VIP-FVS, Root-G/Root-N regressions, Gate-1/2/3, persistent index, protected-authority, temporal, A-prime/CFR/DEF-8/SOURCE-AUTH, compile/static/diff/secret checks specified by the frozen plan.

Reconcile all skips/xfails. No unexpected failure may be hidden as "known."

Workspace-verifier findings that are environmental/baseline must be separately classified and may not be misreported as product failures.

## Phase 5 — Six-cycle execution refinement

Before freeze, execute:

1. **Authority cycle:** prove exact 3/9/6/0 scope and V4 machine witness.
2. **Lineage cycle:** prove base -> checkpoint -> current candidate; exclude historical evidence-only software ancestry.
3. **Behavior cycle:** falsify Stage-A-before-runtime, service direct-call, reload, closed parser, digest/purpose/stage/stream behavior.
4. **Verification cycle:** prove Gate-0 separated axes and full non-Gate partition are correctly composed.
5. **Review cycle:** fresh whole-candidate adversarial review; resolve verified in-scope findings.
6. **Durability cycle:** freeze exact candidate before evidence; fetch/push/fetch; record refs and truthful terminal state.

## Phase 6 — Candidate freeze before evidence

When product/test candidate is accepted:

- base -> candidate diff must contain ONLY the V4-authorized 3 product + 9 test paths;
- no evidence/admin/planning path may be part of the software candidate;
- verify checkpoint is an ancestor;
- verify expected software base is an ancestor;
- verify historical evidence-only branch is not the software ancestor.

Record:

`REMEDIATION_CANDIDATE_SHA=<exact SHA>`

Push non-force only after confirming fetched remote tip equals the expected prior tip.

## Phase 7 — Evidence-only follow-up

After candidate freeze, write ONLY the six V4-authorized evidence paths.

Evidence must record:
- authority V4;
- false stale-input diagnosis and canonical Git blob rule;
- stale V4 test migration;
- full verification;
- corrected Gate-0 axis separation;
- whole-candidate review;
- exact candidate SHA;
- any deferred nonblocking Problems and reconsideration triggers.

Commit evidence separately.

Record:

`FINAL_EVIDENCE_HEAD=<exact SHA>`

The evidence head must be distinguishable from the product/test candidate SHA.

## Terminal states

Success:

`REMEDIATION_CANDIDATE_READY_FOR_SEPARATE_RECERTIFICATION`

Use only when the frozen software candidate and evidence head are durable and all load-bearing verification/review conditions pass.

Hard blockers may include:
- `BLOCKED_REMOTE_DIVERGENCE`
- `BLOCKED_AUTHORITY_SCOPE`
- `BLOCKED_IRREDUCIBLE_VERIFICATION`

Do not invent success from partial verification.

Do not perform the separate Root-O recertification in this Goal.

## Final response

Return only:
- terminal state;
- execution branch;
- exact `REMEDIATION_CANDIDATE_SHA`;
- exact `FINAL_EVIDENCE_HEAD`;
- verification counts/summary;
- unresolved Problem IDs;
- any contract delta;
- explicit statement that fresh independent recertification is the next dependency.
