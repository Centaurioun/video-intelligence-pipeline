# Gate-0 Revision-18 Implementation Plan v4 — V4R-1 Contracts Review

**Lane:** `V4R-1`  
**Role:** `PLAN_V4_CONTRACTS_HELPERS_TYPES_SHELL_FV8`  
**Review mode:** independent, review-only  
**Review subject:** `3eda880caf261569c5bb2cad385ec0b9cda481a2`  
**Plan:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v4.md`  
**Plan blob:** `fc5599caeaabe32878e1b56de75207265bad3b59`  
**Branch:** `review/gate0-rev18-plan-v4-r1-contracts-v1`

No implementation, remediation, profile-freeze measurement, dependency installation, build/sign, Generation B, live Stage B, provider/model activity, protected-media activity, or plan/spec/ruling/owner mutation was performed.

## 1. Verdict

`LANE_VERDICT = BLOCKED`

V4 materially improves the failed v3 plan: V4-N01 is closed; the helper/type manifests now cover almost all named predecessor holes; repository fit, declared DAG acyclicity, exclusive writer ownership, historical fixture-name preservation, and v1/v2/v3 immutability all verify. Four remaining plan-level defects prevent mechanical closure of this lane:

- `V4R1-F01` — Task-1 concrete RED uses an unbound pytest fixture name.
- `V4R1-F02` — the declared repository-context/S7 fixture graph does not bind both fixtures to one repository authority.
- `V4R1-F03` — load-bearing `CensusFS` is specified only as prose and is absent from FV8's plan-owned machine-readable truth.
- `V4R1-F04` — shell source-to-sink IR does not normatively define how simple-command argv becomes the complete sink set, so alternate output sinks can escape the claimed static proof.

All four are `PLAN_REMEDIATION_WITHIN_APPROVED_REV18`. No architecture decision is required.

## 2. Frozen-base and repository verification

Independently resolved from GitHub:

- review subject: `3eda880caf261569c5bb2cad385ec0b9cda481a2`;
- plan blob: `fc5599caeaabe32878e1b56de75207265bad3b59`;
- author verification blob: `ddd21ffad01bd9d728c7211835def923af0b8c68`;
- v1 blob: `18ba38319aa67ed0995cb2cc3f8d04937f188dcc`;
- v2 blob: `e0eae8ea0a34a5f06c6d0d4e9ea11e62dc4ab1f2`;
- v3 blob: `aa63f52007d1e3d8b80e4c03dc1bdd5cb14468e6`;
- Revision-18 spec/ruling blobs: `21e651503bff6dc2b369ad45923d16a3af8adf1c` / `97c8c7e0ebddad715bf1002a44d71720965735d9`;
- final owner blob: `3f6230e8663e4267eddf7cada1608ea5396708b2`;
- binding v3 convergence blob: `138e1ac64839d76a1177baae6f05ac39523d27ba`;
- moderator v4 intake blob: `3722c6b8a1cf7072f3a898eb611461f14cf75bb6`.

The v3 subject to v4 review subject comparison is exactly one commit ahead / zero behind with the v3 subject as merge base. Only the v4 plan and author-verification memo were added in that comparison. The later freeze commit was not reviewed.

Repository-fit checks against the exact subject:

- every path explicitly marked `Create` in Tasks 1–15 is absent;
- intended existing modification surfaces `.gitignore` and `scripts/stage-b-build-app.sh` exist;
- `scripts/stage-b-evidence-dag.py`, marked `Modify/Create`, is absent and is therefore consistent with its declared mode;
- `tests/gate0/conftest.py` remains blob `8ffc1a82a6809250141148bfa8e1f279744d653d`, byte-identical to the v3 subject;
- the §11 writer table contains 45 paths with zero duplicate writer paths;
- `tests/gate0/conftest.py` is not a writer path.

## 3. V4-N01

**CLOSED.**

§9.1 is titled “Exact Tier-1 rows in numeric order” and mechanically lists rows 01 through 21 in numeric order. The prior false “in row order” condition is therefore removed/corrected without semantic change.

`V4_N01_CLOSED = YES`

## 4. V4-01 helper / fixture manifest

The §6 machine block contains 59 helper/fixture records. Independent parsing found:

- duplicate helper names: 0;
- historical `tests/gate0/conftest.py` fixture collisions: 0;
- every pytest-style `evidence_dag_*` fixture parameter actually present in Tasks 1–15 appears in the §6 manifest;
- predecessor holes such as `evidence_dag_authority`, `build_reference_case`, `descriptor_for`, `execute_descriptor`, `P2_INVALID_CASES`, Mach-O helpers, census builders, S7/N4a/signed-image/retention/row21/orchestrator/CLI/shell/repository-root helpers now have declared owners, signatures, return types and construction semantics.

However, two material defects remain.

### V4R1-F01 — Task-1 plan-contract fixture is unbound

**Class:** `MATERIAL_BLOCKER`

**Exact v4 location:** Task 1, concrete RED, lines 6289–6291; §6 `evidence_dag_plan_contract` record at lines 3987–3992.

Task 1 declares:

```python
def test_rev18_closed_enum_and_failure_sets():
    assert tuple(x.value for x in EvidenceFailureCode)==evidence_dag_plan_contract.enum_values("EvidenceFailureCode")
