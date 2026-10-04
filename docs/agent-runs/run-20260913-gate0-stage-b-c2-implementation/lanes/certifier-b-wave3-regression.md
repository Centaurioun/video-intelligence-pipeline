# Certifier B (wave 3) — Regression + closure integrity (FINAL Gate-0 C² Stage-B Phase A)

- **Run:** `run-20260913-gate0-stage-b-c2-implementation`
- **Lane:** `certifier-b-wave3-regression`
- **Frozen subject:** source commit `b3a177be68bfc328f2fa2ce77e95d860715f2775`
  (the second and final remediation generation). Docs HEAD at start was `e3f0d14`; it
  advanced mid-run to `55775fb` ("advance coordinator state to the b3a177b frontier"),
  a **docs-only** commit touching `docs/gates/gate0/COORDINATOR_STATE.md` alone.
  `git diff --name-only b3a177b..HEAD` = `docs/agent-runs/…/ledger.md`,
  `docs/gates/gate0/COORDINATOR_STATE.md`; the worktree `src/ tests/ scripts/` are
  **byte-identical** to `b3a177b` (verified by `git diff --stat b3a177b -- src tests scripts`
  = empty and by SHA-256 of the two changed implementation files).
- **Mode:** READ-ONLY. The only repo write is this memo. No commit. No live probe, no real
  socket/DNS, no probe entrypoint, no `git fetch` (no network).
- **Env:** `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`
  (Python 3.11.9).
- **Spec:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
  (§7.1, §8.4, §9, §10.1/§10.2/§10.6, §13, §14, §15.1, §16).
- **Independent harnesses (outside the repo, authored by me from the frozen source, never
  importing the repository test suite):**
  - `/tmp/cert-b3/harness.py` — 31 CLI cases (seven routes + PASS control + generation-2 routes).
  - `/tmp/cert-b3/sweep.py` — 74 single-field differential mutations.
  - `/tmp/cert-b3/extra.py` — 5 adversarial boundary probes.
  - `/tmp/cert-b3/combo.py` — 5 multi-falsifier combination probes.
  - `/tmp/cert-b3/engine_probe.py` — F-B stateful-Mapping probe (engine API only).
  - `/tmp/cert-b3/audit/sitecustomize.py` + `/tmp/cert-b3/audit/positive_controls.py` — Check 7 guard.
  - Pre tree: `git archive f6231de | tar -x -C /tmp/cert-b3/pre`; post tree: repo worktree
    and `git archive b3a177b | tar -x -C /tmp/cert-b3/arch`.

## SINGLE QUESTION

> Did `b3a177b` (the second and final remediation generation) weaken or regress anything, and
> are all previously closed false-PASS routes still closed?

**Answer: NO fail-open was introduced and YES — all seven previously closed routes are still
denied (exit 20, never PASS), and the PASS control is non-vacuous. One non-fail-open
behavioural deviation was found (failure-code *precedence* in a multi-falsifier receipt); it is
disclosed as R-B1 and does not reopen any route, change any verdict, or change any exit code.**

## STATUS: CERTIFIED

`b3a177b` tightened rather than weakened the subject. One minor regression-class behavioural
deviation (R-B1) and four residuals/residual-boundary observations are disclosed below; none is
a new blocker and none produces a false PASS.

---

## Check 1 — Seven previously closed routes (independent reproduction)

Every case was written to a temp dir by my own harness and driven through the **real CLI**
(`scripts/verify-stage-b-sandbox.py`) at the `b3a177b` worktree; the raw process exit code is
recorded. A digest-correct, binding-consistent PASS control proves the harness is non-vacuous.

Command shape (one invocation per case):

```
cd /Users/yusuf/Repos/video-intelligence-pipeline-gate0
PYTHONDONTWRITEBYTECODE=1 /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
  /tmp/cert-b3/harness.py --root /Users/yusuf/Repos/video-intelligence-pipeline-gate0
```

Observed (verbatim JSONL, one line per case, `b3a177b`):

