# Authority audit — Stage-B S7/N4B Git-anchor identity portability

- Run: `run-20261025-g0-1-4-git-anchor-portability`
- Task: shared task `task-2` (`contract-auditor`), docs-only audit
- Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline/.git-anchor-worktrees/design`
- Branch: `docs/g0-stageb-git-anchor-portability-design-20261025`
- Base SHA = worktree HEAD at audit = `078fd6f4b25cc1f684b16e249700e241b79cbe1c` (= `origin/main`; verified)
- Subject: `src/gate0/feasibility/macos_stage_b_evidence_anchor.py` (`_git_input` :39-140; `commit-tree` :171-174), reused by `src/gate0/feasibility/macos_stage_b_evidence_seal.py:31-32` for N4B
- Method: local Git objects/refs only, no network, no product/test writes, no commit/push/branch changes. Cross-checked the run's independent probe (`evidence/probe-identity.md`, task-1) but re-derived every authority fact here from primary Git objects.

## 1. Verdict table

| # | Claim / question | Verdict | Primary evidence |
|---|---|---|---|
| Q1 | Current main anchor bytes are governed by Rev18 design authority plus an A07 support-blob import; frozen V7 Task-7 phase-exact ownership is **not live** for main | **VERIFIED** | anchor blob at `origin/main` = `5e479ab5b3ebfed33562284db246181f6d483810`; only main commit introducing it = `3598c8e4f`; V7 authorization base `bd8ddce2` is **not** an ancestor of `origin/main` (`git merge-base --is-ancestor` rc=1, commit exists only on `agent/area-a/*` refs); successor owner record binds the Rev18 authorization as `historical_precedent` (blob `470d39c734e71aa32b7c82804e8ed5d73847bdf7`) |
| Q2 | No frozen contract requires or forbids a specific Git author/committer identity (or timestamp) | **VERIFIED (absence proven)** | zero matches for `GIT_AUTHOR\|GIT_COMMITTER\|commit-tree\|author identity\|committer identity\|user\.email\|git identity` in `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`, successor spec blob `d3d7a461…`, successor plan blob `5770a349…` (`grep` rc=1) |
| Q3 | A private-only `_git_input` env change does not alter a frozen public interface, manifest, digest rule or failure-code contract | **VERIFIED with one observable caveat** | `_git_input` absent from `tests/gate0/unit/evidence_dag_interface_manifest.py`; no digest/pin of anchor.py bytes in that manifest or oracle manifest; P18a hashes tree/blob bytes, not commit metadata; identity changes only the commit-object preimage (commit SHA), never tree/blob bytes (MEASURED, §4) |
| Q4 | Module uses `EVIDENCE_REFERENCE_UNRESOLVED` for N3 anchor failures while Rev18 TABLE-STAGES/P18a assign N3 = `PREBUILD_ANCHOR_NOT_FROZEN`; fixing it is a conformance repair, observable, and needs separate authority | **VERIFIED (deviation real; change observable; not authorized today)** | `src/gate0/feasibility/macos_stage_b_evidence_anchor.py:18`; `verify_s7_anchor` returns `S7VerificationResult(False, _FAILURE, ())` (:221); Rev18 spec :325, :480, :2189, :2208; `grep PREBUILD_ANCHOR_NOT_FROZEN src/` → only `constants.py:9` |
| Q5 | FV5 44/45 is unsatisfiable on main; anchor.py is **outside** successor §11 approved inventory and outside H3-A05/A07 frozen-core deliverables (write domain is broader than deliverables) | **VERIFIED** | 28 of the 44 FV5 paths absent from `origin/main`; successor spec §11 (blob `d3d7a461…`) lists exactly 4 product paths, none is anchor.py; H3-A05 core `e50bebd4…` / H3-A07 core `999d100b…` list anchor.py nowhere in read scope or deliverables |
| 6a | Failure-code deviation | **VERIFIED** | as Q4 |
| 6b | Anchor module was "materialized by commit `3598c8e4f`" | **PARTIALLY_VERIFIED** | true for canonical-main history (`git log origin/main -- anchor.py` → `3598c8e4f` only); false as content origin: identical blob already existed off-main at `3683eaf259aa8974a3e0d8666a9c196754bb503e` (2026-09-27, parent `4c1e39b4…`) |
| 6c | `tests/gate0/unit/test_evidence_anchor.py` does not exist on main | **VERIFIED (main only)** | `git ls-tree -r --name-only origin/main \| grep test_evidence_anchor` → empty; file **does** exist off-main (blob `18c3f189f767330e04878215e228930993707fef`, 258 lines, at `3683eaf25` and its ancestors) |
| 6d | Successor spec/plan/task4-amendment commits are not ancestors of `origin/main` but exist as objects on other refs | **VERIFIED** | `e717030ad11c214dce6620938a3950ae9e12eef3` ancestor rc=1, on `planning/g0-v7-task9-successor-spec-plan-v1` + `codex/g0-task3-*`; `2ffcf162f24580fcaed458a7bab397fd8c15c853` ancestor rc=1, on `agent/area-a/*` + `codex/snapshots/*`; both `git cat-file -t` = commit; successor docs absent from main tree |
| Q7 | No current instrument authorizes editing anchor.py; smallest safe packet needs bounded owner authorization or an explicit controller packet with owner-ratified scope expansion | **VERIFIED (conclusion; see §8)** | successor §11 "No additional product or test paths are proposed… stop and request scope expansion before editing"; A07 problem `H3-G02-A07-BASE-003.json` prohibited_response; H3-A05/A07 core deliverables exclude anchor.py |
| P | Fixed non-personal `.invalid` identity is privacy-consistent and does not weaken evidence authority under current predicates | **VERIFIED (privacy improves vs status quo)** | Rev18 §12.4 :2049-2100 (personal name/email NOT RETAINED); repo precedent `test@example.invalid`, `root-h@example.invalid`; no source predicate reads Git author/committer |

## 2. Repository-authority map (anchor module)

Legend: **CURRENT** = governs present work; **HISTORICAL** = preserved evidence that must not be rewritten; **EVIDENCE** = records facts, not authority to change bytes.

| Instrument | Locator / blob on `origin/main` | Status for `macos_stage_b_evidence_anchor.py` | Why |
|---|---|---|---|
| Rev18 design specification | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md`, blob `21e651503bff6dc2b369ad45923d16a3af8adf1c` | **CURRENT design authority** (behavior), self-declares "authorizes no implementation" | Governs S7/S10/S13, N3, P18a; successor spec §10 keeps successor Tasks 1–7 unchanged, so the anchor clauses are **not** superseded |
| V7 approved implementation plan (plan truth / interface truth) | `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md`, blob `aad90adfedd616eee25b8302ce4f937130462bd6` | **CURRENT as interface truth only** (`evidence_dag_interface_manifest.py` header: "Plan-owned V7 interface truth copied from approved plan blob aad90adf. Do not edit this manifest to match implementation output."); **HISTORICAL as execution/ownership regime** | Its Rev18 execution authorization base `bd8ddce2…` is not an ancestor of main; FV5 44/45 equality cannot hold (28 paths absent); no `run-20260923-gate0-rev18-implementation-v1/` receipt dir exists on main |
| Rev18 owner implementation authorization (2026-09-23) | `docs/agent-runs/run-20260923-gate0-rev18-implementation-authorization-v1/owner-implementation-authorization.md`, blob `470d39c734e71aa32b7c82804e8ed5d73847bdf7` | **HISTORICAL PRECEDENT** | Successor owner record binds exactly this blob under `authority_inputs.historical_precedent`, and forward-supersedes older implementation state for the successor chain |
| Successor owner implementation authorization (2026-10-03) | `docs/agent-runs/run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json`, blob `838a15fd09a65e2cfd7b15a66d5f900e480841e3` | **CURRENT execution authority for H3-A02..H3-A07 = successor Tasks 4–12**; does **not** name anchor.py | Binds off-main successor docs by blob+commit; scope = `IMPLEMENTATION_AND_TEST_EXECUTION` + `VERIFICATION_AND_EVIDENCE_ADOPTION`; exclusions incl. Gate promotion, canonical-main integration outside controller/convergence |
| Successor spec | path absent from main tree; blob `d3d7a4611e375317e651049bceb345fe0d879744` @ `e717030a…` | **CURRENT for successor Tasks 8/9 + dependent inventory; explicitly preserves Tasks 1–7**; §11 lists exactly four product paths (`constants.py`, `boundary.py`, `projection.py`, `seal.py`) and five test/support paths — **no anchor.py, no test_evidence_anchor.py** | "No additional product or test paths are proposed… stop and request scope expansion before editing" |
| Successor implementation plan | path absent from main tree; blob `5770a349b2b052e201d9c49b78092cb41bb38d39` @ `e717030a…` | **CURRENT implementation plan for successor Tasks 1–12**, no task touches anchor.py | Plan not execution authority by itself; only 4 product + 5 test paths authorized by the proposal |
| Task-4 post-Task-3 successor amendment | path absent from main tree; blob `bb2a6ccb28ce6a09f3e6aa2481f20faa54d63d96` @ `2ffcf162…` | Current successor amendment; says amendment itself is "not implementation authority" | Superseded state was transitioned forward-only by the 2026-10-03 owner record |
| H3-A05 frozen core | `.orchestration/remaining-work/prompts/H3-A05/core.md` sha256 `e50bebd47d9af0c5bc080c36b354235518f48990de679d260c2b8330b0698dae`; `core.json` `1d2b77d3…` | **CURRENT task contract**; write domain `src/gate0/feasibility/` literally contains anchor.py, but **read scope and required deliverables do not** | Deliverables = N4B seal + additive B; "Required deliverables" never mention anchor.py; broad write domain is containment, not permission |
| H3-A07 frozen core | `.orchestration/remaining-work/prompts/H3-A07/core.md` sha256 `999d100bcb7f79e9f4f3d1335944cfe3ffad8f2b59bf9cfc1f65334560699ce7`; `core.json` `6b903487…` | **CURRENT task contract**; anchor.py not in read scope/deliverables; candidate-freeze rule | "any later product/test byte change invalidates the candidate and requires rerun" |
| A07/G02 convergence evidence | `.orchestration/remaining-work/convergence/H3-G02-20261008/generation-002/integration-manifest.json:10,90`; `generation-004/a07-integration-manifest.json:31` | **EVIDENCE**, and already blocked: `final-verification-disposition.json` status `BLOCKED_PENDING_OWNER_AUTHORITY_RECONCILIATION`; open problems F03/SOURCEAUTH | Pins anchor blob `5e479ab5…` as an A07 "support blob"; a byte change makes these pins historical/stale |
| A07 closure Problem | `.orchestration/remaining-work/convergence/H3-G02-20261008/generation-002/problems/H3-G02-A07-BASE-003.json` | **CURRENT constraint** | `prohibited_response`: "Do not add the path, alter the test, or change verifier rules under current authorization." |
| WBS four-Gate tracker | `docs/project/12_2026-10-25_FOUR_GATE_PRODUCT_COMPLETION_WBS.md:7,9,68-75` | **CURRENT tracker, not new authority** | Records #194 merged (`main@83753c0a0…`, suite 1024 passed/64 skips) as **fixture** repair only; "Existing frozen contract and production code unchanged"; product `_git_input` gap left unresolved |
| Ordinary-development orchestration | `AGENTS.md` 2026-10-03 Atlas override; item 59 (ADR-0003) | **CURRENT process authority** | Source-authorization enforcement `DISABLED_BY_OWNER`; does not widen task/path scope |
| Prior G0.1.4 memo (this repo) | `docs/agent-runs/run-20261025-g0-1-4-broad-ci/authority-and-wbs-analysis-20261025.md:20,79-89` | **CURRENT finding record**; explicitly says product-code repair **not** authorized | Requires "separately scoped packet" + "separate disposition", exactly this design run |
| Current bytes entering canonical main | commit `3598c8e4f20ea53db6597402d3c2c8dd1dfeaa12` ("Checkpoint authorized A07 closure hard stop", 2026-10-08, author Centaurioun) | **Provenance of current bytes on main** | Adds 20 files at base `1bdf57b…`, incl. anchor.py 255 lines, blob `5e479ab5…`; `git log origin/main -- anchor.py` shows only this commit |
| Off-main origin of the same blob | `3683eaf259aa8974a3e0d8666a9c196754bb503e` ("fix(gate0): retry nonblocking anchor stdin writes", 2026-09-27, parent `4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2`) — the successor spec's proposed lawful base — plus `2355771da` ("feat(gate0): add exact S7 anchor") on `agent/area-a/*` | **HISTORICAL implementation lineage** | Identical anchor blob `5e479ab5…`; its base `bd8ddce2` is not on main; the required test file exists here (blob `18c3f189…`) but never entered main |

### 2.1 Direct answers to Q1

- **Current authority for the exact current bytes (`5e479ab5…`) as a legal artifact:** only canonical-main commit `3598c8e4f` together with the G02 A07 integration-manifest blob pins. No completed acceptance instrument declares this file accepted: the A07/G02 candidate that carried it ends at `BLOCKED_PENDING_OWNER_AUTHORITY_RECONCILIATION`. The design-level source of truth for its **behavior** remains the Rev18 spec; the interface truth remains the V7 plan blob copied into the interface manifest.
- **Is frozen V7 Task-7 phase-exact ownership live for main? No.** Proof: (i) V7 authorization base `bd8ddce2…` is not an ancestor of `origin/main`; (ii) FV5's 44-path/45-path exact equality includes 28 paths absent from main and can never be satisfied there; (iii) the required receipt dir `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/` does not exist; (iv) the successor owner record forward-transitions this exact chain and binds the V7 authorization only as `historical_precedent`. V7 Task 7 remains **current as plan/interface truth**, not as the ownership/phase-exact regime.

## 3. Q2 — identity/timestamp contract absence

Commands and result (all read-only, repo objects):

```
grep -n -i -E 'GIT_AUTHOR|GIT_COMMITTER|commit-tree|author identity|committer identity|user\.email|commit timestamp|git identity' \
  <Rev18 spec> <V7 plan> /tmp/succ-spec.md /tmp/succ-plan.md
# rc=1, no output
```

Corroborating quotes (what the frozen contract does say):

- Rev18 :254 — S7 "its own commit SHA, **assigned by the container**; no path inside its tree records it".
- Rev18 :480 — P18a = content equality (`sha256(worktree) == sha256(git cat-file -p S7:p)`) + parent + exact added set; failure `PREBUILD_ANCHOR_NOT_FROZEN`.
- Rev18 :994 — "S7's SHA is recorded forward only … Immediately after creating S7, every anchored path is re-read from the commit object… failure is `PREBUILD_ANCHOR_NOT_FROZEN`."
- Rev18 :2208 — `EVIDENCE_REFERENCE_UNRESOLVED` is N7 reference closure (P19), not N3.

No document requires a particular author/committer value, `user.name`/`user.email`, commit timestamp, or signature; none forbids setting them. The only "identity" constraints anywhere near this area are signing-identity privacy rules (§12.4, P11/P13) that apply to the seal projection, not to Git commit metadata. **Conclusion: fixing a non-personal Git identity for the anchor subprocess is neither mandated nor prohibited by any frozen contract.**

## 4. Q3 — contract-compatibility of a private-only `_git_input` change

Proposed minimal change (design only, not implemented): in `_git_input`'s local `env` dict (`macos_stage_b_evidence_anchor.py:46-55`) add fixed non-personal `GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME`, `GIT_COMMITTER_EMAIL` (constants, e.g. `Gate-0 Evidence Anchor <gate0-anchor@example.invalid>`); optionally add `-c user.name=… -c user.email=…` flags. Keep signature and return contract unchanged (seal.py calls it positionally).

Measured effect (temp repos; independently reproduced; the run probe corroborates):

| Probe | Result |
|---|---|
| Same tree/parent/message, different identity env | **different commit SHA**, **identical tree SHA** and identical anchored blob ids (e.g. tree `6a28b43…`, commit `08af6ac…` vs `6991106…`) |
| Scrubbed env without identity on this macOS host | succeeds via `user@hostname` fallback (hostname has dots) |
| Scrubbed env + `-c user.useConfigOnly=true` (simulates Linux runner with empty gecos) | `fatal: Author identity unknown` / rc 128 → current code maps to `EVIDENCE_REFERENCE_UNRESOLVED` |
| With fixed identity env, same forced failure condition | succeeds; author/committer are exactly the fixed values; env overrides repo-local config |

Per-contract impact:

| Frozen surface | Impact of private env/identity change | Verdict |
|---|---|---|
| Public API of anchor module (`create_s7_anchor`, `verify_s7_anchor`, `resolve_anchored_s1`, `_extract_registered_anchored_s1`) | None; `_git_input` is private and not in the interface manifest | COMPATIBLE |
| `evidence_dag_interface_manifest.py` (blob-copied plan truth) | No entry for `_git_input`, no env/argv/byte digest of anchor.py; manifest header forbids editing it to match implementation | COMPATIBLE (do not edit manifest) |
| `evidence_dag_oracle_manifest.py` | anchor.py appears as AST-inspection production path; A07 forbidden form is config/feature switch selecting a measurement/oracle/helper callable; constant identity env is not such a switch. A02 `os.environ` rule is scoped to boundary/orchestrator and to selecting measurer/oracle/helper | COMPATIBLE |
| S7 SHA semantics (Rev18 :254, :994) | S7 SHA is assigned at creation from the commit object; identity is part of the preimage, so the produced value changes relative to a host whose auto-detected identity differed. No literal S7 SHA is contractually fixed, and the spec forbids recording it in the tree. **Value is still per-container; only the identity component becomes stable** | COMPATIBLE (document as observable output change) |
| P18a anchor byte equality | Hashes worktree vs commit blob bytes; tree/blob bytes are unchanged. | COMPATIBLE |
| S10 `NAMES_COMMIT` forward recording | Records the actual B/S7 SHA created in the run; semantics unchanged. | COMPATIBLE |
| S13 package-parent rule / `CONTAINS_BYTES` | Depends on S9 parent + S7 bytes, not on S7 author. | COMPATIBLE |
| `SealResult.parent_s7_commit_sha` | Returns the actual parent SHA passed to N4B `commit-tree`; unchanged semantics. Because seal.py delegates `_git_input`, the fix also gives the N4B commit the fixed identity (desirable; same leak otherwise). | COMPATIBLE |
| `derive_generation_identity` (`macos_stage_b_evidence_git.py:169`) | Hashes `[base_controller_commit, spec_blob, plan_blob, ordinal]`; reads no Git identity/S7 SHA. | COMPATIBLE |
| Failure-code contract | Not changed by the identity fix; it removes an accidental N7-coded failure mode on identity-less hosts. | COMPATIBLE (but see Q4) |
| FV5 / V7 phase-exact changed-path equality | Already unsatisfiable on main and historical; the change does not interact. | N/A (historical) |
| A07 integration-manifest blob pins (`generation-002:10,90`, `generation-004:31`) | A new blob makes `5e479ab5…` pins historical; must record staleness and must not claim A07/G02 closure. | COMPATIBLE with staleness disclosure |
| Test suite on main | No test asserts author identity, S7 SHA literals, or failure codes. Fixture sets repo-local `user.name/email=test/test@example.invalid` (`tests/gate0/unit/test_evidence_boundary.py:69-72`); fixed env overrides it and fixtures do not assert identity. | COMPATIBLE; new tests required for the fix (TDD) |

**Caveat to record:** the change alters observable output (commit SHA values on hosts where auto-detection currently differs, and the removal of the accidental `EVIDENCE_REFERENCE_UNRESOLVED`). This is the intended portability effect, not a frozen-interface break.

## 5. Q4 — N3 failure-code deviation

Evidence:

- `src/gate0/feasibility/macos_stage_b_evidence_anchor.py:18` `_FAILURE = EvidenceFailureCode.EVIDENCE_REFERENCE_UNRESOLVED`; `_fail` (:25-26) wraps **every** anchor error, including `commit-tree` failure at :110-112; `verify_s7_anchor` returns `S7VerificationResult(False, _FAILURE, ())` on any exception (:221), so even a genuine P18a mutation failure reports the N7 code.
- Rev18 TABLE-STAGES N3 (:325) and P18a (:480) assign N3 = `PREBUILD_ANCHOR_NOT_FROZEN`; the code table (:2189) defines it as "S7 was not created as specified, or an anchored digest read from it disagrees | N3 | fail closed". `EVIDENCE_REFERENCE_UNRESOLVED` (:2208) is N7 reference closure (P19).
- `grep PREBUILD_ANCHOR_NOT_FROZEN src/` → **only** `macos_stage_b_evidence_constants.py:9` (enum definition; no producer, no consumer). `grep EVIDENCE_REFERENCE_UNRESOLVED src/` → enum + `anchor.py:18`.
- The deviation is systemic, not an A07 import artifact: the successor predecessor blob at `e717030a` (`67ea343b…`) and the main blob (`5e479ab5…`) both set `_FAILURE = EVIDENCE_REFERENCE_UNRESOLVED`; the off-main V7 Task-7 test (`18c3f189…`) never asserts any failure code (grep for `PREBUILD|FAILURE|failure_code` in it: none). No test on main asserts it either.

Assessment:

1. **Conformance fix?** Yes against the Rev18 design authority. The spec makes the N3 code normative; the implementation can never emit it.
2. **Observable behavior change?** Yes. `S7VerificationResult.failure_code` and `EvidenceDagError.failure_code` are public dataclass/exception fields. A consumer distinguishing N3 from N7 would see a different code. No current consumer exists on main because the V7 Task-10..16 modules that would consume it (`gate.py`, `orchestrator.py`, …) are absent.
3. **Separate authority?** Yes. It is a semantic conformance repair, not a portability-neutral refactor. It should not ride on a portability-only authorization without an explicit clause. Acceptable forms: (a) same bounded packet with (i) an explicit failure-code conformance clause, (ii) a new test creating a P18a failure and asserting `PREBUILD_ANCHOR_NOT_FROZEN`; or (b) a separate bounded conformance packet/Problem. **Recommendation:** record a Problem (`G0-ANCHOR-N3-FAILURE-CODE-DEVIATION`) and either fold (a) into the owner-recorded packet or defer it; do not silently fix it under an "identity" label. If deferred, the packet must state the deviation remains.

## 6. Q5 — FV5, candidate freeze, and write inventory

- **FV5 exact sets:** `docs/superpowers/plans/2026-09-23-gate0-rev18-evidence-dag-implementation-plan-v7.md:23979-23981` requires tracked changed paths from `G0_REV18_IMPLEMENTATION_BASE` to **equal exactly** `PRE_RECEIPT_REQUIRED_CHANGED_PATHS` (44) and, post-receipt, `POST_RECEIPT_REQUIRED_CHANGED_PATHS` (45); "Proper subset and proper superset both fail." Lists at :24238 (44) and :24285 (45) include both `src/gate0/feasibility/macos_stage_b_evidence_anchor.py` and `tests/gate0/unit/test_evidence_anchor.py`; the 45th path is `docs/agent-runs/run-20260923-gate0-rev18-implementation-v1/implementation-receipt.md`. The 44/45 regime was bound to the Rev18 authorization base `bd8ddce2…` (not an ancestor of main) and its receipt dir is absent; 28 of the 44 paths are absent from main. **Implication:** FV5 is not a live gate for any future main packet; citing it as an obstacle to a new packet is incorrect, but citing it as "the anchor is phase-exactly owned" is also incorrect for main. It is historical evidence of V7's plan design.
- **A07 exact-candidate freeze:** H3-A07 core requires candidate SHA/tree freeze after verification and states "any later product/test byte change invalidates the candidate and requires rerun". `generation-004/a07-integration-manifest.json` candidate `4ad22a67d…` / tree `d57f0acd…` and the later verification candidate `281a8c899…` / tree `df834f67…` are both pre-change candidates; the A07/G02 line ends at `BLOCKED_PENDING_OWNER_AUTHORITY_RECONCILIATION` (F03 + SOURCEAUTH hard blockers). **Implication for any future packet editing anchor.py:** it starts a new candidate generation; it must rerun the A07 focused set (298 passed historically) and the broad Gate-0 suite, must not claim A07/G02 closure, and must record the integration-manifest blob pins as stale (they pin `5e479ab5…`). This is a disclosure/rerun obligation, not a prohibition.
- **Successor §11 approved write inventory:** exactly four product paths (`macos_stage_b_evidence_constants.py`, `_boundary.py`, `_projection.py`, `_seal.py`) and five test/support paths. `macos_stage_b_evidence_anchor.py` is **not** in it; the plan says "No additional product or test paths are proposed" and "If execution proves another path unavoidable, stop and request scope expansion before editing it." So a successor-chain-based implementation cannot touch anchor.py without a recorded scope expansion.
- **H3-A05 frozen-core deliverables:** the A05 core's required deliverables are N4B seal + exact additive B semantics; its read scope names boundary/seal/projection + two tests (no anchor.py). Its exclusive write domain is broad (`src/gate0/feasibility/`, `tests/gate0/unit/`), which **literally contains** anchor.py, but deliverables and read scope do not. Answer: anchor.py is **inside the literal write domain** but **outside the frozen-core deliverables**; broad containment does not authorize writing a non-deliverable path, and the core's own `DIRTY_BY_CONTRACT_DELTA` rule means an unplanned contract delta must stop and reconcile.
- **H3-A07 frozen-core deliverables:** false-green hardening + broad verification + candidate freeze + compact handoff; anchor.py is neither deliverable nor read scope. Same conclusion.
- **A07 support-blob list:** `generation-004/a07-integration-manifest.json` `A07_EXACT_TEN_AUTHORIZED_SUPPORT_BLOBS` includes anchor.py, but the manifest's only `owner_authorization` ref is for `scripts/stage-b-build-app.sh` (authorized path/blob/mode only) — the other support blobs rest on adoption from accepted A05/A06/A07 candidate trees, not on per-path owner text. This is a **provenance weakness** for saying "anchor.py was owner-authorized as an A07 deliverable"; it was adopted, then committed to main. Record as an open authority question (§10).

## 7. Q6 — independent verification of the four claims

(a) **VERIFIED** — see §5.

(b) **PARTIALLY_VERIFIED.** On canonical-main history the file is introduced solely by `3598c8e4f20ea53db6597402d3c2c8dd1dfeaa12` (2026-10-08 04:34:12 +0300, author `Centaurioun <86323645+Centaurioun@users.noreply.github.com>`), which adds 20 files at base `1bdf57b423ae84034184b8c4d2c441616c78301f`, including the 255-line anchor module (`git log origin/main -- <path>` → only this commit; `git log -m --diff-filter=D 3598..origin/main -- <path>` → empty, so no deletion in main's ancestry). The blob is however **not authored there**: the identical blob `5e479ab5b3ebfed33562284db246181f6d483810` exists off-main at `3683eaf25…` (2026-09-27, parent `4c1e39b4…`), which is also the tip of the off-main V7 Task-7 lineage (`2355771da` … `3683eaf25`) whose base `bd8ddce2…` is not on main. `424496b90` (archived `execution/h3-g02-integration-gen2-20261007` branch, **not** an ancestor of main; rc=1) also adds the same blob but does not contribute to main. So "materialized on main by `3598c8e4f`" is true; "originated/authored by it" is false.

(c) **VERIFIED for main.** `git ls-tree -r --name-only origin/main | grep test_evidence_anchor` → no match; `git log --all -- tests/gate0/unit/test_evidence_anchor.py` → commits `2355771da`, `e4268d1e2`, `0338ff71d`, `81089278d`, `3683eaf25`, `c2aec2daa`, … (off-main, `agent/area-a/*`). The file exists as blob `18c3f189f767330e04878215e228930993707fef` (258 lines, 23 lines more than the successor-lineage version at `e717030a`), including a `GitAnchorTestRepo` whose env sets `test@example.invalid`, and it still never asserts a failure code. Therefore the correct statement is "V7 Task-7's required test file is absent from main", not "V7 Task-7 was never implemented".

(d) **VERIFIED.** Both commits are `commit` objects but not ancestors of `origin/main` (`--is-ancestor` rc=1 each). `e717030a…` (2026-09-27 17:03:52 +0300, "docs(gate0): repair successor Task 9 plan DAG") is contained by `refs/heads/planning/g0-v7-task9-successor-spec-plan-v1`, `refs/heads/codex/g0-task3-capture-semantics-{spec,plan}-20261002`, `refs/remotes/authority/…`, `refs/codex/snapshots/…`; it contains the successor spec/plan (blobs `d3d7a461…`, `5770a349…`, matching `git hash-object` of the extracted files). `2ffcf162…` (2026-10-03 16:38:02 +0300, "chore(gate0): bind Task-4 amendment to accepted Task-3 base") contains the task-4 amendment (blob `bb2a6ccb…`) and is contained by `agent/area-a/*`, `agent/h3-a03/*`, `agent/h3-a05/*`, `codex/snapshots/*`, `refs/remotes/authority/*`. The three paths do not exist in the main worktree.

## 8. Q7 — authority disposition, smallest safe packet, what is NOT authorized

**No current instrument authorizes editing `macos_stage_b_evidence_anchor.py`.** The successor chain is the only live Gate-0 implementation authority and its §11 inventory excludes the module; H3-A05/A07 frozen cores do not include it in read scope/deliverables; the A07 closure Problem forbids adding paths under current authorization; the V7 Task-7 authorization is historical with an off-main base; WBS/#194 explicitly left the product fix unresolved.

**Smallest safe implementation packet** (recommended, in order):

1. **Bounded owner/controller authorization record** (new file under `docs/agent-runs/run-20261025-g0-1-4-git-anchor-portability/` or a G02/G0.1.4 packet record) that:
   - names the exact write set: `src/gate0/feasibility/macos_stage_b_evidence_anchor.py` and a new `tests/gate0/unit/test_evidence_anchor.py` (and, only if included, the failure-code clause);
   - records that successor spec §11's product inventory is **expanded for exactly these two paths**, with rationale (successor chain did not enumerate the anchor writer it inherited as a support blob), and that this does not reactivate the V7 phase-exact 44/45 regime or claim V7 Task-7 ownership;
   - dispositions the N3 failure-code deviation explicitly (included in this packet with a dedicated test, or deferred with a recorded Problem);
   - requires focused tests (`PYTHONPATH=.:src .venv-gate0/bin/pytest -q tests/gate0/unit/test_evidence_anchor.py tests/gate0/unit/test_evidence_boundary.py tests/gate0/unit/test_evidence_seal.py tests/gate0/unit/test_evidence_s8.py`), plus the broad `tests/gate0/unit` suite, plus Linux CI evidence for the previously failing identity-less host;
   - records the A07/G02 manifest blob-pin staleness and that no A07/G02 closure or Gate promotion is claimed;
   - declares the fixed Git identity a synthetic non-personal non-attestation value (see §9).
2. **Fallback instrument:** an ordinary controller-issued BUILD packet under the 2026-10-03 Atlas authority with an explicit exclusive path assignment (source-authorization enforcement is `DISABLED_BY_OWNER` per `AGENTS.md` item 59, so no admin grant ref is needed), but it must carry the same scope-expansion/§11 disclosure and owner visibility. This is formally available but weaker, because it would be the first packet to write outside the successor §11 inventory; the audit recommends the owner-recorded form.
3. **Rejected instruments:** silently piggy-backing on H3-A05/H3-A07 (anchor.py is not a deliverable; would also dirty their consumed contract fingerprints/read scopes); a new V7 Task-7 execution (base not on main, FV5 unsatisfiable, would falsely claim the V7 regime); editing A07 manifests/tests to accommodate the change (forbidden by the A07 Problem's `prohibited_response`).

**Not authorized today (explicit):** any `src/` or `tests/` edit for this finding; creating `tests/gate0/unit/test_evidence_anchor.py` as a V7 Task-7 artifact; changing N3 failure codes; modifying successor spec/plan/amendment; modifying A07/G02 manifests or reusing them as current after a byte change; canonical-main integration or merge outside the controller/convergence process; Gate promotion; membership claims that anchor.py is within the successor/FV5 inventory.

**Authority test to apply before implementation:** `git merge-base --is-ancestor` on the authorization's base, the exact path list in the authorization, and the frozen-core deliverable list — not the broad `write_domain`. All three currently fail for anchor.py.

## 9. Privacy and evidence-authority analysis of a fixed identity

**Current status quo leaks personal values.** Because `_git_input` scrubs identity, `git commit-tree` falls back to host auto-detection; on this macOS host the S7 commit object records the host user's name and `.local` email (the run probe redacted them as `<host>`), and on a normal developer/CI host the same applies. Rev18 §12.4 (:2049-2100) states that, in tracked evidence, a **personal name** and an **email address** are **NOT RETAINED** ("in any artifact, in any generation, for any reason"), and P13 scans declared/textual retained members. The S7 commit object is a retained Git object whose bytes are referenced (via SHA) forward in S10, even though the identity fields are not separately recorded. A fixed non-personal identity therefore **improves** privacy minimization; it does not weaken it.

**No evidence-authority weakening under current predicates.** No source module reads `author`, `committer`, `GIT_AUTHOR_*`, or `GIT_COMMITTER_*`; `verify_s7_anchor` re-reads only tree/parent/blob bytes; P18a/P18b/P20/P21 are content-addressed (tree/blob/digests); `derive_generation_identity` hashes authority bytes and an ordinal; run provenance is carried by S10/`identity.json`/run ledgers, not by Git author. Adding a synthetic author is analogous to a CI bot identity; it is **not** a signing identity, so P11/P13 are untouched. Two caveats to state in the packet: (i) Git author is not an attestation of human or tool authorship and must be documented as non-authoritative; (ii) the commit **timestamp** remains host-dependent (do not silently fix dates unless determinism is separately requested), so S7 SHA stays per-container-variable — which Rev18 already permits.

**`.invalid` consistency.** `.invalid` is an RFC 2606 reserved TLD, and the repository already uses `test@example.invalid` / `root-h@example.invalid` in tests and plans; using e.g. `Gate-0 Evidence Anchor <gate0-anchor@example.invalid>` is consistent and cannot collide with a real mailbox. (Use `example.invalid`, not a bare `@invalid`.)

## 10. Blockers / major findings

| ID | Severity | Finding |
|---|---|---|
| `AUD-B1` | **BLOCKER** | No live authority owns `macos_stage_b_evidence_anchor.py`: successor §11 excludes it, H3-A05/A07 cores do not deliver it, A07 Problem forbids path additions under current authorization, V7 Task-7 is historical with an off-main base. Implementation must wait for the bounded packet (§8). |
| `AUD-M1` | MAJOR | N3 failure-code deviation is real and untested on main: the module can only emit `EVIDENCE_REFERENCE_UNRESOLVED` (N7/P19), never `PREBUILD_ANCHOR_NOT_FROZEN` (N3/P18a). A conformance repair is an observable behavior change and needs its own clause/Problem. |
| `AUD-M2` | MAJOR | `5e479ab5…` entered canonical main as an A07 "support blob" whose convergence line is `BLOCKED_PENDING_OWNER_AUTHORITY_RECONCILIATION`; the manifest's only explicit owner authorization is for `scripts/stage-b-build-app.sh`. The support-blob inclusion of anchor.py (and others) rests on candidate adoption, not per-path owner text — confirm provenance before treating the current bytes as "accepted". |
| `AUD-M3` | MAJOR | Any edit creates a new product candidate: A07 frozen-core freeze rule requires candidate regeneration + rerun (298-test focused set + broad suite), and the G02 manifest blob pins become historical. The packet must disclose this and not claim A07/G02 closure. |
| `AUD-M4` | MAJOR | Claim (b) is only partially true: the blob predates main in an off-main Task-7 lineage based on `4c1e39b4…`/`bd8ddce2…` (not on main); the required test file exists there but was never integrated. Any narrative that says "A07 authoritatively produced the anchor" or "Task-7 was never implemented" is false. |
| `AUD-M5` | MAJOR | Current authority documents (successor spec/plan/amendment) are not in the main tree; they exist only as objects at `e717030a…`/`2ffcf162…`. Any tool/reviewer that assumes worktree paths will report them missing; authority checks must use `git show <commit>:<path>` and the blob IDs recorded in `run-20261003-gate0-successor-authority-v1/owner-implementation-authorization.json`. |
| `AUD-M6` | MAJOR | H3-A07's own core read scope references `tests/gate0/unit/test_evidence_constants.py`, which is absent from main (it exists off-main, e.g. blob `641217ff…`); several A07/A06 entrypoints are therefore not runnable as written. This is a pre-existing convergence gap to record, not caused by this design. |
| `AUD-m1` | MINOR | The prior `run-20261025-g0-1-4-broad-ci` memo's Q3 says product-code repair is unauthorized; this audit agrees and converts that finding into the instrument in §8. Cross-reference rather than duplicate the Problem. |
| `AUD-m2` | MINOR | The probe (task-1) measured additional host/config sensitivity (wall-clock affects commit SHA; repo-local `i18n.commitEncoding` can change commit bytes). The minimal identity fix does not make the anchor byte-deterministic, and no contract requires determinism; do not expand scope silently. |

## 11. Open questions

1. Should the N3 failure-code conformance repair be bundled into the portability packet (with its own test and acceptance clause) or split into a separate Problem/packet?
2. Should the fixed identity be applied to all `_git_input` calls (recommended; single env dict, also covers N4B via seal.py) or only commit-tree? Env-only is preferred over `-c` argv so the private call shape and process argv remain unchanged.
3. Should commit timestamps also be fixed for reproducibility? Not required by any frozen document; recommend **no** unless the owner asks for deterministic S7 SHA.
4. Does the controller/owner consider the A07 support-blob adoption of the off-main Task-7 lineage sufficient provenance for the current bytes, or should the bounded packet also record that lineage (`2355771da…3683eaf25`, blobs `5e479ab5…`/`18c3f189…`) and re-freeze on main?
5. If the G02/A07 line resumes, how should the now-historical blob pins `5e479ab5…` be marked (superseded by a new exact candidate) so descendants are not evaluated against stale contract fingerprints?
6. Is the successor chain expected to resume at all (its final disposition is blocked on F03/SOURCEAUTH)? If not, the portability packet should be a standalone bounded Gate-0 defect packet rather than a successor scope expansion.

## Appendix A — primary commands and outputs (condensed)

```
# current bytes
git rev-parse origin/main:src/gate0/feasibility/macos_stage_b_evidence_anchor.py
  -> 5e479ab5b3ebfed33562284db246181f6d483810
git log --oneline origin/main -- src/gate0/feasibility/macos_stage_b_evidence_anchor.py
  -> 3598c8e4f Checkpoint authorized A07 closure hard stop
git merge-base --is-ancestor 3598c8e4f origin/main        # rc 0
git merge-base --is-ancestor 424496b90 origin/main        # rc 1 (archived branch only)
git show --stat 3598c8e4f                                 # 20 files, base 1bdf57b, anchor.py +255

# off-main content origin
git rev-parse 3683eaf25:src/gate0/feasibility/macos_stage_b_evidence_anchor.py
  -> 5e479ab5b3ebfed33562284db246181f6d483810
git log -1 --format='%H %ad %P' 3683eaf25
  -> 3683eaf259aa8974a3e0d8666a9c196754bb503e 2026-09-27 18:13:08 +0300 4c1e39b4c069bdfc7df96f613a1b77d6d3a77df2
git rev-parse 3683eaf25:tests/gate0/unit/test_evidence_anchor.py
  -> 18c3f189f767330e04878215e228930993707fef  (258 lines; absent on origin/main)
git log --all --oneline -- tests/gate0/unit/test_evidence_anchor.py
  -> 2355771da, e4268d1e2, 0338ff71d, 81089278d, 3683eaf25, c2aec2daa, ...

# V7 authorization is not live on main
git merge-base --is-ancestor bd8ddce2eb024d927b2c8715d8545105479ae01c origin/main  # rc 1
git branch -a --contains bd8ddce2  # agent/area-a/h3-a06-* only
ls docs/agent-runs/ | grep rev18     # only -implementation-authorization-v1 and -plan-v7-final-review-v1

# successor authority objects off-main
git merge-base --is-ancestor e717030a origin/main   # rc 1
git merge-base --is-ancestor 2ffcf162 origin/main   # rc 1
git cat-file -e origin/main:docs/superpowers/specs/2026-09-27-g0-v7-task9-projection-dataflow-successor-spec.md  # absent
git hash-object /tmp/succ-spec.md /tmp/succ-plan.md /tmp/succ-amendment.md
  -> d3d7a461… / 5770a349… / bb2a6ccb…   (match owner record)

# failure code
grep -n '_FAILURE' src/gate0/feasibility/macos_stage_b_evidence_anchor.py   # :18 EVIDENCE_REFERENCE_UNRESOLVED
grep -rn 'PREBUILD_ANCHOR_NOT_FROZEN' src/   # constants.py:9 only
grep -rn 'EVIDENCE_REFERENCE_UNRESOLVED' tests/  # interface manifest enum only

# identity/timestamp contract absence
grep -n -i -E 'GIT_AUTHOR|GIT_COMMITTER|commit-tree|author identity|committer identity|user\.email|git identity' \
  <Rev18 spec> <V7 plan> /tmp/succ-spec.md /tmp/succ-plan.md     # rc=1, no output

# main-lineage vs successor-predecessor blob delta (2 lines)
git diff 67ea343baf8965b971a56b9a7527348ccb542e58 5e479ab5b3ebfed33562284db246181f6d483810
  # + except BlockingIOError: continue   (stdin write retry)
```

Measured identity/tree experiment (temp repos, no repo writes): same parent/tree/message with different `GIT_AUTHOR_*`/`GIT_COMMITTER_*` produced different commit SHA but identical tree SHA and identical anchored blob IDs. The run's independent probe (`evidence/probe-identity.md`) reports, across its identity scenarios, an identical anchor tree SHA `723b0994…` and, in its object-database scan, **0** real S7 anchor commit objects persisted in the worktree object database (`anchor_message_commits=0`), so no historical artifact depends on a concrete S7 SHA.

---

Audit status: complete for Q1–Q7 at base `078fd6f4b25cc1f684b16e249700e241b79cbe1c`. No product, test, branch, or commit changes were made by this audit; only this file was written.
