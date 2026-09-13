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
| CERT3-A | (see §10) | one-shot | Generation-3: bounded closure check on remediation pass 2 | pending | pending | pending |
| CERT3-B | (see §10) | one-shot | Generation-3: bounded regression re-hunt on changed regions | pending | pending | pending |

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

## 8. Open items / next frontier

1. Collect and disposition the three certification lane memos.
2. Resolve any justified blockers in at most one remediation pass (bounded convergence).
3. Commit certification evidence; push `controller/gate2/portfolio-v1`; verify remote equality.
4. Terminate as `GOAL_NEEDS_ARCHITECTURE_REVIEW` — the first Gate-2 design is not self-approved.
5. Await architecture answers to AR-1…AR-6 (design §17) before any `writing-plans` transition.
