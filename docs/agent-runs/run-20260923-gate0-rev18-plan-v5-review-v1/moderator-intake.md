# Gate-0 Revision-18 Implementation Plan v5 — Independent Review Intake

Date: 2026-09-23

## Frozen v5 review subject

Review exactly:

- subject commit: `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`
- plan path: `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v5.md`
- plan blob: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`
- author verification path: `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v5/author-final-verification.md`
- author verification blob: `25e4654378c16b4691660ea0eec338f98d5d4f1c`

Later metadata-only freeze:

- commit: `663446962b9a8328d1a3f27c794fb30da93ef071`
- freeze path: `docs/agent-runs/run-20260923-gate0-rev18-plan-remediation-v5/candidate-freeze-record.md`
- freeze blob: `0c5a07818eb6fdee61a2e43748c49d1f20542efa`

The freeze commit is NOT the review subject.

## Failed predecessor plan

v4:
- subject: `3eda880caf261569c5bb2cad385ec0b9cda481a2`
- plan blob: `fc5599caeaabe32878e1b56de75207265bad3b59`

Binding v4-review convergence:

- commit: `218ab8df5611a375f13a5e26a534d35de85bae4a`
- path: `docs/agent-runs/run-20260923-gate0-rev18-plan-v4-review-v1/moderator-convergence-and-v5-remediation-direction.md`
- blob: `676ae0262ec648bfd447acd050090708ec94dc2a`

## Final approved design authority

- Revision-18 design subject: `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`
- spec blob: `21e651503bff6dc2b369ad45923d16a3af8adf1c`
- ruling blob: `97c8c7e0ebddad715bf1002a44d71720965735d9`
- final owner approval commit: `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`
- final owner approval blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`

Current state remains:

`PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED`

`GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`

Implementation remains unauthorized.

## Independent moderator preflight

Structural verification:

- v5 author branch resolves exactly to freeze commit `663446962b9a8328d1a3f27c794fb30da93ef071`;
- v4 subject → v5 review subject is ahead-only with exact v4 merge base;
- only two tracked paths are added through the v5 review subject:
  - v5 plan;
  - v5 author verification memo;
- subject → freeze is one metadata-only commit adding only the freeze record;
- v1/v2/v3/v4 plan blobs remain byte-identical;
- canonical main and Gate-0 controller remain at their prior verified heads.

Exact blobs verified:

- v5 plan: `7df69992b520def485eb4a1cda6b7f0fe8982fdd`
- author memo: `25e4654378c16b4691660ea0eec338f98d5d4f1c`
- freeze record: `0c5a07818eb6fdee61a2e43748c49d1f20542efa`
- v1: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`
- v2: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`
- v3: `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`
- v4: `fc5599caeaabe32878e1b56de75207265bad3b59`

Mechanical preflight over exact v5 plan:

- implementation task count = 16;
- all declared dependencies point to earlier tasks in the stated topological order;
- Tasks 1–15 each contain RED command, expected RED reason, GREEN command, expected GREEN result, git-add and commit;
- V5-01 through V5-12 closure-map entries are present;
- raw TODO/TBD/FIXME/XXX scan is empty;
- plan-owned test inventory parses successfully:
  - singleton ids = 178;
  - parameterized ids = 738;
  - total ids = 916;
  - unique ids = 916;
  - duplicate ids = 0;
- stable-census manifests parse as:
  - 21 expectation-free construction records;
  - 21 separate expectation records;
- oracle manifests parse as:
  - 30 expectation-free inspection requests A01–A07/B01–B16/C01–C07;
  - 30 separate expectations;
  - plan-owned mechanism semantics;
- adversarial manifests parse as:
  - 316 expectation-free construction records REV18-ADV-001..316;
  - 316 separate expectation records REV18-ADV-001..316;
  - each construction contains concrete action kind and typed mutation operations;
- shell command/sink grammar parses as seven exact command-family records;
- CensusFS appears in plan-owned FV8 protocol truth;
- recorder contract includes ERROR semantics and explicit `tryfirst=True`;
- controlled-run command ledger, PRE/POST required changed-path sets, and plan-owned effect policy are explicitly present.

These are preflight observations only and are NOT independent certification.

## Review strategy

This v5 review is deliberately limited to V5-01…V5-12 plus regression of previously accepted closures. Do NOT reopen unrelated Revision-18 architecture or conduct a new general design review.

Run three independent lanes concurrently.

### V5R-1 — fixture / protocol / shell contract closure

Primary closure targets:
- V5-01 fixture binding;
- V5-02 single temp-Git/S7/VerifiedRepositoryContext lineage;
- V5-03 CensusFS FV8 protocol truth;
- V5-04 closed shell command/sink grammar;
- task graph, writer ownership and TDD regression.

### V5R-2 — pytest recorder / FV2 / effect policy / FV4 / FV5

Primary closure targets:
- V5-05 exact pytest recorder outcome model;
- V5-06 hook-order-independent historical baseline;
- V5-07 plan-owned transitive effect policy/scanner;
- V5-08 controlled-run FV4 honesty;
- V5-09 exact PRE/POST changed-path sets;
- exact 916 test-inventory recomputation and Task-16 repeatability.

### V5R-3 — expectation separation and concrete behavior mapping

Primary closure targets:
- V5-10 stable-census expectation separation and independent CENSUS-19 subcases;
- V5-11 oracle request/expectation separation and mechanism reachability;
- V5-12 concrete 316-row mutation semantics and external observation;
- regression of accepted provenance/M1R/Mach-O/P20/row21/capability-event closures.

All lanes review exactly `66bdb5dac8a7e1fbe1fbb7560c419763d4149a7d`
and require plan blob `7df69992b520def485eb4a1cda6b7f0fe8982fdd`.

Each lane writes only its own memo.

No plan/spec/ruling/code/test/schema mutation.
No implementation or restricted runtime activity.
