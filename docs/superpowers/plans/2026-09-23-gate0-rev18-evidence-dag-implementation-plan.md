# Gate-0 Revision-18 Evidence-DAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Gate-0 Revision-18 Recovery Evidence-DAG and its Tier-1 synthetic enforcement surface without executing Generation B, a live Stage-B probe, profile-freeze measurement, dependency installation, build/sign, provider/model activity, or protected-media work.

**Architecture:** Add an isolated Evidence-DAG implementation surface under `src/gate0/feasibility/macos_stage_b_evidence_*.py`, preserving the existing v1/v2/v3 Gate-0 runtime and Swift sandbox runner as historical/parallel surfaces. The new modules implement verifier-owned authority derivation, A2R/M1R runtime eligibility, closed Mach-O parsing, stable two-census native-closure derivation, Git-object anchor/seal/package mechanics, reference/retention closure, result artifacts, and the phase-aware Tier-1 gate. Tests are synthetic and deterministic; any future real profile-freeze measurement or Generation-B event remains separately owner-authorized.

**Tech Stack:** CPython, standard library only for the new Evidence-DAG surface (`dataclasses`, `enum`, `hashlib`, `json`, `os`, `pathlib`, `plistlib`, `struct`, `subprocess`, `typing`), existing `gate0.canonical_json` / `gate0.identity` helpers, `pytest`, Git CLI for object plumbing. No new package dependency.

**Spec:** `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` at review subject `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb`, blob `21e651503bff6dc2b369ad45923d16a3af8adf1c`.

**Final owner approval:** `docs/agent-runs/run-20260923-gate0-rev18-independent-review-v1/owner-approved-final-rev18-design.md` at commit `51c18a8f96f54b670ef6c7d8b9c2700828a0c3c1`, blob `3f6230e8663e4267eddf7cada1608ea5396708b2`.

**Historical frozen plan:** `docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md`, blob `827ad4e19f56812562dc93376a36f33204800a8d`. It is reference-only and MUST NOT be executed or edited; this plan supersedes it for Revision-18 implementation planning.

## Global Constraints

- Authority order for implementation: explicit current owner authorization > final owner-approved Revision-18 spec/ruling > this plan > task packet > controller > child implementation choice.
- This plan does **not** authorize implementation execution. A later explicit implementation authorization is required.
- `PYTHON_NATIVE_CLOSURE_BASELINE = NOT_OBSERVED` remains true throughout ordinary implementation/testing.
- `GENERATION_B_ELIGIBILITY = BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE` remains true until a separately authorized real profile-freeze measurement produces MEASURED digest/count evidence and a later owner-approved seed-profile record pins it.
- Tests MUST NOT run `otool`, `file`, Homebrew, pip, dependency installation, `codesign`, real build/sign, live Stage B, Generation B, provider/model calls, protected/archive media, or host-wide scans.
- All runtime-profile, filesystem, Mach-O, signing, Git-object, S1/S2/S3/S4, seal and package tests use synthetic fixtures under `tmp_path` or an isolated temporary Git repository.
- Test interpreter precondition: before Task 1, the implementation controller resolves an **already available** Python interpreter as `GATE0_PY` and verifies `"$GATE0_PY" -m pytest --version` reports `pytest 8.3.3`, matching `requirements/gate0.lock`. This plan does not authorize installing Python or pytest. The test interpreter is tooling only and is never evidence for the frozen A2R CPython 3.14.7 runtime subject.
- Existing v1/v2/v3 Gate-0 tests and behavior remain unchanged unless a task explicitly lists a file to modify.
- No producer/config/runtime field may select verifier security truth: authority tuple, generation identity, runtime roots, native baseline, optional seeds, parser policy, dependency inventory, retention mode, or oracle.
- `OPTIONAL_TOOL_SEED_REGISTRY_V1 = []`.
- `PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32`.
- M1R ordinary-file classification and native-container parsing are separate functions:
  - `M1R_NATIVE_CANDIDATE_CLASSIFIER_V1(bytes)`
  - `MACHO_NATIVE_CONTAINER_PARSE_V1(bytes)`
- The owner-approved nonblocking `RR18-2-N01` becomes an implementation test obligation: exact lengths `0,1,2,3` MUST each return `NON_NATIVE` and MUST invoke the native parser zero times.
- No raw stable-census namespace rows, raw symlink targets, absolute personal roots, native source binaries, or host-wide discovery graph become new durable evidence artifacts.
- The implementation may create capability code for future profile-freeze measurement, but MUST NOT perform the real measurement in this implementation task.
- No destructive Git: no hard reset, `git clean`, force push, reflog expiration, recovery-object pruning, or branch/worktree destruction without separate authorization.
- Before implementation starts, create an isolated worktree using `superpowers:using-git-worktrees`.
- Every behavior-changing task uses `superpowers:test-driven-development`; unexpected failures use `superpowers:systematic-debugging`; completed task/feature review uses `superpowers:requesting-code-review`; final completion uses `superpowers:verification-before-completion`.

## Implementation-Run Preconditions

Before Task 1 on the later authorized implementation worktree:

1. resolve `GATE0_PY` to an already-present interpreter;
2. run `"$GATE0_PY" -m pytest --version` and require `pytest 8.3.3`;
3. run `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q` and persist the exact baseline result/count in `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md` before any code edit;
4. if the interpreter/pytest or baseline suite cannot run without installation, STOP with `GATE0_REV18_IMPLEMENTATION_BLOCKED_LOCAL_TEST_ENV` — do not install anything under this plan.

The baseline result is regression evidence only; it is not A2R runtime evidence and does not change `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`.

## Review Focus

The five highest-risk implementation failures to pin explicitly:

