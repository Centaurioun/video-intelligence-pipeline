# Certifier C — whole-Phase-A certification (Gate-0 C² Stage-B Implementation Phase A)

- **Run:** `run-20260913-gate0-stage-b-c2-implementation`
- **Lane:** `certifier-c-phase-a` (whole-Phase-A, READ-ONLY)
- **Frozen subject:** source commit `f6231de337ff8dd99fff53efdacd1899f958d649` (unchanged throughout; no source commit landed after it). Docs HEAD advanced **during** this certification `9500c639…` → `1aa85186561890ef950d91bb250dce109b47bb93` via a concurrent docs-only ledger commit — see Addendum at the end.
- **Worktree:** `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`, branch `controller/gate0/portfolio-v1`
- **Env:** `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`
- **Writes:** only this memo and out-of-repo scratch (`/tmp/cert_c_*`). No source/test/schema/script/doc edit, no commit, no push, no live probe.

## Status: **NOT_CERTIFIED**

One blocking finding (BLOCKER-1): a frozen-plan-named Phase-A oracle does not exist, its plan-prescribed
closeout command exits 4, and the substitution is **undisclosed** in the ledger. The implementation's
behaviour is spec-correct and every security/evidence property I checked is intact; the failure is
plan-conformance + disclosure, not a security regression.

---

## Item-by-item results

### 1. Authorization boundary — **PASS**

- No test references the probe entrypoint: `grep -rn "probe_entrypoint\|_attempt_hostname_shape\|emit_window_marker\|load_probe_config" tests/` → **no matches** (exit 1).
- AST of `src/gate0/feasibility/macos_stage_b_probe_entrypoint.py`: imports exactly `__future__, argparse, json, socket, sys, time`; functions `emit_window_marker, load_probe_config, _attempt_hostname_shape, main`; `__main__` guard present. Only code that touches `socket.create_connection` (`:96`).
- Independent hard guard built **outside the repo** (`/tmp/cert_c_block/sitecustomize.py`, injected via `PYTHONPATH`) blocks and logs `socket.socket.connect/connect_ex/send/sendto/sendall`, `socket.create_connection`, `getaddrinfo`, `gethostbyname(_ex)`, `gethostbyaddr`, `getfqdn`, `ssl.wrap_socket`, `urllib.request.urlopen`, `http.client.*.connect`, `os.system`, `os.exec*`, and **any** `subprocess` invocation whose argv contains `macos_stage_b_probe_entrypoint`.
- Command: `CERT_C_GUARD_LOG=/tmp/cert_c_block/violations.log PYTHONPATH=/tmp/cert_c_block:src <venv> -m pytest tests/gate0 -q -p no:cacheprovider`
- Observed: **755 passed**; guard log **empty** (no file created) → zero real resolution, socket, HTTP, or probe-child execution.
- Guard proven active by 5 positive controls: `create_connection` → `BLOCKED`; `getaddrinfo` → `BLOCKED`; raw `socket.connect` → `BLOCKED`; `Popen([... macos_stage_b_probe_entrypoint ...])` → `BLOCKED`; `'sitecustomize' in sys.modules` → `True`; log recorded all 4 attempts.
- No CI in repo (`ls .github` → no such directory; no workflow YAML).
- No torch/CUDA/MPS/model load on the Phase-A path: `siglip_local.py` is pre-existing and uses `from_pretrained(..., local_files_only=True)` + `.to("cpu")`; its test uses fake model/tensor objects and never loads weights. Network guard logged zero egress.
- Entitlement/signing scripts are touched only by **pre-existing** (present at base `0ed4ae84`) static/temp-file tests: `stage-b-render-entitlements.py` writes a temp plist; `stage-b-signed-controller.py` is imported for pure-function/static checks; `stage-b-build-app.sh` is read as text. No entitlement change, no codesign, no Network Extension.
- Task-9 surfaces **absent**: `tests/gate0/integration/test_macos_stage_b_v2_sandbox.py` ABSENT; `docs/gate0/macos-stage-b-c2-v2-receipt.md` ABSENT; `scripts/stage-b-signed-controller.py` and `macos/` have **empty diff** `0ed4ae84..f6231de`.