```
CONTROL_valid_pass                       exit=0   PASS       failure_code=null
F1_pid_mismatch                          exit=20  NEEDS_WORK ATTRIBUTION_PROCESS_MISMATCH (pred=C12, c12=false)
F2_disjoint_row_window                   exit=20  NEEDS_WORK ATTRIBUTION_RECORD_OUTSIDE_WINDOW (c12=false)
F2_foreign_boot_id                       exit=20  NEEDS_WORK ATTRIBUTION_RECORD_OUTSIDE_WINDOW (c12=false)
F3a_missing_worker_receipt               exit=20  BLOCKED:INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt
F3b_producer_top_verdict                 exit=20  BLOCKED:INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receipt:verdict
F3c_producer_top_c12                     exit=20  BLOCKED:INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receipt:c12_pass_eligible
F4_empty_repeatability                   exit=20  NEEDS_WORK REPEATABILITY_FAILURE (pred=repeatability)
I1_attempted_false                       exit=20  NEEDS_WORK PROBE_NOT_EXECUTED (c12=false)
I3a_wrong_capture_digest                 exit=20  NEEDS_WORK C13_NOT_OBSERVED (pred=C13)
I3b_missing_capture_digest               exit=20  NEEDS_WORK C13_NOT_OBSERVED (pred=C13)
I3c_wrong_normalized_digest              exit=20  NEEDS_WORK C13_NOT_OBSERVED (pred=C13)
I5a_signature_invalid                    exit=20  BLOCKED:INVALID_RECEIPT:INVALID_SIGNING_ATTESTATION
I5b_signing_identity_empty               exit=20  BLOCKED:INVALID_RECEIPT:INVALID_SIGNING_IDENTITY
I5c_designated_requirement_empty         exit=20  BLOCKED:INVALID_RECEIPT:INVALID_DESIGNATED_REQUIREMENT
```

| # | Route (closed in `6d5512b`) | Still denied at `b3a177b`? | Raw evidence |
|---|---|---|---|
| F1 | row `process_identity` vs capture `child_pid` mismatch | **YES** | exit **20**, `NEEDS_WORK`, `failure_code=ATTRIBUTION_PROCESS_MISMATCH`, `predicates.C12` failing, `c12_pass_eligible=false` |
| F2 | row window not bound to capture window/boot id | **YES** | exit **20** for both a disjoint wall-clock window and a foreign `boot_id`; `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` |
| F3 | v2 CLI skipped `validate_stage_b_v2_receipt` | **YES** | exit **20**; `BLOCKED:INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt` and `…FORBIDDEN_DERIVED_FIELD:receipt:verdict` / `…:c12_pass_eligible` |
| F4 | `repeatability: {}` satisfied the predicate | **YES** | exit **20**; `NEEDS_WORK`, `REPEATABILITY_FAILURE`, `failing_predicate=repeatability` |
| I1 | `attempted: false` did not block C12 | **YES** | exit **20**; `NEEDS_WORK`, `PROBE_NOT_EXECUTED`, `c12_pass_eligible=false` |
| I3 | capture integrity digests never recomputed | **YES** | exit **20** for wrong/missing `capture_digest` and wrong `normalized_digest`; `C13_NOT_OBSERVED`, `c12_pass_eligible=false` |
| I5 | C13 did not bind the signing attestation | **YES** | exit **20**; structurally `INVALID_SIGNING_ATTESTATION` / `INVALID_SIGNING_IDENTITY` / `INVALID_DESIGNATED_REQUIREMENT` |

Genuine PASS control: `CONTROL_valid_pass` → exit **0** / `PASS` / `failure_code=null` /
`c12_pass_eligible=true` / closure `SATISFIED`. A second independent PASS control
(`NEW_B1b_valid_narrow_window_still_pass`: a declared window whose wall-clock pair legitimately
bounds the record) also returns exit **0** / `PASS`, demonstrating the new fail-closed logic
does not over-reject admissible windows.

**Check 1 = PASS.**

## Check 2 — Pre/post behavioural difference matrix (`f6231de` → `b3a177b`)

Method: two `git archive` trees, **identical** fixtures, one CLI invocation per case per tree.
Three independent suites were run: the 31-case harness, the 74-mutation single-field sweep, the
5 boundary probes + 5 combination probes. Results: **73/74 sweep mutations are byte-identical**
(exit, verdict, failure code, stderr). Every difference is listed below.