1. **Arbitrary ordinary files are accidentally fed into the native parser.** The M1R wrapper must return `NON_NATIVE` for all unlisted first-four-byte prefixes, including the owner-approved `0/1/2/3` length family, while direct governed native-parser entry rejects unlisted magic.
2. **Stable-census race or symlink nontermination.** Two complete namespace observations plus native digest stability must detect visible insertion/removal/rename/type/retarget/native-byte drift, and every resolver invocation must terminate at the project-owned 32-hop bound.
3. **Parser-library knowledge widens authority.** All supported Mach-O container/header/load-command behavior must come from project-owned tables; unknown commands and unsupported listed encodings fail closed.
4. **Producer or runtime configuration selects security truth.** S3/S4 are exact echoes only; verifier independently derives authority, generation identity, roots, profile state, parser policy and Domain-P/H membership.
5. **Capability evidence is confused with event evidence.** Pre-entry Tier-1 rows 2/4 prove enforcement capability only; retained N4a event evidence is required later for generation-specific re-assertion. Synthetic tests never establish that Generation B or N4a occurred.

---

## Scope Check

Revision 18 is one coupled implementation chain, not several independently shippable products. The dependency path is:

`closed constants/tables → Mach-O parser + runtime classifier/census → A2R/M1R S1 derivation → authority/snapshots → Git anchor → N4a capability boundary → seal/projection → S8/policy → results/references/retention/package → Tier-1 gate → orchestration/CLI`.

The units below are separate reviewable tasks but share interfaces and therefore belong to one implementation plan.

---

## File Structure

### Create — Evidence-DAG core

| File | Responsibility |
|---|---|
| `src/gate0/feasibility/macos_stage_b_evidence_constants.py` | Closed Revision-18 tokens, owner-approved profile constants, table vocabularies, failure-code/predicate ids, path limit, optional registry and retention/reference enums. |
| `src/gate0/feasibility/macos_stage_b_evidence_macho.py` | Pure bytes-in Mach-O container/Header64/load-command parser implementing the project-owned 8/54/43 tables. |
| `src/gate0/feasibility/macos_stage_b_evidence_runtime.py` | `PATH_CANONICALIZATION_V1`, M1R candidate classifier, stable two-census capture, native manifest serialization, base/venv/keg eligibility and Domain-P/H helpers. |
| `src/gate0/feasibility/macos_stage_b_evidence_authority.py` | Future-controller authority tuple derivation, owner-record resolution, generation identity, S3/S4 echo coherence. |
| `src/gate0/feasibility/macos_stage_b_evidence_git.py` | Git object reads/writes/diffs/reference resolution. Only Evidence-DAG module allowed to invoke Git subprocesses. |
| `src/gate0/feasibility/macos_stage_b_evidence_snapshot.py` | Verifier-produced canonical S1/S2/S3/S4 snapshots and P3a/P3b/P4/P24 pure checks. |
| `src/gate0/feasibility/macos_stage_b_evidence_anchor.py` | S7 anchor creation/re-read and P18a/P18b/P18c checks. |
| `src/gate0/feasibility/macos_stage_b_evidence_boundary.py` | N4a handoff dataclasses, immutable-object measurements, fixed private test leaf oracle seam, and same-invocation capability checks. |
| `src/gate0/feasibility/macos_stage_b_evidence_projection.py` | Read-only signed-image projection, superblob/CodeDirectory projection policy, P11/P12/P13 inputs. |
| `src/gate0/feasibility/macos_stage_b_evidence_seal.py` | N4b exclusive sealed destination, S9 commit creation/re-read, P5a/P5b/P6 bookkeeping. |
| `src/gate0/feasibility/macos_stage_b_evidence_s8.py` | Exact S8 capture/retention semantics, type-strict policy derivation/comparison, P7/P8/P10. |
| `src/gate0/feasibility/macos_stage_b_evidence_references.py` | Four reference classes/arms including future-controller authority arm (d), P19. |
| `src/gate0/feasibility/macos_stage_b_evidence_retention.py` | P20 Mode A/Mode B total partition and no-selector rule. |
| `src/gate0/feasibility/macos_stage_b_evidence_results.py` | S11/S12/S10 production, ordering, P9/P14/P15/P16/P17. |
| `src/gate0/feasibility/macos_stage_b_evidence_package.py` | S13 additive package and P21. |
| `src/gate0/feasibility/macos_stage_b_evidence_gate.py` | 21-row phase-aware Tier-1 evaluator, P22/P23 and static coverage checks. |
| `src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py` | N1…N8 state machine; no direct security derivation. |

### Create — CLI

- `scripts/stage-b-evidence-dag.py` — thin synthetic/preparation CLI over the orchestrator. It MUST expose no caller-supplied operational signed-bundle selector for N5.

### Create — tests

- `tests/gate0/unit/test_evidence_constants.py`
- `tests/gate0/unit/test_evidence_macho.py`
- `tests/gate0/unit/test_evidence_runtime.py`
- `tests/gate0/unit/test_evidence_authority.py`
- `tests/gate0/unit/test_evidence_git.py`
- `tests/gate0/unit/test_evidence_snapshot.py`
- `tests/gate0/unit/test_evidence_anchor.py`
- `tests/gate0/unit/test_evidence_boundary.py`
- `tests/gate0/unit/test_evidence_projection.py`
- `tests/gate0/unit/test_evidence_seal.py`
- `tests/gate0/unit/test_evidence_s8.py`
- `tests/gate0/unit/test_evidence_references.py`
- `tests/gate0/unit/test_evidence_retention.py`
- `tests/gate0/unit/test_evidence_results.py`
- `tests/gate0/unit/test_evidence_package.py`
- `tests/gate0/unit/test_evidence_gate.py`
- `tests/gate0/unit/test_evidence_orchestrator.py`
- `tests/gate0/unit/test_evidence_adversarial.py`
- `tests/gate0/unit/test_stage_b_evidence_dag_cli.py`

### Modify

