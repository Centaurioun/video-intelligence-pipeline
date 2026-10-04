# Certifier B — Regression + closure integrity (Phase A, remediation generation 1)

- **Run:** `run-20260913-gate0-stage-b-c2-implementation`
- **Lane:** `certifier-b-regression`
- **Frozen subject:** source commit `f6231de337ff8dd99fff53efdacd1899f958d649`
  (remediation of Phase-A certifier F1/F2/F3). Docs HEAD at the time of the run was
  `9500c639…`; HEAD advanced mid-run to `1aa8518` (docs-only: ledger disclosure of the
  AGENTS.md §21 subagent-model deviation). `git diff --name-only f6231de..1aa8518 -- src scripts tests schemas` is **empty**, so the frozen source subject is unchanged.
- **Mode:** READ-ONLY over source/tests/scripts/schemas/docs; the only write is this memo.
  No commit. No live probe, no real socket, no probe entrypoint.
- **Env:** `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python`
  (Python 3.11.9).
- **Spec:** `docs/superpowers/specs/2026-09-13-gate0-stage-b-c2-hostname-resolver-evidence-design.md`
  (§7.1, §8.4, §9, §13, §14, §15.1, §16).

## SINGLE QUESTION

> Did `f6231de` weaken or regress anything that previously held, and are the seven
> previously closed false-PASS routes still closed?

**Answer: NO weakening/regression was found, and YES — all seven routes still fail closed
(exit 20, never PASS).** Pre/post comparison at `9f860b4` vs `f6231de` shows byte-identical
verdict behaviour on all seven routes and on the PASS control; the *only* behavioural change
is the intended one (the certifier F1 case flips PASS → exit 20).

## STATUS: CERTIFIED

Two non-blocking residuals and one test-quality defect are recorded below; none is a
regression introduced by `f6231de` and none reopens any of the seven routes.

---

## Check 1 — Previously closed routes (independent reproduction)

I did **not** re-run the repository test. I wrote my own fixture builders
(`/tmp/cert-b/repro_seven.py`) from the frozen source and drove every case through the real
CLI (`scripts/verify-stage-b-sandbox.py`) with a raw exit code. A PASS control is included so
that "fails closed" is non-vacuous.

Case classes: F1 pid mismatch; F2 window (disjoint row window); F3 validator bypass (missing
`worker_receipt`, producer-authored `verdict`); F4 `repeatability: {}`; I1 `attempted:false`;
I3 capture digests unverified (wrong `capture_digest`, missing `capture_digest`, wrong
`normalized_digest`); I5 signing unbound (signature `INVALID`, empty identity, empty
designated requirement).

```
CONTROL (must PASS)                exit=0   verdict=PASS       code=None
F1 pid mismatch                    exit=20  verdict=NEEDS_WORK code=ATTRIBUTION_PROCESS_MISMATCH
F2 disjoint row window             exit=20  verdict=NEEDS_WORK code=ATTRIBUTION_RECORD_OUTSIDE_WINDOW
F3a no worker_receipt (validator)  exit=20  stderr=BLOCKED:INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt
F3b producer verdict field         exit=20  stderr=BLOCKED:INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receipt:verdict
F4 empty repeatability             exit=20  verdict=NEEDS_WORK code=REPEATABILITY_FAILURE
I1 attempted:false                 exit=20  verdict=NEEDS_WORK code=PROBE_NOT_EXECUTED
I3a wrong capture_digest           exit=20  verdict=NEEDS_WORK code=C13_NOT_OBSERVED
I3b missing capture_digest         exit=20  verdict=NEEDS_WORK code=C13_NOT_OBSERVED
I3c wrong normalized_digest        exit=20  verdict=NEEDS_WORK code=C13_NOT_OBSERVED
I5a signature INVALID              exit=20  stderr=BLOCKED:INVALID_RECEIPT:INVALID_SIGNING_ATTESTATION
I5b empty signing identity         exit=20  stderr=BLOCKED:INVALID_RECEIPT:INVALID_SIGNING_IDENTITY
I5c empty designated_requirement   exit=20  stderr=BLOCKED:INVALID_RECEIPT:INVALID_DESIGNATED_REQUIREMENT
```