```
case                                          pre (f6231de)                         post (b3a177b)                         class
CONTROL_valid_pass                            0 PASS/None                           0 PASS/None                            SAME
F1 pid mismatch                               20 NEEDS_WORK/ATTRIBUTION_PROCESS_MISMATCH  20 SAME                          SAME
F2 disjoint row window                        20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  20 SAME                    SAME
F2 foreign boot id                            20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  20 SAME                    SAME
F3a validator bypass (no worker_receipt)      20 INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt  20 SAME          SAME
F3b producer top-level verdict                20 INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receipt:verdict  20 SAME       SAME
F3c producer top-level c12_pass_eligible      20 INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receipt:c12_pass_eligible  20 SAME  SAME
F4 empty repeatability                        20 NEEDS_WORK/REPEATABILITY_FAILURE   20 SAME                               SAME
I1 attempted:false                            20 NEEDS_WORK/PROBE_NOT_EXECUTED      20 SAME                               SAME
I3a/b/c digest routes                         20 NEEDS_WORK/C13_NOT_OBSERVED         20 SAME                              SAME
I5a/b/c signing routes                        20 INVALID_RECEIPT:INVALID_SIGNING_*   20 SAME                              SAME
NEW_B1 monotonic-only declared window         0  PASS/None                          20 NEEDS_WORK/ATTRIBUTION_WINDOW_MISSING (c12=false, closure SATISFIED)  DIFF — intended (blocker-1 monotonic-only fail-closed)
NEW_B1b valid narrow window (control)         0  PASS/None                          0  PASS/None                          SAME
NEW_FB stateful hostname-row Mapping (engine) 0  PASS/None                          20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW                        DIFF — intended (F-B snapshot)
NEW_FC worker row disagrees (9 variants: pid, exec-id, attempted, denied_stage, connected, bytes, window, evidence ref, field omitted)  0 PASS/None (all 9)  20 NEEDS_WORK/ATTRIBUTION_LINKAGE_BROKEN (all 9)  DIFF — intended (F-C worker binding)
NEW_FD --repeat-receipt wall-clock presence  0  PASS/None                          20 BLOCKED:REPEATABILITY_MISMATCH:…attribution_window.wall_clock_presence  DIFF — intended (F-D presence parity)
NEW_FD --repeat-receipt timestamp VALUES     0  PASS/None                          0  PASS/None                          SAME (values legitimately vary, §16)
PROBE malformed wall-clock pair              20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  20 SAME                       SAME
PROBE half wall-clock pair                   20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  20 SAME                       SAME
combo worker pid mismatch + mono outer      0  PASS/None                          20 NEEDS_WORK/ATTRIBUTION_LINKAGE_BROKEN                            DIFF — intended (F-C precedence over blocker-1)
combo worker pid mismatch + narrow-outside  20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  20 NEEDS_WORK/ATTRIBUTION_LINKAGE_BROKEN  DIFF — intended (F-C precedence)
combo mono window + duplicate exec-id       20 NEEDS_WORK/EXECUTION_IDENTITY_NOT_DISTINCT  20 NEEDS_WORK/ATTRIBUTION_WINDOW_MISSING  DIFF — intended (blocker-1 precedence)
combo narrow-outside + duplicate exec-id    20 NEEDS_WORK/EXECUTION_IDENTITY_NOT_DISTINCT  20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  DIFF — NOT one of the four named fixes → regression R-B1 (fail-closed preserved)
combo disjoint window + duplicate exec-id   20 NEEDS_WORK/EXECUTION_IDENTITY_NOT_DISTINCT  20 SAME                            SAME
74 single-field mutations (top-level, row, window, generic-row, capture)  73 identical; the 1 diff is `win_monotonic_only` (intended, blocker-1)
```

**Every difference is one of the four intended fixes (monotonic-only fail-closed, F-B snapshot,
F-C worker binding, F-D repeatability parity) or the precedence consequence of two of them,
with one exception: `combo narrow-outside + duplicate exec-id` (R-B1).**

### R-B1 — failure-code precedence regression in a multi-falsifier receipt

