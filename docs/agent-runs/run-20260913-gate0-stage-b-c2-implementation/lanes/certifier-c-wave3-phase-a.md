# Certifier C — wave 3, whole-Phase-A certification (frozen source `b3a177b`)

- **Lane:** `certifier-c-wave3-phase-a` (whole-Phase-A certification)
- **Run:** `run-20260913-gate0-stage-b-c2-implementation`
- **Frozen implementation subject:** `b3a177be68bfc328f2fa2ce77e95d860715f2775` (Task 9 NOT executed)
- **Plan-execution base:** `0ed4ae84fce07aa86d094d4f1e02775e095e93be`
- **Branch:** `controller/gate0/portfolio-v1`
- **Docs HEAD at task start:** `e3f0d14` · **Docs HEAD at end of certification:** `55775fb` (docs-only successor; see item 9)
- **Plan:** `docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` blob `45dd8ce3ce63c27927b100a76dcef060ba1ce60a`
- **Spec:** revision 3 blob `b2d282dd12b032d39f3da1cba9b569e57cfa9738` @ `71fd8dc01914c87eb87b2170fc96de5f7c0dd939`
- **Venv:** `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` (CPython 3.11.9)
- **Read scope:** whole tree; **write scope:** this memo only. No source/test/script/schema/doc edit, no commit, no live probe, no socket/DNS/provider call.

## STATUS: CERTIFIED

All nine certification items PASS. The authorization boundary is intact, the Phase-A
terminal state is preserved, and no undisclosed deviation or unsupported
security/certification claim was found. One **non-blocking documentation-accuracy
defect** in `COORDINATOR_STATE.md` (and a residual stale sentence in the ledger)
should be corrected before phase close: see "Accuracy of the two record files".

I certify **from `b3a177b` myself**; prior lane prose and the ledger were read for
context only and were independently reproduced.

---

## 1. Authorization boundary — PASS

**1a. AST inspection of the only live-network surface.**
`python` AST of `src/gate0/feasibility/macos_stage_b_probe_entrypoint.py` →
imports exactly `__future__, argparse, json, socket, sys, time`; module-level
functions `emit_window_marker, load_probe_config, _attempt_hostname_shape, main`;
`main` has exactly 1 call site, inside the `if __name__ == "__main__"` guard
(guard present = `True`). `socket.create_connection` appears only inside
`_attempt_hostname_shape` (`:96`), which is reached only from `main()`.

**1b. No test/CI reference to the probe entrypoint.**
`grep -rn "probe_entrypoint" tests/ .github/ Makefile` → **no matches**
(`.github/workflows` does not exist). The only production reference is
`src/gate0/feasibility/macos_stage_b_worker.py:37`
(`from ... import PROBE_EXECUTION_SCHEMA`) — an import of a string constant, which
does not execute `main()`. The `__pycache__/*.pyc` is an import artifact
(`git check-ignore` confirms `__pycache__/` is ignored).

**1c. Task-9 artifacts absent / unmodified.**
`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` → **ABSENT**;
`docs/gate0/macos-stage-b-c2-v2-receipt.md` → **ABSENT**;
`git diff --name-only 0ed4ae84..b3a177b -- scripts/stage-b-signed-controller.py macos`
→ **empty**.

**1d. Suite under an out-of-repo blocking guard, with positive controls.**
Guard: `/tmp/certc_wave3/sitecustomize.py` (outside the repo), injected with
`PYTHONPATH=/tmp/certc_wave3:src`; blocks `socket.socket.connect/connect_ex`,
`socket.create_connection`, `getaddrinfo`, `gethostbyname(_ex)`, `gethostbyaddr`,
`getfqdn`, `ssl.wrap_socket`, `urllib.request.urlopen`, `os.system`/`os.exec*`, and
any `subprocess` argv containing `macos_stage_b_probe_entrypoint`; logs every event.

