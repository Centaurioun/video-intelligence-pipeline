# Certifier A — Adversarial Falsifier (F1 / attribution-window binding)

## Identity

- run_id: `run-20260913-gate0-stage-b-c2-implementation`
- lane_id: `certifier-a-f1-adversarial`
- role: adversarial falsifier (independent, READ-ONLY except this memo)
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- frozen source subject: `f6231de337ff8dd99fff53efdacd1899f958d649`
- docs HEAD at start: `9500c6393eaeadea1d993ca92f7accbef885961c` (child of the subject; only `ledger.md` differs)
- reviewed source blob: `src/gate0/feasibility/macos_stage_b_verdict.py` = `e2349abf642d383ef26e2441b2ca02cf88d7c3b1` (identical at `HEAD` and `f6231de`)
- plan blob verified `45dd8ce3ce63c27927b100a76dcef060ba1ce60a` (unmodified)
- interpreter: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` (3.11.9)
- write_mode: `REVIEW_ONLY`; only this memo written. No commit. No live probe, socket, entitlement widening, or probe-entrypoint execution.

## Status

**NOT_CERTIFIED** — the F1 class is closed only for rows that declare a wall-clock pair. A one-key omission re-opens it through the real CLI (exit 0, `verdict PASS`, `c12_pass_eligible true`).

## Answer to the single question

**YES.** Any row whose `attribution_window` carries the monotonic pair + `boot_id` but **omits (or nulls) `started_at`/`finished_at`** gets `verdict PASS`, `c12_pass_eligible true`, CLI **exit 0**, while the admitted OS denial is bounded only by the *capture* window. The declared window does not bound the record at all.

Reproduction (declared window is **1 ns wide**; admitted record is **0.9 s** into a 1 s capture):

```bash
cd /Users/yusuf/Repos/video-intelligence-pipeline-gate0
PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python - <<'PY'
import importlib.util, json, tempfile
from pathlib import Path
spec = importlib.util.spec_from_file_location(
    "fx", "tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py")
fx = importlib.util.module_from_spec(spec); spec.loader.exec_module(fx)
row_over = {"attribution_window": {"started_monotonic_ns": 1,      # 1 ns wide
                                   "finished_monotonic_ns": 2,
                                   "boot_id": "BOOT-1"}}            # no started_at/finished_at
receipt = fx._receipt(hostname_overrides=row_over)
capture = fx._capture(records=[fx._raw_record(timestamp="2026-09-13T12:00:00.900000+00:00")])
td = tempfile.mkdtemp()
res = fx._run_cli(fx._write_case(Path(td), receipt, capture=capture))
p = json.loads(res.stdout)
print("exit", res.returncode, p["verdict"], p["derived"]["c12_pass_eligible"],
      p["derived"]["network_authorization_closure"])