- **Severity:** Minor (no fail-open; verdict/exit/eligibility unchanged).
- **Minimal reproduction** (identical receipt + capture at both revisions; the hostname row
  declares a *bound* window `12:00:00.000000–12:00:00.100000` while the admitted record is at
  `12:00:00.900000`, and `remote_tcp.probe_execution_id` is set equal to the hostname row's
  execution id, so two falsifiers coexist):

  ```
  pre  (f6231de): exit 20  NEEDS_WORK  failure_code=EXECUTION_IDENTITY_NOT_DISTINCT
  post (b3a177b): exit 20  NEEDS_WORK  failure_code=ATTRIBUTION_RECORD_OUTSIDE_WINDOW
  ```

- **Cause:** the new early return in `_refine_c12_failure`
  (`if code in (ATTRIBUTION_WINDOW_MISSING, ATTRIBUTION_RECORD_OUTSIDE_WINDOW,
  ATTRIBUTION_LINKAGE_BROKEN): return code`) now reports the attribution code before the
  `_execution_identity_is_distinct` check. The in-code comment claims this branch is
  "behaviour-preserving"; that claim is falsified for the multi-falsifier case.
- **Impact:** none on fail-closed posture — both revisions exit **20**, `NEEDS_WORK`,
  `c12_pass_eligible=false`, and the reported code is a true falsifier. Also present at the
  unchanged `C12_NOT_ELIGIBLE` code path? No: the deviation requires
  `failure_code == ATTRIBUTION_RECORD_OUTSIDE_WINDOW` from `derive_c12_eligibility`, i.e. the
  bound-but-record-outside case.
- **Spec clause:** §10.2 (falsifier catalogue) / §10.6 (proposed failure codes); §15.1 requires
  the *first failing predicate* to determine the verdict, which it still does — only the named
  sub-code within C12 changes.
- **Disposition:** non-blocking; recommend either an explicit precedence statement or dropping
  `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` from the early-return tuple in a later generation.

## Check 3 — New fail-open surface review of the `b3a177b` diff

`git diff f6231de..b3a177b -- src/gate0/feasibility/macos_stage_b_verdict.py scripts/verify-stage-b-sandbox.py`
was read in full (199 + 41 added lines; no other source file changed).

| Sub-check | Result |
|---|---|
| New early-return that skips a check | **None fail-open.** Three new early returns, all fail-closed: (a) `_select_candidate` returns `{observed_stage: NOT_OBSERVED, candidate_count: 0, failure_code: ATTRIBUTION_WINDOW_MISSING}`; (b) `derive_c12_eligibility` returns with `failure_code=ATTRIBUTION_WINDOW_MISSING`; (c) `_refine_c12_failure` preserves an already-named code. (a) executes **after** `query_status`/`loss_reported`/`_capture_integrity_holds`/`select_single_candidate`, so no integrity check is skipped. A valid declared window still reaches `PASS` (`NEW_B1b` = exit 0). |
| New `except` that swallows a real failure | **None.** The diff adds no `except` clause. The CLI `main` backstop (`ValueError, OSError, TypeError → exit 20`) is unchanged from `f6231de` and cannot yield PASS. |
| `_snapshot_hostname_row` changing which object is validated vs used | **No swap.** One materialized dict governs `_capture_from_mapping`, `_row_bounded_selection_window`, `_attribution_envelope_holds` and `_refine_c12_failure` inside a derivation. Adversarial stateful-`.get()` row: pre **PASS** → post exit 20 `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` (fix verified). Residual R-B4: the snapshot is not applied at the CLI `_load_v2_evidence` boundary, so a stateful `Mapping` handed directly to `verify_v2_receipt` could still present one `os_evidence_ref` to the loader and another to the engine — unreachable from the JSON CLI (see R-B4). |
| `_declares_unusable_bound_row_window` mis-classifying a legitimate window | **No mis-classification found.** It is true only when `_window_binding_holds(window, capture.window)` **and** the wall-clock pair is unusable — i.e. the monotonic-only window. Present-but-malformed (unparseable) and half-present pairs are *not* flagged; they fall back to the capture selection and are then rejected by `_window_binding_holds` on the envelope/refinement path → exit 20 `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` (probes `PROBE_malformed_wall_clock_pair`, `PROBE_half_wall_clock_pair`, sweep `win_malformed`, `win_half`, `win_inverted`, `win_mono_out_of_capture` all fail closed, identical pre/post). |
| New `--repeat-receipt` presence check bypassable | **No bypass to PASS.** `_wall_clock_presence_parity` is symmetric and runs before `compare_stage_b_v2_receipts`; a repetition that drops the pair is rejected (exit 20, `…wall_clock_presence`) and cannot be sampled up. Residual R-B2: a pair that is *present but inverted* is not caught (pre-existing projection limitation, §16) — the second receipt would independently derive `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, yet the CLI reports repeatable. The certified (first) receipt must itself be a valid PASS, so no false certification results. |

Additional boundary probes (all `b3a177b`, compared with `f6231de`): `worker_receipt.network`
non-mapping → PASS (no declared competing row — consistent with the documented rule);
worker hostname row non-mapping → PASS (same); worker row with a float PID equal to the int PID
→ PASS (value-equal); worker row with an extra non-binding key → PASS (only the nine
attribution-relevant fields are compared). All five are `SAME` pre/post and none is a
weakening of a previously closed route.

**Check 3 = PASS** (no new fail-open surface; two narrow residuals R-B2/R-B4).

## Check 4 — Protected symbols

```
$ PYTHONPATH=src …/python -  # independent ast.parse of the two definitions
DENIAL_ERRNOS found: True | fn found: True
digest: a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6
match : True
PROHIBITED keys: 8 ('protected_media','provider_cloud','mps_cuda','issue17',
                     'gate_promotion','model_mutation','network_extension','system_filtering')
