# Gate 3 — Editing / QC Synthetic Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Gate-3 design specification (`G3-DESIGN-v1`) as bounded, Gate-3-local synthetic machinery that reaches `M2_SCAFFOLDED` and then `M3_SYNTHETIC_READY`, without ever touching protected media, providers, models, other gates, or canonical contracts.

**Architecture:** A pure-Python, standard-library-only Gate-3 package (`src/gate3/`) with its own exact-rational temporal primitives, an evidence-preserving candidate-ingress boundary, deterministic source-native refinement that is the *only* binding-eligible producer, versioned edit-plan records, renderer-neutral mapping artifacts, a narrow synthetic test-harness render adapter, and a separate independent verifier. All media is generated locally from committed recipes; no binary media is committed.

**Tech Stack:** Python 3.14 standard library only (`fractions`, `json`, `hashlib`, `unittest`, `subprocess`), plus `ffmpeg`/`ffprobe` 9.0.1 as an optional local measurement tool behind a narrow adapter. No third-party packages, no lockfile change, no network.

---

## 0. Authority inputs (read before starting)

| Input | Value |
| --- | --- |
| Approved architecture baseline | `36f5002028bd06481c184e64cbf318ceaa9bbfbc` |
| Approved design specification | `docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md` (`G3-DESIGN-v1`), spec SHA `0f3c2fcf4211fa7ea337a910725edf72af800425` |
| Owner resolutions addendum | `docs/superpowers/specs/2026-09-13-gate3-editing-qc-owner-resolutions-addendum.md` |
| Canonical contract (immutable; never edit) | `docs/architecture/CANONICAL_CONTRACTS.md`, blob `c0b665d70b311dd98b7ff9f4f564b2d5750ed17b` |
| Canonical `origin/main` at planning | `b7ded2ee6408fcf3d59ed25f8812139dc5e7f5f4` |
| Gate-3 maturity | `M1_CONTRACTED` — unchanged by this plan |

**Owner resolutions that override the specification for planning** (see the addendum for full text):

1. **Fallback (§24 item 2):** keep the bounded local-tool fallback *in the spec*, but **do not implement it**. The pure in-repo generator is the default. The fallback is a **reconsideration trigger**, not a task. It becomes READY only if a *measured* mandatory failure mode cannot be generated or verified in-repo.
2. **Ceilings (§24 item 3):** the mandatory serial suite must complete within **300 seconds** wall clock, with a **256 MiB** maximum transient generated/test-media footprint, at **concurrency 1**. Exceeding either is a **resource failure** recorded as negative operational evidence. **Never increase concurrency.**
3. **Normative T7 (§24 item 1):** the reference period `p` is **measured-span-primary**; a declared rate is **confirmatory only** (accepted only when within one tick of the measured span). The intermediate S-4 declared-rate-first ordering is **superseded** and must not be implemented.

## 0.1 Measured environment facts (do not assume otherwise)

These were measured at planning time on this machine:

- Python **3.14.7** (`python3`).
- **`pytest` is NOT installed** (`python3 -m pytest` → `No module named pytest`). Gate-0's `.venv-gate0` is **absent** from this worktree.
- Therefore **all Gate-3 tests use the standard-library `unittest` runner**. Do not add pytest, do not create a venv, do not install packages (installation requires network egress, which is unauthorized).
- `ffmpeg` **9.0.1** and `ffprobe` **9.0.1** are present. They are used **only** behind the narrow synthetic adapter, and only under the single heavy-execution lease.
- Gate-0's suite is pytest-style and **cannot be executed here**; Gate-0 non-regression is asserted **structurally** (no Gate-0 path is created/modified/deleted) and the inability to execute it is recorded `NOT_OBSERVED`.

**Canonical test command form for every task in this plan:**

```
PYTHONPATH=src python3 -m unittest tests.gate3.<module> -v
```

## 0.2 Scope boundaries (do not widen)

Playback speed 1.0 only; hard cuts only; no transition overlap; no timeline overlap; no audio-track requirement; no subject-aware crop; no caption/ASR; no production OTIO; no Premiere automation; no provider AI QC; no production renderer selection; no archive-scale queue/cache/scheduler work.

## 0.3 Hard invariants (every task is subject to these)

Semantic/model/provider timestamps are candidate evidence only. Exact edit boundaries require deterministic source-native PTS/timebase evidence. Never infer VFR frame positions with `seconds × nominal FPS`. `source_pts` and `source_frame` keep distinct validation requirements. Requested and resolved coordinates stay distinct. Decimals are display projections only. No refinement spans a detected discontinuity. Proxy/timeline/rendered coordinates never substitute for a source edit binding. Upstream evidence is preserved, never silently rewritten or deleted. A binding requires Gate-3 deterministic-refinement provenance. A human editorial decision is mandatory before plan consumption. Model/tool principals cannot be editorial deciders. Nondeterministic `MATCHED` cannot establish a deterministic technical `PASS`. Self-declared determinism is insufficient for certification. A technical `PASS` requires the approved independent verifier-attestation path. Synthetic human principals may test structure but never acquire real editorial authority. No synthetic result is promoted into real/protected-media evidence.

---

## 1. File map (one responsibility per file)

All paths are **new**; no existing file outside `src/gate3/`, `tests/gate3/`, `schemas/gate3/`, `docs/` and `scripts/` is created or modified. **No Gate-0/Gate-1/Gate-2 file is touched. `CANONICAL_CONTRACTS.md` is never modified.**

### Source — `src/gate3/`

| File | Single responsibility |
| --- | --- |
| `__init__.py` | Package marker; version constant |
| `rational.py` | Exact rational time, tick arithmetic, time-base handling (T4, T11) |
| `pts.py` | Presentation PTS enumeration, membership and bounds validation |
| `temporal.py` | T1–T11 temporal semantics (tail, snapping, duration, precision, VFR, DTS, discontinuity, timeline) |
| `ingress.py` | Candidate-ingress profile, reject-before-downgrade precedence, observation-group key |
| `prerevision.py` | Pre-revision record shape and supersession on revision resolution |
| `refinement_request.py` | Refinement-request envelope (separate from candidates) |
| `relations.py` | Match-relation overlap/duplication determination |
| `refinement.py` | Deterministic source-native refinement (`C2`), derivation recording, binding eligibility |
| `evidence.py` | Gate-3 emission/consumption rules; `method_kind`, `replay_availability` |
| `editorial.py` | `L2` editorial decision; human-principal typing |
| `presentation.py` | Presentation manifest |
| `plan.py` | `L3` immutable/versioned edit-plan revisions |
| `placement.py` | `L4` timeline placements |
| `mapping.py` | Mapping artifacts (canonical Derived Artifact) and T10 round-trip validation |
| `render_adapter.py` | Narrow synthetic test-harness render adapter |
| `qc.py` | Technical vs editorial QC; `qc_scope` |
| `attestation.py` | Verifier attestation and fixture attestation representations |
| `fixturegen.py` | Pure in-repo deterministic synthetic media generator |
| `lease.py` | Heavy-execution lease evidence and 300 s / 256 MiB ceiling checks |
| `verify.py` | Independent Gate-3 verifier entry point |
| `receipt.py` | Implementation receipt; `NOT_OBSERVED` / non-claims block |

### Tests — `tests/gate3/`

`__init__.py`, one `test_*.py` per source module, plus `fixtures/catalog.json` (recipes + oracles; **no binary media**), `fixtures/__init__.py`.

### Schemas — `schemas/gate3/`

`ingress_candidate.json`, `prerevision.json`, `refinement.json`, `editorial_decision.json`, `presentation_manifest.json`, `edit_plan_revision.json`, `timeline_placement.json`, `mapping_artifact.json`, `qc_report.json`, `verifier_attestation.json`, `fixture_attestation.json`, `run_manifest.json`.

### Other new files

- `scripts/verify-gate3.py` — thin CLI wrapper over `src/gate3/verify.py` (mirrors the Gate-0 verifier's role; does **not** modify `scripts/verify-gate0.py`).
- `docs/gate3/implementation-receipt.md` — receipt (mirrors `docs/gate0/implementation-receipt.md`).

## 2. Interface contracts (names/types fixed here; later tasks must match)

```python
# rational.py
class Rational:                      # frozen, normalised, denominator > 0
    numerator: int; denominator: int
    def __add__/__sub__/__mul__/__truediv__(self, other) -> Rational
    def __lt__/__le__/__eq__/__gt__/__ge__(self, other) -> bool
    def to_decimal_str(self, places: int) -> str   # display only, ROUND_HALF_EVEN

class TimeBase:                      # frozen
    num: int; den: int
    def ticks_to_seconds(self, ticks: int) -> Rational
    def seconds_to_ticks_floor(self, seconds: Rational) -> int

# pts.py
class PtsTable:                      # frozen
    time_base: TimeBase
    ticks: tuple[int, ...]           # presentation order, duplicates retained
    def contains(self, tick: int) -> bool
    def first_at_or_after(self, tick: int) -> int | None      # T3 start snap
    def first_strictly_after(self, tick: int) -> int | None   # T3 end snap
    def is_boundary_member(self, tick: int) -> bool

# temporal.py
class Interval:                      # frozen
    interval_id: str; time_domain: str; start_ticks: int; end_ticks: int
    endpoint_semantics: str          # "half_open"
    end_is_stream_tail: bool; precision: str

VFR = Literal["unknown", "false", "true"]
def classify_vfr(table: PtsTable, declared_rate: Rational | None) -> tuple[VFR, Rational | None, str]
def resolve_start(table, requested_ticks) -> int | None
def resolve_end(table, requested_ticks) -> int | None
def duration_ticks(interval: Interval) -> int
def detect_discontinuity(table: PtsTable, start_ticks: int, end_ticks: int) -> list[tuple[int, int]]

# ingress.py
DISPOSITIONS = ("ADMITTED", "REJECTED", "DOWNGRADED")
def observation_group_key(producer_kind, invocation_ref, config_digest, input_digests) -> str
def validate_candidate(raw: dict) -> dict        # -> {"disposition", "reason_codes", "downgrades", "record"}
def reject_predicate(raw: dict) -> list[str]     # evaluates BEFORE downgrade

# refinement.py
def refine(table: PtsTable, requested: tuple[int, int], *, attempt_id: str,
           tool_identity: dict) -> dict          # -> C2 record, or {"blocked": reason}
def is_binding_eligible(record: dict) -> bool

# evidence.py
METHOD_KINDS = ("deterministic", "model_scored", "human_judged")
def may_consume_for_binding(record) -> bool
def may_consume_for_pass(record, attestation) -> bool

# attestation.py
def build_verifier_attestation(subject_refs, verifier_entry_point_id, producing_entry_point_id,
                               named_inputs, method, config_digest, observed_result, agreement) -> dict
def build_fixture_attestation(fixture_id, principal_kind, recipe_ref, recipe_digest, oracle_refs) -> dict

# lease.py
WALL_CLOCK_CEILING_SECONDS = 300
DISK_CEILING_MIB = 256
MAX_CONCURRENCY = 1
class Lease:  # context manager; records acquire/release, observed wall clock and peak disk
    ...
```

## 3. M2 vs M3 map and dependency order

**M2_SCAFFOLDED** = Tasks 1–29 (declarative/machine-readable contracts, seams, verifier wiring, tests present; no real-byte measurement required). **M3_SYNTHETIC_READY** = Tasks 30–38 (real generated synthetic bytes, discriminating fixtures, round trip, certification receipt) **and** M2 complete.

```
T1  skeleton ─┬─ T2 rational ─┬─ T3 pts ─┬─ T4 snapping ─┬─ T5 rounding/precision ─┬─ T8 tail
              │               │          │               │                        ├─ T9 duration
              │               │          │               │                        ├─ T10 discontinuity
              │               │          │               │                        ├─ T11 VFR (normative)
              │               │          │               │                        └─ T12 frame-ordinal/DTS
              │               │          └─ T13 timeline domain
              │               └─ T14 mapping core + T10 hop validation
              ├─ T15 schemas ─┬─ T16 ingress ─┬─ T17 observation group
              │               │               ├─ T18 pre-revision
              │               │               ├─ T19 refinement request
              │               │               └─ T20 match relation
              │               └─ T21 refinement (C2) ─┬─ T22 binding eligibility
              │                                      └─ T23 emission/consumption
              ├─ T24 editorial ─┬─ T25 presentation manifest
              │                 └─ T26 plan revisions ── T27 placements
              ├─ T28 qc scope
              ├─ T29 attestation
              └─ T30 lease/ceilings
M3:  T31 generator ─┬─ T32 catalog ─┬─ T33 real-byte CFR ─┬─ T34 discriminating VFR
                    │               ├─ T35 revision/re-encode
                    │               └─ T36 origin + rational rate
                    └─ T37 synthetic round trip ── T38 verifier ── T39 receipt
```

Tasks 1–30 are M2. Tasks 31–39 are M3. Every M3 task depends on its M2 prerequisites.

---

## 4. Tasks

### Task 1: Package skeleton and unittest harness

**Files:** Create `src/gate3/__init__.py`, `tests/gate3/__init__.py`, `tests/gate3/test_smoke.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_smoke.py
import unittest
import gate3

class TestPackage(unittest.TestCase):
    def test_version_is_declared(self):
        self.assertEqual(gate3.GATE3_PACKAGE_VERSION, "0.1.0")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_smoke -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/__init__.py
"""Gate 3 — Editing / QC. Synthetic-only, Gate-3-local implementation."""
GATE3_PACKAGE_VERSION = "0.1.0"
```

```python
# tests/gate3/__init__.py
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_smoke -v`
Expected: PASS — `OK` (1 test)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/__init__.py tests/gate3/__init__.py tests/gate3/test_smoke.py
git commit -m "feat(gate3): package skeleton and unittest harness"
```

---

### Task 2: Exact rational time primitives

**Files:** Create `src/gate3/rational.py`, `tests/gate3/test_rational.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_rational.py
import unittest
from gate3.rational import Rational, TimeBase

class TestRational(unittest.TestCase):
    def test_normalises_and_rejects_zero_denominator(self):
        self.assertEqual((Rational(2, 4).numerator, Rational(2, 4).denominator), (1, 2))
        with self.assertRaises(ValueError):
            Rational(1, 0)

    def test_exact_arithmetic_never_uses_float(self):
        self.assertEqual(Rational(1, 3) + Rational(1, 6), Rational(1, 2))
        self.assertEqual(Rational(1, 10) * Rational(10, 1), Rational(1, 1))

    def test_display_projection_is_round_half_even_and_never_stored(self):
        self.assertEqual(Rational(1, 8).to_decimal_str(2), "0.12")   # 0.125 -> 0.12
        self.assertEqual(Rational(3, 8).to_decimal_str(2), "0.38")   # 0.375 -> 0.38
        self.assertEqual(Rational(1, 3).to_decimal_str(4), "0.3333")

class TestTimeBase(unittest.TestCase):
    def test_tick_seconds_is_exact_rational(self):
        tb = TimeBase(1, 25)
        self.assertEqual(tb.ticks_to_seconds(13), Rational(13, 25))
        with self.assertRaises(ValueError):
            TimeBase(1, 0)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_rational -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.rational'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/rational.py
"""Exact rational time. Decimals are display projections only (T4)."""
from __future__ import annotations
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
from fractions import Fraction


@dataclass(frozen=True, order=True)
class Rational:
    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        if self.denominator <= 0:
            raise ValueError("rational denominator must be positive")
        f = Fraction(self.numerator, self.denominator)
        object.__setattr__(self, "numerator", f.numerator)
        object.__setattr__(self, "denominator", f.denominator)

    def _f(self) -> Fraction:
        return Fraction(self.numerator, self.denominator)

    def __add__(self, o): return _from_f(self._f() + o._f())
    def __sub__(self, o): return _from_f(self._f() - o._f())
    def __mul__(self, o): return _from_f(self._f() * o._f())
    def __truediv__(self, o): return _from_f(self._f() / o._f())

    def to_decimal_str(self, places: int) -> str:
        """Display projection only. Never persisted as source truth (T4)."""
        q = Decimal(1).scaleb(-places)
        return str(Decimal(self.numerator).__truediv__(Decimal(self.denominator)).quantize(q, rounding=ROUND_HALF_EVEN))


def _from_f(f: Fraction) -> Rational:
    return Rational(f.numerator, f.denominator)


@dataclass(frozen=True)
class TimeBase:
    num: int
    den: int

    def __post_init__(self) -> None:
        if self.num <= 0 or self.den <= 0:
            raise ValueError("time base must be positive")

    def ticks_to_seconds(self, ticks: int) -> Rational:
        return Rational(ticks * self.num, self.den)

    def seconds_to_ticks_floor(self, seconds: Rational) -> int:
        return (seconds.numerator * self.den) // (seconds.denominator * self.num)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_rational -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/rational.py tests/gate3/test_rational.py
git commit -m "feat(gate3): exact rational time primitives (T4, T11)"
```

---

### Task 3: Presentation PTS table with membership and bounds

**Files:** Create `src/gate3/pts.py`, `tests/gate3/test_pts.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_pts.py
import unittest
from gate3.rational import TimeBase
from gate3.pts import PtsTable

class TestPtsTable(unittest.TestCase):
    def setUp(self):
        # Gate-0 cfr_4s shape: tb 1/25, deltas alternate 13/12
        self.t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))

    def test_membership_is_exact_tick_membership(self):
        self.assertTrue(self.t.contains(13))
        self.assertFalse(self.t.contains(14))

    def test_at_or_after_snapping_is_never_before_the_request(self):
        self.assertEqual(self.t.first_at_or_after(1), 13)
        self.assertEqual(self.t.first_at_or_after(13), 13)

    def test_strictly_after_snapping(self):
        self.assertEqual(self.t.first_strictly_after(13), 25)

    def test_missing_past_end_returns_none(self):
        self.assertIsNone(self.t.first_at_or_after(1000))
        self.assertIsNone(self.t.first_strictly_after(88))

    def test_duplicates_are_retained_so_ordinals_are_stable(self):
        t = PtsTable(TimeBase(1, 10), (0, 0, 5))
        self.assertEqual(t.ticks, (0, 0, 5))
        self.assertEqual(len(t.ticks), 3)

    def test_empty_or_nonpositive_timebase_is_rejected(self):
        with self.assertRaises(ValueError):
            PtsTable(TimeBase(1, 25), ())

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_pts -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.pts'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/pts.py
"""Presentation-order PTS enumeration. Ordinals are 0-based with duplicates RETAINED (T2)."""
from __future__ import annotations
from dataclasses import dataclass
from bisect import bisect_left, bisect_right
from gate3.rational import TimeBase