| # | Route (as closed in `6d5512b`) | Still denied? | Raw evidence |
|---|---|---|---|
| F1 | row `process_identity` vs capture `child_pid` mismatch | **YES** | exit 20, `NEEDS_WORK`, `failure_code=ATTRIBUTION_PROCESS_MISMATCH`, `c12_pass_eligible=false` |
| F2 | row window not bound to capture window/boot id | **YES** | exit 20, `NEEDS_WORK`, `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` (disjoint window and foreign boot id both reproduced) |
| F3 | v2 CLI skipped `validate_stage_b_v2_receipt` | **YES** | exit 20, `BLOCKED:INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt` and `…FORBIDDEN_DERIVED_FIELD:receipt:verdict` |
| F4 | `repeatability: {}` satisfied the predicate | **YES** | exit 20, `NEEDS_WORK`, `REPEATABILITY_FAILURE` |
| I1 | `attempted: false` did not block C12 | **YES** | exit 20, `NEEDS_WORK`, `PROBE_NOT_EXECUTED` |
| I3 | capture integrity digests never recomputed | **YES** | exit 20 for wrong/missing `capture_digest` and wrong `normalized_digest` (`C13_NOT_OBSERVED`, `c12_pass_eligible=false`) |
| I5 | C13 did not bind the signing attestation | **YES** | exit 20; structurally `INVALID_SIGNING_*`; engine-level C13 closure is `FAILED` → `C13_FAILED` |

### Pre/post regression matrix (`git archive` of both trees, same fixtures)

`pre = 9f860b4`, `post = f6231de`. `CONTROL pass -> 0 PASS` both. All seven routes identical
exit 20 before and after. The certifier F1 case is the only change.

```
case                                     pre exit/verdict                       post exit/verdict                      change
CONTROL pass                               0 PASS/None                          0 PASS/None                            SAME
F1 pid mismatch                           20 NEEDS_WORK/ATTRIBUTION_PROCESS_MISMATCH  20 NEEDS_WORK/ATTRIBUTION_PROCESS_MISMATCH SAME
F2 disjoint row window                    20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW  20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW SAME
F3 validator bypass                       20 INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker  20 … SAME
F3 producer verdict field                 20 INVALID_RECEIPT:FORBIDDEN_DERIVED_FIELD:receip  20 … SAME
F4 empty repeatability                    20 NEEDS_WORK/REPEATABILITY_FAILURE  20 NEEDS_WORK/REPEATABILITY_FAILURE    SAME
I1 attempted:false                        20 NEEDS_WORK/PROBE_NOT_EXECUTED     20 NEEDS_WORK/PROBE_NOT_EXECUTED       SAME
I3 wrong capture_digest                   20 NEEDS_WORK/C13_NOT_OBSERVED       20 NEEDS_WORK/C13_NOT_OBSERVED         SAME
I5 signature INVALID                      20 INVALID_RECEIPT:INVALID_SIGNING_ATTESTATION  20 … SAME
CERT-F1 row window excludes record         0 PASS/None                         20 NEEDS_WORK/ATTRIBUTION_RECORD_OUTSIDE_WINDOW CHANGED (intended)
C1 monotonic-only row window               0 PASS/None                          0 PASS/None                            SAME (residual R1)
```

**Check 1 = PASS.**

## Check 2 — New fail-open surface in the `f6231de` diff

Full diff read for the two changed implementation files. Observed changes:
`_load_capture` raw-record type-check; `_load_v2_evidence` reference binding + `evidence`
echo; `verify_v2_receipt` `_with_evidence` + violation raise; `main` `except` widened to
include `TypeError`; engine `_capture_integrity_holds` non-string guard;
`_row_bounded_selection_window` + `bound_by_row_window` in `_select_candidate`; C12
`ATTRIBUTION_RECORD_OUTSIDE_WINDOW` naming.