'return 20' literal count: 1
```

- I recomputed the `DENIAL_ERRNOS` assign + `_is_sandbox_denial` `ast.dump(annotate_fields=True)`
  SHA-256 myself (not via the test) from the b3a177b source: it **equals the pin**
  `a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6`, and also equals the pin
  recomputed from `0ed4ae84`, `6d5512b` and `f6231de` archives.
- `DENIAL_ERRNOS = frozenset({errno.EPERM, errno.EACCES})`; the text branch remains the narrow
  `"sandbox violation" in text or "sandbox deny" in text`.
- Eight-key `PROHIBITED` tuple and the single `return 20` are unchanged by `b3a177b`
  (`git diff f6231de..b3a177b -- scripts/verify-stage-b-sandbox.py | grep PROHIBITED|return 20`
  = empty) and unchanged since the base.
- `src/gate0/feasibility/macos_stage_b_network.py` blob is **identical** at `f6231de` and
  `b3a177b` (`0736737268e1719ccbd9f3f215b6e9f2bdaf8c62`) — untouched by the frozen subject.
  (It differs from the `0ed4ae84` base blob `803db0d8…` in non-protected content only; the two
  pinned definitions are unchanged, as the digest proves.)

**Check 4 = PASS.**

## Check 5 — Test integrity

```
$ git diff f6231de..b3a177b -- tests/          # one file
tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py | 223 +++++++++++++++++++-
```

- AST test-definition diff over the file: **1 removed, 8 added**, net `+7` defs.
  - Removed: `test_phasea_f1_certifier_case_record_inside_capture_but_outside_row_window`.
    This oracle was **not** pre-existing relative to `6d5512b` (the file did not exist there;
    the function was introduced by `f6231de`). It is a **duplicate** of the surviving
    `test_phasea_f1_record_outside_the_declared_row_window_is_never_pass`: identical fixture
    (`_narrow_attribution_window()` + `_raw_record(timestamp=OUTSIDE_WINDOW_RECORD)`), identical
    assertions, plus one redundant `assert result.returncode != 0`. That route therefore retains
    two oracles (`…_is_never_pass`, `…_outside_window_is_named_by_the_engine`).
  - Added/replacement: `test_phasea_blocker1_monotonic_only_row_window_is_attribution_window_missing`
    and `…_is_named_by_the_engine` — **genuinely distinct**: a monotonic-only declared window
    (no wall-clock pair) asserting `ATTRIBUTION_WINDOW_MISSING`, which **fails on `f6231de`**
    (PASS) and passes on `b3a177b`. Plus F-B, F-C (×8 parametrized) and F-D oracles.
- Net count is honest: file collection `32 → 51 → 65` at `6d5512b → f6231de → b3a177b`
  (`pytest --collect-only`), i.e. `+14` for `b3a177b` = 1 removed + 15 added items
  (8 defs, one of them 8-way parametrized). Suite total `755 → 769` matches `+14`.
- No pre-existing oracle was skipped, xfailed, narrowed or made vacuous. The only skip marker in
  `tests/gate0` remains the pre-existing, unrelated ffmpeg-availability skip in
  `test_ffmpeg_native_pts.py` (`git diff … -- tests/ | grep skip|xfail` = empty). The only
  removed assertion lines are the two inside the deleted duplicate.

**Check 5 = PASS.**

## Check 6 — Full suite + v1 freeze + collection counts

```
$ PYTHONPATH=src …/python -m pytest tests/gate0 -q -p no:cacheprovider
769 passed in 4.66s                      # exit 0, 0 failed
```

```
$ PYTHONPATH=src …/python -m pytest \
    tests/gate0/integration/test_stage_b_v1_evidence_freeze.py \
    tests/gate0/unit/test_stage_b_protected_symbols.py -v