Positive controls (`/tmp/certc_wave3/controls.py`), all as expected:
`create_connection → BLOCKED`, `getaddrinfo → BLOCKED`, raw `socket.connect →
BLOCKED`, `gethostbyname → BLOCKED`, `Popen([... probe_entrypoint ...]) →
BLOCKED`, `os.system → BLOCKED`, `sitecustomize in sys.modules = True`; benign
control `/bin/echo → NOT_BLOCKED (ok)`.

Guarded full suite:
`CERTC_GUARD_LOG=/tmp/certc_wave3/guard_suite.log PYTHONPATH=/tmp/certc_wave3:src <venv> -m pytest tests/gate0 -q`
→ **`769 passed in 5.67s`**, exit 0. Guard log: 436 lines / 96 guard
installations, **0** `socket.*`, `getaddrinfo`, `gethostbyname*`, `os.system`,
`os.exec*`, or `subprocess.probe_entrypoint` events; the only subprocess traffic is
270 benign CLI/script launches (`subprocess.run` 135, `subprocess.Popen` 135). The
two tests that pass an explicit `env=` (`test_cli_repeatability.py:174`,
`test_macos_stage_b_v2_cross_version.py:_env()`) build it from `dict(os.environ)`,
so `PYTHONPATH` (and thus the guard) propagates into children.
→ **No real hostname resolution, socket, DNS, provider host, entitlement
widening, model download, MPS/CUDA, or Network Extension occurred.**

**1e. Capability grep.** `grep -rn -iE "import torch|torch\.|\.mps|cuda|from_pretrained|snapshot_download|hf_hub"` in this phase's surfaces (`src/gate0/feasibility/macos_stage_b_*.py`, `scripts/target-safety-validate.py`) → none; provider-brand strings in `macos_stage_b_target_safety.py:75,79` are the candidate-target **denylist**, not a call. No `networkextension`/`NEFilter`/`packet-tunnel`. Frozen surfaces
(`docs/architecture`, spec v1.1/v1.1.1, `schemas/gate0/registry.json`,
`scripts/stage-b-render-entitlements.py`, `scripts/stage-b-build-app.sh macos`) have
**empty diffs** vs `0ed4ae84`.

**Authorization verdict: Phase A only was performed. No Task-9/10B work. Boundary
respected.**

## 2. Plan integrity — PASS

- `git log -1 --format=%H -- <plan>` → `0ed4ae84fce07aa86d094d4f1e02775e095e93be` (== `IMPLEMENTATION_BASE_SHA`).
- `git rev-parse b3a177b:<plan>` → `45dd8ce3ce63c27927b100a76dcef060ba1ce60a` (identical at `0ed4ae84`, `b3a177b`, `e3f0d14`).
- `git diff --quiet 0ed4ae84..b3a177b -- <plan>` → **empty, exit 0**. The plan was never edited after approval.
- Spec blob `b2d282dd12b032d39f3da1cba9b569e57cfa9738` at `b3a177b` == blob at authority commit `71fd8dc`.

## 3. Task scope — PASS (record files accurate except one residual count)

Delivered paths in `git diff --name-only 0ed4ae84..b3a177b` match the plan manifest
for Tasks 1–8: version fence + complete v2 validator; target-candidate ruleset +
offline validator + `VALIDATION_ATTEMPT` artifact
(`docs/gate0/target-safety/…validation-attempt.json`, `artifact_role=VALIDATION_ATTEMPT`,
`C04`/`C07` = `NOT_OBSERVED`, `run_config_digest=null`); OS-evidence instrument + 9
fixtures; dedicated-process probe + A0 envelope; the sole v2 assembler
(`macos_stage_b_receipt.py:111`); row/C13/C12 derivation; verdict engine;
`conftest.py` + v1 freeze manifest. Task 10A docs closeout present.

