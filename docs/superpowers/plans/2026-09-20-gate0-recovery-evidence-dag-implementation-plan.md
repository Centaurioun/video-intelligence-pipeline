# Gate-0 Recovery Evidence-DAG Implementation Plan

**Plan revision:** corrected candidate after frozen-plan review PB-1..PB-12
**Governing design:** certified Revision 7 at 9c9d1f7e63b7015cf628aadfd493210a430c02f7; blob c2011ad8874a24d8d3459e20cf6d89d53472ccc1
**Authority base for this candidate:** controller/gate0/portfolio-v1@246bc4abadbc74a7ff0690cd45b7b606c5354bbc
**Broken predecessor preserved in Git:** 7e849a4f76060b05961c2b6041a267db6fb0f6bf; plan blob 827ad4e19f56812562dc93376a36f33204800a8d
**Current authorization state while this plan is reviewed:** PLAN_APPROVAL=PENDING; IMPLEMENTATION_AUTHORIZED=NO; GENERATION_B_RUNTIME_POLICY=PENDING; LIVE_STAGE_B_AUTHORIZED=NO; LIVE_STAGE_B_EXECUTED=NO; GATE_PROMOTION_AUTHORIZED=NO.

This file remains the single authoritative implementation-plan surface. Plan approval is only gate A. A later, separately explicit owner node G0-O01B-IMPLEMENTATION-AUTH is required before any implementation task below may execute. Generation-B runtime policy, live Stage-B probe authorization, model/download/dependency/entitlement exceptions, and Gate promotion are separate later authorities.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement, behind tests, the certified Revision-7 Gate-0 Recovery Evidence-DAG — verifier-derived authority binding, the immutable pre-build anchor `S7`, the verifier-owned signed-build-output evidence seal `S9`, the exact retained `S8` extraction with `B1`, the retention/reference closure predicates, the result and package artifacts `S11`/`S12`/`S10`/`S13`, and the `N8` Tier-1 gate — without ever running Generation B, a live probe, a provider call, or a build/sign step inside a test.

**Architecture:** Two layers. A read/pure layer under `src/gate0/feasibility/macos_stage_b_evidence_*.py` holds closed constants, Git object plumbing, a read-only Mach-O/`CodeDirectory` parser, and the design predicates as pure functions over retained bytes and repository objects. A thin orchestration layer (`macos_stage_b_evidence_orchestrator.py`) sequences the `N1…N8` stages and is exposed by one new CLI, `scripts/stage-b-evidence-dag.py`; the existing 688-line `stage-b-signed-controller.py` keeps the historical v2/v3 flow and is not used as the Evidence-DAG orchestration surface. Every measurement subject is a Git object identity resolved from the object database; no producer-authored path selects it.

**Tech Stack:** CPython 3.11.9 (pinned; `requirements/gate0.lock` → `pytest==8.3.3`), `pytest` with `PYTHONPATH=src`, standard library only (`argparse`, `hashlib`, `json`, `os`, `pathlib`, `plistlib`, `struct`, `subprocess`), existing project helpers `gate0.canonical_json` and `gate0.identity`, existing Bash build boundary `scripts/stage-b-build-app.sh`, `git` CLI for object plumbing. No new third-party dependency.

**Spec:**
`docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`
pinned to certified subject
`9c9d1f7e63b7015cf628aadfd493210a430c02f7`
and blob
`c2011ad8874a24d8d3459e20cf6d89d53472ccc1`
(sha256 `c74615e36ab334f4e17e014336211a98e2c8eb09e45dd4215688324f04aafc1b`, 1494 lines).
That subject is the **immutable design authority for this plan**. The frozen revision-9 plan
`docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md` remains historical: where it
conflicts with the certified spec, the certified spec wins (see the appendix *Revision-9 Plan Reconciliation*).

---

## Global Constraints

Copy of the project-wide constraints that bind every task in this plan.

**Authority and scope**

- **The certified Revision-7 spec is the immutable authority.** No task may add, remove, weaken or re-scope a
  design rule. If implementation appears to require a design change, STOP and report
  `GATE0_EVIDENCE_DAG_IMPLEMENTATION_BLOCKED_SPEC_RECONSIDERATION_REQUIRED`.
- Authority order: explicit owner authorization > certified Revision-7 spec > durable design ruling
  (`docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`, blob
  `8259d48aac1bac40878a5288fc70e95f353431ac`) > governing C² rev-6
  (`docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`, blob
  `f0d070f6e34ca107c03c8cfd35b79b246110f4a0`) > this plan > task packet > controller > child implementation
  decision.
- `A′` is the selected architecture. `OD-1(a)`-only. `B1` is mandatory and unconditional. `DR-1…DR-9` are
  unchanged.
- **No `OD-1(b)`, no supersession, no `STANDING`, no owner-ruling artifact, no branch selector, no
  `generation_applicability` field.** No producer-authored field may disable, weaken or re-target `B1`.
- Copy the design ruling's exclusions verbatim: no live probe, no real execution of any generation or
  worker, no Gate promotion, no provider/network activity of any kind, no protected/archive/scored/held-out
  media, no `OD-7` decision, no implementation-by-implication, no change to `CANONICAL_CONTRACTS.md`, C²,
  the revision-9 plan, the historical recovery design, historical reviews or canonical `main`.
- **Generation B MUST NOT execute** until every `TABLE-TIER1-GATE` row exists and verifies. There is no
  procedural Tier-0 Generation-B execution path. This plan builds the gate; it never passes through it.
- Implementation does **not** authorize a live run. The live Stage-B v3 probe and any Generation-B
  execution remain separate, later, explicitly owner-authorized acts with their own runbook.

**Invariants that must hold in the code**

- **Path ≠ object identity.** No measured subject may be selected by a producer-authored path, a
  caller-supplied argument, or a mutable scratch location.
- `S9` (commit `B`) is the one lawful measurement subject; it is resolved from the Git object database.
- The naive complete signed `.app` is **NOT** retained. Only the privacy-reduced projection is tracked.
- `Requirements` bytes and `CMS-Signature` bytes are **NOT** retained; their digests are retained only as
  seal-time measurements.
- `S8` = the exact verifier-derived extraction bytes, retained byte-exact. `B1` hashes **those retained
  bytes**. `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` is a separate, parsed-equality control.
- The payload→`S8` transformation is `NON_LOAD_BEARING`: it must exist (if at all) as an inert helper that
  **no** predicate, gate row or verdict may consult.
- In the supported seal schema (`nSpecialSlots = 7`), slots **−4 and −6 MUST be all-zero unbound entries**;
  a non-zero −4/−6 fails closed under `P12` / `SEAL_PROJECTION_ELISION_INVALID`; −4/−6 are outside Mode A,
  Mode B and `P20`'s evidence-value domain.
- No producer artifact may carry a retention-mode/class/exemption selector; `P20` mode assignment is
  verifier-derived and never producer-selected.
- `S7` → `S9` → `S13` is an additive chain; no path is written at two stages; no commit, tree or blob
  carries its own identity.
- **No destructive Git**: no hard reset, no `git clean`, no force push, no history rewrite. The plan creates
  new commits only.

**Environment**

- Interpreter: CPython **3.11.9** with `pytest` **8.3.3** (`requirements/gate0.lock`). The worktree-local
  environment is gitignored; resolve it once per implementation worktree and export it:
  `export GATE0_PY="${GATE0_PY:-<repo-root>/.venv-gate0/bin/python}"`.
  Precondition for every task: `"$GATE0_PY" --version` prints `Python 3.11.9` and
  `"$GATE0_PY" -m pytest --version` prints a line containing `8.3.3`. If either fails, STOP — creating or
  installing the environment is outside this plan's authorization.
- Baseline regression command, measured at the plan's base commit:
  `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q` → **1028 passed, 2 deselected** (~5 s).
  The 2 deselected nodes are the `requires_signed_app` ones; they are deselected, never skipped.