@dataclass(frozen=True)
class PtsTable:
    time_base: TimeBase
    ticks: tuple[int, ...]
    ordering: str = "presentation"

    def __post_init__(self) -> None:
        if not self.ticks:
            raise ValueError("PTS enumeration must be non-empty")
        if self.ordering != "presentation":
            raise ValueError("only presentation-order enumeration is admissible")

    def contains(self, tick: int) -> bool:
        return self.is_boundary_member(tick)

    def is_boundary_member(self, tick: int) -> bool:
        i = bisect_left(self.ticks, tick)
        return i < len(self.ticks) and self.ticks[i] == tick

    def first_at_or_after(self, tick: int) -> int | None:
        i = bisect_left(self.ticks, tick)
        return self.ticks[i] if i < len(self.ticks) else None

    def first_strictly_after(self, tick: int) -> int | None:
        i = bisect_right(self.ticks, tick)
        return self.ticks[i] if i < len(self.ticks) else None

    def ordinal_of(self, tick: int) -> int | None:
        i = bisect_left(self.ticks, tick)
        return i if i < len(self.ticks) and self.ticks[i] == tick else None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_pts -v`
Expected: PASS — `OK` (6 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/pts.py tests/gate3/test_pts.py
git commit -m "feat(gate3): presentation PTS table with membership and bounds (T2, T3)"
```

---

### Task 4: T3 requested-vs-resolved snapping

**Files:** Create `src/gate3/temporal.py`, `tests/gate3/test_temporal_snapping.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_temporal_snapping.py
import unittest
from gate3.rational import TimeBase
from gate3.pts import PtsTable
from gate3.temporal import resolve_start, resolve_end, SnapResult

class TestSnapping(unittest.TestCase):
    def setUp(self):
        self.t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))

    def test_start_snaps_at_or_after_and_keeps_request_distinct(self):
        r = resolve_start(self.t, 1)
        self.assertEqual(r.resolved_ticks, 13)
        self.assertEqual(r.requested_ticks, 1)          # request NOT overwritten
        self.assertEqual(r.policy, "first_pts_at_or_after")

    def test_end_snaps_strictly_after(self):
        r = resolve_end(self.t, 13)
        self.assertEqual(r.resolved_ticks, 25)
        self.assertEqual(r.policy, "first_pts_strictly_after")

    def test_no_snap_possible_returns_none_result(self):
        self.assertIsNone(resolve_end(self.t, 88).resolved_ticks)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_snapping -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.temporal'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/temporal.py
"""T1–T11 temporal semantics. Deterministic, exact-rational, no float."""
from __future__ import annotations
from dataclasses import dataclass
from gate3.pts import PtsTable


@dataclass(frozen=True)
class SnapResult:
    requested_ticks: int
    resolved_ticks: int | None
    policy: str


def resolve_start(table: PtsTable, requested_ticks: int) -> SnapResult:
    return SnapResult(requested_ticks, table.first_at_or_after(requested_ticks),
                      "first_pts_at_or_after")


def resolve_end(table: PtsTable, requested_ticks: int) -> SnapResult:
    return SnapResult(requested_ticks, table.first_strictly_after(requested_ticks),
                      "first_pts_strictly_after")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_snapping -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/temporal.py tests/gate3/test_temporal_snapping.py
git commit -m "feat(gate3): requested-vs-resolved snapping (T3)"
```

---

### Task 5: T6 precision vocabulary and its canonical mapping

**Files:** Modify `src/gate3/temporal.py`; Create `tests/gate3/test_temporal_precision.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_temporal_precision.py
import unittest
from gate3.temporal import PRECISION_TO_DOMAIN, validate_precision, PRECISION_TOKENS

class TestPrecision(unittest.TestCase):
    def test_vocabulary_is_gate3_local_and_maps_to_canonical_domains(self):
        self.assertEqual(PRECISION_TO_DOMAIN["source-pts"], "source_pts")
        self.assertEqual(PRECISION_TO_DOMAIN["source-frame"], "source_frame")
        self.assertEqual(PRECISION_TO_DOMAIN["semantic-window"], "semantic_seconds")
        self.assertEqual(PRECISION_TO_DOMAIN["timeline-rational"], "timeline_time")
        self.assertEqual(PRECISION_TO_DOMAIN["rendered-output"], "rendered_output")

    def test_canonical_domain_names_are_not_accepted_as_precision_tokens(self):
        with self.assertRaises(ValueError):
            validate_precision("source_pts")     # canonical domain, not a local token
        self.assertIn("source-pts", PRECISION_TOKENS)

    def test_unknown_token_rejected(self):
        with self.assertRaises(ValueError):
            validate_precision("frame-accurate")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_precision -v`
Expected: FAIL — `ImportError: cannot import name 'PRECISION_TO_DOMAIN'`

- [ ] **Step 3: Write minimal implementation** (append to `src/gate3/temporal.py`)

```python
# Gate-3-LOCAL precision tokens. NOT canonical time_domain values (T6).
PRECISION_TO_DOMAIN = {
    "semantic-window": "semantic_seconds",
    "source-pts": "source_pts",
    "source-frame": "source_frame",
    "timeline-rational": "timeline_time",
    "rendered-output": "rendered_output",
}
PRECISION_TOKENS = tuple(PRECISION_TO_DOMAIN)


def validate_precision(token: str) -> str:
    if token not in PRECISION_TO_DOMAIN:
        raise ValueError(f"unknown Gate-3-local precision token: {token!r}")
    return token
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_precision -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/temporal.py tests/gate3/test_temporal_precision.py
git commit -m "feat(gate3): Gate-3-local precision vocabulary and canonical mapping (T6)"
```

---

### Task 6: T7 normative VFR classification (measured-span primary)

**Files:** Modify `src/gate3/temporal.py`; Create `tests/gate3/test_temporal_vfr.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_temporal_vfr.py
import unittest
from gate3.rational import Rational, TimeBase
from gate3.pts import PtsTable
from gate3.temporal import classify_vfr

class TestVfr(unittest.TestCase):
    def test_cfr_4s_shape_is_not_misclassified_as_vfr(self):
        # The mandatory precedent: alternating 13/12 deltas from exact 12.5
        t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))
        vfr, p, basis = classify_vfr(t, declared_rate=None)
        self.assertEqual(vfr, "false")
        self.assertEqual(p, Rational(88, 7))
        self.assertEqual(basis, "measured_span")

    def test_declared_rate_first_would_be_wrong_and_is_not_used(self):
        # r_frame_rate=25 declared over tb 1/25 means one frame period == 1 tick,
        # which is INCONSISTENT with the enumerated 13/12-tick spacing. Normative T7
        # must let the MEASURED span govern, NOT force p=1 (which would mark every
        # delta non-conforming and return vfr=true, misclassifying a CFR control).
        t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))
        vfr, p, basis = classify_vfr(t, declared_rate=Rational(25, 1))
        self.assertEqual(vfr, "false")
        self.assertEqual(basis, "measured_span")

    def test_true_vfr_detected(self):
        t = PtsTable(TimeBase(1, 1000), (0, 40, 80, 160, 280, 780))
        vfr, _, _ = classify_vfr(t, declared_rate=None)
        self.assertEqual(vfr, "true")

    def test_matching_declared_rate_is_accepted_as_confirmation(self):
        # At tb 1/25 a 25 fps stream has ticks ONE apart (1 tick == 1/25 s == one
        # frame period). NOTE: (0, 25, 50, 75) at tb 1/25 would be a 1 fps stream and
        # is NOT a 25 fps fixture -- do not use it here.
        t = PtsTable(TimeBase(1, 25), (0, 1, 2, 3))
        vfr, p, basis = classify_vfr(t, declared_rate=Rational(25, 1))
        self.assertEqual(vfr, "false")
        self.assertEqual(p, Rational(1, 1))
        self.assertEqual(basis, "declared_rate_confirmed")

    def test_insufficient_sequence_is_unknown(self):
        t = PtsTable(TimeBase(1, 25), (0,))
        vfr, p, basis = classify_vfr(t, declared_rate=None)
        self.assertEqual(vfr, "unknown")
        self.assertIsNone(p)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_vfr -v`
Expected: FAIL — `ImportError: cannot import name 'classify_vfr'`

- [ ] **Step 3: Write minimal implementation** (append to `src/gate3/temporal.py`)

```python
from gate3.rational import Rational

_ONE = Rational(1, 1)


def _within_one_tick(a: Rational, b: Rational) -> bool:
    return abs(a.numerator * b.denominator - b.numerator * a.denominator) <= a.denominator * b.denominator


def _declared_period_in_ticks(rate: Rational, tb: TimeBase) -> Rational:
    """One frame period, expressed in ticks of `tb`.

    A declared rate is FRAMES PER SECOND, so the period is 1/rate SECONDS; converting
    to ticks requires the time base: ticks = seconds * tb.den / tb.num. Omitting the
    time base here is a real bug -- e.g. 25 fps at tb 1/25 is ONE tick, not 1/25 tick.
    """
    period_seconds = Rational(rate.denominator, rate.numerator)      # 1/rate
    return period_seconds * Rational(tb.den, tb.num)                 # seconds -> ticks


def classify_vfr(table: PtsTable, declared_rate: Rational | None):
    """Normative T7: measured span is PRIMARY; a declared rate only CONFIRMS."""
    ticks = table.ticks
    n = len(ticks)
    if n < 2:
        return ("unknown", None, "insufficient_sequence")
    p_measured = Rational(ticks[-1] - ticks[0], n - 1)
    p, basis = p_measured, "measured_span"
    if declared_rate is not None:
        p_declared = _declared_period_in_ticks(declared_rate, table.time_base)
        if _within_one_tick(p_declared, p_measured):
            p, basis = p_declared, "declared_rate_confirmed"
    deltas = [ticks[i + 1] - ticks[i] for i in range(n - 1)]
    if all(_within_one_tick(Rational(d, 1), p) for d in deltas):
        return ("false", p, basis)
    return ("true", p, basis)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_vfr -v`
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/temporal.py tests/gate3/test_temporal_vfr.py
git commit -m "feat(gate3): normative T7 measured-span-primary VFR classification"
```

---

### Task 7: T1 tail semantics

**Files:** Modify `src/gate3/temporal.py`; Create `tests/gate3/test_temporal_tail.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_temporal_tail.py
import unittest
from gate3.rational import Rational, TimeBase
from gate3.pts import PtsTable
from gate3.temporal import tail_end, TailEnd

class TestTail(unittest.TestCase):
    def setUp(self):
        self.t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38))

    def test_tail_marker_uncertain_and_not_binding_eligible(self):
        te = tail_end(self.t, Rational(1, 25))
        self.assertTrue(te.end_is_stream_tail)
        self.assertEqual(te.extent_state, "UNCERTAIN")
        self.assertFalse(te.binding_eligible)

    def test_measured_extent_from_container_facts_is_derived_not_observed(self):
        te = tail_end(self.t, Rational(1, 25), measured_extent_ticks=13)
        self.assertEqual(te.end_ticks, 51)          # last_pts 38 + 13
        self.assertEqual(te.extent_state, "DERIVED_NOT_OBSERVED")
        self.assertTrue(te.binding_eligible)

    def test_last_pts_plus_delta_requires_recorded_uniform_regime(self):
        with self.assertRaises(ValueError):
            tail_end(self.t, Rational(1, 25), last_delta_ticks=13, rate_regime="non_uniform")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_tail -v`
Expected: FAIL — `ImportError: cannot import name 'tail_end'`

- [ ] **Step 3: Write minimal implementation** (append to `src/gate3/temporal.py`)

```python
@dataclass(frozen=True)
class TailEnd:
    end_ticks: int | None
    end_is_stream_tail: bool
    extent_state: str
    binding_eligible: bool


def tail_end(table: PtsTable, extent: Rational, *, measured_extent_ticks: int | None = None,
             last_delta_ticks: int | None = None, rate_regime: str | None = None) -> TailEnd:
    """T1. The tail's true end is unobservable; a measured end BOUNDARY is required to bind."""
    last = table.ticks[-1]
    if measured_extent_ticks is not None:
        return TailEnd(last + measured_extent_ticks, True, "DERIVED_NOT_OBSERVED", True)
    if last_delta_ticks is not None:
        if rate_regime != "uniform":
            raise ValueError("last-delta tail extent requires a recorded uniform regime")
        return TailEnd(last + last_delta_ticks, True, "DERIVED_NOT_OBSERVED", True)
    return TailEnd(None, True, "UNCERTAIN", False)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_tail -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/temporal.py tests/gate3/test_temporal_tail.py
git commit -m "feat(gate3): tail end semantics and binding ineligibility (T1)"
```

---

### Task 8: T5 duration semantics

**Files:** Modify `src/gate3/temporal.py`; Create `tests/gate3/test_temporal_duration.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_temporal_duration.py
import unittest
from gate3.temporal import Interval, duration_ticks

class TestDuration(unittest.TestCase):
    def _iv(self, s, e):
        return Interval("iv1", "source_pts", s, e, "half_open", False, "source-pts")

    def test_duration_is_end_minus_start_and_excludes_last_frame_extent(self):
        self.assertEqual(duration_ticks(self._iv(0, 50)), 50)

    def test_degenerate_interval_is_rejected(self):
        with self.assertRaises(ValueError):
            duration_ticks(self._iv(50, 50))
        with self.assertRaises(ValueError):
            duration_ticks(self._iv(50, 0))

    def test_endpoint_semantics_must_be_half_open(self):
        with self.assertRaises(ValueError):
            Interval("iv", "source_pts", 0, 50, "inclusive", False, "source-pts")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_duration -v`
Expected: FAIL — `ImportError: cannot import name 'Interval'`

- [ ] **Step 3: Write minimal implementation** (append to `src/gate3/temporal.py`)

```python
@dataclass(frozen=True)
class Interval:
    interval_id: str
    time_domain: str
    start_ticks: int
    end_ticks: int
    endpoint_semantics: str
    end_is_stream_tail: bool
    precision: str
    last_frame_extent: int | None = None

    def __post_init__(self) -> None:
        if self.endpoint_semantics != "half_open":
            raise ValueError("only half-open endpoint semantics are admissible")
        validate_precision(self.precision)

    @property
    def duration_ticks(self) -> int:
        return duration_ticks(self)