| Sub-check | Result |
|---|---|
| New early-return skipping a check | **None.** The only new early return is `_select_candidate`'s `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` dict (fail-closed: `observed_stage=NOT_OBSERVED`, `candidate_count=0`) and `verify_v2_receipt`'s `raise` on binding violations (fail-closed). |
| Newly-broad `except` swallowing a real failure | `main` now catches `TypeError` in addition to `ValueError/OSError`. It converts an escaping `TypeError` into the contract exit **20**; it cannot produce PASS. Fail-closed backstop only. |
| `evidence` echo leaking state that changes the verdict | No — the block is merged into the returned dict only; `main`'s exit decision still keys on `verdict`. Absolute resolved host paths and raw read-error strings are echoed (R4, informational). |
| Reference binding bypassable (relative/absolute, symlink, `..`, case, trailing slash, same-digest-different-path, hardlink) | **No bypass found.** Matrix: same-content *different path* → 20; hardlink → 20; symlink resolving to a *different* same-content file → 20; declared missing/no flag → 20 (`C13_NOT_OBSERVED`); declared `""` + valid flag → 20 (`INVALID_OS_EVIDENCE_REF`); declared dir + valid flag → 20; declared relative + flag absolute (same file) → 0; declared absolute (same) → 0; symlink→same target → 0; `sub/../` → 0; trailing separator → 0; case variation → 20. Only paths resolving to the *declared* file are accepted. |

Additional adversarial probes: injecting a producer-authored `derived` block
(`c12_pass_eligible: true`) into a PID-mismatch receipt still yields exit 20 /
`ATTRIBUTION_PROCESS_MISMATCH` — the block is ignored by the engine and cannot flip a
failing receipt (R2 covers the accepted-but-inert top-level field policy).
`_window_binding_holds` is re-established on the envelope path for every PASS, and an
inverted declared window yields `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` (exit 20).

**Check 2 = PASS** (no new fail-open surface).

## Check 3 — Protected symbols

- Recomputed the pinned AST digest directly from `src/gate0/feasibility/macos_stage_b_network.py`
  (`DENIAL_ERRNOS` assign + `_is_sandbox_denial` function, `ast.dump(annotate_fields=True)`):
  `a32f8609d0c3068274e7ff7ec5e5b2877feff51d428b0cace1932105040548c6` — **matches the pin**.
- `DENIAL_ERRNOS = frozenset({errno.EPERM, errno.EACCES})`; `_is_sandbox_denial` text branch is
  still the narrow `"sandbox violation"` / `"sandbox deny"`. Read from source, not only via test.
- `scripts/verify-stage-b-sandbox.py:47` `PROHIBITED` still has exactly the eight keys
  `protected_media, provider_cloud, mps_cuda, issue17, gate_promotion, model_mutation,
  network_extension, system_filtering`; `return 20` still present (`:436`).
- `git diff 9f860b4..f6231de -- src/gate0/feasibility/macos_stage_b_network.py` is empty (the
  remediation did not touch the protected module at all).

**Check 3 = PASS.**

## Check 4 — Test integrity

- `git diff 9f860b4..f6231de -- tests/` touches **one** file. The only removed lines are
  inside the helpers `_write_case` and `_run_cli` (in-place signature/body rewrites); **no
  test function body and no assertion was removed**.
- Test-definition set diff: **zero pre-existing test defs removed**; 13 new test functions
  added → collected items for the file go **32 → 51 (+19)**.
- No `pytest.mark.skip`/`xfail`/`skipif`/`pytest.skip` anywhere in `tests/gate0` except a
  pre-existing, unrelated ffmpeg-availability skip in `test_ffmpeg_native_pts.py`
  (unmodified by the remediation).
- **Defect:** `test_phasea_f1_record_outside_the_declared_row_window_is_never_pass` and
  `test_phasea_f1_certifier_case_record_inside_capture_but_outside_row_window` are built from
  the **identical** receipt (`_narrow_attribution_window()`) and the **identical** capture
  (`_raw_record(timestamp=OUTSIDE_WINDOW_RECORD)`) and assert the same outcome; the second
  only adds `assert result.returncode != 0`, which is entailed by `== 20`. They are
  **duplicates, not distinct oracles** — see R3. They are not vacuous and they do assert what
  their names claim.