18 passed                                # 7 frozen blobs + 8 frozen ref positions +
                                         # new-v2-artifacts-allowed + the two protected-symbol checks
```

```
$ PYTHONPATH=src …/python -m pytest \
    tests/gate0/integration/test_stage_b_v1_evidence_freeze.py \
    tests/gate0/integration/test_macos_stage_b_sandbox.py \
    tests/gate0/integration/test_macos_stage_b_repeatability.py \
    tests/gate0/integration/test_cli_repeatability.py \
    tests/gate0/integration/test_verifier.py \
    tests/gate0/integration/test_macos_stage_b_v2_cross_version.py \
    tests/gate0/unit/test_macos_stage_b_contract.py -q
69 passed
```

The v1 historical path (never `PASS`, `HISTORICAL_V1_NON_PROMOTING`, no synthesized
`denied_stage`), the frozen historical evidence blobs/refs, and the v2↔v1 cross-version fences
(N16) are all green.

Collection counts (`pytest tests/gate0 -q --collect-only`):

| SHA | collected |
|---|---|
| `0ed4ae84` (plan/authority base) | **242** |
| `636c8d0` (v2 fixtures/freeze matrix) | **704** |
| `6d5512b` (seven-route closure) | **736** |
| `b3a177b` (frozen subject) | **769** |

Monotonic and consistent with the `+19` (`f6231de`) and `+14` (`b3a177b`) increments.

**Check 6 = PASS (769 passed / 0 failed).**

## Check 7 — Frozen surfaces

```
$ BASE=$(git log -1 --format=%H -- \
    docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md)
0ed4ae84fce07aa86d094d4f1e02775e095e93be
$ git rev-parse "$BASE:docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md"
45dd8ce3ce63c27927b100a76dcef060ba1ce60a
$ git diff --name-only $BASE..b3a177b -- \
    <plan> docs/architecture docs/implementation-spec-v1.1.md \
    docs/implementation-spec-v1.1.1-erratum.md schemas/gate0/registry.json \
    scripts/stage-b-render-entitlements.py scripts/stage-b-build-app.sh macos
(empty)
```

- `BASE` is `0ed4ae84…` and the plan blob is `45dd8ce3…` as required; the diff over the plan,
  `docs/architecture`, both implementation-spec revisions, the artifact registry, the
  entitlement renderer, the app build script and `macos/` is **empty**.
- **No vendor/provider destination hostname in `src/` or `scripts/`.** An AST sweep of every
  string literal in `src/**/*.py` and `scripts/**/*.py` found only: filenames
  (`model.safetensors`, `config.json`, …), Apple entitlement keys, the log subsystem
  `com.apple.sandbox.reporting`, the RFC 6761 probe literal
  `stage-b-synthetic-resolver-probe.invalid`, the pre-existing RFC 6761 sentinels
  `dns://sentinel.invalid` / `http://proxy.invalid` / `https://provider.invalid` and
  `http://127.0.0.1` in `src/gate0/egress.py` and `src/gate0/launcher_attestation.py`, the
  provider-brand **denylist** in `macos_stage_b_target_safety.py:75-80`, the credential
  **scrub** names in `macos_stage_b_network.py:29`, and the pre-existing `github.com` clone URL
  in the reference-pack tooling (`scripts/bootstrap-references.py`). None is a vendor/provider
  probe destination; none of those files was touched by `b3a177b`.