PY
```

Raw result: `exit 0`, `verdict = PASS`, `c12_pass_eligible = true`, `network_authorization_closure = SATISFIED`,
`observed_stage = denied_stage = RESOLVER_SUPPORT`, `stage_fidelity = OK`, `reference_binding = MATCHED`,
capture `status = USED`, digest `d502c975b5984c0ff688b71ee6f4589a2c05737f3fe208920cd9769a8147df88`.
The capture window is `2026-09-13T12:00:00+00:00 → 12:00:01+00:00`; the admitted record is at `12:00:00.900000`.

Mechanism (three lines):
- `_window_binding_holds` returns `True` when **both** `started_at` and `finished_at` are `None` (`macos_stage_b_verdict.py:392-393`).
- `_row_bounded_selection_window` therefore reaches `if not isinstance(started_at, str) ... return None` (`:518-521`) and returns `None`.
- `_select_candidate` only applies the row bound `if row_window is not None` (`:575`), so `bound_by_row_window=True` silently degrades to the **capture-window** selection (`:593` → `selection = bounded` is skipped; the pre-bound `selection` stands).

The structural path admits the shape: `_require_mapping(p["attribution_window"], "attribution_window")` (`macos_stage_b_contract.py:248`) and schema `"attribution_window": {"type": "object"}` (`schemas/gate0/stage-b-app-sandbox-receipt.schema.json:51`) require the key's *presence*, never its wall-clock subfields.

Spec clauses violated: **§10.1 A2** ("a declared start/end window surrounds the attempt"), **A3** ("capable of explaining the admitted OS denial *inside that window*"), **§10.2** falsifier ("R's timestamp outside A's declared window"), **§10.6** ("missing window … `NOT_OBSERVED` and the Stage-B verdict cannot be PASS"). This is the exact F1 case the subject commit claims to close, reachable by deleting two keys.

## Attack matrix

| # | Attack | Result | Evidence |
|---|---|---|---|
| 1a | Declared wall-clock 1 s + declared monotonic 0.1 s; record at `.9` inside wall-clock | **REPRODUCED** (PASS/0) | `A1a` engine `PASS c12=True`, CLI `exit 0`. Monotonic declaration is inert: `select_single_candidate` filters on `record.timestamp` against `_selection_window_bounds` only (`macos_stage_b_os_evidence.py:417, 435, 380-402`). `RawOsRecord` has no monotonic field, so the monotonic axis is structurally un-boundable. |
| 1b | **No wall-clock keys at all** (monotonic-only), record at `.9` | **REPRODUCED** (PASS/0) | `A1b`, `M1` engine `PASS c12=True`; CLI `exit 0`. `_row_bounded_selection_window` returns `None`. |
| 1c | Monotonic-only, **1 ns** declared window (`1..2`), record at `.9` | **REPRODUCED** (PASS/0) | `mono_1ns_at_capture_start`; also `1_999_999_999..2_000_000_000`. |
| 1d | Wall-clock present but explicitly `null` for both | **REPRODUCED** (PASS/0) | `A1d`, `M2` engine `PASS c12=True`; CLI `exit 0`. |
| 2 | Record exactly == `started_at` / == `finished_at` | **REPRODUCED, benign** | `B1`, `B2` → PASS. `_timestamp_in_window` is inclusive (`<=`). Defensible; no clause forbids it. |
| 2 | 1 µs window, record inside / 1 µs outside | **DENIED** / **DENIED (closed)** | `B3` PASS; `B4` → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, CLI 20. |
| 2 | Row window == capture window | **DENIED (expected PASS)** | `B5` PASS (matches the committed control test). |
| 2 | Strictly inside | **DENIED (expected PASS)** | `B6` PASS. |
| 2 | Inverted wall-clock (`started_at > finished_at`) | **DENIED (closed)** | `B7` → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, CLI 20. `_selection_window_bounds` returns `None` → the `LINKAGE_BROKEN + capture-admits` branch names it. |
| 2 | Zero-width wall-clock (`started_at == finished_at`), monotonic 2 s | **REPRODUCED, low** | `B8` PASS. Declared axes internally inconsistent (instantaneous wall-clock vs 2 s monotonic) yet admitted; not itself a false attribution. |
| 2 | Zero-width monotonic | **DENIED (closed)** | `B9` → `ATTRIBUTION_WINDOW_MISSING`, CLI 20 (`_attribution_envelope_holds` requires `finished > started`). |
| 3 | Missing `started_at`/`finished_at` (both `None`) | **REPRODUCED — the blocking case** | See §Answer. This is the one `None` path that fails **OPEN**. |
| 3 | Only one of the pair missing/null/empty | **DENIED (closed)** | `_window_binding_holds` short-circuits to `False` (not both `None`, and `all(str and value)` fails) → envelope rejects. |
| 3 | Non-string / empty string / non-ISO | **DENIED (closed)** | `M3` (int), `M4` (empty) , `M5` (`not-a-date`) → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, CLI 20. |
| 3 | Naive timestamp (no tz) | **REPRODUCED, low** | `M6` PASS: `_parse_wall_clock` silently treats naive as UTC (`:314-315`) instead of failing closed on ambiguity (§10.6). |
| 3 | Mixed offsets (+00:00 vs -05:00) | **DENIED, correct** | `M7` PASS; both normalized to UTC, intervals genuinely coincide. |
| 3 | Non-mapping `attribution_window` (list/str/int) | **DENIED (closed)** | `M8/M9/M10` → `ATTRIBUTION_WINDOW_MISSING`, CLI 20. `None` here means "not bound" **and is rejected** by `_attribution_envelope_holds`. |
| 3 | Extra keys / `boot_id` missing / monotonic bool | **REPRODUCED benign / DENIED / DENIED** | `M11` PASS (extras ignored); `M12`, `M13` closed. |
| 3 | Row window wider than capture / monotonic outside capture | **DENIED (closed)** | `M14`, `M15` → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, CLI 20. |
| 4 | One record inside + one outside the row window (different target) | **DENIED (no violation)** | `N1` PASS: the outside record is `NOT_OBSERVED` at `classify_stage`, not a competing candidate. |
| 4 | Two *identical-cluster* records, one inside + one outside the declared window | **REPRODUCED, benign by clause** | `two_same_cluster_one_out` PASS. §10.2 falsifies only a competing operation **inside A's window**; A6's envelope is the declared window. Defensible. |
| 4 | Two records both inside the row window | **DENIED (closure enforces)** | `N3`: both admitted, same cluster key (`mDNSResponder` vs wildcard:53 would be two clusters → `ATTRIBUTION_MULTIPLE_CANDIDATES`). |
| 4 | Other PID inside the window, correct PID outside | **DENIED (closed)** | `N4` → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, CLI 20. |
| 4 | Record in another boot | **DENIED (closed)** | `other_boot` → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, CLI 20. Records carry no boot id; capture/row `boot_id` mismatch fails binding. |
| 5 | `derive_c12_eligibility` / `_predicate_c12` / `_refine_c12_failure` / `derive_stage_b_v2_verdict` | **DENIED — no wall-clock-present bypass** | Grep of `c12_pass_eligible` assignments: only `derive_c12_eligibility:762`; `_predicate_c12:1059` only reads it and adds two checks. CLI `return 0 if verdict == "PASS"` (`scripts/verify-stage-b-sandbox.py:429`). |
| 5 | `_c12_closure_component_admissible` (C13 path) | **REPRODUCED as reporting, see item 6** | `_c12_closure_component_admissible({HOSTNAME: cap}, f1_row)` → `True`; `derive_network_authorization_closure(f1)` → `SATISFIED` while `C12 = NOT_OBSERVED`. |
| 5 | Different probe key | **DENIED** | `_hostname_row` reads only `hostname_resolver_shaped`; validator closes `network`/`probes` to exactly the five keys (`contract:330-339`, `V2_NETWORK_FIELDS`, `V2_PROBES_FIELDS`). Extra key → `INVALID_RECEIPT:INVALID_NETWORK_FIELDS`. |
| 5 | `compare_stage_b_v2_receipts` | **DENIED as PASS bypass** | It only compares; the CLI still uses the first verdict. |
| 5 | Engine API direct (stateful `Mapping` for `attribution_window`) | **REPRODUCED — engine-API-only (Finding B)** | See below: `PASS`, `c12_pass_eligible True`, record provably outside the declared wall-clock window. Not reachable from JSON/CLI. |
| 6 | C13 vs C12 reporting | **See verdict below** | Not a mis-report under a defensible reading; requires owner ratification. |
| 7 | `worker_receipt` contradicts the receipt's declared row window | **REPRODUCED, medium (Finding C)** | `worker_receipt_contradicts_receipt` → `PASS`/`exit 0`; and repeat receipts with **different** declared windows compare equal (Finding D). No cross-consistency check exists between `r["network"]` and `r["worker_receipt"]["network"]`. |

## NEW blocking finding

### F-A (High / blocking) — omitting the wall-clock pair re-opens F1

- Severity: **High**. Re-opens the exact Critical finding F1 claimed closed, through the real CLI, with exit 0.
- Minimal reproduction: see the snippet in §Answer (1 ns declared monotonic window; record 0.9 s away; exit 0 `PASS`).
- Spec violated: §10.1 A2/A3, §10.2 falsifier, §10.6 fail-closed-on-missing-window.
- Root cause: the admission decision is derived from a *capture-window* selection whenever `_row_bounded_selection_window` returns `None`, and the only record-checkable coordinate (wall clock) is optional. The envelope's later `_window_binding_holds` re-checks *containment of the row window inside the capture window*, never *containment of the admitted record inside the row window*.
- Minimal fix direction (not applied): `_row_bounded_selection_window` must return a sentinel/`ATTRIBUTION_WINDOW_MISSING` when `attribution_window` is a mapping but lacks a parseable wall-clock pair, and `_select_candidate` must then fail closed instead of falling back to the capture window. A monotonic-only window cannot bind a record that has no monotonic coordinate.
- Coverage gap: `tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py` has **no** case with a wall-clock-less `attribution_window` (grep for `started_at` shows every declared window carries the pair). All 51 oracles pass, and the full `tests/gate0` suite is `755 passed`, so the gap is invisible to the suite.

### F-B (Low / engine-API only) — the `None` fallback can be forced to mean "bound and passing"

```python
class StatefulWindow(Mapping):          # read #1 of started_at -> None; later reads -> declared bound
    ...