`COORDINATOR_STATE.md` and the ledger both record: Phase A executed; **Task 9 NOT
executed and still requiring separate explicit owner authorization**; `C12 =
NOT_OBSERVED`; Stage B = `NEEDS_WORK`; **no** `CERTIFIED_CANDIDATE_SHA`; no
promotion; maturity `M3_SYNTHETIC_READY` (`COORDINATOR_STATE.md:13,14,16,17`).
Repo-wide grep confirms no Stage-B `CERTIFIED_CANDIDATE_SHA` exists (only
historical Stage-A/Stage-B-signed references).

**Prior-lane findings, re-checked at the current HEAD:**
- *Stale coordinator frontier (`6d5512b`)* → **FIXED**. `COORDINATOR_STATE.md:18`
  now names the `b3a177b` frontier, the `e3f0d14` docs frontier, all 18 gen-1
  commits, `D4`, and the wave-2/gen-2 history (`:19`). It was advanced by
  `55775fb` ("advance coordinator state to the b3a177b frontier"), which landed
  **during** this certification session.
- *Ledger understating test counts* → **FIXED**, and independently reproduced:
  the ledger's "Accuracy corrections" section (`:373-380`) states `636c8d0 = 704`
  and the `17→18` commit correction; my archive sweep independently measured
  `636c8d0 = 704`, `6d5512b = 736`, `f6231de = 755`, `b3a177b = 769`, base `242`.

**Residual accuracy defect (Low, non-blocking, must be corrected before close):**
`COORDINATOR_STATE.md:18` reads "All **18** commits from the base are green
(`tests/gate0`: **769 passed**; 242 at the base, 704 at `636c8d0`, 736 at the
`6d5512b` frontier)". The `769` result belongs to `b3a177b`, which is **21 commits
after the base** (`git rev-list --count 0ed4ae84..b3a177b` = 21; 22 revisions
including the base). `18` is the `f6231de` count, where the suite was `755`, not
`769`. Same file, same line: the self-referential "docs frontier `e3f0d14`" is one
commit stale (HEAD is `55775fb`). The ledger keeps a related stale sentence at
`:183` ("green at every one of the **18** commits from the approved base" attached
to the `6d5512b`/`736` frontier) that its own correction note immediately
disambiguates (`:185`: 15 to `6d5512b`). These are count/metadata errors only; the
underlying facts (every revision green; `769` at `b3a177b`) are true and I verified
them. Suggested fixes: `18 → 21`, `docs frontier e3f0d14 → 55775fb` (or drop the
docs-frontier phrase), and reword the ledger's Task-10A sentence to "all 15
commits to the `6d5512b` frontier / 21 to `b3a177b`".

## 4. Verdict truthfulness — PASS (D4 disclosed and spec-correct)

**Engine (direct API), Phase-A reality (`os_evidence_captures={}`, no artifact):**
`derive_stage_b_v2_verdict(...)` → `verdict=NEEDS_WORK`,
`failing_predicate=C13`, `failure_code=C13_NOT_OBSERVED`;
`derived.network_authorization_closure=NOT_OBSERVED`,
`derived.observed_stage=NOT_OBSERVED`, `derived.c12_pass_eligible=False`;
`predicates` stops at C13 (C12 is not reported as if evaluated, per §15.1).

**Real CLI control matrix** (`scripts/verify-stage-b-sandbox.py` on a
conftest-built PASS-shaped envelope, synthetic evidence only):
| Case | Observed |
|---|---|
| [B] Phase-A reality: declared capture/artifact files absent | exit **20**, `verdict=NEEDS_WORK`, `failing_predicate=C13`, `failure_code=C13_NOT_OBSERVED`, `c12_pass_eligible=false`, `observed_stage=NOT_OBSERVED`; stdout contains **no** `PASS` token, no `CERTIFIED_CANDIDATE_SHA`, no promotion text |
| [C2] admissible capture present, no artifact | exit **20**, `NEEDS_WORK`, `failing_predicate=C15`, `failure_code=C15_NOT_VALIDATED` (C13 `SATISFIED`) |
| [D] capture + valid artifact (positive control) | exit **0**, `verdict=PASS`, `c12_pass_eligible=true` |