- `tests/gate0/conftest.py` — append isolated Evidence-DAG synthetic fixture factories; do not alter existing v1/v2/v3 fixture semantics.
- `scripts/stage-b-build-app.sh` — only in the explicit boundary-integration task: accept verifier-frozen render/sign inputs and a verifier-owned sealed destination; do not execute the script in tests.
- `.gitignore` — ensure transient build/census scratch remains untracked if not already covered.

### Explicitly preserve

Unless a later reviewed blocker proves otherwise, leave these historical/current surfaces unchanged:

- `src/gate0/feasibility/macos_stage_b_contract.py`
- `src/gate0/feasibility/macos_stage_b_v3_schema.py`
- `src/gate0/feasibility/macos_stage_b_v3_predicates.py`
- `src/gate0/feasibility/macos_stage_b_verdict.py`
- `src/gate0/feasibility/macos_stage_b_worker.py`
- `scripts/stage-b-signed-controller.py`
- `macos/stage_b/**`
- existing `schemas/gate0/**`
- existing v1/v2/v3 tests.

---

### Task 1: Freeze the Revision-18 closed vocabulary in code

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- Create: `tests/gate0/unit/test_evidence_constants.py`

**Interfaces:**
- Produces: `EvidenceFailureCode`, `ReferenceClass`, `RetentionMode`, `ContainerDisposition`, `LoadCommandDisposition`, `PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1`, `OPTIONAL_TOOL_SEED_REGISTRY_V1`, immutable A2R/M1R constants, and literal project-owned parser tables consumed by Tasks 2–12.

- [ ] **Step 1: Write failing closed-vocabulary tests**

```python
from gate0.feasibility.macos_stage_b_evidence_constants import (
    PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1,
    OPTIONAL_TOOL_SEED_REGISTRY_V1,
    MACHO_HEADER64_FIELDS_V1,
    MACHO_LOAD_COMMAND_POLICY_V1,
    MACHO_LOAD_COMMAND_STRUCTURE_V1,
)

def test_revision18_closed_counts_and_constants():
    assert PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 == 32
    assert OPTIONAL_TOOL_SEED_REGISTRY_V1 == ()
    assert len(MACHO_HEADER64_FIELDS_V1) == 8
    assert len(MACHO_LOAD_COMMAND_POLICY_V1) == 54
    accepted = {
        value for value, row in MACHO_LOAD_COMMAND_POLICY_V1.items()
        if row.disposition.name in {"DEPENDENCY_EDGE", "SUPPORTED_NONEDGE"}
    }
    assert len(accepted) == 43
    assert accepted == set(MACHO_LOAD_COMMAND_STRUCTURE_V1)
```

- [ ] **Step 2: Run the targeted test and confirm RED**

Run:

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_constants.py -q
```

Expected: FAIL because `macos_stage_b_evidence_constants` does not exist.

- [ ] **Step 3: Implement immutable enums/dataclasses/tables**

Use frozen dataclasses for rows and literal table values copied from Revision-18 §12.2.1–§12.2.2. Do not derive accepted commands from Python/parser-library symbolic names at runtime.

```python
from dataclasses import dataclass
from enum import Enum

PATH_CANONICALIZATION_MAX_SYMLINK_HOPS_V1 = 32
OPTIONAL_TOOL_SEED_REGISTRY_V1: tuple[str, ...] = ()

class LoadCommandDisposition(str, Enum):
    DEPENDENCY_EDGE = "DEPENDENCY_EDGE"
    SUPPORTED_NONEDGE = "SUPPORTED_NONEDGE"
    REJECT_UNSUPPORTED = "REJECT_UNSUPPORTED"

@dataclass(frozen=True)
class HeaderField:
    offset: int
    width: int
    name: str

MACHO_HEADER64_FIELDS_V1 = (
    HeaderField(0, 4, "magic"),
    HeaderField(4, 4, "cputype"),
    HeaderField(8, 4, "cpusubtype"),
    HeaderField(12, 4, "filetype"),
    HeaderField(16, 4, "ncmds"),
    HeaderField(20, 4, "sizeofcmds"),
    HeaderField(24, 4, "flags"),
    HeaderField(28, 4, "reserved"),
)
```

Copy all 54 numeric policy rows and all 43 accepted structural rows exactly from the approved spec.

- [ ] **Step 4: Add bijection and duplicate tests**

Assert no duplicate numeric keys, 43 accepted values, exact accepted↔structure set equality, 29 predicate ids, 29 failure codes, four P19 classes and two P20 modes.

- [ ] **Step 5: Run GREEN**

Run the targeted test; expected PASS.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_constants.py tests/gate0/unit/test_evidence_constants.py
git commit -m "feat(gate0): add Revision-18 evidence constants"
```

---

### Task 2: Implement the project-owned Mach-O parser

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_macho.py`
- Create: `tests/gate0/unit/test_evidence_macho.py`

**Interfaces:**
- Consumes: parser tables from Task 1.
- Produces:
  - `classify_container_magic(data: bytes) -> ContainerDisposition`
  - `parse_native_container(data: bytes) -> ParsedMachO`
  - `extract_dependency_edges(parsed: ParsedMachO) -> tuple[str, ...]`
  - immutable parsed objects used by Tasks 3 and 8.

- [ ] **Step 1: Write RED tests for Header64 and FAT boundaries**

```python
def test_header64_is_exactly_32_bytes_and_commands_start_at_32():
    image = make_thin_arm64(ncmds=0, commands=b"")
    parsed = parse_native_container(image)
    assert parsed.header.header_size == 32
    assert parsed.load_command_region == (32, 32)

def test_supported_magic_with_truncated_header_fails_closed():
    with pytest.raises(MachOValidationError):
        parse_native_container(bytes.fromhex("cffaedfe") + b"\x00" * 20)
