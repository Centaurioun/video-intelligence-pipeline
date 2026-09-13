# Run ledger — run-20260913-gate2-wp1

**Gate:** Gate 2 — Reliability / Scale
**Work package:** G2-WP1 — Measurement, Failure-Injection, Recovery & Mechanism-Selection Design
**Run owner (sole integrator):** DeepSeek Harness Gate-2 root controller
**Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate2`
**Controller branch:** `controller/gate2/portfolio-v1`
**Ledger ownership:** root/controller only. Lane memos are lane-owned.

---

## 1. Frozen authority envelope (verified this turn)

| Item | Value | How verified |
| --- | --- | --- |
| CANONICAL_AUTHORITY_SHA (`origin/main`) | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` | `git fetch --prune origin` + `git rev-parse origin/main` |
| CONTROLLER_START_SHA | `89ae0cf5c1feaaecc7b59434860d7f6f6e11f460` | `git rev-parse HEAD`; equals `origin/controller/gate2/portfolio-v1` (0 ahead / 0 behind) |
| GATE_EXECUTION_BASE_SHA | `2d9981c1de62b77df6b095aadbc72439a86356a3` | `git merge-base HEAD origin/main`; object present |
| SHARED_CONTRACT_BLOB (`docs/architecture/CANONICAL_CONTRACTS.md`) | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` | blob hash identical at controller HEAD and `origin/main` |
| Gate-2 maturity (start) | `M1_CONTRACTED` | `docs/gates/gate2/COORDINATOR_STATE.md` |
| Reliability/scale deficit | `NOT_OBSERVED` | `docs/gates/gate2/COORDINATOR_STATE.md` |
| Controller branch vs `origin/main` | 2 commits ahead of merge-base; `origin/main` has 10 commits since merge-base | `git rev-list --count` |
| Canonical main merged into Gate-2 branch? | **No** (intentional; authority read via `git show origin/main:<path>`) | Gate-2 prompt §2 |

No mutable ref had moved relative to the coordinator handoff anchors at the start of this run.

## 2. Harness capability preflight (all items positively observed)

| Item | Result | Evidence |
| --- | --- | --- |
| A. Correct worktree | PASS | `pwd` = `/Users/yusuf/Repos/video-intelligence-pipeline-gate2` |
| B. Correct controller branch | PASS | `git rev-parse --abbrev-ref HEAD` = `controller/gate2/portfolio-v1` |
| C. Current `origin/main` + controller head | PASS | fetch performed; SHAs as §1 |
| D. Durable Goal controls exist | PASS | `create_goal` / `get_goal` / `update_goal` exposed; base bundle mounts `dsh-goal` + `dsh-tool-goal` |
| E. Goal-round continuation capability | PASS | base bundle mounts `dsh-goal-round-driver` (`packages/bundle/base/cordis.patch.yml:295`), not disabled; `create_goal` returned `activation: "armed"`; `get_goal` returned `phase: active`, `maxGoalRounds: 10`, `activation: armed` |
| F. Subagent backend/tool actually works | PASS (positively observed, not inferred) | One-shot child `5488b6ee-094e-49eb-ad29-8633484b0786` returned six real observed values matching the controller's own measurements |
| G. Repo/shell/file access for Gate 2 | PASS | reads, `git show`, bounded local probes all succeeded |

Durable goal: `goal-25eae9d3-c49c-4857-ace1-15b1a7650fec`, revision 1, `maxGoalRounds: 10`.

**Recorded limitation:** the Harness `subagent` tool exposes no per-spawn model/reasoning override, so the *effective child model* is `NOT_OBSERVED`. Repository `AGENTS.md` rule 21 constrains *Codex* subagents (Luna Medium); this run used Harness children only. This limitation is recorded rather than asserted away. No Codex writer was used.

## 3. Dispositions

| # | Identity | Type | Task | Memo | Status | Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| — | `5488b6ee-094e-49eb-ad29-8633484b0786` | one-shot | Harness capability probe (read-only) | none (returned inline) | finished | `ACCEPTED` as preflight evidence; closed/inactive |
| A | `1a8dda7b-9939-44f6-a5ad-329b39c87d4a` | one-shot | Canonical-contract / idempotency factual audit | `lanes/A-contract-idempotency-facts.md` | finished (359 lines) | `INTEGRATED` — definitions table and contradiction register C-1…C-11 promoted into design §3/§15 after controller re-verification; closed/inactive |
| B | `1c3c1b38-02c0-4705-a44e-c76cad471d12` | one-shot | Fault model & recovery semantics | `lanes/B-fault-recovery-semantics.md` | finished (249 lines) | `INTEGRATED` — 13 definitions, 12-class taxonomy, survivability, determinism rules promoted into design §3/§4/§7; closed/inactive |
| C | `7f224760-a469-41f3-92a3-1fa3fdd75dd2` | one-shot | Capacity / measurement protocol | `lanes/C-capacity-measurement-protocol.md` | finished (397 lines) | `INTEGRATED` — measurement variable table, policy limits, no-threshold rule promoted into design §2.3/§5/§6/§9.8; closed/inactive |
| D | `e5c21b3c-63cc-4d8a-a349-9bd3efe220fa` | one-shot | Evidence-to-mechanism decision rules + maturity exit criteria | `lanes/D-evidence-to-mechanism-decision-rules.md` | finished (289 lines) | `INTEGRATED` — decision procedure, deficit taxonomy, per-mechanism table, M2/M3 exit criteria promoted into design §9/§10/§11/§12; closed/inactive |
| E | `f29451b0-62bb-420b-a231-88673f055f3a` | one-shot | Mechanism-selection / YAGNI red team | `lanes/E-mechanism-selection-red-team.md` | finished (572 lines) | `INTEGRATED` — rigged-baseline guards, scope-creep audit, falsification tests T1–T9, over-claim register promoted into design §10.1/§13/§14/§16; envelope hazard F0.1 promoted to binding rule G2-A1; closed/inactive |
| CERT-1 | `60e9e004-0250-4d89-9c8d-62e08a2d957f` | one-shot | Certification: contract boundary & internal consistency | `lanes/CERT-1-contract-consistency.md` | finished (208 lines) | `ACCEPTED` — `CERTIFIED_PASS_WITH_COMMENTS`, 0 blockers, 6 non-blocking comments; all 6 fixed in remediation; closed/inactive |
| CERT-2 | `3e1f610d-0faa-4fae-b390-276b736ce0b1` | one-shot | Certification: evidence classes & falsifiability | `lanes/CERT-2-evidence-falsifiability.md` | finished (438 lines) | `ACCEPTED` — `CERTIFIED_BLOCKED`, 6 blockers B1–B6; all reproduced by the controller and fixed in remediation; closed/inactive |
| CERT-3 | `345b5dee-a7d0-4557-a71c-26fdc69a1ceb` | one-shot | Certification: adversarial falsification & code citations | `lanes/CERT-3-adversarial-falsification.md` | finished (369 lines) | `ACCEPTED` — `CERTIFIED_BLOCKED`, 7 blockers B-1…B-7; all reproduced by the controller and fixed in remediation; closed/inactive |
| CERT2-A | `5616eb79-3304-46fa-80a1-106e574b4715` | one-shot | Generation-2: CERT-2 B1–B6 + CERT-1 #1–#6 closure | `lanes/CERT2-A-blocker-closure.md` | finished (437 lines) | `ACCEPTED` — `CERTIFIED_PASS_WITH_COMMENTS`; 12/12 assigned items closed substantively, 0 new blockers; 2 non-blocking comments (numbering gap; `errno=8` traceability); closed/inactive |
| CERT2-B | `b002da74-0d56-4829-9e7f-a79740bc46b5` | one-shot | Generation-2: CERT-3 B-1…B-7 + C-1…C-5 closure | `lanes/CERT2-B-blocker-closure.md` | finished (392 lines) | `ACCEPTED` — `CERTIFIED_BLOCKED`; 7/7 blockers + 5/5 comments closed; **1 new blocker**: §20 asserted a completed re-certification that had not happened; closed/inactive |
| CERT2-C | `347a874c-45a8-4828-996f-09b3775083cb` | one-shot | Generation-2: adversarial regression hunt | `lanes/CERT2-C-regression-hunt.md` | finished (417 lines) | `ACCEPTED` — `CERTIFIED_BLOCKED`; **3 new regressions**: the same §20 over-claim, a `C1`/`C2` identifier collision, and a stale `§9.7` reference in this ledger; all confirmed by the controller; closed/inactive |
| CERT3-A | `39f52f53-1d8a-4249-828c-cbfd3d7e693d` | one-shot | Generation-3: bounded closure check on remediation pass 2 | `lanes/CERT3-A-closure-check.md` | finished (285 lines) | `ACCEPTED` — `CERTIFIED_PASS_WITH_COMMENTS`; REG-1, REG-2, REG-3, N-1 all RESOLVED; 8/8 assigned items sufficient; 0 blockers; closed/inactive |
| CERT3-B | `84f0fb44-648f-4f40-8284-47ca9a9c4016` | one-shot | Generation-3: bounded regression re-hunt on changed regions | `lanes/CERT3-B-regression-rehunt.md` | finished (508 lines) | `ACCEPTED` — `CERTIFIED_BLOCKED`; **2 new pass-2 regressions** (REG-4 ledger self-reference; REG-5 §20.1 non-blocking-comment over-claim) plus pre-existing over-claims reported; all confirmed by the controller; closed/inactive |

All five discovery lanes started from the same frozen controller SHA `89ae0cf5…`.

### 3.1 Lane isolation and write mode

Lane write mode is `REVIEW_ONLY` for all five lanes: each lane may write exactly one unique memo path and no other file. Lanes share the Gate worktree, which is explicitly permitted for read-only/research/review children by the DeepSeek executor amendment §6 and the Gate-2 controller prompt §10, notwithstanding the Codex-era isolated-branch default in `docs/architecture/SUBAGENT_LANE_PROTOCOL.md` §4. The four protocol stop conditions (branch=`main`, canonical-main worktree, worktree path mismatch, `head_sha != base_sha`) do not apply to any lane.

### 3.2 Recorded protocol deviations

1. **Lanes do not commit their own memos.** `SUBAGENT_LANE_PROTOCOL.md` §5 says a child commits lane-owned evidence before handoff. Five concurrent children sharing one worktree must not race the shared git index, so the controller commits all lane memos in a single integration commit. This preserves the intent (durable, git-backed lane evidence, separable from candidate changes) while removing the index race. There are no candidate-write lanes in this run, so no candidate patch needs separating from evidence.
2. **Preflight tuple added mid-flight.** The controller initially omitted the §4.1 mandatory preflight tuple from the lane prompts. On discovering §4.1, the controller issued a steering message to all five running lanes requiring the tuple (`repository_root`, `worktree_path`, `branch`, `base_sha`, `head_sha`, `write_mode=REVIEW_ONLY`, `allowed_write_paths`) be recorded in the memo and verified by command, with `BLOCKED` mandated on any mismatch. The controller verified each returned tuple before accepting a handoff.

## 4. Controller-observed environment facts (MEASURED, this machine, this turn)

Scope: bounded read-only probes on the Gate-2 worktree host. These are environment facts, not Gate-2 capacity measurements and not a reliability result.

| Probe | Observed |
| --- | --- |
| `python3 --version` | `Python 3.14.7` (`/opt/homebrew/bin/python3`) |
| `python3 -c "import pytest"` | `ModuleNotFoundError: No module named 'pytest'` |
| `/usr/bin/python3.11` (Gate-0 config `runtime.python_path`) | **ABSENT** |
| `/usr/bin/bwrap` (Gate-0 config `sandbox.bwrap_path`) | **ABSENT** |
| `ffmpeg` / `ffprobe` | PRESENT at `/opt/homebrew/bin` |
| `sysctl -n hw.ncpu` | `15` |
| `sysctl -n hw.memsize` | `25769803776` (24 GiB) |
| `df -h .` | 926 GiB volume, 444 GiB available |

Consequence recorded for G2-WP1: the Gate-0 `config/gate0/default.json` runtime/sandbox identity (`/usr/bin/python3.11`, `3.11.9`, `/usr/bin/bwrap`) does **not** exist on the current platform, and `pytest==8.3.3` from `requirements/gate0.lock` is not installed. The Gate-2 measurement protocol must therefore declare interpreter/runtime identity explicitly and must not inherit stale Gate-0 runtime identity values.

## 5. Controller-observed implementation facts (MEASURED by reading bytes)

| Fact | Evidence |
| --- | --- |
| `src/`, `schemas/`, `tests/`, `config/`, `requirements/`, `scripts/` are byte-identical between controller HEAD and `origin/main` | `git diff --stat HEAD origin/main -- src schemas tests config requirements scripts` produced no output |
| Non-`repeat`, non-`preflight` Gate-0 stages do not execute; they emit `{"status":"NOT_OBSERVED"}` with exit 20 | `src/gate0/cli.py:241-242` |
| `attempt` records are persisted only on the `repeat` path | `src/gate0/cli.py:182-191` |
| Gate-0 T00–T11 verification was local/synthetic with real runtime execution, host enforcement, model feasibility and archive execution `NOT_OBSERVED` | `origin/main:docs/gate0/implementation-receipt.md` |

## 6. Design artifact and deterministic self-check

| Item | Value |
| --- | --- |
| Design path | `docs/superpowers/specs/2026-09-13-gate2-reliability-measurement-fault-injection-recovery-design.md` |
| Design status | `DRAFT_FOR_ARCHITECTURE_REVIEW` — not self-approved |
| Certified design commit | `082a195e648f8fa6f1fdcf01ef8434139fa9c49d` |
| Certified design blob | `433ae434626b17112ad635688c339923a80daa09` |
| Size | 779 lines |

Deterministic checks run by the controller against the committed artifact:

| Check | Result |
| --- | --- |
| All 12 required questions present as sections | PASS (Q1–Q12 each present) |
| Placeholder scan | PASS (only the word "placeholder" describing placeholder *digests* and the placeholder-scan criteria) |
| Cross-reference audit — every `§N` and `§N.M` reference resolves to a real heading | PASS (fixed one dangling `§14 O2` reference before commit) |
| Mechanism-discipline grep | PASS — ≥9 explicit `NOT justified` assertions; no recommendation |
| Shared-contract blob unchanged | PASS — `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` at controller HEAD |
| Workspace verifier (pre-change baseline vs post-change) | Identical 3 pre-existing environmental failures before and after; no new failure; secret scan PASS. The 3 are: `local branch is not main` (by design — Gate controller branch), `reference-pack source/map integrity check failed` (`external/` unpopulated), `prototype .env.local is absent or not ignored` |
| Pre-existing untracked state preserved | PASS — `.agents/` was never staged, modified, or deleted |

## 7. Verification performed by the controller (candidate evidence → accepted evidence)

Lane assertions were re-checked against the bytes rather than accepted on the child's word:

- `STAGE_REENTRY` predicate, and that it is keyed on stage and not `attempt_id`;
- the five-part idempotency key and the exclusion of `target_set_digest`;
- the `NOT_OBSERVED` / exit-20 CLI branch for non-`repeat`, non-`preflight` stages;
- `_RUNTIME_ONLY` stripping of replay identity;
- absence of seed/concurrency/repetition fields in the frozen config;
- byte-identity of `src/`, `schemas/`, `tests/`, `config/`, `requirements/`, `scripts/` between controller HEAD and `origin/main`;
- the environment facts recorded in ledger §4;
- the §4.1 lane acceptance check: zero tracked/staged changes, all untracked paths inside the assigned run directory or pre-existing, and all five preflight tuples reporting `head_sha = base_sha = 89ae0cf5…`;
- a supersession check across all 273 refs confirming the only Gate-2 artifact anywhere is `COORDINATOR_STATE.md` — no pre-existing approved Gate-2 design exists.

Lane claims that are structural inference rather than observation were labelled as such and were **not** promoted to `MEASURED`.

## 8. Certification convergence accounting and residual blocker register

### 8.1 Generations used

| Generation | Lanes | Outcome |
| --- | --- | --- |
| Discovery wave | A, B, C, D, E (5 lanes) | Design authored; 12 required answers; deterministic self-check |
| Certification 1 | CERT-1, CERT-2, CERT-3 | PASS_WITH_COMMENTS / BLOCKED (6) / BLOCKED (7) |
| Remediation 1 | controller | 41 replacements; committed `f161b544` |
| Certification 2 | CERT2-A, CERT2-B, CERT2-C | PASS_WITH_COMMENTS / BLOCKED (1 new) / BLOCKED (3 new) |
| Remediation 2 | controller | 17 design + 1 ledger replacements; committed `4e9cdac` |
| Certification 3 | CERT3-A, CERT3-B | PASS_WITH_COMMENTS (0 blockers) / BLOCKED (2 new) |

**Bounded-convergence stop.** The repository allows at most **two** remediation generations after the
discovery wave. Both have now been used. Certification 3 still returned blockers on the second
lane, so the controller **stops here rather than opening a third remediation generation**, per the
explicit no-unbounded-perfection-loop rule. The residual defects below are handed to architecture
review rather than looped on.

### 8.2 Certification status of the delivered design revision — read this before trusting it

| Item | Value |
| --- | --- |
| Delivered design revision | `4e9cdac9344991c74591293c176ddd9b804c52e0` |
| Delivered design blob | `3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d` |
| CERT3-A verdict on it | `CERTIFIED_PASS_WITH_COMMENTS` — 0 blockers; REG-1/REG-2/REG-3/N-1 all RESOLVED; 8/8 assigned items sufficient |
| CERT3-B verdict on it | `CERTIFIED_BLOCKED` — 2 new regressions, plus pre-existing over-claims reported |

**Therefore the delivered design revision is NOT fully certified.** It is a `DRAFT_FOR_ARCHITECTURE_REVIEW`
carrying a known, enumerated, one-line-each residual defect list. Generation 1's 13 blockers **are**
closed; the residuals below are all textual. None affects the design's scientific conclusions, its
mechanism discipline, the shared-contract boundary, or its maturity claim.

### 8.3 Residual defect register (exact required edits; NOT applied by this run)

| ID | Location | Defect | Exact required edit |
| --- | --- | --- | --- |
| `REG-5` | design §20.1, L936–L940 | "All four are corrected in this second and final remediation pass, **together with the non-blocking comments those lanes raised**" over-claims: CERT2-B `N-C3` (contention-bound tension between §5 and DEP-7/§13.2/AR-4) and `N-C5` (§20's list omits the remediated CERT-3 `C-1`/`C-2`/`C-3`) were not addressed | Delete the clause "together with the non-blocking comments those lanes raised" and add: "Not all non-blocking comments were addressed; `N-C3` and `N-C5` remain open and are recorded in the run ledger." |
| `PRE-1` | design, evidence-appendices paragraph, L60–L61 | "their findings were independently re-verified by the controller against the bytes before any were promoted into this design (§18)" **contradicts** the corrected §18/§18.1, which now admit that one claim was promoted without re-verification | Replace with: "findings were checked against the bytes where the controller records doing so; §18.1 states precisely what was and was not re-verified, including one claim promoted without re-verification." |
| `NIT-1` | design L249 | Residual `(c-live)` shorthand survives the §4(c) rename to `live-injection`/`offline-synthesis` | Rename to `(c) live-injection`. |
| `NIT-2` | design L282 | "one validator formatting path" mischaracterises `src/gate0/contracts/validator.py:213`, which is a policy-expiry comparison, not formatting | Replace with "one validator policy-expiry comparison path". |

`REG-4` (a newly authored `(see §10)` self-reference in this ledger that resolved to no section) was
found by CERT3-B and **has been fixed in this ledger**, since the ledger is controller-owned
bookkeeping and is not the certified artifact.

### 8.4 Additional pre-existing items reported, not fixed

CERT3-B's whole-document sweep also reported: design L127/L754 "B0 … synthetically verified" should be
tied explicitly to `origin/main:docs/gate0/implementation-receipt.md`; undefined `R10`/`R12`
references carried over from the red-team lane's guard numbering; and this ledger's §4/§5 wording.
These are documentation-hygiene items, not evidence defects, and are left for the remediation that
follows architecture approval.

## 9. Open items / next frontier

1. Terminate this run as `GOAL_NEEDS_ARCHITECTURE_REVIEW` — the first Gate-2 design is not self-approved.
2. Apply the §8.3 residual edits (four one-line textual fixes) in the remediation that follows approval,
   then re-freeze and certify the corrected revision.
3. Await architecture answers to AR-1…AR-6 (design §17) before any `writing-plans` transition.
4. No `<run_id>/ledger.md` claim here should be read as a Gate-2 promotion; maturity remains
   `M1_CONTRACTED` and the reliability/scale deficit remains `NOT_OBSERVED`.

## 10. Owner architecture approval (2026-09-13)

| Item | Value |
| --- | --- |
| Gate | Gate 2 — Reliability / Scale |
| Approval | `USER_APPROVED_ARCHITECTURE` — explicit owner authorization of the G2-WP1 architecture-review disposition |
| Approval date | 2026-09-13 |
| Prior reviewed design blob | `3acc03faafa86b02ca4a977c3abf8e0a85d0bd0d` |
| `ERRATUM_COMMIT_SHA` | `a546e65b76a990e6e40d3f67619a8fa2e63bc855` |
| `APPROVED_DESIGN_BLOB_SHA` | `0fee9ae94c1640e665edd98ac11305838fd099ec` |
| Constrained erratum scope | `REG-5`, `PRE-1`, `NIT-1`, `NIT-2` — the exact defects in §8.3 above |
| Maturity after approval | `M1_CONTRACTED` (unchanged) |
| Pre-deficit ceiling | `M3_SYNTHETIC_READY` |
| Implementation authorization | **NOT GRANTED** |
| Shared contract | `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` — unchanged; consumed, never modified |

### 10.1 Nature of the erratum

This is an **owner-authorized correction**, not a third remediation generation. The repository's
bounded-convergence limit (at most two remediation generations after the discovery wave) was
already reached at `4e9cdac` and remains respected. Historical lane memos were **not** rewritten;
the erroneous placeholder count and the superseded `(c-live)` label remain exactly as the lanes
wrote them. The corrections live in the design (`§21.1`) and in §8.3 above.

The erratum also confirms, rather than re-opens, the independent certification history: the owner
approval resolves the architecture-review gate and does **not** certify the new blob. The new blob
has undergone **no** additional independent certification generation. Two bookkeeping pointers and
one bracketed historical note were added for coherence; they change no scientific or architectural
substance, and the design states this explicitly in `§21.1`.

### 10.2 Owner-approved architecture dispositions

`AR-1 = RESOLVED_ARCHITECTURALLY`; `AR-2 = APPROVED_GATE2_LOCAL_ARTIFACT_SURFACE`;
`AR-3` = a real serial baseline is a required precondition for any real conclusion, but this
approval authorizes **no** Gate-0 implementation; `AR-4 = RESOLVED_EXPERIMENT_LOCAL_ONLY`;
`AR-5A = IDEMPOTENCY_KEY_FORMULA_NOT_CHANGED`, `AR-5B = GATE0_ATTEMPT_SERIALIZATION_REMEDIATION_REQUIRED`;
`AR-6 = APPROVED` (no mechanism justified today). Full text: design `§21.2`, not paraphrased here.

Dependency dispositions after approval (design `§21.3`): `DEP-2`, `DEP-3`, `DEP-10` →
`PARKED_GATE0_REMEDIATION`; `DEP-1`, `DEP-4` → `PARKED_UPSTREAM_GATE0`; `DEP-5`, `DEP-6`, `DEP-9` →
`PARKED_UPSTREAM_DEPENDENCY`; `DEP-7` → `PARKED_FOR_REAL_OUTCOME_PROTOCOL` (not an `M2`/`M3`
blocker); `DEP-8` → `RESOLVED_FOR_SYNTHETIC_GATE2_PLANNING`. Parked dependencies may appear in the
Gate-2 `M2`/`M3` plan only as synthetic fakes or interfaces, never as repairs.

### 10.3 Run accounting clarification

`G2-WP1` used **14** Harness child invocations: **13 substantive** discovery/certification lanes
(5 discovery + 3 + 3 + 2 certification), plus **1 separate capability-probe child** that produced no
design content and is not a lane.

### 10.4 Next planning frontier

`G2-WP2` — transition the approved design through `superpowers:writing-plans` and produce one
executable implementation plan for reversible `M2_SCAFFOLDED` → `M3_SYNTHETIC_READY` synthetic
Gate-2 preparation. The plan must bind this ledger's `APPROVED_DESIGN_BLOB_SHA` and the shared
contract blob, and must not plan implementation execution, `M4`, real/protected media, provider or
cloud work, Gate-0 remediation, or mechanism adoption. Executing the plan requires a separate
explicit owner authorization at the plan's exact commit/blob identity.
