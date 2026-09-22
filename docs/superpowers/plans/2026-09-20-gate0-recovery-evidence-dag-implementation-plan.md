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
   task: **Task 8** (seal). Tests:\n   `test_evidence_dag_seal.py::test_seal_destination_is_exclusive_and_refuses_existing_path`,\n   `test_evidence_dag_seal.py::test_measurement_subject_is_the_seal_commit_and_no_path_argument`,\n   `test_evidence_dag_orchestrator.py::test_measure_has_no_bundle_or_path_parameter`.
2. **`S9` self-reference / hash fixed point.** The current tree contains no `git cat-file`, no tree/blob
   resolution and no self-identity guard. Owning task: **Task 8**. Test:
   `test_evidence_dag_seal.py::test_seal_tree_carries_no_self_identity_field`.
3. **A non-zero −4/−6 unbound slot passes, or an object is laundered through `UNBOUND_SPECIAL_SLOT`.** No
   `CodeDirectory` parser exists today, so nothing can currently detect this. Owning tasks: **Task 3**
   (parser) + **Task 7** (projection/P12). Tests:
   `test_evidence_dag_projection.py::test_p12_fails_closed_when_unbound_slot_minus_four_is_non_zero`,
   `test_evidence_dag_projection.py::test_unbound_slot_state_cannot_reference_a_preimage`.
4. **Retention laundering.** An ordinary missing retained object cannot be allowed to claim Mode B, and no
   produced artifact may carry a retention selector. Owning task: **Task 11**. Tests:
   `test_evidence_dag_retention.py::test_mode_b_is_refused_when_a_retained_preimage_exists`,
   `test_evidence_dag_retention.py::test_v18_rejects_declared_selector_fields`,
   `test_evidence_dag_retention.py::test_missing_retained_object_is_not_launderable_as_mode_b`.
5. **Additivity / hybrid mutation / stale-subject reuse.** `S7`→`S9`→`S13` must be byte-additive per hop,
   scratch must never be an evidence home, and a reused commit identity must fail closed. Owning tasks:
   **Task 6** (anchor) + **Task 13** (package). Tests:
   `test_evidence_dag_package.py::test_p21_fails_on_modification_between_anchor_and_seal`,
   `test_evidence_dag_package.py::test_p21_fails_when_seal_path_changes_between_seal_and_package`,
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
| `macos_stage_b_evidence_constants.py` | Closed design constants and dispositions: `B1` constant, `MEASUREMENT_ONLY_DIGEST_KEYS`, `SPECIAL_SLOT_DISPOSITION`, projection member table, `identity.json` closed field set, reference classes/arms, retention modes, predicate-id and Tier-1 row registries, entitlement allowlists, forbidden personal classes. No behaviour. |
| `macos_stage_b_evidence_git.py` | Git object plumbing: resolve commits/trees/blobs, read bytes at a revision, create blobs/trees/commits, per-hop name-status diffs. The only module that shells out to `git`. |
| `macos_stage_b_evidence_macho.py` | Read-only Mach-O → `LC_CODE_SIGNATURE` → superblob → `CodeDirectory` parser. Bytes in, dataclasses out. No `codesign` execution, no writes. |
| `macos_stage_b_evidence_authority.py` | Verifier-derived authority tuple (`§7.2`), `S3` echo coherence (`P1`), generation identity derivation (`P2`). |
| `macos_stage_b_evidence_snapshot.py` | `S1` closed render-input snapshot, `S2` render, `S3` run config with echoes, `S4` pre-build source identity; `P3a`/`P3b`/`P4`/`P24`. |
| `macos_stage_b_evidence_anchor.py` | `S7` commit `A` creation and re-read; `P18a`/`P18b`/`P18c`. |
| `macos_stage_b_evidence_projection.py` | Seal projection construction, retained/elided member classification, `identity.json` closed manifest, `P12` and `P13` evaluation. |
| `macos_stage_b_evidence_seal.py` | `N4a`→`N4b` handoff, verifier-constructed exclusive destination, `S9` commit `B` creation, `P5a`/`P5b`/`P6`. |
| `macos_stage_b_evidence_s8.py` | Exact `S8` capture definition, byte-exact retention, `B1` (`P7`), parsed-equality and retention (`P8`), applied-record (`P9`), inert `NON_LOAD_BEARING` transform. |
| `macos_stage_b_evidence_references.py` | The four reference classes and four resolution arms; `P19` reference closure. |
| `macos_stage_b_evidence_retention.py` | `P20` two-mode total partition over recorded evidence values; Mode B's three conditions; no-selector rule. |
| `macos_stage_b_evidence_results.py` | `S11` verification record, `S12` reproducibility attestation, `S10` last result manifest; `P14`/`P15`/`P16`/`P17`. |
| `macos_stage_b_evidence_package.py` | `S13` additive evidence package; `P21`; forward-only package-commit recording into the run ledger. |
| `macos_stage_b_evidence_gate.py` | Predicate registry, the 18 Tier-1 capability rows, `P22` aggregate, `P23` coverage closure (non-recursive), row 21 re-verification, no-Tier-0-escape check. |
| `macos_stage_b_evidence_orchestrator.py` | The `N1…N8` stage machine wiring the modules above in the governed order, with sub-stage ordering enforced structurally. |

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
| D2 | `P2`'s `generation_ordinal` traversal domain | The distinct `generation_identity` values recorded in committed `S10` artifacts that are **ancestors of the evaluation point's `S7` commit**, in `git rev-list <s7>` order; `generation_ordinal = 1 + |distinct|`. |
| D3 | §8.3 projection member file names | Fixed literal names: `code-region.bin`, `Info.plist`, `CodeResources`, `superblob-index.bin`, `CodeDirectory.bin`, `Entitlements.blob`, `DER-Entitlements.blob`, `identity.json`. The bundle-relative mapping lives inside `identity.json`. |
| D4 | `P13`/`P25` closed personal-value pattern set | `FORBIDDEN_PERSONAL_CLASSES` = `EMAIL_ADDRESS`, `CERTIFICATE_COMMON_NAME`, `DESIGNATED_REQUIREMENT_EXPRESSION`, `STANDALONE_TEAM_IDENTIFIER_FIELD`, `PERSONAL_NAME_FIELD_KEY`, each with an exact regex or exact key name (Task 1). The scan is declared-or-textual-member scoped, never over the opaque `CodeDirectory`. |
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
| `TABLE-EDGES` / `TABLE-NONEDGES` rank discipline | 1, 15 | `test_evidence_dag_constants.py::test_edge_and_nonedge_tables_match_the_certified_design`, `test_evidence_dag_orchestrator.py::test_stage_and_substage_order_is_exact` |
| `P1` authority echo coherence | 4 | `test_evidence_dag_authority.py` |
| `P2` generation identity | 4 | `test_evidence_dag_authority.py::test_generation_identity_is_derived_and_collision_fails_closed` |
| `P3a` render-input boundary | 5 | `test_evidence_dag_snapshot.py::test_p3a_fails_when_render_input_is_not_the_frozen_s1` |
| `P3b` write-root boundary | 5 | `test_evidence_dag_snapshot.py::test_p3b_fails_when_declared_root_disagrees_with_effective_root` |
| `P4` sign-time byte binding | 5 | `test_evidence_dag_snapshot.py::test_p4_fails_when_scratch_bytes_differ_from_s2` |
| `P5a` seal freeze | 8 | `test_evidence_dag_seal.py::test_p5a_fails_when_projection_member_diverges_from_commit_object` |
| `P5b` post-seal identity home | 8 | `test_evidence_dag_seal.py::test_p5b_requires_commit_tree_and_member_blob_ids` |
| `P6` verifier-derived measurement subject | 8, 15 | `test_evidence_dag_seal.py::test_measurement_subject_is_the_seal_commit_and_no_path_argument` |
| `P7` `B1` byte-exact on retained `S8` | 9 | `test_evidence_dag_s8.py::test_b1_hashes_exact_retained_bytes` |
| `P8` exact `S8` retention + parsed equality | 9 | `test_evidence_dag_s8.py::test_p8_requires_byte_exact_retention_and_separate_parsed_equality` |
| `P9` baseline application record | 9 | `test_evidence_dag_s8.py::test_p9_records_the_applied_b1_result` |
| `P10` entitlement key closure | 3 | `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |
| `P11` signing-identity derived-value drift | 5, 7 | `test_evidence_dag_projection.py::test_p11_fails_on_prebuild_declared_bundle_identifier_drift` |
| `P12` seal projection integrity (incl. −4/−6 all-zero) | 7 | `test_evidence_dag_projection.py` |
| `P13` privacy projection scan | 7 | `test_evidence_dag_projection.py::test_p13_flags_forbidden_personal_classes_in_declared_members` |
| `P14` reproducibility byte equality | 12 | `test_evidence_dag_results.py::test_p14_and_p15_encode_reproducibility_and_non_vacuity` |
| `P15` reproducibility non-vacuity | 12 | `test_evidence_dag_results.py::test_p14_and_p15_encode_reproducibility_and_non_vacuity` |
| `P16` result finalization order | 12 | `test_evidence_dag_results.py::test_p16_enforces_result_order_and_self_exclusion` |
| `P17` design-record record (per generation, independent) | 4, 12 | `test_evidence_dag_results.py::test_p17_requires_the_record_and_the_generations_own_acknowledgement` |
| `P18a`/`P18b`/`P18c` anchor equality/immutability/digest recording | 6 | `test_evidence_dag_anchor.py` |
| `P19` reference closure | 10 | `test_evidence_dag_references.py` |
| `P20` retention closure (Mode A/B, closed set, no third mode) | 11 | `test_evidence_dag_retention.py` |
| `P21` additive package | 13 | `test_evidence_dag_package.py` |
| `P22` Tier-1 aggregate | 14 | `test_evidence_dag_tier1_gate.py::test_p22_is_conjunction_of_18_capability_rows` |
| `P23` gate-coverage closure (non-recursive) | 14 | `test_evidence_dag_tier1_gate.py::test_p23_covers_every_machine_predicate_except_itself_including_p22` |
| `P24` envelope-reference acceptance | 5 | `test_evidence_dag_snapshot.py::test_p24_rejects_unknown_execution_mode_and_missing_target_safety_ref` |
| `P25` raw-discovery prohibition | 13 | `test_evidence_dag_package.py::test_p25_rejects_raw_discovery_digest_in_package_or_ledger` |
| `TABLE-VERIFICATION-CHECKS` `V-18` Class A + B | 11 | `test_evidence_dag_retention.py::test_v18_rejects_security_branch_selector_fields_and_graph_tokens`, `::test_v18_rejects_declared_selector_fields` |
| `TABLE-CODES` 29 codes, bijection with `P1…P25` | 1 | `test_evidence_dag_constants.py::test_predicate_and_code_registries_are_bijective` |
| `TABLE-TIER1-GATE` rows 1–18 | 14 | `test_evidence_dag_tier1_gate.py::test_spec_table_constants_registry_are_a_mechanical_bijection` |
| `TABLE-TIER1-GATE` row 19 (P22), row 20 (P23), row 21 (re-verification) | 14 | `test_evidence_dag_tier1_gate.py::test_tier1_rows_have_exact_18_1_1_1_shape` |
| `S7`→`S9`→`S13` topology and parent rules | 6, 8, 13 | `test_evidence_dag_package.py::test_package_parents_are_anchor_then_seal_and_adds_result_paths` |
| `B1` constant + `§8.4`/`§8.5`/`§10.2` semantics | 1, 3, 9 | `test_evidence_dag_constants.py::test_b1_constant_is_the_normative_value`, `test_evidence_dag_macho.py::test_code_directory_identity_is_the_sha256_of_the_directory_blob` |
| exact `S8` capture definition | 9 | `test_evidence_dag_s8.py::test_capture_is_exact_slice_plus_one_newline` |
| `parsed(S8) == parsed(EMBEDDED_ENTITLEMENT_PAYLOAD)` | 9 | `test_evidence_dag_s8.py::test_p8_requires_byte_exact_retention_and_separate_parsed_equality` |
| `NON_LOAD_BEARING` payload→`S8` transform | 9 | `test_evidence_dag_s8.py::test_non_load_bearing_helper_is_byte_preserving_and_not_consulted` |
| seven special slots incl. −4/−6 all-zero, supported-schema scoping | 1, 3, 7 | `test_evidence_dag_constants.py::test_special_slot_disposition_is_exhaustive`, `test_evidence_dag_macho.py::test_special_slot_digests_match_named_preimages`, `test_evidence_dag_projection.py::test_p12_fails_closed_when_unbound_slot_minus_four_is_non_zero` |
| §12.4/§12.5/§12.6 privacy rule; no CN/email/personal name/DR expression/standalone team id | 1, 7, 13 | `test_evidence_dag_projection.py::test_p13_flags_forbidden_personal_classes_in_declared_members`, `test_evidence_dag_package.py::test_p25_rejects_raw_discovery_digest_in_package_or_ledger` |
| §9.7 entitlement allowlist constants | 1, 3 | `test_evidence_dag_constants.py::test_entitlement_allowlists_match_the_governing_contract`, `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |
| §10.5 never-to-be-written sentences | 1 | `test_evidence_dag_constants.py::test_forbidden_personal_classes_and_claims_are_registered` |
| §16.2 two closure domains | Planning only (no runtime surface); recorded in the planning ledger | — |
| `TABLE-TIER1-GATE` capability: derive authority tuple | 4 | `test_evidence_dag_authority.py::test_authority_tuple_is_derived_from_repository_authority` |
| capability: frozen input passthrough | 5 | `test_evidence_dag_snapshot.py::test_s1_is_canonical_and_closed_over_the_renderer_effective_fields` |
| capability: generation identity separation | 4 | `test_evidence_dag_authority.py::test_generation_identity_is_derived_and_collision_fails_closed` |
| capability: sign-time byte binding | 5 | `test_evidence_dag_snapshot.py::test_p4_fails_when_scratch_bytes_differ_from_s2` |
| capability: `O_EXCL` destination + seal + identity home | 8 | `test_evidence_dag_seal.py` |
| capability: verifier measurement from `S9` | 8 | `test_evidence_dag_seal.py::test_measurement_subject_is_the_seal_commit_and_no_path_argument` |
| capability: exact `S8` retention and `B1` | 9 | `test_evidence_dag_s8.py` |
| capability: baseline application record | 9 | `test_evidence_dag_s8.py::test_p9_records_the_applied_b1_result` |
| capability: entitlement key closure | 3 | `test_evidence_dag_macho.py::test_entitlement_key_closure_against_the_declared_allowlist` |
| capability: canonical projection + elision digests + privacy scan | 7 | `test_evidence_dag_projection.py` |
| capability: reproducibility equality + non-vacuity | 12 | `test_evidence_dag_results.py` |
| capability: result order + manifest record | 12 | `test_evidence_dag_results.py::test_p16_enforces_result_order_and_self_exclusion` |
| capability: anchor equality/immutability/recording | 6 | `test_evidence_dag_anchor.py` |
| capability: reference resolution incl. commit objects | 10 | `test_evidence_dag_references.py::test_commit_and_tree_arm_resolves_from_the_object_database` |
| capability: package retention + additivity | 11, 13 | `test_evidence_dag_package.py`, `test_evidence_dag_retention.py` |
| capability: envelope-reference acceptance | 5 | `test_evidence_dag_snapshot.py::test_p24_rejects_unknown_execution_mode_and_missing_target_safety_ref` |
| capability: raw-discovery prohibition | 13 | `test_evidence_dag_package.py::test_p25_rejects_raw_discovery_digest_in_package_or_ledger` |
| capability: Tier-1 conjunction | 14 | `test_evidence_dag_tier1_gate.py::test_p22_is_conjunction_of_18_capability_rows` |
| capability: gate-coverage closure | 14 | `test_evidence_dag_tier1_gate.py::test_p23_covers_every_machine_predicate_except_itself_including_p22` |
| capability: `S9` later re-measurement | 14 | `test_evidence_dag_tier1_gate.py::test_row_21_reverifies_from_seal_bytes_without_codesign` |

---

## Task 1: Closed design constants and registries

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_constants.py`
- Test: `tests/gate0/unit/test_evidence_dag_constants.py`

**Interfaces:**
- Consumes: nothing (leaf module).
- Produces: `SATISFIED`, `FAILED`, `NOT_OBSERVED`; `PredicateResult`; `satisfied()`, `failed(code, detail=None)`, `not_observed(code, detail=None)`; `B1_S8_EXTRACTION_SHA256`; `MEASUREMENT_ONLY_DIGEST_KEYS`; `RETENTION_MODES`; `SPECIAL_SLOT_DISPOSITION`; `SUPPORTED_SEAL_SPECIAL_SLOTS`; `PROJECTION_MEMBER_NAMES`; `IDENTITY_MANIFEST_FIELDS`; `REFERENCE_CLASSES`; `RESOLUTION_ARMS`; `EVIDENCE_DAG_PREDICATE_IDS`; `PREDICATE_FAILURE_CODES`; `TIER1_ROWS`; `ENTITLEMENT_PERMITTED_KEYS`; `ENTITLEMENT_PROHIBITED_KEYS`; `FORBIDDEN_PERSONAL_CLASSES`; `PLACEHOLDER_TOKENS`; `FORBIDDEN_CLAIMS`; `NODE_IDS`; `STAGE_IDS`; `SUBSTAGE_IDS`; `SCRATCH_BUILD_ROOT_NAME`.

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


def test_forbidden_personal_classes_and_claims_are_registered():
    assert set(C.FORBIDDEN_PERSONAL_CLASSES) == {
        "EMAIL_ADDRESS", "CERTIFICATE_COMMON_NAME", "DESIGNATED_REQUIREMENT_EXPRESSION",
        "STANDALONE_TEAM_IDENTIFIER_FIELD", "PERSONAL_NAME_FIELD_KEY"}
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

# --- §12.4 P13/P25 closed personal-value class set (plan decision D4) ------------------------
FORBIDDEN_PERSONAL_CLASSES: dict[str, str] = {
    "EMAIL_ADDRESS": r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    "CERTIFICATE_COMMON_NAME": r"Apple\s+Development:\s*[^<\n\"]+",
    "DESIGNATED_REQUIREMENT_EXPRESSION": r"\bdesignated\s*=>\s*",
    "STANDALONE_TEAM_IDENTIFIER_FIELD": r"team_?identifier",
    "PERSONAL_NAME_FIELD_KEY": r"personal_?name",
}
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
- Produces: `GitError`; `GitObjectStore(repo_root: Path)` with `rev_parse(rev: str) -> str`, `exists(sha: str) -> bool`, `object_type(sha: str) -> str`, `parent_of(commit: str) -> str | None`, `tree_of(commit: str) -> str`, `list_tree(commit: str) -> dict[str, str]`, `blob_at(commit: str, path: str) -> GitBlobOID | None`, `read_bytes(commit: str, path: str) -> bytes`, `content_sha256(data: bytes) -> ContentSHA256`, `hash_blob(data: bytes) -> GitBlobOID`, `write_blob(data: bytes) -> GitBlobOID`, `create_tree(entries: Mapping[str, GitBlobOID]) -> GitTreeOID`, `create_commit(tree_sha: GitTreeOID, parents: Sequence[str], message: str, *, author: str = "gate0-evidence-dag") -> GitCommitOID`, `diff_name_status(left: str, right: str, *, diff_filter: str | None = None) -> dict[str, str]`, `ancestor_commits(commit: str) -> tuple[str, ...]`, `tracked_blob_ids(commit: str = "HEAD") -> dict[str, GitBlobOID]`. Domain aliases are NewType wrappers: ContentSHA256, GitBlobOID, GitTreeOID, GitCommitOID.

- [ ] **Step 1: Write the failing test**

```python
"""Git object plumbing for the Evidence-DAG (read + create, never destructive)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_git import GitError, GitObjectStore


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

    # -- create (new objects only) -----------------------------------------------------------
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

## Task 4: Verifier-derived authority tuple, echo coherence, generation identity

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_authority.py`
- Test: `tests/gate0/unit/test_evidence_dag_authority.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`, `macos_stage_b_evidence_constants`
  (`AUTHORITY_PATHS`, `failed`, `satisfied`, `PredicateResult`).
- Produces: `AuthorityTuple` dataclass (`base_controller_commit`, `applicable_spec_blob`,
  `applicable_plan_blob`, `design_record_blob`, `decision_record_id`, `generation_ordinal`,
  `generation_identity`) with `as_dict()`; `DESIGN_DECISION_RECORD_ID`; `derive_generation_ordinal(store, evaluation_commit) -> int`; `derive_generation_identity(authority, ordinal) -> str`; `derive_authority(store, base_commit, *, ancestry_commit) -> AuthorityTuple`; `evaluate_p1(store, base_commit, s3_echo, *, ancestry_commit) -> PredicateResult`; `evaluate_p2(store, authority, ancestry_commit) -> PredicateResult`; `resolve_design_record_digest(store, base_commit) -> str`. One ordinal routine owns both production and verification.

- [ ] **Step 1: Write the failing test**

```python
"""Verifier-derived authority tuple, S3 echo coherence (P1), generation identity (P2)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_authority import (
    DESIGN_DECISION_RECORD_ID, derive_authority, derive_generation_identity,
    evaluate_p1, evaluate_p2, resolve_design_record_digest,
)
from gate0.feasibility.macos_stage_b_evidence_constants import AUTHORITY_PATHS
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore


@pytest.fixture
def authority_repo(tmp_path: Path) -> GitObjectStore:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    for key, path in AUTHORITY_PATHS.items():
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"{key}\n", encoding="utf-8")
    (repo / "README.md").write_text("root\n", encoding="utf-8")
    return GitObjectStore(repo)


def _commit(store: GitObjectStore, message: str, parents: tuple[str, ...] = ()) -> str:
    entries = {p.relative_to(store.repo_root).as_posix(): store.write_blob(p.read_bytes())
               for p in store.repo_root.rglob("*") if p.is_file() and ".git" not in p.parts}
    return store.create_commit(store.create_tree(entries), parents, message)


def test_authority_tuple_is_derived_from_repository_authority(authority_repo: GitObjectStore):
    head = _commit(authority_repo, "root")
    authority = derive_authority(authority_repo, head, ancestry_commit=head)
    assert authority.base_controller_commit == head
    assert authority.applicable_spec_blob == authority_repo.blob_at(
        head, AUTHORITY_PATHS["evidence_dag_spec"])
    assert authority.applicable_plan_blob == authority_repo.blob_at(head, AUTHORITY_PATHS["rev9_plan"])
    assert authority.design_record_blob == authority_repo.blob_at(head, AUTHORITY_PATHS["design_record"])
    assert authority.decision_record_id == DESIGN_DECISION_RECORD_ID
    assert authority.generation_ordinal == 1
    assert len(authority.generation_identity) == 64