```

Add FAT32/FAT64 tests for zero slices, metadata overlap, out-of-bounds, overlap, alignment, FAT64 reserved, unrelated opaque slices, selected inner/outer CPU agreement and exactly one supported arm64 slice.

- [ ] **Step 2: Run RED**

Expected: module missing.

- [ ] **Step 3: Implement bytes-only decoding**

Use explicit `int.from_bytes(..., "little"/"big", signed=False)` and mathematical Python integers. Never call `otool`, `file`, ctypes Mach-O helpers or third-party parsers.

```python
def _u32(data: bytes, offset: int, endian: str) -> int:
    end = offset + 4
    if end > len(data):
        raise MachOValidationError("TRUNCATED_U32")
    return int.from_bytes(data[offset:end], endian, signed=False)
```

- [ ] **Step 4: Implement exact Header64 validation**

Enforce magic `0xfeedfacf` as decoded under the approved little-endian byte law, cputype `0x0100000c`, cpusubtype exactly 0 or 1, 32-byte header, and `32 + sizeofcmds <= selected_slice_length`. Filetype/flags/reserved are raw decoded fields without independent V1 rejection.

- [ ] **Step 5: Implement all 54 command dispositions and 43 accepted structure validators**

Unknown numeric command → `REJECT_UNSUPPORTED`; do not strip `LC_REQ_DYLD`. Validate exact `cmdsize`, string offsets/NUL/padding, `LC_SEGMENT(_64)` section formulas, `LC_BUILD_VERSION` tool formula, global 8-byte alignment, exactly `ncmds`, and exact `sizeofcmds` consumption.

- [ ] **Step 6: Add one parameterized fixture per numeric-policy row and one per accepted structure row**

Define test-only helpers in `test_evidence_macho.py`: `build_minimal_command_fixture(cmd_value: int) -> bytes` constructs the smallest spec-valid command for the row, and `exercise_command_fixture(command_bytes: bytes, cmd_value: int) -> LoadCommandDisposition` embeds it in a minimal valid thin image and returns the project disposition observed from the production parser.

```python
@pytest.mark.parametrize("cmd_value", sorted(MACHO_LOAD_COMMAND_POLICY_V1))
def test_every_numeric_policy_row_has_a_fixture(cmd_value):
    data = build_minimal_command_fixture(cmd_value)
    disposition = MACHO_LOAD_COMMAND_POLICY_V1[cmd_value].disposition
    assert exercise_command_fixture(data, cmd_value) == disposition
```

- [ ] **Step 7: Run GREEN and commit**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_macho.py -q
git add src/gate0/feasibility/macos_stage_b_evidence_macho.py tests/gate0/unit/test_evidence_macho.py
git commit -m "feat(gate0): add closed Mach-O parser"
```

---

### Task 3: Implement M1R path canonicalization, wrapper classification and stable census

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_runtime.py`
- Create: `tests/gate0/unit/test_evidence_runtime.py`
- Modify: `tests/gate0/conftest.py` (append new fixture factories only)

**Interfaces:**
- Consumes: Task-1 constants, Task-2 native parser.
- Produces:
  - `canonicalize_path_v1(...)`
  - `m1r_native_candidate_classifier_v1(data: bytes, *, native_parser=parse_native_container)`
  - `capture_stable_census(base_root, venv_root, *, fs) -> StableCensusResult`
  - `serialize_native_manifest(result) -> bytes`
  - `derive_python_base_runtime_root(...)`
  - `derive_run_scoped_venv_root(generation_identity)`
  - `derive_ffmpeg_keg_root(ffmpeg_path, ffprobe_path)`
  - Domain-P/H membership helpers.

- [ ] **Step 1: RED — parameterize owner-approved RR18-2-N01 family**

```python
@pytest.mark.parametrize("payload", [b"", b"x", b"xy", b"xyz"])
def test_short_ordinary_files_are_non_native_without_parser_call(payload):
    calls = 0
    def parser(_: bytes):
        nonlocal calls
        calls += 1
        raise AssertionError("native parser must not be called")
    assert m1r_native_candidate_classifier_v1(payload, native_parser=parser) == "NON_NATIVE"
    assert calls == 0
```

This exact test family is mandatory and closes the owner-approved plan/test obligation.

- [ ] **Step 2: RED — wrapper/parser layering**

Test unlisted 4-byte ordinary prefix → `NON_NATIVE`; listed rejected magic → `UNSUPPORTED_MACHO_CANDIDATE`; listed supported malformed bytes → unsupported candidate; supported valid → native member. Direct `parse_native_container` with unlisted magic must reject.

- [ ] **Step 3: RED — 32-hop total canonicalization**

Create a synthetic filesystem adapter rather than host symlink mutation. Test 31 hops, exactly 32 hops, attempted 33rd, self-cycle, two-link cycle, changing fresh path identities, dangling, permission/I/O failure and directory symlink rejection.

- [ ] **Step 4: Implement explicit filesystem adapter protocol**

```python
class CensusFS(Protocol):
    def lstat_kind(self, path: PurePath) -> EntryKind: ...
    def listdir(self, path: PurePath) -> tuple[str, ...]: ...
    def readlink_bytes(self, path: PurePath) -> bytes: ...
    def read_file_bytes(self, path: PurePath) -> bytes: ...
```

Production adapter may use `os.lstat/os.scandir/os.readlink/open`; unit tests inject a deterministic fake. Canonicalization must enforce the project 32-hop ceiling itself.

- [ ] **Step 5: RED — two complete census equality**

Test insertion/removal/rename/type change/symlink retarget/native-byte drift/non-native→native/native→non-native and unchanged control. Ordinary non-native content change with unchanged namespace/classification must pass.

- [ ] **Step 6: Implement Census A/B**

Retain Census-A native immutable byte images transiently. Census B reconstructs the complete namespace and rechecks native classification/digests. No census rows are serialized into tracked evidence.

- [ ] **Step 7: Implement canonical native manifest serialization**

Rows are exactly scope tag + canonical root-relative UTF-8 bytes + SHA-256, bytewise sorted, duplicates forbidden, with deterministic serialization and terminal newline law copied from the spec.

- [ ] **Step 8: Implement A2R/M1R root/keg/profile checks without measuring the real host**

Functions accept explicit paths/bytes/stat adapters. Tests use synthetic `/opt/homebrew/Cellar/...` path objects. Current baseline API returns `NOT_OBSERVED` unless supplied a separately pinned owner profile record; no test may create a real authoritative baseline.

- [ ] **Step 9: Run GREEN and commit**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_runtime.py -q
git add src/gate0/feasibility/macos_stage_b_evidence_runtime.py tests/gate0/unit/test_evidence_runtime.py tests/gate0/conftest.py
git commit -m "feat(gate0): add M1R stable runtime closure"
```