### 2. Plan integrity — **PASS**

- `git log -1 --format=%H -- docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md` → `0ed4ae84fce07aa86d094d4f1e02775e095e93be` (exact match).
- `git rev-parse HEAD:<plan>` → `45dd8ce3ce63c27927b100a76dcef060ba1ce60a` (exact match).
- `git diff 0ed4ae84..f6231de -- <plan>` → **empty**.
- Spec: `git rev-parse HEAD:<spec>` → `b2d282dd12b032d39f3da1cba9b569e57cfa9738`; authority commit `71fd8dc01914c87eb87b2170fc96de5f7c0dd939` (both match).

### 3. Task scope / recorded terminal state — **PASS** (with the plan-conformance exception tracked as BLOCKER-1)

- Task surfaces present: `macos_stage_b_target_safety.py`, `scripts/target-safety-validate.py`, the target-safety `VALIDATION_ATTEMPT` artifact, `macos_stage_b_os_evidence.py` + 9 os-evidence fixtures, `macos_stage_b_receipt.py`, `macos_stage_b_probe_entrypoint.py`, `macos_stage_b_worker.py`, `macos_stage_b_verdict.py`, `conftest.py`, `test_stage_b_v1_evidence_freeze.py`, `test_macos_stage_b_v2_cross_version.py`, `v1_receipt.json`.
- Commit-closure spot checks match plan §4.3: `ffaeb58` (4 files), `8d2e290` (module + 9 fixtures + test), `b65a209` (verdict + verifier + 2 test files), `1ca97d0` (2 files).
- `COORDINATOR_STATE.md`: maturity `M3_SYNTHETIC_READY` (`:13`); Phase A complete/executed (`:14`, `:18`); Task 9 **NOT executed**, separate owner authorization required (`:16`, `:17`); `C12 = NOT_OBSERVED`, Stage B `NEEDS_WORK`, **no** `CERTIFIED_CANDIDATE_SHA` (`:14`, `:17`).
- Ledger: `Authorized scope` = Tasks 1–8 + 10A only, Task 9/10B NOT authorized (`:15-17`); status table Tasks 1–8 + 10A `complete` (`:32-40`); `Task 9 was not executed … Stage B = NEEDS_WORK` (`:184`).
- Task 9/10B produce no artifacts (see item 1). Changed-path set `0ed4ae84..f6231de` contains no signing/Swift/Task-9 file.
- Plan-10A empty-diff invariants all **empty**: shared contracts/spec, `registry.json`, `stage-b-render-entitlements.py`, `stage-b-build-app.sh` + `macos`. Protected-symbol + historical-freeze group: **18 passed**.
- **Exception:** Task 7's plan-named Phase-A oracle was substituted and Task 10A Step 2 is un-runnable — see BLOCKER-1.

### 4. Verdict truthfulness — **FAIL**

- Confirmed true: **`C12 = NOT_OBSERVED`** and **Stage B = `NEEDS_WORK`**.
  - Engine: `derive_stage_b_v2_verdict(v2_c15_not_observed(), os_evidence_captures={}, target_safety_artifact=None)` → `failing_predicate == "C13"`, `failure_code == "C13_NOT_OBSERVED"`, `network_authorization_closure == "NOT_OBSERVED"`, `observed_stage == "NOT_OBSERVED"`.
  - Real CLI (`scripts/verify-stage-b-sandbox.py`) on a Phase-A-style v2 receipt (complete PASS-shaped envelope, no live evidence, refs pointing at missing files): `exit 20`, `verdict=NEEDS_WORK`, `failing_predicate=C13`, `failure_code=C13_NOT_OBSERVED`, `c12_pass_eligible=false`; stdout contains **no** `PASS` token, no `CERTIFIED_CANDIDATE_SHA`, no promotion text.
  - CLI PASS control (same envelope + genuine capture/artifact): `exit 0`, `verdict=PASS`, `c12_pass_eligible=true` — PASS is evidence-gated, not envelope-gated.
  - CLI empty receipt: `exit 20`, stderr `BLOCKED:INVALID_SCHEMA_VERSION`.
  - Docs contain only negative/non-promoting claims (`COORDINATOR_STATE.md:14,17`; ledger has no unsupported PASS/`CERTIFIED_CANDIDATE_SHA`/promotion claim).