def test_generation_identity_is_derived_and_collision_fails_closed(authority_repo: GitObjectStore):
    head = _commit(authority_repo, "root")
    authority = derive_authority(authority_repo, head, ancestry_commit=head)
    assert derive_generation_identity(authority, authority.generation_ordinal) == authority.generation_identity
    # A second generation whose S10 records the first identity must get ordinal 2.
    manifest = authority_repo.write_blob(
        b'{"generation_identity":"' + authority.generation_identity.encode() + b'"}')
    tree = authority_repo.create_tree({**authority_repo.list_tree(head),
                                       "S10/result-manifest.json": manifest})
    second = authority_repo.create_commit(tree, (head,), "second")
    later = derive_authority(authority_repo, head, ancestry_commit=second)
    assert later.generation_ordinal == 2
    assert evaluate_p2(authority_repo, later, second)[0] == "SATISFIED"
    # Reusing the first generation authority against altered ancestry must fail closed.
    assert evaluate_p2(authority_repo, authority, second)[2] == "GENERATION_IDENTITY_COLLISION"


def test_p1_fails_closed_on_any_divergent_echo(authority_repo: GitObjectStore):
    head = _commit(authority_repo, "root")
    authority = derive_authority(authority_repo, head, ancestry_commit=head)
    good = authority.as_dict()
    assert evaluate_p1(authority_repo, head, good, ancestry_commit=head) == ("SATISFIED", None, None)
    for field in ("base_controller_commit", "applicable_spec_blob", "applicable_plan_blob",
                  "design_record_blob", "generation_identity"):
        divergent = {**good, field: "0" * 64}
        status, _detail, code = evaluate_p1(authority_repo, head, divergent, ancestry_commit=head)
        assert (status, code) == ("FAILED", "AUTHORITY_ECHO_MISMATCH")


def test_design_record_digest_is_the_blob_bytes_digest(authority_repo: GitObjectStore):
    head = _commit(authority_repo, "root")
    blob = authority_repo.blob_at(head, AUTHORITY_PATHS["design_record"])
    assert resolve_design_record_digest(authority_repo, head) == blob
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_authority.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""Verifier-derived authority values, producer-echo coherence, generation identity.

Nothing here is producer-authored.  ``S3`` may only echo what this module derives, and any
mismatch fails closed with ``AUTHORITY_ECHO_MISMATCH`` (§7.1/§7.3, P1).  There is no branch
selector and no owner-ruling machinery (§2.2, DR-9).
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