**Check 4 = PASS with one non-blocking test-quality defect (R3).**

## Check 5 — Full suite + v1 freeze

```
$ PYTHONPATH=src …/python -m pytest tests/gate0 -q
755 passed in 4.30s
```

```
$ PYTHONPATH=src …/python -m pytest \
    tests/gate0/integration/test_stage_b_v1_evidence_freeze.py \
    tests/gate0/unit/test_stage_b_protected_symbols.py \
    tests/gate0/integration/test_macos_stage_b_v2_cross_version.py -v
31 passed
```
(v1 historical freeze: 7 frozen blobs + 8 ref positions + "new v2 artifacts outside the
manifest are allowed" all PASS; cross-version N16 and the 7 near-miss version strings all
PASS.)

**Check 5 = PASS** (755/0).

## Check 6 — Frozen surfaces

```
$ IMPLEMENTATION_BASE_SHA=$(git log -1 --format=%H -- \
    docs/superpowers/plans/2026-09-13-gate0-stage-b-c2-implementation-plan.md)
0ed4ae84fce07aa86d094d4f1e02775e095e93be
$ git diff --name-only $IMPLEMENTATION_BASE_SHA..f6231de -- \
    <plan> docs/architecture docs/implementation-spec-v1.1.md \
    docs/implementation-spec-v1.1.1-erratum.md schemas/gate0/registry.json \
    scripts/stage-b-render-entitlements.py scripts/stage-b-build-app.sh macos
(empty)
```

No vendor/provider hostname is used as a network destination anywhere in `src/` or
`scripts/`. Every hostname-shaped literal on the Stage-B probe path is RFC 6761 `.invalid`
(`stage-b-synthetic-resolver-probe.invalid`, `src/gate0/feasibility/macos_stage_b_network.py:26`;
`sentinel.invalid` / `proxy.invalid` / `provider.invalid` in the pre-existing `src/gate0/egress.py`).
Provider brand strings in `macos_stage_b_target_safety.py:75-80` are a **denylist** used to
reject provider-affiliated targets. Pre-existing `github.com` clone URLs in
`scripts/reference-sources.json` / `verify-workspace.sh` are reference-pack tooling, not probe
destinations, and were not touched by the remediation.

**Check 6 = PASS.**

## Check 7 — No live execution

I installed a `sitecustomize.py` audit hook (`/tmp/cert-b/audit/sitecustomize.py`) that raises
on `socket.getaddrinfo`, `socket.gethostbyname`, `socket.gethostbyaddr`, `socket.connect`,
`socket.bind`, `socket.sendto`, `socket.sendmsg`, `urllib.Request`, `http.client.connect`,
`ftplib`/`smtplib`/`imaplib` connect, on any `subprocess.Popen` whose argv contains
`macos_stage_b_probe_entrypoint`, and on any `/usr/bin/log` capture, then re-ran the whole
suite:

```
$ PYTHONPATH=/tmp/cert-b/audit:src …/python -m pytest tests/gate0 -q
755 passed in 4.64s
```

No test was blocked, i.e. **no test performs DNS resolution, opens a real socket, runs the
probe entrypoint, or invokes `/usr/bin/log`**. The only `connect` references in tests are a
`FakeSocket` monkeypatch in `test_macos_stage_b_network.py`; worker tests monkeypatch
`PROBE_SPAWNER`.

**Check 7 = PASS.**

---

## Findings

### New blocking findings

**None.** `f6231de` introduced no fail-open surface and regressed nothing.

### Residuals / non-blocking observations