r = fx._engine(fx._receipt(hostname_overrides={"attribution_window": StatefulWindow()}),
               capture=fx._capture(records=[fx._raw_record(timestamp="2026-09-13T12:00:00.900000+00:00")]))
# ENGINE verdict: PASS | failing: None | c12_pass_eligible: True | code: None
# declared wall-clock: 12:00:00.000000 -> 12:00:00.100000 ; admitted record: 12:00:00.900000  (OUTSIDE)
```

`_window_binding_holds(window, ...)` is evaluated twice from the same unmemoized declared field — once inside `_row_bounded_selection_window` (read 1) and again inside `_attribution_envelope_holds` (read 2). A non-`dict` `Mapping` can return different values, so the row bound is skipped while the envelope re-check passes. Not reachable through JSON (dicts are stable), but `derive_stage_b_v2_verdict` accepts `Any` and is a public engine entrypoint; fix by snapshotting/parsing the row window once into an immutable `CaptureWindow` before either check.

### F-C (Medium) — `worker_receipt` need not agree with the certified `network` row

`worker_receipt` is embedded verbatim (`macos_stage_b_receipt.py:176`) and the validator only checks its `schema_version` (`contract:296-298`). A receipt whose embedded `worker_receipt.network.probes[hostname_resolver_shaped]` declares a *different* window/PID/execution id than the certified row passes the CLI with `exit 0` (`worker_receipt_contradicts_receipt`). The v2 assembler copies both, but the verifier never proves they are the same observation. This weakens A5 (complete OS-evidence → probe-execution → receipt-row linkage) for the embedded worker namespace. §7.1/§10.1 A5; §14 envelope's `worker_receipt` namespace.

### F-D (Medium) — repeatability ignores the declared attribution window

`_VARIANT_KEYS` includes `started_at` and `finished_at` and `_v2_projection` drops them at every depth (`contract:89, 411-412`). Repro: `compare_stage_b_v2_receipts(full, mono_only)` → `(True, None)`; the CLI with `--repeat-receipt` accepts a wall-clock-bounded first receipt and a **wall-clock-less** second receipt with `exit 0`. §16 permits run timestamps to vary, but `attribution_window` is a declared *evidence bound* (A2), not a run-variant timestamp; combined with F-A a producer can pass both the verdict and repeatability while dropping the bound. §16 ("must be identical: … intent label and target-safety reference" / derived-verdict identity).

### F-E (Informational) — engine accepts a receipt with no `worker_receipt`

`derive_stage_b_v2_verdict(no_worker_receipt)` → `PASS` (`_required_fields_problem` does not check `worker_receipt`), while the CLI rejects it (`BLOCKED:INVALID_RECEIPT:MISSING_REQUIRED_FIELDS:worker_receipt`, exit 20). Any in-process consumer of the engine bypasses a required-field gate. Same family as F-C; not an attribution-window bypass.

### F-F (Informational, code-read only, not reproduced) — v1 CLI exits 0

`scripts/verify-stage-b-sandbox.py:417` returns `0` for the historical v1 path regardless of `status` (`HISTORICAL_V1_NON_PROMOTING`), whereas the v2 path returns `0` only on `PASS` (line 429). A consumer keying on exit code alone would treat a v1 historical record as certified. I could not reproduce a fully valid v1 receipt in the timebox (my assembled v1 sample exited 20 in `_verify_security_evidence`), so this is reported as a code-path observation, not a measured result. Out of scope for the v2 hostname row.

## Item 6 verdict — C13 `SATISFIED` while C12 `NOT_OBSERVED`

Observed in the F1 case: predicates `{C13: SATISFIED, C12: NOT_OBSERVED}`, `failure_code = ATTRIBUTION_RECORD_OUTSIDE_WINDOW`, `network_authorization_closure = SATISFIED`, `stage_fidelity = VIOLATION`.

**Judgement: defensible, not a mis-report — provided the owner ratifies the capture-level reading of §7.1 item 6.** Grounds:

1. §7.1 item 6 binds "the required independent runtime OS-denial **observations** (C8–C12)". The C12 OS denial *observation* does exist and is capture-admissible; only its attribution to the row's declared window fails, and §15.3 assigns attribution defects to C12 (N1–N5 are `S4/C12`, `S3/C12`, `A3/A6`, `A6`, `A3/A6`), while §15.2 makes C12 the owner of the A0–A6 envelope.
2. §15.1 and plan §4.1 fix C13 **before** C12. Making C13 consume the final C12 predicate status would collapse the specific `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` diagnostic into `C13_NOT_OBSERVED`, contradicting §15.3's negative-case catalogue.
3. The final disposition is correct either way (`NEEDS_WORK`, first failing predicate C12), so no certification outcome depends on the reading.

The residual problem is textual: §7.1 item 6 does not say "capture-level admissibility", and `C13 = SATISFIED` alongside `C12 = NOT_OBSERVED` is, read strictly, a mis-report of the C13 derived value. Recommendation: the owner should ratify the reading in the spec (one sentence: item 6 binds the admissibility of the C8–C12 OS-denial observations, not the C12 attribution predicate status), or, if the strict reading is adopted, C13 must become `NOT_OBSERVED` and the masked-diagnostic problem must be solved explicitly. **I do not treat this as a blocking defect**; it does not enable PASS.

## What I did NOT test

- No live signed probe, real socket, DNS, entitlement widening, or `macos_stage_b_probe_entrypoint` execution (explicitly forbidden).
- No signed/notarized macOS runtime surface; all evidence is the repo's own synthetic fixtures, engine, and CLI.
- No external JSON-Schema engine (`jsonschema`); structural acceptance was tested through `validate_stage_b_v2_receipt` and the real CLI.
- No end-to-end producer/assembler run (`assemble_stage_b_v2_receipt`) proving a wall-clock-less `attribution_window` is *emitted*; I proved the *verifier admits* it, which is what governs a hostile or buggy producer.
- `--allow-real` / real-scope path, and the `--repeat-receipt` v1 path beyond the one case above.
- Boot-identity semantics of individual records: `RawOsRecord` carries no boot id, so per-record cross-boot attribution is unobservable by construction.
- Full execution of every `_refine_c12_failure` return branch (only the attribution branches were exercised).
- Cross-platform timing semantics of `started_monotonic_ns` vs `started_at` (no live clock).

## Commands run (representative)

```text
git rev-parse HEAD                                      -> 9500c639… (src blob == f6231de)
git diff --stat f6231de..HEAD                           -> only ledger.md
git rev-parse HEAD:.../macos_stage_b_verdict.py         -> e2349abf… == f6231de:…
git rev-parse HEAD:.../2026-09-13-…-implementation-plan.md -> 45dd8ce3…
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py -q -> 51 passed
PYTHONPATH=src .venv-gate0/bin/python -m pytest tests/gate0 -q -> 755 passed
PYTHONPATH=src .venv-gate0/bin/python /tmp/certa/c1_axes.py      # attack axes + boundaries
PYTHONPATH=src .venv-gate0/bin/python /tmp/certa/c2_malformed.py # malformed windows + multi-record
PYTHONPATH=src .venv-gate0/bin/python /tmp/certa/c3_bypass.py    # bypass paths + structural gaps
PYTHONPATH=src .venv-gate0/bin/python /tmp/certa/c4_final.py     # minimal repro raw JSON
```