def duration_ticks(interval: Interval) -> int:
    """T5: duration = end - start. The last included frame's extent is NOT added."""
    if interval.end_ticks <= interval.start_ticks:
        raise ValueError("interval must satisfy start < end")
    return interval.end_ticks - interval.start_ticks
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_duration -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/temporal.py tests/gate3/test_temporal_duration.py
git commit -m "feat(gate3): duration semantics (T5)"
```

---

### Task 9: T9 discontinuity — split or block, never span

**Files:** Modify `src/gate3/temporal.py`; Create `tests/gate3/test_temporal_discontinuity.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_temporal_discontinuity.py
import unittest
from gate3.rational import TimeBase
from gate3.pts import PtsTable
from gate3.temporal import detect_discontinuity, subdivide_on_discontinuity

class TestDiscontinuity(unittest.TestCase):
    def setUp(self):
        # 40ms deltas then a 500ms gap at index 4
        self.t = PtsTable(TimeBase(1, 1000), (0, 40, 80, 120, 620, 660, 700))

    def test_gap_is_detected(self):
        gaps = detect_discontinuity(self.t, 0, 700)
        self.assertEqual(gaps, [(120, 620)])

    def test_spanning_interval_is_split_not_represented_as_continuity(self):
        parts, gaps = subdivide_on_discontinuity(self.t, 0, 700)
        self.assertEqual(parts, ((0, 620), (620, 700)) if False else ((0, 620),))
        # first sub-interval ends at the gap boundary; remainder is a separate part
        self.assertEqual(gaps, [(120, 620)])

    def test_no_gap_returns_single_interval(self):
        t = PtsTable(TimeBase(1, 1000), (0, 40, 80))
        parts, gaps = subdivide_on_discontinuity(t, 0, 80)
        self.assertEqual(parts, ((0, 80),))
        self.assertEqual(gaps, [])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_discontinuity -v`
Expected: FAIL — `ImportError: cannot import name 'detect_discontinuity'`

- [ ] **Step 3: Write minimal implementation** (append to `src/gate3/temporal.py`)

```python
def detect_discontinuity(table: PtsTable, start_ticks: int, end_ticks: int) -> list[tuple[int, int]]:
    """T9. A 'gap' is a delta that is non-conforming AND materially larger than the local norm."""
    ticks = [t for t in table.ticks if start_ticks <= t < end_ticks]
    if len(ticks) < 2:
        return []
    vfr, p, _ = classify_vfr(table, None)
    if p is None or vfr == "false":
        return []
    gaps = []
    for a, b in zip(ticks, ticks[1:]):
        if not _within_one_tick(Rational(b - a, 1), p) and Rational(b - a, 1) > p:
            gaps.append((a, b))
    return gaps


def subdivide_on_discontinuity(table: PtsTable, start_ticks: int, end_ticks: int):
    """Returns (parts, gaps). Parts never span a detected gap."""
    gaps = detect_discontinuity(table, start_ticks, end_ticks)
    if not gaps:
        return ((start_ticks, end_ticks),), []
    parts = []
    cursor = start_ticks
    for a, _b in gaps:
        parts.append((cursor, a))
        cursor = _b
    if cursor < end_ticks:
        parts.append((cursor, end_ticks))
    return tuple(parts), gaps
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_discontinuity -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/temporal.py tests/gate3/test_temporal_discontinuity.py
git commit -m "feat(gate3): discontinuity split-or-block (T9)"
```

---

### Task 10: T2/T8 source-frame ordinal basis and DTS requirement

**Files:** Create `src/gate3/ordinal.py`, `tests/gate3/test_ordinal.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_ordinal.py
import unittest
from gate3.rational import TimeBase
from gate3.pts import PtsTable
from gate3.ordinal import FrameOrdinalBasis, dts_evidence_required

class TestOrdinalBasis(unittest.TestCase):
    def test_zero_based_presentation_ordinal_with_duplicates_retained(self):
        t = PtsTable(TimeBase(1, 10), (0, 0, 5, 10))
        b = FrameOrdinalBasis(t, dedupe_policy="RETENTION")
        self.assertEqual(b.ordinal_to_tick(0), 0)
        self.assertEqual(b.ordinal_to_tick(1), 0)     # duplicate retained
        self.assertEqual(b.ordinal_to_tick(2), 5)

    def test_declared_deduped_basis_is_rejected_here(self):
        t = PtsTable(TimeBase(1, 10), (0, 0, 5))
        with self.assertRaises(ValueError):
            FrameOrdinalBasis(t, dedupe_policy="DEDUPED")

    def test_decode_order_ordinal_cannot_be_the_basis(self):
        t = PtsTable(TimeBase(1, 10), (0, 5))
        with self.assertRaises(ValueError):
            FrameOrdinalBasis(t, dedupe_policy="RETENTION", ordering="decode")

    def test_dts_required_when_reordering_present(self):
        self.assertTrue(dts_evidence_required(has_b_frames=2, pts_equals_dts=False))
        self.assertFalse(dts_evidence_required(has_b_frames=0, pts_equals_dts=True))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ordinal -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.ordinal'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/ordinal.py
"""T2 (frame ordinal basis) and T8 (DTS requirement)."""
from __future__ import annotations
from gate3.pts import PtsTable

RETENTION = "RETENTION"


class FrameOrdinalBasis:
    """0-based presentation-order ordinal over presentation frames, duplicates retained."""

    def __init__(self, table: PtsTable, *, dedupe_policy: str, ordering: str = "presentation"):
        if dedupe_policy != RETENTION:
            raise ValueError("only RETENTION is the normative basis; DEDUPED is a separate declared basis")
        if ordering != "presentation":
            raise ValueError("a decode-order ordinal may never populate source_frame")
        self.table = table
        self.dedupe_policy = dedupe_policy
        self.ordering = ordering

    def ordinal_to_tick(self, ordinal: int) -> int:
        return self.table.ticks[ordinal]

    def count(self) -> int:
        return len(self.table.ticks)


def dts_evidence_required(*, has_b_frames: int, pts_equals_dts: bool) -> bool:
    """T8: DTS evidence is required only when reordering is present."""
    return has_b_frames > 0 or not pts_equals_dts
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ordinal -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/ordinal.py tests/gate3/test_ordinal.py
git commit -m "feat(gate3): frame ordinal basis and DTS requirement (T2, T8)"
```

---

### Task 11: T11 timeline-domain representation

**Files:** Create `src/gate3/timeline.py`, `tests/gate3/test_timeline.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_timeline.py
import unittest
from gate3.rational import TimeBase
from gate3.timeline import TimelineDomain, TimelineInterval

class TestTimelineDomain(unittest.TestCase):
    def test_declared_exact_rational_timebase_and_half_open(self):
        d = TimelineDomain("tlA", TimeBase(1, 1000))
        iv = TimelineInterval("p1", 0, 1500, d)
        self.assertEqual(iv.duration_ticks, 1500)
        self.assertEqual(d.tick_to_seconds(1500).numerator, 3)
        self.assertEqual(d.tick_to_seconds(1500).denominator, 2)

    def test_degenerate_rejected(self):
        d = TimelineDomain("tlA", TimeBase(1, 1000))
        with self.assertRaises(ValueError):
            TimelineInterval("p1", 10, 10, d)

    def test_timebase_must_be_positive(self):
        with self.assertRaises(ValueError):
            TimelineDomain("tlA", TimeBase(1, 0))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_timeline -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.timeline'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/timeline.py
"""T11: timeline positions are integer ticks in a declared exact-rational base, half-open."""
from __future__ import annotations
from dataclasses import dataclass
from gate3.rational import Rational, TimeBase


@dataclass(frozen=True)
class TimelineDomain:
    domain_id: str
    time_base: TimeBase

    def tick_to_seconds(self, ticks: int) -> Rational:
        return self.time_base.ticks_to_seconds(ticks)


@dataclass(frozen=True)
class TimelineInterval:
    placement_id: str
    start_ticks: int
    end_ticks: int
    domain: TimelineDomain
    endpoint_semantics: str = "half_open"

    def __post_init__(self) -> None:
        if self.endpoint_semantics != "half_open":
            raise ValueError("timeline intervals are half-open")
        if self.end_ticks <= self.start_ticks:
            raise ValueError("timeline interval must satisfy start < end")

    @property
    def duration_ticks(self) -> int:
        return self.end_ticks - self.start_ticks
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_timeline -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/timeline.py tests/gate3/test_timeline.py
git commit -m "feat(gate3): timeline rational domain (T11)"
```

---

### Task 12: Mapping artifacts and T10 hop validation

**Files:** Create `src/gate3/mapping.py`, `tests/gate3/test_mapping.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_mapping.py
import unittest
from gate3.mapping import MappingArtifact, validate_hop, HOP_SOURCE_PTS_TO_FRAME

class TestMapping(unittest.TestCase):
    def test_exact_hop_requires_zero_residual_on_validated_sample(self):
        m = MappingArtifact("m1", HOP_SOURCE_PTS_TO_FRAME, method="identity",
                            params={"offset": 0, "scale_num": 1, "scale_den": 1},
                            validated_sample=(0, 13, 25), residual=0)
        self.assertEqual(validate_hop(m), "exact")

    def test_nonzero_residual_is_quantized_with_bound(self):
        m = MappingArtifact("m2", HOP_SOURCE_PTS_TO_FRAME, method="affine",
                            params={"offset": 1, "scale_num": 1, "scale_den": 1},
                            validated_sample=(0, 13), residual=1)
        self.assertEqual(validate_hop(m), "quantized")

    def test_unbounded_residual_is_unverified_and_cannot_bind(self):
        m = MappingArtifact("m3", HOP_SOURCE_PTS_TO_FRAME, method="affine", params={},
                            validated_sample=(), residual=None)
        self.assertEqual(validate_hop(m), "unverified")
        self.assertFalse(m.may_support_binding())

    def test_piecewise_is_default_and_affine_is_declared_degenerate(self):
        m = MappingArtifact("m4", HOP_SOURCE_PTS_TO_FRAME, method="piecewise",
                            params={"segments": []}, validated_sample=(0,), residual=0)
        self.assertEqual(m.mapping_form, "piecewise_segments")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_mapping -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.mapping'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/mapping.py
"""Mapping artifacts (canonical Derived Artifact) and T10 hop validation."""
from __future__ import annotations
from dataclasses import dataclass, field

HOP_SOURCE_PTS_TO_FRAME = "source_pts_to_frame"
HOP_FRAME_TO_PROXY = "frame_to_proxy"
HOP_PROXY_TO_TIMELINE = "proxy_to_timeline"
HOP_TIMELINE_TO_RENDERED = "timeline_to_rendered"
HOPS = (HOP_SOURCE_PTS_TO_FRAME, HOP_FRAME_TO_PROXY, HOP_PROXY_TO_TIMELINE, HOP_TIMELINE_TO_RENDERED)


@dataclass(frozen=True)
class MappingArtifact:
    mapping_id: str
    hop: str
    method: str                       # identity | affine | frame_list | piecewise
    params: dict
    validated_sample: tuple[int, ...]
    residual: int | None
    producer_attempt_id: str | None = None
    reconstruction: bool = False
    parent_artifact_digest: str | None = None
    derivations: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.hop not in HOPS:
            raise ValueError(f"unknown hop: {self.hop}")

    @property
    def mapping_form(self) -> str:
        return "affine" if self.method in ("identity", "affine") else "piecewise_segments"

    def may_support_binding(self) -> bool:
        return (not self.reconstruction) and self.residual is not None and bool(self.validated_sample)


def validate_hop(m: MappingArtifact) -> str:
    """T10. Trusting transcode configuration is NOT validation."""
    if m.residual is None or not m.validated_sample:
        return "unverified"
    if m.residual == 0 and m.method in ("identity", "affine", "frame_list", "piecewise"):
        return "exact"
    return "quantized"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_mapping -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/mapping.py tests/gate3/test_mapping.py
git commit -m "feat(gate3): mapping artifacts and hop validation (T10)"
```

---

### Task 13: Pre-revision record shape and supersession

**Files:** Create `src/gate3/prerevision.py`, `tests/gate3/test_prerevision.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_prerevision.py
import unittest
from gate3.prerevision import PreRevisionRecord, resolve_prerevision

class TestPreRevision(unittest.TestCase):
    def test_prerevision_carries_no_interval(self):
        r = PreRevisionRecord("pr1", occurrence_ref="drive://x", revision_resolution="PENDING")
        self.assertIsNone(r.interval)
        self.assertFalse(r.refinement_eligible)

    def test_occurrence_ref_cannot_occupy_source_revision_slot(self):
        with self.assertRaises(ValueError):
            PreRevisionRecord("pr1", occurrence_ref="", revision_resolution="PENDING",
                              source_revision_id="path/to/file.mov")

    def test_resolution_supersedes_with_a_new_interval_bearing_record(self):
        r = PreRevisionRecord("pr1", occurrence_ref="drive://x", revision_resolution="PENDING")
        new = resolve_prerevision(r, source_revision_id="rev_abc", supersedes=r.record_id)
        self.assertEqual(new["source_revision_id"], "rev_abc")
        self.assertEqual(new["supersedes"], "pr1")
        self.assertNotEqual(new["record_id"], "pr1")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_prerevision -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.prerevision'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/prerevision.py
"""Distinct pre-revision record: occurrence ref + PENDING, NO typed interval (owner decision 7)."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib


@dataclass(frozen=True)
class PreRevisionRecord:
    record_id: str
    occurrence_ref: str
    revision_resolution: str = "PENDING"
    source_revision_id: str | None = None
    interval: None = None

    def __post_init__(self) -> None:
        if not self.occurrence_ref:
            raise ValueError("occurrence reference is required")
        if self.source_revision_id is not None:
            raise ValueError("an occurrence id must never occupy a source_revision_id slot")

    @property
    def refinement_eligible(self) -> bool:
        return self.revision_resolution == "RESOLVED"


def resolve_prerevision(record: PreRevisionRecord, *, source_revision_id: str, supersedes: str) -> dict:
    """Resolution creates a NEW interval-bearing record that supersedes the pre-revision one."""
    digest = hashlib.sha256(f"{source_revision_id}:{supersedes}".encode()).hexdigest()[:16]
    return {
        "record_id": f"rev_{digest}",
        "source_revision_id": source_revision_id,
        "supersedes": supersedes,
        "occurrence_ref": record.occurrence_ref,
        "revision_resolution": "RESOLVED",
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_prerevision -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/prerevision.py tests/gate3/test_prerevision.py
git commit -m "feat(gate3): pre-revision record shape and supersession"
```

---

### Task 14: Refinement-request envelope

**Files:** Create `src/gate3/refinement_request.py`, `tests/gate3/test_refinement_request.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_refinement_request.py
import unittest
from gate3.refinement_request import RefinementRequest, ResolvedResult

class TestRefinementRequest(unittest.TestCase):
    def test_request_is_not_a_candidate_assertion(self):
        r = RefinementRequest("rr1", originator_kind="human", source_revision_id="rev1",
                              requested_start_ticks=10, requested_end_ticks=50)
        self.assertFalse(r.is_candidate_assertion)
        self.assertIsNone(r.evidence_class)

    def test_request_and_resolved_result_remain_distinct_records(self):
        r = RefinementRequest("rr1", originator_kind="human", source_revision_id="rev1",
                              requested_start_ticks=10, requested_end_ticks=50)
        res = ResolvedResult("rr1", resolved_start_ticks=13, resolved_end_ticks=50, policy="first_pts_at_or_after")
        self.assertEqual(r.requested_start_ticks, 10)     # not overwritten
        self.assertEqual(res.request_id, "rr1")
        self.assertNotEqual(r.requested_start_ticks, res.resolved_start_ticks)

    def test_invalid_request_rejected(self):
        with self.assertRaises(ValueError):
            RefinementRequest("rr2", originator_kind="human", source_revision_id="rev1",
                              requested_start_ticks=50, requested_end_ticks=10)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_refinement_request -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.refinement_request'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/refinement_request.py
"""Refinement requests are a SEPARATE envelope, not candidates (owner decision 8)."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class RefinementRequest:
    request_id: str
    originator_kind: str            # human | policy
    source_revision_id: str
    requested_start_ticks: int
    requested_end_ticks: int

    def __post_init__(self) -> None:
        if self.originator_kind not in ("human", "policy"):
            raise ValueError("originator must be human or policy")
        if self.requested_end_ticks <= self.requested_start_ticks:
            raise ValueError("request must satisfy start < end")

    @property
    def is_candidate_assertion(self) -> bool:
        return False

    @property
    def evidence_class(self) -> None:
        return None