---

### Task 4: Implement verifier-derived authority, generation identity and closed S3/S4 echoes

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_authority.py`
- Create: `tests/gate0/unit/test_evidence_authority.py`

**Interfaces:**
- Produces `AuthorityTuple`, `derive_authority_tuple(repo, controller_commit)`, `derive_generation_identity(...)`, `validate_s3_echo(...)`, `validate_s4_a2r_m1r_echo(...)`.

- [ ] **Step 1: RED — authority never comes from S3/S4**

Mutate every S3 authority echo one at a time and expect `AUTHORITY_ECHO_MISMATCH`. Supply extra/missing/duplicate/alias S4 A2R/M1R keys and expect P25 failure.

- [ ] **Step 2: RED — generation identity**

Test deterministic identity, reuse detection against committed prior S10 manifests, and no producer override.

- [ ] **Step 3: Implement exact future-controller authority arm**

Resolve Revision-18 ruling bytes from `base_controller_commit:repository_path`, validate decision id and digest, and require strict ancestry as specified. Owner/reviewer/moderator commits are separately pinned evidence and may not substitute for controller-derived runtime authority.

- [ ] **Step 4: Implement exact S4 active-state schemas**

`NOT_OBSERVED`: digest/count keys absent. Future owner-pinned state: digest/count both required. Every undeclared key fails, including non-security keys.

- [ ] **Step 5: GREEN + commit**

---

### Task 5: Implement Git object plumbing and reference primitives

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_git.py`
- Create: `tests/gate0/unit/test_evidence_git.py`

**Interfaces:**
- Only module permitted to shell out to `git`.
- Produces commit/tree/blob read/write functions, strict ancestry, exact `commit:path` byte reads, additive diff checks and isolated temporary-repository helpers.

- [ ] **Step 1: RED — object identity, not mutable path**

Build a temporary Git repo, mutate worktree bytes after commit and prove `read_blob_at(commit, path)` returns committed bytes.

- [ ] **Step 2: RED — additive diff semantics**

Create S7/S9/S13 synthetic commits and detect modified/deleted/renamed/type-changed paths using `git diff --diff-filter=MDRT --name-only`.

- [ ] **Step 3: Implement subprocess wrapper**

Use `subprocess.run(..., check=True, capture_output=True)` with argv arrays only; no shell. Normalize failures into Evidence-DAG errors without parsing localized human text when an exit status/object absence suffices.

- [ ] **Step 4: GREEN + commit**

---

### Task 6: Implement canonical S1/S2/S3/S4 snapshots and dependency inventory

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_snapshot.py`
- Create: `tests/gate0/unit/test_evidence_snapshot.py`

**Interfaces:**
- Consumes Tasks 3–5.
- Produces immutable bytes for S1/S2/S3/S4, `render_s2_from_s1(s1_bytes: bytes) -> bytes`, and P3a/P3b/P4/P24 capability checks.

- [ ] **Step 1: RED — S1 is verifier-derived**

Supply producer-authored dependency lists/family/order/optional seeds and assert they are ignored/rejected. Build S1 only from authorized seeds plus deterministic fixed-point closure.

- [ ] **Step 2: Implement context-sensitive graph fixed point**

Traversal key is exactly `(canonical_source_identity, originating_governed_executable_context)`. Resolve `@loader_path`, `@executable_path`, `@rpath`, system exclusions, Domain P/H, global de-dup and family/order using Census-A immutable native bytes.

- [ ] **Step 3: RED/GREEN — same-byte rule**

Inject an adapter that returns different bytes on a second read; implementation must never ask for the second read when parsing/materializing a captured native subject.

- [ ] **Step 4: Implement S2/S3/S4**

Implement `render_s2_from_s1` as the sole Revision-18 entitlement renderer: it accepts exact frozen canonical S1 bytes, parses only the renderer-effective roles declared by the spec, and returns exact S2 entitlement bytes. Use canonical JSON/text helpers; S3/S4 contain echoes only. Validate C² envelope fields `execution_mode` and `target_safety_validation_ref` without adding a new target-safety predicate.

- [ ] **Step 5: GREEN + commit**

---

### Task 7: Implement S7 anchor and frozen-input immutability checks

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_anchor.py`
- Create: `tests/gate0/unit/test_evidence_anchor.py`

**Interfaces:**
- Consumes Task 5 Git plumbing + Task 6 snapshots.
- Produces `create_s7_anchor(...)`, `verify_anchor_bytes(...)`, anchored digest map.

- [ ] **Step 1: RED — exact closed anchor set**

Test missing path, extra path, mutated path and wrong parent.

- [ ] **Step 2: Implement additive S7 commit**

S7 adds exactly the closed frozen inputs over the governed parent and re-reads every blob from Git before returning success.

- [ ] **Step 3: RED/GREEN — post-boundary immutability**

Synthetic post-build worktree mutation must make P18b fail; no real build is run.

- [ ] **Step 4: Commit**

---