from gate0.canonical_json import canonical_bytes
from gate0.feasibility.macos_stage_b_evidence_constants import (
    AUTHORITY_PATHS, PredicateResult, failed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore

DESIGN_DECISION_RECORD_ID = "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20"

GENERATION_IDENTITY_TERMS = ("base_controller_commit", "applicable_spec_blob",
                             "applicable_plan_blob", "generation_ordinal")


@dataclass(frozen=True)
class AuthorityTuple:
    base_controller_commit: str
    applicable_spec_blob: str
    applicable_plan_blob: str
    design_record_blob: str
    decision_record_id: str
    generation_ordinal: int
    generation_identity: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _resolve(store: GitObjectStore, commit: str, path: str) -> str:
    blob = store.blob_at(commit, path)
    if blob is None:
        raise ValueError(f"AUTHORITY_PATH_UNRESOLVED:{path}")
    return blob


def resolve_design_record_digest(store: GitObjectStore, base_commit: str) -> str:
    return _resolve(store, base_commit, AUTHORITY_PATHS["design_record"])


def _recorded_generation_identities(store: GitObjectStore, ancestry_commit: str) -> set[str]:
    """Distinct generation identities recorded in committed S10 artifacts reachable from the
    evaluation point's anchor (plan decision D2)."""
    found: set[str] = set()
    for commit in store.ancestor_commits(ancestry_commit):
        for path, _blob in store.list_tree(commit).items():
            if not path.endswith("result-manifest.json"):
                continue
            try:
                payload = json.loads(store.read_bytes(commit, path))
            except (ValueError, TypeError):
                continue
            value = payload.get("generation_identity") if isinstance(payload, Mapping) else None
            if isinstance(value, str):
                found.add(value)
    return found


def derive_generation_ordinal(store: GitObjectStore, evaluation_commit: str) -> int:
    return 1 + len(_recorded_generation_identities(store, evaluation_commit))


def derive_generation_identity(authority: AuthorityTuple, ordinal: int) -> str:
    import hashlib
    terms = [authority.base_controller_commit, authority.applicable_spec_blob,
             authority.applicable_plan_blob, ordinal]
    return hashlib.sha256(canonical_bytes(terms)).hexdigest()


def derive_authority(store: GitObjectStore, base_commit: str, *,
                     ancestry_commit: str) -> AuthorityTuple:
    resolved = store.rev_parse(base_commit)
    ordinal = derive_generation_ordinal(store, ancestry_commit)
    draft = AuthorityTuple(
        base_controller_commit=resolved,
        applicable_spec_blob=_resolve(store, resolved, AUTHORITY_PATHS["evidence_dag_spec"]),
        applicable_plan_blob=_resolve(store, resolved, AUTHORITY_PATHS["rev9_plan"]),
        design_record_blob=_resolve(store, resolved, AUTHORITY_PATHS["design_record"]),
        decision_record_id=DESIGN_DECISION_RECORD_ID,
        generation_ordinal=ordinal,
        generation_identity="")
    return AuthorityTuple(**{**draft.as_dict(),
                             "generation_identity": derive_generation_identity(draft, ordinal)})


def evaluate_p1(store: GitObjectStore, base_commit: str,
                s3_echo: Mapping[str, Any], *, ancestry_commit: str) -> PredicateResult:
    derived = derive_authority(store, base_commit, ancestry_commit=ancestry_commit).as_dict()
    for field, expected in derived.items():
        if s3_echo.get(field) != expected:
            return failed("AUTHORITY_ECHO_MISMATCH", f"{field} differs from the verifier-derived value")
    return satisfied()


def evaluate_p2(store: GitObjectStore, authority: AuthorityTuple,
                ancestry_commit: str) -> PredicateResult:
    ordinal = derive_generation_ordinal(store, ancestry_commit)
    if authority.generation_ordinal != ordinal:
        return failed("GENERATION_IDENTITY_COLLISION", "generation ordinal differs from verifier derivation")
    expected = derive_generation_identity(authority, ordinal)
    if authority.generation_identity != expected:
        return failed("GENERATION_IDENTITY_COLLISION", "generation identity differs from verifier derivation")
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_authority.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_authority.py \
        tests/gate0/unit/test_evidence_dag_authority.py
git commit -m "feat(evidence-dag): add verifier-derived authority tuple, P1 echo coherence, P2 identity"
```

---

## Task 5: Pre-build snapshot `S1`…`S4` (P3a, P3b, P4, P24)

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_snapshot.py`
- Test: `tests/gate0/unit/test_evidence_dag_snapshot.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_constants`; `gate0.canonical_json.canonical_text`;
  `gate0.feasibility.macos_stage_b_v3_schema.EXECUTION_MODES` (the governing closed vocabulary).
- Produces: `S1_ROOT_KEYS`, `S1_DEPENDENCY_LIST_KEYS`, `S1_WRITE_ROOT_KEY`, `S1_FIELDS`;
  `ANCHOR_MEMBER_PATHS`; `SnapshotError`; `canonical_snapshot_bytes(value) -> bytes`;
  `build_s1(discovery: Mapping[str, Any]) -> bytes`; `render_s2(s1_bytes: bytes, renderer: Callable[[Mapping[str, Any], str], Mapping[str, Any]]) -> bytes`;
  `build_s3(*, argv, declared_output_root, provenance_token, execution_mode, target_safety_validation_ref, authority_echo) -> bytes`;
  `build_s4(*, bundle_identifier, signing_policy) -> bytes`; `parse_s1(bytes) -> dict`;
  `effective_write_root(s1_bytes: bytes) -> str`; `evaluate_p3a(frozen_s1: bytes, render_input_used: bytes) -> PredicateResult`;
  `evaluate_p3b(s3_bytes: bytes, effective_root: str) -> PredicateResult`;
  `evaluate_p4(scratch_signing_bytes: bytes, s2_bytes: bytes) -> PredicateResult`;
  `evaluate_p24(s3_bytes: bytes) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""S1..S4 pre-build snapshot and P3a/P3b/P4/P24."""
from __future__ import annotations

import json
import plistlib

from gate0.feasibility.macos_stage_b_evidence_snapshot import (
    ANCHOR_MEMBER_PATHS, S1_FIELDS, SnapshotError, build_s1, build_s3, build_s4,
    canonical_snapshot_bytes, effective_write_root, evaluate_p3a, evaluate_p3b, evaluate_p4,
    evaluate_p24, render_s2,
)

AUTHORITY_ECHO = {
    "base_controller_commit": "a" * 40, "applicable_spec_blob": "b" * 40,
    "applicable_plan_blob": "c" * 40, "design_record_blob": "d" * 40,
    "decision_record_id": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
    "generation_ordinal": 1, "generation_identity": "e" * 64}


def _discovery(root="/tmp/gate0"):
    return {
        "roots": {"worktree": f"{root}", "worktree_src": f"{root}/src", "python": f"{root}/py",
                  "python_runtime": f"{root}/pyrt", "model": f"{root}/model",
                  "synthetic": f"{root}/syn", "ffmpeg": f"{root}/ffmpeg",
                  "ffprobe": f"{root}/ffprobe", "output": f"{root}/out"},
        "tool_dependency_roots": [f"{root}/tool-dep"],
        "python_dependency_roots": [f"{root}/py-dep"]}


def test_s1_is_canonical_and_closed_over_the_renderer_effective_fields():
    raw = build_s1(_discovery())
    text = raw.decode("utf-8")
    assert text.endswith("\n") and not text.endswith("\n\n")
    payload = json.loads(text)
    assert set(payload) == set(S1_FIELDS)
    assert text == canonical_snapshot_bytes(payload).decode("utf-8")
    assert effective_write_root(raw) == "/tmp/gate0/out"


def test_s1_rejects_unresolved_or_tilde_bearing_values():
    bad = _discovery()
    bad["roots"]["model"] = "~/models"
    try:
        build_s1(bad)
    except SnapshotError as exc:
        assert "UNRESOLVED_PATH" in str(exc)
    else:
        raise AssertionError("unresolved path accepted")


def test_render_s2_is_deterministic_and_plist_canonical():
    def renderer(discovery: dict, output_root: str) -> dict:
        return {"com.apple.security.app-sandbox": True,
                "com.apple.security.temporary-exception.files.absolute-path.read-write":
                    [output_root + "/"]}
    s1 = build_s1(_discovery())
    first, second = render_s2(s1, renderer), render_s2(s1, renderer)
    assert first == second
    assert plistlib.loads(first)["com.apple.security.app-sandbox"] is True


def test_anchor_member_paths_are_exactly_the_four_inputs():
    assert ANCHOR_MEMBER_PATHS == {
        "S1": "inputs/S1.render-input.json", "S2": "inputs/S2.entitlements.plist",
        "S3": "inputs/S3.run-config.json", "S4": "inputs/S4.source-identity.json"}


def test_p3a_fails_when_render_input_is_not_the_frozen_s1():
    s1 = build_s1(_discovery())
    assert evaluate_p3a(s1, s1) == ("SATISFIED", None, None)
    status, _detail, code = evaluate_p3a(s1, build_s1(_discovery("/tmp/other")))
    assert (status, code) == ("FAILED", "RENDER_INPUT_NOT_FROZEN")


def test_p3b_fails_when_declared_root_disagrees_with_effective_root():
    s3 = build_s3(argv=("--output-root", "/tmp/gate0/out"), declared_output_root="/tmp/gate0/out",
                  provenance_token="DECLARED_OUTPUT_ROOT", execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                  target_safety_validation_ref="target-safety.json", authority_echo=AUTHORITY_ECHO)
    assert evaluate_p3b(s3, "/tmp/gate0/out") == ("SATISFIED", None, None)
    status, _detail, code = evaluate_p3b(s3, "/tmp/elsewhere")
    assert (status, code) == ("FAILED", "OUTPUT_ROOT_AMBIGUOUS")


def test_p4_fails_when_scratch_bytes_differ_from_s2():
    s2 = b"<plist/>"
    assert evaluate_p4(s2, s2) == ("SATISFIED", None, None)
    status, _detail, code = evaluate_p4(b"<plist>other</plist>", s2)
    assert (status, code) == ("FAILED", "SIGNING_ENTITLEMENTS_NOT_FROZEN")


def test_p24_rejects_unknown_execution_mode_and_missing_target_safety_ref():
    good = build_s3(argv=(), declared_output_root="/tmp/gate0/out",
                    provenance_token="DECLARED_OUTPUT_ROOT",
                    execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                    target_safety_validation_ref="ts.json", authority_echo=AUTHORITY_ECHO)
    assert evaluate_p24(good) == ("SATISFIED", None, None)
    for mutate in ({"execution_mode": "SOMETHING_ELSE"}, {"target_safety_validation_ref": ""}):
        broken = json.loads(good)
        broken.update(mutate)
        status, _detail, code = evaluate_p24(canonical_snapshot_bytes(broken))
        assert (status, code) == ("FAILED", "ENVELOPE_REFERENCE_NOT_ACCEPTED")


def test_s3_records_the_authority_echo_and_s4_carries_only_prebuild_values():
    s3 = json.loads(build_s3(argv=("--a",), declared_output_root="/tmp/gate0/out",
                             provenance_token="DECLARED_OUTPUT_ROOT",
                             execution_mode="STAGE_B_NETWORK_EVIDENCE_ONLY",
                             target_safety_validation_ref="ts.json", authority_echo=AUTHORITY_ECHO))
    assert s3["authority_echo"] == AUTHORITY_ECHO
    s4 = json.loads(build_s4(bundle_identifier="org.example.app",
                             signing_policy={"identity_class": "APPLE_DEVELOPMENT"}))
    assert set(s4) == {"bundle_identifier", "signing_policy"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_snapshot.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""Pre-build snapshot: S1 render input, S2 rendered entitlements, S3 run config, S4 source identity.

S1 is the renderer-effective field set only (§12.2); every path value is already resolved
absolute.  S3 carries producer-authored argv, the declared output root and provenance token, and
``execution_mode``; everything else in S3 is an echo of verifier-derived authority.  S4 carries
pre-build declared values only -- no post-build value may appear in it (§12.4, P11).
"""
from __future__ import annotations

import json
import plistlib
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from gate0.canonical_json import canonical_text
from gate0.feasibility.macos_stage_b_evidence_constants import PredicateResult, failed, satisfied
from gate0.feasibility.macos_stage_b_v3_schema import EXECUTION_MODES

S1_ROOT_KEYS = ("roots.worktree", "roots.worktree_src", "roots.python", "roots.python_runtime",
                "roots.model", "roots.synthetic", "roots.ffmpeg", "roots.ffprobe")
S1_DEPENDENCY_LIST_KEYS = ("tool_dependency_roots", "python_dependency_roots")
S1_WRITE_ROOT_KEY = "roots.output"
S1_FIELDS = S1_ROOT_KEYS + S1_DEPENDENCY_LIST_KEYS + (S1_WRITE_ROOT_KEY,)

ANCHOR_MEMBER_PATHS = {"S1": "inputs/S1.render-input.json", "S2": "inputs/S2.entitlements.plist",
                       "S3": "inputs/S3.run-config.json", "S4": "inputs/S4.source-identity.json"}


class SnapshotError(ValueError):
    """Raised when a snapshot cannot be built from the values presented."""


def canonical_snapshot_bytes(value: Any) -> bytes:
    return canonical_text(value).encode("utf-8")


def _resolved(value: str, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise SnapshotError(f"MISSING_PATH:{label}")
    if value.startswith("~") or "$" in value or not value.startswith("/"):
        raise SnapshotError(f"UNRESOLVED_PATH:{label}")
    return value


def build_s1(discovery: Mapping[str, Any]) -> bytes:
    roots = discovery.get("roots") or {}
    payload: dict[str, Any] = {}
    for key in S1_ROOT_KEYS:
        field = key.split(".", 1)[1]
        payload[key] = _resolved(roots.get(field), key)
    for key in S1_DEPENDENCY_LIST_KEYS:
        entries = discovery.get(key) or []
        payload[key] = [_resolved(entry, key) for entry in entries]
    payload[S1_WRITE_ROOT_KEY] = _resolved(roots.get("output"), S1_WRITE_ROOT_KEY)
    return canonical_snapshot_bytes(payload)


def parse_s1(s1_bytes: bytes) -> dict[str, Any]:
    payload = json.loads(s1_bytes.decode("utf-8"))
    if set(payload) != set(S1_FIELDS):
        raise SnapshotError("S1_NOT_CLOSED_OVER_THE_RENDERER_FIELD_SET")
    return payload


def effective_write_root(s1_bytes: bytes) -> str:
    return parse_s1(s1_bytes)[S1_WRITE_ROOT_KEY]


def render_s2(s1_bytes: bytes,
              renderer: Callable[[Mapping[str, Any], str], Mapping[str, Any]]) -> bytes:
    payload = parse_s1(s1_bytes)
    discovery = {"roots": {key.split(".", 1)[1]: payload[key] for key in S1_ROOT_KEYS},
                 "tool_dependency_roots": payload["tool_dependency_roots"],
                 "python_dependency_roots": payload["python_dependency_roots"]}
    rendered = renderer(discovery, payload[S1_WRITE_ROOT_KEY])
    return plistlib.dumps(dict(rendered), sort_keys=True)


def build_s3(*, argv: Sequence[str], declared_output_root: str, provenance_token: str,
             execution_mode: str, target_safety_validation_ref: str,
             authority_echo: Mapping[str, Any]) -> bytes:
    return canonical_snapshot_bytes({
        "argv": list(argv),
        "declared_output_root": _resolved(declared_output_root, "declared_output_root"),
        "output_root_provenance": provenance_token,
        "execution_mode": execution_mode,
        "target_safety_validation_ref": target_safety_validation_ref,
        "authority_echo": dict(authority_echo)})


def build_s4(*, bundle_identifier: str, signing_policy: Mapping[str, Any]) -> bytes:
    return canonical_snapshot_bytes({"bundle_identifier": bundle_identifier,
                                     "signing_policy": dict(signing_policy)})


def evaluate_p3a(frozen_s1: bytes, render_input_used: bytes) -> PredicateResult:
    if frozen_s1 != render_input_used:
        return failed("RENDER_INPUT_NOT_FROZEN", "render input is not the frozen S1")
    return satisfied()


def evaluate_p3b(s3_bytes: bytes, effective_root: str) -> PredicateResult:
    declared = json.loads(s3_bytes.decode("utf-8")).get("declared_output_root")
    if declared != effective_root:
        return failed("OUTPUT_ROOT_AMBIGUOUS", "declared root disagrees with the effective root")
    return satisfied()


def evaluate_p4(scratch_signing_bytes: bytes, s2_bytes: bytes) -> PredicateResult:
    if scratch_signing_bytes != s2_bytes:
        return failed("SIGNING_ENTITLEMENTS_NOT_FROZEN", "scratch bytes differ from S2")
    return satisfied()


def evaluate_p24(s3_bytes: bytes) -> PredicateResult:
    payload = json.loads(s3_bytes.decode("utf-8"))
    if payload.get("execution_mode") not in EXECUTION_MODES:
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", "execution_mode not accepted by the envelope")
    if not payload.get("target_safety_validation_ref"):
        return failed("ENVELOPE_REFERENCE_NOT_ACCEPTED", "target_safety_validation_ref absent")
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_snapshot.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_snapshot.py \
        tests/gate0/unit/test_evidence_dag_snapshot.py
git commit -m "feat(evidence-dag): add S1..S4 pre-build snapshot with P3a/P3b/P4/P24"
```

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

## Task 7: Seal projection, `identity.json`, `P12`/`P13`/`P11`

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_projection.py`
- Test: `tests/gate0/unit/test_evidence_dag_projection.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_macho` (`SignedExecutableImage`, `sha256_hex`);
  `macos_stage_b_evidence_constants` (`PROJECTION_MEMBER_NAMES`, `IDENTITY_MANIFEST_FIELDS`,
  `SPECIAL_SLOT_DISPOSITION`, `BOUND_RETAINED_SLOTS`, `BOUND_ELIDED_SLOT`, `UNBOUND_SPECIAL_SLOTS`,
  `FORBIDDEN_PERSONAL_CLASSES`, `FORBIDDEN_FIELD_TOKENS`, `failed`, `satisfied`).
- Produces: `BUNDLE_MEMBER_PATHS`; `SUPERBLOB_INDEX_BYTES`; `ProjectionMember` dataclass
  (`member_name`, `slot`, `kind`, `blob_bytes`, `digest`, `bundle_path`); `SealProjection` dataclass
  (`members`, `code_region`, `superblob_index`, `code_directory`, `elided_digests`, `unbound_state`);
  `ProjectionError`; `build_projection(image, *, code_region, bundle_members) -> SealProjection`;
  `build_identity_manifest(projection, *, authority_tuple, parent_commit) -> dict[str, Any]`;
  `manifest_bytes(manifest) -> bytes`; `evaluate_p12(projection, image) -> PredicateResult`;
  `evaluate_p13(projection, identity_json: bytes) -> PredicateResult`; `evaluate_p11(s4_bytes, image) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""Seal projection, closed identity.json manifest, P12/P13/P11."""
from __future__ import annotations

import json
from dataclasses import replace

import pytest

from gate0.feasibility.macos_stage_b_evidence_projection import (
    BUNDLE_MEMBER_PATHS, ProjectionError, build_identity_manifest, build_projection,
    evaluate_p11, evaluate_p12, evaluate_p13, manifest_bytes,
)
from gate0.feasibility.macos_stage_b_evidence_constants import PROJECTION_MEMBER_NAMES
from gate0.feasibility.macos_stage_b_evidence_macho import parse_signed_executable_bytes

AUTHORITY = {"base_controller_commit": "a" * 40, "applicable_spec_blob": "b" * 40,
             "applicable_plan_blob": "c" * 40, "design_record_blob": "d" * 40,
             "decision_record_id": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
             "generation_ordinal": 1, "generation_identity": "e" * 64}
def _blob(magic: str, payload: bytes) -> bytes:
    return bytes.fromhex(magic) + (8 + len(payload)).to_bytes(4, "big") + payload


REQUIREMENTS_BLOB = _blob("fade0c01", b"requirements-bytes")
ENTITLEMENTS_BLOB = _blob("fade7171", b"<plist>ent</plist>")
DER_ENTITLEMENTS_BLOB = _blob("fade7172", b"der-bytes")


def _slots():
    return {-1: b"info-plist", -2: REQUIREMENTS_BLOB, -3: b"code-resources",
            -5: ENTITLEMENTS_BLOB, -7: DER_ENTITLEMENTS_BLOB, -4: b"", -6: b""}


def _image(signed_image_builder, **kwargs):
    data = signed_image_builder(special_slots=_slots(), **kwargs)
    return data, parse_signed_executable_bytes(data)


def _bundle():
    return {"Info.plist": b"info-plist", "CodeResources": b"code-resources"}


def test_projection_retains_and_elides_exactly_the_designed_members(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    kinds = {member.slot: member.kind for member in projection.members}
    assert kinds[-1] == kinds[-3] == kinds[-5] == kinds[-7] == "RETAINED_OBJECT"
    assert kinds[-2] == "ELIDED_WITH_DIGEST"
    assert projection.elided_digests["requirements_blob_sha256"] == image.special_slot_digests[-2]
    assert projection.unbound_state == {-4: "ALL_ZERO", -6: "ALL_ZERO"}
    assert set(projection.member_names()) == set(PROJECTION_MEMBER_NAMES) - {"identity.json"}


def test_p12_holds_for_the_supported_schema(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    assert evaluate_p12(projection, image) == ("SATISFIED", None, None)


def test_p12_fails_closed_when_unbound_slot_minus_four_is_non_zero(signed_image_builder):
    data, image = _image(signed_image_builder, unbound_nonzero=True)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    status, detail, code = evaluate_p12(projection, image)
    assert (status, code) == ("FAILED", "SEAL_PROJECTION_ELISION_INVALID")
    assert "-4" in (detail or "")


def test_unbound_slot_state_cannot_reference_a_preimage(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    for slot in (-4, -6):
        assert projection.unbound_state[slot] == "ALL_ZERO"
        assert all(member.slot != slot for member in projection.members)
        assert member.bundle_path is None


def test_identity_manifest_is_closed_and_excludes_self_identity(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    manifest = build_identity_manifest(projection, authority_tuple=AUTHORITY,
                                       bundle_identifier=image.fields.identifier,
                                       parent_commit="f" * 40)
    assert set(manifest) == {"code_directory_identity_class", "code_limit", "page_size",
                             "bound_special_slot_digests", "unbound_special_slot_state",
                             "elided_blob_digests", "bundle_identifier", "authority_tuple",
                             "parent_commit", "projection_paths"}
    assert manifest["bundle_identifier"] == image.fields.identifier
    assert manifest["unbound_special_slot_state"] == {"-4": "ALL_ZERO", "-6": "ALL_ZERO"}
    assert set(manifest["bound_special_slot_digests"]) == {"-1", "-3", "-5", "-7"}
    assert set(manifest["elided_blob_digests"]) == {"requirements_blob_sha256",
                                                    "cms_signature_blob_sha256"}
    assert manifest_bytes(manifest).endswith(b"\n")
    assert json.loads(manifest_bytes(manifest))["parent_commit"] == "f" * 40


def test_identity_manifest_rejects_unknown_and_selector_fields(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    for injected in ({"retention_mode": "RETAINED_OBJECT"}, {"extra": 1}):
        with pytest.raises(ProjectionError) as excinfo:
            build_identity_manifest(projection, authority_tuple=AUTHORITY,
                                    bundle_identifier=image.fields.identifier,
                                    parent_commit="f" * 40, extra_fields=injected)
        assert "IDENTITY_MANIFEST_FIELD_SET_VIOLATION" in str(excinfo.value)


def test_p13_flags_forbidden_personal_classes_in_declared_members(signed_image_builder):
    data, image = _image(signed_image_builder)
    clean = build_projection(image, code_region=data[:image.fields.code_limit],
                             bundle_members=_bundle())
    assert evaluate_p13(clean, b'{"projection":"clean"}\n') == ("SATISFIED", None, None)
    tainted = build_projection(image, code_region=data[:image.fields.code_limit],
                               bundle_members={**_bundle(),
                                               "Info.plist": b"Apple Development: a.person@example.com"})
    status, _detail, code = evaluate_p13(tainted, b'{"projection":"tainted"}\n')
    assert (status, code) == ("FAILED", "SEAL_PROJECTION_PRIVACY_VIOLATION")


def test_p13_does_not_scan_the_opaque_code_directory(signed_image_builder):
    data, image = _image(signed_image_builder)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members=_bundle())
    members = tuple(
        replace(member, blob_bytes=member.blob_bytes + b"personal_name=OPAQUE_BINARY")
        if member.member_name == "CodeDirectory.bin" else member
        for member in projection.members)
    opaque = replace(projection, members=members,
                     code_directory=projection.code_directory + b"personal_name=OPAQUE_BINARY")
    assert evaluate_p13(opaque, b'{"projection":"opaque-test"}\n') == ("SATISFIED", None, None)


def test_p11_fails_on_prebuild_declared_bundle_identifier_drift(signed_image_builder):
    data, image = _image(signed_image_builder)
    good = json.dumps({"bundle_identifier": image.fields.identifier,
                       "signing_policy": {"identity_class": "APPLE_DEVELOPMENT"}}).encode()
    bad = json.dumps({"bundle_identifier": "org.example.other",
                      "signing_policy": {"identity_class": "APPLE_DEVELOPMENT"}}).encode()
    assert evaluate_p11(good, image) == ("SATISFIED", None, None)
    status, _detail, code = evaluate_p11(bad, image)
    assert (status, code) == ("FAILED", "SIGNING_IDENTITY_DRIFT")
```

Additional required RED cases:

~~~python
def test_p13_scans_identity_json_and_ignores_opaque_code_directory(signed_image_builder):
    image = parse_signed_executable_bytes(signed_image_builder(special_slots=_slots()))
    projection = build_projection(image, code_region=b"personal_name=OPAQUE",
                                  bundle_members={"Info.plist": b"<plist/>",
                                                  "CodeResources": b"<plist/>"})
    assert evaluate_p13(projection, b'{"projection":"clean"}\n')[0] == "SATISFIED"
    assert evaluate_p13(projection, b'{"personal_name":"Ada"}\n')[2] == (
        "SEAL_PROJECTION_PRIVACY_VIOLATION")

def test_unbound_entries_are_explicit_and_have_no_preimage(signed_image_builder):
    image = parse_signed_executable_bytes(signed_image_builder(special_slots=_slots()))
    projection = build_projection(image, code_region=b"x",
                                  bundle_members={"Info.plist": b"<plist/>",
                                                  "CodeResources": b"<plist/>"})
    assert projection.unbound_state == {-4: "ALL_ZERO", -6: "ALL_ZERO"}
    assert all(m.slot not in (-4, -6) for m in projection.members)
~~~

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_projection.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""The privacy-reduced seal projection and its closed identity.json manifest (§8.2/§8.3/§8.7).

Retained byte-exact: the code region, Info.plist, CodeResources, the superblob structural index,
the CodeDirectory, the Entitlements blob and the DER-Entitlements blob.  Elided with digest: the
Requirements blob (special slot -2) and the CMS-Signature blob.  Unbound: slots -4 and -6, recorded
as all-zero structural state and outside P20's evidence-value domain.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from gate0.canonical_json import canonical_text
from gate0.feasibility.macos_stage_b_evidence_constants import (
    BOUND_ELIDED_SLOT, BOUND_RETAINED_SLOTS, FORBIDDEN_FIELD_TOKENS, FORBIDDEN_PERSONAL_CLASSES,
    IDENTITY_MANIFEST_FIELDS, PROJECTION_MEMBER_NAMES, SPECIAL_SLOT_DISPOSITION,
    UNBOUND_SPECIAL_SLOTS, PredicateResult, failed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_macho import SignedExecutableImage, sha256_hex

BUNDLE_MEMBER_PATHS = {"Info.plist": "Contents/Info.plist",
                       "CodeResources": "Contents/_CodeSignature/CodeResources"}
SUPERBLOB_INDEX_BYTES = 12 + 8 * 5
MEMBER_FILE_NAMES = {"code_region": "code-region.bin", "Info.plist": "Info.plist",
                     "CodeResources": "CodeResources", "superblob_index": "superblob-index.bin",
                     "code_directory": "CodeDirectory.bin",
                     "Entitlements": "Entitlements.blob", "DER-Entitlements": "DER-Entitlements.blob",
                     "identity.json": "identity.json"}
_ELIDED_SLOT_KEYS = {BOUND_ELIDED_SLOT: "requirements_blob_sha256"}
_CMS_KEY = "cms_signature_blob_sha256"


class ProjectionError(ValueError):
    """Raised when the projection or its manifest would violate the closed design."""


@dataclass(frozen=True)
class ProjectionMember:
    member_name: str
    slot: int | None
    kind: str
    blob_bytes: bytes | None = None
    digest: str | None = None
    bundle_path: str | None = None


@dataclass(frozen=True)
class SealProjection:
    members: tuple[ProjectionMember, ...]
    code_region: bytes
    superblob_index: bytes
    code_directory: bytes
    elided_digests: dict[str, str] = field(default_factory=dict)
    unbound_state: dict[int, str] = field(default_factory=dict)  # exactly {-4: ALL_ZERO, -6: ALL_ZERO} for a valid supported projection

    def member_names(self) -> tuple[str, ...]:
        return tuple(member.member_name for member in self.members)


def build_projection(image: SignedExecutableImage, *, code_region: bytes,
                     bundle_members: Mapping[str, bytes]) -> SealProjection:
    missing = [name for name in BUNDLE_MEMBER_PATHS if name not in bundle_members]
    if missing:
        raise ProjectionError(f"BUNDLE_MEMBER_MISSING:{missing}")
    members = [
        ProjectionMember(MEMBER_FILE_NAMES["code_region"], None, "RETAINED_OBJECT",
                         blob_bytes=code_region),
        ProjectionMember(MEMBER_FILE_NAMES["Info.plist"], -1, "RETAINED_OBJECT",
                         blob_bytes=bundle_members["Info.plist"],
                         bundle_path=BUNDLE_MEMBER_PATHS["Info.plist"]),
        ProjectionMember(MEMBER_FILE_NAMES["CodeResources"], -3, "RETAINED_OBJECT",
                         blob_bytes=bundle_members["CodeResources"],
                         bundle_path=BUNDLE_MEMBER_PATHS["CodeResources"]),
        ProjectionMember(MEMBER_FILE_NAMES["superblob_index"], None, "RETAINED_OBJECT",
                         blob_bytes=image.superblob_bytes[:SUPERBLOB_INDEX_BYTES]),
        ProjectionMember(MEMBER_FILE_NAMES["code_directory"], None, "RETAINED_OBJECT",
                         blob_bytes=image.code_directory_bytes),
        ProjectionMember(MEMBER_FILE_NAMES["Entitlements"], -5, "RETAINED_OBJECT",
                         blob_bytes=image.members[0x5]),
        ProjectionMember(MEMBER_FILE_NAMES["DER-Entitlements"], -7, "RETAINED_OBJECT",
                         blob_bytes=image.members[0x7]),
    ]
    elided = {_ELIDED_SLOT_KEYS[BOUND_ELIDED_SLOT]: image.special_slot_digests[BOUND_ELIDED_SLOT],
              _CMS_KEY: sha256_hex(image.members[0x10000])}
    unbound = {slot: ("ALL_ZERO" if image.special_slot_digests[slot] == "0" * 64 else "NON_ZERO")
               for slot in UNBOUND_SPECIAL_SLOTS}
    return SealProjection(tuple(members), code_region, image.superblob_bytes[:SUPERBLOB_INDEX_BYTES],
                          image.code_directory_bytes, elided, unbound)


def evaluate_p12(projection: SealProjection, image: SignedExecutableImage) -> PredicateResult:
    if image.fields.n_special_slots != 7:
        return failed("SEAL_PROJECTION_ELISION_INVALID", "unsupported special-slot count")
    expected_slots = set(BOUND_RETAINED_SLOTS) | {BOUND_ELIDED_SLOT} | set(UNBOUND_SPECIAL_SLOTS)
    if set(SPECIAL_SLOT_DISPOSITION) != expected_slots:
        return failed("SEAL_PROJECTION_ELISION_INVALID", "special-slot disposition is not exhaustive")
    for slot in UNBOUND_SPECIAL_SLOTS:
        if image.special_slot_digests[slot] != "0" * 64:
            return failed("SEAL_PROJECTION_ELISION_INVALID",
                          f"unbound special slot {slot} is non-zero")
    for slot in BOUND_RETAINED_SLOTS:
        member = next((m for m in projection.members if m.slot == slot), None)
        if member is None or member.blob_bytes is None:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"slot {slot} is not retained")
        if sha256_hex(member.blob_bytes) != image.special_slot_digests[slot]:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"slot {slot} digest mismatch")
    if projection.elided_digests[_ELIDED_SLOT_KEYS[BOUND_ELIDED_SLOT]] != (
            image.special_slot_digests[BOUND_ELIDED_SLOT]):
        return failed("SEAL_PROJECTION_ELISION_INVALID", "Requirements elision digest mismatch")
    if not projection.elided_digests.get(_CMS_KEY):
        return failed("SEAL_PROJECTION_ELISION_INVALID", "CMS elision digest absent")
    return satisfied()


def build_identity_manifest(projection: SealProjection, *, authority_tuple: Mapping[str, Any],
                            bundle_identifier: str, parent_commit: str,
                            extra_fields: Mapping[str, Any] | None = None) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "code_directory_identity_class": "SIGNING_TIME_STABLE_CODEDIRECTORY_IDENTITY",
        "code_limit": len(projection.code_region),
        "page_size": 2 ** 14,
        "bound_special_slot_digests": {
            str(member.slot): sha256_hex(member.blob_bytes)
            for member in projection.members if member.slot in BOUND_RETAINED_SLOTS},
        "unbound_special_slot_state": {str(slot): state
                                       for slot, state in sorted(projection.unbound_state.items())},
        "elided_blob_digests": dict(projection.elided_digests),
        "bundle_identifier": bundle_identifier,
        "authority_tuple": dict(authority_tuple),
        "parent_commit": parent_commit,
        "projection_paths": {member.member_name: member.bundle_path or member.member_name
                             for member in projection.members},
    }
    if extra_fields:
        manifest.update(dict(extra_fields))
    _assert_closed_manifest(manifest)
    return manifest


def _assert_closed_manifest(manifest: Mapping[str, Any]) -> None:
    if set(manifest) != set(IDENTITY_MANIFEST_FIELDS):
        raise ProjectionError(f"IDENTITY_MANIFEST_FIELD_SET_VIOLATION:{sorted(manifest)}")
    for key, expected_type in IDENTITY_MANIFEST_FIELDS.items():
        if not isinstance(manifest[key], expected_type):
            raise ProjectionError(f"IDENTITY_MANIFEST_TYPE_VIOLATION:{key}")
    lowered = {key.lower() for key in manifest}
    for token in FORBIDDEN_FIELD_TOKENS:
        if token in lowered:
            raise ProjectionError(f"IDENTITY_MANIFEST_SELECTOR_FIELD_VIOLATION:{token}")


def manifest_bytes(manifest: Mapping[str, Any]) -> bytes:
    _assert_closed_manifest(manifest)
    return canonical_text(manifest).encode("utf-8")


def evaluate_p13(projection: SealProjection, identity_json: bytes) -> PredicateResult:
    """Scan declared/textual projection surfaces. Opaque CodeDirectory.bin is excluded."""
    textual_names = {"Info.plist", "CodeResources", "Entitlements.blob", "DER-Entitlements.blob"}
    textual = {member.member_name: member.blob_bytes for member in projection.members
               if member.member_name in textual_names and member.blob_bytes is not None}
    textual["identity.json"] = identity_json
    textual["elided_member_names"] = " ".join(sorted(projection.elided_digests)).encode("utf-8")
    for member_name, payload in textual.items():
        text = payload.decode("utf-8", "ignore")
        for class_name, pattern in FORBIDDEN_PERSONAL_CLASSES.items():
            if re.search(pattern, text, re.IGNORECASE):
                return failed("SEAL_PROJECTION_PRIVACY_VIOLATION",
                              f"{member_name}:{class_name}")
    return satisfied()


def evaluate_p11(s4_bytes: bytes, image: SignedExecutableImage) -> PredicateResult:
    declared = json.loads(s4_bytes.decode("utf-8")).get("bundle_identifier")
    if declared != image.fields.identifier:
        return failed("SIGNING_IDENTITY_DRIFT", "declared bundle identifier differs from the seal")
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_projection.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_projection.py \
        tests/gate0/unit/test_evidence_dag_projection.py
git commit -m "feat(evidence-dag): add seal projection, closed identity.json, P12/P13/P11"
```

---

## Task 8: Verifier-owned seal `S9` (P5a, P5b, P6)

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_seal.py`
- Test: `tests/gate0/unit/test_evidence_dag_seal.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`; `macos_stage_b_evidence_projection`
  (`SealProjection`, `build_identity_manifest`, `manifest_bytes`);
  `macos_stage_b_evidence_constants` (`failed`, `satisfied`).
- Produces: `SEAL_DIR`; `DestinationExistsError`; `SealedDestination(path: Path)` with
  `create_exclusive() -> Path`; `SealRecord` dataclass (`commit_sha`, `tree_sha`,
  `member_blob_ids: dict[str, str]`, `parent_sha`); `create_seal_commit(store, *, anchor_commit,
  projection, authority_tuple, bundle_identifier, message=...) -> SealRecord`;
  `seal_member_bytes(store, seal_commit) -> dict[str, bytes]`;
  `evaluate_p5a(store, seal_commit, sealed_bytes: Mapping[str, bytes]) -> PredicateResult`;
  `evaluate_p5b(record: SealRecord, seal_tree_paths: Mapping[str, str]) -> PredicateResult`;
  `evaluate_p6(subject_commit: str | None, seal_commit: str) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""S9 verifier-owned seal: exclusive destination, commit B, no self-identity, P5a/P5b/P6."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_macho import parse_signed_executable_bytes
from gate0.feasibility.macos_stage_b_evidence_projection import build_projection
from gate0.feasibility.macos_stage_b_evidence_seal import (
    SEAL_DIR, DestinationExistsError, SealedDestination, create_seal_commit, evaluate_p5a,
    evaluate_p5b, evaluate_p6, seal_member_bytes,
)

AUTHORITY = {"base_controller_commit": "a" * 40, "applicable_spec_blob": "b" * 40,
             "applicable_plan_blob": "c" * 40, "design_record_blob": "d" * 40,
             "decision_record_id": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
             "generation_ordinal": 1, "generation_identity": "e" * 64}
def _blob(magic: str, payload: bytes) -> bytes:
    return bytes.fromhex(magic) + (8 + len(payload)).to_bytes(4, "big") + payload

REQUIREMENTS_BLOB = _blob("fade0c01", b"requirements-bytes")
ENTITLEMENTS_BLOB = _blob("fade7171", b"<plist>ent</plist>")
DER_ENTITLEMENTS_BLOB = _blob("fade7172", b"der-bytes")


@pytest.fixture
def repo(tmp_path: Path) -> GitObjectStore:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    return GitObjectStore(path)


@pytest.fixture
def anchored(repo: GitObjectStore, signed_image_builder):
    slots = {-1: b"info-plist", -2: REQUIREMENTS_BLOB, -3: b"code-resources",
             -5: ENTITLEMENTS_BLOB, -7: DER_ENTITLEMENTS_BLOB, -4: b"", -6: b""}
    data = signed_image_builder(special_slots=slots)
    image = parse_signed_executable_bytes(data)
    projection = build_projection(image, code_region=data[:image.fields.code_limit],
                                  bundle_members={"Info.plist": b"info-plist",
                                                  "CodeResources": b"code-resources"})
    anchor_blob = repo.write_blob(b"anchor\n")
    anchor = repo.create_commit(repo.create_tree({"README.md": anchor_blob}), (), "s0")
    return repo, anchor, projection, image


def test_seal_destination_is_exclusive_and_refuses_existing_path(tmp_path: Path):
    destination = SealedDestination(tmp_path / "sealed")
    created = destination.create_exclusive()
    assert created.is_dir()
    with pytest.raises(DestinationExistsError):
        SealedDestination(tmp_path / "sealed").create_exclusive()


def test_seal_commit_parents_the_anchor_and_records_member_blob_ids(anchored):
    repo, anchor, projection, image = anchored
    record = create_seal_commit(repo, anchor_commit=anchor, projection=projection,
                                authority_tuple=AUTHORITY,
                                bundle_identifier=image.fields.identifier)
    assert repo.parent_of(record.commit_sha) == anchor
    assert set(record.member_blob_ids) == set(seal_member_bytes(repo, record.commit_sha))
    assert all(path.startswith(SEAL_DIR + "/") for path in record.member_blob_ids)
    for path, oid in repo.list_tree(anchor).items():
        assert repo.blob_at(record.commit_sha, path) == oid
    assert evaluate_p5a(repo, record.commit_sha,
                        seal_member_bytes(repo, record.commit_sha)) == ("SATISFIED", None, None)


def test_seal_tree_carries_no_self_identity_field(anchored):
    repo, anchor, projection, image = anchored
    record = create_seal_commit(repo, anchor_commit=anchor, projection=projection,
                                authority_tuple=AUTHORITY,
                                bundle_identifier=image.fields.identifier)
    for name, payload in seal_member_bytes(repo, record.commit_sha).items():
        assert record.commit_sha.encode() not in payload, name
        assert record.tree_sha.encode() not in payload, name
        assert record.member_blob_ids[name].encode() not in payload, name
    assert evaluate_p5b(repo, record) == ("SATISFIED", None, None)


def test_p5a_fails_when_projection_member_diverges_from_commit_object(anchored):
    repo, anchor, projection, image = anchored
    record = create_seal_commit(repo, anchor_commit=anchor, projection=projection,
                                authority_tuple=AUTHORITY,
                                bundle_identifier=image.fields.identifier)
    swapped = dict(seal_member_bytes(repo, record.commit_sha))
    key = next(k for k in swapped if k.endswith("CodeDirectory.bin"))
    swapped[key] = swapped[key] + b"x"
    status, _detail, code = evaluate_p5a(repo, record.commit_sha, swapped)
    assert (status, code) == ("FAILED", "BUILD_OUTPUT_SEAL_NOT_FROZEN")


def test_p5b_requires_commit_tree_and_member_blob_ids(anchored):
    repo, anchor, projection, image = anchored
    record = create_seal_commit(repo, anchor_commit=anchor, projection=projection,
                                authority_tuple=AUTHORITY,
                                bundle_identifier=image.fields.identifier)
    from dataclasses import replace
    assert evaluate_p5b(repo, replace(record, member_blob_ids={}))[2] == (
        "SEAL_IDENTITY_HOME_INCOMPLETE")
    # A member of B's own tree must not attempt to carry B's identity.
    smuggled = repo.write_blob(b'{"own_commit":"' + record.commit_sha.encode() + b'"}')
    tree = repo.create_tree({**repo.list_tree(record.commit_sha), SEAL_DIR + "/self.json": smuggled})
    tampered = repo.create_commit(tree, (anchor,), "tampered")
    status, _detail, code = evaluate_p5b(repo, replace(record, commit_sha=tampered,
                                                       tree_sha=repo.tree_of(tampered)))
    assert (status, code) == ("FAILED", "SEAL_IDENTITY_HOME_INCOMPLETE")


def test_measurement_subject_is_the_seal_commit_and_no_path_argument(anchored):
    repo, anchor, projection, image = anchored
    record = create_seal_commit(repo, anchor_commit=anchor, projection=projection,
                                authority_tuple=AUTHORITY,
                                bundle_identifier=image.fields.identifier)
    assert evaluate_p6(record.commit_sha, record.commit_sha) == ("SATISFIED", None, None)
    assert evaluate_p6("/tmp/producer-supplied.app", record.commit_sha)[2] == (
        "SIGNED_BYTES_NOT_VERIFIER_DERIVED")
    assert evaluate_p6(None, record.commit_sha)[2] == "SIGNED_BYTES_NOT_VERIFIER_DERIVED"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_seal.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""S9 -- commit B, the verifier-owned signed-build-output evidence seal (§8.1/§8.2/§8.6).

The build/sign step writes into a destination this module's caller constructs with an exclusive
create; the seal re-reads every governed field from the produced bundle, commits the
privacy-reduced projection with ``parent(B) = S7``, and re-reads every member from the commit
object.  ``B``'s own commit SHA, tree SHA and member blob ids are recorded forward only, never
inside ``B``.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gate0.feasibility.macos_stage_b_evidence_constants import PredicateResult, failed, satisfied
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_projection import (
    SealProjection, build_identity_manifest, manifest_bytes,
)

SEAL_DIR = "seal"
_EXCLUSIVE_MARKER = ".exclusive"


class DestinationExistsError(RuntimeError):
    """Raised when the verifier-constructed destination already exists."""


class SealedDestination:
    """A generation-scoped, exclusive-create destination the verifier constructs."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def create_exclusive(self) -> Path:
        try:
            self.path.mkdir(parents=True, exist_ok=False)
        except FileExistsError as exc:
            raise DestinationExistsError(str(self.path)) from exc
        marker = self.path / _EXCLUSIVE_MARKER
        descriptor = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(descriptor)
        return self.path


@dataclass(frozen=True)
class SealRecord:
    commit_sha: str
    tree_sha: str
    member_blob_ids: dict[str, str]
    parent_sha: str


def create_seal_commit(store: GitObjectStore, *, anchor_commit: str, projection: SealProjection,
                       authority_tuple: Mapping[str, Any], bundle_identifier: str,
                       message: str = "gate0(evidence-dag): signed build output seal S9") -> SealRecord:
    manifest = build_identity_manifest(projection, authority_tuple=authority_tuple,
                                       bundle_identifier=bundle_identifier,
                                       parent_commit=store.rev_parse(anchor_commit))
    payloads: dict[str, bytes] = {}
    for member in projection.members:
        if member.blob_bytes is None:
            continue
        payloads[f"{SEAL_DIR}/{member.member_name}"] = member.blob_bytes
    payloads[f"{SEAL_DIR}/identity.json"] = manifest_bytes(manifest)
    blob_ids = {path: store.write_blob(data) for path, data in payloads.items()}
    tree_entries = dict(store.list_tree(anchor_commit))
    if set(tree_entries) & set(blob_ids):
        raise ValueError("SEAL_PATH_COLLISION_WITH_ANCHOR")
    tree_entries.update(blob_ids)
    tree_sha = store.create_tree(tree_entries)
    commit_sha = store.create_commit(tree_sha, (store.rev_parse(anchor_commit),), message)
    return SealRecord(commit_sha=commit_sha, tree_sha=store.tree_of(commit_sha),
                      member_blob_ids=blob_ids, parent_sha=store.rev_parse(anchor_commit))


def seal_member_bytes(store: GitObjectStore, seal_commit: str) -> dict[str, bytes]:
    return {path: store.read_bytes(seal_commit, path)
            for path in store.list_tree(seal_commit) if path.startswith(SEAL_DIR + "/")}


def evaluate_p5a(store: GitObjectStore, seal_commit: str,
                 sealed_bytes: Mapping[str, bytes]) -> PredicateResult:
    for path, expected in sealed_bytes.items():
        actual = store.read_bytes(seal_commit, path)
        if actual != expected:
            return failed("BUILD_OUTPUT_SEAL_NOT_FROZEN", path)
    return satisfied()


def evaluate_p5b(store: GitObjectStore, record: SealRecord) -> PredicateResult:
    if not record.commit_sha or not record.tree_sha or not record.member_blob_ids:
        return failed("SEAL_IDENTITY_HOME_INCOMPLETE", "commit, tree or member blob ids missing")
    for path in store.list_tree(record.commit_sha):
        payload = store.read_bytes(record.commit_sha, path)
        if record.commit_sha.encode() in payload or record.tree_sha.encode() in payload:
            return failed("SEAL_IDENTITY_HOME_INCOMPLETE", f"self-reference attempted in {path}")
        member_oid = record.member_blob_ids.get(path)
        if member_oid is not None and member_oid.encode() in payload:
            return failed("SEAL_IDENTITY_HOME_INCOMPLETE", f"self blob id attempted in {path}")
    return satisfied()


def evaluate_p6(subject_commit: str | None, seal_commit: str) -> PredicateResult:
    if subject_commit != seal_commit:
        return failed("SIGNED_BYTES_NOT_VERIFIER_DERIVED",
                      "the measurement subject is not the seal commit")
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_seal.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_seal.py \
        tests/gate0/unit/test_evidence_dag_seal.py
git commit -m "feat(evidence-dag): add S9 verifier-owned seal with P5a/P5b/P6"
```

---

## Task 9: Exact S8 extraction, retention and B1 — P7, P8, P9

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. No codesign execution. Raw capture bytes are synthetic in unit tests.

**Files:**
- Create: src/gate0/feasibility/macos_stage_b_evidence_s8.py
- Test: tests/gate0/unit/test_evidence_dag_s8.py

**Governing design:** §8.4, §9.3, §10.2, §11; P7/P8/P9. S8 is the exact verifier-derived N5 extraction bytes, retained byte-for-byte in S13. B1 hashes those retained bytes. Parsed equality with the embedded entitlement payload is a separate control. Any optional payload helper is non-load-bearing and byte-preserving only.

**Owned interfaces:**
- S8_PACKAGE_PATH
- _extract_s8_bytes(capture: bytes) -> bytes — private parser; may raise ValueError.
- capture_s8_bytes(capture: bytes) -> tuple[bytes | None, PredicateResult] — governed fail-closed N5 seam.
- parse_entitlement_payload(payload: bytes) -> Mapping[str, Any]; parse_entitlement_keys(payload: bytes) -> frozenset[str]
- evaluate_p7(s8_bytes, expected_sha256=...) -> PredicateResult
- evaluate_p8(store, package_commit, expected_extraction_bytes, embedded_payload) -> PredicateResult
- evaluate_p9(s11_record, measured_digest) -> PredicateResult
- payload_to_s8_reference(payload) -> bytes — optional identity helper only; no predicate imports/calls it.

- [ ] **Step 1 — RED**

Write tests/gate0/unit/test_evidence_dag_s8.py:

~~~python
from __future__ import annotations
import hashlib
import subprocess
from pathlib import Path
import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import B1_S8_EXTRACTION_SHA256
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_s8 import (
    S8_PACKAGE_PATH, capture_s8_bytes, evaluate_p7, evaluate_p8, evaluate_p9,
    parse_entitlement_payload, parse_entitlement_keys, payload_to_s8_reference,
)

PAYLOAD = (b'<?xml version="1.0" encoding="UTF-8"?>\n'
           b'<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
           b'"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
           b'<plist version="1.0"><dict>'
           b'<key>com.apple.security.app-sandbox</key><true/>'
           b'</dict></plist>\n')

@pytest.fixture
def repo(tmp_path: Path) -> GitObjectStore:
    p = tmp_path / "repo"; p.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(p)], check=True)
    return GitObjectStore(p)

def test_capture_is_exact_slice_plus_one_newline():
    capture = b"Executable=/tmp/app\nwarning\n" + PAYLOAD + b"trailing\n"
    s8, result = capture_s8_bytes(capture)
    assert result == ("SATISFIED", None, None)
    assert s8 == PAYLOAD
    assert b"warning" not in s8 and b"trailing" not in s8

def test_extraction_failure_maps_to_governed_fail_closed_code():
    s8, result = capture_s8_bytes(b"no plist here")
    assert s8 is None
    assert result[0] == "FAILED"
    assert result[2] == "S8_NOT_RETAINED_EXACTLY"

def test_b1_hashes_exact_retained_bytes():
    s8, result = capture_s8_bytes(PAYLOAD)
    assert result[0] == "SATISFIED" and s8 is not None
    own = hashlib.sha256(s8).hexdigest()
    assert evaluate_p7(s8, expected_sha256=own) == ("SATISFIED", None, None)
    assert evaluate_p7(s8, expected_sha256="0" * 64)[2] == (
        "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE")
    assert B1_S8_EXTRACTION_SHA256 == (
        "c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4")

def test_p8_requires_byte_exact_retention_and_separate_parsed_equality(repo: GitObjectStore):
    s8, result = capture_s8_bytes(PAYLOAD)
    assert result[0] == "SATISFIED" and s8 is not None
    blob = repo.write_blob(s8)
    package = repo.create_commit(repo.create_tree({S8_PACKAGE_PATH: blob}), (), "package")
    assert parse_entitlement_keys(PAYLOAD) == frozenset({"com.apple.security.app-sandbox"})
    assert evaluate_p8(repo, package_commit=package, expected_extraction_bytes=s8,
                       embedded_payload=PAYLOAD) == ("SATISFIED", None, None)
    other = PAYLOAD.replace(b"<true/>", b"<false/>")
    assert evaluate_p8(repo, package_commit=package, expected_extraction_bytes=s8,
                       embedded_payload=other)[2] == "S8_NOT_RETAINED_EXACTLY"

def test_p8_fails_when_retained_bytes_differ_from_n5_capture(repo: GitObjectStore):
    expected, result = capture_s8_bytes(PAYLOAD)
    assert result[0] == "SATISFIED" and expected is not None
    blob = repo.write_blob(b"parsed-only-record")
    package = repo.create_commit(repo.create_tree({S8_PACKAGE_PATH: blob}), (), "package")
    assert evaluate_p8(repo, package_commit=package, expected_extraction_bytes=expected,
                       embedded_payload=PAYLOAD)[2] == "S8_NOT_RETAINED_EXACTLY"

def test_p9_records_the_applied_b1_result():
    s8, result = capture_s8_bytes(PAYLOAD)
    assert result[0] == "SATISFIED" and s8 is not None
    measured = hashlib.sha256(s8).hexdigest()
    record = {"baseline_entitlement_identity": {
        "constant": B1_S8_EXTRACTION_SHA256, "measured_sha256": measured, "applied": True}}
    assert evaluate_p9(record, measured_digest=measured) == ("SATISFIED", None, None)
    assert evaluate_p9({}, measured_digest=measured)[2] == "BASELINE_ANCHOR_NOT_APPLIED"

def test_non_load_bearing_helper_is_byte_preserving_and_not_consulted(monkeypatch):
    s8, result = capture_s8_bytes(PAYLOAD)
    assert result[0] == "SATISFIED" and s8 is not None
    assert payload_to_s8_reference(PAYLOAD) == PAYLOAD
    import gate0.feasibility.macos_stage_b_evidence_s8 as module
    monkeypatch.setattr(module, "payload_to_s8_reference",
                        lambda _payload: (_ for _ in ()).throw(AssertionError("consulted")))
    assert evaluate_p7(s8, expected_sha256=hashlib.sha256(s8).hexdigest())[0] == "SATISFIED"
~~~

Expected RED command:
~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_s8.py -q
~~~
Expected RED reason: module does not exist.

- [ ] **Step 2 — minimal implementation**

~~~python
from __future__ import annotations
import hashlib, plistlib
from collections.abc import Mapping
from typing import Any
from gate0.feasibility.macos_stage_b_evidence_constants import (
    B1_S8_EXTRACTION_SHA256, PredicateResult, failed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore

CONSTANT = B1_S8_EXTRACTION_SHA256
S8_PACKAGE_PATH = "s8/codesign-entitlements.txt"
_OPEN, _CLOSE = b"<?xml", b"</plist>"

def _extract_s8_bytes(capture: bytes) -> bytes:
    start, end = capture.find(_OPEN), capture.find(_CLOSE)
    if start == -1 or end == -1 or end < start:
        raise ValueError("S8_SLICE_ABSENT")
    return capture[start:end + len(_CLOSE)].strip() + b"\n"

def capture_s8_bytes(capture: bytes) -> tuple[bytes | None, PredicateResult]:
    try:
        return _extract_s8_bytes(capture), satisfied()
    except ValueError as exc:
        return None, failed("S8_NOT_RETAINED_EXACTLY", str(exc))

def parse_entitlement_payload(payload: bytes) -> Mapping[str, Any]:
    parsed = plistlib.loads(payload)
    if not isinstance(parsed, Mapping):
        raise ValueError("ENTITLEMENT_PAYLOAD_NOT_A_DICTIONARY")
    return dict(parsed)

def parse_entitlement_keys(payload: bytes) -> frozenset[str]:
    return frozenset(str(key) for key in parse_entitlement_payload(payload))

def evaluate_p7(s8_bytes: bytes, *, expected_sha256: str = CONSTANT) -> PredicateResult:
    measured = hashlib.sha256(s8_bytes).hexdigest()
    return satisfied() if measured == expected_sha256 else failed(
        "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE", measured)

def evaluate_p8(store: GitObjectStore, *, package_commit: str,
                expected_extraction_bytes: bytes, embedded_payload: bytes) -> PredicateResult:
    if store.blob_at(package_commit, S8_PACKAGE_PATH) is None:
        return failed("S8_NOT_RETAINED_EXACTLY", "S8 missing from package")
    retained = store.read_bytes(package_commit, S8_PACKAGE_PATH)
    if retained != expected_extraction_bytes:
        return failed("S8_NOT_RETAINED_EXACTLY", "retained bytes differ from N5 extraction")
    try:
        if parse_entitlement_payload(retained) != parse_entitlement_payload(embedded_payload):
            return failed("S8_NOT_RETAINED_EXACTLY", "parsed payload differs")
    except (ValueError, plistlib.InvalidFileException) as exc:
        return failed("S8_NOT_RETAINED_EXACTLY", f"parse failed:{exc}")
    return satisfied()

def evaluate_p9(s11_record: Mapping[str, Any], *, measured_digest: str) -> PredicateResult:
    applied = s11_record.get("baseline_entitlement_identity") or {}
    if not applied.get("applied"):
        return failed("BASELINE_ANCHOR_NOT_APPLIED", "no applied B1 result")
    if applied.get("constant") != CONSTANT or applied.get("measured_sha256") != measured_digest:
        return failed("BASELINE_ANCHOR_NOT_APPLIED", "recorded B1 differs")
    return satisfied()

def payload_to_s8_reference(payload: bytes) -> bytes:
    return bytes(payload)
~~~

N5 must call capture_s8_bytes, never the private parser. Extraction failure is therefore a governed FAILED result, not an uncaught exception. No predicate or gate imports payload_to_s8_reference.

- [ ] **Step 3 — GREEN**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_s8.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
~~~
Expected: exit 0. Record actual pytest counts; do not hand-maintain a cumulative total.

- [ ] **Step 4 — commit boundary**

Changed-file set equals commit-file set exactly:
- src/gate0/feasibility/macos_stage_b_evidence_s8.py
- tests/gate0/unit/test_evidence_dag_s8.py

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_s8.py tests/gate0/unit/test_evidence_dag_s8.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): retain exact S8 bytes and fail closed on capture errors"
~~~

Stop/refusal: any proposal to derive authoritative S8 from embedded payload bytes instead of N5 extraction is a design change and must stop for architecture review.

---

## Task 10: Reference classes, resolution arms and `P19`

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_references.py`
- Test: `tests/gate0/unit/test_evidence_dag_references.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`;
  `macos_stage_b_evidence_constants` (`REFERENCE_CLASSES`, `RESOLUTION_ARMS`, `failed`, `satisfied`).
- Produces: `Reference` dataclass (`class_tag`, `value`, `repository_path`, `blob_id`, `commit_id`,
  `strict_ancestry`, `decision_record_id`) with `is_authority()`; `REFERENCE_PATH`, `REFERENCE_BLOB`,
  `REFERENCE_COMMIT`, `REFERENCE_AUTHORITY`; `resolve_reference(store, reference, *, package_commit,
  anchor_commit) -> tuple[str, Any]`; `evaluate_p19(store, references, *, package_commit,
  anchor_commit) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""Four reference classes, four resolution arms, P19 reference closure."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_references import (
    REFERENCE_AUTHORITY, REFERENCE_BLOB, REFERENCE_COMMIT, REFERENCE_PATH, Reference,
    evaluate_p19, resolve_reference,
)


@pytest.fixture
def repo(tmp_path: Path) -> GitObjectStore:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    return GitObjectStore(path)


def _commits(repo: GitObjectStore):
    blob = repo.write_blob(b"anchored\n")
    anchor = repo.create_commit(repo.create_tree({"S1.bin": blob}), (), "anchor")
    package_blob = repo.write_blob(b"packaged\n")
    package = repo.create_commit(repo.create_tree({"S1.bin": blob, "S8.bin": package_blob}),
                                 (anchor,), "package")
    return anchor, package, blob, package_blob


def test_path_arm_resolves_inside_the_package_tree(repo: GitObjectStore):
    anchor, package, _blob, _pb = _commits(repo)
    reference = Reference(REFERENCE_PATH, value="S8.bin")
    arm, resolved = resolve_reference(repo, reference, package_commit=package, anchor_commit=anchor)
    assert arm == "a_package_path" and resolved == package


def test_blob_arm_resolves_a_path_independent_blob(repo: GitObjectStore):
    anchor, package, blob, _pb = _commits(repo)
    reference = Reference(REFERENCE_BLOB, value="S1.bin", blob_id=blob)
    arm, resolved = resolve_reference(repo, reference, package_commit=package, anchor_commit=anchor)
    assert arm == "b_tracked_path_at_anchor" and resolved == blob


def test_commit_and_tree_arm_resolves_from_the_object_database(repo: GitObjectStore):
    anchor, package, _blob, _pb = _commits(repo)
    for value in (anchor, repo.tree_of(anchor)):
        arm, resolved = resolve_reference(repo, Reference(REFERENCE_COMMIT, value=value),
                                          package_commit=package, anchor_commit=anchor)
        assert arm == "c_object_database" and resolved == value


def test_authority_arm_requires_the_full_tuple(repo: GitObjectStore):
    anchor, _package, _blob, _pb = _commits(repo)
    authority_blob = repo.write_blob(b"design-ruling\n")
    authority_commit = repo.create_commit(
        repo.create_tree({**repo.list_tree(anchor), "docs/ruling.md": authority_blob}),
        (anchor,), "authority")
    package = repo.create_commit(repo.create_tree(repo.list_tree(authority_commit)),
                                 (authority_commit,), "package-after-authority")
    reference = Reference(REFERENCE_AUTHORITY, value="docs/ruling.md", repository_path="docs/ruling.md",
                          blob_id=authority_blob, commit_id=authority_commit, strict_ancestry=True,
                          decision_record_id="GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20")
    assert reference.is_authority() is True
    arm, resolved = resolve_reference(repo, reference, package_commit=package,
                                      anchor_commit=authority_commit)
    assert arm == "d_authority_design_record"
    wrong = Reference(REFERENCE_AUTHORITY, value="docs/ruling.md",
                      repository_path="docs/ruling.md", blob_id="0" * 40,
                      commit_id=authority_commit, strict_ancestry=True,
                      decision_record_id=reference.decision_record_id)
    assert evaluate_p19(repo, [wrong], package_commit=package,
                        anchor_commit=authority_commit)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"


def test_p19_fails_on_dangling_and_untagged_references(repo: GitObjectStore):
    anchor, package, _blob, _pb = _commits(repo)
    good = [Reference(REFERENCE_PATH, value="S8.bin"),
            Reference(REFERENCE_COMMIT, value=package)]
    assert evaluate_p19(repo, good, package_commit=package, anchor_commit=anchor) == (
        "SATISFIED", None, None)
    dangling = [Reference(REFERENCE_PATH, value="missing.bin")]
    assert evaluate_p19(repo, dangling, package_commit=package,
                        anchor_commit=anchor)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"
    untagged = [Reference("NOT_A_CLASS", value="S8.bin")]
    assert evaluate_p19(repo, untagged, package_commit=package,
                        anchor_commit=anchor)[2] == "EVIDENCE_REFERENCE_UNRESOLVED"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_references.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""Reference classes and resolution arms (§9.4) and reference closure (P19).

No class may be resolved by pretending it is another.  A commit or tree SHA is never resolved by
``git ls-files``: it is not a file.  An untagged or dangling reference fails closed.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from gate0.feasibility.macos_stage_b_evidence_constants import (
    REFERENCE_CLASSES, PredicateResult, failed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore

REFERENCE_PATH = "PATH_REFERENCE"
REFERENCE_BLOB = "FILE_BLOB_REFERENCE"
REFERENCE_COMMIT = "COMMIT_OBJECT_REFERENCE"
REFERENCE_AUTHORITY = "AUTHORITY_DESIGN_RECORD_REFERENCE"
_AUTHORITY_FIELDS = ("value", "repository_path", "blob_id", "commit_id", "strict_ancestry",
                     "decision_record_id")


@dataclass(frozen=True)
class Reference:
    class_tag: str
    value: str
    repository_path: str | None = None
    blob_id: str | None = None
    commit_id: str | None = None
    strict_ancestry: bool = False
    decision_record_id: str | None = None
    extra: Mapping[str, Any] = field(default_factory=dict)

    def is_authority(self) -> bool:
        return all(getattr(self, name) is not None for name in _AUTHORITY_FIELDS)


def resolve_reference(store: GitObjectStore, reference: Reference, *, package_commit: str,
                      anchor_commit: str) -> tuple[str, Any]:
    if reference.class_tag not in REFERENCE_CLASSES:
        raise ValueError(f"UNTAGGED_REFERENCE:{reference.class_tag}")
    if reference.class_tag == REFERENCE_PATH:
        if store.blob_at(package_commit, reference.value) is None:
            raise ValueError(f"RESOLUTION_ARM_A_FAILED:{reference.value}")
        return "a_package_path", package_commit
    if reference.class_tag == REFERENCE_BLOB:
        path = reference.repository_path or reference.value
        blob_id = store.blob_at(anchor_commit, path)
        if blob_id != reference.blob_id:
            raise ValueError(f"RESOLUTION_ARM_B_FAILED:{path}")
        return "b_tracked_path_at_anchor", blob_id
    if reference.class_tag == REFERENCE_COMMIT:
        if not store.exists(reference.value):
            raise ValueError(f"RESOLUTION_ARM_C_FAILED:{reference.value}")
        reachable_commits = set(store.ancestor_commits(package_commit))
        object_type = store.object_type(reference.value)
        if object_type == "commit":
            if reference.value not in reachable_commits:
                raise ValueError(f"RESOLUTION_ARM_C_NOT_REACHABLE:{reference.value}")
        elif object_type == "tree":
            reachable_trees = {store.tree_of(commit) for commit in reachable_commits}
            if reference.value not in reachable_trees:
                raise ValueError(f"RESOLUTION_ARM_C_TREE_NOT_REACHABLE:{reference.value}")
        else:
            raise ValueError(f"RESOLUTION_ARM_C_WRONG_TYPE:{object_type}")
        return "c_object_database", reference.value
    if not reference.is_authority():
        raise ValueError("AUTHORITY_REFERENCE_INCOMPLETE")
    commit_id = reference.commit_id or ""
    repository_path = reference.repository_path or ""
    blob_id = reference.blob_id or ""
    if not store.exists(commit_id) or store.object_type(commit_id) != "commit":
        raise ValueError("RESOLUTION_ARM_D_FAILED:commit")
    if reference.strict_ancestry and commit_id not in set(store.ancestor_commits(package_commit)):
        raise ValueError("RESOLUTION_ARM_D_FAILED:strict_ancestry")
    if store.blob_at(commit_id, repository_path) != blob_id:
        raise ValueError("RESOLUTION_ARM_D_FAILED:repository_path_blob")
    return "d_authority_design_record", reference.decision_record_id


def evaluate_p19(store: GitObjectStore, references: Iterable[Reference], *,
                 package_commit: str, anchor_commit: str) -> PredicateResult:
    for reference in references:
        try:
            resolve_reference(store, reference, package_commit=package_commit,
                              anchor_commit=anchor_commit)
        except ValueError as exc:
            return failed("EVIDENCE_REFERENCE_UNRESOLVED", str(exc))
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_references.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_references.py \
        tests/gate0/unit/test_evidence_dag_references.py
git commit -m "feat(evidence-dag): add reference classes, resolution arms and P19 closure"
```

---

## Task 11: Retention closure `P20` and the no-selector rule (`V-18`)

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_retention.py`
- Test: `tests/gate0/unit/test_evidence_dag_retention.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`; `macos_stage_b_evidence_projection`
  (`SealProjection`, `build_identity_manifest`); `macos_stage_b_evidence_constants`
  (`MEASUREMENT_ONLY_DIGEST_KEYS`, `MODE_A`, `MODE_B`, `RETENTION_MODES`, `UNBOUND_SPECIAL_SLOTS`,
  `FORBIDDEN_FIELD_TOKENS`, `failed`, `not_observed`, `satisfied`).
- Produces: `RecordedValue` dataclass (`key`, `value`, `kind`), where `kind` is one of `content_sha256`, `commit_oid`, `tree_oid`, `blob_oid`; `assign_retention_mode(store,
  recorded, *, package_commit, evaluation_commit, elision_bindings: Mapping[str, str]) -> str | None`;
  `evaluate_p20(store, recorded_values, *, package_commit, evaluation_commit, elision_bindings,
  unbound_state) -> PredicateResult`; `evaluate_v18(declared_fields, *, graph_tokens=()) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""P20 two-mode total retention partition, Mode B conditions, no-selector rule (V-18)."""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import MODE_A, MODE_B
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_retention import (
    RecordedValue, assign_retention_mode, evaluate_p20, evaluate_v18,
)


@pytest.fixture
def repo(tmp_path: Path) -> GitObjectStore:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    return GitObjectStore(path)


@pytest.fixture
def package(repo: GitObjectStore):
    retained = repo.write_blob(b"retained-object-bytes")
    anchor_blob = repo.write_blob(b"anchor\n")
    anchor = repo.create_commit(repo.create_tree({"S1.bin": anchor_blob}), (), "anchor")
    package_commit = repo.create_commit(
        repo.create_tree({"S1.bin": anchor_blob, "S8.bin": retained}), (anchor,), "package")
    return repo, anchor, package_commit, retained


def test_retained_object_resolves_under_mode_a(package):
    repo, anchor, package_commit, retained = package
    recorded = RecordedValue(key="s8_sha256", value=hashlib.sha256(b"retained-object-bytes").hexdigest(),
                             kind="content_sha256")
    assert assign_retention_mode(repo, recorded, package_commit=package_commit,
                                 evaluation_commit=anchor, elision_bindings={}) == MODE_A


def test_measurement_only_member_resolves_under_mode_b(package):
    repo, anchor, package_commit, _retained = package
    recorded = RecordedValue(key="requirements_blob_sha256", value="a" * 64, kind="content_sha256")
    assert assign_retention_mode(repo, recorded, package_commit=package_commit,
                                 evaluation_commit=anchor,
                                 elision_bindings={"requirements_blob_sha256": "a" * 64}) == MODE_B


def test_mode_b_is_refused_when_a_retained_preimage_exists(package):
    repo, anchor, package_commit, _retained = package
    recorded = RecordedValue(key="requirements_blob_sha256",
                             digest=hashlib.sha256(b"retained-object-bytes").hexdigest(),
                             kind="content_sha256")
    assert assign_retention_mode(repo, recorded, package_commit=package_commit,
                                 evaluation_commit=anchor,
                                 elision_bindings={"requirements_blob_sha256": recorded.value}) is None


def test_missing_retained_object_is_not_launderable_as_mode_b(package):
    repo, anchor, package_commit, _retained = package
    recorded = RecordedValue(key="some_other_sha256", value="b" * 64, kind="content_sha256")
    assert assign_retention_mode(repo, recorded, package_commit=package_commit,
                                 evaluation_commit=anchor, elision_bindings={}) is None
    status, _detail, code = evaluate_p20(repo, [recorded], package_commit=package_commit,
                                         evaluation_commit=anchor, elision_bindings={},
                                         unbound_state={-4: "ALL_ZERO", -6: "ALL_ZERO"})
    assert (status, code) == ("FAILED", "EVIDENCE_NOT_RETAINED")


def test_git_object_id_kinds_resolve_in_their_own_domains(package):
    repo, anchor, package_commit, retained_blob = package
    tree_oid = repo.tree_of(package_commit)
    values = [
        RecordedValue(key="package_commit", value=package_commit, kind="commit_oid"),
        RecordedValue(key="package_tree", value=tree_oid, kind="tree_oid"),
        RecordedValue(key="s8_blob", value=retained_blob, kind="blob_oid"),
    ]
    for recorded in values:
        assert assign_retention_mode(repo, recorded, package_commit=package_commit,
                                     evaluation_commit=anchor, elision_bindings={}) == MODE_A
    wrong = RecordedValue(key="wrong_kind", value=tree_oid, kind="commit_oid")
    assert assign_retention_mode(repo, wrong, package_commit=package_commit,
                                 evaluation_commit=anchor, elision_bindings={}) is None


def test_unbound_slot_state_is_outside_p20_and_is_not_a_third_mode(package):
    repo, anchor, package_commit, _retained = package
    status, _detail, code = evaluate_p20(repo, [], package_commit=package_commit,
                                         evaluation_commit=anchor, elision_bindings={},
                                         unbound_state={-4: "ALL_ZERO", -6: "ALL_ZERO"})
    assert (status, code) == ("SATISFIED", None)
    assert {-4, -6}.isdisjoint({-1, -2, -3, -5, -7})


def test_p20_rejects_a_non_zero_unbound_slot(package):
    repo, anchor, package_commit, _retained = package
    status, _detail, code = evaluate_p20(repo, [], package_commit=package_commit,
                                        evaluation_commit=anchor, elision_bindings={},
                                        unbound_state={-4: "NON_ZERO", -6: "ALL_ZERO"})
    assert (status, code) == ("FAILED", "EVIDENCE_NOT_RETAINED")


def test_v18_rejects_security_branch_selector_fields_and_graph_tokens():
    for token in ("od_1_reading", "baseline_policy", "supersession_permitted",
                  "generation_applicability", "scope", "STANDING"):
        assert evaluate_v18({token: str})[0] == "FAILED"
        assert evaluate_v18({"code_limit": int}, graph_tokens=(token,))[0] == "FAILED"


def test_v18_rejects_declared_selector_fields():
    assert evaluate_v18({"code_limit": int, "bundle_identifier": str}) == (
        "SATISFIED", None, None)
    for token in ("retention_mode", "retention_class", "measurement_only_mode"):
        status, _detail, code = evaluate_v18({"code_limit": int, token: str})
        assert (status, code) == ("FAILED", "EVIDENCE_NOT_RETAINED")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_retention.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""P20 retention closure and the schema-semantics no-selector rule.

P20 applies to RECORDED EVIDENCE VALUES.  Every recorded value is assigned by the VERIFIER to
exactly one of two modes: Mode A (the pre-image resolves to a retained home under §9.4 arms
(a)/(b)/(c)) or Mode B (closed membership in MEASUREMENT_ONLY_DIGEST_KEYS + a P12 elision binding +
a proven-absent pre-image).  The all-zero unbound special-slot entries -4/-6 are recorded structural
slot STATE, not recorded evidence values, and are outside this predicate's domain -- there is no
third mode.  No artifact field may select a mode.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from gate0.feasibility.macos_stage_b_evidence_constants import (
    FORBIDDEN_FIELD_TOKENS, MEASUREMENT_ONLY_DIGEST_KEYS, MODE_A, MODE_B, UNBOUND_SPECIAL_SLOTS,
    PredicateResult, failed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore


@dataclass(frozen=True)
class RecordedValue:
    key: str
    value: str
    kind: str = "content_sha256"


def _preimage_exists(store: GitObjectStore, digest: str, *, package_commit: str,
                     evaluation_commit: str) -> bool:
    """Enumerate the finite S13 + tracked-evaluation path set; compare content SHA-256 only."""
    pairs = {(package_commit, path) for path in store.list_tree(package_commit)}
    pairs |= {(evaluation_commit, path) for path in store.list_tree(evaluation_commit)}
    wanted = str(digest)
    return any(str(store.content_sha256(store.read_bytes(commit, path))) == wanted
               for commit, path in sorted(pairs))


def assign_retention_mode(store: GitObjectStore, recorded: RecordedValue, *,
                          package_commit: str, evaluation_commit: str,
                          elision_bindings: Mapping[str, str]) -> str | None:
    if recorded.kind == "commit_oid":
        return MODE_A if store.exists(recorded.value) and store.object_type(recorded.value) == "commit" else None
    if recorded.kind == "tree_oid":
        return MODE_A if store.exists(recorded.value) and store.object_type(recorded.value) == "tree" else None
    if recorded.kind == "blob_oid":
        retained_blob_ids = set(store.list_tree(package_commit).values())
        retained_blob_ids |= set(store.list_tree(evaluation_commit).values())
        return MODE_A if recorded.value in retained_blob_ids else None
    if recorded.kind != "content_sha256":
        return None
    if _preimage_exists(store, recorded.value, package_commit=package_commit,
                        evaluation_commit=evaluation_commit):
        return MODE_A
    if recorded.key not in MEASUREMENT_ONLY_DIGEST_KEYS:
        return None
    if elision_bindings.get(recorded.key) != recorded.value:
        return None
    return MODE_B


def evaluate_p20(store: GitObjectStore, recorded_values: Sequence[RecordedValue], *,
                 package_commit: str, evaluation_commit: str,
                 elision_bindings: Mapping[str, str],
                 unbound_state: Mapping[int, str]) -> PredicateResult:
    for slot in UNBOUND_SPECIAL_SLOTS:
        if unbound_state.get(slot) != "ALL_ZERO":
            return failed("EVIDENCE_NOT_RETAINED", f"unbound slot {slot} is not all-zero")
    for recorded in recorded_values:
        if assign_retention_mode(store, recorded, package_commit=package_commit,
                                 evaluation_commit=evaluation_commit,
                                 elision_bindings=elision_bindings) is None:
            return failed("EVIDENCE_NOT_RETAINED", recorded.key)
    return satisfied()


SECURITY_BRANCH_SELECTOR_NAMES = frozenset({"od_1_reading", "baseline_policy", "supersession_permitted",
                                             "generation_applicability", "scope", "standing"})


def evaluate_v18(declared_fields: Mapping[str, Any], *, graph_tokens: Sequence[str] = ()) -> PredicateResult:
    """Implementation-side V-18: Class A security selectors plus Class B P20 selectors."""
    lowered = {str(name).lower() for name in declared_fields}
    class_a = sorted(lowered & SECURITY_BRANCH_SELECTOR_NAMES)
    if class_a:
        return failed("GATE_COVERAGE_INCOMPLETE", f"security-branch selector:{class_a[0]}")
    for token in FORBIDDEN_FIELD_TOKENS:
        if token in lowered:
            return failed("EVIDENCE_NOT_RETAINED", f"retention selector field:{token}")
    graph_lower = {str(token).lower() for token in graph_tokens}
    forbidden_graph = sorted(SECURITY_BRANCH_SELECTOR_NAMES & graph_lower)
    if forbidden_graph:
        return failed("GATE_COVERAGE_INCOMPLETE", f"security-branch machinery:{forbidden_graph[0]}")
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_retention.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_retention.py \
        tests/gate0/unit/test_evidence_dag_retention.py
git commit -m "feat(evidence-dag): add P20 two-mode retention closure and the no-selector rule"
```

---

## Task 12: Result artifacts `S11`, `S12`, `S10` (P14, P15, P16, P17)

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_results.py`
- Test: `tests/gate0/unit/test_evidence_dag_results.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`; `macos_stage_b_evidence_constants`
  (`failed`, `satisfied`); `gate0.canonical_json.canonical_text`.
- Produces: `RESULT_ORDER = ("S11", "S12", "S10")`; `S10_EXCLUDED_FIELDS`;
  `build_verification_record(*, authority_tuple, anchored_digests, predicate_results,
  design_record_digest)`; `build_reproducibility_attestation(*, s1_digest, s2_digest, rerender_digest,
  perturbation_diverged, non_effective_stable)`; `build_result_manifest(*, s0_commit, anchor_commit,
  seal_commit, seal_tree, member_blob_ids, s11_digest, s12_digest, authority_tuple,
  design_record_digest) -> bytes`; `evaluate_p14(s2_bytes, rerender_bytes)`;
  `evaluate_p15(*, effective_diverged, non_effective_stable)`;
  `evaluate_p16(*, created_order, manifest)`; `evaluate_p17(*, s10, s11, authority_tuple,
  design_record_digest)`.

- [ ] **Step 1: Write the failing test**

```python
"""S11/S12/S10 result artifacts and P14/P15/P16/P17."""
from __future__ import annotations

import json

from gate0.feasibility.macos_stage_b_evidence_results import (
    S10_EXCLUDED_FIELDS, build_reproducibility_attestation, build_result_manifest,
    build_verification_record, evaluate_p14, evaluate_p15, evaluate_p16, evaluate_p17,
)

AUTHORITY = {"base_controller_commit": "a" * 40, "applicable_spec_blob": "b" * 40,
             "applicable_plan_blob": "c" * 40, "design_record_blob": "d" * 40,
             "decision_record_id": "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
             "generation_ordinal": 1, "generation_identity": "e" * 64}


def test_verification_record_carries_digests_results_and_authority():
    record = json.loads(build_verification_record(
        authority_tuple=AUTHORITY, anchored_digests={"S1": "1" * 64, "S2": "2" * 64,
                                                    "S3": "3" * 64, "S4": "4" * 64},
        predicate_results={"P1": "SATISFIED", "P7": "SATISFIED"},
        design_record_digest="9" * 40))
    assert record["anchored_digests"]["S1"] == "1" * 64
    assert record["predicate_results"]["P7"] == "SATISFIED"
    assert record["design_record"]["decision_record_id"] == AUTHORITY["decision_record_id"]
    assert record["design_record"]["digest"] == "9" * 40


def test_p14_and_p15_encode_reproducibility_and_non_vacuity():
    assert evaluate_p14(b"<plist/>", b"<plist/>") == ("SATISFIED", None, None)
    assert evaluate_p14(b"<plist/>", b"<plist>other</plist>")[2] == "RENDER_NOT_BYTE_REPRODUCIBLE"
    assert evaluate_p15(effective_diverged=True, non_effective_stable=True) == (
        "SATISFIED", None, None)
    assert evaluate_p15(effective_diverged=False, non_effective_stable=True)[2] == (
        "REPRODUCIBILITY_PROOF_VACUOUS")
    assert evaluate_p15(effective_diverged=True, non_effective_stable=False)[2] == (
        "REPRODUCIBILITY_PROOF_VACUOUS")


def test_p16_enforces_result_order_and_self_exclusion():
    s11 = build_verification_record(authority_tuple=AUTHORITY, anchored_digests={},
                                    predicate_results={}, design_record_digest="9" * 40)
    s12 = build_reproducibility_attestation(s1_digest="1" * 64, s2_digest="2" * 64,
                                            rerender_digest="2" * 64,
                                            perturbation_diverged=True,
                                            non_effective_stable=True)
    manifest_bytes = build_result_manifest(
        s0_commit="0" * 40, anchor_commit="7" * 40, seal_commit="5" * 40, seal_tree="6" * 40,
        member_blob_ids={"seal/identity.json": "8" * 40}, s11_digest="a" * 64, s12_digest="b" * 64,
        authority_tuple=AUTHORITY, design_record_digest="9" * 40)
    manifest = json.loads(manifest_bytes)
    assert manifest["seal_commit"] == "5" * 40 and manifest["seal_tree"] == "6" * 40
    assert set(manifest).isdisjoint(S10_EXCLUDED_FIELDS)
    assert evaluate_p16(created_order=("S11", "S12", "S10"), manifest=manifest) == (
        "SATISFIED", None, None)
    assert evaluate_p16(created_order=("S11", "S10", "S12"),
                        manifest=manifest)[2] == "RESULT_MANIFEST_NOT_FINAL"
    assert evaluate_p16(created_order=("S11", "S12", "S10"),
                        manifest={**manifest, "self_digest": "c" * 64})[2] == (
        "RESULT_MANIFEST_NOT_FINAL")


def test_p17_requires_the_record_and_the_generations_own_acknowledgement():
    s11 = json.loads(build_verification_record(
        authority_tuple=AUTHORITY, anchored_digests={}, predicate_results={},
        design_record_digest="9" * 40))
    s10 = json.loads(build_result_manifest(
        s0_commit="0" * 40, anchor_commit="7" * 40, seal_commit="5" * 40, seal_tree="6" * 40,
        member_blob_ids={}, s11_digest="a" * 64, s12_digest="b" * 64,
        authority_tuple=AUTHORITY, design_record_digest="9" * 40))
    assert evaluate_p17(s10=s10, s11=s11, authority_tuple=AUTHORITY,
                        design_record_digest="9" * 40) == ("SATISFIED", None, None)
    wrong_authority = {**AUTHORITY, "generation_identity": "f" * 64}
    assert evaluate_p17(s10=s10, s11=s11, authority_tuple=wrong_authority,
                        design_record_digest="9" * 40)[2] == "AUTHORITY_CONSUMPTION_NOT_RECORDED"
    assert evaluate_p17(s10={}, s11=s11, authority_tuple=AUTHORITY,
                        design_record_digest="9" * 40)[2] == (
        "AUTHORITY_CONSUMPTION_NOT_RECORDED")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_results.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""Result artifacts in the governed order S11 < S12 < S10 (§9.3) and P14/P15/P16/P17.

S10 is created last, is self-excluding, and is the post-seal identity home for B's commit SHA,
B's tree SHA and the member blob ids (P5b).  Every generation records the design-record id, its
resolved digest and its OWN provenance acknowledgement independently -- there is no
cross-generation digest chain and no first-consumer semantics (§10.4, P17).
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from gate0.canonical_json import canonical_text
from gate0.feasibility.macos_stage_b_evidence_constants import PredicateResult, failed, satisfied

RESULT_ORDER = ("S11", "S12", "S10")
S10_EXCLUDED_FIELDS = frozenset({"self_digest", "own_commit", "own_tree", "package_commit"})
_DESIGN_RECORD_ID = "GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20"


def build_verification_record(*, authority_tuple: Mapping[str, Any],
                              anchored_digests: Mapping[str, str],
                              predicate_results: Mapping[str, str],
                              design_record_digest: str) -> bytes:
    return canonical_text({
        "anchored_digests": dict(anchored_digests),
        "predicate_results": dict(predicate_results),
        "authority_tuple": dict(authority_tuple),
        "design_record": {"decision_record_id": _DESIGN_RECORD_ID,
                          "digest": design_record_digest,
                          "acknowledged_at": "N1"},
    }).encode("utf-8")


def build_reproducibility_attestation(*, s1_digest: str, s2_digest: str, rerender_digest: str,
                                      perturbation_diverged: bool,
                                      non_effective_stable: bool) -> bytes:
    return canonical_text({
        "s1_digest": s1_digest, "s2_digest": s2_digest, "rerender_digest": rerender_digest,
        "byte_identical": s2_digest == rerender_digest,
        "non_vacuity": {"effective_diverged": perturbation_diverged,
                        "non_effective_stable": non_effective_stable},
    }).encode("utf-8")


def build_result_manifest(*, s0_commit: str, anchor_commit: str, seal_commit: str, seal_tree: str,
                          member_blob_ids: Mapping[str, str], s11_digest: str, s12_digest: str,
                          authority_tuple: Mapping[str, Any],
                          design_record_digest: str) -> bytes:
    return canonical_text({
        "s0_commit": s0_commit, "anchor_commit": anchor_commit, "seal_commit": seal_commit,
        "seal_tree": seal_tree, "member_blob_ids": dict(member_blob_ids),
        "s11_digest": s11_digest, "s12_digest": s12_digest,
        "authority_tuple": dict(authority_tuple),
        "design_record": {"decision_record_id": _DESIGN_RECORD_ID,
                          "digest": design_record_digest, "acknowledged_at": "N1"},
    }).encode("utf-8")


def evaluate_p14(s2_bytes: bytes, rerender_bytes: bytes) -> PredicateResult:
    if s2_bytes != rerender_bytes:
        return failed("RENDER_NOT_BYTE_REPRODUCIBLE", "re-render differs from S2")
    return satisfied()


def evaluate_p15(*, effective_diverged: bool, non_effective_stable: bool) -> PredicateResult:
    if not effective_diverged or not non_effective_stable:
        return failed("REPRODUCIBILITY_PROOF_VACUOUS", "perturbation pattern is not discriminating")
    return satisfied()


def evaluate_p16(*, created_order: Sequence[str],
                 manifest: Mapping[str, Any]) -> PredicateResult:
    if tuple(created_order) != RESULT_ORDER:
        return failed("RESULT_MANIFEST_NOT_FINAL", f"created order {tuple(created_order)}")
    if set(manifest) & S10_EXCLUDED_FIELDS:
        return failed("RESULT_MANIFEST_NOT_FINAL", "manifest carries an excluded field")
    return satisfied()


def evaluate_p17(*, s10: Mapping[str, Any], s11: Mapping[str, Any],
                 authority_tuple: Mapping[str, Any],
                 design_record_digest: str) -> PredicateResult:
    for label, record in (("S10", s10), ("S11", s11)):
        design = record.get("design_record") if isinstance(record, Mapping) else None
        if not isinstance(design, Mapping):
            return failed("AUTHORITY_CONSUMPTION_NOT_RECORDED", f"{label} has no design record")
        if design.get("decision_record_id") != _DESIGN_RECORD_ID:
            return failed("AUTHORITY_CONSUMPTION_NOT_RECORDED", f"{label} decision id")
        if design.get("digest") != design_record_digest:
            return failed("AUTHORITY_CONSUMPTION_NOT_RECORDED", f"{label} digest")
        if design.get("acknowledged_at") != "N1":
            return failed("AUTHORITY_CONSUMPTION_NOT_RECORDED", f"{label} acknowledgement")
        if record.get("authority_tuple") != dict(authority_tuple):
            return failed("AUTHORITY_CONSUMPTION_NOT_RECORDED", f"{label} authority tuple")
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_results.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_results.py \
        tests/gate0/unit/test_evidence_dag_results.py
git commit -m "feat(evidence-dag): add S11/S12/S10 result artifacts with P14/P15/P16/P17"
```

---

## Task 13: Additive evidence package `S13` (P21, P25)

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task produces no target-Mac runtime evidence and executes no live Stage-B probe.

**Files:**
- Create: `src/gate0/feasibility/macos_stage_b_evidence_package.py`
- Test: `tests/gate0/unit/test_evidence_dag_package.py`

**Interfaces:**
- Consumes: `macos_stage_b_evidence_git.GitObjectStore`;
  `macos_stage_b_evidence_constants` (`FORBIDDEN_PERSONAL_CLASSES`, `failed`, `satisfied`).
- Produces: `PACKAGE_RESULT_PATHS`; `S8_PATH`; `PackageRecord` dataclass (`commit_sha`, `parent_sha`,
  `added_paths`); `create_evidence_package(store, *, seal_commit, anchor_commit, result_artifacts:
  Mapping[str, bytes], s8_bytes: bytes, ledger_path: str | None = None) -> PackageRecord`;
  `evaluate_p21(store, *, package_commit, anchor_commit, seal_commit) -> PredicateResult`;
  `evaluate_p25(store, *, package_commit, ledger_path: str | None = None) -> PredicateResult`.

- [ ] **Step 1: Write the failing test**

```python
"""S13 additive evidence package, additivity per hop and the raw-discovery prohibition."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_package import (
    PACKAGE_RESULT_PATHS, S8_PATH, create_evidence_package, evaluate_p21, evaluate_p25,
)