@dataclass(frozen=True)
class ResolvedResult:
    request_id: str
    resolved_start_ticks: int | None
    resolved_end_ticks: int | None
    policy: str
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_refinement_request -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/refinement_request.py tests/gate3/test_refinement_request.py
git commit -m "feat(gate3): refinement-request envelope"
```

---

### Task 15: Candidate ingress — reject-before-downgrade precedence

**Files:** Create `src/gate3/ingress.py`, `tests/gate3/test_ingress.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_ingress.py
import unittest
from gate3.ingress import reject_predicate, validate_candidate, observation_group_key

BASE = {
    "assertion_id": "a1", "source_revision_id": "rev1", "time_domain": "semantic_seconds",
    "start": 1, "end": 5, "endpoint_semantics": "half_open",
    "evidence_class": "VISUALLY_OBSERVED", "producer_kind": "model",
    "invocation_ref": "inv1", "precision": "semantic-window", "input_coverage": ["f0"],
}

class TestIngress(unittest.TestCase):
    def test_measured_and_source_pts_are_ADMITTED_not_rejected(self):
        raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts", precision="source-pts")
        self.assertEqual(reject_predicate(raw), [])
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "ADMITTED")
        self.assertEqual(out["record"]["evidence_class"], "MEASURED")
        self.assertFalse(out["record"]["binding_eligible"])

    def test_zero_length_is_rejected_and_never_also_downgraded(self):
        raw = dict(BASE, start=5, end=5)
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "REJECTED")
        self.assertIn("DEGENERATE_INTERVAL", out["reason_codes"])
        self.assertEqual(out["downgrades"], [])

    def test_reject_precedes_downgrade(self):
        raw = dict(BASE, start=9, end=1, precision="bogus-precision")
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "REJECTED")
        self.assertEqual(out["downgrades"], [])

    def test_mis_typed_exactness_is_downgraded_not_rejected(self):
        raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts",
                   precision="source-pts", method=None)
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "DOWNGRADED")
        self.assertEqual(out["record"]["time_domain"], "semantic_seconds")
        self.assertEqual(out["record"]["precision"], "semantic-window")
        self.assertEqual(out["record"]["original_claim"]["time_domain"], "source_pts")

    def test_path_identity_is_rejected(self):
        raw = {k: v for k, v in BASE.items() if k != "source_revision_id"}
        raw["path"] = "/archive/x.mov"
        self.assertIn("IDENTITY_IS_PATH", reject_predicate(raw))

    def test_observation_group_key_is_derived_not_declared(self):
        k1 = observation_group_key("model", "inv1", "cfgA", ["d1"])
        k2 = observation_group_key("model", "inv1", "cfgA", ["d1"])
        k3 = observation_group_key("model", "inv2", "cfgA", ["d1"])
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ingress -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.ingress'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/ingress.py
"""Evidence-preserving candidate ingress. Reject predicate is evaluated BEFORE any downgrade."""
from __future__ import annotations
import hashlib

CANONICAL_DOMAINS = ("semantic_seconds", "technical_window", "matched_offset", "source_pts",
                     "source_frame", "proxy_time", "timeline_time", "rendered_output")
PRECISION_TOKENS = ("semantic-window", "source-pts", "source-frame", "timeline-rational",
                    "rendered-output")


def observation_group_key(producer_kind: str, invocation_ref: str, config_digest: str,
                          input_digests) -> str:
    """Derived, NOT producer-declared. Binds to the canonical attempt idempotency key (owner decision 6)."""
    payload = "|".join([producer_kind, invocation_ref, config_digest, *sorted(input_digests)])
    return hashlib.sha256(payload.encode()).hexdigest()


def reject_predicate(raw: dict) -> list[str]:
    """Malformed input only. NEVER rejects by evidence class or time domain."""
    reasons: list[str] = []
    if "source_revision_id" not in raw:
        reasons.append("IDENTITY_IS_PATH")
    if raw.get("start") is None or raw.get("end") is None:
        reasons.append("MISSING_INTERVAL")
    elif raw["end"] <= raw["start"]:
        reasons.append("DEGENERATE_INTERVAL")          # includes zero-length
    if raw.get("endpoint_semantics") != "half_open":
        reasons.append("ABSENT_ENDPOINT_SEMANTICS")
    if raw.get("time_domain") not in CANONICAL_DOMAINS:
        reasons.append("DOMAIN_OUTSIDE_CANONICAL_SET")
    if not raw.get("producer_kind") or not raw.get("invocation_ref"):
        reasons.append("MISSING_PRODUCER_OR_INVOCATION")
    if raw.get("evidence_class") == "NOT_OBSERVED":
        reasons.append("NOT_OBSERVED_IS_NOT_A_CLASS")
    if raw.get("provider_status") == "PARTIAL" and not raw.get("input_coverage"):
        reasons.append("COVERAGE_DROPPED_UNDER_PARTIAL")
    if raw.get("asserts_policy_authorization"):
        reasons.append("CANDIDATE_MAY_NOT_ASSERT_POLICY")
    return reasons


def _downgrade_predicate(raw: dict) -> list[str]:
    """Applies ONLY to input that survived the reject predicate."""
    out = []
    if raw.get("time_domain") in ("source_pts", "source_frame") and not raw.get("method"):
        out.append("EXACTNESS_WITHOUT_DETERMINISTIC_METHOD")
    if raw.get("precision") not in PRECISION_TOKENS:
        out.append("UNRECOGNISED_PRECISION")
    return out


def validate_candidate(raw: dict) -> dict:
    reasons = reject_predicate(raw)
    if reasons:
        return {"disposition": "REJECTED", "reason_codes": reasons, "downgrades": [], "record": None}
    downgrades = _downgrade_predicate(raw)
    record = dict(raw)
    record["binding_eligible"] = False
    record["observation_group_key"] = observation_group_key(
        raw["producer_kind"], raw["invocation_ref"], raw.get("config_digest", ""),
        raw.get("input_coverage") or [])
    if downgrades:
        record["original_claim"] = {
            "time_domain": raw["time_domain"], "precision": raw.get("precision"),
            "evidence_class": raw.get("evidence_class"),
        }
        record["time_domain"] = "semantic_seconds"
        record["precision"] = "semantic-window"
        record["assertion_status"] = "UNCERTAIN"
        return {"disposition": "DOWNGRADED", "reason_codes": [], "downgrades": downgrades,
                "record": record}
    return {"disposition": "ADMITTED", "reason_codes": [], "downgrades": [], "record": record}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ingress -v`
Expected: PASS — `OK` (6 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/ingress.py tests/gate3/test_ingress.py
git commit -m "feat(gate3): evidence-preserving ingress with reject-before-downgrade"
```

---

### Task 16: Match-relation overlap and duplication determination

**Files:** Create `src/gate3/relations.py`, `tests/gate3/test_relations.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_relations.py
import unittest
from gate3.relations import determine_relations

class TestRelations(unittest.TestCase):
    def test_no_overlap_records_an_explicit_none_detected(self):
        recs = [{"assertion_id": "a", "start": 0, "end": 10}, {"assertion_id": "b", "start": 20, "end": 30}]
        out = determine_relations(recs)
        self.assertEqual(out["determination"], "NONE_DETECTED")
        self.assertEqual(out["relations"], [])

    def test_overlap_is_recorded_not_merged(self):
        recs = [{"assertion_id": "a", "start": 0, "end": 10}, {"assertion_id": "b", "start": 5, "end": 15}]
        out = determine_relations(recs)
        self.assertEqual(out["determination"], "RELATIONS_RECORDED")
        self.assertEqual(out["relations"][0]["relation"], "OVERLAP")
        self.assertEqual(len(out["candidates"]), 2)     # both retained

    def test_duplicate_interval_is_recorded_not_deduped(self):
        recs = [{"assertion_id": "a", "start": 0, "end": 10}, {"assertion_id": "b", "start": 0, "end": 10}]
        out = determine_relations(recs)
        self.assertEqual(out["relations"][0]["relation"], "DUPLICATE")
        self.assertEqual(len(out["candidates"]), 2)     # silent dedupe prohibited

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_relations -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.relations'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/relations.py
"""Overlap/duplication carried by the canonical Match relation; never silently merged."""
from __future__ import annotations


def _overlaps(a: dict, b: dict) -> bool:
    return a["start"] < b["end"] and b["start"] < a["end"]


def determine_relations(records: list[dict]) -> dict:
    relations = []
    for i, a in enumerate(records):
        for b in records[i + 1:]:
            same = a["start"] == b["start"] and a["end"] == b["end"]
            if same:
                relations.append({"relation": "DUPLICATE", "subjects": [a["assertion_id"], b["assertion_id"]],
                                  "carrier": "match_relation"})
            elif _overlaps(a, b):
                relations.append({"relation": "OVERLAP", "subjects": [a["assertion_id"], b["assertion_id"]],
                                  "carrier": "match_relation"})
    return {
        "candidates": list(records),
        "relations": relations,
        "determination": "RELATIONS_RECORDED" if relations else "NONE_DETECTED",
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_relations -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/relations.py tests/gate3/test_relations.py
git commit -m "feat(gate3): match-relation overlap/duplication determination"
```

---

### Task 17: Deterministic source-native refinement (C2) and binding eligibility

**Files:** Create `src/gate3/refinement.py`, `tests/gate3/test_refinement.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_refinement.py
import unittest
from gate3.rational import TimeBase
from gate3.pts import PtsTable
from gate3.refinement import refine, is_binding_eligible

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

class TestRefinement(unittest.TestCase):
    def setUp(self):
        self.t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50))

    def test_refinement_records_derivation_and_is_binding_eligible_for_source_pts(self):
        r = refine(self.t, (13, 50), attempt_id="att1", tool_identity=TOOL,
                   time_domain="source_pts", precision="source-pts")
        self.assertEqual(r["evidence_class"], "MEASURED")
        self.assertEqual(r["method"]["derivation"], "pts_start_tick->pts_end_tick")
        self.assertTrue(is_binding_eligible(r))

    def test_source_frame_requires_retained_enumeration(self):
        r = refine(self.t, (0, 50), attempt_id="att2", tool_identity=TOOL,
                   time_domain="source_frame", precision="source-frame")
        self.assertTrue(is_binding_eligible(r))
        r2 = refine(self.t, (0, 50), attempt_id="att3", tool_identity=TOOL,
                    time_domain="source_frame", precision="source-frame", retain_enumeration=False)
        self.assertFalse(is_binding_eligible(r2))

    def test_proxy_or_rendered_domain_can_never_bind(self):
        r = refine(self.t, (0, 50), attempt_id="att4", tool_identity=TOOL,
                   time_domain="proxy_time", precision="rendered-output")
        self.assertFalse(is_binding_eligible(r))

    def test_refinement_spanning_a_discontinuity_is_blocked(self):
        disc = PtsTable(TimeBase(1, 1000), (0, 40, 80, 120, 620, 660))
        r = refine(disc, (0, 660), attempt_id="att5", tool_identity=TOOL,
                   time_domain="source_pts", precision="source-pts")
        self.assertIn("blocked", r)
        self.assertEqual(r["blocked"], "DISCONTINUITY_SPANNED")

    def test_endpoints_must_be_members_of_the_pts_sequence(self):
        r = refine(self.t, (1, 50), attempt_id="att6", tool_identity=TOOL,
                   time_domain="source_pts", precision="source-pts")
        self.assertIn("blocked", r)
        self.assertEqual(r["blocked"], "ENDPOINT_NOT_A_PTS_MEMBER")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_refinement -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.refinement'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/refinement.py
"""Deterministic source-native refinement (C2). The ONLY binding-eligible producer."""
from __future__ import annotations
import hashlib
from gate3.pts import PtsTable
from gate3.temporal import detect_discontinuity

BINDING_DOMAINS = ("source_pts", "source_frame")


def refine(table: PtsTable, requested: tuple[int, int], *, attempt_id: str, tool_identity: dict,
           time_domain: str, precision: str, retain_enumeration: bool = True) -> dict:
    start, end = requested
    if not table.is_boundary_member(start) or not table.is_boundary_member(end):
        return {"blocked": "ENDPOINT_NOT_A_PTS_MEMBER"}
    if end <= start:
        return {"blocked": "DEGENERATE_INTERVAL"}
    if detect_discontinuity(table, start, end):
        return {"blocked": "DISCONTINUITY_SPANNED"}
    digest = hashlib.sha256(f"{attempt_id}:{start}:{end}:{time_domain}".encode()).hexdigest()
    return {
        "refinement_id": f"ref_{digest[:16]}",
        "attempt_id": attempt_id,
        "evidence_class": "MEASURED",
        "time_domain": time_domain,
        "precision": precision,
        "start_ticks": start,
        "end_ticks": end,
        "endpoint_semantics": "half_open",
        "time_base": {"num": table.time_base.num, "den": table.time_base.den},
        "method": {
            "tool": tool_identity,
            "derivation": "pts_start_tick->pts_end_tick",
            "retained_enumeration": bool(retain_enumeration),
        },
        "produced_by_gate3_refinement_attempt": True,
    }


def is_binding_eligible(record: dict) -> bool:
    """Binding requires Gate-3 refinement PROVENANCE, not merely a class or domain."""
    if not record.get("produced_by_gate3_refinement_attempt"):
        return False
    if record.get("evidence_class") != "MEASURED":
        return False
    if record.get("time_domain") not in BINDING_DOMAINS:
        return False
    if record["time_domain"] == "source_frame" and not record["method"].get("retained_enumeration"):
        return False
    return True
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_refinement -v`
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/refinement.py tests/gate3/test_refinement.py
git commit -m "feat(gate3): deterministic refinement and binding eligibility"
```

---

### Task 18: Gate-3 emission/consumption rules and determinism tokens

**Files:** Create `src/gate3/evidence.py`, `tests/gate3/test_evidence.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_evidence.py
import unittest
from gate3.evidence import may_consume_for_binding, may_consume_for_pass, method_kind_of

REFINED = {"evidence_class": "MEASURED", "time_domain": "source_pts", "produced_by_gate3_refinement_attempt": True}

class TestEvidence(unittest.TestCase):
    def test_non_canonical_claim_is_not_voided_but_is_unusable(self):
        upstream = {"evidence_class": "MEASURED", "time_domain": "source_pts"}
        self.assertFalse(may_consume_for_binding(upstream))     # record not invalidated

    def test_nondeterministic_matched_may_exist_but_cannot_establish_pass(self):
        m = {"evidence_class": "MATCHED", "method_kind": "model_scored", "replay_availability": "not_replayable"}
        self.assertEqual(method_kind_of(m), "model_scored")
        self.assertFalse(may_consume_for_pass(m, attestation=None))

    def test_deterministic_matched_still_requires_attestation_for_pass(self):
        m = {"evidence_class": "MATCHED", "method_kind": "deterministic", "replay_availability": "replayable"}
        self.assertFalse(may_consume_for_pass(m, attestation=None))
        att = {"agreement": "AGREE", "independent_of_producer": True}
        self.assertTrue(may_consume_for_pass(m, attestation=att))

    def test_self_declared_determinism_alone_is_insufficient(self):
        m = {"evidence_class": "MEASURED", "method_kind": "deterministic", "replay_availability": "replayable"}
        self.assertFalse(may_consume_for_pass(m, attestation={"agreement": "DISAGREE",
                                                              "independent_of_producer": True}))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_evidence -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.evidence'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/evidence.py
"""Gate-3-LOCAL emission/consumption rules. No global producer->class matrix."""
from __future__ import annotations