```

but the test function has no `evidence_dag_plan_contract` parameter. The same identifier is correctly used as a pytest fixture parameter in later Task-1 tests, confirming that the first occurrence is not a separately defined local value.

**Predecessor/convergence requirement:** V3R2-F01 / V4-01 requires every RED helper/fixture use to be mechanically defined and executable without executor invention; the moderator convergence states that a fresh executor must not have to invent helper/fixture location, signature, type or construction semantics.

**Consequence:** after the planned import-failure RED is repaired by Task 1 implementation, this exact test still cannot reach the stated GREEN result as written; it reaches an unbound-name failure unless the executor invents an unplanned test change.

**Repair authority:** plan-level closure within already approved Revision-18 authority; no architecture decision required.

### V4R1-F02 — repository context and S7 fixture lineage are not bound to one repository

**Class:** `MATERIAL_BLOCKER`

**Exact v4 location:** §5.6 lines 3648–3656; §6 lines 3813–3817, 3841–3866; Task 7 lines 6709–6714.

The declared fixture graph is mechanically inconsistent:

- `evidence_dag_tmp_git_repo(tmp_path) -> TmpGitRepo` creates an isolated test repository.
- `evidence_dag_s7_anchor(evidence_dag_tmp_git_repo, ...)` therefore creates the S7 anchor in that isolated repository.
- `evidence_dag_verified_repository_context(evidence_dag_authority) -> VerifiedRepositoryContext` does **not** consume the `TmpGitRepo` fixture.
- §5.6 simultaneously requires `verify_repository_context` to derive its candidate root from the installed module file and never from a caller root.
- `evidence_dag_anchored_s1` then combines that independently constructed repository context with the S7 anchor, and Task 7 requires `resolve_anchored_s1` to read the S1 blob at that S7 commit.

No plan-owned construction rule binds the verified context to the same repository that owns the temp S7 commit. A fresh executor must invent hidden global state, process-cwd mutation, module-location substitution, or another unlisted seam to make the two authorities coincide.

**Predecessor/convergence requirement:** V3R2-F01 / V4-01 requires exact minimum construction semantics for S7 and repository-root helpers and forbids executor invention. This also intersects the already approved V4-10 repository-root provenance rule, but closing the fixture construction is a plan-level matter.

**Consequence:** the exact Task-7 GREEN path is not deterministically constructible from the declared fixture interfaces, and different executors can create materially different repository-root authority behavior.

**Repair authority:** plan-level closure within approved Revision-18; no architecture decision required.

`V4_01_HELPER_MANIFEST_CLOSED = NO`

## 5. V4-02 shared type / callable contract and V4-07 FV8

The plan now provides 19 enums, 87 dataclass/type records and 73 callable records. Independent parsing found zero duplicate dataclass or callable records. The named predecessor holes are substantially present, including `LoadCommandDisposition`, `P2InvalidCase`, `NormativeAdversarialRow`, `derive_generation_identity`, `SignedImageProjection`, `project_signed_image`, `EvidenceDagOrchestrator`, `Tier1RowDefinition`, production `RetainedRow21Inputs`, `ExpectedInterface`, `ExpectedEnum`, `ExpectedDataclass`, shell IR, census records, oracle records, adversarial dispatch/probe records, `VerifiedRepositoryContext`, `AnchoredS1Handle`, private security leaves, P19/P20, result/package, Tier-1 and CLI surfaces.

The manifest contains no load-bearing bare `object`, `tuple[object,...]`, or untyped dictionary; the process environment is explicitly `dict[str, str]`.

One machine-verification omission remains.

### V4R1-F03 — load-bearing CensusFS protocol is outside FV8's machine-readable truth

**Class:** `MATERIAL_BLOCKER`

**Exact v4 location:** §5.2 lines 2512–2517; §5.3 `canonicalize_path_v1` and `capture_stable_census` at lines 2523–2557; §5.10 lines 3683–3685; FV8 lines 6235–6238.

`CensusFS` is a load-bearing production protocol: both `canonicalize_path_v1(..., fs: CensusFS)` and `capture_stable_census(..., fs: CensusFS)` consume it. Its five methods and exact signatures are stated only in prose after the §5.2 JSON block:

- `list_entries`;
- `lstat_kind`;
- `readlink_bytes`;
- `read_file_bytes`;
- `path_exists`.

But §5.10 defines **the three JSON blocks in §§5.1–5.3** as the complete FV8 source of truth, and §10.8 instantiates only `ExpectedEnum`, `ExpectedDataclass` and `ExpectedInterface` records from those blocks. There is no `CensusFS` record in those machine blocks and no callable records for its five methods.

**Predecessor/convergence requirement:** V3R2-F02 / V4-02 requires every load-bearing type/callable to be exact; V3R2-F07 / V4-07 requires a complete plan-owned expected-interface manifest that cannot be internally self-consistent while omitting a downstream-consumed surface.

**Consequence:** an implementation can preserve the annotations `fs: CensusFS` while changing or weakening the actual protocol method surface, and FV8 as written has no plan-owned record against which to compare that shape. The manifest therefore remains incomplete despite the 19/87/73 counts.

**Repair authority:** plan-level type/interface-verification closure within approved Revision-18; no architecture decision required.

`V4_02_TYPE_INTERFACE_CLOSED = NO`  
`V4_07_FV8_MANIFEST_CLOSED = NO`

## 6. V4-03 shell data-flow proof

V4 correctly adds assignment/source-variable IR absent from v3:

- `ShellAssignment`, `ShellArgvToken`, `ShellCommand`, `ShellSink`, `ShellContract`;
- recursive alias resolution;
- unbound-variable/cycle failure;
- exact non-empty guards;
- S2 → codesign entitlements, identity → codesign sign, sealed destination → build/codesign subject requirements;
- stale fallback/discovery/rerender/N5-extraction prohibitions;
- unsupported shell **syntax** fail-closed;
- Task 15 remains pytest + `bash -n` only.

The frozen-base script still contains the expected historical RED state (`BUILD_ROOT`, `PRODUCT`, discovery, entitlement rerender and codesign extraction), so the RED reason is valid.

A mechanical sink-extraction gap remains.

### V4R1-F04 — shell sink classification is not a closed parser contract

**Class:** `MATERIAL_BLOCKER`

**Exact v4 location:** §5 `ShellSinkKind` lines 330–337 and `ShellSink` lines 1874–1893; §8.10 lines 6110–6126; Task 15 lines 7280–7336.

The grammar admits a generic “simple command argv” form, while the IR stores already-classified sink records. The plan does not define a closed command allowlist or a deterministic command/argv-to-`ShellSinkKind` extraction rule for all output-affecting commands/options. It specifies what must be true **after** sink classification, but not the complete mechanical rule that proves the classifier found every build/copy/final subject sink.

In particular, “unsupported syntax fails closed” does not make an otherwise syntactically valid simple command unsupported, and the plan does not bind every such command that can write/copy/build/sign to an exact sink interpretation. Therefore the parser implementation itself can decide which argv positions become `BUILD_DESTINATION` or `COPY_DESTINATION`. A plan-conforming test implementation can consequently under-report an alternate output-affecting argv and still make the recorded sink graph satisfy `contract_source_reaches_sink` and the “each recorded copy sink” checks.

**Predecessor/convergence requirement:** V3R2-F03 / V4-03 requires mechanical source→sink binding and forbidden alternate-sink detection so parser strength cannot vary while satisfying the plan.

**Consequence:** the repaired shell can still route an output through an unclassified simple-command destination while the static proof reasons only over the parser's incomplete sink set. Raw/string absence is improved, but full sink completeness is not yet proved.

**Repair authority:** plan-level static-verification closure within approved Revision-18; no architecture decision required.

`V4_03_SHELL_DATAFLOW_CLOSED = NO`

## 7. Repository DAG / writer safety / Tasks 1–15 TDD regression

### Repository and graph

- task count: 16;
- declared dependencies all point backward in topological order 1..16;
- no cycle found;
- consumed production surfaces are ordered behind their declared producer tasks;
- writer paths: 45;
- duplicate writer paths: 0;
- rolling-frontier writer topology is safe when the declared predecessor rule is obeyed.

`TASK_GRAPH_ACYCLIC = YES`  
`ROLLING_FRONTIER_SAFE = YES`  
`DUPLICATE_WRITER_PATHS = 0`

### Tasks 1–15 TDD

Every Task 1–15 section contains:

- concrete Python RED content;
- exact RED command;
- stated expected RED reason;
- minimal implementation scope;
- exact GREEN command;
- expected GREEN result;
- exact `git add`;
- exact `git commit`.

However, this is not enough for TDD closure because `V4R1-F01` makes Task 1's exact GREEN unattainable as written, and `V4R1-F02` leaves the Task-7 fixture construction path underdetermined.

`TASKS_1_15_TDD_CLOSED = NO`

## 8. Preserved authority / non-widening

I found no reason to reopen unrelated Revision-18 architecture, Option-A/A2R/M1R/C², evidence classes, node vocabulary, five-field N4a retained primitive, P19/P20 semantics, Gate promotion, or runtime authorization.

`V1_V2_V3_UNCHANGED = YES`  
`ARCHITECTURE_WIDENING = NO`

Current evidence/authorization claims were not upgraded. No runtime evidence was collected.

## 9. Closure matrix

```text
BASE_VERIFIED=YES
LANE_VERDICT=BLOCKED
MATERIAL_FINDINGS=V4R1-F01,V4R1-F02,V4R1-F03,V4R1-F04
NONBLOCKING_FINDINGS=NONE
ARCHITECTURE_DECISION_FINDINGS=NONE
V4_N01_CLOSED=YES
V4_01_HELPER_MANIFEST_CLOSED=NO
V4_02_TYPE_INTERFACE_CLOSED=NO
V4_03_SHELL_DATAFLOW_CLOSED=NO
V4_07_FV8_MANIFEST_CLOSED=NO
TASK_GRAPH_ACYCLIC=YES
ROLLING_FRONTIER_SAFE=YES
DUPLICATE_WRITER_PATHS=0
TASKS_1_15_TDD_CLOSED=NO
V1_V2_V3_UNCHANGED=YES
ARCHITECTURE_WIDENING=NO
PLAN_MUTATED=NO
IMPLEMENTATION_EXECUTED=NO
```
