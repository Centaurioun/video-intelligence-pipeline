# B2 repair specification — VERIFIED DESIGN (not yet applied)

**Status:** design artifact only. **The plan is UNTOUCHED.** This run is forbidden by its own governing
rule from repairing again, running another wave, binding `G3_PLAN_EXECUTION_SHA`, or beginning
implementation. This document exists so that when a human authorizes the next generation, it executes a
**proven** design instead of repeating a rename.

**Frozen repair SHA:** `d80e8734b1ab364eb5f900ccfcf0c530443b2948`
**Verdict being addressed:** `PLAN_VERDICT = G3_PLAN_NEEDS_WORK` (see `CERTIFICATION_OUTCOME.md`)

## Why two generations failed the same way

| Generation | Attempted fix | Actual effect |
| --- | --- | --- |
| 1 | removed `tail={...}` | authority moved to `container_measurement={...}` — still a caller dict |
| 2 | removed `container_measurement={...}`, measured real bytes | **B1 genuinely closed** |
| 2 | removed `discriminating_vfr_passed: bool` | authority moved to caller-authored `control_measurement.vfr` / `fixture_measurement.vfr` strings — **B2 still open** |

The recurring defect is not the parameter name. It is that **the decisive value is still authored by
the caller and never re-derived from the named bytes.** Removing a parameter is not removing an
authority channel.

## Root cause, stated precisely

`verify_discriminating_report` compares the **recorded** classification against an expected **constant**:

```
if control.get("vfr") != EXPECTED_CONTROL_VFR:  errors.append("CONTROL_IS_NOT_CFR")
```

It never compares the **measured** classification against the recorded one. It calls
`classify_container` **zero times**. Therefore:

- asserting the *expected* values always passes, whatever the bytes say;
- when `control_path` / `fixture_path` are `None`, the digest branch is skipped entirely — and the only
  non-test caller (`scripts/make-gate3-receipt.py`) passes neither, so in production **no digest is ever
  checked against any bytes**;
- `REQUIRED_CHECKS` contains no actual discriminator, so the enforced "contrast" degenerates to
  uniform-vs-non-uniform, which any non-uniform container satisfies.

## Required properties of the repair

1. **`verify_discriminating_report` must RE-MEASURE** the named bytes itself, via
   `classify_container(control_path)` / `classify_container(fixture_path)`.
2. It must **fail closed when either path is absent** — no path, no verification.
3. It must require **`reported == measured`**, not `reported == expected`. Comparing against a constant
   is not evidence.
4. It must require the **measured** contrast (`control` vfr false, `fixture` vfr true).
5. `fixture_is_discriminating` must become a **mandatory** check, produced by
   `build_discriminating_report` and verified by `verify_discriminating_report`.
6. `build_receipt` must **require** `control_container_path` and `fixture_container_path`.
7. `scripts/make-gate3-receipt.py` must **pass both paths** (today it passes neither).
8. §2's interface contract must declare the two parameters.

## Verified implementation (prototype, executed)

The corrected `verify_discriminating_report` and the new discriminator were prototyped in a disposable
rehearsal tree (`/tmp/g3v2/b2_fix.py`) and **executed**. The mandatory discriminator:

```python
def _naive_vs_lookup_discriminates(container_path: str):
    """On THESE bytes, `seconds x nominal FPS` must disagree with enumerated-PTS lookup."""
    m = parse_iso_bmff_timing(container_path)
    table = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
    nominal = 25
    naive_ms = m["duration_ts"] * 1000 // m["media_timescale"]
    naive_ordinal = naive_ms * nominal // 1000
    tick = table.covering_tick(naive_ms)
    correct_ordinal = table.ordinal_of(tick) if tick is not None else None
    ok = correct_ordinal is not None and naive_ordinal != correct_ordinal
    return ok, {"naive_ordinal": naive_ordinal, "correct_ordinal": correct_ordinal,
                "frame_count": len(table.ticks)}
```

and the corrected verification core:

```python
    if not control_path or not fixture_path:
        return False, errors + ["DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED"]
    try:
        mc = classify_container(control_path)
        mf = classify_container(fixture_path)
    except (OSError, ValueError) as exc:
        return False, errors + [f"DISCRIMINATING_MEASUREMENT_UNMEASURABLE: {exc}"]
    if mc["vfr"] != EXPECTED_CONTROL_VFR:  errors.append("MEASURED_CONTROL_IS_NOT_CFR")
    if mf["vfr"] != EXPECTED_FIXTURE_VFR:  errors.append("MEASURED_FIXTURE_IS_NOT_VFR")
    if control.get("vfr") != mc["vfr"]:
        errors.append("REPORTED_CONTROL_VFR_CONTRADICTS_MEASUREMENT")
    if fixture.get("vfr") != mf["vfr"]:
        errors.append("REPORTED_FIXTURE_VFR_CONTRADICTS_MEASUREMENT")
    if control.get("source_bytes_sha256") != mc["source_bytes_sha256"]:
        errors.append("CONTROL_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES")
    if fixture.get("source_bytes_sha256") != mf["source_bytes_sha256"]:
        errors.append("FIXTURE_EVIDENCE_DIGEST_DISAGREES_WITH_MEASURED_BYTES")
    disc_ok, detail = _naive_vs_lookup_discriminates(fixture_path)
    if not disc_ok:
        errors.append(f"FIXTURE_IS_NOT_DISCRIMINATING: {detail}")
```

## Proof — the attack that defeated the frozen version now fails

Executed results (`/tmp/g3v2/b2_fix.py`):