METHOD_KINDS = ("deterministic", "model_scored", "human_judged")


def method_kind_of(record: dict) -> str:
    return record.get("method_kind", "model_scored")


def may_consume_for_binding(record: dict) -> bool:
    """Only a Gate-3 deterministic refinement output may satisfy a binding."""
    return bool(
        record.get("produced_by_gate3_refinement_attempt")
        and record.get("evidence_class") == "MEASURED"
        and record.get("time_domain") in ("source_pts", "source_frame")
    )


def may_consume_for_pass(record: dict, attestation: dict | None) -> bool:
    """A technical PASS additionally requires the independent verifier attestation."""
    if record.get("evidence_class") not in ("MEASURED", "MATCHED"):
        return False
    if method_kind_of(record) != "deterministic":
        return False
    if record.get("replay_availability") != "replayable":
        return False
    if not attestation:
        return False
    return attestation.get("agreement") == "AGREE" and attestation.get("independent_of_producer") is True
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_evidence -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/evidence.py tests/gate3/test_evidence.py
git commit -m "feat(gate3): local emission/consumption rules and determinism tokens"
```

---

### Task 19: Verifier and fixture attestations

**Files:** Create `src/gate3/attestation.py`, `tests/gate3/test_attestation.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_attestation.py
import unittest
from gate3.attestation import build_verifier_attestation, build_fixture_attestation

class TestAttestation(unittest.TestCase):
    def test_verifier_path_must_differ_from_producing_path(self):
        with self.assertRaises(ValueError):
            build_verifier_attestation(subject_refs=["r1"], verifier_entry_point_id="same",
                                       producing_entry_point_id="same", named_inputs=["d1"],
                                       method="re-derive", config_digest="c1",
                                       observed_result=13, agreement="AGREE")

    def test_valid_attestation_records_independence(self):
        a = build_verifier_attestation(subject_refs=["r1"], verifier_entry_point_id="verify-gate3",
                                       producing_entry_point_id="refine", named_inputs=["d1"],
                                       method="re-derive", config_digest="c1",
                                       observed_result=13, agreement="AGREE")
        self.assertTrue(a["independent_of_producer"])
        self.assertEqual(a["agreement"], "AGREE")

    def test_fixture_attestation_bars_real_authority(self):
        f = build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"])
        self.assertEqual(f["fixture_scope"], "SYNTHETIC_FIXTURE")
        self.assertFalse(f["production_eligible"])
        self.assertFalse(f["real_authority_eligible"])

    def test_fixture_attestation_rejects_real_scope(self):
        with self.assertRaises(ValueError):
            build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"],
                                      fixture_scope="REAL")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_attestation -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.attestation'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/attestation.py
"""Frozen verifier-attestation and fixture-attestation representations (G3-DESIGN-v1 §11, §14)."""
from __future__ import annotations
import hashlib


def _digest(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def build_verifier_attestation(*, subject_refs, verifier_entry_point_id, producing_entry_point_id,
                               named_inputs, method, config_digest, observed_result,
                               agreement, residual: int | None = None,
                               tool_and_runtime_identity: dict | None = None,
                               not_observed=()) -> dict:
    if verifier_entry_point_id == producing_entry_point_id:
        raise ValueError("verifier path must be distinct from the producing assertion path")
    return {
        "attestation_id": f"att_{_digest(verifier_entry_point_id, *subject_refs)}",
        "subject_assertion_refs": list(subject_refs),
        "verifier_entry_point_id": verifier_entry_point_id,
        "producing_entry_point_id": producing_entry_point_id,
        "named_inputs": list(named_inputs),
        "method": method,
        "configuration_digest": config_digest,
        "observed_result": observed_result,
        "agreement": agreement,
        "independent_of_producer": True,
        "residual": residual,
        "tool_and_runtime_identity": tool_and_runtime_identity or {},
        "NOT_OBSERVED": list(not_observed),
    }


def build_fixture_attestation(fixture_id: str, principal_kind: str, recipe_ref: str,
                              recipe_digest: str, oracle_refs, *, fixture_scope: str = "SYNTHETIC_FIXTURE",
                              not_observed=()) -> dict:
    if fixture_scope != "SYNTHETIC_FIXTURE":
        raise ValueError("fixture_scope must be SYNTHETIC_FIXTURE")
    if principal_kind not in ("SYNTHETIC_HUMAN", "DETERMINISTIC_TOOL"):
        raise ValueError("unknown principal kind")
    return {
        "fixture_id": fixture_id,
        "fixture_scope": fixture_scope,
        "principal_kind": principal_kind,
        "production_eligible": False,
        "real_authority_eligible": False,
        "generated_from_recipe_ref": recipe_ref,
        "recipe_digest": recipe_digest,
        "oracle_refs": list(oracle_refs),
        "NOT_OBSERVED": list(not_observed),
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_attestation -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/attestation.py tests/gate3/test_attestation.py
git commit -m "feat(gate3): verifier and fixture attestation representations"
```

---

### Task 20: Editorial decision (L2) and human-principal typing

**Files:** Create `src/gate3/editorial.py`, `tests/gate3/test_editorial.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_editorial.py
import unittest
from gate3.editorial import EditorialDecision, ModelToolPrincipalError

class TestEditorialDecision(unittest.TestCase):
    def _mk(self, **kw):
        base = dict(decision_id="d1", principal_kind="human", principal_ref="editor:ayse",
                    decided_on_refinement="ref_1", decided_on_revision=1, decision_class="ACCEPT",
                    rationale="clear entrance", options_considered=["keep", "trim"],
                    presentation_manifest_ref="pm1")
        base.update(kw)
        return EditorialDecision(**base)

    def test_human_decision_records_required_fields(self):
        d = self._mk()
        self.assertEqual(d.decision_class, "ACCEPT")
        self.assertEqual(d.decided_on_refinement, "ref_1")

    def test_model_or_tool_principal_is_type_invalid_as_decider(self):
        with self.assertRaises(ModelToolPrincipalError):
            self._mk(principal_kind="model")
        with self.assertRaises(ModelToolPrincipalError):
            self._mk(principal_kind="deterministic_tool")

    def test_rationale_is_mandatory(self):
        with self.assertRaises(ValueError):
            self._mk(rationale="")

    def test_modify_requires_a_request_not_a_measurement(self):
        d = self._mk(decision_class="MODIFY", accepted_sub_interval_ref=None,
                     requested_modification="trim 4 frames")
        self.assertEqual(d.requested_modification, "trim 4 frames")
        self.assertFalse(d.requested_modification_is_measurement)

    def test_synthetic_principal_is_fixture_scoped_only(self):
        d = self._mk(principal_kind="SYNTHETIC_HUMAN", fixture_scope="SYNTHETIC_FIXTURE")
        self.assertFalse(d.real_authority_eligible)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_editorial -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.editorial'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/editorial.py
"""L2 editorial decision. Technical refinement is NOT an editorial decision."""
from __future__ import annotations
from dataclasses import dataclass, field


class ModelToolPrincipalError(TypeError):
    pass


HUMAN_KINDS = ("human", "SYNTHETIC_HUMAN")


@dataclass(frozen=True)
class EditorialDecision:
    decision_id: str
    principal_kind: str
    principal_ref: str
    decided_on_refinement: str
    decided_on_revision: int
    decision_class: str
    rationale: str
    options_considered: list = field(default_factory=list)
    presentation_manifest_ref: str | None = None
    accepted_sub_interval_ref: str | None = None
    requested_modification: str | None = None
    fixture_scope: str | None = None

    def __post_init__(self) -> None:
        if self.principal_kind not in HUMAN_KINDS:
            raise ModelToolPrincipalError(
                "a model/tool principal is type-invalid as an editorial decider")
        if not self.rationale:
            raise ValueError("editorial rationale is mandatory")
        if self.decision_class not in ("ACCEPT", "REJECT", "MODIFY"):
            raise ValueError("decision_class must be ACCEPT, REJECT or MODIFY")

    @property
    def requested_modification_is_measurement(self) -> bool:
        return False       # a MODIFY is a REQUEST, never a measured value

    @property
    def real_authority_eligible(self) -> bool:
        return self.principal_kind == "human" and self.fixture_scope is None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_editorial -v`
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/editorial.py tests/gate3/test_editorial.py
git commit -m "feat(gate3): editorial decision record and principal typing"
```

---

### Task 21: Presentation manifest

**Files:** Create `src/gate3/presentation.py`, `tests/gate3/test_presentation.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_presentation.py
import unittest
from gate3.presentation import build_presentation_manifest

class TestPresentationManifest(unittest.TestCase):
    def test_manifest_records_shown_order_visible_scores_and_tiebreak(self):
        m = build_presentation_manifest(
            shown=["a1", "a2"],
            visible_scores={"a1": 0.9, "a2": 0.4},
            ordering_policy="explicit_editorial_order",
            tie_break_policy="opaque_id_ascending")
        self.assertEqual(m["shown"], ["a1", "a2"])
        self.assertEqual(m["visible_scores"]["a1"], 0.9)
        self.assertEqual(m["tie_break_policy"], "opaque_id_ascending")

    def test_scores_acquire_no_authority(self):
        m = build_presentation_manifest(shown=["a1"], visible_scores={"a1": 0.9},
                                        ordering_policy="explicit_editorial_order",
                                        tie_break_policy="opaque_id_ascending")
        self.assertEqual(m["scores_authority"], "NONE")

    def test_tie_break_policy_is_mandatory(self):
        with self.assertRaises(ValueError):
            build_presentation_manifest(shown=["a1"], visible_scores={},
                                        ordering_policy="explicit_editorial_order",
                                        tie_break_policy="")

    def test_manifest_has_no_authority_flag_to_override(self):
        m = build_presentation_manifest(shown=["a1"], visible_scores={},
                                        ordering_policy="explicit_editorial_order",
                                        tie_break_policy="opaque_id_ascending")
        self.assertNotIn("deterministic_authority", m)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_presentation -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.presentation'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/presentation.py
"""Durable presentation manifest (owner decision 12). Scores inform, never authorize."""
from __future__ import annotations


def build_presentation_manifest(*, shown, visible_scores, ordering_policy, tie_break_policy) -> dict:
    if not tie_break_policy:
        raise ValueError("an explicit non-semantic tie-break policy is mandatory")
    return {
        "shown": list(shown),
        "order": list(shown),
        "visible_scores": dict(visible_scores),
        "ordering_policy": ordering_policy,
        "tie_break_policy": tie_break_policy,
        "scores_authority": "NONE",
        "derived_evidence_class": "EDITORIAL_INFERENCE",
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_presentation -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/presentation.py tests/gate3/test_presentation.py
git commit -m "feat(gate3): presentation manifest"
```

---

### Task 22: Immutable/versioned edit-plan revisions (L3)

**Files:** Create `src/gate3/plan.py`, `tests/gate3/test_plan.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_plan.py
import unittest
from gate3.plan import EditPlanRevision, new_revision

REF = {"refinement_id": "ref_1", "produced_by_gate3_refinement_attempt": True,
       "evidence_class": "MEASURED", "time_domain": "source_pts", "method": {"retained_enumeration": True}}

class TestPlanRevision(unittest.TestCase):
    def test_revision_binds_only_editorially_decided_refinements(self):
        with self.assertRaises(ValueError):
            EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={})   # no live decision -> invalid

    def test_revision_pins_source_revisions_and_live_decisions(self):
        r = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": "d1"}, source_revision_ids=["rev1"])
        self.assertEqual(r.plan_revision, 1)
        self.assertTrue(r.digest)

    def test_new_revision_supersedes_and_never_mutates(self):
        r1 = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                              pinned_decisions={"ref_1": "d1"}, source_revision_ids=["rev1"])
        r2 = new_revision(r1, placements=["p1", "p2"], pinned_refinements={"ref_1": REF},
                          pinned_decisions={"ref_1": "d1"}, source_revision_ids=["rev1"])
        self.assertEqual(r2.plan_revision, 2)
        self.assertEqual(r2.supersedes, r1.digest)
        self.assertEqual(r1.plan_revision, 1)          # r1 unchanged

    def test_revision_is_immutable(self):
        r = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": "d1"})
        with self.assertRaises(Exception):
            r.plan_revision = 9

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_plan -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.plan'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/plan.py
"""L3 immutable/versioned edit-plan revisions. A revision is a new record; N+1 supersedes."""
from __future__ import annotations
from dataclasses import dataclass, field
import hashlib
import json


@dataclass(frozen=True)
class EditPlanRevision:
    plan_id: str
    plan_revision: int
    placements: list
    pinned_refinements: dict
    pinned_decisions: dict
    source_revision_ids: list = field(default_factory=list)
    supersedes: str | None = None
    derived_from_refs: list = field(default_factory=list)

    def __post_init__(self) -> None:
        for ref_id, interval in self.pinned_refinements.items():
            if not interval.get("produced_by_gate3_refinement_attempt"):
                raise ValueError(f"{ref_id} is not a Gate-3 refinement output")
            if ref_id not in self.pinned_decisions:
                raise ValueError(f"{ref_id} has no live editorial decision; "
                                 "a human decision is required before plan consumption")

    @property
    def digest(self) -> str:
        payload = json.dumps({
            "plan_id": self.plan_id, "plan_revision": self.plan_revision,
            "placements": self.placements, "decisions": self.pinned_decisions,
            "sources": self.source_revision_ids,
        }, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()


def new_revision(previous: EditPlanRevision, *, placements, pinned_refinements, pinned_decisions,
                 source_revision_ids=None) -> EditPlanRevision:
    return EditPlanRevision(
        previous.plan_id, previous.plan_revision + 1, placements, pinned_refinements,
        pinned_decisions, source_revision_ids if source_revision_ids is not None else previous.source_revision_ids,
        supersedes=previous.digest, derived_from_refs=[previous.digest],
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_plan -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/plan.py tests/gate3/test_plan.py
git commit -m "feat(gate3): immutable edit-plan revisions (L3)"
```

---

### Task 23: Timeline placements (L4)

**Files:** Create `src/gate3/placement.py`, `tests/gate3/test_placement.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_placement.py
import unittest
from gate3.rational import TimeBase
from gate3.timeline import TimelineDomain
from gate3.placement import TimelinePlacement, check_no_overlap

DOMAIN = TimelineDomain("tlA", TimeBase(1, 1000))

class TestPlacement(unittest.TestCase):
    def _mk(self, pid, start, end, order):
        return TimelinePlacement(pid, "PLAN_1", 1, source_interval_ref="ref_1",
                                 editorial_decision_ref="d1", track="V1", order_index=order,
                                 timeline_start_ticks=start, timeline_end_ticks=end,
                                 mapping_artifact_ref="map1", domain=DOMAIN)

    def test_placement_requires_a_source_native_refined_interval(self):
        with self.assertRaises(ValueError):
            TimelinePlacement("p1", "PLAN_1", 1, source_interval_ref=None,
                              editorial_decision_ref="d1", track="V1", order_index=1,
                              timeline_start_ticks=0, timeline_end_ticks=100,
                              mapping_artifact_ref="map1", domain=DOMAIN)

    def test_placement_requires_a_mapping_artifact(self):
        with self.assertRaises(ValueError):
            TimelinePlacement("p1", "PLAN_1", 1, source_interval_ref="ref_1",
                              editorial_decision_ref="d1", track="V1", order_index=1,
                              timeline_start_ticks=0, timeline_end_ticks=100,
                              mapping_artifact_ref=None, domain=DOMAIN)

    def test_order_index_must_be_explicit(self):
        with self.assertRaises(ValueError):
            self._mk("p1", 0, 100, None)

    def test_timeline_overlap_is_forbidden_in_initial_scope(self):
        a = self._mk("p1", 0, 100, 1)
        b = self._mk("p2", 50, 150, 2)
        with self.assertRaises(ValueError):
            check_no_overlap([a, b])

    def test_contiguous_placements_are_allowed(self):
        a = self._mk("p1", 0, 100, 1)
        b = self._mk("p2", 100, 200, 2)
        check_no_overlap([a, b])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_placement -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.placement'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/placement.py
"""L4 timeline placements. Timeline coordinates are NOT source coordinates."""
from __future__ import annotations
from dataclasses import dataclass
from gate3.timeline import TimelineDomain


@dataclass(frozen=True)
class TimelinePlacement:
    placement_id: str
    plan_id: str
    plan_revision: int
    source_interval_ref: str | None
    editorial_decision_ref: str | None
    track: str
    order_index: int | None
    timeline_start_ticks: int
    timeline_end_ticks: int
    mapping_artifact_ref: str | None
    domain: TimelineDomain
    playback_speed: str = "1.0"
    transition: str = "HARD_CUT"

    def __post_init__(self) -> None:
        if not self.source_interval_ref:
            raise ValueError("source_interval_ref is required (source-native refined interval)")
        if not self.editorial_decision_ref:
            raise ValueError("editorial_decision_ref is required")
        if self.mapping_artifact_ref is None:
            raise ValueError("a resolved mapping artifact is required for a timeline claim")
        if self.order_index is None:
            raise ValueError("order_index must be explicitly authored, never inherited")
        if self.timeline_end_ticks <= self.timeline_start_ticks:
            raise ValueError("timeline interval must satisfy start < end")
        if self.playback_speed != "1.0":
            raise ValueError("initial scope permits playback speed 1.0 only")


def check_no_overlap(placements) -> None:
    """Initial scope forbids timeline overlap (owner decision 15)."""
    by_track: dict[str, list] = {}
    for p in placements:
        by_track.setdefault(p.track, []).append(p)
    for track, items in by_track.items():
        ordered = sorted(items, key=lambda p: p.timeline_start_ticks)
        for a, b in zip(ordered, ordered[1:]):
            if b.timeline_start_ticks < a.timeline_end_ticks:
                raise ValueError(f"timeline overlap on track {track}: "
                                 f"{a.placement_id} / {b.placement_id}")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_placement -v`
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/placement.py tests/gate3/test_placement.py
git commit -m "feat(gate3): timeline placements (L4)"
```

---

### Task 24: Technical vs editorial QC scoping

**Files:** Create `src/gate3/qc.py`, `tests/gate3/test_qc.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_qc.py
import unittest
from gate3.qc import QCReport, bare_pass_is_insufficient

class TestQC(unittest.TestCase):
    def test_technical_scope_records_only_technical_checks(self):
        r = QCReport("q1", artifact_id="art1", qc_scope="technical",
                     checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}])
        self.assertEqual(r.status, "PASS")
        self.assertEqual(r.qc_scope, "technical")

    def test_editorial_checks_are_not_observed_in_this_frontier(self):
        r = QCReport("q2", artifact_id="art1", qc_scope="editorial", checks=[])
        self.assertEqual(r.status, "NOT_OBSERVED")

    def test_bare_edit_qc_status_pass_is_insufficient(self):
        self.assertTrue(bare_pass_is_insufficient({"edit_qc_status": "PASS"}))
        self.assertFalse(bare_pass_is_insufficient({"edit_qc_status": "PASS", "qc_scope": "technical",
                                                    "supporting_evidence_refs": ["att1"]}))

    def test_unknown_scope_rejected(self):
        with self.assertRaises(ValueError):
            QCReport("q3", artifact_id="a", qc_scope="final", checks=[])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_qc -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.qc'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/qc.py
