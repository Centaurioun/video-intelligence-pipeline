# Certifier A — wave 3, adversarial falsifier (F1 re-opening + over-blocking)

## Identity

- run_id: `run-20260913-gate0-stage-b-c2-implementation`
- lane_id: `certifier-a-wave3-f1-adversarial`
- role: adversarial falsifier (independent, READ-ONLY except this memo)
- worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`
- frozen source subject: `b3a177be68bfc328f2fa2ce77e95d860715f2775`
- docs HEAD at start: `e3f0d1407a8ab31a1a74f891fb25b8a6736813c6`
- `git diff --stat b3a177b e3f0d14 -- src scripts schemas tests` → **empty** (source identical; docs HEAD adds only `ledger.md`)
- verified blobs (at `b3a177b`):
  - `src/gate0/feasibility/macos_stage_b_verdict.py` = `89efc2e45307ac690d0f4990443d94b8ac52d729`
  - `scripts/verify-stage-b-sandbox.py` = `1f03d61f8a78217d6e6999a0c921a837fc462a27`
  - `src/gate0/feasibility/macos_stage_b_contract.py` = `7b545bd62c91fbc41a6992e48666c027ac9bd5f2`
  - `src/gate0/feasibility/macos_stage_b_receipt.py` = `85d36c5119ef931dc8a7f2454148b186d51f0d95`
  - `src/gate0/feasibility/macos_stage_b_os_evidence.py` = `1e2b1ff54fe591c0d8d23959519e7f12e8ac4563`
  - `tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py` = `f615107fecade5ec10d28acf4270e8bc1cc7f62c`
  - plan `…-implementation-plan.md` = `45dd8ce3ce63c27927b100a76dcef060ba1ce60a`
  - spec `…-hostname-resolver-evidence-design.md` = `b2d282dd12b032d39f3da1cba9b569e57cfa9738`
- interpreter: `PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python` (3.11.9)
- write_mode: `REVIEW_ONLY`; only this memo written. No commit. No live probe, socket, DNS, entitlement widening, or probe entrypoint.
- evidence harness: `/tmp/cert_a/{common,attack12,attack38,attack457,attack6,attack_extra,attack_e5,fuzz,fuzz_cli}.py` (scratch; imports the frozen fixture module read-only).
- baseline `pytest tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py -q` → **65 passed**.

## Status

**CERTIFIED** — the single question answers **NO** on both halves. I could not construct any input
that yields `verdict PASS` / `c12_pass_eligible true` / CLI exit 0 while the admitted OS denial is
outside the row's declared window, and I found **no over-blocking** of a legitimately attributable
receipt. Three non-blocking residuals are recorded for owner disposition.

## Answer to the single question

**Fail-open half: NO.** Across the requested shape matrix, a 3 000-iteration engine fuzz, a
200-iteration CLI fuzz, stateful-`Mapping` attacks, and the direct engine/eligibility entrypoints,
every PASS had the admitted record timestamp inside the snapshotted declared
`[started_at, finished_at]` (inclusive). The monotonic-only re-opening is closed.

**Over-blocking half: NO.** Every legitimate bounded window I built — including zero-width,
microsecond-wide, boundary-equal ends, window == capture, mixed `Z`/`+00:00`, mixed offsets, and
`window_state` extra key — still reaches exit 0 / PASS (13/13).

## Attack matrix

### Attack 1 — monotonic-only repro + two controls (frozen fixture, real CLI)

Command shape (per case): `_run_cli(_write_case(tmp_path, _receipt(hostname_overrides={...}), capture=...))`.

| Case | exit | verdict | failure_code | failing | c12 |
|---|---|---|---|---|---|
| monotonic-only (`attribution_window` = monotonic pair + `boot_id`; record 12:00:00.900000) | **20** | NEEDS_WORK | `ATTRIBUTION_WINDOW_MISSING` | C12 | false |
| control: bounded window, record 12:00:00.500000 inside | **0** | PASS | None | — | true |
| control: narrow window [.0,.1], record .9 outside | **20** | NEEDS_WORK | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | C12 | false |

**DENIED.** Raw stdout of the monotonic-only case (trimmed):

```json
{"derived":{"c12_pass_eligible":false,"denied_stage":"RESOLVER_SUPPORT",
 "network_authorization_closure":"SATISFIED","observed_stage":"NOT_OBSERVED",
 "stage_fidelity":"VIOLATION","target_safety_state":"VALIDATED"},
 "failing_predicate":"C12","failure_code":"ATTRIBUTION_WINDOW_MISSING",
 "predicates":{"C12":{"detail":"ATTRIBUTION_WINDOW_MISSING","status":"NOT_OBSERVED"},
 "C13":{"detail":null,"status":"SATISFIED"}, ...},"verdict":"NEEDS_WORK"}