@pytest.fixture
def repo(tmp_path: Path) -> GitObjectStore:
    path = tmp_path / "repo"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True)
    return GitObjectStore(path)


@pytest.fixture
def graph(repo: GitObjectStore):
    anchor_blob = repo.write_blob(b"anchor-input\n")
    anchor = repo.create_commit(repo.create_tree({"inputs/S1.render-input.json": anchor_blob}),
                                (), "anchor")
    seal_blob = repo.write_blob(b"sealed-member\n")
    seal = repo.create_commit(repo.create_tree({"inputs/S1.render-input.json": anchor_blob,
                                                "seal/identity.json": seal_blob}), (anchor,), "seal")
    return repo, anchor, seal


def test_package_parents_are_anchor_then_seal_and_adds_result_paths(graph):
    repo, anchor, seal = graph
    record = create_evidence_package(
        repo, seal_commit=seal, anchor_commit=anchor,
        result_artifacts={"S11": b"verification\n", "S12": b"attestation\n", "S10": b"manifest\n"},
        s8_bytes=b"<plist/>\n")
    assert repo.parent_of(record.commit_sha) == seal
    assert set(record.added_paths) == ({S8_PATH} | set(PACKAGE_RESULT_PATHS.values()))
    assert evaluate_p21(repo, package_commit=record.commit_sha, anchor_commit=anchor,
                        seal_commit=seal) == ("SATISFIED", None, None)


