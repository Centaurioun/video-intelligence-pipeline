# H3-A04 v1.0.1 Post-Adoption Verification

**Run:** `H0-PORTFOLIO-20261026 / READONLY-A04-POST-ADOPTION`  
**Disposition:** `BLOCKED_BY_AUTHORITY`  
**Scope:** Read-only verification of adopted Option B contract against source and synthetic test evidence. No product source or tests changed.

## Preflight

Commands: `pwd`; `git rev-parse --show-toplevel`; `git rev-parse --git-common-dir`; `git status --porcelain=v1 --branch`; `git rev-parse HEAD`; `git rev-parse HEAD^{tree}`; `git branch --show-current`; `git worktree list --porcelain`; `ls -la`.

- Path/top-level: `/Users/yusuf/.codex/worktrees/9c41/video-intelligence-pipeline`; common dir `/Users/yusuf/Repos/video-intelligence-pipeline/.git`.
- Checkout identity: supplied project worktree path, detached HEAD (branch name empty); porcelain clean at start.
- HEAD `e98660b32078ac163b7b74655651bc55ad8315d`; tree `d13a71821f6bf0fd116635918c0a26457c5b58df`. Both exactly match packet base/tree.
- Top-level inventory was read with `ls -la`; no unexpected checkout discrepancy.

## Contract and authority

Read adopted Core `.../prompts/H3-A04/v1.0.1/core.md` and metadata, live `.orchestration/remaining-work/atlas/atlas.json`, `.orchestration/remaining-work/prompts/index.json`, and the owner implementation authorization markdown/JSON dated 2026-10-03.

- Core SHA-256: `04e13d9659a389d3ee32e8de308aeebb86435c4c4c68da771745c136fcfdc2df`; matches Core metadata, Atlas and prompt index. Core Git blob: `5692c46bb742ba4189e84178f1d52872f4078c23`.
- Atlas state is `PLANNED`; H3-A04 still requires implementation authorization. H3-A03 is its hard build dependency.
- The 2026-10-03 authorization is valid for H3-A04 / successor Task 6 only when bound to frozen Core v1.0.0: markdown `39c408208c547b03c2b997310c573e748a2bf285b3fc24aa473d99b5eadf5eca`, JSON `14f1b258b8ec855e0f803768be06a79e3e9d244abe9c4a75bf44b3fb7730e9a0`. The adopted Core is v1.0.1 with a different hash. No authority record in the inspected live Atlas/index points to a new authorization binding v1.0.1. The old v1.0.0 grant does not transfer by inference. Thus source behavior can be assessed, but no Task-6 implementation/test execution is authorized by the exact frozen-Core grant.

## Source and test evidence

Inspected boundary, projection and signer-observation modules, plus boundary, projection and signer-observation unit tests. `git hash-object` identities:

| Path | Git blob |
|---|---|
| `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` | `309fa7436d61ff3c48bbc532280ccf2577bb82ce` |
| `src/gate0/feasibility/macos_stage_b_evidence_projection.py` | `a4c00ba984d0950a0686a6fbcc0bd8ef28598ce2` |
| `src/gate0/feasibility/macos_stage_b_evidence_s8.py` | `fd2f08de9ffaa5cd38cd6f078a452fa85709b1e2` |
| `tests/gate0/unit/test_evidence_boundary.py` | `9113a6ee14cb7f2a8b3235da74f86dee71690649` |
| `tests/gate0/unit/test_evidence_projection.py` | `b6fd06d73d8ef9984d105402793598a7b160e052` |
| `tests/gate0/unit/test_evidence_s8.py` | `08f60d522f0df29a1b0d4289d78bf6c76170eddf` |

Static/source and synthetic-test evidence observed:

1. `measure_and_handoff_n4a` has one `_run_codesign_entitlements(application)` call. It requires exact `subprocess.CompletedProcess`, return code 0, and exact `bytes` stdout before proceeding. The helper is typed `CompletedProcess[bytes]` and contains the single `subprocess.run` path; no retry is present in this function.
2. The boundary derives S1 digest/octet count from extracted accepted S1 bytes and signer digest/octet count from exact observed stdout, then contains one `N4ABoundaryPrimitive(...)` constructor. The primitive has the five required fields and is passed to capability registration, Task-5 projection, `N4ASealHandoff`, and `N4AProductionResult`.
3. `test_n4a_measurement_leaf_runs_once_and_same_object_enters_handoff` uses synthetic build/signing stand-ins and asserts one leaf invocation plus identity aliases for primitive, capability, and application. `test_n4a_boundary_has_no_second_primitive_constructor_or_measurement_path` asserts one constructor in the module. These are source-inspected tests; they were not executed.
4. Task-3 capture binding retains descriptor-origin session state and enforces lifecycle eligibility before capture. The failure helper marks a registered capture `REFUSED`, increments eligibility version, and attempts `_release_origin_graph`; unresolved cleanup is recorded in refusal reason. Projection tests include retained-source/no-recapture and malformed-value refusal coverage. This was static inspection only.
5. `test_evidence_s8.py` contains synthetic successful, nonzero-return, empty-output and non-bytes observation cases. No live `codesign`, host signing, build, archive/media, model or provider operation was run.

The requested `.venv-gate0/bin/pytest` executable is absent (`test -x .venv-gate0/bin/pytest` -> false). Under the packet's no-install boundary, no environment was created and no alternate test runner was attempted. Focused tests: **NOT RUN**.

## Report path ownership and final state

Before writing, `test -e .orchestration/remaining-work/runs/H0-PORTFOLIO-20261026/a04-post-adoption-verification.md` reported absent, and `rg -n 'a04-post-adoption-verification.md' .orchestration/remaining-work/runs --glob '*.json' --glob '*.md'` found no existing owner/reference. No other lane was spawned or observed in this task. This report is the only intended write.

No tests were run. No commit or push. Classification is `BLOCKED_BY_AUTHORITY`, not a source pass or Atlas/WBS promotion: the v1.0.1 implementation/test execution lacks an exact matching owner grant; runtime test evidence is also `NOT_OBSERVED` because the permitted venv is absent.

## Compact handoff

- `BASE_SHA`: `e98660b32078ac163b7b74655651bc55ad8315d`
- `HEAD_SHA`: `e98660b32078ac163b7b74655651bc55ad8315d`
- `TREE`: `d13a71821f6bf0fd116635918c0a26457c5b58df`
- `CHANGED_PATHS`: `.orchestration/remaining-work/runs/H0-PORTFOLIO-20261026/a04-post-adoption-verification.md`
- `TESTS`: none run; venv pytest executable absent
- `FINDING`: source structure and synthetic assertions align with the adopted Option B wording on inspected points; dynamic verification NOT_OBSERVED
- `BLOCKER`: current owner implementation grant binds H3-A04 Core v1.0.0 hashes, not adopted v1.0.1 hash
- `REPORT`: `.orchestration/remaining-work/runs/H0-PORTFOLIO-20261026/a04-post-adoption-verification.md`