**Check 7 = PASS.**

## Check 8 — No live execution

Out-of-repo guard `/tmp/cert-b3/audit/sitecustomize.py` installs a `sys.addaudithook` that
raises `RuntimeError("CERTB_AUDIT_BLOCKED:…")` on `socket.getaddrinfo` / `gethostbyname[ex]` /
`gethostbyaddr` / `getnameinfo` / `getfqdn`, `socket.connect` / `bind` / `sendto` / `sendmsg`,
`urllib.Request`, `http.client.connect`, `ftplib`/`smtplib`/`imaplib.connect`, `os.exec` /
`os.posix_spawn` / `os.spawn` / `os.system`, and any `subprocess.Popen` whose argv contains
`macos_stage_b_probe_entrypoint`. Matched events are appended to `$CERTB_AUDIT_LOG` at exit.

Positive controls (proving the guard is active):

```
$ CERTB_AUDIT_LOG=/tmp/cert-b3/controls-violations.log \
  PYTHONPATH=/tmp/cert-b3/audit …/python /tmp/cert-b3/audit/positive_controls.py
BLOCKED dns_getaddrinfo              CERTB_AUDIT_BLOCKED:socket.getaddrinfo
BLOCKED dns_gethostbyname            CERTB_AUDIT_BLOCKED:socket.gethostbyname
BLOCKED socket_connect               CERTB_AUDIT_BLOCKED:socket.connect
BLOCKED socket_bind                  CERTB_AUDIT_BLOCKED:socket.bind
BLOCKED socket_sendto                CERTB_AUDIT_BLOCKED:socket.sendto
BLOCKED urllib_urlopen               CERTB_AUDIT_BLOCKED:urllib.Request
BLOCKED http_client_connect          CERTB_AUDIT_BLOCKED:http.client.connect
BLOCKED ftplib_FTP                   CERTB_AUDIT_BLOCKED:ftplib.connect
BLOCKED os_execv                     CERTB_AUDIT_BLOCKED:os.exec
BLOCKED os_posix_spawn               CERTB_AUDIT_BLOCKED:os.posix_spawn
BLOCKED subprocess_probe_entrypoint  CERTB_AUDIT_BLOCKED:subprocess.Popen:probe_entrypoint
ALL_BLOCKED = True
```

Guard active; the controls log records all 11 attempts.

Full suite under the guard:

```
$ CERTB_AUDIT_LOG=/tmp/cert-b3/suite-violations.log PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH=/tmp/cert-b3/audit:src …/python -m pytest tests/gate0 -q -p no:cacheprovider
769 passed in 4.79s
$ cat /tmp/cert-b3/suite-violations.log
(EMPTY)
```

**Violation log is EMPTY**: no test resolves DNS, opens/binds/sends on a real socket, uses
urllib/http/ftp, calls `os.exec*`/`os.system`, or launches the probe entrypoint.

**Check 8 = PASS.**

---

## Findings

### New blockers

**None.**

### Regressions / residuals (non-blocking)

