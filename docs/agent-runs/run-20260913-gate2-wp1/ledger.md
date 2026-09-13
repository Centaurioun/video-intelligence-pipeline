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
| A | `1a8dda7b-9939-44f6-a5ad-329b39c87d4a` | one-shot | Canonical-contract / idempotency factual audit | `lanes/A-contract-idempotency-facts.md` | pending | pending |
| B | `1c3c1b38-02c0-4705-a44e-c76cad471d12` | one-shot | Fault model & recovery semantics | `lanes/B-fault-recovery-semantics.md` | pending | pending |
| C | `7f224760-a469-41f3-92a3-1fa3fdd75dd2` | one-shot | Capacity / measurement protocol | `lanes/C-capacity-measurement-protocol.md` | pending | pending |
| D | `e5c21b3c-63cc-4d8a-a349-9bd3efe220fa` | one-shot | Evidence-to-mechanism decision rules + maturity exit criteria | `lanes/D-evidence-to-mechanism-decision-rules.md` | pending | pending |
| E | `f29451b0-62bb-420b-a231-88673f055f3a` | one-shot | Mechanism-selection / YAGNI red team | `lanes/E-mechanism-selection-red-team.md` | pending | pending |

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

## 6. Open items / next frontier

1. Collect and independently verify the five discovery lane memos.
2. Synthesize the single G2-WP1 design artifact (root-owned; 12 required answers).
3. Deterministic self-check: placeholders, contradictions, ambiguity, scope creep, shared-contract non-mutation.
4. Certification wave on the frozen design SHA.
5. Commit to `controller/gate2/portfolio-v1`, push, verify remote equality.
6. Terminate as `GOAL_NEEDS_ARCHITECTURE_REVIEW` — the first Gate-2 design is not self-approved.