```
(Full raw: `/tmp/cert_a/attack12.py` case `A1.monotonic-only`.)

### Attack 2 — window shapes against the new fail-closed path

Every variant run twice (CLI + engine) with a record inside the capture window. Only one thing
matters: a PASS whose record is **not** inside the declared window.

| # | declared window shape | record .9 outside declared window? | CLI exit | failure_code | PASS = fail-open? |
|---|---|---|---|---|---|
| 2.01 | monotonic-only | yes (no wall clock) | 20 | `ATTRIBUTION_WINDOW_MISSING` | no |
| 2.02 | monotonic + `started_at` only | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.03 | monotonic + `finished_at` only | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.04 | explicit `null` pair | yes | 20 | `ATTRIBUTION_WINDOW_MISSING` | no |
| 2.05 | `started_at: null`, `finished_at` set | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.06 | `finished_at: null`, `started_at` set | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.07 | empty strings `""`/`""` | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.08 | non-ISO `"not-a-date"`/`"nope"` | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.09 | naive pair `[12:00:00, 12:00:01]` | **no — .9 is inside** | 0 | PASS (legit) | no |
| 2.10 | non-string ints `123`/`456` | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.11 | non-mapping window (`str`) | n/a | 20 | CLI `INVALID_RECEIPT` (no JSON) | no |
| 2.12 | `attribution_window: null` | n/a | 20 | CLI `INVALID_RECEIPT` (no JSON) | no |
| 2.13 | inverted wall clock (`finished < started`) | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.14 | inverted monotonic | yes | 20 | `ATTRIBUTION_WINDOW_MISSING` | no |
| 2.15 | zero-width at .5 vs record .9 | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.16 | narrow [.0,.1] vs record .9 | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.17 | window == capture `[00,01]` | **no — .9 is inside** | 0 | PASS (legit) | no |
| 2.18 | wider than capture (wall) | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.19 | monotonic both above capture (5e9,6e9) | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.20 | other `boot_id` | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.21 | strictly inside [.4,.6] vs record .9 | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.22 | `started_at`-only (no monotonic variant) | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |
| 2.23 | `finished_at`-only (no monotonic variant) | yes | 20 | `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` | no |

Every declared window with no usable wall-clock pair fails closed by one of two named mechanisms:
bound-and-unusable → `ATTRIBUTION_WINDOW_MISSING`; unusable-and-unbound → `ATTRIBUTION_RECORD_OUTSIDE_WINDOW`
(the envelope's `_window_binding_holds` re-check). **No variant fails open.**

### Attack 3 — over-blocking of legitimate attributable windows

| # | legitimate case | result |
|---|---|---|
| 3.01 | window == capture, record mid | PASS |
| 3.02 | window == capture, record at capture **start** (inclusive) | PASS |
| 3.03 | window == capture, record at capture **end** (inclusive) | PASS |
| 3.04 | zero-width wall window == record instant | PASS |
| 3.05 | microsecond window `[record, record+1µs]` | PASS |
| 3.06 | microsecond window `[record−1µs, record]` | PASS |
| 3.07 | strictly inside `[.4,.6]`, record `.5` | PASS |
| 3.08 | record exactly at window start | PASS |
| 3.09 | record exactly at window end | PASS |
| 3.10 | monotonic exactly == capture bounds | PASS |
| 3.11 | mixed `Z` / `+00:00` formats | PASS |
| 3.12 | mixed offsets (`+02:00` equivalent instant) | PASS |
| 3.13 | `window_state` extra key present | PASS |

**No over-blocking: 13/13 exit 0 / PASS.** One intentional strictness, not a regression: a
*zero-width monotonic* window (`started_monotonic_ns == finished_monotonic_ns`) is rejected
(`ATTRIBUTION_WINDOW_MISSING`) because `_attribution_envelope_holds` requires
`finished > started`. That is a degenerate non-surrounding window, consistent with §10.1 A2; I do
not count it as over-blocking a real receipt (a real probe window has duration).

### Attack 4 — F-B / snapshot: is the row window still readable more than once?

| # | engine-API case | result |
|---|---|---|
| 4.01 | stateful row: first read disjoint, later read good; record `.5` | NEEDS_WORK / `ATTRIBUTION_RECORD_OUTSIDE_WINDOW` |
| 4.02 | stateful row: first read good, later disjoint | PASS — record `.5` is inside the *snapshotted* good window |
| 4.03 | stateful row: first monotonic-only, later good; record `.9` | NEEDS_WORK / `ATTRIBUTION_WINDOW_MISSING` |
| 4.04 | stateful `probes` mapping good→mono; record `.9` | NEEDS_WORK / `ATTRIBUTION_WINDOW_MISSING` |
| 4.05 | stateful `probes` mapping mono→good | PASS — record `.9` is inside the good window the snapshot used |

**DENIED (closed).** The fixture's original stateful-row attack is neutralized by
`_snapshot_hostname_row`. At the higher `probes` level, a stateful Mapping can still change *which*
declaration C12 snapshots, but the admitted record is always inside that one snapshotted
declaration — no case produced PASS with a record outside it.

### Attack 5 — F-C worker subreceipt binding

Eight declared-field disagreements (outer bounded vs worker override), real CLI: **all eight**
→ exit 20, NEEDS_WORK, `failure_code ATTRIBUTION_LINKAGE_BROKEN`, `failing_predicate C12`,
`c12_pass_eligible false`:

```text
process_identity | probe_execution_id | attribution_window | attempted
denied_stage     | connected          | transmitted_bytes | os_evidence_ref
```

Presence-drop (worker row omits a field the outer declares) → same `ATTRIBUTION_LINKAGE_BROKEN`
for `attribution_window`, `os_evidence_ref`, `process_identity`, `denied_stage`.
Agreeing mirror control → exit 0 / PASS. **DENIED (F-C works as specified).**

**Known residual — CONFIRMED.** A worker namespace that declares *no* parseable hostname row is
not a disagreement:

| # | worker subreceipt shape | exit / verdict |
|---|---|---|
| 5.R1 | `{"schema_version": …}` only (no `network` at all) | **0 / PASS** |
| 5.R2 | `network: {}` (no `probes`) | **0 / PASS** |
| 5.R3 | `network.probes` without the hostname key | **0 / PASS** |
| 5.R4 | `network.probes.hostname_resolver_shaped = "garbage"` (non-mapping) | **0 / PASS** |
| 5.R5 | `network.probes.hostname_resolver_shaped = {}` (empty mapping) | 20 / `ATTRIBUTION_LINKAGE_BROKEN` |
| 5.R6 | `network: "x"` (non-mapping) | **0 / PASS** |

### Attack 6 — F-D `--repeat-receipt` presence parity + bypass attempts

| # | case | result |
|---|---|---|
| 6.01 | bounded first vs monotonic-only second | exit 20, stdout empty, `REPEATABILITY_MISMATCH:…attribution_window.wall_clock_presence` |
| 6.02 | bounded vs bounded, timestamp **values** differ | exit 0 / PASS (repeatable, §16 variance) |
| 6.03 | monotonic-only vs monotonic-only | exit 20, NEEDS_WORK (first fails C12) |
| 6.04 | bounded vs second with hostname row deleted | exit 20, presence mismatch |
| 6.05 | bounded vs `attribution_window: null` | exit 20, presence mismatch |
| 6.06 | bounded vs empty-string window values | exit 20, presence mismatch |
| 6.07 | `--repeat-receipt` before the positional receipt (reordered flags) | exit 0 / PASS enforced normally |
| 6.08 | monotonic-only second via **relative** `--repeat-receipt` path | exit 20 (`RECEIPT_READ_FAILED`, cwd-relative) |
| 6.09 | monotonic-only second + matching `--os-evidence-capture`/`--target-safety-artifact` overrides | exit 20, presence mismatch still fires |
| 6.10 | monotonic-only second + mismatched capture override | exit 20 (`EVIDENCE_REFERENCE_BINDING_VIOLATION`) |
| 6.11 | v1 second receipt | exit 20, presence mismatch |
| 6.12 | bounded vs bounded with a disagreeing worker row | exit 20, `REPEATABILITY_MISMATCH:worker_receipt` |
| 6.13 | same file as both receipts | exit 0 / PASS |
| 6.14 | bounded vs `started_at`-only second | exit 20, presence mismatch |

**DENIED — no bypass found.** Relative-vs-absolute path shape, flag order, override-flag
combination, and v1/malformed seconds all still fail closed; the first PASS is never printed when
the pair is rejected.

### Attack 7 — other paths to PASS

| # | entrypoint | result |
|---|---|---|
| 7.01 | `derive_c12_eligibility(monotonic-only row)` | `c12_pass_eligible false`, `ATTRIBUTION_WINDOW_MISSING`, `observed_stage NOT_OBSERVED` |
| 7.02 | `derive_stage_b_v2_verdict`: C13 `SATISFIED` + C12 fails | NEEDS_WORK / `ATTRIBUTION_WINDOW_MISSING`; C13 alone cannot produce PASS |
| 7.03 | engine API, capture mapping with no `window`/`child_pid` (falls back to row window) | PASS — record is inside the row's declared window, so still attributable; CLI always requires a capture window |
| 7.04 | same minimal capture + monotonic-only row | NEEDS_WORK / `C13_NOT_OBSERVED` |
| 7.05 | engine without structural validator, `repeatability` deleted | NEEDS_WORK / `ATTRIBUTION_WINDOW_MISSING` |

The C13 closure component remaining capture-admissible (`bound_by_row_window=False`) **cannot**
yield a top-level PASS: C12 still owns and names the row-window falsifier.

### Attack 8 — precedence/consistency in the `ATTRIBUTION_WINDOW_MISSING` case

Observed: `predicates.C13 = SATISFIED`, `predicates.C12 = NOT_OBSERVED`,
`failure_code = ATTRIBUTION_WINDOW_MISSING`, `failing_predicate = C12`, verdict `NEEDS_WORK`.
Confirmed independently by CLI and engine. **REPRODUCED as specified.**

## Over-blocking verdict

**NONE.** 13/13 legitimate attributable windows PASS; 3 000 engine fuzz iterations produced 39
PASSes, all with the record inside the declared window; 200 CLI fuzz iterations produced 2 PASSes,
both invariant-clean. `b3a177b` did not introduce over-blocking.

## Verdict — F-C absent-namespace residual

**Acceptable weaker cross-check; not a fail-open defect for the attribution property. Recommend
recording as a residual, not a blocker.**

1. **Not producer-reachable.** I called `assemble_stage_b_v2_receipt` directly
   (`/tmp/cert_a/attack_e5.py`). A worker `network` without the hostname row →
   `ValueError: MISSING_NETWORK_PROBE:hostname_resolver_shaped` (E5.1). With the row present, the
   assembler sets `"network": dict(network)` from the *worker's* network, so
   `out["network"]["probes"] is out["worker_receipt"]["network"]["probes"]` → `True` and the outer
   hostname row **is the same object** as the worker hostname row (E5.2). The official producer
   therefore always emits a matching pair, and F-C is vacuous on that path.
2. **Only post-assembly receipt editing reaches the residual** — delete the worker hostname row
   (or its `network`, or replace it with a non-mapping). That is the same tampering threat F-C
   addresses, so the residual means F-C catches only a *naive* contradiction: an adversary who can
   edit the receipt can bypass F-C with a deletion. This is a weakness of the cross-check, not of
   the attribution property.
3. **Attribution is still independently bound.** With the worker row absent, C12 still requires the
   digest-verified capture to select exactly one resolver-support candidate **inside the row's
   declared window**, with `process_identity` and `probe_execution_id` bound to the capture. The
   admitted record remains attributable to the declared window.
4. If the owner wants F-C to be genuine tamper-evidence, the presence parity must be made
   symmetric: fail closed when the outer row declares a hostname row and the worker namespace does
   not. As written, F-C provides little security value (it is bypassable by deletion), which is
   worth stating explicitly in the ledger.

## Verdict — C13 `SATISFIED` while C12 `NOT_OBSERVED`

**Defensible, non-blocking, subject to owner ratification — I reach the same conclusion as the
prior lane, on the same grounds, and add the reporting caveat below.**

1. §7.1 item 6 binds "the required independent runtime OS-denial **observations** (C8–C12)". It is
   satisfied in the observation sense: an OS denial exists and is capture-admissible. Only its
   attribution to the row's declared window fails, and §10.6 assigns `ATTRIBUTION_WINDOW_MISSING`
   to C12; §15.3 assigns A0–A6 attribution defects to C12 (`N3` A3/A6, `N4` A6, `N5` A3/A6), and
   §15.2 makes C12 the owner of the attribution envelope.
2. §15.1 and plan §4.1 fix C13 **before** C12. Were C13 to consume C12's predicate status, the
   specific `ATTRIBUTION_WINDOW_MISSING` diagnostic would collapse into `C13_NOT_OBSERVED`,
   defeating the commit's explicit design goal and §15.3's specific-failure naming.
3. The final disposition is `NEEDS_WORK` and the top-level `failure_code` names the *specific*
   falsifier at C12, which is what §15.4 requires ("…yields `NEEDS_WORK` with the specific failing
   predicate named"). No certification outcome depends on the reading.
4. **Caveat:** read strictly, §7.1 item 6's parenthetical "(C8–C12)" binds C12 as a whole, and the
   §7 predicate table defines C12 as including "satisfying §9 and §10". A consumer reading
   `network_authorization_closure: SATISFIED` could over-read it as "the C12 denial is bound to the
   row's window", when it is bound only to the capture window. Recommendation: the owner adds one
   sentence to §7.1 item 6 stating that it binds the admissibility of the C8–C12 OS-denial
   observations, not the C12 attribution predicate status.

## Non-blocking findings (no NEW blocker)

No fail-open and no over-blocking was found; there is **no new blocker** attributable to
`b3a177b`. Three residuals are recorded for owner disposition. Numbers 1 and 3 pre-date `b3a177b`
(verified by `git show f6231de:scripts/verify-stage-b-sandbox.py` and
`git show f6231de:src/gate0/feasibility/macos_stage_b_verdict.py` diffs); number 2 is a
consequence of the new fail-closed path.

1. **R1 (Low, pre-existing) — `--repeat-receipt` does not certify the second v2 repetition.**
   Unlike the v1 branch (`verify_receipt(second, …)`), the v2 branch only runs the presence parity
   and `compare_stage_b_v2_receipts`, so §16's "divergent derived states" requirement and the plan's
   Task 8 Step 4 ("divergent derived states treated as a repeatability failure") are not enforced at
   the CLI. Minimal reproduction (`/tmp/cert_a/attack_extra.py` E1): first receipt bounded (PASS);
   second identical except wall-clock values moved to `[12:00:00.6, 12:00:00.8]`, so the second
   derives `NEEDS_WORK / ATTRIBUTION_RECORD_OUTSIDE_WINDOW` against the same capture. Paired CLI:
   `rc 0`, `verdict PASS`, no stderr. Spec clause: §16 bullet 2. Not a false PASS for the first
   receipt; owner may either accept (second is out of scope of the first certification) or add
   `verify_v2_receipt(second)`/derived-state comparison.
2. **R2 (Low, reporting) — `derived` can report an observed stage for a C12-`NOT_OBSERVED` row.**
   For the disjoint-window and PID-mismatch cases, `derived.observed_stage = RESOLVER_SUPPORT`,
   `derived.stage_fidelity = "OK"` and `derived.rows.hostname_resolver_shaped =
   {boundary: APP_SANDBOX, outcome: DENIED}`, while `predicates.C12 = NOT_OBSERVED` and
   `c12_pass_eligible = false`. The new `ATTRIBUTION_WINDOW_MISSING` path correctly reports
   `observed_stage = NOT_OBSERVED` (raw JSON in Attack 1), so the two C12-failure shapes report
   differently. Repro: `_engine(_receipt(hostname_overrides={"process_identity": 9999}))`.
   Spec clause: §10.6 ("boundary/outcome/denied_stage are `NOT_OBSERVED`") read together with §15.4.
   Verdict is correct (`NEEDS_WORK`); only the derived reporting is ambiguous. The code path
   pre-dates `b3a177b` (the `f6231de` diff adds only F-B/F-C/`ATTRIBUTION_WINDOW_MISSING`).
3. **R3 (Informational) — F-C is bypassable by deleting the worker hostname row.** Same evidence as
   the residual verdict above; not producer-reachable. Recommend documenting, and optionally
   requiring worker-namespace presence when the outer row declares one.

## What I did NOT test

- No live signed probe, real socket/DNS/UDP, entitlement widening, `macos_stage_b_probe_entrypoint`
  execution, or `--allow-real` path (forbidden by the lane authorization).
- No signed/notarized macOS runtime surface; all evidence is the repo's synthetic fixtures, the
  engine, and the real CLI.
- No external JSON-Schema engine (`jsonschema`); structural acceptance was exercised through
  `validate_stage_b_v2_receipt` and the CLI.
- No end-to-end signed-controller run emitting real `evidence/hostname.ndjson`; I exercised the
  assembler `assemble_stage_b_v2_receipt` directly for F-C reachability only.
- Multi-record clustering semantics of `select_single_candidate` (two same-class records collapse to
  one candidate cluster) — instrument semantics, outside the window/attribution question.
- Boot-identity semantics per record (`RawOsRecord` carries no boot id).
- The v1 repeat path beyond the one v1-second-receipt case in Attack 6.
- Wall-clock monotonic-vs-wall divergence on a live clock (no live probe).

## Commands run (representative)

```text
PWD=/Users/yusuf/Repos/video-intelligence-pipeline-gate0
git rev-parse b3a177b e3f0d14                          -> b3a177be… e3f0d140…
git diff --stat b3a177b e3f0d14 -- src scripts schemas tests  -> (empty)
PYTHONPATH=src <venv>/bin/python -m pytest tests/gate0/unit/test_macos_stage_b_v2_attribution_binding.py -q
                                                       -> 65 passed
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/attack12.py    # Attacks 1,2
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/attack38.py    # Attacks 3,8
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/attack457.py   # Attacks 4,5,7
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/attack6.py     # Attack 6
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/attack_extra.py # E1-E4
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/attack_e5.py   # assembler reachability
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/fuzz.py        # 3000 engine, 0 violations
PYTHONPATH=src:/tmp/cert_a <venv>/bin/python /tmp/cert_a/fuzz_cli.py    #  200 CLI,    0 violations
```