def test_p21_fails_on_modification_between_anchor_and_seal(graph):
    repo, anchor, seal = graph
    changed = repo.write_blob(b"mutated-anchor-input\n")
    mutated_seal = repo.create_commit(
        repo.create_tree({"inputs/S1.render-input.json": changed,
                          "seal/identity.json": repo.write_blob(b"sealed-member\n")}),
        (anchor,), "mutated-seal")
    status, _detail, code = evaluate_p21(repo, package_commit=mutated_seal, anchor_commit=anchor,
                                        seal_commit=mutated_seal)
    assert (status, code) == ("FAILED", "EVIDENCE_PACKAGE_NOT_ADDITIVE")


def test_p21_fails_when_seal_path_changes_between_seal_and_package(graph):
    repo, anchor, seal = graph
    record = create_evidence_package(repo, seal_commit=seal, anchor_commit=anchor,
                                     result_artifacts={"S11": b"v\n", "S12": b"a\n", "S10": b"m\n"},
                                     s8_bytes=b"<plist/>\n")
    # Rewrite the sealed member inside the package: a hybrid artifact.
    tree = {**repo.list_tree(record.commit_sha),
            "seal/identity.json": repo.write_blob(b"rewritten\n")}
    hybrid = repo.create_commit(repo.create_tree(tree), (record.commit_sha,), "hybrid")
    status, _detail, code = evaluate_p21(repo, package_commit=hybrid, anchor_commit=anchor,
                                        seal_commit=seal)
    assert (status, code) == ("FAILED", "EVIDENCE_PACKAGE_NOT_ADDITIVE")