### Task 8: Implement the N4a capability boundary and fixed private test oracle seam

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_boundary.py`
- Create: `tests/gate0/unit/test_evidence_boundary.py`

**Interfaces:**
- Consumes Task-6 `render_s2_from_s1` and produces immutable `N4ABoundaryPrimitive` containing renderer-input and signer-entitlement SHA-256/octet measurements plus continuity metadata.
- Does **not** execute build/sign in tests.

- [ ] **Step 1: RED — immutable-object handoff**

Test that the exact S1 bytes object measured at the boundary is the object passed to `render_s2_from_s1`, and that the exact resulting S2 bytes object measured at the boundary is the object passed to the build/sign adapter; equal-value recomputation is insufficient.

- [ ] **Step 2: Implement one production core with a private leaf measurer**

The production call path has a fixed private measurer. Test code may substitute only that leaf inside the test process. No CLI/env/config/callback/registry/public setter selects it.

- [ ] **Step 3: RED — negative oracle/import surface**

Assert the test oracle module/leaf is absent from production dependency manifests, install roots and ordinary production import resolution. Add scanner tests for forbidden `measurer=`, setter, registry, callback, plugin/provider patterns.

- [ ] **Step 4: RED — replay/duplicate/stale capability**

A second use or stale capability token fails before seal creation.

- [ ] **Step 5: GREEN + commit**

---

### Task 9: Implement signed-output projection and S9 seal

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Create: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Create: `tests/gate0/unit/test_evidence_projection.py`
- Create: `tests/gate0/unit/test_evidence_seal.py`

**Interfaces:**
- Consumes Tasks 2, 5, 8.
- Produces privacy-reduced projection bytes, closed `identity.json`, exclusive transient sealed destination, S9 commit B and P5a/P5b/P11/P12/P13 checks.

- [ ] **Step 1: RED — projection accounting**

Every signed-image superblob member must be retained byte-exact or elided-with-digest. Supported `nSpecialSlots=7`; slots −4 and −6 must be all-zero unbound state.

- [ ] **Step 2: Implement privacy projection**

Do not retain Requirements/CMS bytes; retain their permitted measurement digests only. Opaque CodeDirectory is outside textual privacy scan.

- [ ] **Step 3: RED — forbidden personal classes**

Inject declared/textual email, certificate common name, designated requirement expression, standalone team-id field and personal-name field; expect privacy failure.

- [ ] **Step 4: RED — exclusive seal destination**

An existing destination fails; a caller-provided signed-bundle path cannot select N5 subject. Tests use a fake signed-image byte tree, not a real app.

- [ ] **Step 5: Implement S9 commit**

Require `parent(B)=S7`; tree is S7 plus exact projection paths; re-read every projection blob. B's tree carries no B commit/tree self-identity; those identities are recorded later in S10.

- [ ] **Step 6: GREEN + commit**

---

### Task 10: Implement S8 and verifier-derived entitlement policy closure

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_s8.py`
- Create: `tests/gate0/unit/test_evidence_s8.py`

**Interfaces:**
- Produces exact S8 bytes, parsed entitlement object, expected policy derived only from canonical S1 roles/schema, P7/P8/P10 outcomes.

- [ ] **Step 1: RED — type-strict policy equality**

Test Boolean true vs numeric 1, array vs scalar, string vs non-string, wrong array order, missing/extra key and path widening.

- [ ] **Step 2: Implement parser/deriver**

Expected policy cannot read S2, S8, bundle output, producer config or discovery metadata.

- [ ] **Step 3: RED — exact byte retention**

Lossy reserialization of equivalent plist fails P8; retained S8 must be byte-identical to captured verifier extraction.

- [ ] **Step 4: Implement key allowlist/prohibited set**

Exercise all four prohibited network entitlement keys from the spec.

- [ ] **Step 5: GREEN + commit**

---

### Task 11: Implement reference closure and retention partition

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_references.py`
- Create: `src/gate0/feasibility/macos_stage_b_evidence_retention.py`
- Create: `tests/gate0/unit/test_evidence_references.py`
- Create: `tests/gate0/unit/test_evidence_retention.py`

**Interfaces:**
- Four P19 reference classes/arms only.
- Two P20 modes only.

- [ ] **Step 1: RED — all four reference arms**

Include retained path/blob/commit forms and future-controller authority arm (d). Untagged, dangling, reviewer/sibling/later substitution and tuple/digest mutation fail.

- [ ] **Step 2: Implement arm (d)**

`commit_id = base_controller_commit`; resolve exact `commit_id:repository_path` bytes, parse decision id, require strict ancestry, compare P17 digest.

- [ ] **Step 3: RED — no retention selector**

Any producer field like `retention_mode`, `retention_class`, `exemption` or alias fails closed.

- [ ] **Step 4: Implement Mode A/Mode B**

Mode B only for the exact closed measurement-only digest keys and only when all three spec conditions hold. All-zero −4/−6 slot state is outside P20 evidence-value domain, not a third mode.

- [ ] **Step 5: GREEN + commit**

---

### Task 12: Implement result artifacts, reproducibility records and S13 package

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_results.py`
- Create: `src/gate0/feasibility/macos_stage_b_evidence_package.py`
- Create: `tests/gate0/unit/test_evidence_results.py`
- Create: `tests/gate0/unit/test_evidence_package.py`

**Interfaces:**
- Produces S11, S12, S10, S13 and P9/P14/P15/P16/P17/P21.

- [ ] **Step 1: RED — strict S11→S12→S10 order**

Out-of-order creation fails; S10 excludes its own SHA and S13 commit SHA.

- [ ] **Step 2: Implement S11**

Record every predicate result, anchored digests, Tier-1 gate state, current Revision-18 decision id and exact authority-record digest. Result records are never primitive event evidence.

- [ ] **Step 3: RED/GREEN — reproducibility**

Use an injected pure renderer over synthetic S1. Exact rerender must equal S2; one effective perturbation diverges and one declared non-effective perturbation does not.

- [ ] **Step 4: Implement additive S13**

S13 adds exact S8/S11/S12/S10 evidence over S9 without MDRT changes to existing paths. Verify S7→S9, S9→S13 and S7→S13 additive constraints.

