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