def test_p25_rejects_raw_discovery_digest_in_package_or_ledger(graph):
    repo, anchor, seal = graph
    clean = create_evidence_package(repo, seal_commit=seal, anchor_commit=anchor,
                                    result_artifacts={"S11": b"v\n", "S12": b"a\n", "S10": b"m\n"},
                                    s8_bytes=b"<plist/>\n")
    assert evaluate_p25(repo, package_commit=clean.commit_sha) == ("SATISFIED", None, None)
    tainted = create_evidence_package(repo, seal_commit=seal, anchor_commit=anchor,
                                      result_artifacts={"S11": b'{"raw_discovery_sha256":"x"}\n',
                                                        "S12": b"a\n", "S10": b"m\n"},
                                      s8_bytes=b"<plist/>\n")
    status, _detail, code = evaluate_p25(repo, package_commit=tainted.commit_sha)
    assert (status, code) == ("FAILED", "RAW_DISCOVERY_RETAINED")
```

Additional required RED/GREEN cases in test_evidence_dag_package.py:

~~~python
def test_p21_allows_only_lawful_additions(graph):
    repo, anchor, seal = graph
    record = create_evidence_package(
        repo, seal_commit=seal, anchor_commit=anchor,
        result_artifacts={"S11": b"v\n", "S12": b"a\n", "S10": b"m\n"},
        s8_bytes=b"<plist/>\n")
    assert repo.diff_name_status(anchor, seal, diff_filter="MDRT") == {}
    assert repo.diff_name_status(seal, record.commit_sha, diff_filter="MDRT") == {}
    assert set(record.added_paths) == ({S8_PATH} | set(PACKAGE_RESULT_PATHS.values()))

def test_p21_fails_on_deletion_rename_and_type_change(graph):
    repo, anchor, seal = graph

    deleted_tree = dict(repo.list_tree(seal)); deleted_tree.pop("inputs/S1.render-input.json")
    deleted = repo.create_commit(repo.create_tree(deleted_tree), (anchor,), "deleted-anchor-path")
    assert evaluate_p21(repo, package_commit=deleted, anchor_commit=anchor,
                        seal_commit=deleted)[2] == "EVIDENCE_PACKAGE_NOT_ADDITIVE"

    renamed_tree = dict(repo.list_tree(seal)); oid = renamed_tree.pop("seal/identity.json")
    renamed_tree["seal/renamed.json"] = oid
    renamed_package = repo.create_commit(repo.create_tree(renamed_tree), (seal,), "renamed-seal-path")
    assert evaluate_p21(repo, package_commit=renamed_package, anchor_commit=anchor,
                        seal_commit=seal)[2] == "EVIDENCE_PACKAGE_NOT_ADDITIVE"

    child = repo.write_blob(b"child\n")
    typed = repo.create_commit(
        repo.create_tree({"inputs/S1.render-input.json/child.txt": child,
                          "seal/identity.json": repo.write_blob(b"sealed-member\n")}),
        (anchor,), "type-change")
    assert repo.diff_name_status(anchor, typed, diff_filter="MDRT")
    assert evaluate_p21(repo, package_commit=typed, anchor_commit=anchor,
                        seal_commit=typed)[2] == "EVIDENCE_PACKAGE_NOT_ADDITIVE"
~~~

The existing modification tests remain required. No legal addition may be rejected merely because it has status A.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_package.py -q`
Expected: FAIL — `ModuleNotFoundError`

- [ ] **Step 3: Write minimal implementation**

```python
"""S13 -- the additive evidence package and the raw-discovery prohibition.

S13 is a pure-addition descendant of S9 with ``parent(S13) = S9``: no modification, deletion,
rename or type-change at either hop, and every S7/S9 path is byte-identical in S13's tree.  Raw
host discovery is never a tracked artifact at any stage, including the run ledger (P25).
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass

from gate0.feasibility.macos_stage_b_evidence_constants import (
    FORBIDDEN_PERSONAL_CLASSES, PredicateResult, failed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore

PACKAGE_RESULT_PATHS = {"S11": "results/S11.verification-record.json",
                        "S12": "results/S12.reproducibility-attestation.json",
                        "S10": "results/S10.result-manifest.json"}
S8_PATH = "s8/codesign-entitlements.txt"
_RAW_DISCOVERY_TOKENS = ("raw_discovery", "host_discovery", "discovery_sha256",
                         "discovery_fingerprint")


@dataclass(frozen=True)
class PackageRecord:
    commit_sha: str
    parent_sha: str
    added_paths: dict[str, str]


def create_evidence_package(store: GitObjectStore, *, seal_commit: str, anchor_commit: str,
                            result_artifacts: Mapping[str, bytes], s8_bytes: bytes,
                            ledger_path: str | None = None,
                            message: str = "gate0(evidence-dag): evidence package S13") -> PackageRecord:
    if set(result_artifacts) != set(PACKAGE_RESULT_PATHS):
        raise ValueError(f"PACKAGE_RESULT_SET_MISMATCH:{sorted(result_artifacts)}")
    seal_paths = store.list_tree(seal_commit)
    payloads = dict(seal_paths)
    payloads.update({PACKAGE_RESULT_PATHS[name]: store.write_blob(data)
                     for name, data in result_artifacts.items()})
    payloads[S8_PATH] = store.write_blob(s8_bytes)
    added = {path: blob for path, blob in payloads.items() if path not in seal_paths}
    tree_sha = store.create_tree(payloads)
    commit_sha = store.create_commit(tree_sha, (store.rev_parse(seal_commit),), message)
    return PackageRecord(commit_sha=commit_sha, parent_sha=store.rev_parse(seal_commit),
                         added_paths=added)


def evaluate_p21(store: GitObjectStore, *, package_commit: str, anchor_commit: str,
                 seal_commit: str) -> PredicateResult:
    for left, right in ((anchor_commit, seal_commit), (seal_commit, package_commit),
                        (anchor_commit, package_commit)):
        if store.diff_name_status(left, right, diff_filter="MDRT"):
            return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE", f"{left[:8]}..{right[:8]} is not additive")
    for path, blob_id in store.list_tree(anchor_commit).items():
        if store.blob_at(package_commit, path) != blob_id:
            return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE", f"anchor path changed: {path}")
    for path, blob_id in store.list_tree(seal_commit).items():
        if store.blob_at(package_commit, path) != blob_id:
            return failed("EVIDENCE_PACKAGE_NOT_ADDITIVE", f"seal path changed: {path}")
    return satisfied()


def evaluate_p25(store: GitObjectStore, *, package_commit: str,
                 ledger_path: str | None = None) -> PredicateResult:
    surfaces = [store.read_bytes(package_commit, path)
                for path in store.list_tree(package_commit)]
    if ledger_path is not None:
        surfaces.append(store.read_bytes(package_commit, ledger_path)
                        if store.blob_at(package_commit, ledger_path) else b"")
    for payload in surfaces:
        text = payload.decode("utf-8", "ignore")
        lowered = text.lower()
        for token in _RAW_DISCOVERY_TOKENS:
            if token in lowered:
                return failed("RAW_DISCOVERY_RETAINED", token)
        for class_name, pattern in FORBIDDEN_PERSONAL_CLASSES.items():
            if re.search(pattern, text, re.IGNORECASE):
                return failed("RAW_DISCOVERY_RETAINED", class_name)
    return satisfied()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_package.py -q`
Expected: pytest exits 0; reconcile collected nodes with the mechanically derived per-task count in `Deterministic Plan-Lint Contract`.

- [ ] **Step 5: Run the regression subset**

Run: `PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q`
Expected: pytest exits 0; record the actual reported count in the implementation run and compare it with the mechanically derived task/test manifest.

- [ ] **Step 6: Commit**

```bash
git add src/gate0/feasibility/macos_stage_b_evidence_package.py \
        tests/gate0/unit/test_evidence_dag_package.py
git commit -m "feat(evidence-dag): add S13 additive package with P21 additivity and P25 prohibition"
```

---

## Task 14: Complete predicate registry, Tier-1 gate, P22/P23 and mechanical coverage

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE.

**Files:**
- Create: src/gate0/feasibility/macos_stage_b_evidence_gate.py
- Test: tests/gate0/unit/test_evidence_dag_tier1_gate.py

**Governing design:** §5.2, §14.2, §15 V-18. The registry has exactly the 29 certified predicate ids. This task, not Task 15, owns registry population because Tasks 1-13 already own every non-gate predicate implementation. P22 and P23 are local to this module; P24 is imported from Task 5; P10 is imported from Task 3.

**Owned interfaces:** REGISTRY, populate_registry(), evaluate_p22(), evaluate_p23(), evaluate_tier1_gate(), reverification_row_21(), tier0_escape_present(), extract_spec_predicate_ids(spec_text).

- [ ] **Step 1 — RED**

Write tests/gate0/unit/test_evidence_dag_tier1_gate.py:

~~~python
import hashlib
from pathlib import Path
from gate0.feasibility.macos_stage_b_evidence_constants import EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS
from gate0.feasibility.macos_stage_b_evidence_gate import (
    REGISTRY, evaluate_p22, evaluate_p23, evaluate_tier1_gate, extract_spec_predicate_ids,
    populate_registry, reverification_row_21, tier0_escape_present,
)

ROOT = Path(__file__).parents[3]
SPEC = ROOT / "docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md"

def test_spec_table_constants_registry_are_a_mechanical_bijection():
    spec_ids = extract_spec_predicate_ids(SPEC.read_text(encoding="utf-8"))
    populate_registry()
    assert len(spec_ids) == 29
    assert len(set(spec_ids)) == 29
    assert set(spec_ids) == set(EVIDENCE_DAG_PREDICATE_IDS) == set(REGISTRY)
    assert {"P10", "P22", "P23", "P24"} <= set(REGISTRY)

def test_p23_covers_every_machine_predicate_except_itself_including_p22():
    assert evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS) == ("SATISFIED", None, None)
    all_guarded = {p for row in TIER1_ROWS for p in row["predicates"]}
    assert set(EVIDENCE_DAG_PREDICATE_IDS) - {"P23"} <= all_guarded
    assert "P22" in all_guarded
    narrowed = tuple(row for row in TIER1_ROWS if "P22" not in row["predicates"])
    assert evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, narrowed)[2] == "GATE_COVERAGE_INCOMPLETE"

def test_tier1_rows_have_exact_18_1_1_1_shape():
    kinds = [row["kind"] for row in TIER1_ROWS]
    assert kinds.count("capability") == 18
    assert TIER1_ROWS[18]["predicates"] == ("P22",)
    assert TIER1_ROWS[19]["predicates"] == ("P23",)
    assert TIER1_ROWS[20]["predicates"] == ()

def test_p22_is_conjunction_of_18_capability_rows():
    class R:
        def __init__(self, rows): self.rows = rows
    passing = R({row["row"]: ("SATISFIED", None, None)
                 for row in TIER1_ROWS if row["kind"] == "capability"})
    assert evaluate_p22(passing)[0] == "SATISFIED"
    failing = R({**passing.rows, 7: ("FAILED", "b1",
                 "BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE")})
    assert evaluate_p22(failing)[2] == "GENERATION_B_TIER1_GATE_UNMET"

def test_missing_runtime_capability_stays_not_observed_and_no_tier0_escape():
    result = evaluate_tier1_gate()
    assert result.tier1_gate_state() == "NOT_OBSERVED"
    assert all(value[0] == "NOT_OBSERVED" for value in result.rows.values())
    assert tier0_escape_present() is False

def test_registry_functions_have_exactly_one_owner_module():
    populate_registry()
    owner = {pid: fn.__module__ for pid, fn in REGISTRY.items()}
    assert owner["P10"].endswith("macos_stage_b_evidence_macho")
    assert owner["P22"].endswith("macos_stage_b_evidence_gate")
    assert owner["P23"].endswith("macos_stage_b_evidence_gate")
    assert owner["P24"].endswith("macos_stage_b_evidence_snapshot")
    assert len(owner) == 29
~~~

Add this row-21 RED/GREEN test after the six registry/gate tests:

~~~python
def test_row_21_reverifies_from_seal_bytes_without_codesign(signed_image_builder):
    blob = lambda magic, p: bytes.fromhex(magic) + (8 + len(p)).to_bytes(4, "big") + p
    slots = {-1:b"info-plist",-2:blob("fade0c01", b"requirements-bytes"),-3:b"code-resources",
             -5:blob("fade7171", b"<plist>ent</plist>"),
             -7:blob("fade7172", b"der-bytes"),-4:b"",-6:b""}
    data = signed_image_builder(special_slots=slots)
    from gate0.feasibility.macos_stage_b_evidence_macho import parse_signed_executable_bytes
    image = parse_signed_executable_bytes(data)
    members = {
        "seal/CodeDirectory.bin": image.code_directory_bytes,
        "seal/code-region.bin": data[:image.fields.code_limit],
        "seal/Info.plist": b"info-plist",
        "seal/CodeResources": b"code-resources",
        "seal/Entitlements.blob": image.members[0x5],
        "seal/DER-Entitlements.blob": image.members[0x7],
    }
    s8 = b"<?xml version=\"1.0\"?><plist><dict/></plist>\n"
    s8_sha256 = hashlib.sha256(s8).hexdigest()
    assert reverification_row_21(
        members, image, s8_bytes=s8, expected_s8_sha256=s8_sha256) == (
            "SATISFIED", None, None)
    tampered = dict(members); tampered["seal/Info.plist"] = b"tampered"
    assert reverification_row_21(
        tampered, image, s8_bytes=s8, expected_s8_sha256=s8_sha256)[2] == (
            "SEAL_PROJECTION_ELISION_INVALID")
    assert reverification_row_21(
        members, image, s8_bytes=s8 + b"x", expected_s8_sha256=s8_sha256)[2] == (
            "S8_NOT_RETAINED_EXACTLY")
~~~

Task 3's low-level fixture structure tests must pass before this higher-level test is relied upon.

RED:
~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_tier1_gate.py -q
~~~
Expected: module absent.

- [ ] **Step 2 — minimal implementation**

~~~python
from __future__ import annotations
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Callable

from gate0.feasibility.macos_stage_b_evidence_constants import (
    EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS, PredicateResult, failed, not_observed, satisfied,
)
from gate0.feasibility.macos_stage_b_evidence_macho import SignedExecutableImage, sha256_hex

REGISTRY: dict[str, Callable[..., PredicateResult]] = {}

def extract_spec_predicate_ids(spec_text: str) -> tuple[str, ...]:
    match = re.search(r"### 5\.2.*?(?=\n## 6\.)", spec_text, re.S)
    if match is None:
        raise ValueError("SPEC_PREDICATE_TABLE_NOT_FOUND")
    return tuple(re.findall(r"^\|\s*\*\*(P\d+(?:[abc])?)\*\*\s*\|", match.group(0), re.M))