| Id | Sev | Finding | Evidence | Disposition |
|---|---|---|---|---|
| R1 | Important (residual, **pre-existing**, disclosed) | The F1 fix binds the admitted OS record to the row's declared `attribution_window` **only when that window declares wall-clock `started_at`/`finished_at`**. A schema-legal receipt whose hostname row declares a **monotonic-only** window (boot id + monotonic bounds, no wall clock) still PASSes with the record anywhere inside the capture wall-clock window, because `_window_binding_holds` returns `True` when both wall-clock row bounds are absent and `_row_bounded_selection_window` then returns `None`. A producer can therefore evade the row-window falsifier by omitting the row's wall-clock bounds. | `C1 monotonic-only row window` → exit **0** / `PASS` at **both** `9f860b4` and `f6231de` (so not a regression); exact F1 fix is still disclosed in the ledger as "the admitted record is bounded on that axis [wall clock by the capture window]; the declared window's monotonic bounds remain required to be contained by the capture window". | Non-blocking for the regression question. Recommend a future generation require wall-clock bounds in the row `attribution_window` (or reject a wall-clock-less window when the admissible record axis is wall clock), per §10.1 A2/A3. |
| R2 | Minor (pre-existing) | The **top-level** v2 receipt object is not closed: `_reject_unknown_fields` is applied to `entitlements`, `network`, `probes` only, so arbitrary top-level keys (including a producer-authored `derived` block) are accepted by `validate_stage_b_v2_receipt`. This is narrower than the spec §14 owner ruling ("additionalProperties: false" preferred for security-critical objects). | B2/B3 → exit 0 `PASS`; B1 (`derived` with `c12_pass_eligible:true` on a PID-mismatch receipt) → exit 20 `ATTRIBUTION_PROCESS_MISMATCH`, i.e. the block is inert. | Non-blocking: it cannot alter the verdict. Suggest top-level unknown-field closure in a later hardening pass. |
| R3 | Minor (test quality) | The two `test_phasea_f1_*` oracles named for the declared-window falsifier are duplicates (identical fixtures + outcome assertions), so effective new coverage is 18, not the 19 collected items. | AST dump of both oracles; `tests/…/test_macos_stage_b_v2_attribution_binding.py`. | Non-blocking; recommend collapsing/renaming to a genuinely distinct case (e.g. record inside capture but `row_window` boot-mismatch, or multi-record boundary). |
| R4 | Informational | The new `evidence` block echoes **absolute** resolved evidence paths and raw read-error strings (which may embed paths). This is the intended F3 auditability fix, but it puts host-local path state into a retained verdict JSON. | `evidence.os_evidence_capture.path = /var/folders/…/capture.json`. | Informational; no verdict impact. Consider relativizing the echo if the verdict JSON is ever published. |
| R5 | Informational | `_load_capture` type-checks only the seven `_RECORD_FIELDS`; window/`command` fields are not type-checked there (e.g. `command: "not-a-list"` is accepted and reaches PASS). | E2 → exit 0 `PASS`. | Informational; `command` is not verdict-bearing and the window axes are re-checked by `_is_positive_int`/`_window_binding_holds` (fail-closed). |

## What I did NOT test

- **No live execution of any kind**: no real socket, no DNS resolution, no
  `macos_stage_b_probe_entrypoint.py`, no `/usr/bin/log` capture, no App-Sandbox run. Task 9
  remains unauthorized and unevaluated.
- **`--repeat-receipt` (CLI repeatability comparison path)** was not exercised
  (`compare_stage_b_v2_receipts`); the §16 repeatability *predicate* was only observed
  indirectly via F4.
- **Target-safety derivation internals** (`derive_target_safety_state`, §11.5) were not
  independently re-derived beyond confirming a `VALIDATED` artifact is required for PASS and
  the F3 reference binding.
- **Windows/Linux behaviour**, case-sensitive filesystem semantics, NFS/APFS case
  canonicalization: the case-variation probe ran on this macOS host only.
- **`scripts/verify-workspace.sh`, secret audit, and push/remote-sync**: out of lane scope.
- **The v1 → v2 cross-version CLI entrypoints beyond the three test files named in Check 5**,
  and the frozen historical evidence bytes beyond the freeze-manifest test.
- **Post-`f6231de` docs-only commit `1aa8518`** content (verified only that it does not touch
  `src/ scripts/ tests/ schemas/`).