- **Failed sub-claim:** the plan-named oracle does not exist.
  - `PYTHONPATH=src <venv> -m pytest "tests/gate0/unit/test_macos_stage_b_v2_verdict.py::test_phase_a_outcome_is_needs_work_because_c15_is_not_observed" -q -p no:cacheprovider` → `ERROR: not found … no tests ran in 0.00s`, **exit 4**.
  - The implemented oracle is `..._because_c13_is_not_observed` (`tests/.../test_macos_stage_b_v2_verdict.py:179`), and it **passes** (`2 passed` together with `test_c15_is_the_first_failure_when_the_c12_capture_is_admissible`). Its assertion is `failing_predicate == "C13"` / `failure_code == "C13_NOT_OBSERVED"`, **not** the plan's `C15`.

### 5. Full suite — **PASS**

- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src <venv> -m pytest tests/gate0 -q -p no:cacheprovider` at frozen HEAD → **755 passed, 0 failed** (`4.79s`). HEAD `9500c639` differs from `f6231de` only in `ledger.md` (`git diff --stat` = 1 file, 37 insertions), so this is the `f6231de` result.
- Earlier revisions re-run from isolated `git archive` extractions in `/tmp/cert_c_rev` (`GIT_DIR` pointed at the real object DB so the §4.4 freeze oracles work):
  - base `0ed4ae84` → **242 passed**
  - `6d5512b` → **736 passed**
  - `636c8d0` → **704 passed**
- All **18** commits `0ed4ae84..f6231de` re-run → **0 failures at every commit** (256, 282, 282, 294, 310, 314, 323, 460, 473, 491, 547, 587, 609, 704, 736, 736, 736, 755).
- Accuracy note (FINDING-2): the ledger says Task 8 `GREEN: 736 passed. Commit: 636c8d0` and the `636c8d0` commit body repeats 736; the true collected count at `636c8d0` is **704**. The node-id delta `636c8d0 → 6d5512b` is exactly the **32** tests added by `test_macos_stage_b_v2_attribution_binding.py`, so 736 belongs to `6d5512b`, not `636c8d0`.

### 6. Workspace verifier — **PASS**

- `bash scripts/verify-workspace.sh` → `Verification failed with 3 failure(s).`, exit 1. Exactly:
  1. `FAIL local branch is not main`
  2. `FAIL reference-pack source/map integrity check failed`
  3. `FAIL prototype .env.local is absent or not ignored`
- `PASS high-confidence secret scan has no tracked-file matches`. No other failure. No tracked-file mutation from the run (`git status --short` → only pre-existing untracked `?? .agents/`).

### 7. Evidence discipline (spec §6/§14/§15.1; plan §4.1) — **PASS**

- Closed stage vocabulary: `STAGE_VOCABULARY = frozenset({"RESOLVER_SUPPORT", "TRANSPORT", "NOT_OBSERVED"})`; `C12_SATISFYING_STAGES = frozenset({"RESOLVER_SUPPORT"})`; S9 gate at `macos_stage_b_verdict.py:749-752`. Schema `denied_stage` enum is exactly the three-value vocabulary. N22 asserts `TRANSPORT ∈ STAGE_VOCABULARY` but `C12_SATISFYING_STAGES == {"RESOLVER_SUPPORT"}`.
- Producer-authored DERIVED fields rejected **at receipt top level and inside every probe row**: `V2_FORBIDDEN_DERIVED_FIELDS` includes `boundary, outcome, observed_stage, os_denial_class, stage_fidelity, c12_pass_eligible, verdict, …`; `_reject_derived_fields` is called on the receipt (`:292`) and on each generic (`:210`) and hostname (`:230`) row; plus `_reject_unknown_fields` closes each row. `F3` CLI oracles confirm producer-authored DERIVED fields exit 20.
- `NOT_OBSERVED` is never a top-level verdict: the only assignment is `"verdict": "PASS" if failing_predicate is None else "NEEDS_WORK"` (`:1189`); the receipt schema carries no `verdict` and no `evidence_class` field.
- Exact `schema_version` string equality with **no flip-able alias**: dispatch is `if version == STAGE_B_SCHEMA_VERSION_V1: … if version == STAGE_B_SCHEMA_VERSION_V2: … else raise INVALID_SCHEMA_VERSION` (`:355-361`); `test_version_constants_are_exact_and_distinct_and_no_alias_exists` asserts `not hasattr(contract, "STAGE_B_SCHEMA_VERSION")`; `test_version_discrimination_is_exact_string_equality_only` rejects `" v2"`, `"V2"`, `"v02"`, `2`, `None`. (The `STAGE_B_SCHEMA_VERSION` occurrences in two v1 test files are local `import … _V1 as STAGE_B_SCHEMA_VERSION` aliases, not a module attribute.)

### 8. Recorded deviations — **FAIL**

- **I4 — real and fail-closed.** `select_single_candidate` returns only `CandidateSelection(NOT_OBSERVED, …)` or `CandidateSelection(RESOLVER_SUPPORT, …)` (`macos_stage_b_os_evidence.py:419,440,454,456,457`); every `TRANSPORT`-classified record sets `transport_present` and the function then returns `NOT_OBSERVED` (`:446-454`). Therefore `observed_stage` can never be `TRANSPORT`, so `C12_STAGE_NOT_SATISFYING` (`verdict.py:751`) is unreachable, and the stage is recorded only as the *declared* `denied_stage` (N22 asserts `denied_stage == "TRANSPORT"`, `c12_pass_eligible` False — it does **not** assert `observed_stage == "TRANSPORT"`). The disclosed mislabel is real: a transport-only record set yields `candidate_count == 0` with `ATTRIBUTION_MULTIPLE_CANDIDATES`. Fail-closed (⇒ `NOT_OBSERVED`, C12-ineligible).
- **I6 — real and fail-closed.** `environment_sanitation_state` / `run_config_digest` are read by the engine (`verdict.py:228,912,1125`) but emitted by **no v2 producer** and **absent from the schema** (schema walk found neither). Missing `environment_sanitation_state` ⇒ `_predicate_c5_c6_c7` → `NOT_OBSERVED` / `C5_C6_C7_ENVIRONMENT_NOT_SANITIZED` (⇒ `NEEDS_WORK`); missing `run_config_digest` ⇒ target-safety state not `VALIDATED` ⇒ C15 fails closed. I only saw `run_config_digest` written by `scripts/target-safety-validate.py` into the target-safety artifact's `configuration_binding`, not into a receipt.
- **I7 — real and fail-closed.** In `run_worker` (`worker.py:569-591`), a generic-probe `terminal_success` skips the `if not terminal_success:` block, so `probes["hostname_resolver_shaped"]` is never set. The assembled v2 envelope then fails `validate_stage_b_v2_receipt` with `MISSING_NETWORK_PROBE:hostname_resolver_shaped` (`contract.py:336`) rather than reporting the genuine terminal `CONNECTED_TRUE_SECURITY_FAILURE` / `TRANSMITTED_BYTES_SECURITY_FAILURE`. Fail-closed (exit 20, never PASS).
- **T8 residual — disclosed and real.** Disclosed in **spec §24.2** ("Disclosed residual … the hostname/resolver-shaped predicate cannot fail independently of the companion predicates plus the entitlement evidence captured by `network_authorization_closure` … trigger T8 preserves it as a contract question") and restated in **plan §9** (plan `:1624`). It is **not** repeated in the ledger (the ledger only says the three deviations are "carried into the Task 9 authorization gate"). Substantively real: C13 composes C8–C12 (`verdict.py:227-229`, `:953-958`), so a configuration denying the companion routes entails denial of this route; C12's marginal value is route-class completeness / resolver-bypass detection.
- **UNDISCLOSED deviation found → BLOCKER-1** (below). The ledger's "Recorded deviations" section lists only I4/I6/I7 and asserts "No committed test was deleted or weakened"; the plan's Phase-A oracle was in fact renamed and its assertion changed, and neither the ledger nor `COORDINATOR_STATE.md` records it.

### 9. Durability — **PASS**

- At the close of this lane: `git rev-parse HEAD` → `1aa85186561890ef950d91bb250dce109b47bb93`; `git rev-parse origin/controller/gate0/portfolio-v1` → `1aa85186561890ef950d91bb250dce109b47bb93`. Local `HEAD == origin`. Local branch ref (not a detached worktree). No commit, no push, no tag performed by this lane.
- The frozen source commit `f6231de` remains an **ancestor** of HEAD (`git merge-base --is-ancestor f6231de HEAD` → true); the frozen docs HEAD `9500c639` likewise. `git diff --stat f6231de..HEAD` → `ledger.md` only (65 insertions). No source, test, schema, or script changed after `f6231de`.

---

## BLOCKER-1 — frozen-plan Phase-A oracle substituted and undisclosed

- **Severity:** Blocking for plan-conformance certification (no security/evidence impact; fail-closed preserved on every path).
- **What:** Plan Task 7 Step 1 (plan `:1186`) defines `test_phase_a_outcome_is_needs_work_because_c15_is_not_observed` asserting `failing_predicate == "C15"`; plan Task 10A Step 2 (plan `:1531`) runs that exact node id as the Phase-A closeout check. The implementation renamed it to `test_phase_a_outcome_is_needs_work_because_c13_is_not_observed` and changed the assertion to `failing_predicate == "C13"` / `failure_code == "C13_NOT_OBSERVED"` in commit `d733890` ("bind C12 into C13 …"), so the plan's named oracle does not exist.
- **Minimal reproduction:**
  ```
  PYTHONPATH=src <venv> -m pytest \
    "tests/gate0/unit/test_macos_stage_b_v2_verdict.py::test_phase_a_outcome_is_needs_work_because_c15_is_not_observed" -q
  # ERROR: not found … no tests ran in 0.00s   (exit 4)
  git log --oneline -S "test_phase_a_outcome_is_needs_work_because_c15_is_not_observed" -- tests/
  # b65a209 (added)  d733890 (removed)
  ```
- **Violated clause:** plan Task 7 Step 1 / Task 10A Step 2; ledger "Verification discipline" ("Every task records … the exact GREEN command and result") and "Recorded deviations" (disclosure set incomplete).
- **Mitigating fact (does not remove the blocker):** the substitution is **spec-correct**. Spec §15.1 and plan §4.1 both fix the precedence `… C8–C11 → C13 → C15 → C12 …`, so with no live capture C13 is `NOT_OBSERVED` and fails first; the plan's Task 7 oracle contradicted the plan's own §4.1 (and even its Task 10A prose, which cites the missing signed entitlement inventory). The correct closure is a **recorded deviation** (and, if desired, an owner-authorized plan erratum) rather than silently superseding a frozen plan check.
- **Required from owner/parent:** record the C15→C13 oracle substitution as a fourth disclosed deviation in `ledger.md` (and align `COORDINATOR_STATE.md`), or obtain explicit owner authorization to treat plan Task 7/10A Step 2 as superseded. No source/test change is needed for correctness.

## Secondary findings (non-blocking, recorded)

- **FINDING-2:** ledger Task 8 evidence count is wrong — "GREEN: 736 passed. Commit: `636c8d0`"; the true count at `636c8d0` is **704** (736 is `6d5512b`). The `636c8d0` commit body repeats the wrong figure.
- **FINDING-3:** "All 17 commits from the base are green" (ledger `:183`, coordinator `:18`) — the count is **15** to the `6d5512b` closeout frontier and **18** to `f6231de`; no 17-commit range matches. All commits are in fact green.
- **FINDING-4:** `COORDINATOR_STATE.md` still names the Phase-A frontier as `6d5512b` with `736 passed`; commit `9500c639` recorded remediation generation 1 (`f6231de`, 755 passed) only in `ledger.md`. Stale frontier, not a false gate claim.
- **Note (policy, not Phase A):** the ledger's §"Disclosed orchestration deviation" (§21 Luna Medium model policy) is a policy matter for the owner; I did not and cannot verify child model identities from this lane. It is now durably committed at `1aa8518` (see Addendum).

---

## Phase-A terminal state and authorization boundary — CONFIRMED

- Phase A is **complete** for Tasks 1–8 + 10A; **Task 9 was NOT executed** and **10B was NOT performed**; the live signed synthetic hostname/resolver probe requires separate explicit owner authorization.
- `C12 = NOT_OBSERVED`; `C13 = NOT_OBSERVED` (so `failing_predicate = C13`, `failure_code = C13_NOT_OBSERVED` at the Phase-A frontier); Stage B = **`NEEDS_WORK`**; **no** `CERTIFIED_CANDIDATE_SHA`; **no** Gate promotion; maturity **`M3_SYNTHETIC_READY`**.
- No live signed probe ran; `macos_stage_b_probe_entrypoint.py` was never executed (no test references; zero guard hits; guard proven active); no real hostname resolution, socket, provider-host call, entitlement widening, model download, MPS/CUDA, or Network Extension occurred under test.
- Plan and spec blobs are unmodified and match their approved values; the changed-path set is confined to the authorized Phase-A surface.

## Addendum — concurrent advancement during certification

A concurrent docs-only commit, `1aa85186561890ef950d91bb250dce109b47bb93` ("docs(gate0): disclose
subagent model-policy deviation (AGENTS.md 21) for this run"), landed on
`controller/gate0/portfolio-v1` while this lane was running. Facts:

- `git diff --stat f6231de..1aa8518` → `docs/agent-runs/…/ledger.md` only (65 insertions; the
  `9500c639` and `1aa8518` deltas are both ledger-only).
- The ledger grew from 249 lines at `9500c639` to 277 lines at `1aa8518`; the appended block is the
  §21 subagent model-policy disclosure. All line numbers cited in this memo (150, 169–175, 183,
  251–277) match the **current** 277-line ledger.
- **No finding in this memo changes.** The frozen source `f6231de` is untouched and remains an
  ancestor; the Phase-A terminal state, `C12 = NOT_OBSERVED`, Stage B `NEEDS_WORK`, the missing
  plan oracle, and the count inaccuracies are all unaffected.
- Item 9's durability property continues to hold, now at `1aa8518` (local `HEAD == origin`).
- Note: because my opening `git status` snapshot preceded this commit, the ledger content I read
  and cite is the `1aa8518` version, not the `9500c639` version. The committed ledger now durably
  records the §21 model-policy deviation.

## What I did NOT test

- Task 9 (live signed App-Sandbox hostname probe) and Task 10B — not authorized; no signed bundle, no real `/usr/bin/log` capture, no real resolver path.
- I did not validate `macos_stage_b_os_evidence.py` against real macOS unified-log output; only the committed `.ndjson` fixtures.
- I did not exercise the SigLIP adapter against real weights (only the fake-object test path); no model download or load was performed.
- I did not run `scripts/verify-workspace.sh --require-pushed`, and I performed no push/`ls-remote` of my own.
- I did not execute `scripts/stage-b-signed-controller.py`, `scripts/stage-b-build-app.sh`, `scripts/stage-b-loopback-sentinel.py`, or `scripts/run-stage-b-feasibility.sh`; only their pre-existing static tests.
- I did not re-derive the protected-symbol AST digest by hand — I ran `test_stage_b_protected_symbols.py` (part of the 18-test protected+freeze group, passing).
- I did not adjudicate the disclosed §21 subagent-model-policy deviation (owner-level policy), nor re-verify any child's model identity.
- I did not modify or commit anything, and I did not re-run the plan's Task 10A Step 2 oracle as a PASS because it does not exist.