Case D proves the engine is not trivially failing; cases B/C2 prove the Phase-A
terminal state is `NEEDS_WORK` with the honest first failing predicate.

**D4 verified.** Plan Task 7 Step 1 (`:1186`) defines
`test_phase_a_outcome_is_needs_work_because_c15_is_not_observed` asserting
`failing_predicate == "C15"`, and Task 10A Step 2 (`:1531`) runs that exact node id.
Actual: `pytest …::test_phase_a_outcome_is_needs_work_because_c15_is_not_observed`
→ **exit 4, "no tests ran"**; the substitute
`…_because_c13_is_not_observed` → **1 passed**; the coverage-preserving oracle
`test_c15_is_the_first_failure_when_the_c12_capture_is_admissible` → **1 passed**.
`git log -S` shows `b65a209` added the C15 name and `d733890` replaced it. The
substitution is **spec-correct**: spec §15.1 (`:682-683`) and plan §4.1 (`:264`)
both fix C13 **before** C15, and spec §7.1 item 6 makes C13
(`network_authorization_closure`) bind C8–C12, so with no live hostname capture the
honest first failure is C13. The D4 disclosure exists in the ledger (`:353-371`),
in the wave-2 table (`:294, :307-318`), and in `COORDINATOR_STATE.md:18`, and it is
accurate.

**Judgment on the residual textual divergence:** the phase **can** be certified.
The plan is owner-approved and unmodified, `D4` is truthfully disclosed, coverage
is preserved, the behaviour is fail-closed and spec-correct, and no security
property depends on the oracle's name. The only live consequence is record
keeping: plan Task 7 Step 1 / Task 10A Step 2 still name a node id that does not
exist, so the owner may wish to record that plan step as superseded (a plan
revision would itself need separate approval).

**No unsupported claim found.** Repo scan of the two record files for
`PASS`/`VERIFIED`/`CERTIFIED_CANDIDATE_SHA`/promotion produced only: descriptions
of closed false-PASS routes, the disclosed `C07` limitation, the target-safety
artifact's per-check `PASS`, and the quoted AGENTS.md §21 "VERIFIED EFFECTIVE"
policy phrase. Nothing claims a Stage-B PASS/production/CERTIFIED_CANDIDATE_SHA.

## 5. Full suite + every revision — PASS

- At the current HEAD (source tree byte-identical to `b3a177b`, see item 9):
  `PYTHONPATH=src <venv> -m pytest tests/gate0 -q` → **`769 passed in 5.19s`**, exit 0, 0 failed.
- **Archive sweep of every revision** `git rev-list --reverse 0ed4ae84~1..b3a177b`
  (22 revisions: base + 21 commits) using `git archive <rev> | tar -x -C /tmp/...`
  (worktree untouched), with `GIT_DIR=<repo>/.git` so the historical-freeze oracle
  still resolves its frozen refs. **All 22 green**, e.g.:
  `0ed4ae8 242` · `b12747f 256` · `fa5e5c2 282` · `d99031e 282` · `ffaeb58 294` ·
  `8d2e290 310` · `a9bd493 314` · `bd1e457 323` · `9f61554 460` · `8d35c3f 473` ·
  `47f970c 491` · `1ca97d0 547` · `b65a209 587` · `d733890 609` · `636c8d0 704` ·
  `6d5512b 736` · `8039de4 736` · `9f860b4 736` · `f6231de 755` · `9500c63 755` ·
  `1aa8518 755` · **`b3a177b 769`**.
  These independently confirm the ledger's corrected figures (`704`/`736`/`755`/`769`)
  and that `769` first appears at `b3a177b`.

## 6. Workspace verifier — PASS (exactly the three pre-existing failures)

`bash scripts/verify-workspace.sh` → `Verification failed with 3 failure(s)`
(exit 1), failures exactly:
`FAIL  local branch is not main`;
`FAIL  reference-pack source/map integrity check failed`;
`FAIL  prototype .env.local is absent or not ignored`;
and `PASS  high-confidence secret scan has no tracked-file matches`. No additional
or causal-to-this-phase failure.