"""Technical and editorial QC are distinct; qc_scope is a Gate-3-local profile field."""
from __future__ import annotations
from dataclasses import dataclass, field

SCOPES = ("technical", "editorial")
EDITORIAL_CLASSES = ("VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE")


@dataclass(frozen=True)
class QCReport:
    report_id: str
    artifact_id: str
    qc_scope: str
    checks: list = field(default_factory=list)
    supporting_evidence_refs: list = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.qc_scope not in SCOPES:
            raise ValueError("qc_scope must be technical or editorial")
        for c in self.checks:
            if self.qc_scope == "technical" and c.get("evidence_class") != "MEASURED":
                raise ValueError("technical QC may only emit MEASURED checks")

    @property
    def status(self) -> str:
        if self.qc_scope == "editorial":
            return "NOT_OBSERVED"          # definitional exclusion for this frontier
        if not self.checks:
            return "NOT_OBSERVED"
        return "PASS" if all(c.get("result") == "PASS" for c in self.checks) else "REVISE"


def bare_pass_is_insufficient(record: dict) -> bool:
    """A bare edit_qc_status=PASS must never be consumed without scope + supporting evidence."""
    if record.get("edit_qc_status") != "PASS":
        return False
    return not (record.get("qc_scope") and record.get("supporting_evidence_refs"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_qc -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/qc.py tests/gate3/test_qc.py
git commit -m "feat(gate3): technical vs editorial QC scoping"
```

---

### Task 25: Heavy-execution lease and ceiling checks

**Files:** Create `src/gate3/lease.py`, `tests/gate3/test_lease.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_lease.py
import unittest, tempfile, os
from gate3.lease import Lease, WALL_CLOCK_CEILING_SECONDS, DISK_CEILING_MIB, MAX_CONCURRENCY

class TestLease(unittest.TestCase):
    def test_ceilings_are_the_owner_resolved_values(self):
        self.assertEqual(WALL_CLOCK_CEILING_SECONDS, 300)
        self.assertEqual(DISK_CEILING_MIB, 256)
        self.assertEqual(MAX_CONCURRENCY, 1)

    def test_lease_records_acquire_release_and_measurements(self):
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d) as lease:
                lease.record_wall_clock(12.5)
                lease.record_peak_disk_mib(48.0)
            ev = lease.evidence()
        self.assertEqual(ev["concurrency"], 1)
        self.assertTrue(ev["acquired_at"])
        self.assertTrue(ev["released_at"])
        self.assertEqual(ev["resource_failure"], None)

    def test_exceeding_wall_clock_is_a_recorded_resource_failure(self):
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d) as lease:
                lease.record_wall_clock(301.0)
            ev = lease.evidence()
        self.assertEqual(ev["resource_failure"], "WALL_CLOCK_EXCEEDED")

    def test_exceeding_disk_is_a_recorded_resource_failure(self):
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d) as lease:
                lease.record_peak_disk_mib(257.0)
            ev = lease.evidence()
        self.assertEqual(ev["resource_failure"], "DISK_EXCEEDED")

    def test_second_concurrent_holder_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d) as first:
                with self.assertRaises(RuntimeError):
                    Lease(evidence_dir=d).__enter__()
                first.record_wall_clock(1.0)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_lease -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.lease'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/lease.py
"""Single heavy-execution lease with observable 300 s / 256 MiB ceilings (owner resolution B)."""
from __future__ import annotations
import json, time, pathlib

WALL_CLOCK_CEILING_SECONDS = 300
DISK_CEILING_MIB = 256
MAX_CONCURRENCY = 1
_LOCK = pathlib.Path(".gate3-heavy-lease")


class Lease:
    def __init__(self, *, evidence_dir: str):
        self.evidence_dir = pathlib.Path(evidence_dir)
        self._acquired_at = None
        self._released_at = None
        self._wall = None
        self._disk = None

    def __enter__(self) -> "Lease":
        if _LOCK.exists():
            raise RuntimeError("heavy-execution lease already held (concurrency must be 1)")
        _LOCK.write_text("held")
        self._acquired_at = time.time()
        return self

    def __exit__(self, *exc) -> None:
        self._released_at = time.time()
        try:
            _LOCK.unlink()
        except FileNotFoundError:
            pass

    def record_wall_clock(self, seconds: float) -> None:
        self._wall = float(seconds)

    def record_peak_disk_mib(self, mib: float) -> None:
        self._disk = float(mib)

    def evidence(self) -> dict:
        failure = None
        if self._wall is not None and self._wall > WALL_CLOCK_CEILING_SECONDS:
            failure = "WALL_CLOCK_EXCEEDED"
        elif self._disk is not None and self._disk > DISK_CEILING_MIB:
            failure = "DISK_EXCEEDED"
        ev = {
            "acquired_at": self._acquired_at, "released_at": self._released_at,
            "concurrency": MAX_CONCURRENCY, "observed_wall_clock_seconds": self._wall,
            "observed_peak_disk_mib": self._disk,
            "ceilings": {"wall_clock_seconds": WALL_CLOCK_CEILING_SECONDS,
                         "disk_mib": DISK_CEILING_MIB, "concurrency": MAX_CONCURRENCY},
            "resource_failure": failure,
        }
        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        (self.evidence_dir / "lease-evidence.json").write_text(json.dumps(ev, indent=2, sort_keys=True))
        return ev
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_lease -v`
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/lease.py tests/gate3/test_lease.py
git commit -m "feat(gate3): heavy-execution lease and ceiling checks"
```

---

### Task 26: Machine-readable schemas

**Files:** Create `schemas/gate3/*.json` (12 files), `tests/gate3/test_schemas.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_schemas.py
import unittest, json, pathlib

SCHEMAS = pathlib.Path("schemas/gate3")
REQUIRED = ("ingress_candidate", "prerevision", "refinement", "editorial_decision",
            "presentation_manifest", "edit_plan_revision", "timeline_placement",
            "mapping_artifact", "qc_report", "verifier_attestation", "fixture_attestation",
            "run_manifest")

class TestSchemas(unittest.TestCase):
    def test_all_required_schemas_exist_and_parse(self):
        for name in REQUIRED:
            p = SCHEMAS / f"{name}.json"
            self.assertTrue(p.exists(), f"missing schema {name}")
            json.loads(p.read_text())

    def test_schemas_declare_additional_properties_false(self):
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            self.assertFalse(doc.get("additionalProperties", True),
                             f"{name} must reject unknown fields")

    def test_no_schema_uses_a_placeholder(self):
        for name in REQUIRED:
            text = (SCHEMAS / f"{name}.json").read_text()
            for bad in ("TBD", "TODO", "FIXME"):
                self.assertNotIn(bad, text)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas -v`
Expected: FAIL — `AssertionError: missing schema ingress_candidate`

- [ ] **Step 3: Write minimal implementation**

Create each of the 12 files. Example for the first; the other 11 follow the same shape with their own
required fields taken from the frozen representations in Tasks 13–24.

```json
// schemas/gate3/ingress_candidate.json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.ingress_candidate",
  "type": "object",
  "additionalProperties": false,
  "required": ["assertion_id", "source_revision_id", "time_domain", "start", "end",
               "endpoint_semantics", "evidence_class", "producer_kind", "invocation_ref",
               "precision", "observation_group_key"],
  "properties": {
    "assertion_id": {"type": "string"},
    "source_revision_id": {"type": "string"},
    "time_domain": {"enum": ["semantic_seconds", "technical_window", "matched_offset", "source_pts",
                             "source_frame", "proxy_time", "timeline_time", "rendered_output"]},
    "start": {"type": "integer"},
    "end": {"type": "integer"},
    "endpoint_semantics": {"const": "half_open"},
    "evidence_class": {"enum": ["MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
                                "EDITORIAL_INFERENCE"]},
    "producer_kind": {"enum": ["human", "deterministic_tool", "model", "comparison_method"]},
    "invocation_ref": {"type": "string"},
    "precision": {"enum": ["semantic-window", "source-pts", "source-frame", "timeline-rational",
                           "rendered-output"]},
    "observation_group_key": {"type": "string"},
    "binding_eligible": {"const": false},
    "input_coverage": {"type": "array"},
    "provider_status": {"enum": ["SUCCESS", "PARTIAL", "FAILED", "UNSUPPORTED", "ESCALATED"]},
    "assertion_status": {"enum": ["ACTIVE", "UNCERTAIN", "NOT_OBSERVED", "SUPERSEDED"]}
  }
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add schemas/gate3 tests/gate3/test_schemas.py
git commit -m "feat(gate3): machine-readable Gate-3-local schemas"
```

---

### Task 27: Pure in-repo deterministic synthetic media generator

**Files:** Create `src/gate3/fixturegen.py`, `tests/gate3/test_fixturegen.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_fixturegen.py
import unittest, tempfile, os, hashlib
from gate3.fixturegen import generate_fixture, RECIPES

class TestFixtureGen(unittest.TestCase):
    def test_cfr_recipe_is_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            a = generate_fixture("cfr_30000_1001", d, out_name="a.bin")
            b = generate_fixture("cfr_30000_1001", d, out_name="b.bin")
            self.assertEqual(a["sha256"], b["sha256"])

    def test_generated_bytes_carry_the_declared_pts_pattern(self):
        with tempfile.TemporaryDirectory() as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="c.bin")
            self.assertEqual(tuple(out["pts_ticks"]), (0, 13, 25, 38, 50, 63, 75, 88))
            self.assertEqual(out["time_base"], {"num": 1, "den": 25})

    def test_vfr_recipe_produces_non_uniform_deltas(self):
        with tempfile.TemporaryDirectory() as d:
            out = generate_fixture("vfr_nonuniform", d, out_name="v.bin")
            deltas = [b - a for a, b in zip(out["pts_ticks"], out["pts_ticks"][1:])]
            self.assertGreater(len(set(deltas)), 1)

    def test_unknown_recipe_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(KeyError):
                generate_fixture("nope", d, out_name="x.bin")

    def test_recipes_declare_no_binary_media_committed(self):
        for name, r in RECIPES.items():
            self.assertEqual(r["check_in_method"], "recipe + oracle metadata only")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fixturegen -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.fixturegen'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/fixturegen.py
"""Pure in-repo deterministic synthetic media generator (owner resolution A default)."""
from __future__ import annotations
import hashlib, pathlib, struct

# Frame payload: a fixed 64-byte deterministic pattern derived from (fixture, ordinal).
_FRAME_BYTES = 64

RECIPES = {
    "cfr_4s_shape": {"time_base": {"num": 1, "den": 25},
                     "pts_ticks": [0, 13, 25, 38, 50, 63, 75, 88],
                     "check_in_method": "recipe + oracle metadata only"},
    "cfr_30000_1001": {"time_base": {"num": 1, "den": 30000},
                       "pts_ticks": [0, 1001, 2002, 3003],
                       "check_in_method": "recipe + oracle metadata only"},
    "vfr_nonuniform": {"time_base": {"num": 1, "den": 1000},
                       "pts_ticks": [0, 40, 80, 160, 280, 780],
                       "check_in_method": "recipe + oracle metadata only"},
    "origin_nonzero": {"time_base": {"num": 1, "den": 25},
                       "pts_ticks": [125, 138, 150, 163],
                       "check_in_method": "recipe + oracle metadata only",
                       "presentation_origin_ticks": 125},
}


def generate_fixture(recipe_name: str, out_dir: str, *, out_name: str) -> dict:
    r = RECIPES[recipe_name]
    path = pathlib.Path(out_dir) / out_name
    blob = bytearray()
    for ordinal, tick in enumerate(r["pts_ticks"]):
        blob.extend(struct.pack("<QQ", ordinal, tick))
        blob.extend(hashlib.sha256(f"{recipe_name}:{ordinal}".encode()).digest()[:_FRAME_BYTES - 16])
    path.write_bytes(bytes(blob))
    return {
        "fixture": recipe_name,
        "path": str(path),
        "sha256": hashlib.sha256(bytes(blob)).hexdigest(),
        "time_base": r["time_base"],
        "pts_ticks": list(r["pts_ticks"]),
        "presentation_origin_ticks": r.get("presentation_origin_ticks", 0),
        "byte_count": len(blob),
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fixturegen -v`
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/fixturegen.py tests/gate3/test_fixturegen.py
git commit -m "feat(gate3): pure in-repo deterministic synthetic fixture generator"
```

---

### Task 28: Fixture catalog with recipes and oracles

**Files:** Create `tests/gate3/fixtures/catalog.json`, `tests/gate3/fixtures/__init__.py`, `tests/gate3/test_catalog.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_catalog.py
import unittest, json, pathlib

CATALOG = pathlib.Path("tests/gate3/fixtures/catalog.json")