- [ ] **Step 5: GREEN + commit**

---

### Task 13: Implement the 21-row phase-aware Tier-1 gate

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_gate.py`
- Create: `tests/gate0/unit/test_evidence_gate.py`
- Create: `tests/gate0/unit/test_evidence_adversarial.py`

**Interfaces:**
- `evaluate_tier1_preentry(capabilities) -> Tier1GateResult`
- `evaluate_tier1_generation(capabilities, retained_event_evidence) -> Tier1GateResult`
- static table-coverage verifier.

- [ ] **Step 1: RED — exact 21 rows and row kinds**

Assert capability rows 1–18, aggregate row 19, closure row 20, retained re-verification row 21. P23 excludes itself from its coverage domain.

- [ ] **Step 2: RED — phase separation**

Rows 2 and 4 pre-entry capability arms may pass with no event evidence but must never claim N4a occurred. Generation/later mode must require retained S9+parent-S7 event evidence.

- [ ] **Step 3: Implement table-driven gate**

No producer boolean can satisfy a row. Each row references a named callable and expected result. Aggregate P22 is the phase-correct conjunction.

- [ ] **Step 4: Translate the Revision-18 adversarial matrix into executable parameterized families**

Do not hand-copy 316 test functions. Use explicit fixture families keyed by category while preserving one deterministic case for every normative attack family, all 54 numeric policy rows, all 43 accepted structure rows and required Header64/FAT/runtime/S4/census attacks.

- [ ] **Step 5: Add document/table count check test**

Load the approved spec bytes by immutable Git-object read from `b4619eb4a9ea37d63ed3f1e459a690648a4c52cb:docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` and verify the resolved blob is exactly `21e651503bff6dc2b369ad45923d16a3af8adf1c` before checking 12/28/29/29/21/316/54/43/43/8 derived echoes. This is document consistency, not runtime evidence.

- [ ] **Step 6: GREEN + commit**

---

### Task 14: Implement orchestration and thin CLI

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py`
- Create: `scripts/stage-b-evidence-dag.py`
- Create: `tests/gate0/unit/test_evidence_orchestrator.py`
- Create: `tests/gate0/unit/test_stage_b_evidence_dag_cli.py`

**Interfaces:**
- State machine for N1…N8.
- CLI subcommands may prepare/evaluate synthetic or repository-only evidence; none may execute a live probe/build/sign/Generation B.

- [ ] **Step 1: RED — legal stage transitions**

Reject N4b before N4a capability handoff, N6 before N5, N7 before S10, and any Generation-B entry while baseline is NOT_OBSERVED.

- [ ] **Step 2: Implement state machine**

Security derivation remains in owning modules; orchestrator only sequences immutable outputs.

- [ ] **Step 3: RED — CLI has no operational bundle selector**

Inspect parser actions and assert no `--app`, `--bundle`, `--signed-app` or equivalent argument can retarget N5.

- [ ] **Step 4: Implement thin CLI**

Provide exactly three non-live subcommands: `static-check`, `tier1-preentry`, and `verify-package`, operating only over already-present synthetic/repository evidence. Any command requiring an unauthorized live act exits with a distinct blocked status rather than performing it.

- [ ] **Step 5: GREEN + commit**

---

### Task 15: Integrate the verifier-owned N4a build boundary without executing it

**Files:**
- Modify: `scripts/stage-b-build-app.sh`
- Create: `tests/gate0/unit/test_stage_b_evidence_build_boundary.py`
- Modify: `.gitignore` only if the transient scratch path is not already covered.

**Interfaces:**
- Build script accepts frozen verifier-provided S1/S2 inputs and a verifier-owned sealed destination contract.
- No test executes Swift build or codesign.

- [ ] **Step 1: RED — static script contract**

Read script text/AST-like shell tokens and prove it no longer re-runs discovery or renders entitlements from mutable live configuration inside the build boundary.

- [ ] **Step 2: RED — sealed destination is required and caller-generic retargeting is absent**

The script contract is exactly two new required verifier-owned environment variables: `GATE0_STAGE_B_FROZEN_S2` and `GATE0_STAGE_B_SEALED_DESTINATION`. The N4a Python boundary retains/measures S1 and invokes `render_s2_from_s1` before this script; the shell script must never rediscover or rerender S1. Existing signing-identity input remains accepted only when supplied by the verifier-owned boundary. Tests prove both new variables are required and there is no fallback to arbitrary `$PWD`, caller bundle path, rediscovery output or alternate entitlement file.

- [ ] **Step 3: Modify script minimally**

Keep existing Swift build and codesign commands, but remove the `stage-b-discover-host.py` and `stage-b-render-entitlements.py` calls. Use only `GATE0_STAGE_B_FROZEN_S2` as the entitlement file and write the application only to `GATE0_STAGE_B_SEALED_DESTINATION`. The boundary/orchestrator owns both values and the existing signing-identity value; the script must not derive or override them. Do not add any new network/tool discovery behavior.

- [ ] **Step 4: Static GREEN only**

Run the unit test and `bash -n scripts/stage-b-build-app.sh`. Do **not** execute the build script.

- [ ] **Step 5: Commit**

---

### Task 16: Full synthetic regression, authority guards and implementation receipt

**Files:**
- Create: `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md` during the authorized implementation run.
- Modify no runtime files unless a test-driven blocker is found and adjudicated through systematic debugging.

**Interfaces:** final implementation candidate only.