def evaluate_p23(predicate_ids: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> PredicateResult:
    guarded = {pred for row in rows for pred in row["predicates"]}
    missing = sorted(set(predicate_ids) - {"P23"} - guarded)
    return failed("GATE_COVERAGE_INCOMPLETE", ",".join(missing)) if missing else satisfied()

def evaluate_p22(results: Any) -> PredicateResult:
    capability = [row["row"] for row in TIER1_ROWS if row["kind"] == "capability"]
    failing = [str(row) for row in capability
               if results.rows.get(row, ("NOT_OBSERVED",))[0] != "SATISFIED"]
    return failed("GENERATION_B_TIER1_GATE_UNMET", ",".join(failing)) if failing else satisfied()

def populate_registry() -> None:
    from gate0.feasibility import (
        macos_stage_b_evidence_anchor as anchor,
        macos_stage_b_evidence_authority as authority,
        macos_stage_b_evidence_macho as macho,
        macos_stage_b_evidence_package as package,
        macos_stage_b_evidence_projection as projection,
        macos_stage_b_evidence_references as references,
        macos_stage_b_evidence_retention as retention,
        macos_stage_b_evidence_results as results,
        macos_stage_b_evidence_s8 as s8,
        macos_stage_b_evidence_seal as seal,
        macos_stage_b_evidence_snapshot as snapshot,
    )
    bindings = {
        "P1": authority.evaluate_p1, "P2": authority.evaluate_p2,
        "P3a": snapshot.evaluate_p3a, "P3b": snapshot.evaluate_p3b, "P4": snapshot.evaluate_p4,
        "P5a": seal.evaluate_p5a, "P5b": seal.evaluate_p5b, "P6": seal.evaluate_p6,
        "P7": s8.evaluate_p7, "P8": s8.evaluate_p8, "P9": s8.evaluate_p9,
        "P10": macho.evaluate_p10,
        "P11": projection.evaluate_p11, "P12": projection.evaluate_p12,
        "P13": projection.evaluate_p13,
        "P14": results.evaluate_p14, "P15": results.evaluate_p15,
        "P16": results.evaluate_p16, "P17": results.evaluate_p17,
        "P18a": anchor.evaluate_p18a, "P18b": anchor.evaluate_p18b,
        "P18c": anchor.evaluate_p18c,
        "P19": references.evaluate_p19, "P20": retention.evaluate_p20,
        "P21": package.evaluate_p21, "P22": evaluate_p22, "P23": evaluate_p23,
        "P24": snapshot.evaluate_p24, "P25": package.evaluate_p25,
    }
    if set(bindings) != set(EVIDENCE_DAG_PREDICATE_IDS):
        raise RuntimeError("PREDICATE_REGISTRY_GAP")
    REGISTRY.clear(); REGISTRY.update(bindings)

@dataclass(frozen=True)
class Tier1Result:
    rows: dict[int, PredicateResult] = field(default_factory=dict)
    aggregate: PredicateResult = ("NOT_OBSERVED", None, None)
    coverage: PredicateResult = ("NOT_OBSERVED", None, None)
    def tier1_gate_state(self) -> str:
        if self.aggregate[0] == self.coverage[0] == "SATISFIED": return "SATISFIED"
        if "NOT_OBSERVED" in (self.aggregate[0], self.coverage[0]): return "NOT_OBSERVED"
        return "FAILED"

def evaluate_tier1_gate(capability_results: Mapping[int, PredicateResult] | None = None) -> Tier1Result:
    """Registry completeness never upgrades capability evidence. Omitted rows remain NOT_OBSERVED."""
    populate_registry()
    provided = dict(capability_results or {})
    rows: dict[int, PredicateResult] = {}
    for row in TIER1_ROWS:
        if row["kind"] != "capability":
            continue
        rows[row["row"]] = provided.get(
            row["row"], not_observed("GENERATION_B_TIER1_GATE_UNMET", "capability not observed"))
    coverage = evaluate_p23(EVIDENCE_DAG_PREDICATE_IDS, TIER1_ROWS)
    if any(value[0] == "NOT_OBSERVED" for value in rows.values()):
        aggregate = not_observed("GENERATION_B_TIER1_GATE_UNMET", "one or more capability rows not observed")
    else:
        aggregate = evaluate_p22(Tier1Result(rows=rows))
    return Tier1Result(rows=rows, aggregate=aggregate, coverage=coverage)

def reverification_row_21(members: Mapping[str, bytes],
                          image: SignedExecutableImage, *,
                          s8_bytes: bytes, expected_s8_sha256: str) -> PredicateResult:
    if sha256_hex(s8_bytes) != expected_s8_sha256:
        return failed("S8_NOT_RETAINED_EXACTLY", "retained S8 digest mismatch")
    if sha256_hex(members["seal/CodeDirectory.bin"]) != sha256_hex(image.code_directory_bytes):
        return failed("SEAL_PROJECTION_ELISION_INVALID", "CodeDirectory identity mismatch")
    for slot, name in ((-1, "seal/Info.plist"), (-3, "seal/CodeResources"),
                       (-5, "seal/Entitlements.blob"), (-7, "seal/DER-Entitlements.blob")):
        if sha256_hex(members[name]) != image.special_slot_digests[slot]:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"slot {slot} mismatch")
    for slot in (-4, -6):
        if image.special_slot_digests[slot] != "0" * image.fields.hash_size * 2:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"unbound slot {slot}")
    region = members["seal/code-region.bin"]
    page = 2 ** image.fields.page_size_log2
    for index, expected in enumerate(image.code_slot_digests):
        if sha256_hex(region[index * page:(index + 1) * page]) != expected:
            return failed("SEAL_PROJECTION_ELISION_INVALID", f"code slot {index}")
    return satisfied()

def tier0_escape_present() -> bool:
    return False
~~~

Row 21 is not a predicate and is never inserted in REGISTRY.

- [ ] **Step 3 — GREEN and zero-gap proof**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_tier1_gate.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
~~~

Expected: exit 0. The first test mechanically derives the spec-table ↔ constants ↔ registry bijection. The second mechanically derives the P23 zero-gap state including P22. No prose gap count substitutes for these checks.

- [ ] **Step 4 — commit boundary**

Changed-file set equals commit-file set:
- src/gate0/feasibility/macos_stage_b_evidence_gate.py
- tests/gate0/unit/test_evidence_dag_tier1_gate.py

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_gate.py tests/gate0/unit/test_evidence_dag_tier1_gate.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): close 29-predicate Tier-1 registry mechanically"
~~~

Stop/refusal: any missing predicate, any P23 gap, or any attempt to make a missing runtime capability count as SATISFIED stops the task.

---

## Task 15: N1…N8 orchestration facade and verifier-only CLI

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. This task never builds, signs, launches a signed app, runs Generation B, or performs provider/network activity.

**Files:**
- Create: src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py
- Create: scripts/stage-b-evidence-dag.py
- Test: tests/gate0/unit/test_evidence_dag_orchestrator.py
- Test: tests/gate0/unit/test_stage_b_evidence_dag_cli.py

**Governing design:** TABLE-STAGES/TABLE-EDGES/TABLE-NONEDGES, N4a≺N4b, N6a≺N6b≺N6c, P6 verifier-derived subject, N8 Tier-1 gate. The CLI is verifier-only. Build/sign remains Task 16 and later owner-gated; live Stage B has no CLI command here.

**Declared and implemented EvidenceDagRun methods — exactly one owner, Task 15:**
- enter(stage)
- enter_substage(substage)
- authority(ancestry_commit)
- snapshot(...)
- anchor(snapshot)
- seal(projection, bundle_identifier)
- prepare_sealed_destination(build_root) — verifier-only construction; no final destination argument
- measure(capture, embedded_payload)
- results(...)
- package(result_artifacts)
- verify_package(package_commit, anchor_commit, seal_commit)
- inspect_seal(seal_commit)
- tier1_state(capability_results=None)
- execute_generation_b() — hard refusal only.

No other EvidenceDagRun method is declared. Registry population belongs only to Task 14.

**CLI commands and real method ownership:**
- tier1-gate → EvidenceDagRun.tier1_state
- verify-package → EvidenceDagRun.verify_package
- inspect-seal → EvidenceDagRun.inspect_seal, added below as a read-only method calling seal_member_bytes
There is no prebuild/seal/measure/results/package CLI command in this revision. Those operations are typed Python orchestration methods, preventing a caller-authored bundle path surface. No command is a permanent sentinel.

- [ ] **Step 1 — RED**

Write tests/gate0/unit/test_evidence_dag_orchestrator.py:

~~~python
from __future__ import annotations
import inspect, subprocess
from pathlib import Path
import pytest

from gate0.feasibility.macos_stage_b_evidence_constants import STAGE_IDS, SUBSTAGE_IDS
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_orchestrator import (
    STAGE_ORDER, SUBSTAGE_ORDER, EvidenceDagRun, StageOrderError,
)

@pytest.fixture
def run(tmp_path: Path):
    p = tmp_path / "repo"; p.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(p)], check=True)
    store = GitObjectStore(p)
    s0 = store.create_commit(store.create_tree({"README.md": store.write_blob(b"head\n")}), (), "s0")
    return EvidenceDagRun(store, base_commit=s0, s0_commit=s0)

def test_stage_and_substage_order_is_exact(run):
    assert STAGE_ORDER == STAGE_IDS
    assert SUBSTAGE_ORDER == {"N4": ("N4a", "N4b"), "N6": ("N6a", "N6b", "N6c")}
    with pytest.raises(StageOrderError): run.enter("N4")
    for stage in ("N0", "N1", "N2", "N3"): run.enter(stage)
    run.enter("N4")
    with pytest.raises(StageOrderError): run.enter_substage("N4b")
    run.enter_substage("N4a"); run.enter_substage("N4b")
    for stage in ("N5", "N6"): run.enter(stage)
    with pytest.raises(StageOrderError, match="GENERATION_B_TIER1_GATE_UNMET"):
        run.enter("N7")
    all_pass = {row: ("SATISFIED", None, None) for row in range(1, 19)}
    run.enter("N7", capability_results=all_pass)
    with pytest.raises(StageOrderError, match="GENERATION_B_TIER1_GATE_UNMET"):
        run.enter("N8")
    run.enter("N8", capability_results=all_pass)
    assert run.completed[-1] == "N8"

def test_declared_method_set_is_implemented_once_on_evidence_dag_run():
    expected = {"enter", "enter_substage", "authority", "snapshot", "anchor", "seal", "measure",
                "results", "package", "verify_package", "inspect_seal", "prepare_sealed_destination",
                "tier1_state", "execute_generation_b"}
    actual = {name for name, value in vars(EvidenceDagRun).items()
              if callable(value) and not name.startswith("_")}
    assert actual == expected

def test_measure_has_no_bundle_or_path_parameter():
    params = set(inspect.signature(EvidenceDagRun.measure).parameters)
    assert params == {"self", "capture", "embedded_payload"}
    assert not {"app", "bundle", "bundle_path", "path"} & params

def test_verifier_constructs_generation_scoped_destination_under_scratch(run, tmp_path):
    from types import SimpleNamespace
    from gate0.feasibility.macos_stage_b_evidence_seal import DestinationExistsError
    run.artifacts["authority"] = SimpleNamespace(generation_identity="e" * 64)
    scratch = tmp_path / "scratch"
    destination = run.prepare_sealed_destination(scratch)
    assert destination == scratch / ("sealed-" + "e" * 64)
    assert (destination / ".exclusive").is_file()
    with pytest.raises(DestinationExistsError):
        run.prepare_sealed_destination(scratch)
    with pytest.raises(StageOrderError, match="BUILD_ROOT_MUST_BE_SCRATCH"):
        run.prepare_sealed_destination(run.store.repo_root / "tracked")

def test_generation_b_execution_is_hard_refusal(run):
    with pytest.raises(StageOrderError, match="GENERATION_B_MUST_NOT_EXECUTE"):
        run.execute_generation_b()
~~~

Write tests/gate0/unit/test_stage_b_evidence_dag_cli.py:

~~~python
import importlib.util
from pathlib import Path

ROOT = Path(__file__).parents[3]
spec = importlib.util.spec_from_file_location("stage_b_evidence_dag",
                                               ROOT / "scripts/stage-b-evidence-dag.py")
cli = importlib.util.module_from_spec(spec); spec.loader.exec_module(cli)

def test_cli_has_only_real_verifier_methods():
    parser = cli.build_parser()
    sub = next(a for a in parser._actions if getattr(a, "choices", None))
    assert set(sub.choices) == {"tier1-gate", "verify-package", "inspect-seal"}
    assert "NOT_WIRED" not in (ROOT / "scripts/stage-b-evidence-dag.py").read_text()

def test_cli_has_no_live_or_bundle_path_surface():
    text = (ROOT / "scripts/stage-b-evidence-dag.py").read_text()
    for forbidden in ("--app", "--bundle", "--bundle-path", "live-probe", "execute-generation-b"):
        assert forbidden not in text
~~~

RED commands:
~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_orchestrator.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
~~~
Expected: modules absent.

- [ ] **Step 2 — minimal orchestrator**

~~~python
from __future__ import annotations
from pathlib import Path
from typing import Any
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_gate import evaluate_tier1_gate

STAGE_ORDER = ("N0","N1","N2","N3","N4","N5","N6","N7","N8")
SUBSTAGE_ORDER = {"N4": ("N4a","N4b"), "N6": ("N6a","N6b","N6c")}

class StageOrderError(RuntimeError): pass

class EvidenceDagRun:
    def __init__(self, store: GitObjectStore, *, base_commit: str, s0_commit: str) -> None:
        self.store = store
        self.base_commit = store.rev_parse(base_commit)
        self.s0_commit = store.rev_parse(s0_commit)
        self.completed: tuple[str, ...] = ()
        self.substages: tuple[str, ...] = ()
        self.artifacts: dict[str, Any] = {}

    def enter(self, stage: str, *, capability_results=None) -> None:
        if stage not in STAGE_ORDER or stage != STAGE_ORDER[len(self.completed)]:
            raise StageOrderError(f"STAGE_OUT_OF_ORDER:{stage}")
        if stage in ("N7", "N8"):
            state = evaluate_tier1_gate(capability_results).tier1_gate_state()
            if state != "SATISFIED":
                raise StageOrderError("GENERATION_B_TIER1_GATE_UNMET")
        self.completed = (*self.completed, stage)

    def enter_substage(self, substage: str) -> None:
        parent = next((p for p, xs in SUBSTAGE_ORDER.items() if substage in xs), None)
        if parent is None or parent not in self.completed:
            raise StageOrderError(f"SUBSTAGE_PARENT_NOT_ENTERED:{substage}")
        done = [x for x in self.substages if x in SUBSTAGE_ORDER[parent]]
        expected = SUBSTAGE_ORDER[parent][len(done)]
        if substage != expected: raise StageOrderError(f"SUBSTAGE_OUT_OF_ORDER:{substage}")
        self.substages = (*self.substages, substage)

    def authority(self, ancestry_commit: str):
        from gate0.feasibility.macos_stage_b_evidence_authority import derive_authority
        value = derive_authority(self.store, self.base_commit, ancestry_commit=ancestry_commit)
        self.artifacts["authority"] = value
        return value

    def snapshot(self, *, discovery, renderer, argv, declared_output_root, provenance_token,
                 execution_mode, target_safety_validation_ref, bundle_identifier, signing_policy,
                 ancestry_commit: str):
        from gate0.feasibility import macos_stage_b_evidence_snapshot as snap
        authority = self.authority(ancestry_commit)
        s1 = snap.build_s1(discovery); s2 = snap.render_s2(s1, renderer)
        s3 = snap.build_s3(argv=argv, declared_output_root=declared_output_root,
                           provenance_token=provenance_token, execution_mode=execution_mode,
                           target_safety_validation_ref=target_safety_validation_ref,
                           authority_echo=authority.as_dict())
        s4 = snap.build_s4(bundle_identifier=bundle_identifier, signing_policy=signing_policy)
        value = {"S1": s1, "S2": s2, "S3": s3, "S4": s4}
        self.artifacts["snapshot"] = value
        return value

    def anchor(self, snapshot):
        from gate0.feasibility.macos_stage_b_evidence_anchor import create_anchor
        value = create_anchor(self.store, s0_commit=self.s0_commit, inputs=snapshot)
        self.artifacts["anchor"] = value
        return value

    def seal(self, projection, bundle_identifier: str):
        from gate0.feasibility.macos_stage_b_evidence_seal import create_seal_commit
        anchor = self.artifacts["anchor"]; authority = self.artifacts["authority"]
        value = create_seal_commit(self.store, anchor_commit=anchor.commit_sha,
                                   projection=projection, authority_tuple=authority.as_dict(),
                                   bundle_identifier=bundle_identifier)
        self.artifacts["seal"] = value
        return value

    def prepare_sealed_destination(self, build_root: Path) -> Path:
        from gate0.feasibility.macos_stage_b_evidence_seal import SealedDestination
        authority = self.artifacts.get("authority")
        if authority is None:
            raise StageOrderError("AUTHORITY_REQUIRED_BEFORE_DESTINATION")
        root = Path(build_root).resolve()
        repo_root = self.store.repo_root.resolve()
        if root == repo_root or repo_root in root.parents:
            raise StageOrderError("BUILD_ROOT_MUST_BE_SCRATCH")
        root.mkdir(parents=True, exist_ok=True)
        destination = root / f"sealed-{authority.generation_identity}"
        return SealedDestination(destination).create_exclusive()

    def measure(self, capture: bytes, embedded_payload: bytes):
        from gate0.feasibility.macos_stage_b_evidence_s8 import capture_s8_bytes, evaluate_p7
        s8, capture_result = capture_s8_bytes(capture)
        if capture_result[0] != "SATISFIED" or s8 is None:
            return {"s8": None, "capture": capture_result, "p7": capture_result}
        value = {"s8": s8, "capture": capture_result, "p7": evaluate_p7(s8),
                 "embedded_payload": embedded_payload}
        self.artifacts["measurement"] = value
        return value

    def results(self, *, verification_record: bytes, reproducibility_attestation: bytes,
                result_manifest: bytes):
        value = {"S11": verification_record, "S12": reproducibility_attestation,
                 "S10": result_manifest}
        self.artifacts["results"] = value
        return value

    def package(self, result_artifacts):
        from gate0.feasibility.macos_stage_b_evidence_package import create_evidence_package
        anchor = self.artifacts["anchor"]; seal = self.artifacts["seal"]
        measurement = self.artifacts["measurement"]
        value = create_evidence_package(self.store, seal_commit=seal.commit_sha,
                                        anchor_commit=anchor.commit_sha,
                                        result_artifacts=result_artifacts,
                                        s8_bytes=measurement["s8"])
        self.artifacts["package"] = value
        return value

    def verify_package(self, *, package_commit: str, anchor_commit: str, seal_commit: str):
        from gate0.feasibility.macos_stage_b_evidence_package import evaluate_p21, evaluate_p25
        return {"P21": evaluate_p21(self.store, package_commit=package_commit,
                                    anchor_commit=anchor_commit, seal_commit=seal_commit),
                "P25": evaluate_p25(self.store, package_commit=package_commit)}

    def inspect_seal(self, *, seal_commit: str):
        from gate0.feasibility.macos_stage_b_evidence_seal import seal_member_bytes
        return seal_member_bytes(self.store, seal_commit)

    def tier1_state(self, capability_results=None) -> str:
        return evaluate_tier1_gate(capability_results).tier1_gate_state()

    def execute_generation_b(self) -> None:
        raise StageOrderError("GENERATION_B_MUST_NOT_EXECUTE")
~~~

The results method accepts bytes built by Task 12's three exact builder functions; Task 12 remains sole owner of their content schema. Task 15 only sequences them.

- [ ] **Step 3 — real CLI method wiring**

Implement scripts/stage-b-evidence-dag.py as a thin loader:
- all three commands require absolute --package-repo, --base-commit and --s0-commit;
- verify-package additionally requires --package-commit, --anchor-commit, --seal-commit and calls run.verify_package;
- inspect-seal requires --seal-commit and calls run.inspect_seal;
- tier1-gate calls run.tier1_state and returns 0 only for SATISFIED, otherwise 20;
- any GitError/ValueError is rendered BLOCKED:<reason> and returns 20;
- no command accepts any filesystem path to a signed app/bundle and no command performs N4a.

Use this complete CLI implementation; there is no NOT_WIRED sentinel:

~~~python
#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from gate0.feasibility.macos_stage_b_evidence_git import GitError, GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_orchestrator import EvidenceDagRun

def _absolute(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        raise ValueError("PACKAGE_REPO_MUST_BE_ABSOLUTE")
    return path

def _common(sub):
    sub.add_argument("--package-repo", required=True)
    sub.add_argument("--base-commit", required=True)
    sub.add_argument("--s0-commit", required=True)

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    subs = parser.add_subparsers(dest="command", required=True)
    tier1 = subs.add_parser("tier1-gate"); _common(tier1)
    verify = subs.add_parser("verify-package"); _common(verify)
    verify.add_argument("--package-commit", required=True)
    verify.add_argument("--anchor-commit", required=True)
    verify.add_argument("--seal-commit", required=True)
    inspect = subs.add_parser("inspect-seal"); _common(inspect)
    inspect.add_argument("--seal-commit", required=True)
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        store = GitObjectStore(_absolute(args.package_repo))
        run = EvidenceDagRun(store, base_commit=args.base_commit, s0_commit=args.s0_commit)
        if args.command == "tier1-gate":
            state = run.tier1_state()
            print(state)
            return 0 if state == "SATISFIED" else 20
        if args.command == "verify-package":
            value = run.verify_package(package_commit=args.package_commit,
                                       anchor_commit=args.anchor_commit,
                                       seal_commit=args.seal_commit)
        elif args.command == "inspect-seal":
            value = {k: v.hex() for k, v in run.inspect_seal(
                seal_commit=args.seal_commit).items()}
        else:
            raise ValueError("UNKNOWN_COMMAND")
        print(json.dumps(value, sort_keys=True, default=str))
        return 0
    except (GitError, ValueError) as exc:
        print(f"BLOCKED:{exc}", file=sys.stderr)
        return 20

if __name__ == "__main__":
    raise SystemExit(main())
~~~

The three parser commands map one-for-one to real EvidenceDagRun methods. No command accepts a signed-app path or performs N4a.

- [ ] **Step 4 — GREEN**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_orchestrator.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_evidence_dag_cli.py -q
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
~~~
Expected: exit 0; record actual counts rather than a hand-maintained cumulative total.

- [ ] **Step 5 — commit boundary**

Changed-file set equals commit-file set:
- src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py
- scripts/stage-b-evidence-dag.py
- tests/gate0/unit/test_evidence_dag_orchestrator.py
- tests/gate0/unit/test_stage_b_evidence_dag_cli.py

~~~bash
git add src/gate0/feasibility/macos_stage_b_evidence_orchestrator.py scripts/stage-b-evidence-dag.py tests/gate0/unit/test_evidence_dag_orchestrator.py tests/gate0/unit/test_stage_b_evidence_dag_cli.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): wire typed stage facade and verifier-only CLI"
~~~