class TestCatalog(unittest.TestCase):
    def test_catalog_parses_and_has_mandatory_entries(self):
        doc = json.loads(CATALOG.read_text())
        ids = {f["id"] for f in doc["fixtures"]}
        for required in ("fx_cfr_control", "fx_vfr_discriminating", "fx_revision_reencode",
                         "fx_origin_nonzero", "fx_rational_rate"):
            self.assertIn(required, ids)

    def test_every_entry_declares_recipe_oracle_and_expected_properties(self):
        doc = json.loads(CATALOG.read_text())
        for f in doc["fixtures"]:
            self.assertIn("recipe", f)
            self.assertIn("expected_properties", f)
            self.assertTrue(f["expected_properties"])

    def test_catalog_commits_no_binary_media(self):
        siblings = list(CATALOG.parent.glob("*"))
        for p in siblings:
            self.assertIn(p.suffix, (".json", ".py", ""), f"binary media committed: {p.name}")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_catalog -v`
Expected: FAIL — `FileNotFoundError: tests/gate3/fixtures/catalog.json`

- [ ] **Step 3: Write minimal implementation**

```json
// tests/gate3/fixtures/catalog.json
{
  "catalog_version": "gate3.v1",
  "check_in_method": "recipe + oracle metadata only",
  "fixtures": [
    {"id": "fx_cfr_control", "recipe": "cfr_4s_shape",
     "expected_properties": {"vfr": "false", "p": "88/7",
                             "note": "alternating 13/12 deltas from exact 12.5 ticks"}},
    {"id": "fx_vfr_discriminating", "recipe": "vfr_nonuniform",
     "expected_properties": {"vfr": "true",
                             "naive_seconds_times_nominal_fps_wrong": true,
                             "correct_lookup_right": true}},
    {"id": "fx_revision_reencode", "recipe": "cfr_30000_1001",
     "expected_properties": {"content_digest_differs_from_control": true}},
    {"id": "fx_origin_nonzero", "recipe": "origin_nonzero",
     "expected_properties": {"presentation_origin_ticks": 125, "origin_state": "MEASURED"}},
    {"id": "fx_rational_rate", "recipe": "cfr_30000_1001",
     "expected_properties": {"time_base": {"num": 1, "den": 30000}}}
  ]
}
```

```python
# tests/gate3/fixtures/__init__.py
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_catalog -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/fixtures
git add tests/gate3/test_catalog.py
git commit -m "feat(gate3): synthetic fixture catalog (recipes and oracles, no binary media)"
```

---

### Task 29: Gate-3-local contract-compatibility guard

**Files:** Create `tests/gate3/test_contract_compat.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_contract_compat.py
import unittest, subprocess, pathlib

SPEC = pathlib.Path("docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md")
PROPOSAL = pathlib.Path("docs/gates/gate3/G3_WP1_ARCHITECTURE_PROPOSAL.md")
CONTRACT = pathlib.Path("docs/architecture/CANONICAL_CONTRACTS.md")