- Targeted command shape: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/<file>.py -q`.
- Test-authoring rules: no network, no provider endpoint, no model download, no protected media, no real
  archive data, and no unit-test subprocess may reach a real build/sign binary. Shared cross-task fixtures
  live in tests/gate0/conftest.py; task-local tmp_path fixtures may live in their owning test module. No
  second conftest is created. Every synthetic fixture builds under tmp_path and does not read untracked
  scratch under .stage-b-build/.
- Environment class is explicit per task: CHATGPT_PORTABLE_EXECUTABLE for pure Python, Git-object,
  schema/parser, deterministic verifier and static checks; MAC_LOCAL_IMPLEMENTATION for Task 16's future
  build/sign integration implementation; OWNER_GATED_RUNTIME for any later signed Stage-B execution.
  MAC_LOCAL_IMPLEMENTATION does not authorize execution on the target Mac. OWNER_GATED_RUNTIME is not a
  task in this plan.
- Preserved fixture: the untracked `.stage-b-build/StageBSandboxRunner.app` may be read **read-only** by
  tests that already do so, and by the optional read-only cross-check in Task 3. If it is absent, those
  checks are `pytest.skip("PRESERVED_FIXTURE_ABSENT")` — never a failure and never a synthetic substitute.

**Hard prohibitions**

No implementation outside the tasks below; no runtime code edit outside the listed files; no build; no
signing; no `codesign` execution; no live Stage-B probe; no Generation-B execution; no provider/cloud call;
no external network egress other than repository origin sync; no model download; no dependency install; no
protected/archive/scored media; no Gate promotion; no destructive Git.

---

## Review Focus

The five highest-risk uncovered input classes at the base commit. Each is pinned to an owning task and an
exact test.

1. **A producer path (or TOCTOU swap) selects the measurement subject.** No `O_EXCL` exists anywhere in the
   current tree, `--app` is still a required caller argument
   (`scripts/stage-b-signed-controller.py:544`), and the verifier has no bundle argument at all. Owning
   task: **Task 8** (seal). Tests:\n   `test_evidence_dag_seal.py::test_verifier_destination_is_exclusive_and_token_bound`,\n   `test_evidence_dag_seal.py::test_p6_accepts_only_the_actual_seal_commit`,\n   `test_evidence_dag_orchestrator.py::test_seal_and_measure_have_no_caller_projection_capture_or_path_surface`.
2. **`S9` self-reference / hash fixed point.** The current tree contains no `git cat-file`, no tree/blob
   resolution and no self-identity guard. Owning task: **Task 8**. Test:
   `test_evidence_dag_seal.py::test_p5b_requires_finalized_s10_to_record_actual_b_identity`.
3. **A non-zero −4/−6 unbound slot passes, or an object is laundered through `UNBOUND_SPECIAL_SLOT`.** No
   `CodeDirectory` parser exists today, so nothing can currently detect this. Owning tasks: **Task 3**
   (parser) + **Task 7** (projection/P12). Tests:
   `test_evidence_dag_projection.py::test_p12_fails_closed_when_unbound_slot_is_nonzero`,
   `test_evidence_dag_projection.py::test_unbound_slots_have_state_but_no_preimage_member`.
4. **Retention laundering.** An ordinary missing retained object cannot be allowed to claim Mode B, and no
   produced artifact may carry a retention selector. Owning task: **Task 11**. Tests:
   `test_evidence_dag_retention.py::test_mode_b_is_refused_when_measurement_preimage_is_retained`,
   `test_evidence_dag_retention.py::test_v18_class_b_rejects_differently_named_semantic_retention_selector`,
   `test_evidence_dag_retention.py::test_public_p20_derives_domain_and_durable_ref_and_fails_on_incomplete_generation`.
5. **Additivity / hybrid mutation / stale-subject reuse.** `S7`→`S9`→`S13` must be byte-additive per hop,
   scratch must never be an evidence home, and a reused commit identity must fail closed. Owning tasks:
   **Task 6** (anchor) + **Task 13** (package). Tests:
   `test_evidence_dag_package.py::test_p21_rejects_modification_deletion_rename_and_type_change`,
   `test_evidence_dag_package.py::test_p21_rejects_modification_deletion_rename_and_type_change`,
   `test_evidence_dag_anchor.py::test_anchor_refuses_when_added_set_is_not_exactly_the_four_inputs`.

---

## Scope Check

**One plan.** The revision-7 design is a single dependency chain — authority tuple → pre-build snapshot
(`S1…S4`) → anchor (`S7`) → build/sign boundary (`N4a`) → seal (`S9`) → measurement (`S8`) → results
(`S11`, `S12`, `S10`) → package (`S13`) → Tier-1 gate (`N8`) — with one predicate/code bijection and one
gate table. Its units are distinct *modules*, not independent *subsystems*: no unit produces working,
certifiable software on its own, and every unit's interface is consumed by the next. Multiple languages
(Bash boundary, Python, Git objects) are not a decomposition signal. `SUBPROJECT_DECOMPOSITION_REQUIRED = NO`.

The only defensive change contemplated by current source evidence is the `scripts/stage-b-build-app.sh`
handoff (Task 16), which is confined to `N4a` and is included in this plan.

---

## File Structure

**Create — Evidence-DAG core (`src/gate0/feasibility/`)**

| File | Single responsibility |
|---|---|
| `macos_stage_b_evidence_constants.py` | Closed design constants/dispositions: `B1`, measurement-only keys, slot dispositions, projection/schema tables, reference classes/arms, predicate/Tier-1 registries, entitlement allowlists, and explicitly non-normative privacy scan aids. No privacy regex defines the Revision-7 semantic classes. |
| `macos_stage_b_evidence_git.py` | Git object plumbing: resolve commits/trees/blobs, read bytes at a revision, create blobs/trees/commits, per-hop name-status diffs. The only module that shells out to `git`. |
| `macos_stage_b_evidence_macho.py` | Read-only Mach-O → `LC_CODE_SIGNATURE` → superblob → `CodeDirectory` parser. Bytes in, dataclasses out. No `codesign` execution, no writes. |
| `macos_stage_b_evidence_authority.py` | Verifier-derived authority tuple (`§7.2`), `S3` echo coherence (`P1`), generation identity derivation (`P2`). |
| `macos_stage_b_evidence_snapshot.py` | `S1` closed render-input snapshot, `S2` render, `S3` run config with echoes, `S4` pre-build source identity; `P3a`/`P3b`/`P4`/`P24`. |
| `macos_stage_b_evidence_anchor.py` | `S7` commit `A` creation and re-read; `P18a`/`P18b`/`P18c`. |
| `macos_stage_b_evidence_projection.py` | Seal projection construction, retained/elided member classification, `identity.json` closed manifest, `P12` and `P13` evaluation. |
| `macos_stage_b_evidence_seal.py` | Verifier-issued capability-bearing destination primitive, `S9` commit `B` creation, exact P5a/P5b topology/identity checks, and P6 commit-subject binding. Task 15 owns the actual N4a→N4b sequencing. |
| `macos_stage_b_evidence_s8.py` | Exact `S8` capture definition, byte-exact retention, `B1` (`P7`), parsed-equality and retention (`P8`), applied-record (`P9`), inert `NON_LOAD_BEARING` transform. |
| `macos_stage_b_evidence_references.py` | The four reference classes and four resolution arms; `P19` reference closure. |
| `macos_stage_b_evidence_retention.py` | `P20` two-mode total partition over recorded evidence values; Mode B's three conditions; no-selector rule. |
| `macos_stage_b_evidence_results.py` | `S11` verification record, `S12` reproducibility attestation, `S10` last result manifest; `P14`/`P15`/`P16`/`P17`. |
| `macos_stage_b_evidence_package.py` | `S13` additive evidence package; P21; mandatory generation-derived tracked ledger and P25 typed scan; forward-only S13 identity recording. |
| `macos_stage_b_evidence_gate.py` | Predicate registry, the 18 Tier-1 capability rows, `P22` aggregate, `P23` coverage closure (non-recursive), row 21 re-verification, no-Tier-0-escape check. |
| `macos_stage_b_evidence_orchestrator.py` | Structural N1→N7 stage machine, verifier-owned N4a→N5 handoff, N6a/b/c ordering, pre-N7/final Tier-1 derivation, and hard refusal of Generation-B execution. |

**Create — CLI**

| File | Single responsibility |
|---|---|
| `scripts/stage-b-evidence-dag.py` | Verifier-only CLI: `tier1-gate`, `verify-package`, `inspect-seal`. Each dispatches to a real EvidenceDagRun method; no live/build/sign command and no permanent sentinel. |

**Create — tests (`tests/gate0/unit/`)**

`test_evidence_dag_constants.py`, `test_evidence_dag_git.py`, `test_evidence_dag_macho.py`,
`test_evidence_dag_authority.py`, `test_evidence_dag_snapshot.py`, `test_evidence_dag_anchor.py`,
`test_evidence_dag_projection.py`, `test_evidence_dag_seal.py`, `test_evidence_dag_s8.py`,
`test_evidence_dag_references.py`, `test_evidence_dag_retention.py`, `test_evidence_dag_results.py`,
`test_evidence_dag_package.py`, `test_evidence_dag_tier1_gate.py`, `test_evidence_dag_orchestrator.py`,
`test_evidence_dag_adversarial.py`, `test_stage_b_evidence_dag_cli.py`,
`test_stage_b_build_sealed_destination.py`.

**Modify**

| File | Relevant region | Change |
|---|---|---|
| `tests/gate0/conftest.py` | append after the existing v3 fixture block | Add only the shared signed_image_builder synthetic fixture and its struct import. Task-local repo fixtures remain in their owning test modules. |
| `scripts/stage-b-build-app.sh` | replace the whole current file as one closed-form edit | Accept a verifier-constructed sealed destination and frozen discovery/entitlements; preserve BUILD_ROOT; inject build/sign command paths from the verifier-owned seam so tests cannot reach real system signing. Future Mac build/sign execution remains separately authorized. |
| `.gitignore` | after `:47` | Add `.stage-b-build/` so the scratch build root can never be a tracked evidence path. |
| `tests/gate0/unit/test_stage_b_build_script.py` | existing three assertions | Task 16 updates the frozen literal-command expectations to the injected Swift/codesign seam; no other existing test file is edited. |

**Leave unchanged (explicitly)**

`src/gate0/feasibility/macos_stage_b_contract.py`, `..._v3_schema.py`, `..._v3_predicates.py`,
`..._verdict.py`, `..._source_identity.py`, `..._target_safety.py`, `..._worker.py`,
`..._os_evidence.py`, `..._receipt.py`, `..._network.py`, `..._probe_entrypoint.py`,
`scripts/stage-b-signed-controller.py`, `scripts/verify-stage-b-sandbox.py`,
`scripts/target-safety-validate.py`, `scripts/stage-b-discover-host.py`,
`scripts/stage-b-render-entitlements.py`, `scripts/verify-workspace.sh`, all `macos/stage_b/**` Swift
sources, `schemas/**`, and every existing test file except tests/gate0/unit/test_stage_b_build_script.py, which Task 16 explicitly owns. The Evidence-DAG surface is new and independent: the
frozen v1/v2/v3 evaluation keeps working unchanged, and no Evidence-DAG predicate is added to
`V3_PREDICATE_ORDER`.

---

## Implementation Decisions Fixed By This Plan

The certified spec deliberately leaves these implementation-level points open. Each choice below is
**internal to the certified design** — it adds no normative requirement, removes none, and is reversible
only by a new spec revision if it ever proved wrong. They are recorded here so no task contains a
placeholder and so reviewers can see exactly where the plan had to choose.

| # | Spec-silent point | Decision |
|---|---|---|
| D1 | `P2`'s hash function and encoding | `sha256` over `canonical_bytes(...)` of a JSON array `[base_controller_commit, applicable_spec_blob, applicable_plan_blob, generation_ordinal]`, hex-encoded. |
| D2 | `P2`'s `generation_ordinal` traversal domain | The **current verifier-controlled repository evaluation commit**, resolved before `N1`, is the sole traversal anchor. The verifier counts distinct `authority_tuple.generation_identity` values already recorded in committed canonical `S10.result-manifest.json` artifacts reachable from that evaluation commit; `generation_ordinal = 1 + |distinct|`. No `S7`, producer echo, or caller-supplied ancestry value participates. |
| D3 | §8.3 projection member file names | Fixed literal names: `code-region.bin`, `Info.plist`, `CodeResources`, `superblob-index.bin`, `CodeDirectory.bin`, `Entitlements.blob`, `DER-Entitlements.blob`, `identity.json`. The bundle-relative mapping lives inside `identity.json`. |
| D4 | `P13`/`P25` privacy implementation discipline | Revision-7 §12.4 semantic prohibited classes remain authoritative; this plan does **not** redefine them as a closed regex vocabulary. The implementation uses an explicit typed scan-surface registry: structured JSON/plist fields are parsed and inspected by semantic field role, permitted textual surfaces receive value-pattern checks, elided member names are scanned as names, and opaque binary surfaces (`CodeDirectory`, code region, DER, raw superblob bytes) are never UTF-8/ignore decoded. Regex/name stems are deterministic aids only, not the definition of a prohibited class. |
| D5 | `V-20`'s unfilled-work marker tokens | The plan fixes `PLACEHOLDER_TOKENS = ("TBD", "TODO", "FIXME", "XXX", "LOREM")` for the Evidence-DAG test-side scanner only; `V-20` itself remains a spec-document check and is not re-implemented. |
| D6 | `identity.json` field names/types | `IDENTITY_MANIFEST_FIELDS` (Task 1): the §8.2 enumeration, closed, with JSON types. Unknown keys are rejected. |
| D7 | `S1`'s canonical serialization | UTF-8, no BOM, keys sorted, no insignificant whitespace, one trailing newline — via `canonical_text` + UTF-8, i.e. the spec's §12.2 rule expressed with the project's existing canonical helper. |
| D8 | P20 Mode B condition 3 no-tracked-preimage rule | The verifier enumerates the finite union of every path in S13's tree and every tracked path at the evaluation commit, reads each blob's bytes, computes content SHA-256, and compares ContentSHA256 to the recorded content digest. GitBlobOID, GitTreeOID and GitCommitOID are distinct domains and are never compared to ContentSHA256. |
| D9 | The seal-schema contract's scope | The parser requires `nSpecialSlots == 7` **for the supported seal schema** and fails closed with `SEAL_PROJECTION_ELISION_INVALID` for any other count, asserting nothing about other schemas (§8.3's explicit scoping). |

---

## PB-1..PB-12 Repair Ownership

| PB | Plan owner | Mechanical closure |
|---|---|---|
| PB-1 | Task 2 | Bottom-up recursive Git-tree builder; RED/GREEN fixture includes inputs/deep/S1.json and seal/identity.json in one tree. |
| PB-2 | Tasks 1, 14 | Certified count is 29; Task 14 parses the frozen spec table and proves spec ids = constants ids = populated registry ids. |
| PB-3 | Task 3 | Synthetic CodeDirectory stores 32 raw digest bytes, uses correct ident/team/nSpecialSlots offsets, and has direct parser plus exact fixture-length assertions before higher-level use. |
| PB-4 | Task 4 | derive_generation_ordinal and derive_generation_identity are the single producer/verifier derivation path; altered-ancestry reuse is a required negative test. |
| PB-5 | Tasks 2, 6, 11 | ContentSHA256, GitBlobOID, GitTreeOID and GitCommitOID are distinct domains; P18b/P20 read governed bytes and hash content before comparison. |
| PB-6 | Task 7 | -4/-6 are explicit unbound_state entries with no preimage member; P13 scans identity.json/textual members and excludes opaque CodeDirectory; leak and false-positive tests are explicit. |
| PB-7 | Task 9 | N5 capture maps extraction failure to S8_NOT_RETAINED_EXACTLY; P8 compares retained bytes to the exact capture; optional helper is byte-preserving and monkeypatched to prove non-use. |
| PB-8 | Tasks 2, 13 | New tree objects use hash-object -w; P21 uses --diff-filter=MDRT; S13 added set is exactly S8+S11+S12+S10; lawful-addition and mutation/deletion/rename/type-change coverage is required. |
| PB-9 | Tasks 3, 14 | P10 is implemented; P22/P23/P24 are registered; P23 covers every predicate-bearing gate row except itself, including P22. |
| PB-10 | Task 16 | Full-file shell replacement preserves BUILD_ROOT and requires absolute injected Swift/codesign seams; unit tests prove no literal/reachable real codesign path. |
| PB-11 | Tasks 3, 11, 14 | P10/P24 registry closure, V-18 Class-A + Class-B selector checks, and mechanically derived zero-gap coverage. |
| PB-12 | Tasks 1-17 | EvidenceDagRun method set is exact; CLI commands call real methods; file edit/leave lists and commit sets are non-conflicting; Task 17 is test-only; test totals are mechanically derived. |

No PB row is considered closed by this table alone; the cited RED/GREEN/static instrument is the closure mechanism.

---

## Implementation Traceability

Requirement ids are the certified spec's ids. `→ Task` names the owning task; `Test` is the file that
carries the RED/GREEN cycle. Every `TABLE-PREDICATES` row, every `TABLE-TIER1-GATE` row and the named
design mechanisms are mapped; §"Plan Self-Review A" reports the residual gap count.

| Spec requirement | → Task | Test |
|---|---|---|
| `TABLE-NODES` S0…S13 identity/owner/consumer model | 1, 6, 8, 12, 13 | `test_evidence_dag_constants.py`, `..._anchor.py`, `..._seal.py`, `..._results.py`, `..._package.py` |
| `TABLE-STAGES` N0…N8 + sub-stage order `N4a≺N4b`, `N6a≺N6b≺N6c` | 15 | `test_evidence_dag_orchestrator.py` |
| `TABLE-EDGES` / `TABLE-NONEDGES` rank discipline | 1, 15 | `test_evidence_dag_constants.py::test_edge_and_nonedge_tables_match_the_certified_design`, `test_evidence_dag_orchestrator.py::test_operations_structurally_reject_out_of_order_calls` |
| `P1` authority echo coherence | 4 | `test_evidence_dag_authority.py` |
| `P2` generation identity | 4 | `test_evidence_dag_authority.py::test_reused_identity_or_altered_evaluation_point_fails_closed` |
| `P3a` render-input boundary | 5 | `test_evidence_dag_snapshot.py::test_p3a_fails_when_render_input_is_not_the_frozen_s1` |
| `P3b` write-root boundary | 5 | `test_evidence_dag_snapshot.py::test_p3b_requires_unique_effective_root_declared_root_and_provenance_token` |
| `P4` sign-time byte binding | 5 | `test_evidence_dag_snapshot.py::test_p4_fails_when_scratch_bytes_differ_from_s2` |
| `P5a` seal freeze | 8 | `test_evidence_dag_seal.py::test_p5a_rejects_member_byte_divergence` |
| `P5b` post-seal identity home | 8 | `test_evidence_dag_seal.py::test_p5b_requires_finalized_s10_to_record_actual_b_identity` |
| `P6` verifier-derived measurement subject | 8, 15 | `test_evidence_dag_seal.py::test_p6_accepts_only_the_actual_seal_commit` |
| `P7` `B1` byte-exact on retained `S8` | 9 | `test_evidence_dag_s8.py::test_p7_is_bound_to_the_normative_b1_and_cannot_be_retargeted` |
| `P8` exact `S8` retention + parsed equality | 9 | `test_evidence_dag_s8.py::test_p8_requires_byte_exact_retention_and_separate_parsed_equality` |
| `P9` baseline application record | 9 | `test_evidence_dag_s8.py::test_p9_and_s11_application_record_are_the_same_schema` |
| `P10` entitlement key closure | 3 | `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |
| `P11` signing-identity derived-value drift | 5, 7 | `test_evidence_dag_projection.py::test_p11_checks_bundle_identifier_and_signing_policy_class` |
| `P12` seal projection integrity (incl. −4/−6 all-zero) | 7 | `test_evidence_dag_projection.py` |
| `P13` privacy projection scan | 7 | `test_evidence_dag_projection.py::test_p13_detects_semantic_personal_fields_in_structured_text` |
| `P14` reproducibility byte equality | 12 | `test_evidence_dag_results.py::test_p14_and_p15_encode_reproducibility_and_non_vacuity` |
| `P15` reproducibility non-vacuity | 12 | `test_evidence_dag_results.py::test_p14_and_p15_encode_reproducibility_and_non_vacuity` |
| `P16` result finalization order | 12 | `test_evidence_dag_results.py::test_p16_enforces_result_order_self_exclusion_and_s8_identity` |
| `P17` design-record record (per generation, independent) | 4, 12 | `test_evidence_dag_results.py::test_p17_requires_each_generations_own_authority_acknowledgement` |
| `P18a`/`P18b`/`P18c` anchor equality/immutability/digest recording | 6 | `test_evidence_dag_anchor.py` |
| `P19` reference closure | 10 | `test_evidence_dag_references.py` |
| `P20` retention closure (Mode A/B, closed set, no third mode) | 11 | `test_evidence_dag_retention.py` |
| `P21` additive package | 13 | `test_evidence_dag_package.py` |
| `P22` Tier-1 aggregate | 14 | `test_evidence_dag_tier1_gate.py::test_p22_aggregates_actual_prerequisite_row_records` |
| `P23` gate-coverage closure (non-recursive) | 14 | `test_evidence_dag_tier1_gate.py::test_spec_constants_and_registry_are_exact_29_predicate_bijection` |
| `P24` envelope-reference acceptance | 5 | `test_evidence_dag_snapshot.py::test_p24_requires_governing_envelope_acceptance_not_presence` |
| `P25` raw-discovery prohibition | 13 | `test_evidence_dag_package.py::test_p25_fails_on_missing_unresolved_or_tainted_ledger` |
| `TABLE-VERIFICATION-CHECKS` `V-18` Class A + B | 11 | `test_evidence_dag_retention.py::test_v18_class_a_rejects_security_branch_semantics`, `::test_v18_class_b_rejects_differently_named_semantic_retention_selector` |
| `TABLE-CODES` 29 codes, bijection with `P1…P25` | 1 | `test_evidence_dag_constants.py::test_predicate_and_code_registries_are_bijective` |
| `TABLE-TIER1-GATE` rows 1–18 | 14 | `test_evidence_dag_tier1_gate.py::test_spec_constants_and_registry_are_exact_29_predicate_bijection` |
| `TABLE-TIER1-GATE` row 19 (P22), row 20 (P23), row 21 (re-verification) | 14 | `test_evidence_dag_tier1_gate.py::test_tier1_shape_is_18_capability_plus_aggregate_closure_reverification` |
| `S7`→`S9`→`S13` topology and parent rules | 6, 8, 13 | `test_evidence_dag_package.py::test_s13_is_pure_addition_and_p21_checks_all_three_hops` |
| `B1` constant + `§8.4`/`§8.5`/`§10.2` semantics | 1, 3, 9 | `test_evidence_dag_constants.py::test_b1_constant_is_the_normative_value`, `test_evidence_dag_macho.py::test_code_directory_identity_is_the_sha256_of_the_directory_blob` |
| exact `S8` capture definition | 9 | `test_evidence_dag_s8.py::test_capture_is_exact_slice_plus_one_newline` |
| `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | 9 | `test_evidence_dag_s8.py::test_p8_requires_byte_exact_retention_and_separate_parsed_equality` |
| `NON_LOAD_BEARING` payload→`S8` transform | 9 | `test_evidence_dag_s8.py::test_non_load_bearing_payload_helper_is_identity_only` |
| seven special slots incl. −4/−6 all-zero, supported-schema scoping | 1, 3, 7 | `test_evidence_dag_constants.py::test_special_slot_disposition_is_exhaustive`, `test_evidence_dag_macho.py::test_special_slot_digests_match_named_preimages`, `test_evidence_dag_projection.py::test_p12_fails_closed_when_unbound_slot_is_nonzero` |
| §12.4/§12.5/§12.6 privacy rule; no CN/email/personal name/DR expression/standalone team id | 1, 7, 13 | `test_evidence_dag_projection.py::test_p13_detects_semantic_personal_fields_in_structured_text`, `test_evidence_dag_package.py::test_p25_fails_on_missing_unresolved_or_tainted_ledger` |
| §9.7 entitlement allowlist constants | 1, 3 | `test_evidence_dag_constants.py::test_entitlement_allowlists_match_the_governing_contract`, `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |
| §10.5 never-to-be-written sentences | 1 | `test_evidence_dag_constants.py::test_privacy_scan_aids_are_explicitly_non_normative_and_claims_are_registered` |
| §16.2 two closure domains | Planning only (no runtime surface); recorded in the planning ledger | — |
| `TABLE-TIER1-GATE` capability: derive authority tuple | 4 | `test_evidence_dag_authority.py::test_authority_is_frozen_from_the_current_pre_n1_evaluation_point` |
| capability: frozen input passthrough | 5 | `test_evidence_dag_snapshot.py::test_s1_is_canonical_and_closed_over_the_renderer_effective_fields` |
| capability: generation identity separation | 4 | `test_evidence_dag_authority.py::test_reused_identity_or_altered_evaluation_point_fails_closed` |
| capability: sign-time byte binding | 5 | `test_evidence_dag_snapshot.py::test_p4_fails_when_scratch_bytes_differ_from_s2` |
| capability: `O_EXCL` destination + seal + identity home | 8 | `test_evidence_dag_seal.py` |
| capability: verifier measurement from `S9` | 8 | `test_evidence_dag_seal.py::test_p6_accepts_only_the_actual_seal_commit` |
| capability: exact `S8` retention and `B1` | 9 | `test_evidence_dag_s8.py` |
| capability: baseline application record | 9 | `test_evidence_dag_s8.py::test_p9_and_s11_application_record_are_the_same_schema` |
| capability: entitlement key closure | 3 | `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |
| capability: canonical projection + elision digests + privacy scan | 7 | `test_evidence_dag_projection.py` |
| capability: reproducibility equality + non-vacuity | 12 | `test_evidence_dag_results.py` |
| capability: result order + manifest record | 12 | `test_evidence_dag_results.py::test_p16_enforces_result_order_self_exclusion_and_s8_identity` |
| capability: anchor equality/immutability/recording | 6 | `test_evidence_dag_anchor.py` |
| capability: reference resolution incl. commit objects | 10 | `test_evidence_dag_references.py::test_commit_and_tree_references_require_object_and_durable_reachability` |
| capability: package retention + additivity | 11, 13 | `test_evidence_dag_package.py`, `test_evidence_dag_retention.py` |
| capability: envelope-reference acceptance | 5 | `test_evidence_dag_snapshot.py::test_p24_requires_governing_envelope_acceptance_not_presence` |
| capability: raw-discovery prohibition | 13 | `test_evidence_dag_package.py::test_p25_fails_on_missing_unresolved_or_tainted_ledger` |
| capability: Tier-1 conjunction | 14 | `test_evidence_dag_tier1_gate.py::test_p22_aggregates_actual_prerequisite_row_records` |
| capability: gate-coverage closure | 14 | `test_evidence_dag_tier1_gate.py::test_spec_constants_and_registry_are_exact_29_predicate_bijection` |
| capability: `S9` later re-measurement | 14 | `test_evidence_dag_tier1_gate.py::test_row21_rederives_only_from_retained_b_and_s13` |

---

## Task 1: Closed design constants and registries

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- Test: `tests/gate0/unit/test_evidence_dag_constants.py`

**Interfaces:**
- Consumes: nothing (leaf module).
- Produces: `SATISFIED`, `FAILED`, `NOT_OBSERVED`; `PredicateResult`; `satisfied()`, `failed(code, detail=None)`, `not_observed(code, detail=None)`; `B1_S8_EXTRACTION_SHA256`; `MEASUREMENT_ONLY_DIGEST_KEYS`; `RETENTION_MODES`; `SPECIAL_SLOT_DISPOSITION`; `SUPPORTED_SEAL_SPECIAL_SLOTS`; `PROJECTION_MEMBER_NAMES`; `IDENTITY_MANIFEST_FIELDS`; `REFERENCE_CLASSES`; `RESOLUTION_ARMS`; `EVIDENCE_DAG_PREDICATE_IDS`; `PREDICATE_FAILURE_CODES`; `TIER1_ROWS`; `ENTITLEMENT_PERMITTED_KEYS`; `ENTITLEMENT_PROHIBITED_KEYS`; `PERSONAL_VALUE_SCAN_AIDS`; `PLACEHOLDER_TOKENS`; `FORBIDDEN_CLAIMS`; `NODE_IDS`; `STAGE_IDS`; `SUBSTAGE_IDS`; `SCRATCH_BUILD_ROOT_NAME`.

- [ ] **Step 1: Write the failing test**

```python
"""Evidence-DAG closed constants and registries (certified revision-7 spec)."""
from __future__ import annotations

from gate0.feasibility import macos_stage_b_evidence_constants as C


def test_b1_constant_is_the_normative_value():
    assert C.B1_S8_EXTRACTION_SHA256 == (
        "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4")


def test_measurement_only_set_is_exactly_two_members():
    assert C.MEASUREMENT_ONLY_DIGEST_KEYS == frozenset(
        {"requirements_blob_sha256", "cms_signature_blob_sha256"})
    assert C.RETENTION_MODES == frozenset(
        {"RETAINED_OBJECT", "RETAINED_SEAL_TIME_MEASUREMENT_ONLY"})


def test_special_slot_disposition_is_exhaustive():
    assert C.SUPPORTED_SEAL_SPECIAL_SLOTS == 7
    assert set(C.SPECIAL_SLOT_DISPOSITION) == {-1, -2, -3, -4, -5, -6, -7}
    for slot in (-1, -3, -5, -7):
        assert C.SPECIAL_SLOT_DISPOSITION[slot] == "BOUND_RETAINED_OBJECT"
    assert C.SPECIAL_SLOT_DISPOSITION[-2] == "BOUND_ELIDED_MEASUREMENT"
    for slot in (-4, -6):
        assert C.SPECIAL_SLOT_DISPOSITION[slot] == "UNBOUND_SPECIAL_SLOT"


def test_projection_member_names_are_the_canonical_seal_members():
    assert C.PROJECTION_MEMBER_NAMES == (
        "code-region.bin", "Info.plist", "CodeResources", "superblob-index.bin",
        "CodeDirectory.bin", "Entitlements.blob", "DER-Entitlements.blob",
        "identity.json")


def test_identity_manifest_field_set_is_closed_and_typed():
    assert C.IDENTITY_MANIFEST_FIELDS == {
        "code_directory_identity_class": str, "code_limit": int, "page_size": int,
        "bound_special_slot_digests": dict, "unbound_special_slot_state": dict,
        "elided_blob_digests": dict, "bundle_identifier": str,
        "authority_tuple": dict, "parent_commit": str, "projection_paths": dict}
    # elided_blob_digests values are measurement-record objects, not bare retention-mode labels.


def test_predicate_and_code_registries_are_bijective():
    codes = [C.PREDICATE_FAILURE_CODES[p] for p in C.EVIDENCE_DAG_PREDICATE_IDS]
    assert len(C.EVIDENCE_DAG_PREDICATE_IDS) == 29          # certified TABLE-PREDICATES rows
    assert len(set(codes)) == len(codes) == 29             # TABLE-CODES has 29 rows
    assert "P23" in C.EVIDENCE_DAG_PREDICATE_IDS


def test_tier1_row_kinds_partition_18_1_1_1():
    kinds = [row["kind"] for row in C.TIER1_ROWS]
    assert len(C.TIER1_ROWS) == 21
    assert kinds.count("capability") == 18
    assert kinds.count("aggregate") == 1
    assert kinds.count("closure") == 1
    assert kinds.count("reverification") == 1
    assert C.TIER1_ROWS[20]["predicates"] == ()


def test_entitlement_allowlists_match_the_governing_contract():
    assert C.ENTITLEMENT_PERMITTED_KEYS == frozenset({
        "com.apple.security.app-sandbox",
        "com.apple.security.temporary-exception.files.absolute-path.read-only",
        "com.apple.security.temporary-exception.files.absolute-path.read-write"})
    assert C.ENTITLEMENT_PROHIBITED_KEYS == frozenset({
        "com.apple.security.network.client", "com.apple.security.network.server",
        "com.apple.security.temporary-exception.network.client",
        "com.apple.security.temporary-exception.network.server"})


def test_privacy_scan_aids_are_explicitly_non_normative_and_claims_are_registered():
    assert set(C.PERSONAL_VALUE_SCAN_AIDS) == {
        "EMAIL_ADDRESS", "CERTIFICATE_COMMON_NAME", "DESIGNATED_REQUIREMENT_EXPRESSION"}
    assert C.PRIVACY_SEMANTICS_AUTHORITY == "REVISION7_SECTION_12_4"
    assert C.PLACEHOLDER_TOKENS == ("TBD", "TODO", "FIXME", "XXX", "LOREM")
    assert "the exact signed bundle is retained" in C.FORBIDDEN_CLAIMS
    assert "the I-12 or V-12 instruments prove the no-producer-selected-retention rule" in (
        C.FORBIDDEN_CLAIMS)


def test_node_stage_and_substage_ids_match_the_certified_tables():
    assert C.NODE_IDS == ("S0", "S1", "S2", "S3", "S4", "S7", "S8", "S9", "S10", "S11", "S12", "S13")
    assert C.STAGE_IDS == ("N0", "N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8")
    assert C.SUBSTAGE_IDS == ("N4a", "N4b", "N6a", "N6b", "N6c")
    assert C.SCRATCH_BUILD_ROOT_NAME == ".stage-b-build"


def test_edge_and_nonedge_tables_match_the_certified_design():
    assert len(C.TABLE_EDGES) == 28
    assert len(set(C.TABLE_EDGES)) == 28
    for consumer, consumed, _edge in C.TABLE_EDGES:
        assert consumer != consumed
        assert C.NODE_RANKS[consumer] > C.NODE_RANKS[consumed], (consumer, consumed)
    assert set(C.NODE_RANKS) == set(C.NODE_IDS)
    assert len(set(C.NODE_RANKS.values())) == 10
    assert {frozenset(pair) for pair in C.TABLE_NONEDGES} == {
        frozenset(("S1", "S3")), frozenset(("S1", "S4")), frozenset(("S3", "S4"))}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_constants.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_evidence_constants'`

- [ ] **Step 3: Write minimal implementation**

```python
"""Closed constants and registries for the Gate-0 Recovery Evidence-DAG.

Authority: docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md, certified
subject 9c9d1f7e63b7015cf628aadfd493210a430c02f7 / blob c2011ad8874a24d8d3459e20cf6d89d53472ccc1.

This module carries data only.  It performs no I/O, no measurement and no evaluation, and it
imports nothing from the historical v1/v2/v3 surface.
"""
from __future__ import annotations

from typing import Any

# --- predicate result vocabulary (mirrors the existing 3-tuple convention) -------------------
SATISFIED, FAILED, NOT_OBSERVED = "SATISFIED", "FAILED", "NOT_OBSERVED"
PredicateResult = tuple[str, str | None, str | None]


def satisfied() -> PredicateResult:
    return (SATISFIED, None, None)


def failed(code: str, detail: str | None = None) -> PredicateResult:
    return (FAILED, detail, code)


def not_observed(code: str, detail: str | None = None) -> PredicateResult:
    return (NOT_OBSERVED, detail, code)


# --- §8.4/§10.2 B1 ---------------------------------------------------------------------------
B1_S8_EXTRACTION_SHA256 = "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4"
S8_EXTRACTION_BYTES = 768

# --- §8.5 SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY (measured on the preserved fixture) -----
PRESERVED_FIXTURE_CODE_DIRECTORY_SHA256 = (
    "7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc")

# --- §9.5 retention --------------------------------------------------------------------------
RETENTION_MODES = frozenset({"RETAINED_OBJECT", "RETAINED_SEAL_TIME_MEASUREMENT_ONLY"})
MODE_A = "RETAINED_OBJECT"
MODE_B = "RETAINED_SEAL_TIME_MEASUREMENT_ONLY"
MEASUREMENT_ONLY_DIGEST_KEYS = frozenset({"requirements_blob_sha256", "cms_signature_blob_sha256"})

# --- §8.3 / §8.7 special slots ---------------------------------------------------------------
SUPPORTED_SEAL_SPECIAL_SLOTS = 7
UNBOUND_SPECIAL_SLOTS = (-4, -6)
BOUND_RETAINED_SLOTS = (-1, -3, -5, -7)
BOUND_ELIDED_SLOT = -2
SPECIAL_SLOT_DISPOSITION: dict[int, str] = {
    -1: "BOUND_RETAINED_OBJECT",
    -2: "BOUND_ELIDED_MEASUREMENT",
    -3: "BOUND_RETAINED_OBJECT",
    -4: "UNBOUND_SPECIAL_SLOT",
    -5: "BOUND_RETAINED_OBJECT",
    -6: "UNBOUND_SPECIAL_SLOT",
    -7: "BOUND_RETAINED_OBJECT",
}
SPECIAL_SLOT_PREIMAGE: dict[int, str] = {
    -1: "Contents/Info.plist",
    -2: "Requirements",
    -3: "Contents/_CodeSignature/CodeResources",
    -5: "Entitlements",
    -7: "DER-Entitlements",
}

# --- §8.2/§8.3 projection + identity.json ----------------------------------------------------
PROJECTION_MEMBER_NAMES = (
    "code-region.bin", "Info.plist", "CodeResources", "superblob-index.bin",
    "CodeDirectory.bin", "Entitlements.blob", "DER-Entitlements.blob", "identity.json")

IDENTITY_MANIFEST_FIELDS: dict[str, type] = {
    "code_directory_identity_class": str,
    "code_limit": int,
    "page_size": int,
    "bound_special_slot_digests": dict,
    "unbound_special_slot_state": dict,
    "elided_blob_digests": dict,
    "bundle_identifier": str,
    "authority_tuple": dict,
    "parent_commit": str,
    "projection_paths": dict,
}

# --- §9.4 references -------------------------------------------------------------------------
REFERENCE_CLASSES = ("PATH_REFERENCE", "FILE_BLOB_REFERENCE", "COMMIT_OBJECT_REFERENCE",
                     "AUTHORITY_DESIGN_RECORD_REFERENCE")
RESOLUTION_ARMS = ("a_package_path", "b_tracked_path_at_anchor", "c_object_database",
                   "d_authority_design_record")

# --- §9.7 entitlement allowlist --------------------------------------------------------------
ENTITLEMENT_PERMITTED_KEYS = frozenset({
    "com.apple.security.app-sandbox",
    "com.apple.security.temporary-exception.files.absolute-path.read-only",
    "com.apple.security.temporary-exception.files.absolute-path.read-write"})
# The four keys must be absent or false (§9.7).
ENTITLEMENT_PROHIBITED_KEYS = frozenset({
    "com.apple.security.network.client",
    "com.apple.security.network.server",
    "com.apple.security.temporary-exception.network.client",
    "com.apple.security.temporary-exception.network.server"})

# --- §12.4 deterministic scan aids; semantic classes remain authoritative ---------------------
PRIVACY_SEMANTICS_AUTHORITY = "REVISION7_SECTION_12_4"
PERSONAL_VALUE_SCAN_AIDS: dict[str, str] = {
    "EMAIL_ADDRESS": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "CERTIFICATE_COMMON_NAME": r"Apple\s+Development:\s*[^<\n\"]+",
    "DESIGNATED_REQUIREMENT_EXPRESSION": r"\bdesignated\s*=>\s*",
}
# These tokens are V-18 deterministic aids only.  They do not define Class-B semantics.
FORBIDDEN_FIELD_TOKENS = ("retention_mode", "retention_class", "retention_exemption",
                          "measurement_only_mode", "evidence_retention_class")
PLACEHOLDER_TOKENS = ("TBD", "TODO", "FIXME", "XXX", "LOREM")

# --- §10.5 -------------------------------------------------------------------------------------
FORBIDDEN_CLAIMS = (
    "the exact signed bundle is retained",
    "no team identifier is retained anywhere",
    "the superblob ends exactly at EOF",
    "the retained index carries each blob's length",
    "because they are separate, they are sound",
    "the signature protects the bundle",
    "B1 may be parameterized by a generation-scoped ruling",
    "the I-12 or V-12 instruments prove the no-producer-selected-retention rule",
)

# --- §3.1/§4.1/§4.2 ----------------------------------------------------------------------------
NODE_IDS = ("S0", "S1", "S2", "S3", "S4", "S7", "S8", "S9", "S10", "S11", "S12", "S13")
STAGE_IDS = ("N0", "N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8")
SUBSTAGE_IDS = ("N4a", "N4b", "N6a", "N6b", "N6c")
SCRATCH_BUILD_ROOT_NAME = ".stage-b-build"

# --- §4.3 rank assignment (retained as verified) ---------------------------------------------
NODE_RANKS: dict[str, int] = {
    "S0": 0, "S1": 1, "S3": 1, "S4": 1, "S2": 2, "S7": 3, "S9": 4, "S8": 5,
    "S11": 6, "S12": 7, "S10": 8, "S13": 9}

# --- §5.2/§13.1 predicate id -> failure code (the TABLE-CODES bijection) ----------------------
PREDICATE_FAILURE_CODES: dict[str, str] = {
    "P1": "AUTHORITY_ECHO_MISMATCH",
    "P2": "GENERATION_IDENTITY_COLLISION",
    "P3a": "RENDER_INPUT_NOT_FROZEN",
    "P3b": "OUTPUT_ROOT_AMBIGUOUS",
    "P4": "SIGNING_ENTITLEMENTS_NOT_FROZEN",
    "P5a": "BUILD_OUTPUT_SEAL_NOT_FROZEN",
    "P5b": "SEAL_IDENTITY_HOME_INCOMPLETE",
    "P6": "SIGNED_BYTES_NOT_VERIFIER_DERIVED",
    "P7": "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE",
    "P8": "S8_NOT_RETAINED_EXACTLY",
    "P9": "BASELINE_ANCHOR_NOT_APPLIED",
    "P10": "ENTITLEMENT_ALLOWLIST_VIOLATION",
    "P11": "SIGNING_IDENTITY_DRIFT",
    "P12": "SEAL_PROJECTION_ELISION_INVALID",
    "P13": "SEAL_PROJECTION_PRIVACY_VIOLATION",
    "P14": "RENDER_NOT_BYTE_REPRODUCIBLE",
    "P15": "REPRODUCIBILITY_PROOF_VACUOUS",
    "P16": "RESULT_MANIFEST_NOT_FINAL",
    "P17": "AUTHORITY_CONSUMPTION_NOT_RECORDED",
    "P18a": "PREBUILD_ANCHOR_NOT_FROZEN",
    "P18b": "FROZEN_EVIDENCE_MUTATED_BY_BUILD",
    "P18c": "ANCHOR_DIGEST_NOT_RECORDED",
    "P19": "EVIDENCE_REFERENCE_UNRESOLVED",
    "P20": "EVIDENCE_NOT_RETAINED",
    "P21": "EVIDENCE_PACKAGE_NOT_ADDITIVE",
    "P22": "GENERATION_B_TIER1_GATE_UNMET",
    "P23": "GATE_COVERAGE_INCOMPLETE",
    "P24": "ENVELOPE_REFERENCE_NOT_ACCEPTED",
    "P25": "RAW_DISCOVERY_RETAINED",
}
EVIDENCE_DAG_PREDICATE_IDS = tuple(PREDICATE_FAILURE_CODES)

# Canonical main / authority blobs (verifier-derived inputs, never producer-authored).
AUTHORITY_PATHS: dict[str, str] = {
    "canonical_contracts": "docs/architecture/CANONICAL_CONTRACTS.md",
    "c2_spec": "docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md",
    "rev9_plan": "docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md",
    "design_record": "docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md",
    "evidence_dag_spec": "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md",
}

# --- §14.2 TABLE-TIER1-GATE as data; each capability row names >=1 predicate id ---------------
_TIER1: list[dict[str, Any]] = [
    {"row": 1, "kind": "capability", "predicates": ("P1",), "check": "derive_authority_tuple_then_diverge_echo"},
    {"row": 2, "kind": "capability", "predicates": ("P3a", "P3b"), "check": "frozen_input_passthrough"},
    {"row": 3, "kind": "capability", "predicates": ("P2",), "check": "recompute_generation_identity_then_reuse"},
    {"row": 4, "kind": "capability", "predicates": ("P4",), "check": "sign_time_byte_binding"},
    {"row": 5, "kind": "capability", "predicates": ("P5a", "P5b"), "check": "exclusive_destination_and_seal"},
    {"row": 6, "kind": "capability", "predicates": ("P6",), "check": "verifier_measurement_from_seal"},
    {"row": 7, "kind": "capability", "predicates": ("P7", "P8"), "check": "exact_s8_retention_and_b1"},
    {"row": 8, "kind": "capability", "predicates": ("P9",), "check": "baseline_application_record"},
    {"row": 9, "kind": "capability", "predicates": ("P10",), "check": "entitlement_key_closure"},
    {"row": 10, "kind": "capability", "predicates": ("P11",), "check": "signing_identity_derived_value"},
    {"row": 11, "kind": "capability", "predicates": ("P12", "P13"), "check": "projection_elision_and_privacy_scan"},
    {"row": 12, "kind": "capability", "predicates": ("P14", "P15"), "check": "reproducibility_equality_and_nonvacuity"},
    {"row": 13, "kind": "capability", "predicates": ("P16", "P17"), "check": "result_order_and_manifest_record"},
    {"row": 14, "kind": "capability", "predicates": ("P18a", "P18b", "P18c"), "check": "anchor_equality_immutability_recording"},
    {"row": 15, "kind": "capability", "predicates": ("P19",), "check": "reference_resolution_including_commit_objects"},
    {"row": 16, "kind": "capability", "predicates": ("P20", "P21"), "check": "package_retention_and_additivity"},
    {"row": 17, "kind": "capability", "predicates": ("P24",), "check": "envelope_reference_acceptance"},
    {"row": 18, "kind": "capability", "predicates": ("P25",), "check": "raw_discovery_prohibition"},
    {"row": 19, "kind": "aggregate", "predicates": ("P22",), "check": "tier1_conjunction"},
    {"row": 20, "kind": "closure", "predicates": ("P23",), "check": "gate_coverage_closure"},
    {"row": 21, "kind": "reverification", "predicates": (), "check": "seal_tree_reverification"},
]
TIER1_ROWS = tuple(dict(row, predicates=tuple(row["predicates"])) for row in _TIER1)

# --- §4.4 TABLE-EDGES / §4.5 TABLE-NONEDGES as data (rank discipline is testable) ------------
TABLE_EDGES: tuple[tuple[str, str, str], ...] = (
    ("S2", "S1", "RENDERS_FROM"), ("S7", "S0", "PARENT_OF"), ("S7", "S1", "CONTAINS_BYTES"),
    ("S7", "S2", "CONTAINS_BYTES"), ("S7", "S3", "CONTAINS_BYTES"), ("S7", "S4", "CONTAINS_BYTES"),
    ("S9", "S7", "PARENT_OF"), ("S9", "S2", "RECORDS_IDENTITY"), ("S8", "S9", "DERIVES_FROM"),
    ("S8", "S2", "RECORDS_IDENTITY"), ("S11", "S1", "RECORDS_DIGEST"), ("S11", "S2", "RECORDS_DIGEST"),
    ("S11", "S3", "RECORDS_DIGEST"), ("S11", "S4", "RECORDS_DIGEST"), ("S11", "S7", "NAMES_COMMIT"),
    ("S11", "S8", "RECORDS_DIGEST"), ("S11", "S9", "NAMES_COMMIT"), ("S12", "S1", "RENDERS_FROM"),
    ("S12", "S2", "RECORDS_DIGEST"), ("S12", "S8", "RECORDS_DIGEST"), ("S12", "S11", "RECORDS_DIGEST"),
    ("S10", "S0", "NAMES_COMMIT"), ("S10", "S7", "NAMES_COMMIT"), ("S10", "S9", "NAMES_COMMIT"),
    ("S10", "S8", "RECORDS_DIGEST"), ("S10", "S11", "RECORDS_DIGEST"), ("S10", "S12", "RECORDS_DIGEST"),
    ("S13", "S7", "CONTAINS_BYTES"),
)
TABLE_NONEDGES: tuple[tuple[str, str], ...] = (("S1", "S3"), ("S1", "S4"), ("S3", "S4"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_constants.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_constants.py \
        tests/gate0/unit/test_evidence_dag_constants.py
git commit -m "feat(evidence-dag): add closed constants, predicate registry and tier-1 row data"
```

---

## Task 2: Git object plumbing

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_git.py`
- Test: `tests/gate0/unit/test_evidence_dag_git.py`

**Interfaces:**
- Consumes: nothing from prior tasks.
- Produces: `GitError`; `GitObjectStore(repo_root: Path)` with `rev_parse(rev: str) -> str`, `exists(sha: str) -> bool`, `object_type(sha: str) -> str`, `parent_of(commit: str) -> str | None`, `tree_of(commit: str) -> str`, `list_tree(commit: str) -> dict[str, str]`, `blob_at(commit: str, path: str) -> GitBlobOID | None`, `read_bytes(commit: str, path: str) -> bytes`, `content_sha256(data: bytes) -> ContentSHA256`, `hash_blob(data: bytes) -> GitBlobOID`, `write_blob(data: bytes) -> GitBlobOID`, `create_tree(entries: Mapping[str, GitBlobOID]) -> GitTreeOID`, `create_commit(tree_sha: GitTreeOID, parents: Sequence[str], message: str, *, author: str = "gate0-evidence-dag") -> GitCommitOID`, `diff_name_status(left: str, right: str, *, diff_filter: str | None = None) -> dict[str, str]`, `ancestor_commits(commit: str) -> tuple[str, ...]`, `tracked_blob_ids(commit: str = "HEAD") -> dict[str, GitBlobOID]`, `resolve_ref(ref_name: str) -> str`, `create_ref(ref_name: str, commit: str) -> None`, `update_ref(ref_name: str, new_commit: str, old_commit: str) -> None`, `object_reachable_from_ref(object_id: str, object_kind: str, ref_name: str) -> bool`; plus `evidence_package_ref(generation_identity)` and `evidence_ledger_ref(generation_identity)`. Domain aliases are NewType wrappers: ContentSHA256, GitBlobOID, GitTreeOID, GitCommitOID.

- [ ] **Step 1: Write the failing test**

```python
"""Git object plumbing for the Evidence-DAG (read + create, never destructive)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_git import (
    GitError, GitObjectStore, evidence_package_ref,
)


@pytest.fixture
def store(tmp_path: Path) -> GitObjectStore:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    return GitObjectStore(repo)


def _commit(store: GitObjectStore, files: dict[str, bytes], message: str,
            parents: tuple[str, ...] = ()) -> str:
    entries = {path: store.write_blob(data) for path, data in files.items()}
    tree = store.create_tree(entries)
    return store.create_commit(tree, parents, message)


def test_create_and_resolve_a_commit_tree_and_blob(store: GitObjectStore):
    sha = _commit(store, {"a.txt": b"alpha"}, "first")
    assert store.object_type(sha) == "commit"
    alpha_oid = store.blob_at(sha, "a.txt")
    assert alpha_oid is not None
    assert store.tree_of(sha) == store.create_tree({"a.txt": alpha_oid})
    assert store.list_tree(sha) == {"a.txt": alpha_oid}
    assert store.read_bytes(sha, "a.txt") == b"alpha"
    assert store.parent_of(sha) is None


def test_recursive_tree_builder_handles_two_nested_levels(store: GitObjectStore):
    sha = _commit(store, {"inputs/deep/S1.json": b"alpha", "seal/identity.json": b"beta"}, "nested")
    assert store.read_bytes(sha, "inputs/deep/S1.json") == b"alpha"
    assert store.read_bytes(sha, "seal/identity.json") == b"beta"
    assert set(store.list_tree(sha)) == {"inputs/deep/S1.json", "seal/identity.json"}


def test_hash_domains_are_explicit_and_content_sha_is_not_a_git_oid(store: GitObjectStore):
    oid = store.write_blob(b"same-bytes")
    digest = store.content_sha256(b"same-bytes")
    assert str(oid) != str(digest)
    assert len(str(digest)) == 64


def test_diff_filter_mdrt_ignores_lawful_addition_but_reports_mutation(store: GitObjectStore):
    first = _commit(store, {"a.txt": b"alpha"}, "first")
    added = _commit(store, {"a.txt": b"alpha", "b.txt": b"beta"}, "added", (first,))
    assert store.diff_name_status(first, added, diff_filter="MDRT") == {}
    mutated = _commit(store, {"a.txt": b"changed", "b.txt": b"beta"}, "mutated", (added,))
    assert store.diff_name_status(added, mutated, diff_filter="MDRT") == {"a.txt": "M"}


def test_parent_and_ancestor_order(store: GitObjectStore):
    first = _commit(store, {"a.txt": b"alpha"}, "first")
    second = _commit(store, {"a.txt": b"alpha", "b.txt": b"beta"}, "second", (first,))
    assert store.parent_of(second) == first
    assert store.ancestor_commits(second) == (second, first)
    package_ref = evidence_package_ref("e" * 64)
    store.create_ref(package_ref, second)
    assert store.resolve_ref(package_ref) == second
    assert store.object_reachable_from_ref(first, "commit", package_ref)
    assert store.object_reachable_from_ref(store.tree_of(first), "tree", package_ref)
    assert not store.object_reachable_from_ref(
        _commit(store, {"orphan.txt": b"x"}, "orphan"), "commit", package_ref)


def test_diff_name_status_reports_modification_and_addition(store: GitObjectStore):
    first = _commit(store, {"a.txt": b"alpha"}, "first")
    second = _commit(store, {"a.txt": b"alpha2", "b.txt": b"beta"}, "second", (first,))
    diff = store.diff_name_status(first, second)
    assert diff == {"a.txt": "M", "b.txt": "A"}


def test_missing_path_and_bad_revision_raise_git_error(store: GitObjectStore):
    sha = _commit(store, {"a.txt": b"alpha"}, "first")
    assert store.blob_at(sha, "nope.txt") is None
    with pytest.raises(GitError):
        store.rev_parse("does-not-exist")
    with pytest.raises(GitError):
        store.read_bytes(sha, "nope.txt")


def test_tracked_blob_ids_is_limited_to_the_tree(store: GitObjectStore):
    sha = _commit(store, {"a.txt": b"alpha", "b.txt": b"beta"}, "first")
    assert store.tracked_blob_ids(sha) == {
        "a.txt": store.hash_blob(b"alpha"), "b.txt": store.hash_blob(b"beta")}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_git.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate0.feasibility.macos_stage_b_evidence_git'`

- [ ] **Step 3: Write minimal implementation**

```python
"""Git object plumbing for the Evidence-DAG.

Read helpers resolve identities from the object database; the three write helpers create new
blobs, trees and commits only.  This module never resets, cleans, rebases, amends or pushes, and
it is the only Evidence-DAG module that shells out to ``git``.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NewType

ContentSHA256 = NewType("ContentSHA256", str)
GitBlobOID = NewType("GitBlobOID", str)
GitTreeOID = NewType("GitTreeOID", str)
GitCommitOID = NewType("GitCommitOID", str)

EVIDENCE_PACKAGE_REF_ROOT = "refs/heads/gate0/evidence-package"
EVIDENCE_LEDGER_REF_ROOT = "refs/heads/gate0/evidence-ledger"

def _generation_ref(root: str, generation_identity: str) -> str:
    if len(generation_identity) != 64 or any(
            c not in "0123456789abcdef" for c in generation_identity):
        raise GitError("INVALID_GENERATION_IDENTITY")
    return f"{root}/{generation_identity}"

def evidence_package_ref(generation_identity: str) -> str:
    return _generation_ref(EVIDENCE_PACKAGE_REF_ROOT, generation_identity)

def evidence_ledger_ref(generation_identity: str) -> str:
    return _generation_ref(EVIDENCE_LEDGER_REF_ROOT, generation_identity)

_DETERMINISTIC_ENV = {
    "GIT_AUTHOR_NAME": "gate0-evidence-dag", "GIT_AUTHOR_EMAIL": "evidence-dag@invalid",
    "GIT_COMMITTER_NAME": "gate0-evidence-dag", "GIT_COMMITTER_EMAIL": "evidence-dag@invalid",
    "GIT_AUTHOR_DATE": "2026-09-20T00:00:00+0000", "GIT_COMMITTER_DATE": "2026-09-20T00:00:00+0000",
}


class GitError(RuntimeError):
    """Raised when a git invocation fails or a requested object does not exist."""


class GitObjectStore:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = Path(repo_root).resolve()

    # -- internals ---------------------------------------------------------------------------
    def _run(self, *args: str, check: bool = True, input_bytes: bytes | None = None) -> bytes:
        env = {**os.environ, **_DETERMINISTIC_ENV}
        completed = subprocess.run(["git", "-C", str(self.repo_root), *args],
                                   input=input_bytes, capture_output=True, env=env, check=False)
        if check and completed.returncode != 0:
            raise GitError(completed.stderr.decode("utf-8", "replace").strip() or " ".join(args))
        return completed.stdout

    # -- read -------------------------------------------------------------------------------
    def rev_parse(self, rev: str) -> str:
        return self._run("rev-parse", "--verify", f"{rev}^{{commit}}").decode().strip()

    def exists(self, sha: str) -> bool:
        completed = subprocess.run(["git", "-C", str(self.repo_root), "cat-file", "-e", sha],
                                   capture_output=True, check=False)
        return completed.returncode == 0

    def object_type(self, sha: str) -> str:
        return self._run("cat-file", "-t", sha).decode().strip()

    def parent_of(self, commit: str) -> str | None:
        out = self._run("rev-list", "--parents", "-n", "1", commit).decode().split()
        return out[1] if len(out) > 1 else None

    def tree_of(self, commit: str) -> GitTreeOID:
        return GitTreeOID(self._run("rev-parse", f"{commit}^{{tree}}").decode().strip())

    def list_tree(self, commit: str) -> dict[str, GitBlobOID]:
        raw = self._run("ls-tree", "-r", "-z", commit)
        entries: dict[str, GitBlobOID] = {}
        for chunk in raw.split(b"\0"):
            if not chunk:
                continue
            meta, path = chunk.split(b"\t", 1)
            _mode, _type, sha = meta.decode().split()
            entries[path.decode()] = GitBlobOID(sha)
        return entries

    def blob_at(self, commit: str, path: str) -> GitBlobOID | None:
        return self.list_tree(commit).get(path)

    def read_bytes(self, commit: str, path: str) -> bytes:
        if self.blob_at(commit, path) is None:
            raise GitError(f"PATH_NOT_IN_COMMIT:{path}")
        return self._run("cat-file", "blob", f"{commit}:{path}")

    def content_sha256(self, data: bytes) -> ContentSHA256:
        return ContentSHA256(hashlib.sha256(data).hexdigest())

    def hash_blob(self, data: bytes) -> GitBlobOID:
        return GitBlobOID(self._run("hash-object", "-t", "blob", "--stdin", input_bytes=data).decode().strip())

    def diff_name_status(self, left: str, right: str, *, diff_filter: str | None = None) -> dict[str, str]:
        args = ["diff", "--name-status", "-z"]
        if diff_filter is not None:
            args.append(f"--diff-filter={diff_filter}")
        raw = self._run(*args, left, right)
        parts = [p.decode() for p in raw.split(b"\0") if p]
        return {parts[i + 1]: parts[i] for i in range(0, len(parts) - 1, 2)}

    def ancestor_commits(self, commit: str) -> tuple[str, ...]:
        return tuple(self._run("rev-list", commit).decode().split())

    def tracked_blob_ids(self, commit: str = "HEAD") -> dict[str, GitBlobOID]:
        return self.list_tree(commit)

    def resolve_ref(self, ref_name: str) -> str:
        return self._run("rev-parse", "--verify", f"{ref_name}^{{commit}}").decode().strip()

    def object_reachable_from_ref(self, object_id: str, object_kind: str,
                                  ref_name: str) -> bool:
        try:
            head = self.resolve_ref(ref_name)
        except GitError:
            return False
        commits = self.ancestor_commits(head)
        if object_kind == "commit":
            return self.exists(object_id) and self.object_type(object_id) == "commit" and object_id in commits
        if object_kind == "tree":
            return (self.exists(object_id) and self.object_type(object_id) == "tree"
                    and object_id in {str(self.tree_of(c)) for c in commits})
        return False

    # -- create (new objects/refs only; no destructive rewrite) -----------------------------
    def create_ref(self, ref_name: str, commit: str) -> None:
        resolved = self.rev_parse(commit)
        self._run("update-ref", ref_name, resolved, "0" * 40)

    def update_ref(self, ref_name: str, new_commit: str, old_commit: str) -> None:
        self._run("update-ref", ref_name, self.rev_parse(new_commit), self.rev_parse(old_commit))

    def write_blob(self, data: bytes) -> GitBlobOID:
        return GitBlobOID(self._run("hash-object", "-w", "-t", "blob", "--stdin", input_bytes=data).decode().strip())

    def create_tree(self, entries: Mapping[str, GitBlobOID]) -> GitTreeOID:
        """Build nested trees bottom-up; no mktree input path ever contains a slash."""
        root: dict[str, object] = {}
        for path, blob_oid in entries.items():
            parts = path.split("/")
            if not path or any(part in ("", ".", "..") for part in parts):
                raise GitError(f"INVALID_TREE_PATH:{path}")
            node = root
            for part in parts[:-1]:
                child = node.setdefault(part, {})
                if not isinstance(child, dict):
                    raise GitError(f"TREE_PATH_COLLISION:{path}")
                node = child
            if parts[-1] in node:
                raise GitError(f"TREE_PATH_COLLISION:{path}")
            node[parts[-1]] = GitBlobOID(str(blob_oid))

        def build(node: Mapping[str, object]) -> GitTreeOID:
            rows: list[bytes] = []
            for name in sorted(node):
                value = node[name]
                if isinstance(value, dict):
                    oid = build(value)
                    rows.append(f"040000 tree {oid}\t{name}\n".encode("utf-8"))
                else:
                    rows.append(f"100644 blob {value}\t{name}\n".encode("utf-8"))
            return GitTreeOID(self._run("mktree", input_bytes=b"".join(rows)).decode().strip())
        return build(root)

    def create_commit(self, tree_sha: GitTreeOID, parents: Sequence[str], message: str, *,
                      author: str = "gate0-evidence-dag") -> GitCommitOID:
        args = ["commit-tree", tree_sha]
        for parent in parents:
            args += ["-p", parent]
        return GitCommitOID(self._run(*args, input_bytes=(message.rstrip("\n") + "\n").encode("utf-8")).decode().strip())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_git.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_git.py tests/gate0/unit/test_evidence_dag_git.py
git commit -m "feat(evidence-dag): add non-destructive git object plumbing"
```

---

## Task 3: Read-only Mach-O / CodeDirectory parser

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_macho.py`
- Modify: `tests/gate0/conftest.py` (add the shared `signed_image_builder` fixture after the existing v3 fixture block; add `import struct` to the stdlib imports)
- Test: `tests/gate0/unit/test_evidence_dag_macho.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_constants` (`SUPPORTED_SEAL_SPECIAL_SLOTS`, `UNBOUND_SPECIAL_SLOTS`).
- Produces: `MachOParseError`; `CodeDirectoryFields` dataclass (`version`, `hash_offset`, `identifier_offset`, `n_special_slots`, `n_code_slots`, `code_limit`, `hash_size`, `hash_type`, `page_size_log2`, `team_offset`, `identifier`, `team_identifier`); `SuperblobEntry` dataclass (`blob_type`, `offset`); `SignedExecutableImage` dataclass (`signature_dataoff`, `signature_datasize`, `superblob_bytes`, `index`, `code_directory_bytes`, `fields`, `members`, `special_slot_digests`, `code_slot_digests`); `sha256_hex(data: bytes) -> str`; `parse_signed_executable_bytes(data: bytes) -> SignedExecutableImage`; `code_region_bytes(data: bytes, image: SignedExecutableImage) -> bytes`; `entitlement_key_closure(keys: Iterable[str]) -> tuple[frozenset[str], frozenset[str]]`; `evaluate_p10(keys) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""Read-only Mach-O -> LC_CODE_SIGNATURE -> superblob -> CodeDirectory parser."""
from __future__ import annotations

import struct

import pytest

from gate0.feasibility.macos_stage_b_evidence_macho import (
    MachOParseError, code_region_bytes, entitlement_key_closure, parse_signed_executable_bytes,
    sha256_hex,
)

PAGE = 16384
CODE_LIMIT = PAGE * 2
def _blob(magic: int, payload: bytes) -> bytes:
    return struct.pack(">II", magic, 8 + len(payload)) + payload


REQUIREMENTS_BLOB = _blob(0xFADE0C01, b"requirements-bytes")
ENTITLEMENTS_BLOB = _blob(0xFADE7171, b"<plist>ent</plist>")
DER_ENTITLEMENTS_BLOB = _blob(0xFADE7172, b"der-bytes")
def _slots() -> dict[int, bytes]:
    return {-1: b"info-plist", -2: REQUIREMENTS_BLOB, -3: b"code-resources",
            -5: ENTITLEMENTS_BLOB, -7: DER_ENTITLEMENTS_BLOB, -4: b"", -6: b""}


def test_parser_reads_code_directory_fields(signed_image_builder):
    image = parse_signed_executable_bytes(signed_image_builder(special_slots=_slots()))
    fields = image.fields
    assert (fields.n_special_slots, fields.n_code_slots, fields.code_limit) == (7, 2, CODE_LIMIT)
    assert (fields.hash_size, fields.hash_type, fields.page_size_log2) == (32, 2, 14)
    assert fields.identifier == "org.centaurioun.video-intelligence-pipeline.gate0.stageb"
    assert fields.team_identifier == "TEAMID1234"


def test_synthetic_fixture_structure_is_directly_proven_before_higher_level_use(signed_image_builder):
    data = signed_image_builder(special_slots=_slots())
    image = parse_signed_executable_bytes(data)
    assert image.fields.identifier == "org.centaurioun.video-intelligence-pipeline.gate0.stageb"
    assert image.fields.team_identifier == "TEAMID1234"
    assert image.fields.n_special_slots == 7
    assert all(len(bytes.fromhex(v)) == 32 for v in image.special_slot_digests.values())
    assert len(image.code_directory_bytes) == image.fields.hash_offset + image.fields.hash_size * image.fields.n_code_slots
    assert len(data) == CODE_LIMIT + len(image.superblob_bytes)


def test_special_slot_digests_match_named_preimages(signed_image_builder):
    image = parse_signed_executable_bytes(signed_image_builder(special_slots=_slots()))
    assert image.special_slot_digests[-1] == sha256_hex(b"info-plist")
    assert image.special_slot_digests[-2] == sha256_hex(REQUIREMENTS_BLOB)
    assert image.special_slot_digests[-3] == sha256_hex(b"code-resources")
    assert image.special_slot_digests[-5] == sha256_hex(ENTITLEMENTS_BLOB)
    assert image.special_slot_digests[-7] == sha256_hex(DER_ENTITLEMENTS_BLOB)


def test_unbound_slots_are_all_zero_and_code_slots_recompute(signed_image_builder):
    data = signed_image_builder(special_slots=_slots())
    image = parse_signed_executable_bytes(data)
    assert image.special_slot_digests[-4] == "0" * 64
    assert image.special_slot_digests[-6] == "0" * 64
    region = code_region_bytes(data, image)
    assert image.code_slot_digests == tuple(
        sha256_hex(region[i * PAGE:(i + 1) * PAGE]) for i in range(2))


def test_nonzero_unbound_slot_is_reported_not_hidden(signed_image_builder):
    image = parse_signed_executable_bytes(signed_image_builder(
        special_slots={**_slots(), -4: b"smuggled"}, unbound_nonzero=True))
    assert image.special_slot_digests[-4] != "0" * 64


def test_code_directory_identity_is_the_sha256_of_the_directory_blob(signed_image_builder):
    image = parse_signed_executable_bytes(signed_image_builder(special_slots=_slots()))
    assert sha256_hex(image.code_directory_bytes) == sha256_hex(image.members[0x0])


def test_unsupported_special_slot_count_fails_closed(signed_image_builder):
    data = bytearray(signed_image_builder(special_slots=_slots()))
    code_directory_header = CODE_LIMIT + 52               # signature dataoff + superblob header/index
    struct.pack_into(">I", data, code_directory_header + 24, 6)   # nSpecialSlots := 6
    with pytest.raises(MachOParseError) as excinfo:
        parse_signed_executable_bytes(bytes(data))
    assert "UNSUPPORTED_SPECIAL_SLOTS" in str(excinfo.value)


def test_entitlement_key_closure_against_the_declared_allowlist():
    permitted, prohibited = entitlement_key_closure([
        "com.apple.security.app-sandbox",
        "com.apple.security.network.client"])
    assert permitted == frozenset({"com.apple.security.app-sandbox"})
    assert prohibited == frozenset({"com.apple.security.network.client"})
    from gate0.feasibility.macos_stage_b_evidence_constants import ENTITLEMENT_PROHIBITED_KEYS
    from gate0.feasibility.macos_stage_b_evidence_macho import evaluate_p10
    assert evaluate_p10(["com.apple.security.app-sandbox"])[0] == "SATISFIED"
    for key in ENTITLEMENT_PROHIBITED_KEYS:
        assert evaluate_p10([key])[2] == "ENTITLEMENT_ALLOWLIST_VIOLATION"
    assert evaluate_p10(["unknown.entitlement"])[2] == "ENTITLEMENT_ALLOWLIST_VIOLATION"
```

Append to `tests/gate0/conftest.py` after the existing v3 fixture block:

```python
@pytest.fixture
def signed_image_builder():
    """Return a builder that assembles a minimal, structurally real signed Mach-O image.

    The image is synthetic: no bytes come from a real build, no ``codesign`` is executed, and
    nothing is written outside the test process.
    """
    def _build(*, special_slots, code_slots=2, include_cms=True, unbound_nonzero=False):
        page, code_limit = 16384, 16384 * 2
        identifier = b"org.centaurioun.video-intelligence-pipeline.gate0.stageb\0"
        team = b"TEAMID1234\0"
        # Version 0x20400 has an 88-byte fixed header through execSegFlags.
        ident_offset = 88
        team_offset = ident_offset + len(identifier)
        hash_offset = team_offset + len(team) + 32 * 7
        size = hash_offset + 32 * code_slots
        cd = bytearray(size)
        struct.pack_into(">IIIIIIIII", cd, 0, 0xFADE0C02, size, 0x20400, 0, hash_offset,
                         ident_offset, 7, code_slots, code_limit)
        struct.pack_into(">BBBB", cd, 36, 32, 2, 0, 14)
        struct.pack_into(">I", cd, 44, 0)             # scatterOffset
        struct.pack_into(">I", cd, 48, team_offset)   # teamOffset
        struct.pack_into(">I", cd, 52, 0)             # spare3
        struct.pack_into(">Q", cd, 56, code_limit)    # codeLimit64
        struct.pack_into(">QQQ", cd, 64, 0, code_limit, 0)  # execSegBase/Limit/Flags
        cd[ident_offset:ident_offset + len(identifier)] = identifier
        cd[team_offset:team_offset + len(team)] = team
        for slot, blob in special_slots.items():
            value = b"\0" * 32 if (slot in (-4, -6) and not unbound_nonzero) else \
                bytes.fromhex(hashlib.sha256(blob).hexdigest())
            cd[hash_offset + slot * 32:hash_offset + (slot + 1) * 32] = value

        others = {0x2: special_slots[-2], 0x5: special_slots[-5], 0x7: special_slots[-7]}
        if include_cms:
            cms_payload = b"cms-bytes"
            others[0x10000] = struct.pack(">II", 0xFADE0B01, 8 + len(cms_payload)) + cms_payload
        superblob_size = 12 + 8 * (1 + len(others)) + size + sum(len(v) for v in others.values())

        # The CodeDirectory codeLimit equals LC_CODE_SIGNATURE.dataoff. Header/load-command bytes
        # are part of the hashed code region; no duplicated zero prefix is inserted.
        code_region = bytearray(bytes(range(256)) * (code_limit // 256))
        struct.pack_into("<IiiIIIII", code_region, 0, 0xFEEDFACF, 0x0100000C, 0, 2, 1, 16, 0, 0)
        struct.pack_into("<IIII", code_region, 32, 0x1D, 16, code_limit, superblob_size)
        for i in range(code_slots):
            digest = hashlib.sha256(code_region[i * page:(i + 1) * page]).digest()
            cd[hash_offset + i * 32:hash_offset + (i + 1) * 32] = digest

        members = {0x0: bytes(cd), **others}
        order = sorted(members, key=lambda t: {0x0: 0, 0x2: 1, 0x5: 2, 0x7: 3, 0x10000: 4}[t])
        cursor = 12 + 8 * len(members)
        offsets = {}
        for blob_type in order:
            offsets[blob_type] = cursor
            cursor += len(members[blob_type])
        assert cursor == superblob_size
        superblob = bytearray(cursor)
        struct.pack_into(">III", superblob, 0, 0xFADE0CC0, cursor, len(members))
        for i, blob_type in enumerate(order):
            struct.pack_into(">II", superblob, 12 + 8 * i, blob_type, offsets[blob_type])
            superblob[offsets[blob_type]:offsets[blob_type] + len(members[blob_type])] = members[blob_type]
        return bytes(code_region) + bytes(superblob)
    return _build
```

`tests/gate0/conftest.py` line 36 already imports `hashlib`; it does **not** import `struct`. Add
`import struct` to the existing stdlib import block (between line 39 `import subprocess` and line 40
`import sys`) in this same step.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_macho.py -q`
Expected: FAIL — `ModuleNotFoundError` for `macos_stage_b_evidence_macho`. The `signed_image_builder` fixture is authored in the same RED step and therefore MUST already collect; a missing-fixture error is a plan-execution defect.

- [ ] **Step 3: Write minimal implementation**

```python
"""Read-only Mach-O / LC_CODE_SIGNATURE / superblob / CodeDirectory parser.

Bytes in, dataclasses out.  This module never executes ``codesign``, never writes, and never
consults the network.  It supports exactly the seal schema the certified design declares
(``nSpecialSlots == 7``) and fails closed for any other count, asserting nothing about other
schemas (spec §8.3).
"""
from __future__ import annotations

import hashlib
import struct
from collections.abc import Iterable
from dataclasses import dataclass

from gate0.feasibility.macos_stage_b_evidence_constants import (
    ENTITLEMENT_PERMITTED_KEYS, ENTITLEMENT_PROHIBITED_KEYS, SUPPORTED_SEAL_SPECIAL_SLOTS,
    PredicateResult, failed, satisfied,
)

_LC_CODE_SIGNATURE = 0x1D
_MACHO_64_LE = 0xFEEDFACF
_MACHO_64_BE = 0xCFFAEDFE
_SUPERBLOB_MAGIC = 0xFADE0CC0
_CODE_DIRECTORY_MAGIC = 0xFADE0C02
_CODE_DIRECTORY_FIXED = 44
_SHA256_SIZE = 32


class MachOParseError(ValueError):
    """Raised when the image is truncated, unsupported, or self-inconsistent."""


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class CodeDirectoryFields:
    version: int
    hash_offset: int
    identifier_offset: int
    n_special_slots: int
    n_code_slots: int
    code_limit: int
    hash_size: int
    hash_type: int
    page_size_log2: int
    team_offset: int
    identifier: str
    team_identifier: str


@dataclass(frozen=True)
class SuperblobEntry:
    blob_type: int
    offset: int


@dataclass(frozen=True)
class SignedExecutableImage:
    signature_dataoff: int
    signature_datasize: int
    superblob_bytes: bytes
    index: tuple[SuperblobEntry, ...]
    code_directory_bytes: bytes
    fields: CodeDirectoryFields
    members: dict[int, bytes]
    special_slot_digests: dict[int, str]
    code_slot_digests: tuple[str, ...]


def _c_string(blob: bytes, offset: int) -> str:
    if not 0 < offset < len(blob):
        return ""
    end = blob.find(b"\0", offset)
    return blob[offset:end if end != -1 else len(blob)].decode("utf-8", "replace")


def _find_code_signature(data: bytes) -> tuple[int, int]:
    if len(data) < 32:
        raise MachOParseError("TRUNCATED_HEADER")
    magic = struct.unpack_from("<I", data, 0)[0]
    if magic == _MACHO_64_LE:
        endian, header_size = "<", 32
    elif magic == _MACHO_64_BE:
        endian, header_size = ">", 32
    else:
        raise MachOParseError("UNSUPPORTED_MACHO_MAGIC")
    ncmds = struct.unpack_from(endian + "I", data, 16)[0]
    cursor = header_size
    for _ in range(ncmds):
        if cursor + 8 > len(data):
            raise MachOParseError("TRUNCATED_LOAD_COMMAND")
        cmd, cmdsize = struct.unpack_from(endian + "II", data, cursor)
        if cmd == _LC_CODE_SIGNATURE:
            _cmd, _size, dataoff, datasize = struct.unpack_from(endian + "IIII", data, cursor)
            return dataoff, datasize
        cursor += cmdsize
    raise MachOParseError("LC_CODE_SIGNATURE_ABSENT")


def parse_signed_executable_bytes(data: bytes) -> SignedExecutableImage:
    dataoff, datasize = _find_code_signature(data)
    if dataoff + datasize > len(data):
        raise MachOParseError("TRUNCATED_SIGNATURE_REGION")
    region = data[dataoff:dataoff + datasize]
    if len(region) < 12:
        raise MachOParseError("TRUNCATED_SUPERBLOB")
    magic, length, count = struct.unpack_from(">III", region, 0)
    if magic != _SUPERBLOB_MAGIC:
        raise MachOParseError("UNSUPPORTED_SUPERBLOB_MAGIC")
    if length > len(region):
        raise MachOParseError("TRUNCATED_SUPERBLOB")
    index = tuple(SuperblobEntry(*struct.unpack_from(">II", region, 12 + 8 * i))
                  for i in range(count))
    members: dict[int, bytes] = {}
    for entry in index:
        if entry.offset + 8 > length:
            raise MachOParseError("TRUNCATED_BLOB_HEADER")
        _magic, blob_length = struct.unpack_from(">II", region, entry.offset)
        if entry.offset + blob_length > length:
            raise MachOParseError("TRUNCATED_BLOB")
        members[entry.blob_type] = region[entry.offset:entry.offset + blob_length]
    code_directory = members.get(0x0)
    if code_directory is None or len(code_directory) < _CODE_DIRECTORY_FIXED:
        raise MachOParseError("CODE_DIRECTORY_ABSENT")
    magic, _cd_length, version, _flags, hash_offset, ident_offset, n_special, n_code, code_limit = (
        struct.unpack_from(">IIIIIIIII", code_directory, 0))
    if magic != _CODE_DIRECTORY_MAGIC:
        raise MachOParseError("UNSUPPORTED_CODE_DIRECTORY_MAGIC")
    hash_size, hash_type, _platform, page_size_log2 = struct.unpack_from(">BBBB", code_directory, 36)
    team_offset = struct.unpack_from(">I", code_directory, 48)[0] if version >= 0x20200 else 0
    if n_special != SUPPORTED_SEAL_SPECIAL_SLOTS:
        raise MachOParseError(f"UNSUPPORTED_SPECIAL_SLOTS:{n_special}")
    if hash_offset + n_code * hash_size > len(code_directory):
        raise MachOParseError("TRUNCATED_CODE_SLOTS")
    if hash_offset - n_special * hash_size < 0:
        raise MachOParseError("TRUNCATED_SPECIAL_SLOTS")
    specials = {slot: code_directory[hash_offset + slot * hash_size:
                                     hash_offset + (slot + 1) * hash_size].hex()
                for slot in range(-n_special, 0)}
    code_slots = tuple(code_directory[hash_offset + i * hash_size:
                                      hash_offset + (i + 1) * hash_size].hex()
                       for i in range(n_code))
    fields = CodeDirectoryFields(
        version=version, hash_offset=hash_offset, identifier_offset=ident_offset,
        n_special_slots=n_special, n_code_slots=n_code, code_limit=code_limit,
        hash_size=hash_size, hash_type=hash_type, page_size_log2=page_size_log2,
        team_offset=team_offset, identifier=_c_string(code_directory, ident_offset),
        team_identifier=_c_string(code_directory, team_offset) if team_offset else "")
    return SignedExecutableImage(dataoff, datasize, bytes(region), index, code_directory, fields,
                                 members, specials, code_slots)


def code_region_bytes(data: bytes, image: SignedExecutableImage) -> bytes:
    effective = image.fields.code_limit
    if len(data) < effective:
        raise MachOParseError("TRUNCATED_CODE_REGION")
    return data[:effective]


def entitlement_key_closure(keys: Iterable[str]) -> tuple[frozenset[str], frozenset[str]]:
    key_set = frozenset(keys)
    return key_set & ENTITLEMENT_PERMITTED_KEYS, key_set - ENTITLEMENT_PERMITTED_KEYS


def evaluate_p10(keys: Iterable[str]) -> PredicateResult:
    permitted, outside_allowlist = entitlement_key_closure(keys)
    if outside_allowlist or any(key in ENTITLEMENT_PROHIBITED_KEYS for key in keys):
        return failed("ENTITLEMENT_ALLOWLIST_VIOLATION", ",".join(sorted(outside_allowlist)))
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_macho.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_macho.py \
        tests/gate0/unit/test_evidence_dag_macho.py tests/gate0/conftest.py
git commit -m "feat(evidence-dag): add read-only Mach-O/CodeDirectory parser and synthetic image builder"
```

---

## Task 4: Verifier-derived authority tuple, pre-N1 generation identity, and echo coherence

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. No target-Mac evidence and no live Stage-B action.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_authority.py`
- Test: `tests/gate0/unit/test_evidence_dag_authority.py`

**Governing design:** Revision-7 §5.2 P1/P2 and §7.1–§7.3. The current repository evaluation commit exists before N1 and is the only ordinal traversal anchor. S7 is created later and is forbidden from authority derivation.

**Interfaces:**
- `AuthorityTuple(base_controller_commit, applicable_spec_blob, applicable_plan_blob, design_record_blob, decision_record_id, generation_ordinal, generation_identity)`
- `derive_generation_ordinal(store, evaluation_commit) -> int`
- `derive_generation_identity(authority_without_identity, ordinal) -> str`
- `derive_authority(store, evaluation_commit) -> AuthorityTuple`
- `evaluate_p1(store, evaluation_commit, s3_echo) -> PredicateResult`
- `evaluate_p2(store, evaluation_commit, authority) -> PredicateResult`
- `resolve_design_record_digest(store, evaluation_commit) -> str`

No production function accepts an ancestry/S7 selector.

- [ ] **Step 1 — RED**

```python
def test_authority_is_frozen_from_the_current_pre_n1_evaluation_point(authority_repo):
    evaluation = _commit(authority_repo, "evaluation-1")
    authority = derive_authority(authority_repo, evaluation)
    assert authority.base_controller_commit == evaluation
    assert authority.generation_ordinal == 1
    assert authority.applicable_spec_blob == authority_repo.blob_at(
        evaluation, AUTHORITY_PATHS["evidence_dag_spec"])
    assert len(authority.generation_identity) == 64

def test_next_evaluation_point_counts_distinct_committed_s10_identities(authority_repo):
    first = _commit(authority_repo, "evaluation-1")
    a1 = derive_authority(authority_repo, first)
    manifest = authority_repo.write_blob(canonical_bytes({
        "authority_tuple": a1.as_dict()}))
    second_tree = authority_repo.create_tree({
        **authority_repo.list_tree(first),
        "results/S10.result-manifest.json": manifest})
    second = authority_repo.create_commit(second_tree, (first,), "evaluation-2")
    a2 = derive_authority(authority_repo, second)
    assert a2.generation_ordinal == 2
    assert a2.generation_identity != a1.generation_identity
    assert evaluate_p2(authority_repo, second, a2) == ("SATISFIED", None, None)

def test_reused_identity_or_altered_evaluation_point_fails_closed(authority_repo):
    first = _commit(authority_repo, "evaluation-1")
    a1 = derive_authority(authority_repo, first)
    manifest = authority_repo.write_blob(canonical_bytes({"authority_tuple": a1.as_dict()}))
    second = authority_repo.create_commit(
        authority_repo.create_tree({**authority_repo.list_tree(first),
                                    "results/S10.result-manifest.json": manifest}),
        (first,), "evaluation-2")
    forged = replace(a1, base_controller_commit=second)
    assert evaluate_p2(authority_repo, second, forged)[2] == "GENERATION_IDENTITY_COLLISION"
    assert evaluate_p2(authority_repo, second, a1)[2] == "GENERATION_IDENTITY_COLLISION"

def test_p1_checks_every_echo_and_design_record_digest(authority_repo):
    evaluation = _commit(authority_repo, "evaluation")
    authority = derive_authority(authority_repo, evaluation)
    assert evaluate_p1(authority_repo, evaluation, authority.as_dict()) == ("SATISFIED", None, None)
    for field in authority.as_dict():
        divergent = {**authority.as_dict(), field: ("0" * 64 if field != "generation_ordinal" else 99)}
        assert evaluate_p1(authority_repo, evaluation, divergent)[2] == "AUTHORITY_ECHO_MISMATCH"
    assert resolve_design_record_digest(authority_repo, evaluation) == authority.design_record_blob
```

Expected RED: module absent. These tests deliberately never create S7.

- [ ] **Step 2 — minimal implementation**

```python
RESULT_MANIFEST_NAME = "S10.result-manifest.json"

def _recorded_generation_identities(store, evaluation_commit):
    found = set()
    for commit in store.ancestor_commits(store.rev_parse(evaluation_commit)):
        for repo_path in store.list_tree(commit):
            if repo_path.rsplit("/", 1)[-1] != RESULT_MANIFEST_NAME:
                continue
            try:
                value = json.loads(store.read_bytes(commit, repo_path))
            except (ValueError, TypeError, UnicodeDecodeError):
                continue
            authority = value.get("authority_tuple") if isinstance(value, Mapping) else None
            identity = authority.get("generation_identity") if isinstance(authority, Mapping) else None
            if isinstance(identity, str) and identity:
                found.add(identity)
    return frozenset(found)

def derive_generation_ordinal(store, evaluation_commit):
    resolved = store.rev_parse(evaluation_commit)
    return 1 + len(_recorded_generation_identities(store, resolved))

def derive_generation_identity(authority, ordinal):
    terms = [authority.base_controller_commit, authority.applicable_spec_blob,
             authority.applicable_plan_blob, ordinal]
    return hashlib.sha256(canonical_bytes(terms)).hexdigest()

def derive_authority(store, evaluation_commit):
    resolved = store.rev_parse(evaluation_commit)
    ordinal = derive_generation_ordinal(store, resolved)
    draft = AuthorityTuple(
        base_controller_commit=resolved,
        applicable_spec_blob=_resolve(store, resolved, AUTHORITY_PATHS["evidence_dag_spec"]),
        applicable_plan_blob=_resolve(store, resolved, AUTHORITY_PATHS["rev9_plan"]),
        design_record_blob=_resolve(store, resolved, AUTHORITY_PATHS["design_record"]),
        decision_record_id=DESIGN_DECISION_RECORD_ID,
        generation_ordinal=ordinal,
        generation_identity="")
    return replace(draft, generation_identity=derive_generation_identity(draft, ordinal))

def evaluate_p1(store, evaluation_commit, s3_echo):
    expected = derive_authority(store, evaluation_commit).as_dict()
    return satisfied() if dict(s3_echo) == expected else failed(
        "AUTHORITY_ECHO_MISMATCH", "S3 authority echo differs from pre-N1 verifier authority")

def evaluate_p2(store, evaluation_commit, authority):
    expected = derive_authority(store, evaluation_commit)
    if authority.base_controller_commit != store.rev_parse(evaluation_commit):
        return failed("GENERATION_IDENTITY_COLLISION", "authority belongs to another evaluation point")
    if authority.generation_ordinal != expected.generation_ordinal:
        return failed("GENERATION_IDENTITY_COLLISION", "ordinal mismatch/reuse")
    if authority.generation_identity != expected.generation_identity:
        return failed("GENERATION_IDENTITY_COLLISION", "identity mismatch/reuse")
    return satisfied()
```

`EvidenceDagRun` freezes `evaluation_commit` once at construction from the resolved Gate-0 controller and calls `derive_authority(store, self.evaluation_commit)`; no later stage can substitute it.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_authority.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_authority.py tests/gate0/unit/test_evidence_dag_authority.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): derive authority from the pre-N1 evaluation point"
```

Stop/refusal: any implementation that derives the tuple from S7, S3, a producer path, or a caller-selected ancestry value is out of contract.

---

## Task 5: Pre-build snapshot `S1`…`S4` — P3a/P3b/P4/P24

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_snapshot.py`
- Test: `tests/gate0/unit/test_evidence_dag_snapshot.py`

**Governing design:** §12.2, P3a/P3b/P4/P24, plus the already-governing v3 execution-mode vocabulary and target-safety artifact validator. P24 checks envelope **acceptance**, not target-safety `VALIDATED` and not a resurrected target-safety predicate.

**Interfaces:**
- existing S1/S2/S3/S4 builders remain as before;
- `OUTPUT_ROOT_PROVENANCE_TOKEN = "S1.roots.output"` — one closed-vocabulary token naming the effective-root source in S1; it carries no variable digest;

- `evaluate_p3b(s1_bytes, s3_bytes) -> PredicateResult`;
- `evaluate_p24(store, s3_bytes, *, evaluation_commit) -> PredicateResult`.
P24 resolves `target_safety_validation_ref` from the evaluation commit, parses that tracked JSON, runs the existing `validate_target_safety_artifact`, requires its v3 `configuration_binding.execution_mode` to equal S3's mode, and requires the mode to be in the same `EXECUTION_MODES` vocabulary consumed by the existing v3 envelope validator. It never requires `derive_target_safety_state(...) == VALIDATED`.

- [ ] **Step 1 — RED (nine tests; count preserved)**

```python
def test_s1_is_canonical_and_closed_over_the_renderer_effective_fields(): ...
def test_s1_rejects_unresolved_or_tilde_bearing_values(): ...
def test_render_s2_is_deterministic_and_plist_canonical(): ...
def test_anchor_member_paths_are_exactly_the_four_inputs(): ...
def test_p3a_fails_when_render_input_is_not_the_frozen_s1(): ...

def test_p3b_requires_unique_effective_root_declared_root_and_provenance_token():
    s1 = build_s1(_discovery())
    root = effective_write_root(s1)
    good = build_s3(argv=("--output-root", root), declared_output_root=root,
                    provenance_token=OUTPUT_ROOT_PROVENANCE_TOKEN,
                    execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                    target_safety_validation_ref="docs/gate0/target-safety/valid.json",
                    authority_echo=AUTHORITY_ECHO)
    assert evaluate_p3b(s1, good) == ("SATISFIED", None, None)
    for mutate in (
        {"declared_output_root": "/tmp/other"},
        {"output_root_provenance": "OTHER_PROVENANCE_SOURCE"},
    ):
        payload = {**json.loads(good), **mutate}
        assert evaluate_p3b(s1, canonical_snapshot_bytes(payload))[2] == "OUTPUT_ROOT_AMBIGUOUS"

def test_p4_fails_when_scratch_bytes_differ_from_s2(): ...

def test_p24_requires_governing_envelope_acceptance_not_presence(repo_with_target_safety):
    store, evaluation, valid_ref, invalid_ref = repo_with_target_safety
    good = build_s3(argv=(), declared_output_root="/tmp/gate0/out",
                    provenance_token=OUTPUT_ROOT_PROVENANCE_TOKEN,
                    execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                    target_safety_validation_ref=valid_ref, authority_echo=AUTHORITY_ECHO)
    assert evaluate_p24(store, good, evaluation_commit=evaluation) == ("SATISFIED", None, None)
    rejected = {**json.loads(good), "target_safety_validation_ref": invalid_ref}
    assert evaluate_p24(store, canonical_snapshot_bytes(rejected),
                        evaluation_commit=evaluation)[2] == "ENVELOPE_REFERENCE_NOT_ACCEPTED"
    mismatched = {**json.loads(good), "execution_mode": "STAGE_A_AND_STAGE_B"}
    assert evaluate_p24(store, canonical_snapshot_bytes(mismatched),
                        evaluation_commit=evaluation)[2] == "ENVELOPE_REFERENCE_NOT_ACCEPTED"

def test_s3_records_authority_echo_and_s4_only_prebuild_signing_policy():
    s3 = json.loads(build_s3(argv=(), declared_output_root="/tmp/gate0/out",
                             provenance_token=OUTPUT_ROOT_PROVENANCE_TOKEN,
                             execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                             target_safety_validation_ref="docs/gate0/target-safety/valid.json",
                             authority_echo=AUTHORITY_ECHO))
    assert s3["authority_echo"] == AUTHORITY_ECHO
    s4 = json.loads(build_s4(
        bundle_identifier="org.example.app",
        signing_policy={"code_directory_identity_class":
                        "SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY"}))
    assert set(s4) == {"bundle_identifier", "signing_policy"}
```

The fixture `repo_with_target_safety` creates two **tracked** target-safety artifacts under the temporary evaluation commit: one structurally valid v3-bound artifact and one present-but-rejected artifact (bad digest/unknown field). It uses the existing target-safety artifact schema; no new target-safety state is invented.

- [ ] **Step 2 — minimal implementation corrections**

```python
OUTPUT_ROOT_PROVENANCE_TOKEN = "S1.roots.output"

def evaluate_p3b(s1_bytes, s3_bytes):
    s1 = parse_s1(s1_bytes)                  # closed S1 => exactly one roots.output
    effective = _resolved(s1[S1_WRITE_ROOT_KEY], S1_WRITE_ROOT_KEY)
    s3 = json.loads(s3_bytes)
    if s3.get("declared_output_root") != effective:
        return failed("OUTPUT_ROOT_AMBIGUOUS", "declared/effective root mismatch")
    if s3.get("output_root_provenance") != OUTPUT_ROOT_PROVENANCE_TOKEN:
        return failed("OUTPUT_ROOT_AMBIGUOUS", "root provenance token mismatch")
    return satisfied()

def evaluate_p24(store, s3_bytes, *, evaluation_commit):
    s3 = json.loads(s3_bytes)
    mode = s3.get("execution_mode")
    if mode not in EXECUTION_MODES:
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", "execution_mode rejected")
    ref = s3.get("target_safety_validation_ref")
    if not isinstance(ref, str) or not ref or store.blob_at(evaluation_commit, ref) is None:
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", "target-safety reference unresolved")
    try:
        artifact = json.loads(store.read_bytes(evaluation_commit, ref))
        accepted = validate_target_safety_artifact(artifact)
    except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", f"target-safety envelope rejected:{exc}")
    binding = accepted.get("configuration_binding", {})
    if binding.get("receipt_schema_version") != STAGE_B_SCHEMA_VERSION_V3:
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", "not a v3 envelope binding")
    if binding.get("execution_mode") != mode:
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", "execution-mode binding mismatch")
    return satisfied()
```

All unchanged S1/S2/P3a/P4/builders from the previous candidate remain in this task verbatim except that `build_s3` stores the exact closed-vocabulary `OUTPUT_ROOT_PROVENANCE_TOKEN` and `build_s4` uses the privacy-minimal CodeDirectory identity-class policy. The token names provenance source only; it does not duplicate or hash the root value.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_snapshot.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_snapshot.py tests/gate0/unit/test_evidence_dag_snapshot.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): enforce root provenance and envelope acceptance"
```

Stop/refusal: do not add `TARGET_SAFETY_NOT_VALIDATED`, require `VALIDATED`, or invent a new target-safety predicate.

---

## Task 6: Immutable pre-build anchor `S7` (P18a, P18b, P18c)

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_anchor.py`
- Test: `tests/gate0/unit/test_evidence_dag_anchor.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`;
  `macos_stage_b_evidence_snapshot.ANCHOR_MEMBER_PATHS`;
  `macos_stage_b_evidence_constants` (`NODE_RANKS`, `failed`, `satisfied`).
- Produces: `AnchorRecord` dataclass (`commit_sha`, `tree_sha`, `member_blob_ids: dict[str, str]`,
  `parent_sha`); `create_anchor(store, *, s0_commit, inputs: Mapping[str, bytes], message="anchor") -> AnchorRecord`;
  `read_anchor(store, anchor_sha) -> AnchorRecord`; `evaluate_p18a(store, anchor_sha, s0_commit) -> PredicateResult`;
  `evaluate_p18b(store, anchor_sha, worktree_bytes: Mapping[str, bytes]) -> PredicateResult`;
  `anchor_digests(store, anchor_sha) -> dict[str, str]`;
  `evaluate_p18c(s11_record: Mapping[str, Any], digests: Mapping[str, str]) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""S7 pre-build anchor: creation, exact added set, immutability, digest recording."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_anchor import (
    anchor_digests, create_anchor, evaluate_p18a, evaluate_p18b, evaluate_p18c, read_anchor,
)
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore


@pytest.fixture
def repo(tmp_path: Path) -> GitObjectStore:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    return GitObjectStore(path)


def _s0(store: GitObjectStore) -> str:
    blob = store.write_blob(b"historical head\n")
    return store.create_commit(store.create_tree({"README.md": blob}), (), "s0")


def _inputs() -> dict[str, bytes]:
    return {"S1": b'{"roots.output":"/tmp/out"}\n', "S2": b"<plist/>", "S3": b"{}\n",
            "S4": b'{"bundle_identifier":"org.example.app"}\n'}


def test_create_anchor_records_identity_and_exact_added_set(repo: GitObjectStore):
    s0 = _s0(repo)
    record = create_anchor(repo, s0_commit=s0, inputs=_inputs())
    assert record.parent_sha == s0
    assert repo.parent_of(record.commit_sha) == s0
    assert set(record.member_blob_ids) == {"S1", "S2", "S3", "S4"}
    assert repo.diff_name_status(s0, record.commit_sha) == {
        "inputs/S1.render-input.json": "A", "inputs/S2.entitlements.plist": "A",
        "inputs/S3.run-config.json": "A", "inputs/S4.source-identity.json": "A"}
    assert evaluate_p18a(repo, record.commit_sha, s0) == ("SATISFIED", None, None)


def test_anchor_refuses_when_added_set_is_not_exactly_the_four_inputs(repo: GitObjectStore):
    s0 = _s0(repo)
    record = create_anchor(repo, s0_commit=s0, inputs=_inputs())
    extra = repo.write_blob(b"extra")
    tree = repo.create_tree({**repo.list_tree(record.commit_sha), "inputs/S5.extra.json": extra})
    tampered = repo.create_commit(tree, (s0,), "tampered")
    status, _detail, code = evaluate_p18a(repo, tampered, s0)
    assert (status, code) == ("FAILED", "PREBUILD_ANCHOR_NOT_FROZEN")
    assert read_anchor(repo, record.commit_sha).member_blob_ids == record.member_blob_ids


def test_read_anchor_returns_the_member_blob_ids(repo: GitObjectStore):
    s0 = _s0(repo)
    record = create_anchor(repo, s0_commit=s0, inputs=_inputs())
    assert read_anchor(repo, record.commit_sha) == record
    assert repo.blob_at(record.commit_sha, "inputs/S2.entitlements.plist") == record.member_blob_ids["S2"]


def test_p18b_fails_when_an_anchored_path_changed_after_the_anchor(repo: GitObjectStore):
    s0 = _s0(repo)
    record = create_anchor(repo, s0_commit=s0, inputs=_inputs())
    frozen = {path: repo.read_bytes(record.commit_sha, path) for path in repo.list_tree(record.commit_sha)}
    assert evaluate_p18b(repo, record.commit_sha, frozen) == ("SATISFIED", None, None)
    mutated = dict(frozen)
    mutated["inputs/S1.render-input.json"] = b'{"roots.output":"/tmp/other"}\n'
    status, _detail, code = evaluate_p18b(repo, record.commit_sha, mutated)
    assert (status, code) == ("FAILED", "FROZEN_EVIDENCE_MUTATED_BY_BUILD")


def test_p18c_requires_every_anchored_digest_to_be_recorded(repo: GitObjectStore):
    s0 = _s0(repo)
    record = create_anchor(repo, s0_commit=s0, inputs=_inputs())
    digests = anchor_digests(repo, record.commit_sha)
    assert set(digests) == set(record.member_blob_ids)
    assert evaluate_p18c({"anchored_digests": digests}, digests) == ("SATISFIED", None, None)
    partial = dict(digests)
    partial.pop("S4")
    status, _detail, code = evaluate_p18c({"anchored_digests": partial}, digests)
    assert (status, code) == ("FAILED", "ANCHOR_DIGEST_NOT_RECORDED")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_anchor.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""S7 -- commit A, the immutable pre-build anchor.

One commit whose parent is S0's commit, adding exactly the four anchored paths.  The anchored set
is a verifier constant, not "whatever the commit happened to add" (§9.1, I-3).  This module never
writes into the working tree: it creates objects only.
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from gate0.feasibility.macos_stage_b_evidence_constants import PredicateResult, failed, satisfied
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_snapshot import ANCHOR_MEMBER_PATHS

ANCHOR_SET = ("S1", "S2", "S3", "S4")


@dataclass(frozen=True)
class AnchorRecord:
    commit_sha: str
    tree_sha: str
    member_blob_ids: dict[str, str]
    parent_sha: str


def create_anchor(store: GitObjectStore, *, s0_commit: str, inputs: Mapping[str, bytes],
                  message: str = "gate0(evidence-dag): prebuild anchor S7") -> AnchorRecord:
    if set(inputs) != set(ANCHOR_SET):
        raise ValueError(f"ANCHOR_INPUT_SET_MISMATCH:{sorted(inputs)}")
    blob_ids = {name: store.write_blob(inputs[name]) for name in ANCHOR_SET}
    entries = dict(store.list_tree(s0_commit))
    entries.update({ANCHOR_MEMBER_PATHS[name]: blob_ids[name] for name in ANCHOR_SET})
    tree_sha = store.create_tree(entries)
    commit_sha = store.create_commit(tree_sha, (store.rev_parse(s0_commit),), message)
    return AnchorRecord(commit_sha=commit_sha, tree_sha=store.tree_of(commit_sha),
                        member_blob_ids=blob_ids, parent_sha=store.rev_parse(s0_commit))


def read_anchor(store: GitObjectStore, anchor_sha: str) -> AnchorRecord:
    tree = store.list_tree(anchor_sha)
    member_blob_ids: dict[str, str] = {}
    for name in ANCHOR_SET:
        path = ANCHOR_MEMBER_PATHS[name]
        if path not in tree:
            raise ValueError(f"ANCHOR_MEMBER_MISSING:{path}")
        member_blob_ids[name] = tree[path]
    parent = store.parent_of(anchor_sha)
    if parent is None:
        raise ValueError("ANCHOR_HAS_NO_PARENT")
    return AnchorRecord(commit_sha=anchor_sha, tree_sha=store.tree_of(anchor_sha),
                        member_blob_ids=member_blob_ids, parent_sha=parent)


def evaluate_p18a(store: GitObjectStore, anchor_sha: str, s0_commit: str) -> PredicateResult:
    try:
        record = read_anchor(store, anchor_sha)
    except ValueError as exc:
        return failed("PREBUILD_ANCHOR_NOT_FROZEN", str(exc))
    if record.parent_sha != store.rev_parse(s0_commit):
        return failed("PREBUILD_ANCHOR_NOT_FROZEN", "anchor parent is not S0")
    added = store.diff_name_status(record.parent_sha, anchor_sha)
    expected = {ANCHOR_MEMBER_PATHS[name]: "A" for name in ANCHOR_SET}
    if added != expected:
        return failed("PREBUILD_ANCHOR_NOT_FROZEN", f"added set is not exactly the anchor set: {added}")
    return satisfied()


def evaluate_p18b(store: GitObjectStore, anchor_sha: str,
                  worktree_bytes: Mapping[str, bytes]) -> PredicateResult:
    record = read_anchor(store, anchor_sha)
    for name, path in ANCHOR_MEMBER_PATHS.items():
        current = worktree_bytes.get(path)
        if current is None:
            return failed("FROZEN_EVIDENCE_MUTATED_BY_BUILD", f"anchored path missing:{path}")
        anchored = store.read_bytes(anchor_sha, path)
        if store.content_sha256(current) != store.content_sha256(anchored):
            return failed("FROZEN_EVIDENCE_MUTATED_BY_BUILD", path)
    return satisfied()


def anchor_digests(store: GitObjectStore, anchor_sha: str) -> dict[str, str]:
    return {name: hashlib.sha256(
        store.read_bytes(anchor_sha, ANCHOR_MEMBER_PATHS[name])).hexdigest()
        for name in ANCHOR_SET}


def evaluate_p18c(s11_record: Mapping[str, Any],
                  digests: Mapping[str, str]) -> PredicateResult:
    recorded = s11_record.get("anchored_digests") or {}
    for name, digest in digests.items():
        if recorded.get(name) != digest:
            return failed("ANCHOR_DIGEST_NOT_RECORDED", name)
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_anchor.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_anchor.py \
        tests/gate0/unit/test_evidence_dag_anchor.py
git commit -m "feat(evidence-dag): add S7 prebuild anchor with P18a/P18b/P18c"
```

---

## Task 7: Seal projection, typed privacy scan, `P12`/`P13`/`P11`

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. No target-Mac runtime evidence is produced.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Test: `tests/gate0/unit/test_evidence_dag_projection.py`

**Governing design:** §8.2–§8.7, §12.4, P11/P12/P13. Requirements and CMS bytes remain elided; slots −4/−6 remain all-zero structural state outside P20. Privacy classes are semantic. Opaque binary evidence is never decoded as privacy text.

**Interfaces:**
- `ProjectionMember(member_name, slot, kind, blob_bytes, digest, bundle_path)`
- `SealProjection(members, code_region, superblob_index, code_directory, elided_digests, unbound_state)`
- `SCAN_SURFACE_KINDS = frozenset({"JSON","PLIST","PLIST_BLOB","NAME_SET","OPAQUE_BINARY"})`\n- `ScanSurface(name, kind, payload)`, with `kind in SCAN_SURFACE_KINDS`; producers may emit only this exact closed set
- `build_projection(image, *, code_region, bundle_members) -> SealProjection`
- `build_identity_manifest(projection, *, authority_tuple, bundle_identifier, parent_commit) -> dict`
- `projection_scan_surfaces(projection, identity_json) -> tuple[ScanSurface,...]`
- `evaluate_p12(projection, image) -> PredicateResult`
- `evaluate_p13(projection, identity_json) -> PredicateResult`
- `evaluate_p11(s4_bytes, identity_json) -> PredicateResult`

`identity.json.code_directory_identity_class` is the verifier-derived, privacy-minimal signing-policy class used by P11. No certificate common name, email, personal name, designated requirement expression, or standalone team-id field is introduced.

- [ ] **Step 1 — RED (11 tests, replacing the prior 11 one-for-one)**

```python
def test_projection_retains_and_elides_exactly_the_designed_members(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    kinds = {m.slot: m.kind for m in projection.members if m.slot is not None}
    assert kinds[-1] == kinds[-3] == kinds[-5] == kinds[-7] == "RETAINED_OBJECT"
    assert -2 not in kinds
    assert projection.elided_digests["requirements_blob_sha256"] == image.special_slot_digests[-2]
    assert set(projection.elided_digests) == {
        "requirements_blob_sha256", "cms_signature_blob_sha256"}
    assert projection.unbound_state == {-4: "ALL_ZERO", -6: "ALL_ZERO"}

def test_p12_holds_for_supported_schema(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    assert evaluate_p12(projection, image) == ("SATISFIED", None, None)

def test_p12_fails_closed_when_unbound_slot_is_nonzero(signed_image_builder):
    data, image = _image(signed_image_builder, unbound_nonzero=True)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    assert evaluate_p12(projection, image)[2] == "SEAL_PROJECTION_ELISION_INVALID"

def test_unbound_slots_have_state_but_no_preimage_member(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    for slot in (-4, -6):
        assert projection.unbound_state[slot] == "ALL_ZERO"
        assert all(m.slot != slot for m in projection.members)
    assert all(m.bundle_path is not None for m in projection.members if m.slot in (-1, -3))

def test_identity_manifest_is_closed_and_excludes_self_identity(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    manifest = build_identity_manifest(
        projection, authority_tuple=AUTHORITY,
        bundle_identifier=image.fields.identifier, parent_commit="f" * 40)
    assert set(manifest) == set(IDENTITY_MANIFEST_FIELDS)
    assert manifest["code_directory_identity_class"] == (
        "SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY")
    assert manifest["bundle_identifier"] == image.fields.identifier
    assert set(manifest["elided_blob_digests"]) == {
        "requirements_blob_sha256", "cms_signature_blob_sha256"}
    for key, record in manifest["elided_blob_digests"].items():
        assert record["digest"] == projection.elided_digests[key]
        assert record["measurement_class"] == "RETAINED_SEAL_TIME_MEASUREMENT_ONLY"
        assert record["digest_algorithm"] == "sha256"
        assert record["reason"] == "INTENTIONALLY_ELIDED_PRIVACY_REDUCTION"
        assert record["seal_parent"] == "f" * 40

def test_identity_manifest_rejects_unknown_and_selector_fields(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    for injected in ({"retention_mode": "RETAINED_OBJECT"}, {"extra": 1}):
        with pytest.raises(ProjectionError, match="IDENTITY_MANIFEST_FIELD_SET_VIOLATION"):
            build_identity_manifest(
                projection, authority_tuple=AUTHORITY,
                bundle_identifier=image.fields.identifier, parent_commit="f" * 40,
                extra_fields=injected)

def test_p13_detects_semantic_personal_fields_in_structured_text(signed_image_builder):
    data, image = _image(signed_image_builder)
    info = plistlib.dumps({"CFBundleIdentifier": image.fields.identifier,
                           "NSHumanReadableCopyright": "Ada Person"})
    projection = build_projection(
        image, code_region=data[:image.fields.code_limit],
        bundle_members={"Info.plist": info, "CodeResources": plistlib.dumps({})})
    assert evaluate_p13(projection, b'{"projection_paths":{}}\n')[2] == (
        "SEAL_PROJECTION_PRIVACY_VIOLATION")

def test_p13_scans_identity_json_and_elided_names(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    assert evaluate_p13(projection, b'{"personal_name":"Ada"}\n')[2] == (
        "SEAL_PROJECTION_PRIVACY_VIOLATION")
    tainted = replace(projection, elided_digests={
        **projection.elided_digests, "Ada Person certificate": "0" * 64})
    assert evaluate_p13(tainted, b'{"projection_paths":{}}\n')[2] == (
        "SEAL_PROJECTION_PRIVACY_VIOLATION")

def test_p13_never_text_decodes_opaque_binary_members(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    members = tuple(
        replace(m, blob_bytes=(m.blob_bytes or b"") + b"personal_name=Ada")
        if m.member_name in {"CodeDirectory.bin", "DER-Entitlements.blob"} else m
        for m in projection.members)
    opaque = replace(projection, members=members,
                     code_directory=projection.code_directory + b"personal_name=Ada")
    surfaces = projection_scan_surfaces(opaque, b'{"projection_paths":{}}\n')
    assert SCAN_SURFACE_KINDS == frozenset({
        "JSON", "PLIST", "PLIST_BLOB", "NAME_SET", "OPAQUE_BINARY"})
    assert {x.kind for x in surfaces} == {
        "JSON", "PLIST", "PLIST_BLOB", "NAME_SET", "OPAQUE_BINARY"}
    assert {x.name for x in surfaces if x.kind == "OPAQUE_BINARY"} >= {
        "CodeDirectory.bin", "DER-Entitlements.blob", "code-region.bin"}
    assert evaluate_p13(opaque, b'{"projection_paths":{}}\n') == ("SATISFIED", None, None)

def test_p11_checks_bundle_identifier_and_signing_policy_class(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    identity = manifest_bytes(build_identity_manifest(
        projection, authority_tuple=AUTHORITY,
        bundle_identifier=image.fields.identifier, parent_commit="f" * 40))
    good = canonical_text({
        "bundle_identifier": image.fields.identifier,
        "signing_policy": {"code_directory_identity_class":
                           "SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY"}}).encode()
    assert evaluate_p11(good, identity) == ("SATISFIED", None, None)
    drift = json.loads(good)
    drift["signing_policy"]["code_directory_identity_class"] = "OTHER_CLASS"
    assert evaluate_p11(canonical_text(drift).encode(), identity)[2] == "SIGNING_IDENTITY_DRIFT"

def test_p11_rejects_postbuild_value_in_s4(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    identity = manifest_bytes(build_identity_manifest(
        projection, authority_tuple=AUTHORITY,
        bundle_identifier=image.fields.identifier, parent_commit="f" * 40))
    s4 = canonical_text({
        "bundle_identifier": image.fields.identifier,
        "signing_policy": {"code_directory_identity_class":
                           "SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY"},
        "code_directory_sha256": "0" * 64}).encode()
    assert evaluate_p11(s4, identity)[2] == "SIGNING_IDENTITY_DRIFT"
```

Fixtures retain the previous structurally valid signed-image builder. `_bundle()` uses valid plist bytes for structured fields in privacy tests; binary DER/CodeDirectory fixtures remain binary.

- [ ] **Step 2 — minimal implementation**

The existing byte-exact `build_projection` and P12 special-slot logic remain. The top-level identity-manifest field set also remains unchanged, but `elided_blob_digests` is now the §9.5 measurement-record home rather than a bare digest map. Build it as:

```python
def _measurement_record(key, digest, parent_commit):
    return {
        "subject": key.removesuffix("_sha256"),
        "measurement_class": "RETAINED_SEAL_TIME_MEASUREMENT_ONLY",
        "digest_algorithm": "sha256",
        "digest": digest,
        "reason": "INTENTIONALLY_ELIDED_PRIVACY_REDUCTION",
        "seal_parent": parent_commit,
    }

# inside build_identity_manifest(...)
manifest["elided_blob_digests"] = {
    key: _measurement_record(key, digest, parent_commit)
    for key, digest in projection.elided_digests.items()}
```

This records the measured subject/class/algorithm/digest/reason/seal-subject identity demanded by §9.5 without adding a new top-level schema field. Replace the privacy/P11 surfaces below:

```python
SCAN_SURFACE_KINDS = frozenset({
    "JSON", "PLIST", "PLIST_BLOB", "NAME_SET", "OPAQUE_BINARY"})

@dataclass(frozen=True)
class ScanSurface:
    name: str
    kind: str
    payload: object

    def __post_init__(self):
        if self.kind not in SCAN_SURFACE_KINDS:
            raise ValueError("UNKNOWN_SCAN_SURFACE_KIND")

def projection_scan_surfaces(projection, identity_json):
    by_name = {m.member_name: m for m in projection.members}
    return (
        ScanSurface("Info.plist", "PLIST", by_name["Info.plist"].blob_bytes),
        ScanSurface("CodeResources", "PLIST", by_name["CodeResources"].blob_bytes),
        ScanSurface("Entitlements.blob", "PLIST_BLOB", by_name["Entitlements.blob"].blob_bytes),
        ScanSurface("identity.json", "JSON", identity_json),
        ScanSurface("elided_member_names", "NAME_SET", tuple(sorted(projection.elided_digests))),
        ScanSurface("CodeDirectory.bin", "OPAQUE_BINARY", projection.code_directory),
        ScanSurface("DER-Entitlements.blob", "OPAQUE_BINARY",
                    by_name["DER-Entitlements.blob"].blob_bytes),
        ScanSurface("code-region.bin", "OPAQUE_BINARY", projection.code_region),
        ScanSurface("superblob-index.bin", "OPAQUE_BINARY", projection.superblob_index),
    )

PERSONAL_FIELD_KEYS = frozenset({
    "personal_name", "certificate_common_name", "email", "email_address",
    "designated_requirement", "team_identifier"})
HUMAN_TEXT_FIELD_KEYS = frozenset({
    "NSHumanReadableCopyright", "author", "owner", "person", "name"})

def _semantic_privacy_violation(name, kind, payload):
    if kind == "OPAQUE_BINARY":
        return None
    if kind == "NAME_SET":
        values = [str(v) for v in payload]
        return "PERSONAL_NAME" if any(_looks_like_personal_value(v) for v in values) else None
    if kind == "PLIST_BLOB":
        if not isinstance(payload, (bytes, bytearray)) or len(payload) < 8:
            return "MALFORMED_STRUCTURED_TEXT"
        payload = bytes(payload)[8:]
        kind = "PLIST"
    if kind == "PLIST":
        try: value = plistlib.loads(payload)
        except Exception: return "MALFORMED_STRUCTURED_TEXT"
    elif kind == "JSON":
        try: value = json.loads(bytes(payload).decode("utf-8"))
        except Exception: return "MALFORMED_STRUCTURED_TEXT"
    else:
        value = bytes(payload).decode("utf-8")
    for field_path, scalar in walk_structured_scalars(value):
        key = field_path[-1].lower() if field_path else ""
        if key in PERSONAL_FIELD_KEYS or key in {x.lower() for x in HUMAN_TEXT_FIELD_KEYS}:
            if scalar not in (None, "", False):
                return "SEMANTIC_PERSONAL_FIELD"
        if isinstance(scalar, str) and (
                EMAIL_RE.search(scalar) or DESIGNATED_REQUIREMENT_RE.search(scalar)
                or CERTIFICATE_CN_RE.search(scalar)):
            return "SEMANTIC_PERSONAL_VALUE"
    return None

def evaluate_p13(projection, identity_json):
    for surface in projection_scan_surfaces(projection, identity_json):
        violation = _semantic_privacy_violation(surface.name, surface.kind, surface.payload)
        if violation:
            return failed("SEAL_PROJECTION_PRIVACY_VIOLATION",
                          f"{surface.name}:{violation}")
    return satisfied()

def evaluate_p11(s4_bytes, identity_json):
    try:
        s4 = json.loads(s4_bytes)
        identity = json.loads(identity_json)
    except Exception as exc:
        return failed("SIGNING_IDENTITY_DRIFT", f"malformed identity input:{exc}")
    if set(s4) != {"bundle_identifier", "signing_policy"}:
        return failed("SIGNING_IDENTITY_DRIFT", "S4 carries a post-build/unknown field")
    policy = s4.get("signing_policy")
    if not isinstance(policy, Mapping):
        return failed("SIGNING_IDENTITY_DRIFT", "signing policy absent")
    if s4.get("bundle_identifier") != identity.get("bundle_identifier"):
        return failed("SIGNING_IDENTITY_DRIFT", "bundle identifier drift")
    if policy.get("code_directory_identity_class") != identity.get(
            "code_directory_identity_class"):
        return failed("SIGNING_IDENTITY_DRIFT", "signing-policy identity-class drift")
    return satisfied()
```

`walk_structured_scalars` recursively yields JSON/plist key paths and scalar values. `_looks_like_personal_value` is a conservative deterministic detector for human-readable names on **permitted textual/name surfaces only**; it is an implementation aid and is never described as the semantic definition. Malformed structured textual surfaces fail P13 closed. No opaque surface is decoded.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_projection.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_projection.py tests/gate0/unit/test_evidence_dag_projection.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): type privacy surfaces and bind signing-policy drift"
```

Stop/refusal: never text-decode CodeDirectory/code-region/DER/arbitrary superblob bytes and never replace Revision-7 semantic privacy classes with a closed regex vocabulary.

---

## Task 8: Verifier-owned seal `S9` — exact P5a/P5b/P6

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE for Git/projection verification. Actual build/sign is not executed by this task.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_dag_seal.py`

**Governing design:** §8.1/§8.2/§8.6, P5a/P5b/P6. The verifier-owned N4a destination issuance and immediate build handoff are wired by Task 15; this task owns the destination primitive and B/S9 verification.

**Interfaces:**
- `VerifierDestination(path, generation_identity, token, _capability)`
- `issue_destination(build_root, generation_identity, *, token_factory) -> VerifierDestination`;
- `verify_issued_destination(destination) -> bool` — requires the module-private issuance capability **and** exact marker-token bytes; marker presence alone is never sufficient; private constructor token is written with O_EXCL into `.exclusive`
- `SealRecord(commit_sha, tree_sha, member_blob_ids, parent_sha)`
- `create_seal_commit(store, *, anchor_commit, projection, authority_tuple, bundle_identifier) -> tuple[SealRecord, dict[str,bytes]]`
- `seal_member_bytes(store, seal_commit) -> dict[str,bytes]`
- `evaluate_p5a(store, record, *, anchor_commit, sealed_bytes) -> PredicateResult`
- `evaluate_p5b(store, record, s10_record) -> PredicateResult`
- `evaluate_p6(subject_commit, seal_commit) -> PredicateResult`

The governed seal path set is a module constant derived from `PROJECTION_MEMBER_NAMES`: exactly the seven byte members plus `identity.json`, all under `seal/`. A caller-supplied subset never defines completeness.

- [ ] **Step 1 — RED (6 tests)**

```python
def test_verifier_destination_is_exclusive_and_token_bound(tmp_path):
    issued = issue_destination(
        tmp_path, "e" * 64, token_factory=lambda: "a" * 64)
    assert issued.path == tmp_path / ("sealed-" + "e" * 64)
    assert (issued.path / ".exclusive").read_text() == "a" * 64
    assert verify_issued_destination(issued) is True
    lookalike = tmp_path / "lookalike"; lookalike.mkdir()
    (lookalike / ".exclusive").write_text("a" * 64)
    forged = VerifierDestination(lookalike, "e" * 64, "a" * 64, object())
    assert verify_issued_destination(forged) is False
    with pytest.raises(DestinationExistsError):
        issue_destination(tmp_path, "e" * 64, token_factory=lambda: "b" * 64)

def test_p5a_proves_parent_exact_projection_paths_and_reread(anchored):
    repo, anchor, projection, image = anchored
    record, sealed = create_seal_commit(
        repo, anchor_commit=anchor, projection=projection,
        authority_tuple=AUTHORITY, bundle_identifier=image.fields.identifier)
    assert evaluate_p5a(repo, record, anchor_commit=anchor,
                        sealed_bytes=sealed) == ("SATISFIED", None, None)
    assert repo.parent_of(record.commit_sha) == anchor
    assert set(record.member_blob_ids) == GOVERNED_SEAL_PATHS

def test_p5a_rejects_wrong_parent_extra_path_and_incomplete_subset(anchored):
    repo, anchor, projection, image = anchored
    record, sealed = create_seal_commit(
        repo, anchor_commit=anchor, projection=projection,
        authority_tuple=AUTHORITY, bundle_identifier=image.fields.identifier)
    assert evaluate_p5a(repo, record, anchor_commit="0" * 40,
                        sealed_bytes=sealed)[2] == "BUILD_OUTPUT_SEAL_NOT_FROZEN"
    extra_blob = repo.write_blob(b"extra")
    extra_tree = repo.create_tree({**repo.list_tree(record.commit_sha),
                                   "seal/extra.bin": extra_blob})
    extra_commit = repo.create_commit(extra_tree, (anchor,), "extra")
    extra_record = replace(record, commit_sha=extra_commit,
                           tree_sha=repo.tree_of(extra_commit))
    assert evaluate_p5a(repo, extra_record, anchor_commit=anchor,
                        sealed_bytes=sealed)[2] == "BUILD_OUTPUT_SEAL_NOT_FROZEN"
    incomplete = dict(sealed); incomplete.pop(next(iter(incomplete)))
    assert evaluate_p5a(repo, record, anchor_commit=anchor,
                        sealed_bytes=incomplete)[2] == "BUILD_OUTPUT_SEAL_NOT_FROZEN"

def test_p5a_rejects_member_byte_divergence(anchored):
    repo, anchor, projection, image = anchored
    record, sealed = create_seal_commit(
        repo, anchor_commit=anchor, projection=projection,
        authority_tuple=AUTHORITY, bundle_identifier=image.fields.identifier)
    changed = dict(sealed)
    key = next(k for k in changed if k.endswith("CodeDirectory.bin"))
    changed[key] += b"x"
    assert evaluate_p5a(repo, record, anchor_commit=anchor,
                        sealed_bytes=changed)[2] == "BUILD_OUTPUT_SEAL_NOT_FROZEN"

def test_p5b_requires_finalized_s10_to_record_actual_b_identity(anchored):
    repo, anchor, projection, image = anchored
    record, sealed = create_seal_commit(
        repo, anchor_commit=anchor, projection=projection,
        authority_tuple=AUTHORITY, bundle_identifier=image.fields.identifier)
    s10 = {"seal_commit": record.commit_sha, "seal_tree": record.tree_sha,
           "member_blob_ids": dict(record.member_blob_ids)}
    assert evaluate_p5b(repo, record, s10) == ("SATISFIED", None, None)
    for broken in (
        {**s10, "seal_commit": "0" * 40},
        {**s10, "seal_tree": "0" * 40},
        {**s10, "member_blob_ids": {}},
    ):
        assert evaluate_p5b(repo, record, broken)[2] == "SEAL_IDENTITY_HOME_INCOMPLETE"

def test_p6_accepts_only_the_actual_seal_commit(anchored):
    repo, anchor, projection, image = anchored
    record, _sealed = create_seal_commit(
        repo, anchor_commit=anchor, projection=projection,
        authority_tuple=AUTHORITY, bundle_identifier=image.fields.identifier)
    assert evaluate_p6(record.commit_sha, record.commit_sha) == ("SATISFIED", None, None)
    assert evaluate_p6("/tmp/caller.app", record.commit_sha)[2] == (
        "SIGNED_BYTES_NOT_VERIFIER_DERIVED")
```

- [ ] **Step 2 — minimal implementation**

```python
SEAL_DIR = "seal"
GOVERNED_SEAL_PATHS = frozenset(
    f"{SEAL_DIR}/{name}" for name in PROJECTION_MEMBER_NAMES)

@dataclass(frozen=True)
class VerifierDestination:
    path: Path
    generation_identity: str
    token: str
    _capability: object

_ISSUED_DESTINATION_CAPABILITY = object()

def issue_destination(build_root, generation_identity, *, token_factory):
    root = Path(build_root).resolve()
    destination = root / f"sealed-{generation_identity}"
    try:
        destination.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise DestinationExistsError(str(destination)) from exc
    token = token_factory()
    if not isinstance(token, str) or len(token) < 32:
        raise ValueError("VERIFIER_DESTINATION_TOKEN_INVALID")
    fd = os.open(destination / ".exclusive", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(token)
    return VerifierDestination(
        destination, generation_identity, token, _ISSUED_DESTINATION_CAPABILITY)

def verify_issued_destination(destination):
    try:
        marker = (destination.path / ".exclusive").read_text(encoding="utf-8")
    except (AttributeError, OSError):
        return False
    return (isinstance(destination, VerifierDestination)
            and destination._capability is _ISSUED_DESTINATION_CAPABILITY
            and marker == destination.token)

def create_seal_commit(store, *, anchor_commit, projection, authority_tuple,
                       bundle_identifier, message="gate0: seal S9"):
    manifest = build_identity_manifest(
        projection, authority_tuple=authority_tuple,
        bundle_identifier=bundle_identifier,
        parent_commit=store.rev_parse(anchor_commit))
    payloads = {f"seal/{m.member_name}": m.blob_bytes
                for m in projection.members if m.blob_bytes is not None}
    payloads["seal/identity.json"] = manifest_bytes(manifest)
    if set(payloads) != GOVERNED_SEAL_PATHS:
        raise ValueError("SEAL_PROJECTION_PATH_SET_MISMATCH")
    blob_ids = {p: store.write_blob(data) for p, data in payloads.items()}
    tree_entries = {**store.list_tree(anchor_commit), **blob_ids}
    tree = store.create_tree(tree_entries)
    commit = store.create_commit(tree, (store.rev_parse(anchor_commit),), message)
    record = SealRecord(commit, store.tree_of(commit), blob_ids,
                        store.rev_parse(anchor_commit))
    return record, payloads

def evaluate_p5a(store, record, *, anchor_commit, sealed_bytes):
    anchor = store.rev_parse(anchor_commit)
    if record.parent_sha != anchor or store.parent_of(record.commit_sha) != anchor:
        return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", "parent(B) != S7")
    if set(record.member_blob_ids) != GOVERNED_SEAL_PATHS:
        return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", "record projection path set incomplete")
    if set(sealed_bytes) != GOVERNED_SEAL_PATHS:
        return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", "sealed-byte path set incomplete")
    a_tree = store.list_tree(anchor)
    b_tree = store.list_tree(record.commit_sha)
    if set(b_tree) != set(a_tree) | set(GOVERNED_SEAL_PATHS):
        return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", "B tree has extra/missing paths")
    for path, oid in a_tree.items():
        if b_tree.get(path) != oid:
            return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", f"anchor path changed:{path}")
    for path in GOVERNED_SEAL_PATHS:
        if b_tree.get(path) != record.member_blob_ids[path]:
            return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", f"member oid mismatch:{path}")
        if store.read_bytes(record.commit_sha, path) != sealed_bytes[path]:
            return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", f"member bytes mismatch:{path}")
    return satisfied()

def evaluate_p5b(store, record, s10_record):
    if s10_record.get("seal_commit") != record.commit_sha:
        return failed("SEAL_IDENTITY_HOME_INCOMPLETE", "S10 seal commit mismatch")
    if s10_record.get("seal_tree") != record.tree_sha:
        return failed("SEAL_IDENTITY_HOME_INCOMPLETE", "S10 seal tree mismatch")
    if s10_record.get("member_blob_ids") != dict(record.member_blob_ids):
        return failed("SEAL_IDENTITY_HOME_INCOMPLETE", "S10 member blob ids incomplete")
    commit_token = str(record.commit_sha).encode()
    tree_token = str(record.tree_sha).encode()
    for path in store.list_tree(record.commit_sha):
        payload = store.read_bytes(record.commit_sha, path)
        if commit_token in payload or tree_token in payload:
            return failed("SEAL_IDENTITY_HOME_INCOMPLETE", f"B self-identity in {path}")
    return satisfied()

def evaluate_p6(subject_commit, seal_commit):
    if subject_commit != seal_commit:
        return failed("SIGNED_BYTES_NOT_VERIFIER_DERIVED", "subject is not B")
    return satisfied()
```

The unreachable predecessor self-reference test is removed; the new P5b negatives directly falsify the S10 forward identity home. Exact no-self-reference remains checked on the actual B tree.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_seal.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_seal.py tests/gate0/unit/test_evidence_dag_seal.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): enforce exact S9 topology and S10 identity home"
```

Stop/refusal: P5a may never accept a caller-selected subset as the projection completeness domain; P5b may never infer forward identity from an in-memory record without S10.

---

## Task 9: Exact `S8` retention and immutable B1 — P7/P8/P9

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE for parser/hash logic. Actual N5 extraction is OWNER_GATED_RUNTIME and is wired structurally in Task 15; this task itself executes no `codesign`.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_s8.py`
- Test: `tests/gate0/unit/test_evidence_dag_s8.py`

**Interfaces:**
- `S8_PACKAGE_PATH`
- private `_extract_s8_bytes(capture) -> bytes`
- `capture_s8_bytes(capture) -> tuple[bytes|None, PredicateResult]` — pure parsing only, not a production subject-selection API
- `content_sha256(data) -> str` — generic helper incapable of returning a predicate result
- `evaluate_p7(s8_bytes) -> PredicateResult` — **no expected digest parameter**
- `evaluate_p8(store, *, package_commit, expected_extraction_bytes, embedded_payload) -> PredicateResult`
- `evaluate_p9(s11_record, *, measured_digest) -> PredicateResult`
- `baseline_application_record(s8_bytes) -> dict`

- [ ] **Step 1 — RED (7 tests)**

```python
def test_capture_is_exact_slice_plus_one_newline():
    capture = b"prefix\n" + PAYLOAD + b"suffix\n"
    s8, result = capture_s8_bytes(capture)
    assert result == ("SATISFIED", None, None)
    assert s8 == PAYLOAD

def test_extraction_failure_maps_to_governed_fail_closed_code():
    s8, result = capture_s8_bytes(b"no plist")
    assert s8 is None
    assert result[2] == "S8_NOT_RETAINED_EXACTLY"

def test_p7_is_bound_to_the_normative_b1_and_cannot_be_retargeted():
    import inspect
    assert set(inspect.signature(evaluate_p7).parameters) == {"s8_bytes"}
    measured = content_sha256(PAYLOAD)
    assert measured != B1_S8_EXTRACTION_SHA256
    assert evaluate_p7(PAYLOAD)[2] == "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE"
    assert B1_S8_EXTRACTION_SHA256 == (
        "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4")

def test_p8_requires_byte_exact_retention_and_separate_parsed_equality(repo):
    exact, result = capture_s8_bytes(PAYLOAD)
    assert result[0] == "SATISFIED"
    package = _package_with_s8(repo, exact)
    assert evaluate_p8(repo, package_commit=package,
                       expected_extraction_bytes=exact,
                       embedded_payload=PAYLOAD) == ("SATISFIED", None, None)
    other = PAYLOAD.replace(b"<true/>", b"<false/>")
    assert evaluate_p8(repo, package_commit=package,
                       expected_extraction_bytes=exact,
                       embedded_payload=other)[2] == "S8_NOT_RETAINED_EXACTLY"

def test_p8_fails_when_retained_bytes_differ_from_n5_capture(repo):
    exact, _ = capture_s8_bytes(PAYLOAD)
    package = _package_with_s8(repo, b"different")
    assert evaluate_p8(repo, package_commit=package,
                       expected_extraction_bytes=exact,
                       embedded_payload=PAYLOAD)[2] == "S8_NOT_RETAINED_EXACTLY"

def test_p9_and_s11_application_record_are_the_same_schema():
    record = baseline_application_record(PAYLOAD)
    s11 = {"baseline_entitlement_identity": record}
    assert record == {
        "constant": B1_S8_EXTRACTION_SHA256,
        "measured_sha256": content_sha256(PAYLOAD),
        "applied": evaluate_p7(PAYLOAD)[0] == "SATISFIED",
        "result": evaluate_p7(PAYLOAD)[0]}
    assert evaluate_p9(s11, measured_digest=content_sha256(PAYLOAD))[0] == (
        "SATISFIED" if record["applied"] else "FAILED")

def test_non_load_bearing_payload_helper_is_identity_only():
    assert payload_to_s8_reference(PAYLOAD) == PAYLOAD
    assert content_sha256(payload_to_s8_reference(PAYLOAD)) == content_sha256(PAYLOAD)
```

The synthetic payload is intentionally **not** made to pass B1. Portable tests prove immutability of the B1 target by observing the expected failure. A real `SATISFIED` P7 result can only arise from exact N5 bytes whose digest equals the certified constant.

- [ ] **Step 2 — minimal implementation**

```python
CONSTANT = B1_S8_EXTRACTION_SHA256
S8_PACKAGE_PATH = "s8/codesign-entitlements.txt"

def content_sha256(data):
    return hashlib.sha256(data).hexdigest()

def evaluate_p7(s8_bytes):
    measured = content_sha256(s8_bytes)
    if measured != CONSTANT:
        return failed("BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE", measured)
    return satisfied()

def baseline_application_record(s8_bytes):
    result = evaluate_p7(s8_bytes)
    return {"constant": CONSTANT,
            "measured_sha256": content_sha256(s8_bytes),
            "applied": result[0] == "SATISFIED",
            "result": result[0]}

def evaluate_p9(s11_record, *, measured_digest):
    applied = s11_record.get("baseline_entitlement_identity")
    if not isinstance(applied, Mapping):
        return failed("BASELINE_ANCHOR_NOT_APPLIED", "B1 application record missing")
    expected = {"constant": CONSTANT, "measured_sha256": measured_digest,
                "applied": True, "result": "SATISFIED"}
    if dict(applied) != expected:
        return failed("BASELINE_ANCHOR_NOT_APPLIED", "B1 record not the applied normative result")
    return satisfied()
```

The previous candidate's exact XML-slice parser, parsed-entitlement equality, P8 exact-byte comparison, and identity-only optional helper remain unchanged. No predicate accepts a caller-provided expected B1 digest.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_s8.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_s8.py tests/gate0/unit/test_evidence_dag_s8.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): bind B1 immutably and record its application"
```

Stop/refusal: production P7 must never accept an expected digest, disable flag, generation-local replacement, or environment override.

---

## Task 10: Exact §9.4 reference arms and `P19`

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_references.py`
- Test: `tests/gate0/unit/test_evidence_dag_references.py`

**Governing design:** Revision-7 §9.4/P19. The four reference classes are modeled as a tagged union; no generic substitute `value` field exists. Arm (c) uses Task-2 `evidence_package_ref(generation_identity)` as the deterministic durable ref and verifies that it points exactly to S13 before reachability is considered.

**Interfaces:**
- `PathReference(class_tag, commit_id, repository_path, blob_id)`
- `FileBlobReference(class_tag, repository_path, blob_id)`
- `CommitObjectReference(class_tag, object_id, object_kind)`, `object_kind in {"commit","tree"}`
- `AuthorityDesignRecordReference(class_tag, authority_ref, repository_path, blob_id, commit_id, strict_ancestry, decision_record_id)`
- `resolve_reference(store, ref, *, package_commit, anchor_commit, durable_ref)`
- `evaluate_p19(store, references, *, package_commit, anchor_commit, generation_identity)` — derives `durable_ref = evidence_package_ref(generation_identity)` and requires that ref to resolve exactly to S13.

`AUTHORITY_DESIGN_RECORD_REF` is the normative constant naming `docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md`.

- [ ] **Step 1 — RED (5 tests)**

```python
def test_path_reference_requires_path_and_expected_blob(repo):
    anchor, package, _anchor_blob, package_blob = _commits(repo)
    good = PathReference("PATH_REFERENCE", package, "S8.bin", package_blob)
    durable = evidence_package_ref("e" * 64); repo.create_ref(durable, package)
    assert resolve_reference(repo, good, package_commit=package, anchor_commit=anchor,
                             durable_ref=durable)[0] == "a_package_path"
    wrong = replace(good, blob_id="0" * 40)
    assert evaluate_p19(repo, [wrong], package_commit=package, anchor_commit=anchor,
                        generation_identity="e" * 64)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"

def test_file_blob_reference_hashes_the_anchor_artifact(repo):
    anchor, package, anchor_blob, _package_blob = _commits(repo)
    ref = FileBlobReference("FILE_BLOB_REFERENCE", "S1.bin", anchor_blob)
    durable = evidence_package_ref("e" * 64); repo.create_ref(durable, package)
    assert resolve_reference(repo, ref, package_commit=package, anchor_commit=anchor,
                             durable_ref=durable) == (
        "b_tracked_path_at_anchor", anchor_blob)
    assert evaluate_p19(repo, [replace(ref, blob_id="0" * 40)],
                        package_commit=package, anchor_commit=anchor,
                        generation_identity="e" * 64)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"

def test_commit_and_tree_references_require_object_and_durable_reachability(repo):
    anchor, package, _a, _p = _commits(repo)
    refs = [
        CommitObjectReference("COMMIT_OBJECT_REFERENCE", anchor, "commit"),
        CommitObjectReference("COMMIT_OBJECT_REFERENCE", repo.tree_of(anchor), "tree")]
    durable = evidence_package_ref("e" * 64); repo.create_ref(durable, package)
    assert evaluate_p19(repo, refs, package_commit=package, anchor_commit=anchor,
                        generation_identity="e" * 64) == ("SATISFIED", None, None)
    orphan = repo.create_commit(repo.create_tree({}), (), "orphan")
    assert evaluate_p19(
        repo, [CommitObjectReference("COMMIT_OBJECT_REFERENCE", orphan, "commit")],
        package_commit=package, anchor_commit=anchor,
        generation_identity="e" * 64)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"

def test_authority_reference_is_exact_six_field_tuple(repo):
    anchor, package, _a, _p = _commits(repo)
    ruling_blob = repo.write_blob(b"ruling\n")
    authority_commit = repo.create_commit(
        repo.create_tree({**repo.list_tree(anchor),
                          AUTHORITY_DESIGN_RECORD_PATH: ruling_blob}),
        (anchor,), "authority")
    durable = repo.create_commit(repo.create_tree(repo.list_tree(package)),
                                 (authority_commit,), "durable")
    ref = AuthorityDesignRecordReference(
        "AUTHORITY_DESIGN_RECORD_REFERENCE", AUTHORITY_DESIGN_RECORD_REF,
        AUTHORITY_DESIGN_RECORD_PATH, ruling_blob, authority_commit, True,
        DESIGN_DECISION_RECORD_ID)
    durable_ref = evidence_package_ref("e" * 64); repo.create_ref(durable_ref, durable)
    assert resolve_reference(repo, ref, package_commit=package, anchor_commit=anchor,
                             durable_ref=durable_ref)[0] == "d_authority_design_record"
    assert evaluate_p19(repo, [replace(ref, authority_ref="OTHER")],
                        package_commit=package, anchor_commit=anchor,
                        generation_identity="e" * 64)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"

def test_every_reference_resolves_exactly_one_arm_and_untagged_fails(repo):
    anchor, package, anchor_blob, package_blob = _commits(repo)
    refs = [
        PathReference("PATH_REFERENCE", package, "S8.bin", package_blob),
        FileBlobReference("FILE_BLOB_REFERENCE", "S1.bin", anchor_blob),
        CommitObjectReference("COMMIT_OBJECT_REFERENCE", package, "commit")]
    durable = evidence_package_ref("e" * 64); repo.create_ref(durable, package)
    arms = [resolve_reference(repo, r, package_commit=package, anchor_commit=anchor,
                              durable_ref=durable)[0] for r in refs]
    assert arms == ["a_package_path", "b_tracked_path_at_anchor", "c_object_database"]
    assert evaluate_p19(repo, [object()], package_commit=package, anchor_commit=anchor,
                        generation_identity="e" * 64)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"
```

- [ ] **Step 2 — minimal implementation**

```python
REFERENCE_PATH = "PATH_REFERENCE"
REFERENCE_BLOB = "FILE_BLOB_REFERENCE"
REFERENCE_COMMIT = "COMMIT_OBJECT_REFERENCE"
REFERENCE_AUTHORITY = "AUTHORITY_DESIGN_RECORD_REFERENCE"
AUTHORITY_DESIGN_RECORD_PATH = (
    "docs/gates/gate0/rulings/2026-09-20-recovery-evidence-dag-design-ruling.md")
AUTHORITY_DESIGN_RECORD_REF = "GATE0_RECOVERY_EVIDENCE_DAG_DESIGN_RECORD"
DESIGN_DECISION_RECORD_ID = (
    "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20")

@dataclass(frozen=True)
class PathReference:
    class_tag: str
    commit_id: str
    repository_path: str
    blob_id: str

@dataclass(frozen=True)
class FileBlobReference:
    class_tag: str
    repository_path: str
    blob_id: str

@dataclass(frozen=True)
class CommitObjectReference:
    class_tag: str
    object_id: str
    object_kind: str

@dataclass(frozen=True)
class AuthorityDesignRecordReference:
    class_tag: str
    authority_ref: str
    repository_path: str
    blob_id: str
    commit_id: str
    strict_ancestry: bool
    decision_record_id: str

def _reachable(store, object_id, object_kind, durable_ref):
    return store.object_reachable_from_ref(object_id, object_kind, durable_ref)

def resolve_reference(store, ref, *, package_commit, anchor_commit, durable_ref):
    if isinstance(ref, PathReference) and ref.class_tag == REFERENCE_PATH:
        if ref.commit_id != package_commit:
            raise ValueError("ARM_A_WRONG_COMMIT")
        actual = store.blob_at(ref.commit_id, ref.repository_path)
        if actual is None or actual != ref.blob_id:
            raise ValueError("ARM_A_PATH_OR_BLOB_MISMATCH")
        return "a_package_path", actual
    if isinstance(ref, FileBlobReference) and ref.class_tag == REFERENCE_BLOB:
        actual = store.blob_at(anchor_commit, ref.repository_path)
        if actual is None:
            raise ValueError("ARM_B_PATH_MISSING")
        computed = store.hash_blob(store.read_bytes(anchor_commit, ref.repository_path))
        if actual != ref.blob_id or computed != ref.blob_id:
            raise ValueError("ARM_B_BLOB_MISMATCH")
        return "b_tracked_path_at_anchor", actual
    if isinstance(ref, CommitObjectReference) and ref.class_tag == REFERENCE_COMMIT:
        if not _reachable(store, ref.object_id, ref.object_kind, durable_ref):
            raise ValueError("ARM_C_OBJECT_NOT_DURABLY_REACHABLE")
        return "c_object_database", ref.object_id
    if isinstance(ref, AuthorityDesignRecordReference) and ref.class_tag == REFERENCE_AUTHORITY:
        if (ref.authority_ref != AUTHORITY_DESIGN_RECORD_REF
                or ref.repository_path != AUTHORITY_DESIGN_RECORD_PATH
                or ref.decision_record_id != DESIGN_DECISION_RECORD_ID
                or ref.strict_ancestry is not True):
            raise ValueError("ARM_D_TUPLE_MISMATCH")
        head = store.resolve_ref(durable_ref)
        ancestors = set(store.ancestor_commits(head))
        if ref.commit_id == head or ref.commit_id not in ancestors:
            raise ValueError("ARM_D_ANCESTRY_MISMATCH")
        if store.blob_at(ref.commit_id, ref.repository_path) != ref.blob_id:
            raise ValueError("ARM_D_PATH_BLOB_MISMATCH")
        return "d_authority_design_record", ref.decision_record_id
    raise ValueError("REFERENCE_CLASS_OR_SHAPE_INVALID")

def evaluate_p19(store, references, *, package_commit, anchor_commit, generation_identity):
    durable_ref = evidence_package_ref(generation_identity)
    try:
        if store.resolve_ref(durable_ref) != store.rev_parse(package_commit):
            return failed("EVIDENCE_REFERENCE_UNRESOLVED", "package durable ref mismatch")
    except GitError as exc:
        return failed("EVIDENCE_REFERENCE_UNRESOLVED", f"package durable ref absent:{exc}")
    for ref in references:
        try:
            resolve_reference(store, ref, package_commit=package_commit,
                              anchor_commit=anchor_commit,
                              durable_ref=durable_ref)
        except (ValueError, GitError) as exc:
            return failed("EVIDENCE_REFERENCE_UNRESOLVED", str(exc))
    return satisfied()
```

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_references.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_references.py tests/gate0/unit/test_evidence_dag_references.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): implement exact four-arm P19 resolution"
```

Stop/refusal: no fifth reference class, no generic mandatory `value` field, and no commit/tree identity resolved as a file.

---

## Task 11: Total P20 retention closure and semantic V-18

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_retention.py`
- Test: `tests/gate0/unit/test_evidence_dag_retention.py`

**Governing design:** §9.5 P20 and §15 V-18. Production P20 derives the **complete recorded-evidence-value set** from this generation's S8/S9/S11/S12/S10. No caller supplies values, retention modes, elision bindings, exemptions, or a durable commit/ref. The package durable ref is derived from S10's verifier-bound authority tuple and must point exactly to S13. Slots −4/−6 remain structural state outside P20. The design-record reference/digest exemption is the one explicit §9.5 exemption, not a third mode.

**Interfaces:**
- `RecordedValue(artifact, artifact_path, field_path, key, value, kind)`
- `DeclaredFieldSemantic(artifact, name, field_type, source, purpose, consumer)`
- `collect_recorded_values(store, *, package_commit, seal_commit) -> tuple[RecordedValue,...]`
- private `_assign_retention_mode(store, recorded, *, package_commit, seal_commit, durable_ref)`
- `evaluate_p20(store, *, package_commit, seal_commit) -> PredicateResult`
- `evaluate_v18(field_inventory, *, graph_semantics=()) -> PredicateResult`

### Total-value enumeration

The collector parses:
- exact S8 bytes from `S13:s8/codesign-entitlements.txt`;
- `S9:seal/identity.json`;
- S11, S12 and S10 from their exact package paths.

It recursively enumerates **every scalar leaf** of S9/S11/S12/S10. Each leaf is classified by a finite semantic field registry into:
- `content_sha256`;
- `blob_oid`;
- `commit_oid`;
- `tree_oid`;
- `retained_structured_value`.

Git-OID classification is semantic and schema-driven, never inferred from field spelling, string length, or
hex shape. The current closed schemas contain this exact Git-OID inventory:

| Artifact/path pattern | Semantic kind | P20 treatment |
|---|---|---|
| `S9.parent_commit` | `commit_oid` | Mode A |
| `S9.authority_tuple.base_controller_commit` | `commit_oid` | Mode A |
| `S9.authority_tuple.applicable_spec_blob` | `blob_oid` | Mode A |
| `S9.authority_tuple.applicable_plan_blob` | `blob_oid` | Mode A |
| `S9.authority_tuple.design_record_blob` | `blob_oid` | Mode A |
| `S9.elided_blob_digests.*.seal_parent` | `commit_oid` | Mode A |
| `S10.s0_commit` | `commit_oid` | Mode A |
| `S10.anchor_commit` | `commit_oid` | Mode A |
| `S10.seal_commit` | `commit_oid` | Mode A |
| `S10.seal_tree` | `tree_oid` | Mode A |
| `S10.member_blob_ids.*` | `blob_oid` | Mode A |
| `S10.authority_tuple.base_controller_commit` | `commit_oid` | Mode A |
| `S10.authority_tuple.applicable_spec_blob` | `blob_oid` | Mode A |
| `S10.authority_tuple.applicable_plan_blob` | `blob_oid` | Mode A |
| `S10.authority_tuple.design_record_blob` | `blob_oid` | Mode A |
| `S10.design_record.digest` | `blob_oid` | explicit Revision-7 §9.5 design-record exemption |
| `S11.measurement_subject_commit` | `commit_oid` | Mode A |
| `S11.authority_tuple.base_controller_commit` | `commit_oid` | Mode A |
| `S11.authority_tuple.applicable_spec_blob` | `blob_oid` | Mode A |
| `S11.authority_tuple.applicable_plan_blob` | `blob_oid` | Mode A |
| `S11.authority_tuple.design_record_blob` | `blob_oid` | Mode A |
| `S11.design_record.digest` | `blob_oid` | explicit Revision-7 §9.5 design-record exemption |

S12's closed reproducibility-attestation schema contains content digests and booleans only; it contains no
Git object identity. `generation_identity`, B1/content SHA-256 values, anchored digests, special-slot
digests, and result-record digests are likewise **not** Git OIDs merely because they are hexadecimal.

The only excluded leaf paths are:
1. S9 `unbound_special_slot_state.-4` and `.-6`, because Revision-7 explicitly places them outside P20's evidence-value domain;
2. the §9.5 design-record reference/digest exemption in S10/S11.

Every **non-exempt Git-OID-bearing** schema path must have an explicit `commit_oid`, `tree_oid`, or
`blob_oid` registration and therefore reaches Mode A's object-type + durable-reachability check. Ordinary
non-OID structured leaves may fall through to `retained_structured_value`; a Git-OID-bearing schema path
may not. The closed-schema self-check below makes that distinction mechanical rather than inferring OID
semantics from a value's syntax.

- [ ] **Step 1 — RED (9 tests)**

```python
def test_collector_enumerates_every_registered_scalar_and_excludes_only_governed_exceptions(
        generation):
    repo, seal, package, _ref = generation
    # The schema inventory is independent of the P20 registration table and is
    # derived only from the closed field declarations used by artifact validation.
    assert closed_schema_git_oid_inventory() == CLOSED_SCHEMA_GIT_OID_FIELDS
    assert_git_oid_registry_complete()

    values = collect_recorded_values(repo, package_commit=package, seal_commit=seal)
    assert values
    assert not any(v.field_path[-1:] in {("-4",), ("-6",)}
                   and v.artifact == "S9" for v in values)
    assert {v.key for v in values} >= {
        "s8_sha256", "requirements_blob_sha256", "cms_signature_blob_sha256",
        "seal_commit", "seal_tree", "tier1_gate_state", "bundle_identifier"}

    concrete_nonexempt_oid_values = [
        v for v in values
        if semantic_git_oid_kind((v.artifact, *v.field_path)) is not None]
    # Current schemas expand 20 non-exempt semantic patterns to 28 concrete
    # scalar OID fields: two seal_parent records and eight member blob ids.
    assert len(concrete_nonexempt_oid_values) == 28
    for value in concrete_nonexempt_oid_values:
        path = (value.artifact, *value.field_path)
        assert value.kind == semantic_git_oid_kind(path)
        assert value.kind in GIT_OID_KINDS
        assert value.kind != "retained_structured_value"

    # Hex shape alone is never an OID classifier.
    key, kind = classify_recorded_scalar(
        "S9", ("bundle_identifier",), "a" * 40)
    assert key == "bundle_identifier"
    assert kind == "retained_structured_value"

    assert _all_nonexempt_scalar_paths(generation) == {
        (v.artifact, *v.field_path) for v in values}

def test_mode_a_resolves_retained_content_and_structured_values(generation):
    repo, seal, package, durable_ref = generation
    values = collect_recorded_values(repo, package_commit=package, seal_commit=seal)
    for key in ("s8_sha256", "bundle_identifier", "tier1_gate_state"):
        value = next(v for v in values if v.key == key)
        assert _assign_retention_mode(
            repo, value, package_commit=package,
            seal_commit=seal, durable_ref=durable_ref) == MODE_A

def test_mode_b_requires_closed_key_p12_binding_measurement_record_and_absent_preimage(
        generation):
    repo, seal, package, durable_ref = generation
    values = collect_recorded_values(repo, package_commit=package, seal_commit=seal)
    for key in MEASUREMENT_ONLY_DIGEST_KEYS:
        value = next(v for v in values if v.key == key)
        assert _assign_retention_mode(
            repo, value, package_commit=package,
            seal_commit=seal, durable_ref=durable_ref) == MODE_B

def test_mode_b_is_refused_when_measurement_preimage_is_retained(generation):
    repo, seal, package, durable_ref = generation
    measurement = next(v for v in collect_recorded_values(
        repo, package_commit=package, seal_commit=seal)
        if v.key == "requirements_blob_sha256")
    package2, durable_ref2 = _package_with_actual_digest_preimage(
        repo, seal, package, measurement.value)
    assert content_sha256(_fixture_preimage()) == measurement.value
    assert _assign_retention_mode(
        repo, measurement, package_commit=package2,
        seal_commit=seal, durable_ref=durable_ref2) is None

def test_commit_tree_and_blob_ids_require_type_and_package_ref_reachability(generation):
    repo, seal, package, durable_ref = generation
    values = collect_recorded_values(repo, package_commit=package, seal_commit=seal)

    # Preserve the original S10 B commit/tree checks.
    for key in ("seal_commit", "seal_tree"):
        value = next(v for v in values if v.key == key)
        assert _assign_retention_mode(
            repo, value, package_commit=package,
            seal_commit=seal, durable_ref=durable_ref) == MODE_A

    orphan_commit = repo.create_commit(repo.create_tree({}), (), "orphan")
    orphan_blob = repo.write_blob(b"orphan-unreachable-blob")

    # S9 parent_commit cannot bypass commit reachability.
    s9_parent = next(v for v in values
                     if v.artifact == "S9" and v.field_path == ("parent_commit",))
    assert s9_parent.kind == "commit_oid"
    assert _assign_retention_mode(
        repo, replace(s9_parent, value=orphan_commit),
        package_commit=package, seal_commit=seal,
        durable_ref=durable_ref) is None

    # S10 anchor/s0 identities are commit objects, not generic strings.
    for path in (("anchor_commit",), ("s0_commit",)):
        recorded = next(v for v in values
                        if v.artifact == "S10" and v.field_path == path)
        assert recorded.kind == "commit_oid"
        assert _assign_retention_mode(
            repo, replace(recorded, value=orphan_commit),
            package_commit=package, seal_commit=seal,
            durable_ref=durable_ref) is None

    # Nested authority tuple semantics are explicit: commit and blob examples both
    # remain subject to object type + durable reachability.
    authority_commit = next(v for v in values
        if v.artifact == "S11"
        and v.field_path == ("authority_tuple", "base_controller_commit"))
    authority_blob = next(v for v in values
        if v.artifact == "S11"
        and v.field_path == ("authority_tuple", "applicable_spec_blob"))
    assert authority_commit.kind == "commit_oid"
    assert authority_blob.kind == "blob_oid"
    assert _assign_retention_mode(
        repo, replace(authority_commit, value=orphan_commit),
        package_commit=package, seal_commit=seal,
        durable_ref=durable_ref) is None
    assert _assign_retention_mode(
        repo, replace(authority_blob, value=orphan_blob),
        package_commit=package, seal_commit=seal,
        durable_ref=durable_ref) is None

def test_public_p20_derives_domain_and_durable_ref_and_fails_on_incomplete_generation(
        generation):
    repo, seal, package, durable_ref = generation
    assert repo.resolve_ref(durable_ref) == package
    assert set(inspect.signature(evaluate_p20).parameters) == {
        "store", "package_commit", "seal_commit"}
    assert evaluate_p20(
        repo, package_commit=package,
        seal_commit=seal) == ("SATISFIED", None, None)
    broken = _remove_required_result_field(
        repo, package, PACKAGE_RESULT_PATHS["S10"], "s8_digest")
    assert evaluate_p20(
        repo, package_commit=broken,
        seal_commit=seal)[2] == "EVIDENCE_NOT_RETAINED"

def test_v18_class_a_rejects_security_branch_semantics():
    inventory = [DeclaredFieldSemantic(
        "S3", "scope", "str", "producer",
        "select security branch", "verifier")]
    assert evaluate_v18(inventory)[0] == "FAILED"
    assert evaluate_v18(
        [], graph_semantics=("supersession machinery",))[0] == "FAILED"

def test_v18_class_b_rejects_differently_named_semantic_retention_selector():
    safe = [DeclaredFieldSemantic(
        "S9", "code_limit", "int", "verifier",
        "record CodeDirectory code limit", "P12")]
    assert evaluate_v18(safe) == ("SATISFIED", None, None)
    disguised = [DeclaredFieldSemantic(
        "S11", "storage_hint", "str", "producer",
        "choose whether this digest uses measurement-only retention",
        "P20 retention assignment")]
    assert evaluate_v18(disguised)[2] == "EVIDENCE_NOT_RETAINED"

def test_v18_rejects_promoting_measurement_only_constant_into_artifact_field():
    inventory = [DeclaredFieldSemantic(
        "S11", "measurement_keys", "list", "producer",
        "carry MEASUREMENT_ONLY_DIGEST_KEYS into artifact",
        "P20")]
    assert evaluate_v18(inventory)[2] == "EVIDENCE_NOT_RETAINED"
```

The `generation` fixture creates `evidence_package_ref(authority.generation_identity)` pointing exactly to its S13 before invoking P20. The retained-preimage fixture uses an actual preimage and asserts its SHA-256 equals the recorded measurement before invoking the retention classifier; it never treats raw digest bytes as a preimage.

- [ ] **Step 2 — minimal implementation**

```python
@dataclass(frozen=True)
class RecordedValue:
    artifact: str
    artifact_path: str
    field_path: tuple[str, ...]
    key: str
    value: object
    kind: str

@dataclass(frozen=True)
class DeclaredFieldSemantic:
    artifact: str
    name: str
    field_type: str
    source: str
    purpose: str
    consumer: str

GIT_OID_KINDS = frozenset({"commit_oid", "tree_oid", "blob_oid"})

# This is the plan-local semantic Git-OID inventory exported by the same closed
# schema declarations consumed by load_and_validate_generation_artifacts().
# It is not derived from names or hex syntax.
CLOSED_SCHEMA_GIT_OID_FIELDS = {
    # S9 identity.json
    ("S9", "parent_commit"): "commit_oid",
    ("S9", "authority_tuple", "base_controller_commit"): "commit_oid",
    ("S9", "authority_tuple", "applicable_spec_blob"): "blob_oid",
    ("S9", "authority_tuple", "applicable_plan_blob"): "blob_oid",
    ("S9", "authority_tuple", "design_record_blob"): "blob_oid",
    ("S9", "elided_blob_digests", "*", "seal_parent"): "commit_oid",

    # S10 result manifest
    ("S10", "s0_commit"): "commit_oid",
    ("S10", "anchor_commit"): "commit_oid",
    ("S10", "seal_commit"): "commit_oid",
    ("S10", "seal_tree"): "tree_oid",
    ("S10", "member_blob_ids", "*"): "blob_oid",
    ("S10", "authority_tuple", "base_controller_commit"): "commit_oid",
    ("S10", "authority_tuple", "applicable_spec_blob"): "blob_oid",
    ("S10", "authority_tuple", "applicable_plan_blob"): "blob_oid",
    ("S10", "authority_tuple", "design_record_blob"): "blob_oid",
    ("S10", "design_record", "digest"): "blob_oid",

    # S11 verification record
    ("S11", "measurement_subject_commit"): "commit_oid",
    ("S11", "authority_tuple", "base_controller_commit"): "commit_oid",
    ("S11", "authority_tuple", "applicable_spec_blob"): "blob_oid",
    ("S11", "authority_tuple", "applicable_plan_blob"): "blob_oid",
    ("S11", "authority_tuple", "design_record_blob"): "blob_oid",
    ("S11", "design_record", "digest"): "blob_oid",
}
# S12 declares no Git-OID-bearing field.

P20_EXEMPT_GIT_OID_FIELDS = frozenset({
    ("S10", "design_record", "digest"),
    ("S11", "design_record", "digest"),
})
P20_EXEMPT_FIELD_PATHS = frozenset({
    *P20_EXEMPT_GIT_OID_FIELDS,
    ("S10", "design_record", "decision_record_id"),
    ("S11", "design_record", "decision_record_id"),
    ("S9", "unbound_special_slot_state", "-4"),
    ("S9", "unbound_special_slot_state", "-6"),
})

# Independent P20 semantic registration. This deliberately duplicates the
# non-exempt schema semantics rather than being generated from them, so the
# self-check can detect drift in either direction.
P20_GIT_OID_FIELD_REGISTRY = {
    ("S9", "parent_commit"): "commit_oid",
    ("S9", "authority_tuple", "base_controller_commit"): "commit_oid",
    ("S9", "authority_tuple", "applicable_spec_blob"): "blob_oid",
    ("S9", "authority_tuple", "applicable_plan_blob"): "blob_oid",
    ("S9", "authority_tuple", "design_record_blob"): "blob_oid",
    ("S9", "elided_blob_digests", "*", "seal_parent"): "commit_oid",

    ("S10", "s0_commit"): "commit_oid",
    ("S10", "anchor_commit"): "commit_oid",
    ("S10", "seal_commit"): "commit_oid",
    ("S10", "seal_tree"): "tree_oid",
    ("S10", "member_blob_ids", "*"): "blob_oid",
    ("S10", "authority_tuple", "base_controller_commit"): "commit_oid",
    ("S10", "authority_tuple", "applicable_spec_blob"): "blob_oid",
    ("S10", "authority_tuple", "applicable_plan_blob"): "blob_oid",
    ("S10", "authority_tuple", "design_record_blob"): "blob_oid",

    ("S11", "measurement_subject_commit"): "commit_oid",
    ("S11", "authority_tuple", "base_controller_commit"): "commit_oid",
    ("S11", "authority_tuple", "applicable_spec_blob"): "blob_oid",
    ("S11", "authority_tuple", "applicable_plan_blob"): "blob_oid",
    ("S11", "authority_tuple", "design_record_blob"): "blob_oid",
}

def _oid_key(path):
    return "member_blob_id" if path[:2] == ("S10", "member_blob_ids") else path[-1]

EXACT_TYPED_FIELDS = {
    ("S9", "elided_blob_digests", "requirements_blob_sha256", "digest"):
        ("requirements_blob_sha256", "content_sha256"),
    ("S9", "elided_blob_digests", "cms_signature_blob_sha256", "digest"):
        ("cms_signature_blob_sha256", "content_sha256"),
    ("S10", "s8_digest"): ("s8_sha256", "content_sha256"),
    ("S10", "s11_digest"): ("s11_digest", "content_sha256"),
    ("S10", "s12_digest"): ("s12_digest", "content_sha256"),
    ("S11", "baseline_entitlement_identity", "measured_sha256"):
        ("s8_sha256", "content_sha256"),
    **{
        path: (_oid_key(path), kind)
        for path, kind in P20_GIT_OID_FIELD_REGISTRY.items()
        if "*" not in path
    },
}
WILDCARD_TYPED_FIELDS = {
    ("S9", "bound_special_slot_digests", "*"):
        ("bound_special_slot_digest", "content_sha256"),
    ("S11", "anchored_digests", "*"):
        ("anchored_digest", "content_sha256"),
    **{
        path: (_oid_key(path), kind)
        for path, kind in P20_GIT_OID_FIELD_REGISTRY.items()
        if "*" in path
    },
}

def closed_schema_git_oid_inventory():
    # Read from the closed schema declarations, not from recorded scalar values.
    return dict(CLOSED_SCHEMA_GIT_OID_FIELDS)

def _registered_git_oid_fields():
    merged = {**EXACT_TYPED_FIELDS, **WILDCARD_TYPED_FIELDS}
    return {
        path: kind for path, (_key, kind) in merged.items()
        if kind in GIT_OID_KINDS
    }

def _schema_pattern_matches(pattern, concrete_path):
    return (len(pattern) == len(concrete_path)
            and all(want == "*" or want == got
                    for want, got in zip(pattern, concrete_path)))

def semantic_git_oid_kind(concrete_path):
    matches = [
        kind for pattern, kind in CLOSED_SCHEMA_GIT_OID_FIELDS.items()
        if _schema_pattern_matches(pattern, concrete_path)]
    if len(matches) > 1:
        raise ValueError("AMBIGUOUS_GIT_OID_SCHEMA_PATTERN")
    return matches[0] if matches else None

def assert_git_oid_registry_complete():
    schema_inventory = closed_schema_git_oid_inventory()
    expected = {
        path: kind for path, kind in schema_inventory.items()
        if path not in P20_EXEMPT_GIT_OID_FIELDS}
    registered = _registered_git_oid_fields()
    if P20_GIT_OID_FIELD_REGISTRY != expected:
        raise ValueError("P20_GIT_OID_REGISTRY_INCOMPLETE")
    if registered != expected:
        raise ValueError("P20_GIT_OID_TYPED_FIELD_DRIFT")
    if any(kind not in GIT_OID_KINDS for kind in registered.values()):
        raise ValueError("P20_GIT_OID_FELL_THROUGH")

def classify_recorded_scalar(artifact, field_path, scalar):
    # scalar is intentionally not inspected for shape; semantics come only from
    # the closed field registry.
    classification = classify_registered_field(
        artifact, field_path, EXACT_TYPED_FIELDS, WILDCARD_TYPED_FIELDS)
    return (field_path[-1], "retained_structured_value") if classification is None else classification

# Unknown fields outside the closed schemas fail artifact-schema validation.
# Within a valid closed schema, only ordinary non-OID/non-digest scalar leaves
# may fall through to retained_structured_value.

def collect_recorded_values(store, *, package_commit, seal_commit):
    artifacts = load_and_validate_generation_artifacts(
        store, package_commit=package_commit, seal_commit=seal_commit)
    assert_git_oid_registry_complete()
    leaves = list(walk_generation_scalar_leaves(artifacts))
    values = []
    seen_paths = set()
    for artifact, artifact_path, field_path, scalar in leaves:
        full = (artifact, *field_path)
        if full in P20_EXEMPT_FIELD_PATHS:
            continue
        key, kind = classify_recorded_scalar(artifact, field_path, scalar)
        values.append(RecordedValue(
            artifact, artifact_path, tuple(field_path), key, scalar, kind))
        seen_paths.add(full)

    # S8's exact retained bytes are represented by the verifier-computed content
    # identity recorded in S10; add a direct cross-check but not a second home.
    s8 = artifacts["S8"]
    s10_digest = artifacts["S10"]["s8_digest"]
    if content_sha256(s8) != s10_digest:
        raise ValueError("S8_DIGEST_RECORD_MISMATCH")

    expected = all_nonexempt_scalar_paths(artifacts, P20_EXEMPT_FIELD_PATHS)
    if seen_paths != expected or not values:
        raise ValueError("RECORDED_VALUE_DOMAIN_INCOMPLETE")
    return tuple(values)

def _retained_structured_home_matches(store, recorded, *, package_commit, seal_commit):
    commit = seal_commit if recorded.artifact == "S9" else package_commit
    raw = store.read_bytes(commit, recorded.artifact_path)
    parsed = parse_by_declared_artifact_type(recorded.artifact_path, raw)
    return read_field_path(parsed, recorded.field_path) == recorded.value

def retained_blob_reference(store, recorded, *, package_commit, seal_commit, durable_ref):
    oid = str(recorded.value)
    if not store.exists(oid) or store.object_type(oid) != "blob":
        return False
    try:
        head = store.resolve_ref(durable_ref)
    except GitError:
        return False
    return any(
        oid in {str(blob) for blob in store.tracked_blob_ids(commit).values()}
        for commit in store.ancestor_commits(head))

def _mode_a(store, recorded, *, package_commit, seal_commit, durable_ref):
    if recorded.kind == "retained_structured_value":
        return _retained_structured_home_matches(
            store, recorded, package_commit=package_commit, seal_commit=seal_commit)
    if recorded.kind == "content_sha256":
        return retained_preimage_reference(
            store, str(recorded.value), package_commit=package_commit,
            seal_commit=seal_commit, durable_ref=durable_ref)
    if recorded.kind == "blob_oid":
        return retained_blob_reference(
            store, recorded, package_commit=package_commit, seal_commit=seal_commit,
            durable_ref=durable_ref)
    if recorded.kind in {"commit_oid", "tree_oid"}:
        return store.object_reachable_from_ref(
            str(recorded.value),
            "commit" if recorded.kind == "commit_oid" else "tree",
            durable_ref)
    return False

def _mode_b(store, recorded, *, package_commit, seal_commit):
    if recorded.kind != "content_sha256" or recorded.key not in MEASUREMENT_ONLY_DIGEST_KEYS:
        return False
    identity = load_identity_json(store, seal_commit)
    measurement = identity["elided_blob_digests"].get(recorded.key)
    if not isinstance(measurement, Mapping):
        return False
    expected = {
        "subject": recorded.key.removesuffix("_sha256"),
        "measurement_class": "RETAINED_SEAL_TIME_MEASUREMENT_ONLY",
        "digest_algorithm": "sha256",
        "digest": recorded.value,
        "reason": "INTENTIONALLY_ELIDED_PRIVACY_REDUCTION",
        "seal_parent": identity["parent_commit"],
    }
    if dict(measurement) != expected:
        return False
    if not p12_lawful_elision_from_retained_seal(
            store, seal_commit, recorded.key, str(recorded.value)):
        return False
    if preimage_exists_in_s13_or_tracked_paths(
            store, str(recorded.value), package_commit=package_commit):
        return False
    return True

def _assign_retention_mode(store, recorded, *, package_commit, seal_commit, durable_ref):
    a = _mode_a(
        store, recorded, package_commit=package_commit,
        seal_commit=seal_commit, durable_ref=durable_ref)
    b = _mode_b(
        store, recorded, package_commit=package_commit,
        seal_commit=seal_commit)
    if a == b:
        return None
    return MODE_A if a else MODE_B

def _package_durable_ref(store, package_commit):
    s10 = json.loads(store.read_bytes(
        package_commit, PACKAGE_RESULT_PATHS["S10"]))
    generation_identity = s10["authority_tuple"]["generation_identity"]
    durable_ref = evidence_package_ref(generation_identity)
    if store.resolve_ref(durable_ref) != store.rev_parse(package_commit):
        raise ValueError("PACKAGE_DURABLE_REF_MISMATCH")
    return durable_ref

def evaluate_p20(store, *, package_commit, seal_commit):
    try:
        values = collect_recorded_values(
            store, package_commit=package_commit, seal_commit=seal_commit)
        durable_ref = _package_durable_ref(store, package_commit)
    except (ValueError, KeyError, GitError) as exc:
        return failed(
            "EVIDENCE_NOT_RETAINED",
            f"recorded-value closure failed:{exc}")
    for recorded in values:
        if _assign_retention_mode(
                store, recorded, package_commit=package_commit,
                seal_commit=seal_commit, durable_ref=durable_ref) is None:
            return failed(
                "EVIDENCE_NOT_RETAINED",
                f"{recorded.artifact}:{'.'.join(recorded.field_path)}")
    return satisfied()

SECURITY_BRANCH_PURPOSE_TERMS = (
    "select security branch", "supersession", "choose baseline policy")
RETENTION_SELECTOR_PURPOSE_TERMS = (
    "select mode a", "select mode b", "select retention",
    "override retention", "exempt retention", "retention mode",
    "retention class", "measurement-only retention",
    "retention assignment")

def evaluate_v18(field_inventory, *, graph_semantics=()):
    for field in field_inventory:
        semantic = " ".join((
            field.name, field.source, field.purpose, field.consumer)).lower()
        if (field.name.lower() in SECURITY_BRANCH_SELECTOR_NAMES
                or any(term in semantic for term in SECURITY_BRANCH_PURPOSE_TERMS)):
            return failed(
                "GATE_COVERAGE_INCOMPLETE",
                f"security selector:{field.artifact}.{field.name}")
        if (field.name.lower() in FORBIDDEN_FIELD_TOKENS
                or any(term in semantic for term in RETENTION_SELECTOR_PURPOSE_TERMS)
                or "measurement_only_digest_keys" in semantic):
            return failed(
                "EVIDENCE_NOT_RETAINED",
                f"retention selector:{field.artifact}.{field.name}")
    graph = " ".join(graph_semantics).lower()
    if any(term in graph for term in SECURITY_BRANCH_PURPOSE_TERMS):
        return failed(
            "GATE_COVERAGE_INCOMPLETE", "security-branch graph machinery")
    return satisfied()
```

`load_and_validate_generation_artifacts` requires exact S8/S9/S11/S12/S10 paths and closed schemas. Its
field declarations carry semantic kinds; `closed_schema_git_oid_inventory()` reads those declarations and
therefore changes whenever a declared Git-OID field is added/removed/retyped. It never infers semantics from
a field name or hex-looking value. `walk_generation_scalar_leaves` walks parsed structured artifacts only.
Unknown fields fail schema validation; they are not silently admitted as generic structured values.
`assert_git_oid_registry_complete()` then requires exact equality between that schema-derived OID inventory
(minus the two explicit design-record-digest exemptions) and P20's OID typing registry before any recorded
value can be accepted.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_retention.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_retention.py tests/gate0/unit/test_evidence_dag_retention.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): derive total P20 value closure and semantic V18"
```

Stop/refusal: no public P20 API accepts a value list, retention-mode label, exemption label, elision-binding map, unbound-slot state, or durable-ref selector.

---

## Task 12: Result artifacts `S11`, `S12`, `S10` — P14/P15/P16/P17

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_results.py`
- Test: `tests/gate0/unit/test_evidence_dag_results.py`

**Governing design:** §3.1, §9.3, §10.4, P9/P14/P15/P16/P17 and §14.2. S11 records the actual verifier-derived gate state observed at N6a; it never accepts row-status inputs itself. Task 14 owns gate derivation. The serializer merely records the already-derived immutable gate record supplied by the orchestrator.

**Interfaces:**
- `RESULT_ORDER = ("S11","S12","S10")`
- `build_verification_record(*, authority_tuple, anchored_digests, predicate_results, measurement_subject_commit, baseline_entitlement_identity, tier1_gate_state, tier1_gate_record_id, design_record_digest)`
- `build_reproducibility_attestation(...)`
- `build_result_manifest(*, s0_commit, anchor_commit, seal_commit, seal_tree, member_blob_ids, s8_digest, s11_digest, s12_digest, authority_tuple, design_record_digest)`
- P14/P15/P16/P17 evaluators.

- [ ] **Step 1 — RED (4 tests)**

```python
def test_s11_records_b1_application_and_verifier_derived_gate_state():
    baseline = {"constant": B1_S8_EXTRACTION_SHA256,
                "measured_sha256": "8" * 64,
                "applied": True, "result": "SATISFIED"}
    record = json.loads(build_verification_record(
        authority_tuple=AUTHORITY,
        anchored_digests={"S1": "1" * 64, "S2": "2" * 64,
                          "S3": "3" * 64, "S4": "4" * 64},
        predicate_results={"P1": "SATISFIED", "P7": "SATISFIED"},
        measurement_subject_commit="5" * 40,
        baseline_entitlement_identity=baseline,
        tier1_gate_state="SATISFIED",
        tier1_gate_record_id="verifier:gate-record:abc",
        design_record_digest="9" * 40))
    assert record["baseline_entitlement_identity"] == baseline
    assert record["measurement_subject_commit"] == "5" * 40
    assert record["tier1_gate_state"] == "SATISFIED"
    assert record["tier1_gate_record_id"] == "verifier:gate-record:abc"

def test_p14_and_p15_encode_reproducibility_and_non_vacuity():
    assert evaluate_p14(b"<plist/>", b"<plist/>") == ("SATISFIED", None, None)
    assert evaluate_p14(b"a", b"b")[2] == "RENDER_NOT_BYTE_REPRODUCIBLE"
    assert evaluate_p15(effective_diverged=True,
                        non_effective_stable=True) == ("SATISFIED", None, None)
    assert evaluate_p15(effective_diverged=False,
                        non_effective_stable=True)[2] == "REPRODUCIBILITY_PROOF_VACUOUS"

def test_p16_enforces_result_order_self_exclusion_and_s8_identity():
    manifest = json.loads(build_result_manifest(
        s0_commit="0" * 40, anchor_commit="7" * 40,
        seal_commit="5" * 40, seal_tree="6" * 40,
        member_blob_ids={"seal/identity.json": "8" * 40},
        s8_digest="c" * 64, s11_digest="a" * 64, s12_digest="b" * 64,
        authority_tuple=AUTHORITY, design_record_digest="9" * 40))
    assert manifest["s8_digest"] == "c" * 64
    assert set(manifest).isdisjoint(S10_EXCLUDED_FIELDS)
    assert evaluate_p16(created_order=("S11", "S12", "S10"),
                        manifest=manifest) == ("SATISFIED", None, None)
    assert evaluate_p16(created_order=("S11", "S10", "S12"),
                        manifest=manifest)[2] == "RESULT_MANIFEST_NOT_FINAL"

def test_p17_requires_each_generations_own_authority_acknowledgement():
    s11 = json.loads(build_verification_record(
        authority_tuple=AUTHORITY, anchored_digests={}, predicate_results={},
        measurement_subject_commit="5" * 40,
        baseline_entitlement_identity={"constant": B1_S8_EXTRACTION_SHA256,
                                       "measured_sha256": "8" * 64,
                                       "applied": True, "result": "SATISFIED"},
        tier1_gate_state="SATISFIED",
        tier1_gate_record_id="verifier:gate-record:abc",
        design_record_digest="9" * 40))
    s10 = json.loads(build_result_manifest(
        s0_commit="0" * 40, anchor_commit="7" * 40,
        seal_commit="5" * 40, seal_tree="6" * 40, member_blob_ids={},
        s8_digest="8" * 64, s11_digest="a" * 64, s12_digest="b" * 64,
        authority_tuple=AUTHORITY, design_record_digest="9" * 40))
    assert evaluate_p17(s10=s10, s11=s11, authority_tuple=AUTHORITY,
                        design_record_digest="9" * 40) == ("SATISFIED", None, None)
    wrong = {**AUTHORITY, "generation_identity": "f" * 64}
    assert evaluate_p17(s10=s10, s11=s11, authority_tuple=wrong,
                        design_record_digest="9" * 40)[2] == (
        "AUTHORITY_CONSUMPTION_NOT_RECORDED")
```

- [ ] **Step 2 — minimal implementation**

```python
RESULT_ORDER = ("S11", "S12", "S10")
S10_EXCLUDED_FIELDS = frozenset({
    "self_digest", "own_commit", "own_tree", "package_commit", "s13_commit"})

def build_verification_record(*, authority_tuple, anchored_digests, predicate_results,
                              measurement_subject_commit,
                              baseline_entitlement_identity, tier1_gate_state,
                              tier1_gate_record_id, design_record_digest):
    if tier1_gate_state not in {"SATISFIED", "FAILED", "NOT_OBSERVED"}:
        raise ValueError("INVALID_TIER1_GATE_STATE")
    if not isinstance(tier1_gate_record_id, str) or not tier1_gate_record_id.startswith("verifier:"):
        raise ValueError("TIER1_GATE_RECORD_NOT_VERIFIER_DERIVED")
    return canonical_text({
        "anchored_digests": dict(anchored_digests),
        "predicate_results": dict(predicate_results),
        "measurement_subject_commit": measurement_subject_commit,
        "baseline_entitlement_identity": dict(baseline_entitlement_identity),
        "tier1_gate_state": tier1_gate_state,
        "tier1_gate_record_id": tier1_gate_record_id,
        "authority_tuple": dict(authority_tuple),
        "design_record": {
            "decision_record_id": _DESIGN_RECORD_ID,
            "digest": design_record_digest, "acknowledged_at": "N1"},
    }).encode("utf-8")

def build_result_manifest(*, s0_commit, anchor_commit, seal_commit, seal_tree,
                          member_blob_ids, s8_digest, s11_digest, s12_digest,
                          authority_tuple, design_record_digest):
    return canonical_text({
        "s0_commit": s0_commit, "anchor_commit": anchor_commit,
        "seal_commit": seal_commit, "seal_tree": seal_tree,
        "member_blob_ids": dict(member_blob_ids),
        "s8_digest": s8_digest, "s11_digest": s11_digest,
        "s12_digest": s12_digest,
        "authority_tuple": dict(authority_tuple),
        "design_record": {
            "decision_record_id": _DESIGN_RECORD_ID,
            "digest": design_record_digest, "acknowledged_at": "N1"},
    }).encode("utf-8")
```

The previous canonical S12 builder and P14/P15/P16/P17 code remain, with P17 checking the authority tuple in both S10 and S11. `measurement_subject_commit` is the verifier-derived B commit used at N5; it is consumed by P6/row 6 and is never caller-authored. P9 is evaluated against the exact `baseline_entitlement_identity` emitted here. `tier1_gate_record_id` is a provenance pointer only; it does not substitute for Task-14 verification.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_results.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_results.py tests/gate0/unit/test_evidence_dag_results.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): align S11 B1 gate record and final S10 identity"
```

Stop/refusal: S10 must never record S13's future commit SHA; S11 must never invent a gate state from producer/caller booleans.

---

## Task 13: Additive S13, generation ledger, P21/P25

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_package.py`
- Test: `tests/gate0/unit/test_evidence_dag_package.py`

**Governing design:** §9.6, §12.3, P21/P25. The tracked run ledger is mandatory from N1 onward. Its path is derived solely from the verifier-frozen generation identity. S13's own SHA is added only in a later forward ledger commit; S10 never names S13.

```
RUN_LEDGER_ROOT = "docs/gate0/runs/evidence-dag"
ledger_path(generation_identity) =
    f"{RUN_LEDGER_ROOT}/{generation_identity}/ledger.json"
```

**Interfaces:**
- `PackageRecord(commit_sha, parent_sha, added_paths)`
- `LedgerRecord(commit_sha, path, generation_identity, ref_name)`
- `create_initial_ledger(store, *, authority, evaluation_commit) -> LedgerRecord`
- `append_s13_ledger_record(store, *, previous, package_record, authority) -> LedgerRecord`
- `append_preentry_gate_record(store, *, previous, preentry_gate_record) -> LedgerRecord`
- `finalize_tier1_ledger_record(store, *, previous, final_gate_record) -> LedgerRecord`
- `create_evidence_package(...)`
- `evaluate_p21(...)`
- `typed_generation_scan_surfaces(...)`
- `evaluate_p25(store, *, package_commit=None, ledger_commit, generation_identity) -> PredicateResult`

Test fixtures that evaluate P25 also create the Task-2 generation package ref pointing exactly to their synthetic S13; otherwise P25 must fail closed. The ledger is a repository-tracked artifact. No API accepts a ledger path or ledger ref. `evidence_ledger_ref(generation_identity)` is derived by Task 2; the initial ledger creates that ref and every later ledger commit compare-and-swaps it from the exact previous ledger commit. Every update is therefore both ancestry-preserving and durably referenced.

- [ ] **Step 1 — RED (6 tests)**

```python
def test_initial_ledger_path_is_generation_derived_and_tracked(repo, authority):
    record = create_initial_ledger(repo, authority=authority, evaluation_commit=authority.base_controller_commit)
    assert record.path == ledger_path(authority.generation_identity)
    assert repo.blob_at(record.commit_sha, record.path) is not None
    value = json.loads(repo.read_bytes(record.commit_sha, record.path))
    assert value["generation_identity"] == authority.generation_identity
    assert record.ref_name == evidence_ledger_ref(authority.generation_identity)
    assert repo.resolve_ref(record.ref_name) == record.commit_sha
    assert "s13_commit" not in value

def test_s13_is_pure_addition_and_p21_checks_all_three_hops(graph):
    repo, anchor, seal = graph
    package = _package(repo, anchor, seal)
    assert repo.parent_of(package.commit_sha) == seal
    assert evaluate_p21(repo, package_commit=package.commit_sha,
                        anchor_commit=anchor, seal_commit=seal) == ("SATISFIED", None, None)
    assert set(package.added_paths) == ({S8_PATH} | set(PACKAGE_RESULT_PATHS.values()))

def test_p21_rejects_modification_deletion_rename_and_type_change(graph):
    repo, anchor, seal = graph
    for bad in _mdrt_mutations(repo, anchor, seal):
        assert evaluate_p21(repo, package_commit=bad.package,
                            anchor_commit=anchor, seal_commit=bad.seal)[2] == (
            "EVIDENCE_PACKAGE_NOT_ADDITIVE")

def test_s13_identity_is_recorded_forward_only_in_ledger(graph, authority):
    repo, anchor, seal = graph
    initial = create_initial_ledger(repo, authority=authority,
                                    evaluation_commit=authority.base_controller_commit)
    package = _package(repo, anchor, seal)
    forward = append_s13_ledger_record(
        repo, previous=initial, package_record=package, authority=authority)
    value = json.loads(repo.read_bytes(forward.commit_sha, forward.path))
    assert value["s13_commit"] == package.commit_sha
    assert "pren7_tier1" not in value
    assert "s13_commit" not in json.loads(
        repo.read_bytes(package.commit_sha, PACKAGE_RESULT_PATHS["S10"]))
    assert repo.parent_of(forward.commit_sha) == initial.commit_sha

def test_p25_requires_clean_ledger_and_never_decodes_opaque_binary(graph, authority):
    repo, anchor, seal = graph
    initial = create_initial_ledger(repo, authority=authority,
                                    evaluation_commit=authority.base_controller_commit)
    package = _package(repo, anchor, seal)
    repo.create_ref(
        evidence_package_ref(authority.generation_identity),
        package.commit_sha)
    ledger = append_s13_ledger_record(
        repo, previous=initial, package_record=package, authority=authority)
    surfaces = typed_generation_scan_surfaces(
        repo, package_commit=package.commit_sha,
        ledger_commit=ledger.commit_sha,
        generation_identity=authority.generation_identity)
    assert any(x.kind == "OPAQUE_BINARY" for x in surfaces)
    assert evaluate_p25(
        repo, package_commit=package.commit_sha,
        ledger_commit=ledger.commit_sha,
        generation_identity=authority.generation_identity) == ("SATISFIED", None, None)

def test_p25_fails_on_missing_unresolved_or_tainted_ledger(graph, authority):
    repo, anchor, seal = graph
    package = _package(repo, anchor, seal)
    repo.create_ref(
        evidence_package_ref(authority.generation_identity),
        package.commit_sha)
    missing = repo.create_commit(repo.create_tree(repo.list_tree(package.commit_sha)),
                                 (package.commit_sha,), "missing-ledger")
    assert evaluate_p25(
        repo, package_commit=package.commit_sha, ledger_commit=missing,
        generation_identity=authority.generation_identity)[2] == "RAW_DISCOVERY_RETAINED"
    initial = create_initial_ledger(
        repo, authority=authority,
        evaluation_commit=authority.base_controller_commit)
    forward = append_s13_ledger_record(
        repo, previous=initial, package_record=package, authority=authority)
    tainted = _ledger_with_extra(
        repo, previous=forward, extra={"raw_discovery_sha256":"a"*64})
    assert evaluate_p25(
        repo, package_commit=package.commit_sha, ledger_commit=tainted.commit_sha,
        generation_identity=authority.generation_identity)[2] == "RAW_DISCOVERY_RETAINED"
```

- [ ] **Step 2 — minimal implementation**

```python
RUN_LEDGER_ROOT = "docs/gate0/runs/evidence-dag"

def ledger_path(generation_identity):
    if re.fullmatch(r"[0-9a-f]{64}", generation_identity) is None:
        raise ValueError("INVALID_GENERATION_IDENTITY")
    return f"{RUN_LEDGER_ROOT}/{generation_identity}/ledger.json"

def _commit_ledger(store, previous_commit, path, body, message, *, initial=False):
    previous_tree = store.list_tree(previous_commit)
    tree = store.create_tree({
        **previous_tree, path: store.write_blob(canonical_text(body).encode())})
    commit = store.create_commit(
        tree, (store.rev_parse(previous_commit),), message)
    ref_name = evidence_ledger_ref(body["generation_identity"])
    if initial:
        store.create_ref(ref_name, commit)
    else:
        if store.resolve_ref(ref_name) != store.rev_parse(previous_commit):
            raise ValueError("LEDGER_DURABLE_REF_MOVED")
        store.update_ref(ref_name, commit, previous_commit)
    return LedgerRecord(
        commit, path, body["generation_identity"], ref_name)

def create_initial_ledger(store, *, authority, evaluation_commit):
    path = ledger_path(authority.generation_identity)
    body = {
        "generation_identity": authority.generation_identity,
        "authority_evaluation_commit": store.rev_parse(evaluation_commit),
        "events": [{"event":"AUTHORITY_DERIVED","stage":"N1"}],
    }
    return _commit_ledger(
        store, evaluation_commit, path, body,
        "gate0: initialize evidence-dag ledger", initial=True)

def append_s13_ledger_record(store, *, previous, package_record, authority):
    if previous.path != ledger_path(authority.generation_identity):
        raise ValueError("LEDGER_IDENTITY_MISMATCH")
    body = json.loads(store.read_bytes(previous.commit_sha, previous.path))
    body["s13_commit"] = package_record.commit_sha
    body["events"] = [*body["events"], {"event":"S13_RECORDED","stage":"N7_PENDING"}]
    return _commit_ledger(store, previous.commit_sha, previous.path, body,
                          "gate0: record S13 forward identity")

def append_preentry_gate_record(store, *, previous, preentry_gate_record):
    body = json.loads(store.read_bytes(previous.commit_sha, previous.path))
    body["pren7_tier1"] = dict(preentry_gate_record)
    body["events"] = [*body["events"], {"event":"PRE_N7_TIER1_REASSERTED","stage":"N7_PENDING"}]
    return _commit_ledger(store, previous.commit_sha, previous.path, body,
                          "gate0: record pre-N7 verifier gate")

def finalize_tier1_ledger_record(store, *, previous, final_gate_record):
    body = json.loads(store.read_bytes(previous.commit_sha, previous.path))
    body["final_tier1"] = dict(final_gate_record)
    body["events"] = [*body["events"], {"event":"FINAL_TIER1_RECORDED","stage":"N7"}]
    return _commit_ledger(store, previous.commit_sha, previous.path, body,
                          "gate0: finalize verifier gate record")

def evaluate_p21(store, *, package_commit, anchor_commit, seal_commit):
    for left, right in ((anchor_commit, seal_commit),
                        (seal_commit, package_commit),
                        (anchor_commit, package_commit)):
        if store.diff_name_status(left, right, diff_filter="MDRT"):
            return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE",
                          f"{left[:8]}..{right[:8]} contains MDRT")
    for path, oid in store.list_tree(anchor_commit).items():
        if store.blob_at(package_commit, path) != oid:
            return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE", f"anchor path:{path}")
    for path, oid in store.list_tree(seal_commit).items():
        if store.blob_at(package_commit, path) != oid:
            return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE", f"seal path:{path}")
    return satisfied()

def typed_generation_scan_surfaces(store, *, package_commit, ledger_commit,
                                   generation_identity):
    path = ledger_path(generation_identity)
    ledger_ref = evidence_ledger_ref(generation_identity)
    if store.resolve_ref(ledger_ref) != store.rev_parse(ledger_commit):
        raise ValueError("TRACKED_RUN_LEDGER_REF_MISMATCH")
    if store.blob_at(ledger_commit, path) is None:
        raise ValueError("TRACKED_RUN_LEDGER_MISSING")
    ledger = json.loads(store.read_bytes(ledger_commit, path))
    if ledger.get("generation_identity") != generation_identity:
        raise ValueError("TRACKED_RUN_LEDGER_IDENTITY_MISMATCH")
    if package_commit is not None:
        package_ref = evidence_package_ref(generation_identity)
        if store.resolve_ref(package_ref) != store.rev_parse(package_commit):
            raise ValueError("PACKAGE_DURABLE_REF_MISMATCH")
        if ledger.get("s13_commit") != store.rev_parse(package_commit):
            raise ValueError("LEDGER_S13_IDENTITY_MISMATCH")
    return build_closed_typed_surface_registry(
        store, package_commit=package_commit, ledger_commit=ledger_commit,
        ledger_path=path)

def evaluate_p25(store, *, package_commit=None, ledger_commit, generation_identity):
    try:
        surfaces = typed_generation_scan_surfaces(
            store, package_commit=package_commit, ledger_commit=ledger_commit,
            generation_identity=generation_identity)
    except (ValueError, GitError) as exc:
        return failed("RAW_DISCOVERY_RETAINED", f"required ledger unresolved:{exc}")
    for surface in surfaces:
        if surface.kind == "OPAQUE_BINARY":
            continue
        violation = semantic_raw_discovery_or_personal_violation(surface)
        if violation is not None:
            return failed("RAW_DISCOVERY_RETAINED", f"{surface.name}:{violation}")
    return satisfied()
```

`build_closed_typed_surface_registry` is not an open-ended helper. Implement it with this exact generation-owned registry:

| Governed surface | Kind | Parsing/scan rule |
|---|---|---|
| `inputs/S1.render-input.json`, `inputs/S3.run-config.json`, `inputs/S4.source-identity.json`, `seal/identity.json`, S11, S12, S10, every version of the generation ledger | `JSON` | strict UTF-8 JSON; recursively scan declared field names and textual scalar values |
| `inputs/S2.entitlements.plist`, S8, `seal/Info.plist`, `seal/CodeResources`, retained Entitlements payload after its 8-byte blob header | `PLIST` | strict plist parser; recursively scan declared field names and textual scalar values |
| `seal/identity.json.elided_blob_digests` keys and `projection_paths` declared names | `NAME_SET` | scan names as names; do not scan associated opaque bytes |
| `seal/CodeDirectory.bin`, `seal/code-region.bin`, `seal/DER-Entitlements.blob`, `seal/superblob-index.bin` | `OPAQUE_BINARY` | byte/structure verification only; **never** decode for regex/text privacy scanning |

The package-side path domain is exactly Task-6 anchor paths + Task-8 `GOVERNED_SEAL_PATHS` + `S8_PATH` + `PACKAGE_RESULT_PATHS.values()`; inherited S0 paths are not generation-owned. Any additional path introduced by S7/S9/S13 outside those governed sets fails closed as an unknown generation-owned surface.

For the ledger, scan **every ledger blob version reachable on the generation ledger-ref ancestry from the current `ledger_commit` back to (but excluding) the pre-generation evaluation commit**, not only the latest bytes. This prevents a forbidden raw-discovery/personal value from being written and later removed while remaining Git-tracked. Each ledger version is strict JSON. The current ledger ref must still resolve exactly to `ledger_commit`.

No `decode("utf-8", "ignore")` exists anywhere in P25. Malformed textual/structured surfaces and unknown generation-owned paths fail `RAW_DISCOVERY_RETAINED`.

- [ ] **Step 3 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_package.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_package.py tests/gate0/unit/test_evidence_dag_package.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): make tracked ledger mandatory and record S13 forward"
```

Stop/refusal: no optional/caller-selected ledger path; no empty-bytes substitute; no S13 SHA in S10.

---

## Task 14: Verifier-derived Tier-1 rows, P22/P23, and required row 21

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. No build/sign/live action.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_gate.py`
- Test: `tests/gate0/unit/test_evidence_dag_tier1_gate.py`

**Governing design:** §5.2 and §14.2. Production Tier-1 truth is verifier-derived. No public production function accepts predicate states, row states, `SATISFIED` tuples, an expected S8 digest, a `SignedExecutableImage`, or any equivalent pre-decided result.

**Production interfaces:**
- `REGISTRY`, `populate_registry()`
- `Tier1RowRecord(row, state, failure_code, evidence_digest)`
- `Tier1Result(rows)` with `pre_n7_state()` and `final_state()`
- `load_tier1_context(store, *, evaluation_commit, package_commit=None, ledger_commit=None)` — the sole production context constructor
- `evaluate_capability_rows(context) -> dict[int,Tier1RowRecord]`
- `evaluate_p22(rows) -> PredicateResult`
- `evaluate_p23(predicate_ids, tier1_rows) -> PredicateResult`
- `reverification_row_21(store, *, seal_commit, package_commit) -> PredicateResult`
- `evaluate_tier1_gate(store, *, evaluation_commit, package_commit=None, ledger_commit=None) -> Tier1Result`

A private/test-only pure aggregation helper may accept synthetic row records, but it is named `_aggregate_rows_for_unit_test_only`, is not exported, is not used by `EvidenceDagRun`, cannot write S11/ledger data, and cannot transition any stage.

### Named row derivation

`load_tier1_context` re-reads all available governed subjects from Git and, when a current generation exists, derives S7/S9/S8/S11/S12/S10 and the tracked ledger from their fixed paths. It also reconstructs the deterministic renderer and the bounded synthetic falsifier subjects used by the §14.2 machine checks. It never loads a caller-authored row-result map.

The eighteen capability row checkers are fixed functions with this exact ownership:

| Row | Checker | Machine derivation |
|---:|---|---|
| 1 | `check_row_01` | derive P1 authority from evaluation commit; compare every S3 echo |
| 2 | `check_row_02` | P3a/P3b over frozen S1/S3 plus verifier N4a handoff primitive record |
| 3 | `check_row_03` | P2 recomputation plus committed-identity reuse falsifier |
| 4 | `check_row_04` | P4: signer-input digest from verifier N4a primitive record equals S2 bytes |
| 5 | `check_row_05` | P5a/P5b over actual B topology and finalized S10 |
| 6 | `check_row_06` | P6: B is the sole subject key in the verifier N5 record |
| 7 | `check_row_07` | P7/P8 over exact retained S8 and embedded entitlement payload |
| 8 | `check_row_08` | P9 over S11 B1 application record |
| 9 | `check_row_09` | P10 over parsed exact S8 keys |
| 10 | `check_row_10` | P11 over S4 and B/identity.json |
| 11 | `check_row_11` | P12/P13 over B's retained projection and typed scan registry |
| 12 | `check_row_12` | P14/P15 by deterministic re-render and effective/non-effective perturbations |
| 13 | `check_row_13` | P16/P17 over S11≺S12≺S10 and authority-consumption records |
| 14 | `check_row_14` | P18a/P18b/P18c over S7/current anchored bytes/S11 digests |
| 15 | `check_row_15` | P19 exact four-arm resolution over declared references |
| 16 | `check_row_16` | P20/P21 over complete package-derived values and additive topology |
| 17 | `check_row_17` | P24 by the governing envelope acceptance routine |
| 18 | `check_row_18` | P25 over the complete typed tracked surface including mandatory ledger |

Each checker returns a `Tier1RowRecord` only after executing the named predicate APIs. `evidence_digest` is a verifier-computed digest over the canonical machine-check input description and result, never a producer assertion.

Rows 19 and 20 are then derived:
- row 19 = `evaluate_p22(rows 1..18)`;
- row 20 = `evaluate_p23(...)`.

Row 21 is independent of P22/P23 and is nevertheless required by final Tier-1 truth.

- [ ] **Step 1 — RED (7 tests)**

```python
def test_spec_constants_and_registry_are_exact_29_predicate_bijection():
    populate_registry()
    ids = extract_spec_predicate_ids(SPEC.read_text())
    assert len(ids) == len(set(ids)) == 29
    assert set(ids) == set(EVIDENCE_DAG_PREDICATE_IDS) == set(REGISTRY)
    assert evaluate_p23(ids, TIER1_ROWS) == ("SATISFIED", None, None)
    narrowed = tuple(row for row in TIER1_ROWS if "P22" not in row["predicates"])
    assert evaluate_p23(ids, narrowed)[2] == "GATE_COVERAGE_INCOMPLETE"

def test_tier1_shape_is_18_capability_plus_aggregate_closure_reverification():
    kinds = [row["kind"] for row in TIER1_ROWS]
    assert kinds.count("capability") == 18
    assert kinds.count("aggregate") == kinds.count("closure") == kinds.count("reverification") == 1

def test_production_gate_has_no_status_injection_surface():
    params = set(inspect.signature(evaluate_tier1_gate).parameters)
    assert params == {"store", "evaluation_commit", "package_commit", "ledger_commit"}
    forbidden = {"capability_results", "row_results", "predicate_results", "statuses"}
    assert params.isdisjoint(forbidden)

def test_rows_1_18_are_named_machine_checks_not_caller_results(tier1_fixture):
    store, evaluation, package, ledger = tier1_fixture
    result = evaluate_tier1_gate(
        store, evaluation_commit=evaluation,
        package_commit=package, ledger_commit=ledger)
    assert set(range(1, 19)) <= set(result.rows)
    assert all(result.rows[n].evidence_digest for n in range(1, 19))
    assert all(result.rows[n].state in {"SATISFIED", "FAILED", "NOT_OBSERVED"}
               for n in range(1, 19))
    # Row 19 must have passed canonical evidence-digest construction; a non-JSON
    # canonical_input (for example a raw range object) would raise before this.
    assert 19 in result.rows
    assert len(result.rows[19].evidence_digest) == 64

def test_p22_aggregates_actual_prerequisite_row_records():
    rows = {n: Tier1RowRecord(n, "SATISFIED", None, "a"*64) for n in range(1,19)}
    assert _aggregate_rows_for_unit_test_only(rows)[19].state == "SATISFIED"
    rows[7] = Tier1RowRecord(7, "FAILED",
                             "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE", "b"*64)
    assert _aggregate_rows_for_unit_test_only(rows)[19].failure_code == (
        "GENERATION_B_TIER1_GATE_UNMET")

def test_row21_rederives_only_from_retained_b_and_s13(row21_fixture):
    store, seal_commit, package_commit = row21_fixture
    params = set(inspect.signature(reverification_row_21).parameters)
    assert params == {"store", "seal_commit", "package_commit"}
    assert reverification_row_21(
        store, seal_commit=seal_commit,
        package_commit=package_commit) == ("SATISFIED", None, None)
    tampered = _tamper_package_s8(store, package_commit)
    assert reverification_row_21(
        store, seal_commit=seal_commit,
        package_commit=tampered)[0] == "FAILED"

def test_final_gate_requires_row21_even_when_rows_1_20_pass():
    rows = {n: Tier1RowRecord(n, "SATISFIED", None, "a"*64) for n in range(1,21)}
    rows[21] = Tier1RowRecord(21, "FAILED",
                             "SEAL_PROJECTION_ELISION_INVALID", "b"*64)
    result = Tier1Result(rows)
    assert result.pre_n7_state() == "SATISFIED"
    assert result.final_state() == "FAILED"
```

The `tier1_fixture` is built from the real Task-owned predicate implementations and Git objects. It may use synthetic media-free bytes, but it cannot inject pass states. A fixture defect may yield FAILED/NOT_OBSERVED; the test asserts derivation/provenance, not an invented all-pass outcome.

- [ ] **Step 2 — minimal implementation**

```python
@dataclass(frozen=True)
class Tier1RowRecord:
    row: int
    state: str
    failure_code: str | None
    evidence_digest: str

@dataclass(frozen=True)
class Tier1Result:
    rows: Mapping[int, Tier1RowRecord]
    def pre_n7_state(self):
        required = range(1, 21)
        states = [self.rows[n].state for n in required]
        if all(x == "SATISFIED" for x in states): return "SATISFIED"
        if any(x == "FAILED" for x in states): return "FAILED"
        return "NOT_OBSERVED"
    def final_state(self):
        if self.pre_n7_state() != "SATISFIED":
            return self.pre_n7_state()
        return self.rows[21].state

def _row_record(row, result, canonical_input):
    state, _detail, code = result
    digest = hashlib.sha256(canonical_bytes({
        "row": row, "input": canonical_input,
        "state": state, "failure_code": code})).hexdigest()
    return Tier1RowRecord(row, state, code, digest)

def evaluate_p22(rows):
    missing_or_bad = [n for n in range(1,19)
                      if n not in rows or rows[n].state != "SATISFIED"]
    return (failed("GENERATION_B_TIER1_GATE_UNMET", ",".join(map(str, missing_or_bad)))
            if missing_or_bad else satisfied())

def evaluate_p23(predicate_ids, rows):
    guarded = {pid for row in rows for pid in row["predicates"]}
    missing = sorted(set(predicate_ids) - {"P23"} - guarded)
    return failed("GATE_COVERAGE_INCOMPLETE", ",".join(missing)) if missing else satisfied()

def evaluate_capability_rows(context):
    return {number: ROW_CHECKERS[number](context) for number in range(1,19)}

def reverification_row_21(store, *, seal_commit, package_commit):
    # Every input below is re-read from B/S13. No SignedExecutableImage or expected digest enters.
    cd = store.read_bytes(seal_commit, "seal/CodeDirectory.bin")
    region = store.read_bytes(seal_commit, "seal/code-region.bin")
    info = store.read_bytes(seal_commit, "seal/Info.plist")
    resources = store.read_bytes(seal_commit, "seal/CodeResources")
    entitlements_blob = store.read_bytes(seal_commit, "seal/Entitlements.blob")
    der_blob = store.read_bytes(seal_commit, "seal/DER-Entitlements.blob")
    identity = json.loads(store.read_bytes(seal_commit, "seal/identity.json"))
    s8 = store.read_bytes(package_commit, S8_PACKAGE_PATH)
    s10 = json.loads(store.read_bytes(package_commit, PACKAGE_RESULT_PATHS["S10"]))

    fields, special_digests, code_slot_digests = parse_retained_code_directory(cd)
    if identity.get("code_directory_identity_class") != (
            "SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY"):
        return failed("SEAL_PROJECTION_ELISION_INVALID", "CodeDirectory identity class mismatch")
    if identity.get("code_limit") != fields.code_limit:
        return failed("SEAL_PROJECTION_ELISION_INVALID", "codeLimit mismatch")
    if identity.get("page_size") != (1 << fields.page_size_log2):
        return failed("SEAL_PROJECTION_ELISION_INVALID", "page size mismatch")
    bound = {str(k): v for k, v in identity.get("bound_special_slot_digests", {}).items()}
    for slot, payload in ((-1, info), (-3, resources), (-5, entitlements_blob), (-7, der_blob)):
        actual = hashlib.sha256(payload).hexdigest()
        if actual != special_digests[slot] or bound.get(str(slot)) != actual:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"special slot {slot} mismatch")
    unbound = {str(k): v for k, v in identity.get("unbound_special_slot_state", {}).items()}
    for slot in (-4, -6):
        if special_digests[slot] != "0" * 64 or unbound.get(str(slot)) != "ALL_ZERO":
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"unbound slot {slot} invalid")
    page = 1 << fields.page_size_log2
    for i, expected in enumerate(code_slot_digests):
        if hashlib.sha256(region[i*page:(i+1)*page]).hexdigest() != expected:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"code slot {i} mismatch")
    measured = hashlib.sha256(s8).hexdigest()
    if measured != B1_S8_EXTRACTION_SHA256 or s10.get("s8_digest") != measured:
        return failed("S8_NOT_RETAINED_EXACTLY", "retained S8/B1/S10 mismatch")
    return satisfied()

def evaluate_tier1_gate(store, *, evaluation_commit,
                        package_commit=None, ledger_commit=None):
    context = load_tier1_context(
        store, evaluation_commit=evaluation_commit,
        package_commit=package_commit, ledger_commit=ledger_commit)
    rows = evaluate_capability_rows(context)
    rows[19] = _row_record(
        19, evaluate_p22(rows), {"rows": list(range(1, 19))})
    rows[20] = _row_record(
        20, evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS),
        {"predicate_ids": EVIDENCE_DAG_PREDICATE_IDS})
    if package_commit is None:
        rows[21] = _row_record(
            21, not_observed("GENERATION_B_TIER1_GATE_UNMET",
                             "retained B/S13 evidence absent"),
            {"package": None})
    else:
        seal_commit = context.seal_commit
        rows[21] = _row_record(
            21, reverification_row_21(
                store, seal_commit=seal_commit, package_commit=package_commit),
            {"seal_commit": seal_commit, "package_commit": package_commit})
    return Tier1Result(rows)
```

`parse_retained_code_directory` is a read-only parser over the retained CodeDirectory blob and exposes only the fields/digests needed above. It does not execute `codesign`. `ROW_CHECKERS` is an exact 1..18 mapping to the named functions in the table; a static assertion requires `set(ROW_CHECKERS) == set(range(1,19))`.

`load_tier1_context` derives raw predicate inputs by fixed paths and verifier primitive records. Missing required evidence yields `NOT_OBSERVED`/FAILED from the named check; it never inserts SATISFIED as a default.

- [ ] **Step 3 — GREEN and zero-gap proof**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_tier1_gate.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 4 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_gate.py tests/gate0/unit/test_evidence_dag_tier1_gate.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): derive all Tier-1 rows under verifier control"
```

Stop/refusal: no production stage, S11 builder, tracked ledger, or CLI may consume the private test-only aggregation helper or caller-authored row/predicate states.

---

## Task 15: Structural N1→N7 orchestration and read-only verifier CLI

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. Portable tests use injected fake runtime adapters only. This task authorizes no actual build/sign or live Stage-B action.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py`
- Create: `scripts/stage-b-evidence-dag.py`
- Test: `tests/gate0/unit/test_evidence_dag_orchestrator.py`
- Test: `tests/gate0/unit/test_stage_b_evidence_dag_cli.py`

**Governing order:** `N1 < N2 < N3 < N4a < N4b < N5 < N6a < N6b < N6c < N7`. There is no public manual `enter()`/status-forcing API. Each load-bearing operation checks and advances its own state.

**EvidenceDagRun public methods:**
- `authority()`
- `snapshot(...)`
- `anchor()`
- `n4a_handoff(build_root, runtime_adapter)`
- `seal()`
- `measure()`
- `results(...)`
- `package()`
- `verify_package(...)`
- `inspect_seal(...)`
- `tier1_state(...)`
- `execute_generation_b()` — hard refusal only.

No method accepts a caller-selected destination, projection, capture bytes, predicate status, row status, or expected B1 digest.

### Private orchestration and Task-15 test contracts

These declarations are part of Task 15 and are implemented in the orchestrator module **before**
`EvidenceDagRun`. They are private implementation/test contracts, not new evidence nodes or public
authority surfaces.

```python
import secrets

@dataclass(frozen=True)
class VerifierBoundSubject:
    commit_sha: str
    app_path: Path
    destination_token: str

@dataclass(frozen=True)
class PackageOutcome:
    candidate: PackageRecord
    p19: PredicateResult
    p20: PredicateResult
    p21: PredicateResult
    final_gate_state: str
    p25: PredicateResult | None = None

def verifier_token() -> str:
    # Production issuance source: exactly 32 cryptographically random bytes
    # rendered as 64 lowercase hex characters.
    return secrets.token_hex(32)
```

`VerifierBoundSubject` contains only the three fields consumed by Task 15 and Task 16. It is an
in-memory verifier-private handle and is never serialized as evidence. `PackageOutcome.candidate`
is the Task-13 `PackageRecord`. `p19`, `p20`, and `p21` are always populated from
`evaluate_candidate_package_closure`. `p25 is None` means P25 was intentionally **not evaluated**
because the earlier pre-N7 gate/package closure already failed; `None` is never interpreted as
SATISFIED. Any outcome with `final_gate_state == "SATISFIED"` must carry a non-None SATISFIED
`p25`.

Task-15 tests patch only the module-local `verifier_token` callable to a deterministic
`lambda: "a" * 64` (or another fixed 64-hex test token). Production code uses the
`secrets.token_hex(32)` source above; no deterministic literal is used in production.

The RED-test helper contracts are also exact:

- `_call_with_minimal_args(method)` calls `n4a_handoff` with an inert temporary `Path` and
  inert object, calls `results` with three inert byte callbacks, and calls every other listed
  method with no arguments. Its only purpose is to prove that each method's leading `_require`
  rejects the wrong stage **before** any supplied inert value is touched.
- `_fresh_run_to_n3(root)` creates an independent temporary Git-backed `EvidenceDagRun` using
  the same Task-5-valid synthetic snapshot inputs and tracked target-safety fixture as
  `run_to_n3`, then calls exactly `authority()`, `snapshot(...)`, and `anchor()`, asserts
  `state == "N3"`, and returns that run. It never calls N4a or later work.
- `_rerender` is the deterministic test callback that reproduces the baseline render bytes;
  `_effective` returns byte-distinct render bytes for the designated effective perturbation;
  `_non_effective` returns the baseline render bytes for the designated non-effective
  perturbation. These callbacks supply only Task-12 P14/P15 test behavior and carry no gate state.

### Verifier-owned N4a→N4b→N5 chain

1. `n4a_handoff` calls Task-8 `issue_destination(build_root, generation_identity,...)`.
2. In the **same method invocation**, the exact returned `VerifierDestination` object is passed to the injected runtime adapter together with frozen S1/S2/S3/S4. No raw destination argument is accepted.
3. The adapter may return only a `BuildHandoffRecord` whose app path is exactly `issued.path / "StageBSandboxRunner.app"` and whose destination token equals the issued token. Any other path/token is rejected before N4a completes.
4. `seal()` takes **no projection argument**. It re-reads that exact bundle, parses the signed executable, re-reads Info.plist/CodeResources, constructs the projection, performs P11/P12/P13, creates B/S9, and performs P5a. It then records a private in-memory `B -> VerifierBoundSubject` binding. The private subject is an implementation handle, never an evidence identity.
5. `measure()` takes **no capture/path argument**. It accepts only state N4b, re-reads B from the object database, resolves the private subject by B's commit SHA, re-verifies the transient bundle's governed projection against B, then invokes the runtime adapter's read-only entitlement extractor. The returned raw capture is parsed internally by `capture_s8_bytes`. P6 is evaluated on B's commit identity; P7/P10/P18b/P24 are then evaluated. No pre-N4b capture can populate S8.
6. If a future implementation keeps any N4a diagnostic entitlement dump for operational debugging, it must be named `NON_EVIDENCE_PRESEAL_DIAGNOSTIC`, stored only in scratch, excluded from every predicate/gate/ledger/package input, and deleted before N5. Task 16 below removes the current pre-seal dump entirely.

This is the bounded implementation of the spec's “B alone selects the subject” rule: the external API receives B, not a producer path; the transient path is a verifier-private handle created and bound before any N5 extraction and is revalidated against B before use.

### Result and package order

`results(...)` is one public operation but internally creates exactly:
- N6a: S11 using the verifier-derived **pre-N7** Tier-1 state, B1 application record, predicate results and authority record;
- N6b: S12 and P14/P15;
- N6c: S10 and P5b/P16/P17.

The operation does not accept prebuilt S11/S12/S10 bytes.

`package()` requires state N6c. It first writes a candidate S13, creates its generation-derived durable package ref, and writes its forward-only ledger identity while the run remains `N7_PENDING`; it then re-runs the real Tier-1 rows 1–20 from verifier evidence and requires `pre_n7_state() == SATISFIED` **before advancing state to N7**. It then:
- creates S13;
- evaluates P19, P20 and P21 over the candidate;
- writes the forward-only S13 identity into the verifier-derived tracked ledger path via Task 13;
- evaluates P25 on the **final ledger bytes**;
- evaluates row 21 from B/S13 only;
- computes the final 21-row Tier-1 state and records that final verifier gate record in the forward ledger;
- re-runs P25 after the final ledger bytes are fixed.

If any required result is not SATISFIED, the package is retained only as failed evidence and the run does not advance to N7/N8 eligibility.

- [ ] **Step 1 — RED (5 orchestrator tests)**

The test module defines `_call_with_minimal_args` exactly as follows; the other test-only
fixtures/callbacks obey the contracts above.

```python
def _call_with_minimal_args(method):
    if method.__name__ == "n4a_handoff":
        return method(Path("."), object())
    if method.__name__ == "results":
        inert = lambda value: value
        return method(rerender=inert, effective_perturbation=inert,
                      non_effective_perturbation=inert)
    return method()


def test_operations_structurally_reject_out_of_order_calls(run):
    for method in (run.snapshot, run.anchor, run.n4a_handoff,
                   run.seal, run.measure, run.results, run.package):
        with pytest.raises(StageOrderError):
            _call_with_minimal_args(method)
    run.authority()
    with pytest.raises(StageOrderError):
        run.seal()
    assert run.state == "N1"

def test_authority_uses_frozen_evaluation_commit_and_has_no_ancestry_argument(run):
    assert set(inspect.signature(EvidenceDagRun.authority).parameters) == {"self"}
    authority = run.authority()
    assert authority.base_controller_commit == run.evaluation_commit
    assert run.state == "N1"

def test_n4a_issues_destination_and_immediately_binds_exact_object(run_to_n3, tmp_path):
    run, adapter = run_to_n3
    handoff = run.n4a_handoff(tmp_path / "scratch", adapter)
    assert handoff.destination_generation_identity == run.artifacts["authority"].generation_identity
    assert adapter.received_destination is run._issued_destination
    forged = adapter.with_returned_destination_token("f" * 64)
    run2 = _fresh_run_to_n3(tmp_path / "other")
    with pytest.raises(StageOrderError, match="VERIFIER_DESTINATION_BINDING_MISMATCH"):
        run2.n4a_handoff(tmp_path / "scratch2", forged)

def test_seal_and_measure_have_no_caller_projection_capture_or_path_surface(run_to_n4a):
    run, adapter = run_to_n4a
    assert set(inspect.signature(EvidenceDagRun.seal).parameters) == {"self"}
    assert set(inspect.signature(EvidenceDagRun.measure).parameters) == {"self"}
    seal = run.seal()
    assert run.state == "N4b"
    measurement = run.measure()
    assert run.state == "N5"
    assert measurement["subject_commit"] == seal.commit_sha
    assert adapter.extract_subject.commit_sha == seal.commit_sha

def test_results_and_package_enforce_n6_order_gate_and_package_predicates(run_to_n5):
    run = run_to_n5
    result_artifacts = run.results(
        rerender=_rerender, effective_perturbation=_effective,
        non_effective_perturbation=_non_effective)
    assert tuple(result_artifacts) == ("S11", "S12", "S10")
    assert run.state == "N6c"
    package = run.package()
    if package.final_gate_state == "SATISFIED":
        assert package.p19[0] == package.p20[0] == package.p21[0] == package.p25[0] == "SATISFIED"
        assert run.state == "N7"
    else:
        assert run.state == "N6c"
```

Portable fixtures use a `FakeRuntimeAdapter` whose build/sign and extractor methods touch only temporary synthetic files and command shims. There is no ambient signer fallback.

- [ ] **Step 2 — minimal orchestrator**

```python
STATE_ORDER = ("INIT","N1","N2","N3","N4a","N4b","N5","N6a","N6b","N6c","N7")

# VerifierBoundSubject, PackageOutcome, and verifier_token are the exact
# declarations specified above and appear here before EvidenceDagRun.

class StageOrderError(RuntimeError):
    pass

class EvidenceDagRun:
    def __init__(self, store, *, evaluation_commit, s0_commit):
        self.store = store
        self.evaluation_commit = store.rev_parse(evaluation_commit)
        self.s0_commit = store.rev_parse(s0_commit)
        self.state = "INIT"
        self.artifacts = {}
        self._issued_destination = None
        self._runtime_adapter = None
        self._subject_by_b = {}

    def _require(self, state):
        if self.state != state:
            raise StageOrderError(f"STAGE_ORDER_REQUIRED:{state}:actual={self.state}")

    def authority(self):
        self._require("INIT")
        from gate0.feasibility.macos_stage_b_evidence_authority import derive_authority
        authority = derive_authority(self.store, self.evaluation_commit)
        self.artifacts["authority"] = authority
        # Task 13 owns the ledger schema/location; initialization is invoked here at N1.
        from gate0.feasibility.macos_stage_b_evidence_package import create_initial_ledger
        self.artifacts["ledger"] = create_initial_ledger(
            self.store, authority=authority, evaluation_commit=self.evaluation_commit)
        self.state = "N1"
        return authority

    def snapshot(self, **inputs):
        self._require("N1")
        # Build S1/S2/S3/S4, run P1/P2/P3a/P3b/P24 and store exact bytes.
        value = build_and_verify_snapshot(self.store, self.artifacts["authority"], inputs)
        self.artifacts["snapshot"] = value
        self.state = "N2"
        return value

    def anchor(self):
        self._require("N2")
        value = create_anchor(
            self.store, s0_commit=self.s0_commit, inputs=self.artifacts["snapshot"])
        require_satisfied(evaluate_p18a(self.store, value.commit_sha, self.s0_commit))
        self.artifacts["anchor"] = value
        self.state = "N3"
        return value

    def n4a_handoff(self, build_root, runtime_adapter):
        self._require("N3")
        authority = self.artifacts["authority"]
        issued = issue_destination(
            build_root, authority.generation_identity,
            token_factory=verifier_token)
        # No caller-supplied destination is accepted or forwarded.
        handoff = runtime_adapter.build_and_sign(
            destination=issued,
            frozen_snapshot=self.artifacts["snapshot"])
        expected_app = issued.path / "StageBSandboxRunner.app"
        if (Path(handoff.app_path) != expected_app
                or handoff.destination_token != issued.token
                or handoff.destination_generation_identity != authority.generation_identity):
            raise StageOrderError("VERIFIER_DESTINATION_BINDING_MISMATCH")
        self._issued_destination = issued
        self._runtime_adapter = runtime_adapter
        self.artifacts["n4a"] = handoff
        self.state = "N4a"
        return handoff

    def seal(self):
        self._require("N4a")
        handoff = self.artifacts["n4a"]
        bundle = reread_governed_bundle(Path(handoff.app_path))
        projection = build_projection(
            bundle.image, code_region=bundle.code_region,
            bundle_members=bundle.bundle_members)
        identity_preview = build_identity_manifest(
            projection, authority_tuple=self.artifacts["authority"].as_dict(),
            bundle_identifier=bundle.image.fields.identifier,
            parent_commit=self.artifacts["anchor"].commit_sha)
        for result in (
            evaluate_p11(self.artifacts["snapshot"]["S4"], manifest_bytes(identity_preview)),
            evaluate_p12(projection, bundle.image),
            evaluate_p13(projection, manifest_bytes(identity_preview))):
            require_satisfied(result)
        record, sealed_bytes = create_seal_commit(
            self.store, anchor_commit=self.artifacts["anchor"].commit_sha,
            projection=projection, authority_tuple=self.artifacts["authority"].as_dict(),
            bundle_identifier=bundle.image.fields.identifier)
        require_satisfied(evaluate_p5a(
            self.store, record, anchor_commit=self.artifacts["anchor"].commit_sha,
            sealed_bytes=sealed_bytes))
        subject = VerifierBoundSubject(
            commit_sha=record.commit_sha,
            app_path=Path(handoff.app_path),
            destination_token=self._issued_destination.token)
        self._subject_by_b[record.commit_sha] = subject
        self.artifacts["seal"] = record
        self.state = "N4b"
        return record

    def measure(self):
        self._require("N4b")
        seal = self.artifacts["seal"]
        # B is the only API-level subject selector.
        subject = self._subject_by_b.get(seal.commit_sha)
        if subject is None:
            raise StageOrderError("SIGNED_BYTES_NOT_VERIFIER_DERIVED")
        require_satisfied(evaluate_p6(seal.commit_sha, seal.commit_sha))
        reverify_transient_projection_against_b(self.store, seal.commit_sha, subject.app_path)
        raw_capture = self._runtime_adapter.extract_entitlements(subject)
        s8, capture_result = capture_s8_bytes(raw_capture)
        require_satisfied(capture_result)
        require_satisfied(evaluate_p7(s8))
        embedded_payload = entitlement_payload_from_b(self.store, seal.commit_sha)
        require_parsed_entitlement_equality(s8, embedded_payload)
        require_satisfied(evaluate_p10(parse_entitlement_keys(s8)))
        require_satisfied(evaluate_p18b(
            self.store, self.artifacts["anchor"].commit_sha,
            current_anchored_bytes(self.store, self.artifacts["anchor"].commit_sha)))
        self.artifacts["measurement"] = {
            "s8": s8, "subject_commit": seal.commit_sha,
            "embedded_payload": embedded_payload,
            "baseline": baseline_application_record(s8)}
        self.state = "N5"
        return self.artifacts["measurement"]

    def results(self, *, rerender, effective_perturbation, non_effective_perturbation):
        self._require("N5")
        # N6a
        pre = evaluate_tier1_gate(
            self.store, evaluation_commit=self.evaluation_commit,
            ledger_commit=self.artifacts["ledger"].commit_sha)
        gate_record = verifier_gate_record(pre.pre_n7_state(), pre.rows)
        s11 = build_verification_record(
            authority_tuple=self.artifacts["authority"].as_dict(),
            anchored_digests=anchor_digests(self.store, self.artifacts["anchor"].commit_sha),
            predicate_results=derive_predicate_result_record(self),
            measurement_subject_commit=self.artifacts["measurement"]["subject_commit"],
            baseline_entitlement_identity=self.artifacts["measurement"]["baseline"],
            tier1_gate_state=pre.pre_n7_state(),
            tier1_gate_record_id=gate_record["record_id"],
            design_record_digest=resolve_design_record_digest(
                self.store, self.evaluation_commit))
        self.state = "N6a"
        # N6b
        s12 = build_and_verify_s12(self, rerender, effective_perturbation,
                                   non_effective_perturbation)
        self.state = "N6b"
        # N6c
        s10 = build_final_s10(self, s11, s12)
        require_satisfied(evaluate_p5b(
            self.store, self.artifacts["seal"], json.loads(s10)))
        require_satisfied(evaluate_p16(
            created_order=("S11","S12","S10"), manifest=json.loads(s10)))
        require_satisfied(evaluate_p17(
            s10=json.loads(s10), s11=json.loads(s11),
            authority_tuple=self.artifacts["authority"].as_dict(),
            design_record_digest=resolve_design_record_digest(
                self.store, self.evaluation_commit)))
        self.state = "N6c"
        self.artifacts["results"] = {"S11": s11, "S12": s12, "S10": s10}
        return self.artifacts["results"]

    def package(self):
        self._require("N6c")
        candidate = create_evidence_package(
            self.store, seal_commit=self.artifacts["seal"].commit_sha,
            anchor_commit=self.artifacts["anchor"].commit_sha,
            result_artifacts=self.artifacts["results"],
            s8_bytes=self.artifacts["measurement"]["s8"])
        package_ref = evidence_package_ref(
            self.artifacts["authority"].generation_identity)
        self.store.create_ref(package_ref, candidate.commit_sha)

        # S13 identity is recorded forward first so P25 can inspect the required
        # tracked ledger while the run is still N7_PENDING.
        ledger = append_s13_ledger_record(
            self.store, previous=self.artifacts["ledger"],
            package_record=candidate, authority=self.artifacts["authority"])

        preentry = evaluate_tier1_gate(
            self.store, evaluation_commit=self.evaluation_commit,
            package_commit=candidate.commit_sha, ledger_commit=ledger.commit_sha)
        preentry_record = verifier_gate_record(
            preentry.pre_n7_state(), {n: preentry.rows[n] for n in range(1, 21)})
        ledger = append_preentry_gate_record(
            self.store, previous=ledger, preentry_gate_record=preentry_record)

        checks = evaluate_candidate_package_closure(
            self, candidate, ledger_commit=ledger.commit_sha)
        if (preentry.pre_n7_state() != "SATISFIED"
                or any(result[0] != "SATISFIED" for result in checks.values())):
            self.artifacts["failed_package"] = candidate
            self.artifacts["ledger"] = ledger
            return PackageOutcome(
                candidate, **checks, final_gate_state=preentry.pre_n7_state())

        # Required row 21 is verifier-derived from retained B/S13 only.
        final = evaluate_tier1_gate(
            self.store, evaluation_commit=self.evaluation_commit,
            package_commit=candidate.commit_sha, ledger_commit=ledger.commit_sha)
        ledger = finalize_tier1_ledger_record(
            self.store, previous=ledger,
            final_gate_record=verifier_gate_record(
                final.final_state(), final.rows))

        # Final ledger bytes themselves are inside P25's domain.
        p25 = evaluate_p25(
            self.store, package_commit=candidate.commit_sha,
            ledger_commit=ledger.commit_sha,
            generation_identity=self.artifacts["authority"].generation_identity)
        if p25[0] != "SATISFIED" or final.final_state() != "SATISFIED":
            self.artifacts["failed_package"] = candidate
            self.artifacts["ledger"] = ledger
            return PackageOutcome(
                candidate, **checks, p25=p25,
                final_gate_state=final.final_state())

        self.artifacts["package"] = candidate
        self.artifacts["ledger"] = ledger
        self.state = "N7"
        return PackageOutcome(
            candidate, **checks, p25=p25, final_gate_state="SATISFIED")

    def tier1_state(self, *, package_commit=None, ledger_commit=None):
        return evaluate_tier1_gate(
            self.store, evaluation_commit=self.evaluation_commit,
            package_commit=package_commit, ledger_commit=ledger_commit)

    def verify_package(self, *, package_commit, ledger_commit):
        return read_only_package_verification(
            self.store, evaluation_commit=self.evaluation_commit,
            package_commit=package_commit, ledger_commit=ledger_commit)

    def inspect_seal(self, *, seal_commit):
        return seal_member_bytes(self.store, seal_commit)

    def execute_generation_b(self):
        raise StageOrderError("GENERATION_B_MUST_NOT_EXECUTE")
```

`evaluate_candidate_package_closure` derives P19 references from the closed result schemas, calls public P20 with no value-list override, and evaluates P21. No direct `package()` call can skip the pre-N7 gate.

- [ ] **Step 3 — read-only CLI (2 tests, bringing Task 15 total to 7)**

```python
def test_cli_has_only_three_read_only_commands_and_no_bundle_or_live_surface():
    parser = cli.build_parser()
    sub = next(a for a in parser._actions if getattr(a, "choices", None))
    assert set(sub.choices) == {"tier1-gate", "verify-package", "inspect-seal"}
    text = SCRIPT.read_text()
    for forbidden in ("--app", "--bundle-path", "live-probe", "build-sign",
                      "execute-generation-b", "capability-results"):
        assert forbidden not in text

def test_tier1_cli_requires_retained_evidence_and_cannot_default_to_satisfied(tmp_path):
    completed = cli_run([
        "tier1-gate", "--package-repo", str(tmp_path),
        "--evaluation-commit", "HEAD"])
    assert completed.returncode == 20
    assert "SATISFIED" not in completed.stdout
```

CLI contract:
- all commands require absolute `--package-repo` and `--evaluation-commit`;
- `tier1-gate` requires explicit `--package-commit` and `--ledger-commit` for final-gate evaluation; without both it returns 20/NOT_OBSERVED, never SATISFIED;
- `verify-package` requires package+ledger commits and runs P19/P20/P21/P25 plus final Tier-1;
- `inspect-seal` requires a seal commit and is read-only;
- there is no N4a/build/sign/live command.

- [ ] **Step 4 — GREEN**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_orchestrator.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

- [ ] **Step 5 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py scripts/stage-b-evidence-dag.py tests/gate0/unit/test_evidence_dag_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): enforce structural stage order and verifier-only transitions"
```

Stop/refusal: adding a destination/path/capture/status selector, making an out-of-order method authoritative, or exposing build/sign through the CLI requires a new authority/design review.

---

## Task 16: N4a concrete build/sign adapter and post-N4b N5 extraction seam

**Environment classification:** MAC_LOCAL_IMPLEMENTATION for implementation only after `G0-O01B-IMPLEMENTATION-AUTH`. Unit/static tests are portable and shim-only. **Actual target-Mac build/sign execution remains a separate later OWNER_GATED_RUNTIME action and is not authorized by implementation authorization or by this plan.**

**Files:**
- Modify: `src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py` — add the concrete Mac-local runtime adapter; do not change `EvidenceDagRun` method signatures.
- Modify: `scripts/stage-b-build-app.sh` — replace the whole current file.
- Modify: `.gitignore` — append `.stage-b-build/`.
- Modify: `tests/gate0/unit/test_stage_b_build_script.py` — update stale literal-command assertions.
- Create: `tests/gate0/unit/test_stage_b_build_sealed_destination.py`

**Governing design:** §8.1, §8.4, P6, and the Task-8/Task-15 destination chain. The shell script is a bounded implementation primitive, **not** an authority boundary. Production authority is the immediate verifier-owned Python handoff: `EvidenceDagRun.n4a_handoff()` issues the `VerifierDestination`, passes that exact capability-bearing object to `MacLocalRuntimeAdapter.build_and_sign()`, and accepts no caller destination. The script additionally checks the marker token as tamper/error detection, but marker possession alone never proves verifier ownership.

The signing identity may be supplied transiently to the runtime adapter after the later runtime authorization, but it is never written into S4/S9/S10/S11/S12/S13/ledger. S4 stores only the privacy-minimal signing-policy class.

**Concrete interfaces added in this task:**
- `BuildHandoffRecord(app_path, destination_token, destination_generation_identity)`
- `MacLocalRuntimeAdapter(build_script, swift_bin, codesign_bin, signing_identity)`
- `MacLocalRuntimeAdapter.build_and_sign(*, destination, frozen_snapshot) -> BuildHandoffRecord`
- `MacLocalRuntimeAdapter.extract_entitlements(subject) -> bytes`

`extract_entitlements` is invoked only by Task 15 `measure()` after state N4b and only for the private `VerifierBoundSubject` keyed by B. No pre-seal entitlement extraction is retained or consumed.

- [ ] **Step 1 — RED (3 tests)**

```python
def test_concrete_adapter_rejects_caller_lookalike_marker(tmp_path, shim_tools):
    lookalike = tmp_path / "lookalike"; lookalike.mkdir()
    (lookalike / ".exclusive").write_text("a" * 64)
    forged = VerifierDestination(lookalike, "e" * 64, "a" * 64, object())
    adapter = MacLocalRuntimeAdapter(**shim_tools)
    with pytest.raises(BuildHandoffError, match="VERIFIER_DESTINATION_REQUIRED"):
        adapter.build_and_sign(destination=forged, frozen_snapshot=_snapshot())

def test_build_handoff_uses_only_injected_shims_and_exact_issued_destination(
        tmp_path, shim_tools):
    issued = issue_destination(
        tmp_path / "scratch", "e" * 64, token_factory=lambda: "a" * 64)
    adapter = MacLocalRuntimeAdapter(**shim_tools)
    record = adapter.build_and_sign(destination=issued, frozen_snapshot=_snapshot())
    assert record.app_path == issued.path / "StageBSandboxRunner.app"
    assert record.destination_token == issued.token
    assert record.destination_generation_identity == issued.generation_identity
    trace = shim_tools["trace"].read_text()
    assert "swift-shim" in trace and "codesign-shim" in trace
    source = SCRIPT.read_text()
    assert "/usr/bin/codesign" not in source
    assert 'BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"' in source
    assert "stage-b-discover-host.py" not in source
    assert " -d " not in source and "-dvvv" not in source

def test_post_n4b_extractor_is_separate_and_uses_only_injected_codesign(
        tmp_path, shim_tools):
    issued = issue_destination(
        tmp_path / "scratch", "e" * 64, token_factory=lambda: "b" * 64)
    adapter = MacLocalRuntimeAdapter(**shim_tools)
    handoff = adapter.build_and_sign(destination=issued, frozen_snapshot=_snapshot())
    subject = VerifierBoundSubject(
        commit_sha="5" * 40, app_path=handoff.app_path,
        destination_token=issued.token)
    capture = adapter.extract_entitlements(subject)
    assert b"<?xml" in capture and b"</plist>" in capture
    trace = shim_tools["trace"].read_text()
    assert " -d --entitlements :- " in trace
    assert trace.count("codesign-shim") >= 3
```

`shim_tools` provides absolute executable paths for Swift and codesign. The codesign shim logs every call and emits a synthetic plist only for the post-seal `-d --entitlements :-` call. It never resolves an ambient system signer.

Update `test_stage_b_build_script.py` to assert:
- `"$SWIFT_BIN" build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path`;
- `PRODUCT="$BIN_PATH/stage-b-sandbox-runner"`;
- `cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"`;
- the script contains no `/usr/bin/codesign`, no `stage-b-discover-host.py`, and no post-sign entitlement extraction command.

- [ ] **Step 2 — concrete adapter**

Append to Task-15's orchestrator module:

```python
@dataclass(frozen=True)
class BuildHandoffRecord:
    app_path: Path
    destination_token: str
    destination_generation_identity: str

class BuildHandoffError(RuntimeError):
    pass

class MacLocalRuntimeAdapter:
    def __init__(self, *, build_script, swift_bin, codesign_bin,
                 signing_identity, trace=None):
        self.build_script = Path(build_script).resolve()
        self.swift_bin = Path(swift_bin).resolve()
        self.codesign_bin = Path(codesign_bin).resolve()
        self.signing_identity = signing_identity
        self.trace = trace
        self._last_destination = None
        for path in (self.build_script, self.swift_bin, self.codesign_bin):
            if not path.is_absolute() or not os.access(path, os.X_OK):
                raise BuildHandoffError("VERIFIER_COMMAND_SEAM_REQUIRED")

    def build_and_sign(self, *, destination, frozen_snapshot):
        if not verify_issued_destination(destination):
            raise BuildHandoffError("VERIFIER_DESTINATION_REQUIRED")
        work = destination.path.parent / (
            ".work-" + destination.generation_identity)
        work.mkdir(parents=True, exist_ok=True)
        discovery = work / "S1.json"
        entitlements = work / "S2.plist"
        discovery.write_bytes(frozen_snapshot["S1"])
        entitlements.write_bytes(frozen_snapshot["S2"])
        env = {
            "PATH": os.environ.get("PATH", ""),
            "STAGE_B_BUILD_ROOT": str(work),
            "STAGE_B_SEALED_DESTINATION": str(destination.path),
            "STAGE_B_DESTINATION_TOKEN": destination.token,
            "STAGE_B_FROZEN_DISCOVERY": str(discovery),
            "STAGE_B_FROZEN_ENTITLEMENTS": str(entitlements),
            "STAGE_B_SIGN_IDENTITY": self.signing_identity,
            "STAGE_B_SWIFT_BIN": str(self.swift_bin),
            "STAGE_B_CODESIGN_BIN": str(self.codesign_bin),
        }
        completed = subprocess.run(
            ["/bin/bash", str(self.build_script)], env=env,
            check=False, capture_output=True, text=True)
        if completed.returncode != 0:
            raise BuildHandoffError(
                f"N4A_BUILD_HANDOFF_FAILED:{completed.returncode}")
        expected = destination.path / "StageBSandboxRunner.app"
        returned = Path(completed.stdout.strip()).resolve()
        if returned != expected.resolve():
            raise BuildHandoffError("VERIFIER_DESTINATION_BINDING_MISMATCH")
        self._last_destination = destination
        return BuildHandoffRecord(
            expected, destination.token, destination.generation_identity)

    def extract_entitlements(self, subject):
        issued = self._last_destination
        if (issued is None or not verify_issued_destination(issued)
                or subject.destination_token != issued.token
                or Path(subject.app_path).resolve()
                   != (issued.path / "StageBSandboxRunner.app").resolve()):
            raise BuildHandoffError("SIGNED_BYTES_NOT_VERIFIER_DERIVED")
        completed = subprocess.run(
            [str(self.codesign_bin), "-d", "--entitlements", ":-",
             str(subject.app_path)],
            check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if completed.returncode != 0:
            raise BuildHandoffError("S8_EXTRACTION_FAILED")
        return completed.stdout
```

This class is inert until called by the structurally ordered Task-15 run. Merely importing it never executes a signer.

- [ ] **Step 3 — full shell replacement**

```bash
#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"
IDENTITY="${STAGE_B_SIGN_IDENTITY:-}"
DESTINATION="${STAGE_B_SEALED_DESTINATION:-}"
TOKEN="${STAGE_B_DESTINATION_TOKEN:-}"
DISCOVERY="${STAGE_B_FROZEN_DISCOVERY:-}"
ENTITLEMENTS="${STAGE_B_FROZEN_ENTITLEMENTS:-}"
SWIFT_BIN="${STAGE_B_SWIFT_BIN:-}"
CODESIGN_BIN="${STAGE_B_CODESIGN_BIN:-}"

[[ -n "$IDENTITY" ]] || { echo "BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY" >&2; exit 20; }
[[ -d "$DESTINATION" && -f "$DESTINATION/.exclusive" && -n "$TOKEN" ]] || {
  echo "STAGE_B_VERIFIER_DESTINATION_REQUIRED:$DESTINATION" >&2; exit 23; }
[[ "$(cat "$DESTINATION/.exclusive")" == "$TOKEN" ]] || {
  echo "STAGE_B_DESTINATION_TOKEN_MISMATCH" >&2; exit 23; }
if find "$DESTINATION" -mindepth 1 -maxdepth 1 ! -name .exclusive -print -quit | grep -q .; then
  echo "STAGE_B_VERIFIER_DESTINATION_NOT_EMPTY:$DESTINATION" >&2; exit 23
fi
[[ -f "$DISCOVERY" ]] || { echo "STAGE_B_FROZEN_DISCOVERY_REQUIRED" >&2; exit 24; }
[[ -f "$ENTITLEMENTS" ]] || { echo "STAGE_B_FROZEN_ENTITLEMENTS_REQUIRED" >&2; exit 25; }
[[ "$SWIFT_BIN" = /* && -x "$SWIFT_BIN" && "$CODESIGN_BIN" = /* && -x "$CODESIGN_BIN" ]] || {
  echo "STAGE_B_VERIFIER_COMMAND_SEAM_REQUIRED" >&2; exit 26; }

mkdir -p "$BUILD_ROOT"
APP="$DESTINATION/StageBSandboxRunner.app"
BIN_PATH="$("$SWIFT_BIN" build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path)"
PRODUCT="$BIN_PATH/stage-b-sandbox-runner"
[[ -x "$PRODUCT" ]] || { echo "STAGE_B_BUILD_PRODUCT_MISSING:$PRODUCT" >&2; exit 21; }
mkdir -p "$APP/Contents/MacOS"
cp "$ROOT/macos/stage_b/Info.plist" "$APP/Contents/Info.plist"
cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"
"$CODESIGN_BIN" --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS"   --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"
"$CODESIGN_BIN" --verify --strict --verbose=4 "$APP"
echo "$APP"
```

There is **no** entitlement dump in N4a. S8 is produced only by the separate post-N4b `extract_entitlements(subject)` seam.

- [ ] **Step 4 — GREEN/static verification**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest   tests/gate0/unit/test_stage_b_build_sealed_destination.py   tests/gate0/unit/test_stage_b_build_script.py -q
! grep -n '/usr/bin/codesign' scripts/stage-b-build-app.sh
! grep -nE 'codesign.*-d|codesign-entitlements' scripts/stage-b-build-app.sh
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
```

These tests execute shims only. They establish no target-Mac signing fact.

- [ ] **Step 5 — commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py         scripts/stage-b-build-app.sh .gitignore         tests/gate0/unit/test_stage_b_build_script.py         tests/gate0/unit/test_stage_b_build_sealed_destination.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): add capability-bound N4a adapter and postseal extractor"
```

Stop/refusal: implementation authorization permits only this code/static/shim work. It does **not** authorize running the adapter against real Swift/codesign or a target Mac; that is a separate later owner-gated runtime action.

---

## Task 17: Cross-surface adversarial falsifier suite

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. Test-only; no production edits.

**Files:**
- Create: `tests/gate0/unit/test_evidence_dag_adversarial.py`

**Consumes:** Tasks 1–16. **Produces:** no production code.

- [ ] **Step 1 — RED/falsifier surface (7 tests)**

```python
def test_forged_marker_directory_cannot_become_verifier_destination(tmp_path):
    lookalike = tmp_path / "lookalike"; lookalike.mkdir()
    (lookalike / ".exclusive").write_text("a" * 64)
    forged = VerifierDestination(lookalike, "e" * 64, "a" * 64, object())
    assert verify_issued_destination(forged) is False

def test_swapped_projection_member_fails_exact_p5a(sealed_fixture):
    store, anchor, record, sealed_bytes = sealed_fixture
    swapped = dict(sealed_bytes)
    key = next(k for k in swapped if k.endswith("Entitlements.blob"))
    swapped[key] += b"tamper"
    assert evaluate_p5a(
        store, record, anchor_commit=anchor.commit_sha,
        sealed_bytes=swapped)[2] == "BUILD_OUTPUT_SEAL_NOT_FROZEN"

def test_b1_cannot_be_retargeted_by_signature_or_value():
    assert set(inspect.signature(evaluate_p7).parameters) == {"s8_bytes"}
    assert evaluate_p7(b"not-the-certified-S8")[2] == (
        "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE")

def test_p20_public_api_cannot_accept_subset_or_elision_override(
        incomplete_retention_generation):
    params = set(inspect.signature(evaluate_p20).parameters)
    assert params == {"store", "package_commit", "seal_commit"}
    assert params.isdisjoint({
        "values", "recorded_values", "elision_bindings",
        "unbound_state", "retention_modes", "durable_ref", "durable_ref_commit"})
    store, package, seal = incomplete_retention_generation
    assert evaluate_p20(
        store, package_commit=package,
        seal_commit=seal)[2] == "EVIDENCE_NOT_RETAINED"

def test_row21_is_required_even_if_rows_1_through_20_are_satisfied():
    rows = {n: Tier1RowRecord(n, "SATISFIED", None, "a" * 64)
            for n in range(1, 21)}
    rows[21] = Tier1RowRecord(
        21, "FAILED", "SEAL_PROJECTION_ELISION_INVALID", "b" * 64)
    result = Tier1Result(rows)
    assert result.pre_n7_state() == "SATISFIED"
    assert result.final_state() == "FAILED"

def test_missing_generation_ledger_fails_p25(package_without_ledger):
    store, package_commit, generation_identity, unrelated_commit = package_without_ledger
    assert evaluate_p25(
        store, package_commit=package_commit,
        ledger_commit=unrelated_commit,
        generation_identity=generation_identity)[2] == "RAW_DISCOVERY_RETAINED"

def test_load_bearing_stage_operation_cannot_run_out_of_order(fresh_run):
    with pytest.raises(StageOrderError):
        fresh_run.seal()
    with pytest.raises(StageOrderError):
        fresh_run.measure()
    with pytest.raises(StageOrderError):
        fresh_run.results(
            rerender=lambda _: b"", effective_perturbation=lambda _: b"",
            non_effective_perturbation=lambda _: b"")
    with pytest.raises(StageOrderError):
        fresh_run.package()
    assert fresh_run.state == "INIT"
```

Fixture obligations:
- `sealed_fixture` uses Task 3's validated synthetic signed-image builder, Task 6 S7 creation, Task 7 projection and Task 8 `create_seal_commit`, which returns `(SealRecord, sealed_bytes)`;
- `incomplete_retention_generation` deliberately omits one registered S10/S11/S12 recorded-value field while keeping Git objects syntactically valid, proving the total P20 collector fails rather than treating absence as an empty caller subset;
- `package_without_ledger` creates a syntactically valid S13 and an unrelated tracked commit that does not contain the generation-derived ledger path;
- `fresh_run` has only `evaluation_commit` and `s0_commit`; no operation may self-advance.

No Task-17 helper may call a private test-only gate aggregator to create tracked evidence.

- [ ] **Step 2 — execute targeted and full portable verification**

```bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_adversarial.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
PYTHONPATH=src "$GATE0_PY" scripts/stage-b-evidence-dag.py   tier1-gate --package-repo "$PWD" --evaluation-commit HEAD
test "$?" -eq 20
```

Expected: adversarial/full tests exit 0. The read-only CLI returns NOT_OBSERVED/FAILED and exit 20 without a complete package+ledger; it does not execute N4a, N5, Generation B or a live Stage-B probe.

A failure means either an incorrect falsifier or a production-plan defect. Apply `systematic-debugging`. **Do not repair production code in Task 17.** If a production defect is confirmed, stop Task 17, return to the actual owning task in a new implementation commit, then rerun Task 17. Task 17 remains test-only.

- [ ] **Step 3 — commit**

```bash
git add tests/gate0/unit/test_evidence_dag_adversarial.py
git diff --cached --name-only
git commit -m "test(evidence-dag): add cross-surface revision-7 falsifiers"
```

---

## Authority Separation for Future Execution

A. **Plan approval** — independent plan review followed by owner approval of this exact frozen plan candidate.
B. **Implementation authorization** — a separate explicit owner node, G0-O01B-IMPLEMENTATION-AUTH. It is not granted by plan approval and is currently NO. It authorizes code/static/shim implementation only, not actual target-Mac build/sign execution.
C. **Actual build/sign runtime authorization** — a further separate owner-gated runtime action. It is currently NO and is not implied by implementation authorization.
D. **Generation-B runtime policy** — a separate owner-governed runtime decision. It is not granted by implementation authorization.
E. **Live Stage-B probe authorization** — a separate explicit owner authorization. It is currently NO.
F. **Model/download/dependency/entitlement exceptions** — each requires separate explicit owner authorization if later needed; none is granted here.
G. **Gate promotion** — a separate owner decision after admissible evidence; it is not implied by any earlier authority.

Actual signed build identity, CodeDirectory/CDHash/codesign-derived facts, App-Sandbox denial, target-local runtime/tool facts and live Stage-B attempts are OWNER_GATED_RUNTIME evidence. They are downstream of effective runtime policy and explicit live-probe authorization, never an early preflight task.

---

## Execution Methodology

Future implementers must follow the project protocols and the Superpowers workflow:

- Work in an **isolated implementation worktree** created with `superpowers:using-git-worktrees`.
  Never implement directly on canonical `main`.
- Every behaviour change follows `superpowers:test-driven-development`: write the failing test first,
  run it, then the minimal implementation, then the targeted test, then the regression subset.
- Any unexpected failure uses `superpowers:systematic-debugging` **before** proposing a fix; do not
  guess-patch.
- Each task in this plan is independently reviewable: get a fresh review before integration, and
  handle feedback with `superpowers:receiving-code-review`.
- Every completion claim requires `superpowers:verification-before-completion` — run the command and
  read the output.
- Controller/integration discipline per `AGENTS.md`,
  `docs/architecture/MAIN_AGENT_SYNC_PROTOCOL.md`, `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` and
  `docs/project/STATE_MAINTENANCE_PROTOCOL.md`.
- After independent review and owner plan approval, wait for the separate explicit G0-O01B-IMPLEMENTATION-AUTH node. Only then may an implementation worktree start. The recommended execution method after that authorization is DeepSeek Harness + `superpowers:subagent-driven-development`.

**What this plan does NOT authorize:** implementation, any actual build/sign execution, any target-Mac
Swift/codesign invocation, a live Stage-B v3 probe, any provider-shaped network attempt, any Generation-B
execution, or Gate promotion. Plan approval authorizes none of them.

After the separate future `G0-O01B-IMPLEMENTATION-AUTH` node, Task 16 may implement handoff code,
static validation and shim-based unit tests only. **Actual target-Mac build/sign execution still requires a
separate later owner-gated runtime authorization.** Generation-B runtime policy, live Stage-B authorization,
model/download/dependency/entitlement exceptions and Gate promotion remain further distinct authorities.

---

## Revision-9 Plan Reconciliation

The frozen revision-9 plan
(`docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md`, blob
`f6b89017f61ffc5dce4e6b1f2fe9929b268b353f`) is **historical** and is **not** edited by this plan. Per its
reconciliation (`not reconciled` — it is not an implementation of revision 7), the materially relevant
tasks classify as follows. This plan supersedes it **only** for the Evidence-DAG recovery implementation
after owner approval.

| Rev-9 task | Class | One-line reason |
|---|---|---|
| Task 1 v3 vocabulary and schema scaffolding | **KEEP** | Reused unchanged as the v3 vocabulary the Evidence-DAG does not touch. |
| Task 2 v3 receipt validator | **KEEP** | Historical envelope validator; unchanged and coexisting. |
| Task 3 Mode A / `execution_mode` | **ADAPT** | The `execution_mode` half is reused by `P24`; the mode-sensitive Swift/census half is out of scope. |
| Task 4 executed-source identity | **KEEP** | Pre-build half feeds `S4`. |
| Task 5 lazy Stage-A import / spawn seam | **KEEP** | Worker-side prerequisite, untouched by Evidence-DAG. |
| Task 6 certification dispatcher | **ADAPT** | Dispatch separation is kept; no new Evidence-DAG predicate joins `V3_PREDICATE_ORDER`. |
| Task 7 worker envelope binding | **ADAPT** | Re-expressed as producer echo vs verifier-derived values (`P1`). |
| Task 8 C4 lineage | **OUT_OF_SCOPE** | No revision-7 node or predicate depends on it. |
| Task 9 outer lifecycle closure | **OUT_OF_SCOPE** | Same. |
| Task 10 filesystem C16 | **OUT_OF_SCOPE** | Same. |
| Task 11 prohibited-action closure | **SUPERSEDE** | Entitlement half superseded by `B1` + `P10`; the seven non-entitlement action keys have no revision-7 home. |
| Task 12 environment C5/C6/C7 | **OUT_OF_SCOPE** | Same. |
| Task 13 Stage-A provenance | **OUT_OF_SCOPE** | Same. |
| Task 14 source-identity binding | **ADAPT** | Pre-build half retained for `S4`; verifier-source half has no revision-7 predicate. |
| Task 15 v3 verdict / terminal sweep | **SUPERSEDE** | Verdict-as-certification is replaced by the Evidence-DAG gate model (`P22`/`P23`). |
| Task 16 assembler / controller / target-safety v3 | **SUPERSEDE** | Its caller-selected `--app` subject and target-safety `VALIDATED` prerequisite are unsafe under revision 7. |
| Task 17 repeatability for v3 | **ADAPT** | Signed-bundle byte-repeatability is unsatisfiable (§8.5); only the `S1`→`S2` re-render survives, as `P14`/`P15`. |
| Task 18 falsifier sensitivity audit | **ADAPT** | The method is kept; the subjects become Task 17's adversarial suite. |
| Task 19 legacy regression | **KEEP** | v1/v2 freeze invariants remain in force. |
| Task 20 pre-live certification frontier | **OUT_OF_SCOPE** | Live-probe frontier; revision 7 stops before any live execution. |

**Summary counts:** `KEEP` 5 · `ADAPT` 7 · `SUPERSEDE` 2 · `OUT_OF_SCOPE` 6.

Unsafe-or-obsolete rev-9 assumptions, now overridden: producer-authored path identity (`--app`) vs
§8.1/`P6`; pre-seal measurement vs §4.2 `N4b`; signed-bundle reproducibility identity vs §8.5/§11;
no `S7` anchor / `S9` seal / `S8` / `S13` package vs §9.1/§9.6/`I-3`/`I-4`; a required
`target_safety_state = VALIDATED` vs §14.4's "false prerequisite"; producer-authored `asserted_stage`
with no `S3` home vs §7.1/§7.3/`I-6`/`V-18`A; mandated retention of human-readable signing-identity
values vs §12.3/§12.4/§12.6; and a procedural pre-live frontier vs `DR-3`/`OD-6`/§14.2.

---

## Non-Blocking Carry-Forward Observations

Recorded, not repaired, and **not** part of this plan's tasks:

- The revision-7 spec's `TABLE-STAGES` "Fails closed on" cells are not exhaustive against
  `TABLE-CODES`'s "Evaluated at" cells; this plan implements each predicate's own stage list, so no
  task depends on the equivalence.
- `V-12`'s declared subject names only two real tables; no Evidence-DAG task depends on `V-12`.
- Two tracked test files already carry a concrete human-readable signing identity
  (`tests/gate0/conftest.py:138` and `tests/gate0/integration/test_macos_stage_b_v3_sandbox.py:29`),
  and the v3 receipt schema requires `signing.identity`. This is a **pre-existing** occurrence
  outside the Evidence-DAG generation surface. Every new fixture this plan adds uses synthetic values
  only, and `P13`/`P25` are implemented over the new evidence surface. Repairing the pre-existing
  occurrences is a separate, separately-authorized hygiene act under §12.6's disclose-don't-rewrite
  principle.
- `scripts/stage-b-render-entitlements.py:6` lists a concrete personal path in its `FORBIDDEN` set.
  Pre-existing; this plan does not modify that script.
- `macos_stage_b_worker.py:977` reads `child_pid` from an object exposing `pid`; `V3_PREDICATE_ORDER`
  omits the `stage_a` slot it evaluates; `write_run_evidence`'s `run_config_digest` name has two
  algorithms. All pre-existing and outside the Evidence-DAG surface; none is a prerequisite.

---

## Deterministic Plan-Lint Contract

Before this plan is frozen for independent review, the authoring run must execute repository-static checks over this exact plan blob. The same invariants are re-run after implementation before any integration claim.

1. **Path existence/order.** Every Modify/Leave-unchanged path must exist at the chosen Gate-0 base. Every Create/Test path must either be absent at that base or be explicitly introduced by the owning task. A created path cannot be consumed before its owning task.
2. **Symbol order.** Every load-bearing symbol named by a task is defined in an earlier task or in the same task before first use. EvidenceDagRun has exactly the method set asserted in Task 15; Task 14 solely owns registry population.
3. **Predicate closure.** Parse certified Revision-7 §5.2; require 29 unique predicate ids and exact equality with Task-1 EVIDENCE_DAG_PREDICATE_IDS and Task-14 REGISTRY. P23 must cover every machine predicate except P23 itself, including P22.
4. **Signing safety.** Extract Task 16's proposed shell replacement and prove it contains no literal /usr/bin/codesign execution. Its tests supply absolute shim command paths; missing/relative paths refuse. No unit-test command invokes a signed app.
5. **Hash-domain separation.** Reject any plan line comparing ContentSHA256 with GitBlobOID/GitTreeOID/GitCommitOID. P18b/P20 must hash bytes before comparing content digests.
6. **GREEN reachability.** Every GREEN command depends only on files/symbols introduced no later than that task. No task uses a forward module to manufacture a pass.
7. **Commit ownership.** Each task's declared changed-file set must equal its git-add set. Task 17's set is test-only. Task 16's existing test-file edit appears both in the global Modify table and its commit set.
8. **Test arithmetic.** Mechanically count listed Python test functions by Task section. At this frozen candidate the derived additions are:

| Task | Listed new test functions |
|---:|---:|
| 1 | 11 |
| 2 | 8 |
| 3 | 8 |
| 4 | 4 |
| 5 | 9 |
| 6 | 5 |
| 7 | 11 |
| 8 | 6 |
| 9 | 7 |
| 10 | 5 |
| 11 | 9 |
| 12 | 4 |
| 13 | 6 |
| 14 | 7 |
| 15 | 7 |
| 16 | 3 |
| 17 | 7 |
| **Total** | **117** |

The observed pre-plan baseline is 1028 passing tests with 2 deselected, so the static expected collection delta is +117 new test functions and a nominal 1145 passing tests if one function maps to one collected node and no pre-existing collection cardinality changes. Runtime pytest collection/output remains authoritative; implementation must record and reconcile any parametrization/collection delta rather than editing the arithmetic by hand.

The authoring audit derives the table with this parser over the exact plan text:

~~~python
import re
from pathlib import Path
plan = Path("docs/superpowers/plans/2026-09-20-gate0-recovery-evidence-dag-implementation-plan.md").read_text()
counts = {}
for task in range(1, 18):
    start = plan.index(f"## Task {task}:")
    end = plan.find(f"## Task {task + 1}:", start) if task < 17 else plan.index(
        "## Authority Separation for Future Execution", start)
    counts[task] = len(re.findall(r"^def test_[A-Za-z0-9_]+\(", plan[start:end], re.M))
assert counts == {1:11,2:8,3:8,4:4,5:9,6:5,7:11,8:6,9:7,10:5,11:9,12:4,
                  13:6,14:7,15:7,16:3,17:7}
assert sum(counts.values()) == 117
~~~

9. **Nested Git tree proof.** Task 2 contains one tree with inputs/deep/S1.json and seal/identity.json and its create_tree recursively emits leaf-only mktree entries.
10. **PB closure.** PB-1..PB-12 each points to an executable RED/GREEN or deterministic static instrument; no blocker is closed solely by narrative.
11. **Authorization.** At plan freeze: IMPLEMENTATION_AUTHORIZED=NO and LIVE_STAGE_B_AUTHORIZED=NO.
12. **Runtime evidence state.** At plan freeze: LIVE_STAGE_B_EXECUTED=NO. Target-Mac signed identity, codesign/CDHash/App-Sandbox and live Stage-B outcomes remain NOT_OBSERVED unless already preserved historical evidence explicitly says otherwise; this plan does not create new runtime evidence.

A PASS here is a plan-static result, not implementation/runtime verification and not plan certification.

---

## Plan Self-Review

**A. Factual/spec coverage.** Coverage is not certified by prose. Task 14 mechanically parses the certified §5.2 table, requires 29 unique ids, and requires equality with the constants list and populated registry. P23 mechanically requires every machine predicate other than P23 itself, including P22, to be present in the predicate-bearing Tier-1 rows. V-15/V-20 remain spec-document instruments rather than runtime predicates.

**B. Placeholder and executability discipline.** The plan-lint scan below is authoritative for forbidden placeholder tokens and undefined forward surfaces. All changed-file sets are explicit. Task 17 cannot repair production code. Task 16's one existing test-file edit is declared in both the Modify table and its commit boundary.

**C. Type/interface consistency.** ContentSHA256 and Git object-id domains are explicit in Task 2; P18b/P20 compare content digests only. Task 14 solely owns registry population. Task 15 declares and implements one exact EvidenceDagRun method set and exposes only three verifier-only CLI commands, each mapped to a real method. Task 13 defines the exact S13 added-path set as S8_PATH plus PACKAGE_RESULT_PATHS.

**D. Runtime non-upgrade.** Registry presence never satisfies Tier-1 capability evidence: evaluate_tier1_gate() leaves absent capability rows NOT_OBSERVED. No task in this plan executes Generation B or a live Stage-B probe.

**E. Independent review boundary.** This self-review only checks the authored candidate for internal defects. It does not certify or approve the plan; the frozen plan is handed to a separate fresh reviewer.