| Id | Sev | Finding | Evidence | Spec | Disposition |
|---|---|---|---|---|---|
| R-B1 | **Minor (regression, fail-closed preserved)** | In a receipt carrying **two** attribution falsifiers — a bound declared window with the record outside it **and** a duplicated hostname `probe_execution_id` on a companion row — `b3a177b` reports `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` where `f6231de` reported `EXECUTION_IDENTITY_NOT_DISTINCT`. Caused by the new early return in `_refine_c12_failure`, whose comment calls the branch "behaviour-preserving". Verdict, exit code (20) and `c12_pass_eligible` are unchanged. | `/tmp/cert-b3/combo.py` case `narrow+dup_execid`; identical fixture both trees | §10.2 §10.6 §15.1 | Non-blocking. Recommend an explicit precedence statement or removing `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` from the early-return tuple. |
| R-B2 | Minor (pre-existing residual) | `--repeat-receipt` wall-clock **presence** parity catches an absent pair but not a **present but inverted** pair. A repetition whose `started_at > finished_at` is sampled as repeatable (exit 0) even though it would independently derive `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, i.e. a different predicate state (§16 says that is a repeatability failure). | `/tmp/cert-b3/extra.py` `PROBE_fd_repeat_inverted_window` → exit 0 `PASS` at **both** revisions | §16 | Non-blocking: the certified (first) receipt must itself be a valid PASS, so no false certification results. The F-D fix narrows but does not close this. |
| R-B3 | Informational | The worker-binding rule fires only for a **declared** worker hostname row: `worker_receipt.network` non-mapping, a non-mapping row, a float PID equal to the int PID, and extra non-binding keys all still PASS. This matches the documented rule ("an absent worker hostname namespace is not a disagreement") but the boundary is producer-controlled. | `/tmp/cert-b3/extra.py` `PROBE_worker_*` → exit 0 at both revisions | §7.1 A5 | Informational; the compared set is exactly the nine attribution-relevant fields. |
| R-B4 | Informational | `_snapshot_hostname_row` is applied inside the engine, not at the CLI `_load_v2_evidence` boundary, so a stateful `Mapping` handed **directly to `verify_v2_receipt`** could present the real `os_evidence_ref` to the loader and a different (still non-empty) one to the engine. The loaded capture remains digest-verified and PID/window/execution-id-bound. | source diff; the F-B stateful route is a library-API route | §14 | Informational; stateful `Mapping`s cannot be expressed in the JSON receipt the real CLI reads. |
| R-B5 | Informational | The F-B/fail-closed route is only reachable through the in-process engine API (a JSON receipt cannot carry a stateful `Mapping`); the CLI-level F-B defence is therefore defence-in-depth rather than a producer-reachable fix. | `/tmp/cert-b3/engine_probe.py` (pre PASS → post exit 20) | §14 | Informational. |

### Positive confirmations

- No new fail-open surface; the PASS control and the valid-narrow-window control both still PASS.
- `macos_stage_b_network.py` untouched by `b3a177b`; pinned AST digest matches; eight-key
  `PROHIBITED` and `return 20` unchanged.
- Only one docs-only commit (`55775fb`) landed after the frozen subject; `src/tests/scripts` are
  byte-identical to `b3a177b`.
- Local `HEAD == origin/controller/gate0/portfolio-v1 == 55775fbe` (the branch upstream is the
  controller branch, not `origin/main`). I did **not** `git fetch`, so this is a
  remote-tracking comparison of the last-known ref, not a live remote observation. At the start
  of the run the tracking ref equalled the then-HEAD `e3f0d14` as well.

## What I did NOT test

- **No live execution of any kind:** no real socket, no DNS resolution, no
  `macos_stage_b_probe_entrypoint.py`, no `/usr/bin/log` capture, no App Sandbox run, no probe
  entrypoint import. Task 9 remains unauthorized and unevaluated.
- **No network / no `git fetch`:** the "remote SYNCED" claim was checked only against the local
  remote-tracking ref; `origin/main` (`d7ad5a6`) is a diverged history and `b3a177b` is not an
  ancestor of it (it is contained in `origin/controller/gate0/portfolio-v1`).
- **The full §16 repeatability matrix:** only the wall-clock-presence and timestamp-value cases
  and the inverted-pair boundary were exercised; dynamic-port normalization, derived-state
  divergence (`network_authorization_closure`, `target_safety_state`) across repetitions, and
  multi-field repeat diffing were not exhaustively swept.
- **Target-safety derivation internals** (§11.5) beyond confirming a verifier-derived
  `VALIDATED` artifact is required for PASS and that the F3 reference binding still holds.
- **Windows/Linux and case-insensitive/canonicalizing filesystem semantics**; all probes ran on
  this macOS host only.
- **`scripts/verify-workspace.sh`, the secret audit, and push/remote-sync** (out of lane scope;
  main-agent-owned).
- **v1 producer execution**; the v1 path was verified only through its verifier/freeze/cross-version
  tests, not by producing a v1 receipt.
- **Exhaustive multi-falsifier enumeration:** I probed five explicit combinations; R-B1 shows the
  failure-code precedence space is not fully behaviour-preserving, and a formal pairwise sweep of
  all falsifier pairs was not performed.