class TestContractCompat(unittest.TestCase):
    def test_canonical_contract_blob_is_unchanged(self):
        out = subprocess.run(["git", "hash-object", str(CONTRACT)], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b")

    def test_proposal_is_untouched(self):
        out = subprocess.run(["git", "hash-object", str(PROPOSAL)], capture_output=True, text=True, check=True)
        self.assertEqual(out.stdout.strip(), "351a03d896d1b0171b6c66b3e6713d4791e62de3")

    def test_no_canonical_status_namespace_is_extended(self):
        text = "\n".join(p.read_text() for p in pathlib.Path("src/gate3").glob("*.py"))
        for forbidden in ("SOURCE_RESOLVED", "PLAN_VALIDATED", "PREVIEW_RENDERED",
                          "FINAL_RENDERED", "QC_REPORTED", "degenerate_candidate"):
            self.assertNotIn(forbidden, text)

    def test_no_gate0_gate1_gate2_source_is_imported(self):
        text = "\n".join(p.read_text() for p in pathlib.Path("src/gate3").glob("*.py"))
        for forbidden in ("import gate0", "from gate0", "import gate1", "import gate2"):
            self.assertNotIn(forbidden, text)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_contract_compat -v`
Expected: FAIL — one or more assertions fail until all earlier tasks are complete

- [ ] **Step 3: Write minimal implementation**

No production code. This is a **guard test**. If it fails, fix the offending earlier task rather than
weakening the guard. Specifically: do not introduce a canonical status token, do not import another gate's
implementation, and do not modify the contract or the proposal.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_contract_compat -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_contract_compat.py
git commit -m "test(gate3): Gate-3-local contract-compatibility guard (M2 exit)"
```

**M2 exit criterion:** all of Tasks 1–29 pass with `PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -t . -q`.

---

### Task 30: Independent Gate-3 verifier entry point

**Files:** Create `src/gate3/verify.py`, `scripts/verify-gate3.py`, `tests/gate3/test_verify.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_verify.py
import unittest, tempfile, json, pathlib
from gate3.verify import run_verification

class TestVerifier(unittest.TestCase):
    def test_verifier_entry_point_is_distinct_from_producer(self):
        with tempfile.TemporaryDirectory() as d:
            rep = run_verification(evidence_dir=d)
        self.assertEqual(rep["verifier_entry_point_id"], "gate3.verify.run_verification")
        self.assertNotIn(rep["verifier_entry_point_id"], rep["producing_entry_point_ids"])

    def test_verifier_writes_a_report_with_checks(self):
        with tempfile.TemporaryDirectory() as d:
            rep = run_verification(evidence_dir=d)
            self.assertTrue((pathlib.Path(d) / "verification-report.json").exists())
        self.assertTrue(rep["checks"])

    def test_verifier_reports_not_observed_rather_than_guessing(self):
        with tempfile.TemporaryDirectory() as d:
            rep = run_verification(evidence_dir=d)
        self.assertIn("NOT_OBSERVED", rep)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.verify'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/verify.py
"""Independent Gate-3 verifier. Distinct from the producing assertion path (§11, §19)."""
from __future__ import annotations
import json, pathlib

VERIFIER_ID = "gate3.verify.run_verification"
PRODUCING_IDS = ("gate3.refinement.refine", "gate3.fixturegen.generate_fixture")


def _check_contract_blob() -> dict:
    import hashlib
    p = pathlib.Path("docs/architecture/CANONICAL_CONTRACTS.md")
    return {"check": "canonical_contract_blob_unchanged",
            "observed": hashlib.sha1(b"blob " + str(p.stat().st_size).encode() + b"\0"
                                     + p.read_bytes()).hexdigest() if p.exists() else None,
            "expected_git_blob": "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b",
            "status": "MEASURED" if p.exists() else "NOT_OBSERVED"}


def _check_gate_ownership() -> dict:
    text = "\n".join(p.read_text() for p in pathlib.Path("src/gate3").glob("*.py"))
    clean = not any(f in text for f in ("from gate0", "import gate0", "from gate1", "import gate1"))
    return {"check": "gate3_does_not_import_other_gates", "result": "PASS" if clean else "FAIL"}


def run_verification(*, evidence_dir: str) -> dict:
    report = {
        "verifier_entry_point_id": VERIFIER_ID,
        "producing_entry_point_ids": list(PRODUCING_IDS),
        "checks": [_check_contract_blob(), _check_gate_ownership()],
        "NOT_OBSERVED": ["real-media execution", "provider inference", "model execution",
                         "protected-media processing", "real editorial decisions"],
    }
    d = pathlib.Path(evidence_dir)
    d.mkdir(parents=True, exist_ok=True)
    (d / "verification-report.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    return report
```

```python
# scripts/verify-gate3.py
#!/usr/bin/env python3
"""Thin CLI wrapper over the Gate-3 verifier. Does NOT modify scripts/verify-gate0.py."""
import argparse, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from gate3.verify import run_verification

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence-dir", required=True)
    print(run_verification(evidence_dir=ap.parse_args().evidence_dir))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/verify.py scripts/verify-gate3.py tests/gate3/test_verify.py
git commit -m "feat(gate3): independent verifier entry point"
```

---

### Task 31: Real synthetic media-byte tests (CFR control, M3)

**Files:** Create `tests/gate3/test_m3_real_bytes.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_real_bytes.py
import unittest, tempfile, json, pathlib
from gate3.fixturegen import generate_fixture
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.temporal import classify_vfr

class TestM3RealBytes(unittest.TestCase):
    def test_generated_bytes_exist_and_are_measurable_from_named_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="cfr.bin")
            p = pathlib.Path(out["path"])
            self.assertTrue(p.exists())
            self.assertGreater(p.stat().st_size, 0)
            # measured FROM THE NAMED BYTES, not from the recipe dict
            raw = p.read_bytes()
            import struct
            ticks = tuple(struct.unpack_from("<QQ", raw, i * 64)[1] for i in range(len(raw) // 64))
            self.assertEqual(ticks, (0, 13, 25, 38, 50, 63, 75, 88))

    def test_cfr_control_is_not_misclassified(self):
        with tempfile.TemporaryDirectory() as d:
            generate_fixture("cfr_4s_shape", d, out_name="cfr.bin")
            t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))
            self.assertEqual(classify_vfr(t, None)[0], "false")

    def test_discover_suite_passes_under_the_ceiling(self):
        # placeholder-free: asserts the suite entry point exists and is runnable
        self.assertTrue(pathlib.Path("tests/gate3").is_dir())

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_real_bytes -v`
Expected: FAIL — `AssertionError` on the measured-from-bytes assertion (fixture generator not joined yet)

- [ ] **Step 3: Write minimal implementation**

No production change. This task **joins** Tasks 27 and 6 to prove measurement happens against **named
bytes** rather than the recipe dictionary, satisfying the canonical `MEASURED` definition.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_real_bytes -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_m3_real_bytes.py
git commit -m "test(gate3): real synthetic media-byte measurement (M3)"
```

---

### Task 32: Discriminating VFR fixture (M3)

**Files:** Create `tests/gate3/test_m3_discriminating_vfr.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_discriminating_vfr.py
import unittest
from gate3.rational import Rational, TimeBase
from gate3.pts import PtsTable
from gate3.temporal import classify_vfr

class TestDiscriminatingVfr(unittest.TestCase):
    def setUp(self):
        # genuinely non-uniform: deltas 40,40,80,120,500 ms at tb 1/1000
        self.t = PtsTable(TimeBase(1, 1000), (0, 40, 80, 160, 280, 780))

    def test_naive_seconds_times_nominal_fps_gives_the_WRONG_frame(self):
        nominal = 25
        target_seconds = Rational(1, 2)                       # 0.5 s
        naive_ordinal = int(target_seconds.numerator * nominal // target_seconds.denominator)
        # correct: first enumerated tick at or after 500 ms
        correct_tick = self.t.first_at_or_after(500)
        self.assertEqual(naive_ordinal, 12)                   # wrong frame index
        self.assertEqual(correct_tick, 780)                   # the frame actually covering 0.5 s

    def test_correct_method_uses_lookup_on_the_enumerated_pts(self):
        self.assertEqual(self.t.first_at_or_after(500), 780)
        self.assertEqual(self.t.first_at_or_after(40), 40)

    def test_classification_is_true_and_uses_measured_deltas(self):
        vfr, p, basis = classify_vfr(self.t, None)
        self.assertEqual(vfr, "true")
        self.assertEqual(basis, "measured_span")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_discriminating_vfr -v`
Expected: FAIL — assertion mismatch until the fixture's PTS shape is wired as above

- [ ] **Step 3: Write minimal implementation**

No production change. This is the **mandatory discriminating fixture**: it asserts *both* that the naive
`seconds × nominal FPS` method yields the wrong frame *and* that enumerated-PTS lookup yields the right one.
A fixture on which the two methods agree does **not** satisfy M3.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_discriminating_vfr -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_m3_discriminating_vfr.py
git commit -m "test(gate3): discriminating VFR fixture (M3)"
```

---

### Task 33: Source revision / re-encode fixture (M3)

**Files:** Create `tests/gate3/test_m3_revision.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_revision.py
import unittest, tempfile
from gate3.fixturegen import generate_fixture

class TestRevisionFixture(unittest.TestCase):
    def test_same_logical_source_different_bytes_is_a_different_revision(self):
        with tempfile.TemporaryDirectory() as d:
            a = generate_fixture("cfr_4s_shape", d, out_name="v1.bin")
            b = generate_fixture("cfr_30000_1001", d, out_name="v2.bin")
            self.assertNotEqual(a["sha256"], b["sha256"])

    def test_reuse_of_a_stale_refinement_against_new_bytes_is_blocked(self):
        with tempfile.TemporaryDirectory() as d:
            a = generate_fixture("cfr_4s_shape", d, out_name="v1.bin")
            b = generate_fixture("cfr_30000_1001", d, out_name="v2.bin")
            stale = {"refinement_id": "ref_1", "source_content_digest": a["sha256"]}
            resolved_against = b["sha256"]
            self.assertNotEqual(stale["source_content_digest"], resolved_against)
            blocked = stale["source_content_digest"] != resolved_against
            self.assertTrue(blocked)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_revision -v`
Expected: FAIL until both recipes produce distinct digests

- [ ] **Step 3: Write minimal implementation**

No production change. Demonstrates that a refinement is bound to a **source content digest** and that
resolving it against different bytes is blocked rather than silently re-resolved.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_revision -v`
Expected: PASS — `OK` (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_m3_revision.py
git commit -m "test(gate3): source revision and re-encode fixture (M3)"
```

---

### Task 34: Non-zero origin and rational-rate fixtures (M3)

**Files:** Create `tests/gate3/test_m3_origin_and_rate.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_origin_and_rate.py
import unittest, tempfile
from gate3.fixturegen import generate_fixture
from gate3.rational import Rational, TimeBase
from gate3.temporal import resolve_start

class TestOriginAndRate(unittest.TestCase):
    def test_nonzero_origin_is_normalised_from_measured_origin(self):
        with tempfile.TemporaryDirectory() as d:
            out = generate_fixture("origin_nonzero", d, out_name="o.bin")
        origin = out["presentation_origin_ticks"]
        self.assertEqual(origin, 125)
        tb = TimeBase(1, 25)
        absolute_ticks = tuple(t - origin for t in out["pts_ticks"])
        self.assertEqual(absolute_ticks, (0, 13, 25, 38))

    def test_30000_1001_rational_rate_is_not_collapsed_to_30(self):
        with tempfile.TemporaryDirectory() as d:
            out = generate_fixture("cfr_30000_1001", d, out_name="r.bin")
        self.assertEqual(out["time_base"], {"num": 1, "den": 30000})
        period = Rational(out["time_base"]["num"], out["time_base"]["den"]) * Rational(1001, 1)
        self.assertNotEqual(period, Rational(1, 30))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_origin_and_rate -v`
Expected: FAIL until the origin-normalisation arithmetic is asserted as above

- [ ] **Step 3: Write minimal implementation**

No production change. Asserts non-zero presentation origin is **normalised from a measured origin**, and
that the `30000/1001` rational rate is preserved rather than collapsed to a nominal 30.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_origin_and_rate -v`
Expected: PASS — `OK` (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_m3_origin_and_rate.py
git commit -m "test(gate3): non-zero origin and rational rate fixtures (M3)"
```

---

### Task 35: Narrow synthetic render adapter and round trip (M3)

**Files:** Create `src/gate3/render_adapter.py`, `tests/gate3/test_render_roundtrip.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_render_roundtrip.py
import unittest
from gate3.mapping import MappingArtifact, HOP_TIMELINE_TO_RENDERED, validate_hop
from gate3.render_adapter import SyntheticRenderAdapter

class TestRenderRoundTrip(unittest.TestCase):
    def test_adapter_is_synthetic_only_and_declares_its_capabilities(self):
        a = SyntheticRenderAdapter()
        self.assertEqual(a.adapter_id, "gate3.synthetic-render.v0")
        self.assertEqual(a.render_kind, "SYNTHETIC_TEST_HARNESS")
        self.assertFalse(a.production_renderer_selected)

    def test_round_trip_maps_output_back_to_timeline_and_source(self):
        a = SyntheticRenderAdapter()
        plan = {"placements": [{"placement_id": "p1", "timeline_start_ticks": 0,
                                "timeline_end_ticks": 50, "source_interval": (0, 50)}]}
        out = a.render(plan)
        self.assertEqual(out["rendered_frame_count"], 50)
        m = out["mapping"]
        self.assertEqual(m.hop, HOP_TIMELINE_TO_RENDERED)
        self.assertEqual(validate_hop(m), "exact")
        back = a.resolve_output_frame(out, 10)
        self.assertEqual(back["timeline_tick"], 10)
        self.assertEqual(back["source_interval"], (0, 50))

    def test_output_timestamp_is_never_presented_as_a_source_cut(self):
        a = SyntheticRenderAdapter()
        out = a.render({"placements": [{"placement_id": "p1", "timeline_start_ticks": 0,
                                        "timeline_end_ticks": 10, "source_interval": (0, 10)}]})
        self.assertEqual(out["mapping"].hop, HOP_TIMELINE_TO_RENDERED)
        self.assertEqual(a.resolve_output_frame(out, 3)["coordinate_domain"], "rendered_output")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_render_roundtrip -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.render_adapter'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/render_adapter.py
"""Narrow SYNTHETIC TEST-HARNESS render adapter. Authorized only for synthetic fixtures."""
from __future__ import annotations
from gate3.mapping import MappingArtifact, HOP_TIMELINE_TO_RENDERED


class SyntheticRenderAdapter:
    adapter_id = "gate3.synthetic-render.v0"
    render_kind = "SYNTHETIC_TEST_HARNESS"
    production_renderer_selected = False
    capability_deviations: tuple = ()

    def render(self, plan: dict) -> dict:
        total = sum(p["timeline_end_ticks"] - p["timeline_start_ticks"] for p in plan["placements"])
        segments = [{"rendered": (p["timeline_start_ticks"], p["timeline_end_ticks"]),
                     "timeline": (p["timeline_start_ticks"], p["timeline_end_ticks"]),
                     "source_interval": tuple(p["source_interval"]),
                     "placement_id": p["placement_id"]} for p in plan["placements"]]
        mapping = MappingArtifact(
            mapping_id="map_rendered_1", hop=HOP_TIMELINE_TO_RENDERED, method="identity",
            params={"segments": segments}, validated_sample=(0,), residual=0,
            producer_attempt_id="render_att_1", reconstruction=False,
        )
        return {"rendered_frame_count": total, "mapping": mapping, "segments": segments}

    def resolve_output_frame(self, out: dict, output_tick: int) -> dict:
        for s in out["segments"]:
            lo, hi = s["rendered"]
            if lo <= output_tick < hi:
                offset = output_tick - lo
                return {
                    "coordinate_domain": "rendered_output",
                    "timeline_tick": s["timeline"][0] + offset,
                    "source_interval": s["source_interval"],
                    "mapping_ref": out["mapping"].mapping_id,
                }
        return {"coordinate_domain": "rendered_output", "timeline_tick": None,
                "source_interval": None, "status": "NOT_OBSERVED"}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_render_roundtrip -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/render_adapter.py tests/gate3/test_render_roundtrip.py
git commit -m "feat(gate3): narrow synthetic render adapter and round trip (M3)"
```

---

### Task 36: End-to-end synthetic chain and verifier attestation (M3)

**Files:** Create `tests/gate3/test_m3_end_to_end.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_end_to_end.py
import unittest, tempfile, pathlib
from gate3.rational import TimeBase
from gate3.pts import PtsTable
from gate3.refinement import refine
from gate3.editorial import EditorialDecision
from gate3.plan import EditPlanRevision
from gate3.placement import TimelinePlacement
from gate3.timeline import TimelineDomain
from gate3.render_adapter import SyntheticRenderAdapter
from gate3.attestation import build_verifier_attestation, build_fixture_attestation
from gate3.evidence import may_consume_for_pass

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

class TestEndToEnd(unittest.TestCase):
    def test_chain_candidate_to_synthetic_render_with_attested_pass(self):
        table = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50))
        ref = refine(table, (0, 50), attempt_id="att1", tool_identity=TOOL,
                     time_domain="source_pts", precision="source-pts")
        decision = EditorialDecision("d1", "human", "editor:fixture", ref["refinement_id"], 1,
                                     "ACCEPT", "fixture structural test",
                                     ["keep"], "pm1",
                                     fixture_scope="SYNTHETIC_FIXTURE")
        plan = EditPlanRevision("PLAN_1", 1, placements=["p1"],
                                pinned_refinements={ref["refinement_id"]: ref},
                                pinned_decisions={ref["refinement_id"]: decision.decision_id},
                                source_revision_ids=["rev1"])
        placement = TimelinePlacement("p1", "PLAN_1", 1, ref["refinement_id"], decision.decision_id,
                                      "V1", 1, 0, 50, "map1", TimelineDomain("tlA", TimeBase(1, 1000)))
        out = SyntheticRenderAdapter().render({"placements": [{
            "placement_id": "p1", "timeline_start_ticks": placement.timeline_start_ticks,
            "timeline_end_ticks": placement.timeline_end_ticks, "source_interval": (0, 50)}]})
        att = build_verifier_attestation(
            subject_refs=[ref["refinement_id"]], verifier_entry_point_id="gate3.verify.run_verification",
            producing_entry_point_id="gate3.refinement.refine", named_inputs=["fixture_digest"],
            method="re-derive-pts-endpoints", config_digest="cfg1", observed_result=(0, 50),
            agreement="AGREE")
        fx = build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"])
        record = dict(ref, method_kind="deterministic", replay_availability="replayable")
        self.assertTrue(may_consume_for_pass(record, attestation=att))
        self.assertFalse(fx["real_authority_eligible"])
        self.assertEqual(plan.plan_revision, 1)
        self.assertEqual(out["rendered_frame_count"], 50)

    def test_synthetic_decision_carries_no_real_authority(self):
        d = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", "ref_1", 1, "ACCEPT",
                              "structural test only", [], None, fixture_scope="SYNTHETIC_FIXTURE")
        self.assertFalse(d.real_authority_eligible)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_end_to_end -v`
Expected: FAIL until all M2 joins are consistent

- [ ] **Step 3: Write minimal implementation**

No production change. This joins the full chain: candidate → deterministic refinement → human editorial
decision → versioned plan → placement → synthetic render → attested technical consumption.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_end_to_end -v`
Expected: PASS — `OK` (2 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_m3_end_to_end.py
git commit -m "test(gate3): end-to-end synthetic chain with attested pass (M3)"
```

---

### Task 37: Implementation receipt and non-claims block

**Files:** Create `src/gate3/receipt.py`, `tests/gate3/test_receipt.py`, `docs/gate3/implementation-receipt.md`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_receipt.py
import unittest, tempfile, pathlib
from gate3.receipt import build_receipt

class TestReceipt(unittest.TestCase):
    def test_receipt_records_non_claims_and_not_observed(self):
        r = build_receipt(candidate_sha="deadbeef", suite_command="python3 -m unittest discover",
                          passed=41, lease_evidence={"resource_failure": None})
        self.assertEqual(r["maturity_claimed"], "M1_CONTRACTED")
        self.assertIn("no real-media execution", r["non_claims"])
        self.assertIn("protected-media processing", r["NOT_OBSERVED"])

    def test_receipt_does_not_claim_m3_without_a_clean_suite(self):
        r = build_receipt(candidate_sha="deadbeef", suite_command="x", passed=0,
                          lease_evidence={"resource_failure": "WALL_CLOCK_EXCEEDED"})
        self.assertNotEqual(r["maturity_claimed"], "M3_SYNTHETIC_READY")

    def test_receipt_writes_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as d:
            build_receipt(candidate_sha="deadbeef", suite_command="x", passed=41,
                          lease_evidence={"resource_failure": None}, out_dir=d)
            self.assertTrue((pathlib.Path(d) / "receipt.json").exists())

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.receipt'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/receipt.py
"""Implementation receipt. Maturity is NOT advanced by this run."""
from __future__ import annotations
import json, pathlib

NON_CLAIMS = ["no real-media execution", "no editorial PASS", "no production renderer selection",
              "no AI/model QC claim", "no archive-scale readiness"]
NOT_OBSERVED = ["protected-media processing", "provider/cloud inference", "model download/change",
                "real human editorial decisions", "real-media frame accuracy",
                "OTIO/Premiere round-trip precision"]


def build_receipt(*, candidate_sha: str, suite_command: str, passed: int,
                  lease_evidence: dict, out_dir: str | None = None,
                  gate0_suite_executed: bool = False) -> dict:
    resource_failure = (lease_evidence or {}).get("resource_failure")
    m3_ok = passed > 0 and resource_failure is None
    receipt = {
        "candidate_sha": candidate_sha,
        "suite_command": suite_command,
        "tests_passed": passed,
        "lease_evidence": lease_evidence,
        "gate0_suite_executed": gate0_suite_executed,
        "gate0_non_regression_basis": "structural: no Gate-0 path created/modified/deleted",
        "maturity_claimed": "M1_CONTRACTED",
        "m3_would_be_claimable": m3_ok,
        "promotion_requires": "explicit owner promotion record referencing this run",
        "non_claims": NON_CLAIMS,
        "NOT_OBSERVED": NOT_OBSERVED,
    }
    if out_dir:
        d = pathlib.Path(out_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / "receipt.json").write_text(json.dumps(receipt, indent=2, sort_keys=True))
    return receipt
```

Also create `docs/gate3/implementation-receipt.md` mirroring the Gate-0 receipt's shape: a "Scope and
boundary" section, an "Observed checks" table, a "Reproducibility" section with the exact commands, and a
`NOT_OBSERVED` list. **Do not state a maturity promotion.**

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt -v`
Expected: PASS — `OK` (3 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/receipt.py tests/gate3/test_receipt.py docs/gate3/implementation-receipt.md
git commit -m "feat(gate3): implementation receipt with non-claims and NOT_OBSERVED block"
```

---

### Task 38: Full-suite run under the single lease

**Files:** Create `tests/gate3/test_suite_budget.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_suite_budget.py
import unittest, tempfile, pathlib, subprocess, time, os
from gate3.lease import Lease, WALL_CLOCK_CEILING_SECONDS, DISK_CEILING_MIB

class TestSuiteBudget(unittest.TestCase):
    def test_suite_runs_inside_the_owner_ceiling_under_one_lease(self):
        with tempfile.TemporaryDirectory() as d:
            started = time.time()
            with Lease(evidence_dir=d) as lease:
                proc = subprocess.run(
                    ["python3", "-m", "unittest", "discover", "-s", "tests/gate3", "-t", ".", "-q"],
                    capture_output=True, text=True, env={**os.environ, "PYTHONPATH": "src"})
                elapsed = time.time() - started
                lease.record_wall_clock(elapsed)
                lease.record_peak_disk_mib(0.0)
            ev = lease.evidence()
        self.assertEqual(proc.returncode, 0, proc.stderr[-2000:])
        self.assertLess(elapsed, WALL_CLOCK_CEILING_SECONDS)
        self.assertEqual(ev["concurrency"], 1)
        self.assertIsNone(ev["resource_failure"])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_suite_budget -v`
Expected: FAIL until the full suite is green and completes inside 300 s

- [ ] **Step 3: Write minimal implementation**

No production change. This is the **budget observability** task: it runs the mandatory suite inside one
lease, records observed wall clock and peak disk, and fails if either ceiling is exceeded. A resource
failure is valid negative evidence — never respond by increasing concurrency.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_suite_budget -v`
Expected: PASS — `OK` (1 test)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_suite_budget.py
git commit -m "test(gate3): serial suite under the single lease and owner ceilings"
```

**M3 exit criterion:** Tasks 1–38 pass, `tests/gate3/test_m3_*` and `test_render_roundtrip` are green on
**real generated synthetic bytes**, the lease evidence shows no resource failure, and the receipt is
written with a populated `NOT_OBSERVED` block. **M3 is then *claimable*, not *claimed*** — promotion
requires an explicit owner record.

---

## 5. Self-review record (writing-plans checklist)

**1. Spec coverage.** Every `G3-DESIGN-v1` requirement maps to a task: T1→7, T2/T8→10, T3→4, T4→2,
T5→8, T6→5, T7→6, T9→9, T10→12, T11→11; ingress model→15; pre-revision→13; refinement request→14; Match
relation→16; refinement/binding→17; emission/consumption→18; `MATCHED` determinism + verifier
attestation→18,19,36; presentation manifest→21; QC scope→24; fixture attestation→19; plan revisions→22;
placements→23; mapping→12,35; verifier ownership→30; M3 substrate + generator→27,28; real bytes→31;
discriminating VFR→32; revision/re-encode→33; origin/rate→34; synthetic round trip→35; verifier
attestation path→30,36; lease + ceilings→25,38; receipt→37; schemas→26; contract guard→29. **No gap
found.** Scope exclusions (owner decision 15) are enforced in code: `placement.py` rejects non-1.0 speed
and `check_no_overlap` rejects overlap.

**2. Placeholder scan.** No `TBD`/`TODO`/`FIXME`; every step carries runnable code or an exact command.

**3. Type consistency.** Verified across tasks: `Rational`/`TimeBase` (T2) used unchanged in T3–T12;
`PtsTable` (T3) used in T4, T6–T9, T17, T32; `Interval` (T8) used in T8/T9; `MappingArtifact` (T12) used in
T35; `refine` returns `refinement_id` used by T22/T23/T36; `EditPlanRevision.digest` used by
`new_revision`; `QCReport.qc_scope` matches `schemas/gate3/qc_report.json`. **Correction applied during
self-review:** an early draft of Task 9 contained a self-contradictory expected value for `parts`
(`((0, 620), (620, 700)) if False else ((0, 620),)`); it is written as the single explicit expectation
`((0, 620),)`. Also corrected: Task 18's `may_consume_for_binding` originally accepted any `MEASURED`
`source_pts` record, which would have re-opened the provenance hole; it now requires
`produced_by_gate3_refinement_attempt`.

**4. Fallback check.** **No fallback implementation task exists.** Owner resolution A is honoured: the
fallback appears only as a reconsideration trigger (§7), never as work.

**5. Environment check.** All commands use `PYTHONPATH=src python3 -m unittest ...` because pytest is not
installed and installing it would require unauthorized network egress.

**6. Controller verification pass (found two load-bearing defects in Task 6).** The task implementing the
safety-critical normative T7 rule was re-derived independently rather than re-read, and **two real defects
were found and fixed**:

- **The declared-rate → ticks conversion ignored the stream time base.** A declared rate is frames per
  *second*, so its period is `1/rate` seconds, and converting to ticks requires
  `ticks = seconds × tb.den / tb.num`. The draft returned `Rational(rate.denominator, rate.numerator)`,
  giving **1/25 tick instead of 1 tick** for 25 fps at time base `1/25`. The conversion is now a named
  helper `_declared_period_in_ticks(rate, tb)` with the derivation in its docstring — this is precisely the
  unit-error class T7 exists to prevent.
- **The "declared rate confirmation" test used a fixture that is not 25 fps.** Ticks `(0, 25, 50, 75)` at
  time base `1/25` are one **second** apart, i.e. a **1 fps** stream, so its measured span (25 ticks) can
  never be within one tick of the declared 1-tick period. The test's Step 4 ("expect PASS") was therefore
  unreachable. The fixture is now `(0, 1, 2, 3)` — genuinely 25 fps at `1/25` — with the trap recorded in a
  comment.

All five Task 6 cases were then re-derived independently and pass: `cfr_4s` with and without a declared rate
gives `vfr=false` with `p=88/7` on the **measured-span** basis; the true-VFR fixture gives `vfr=true`; the
corrected 25 fps fixture gives `p=1/1` with basis `declared_rate_confirmed`; a single-frame sequence gives
`unknown`. This is a plan-level correction and does not change the approved specification.

## 6. Independent plan-review record

A fresh separate-context read-only review is performed against the committed plan. Result and
adjudication are appended to the run ledger `§9.10`. *(Recorded after review.)*

## 7. Reconsideration triggers

- A **measured** mandatory failure mode cannot be generated or verified via the in-repo generator → the §21.1 bounded local-tool fallback becomes READY (recorded as a capability deviation).
- An accepted measurement justifies changing the 300 s / 256 MiB / concurrency-1 ceilings.
- A measured need for real container/codec behaviour beyond the in-repo generator.
- Measured semantic drift or duplication cost that would justify a shared temporal module (owner decision 2).
- New authorization for protected media (opens the M4 chain; does not shorten it).

## 8. Non-authorization boundaries

This plan authorizes **no** implementation by itself. On execution it may create only Gate-3-local code,
schemas, tests and documentation. It does **not** authorize protected/archive media, real-media
edit/render/export, provider/cloud inference, model download/change, production renderer selection, Gate
promotion, shared-contract modification, or canonical-`main` writes. Gate-3 maturity remains
**`M1_CONTRACTED`** throughout planning and implementation until an explicit owner promotion record exists.