Stop/refusal: adding a live-probe command, caller-authored bundle path, Generation-B execution path, or N4a execution to this CLI requires separate architecture/authority review.

---

## Task 16: N4a sealed-destination build/sign handoff — future Mac-local implementation, unit-test-safe

**Environment classification:** MAC_LOCAL_IMPLEMENTATION. Implement only after separate owner node G0-O01B-IMPLEMENTATION-AUTH. Unit tests are portable and MUST NOT execute a real swift, xcrun, codesign, or signed app. Actual build/sign execution is OWNER_GATED_RUNTIME and is not authorized by plan approval or by this plan-authoring goal.

**Files:**
- Modify: scripts/stage-b-build-app.sh — replace the whole current file in one closed-form edit.
- Modify: .gitignore — append .stage-b-build/.
- Modify: tests/gate0/unit/test_stage_b_build_script.py — update the three stale literal-command assertions to the injected-command contract.
- Create: tests/gate0/unit/test_stage_b_build_sealed_destination.py

This removes the prior edit/leave-unchanged contradiction. No other existing test changes.

**Interfaces:** STAGE_B_SEALED_DESTINATION, STAGE_B_FROZEN_DISCOVERY, STAGE_B_FROZEN_ENTITLEMENTS, STAGE_B_SIGN_IDENTITY, STAGE_B_SWIFT_BIN, STAGE_B_CODESIGN_BIN. `STAGE_B_SEALED_DESTINATION` MUST already be the exact directory returned by Task 15 `prepare_sealed_destination()`, carrying Task 8’s `.exclusive` marker and no other entry. The script never chooses or creates the destination. BUILD_ROOT remains defined under set -u. All command paths are verifier-constructed. Unit fixtures inject absolute shim paths. A missing/relative command seam or non-verifier destination is a hard refusal. The script contains no literal /usr/bin/codesign invocation.

- [ ] **Step 1 — RED**

Write tests/gate0/unit/test_stage_b_build_sealed_destination.py:

~~~python
from pathlib import Path
import os, stat, subprocess

from gate0.feasibility.macos_stage_b_evidence_seal import SealedDestination

ROOT = Path(__file__).parents[3]
SCRIPT = ROOT / "scripts/stage-b-build-app.sh"

def _exe(path: Path, body: str) -> str:
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)

def _env(tmp_path: Path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    trace = tmp_path / "trace.txt"
    product_dir = tmp_path / "swift-bin"; product_dir.mkdir()
    _exe(product_dir / "stage-b-sandbox-runner", "#!/bin/bash\nexit 0\n")
    swift = _exe(tmp_path / "swift-shim", f"#!/bin/bash\necho {product_dir}\n")
    codesign = _exe(tmp_path / "codesign-shim",
                    f"#!/bin/bash\necho \"$0 $*\" >> {trace}\nexit 0\n")
    discovery = tmp_path / "discovery.json"; discovery.write_text('{"roots":{}}\n')
    entitlements = tmp_path / "entitlements.plist"; entitlements.write_text("<plist/>\n")
    destination = SealedDestination(tmp_path / "sealed").create_exclusive()
    return trace, {
        "PATH": os.environ["PATH"],
        "STAGE_B_BUILD_ROOT": str(tmp_path / "build-root"),
        "STAGE_B_SIGN_IDENTITY": "synthetic-identity",
        "STAGE_B_SEALED_DESTINATION": str(destination),
        "STAGE_B_FROZEN_DISCOVERY": str(discovery),
        "STAGE_B_FROZEN_ENTITLEMENTS": str(entitlements),
        "STAGE_B_SWIFT_BIN": swift,
        "STAGE_B_CODESIGN_BIN": codesign,
    }

def test_missing_or_relative_command_seam_is_refused(tmp_path):
    _trace, env = _env(tmp_path)
    env.pop("STAGE_B_CODESIGN_BIN")
    assert subprocess.run(["bash", str(SCRIPT)], env=env).returncode == 26
    _trace, env = _env(tmp_path)
    env["STAGE_B_CODESIGN_BIN"] = "codesign"
    assert subprocess.run(["bash", str(SCRIPT)], env=env).returncode == 26

def test_unowned_or_nonempty_destination_is_refused(tmp_path):
    raw = tmp_path / "raw"; raw.mkdir()
    _trace, env = _env(tmp_path / "owned")
    env["STAGE_B_SEALED_DESTINATION"] = str(raw)
    assert subprocess.run(["bash", str(SCRIPT)], env=env).returncode == 23
    _trace, env = _env(tmp_path / "dirty")
    Path(env["STAGE_B_SEALED_DESTINATION"], "unexpected").write_text("x")
    assert subprocess.run(["bash", str(SCRIPT)], env=env).returncode == 23

def test_only_injected_signer_is_reached_and_build_root_survives(tmp_path):
    trace, env = _env(tmp_path)
    completed = subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True)
    assert completed.returncode == 0, completed.stderr
    assert trace.exists() and "codesign-shim" in trace.read_text()
    source = SCRIPT.read_text(encoding="utf-8")
    assert "/usr/bin/codesign" not in source
    assert 'BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"' in source
    assert "stage-b-discover-host.py" not in source
    assert Path(env["STAGE_B_BUILD_ROOT"]).exists()
    assert Path(env["STAGE_B_SEALED_DESTINATION"]).exists()
~~~

Update tests/gate0/unit/test_stage_b_build_script.py to assert these exact stable strings:
- '"$SWIFT_BIN" build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path'
- 'PRODUCT="$BIN_PATH/stage-b-sandbox-runner"'
- 'cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"'
- and assert /usr/bin/codesign is absent.

RED:
~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_build_sealed_destination.py tests/gate0/unit/test_stage_b_build_script.py -q
~~~
Expected: current script lacks the injected seams, does not require the verifier-owned `.exclusive` destination marker, and still contains absolute /usr/bin/codesign.

- [ ] **Step 2 — minimal full-file replacement**

Replace scripts/stage-b-build-app.sh completely:

~~~bash
#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_ROOT="${STAGE_B_BUILD_ROOT:-$ROOT/.stage-b-build}"
IDENTITY="${STAGE_B_SIGN_IDENTITY:-}"
DESTINATION="${STAGE_B_SEALED_DESTINATION:-}"
DISCOVERY="${STAGE_B_FROZEN_DISCOVERY:-}"
ENTITLEMENTS="${STAGE_B_FROZEN_ENTITLEMENTS:-}"
SWIFT_BIN="${STAGE_B_SWIFT_BIN:-}"
CODESIGN_BIN="${STAGE_B_CODESIGN_BIN:-}"

[[ -n "$IDENTITY" ]] || { echo "BLOCKED_STAGE_B_STABLE_SIGNING_IDENTITY" >&2; exit 20; }
[[ -n "$DESTINATION" ]] || { echo "STAGE_B_SEALED_DESTINATION_REQUIRED" >&2; exit 22; }
[[ -d "$DESTINATION" && -f "$DESTINATION/.exclusive" ]] || {
  echo "STAGE_B_VERIFIER_DESTINATION_REQUIRED:$DESTINATION" >&2; exit 23;
}
if find "$DESTINATION" -mindepth 1 -maxdepth 1 ! -name .exclusive -print -quit | grep -q .; then
  echo "STAGE_B_VERIFIER_DESTINATION_NOT_EMPTY:$DESTINATION" >&2; exit 23
fi
[[ -f "$DISCOVERY" ]] || { echo "STAGE_B_FROZEN_DISCOVERY_REQUIRED" >&2; exit 24; }
[[ -f "$ENTITLEMENTS" ]] || { echo "STAGE_B_FROZEN_ENTITLEMENTS_REQUIRED" >&2; exit 25; }
[[ "$SWIFT_BIN" = /* && -x "$SWIFT_BIN" && "$CODESIGN_BIN" = /* && -x "$CODESIGN_BIN" ]] || {
  echo "STAGE_B_VERIFIER_COMMAND_SEAM_REQUIRED" >&2; exit 26;
}

mkdir -p "$BUILD_ROOT"
APP="$DESTINATION/StageBSandboxRunner.app"
BIN_PATH="$("$SWIFT_BIN" build -c release --package-path "$ROOT/macos/stage_b" --show-bin-path)"
PRODUCT="$BIN_PATH/stage-b-sandbox-runner"
[[ -x "$PRODUCT" ]] || { echo "STAGE_B_BUILD_PRODUCT_MISSING:$PRODUCT" >&2; exit 21; }
mkdir -p "$APP/Contents/MacOS"
cp "$ROOT/macos/stage_b/Info.plist" "$APP/Contents/Info.plist"
cp "$PRODUCT" "$APP/Contents/MacOS/StageBSandboxRunner"
"$CODESIGN_BIN" --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" --identifier org.centaurioun.video-intelligence-pipeline.gate0.stageb "$APP"
"$CODESIGN_BIN" --verify --strict --verbose=4 "$APP"
"$CODESIGN_BIN" -dvvv --entitlements :- "$APP" > "$BUILD_ROOT/codesign-entitlements.txt" 2>&1
echo "$APP"
~~~

Append .stage-b-build/ to .gitignore. Do not retain designated-requirement.txt; the human-readable designated-requirement expression is excluded by the privacy rules.

- [ ] **Step 3 — GREEN and system-binary non-reachability proof**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_stage_b_build_sealed_destination.py tests/gate0/unit/test_stage_b_build_script.py -q
! grep -n '/usr/bin/codesign' scripts/stage-b-build-app.sh
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
~~~

Expected: tests exit 0; grep exits 1. This is unit/static evidence only. It does not establish any target-Mac signing or App-Sandbox runtime fact.

- [ ] **Step 4 — commit boundary**

Changed-file set and commit-file set are exactly:
- scripts/stage-b-build-app.sh
- .gitignore
- tests/gate0/unit/test_stage_b_build_script.py
- tests/gate0/unit/test_stage_b_build_sealed_destination.py

~~~bash
git add scripts/stage-b-build-app.sh .gitignore tests/gate0/unit/test_stage_b_build_script.py tests/gate0/unit/test_stage_b_build_sealed_destination.py
git diff --cached --name-only
git commit -m "feat(evidence-dag): make N4a verifier-injected and unit-test safe"
~~~

Stop/refusal: if BUILD_ROOT becomes unbound, a unit fixture can reach a real system signer, the script can create/select its own destination, the Task-8/Task-15 exclusive marker contract is absent, or the change requires signing-policy/entitlement widening, stop with GATE0_EVIDENCE_DAG_IMPLEMENTATION_BLOCKED_SPEC_RECONSIDERATION_REQUIRED.

---

## Task 17: Adversarial falsifier suite

**Environment classification:** CHATGPT_PORTABLE_EXECUTABLE. Test-only; no production edits.

**Files:**
- Create: tests/gate0/unit/test_evidence_dag_adversarial.py

**Consumes:** Tasks 1-15 and signed_image_builder. **Produces:** no production code.

- [ ] **Step 1 — RED/falsifier surface**

Write tests/gate0/unit/test_evidence_dag_adversarial.py:

~~~python
from __future__ import annotations
import hashlib, subprocess
from pathlib import Path
import pytest

from gate0.feasibility.macos_stage_b_evidence_anchor import create_anchor, evaluate_p18b
from gate0.feasibility.macos_stage_b_evidence_constants import MODE_A
from gate0.feasibility.macos_stage_b_evidence_git import GitObjectStore
from gate0.feasibility.macos_stage_b_evidence_macho import parse_signed_executable_bytes
from gate0.feasibility.macos_stage_b_evidence_package import create_evidence_package, evaluate_p21
from gate0.feasibility.macos_stage_b_evidence_projection import build_projection, evaluate_p12
from gate0.feasibility.macos_stage_b_evidence_retention import RecordedValue, assign_retention_mode, evaluate_p20
from gate0.feasibility.macos_stage_b_evidence_s8 import capture_s8_bytes, evaluate_p7, evaluate_p8
from gate0.feasibility.macos_stage_b_evidence_seal import create_seal_commit, evaluate_p5a, evaluate_p6

AUTHORITY = {"base_controller_commit":"a"*40, "applicable_spec_blob":"b"*40,
             "applicable_plan_blob":"c"*40, "design_record_blob":"d"*40,
             "decision_record_id":"GATE0-RECOVERY-EVIDENCE-DAG-DESIGN-RULING-2026-09-20",
             "generation_ordinal":1, "generation_identity":"e"*64}
PLIST = (b'<?xml version="1.0"?><plist version="1.0"><dict>'
         b'<key>com.apple.security.app-sandbox</key><true/></dict></plist>\n')
def _blob(magic: str, payload: bytes) -> bytes:
    return bytes.fromhex(magic) + (8 + len(payload)).to_bytes(4, "big") + payload
REQUIREMENTS_BLOB = _blob("fade0c01", b"requirements-bytes")
ENTITLEMENTS_BLOB = _blob("fade7171", b"<plist>ent</plist>")
DER_ENTITLEMENTS_BLOB = _blob("fade7172", b"der-bytes")

@pytest.fixture
def sealed(tmp_path: Path, signed_image_builder):
    p=tmp_path/"repo"; p.mkdir(); subprocess.run(["git","init","-q","-b","main",str(p)],check=True)
    store=GitObjectStore(p)
    slots={-1:b"info-plist",-2:REQUIREMENTS_BLOB,-3:b"code-resources",
           -5:ENTITLEMENTS_BLOB,-7:DER_ENTITLEMENTS_BLOB,-4:b"",-6:b""}
    data=signed_image_builder(special_slots=slots)
    image=parse_signed_executable_bytes(data)
    projection=build_projection(image,code_region=data[:image.fields.code_limit],
                                bundle_members={"Info.plist":b"info-plist","CodeResources":b"code-resources"})
    s0=store.create_commit(store.create_tree({"README.md":store.write_blob(b"head\n")}),(),"s0")
    anchor=create_anchor(store,s0_commit=s0,inputs={"S1":b"{}\n","S2":b"<plist/>",
                                                    "S3":b"{}\n","S4":b"{}\n"})
    seal=create_seal_commit(store,anchor_commit=anchor.commit_sha,projection=projection,
                            authority_tuple=AUTHORITY,bundle_identifier=image.fields.identifier)
    return store,anchor,seal,projection,image,data

def test_wrong_subject_cannot_replace_seal_commit(sealed):
    store,_anchor,seal,_projection,_image,_data=sealed
    assert evaluate_p6(seal.commit_sha,seal.commit_sha)[0]=="SATISFIED"
    assert evaluate_p6(str(store.repo_root/"StageBSandboxRunner.app"),seal.commit_sha)[2] == (
        "SIGNED_BYTES_NOT_VERIFIER_DERIVED")

def test_swapped_projection_member_fails_p5a(sealed):
    store,_anchor,seal,_projection,_image,_data=sealed
    from gate0.feasibility.macos_stage_b_evidence_seal import seal_member_bytes
    original=seal_member_bytes(store,seal.commit_sha)
    swapped=dict(original); key=next(k for k in swapped if k.endswith("Entitlements.blob"))
    swapped[key]=original[key]+b"tamper"
    assert evaluate_p5a(store,seal.commit_sha,swapped)[2]=="BUILD_OUTPUT_SEAL_NOT_FROZEN"

def test_post_seal_hybrid_mutation_fails_p21(sealed):
    store,anchor,seal,_projection,_image,_data=sealed
    package=create_evidence_package(store,seal_commit=seal.commit_sha,anchor_commit=anchor.commit_sha,
        result_artifacts={"S11":b"v\n","S12":b"a\n","S10":b"m\n"},s8_bytes=PLIST)
    assert evaluate_p21(store,package_commit=package.commit_sha,anchor_commit=anchor.commit_sha,
                        seal_commit=seal.commit_sha)[0]=="SATISFIED"
    tree=dict(store.list_tree(package.commit_sha))
    tree["inputs/S1.render-input.json"]=store.write_blob(b"mutated\n")
    hybrid=store.create_commit(store.create_tree(tree),(package.commit_sha,),"hybrid")
    assert evaluate_p21(store,package_commit=hybrid,anchor_commit=anchor.commit_sha,
                        seal_commit=seal.commit_sha)[2]=="EVIDENCE_PACKAGE_NOT_ADDITIVE"

def test_nonzero_unbound_slot_fails_closed(signed_image_builder):
    req = _blob("fade0c01", b"r")
    der = _blob("fade7172", b"d")
    bad=signed_image_builder(special_slots={-1:b"i",-2:req,-3:b"c",-5:ENTITLEMENTS_BLOB,
                                            -7:der,-4:b"smuggled",-6:b""},unbound_nonzero=True)
    image=parse_signed_executable_bytes(bad)
    projection=build_projection(image,code_region=bad[:image.fields.code_limit],
                                bundle_members={"Info.plist":b"i","CodeResources":b"c"})
    assert evaluate_p12(projection,image)[2]=="SEAL_PROJECTION_ELISION_INVALID"

def test_s8_byte_mismatch_fails_before_parsed_equality_can_launder(sealed):
    store,anchor,seal,_projection,_image,_data=sealed
    s8,result=capture_s8_bytes(PLIST); assert result[0]=="SATISFIED" and s8 is not None
    assert evaluate_p7(s8,expected_sha256=hashlib.sha256(s8).hexdigest())[0]=="SATISFIED"
    package=create_evidence_package(store,seal_commit=seal.commit_sha,anchor_commit=anchor.commit_sha,
        result_artifacts={"S11":b"v\n","S12":b"a\n","S10":b"m\n"},s8_bytes=b"not-the-capture")
    assert evaluate_p8(store,package_commit=package.commit_sha,expected_extraction_bytes=s8,
                       embedded_payload=PLIST)[2]=="S8_NOT_RETAINED_EXACTLY"

def test_retention_classifier_cannot_launder_retained_preimage_into_mode_b(sealed):
    store,anchor,seal,_projection,_image,_data=sealed
    retained=RecordedValue(key="requirements_blob_sha256",
                           value=hashlib.sha256(b"info-plist").hexdigest(),kind="content_sha256")
    assert assign_retention_mode(store,retained,package_commit=seal.commit_sha,
                                 evaluation_commit=anchor.commit_sha,
                                 elision_bindings={"requirements_blob_sha256":retained.value})==MODE_A
    missing=RecordedValue(key="some_other_sha256",value="b"*64,kind="content_sha256")
    assert assign_retention_mode(store,missing,package_commit=seal.commit_sha,
                                 evaluation_commit=anchor.commit_sha,elision_bindings={}) is None
    assert evaluate_p20(store,[missing],package_commit=seal.commit_sha,evaluation_commit=anchor.commit_sha,
                        elision_bindings={},unbound_state={-4:"ALL_ZERO",-6:"ALL_ZERO"})[2] == (
        "EVIDENCE_NOT_RETAINED")

def test_anchor_substitution_is_detected_by_content_sha(sealed):
    store,anchor,_seal,_projection,_image,_data=sealed
    frozen={p:store.read_bytes(anchor.commit_sha,p) for p in store.list_tree(anchor.commit_sha)}
    substituted={**frozen,"inputs/S3.run-config.json":b'{"argv":["--swapped"]}\n'}
    assert evaluate_p18b(store,anchor.commit_sha,substituted)[2]=="FROZEN_EVIDENCE_MUTATED_BY_BUILD"
~~~

Run:
~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0/unit/test_evidence_dag_adversarial.py -q
~~~

A failure means an adversarial defect or an incorrect falsifier; diagnose with systematic-debugging. **Do not repair production code in Task 17.** If a production defect is confirmed, STOP with GATE0_EVIDENCE_DAG_ADVERSARIAL_DEFECT:<predicate>. Reopen the actual owning task in a new commit so its changed-file and commit-file sets include the focused RED/GREEN fix, then rerun Task 17 from that new head. Task 17 remains test-only.

- [ ] **Step 2 — full portable verification**

~~~bash
PYTHONPATH=src "$GATE0_PY" -m pytest tests/gate0 -q
PYTHONPATH=src "$GATE0_PY" scripts/stage-b-evidence-dag.py tier1-gate --package-repo "$PWD" --base-commit HEAD --s0-commit HEAD; test "$?" -eq 20
~~~

Expected: pytest exits 0. Tier-1 reports NOT_OBSERVED or FAILED and exit 20 until all machine-required capabilities are admissibly satisfied. This is not a live Stage-B probe and does not execute Generation B. Record actual pytest counts mechanically; do not use a hand-maintained total.

- [ ] **Step 3 — commit boundary**

Changed-file set and commit-file set are exactly:
- tests/gate0/unit/test_evidence_dag_adversarial.py

~~~bash
git add tests/gate0/unit/test_evidence_dag_adversarial.py
git diff --cached --name-only
git commit -m "test(evidence-dag): add revision-7 adversarial falsifiers"
~~~

---

## Authority Separation for Future Execution

A. **Plan approval** — independent plan review followed by owner approval of this exact frozen plan candidate.
B. **Implementation authorization** — a separate explicit owner node, G0-O01B-IMPLEMENTATION-AUTH. It is not granted by plan approval and is currently NO.
C. **Generation-B runtime policy** — a separate owner-governed runtime decision. It is not granted by implementation authorization.
D. **Live Stage-B probe authorization** — a separate explicit owner authorization. It is currently NO.
E. **Model/download/dependency/entitlement exceptions** — each requires separate explicit owner authorization if later needed; none is granted here.
F. **Gate promotion** — a separate owner decision after admissible evidence; it is not implied by any earlier authority.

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

**What this plan does NOT authorize:** implementation, a live Stage-B v3 probe, any provider-shaped
network attempt, any Generation-B execution, a Gate promotion, or a build/sign operation outside the
explicitly gated Task 16 step. Those remain separate, later, explicitly owner-authorized acts.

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
| **Total** | **116** |

The observed pre-plan baseline is 1028 passing tests with 2 deselected, so the static expected collection delta is +116 new test functions and a nominal 1144 passing tests if one function maps to one collected node and no pre-existing collection cardinality changes. Runtime pytest collection/output remains authoritative; implementation must record and reconcile any parametrization/collection delta rather than editing the arithmetic by hand.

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
assert sum(counts.values()) == 116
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