- [ ] **Step 1: Run all new Evidence-DAG unit tests**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest   tests/gate0/unit/test_evidence_constants.py   tests/gate0/unit/test_evidence_macho.py   tests/gate0/unit/test_evidence_runtime.py   tests/gate0/unit/test_evidence_authority.py   tests/gate0/unit/test_evidence_git.py   tests/gate0/unit/test_evidence_snapshot.py   tests/gate0/unit/test_evidence_anchor.py   tests/gate0/unit/test_evidence_boundary.py   tests/gate0/unit/test_evidence_projection.py   tests/gate0/unit/test_evidence_seal.py   tests/gate0/unit/test_evidence_s8.py   tests/gate0/unit/test_evidence_references.py   tests/gate0/unit/test_evidence_retention.py   tests/gate0/unit/test_evidence_results.py   tests/gate0/unit/test_evidence_package.py   tests/gate0/unit/test_evidence_gate.py   tests/gate0/unit/test_evidence_orchestrator.py   tests/gate0/unit/test_evidence_adversarial.py   tests/gate0/unit/test_stage_b_evidence_dag_cli.py   tests/gate0/unit/test_stage_b_evidence_build_boundary.py -q
```

Expected: PASS, zero skipped tests in the new synthetic suite.

- [ ] **Step 2: Run existing Gate-0 regression suite**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

Expected: no regression relative to the implementation worktree's pre-change baseline. Preserve any pre-existing authorization-based deselections; do not convert them into synthetic PASS evidence.

- [ ] **Step 3: Run forbidden-side-effect static checks**

Search the new Evidence-DAG modules/tests for forbidden production invocations of `otool`, `file`, Homebrew, pip, `codesign`, provider URLs, protected-media paths, runtime install, and host-wide traversal. Allow only literal names inside negative tests/documentation assertions.

- [ ] **Step 4: Verify current runtime evidence remains NOT_OBSERVED**

No generated implementation artifact may claim a measured Python native-closure baseline, Generation-B event, live N4a event, live Stage-B result, or provider activity.

- [ ] **Step 5: Verify Git change surface**

Only files listed by this plan plus the run receipt may change. Frozen Revision-18 spec/ruling, owner records, historical plans, v1/v2/v3 runtime surfaces, schemas and Swift runner remain byte-identical except the explicitly listed build script/.gitignore surface.

- [ ] **Step 6: Request code review**

Invoke `superpowers:requesting-code-review` on the frozen implementation candidate. Reviewer must specifically falsify M1R stable census, parser table closure, N4a capability/event separation, P19/P20 and the 21-row gate.

- [ ] **Step 7: Verification-before-completion**

Run the complete commands fresh after review/remediation. Do not claim implementation completion from subagent reports alone.

- [ ] **Step 8: Commit implementation receipt**

Receipt must state exact candidate SHA, test commands/results, changed paths, `PYTHON_NATIVE_CLOSURE_BASELINE=NOT_OBSERVED`, `GENERATION_B_EXECUTED=NO`, `LIVE_STAGE_B_EXECUTED=NO`, `BUILD_SIGN_EXECUTED=NO`, `PROFILE_FREEZE_MEASUREMENT_EXECUTED=NO`.

---

## Dependency / Parallelism Map

Implementation authorization should use a rolling frontier rather than 16 serial workers.

```text
Task 1 constants
  ├─> Task 2 Mach-O parser
  ├─> Task 4 authority
  └─> Task 5 Git plumbing

Task 2 + Task 1
  └─> Task 3 runtime/census/classifier

Task 3 + 4 + 5
  └─> Task 6 snapshots/S1

Task 5 + 6
  └─> Task 7 anchor

Task 1 + 6
  └─> Task 8 N4a capability boundary

Task 2 + 5 + 8
  └─> Task 9 projection/seal

Task 6 + 9
  └─> Task 10 S8/policy

Task 4 + 5 + 9
  └─> Task 11 references/retention

Task 7 + 10 + 11
  └─> Task 12 results/package

Tasks 1–12
  └─> Task 13 Tier-1 gate/adversarial

Tasks 7–13
  ├─> Task 14 orchestrator/CLI
  └─> Task 15 build-boundary static integration

Tasks 14 + 15
  └─> Task 16 full regression/review/receipt
```

Parallel-safe initial frontier after Task 1: Tasks 2, 4 and 5. Task 3 waits for Task 2. Do not split files across parallel writers; each task owns its listed files exclusively until review/integration.

## Implementation Authorization Boundary

Approval of this plan later would authorize **planning acceptance only** unless the owner separately states implementation execution is authorized. When implementation is authorized:

- use a fresh isolated worktree from the exact approved plan base;
- do not perform real profile-freeze measurement;
- do not run build/sign;
- do not run Generation B/live Stage B;
- do not install dependencies;
- do not access protected media;
- do not call providers/models.

The first future real-host action after implementation is **not automatic**. It requires a separate owner-authorized profile-freeze operation using the reviewed implementation. Only after MEASURED digest/count evidence exists and a later owner-approved seed-profile record pins it can Generation-B eligibility move past `BLOCKED_ON_FUTURE_PROFILE_FREEZE_BASELINE`.

## Plan Self-Review

Before this plan is accepted for implementation, reviewers must confirm:

1. every Revision-18 predicate P1–P25 maps to at least one task/test;
2. every Tier-1 row 1–21 maps to executable capability coverage or phase-aware retained-event verification;
3. the 54 numeric policy / 43 accepted / 43 structure / 8 Header64 tables are represented in code/tests;
4. `RR18-2-N01` is explicitly covered by the `0,1,2,3` parameterized wrapper test;
5. no task performs or fabricates the real native-closure baseline;
6. no task reopens target safety as a Revision-18 predicate;
7. no task gives S3/S4, runtime config or producer data authority over verifier-derived security truth;
8. no task requires mutation of the approved Revision-18 spec/ruling or historical owner/reviewer evidence;
9. no placeholder token, undefined interface, duplicate file owner or missing dependency edge exists in this plan;
10. the plan's final test/review task preserves current `NOT_OBSERVED` facts.

## Execution Handoff

This plan is intended for the project's DeepSeek Harness executor after independent plan review and separate implementation authorization. The executor must use the exact approved plan commit/blob and the owner-approved Revision-18 spec tuple; lower-level task packets may narrow work but may not widen this plan.