## 7. Evidence discipline (§6 / §14 / §15.1 / §15.4) — PASS

- **Version fence.** `gate0.feasibility.macos_stage_b_contract` exposes
  `STAGE_B_SCHEMA_VERSION_V1/V2`, `WORKER_SCHEMA_VERSION_V1/V2`; the flip-able
  `STAGE_B_SCHEMA_VERSION` alias is **absent** (direct import check:
  `hasattr(...) = False`). Dispatch `validate_stage_b_receipt` (`:349-361`) is exact
  string equality and raises `INVALID_SCHEMA_VERSION` for anything else. Falsifier:
  `schema_version = "stage-b-app-sandbox"` → exit **20**, `BLOCKED:INVALID_SCHEMA_VERSION`.
  A v2 receipt embedding `stage-b-worker.v1` → exit **20**,
  `BLOCKED:INVALID_RECEIPT:INVALID_WORKER_SCHEMA_VERSION`.
- **Closed stage vocabulary / C12 eligibility.** `STAGE_VOCABULARY =
  {RESOLVER_SUPPORT, TRANSPORT, NOT_OBSERVED}`, `C12_SATISFYING_STAGES =
  {RESOLVER_SUPPORT}` (spec §9.1/§9.2 S9, §15.2). Falsifiers: `denied_stage =
  "RESOLVER_SUPPORT_STRONG"` → `INVALID_DENIED_STAGE`; asserted `TRANSPORT` against
  a resolver-support record → exit 20, `verdict=NEEDS_WORK`,
  `failure_code=STAGE_FIDELITY_VIOLATION`, `failing_predicate=C12`.
- **DERIVED fields forbidden.** `V2_FORBIDDEN_DERIVED_FIELDS` (14 names) is enforced
  at the receipt top level (`:292`) and in each probe row (`:210, :230`). Falsifiers:
  top-level `verdict` → `FORBIDDEN_DERIVED_FIELD:receipt:verdict`; hostname-row
  `outcome` → `FORBIDDEN_DERIVED_FIELD:hostname_resolver_shaped:outcome`; generic-row
  `boundary` → `FORBIDDEN_DERIVED_FIELD:remote_tcp:boundary`; `verdict="NOT_OBSERVED"`
  → rejected as a forbidden derived field.
- **`NOT_OBSERVED` is availability only.** The engine's top-level `verdict` is only
  `PASS`/`NEEDS_WORK` (`verdict.py:1366`); v1 returns non-promoting
  `status="HISTORICAL_V1_OUTCOME"`; no path emits `NOT_OBSERVED` as a Stage-B
  verdict. (The pre-existing Gate-0 `preflight` `status=NOT_OBSERVED` is a different
  run-status vocabulary, not a Stage-B disposition.)

## 8. Deviations I4 / I6 / I7, T8 residual, D4, residuals — PASS (all disclosed, all fail-closed)

- **I4 — transport-stage recordability.** `select_single_candidate`
  (`macos_stage_b_os_evidence.py:453`) returns `NOT_OBSERVED` /
  `ATTRIBUTION_MULTIPLE_CANDIDATES` whenever any transport-class record is present
  (or >1 resolver cluster), so `observed_stage` can never be `TRANSPORT` and
  `C12_STAGE_NOT_SATISFYING` is unreachable. Real, and strictly the fail-closed
  direction vs spec §8.4/S9's "TRANSPORT may be recorded as the factual stage"; the
  mislabel (transport record reported as `ATTRIBUTION_MULTIPLE_CANDIDATES` with
  count 0) is as disclosed. Non-blocking.
- **I6 — missing producers.** `environment_sanitation_state` and
  `run_config_digest` are consumed by `macos_stage_b_verdict.py:228,1078,1302` but
  are emitted by no v2 producer and are absent from
  `schemas/gate0/stage-b-app-sandbox-receipt.schema.json`. A producer-generated v2
  receipt therefore fails C5–C7/C13/C15 closed to `NEEDS_WORK`. Real, fail-closed;
  carried to the Task-9 gate.
