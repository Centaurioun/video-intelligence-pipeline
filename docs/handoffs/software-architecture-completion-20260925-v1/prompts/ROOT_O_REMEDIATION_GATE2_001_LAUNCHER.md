# DeepSeek Harness — Root-O Remediation R2 / Gate-2 001

YOU ARE THE FRESH DEEPSEEK HARNESS EXECUTOR FOR ROOT-O REMEDIATION R2.

USE A NEW / FRESH INSTANCE.
DO NOT REUSE THE ROOT-O COLD CLOSER, AUTHORITY-002, OR R1 INSTANCE.

Repository:
`https://github.com/Centaurioun/video-intelligence-pipeline`

## Frozen inputs

Canonical main:
`72c71b7474968fa2dc88ecf9145489226a4cc986`

Original Root-O software subject / remediation base:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

Root-O cold evidence:
`execution/software-architecture-completion-20260925-v1/root-o-cold-software-closer@df100616ed292c4e0b546bbbb080ea26913749be`

Current admin/bootstrap authority:
`6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`

Current admin manifest blob:
`88983a25d211b57d12efb003dd9478bdc15dfecf`

Package authority:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-remediation-package-v1-authorization-20260926-v1.json`
blob:
`7622c7ea9a62b53df6c60287ccc4c18d1e7f9be6`

R2 task packet:
`.orchestration/portfolios/execution-portfolio-20260924-v1/goals/goal-20260926-root-o-remediation-gate2-001/task-packet.json`
blob:
`a6d165d7352ff6f30bf9611161f09cfbbe0b0eb0`

Authority-002 ratification:
`.orchestration/portfolios/execution-portfolio-20260924-v1/authority/root-o-authority-002-consequential-link-reconciliation-20260926-v1.json`
blob:
`4496480479fe8f46f1664c55fa1f4598539736b2`

Planning ref:
`planning/software-architecture-torrent-completion-v1@612928f470f3c6219c87631f2e13d8b20254849b`

Remediation design:
`docs/superpowers/specs/2026-09-26-root-o-remediation-package-v1-design.md`
blob:
`d237ac84079a1c38915a5fe977c3fb3d40c0c6fb`

R2 implementation plan:
`docs/superpowers/plans/2026-09-26-root-o-remediation-gate2-001-plan.md`
blob:
`b717d75173dd8943797ee95e4f3a10cd81ea19c0`

## Identity

root_id:
`root-o-remediation-gate2-001`

goal_id:
`goal-20260926-root-o-remediation-gate2-001`

branch:
`execution/software-architecture-completion-20260925-v1/root-o-remediation-gate2-001`

worktree:
`/Users/yusuf/Repos/video-intelligence-pipeline/.worktrees/software-architecture-completion-20260925-v1/root-o-remediation-gate2-001`

Base MUST be exact:
`458960a855800ff915a7ab26f7f511f6dcfbf557`

## Authority

Writable product paths:
- `src/gate2/artifacts.py`
- `src/gate2/verify.py`
- `src/gate2/workload.py` ONLY if needed for producer-side alignment with existing workload constants/derivation.

Writable test paths:
- `tests/gate2/unit/test_artifacts.py`
- `tests/gate2/unit/test_workload.py`
- `tests/gate2/integration/test_bundle_verifier.py`

plus exact R2 evidence paths from the task packet.

Read-only:
- `schemas/gate2/workload.json`
- all other product/test/script/schema/config paths.

PROB-ROOT-O-007 is OUT OF SCOPE for this blocking repair unless a strict inseparability proof emerges. If that happens, STOP; do not opportunistically fix it.

No main merge/mutation.
No Gate promotion.
No provider/model activity.
No dependency/model download/install.
No protected/archive media.
No production export.
No destructive Git.
No force push.

## Required method

Use:
- using-git-worktrees
- test-driven-development
- systematic-debugging on unexpected behavior
- requesting-code-review
- receiving-code-review
- verification-before-completion

## Pre-flight

Fetch and require exact main/admin/Root-O refs.

Verify package/task-packet/design/plan/ratification blobs.

Verify R2 branch does not already exist remotely.
Verify worktree path is not occupied by unrelated state.

Materialize R2 from exact base `458960a8...`.

Any immutable mismatch:
`BLOCKED_STALE_INPUT`

## Mandatory RED — reproduce PROB-ROOT-O-001

Before product edit, encode the exploit in authorized tests.

Producer-side RED must include key-complete/canonical-shape workloads with semantic corruption such as:
- `sources=[]`;
- `generator=""`;
- `dimension_bounds={}`;
- undeclared/invented scenario;
- forged lexical 64-hex `identity_digest`;
- forged lexical 64-hex `workload_digest`.

Require current `write_bundle` to accept at least the known Root-O exploit before repair.

Verifier-side RED:
- construct/re-digest a canonical bundle so manifest/member digests are internally coherent;
- workload semantics remain invalid;
- require current verifier to reproduce the Root-O acceptance:
  `valid=True`, no failures / valid protocol / no deficit as applicable.

Do not edit product before the intended RED is observed.

## Producer repair

Implement strict producer-side workload semantic validation.

Use existing `gate2.workload` constants/derivation where appropriate.

Do NOT add dependencies.

At minimum enforce:
- exact/closed top-level key set and schema version;
- non-empty generator/version/scenario identifiers;
- nonnegative integer seed;
- `scope == "synthetic_local"`;
- valid digest lexical shape;
- non-empty/closed dimension, parameters, sampling, generation structures;
- non-empty sources and schema-conformant source/vector/query/observation records;
- shipped schema's type/cardinality/enum/const semantics relevant to canonical workload;
- internal cardinality/dimension consistency;
- canonical identity/workload digest relationship, not regex-only acceptance;
- duplicated frozen workload facts remain internally coherent.

Do not invent new scientific thresholds or change the shipped schema.

## Independent verifier repair

Expand verifier-owned workload validation in `src/gate2/verify.py`.

CRITICAL:
- do not import/call producer validation from `artifacts.py` or `workload.py`;
- keep verifier independently owned literals/helpers;
- rederive workload semantics and digest/integrity independently;
- bind duplicated sealed preregistration facts where architecture says they are the same frozen fact;
- reject coordinated semantically-invalid but re-digested bundles.

Add a structural independence oracle proving verifier does not import/call producer-side workload validation.

## GREEN

Run focused authorized tests.

Every RED exploit must be deterministically refused at the correct boundary.

Then run:
```bash
PYTHONPATH=src:experiments:. /Users/yusuf/Repos/video-intelligence-pipeline/.venv/bin/python -m pytest   tests/gate2 -q -p no:cacheprovider
```

Require 0 failed/errors.

Re-run original Root-O exploit independently:
- producer must refuse invalid workload; AND
- manually constructed/re-digested bypass bundle must be refused by verifier.

Run adjacent sanctioned:
- persistent-local-index tests;
- VIP-FVS tests.

Do not fix unrelated debt.

Run K public-interface digest.

Required exact:
`ddcf7ce4e06bcb321d24c88de04c87fa1ea5bd01295c9bf9e576a6c3a6da4e18`

`MISSING_SYMBOLS=none`.

## SOURCE-AUTH

Use current admin `6f954a59584ae994b33d60cb20c3c7ce5ddd10f6`.

Fast-forward a stale local admin ref only non-destructively.

Run SOURCE-AUTH contract/runtime proof.

Required:
- current-root identity = `root-o-remediation-gate2-001`;
- unauthorized-count=0;
- no DENY.

The six accepted J/L historical paths must classify by durable historical presence.

The R2 modified Gate-2 paths must classify under R2 CURRENT write authority, not by inventing historical presence.

## Review

Request a fresh non-author code review.

Reviewer attacks:
- schema/runtime drift;
- empty/degenerate workload acceptance;
- forged digests;
- coordinated semantic mutation with recomputed member digests;
- producer/verifier coupling;
- preregistration cross-binding;
- accidental PROB-ROOT-O-007 scope leakage.

Apply valid review findings only within existing authority.
Out-of-scope needed change = STOP.

Then rerun focused and wider verification freshly.

## Diff / durability

Audit diff from exact base.

Allowed product/test mutation only:
- `src/gate2/artifacts.py`
- `src/gate2/verify.py`
- `src/gate2/workload.py` if actually needed
- the three authorized Gate-2 test files

plus R2 evidence paths.

Schema must remain byte-identical.

Freeze exact:
`R2_PRODUCT_TERMINAL_SHA`

Later evidence-only descendants must not relabel product terminal.

Push non-force.
Fetch back.
Require local == remote.
Main remains `72c71b74...`.

## Terminal

Only if every required proof passes:

`ROOT_O_REMEDIATION_GATE2_001_COMPLETE`

Report:
- R2 product terminal SHA;
- final evidence head if different;
- RED->GREEN proof;
- exact product/test diff;
- producer exploit result;
- independent verifier exploit result;
- Gate-2 suite;
- adjacent regressions;
- K digest;
- SOURCE-AUTH result;
- review disposition;
- explicit PROB-ROOT-O-007 status unchanged/out-of-scope;
- main unchanged;
- local==remote.

Otherwise preserve evidence and return exact blocker.