| # | Probe | Result |
| --- | --- | --- |
| 1 | honest chain | **claimable** |
| 2 | **ASSERT the expected values over wrong bytes** (the frozen version's defeat) | **REJECTED** |
| 3 | that asserted report cannot make the receipt claimable | **REJECTED** |
| 4 | paths absent | **fails closed** (`DISCRIMINATING_MEASUREMENT_PATHS_REQUIRED`) |
| 5 | honestly written report still verifies against real bytes | `(True, [])` |
| 6 | hand-written report with invented digests | **REJECTED** |
| 7 | the real `vfr_nonuniform` fixture IS discriminating | **true** — so the new mandatory check is satisfiable, not vacuous |

Probe 7 matters as much as probe 2: a mandatory check that no fixture could ever satisfy would be a
different defect. The plan's own fixture does satisfy it.

## Mandatory probes for the next generation

The certification wave for the repaired plan **must** include, and must not substitute weaker variants:

1. `verify_discriminating_report` with **only** the `vfr` strings tampered (digests left real and
   untouched) → must FAIL. *This is the exact probe that exposed the frozen version.*
2. A report asserting the **expected** classifications over bytes that do not exhibit them → must FAIL.
3. A hand-written report whose digests match no on-disk bytes → must FAIL, **with the production caller
   shape** (i.e. exercising the real `scripts/make-gate3-receipt.py` path, not a test-only call site).
4. Absent paths → must FAIL.
5. The honest chain → must remain claimable.
6. `fixture_is_discriminating` present in `REQUIRED_CHECKS` and PASS for the plan's real fixture.

**A wave that repeats the frozen generation's mistake will pass 1–4 vacuously.** The frozen matrix
tampered fields to values *deviating from* the expected constants — which the old code caught — and never
tried asserting the expected values over wrong evidence. Any future adversarial lane must be instructed
to attempt the *latter*, and the main controller must reproduce it directly rather than trusting the lane.

## Material findings to close in the same generation

| # | Finding | Fix |
| --- | --- | --- |
| M-8-res | `validate_candidate` returns `ADMITTED` for A.1-invalid adjacent fields (`invocation_provenance.method_kind`, string `start`/`end`, `evidence_assertion_refs` item types, `provider_status=None`) | validate the normalized record against the real A.1 schema before returning ADMITTED, or enforce each constrained field's type/enum explicitly |
| Task-6-block | Task 6's two T7 deviation tests sit in an unlabelled, class-indented block; a literal append compiles and silently runs 5 tests where Step 4 claims 7 | label the block with its target path and state "insert into `TestVfr`" |
| §2-drift | `ingress.DISPOSITIONS` declared but nonexistent; `build_receipt`'s container paths undeclared | implement or remove `DISPOSITIONS`; declare the two parameters |
| M-A | Task 29 asserts `git check-ignore media/probe.bin` but the plan never instructs creating `.gitignore` | add the `.gitignore` creation step to Task 1 or Task 29 |
| M-B | `docs/gate3/run-manifest.json` written but never `git add`ed by Task 38 | add it to Task 38's staging command |
| M-6-res | measurement `stream_index` never cross-checked at the receipt | require `measurement["stream_index"] == attestation` measured stream at the receipt |

## Explicit non-claims

This document repairs nothing. It records a **verified design** and the probes that must gate it. The
plan bytes are unchanged, `G3_PLAN_EXECUTION_SHA` remains unbound, no implementation has begun, and
Gate-3 maturity remains `M1_CONTRACTED`.

---

# Material findings — CONFIRMED by main-controller reproduction

All six were re-derived independently (script `/tmp/g3v2/verify_materials.py`), using the plan's **own**
admissible `BASE` fixture extracted from Task 15's test module. Lane reports are no longer the only
evidence for any of them.

Two of my own checks were imprecise on the first pass and were corrected rather than accepted:
`DISPOSITIONS` looked "defined" until I noticed the single occurrence sits in the §2 contract listing
(before Task 1 at L319), so no code block implements it; and my first M-8 base was itself invalid
(A.1 requires `start`, `end`, `endpoint_semantics`, `producer_kind`, `invocation_ref`, `uncertainty`,
`observation_group_key`, `binding_eligible`), which made those cases inconclusive until I switched to the
plan's own fixture. The corrected run reproduced everything.

| # | Status | Main-controller evidence |
| --- | --- | --- |
| **M-8-res** | **CONFIRMED** | Baseline `ADMITTED` and A.1-valid. Then, against the plan's own BASE: `invocation_provenance.method_kind='bogus'` → ADMITTED but `not in enum ['deterministic','model_scored','human_judged']`; `provider_status=None` → ADMITTED but not in enum; `invocation_provenance={}` → ADMITTED but `missing required 'method_kind'`/`'tool'`; `evidence_assertion_refs=[1,2]` → ADMITTED but `expected string, got int`; `start='1' end='5'` → ADMITTED but `expected integer, got str`; **`config_digest=123` raises `TypeError` instead of rejecting or downgrading**. `validate_candidate` never validates its own output against A.1 |
| **Task-6-block** | **CONFIRMED** | The T7 deviation tests at L953 are preceded only by ```` ```python ```` — no path label, no insertion instruction |
| **§2-drift** | **CONFIRMED** (both parts) | `DISPOSITIONS` occurs exactly once in the whole plan (L174, in the §2 listing before Task 1 at L319) and in no code block → `AttributeError` at runtime. `control_container_path=` / `fixture_container_path=` appear at **zero** call sites — the digest-binding branch is dead in production |
| **M-A** | **CONFIRMED** | `.gitignore` is mentioned exactly once (L4958, inside Task 29's test assertion) with **no** create/write instruction anywhere |
| **M-B** | **CONFIRMED** | No `git add` line anywhere matches `run-manifest`, yet the runner writes `docs/gate3/run-manifest.json` |
| **M-6-res** | **CONFIRMED** | A persisted measurement declaring `stream_index=7` while the verifier measured stream **0** is still `m3_would_be_claimable=True`, `m3_blocked_by=None`. The measurement's stream is never cross-checked against the attestation's |

## Sharpened M-8 fix

Because `validate_candidate` never validates its own output, the general fix is to validate the
normalized record against the real A.1 schema **before** returning `ADMITTED` (and to reject/downgrade on
failure), rather than enumerating constrained fields one at a time — which is how the three named enums
were closed while the adjacent ones were missed. `config_digest=123` must produce a rejection or
downgrade, never an uncaught `TypeError`.

## Confirmed package for the next generation

The next authorized generation therefore has a fully reproduced target set:

- **B2** — proven design, proven against the exact defeating attack (above).
- **M-8-res** — reproduced, with a general fix direction rather than another enumeration.
- **Task-6-block, §2-drift, M-A, M-B, M-6-res** — each reproduced with a mechanical fix.

No plan byte was modified in producing any of this. `G3_PLAN_EXECUTION_SHA` remains unbound and Gate-3
maturity remains `M1_CONTRACTED`.

---

# Correction: the "validate against A.1" fix is NOT implementable at Task 15

The sharpened M-8 fix above said to validate the normalized record against the real A.1 schema before
returning `ADMITTED`. **That is wrong as stated**, and it is corrected here rather than left for the next
generation to discover mid-implementation.

Verified from the plan's own ordering:

- **Task 15** (`src/gate3/ingress.py`, L2055) comes **before**
- **Task 26** (`schemas/gate3/*.json`, L4456),

and the entire Task 15 section never references `schemas/gate3`. So at the moment `ingress.py` is created
the A.1 schema file **does not exist**; a schema-loading fix would introduce exactly the kind of
cross-task import dependency that ruling R-15 already had to special-case for `container.py` → Task 30.
Adding a second such exception to fix a *material* finding would be a poor trade.

## Dependency-safe M-8 fix

Split it along the existing task boundary:

1. **Task 15 (`ingress.py`) — no schema dependency.** Extend `reject_predicate` / `_downgrade_predicate`
   to enforce the constrained fields **explicitly**, by type and closed vocabulary, in the same style as
   the three enums that were already closed. At minimum: `invocation_provenance` must be an object
   carrying `method_kind` (enum `deterministic|model_scored|human_judged`), `tool`, `derivation`,
   `config_digest` (all strings); `start`/`end` integers; `evidence_assertion_refs` a list of strings;
   `provider_status` rejected when present-but-None; and `config_digest=123` must produce a rejection or
   downgrade, never an uncaught `TypeError`.
2. **Task 26 (Appendix A.13) — where the schema legitimately exists.** Add conformance tests asserting
   that `validate_candidate`'s output validates against the real A.1 schema for a battery of
   representative inputs, **including the six negative mutations reproduced above**. This is the layer
   that catches future drift, and it is the same "producer must not emit a record its own schema rejects"
   discipline already applied to A.3/A.6/A.8.

The general lesson: the reason M-8 was only partially closed is that the fix enumerated three fields
instead of covering the class. The reason "just validate against the schema" is not the answer is that
the plan's task ordering does not permit it. The fix is **exhaustive explicit enforcement at the
producer plus schema-anchored conformance at the layer that owns the schema**.

---

# M-8 fix — PROTOTYPED AND PROVEN

The dependency-safe M-8 fix was prototyped in a disposable tree (`/tmp/g3v2/m8_fix.py`; the plan was
not touched) by adding explicit enforcement of the remaining constrained A.1 fields to
`reject_predicate`, with **no** schema load:

- `invocation_provenance`, when present, must be an object whose `method_kind` is in
  `deterministic|model_scored|human_judged` and whose `tool` / `derivation` / `config_digest` are
  non-empty strings;
- `start` / `end` must be integers;
- `evidence_assertion_refs` items must be strings;
- `provider_status`, when present, must not be null;
- top-level `config_digest`, when present, must be a string.

Executed results:

| Probe | Result |
| --- | --- |
| honest baseline (the plan's own `BASE`) | still `ADMITTED`, still A.1-valid — no false rejection |
| `invocation_provenance.method_kind='bogus'` | no longer ADMITTED-but-A.1-invalid |
| `provider_status=None` | no longer ADMITTED-but-A.1-invalid |
| `invocation_provenance={}` | no longer ADMITTED-but-A.1-invalid |
| `evidence_assertion_refs=[1,2]` | no longer ADMITTED-but-A.1-invalid |
| `start='1'` / `end='5'` | no longer ADMITTED-but-A.1-invalid |
| `config_digest=123` | no longer ADMITTED-but-A.1-invalid, and no longer raises `TypeError` |

The baseline row matters as much as the rest: a fix that rejected honest input would relocate the defect
rather than close it.

# Package status

| Item | Status |
| --- | --- |
| **B2** (blocking) | design **proven** against the exact defeating attack |
| **M-8-res** | **reproduced** and fix **proven** |
| Task-6-block | reproduced; mechanical label fix |
| §2-drift | reproduced (both parts); mechanical fix |
| M-A | reproduced; mechanical fix (declare the `.gitignore` step) |
| M-B | reproduced; mechanical fix (stage `run-manifest.json`) |
| M-6-res | reproduced; mechanical fix (cross-check measurement stream at the receipt) |

**All authorized non-repair work in this task is now exhausted.** What remains requires a human
authorization to open the next repair generation. No plan byte was modified; `G3_PLAN_EXECUTION_SHA`
remains unbound; implementation has not begun; Gate-3 maturity remains `M1_CONTRACTED`.