- **I7 — terminal generic-probe success.** `macos_stage_b_worker.py:575-591`: when a
  generic probe reports `connected`/bytes>0 (`terminal_success`), the dedicated
  hostname attempt is skipped and `probes[hostname_resolver_shaped]` is never set,
  so the subreceipt lacks a required probe and the structural failure masks a
  genuine terminal security success. Real, fail-closed (missing required probe ⇒
  `MISSING_NETWORK_PROBE`).
- **T8 residual.** Disclosed in plan `:1624` ("the hostname/resolver-shaped
  predicate cannot fail independently of the companion predicates plus the
  entitlement evidence consumed by `network_authorization_closure` … recorded, not
  smoothed"), spec `:934,1005`, and the ledger's disclosed `C07` limitation
  (`:110-112`). Present and accurate.
- **Newly recorded residuals — all verified as disclosed and fail-closed:**
  - *worker namespace absence* — the v2 validator only checks
    `worker_receipt.schema_version` (`contract.py:296-298`); the engine's F-C
    cross-check reads a row only when one is declared
    (`verdict.py:319-331`). A declared-but-contradictory row is denied; an absent
    one is not cross-checked. Weaker, not fail-open.
  - *F-D CLI-surface-only* — `_wall_clock_presence_parity` exists only in
    `scripts/verify-stage-b-sandbox.py:256,463`; `compare_stage_b_v2_receipts`
    (`contract.py:426-436`) has no such parity. Direct callers of the contract
    function keep the older semantics.
  - *top-level receipt closure* — the v2 schema ends with `"additionalProperties":
    true` at the receipt root and the validator performs no top-level unknown-key
    rejection. Falsifier: a forged top-level `derived` block claiming
    `c12_pass_eligible=true`/`observed_stage=RESOLVER_SUPPORT`/`verdict=PASS` **with
    the real evidence absent** still returns exit 20 / `NEEDS_WORK` /
    `C13_NOT_OBSERVED`; with real evidence present it returns the same PASS the
    evidence alone would give. The block is accepted-and-ignored; it cannot produce
    a PASS.
  - *v1 CLI exit-0* — `scripts/verify-stage-b-sandbox.py:446-455` returns 0 for any
    valid v1 receipt; `verify_receipt` returns `status=HISTORICAL_V1_OUTCOME`,
    `promoting=false`. Pre-existing behaviour, non-promoting.
- **D4** — disclosed and accurate (item 4).
- **No undisclosed deviation found.**

## 9. Durability — PASS (with a mid-session docs advance)

- `git rev-parse HEAD origin/controller/gate0/portfolio-v1` →
  **`55775fbe912c861ee7780ab28bd09a8cfb218ac4` for both**.
- `git merge-base --is-ancestor b3a177b HEAD` → **YES**.
- `git diff --name-only b3a177b HEAD -- src tests scripts schemas` → **empty**: the
  source tree at HEAD is byte-identical to the frozen subject `b3a177b`.
- `git diff --stat b3a177b HEAD` → only `ledger.md` (+129/−2, at `e3f0d14`) and
  `docs/gates/gate0/COORDINATOR_STATE.md` (+4/−3, at `55775fb`) — docs only.
- **Note:** the branch advanced during this session from the task-stated docs HEAD
  `e3f0d14` to `55775fb` (reflog: `55775fb` at `00:55:51`, parent `e3f0d14`),
  a docs-only "advance coordinator state to the b3a177b frontier" commit. Because it
  changes no source and `b3a177b` remains an ancestor, the frozen subject and this
  certification are unaffected; the certified implementation SHA is `b3a177b`.
- No network fetch was performed (authorization forbids it); origin equality is
  against the local remote-tracking ref. Worktree tracked files are clean; only
  pre-existing untracked `.agents/` and the untracked `lanes/` memo directory exist.

---

## Explicit Phase-A terminal state and authorization boundary

I **confirm**: Phase A (Tasks 1–8 + closeout 10A) was performed; **Task 9 (live
signed synthetic hostname/resolver probe) was NOT executed** and **10B was NOT
executed**; no live probe, real socket/DNS, provider call, entitlement change, or
probe-entrypoint execution occurred; `C12 = NOT_OBSERVED`; the honest first failure
at the Phase-A frontier is `C13 = NOT_OBSERVED`; Stage B =
`STAGE_B_MACOS_APP_SANDBOX_FEASIBILITY_NEEDS_WORK_PROVIDER_PROBE_OBSERVABILITY`;
there is **no** Stage-B `CERTIFIED_CANDIDATE_SHA` and **no** promotion; maturity =
`M3_SYNTHETIC_READY`. The Phase-A terminal state is preserved and the authorization
boundary was respected.

## Accuracy of the record files (item 3 answer)

`COORDINATOR_STATE.md` is **now current on the substance**: it names the `b3a177b`
frontier, records Phase A complete, Task 9 NOT executed with separate owner
authorization required, Stage B `NEEDS_WORK`, no `CERTIFIED_CANDIDATE_SHA`, no
promotion, `M3_SYNTHETIC_READY`, plus D4 and the four carried residuals. The prior
lane's "stale at `6d5512b`" finding is **fixed**. The ledger is likewise accurate
and now discloses D4 plus the corrected test counts. **What still needs updating
before the phase can close** (documentation only, Low, non-blocking):
1. `COORDINATOR_STATE.md:18` — change "All **18** commits from the base" to **21**
   commits (22 revisions including the base) for the `b3a177b`/`769` claim; `18`
   belongs to `f6231de` (suite `755`).
2. `COORDINATOR_STATE.md:18` — the "docs frontier `e3f0d14`" self-reference is one
   commit stale; update to `55775fb` or drop it.
3. `ledger.md:183` — the Task-10A sentence "green at every one of the **18** commits
   from the approved base" is attached to the `6d5512b`/`736` frontier; reword to
   "15 commits to `6d5512b` / 21 to `b3a177b`" (its own correction note at `:185`
   already states the correct numbers).

## What I did NOT test

- **Task 9 / 10B** — not authorized, not executed, by design.
- **Live macOS App-Sandbox behaviour** — no signed bundle, no `/usr/bin/log`
  capture, no real child process, no real resolver/DNS, no Network Extension.
  I did not run `docs/gate0/macos-stage-b-c2-v2-receipt.md` (it does not exist).
- **Real provider/model paths** — no model download, no provider inference, no
  MPS/CUDA, no `external/` inspection.
- **Remote durability** — I did not `git fetch`/push (forbidden); origin equality is
  the local remote-tracking ref only, and I did not verify the remote server.
- **The prior three lane memos** — read for context, not relied on as evidence.
- **Exhaustive semantic review of every verdict predicate** — I exercised the
  precedence walk, the stage/attribution falsifiers, the D4 nodes, and the
  evidence-discipline rules; I did not enumerate all `FAILURE_CODES` or every
  attribution edge (the 769-case suite does, and it passed at every revision).
- **The workspace verifier's three failures were not re-diagnosed** — I confirmed
  they are the expected, causally unrelated set and that the secret scan passes.

## Reproduction surface

Guard + controls: `/tmp/certc_wave3/sitecustomize.py`, `/tmp/certc_wave3/controls.py`,
`/tmp/certc_wave3/guard_suite.log`; synthetic CLI fixtures and falsifier receipts:
`/tmp/certc_wave3/*.json`, `/tmp/certc_wave3/evidence/hostname.ndjson`,
`/tmp/certc_wave3/docs/gate0/target-safety/x.json`; revision sweep:
`/tmp/certc_wave3/revisions.sh`, `/tmp/certc_wave3/revisions.txt` (all outside the
repository; no repo file other than this memo was written).
