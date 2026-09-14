# Gate 3 — Editing / QC Synthetic Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the owner-approved Gate-3 design specification (`G3-DESIGN-v1`) as bounded, Gate-3-local synthetic machinery that **implements the machinery and gathers evidence sufficient to form `M2_SCAFFOLDED` and `M3_SYNTHETIC_READY` certified candidates** — without ever touching protected media, providers, models, other gates, or canonical contracts.

**C-2 — maturity is never advanced by this plan.** "Reaching `M2_SCAFFOLDED` / `M3_SYNTHETIC_READY`" means forming a **certified candidate** and nothing more. It does **not** change the authoritative Gate-3 maturity token, which remains **`M1_CONTRACTED`** until an explicit human owner promotion record exists. Candidate evidence is not promotion.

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

**C-1 — working-directory precondition.** Every command in this plan executes **from the repository
root** unless an individual task explicitly says otherwise. All paths are repo-root-relative, and
Task 38's child subprocesses inherit the current working directory, so a run started elsewhere
invalidates the artifact-root and receipt paths.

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
| `pts.py` | Presentation PTS enumeration (non-decreasing), membership and bounds validation |
| `ordinal.py` | T2 frame ordinal basis and T8 DTS requirement |
| `timeline.py` | T11 timeline rational domain and intervals |
| `container.py` | ISO-BMFF timing measurement against named container bytes (M3) |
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
| `attestation.py` | Fixture-attestation representation only (verifier attestations are built by `verify.py`) |
| `fixturegen.py` | Pure in-repo deterministic synthetic media generator |
| `lease.py` | Heavy-execution lease evidence and 300 s / 256 MiB ceiling checks |
| `verify.py` | Independent Gate-3 verifier entry point |
| `receipt.py` | Implementation receipt; persisted-evidence loading; `NOT_OBSERVED` / non-claims |
| `schema_subset.py` | Narrow stdlib JSON-Schema subset validator (no third-party dependency) |
| `runmanifest.py` | Gate-3 run-manifest (Appendix A.12) producer |

### Tests — `tests/gate3/`

`__init__.py`, plus `fixtures/catalog.json` (recipes + oracles; **no binary media**) and
`fixtures/__init__.py`. Test modules are **not** strictly one-per-source-module: they are one per *task*
boundary. The full set is `test_smoke`, `test_rational`, `test_pts`, `test_temporal_snapping`,
`test_temporal_precision`, `test_temporal_vfr`, `test_temporal_tail`, `test_temporal_duration`,
`test_temporal_discontinuity`, `test_ordinal`, `test_timeline`, `test_mapping`, `test_prerevision`,
`test_refinement_request`, `test_ingress`, `test_relations`, `test_refinement`, `test_evidence`,
`test_attestation`, `test_editorial`, `test_presentation`, `test_plan`, `test_placement`, `test_qc`,
`test_lease`, `test_schemas`, `test_fixturegen`, `test_catalog`, `test_contract_compat`,
`test_container_timing`, `test_verify`, `test_m3_discriminating_vfr`, `test_m3_revision`,
`test_m3_origin_and_rate`, `test_render_roundtrip`, `test_m3_end_to_end`, `test_receipt`,
`test_suite_budget` — **38 modules**, matching every task's `Files:` line.

### Schemas — `schemas/gate3/`

`ingress_candidate.json`, `prerevision.json`, `refinement.json`, `editorial_decision.json`, `presentation_manifest.json`, `edit_plan_revision.json`, `timeline_placement.json`, `mapping_artifact.json`, `qc_report.json`, `verifier_attestation.json`, `fixture_attestation.json`, `run_manifest.json`.

### Other new files

- `scripts/verify-gate3.py` — thin CLI wrapper over `src/gate3/verify.py` (mirrors the Gate-0 verifier's role; does **not** modify `scripts/verify-gate0.py`).
- `scripts/make-gate3-receipt.py` — builds the receipt from a **real** verifier run (Task 37).
- `scripts/run-gate3-suite.sh` — the **authoritative** explicit per-module Gate-3 suite runner (Task 38; R-3).
- `docs/gate3/implementation-receipt.md` — receipt (mirrors `docs/gate0/implementation-receipt.md`).
- `docs/gate3/evidence/verification-report.json` — the PERSISTED verifier report the receipt consumes.
- `docs/gate3/evidence/` — persisted verifier reports, receipt and run manifest for the M3 run.
- `docs/gate3/run-manifest.json` — the Gate-3 run manifest instance produced by Task 38 (schema A.12).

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
    def covering_tick(self, tick: int) -> int | None          # last PTS <= tick (coverage)
    def ordinal_of(self, tick: int) -> int | None             # frame ordinal, exact match only
    def is_boundary_member(self, tick: int) -> bool

# temporal.py
class Interval:                      # frozen
    interval_id: str; time_domain: str; start_ticks: int; end_ticks: int
    endpoint_semantics: str          # "half_open"
    end_is_stream_tail: bool; precision: str

VFR = Literal["unknown", "false", "true"]
def classify_vfr(table: PtsTable, declared_rate: Rational | None) -> tuple
    # -> (vfr, p, basis, deviation)   # deviation is None or an inconsistency record (T7)
class SnapResult:                   # T3
    requested_ticks: int; resolved_ticks: int | None; policy: str
def resolve_start(table: PtsTable, requested_ticks: int) -> SnapResult
def resolve_end(table: PtsTable, requested_ticks: int) -> SnapResult
def duration_ticks(interval: Interval) -> int
DISCONTINUITY_GAP_MULTIPLE = 3          # T9 gap rule: delta > 3 x measured period (O-3)
    # Calibrated from the approved fixtures: the discriminating VFR fixture peaks at 1.71x the
    # measured period, while the approved gap fixtures are 3.79x (6 ticks) and 4.29x (7 ticks).
    # 3 lies strictly between, so VFR jitter is NOT split and real gaps ARE detected.
def detect_discontinuity(table: PtsTable, start_ticks: int, end_ticks: int) -> list[tuple[int, int]]

# ingress.py
DISPOSITIONS = ("ADMITTED", "REJECTED", "DOWNGRADED")
def observation_group_key(producer_kind, invocation_ref, config_digest, input_digests) -> str
def validate_candidate(raw: dict) -> dict        # -> {"disposition", "reason_codes", "downgrades", "record"}
def reject_predicate(raw: dict) -> list[str]     # evaluates BEFORE downgrade
# The admitted record carries the full Appendix A.1 required set; the implementation
# derives exactly TWO fields: observation_group_key and binding_eligible.

# refinement.py
def refine(table: PtsTable, requested: tuple[int, int], *, attempt_id: str,
           tool_identity: dict, time_domain: str, precision: str,
           retain_enumeration: bool = True, source_revision_id: str,
           source_content_digest: str, stream_index: int,
           declared_rate=None, container_path: str | None = None) -> dict
    # C2 record or {"blocked": ...}. M4: the stream-tail exception is RECOMPUTED from the
    # measured container record via tail_end; there is NO caller-owned `tail` verdict.
    # O-8: source_pts/source_frame ONLY; other domains -> {"blocked": "UNSUPPORTED_BINDING_DOMAIN"}
    # O-5: a non-PTS-member end is admitted only via validated `tail` facts
    # O-4: T7 classification/basis/deviation persisted in `validation_results`
def is_binding_eligible(record: dict) -> bool

# evidence.py
METHOD_KINDS = ("deterministic", "model_scored", "human_judged")
VERIFIER_PROVENANCE_FIELDS = (...)              # fields ONLY the verifier entry point computes
def method_kind_of(record) -> str
A10_REQUIRED_FIELDS = ("subject_assertion_refs","observed_result","NOT_OBSERVED","agreement")
A10_REQUIRED_PRESENT = ("independent_of_producer",)
def is_verifier_produced(attestation) -> bool   # full A.10-shaped check; a bare AGREE flag is NOT evidence
def subject_identity(record) -> str | None
def attestation_covers(attestation, record, source_content_digest) -> bool   # O-6 subject binding
def may_consume_for_binding(record) -> bool
def may_consume_for_pass(record, attestation, *, source_content_digest=None) -> bool

# attestation.py -- FIXTURE attestations ONLY. There is deliberately NO caller-facing
# verifier-attestation constructor: a caller-supplied `agreement` is not evidence.
def build_fixture_attestation(fixture_id, principal_kind, recipe_ref, recipe_digest,
                              oracle_refs, *, fixture_scope="SYNTHETIC_FIXTURE") -> dict

# fixturegen.py
def scratch_dir(name: str = "gate3")   # ctx mgr; honours GATE3_ARTIFACT_ROOT (F18)
def sample_deltas_from_pts(pts_ticks, tail_duration_ticks) -> tuple[int, ...]
def build_mp4(*, media_timescale, sample_deltas, media_time_offset=0,
              variant_tag=b"", declared_duration=None) -> bytes

# container.py
def parse_iso_bmff_timing(path) -> dict  # mdhd/stts/elst measurement + T1 container facts
                                         # + M-6 stream identity (stream_index/stream_count)

# mapping.py
class MappingArtifact:               # canonical Derived Artifact; provenance REQUIRED
    mapping_id, artifact_type, digest, parents, retention, availability, hop, method,
    params, validated_sample, residual, producer_attempt_id, reconstruction, ...
def missing_provenance(m: MappingArtifact) -> list[str]

# plan.py
class EditPlanRevision:
    ... plan_scope: "REAL" | "SYNTHETIC_FIXTURE"
    @property real_authority_eligible; @property export_eligible

class TimelinePlacement:              # A.7 field names win (O-2)
    placement_id, plan_id, plan_revision, source_interval_ref, editorial_decision_ref,
    track, order_index, timeline_start_ticks, timeline_end_ticks, mapping_artifact_ref,
    timeline_domain, playback_speed="1.0", transition="HARD_CUT", endpoint_semantics="half_open"
    def to_record(self) -> dict       # exact A.7 shape

# lease.py
WALL_CLOCK_CEILING_SECONDS = 300
DISK_CEILING_MIB = 256
MAX_CONCURRENCY = 1
class Lease:  # context manager; own monotonic wall clock + measured peak disk
    def __init__(self, *, evidence_dir: str, watched_dir: str | None = None)
    def sample_disk(self) -> None
    def heavy_child_enter(self) -> "Lease"        # MAT-7 observed-peak accounting
    def heavy_child_exit(self) -> None
    def mark_resource_failure(self, reason: str) -> None
    @property elapsed_seconds                      # valid WHILE held
    @property observed_wall_clock_seconds          # None until RELEASED

# verify.py
def build_verifier_attestation_from_re_derivation(*, subjects, container_path, config_digest,
                                                  expected_total_tests=None) -> dict
    # agreement, independent_of_producer and observed_result are COMPUTED, never caller-supplied
def run_verification(*, evidence_dir, subjects=None, container_path=None,
                     config_digest="gate3-default") -> dict

# receipt.py
def load_persisted_json(path, *, kind) -> tuple[dict | None, list[str]]
def measurement_record(measurement: dict) -> dict      # JSON-safe digest-bearing projection
def verify_verifier_report(report, *, subject_ref, source_content_digest)
    -> tuple[dict | None, list[str]]                   # STRUCTURAL validator; not sufficient alone
def build_receipt(*, candidate_sha, suite_command, passed,
                  verifier_report_path=None, container_measurement_path=None,
                  resource_evidence_path=None, subject_ref=None,
                  discriminating_report_path=None,
                  expected_verifier_attempt_id=None, out_dir=None,
                  gate0_suite_executed=False) -> dict
    # Takes PATHS to PERSISTED evidence and OPENS them. A truthy path is not evidence, and a
    # nonexistent / corrupt / mismatched / wrong-subject file can never make M3 claimable. The
    # attestation is bound to the source digest DERIVED from the persisted measurement. This is
    # structural, content-addressed provenance -- NOT cryptographic non-forgeability.
```

## 3. M2 vs M3 map and dependency order

**M2_SCAFFOLDED certified candidate** = Tasks 1–29 (declarative/machine-readable contracts, seams, the in-repo generator and catalog, guard tests; no real-byte measurement required). **M3_SYNTHETIC_READY certified candidate** = Tasks 30–38 (real generated synthetic bytes, discriminating fixtures, round trip, independent verification, receipt, budgeted suite) **and** M2 complete. These are **certified-candidate** states only: the authoritative Gate-3 maturity token remains `M1_CONTRACTED` until an explicit owner promotion record exists.

```
Task 1  package skeleton + stdlib unittest harness
  ├─ Task 2  rational / TimeBase ─┬─ Task 3  PtsTable ─┬─ Task 4   snapping (T3)
  │                               │                   ├─ Task 6   VFR (T7, normative)
  │                               │                   ├─ Task 7   tail (T1)
  │                               │                   ├─ Task 8   duration (T5)
  │                               │                   ├─ Task 9   discontinuity (T9)
  │                               │                   ├─ Task 10  ordinal / DTS (T2/T8)
  │                               │                   └─ Task 11  timeline domain (T11)
  │                               └─ Task 12  mapping artifacts + T10 hop validation
  ├─ Task 5   precision (T6)
  ├─ Task 13  pre-revision ── Task 14  refinement request
  ├─ Task 15  ingress ─┬─ Task 16  match relation
  │                    └─ Task 17  refinement (C2) ── Task 18  emission/consumption
  ├─ Task 19  fixture attestation
  ├─ Task 20  editorial (L2) ── Task 21  presentation manifest
  ├─ Task 22  edit-plan revisions (L3) ── Task 23  timeline placements (L4)
  ├─ Task 24  QC scope
  ├─ Task 25  lease + ceilings
  ├─ Task 26  machine-readable schemas (Appendix A)
  ├─ Task 27  generator ── Task 28  fixture catalog
  └─ Task 29  contract-compatibility guard            <-- final M2 check

M3
  Task 31  container timing measurement ─┬─ Task 30  independent verifier  (R-15: 31 BEFORE 30)
                                         ├─ Task 32  discriminating VFR
                                         ├─ Task 33  revision / re-encode
                                         ├─ Task 34  non-zero origin + rational rate
                                         └─ Task 36  end-to-end chain + verifier attestation
  Task 35  synthetic render adapter + round trip ── (round trip feeds Task 36)
  Task 37  implementation receipt + non-claims
  Task 38  authoritative serial suite runner + budgeted run   <-- final M3 check
```

**Tasks 1–29 are M2. Tasks 30–38 are M3.** Task **31** (container timing measurement) executes **before** Task **30** (ruling R-15), because the independent verifier re-derives from container bytes; Task 30 remains the first M3 *heading*. There is **no Task 39**. Every M3 task depends on its M2 prerequisites, and Tasks 27–28 (generator, catalog) implement M3 **prerequisites** while sitting inside the M2 numbering.

---

## 4. Tasks

### Task 1: Package skeleton and unittest harness

**Files:** Create `src/gate3/__init__.py`, `src/gate3/schema_subset.py`, `tests/gate3/__init__.py`,
`tests/gate3/test_smoke.py`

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

```python
# src/gate3/schema_subset.py
"""Narrow stdlib JSON-Schema subset validator. NO third-party dependency.

Supports exactly the keywords the Gate-3 schemas in Appendix A use: ``type`` (including a
type list), ``required``, ``properties``, ``additionalProperties`` (bool), ``enum``,
``const``, ``items``, ``minLength``, ``minimum``, and ``allOf`` with ``if``/``then``.
It lives in `src/` because it is used by PRODUCTION code (Task 37's receipt validates the
persisted verifier attestation against A.10) as well as by tests. It exists so Tasks 15, 26
and 37 can prove that REPRESENTATIVE RUNTIME RECORDS conform to the normative schemas,
instead of only proving that the schema files parse.
"""
from __future__ import annotations


def validate(instance, schema, path="$"):
    """Return a list of conformance errors (empty list == conforms)."""
    errors: list[str] = []
    _validate(instance, schema, path, errors)
    return errors


def _type_ok(value, t: str) -> bool:
    return {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
        "null": value is None,
    }[t]


def _validate(inst, schema, path: str, errors: list) -> None:
    if not isinstance(schema, dict):
        return
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(inst, t) for t in types):
            errors.append(f"{path}: expected {types}, got {type(inst).__name__}")
            return
    if "const" in schema and inst != schema["const"]:
        errors.append(f"{path}: expected const {schema['const']!r}, got {inst!r}")
    if "enum" in schema and inst not in schema["enum"]:
        errors.append(f"{path}: {inst!r} not in enum {schema['enum']}")
    if isinstance(inst, str) and "minLength" in schema and len(inst) < schema["minLength"]:
        errors.append(f"{path}: shorter than minLength {schema['minLength']}")
    if isinstance(inst, int) and not isinstance(inst, bool) and "minimum" in schema \
            and inst < schema["minimum"]:
        errors.append(f"{path}: below minimum {schema['minimum']}")
    for clause in schema.get("allOf", []):
        if "if" in clause:
            if not validate(inst, clause["if"], path):      # condition satisfied
                _validate(inst, clause.get("then", {}), path, errors)
        else:
            _validate(inst, clause, path, errors)
    if isinstance(inst, dict):
        for key in schema.get("required", []):
            if key not in inst:
                errors.append(f"{path}: missing required {key!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in inst:
                if key not in props:
                    errors.append(f"{path}: additional property {key!r} not admitted")
        for key, sub in props.items():
            if key in inst:
                _validate(inst[key], sub, f"{path}.{key}", errors)
    if isinstance(inst, list) and "items" in schema:
        for i, item in enumerate(inst):
            _validate(item, schema["items"], f"{path}[{i}]", errors)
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

    def test_covering_tick_returns_the_frame_actually_on_screen(self):
        # 500 lies beyond the last PTS (88) but INSIDE the final frame's extent.
        self.assertEqual(self.t.covering_tick(500), 88)
        self.assertIsNone(self.t.first_at_or_after(500))     # snapping past EOF is None
        self.assertEqual(self.t.covering_tick(0), 0)
        self.assertIsNone(self.t.covering_tick(-1))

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
        if any(a > b for a, b in zip(self.ticks, self.ticks[1:])):
            raise ValueError("presentation-order PTS must be non-decreasing; "
                             "an unsorted tuple makes bisect lookups silently wrong")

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

    def covering_tick(self, tick: int) -> int | None:
        """The PTS of the frame COVERING `tick` (the last frame that has started).

        `first_at_or_after` returns None past the final PTS, which is correct for
        snapping but wrong for "which frame is on screen at t" -- the final frame
        covers [last_pts, last_pts + tail). Use this for coverage questions.
        """
        i = bisect_right(self.ticks, tick)
        return self.ticks[i - 1] if i > 0 else None

    def ordinal_of(self, tick: int) -> int | None:
        i = bisect_left(self.ticks, tick)
        return i if i < len(self.ticks) and self.ticks[i] == tick else None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_pts -v`
Expected: PASS — `OK` (7 tests)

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
        vfr, p, basis, deviation = classify_vfr(t, declared_rate=None)
        self.assertEqual(vfr, "false")
        self.assertEqual(p, Rational(88, 7))
        self.assertEqual(basis, "measured_span")

    def test_declared_rate_first_would_be_wrong_and_is_not_used(self):
        # r_frame_rate=25 declared over tb 1/25 means one frame period == 1 tick,
        # which is INCONSISTENT with the enumerated 13/12-tick spacing. Normative T7
        # must let the MEASURED span govern, NOT force p=1 (which would mark every
        # delta non-conforming and return vfr=true, misclassifying a CFR control).
        t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))
        vfr, p, basis, deviation = classify_vfr(t, declared_rate=Rational(25, 1))
        self.assertEqual(vfr, "false")
        self.assertEqual(basis, "measured_span")

    def test_true_vfr_detected(self):
        t = PtsTable(TimeBase(1, 1000), (0, 40, 80, 160, 280, 780))
        vfr, _, _, _ = classify_vfr(t, declared_rate=None)
        self.assertEqual(vfr, "true")

    def test_matching_declared_rate_is_accepted_as_confirmation(self):
        # At tb 1/25 a 25 fps stream has ticks ONE apart (1 tick == 1/25 s == one
        # frame period). NOTE: (0, 25, 50, 75) at tb 1/25 would be a 1 fps stream and
        # is NOT a 25 fps fixture -- do not use it here.
        t = PtsTable(TimeBase(1, 25), (0, 1, 2, 3))
        vfr, p, basis, deviation = classify_vfr(t, declared_rate=Rational(25, 1))
        self.assertEqual(vfr, "false")
        self.assertEqual(p, Rational(1, 1))
        self.assertEqual(basis, "declared_rate_confirmed")

    def test_insufficient_sequence_is_unknown(self):
        t = PtsTable(TimeBase(1, 25), (0,))
        vfr, p, basis, deviation = classify_vfr(t, declared_rate=None)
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


def classify_vfr(table: PtsTable, declared_rate: Rational | None) -> tuple:
    """Normative T7: measured span is PRIMARY; a declared rate only CONFIRMS.

    Returns `(vfr, p, basis, deviation)`. `deviation` is None, or a record of the
    declared rate's inconsistency (T7 requires the inconsistency be RECORDED, not
    silently discarded).
    """
    ticks = table.ticks
    n = len(ticks)
    if n < 2:
        return ("unknown", None, "insufficient_sequence", None)
    p_measured = Rational(ticks[-1] - ticks[0], n - 1)
    p, basis, deviation = p_measured, "measured_span", None
    if declared_rate is not None:
        p_declared = _declared_period_in_ticks(declared_rate, table.time_base)
        if _within_one_tick(p_declared, p_measured):
            p, basis = p_declared, "declared_rate_confirmed"
        else:
            deviation = {
                "kind": "DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE",
                "declared_period_ticks": f"{p_declared.numerator}/{p_declared.denominator}",
                "measured_period_ticks": f"{p_measured.numerator}/{p_measured.denominator}",
                "governing_basis": "measured_span",
            }
    deltas = [ticks[i + 1] - ticks[i] for i in range(n - 1)]
    verdict = "false" if all(_within_one_tick(Rational(d, 1), p) for d in deltas) else "true"
    return (verdict, p, basis, deviation)
```

The Task 6 test gains the deviation case, and every existing unpack is updated to the 4-tuple:

```python
    def test_inconsistent_declared_rate_is_RECORDED_as_a_deviation(self):
        t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50, 63, 75, 88))
        vfr, p, basis, deviation = classify_vfr(t, declared_rate=Rational(25, 1))
        self.assertEqual(vfr, "false")
        self.assertEqual(basis, "measured_span")
        self.assertEqual(deviation["kind"], "DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE")
        self.assertEqual(deviation["governing_basis"], "measured_span")

    def test_confirming_declared_rate_records_no_deviation(self):
        t = PtsTable(TimeBase(1, 25), (0, 1, 2, 3))
        _vfr, _p, basis, deviation = classify_vfr(t, declared_rate=Rational(25, 1))
        self.assertEqual(basis, "declared_rate_confirmed")
        self.assertIsNone(deviation)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_vfr -v`
Expected: PASS — `OK` (7 tests)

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
        # T1: with no measured end boundary and no recorded uniform regime, the tail's
        # true end is unobservable -> explicit stream-tail marker, UNCERTAIN, not binding.
        te = tail_end(self.t)
        self.assertTrue(te.end_is_stream_tail)
        self.assertEqual(te.extent_state, "UNCERTAIN")
        self.assertFalse(te.binding_eligible)
        self.assertIsNone(te.end_ticks)
        self.assertIsNone(te.derivation)

    def test_measured_extent_from_container_facts_is_derived_not_observed(self):
        te = tail_end(self.t, container_facts={"nb_frames": 4, "duration_ts": 51})
        self.assertEqual(te.end_ticks, 51)          # last_pts 38 + 13
        self.assertEqual(te.extent_state, "DERIVED_NOT_OBSERVED")
        self.assertTrue(te.binding_eligible)

    def test_last_pts_plus_delta_requires_recorded_uniform_regime(self):
        with self.assertRaises(ValueError):
            tail_end(self.t, last_delta_ticks=13, rate_regime="non_uniform")

    def test_inconsistent_container_facts_are_rejected_not_trusted(self):
        with self.assertRaises(ValueError):
            tail_end(self.t, container_facts={"nb_frames": 99, "duration_ts": 51})

    def test_declared_duration_that_contradicts_the_sequence_cannot_bind(self):
        # MAT-1: a MISMATCH duration is reported by the measurement and must NOT become a
        # binding-eligible tail boundary.
        te = tail_end(self.t, container_facts={"nb_frames": 4, "duration_ts": 51,
                                               "duration_consistency": "MISMATCH"})
        self.assertTrue(te.end_is_stream_tail)
        self.assertEqual(te.extent_state, "UNCERTAIN")
        self.assertFalse(te.binding_eligible)
        self.assertIsNone(te.end_ticks)

    def test_recorded_uniform_regime_derivation_is_named(self):
        te = tail_end(self.t, last_delta_ticks=13, rate_regime="uniform")
        self.assertTrue(te.binding_eligible)
        self.assertEqual(te.derivation, "last_pts + uniform_delta")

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
    derivation: str | None = None


def tail_end(table: PtsTable, *, container_facts: dict | None = None,
             last_delta_ticks: int | None = None, rate_regime: str | None = None) -> TailEnd:
    """T1. The tail's true end is unobservable, so a measured end BOUNDARY is required to
    bind -- and it is admissible ONLY when derived from recorded container facts
    (`duration_ts`/`nb_frames` CONSISTENT with the enumerated PTS sequence).

    MAT-1: consistency is not optional. When the container's declared duration contradicts
    the enumerated sequence (`duration_consistency == "MISMATCH"`), the facts are NOT usable
    as T1 container facts, so the result is an UNCERTAIN, NON-binding tail -- never a
    binding boundary derived from a duration the sequence contradicts.
    """
    last = table.ticks[-1]
    measured_extent_ticks = None
    if container_facts is not None:
        nb = container_facts.get("nb_frames")
        dur = container_facts.get("duration_ts")
        if nb is None or dur is None:
            raise ValueError("container facts must include nb_frames and duration_ts")
        if nb != len(table.ticks):
            raise ValueError("nb_frames is inconsistent with the enumerated PTS sequence")
        consistency = container_facts.get("duration_consistency")
        if consistency is not None and consistency != "MATCH":
            return TailEnd(None, True, "UNCERTAIN", False, derivation=None)
        implied = dur - last
        if implied <= 0:
            raise ValueError("duration_ts does not extend beyond the last PTS")
        measured_extent_ticks = implied
    if measured_extent_ticks is not None:
        return TailEnd(last + measured_extent_ticks, True, "DERIVED_NOT_OBSERVED", True,
                       derivation="duration_ts - last_pts")
    if last_delta_ticks is not None:
        if rate_regime != "uniform":
            raise ValueError("last-delta tail extent requires a recorded uniform regime")
        return TailEnd(last + last_delta_ticks, True, "DERIVED_NOT_OBSERVED", True,
                       derivation="last_pts + uniform_delta")
    return TailEnd(None, True, "UNCERTAIN", False)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_tail -v`
Expected: PASS — `OK` (6 tests)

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
from gate3.temporal import (DISCONTINUITY_GAP_MULTIPLE, detect_discontinuity,
                            subdivide_on_discontinuity)

class TestDiscontinuity(unittest.TestCase):
    def setUp(self):
        # 40ms deltas then a 500ms gap at index 4
        self.t = PtsTable(TimeBase(1, 1000), (0, 40, 80, 120, 620, 660, 700))

    def test_gap_is_detected(self):
        gaps = detect_discontinuity(self.t, 0, 700)
        self.assertEqual(gaps, [(120, 620)])

    def test_spanning_interval_is_split_at_the_gap_and_never_spans_it(self):
        parts, gaps = subdivide_on_discontinuity(self.t, 0, 700)
        # (0,120) ends at the gap boundary; (620,700) is the separate remainder.
        # Accumulating this to a single (0,620) would SPAN the gap and violate T9.
        self.assertEqual(parts, ((0, 120), (620, 700)))
        self.assertEqual(gaps, [(120, 620)])
        for lo, hi in parts:
            self.assertEqual(detect_discontinuity(self.t, lo, hi), [])

    def test_backwards_pts_is_rejected_at_construction_not_silently_bisected(self):
        # Presentation order is non-decreasing by definition, and `bisect`-based lookup
        # is silently wrong on an unsorted tuple, so a backwards jump is a hard error.
        with self.assertRaises(ValueError):
            PtsTable(TimeBase(1, 1000), (0, 40, 80, 20, 60))

    def test_no_gap_returns_single_interval(self):
        t = PtsTable(TimeBase(1, 1000), (0, 40, 80))
        parts, gaps = subdivide_on_discontinuity(t, 0, 80)
        self.assertEqual(parts, ((0, 80),))
        self.assertEqual(gaps, [])

    def test_vfr_nonuniformity_alone_is_not_a_T9_discontinuity(self):
        # O-3: T7 classifies measured timestamp NON-UNIFORMITY; T9 protects against a real
        # continuity break. The approved discriminating VFR shape varies by 40/40/80/120 ticks
        # around a 70-tick period, and must NOT be split merely because its deltas vary.
        vfr = PtsTable(TimeBase(1, 1000), (0, 40, 80, 160, 280))
        self.assertEqual(detect_discontinuity(vfr, 0, 280), [])
        parts, gaps = subdivide_on_discontinuity(vfr, 0, 280)
        self.assertEqual(parts, ((0, 280),))
        self.assertEqual(gaps, [])

    def test_the_gap_rule_is_an_explicit_multiple_of_the_measured_period(self):
        # The rule is stated as an implementation mechanic, not "any non-conforming delta".
        self.assertEqual(DISCONTINUITY_GAP_MULTIPLE, 3)
        # A long run of uniform deltas plus ONE material jump: the jump is detected. The
        # interval is half-open, so the sequence continues past the jump.
        jumpy = PtsTable(TimeBase(1, 1000),
                         (0, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1800, 1900))
        self.assertEqual(detect_discontinuity(jumpy, 0, 1900), [(900, 1800)])
        # The same uniform shape with NO jump has no gap at all.
        uniform = PtsTable(TimeBase(1, 1000), tuple(range(0, 1000, 100)))
        self.assertEqual(detect_discontinuity(uniform, 0, 900), [])

    def test_gap_detection_does_not_gate_on_the_T7_verdict(self):
        # A uniform sequence has no gaps even though T7 reports vfr=false; a gapped sequence
        # is detected even though its overall verdict is vfr=true. The two are independent.
        cfr = PtsTable(TimeBase(1, 1000), (0, 100, 200, 300, 400))
        self.assertEqual(detect_discontinuity(cfr, 0, 400), [])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_temporal_discontinuity -v`
Expected: FAIL — `ImportError: cannot import name 'DISCONTINUITY_GAP_MULTIPLE' from
'gate3.temporal'` (the import list names `DISCONTINUITY_GAP_MULTIPLE` first, and Python reports
the first missing binding)

- [ ] **Step 3: Write minimal implementation** (append to `src/gate3/temporal.py`)

```python
#: O-3 implementation mechanic. T7 and T9 are DISTINCT: T7 classifies measured timestamp
#: non-uniformity, while T9 protects against an actual continuity break. A delta is therefore
#: a T9 gap only when it is MATERIALLY LARGER than the local measured period -- an explicit
#: multiple, not merely "non-conforming". Ordinary VFR jitter is NOT a continuity break, and
#: this detector deliberately does NOT gate on the T7 verdict.
#:
#: The multiple is calibrated from the APPROVED fixtures, not chosen for convenience:
#:   * discriminating VFR fixture (0,40,80,160,280): p = 70, largest delta 120 -> 1.71x  (no gap)
#:   * approved gap fixture, 6 ticks (0,40,80,120,620,660): p = 132,  gap 500 -> 3.79x  (gap)
#:   * approved gap fixture, 7 ticks (0,40,80,120,620,660,700): p = 700/6, gap 500 -> 4.29x (gap)
#: 3 lies strictly between 1.71 and 3.79, so every approved fixture is classified as intended.
DISCONTINUITY_GAP_MULTIPLE = 3


def detect_discontinuity(table: PtsTable, start_ticks: int, end_ticks: int) -> list[tuple[int, int]]:
    """T9. A 'gap' is a delta MATERIALLY LARGER than the LOCAL norm of the sequence.

    M5: the reference must be LOCAL/ROBUST, not the global mean. A single large gap inflates the
    mean enough to hide itself on short sequences -- e.g. for (0,40,80,120,620) the mean is 155,
    so a 500-tick delta is NOT > 3 x 155 and the identical approved gap went undetected. The
    MEDIAN of the interval's deltas is unaffected by how large the outlier is, so the same 3x rule
    now catches it while still leaving ordinary VFR variation alone.

    Recomputed against the approved fixtures with a median reference of 3 x median(deltas):
      * CFR control (0,40,80,120,160): median 40, threshold 120, deltas 40 -> no gap
      * discriminating VFR (0,40,80,160,280): median 60, threshold 180, max delta 120 -> no gap
      * approved gap, 6 ticks (0,40,80,120,620,660): median 40, 500 > 120 -> gap
      * approved gap, 7 ticks (...,620,660,700): median 40, 500 > 120 -> gap
      * reported short sequence (0,40,80,120,620): median 40, 500 > 120 -> gap
    """
    # INCLUSIVE of `end_ticks`: for a refinement interval [start, end) the delta INTO the end
    # boundary lies inside the interval, and excluding it let a gap that lands exactly on the
    # requested end go undetected.
    ticks = [t for t in table.ticks if start_ticks <= t <= end_ticks]
    if len(ticks) < 2:
        return []
    deltas = [b - a for a, b in zip(ticks, ticks[1:])]
    ordered = sorted(deltas)
    n = len(ordered)
    median = ordered[n // 2] if n % 2 else (ordered[n // 2 - 1] + ordered[n // 2]) // 2
    if median <= 0:
        return []          # no measurable local norm -> no continuity break can be claimed
    threshold = DISCONTINUITY_GAP_MULTIPLE * median
    return [(a, b) for a, b in zip(ticks, ticks[1:]) if (b - a) > threshold]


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
Expected: PASS — `OK` (7 tests)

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
        m = MappingArtifact("m1", "mapping_artifact", "d1", ("ref1",), "RETAIN", "AVAILABLE",
                            HOP_SOURCE_PTS_TO_FRAME, method="identity",
                            params={"offset": 0, "scale_num": 1, "scale_den": 1},
                            validated_sample=(0, 13, 25), residual=0,
                            producer_attempt_id="att_m1")
        self.assertEqual(validate_hop(m), "exact")

    def test_nonzero_residual_is_quantized_with_bound(self):
        m = MappingArtifact("m2", "mapping_artifact", "d2", ("ref1",), "RETAIN", "AVAILABLE",
                            HOP_SOURCE_PTS_TO_FRAME, method="affine",
                            params={"offset": 1, "scale_num": 1, "scale_den": 1},
                            validated_sample=(0, 13), residual=1,
                            producer_attempt_id="att_m2")
        self.assertEqual(validate_hop(m), "quantized")

    def test_unbounded_residual_is_unverified_and_cannot_bind(self):
        m = MappingArtifact("m3", "mapping_artifact", "d3", ("ref1",), "RETAIN", "AVAILABLE",
                            HOP_SOURCE_PTS_TO_FRAME, method="affine", params={},
                            validated_sample=(), residual=None,
                            producer_attempt_id="att_m3")
        self.assertEqual(validate_hop(m), "unverified")
        self.assertFalse(m.may_support_binding())

    def test_piecewise_is_default_and_affine_is_declared_degenerate(self):
        m = MappingArtifact("m4", "mapping_artifact", "d4", ("ref1",), "RETAIN", "AVAILABLE",
                            HOP_SOURCE_PTS_TO_FRAME, method="piecewise",
                            params={"segments": []}, validated_sample=(0,), residual=0,
                            producer_attempt_id="att_m4")
        self.assertEqual(m.mapping_form, "piecewise_segments")

    def test_exactness_tokens_are_not_method_tokens(self):
        # M-4: A.8 keeps `method` and `exactness` in SEPARATE vocabularies. Admitting an
        # exactness token as `method` let a real artifact emit a record A.8 rejects.
        for token in ("exact", "quantized", "unverified"):
            with self.assertRaises(ValueError, msg=token):
                MappingArtifact("m", "mapping_artifact", "d1", ("ref1",), "RETAIN", "AVAILABLE",
                                HOP_SOURCE_PTS_TO_FRAME, method=token, params={},
                                validated_sample=(0, 1), residual=0, producer_attempt_id="a1")

    def test_exactness_is_emitted_from_its_own_vocabulary(self):
        # M-4: the projection carries `exactness` derived from the measured hop validation, so
        # `method` never has to stand in for it.
        m = MappingArtifact("m1", "mapping_artifact", "d1", ("ref1",), "RETAIN", "AVAILABLE",
                            HOP_SOURCE_PTS_TO_FRAME, method="identity", params={},
                            validated_sample=(0, 1), residual=0, producer_attempt_id="a1")
        self.assertEqual(m.to_record()["method"], "identity")
        self.assertEqual(m.to_record()["exactness"], "exact")
        # a quantized hop reports quantized, NOT the method token
        q = MappingArtifact("m2", "mapping_artifact", "d2", ("ref1",), "RETAIN", "AVAILABLE",
                            HOP_SOURCE_PTS_TO_FRAME, method="affine", params={},
                            validated_sample=(0, 1), residual=3, producer_attempt_id="a1")
        self.assertEqual(q.to_record()["exactness"], "quantized")

    def test_an_explicit_exactness_outside_its_vocabulary_is_rejected(self):
        for token in ("identity", "affine", "nonsense"):
            with self.assertRaises(ValueError, msg=token):
                MappingArtifact("m", "mapping_artifact", "d1", ("ref1",), "RETAIN", "AVAILABLE",
                                HOP_SOURCE_PTS_TO_FRAME, method="identity", params={},
                                validated_sample=(0, 1), residual=0, producer_attempt_id="a1",
                                exactness=token)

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
#: A.8's admitted `method` vocabulary (M10: enforced at the producer).
#: M-4: A.8 keeps the mapping METHOD and its EXACTNESS in SEPARATE vocabularies.
#: `exact`/`quantized`/`unverified` are exactness tokens, NOT method tokens; admitting them as
#: `method` let a real MappingArtifact emit a record its own normative schema rejects.
METHOD_TOKENS = ("identity", "affine", "frame_list", "piecewise")
EXACTNESS_TOKENS = ("exact", "quantized", "unverified")


@dataclass(frozen=True)
class MappingArtifact:
    # Canonical Derived-Artifact identity/provenance is REQUIRED: a mapping artifact
    # cannot be emitted without it (CANONICAL_CONTRACTS section 1).
    mapping_id: str
    artifact_type: str                # const "mapping_artifact"
    digest: str
    parents: tuple[str, ...]
    retention: str
    availability: str
    hop: str
    method: str                       # identity | affine | frame_list | piecewise
    params: dict
    validated_sample: tuple[int, ...]
    residual: int | None
    producer_attempt_id: str | None = None
    reconstruction: bool = False
    digest_algorithm: str = "sha256"
    parent_artifact_digest: str | None = None
    derivations: tuple[str, ...] = field(default_factory=tuple)
    #: M-4: A.8's `exactness`. Declared LAST so every existing positional construction is
    #: unaffected. When omitted the runtime derives it from the measured hop validation.
    exactness: str | None = None

    def __post_init__(self) -> None:
        if self.hop not in HOPS:
            raise ValueError(f"unknown hop: {self.hop}")
        if self.artifact_type != "mapping_artifact":
            raise ValueError("artifact_type must be mapping_artifact")
        if not self.digest:
            raise ValueError("a mapping artifact requires a content digest")
        if not self.parents:
            raise ValueError("a mapping artifact requires at least one parent ref")
        if not self.retention or not self.availability:
            raise ValueError("retention and availability are required")
        # MAT-10: A.8 requires a minLength-1 `producer_attempt_id`, so the runtime enforces it
        # instead of leaving every instance non-admissible.
        if not self.producer_attempt_id:
            raise ValueError("a mapping artifact requires a producer_attempt_id")
        # M10: A.8 constrains method/validated_sample/residual. Enforcing them at the producer
        # means a record cannot be emitted and only rejected later by a schema test.
        if self.method not in METHOD_TOKENS:
            raise ValueError(f"method must be one of {METHOD_TOKENS}, got {self.method!r}")
        # M-4: exactness is constrained by its OWN A.8 vocabulary, never by the method tokens.
        if self.exactness is not None and self.exactness not in EXACTNESS_TOKENS:
            raise ValueError(
                f"exactness must be one of {EXACTNESS_TOKENS}, got {self.exactness!r}")
        if not all(isinstance(s, int) and not isinstance(s, bool) for s in self.validated_sample):
            raise ValueError("validated_sample must be a sequence of integers")
        if self.residual is not None and (not isinstance(self.residual, int)
                                          or isinstance(self.residual, bool)):
            raise ValueError("residual must be an integer or None")

    @property
    def mapping_form(self) -> str:
        return "affine" if self.method in ("identity", "affine") else "piecewise_segments"

    def to_record(self) -> dict:
        """The persisted Appendix A.8 shape, including the COMPUTED `mapping_form` (MAT: the
        schema requires it, so a projection that omitted it would be non-admissible)."""
        return {
            "mapping_id": self.mapping_id,
            "artifact_type": self.artifact_type,
            "digest": self.digest,
            "parents": list(self.parents),
            "producer_attempt_id": self.producer_attempt_id,
            "retention": self.retention,
            "availability": self.availability,
            "hop": self.hop,
            "method": self.method,
            "mapping_form": self.mapping_form,
            # M-4: A.8 admits `exactness` from its own vocabulary, so a method token can never
            # stand in for it. Emit the measured classification unless one was pinned explicitly.
            "exactness": self.exactness or validate_hop(self),
            # BLK-3: A.8 declares validated_sample as {"type":"array"}. A tuple is not a JSON
            # array, so the projection must emit a LIST or every instance fails its own schema.
            "validated_sample": list(self.validated_sample),
            "residual": self.residual,
            "reconstruction": self.reconstruction,
        }

    def may_support_binding(self) -> bool:
        return (not self.reconstruction) and self.residual is not None and bool(self.validated_sample)


def missing_provenance(m: MappingArtifact) -> list[str]:
    """A mapping artifact may not be EMITTED or consumed for PASS without its
    canonical Derived-Artifact provenance."""
    missing = []
    for attr in ("mapping_id", "artifact_type", "digest", "parents", "producer_attempt_id",
                 "retention", "availability"):
        if not getattr(m, attr):
            missing.append(attr)
    return missing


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
Expected: PASS — `OK` (7 tests)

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
from gate3.prerevision import PreRevisionRecord, ResolvedInterval, resolve_prerevision

class TestPreRevision(unittest.TestCase):
    def test_prerevision_carries_no_interval(self):
        r = PreRevisionRecord("pr1", occurrence_ref="drive://x", revision_resolution="PENDING")
        self.assertIsNone(r.interval)
        self.assertFalse(r.refinement_eligible)

    def test_occurrence_ref_cannot_occupy_source_revision_slot(self):
        with self.assertRaises(ValueError):
            PreRevisionRecord("pr1", occurrence_ref="", revision_resolution="PENDING",
                              source_revision_id="path/to/file.mov")

    def test_resolution_supersedes_with_a_TYPED_interval_bearing_record(self):
        # O-9: the successor is a typed record carrying an explicit supersession link, not an
        # untyped orphan dict and not a thirteenth schema.
        r = PreRevisionRecord("pr1", occurrence_ref="drive://x", revision_resolution="PENDING")
        new = resolve_prerevision(r, source_revision_id="rev_abc", supersedes=r.record_id,
                                  interval_ref="iv_successor")
        self.assertIsInstance(new, ResolvedInterval)
        self.assertEqual(new.source_revision_id, "rev_abc")
        self.assertEqual(new.supersedes, "pr1")
        self.assertNotEqual(new.record_id, "pr1")
        self.assertTrue(new.refinement_eligible)

    def test_a_resolution_must_name_a_different_source_revision(self):
        r = PreRevisionRecord("pr1", occurrence_ref="drive://x", revision_resolution="PENDING")
        with self.assertRaises(ValueError):
            resolve_prerevision(r, source_revision_id="", supersedes=r.record_id,
                                interval_ref="iv_successor")

    def test_the_successor_projects_into_the_existing_A1_envelope(self):
        r = PreRevisionRecord("pr1", occurrence_ref="drive://x", revision_resolution="PENDING")
        fields = resolve_prerevision(r, source_revision_id="rev_abc",
                                     supersedes=r.record_id,
                                     interval_ref="iv_successor").to_candidate_fields()
        # O-9: ONLY A.1-admissible top-level fields. A.1 is additionalProperties:false, so
        # `supersedes`/`occurrence_ref` would be rejected; the relationship rides on the
        # already-admitted evidence_assertion_refs surface instead.
        self.assertEqual(set(fields), {"source_revision_id", "interval_id",
                                       "endpoint_semantics", "evidence_assertion_refs"})
        self.assertEqual(fields["evidence_assertion_refs"], ["pr1", "drive://x"])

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
    #: Set only once the occurrence resolves, pointing at the interval-bearing successor.
    interval_ref: str | None = None

    def __post_init__(self) -> None:
        if not self.occurrence_ref:
            raise ValueError("occurrence reference is required")
        if self.source_revision_id is not None:
            raise ValueError("an occurrence id must never occupy a source_revision_id slot")
        if self.interval is not None:
            raise ValueError("a pre-revision record carries NO typed interval")

    @property
    def refinement_eligible(self) -> bool:
        return self.revision_resolution == "RESOLVED"

    def to_record(self) -> dict:
        """M9: exactly the Appendix A.2 PRE-REVISION representation.

        A.2 is PENDING-only and admits NO typed interval and NO source_revision_id, so those are
        emitted as null. This is deliberately NOT the resolved-successor projection: once an
        occurrence resolves, the successor is a `ResolvedInterval` and its interval-bearing fields
        belong to the existing A.1 envelope (O-9) -- the two projections stay distinct.
        """
        if self.revision_resolution != "PENDING":
            raise ValueError("A.2 admits only PENDING pre-revision records; a resolved occurrence "
                             "is a ResolvedInterval, not a prerevision record")
        return {
            "record_id": self.record_id,
            "occurrence_ref": self.occurrence_ref,
            "revision_resolution": self.revision_resolution,
            "interval": None,
            "source_revision_id": None,
            "supersedes": None,
        }


@dataclass(frozen=True)
class ResolvedInterval:
    """O-9: the TYPED, interval-bearing successor of a resolved pre-revision occurrence.

    This is deliberately NOT a thirteenth Gate-3 schema. The interval itself belongs to the
    EXISTING applicable representation -- the ingress-candidate envelope (Appendix A.1,
    produced by Task 15) -- and `to_candidate_fields()` emits exactly that subset, carrying an
    explicit supersession link back to the pre-revision record.
    """
    record_id: str
    source_revision_id: str
    supersedes: str
    occurrence_ref: str
    interval_ref: str
    revision_resolution: str = "RESOLVED"
    endpoint_semantics: str = "half_open"

    def __post_init__(self) -> None:
        if self.revision_resolution != "RESOLVED":
            raise ValueError("a resolved successor must record revision_resolution=RESOLVED")
        if not self.interval_ref:
            raise ValueError("a resolved successor must reference an interval-bearing claim")
        if self.endpoint_semantics != "half_open":
            raise ValueError("intervals are half-open")

    @property
    def refinement_eligible(self) -> bool:
        return True

    def to_candidate_fields(self) -> dict:
        """O-9: project into the EXISTING A.1 envelope, using ONLY A.1-admissible top-level
        fields.

        A.1 sets `additionalProperties: false`, so `supersedes` and `occurrence_ref` may NOT be
        emitted as top-level keys. The pre-revision relationship is carried through the
        already-admitted `evidence_assertion_refs` provenance surface instead, and no thirteenth
        schema is introduced.

        The interval's own time_domain/start/end/precision/evidence_class come from the
        referenced interval claim, which Task 15 admits through `validate_candidate`.
        """
        return {
            "source_revision_id": self.source_revision_id,
            "interval_id": self.interval_ref,
            "endpoint_semantics": self.endpoint_semantics,
            "evidence_assertion_refs": [self.supersedes, self.occurrence_ref],
        }


def resolve_prerevision(record: PreRevisionRecord, *, source_revision_id: str,
                        supersedes: str, interval_ref: str) -> ResolvedInterval:
    """O-9: resolution produces a TYPED, interval-bearing successor.

    It is deliberately NOT a thirteenth schema and NOT an untyped orphan dict: the resolved
    occurrence moves into the existing applicable Gate-3 interval representation (the ingress
    candidate envelope produced by Task 15), carrying an explicit supersession link back to
    the pre-revision record.
    """
    if not source_revision_id:
        raise ValueError("a resolution must name a source revision")
    if source_revision_id == record.source_revision_id:
        raise ValueError("a resolution must name a DIFFERENT source revision")
    digest = hashlib.sha256(f"{source_revision_id}:{supersedes}".encode()).hexdigest()[:16]
    return ResolvedInterval(
        record_id=f"rev_{digest}",
        source_revision_id=source_revision_id,
        supersedes=supersedes,
        occurrence_ref=record.occurrence_ref,
        interval_ref=interval_ref,
        revision_resolution="RESOLVED",
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_prerevision -v`
Expected: PASS — `OK` (5 tests)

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

from gate3.ingress import (INVOCATION_PROVENANCE_SHAPE, reject_predicate,
                           validate_candidate, observation_group_key)

# The minimum preserved upstream claim (Appendix A.1 required set, minus the two fields
# Task 15 DERIVES: observation_group_key and binding_eligible).
BASE = {
    "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
    "stream_index": 0,
    "time_domain": "semantic_seconds", "start": 1, "end": 5,
    "origin_description": "archive clock, provider-agnostic",
    "endpoint_semantics": "half_open", "evidence_class": "VISUALLY_OBSERVED",
    "evidence_assertion_refs": [], "producer_attempt_id": "att_upstream",
    "producer_kind": "model", "invocation_ref": "inv1",
    "precision": "semantic-window", "uncertainty": "unknown",
    "assertion_status": "ACTIVE", "refinement_eligibility": "NOT_ELIGIBLE",
    "input_coverage": ["f0"],
}

# --- Inline A.1 contract shape (O-1). The authoritative machine-readable A.1 body is
# --- created by Task 26; Task 26 additionally validates representative outputs of this
# --- task against that file. Here we assert the same contract without a forward file read.
A1_REQUIRED = ("assertion_id", "source_revision_id", "interval_id", "stream_index", "time_domain",
               "origin_description", "start", "end", "endpoint_semantics", "evidence_assertion_refs",
               "producer_attempt_id", "evidence_class", "producer_kind", "invocation_ref",
               "precision", "uncertainty", "assertion_status", "refinement_eligibility",
               "observation_group_key", "binding_eligible")
A1_ADMITTED_KEYS = set(A1_REQUIRED) | {
    "time_base_or_rate", "mapping_artifact_ref", "config_digest", "original_claim",
    "invocation_provenance", "asserts_policy_authorization", "provider_status", "input_coverage"}
SOURCE_DOMAINS = {"source_pts", "source_frame"}
MAPPED_DOMAINS = {"proxy_time", "timeline_time", "rendered_output"}

DETERMINISTIC_METHOD = {"method_kind": "deterministic", "tool": "upstream-probe",
                        "derivation": "pts_endpoints", "config_digest": "cfg-upstream"}
FROZEN_PROVENANCE = {"method_kind": "deterministic", "tool": "upstream-probe",
                     "derivation": "pts_endpoints", "config_digest": "cfg-upstream"}


class TestIngress(unittest.TestCase):
    def assert_a1_admissible(self, rec):
        """O-1: the normalized record must satisfy the A.1 envelope it will be stored as."""
        self.assertFalse(set(rec) - A1_ADMITTED_KEYS,
                         f"A.1 rejects unknown fields: {sorted(set(rec) - A1_ADMITTED_KEYS)}")
        self.assertTrue(set(A1_REQUIRED) <= set(rec),
                        f"missing A.1 required: {sorted(set(A1_REQUIRED) - set(rec))}")
        if rec["time_domain"] in SOURCE_DOMAINS:
            self.assertIn("time_base_or_rate", rec, "A.1 requires time_base_or_rate here")
        if rec["time_domain"] in MAPPED_DOMAINS:
            self.assertIn("mapping_artifact_ref", rec, "A.1 requires mapping_artifact_ref here")

    def test_valid_measured_source_pts_with_recorded_deterministic_provenance_is_ADMITTED(self):
        raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts",
                   precision="source-pts", refinement_eligibility="ELIGIBLE",
                   time_base_or_rate={"num": 1, "den": 25}, method=dict(DETERMINISTIC_METHOD))
        self.assertEqual(reject_predicate(raw), [])
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "ADMITTED")
        rec = out["record"]
        self.assertEqual(rec["evidence_class"], "MEASURED")
        self.assertEqual(rec["time_domain"], "source_pts")
        self.assertEqual(rec["time_base_or_rate"], {"num": 1, "den": 25})
        self.assertFalse(rec["binding_eligible"])
        self.assertEqual(rec["refinement_eligibility"], "ELIGIBLE")
        self.assert_a1_admissible(rec)

    def test_normalized_record_moves_method_to_invocation_provenance(self):
        # O-1: A.1 has no top-level `method` under additionalProperties:false. The usable
        # provenance is NORMALIZED; the raw upstream claim is PRESERVED, not discarded.
        raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts",
                   precision="source-pts", time_base_or_rate={"num": 1, "den": 25},
                   method=dict(DETERMINISTIC_METHOD))
        rec = validate_candidate(raw)["record"]
        self.assertNotIn("method", rec)
        self.assertEqual(rec["invocation_provenance"], FROZEN_PROVENANCE)
        self.assertEqual(set(rec["invocation_provenance"]), set(INVOCATION_PROVENANCE_SHAPE))
        self.assertEqual(rec["original_claim"]["method"], DETERMINISTIC_METHOD)
        self.assert_a1_admissible(rec)

    def test_admitted_record_carries_every_appendix_A1_required_field(self):
        raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts",
                   precision="source-pts", time_base_or_rate={"num": 1, "den": 25},
                   method=dict(DETERMINISTIC_METHOD))
        rec = validate_candidate(raw)["record"]
        for key in A1_REQUIRED:
            self.assertIn(key, rec, f"admitted record missing A.1 required field {key}")
        # the normalization adds exactly these three keys and drops the raw `method`
        self.assertEqual(set(rec) - set(raw),
                         {"observation_group_key", "binding_eligible",
                          "invocation_provenance", "original_claim"})
        self.assertNotIn("method", rec)

    def test_source_domain_without_time_base_is_downgraded_not_rejected(self):
        # Empirical evidence is preserved: a repairable omission downgrades the coordinate
        # to semantic_seconds instead of discarding the claim.
        raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts",
                   precision="source-pts", method=dict(DETERMINISTIC_METHOD))
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "DOWNGRADED")
        self.assertIn("SOURCE_DOMAIN_WITHOUT_TIME_BASE", out["downgrades"])
        self.assertEqual(out["record"]["time_domain"], "semantic_seconds")
        self.assertEqual(out["record"]["original_claim"]["time_domain"], "source_pts")
        self.assert_a1_admissible(out["record"])

    def test_source_domain_without_recorded_deterministic_provenance_is_downgraded(self):
        for bad_method in (None, {"tool": "t"},
                           {"method_kind": "model_scored", "tool": "t", "derivation": "d"}):
            raw = dict(BASE, evidence_class="MEASURED", time_domain="source_pts",
                       precision="source-pts", time_base_or_rate={"num": 1, "den": 25},
                       method=bad_method)
            out = validate_candidate(raw)
            self.assertEqual(out["disposition"], "DOWNGRADED", bad_method)
            self.assertIn("EXACTNESS_WITHOUT_RECORDED_DETERMINISTIC_PROVENANCE", out["downgrades"])
            self.assertEqual(out["record"]["time_domain"], "semantic_seconds")

    def test_mapped_domain_without_mapping_artifact_is_downgraded(self):
        for domain in sorted(MAPPED_DOMAINS):
            raw = dict(BASE, evidence_class="MATCHED", time_domain=domain,
                       precision="source-pts")
            out = validate_candidate(raw)
            self.assertEqual(out["disposition"], "DOWNGRADED", domain)
            self.assertIn("MAPPED_DOMAIN_WITHOUT_MAPPING_ARTIFACT", out["downgrades"])
            self.assert_a1_admissible(out["record"])

    def test_mapped_domain_with_mapping_artifact_is_admitted(self):
        raw = dict(BASE, evidence_class="MATCHED", time_domain="proxy_time",
                   precision="source-pts", mapping_artifact_ref="map1")
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "ADMITTED")
        self.assertEqual(out["record"]["mapping_artifact_ref"], "map1")
        self.assert_a1_admissible(out["record"])

    def test_unknown_upstream_fields_do_not_leak_into_the_admitted_record(self):
        # M8: A.1 is additionalProperties:false, so arbitrary upstream keys must NOT appear at
        # top level. They are preserved verbatim inside `original_claim` instead.
        raw = dict(BASE, evidence_class="MATCHED", time_domain="semantic_seconds",
                   upstream_score=0.9, provider_trace={"id": "t1"})
        out = validate_candidate(raw)
        self.assertEqual(out["disposition"], "ADMITTED")
        rec = out["record"]
        self.assertNotIn("upstream_score", rec)
        self.assertNotIn("provider_trace", rec)
        self.assert_a1_admissible(rec)                      # the whole point of the repair
        self.assertEqual(rec["original_claim"]["upstream_score"], 0.9)
        self.assertEqual(rec["original_claim"]["provider_trace"], {"id": "t1"})

    def test_out_of_vocabulary_evidence_class_is_rejected(self):
        raw = dict(BASE, evidence_class="BOGUS_CLASS")
        self.assertIn("EVIDENCE_CLASS_OUTSIDE_CANONICAL_SET", reject_predicate(raw))
        self.assertEqual(validate_candidate(raw)["disposition"], "REJECTED")

    def test_out_of_vocabulary_producer_kind_is_rejected(self):
        raw = dict(BASE, producer_kind="BOGUS_PRODUCER")
        self.assertIn("PRODUCER_KIND_OUTSIDE_CANONICAL_SET", reject_predicate(raw))
        self.assertEqual(validate_candidate(raw)["disposition"], "REJECTED")

    def test_not_observed_is_not_an_evidence_class(self):
        # NOT_OBSERVED is an availability/status marker, never a class.
        raw = dict(BASE, evidence_class="NOT_OBSERVED")
        self.assertIn("NOT_OBSERVED_IS_NOT_A_CLASS", reject_predicate(raw))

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
                   precision="source-pts", time_base_or_rate={"num": 1, "den": 25}, method=None)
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

    def test_out_of_vocabulary_canonical_enums_are_rejected_not_admitted(self):
        # M-8: A.1 constrains these three to CLOSED vocabularies. Checking only for PRESENCE let
        # an A.1-invalid value be emitted as ADMITTED and later fail its own schema.
        for field, code in (("assertion_status", "ASSERTION_STATUS_OUTSIDE_CANONICAL_SET"),
                            ("refinement_eligibility",
                             "REFINEMENT_ELIGIBILITY_OUTSIDE_CANONICAL_SET"),
                            ("provider_status", "PROVIDER_STATUS_OUTSIDE_CANONICAL_SET")):
            out = validate_candidate(dict(BASE, **{field: "WAT"}))
            self.assertEqual(out["disposition"], "REJECTED", field)
            self.assertIn(code, out["reason_codes"])

    def test_every_admitted_record_satisfies_the_A1_enum_vocabularies(self):
        # M-8: the positive control -- an honest claim is still admitted, and the admitted record
        # is schema-admissible rather than silently carrying a bad enum.
        out = validate_candidate(dict(BASE))
        self.assertEqual(out["disposition"], "ADMITTED", out["reason_codes"])
        self.assert_a1_admissible(out["record"])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ingress -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.ingress'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/ingress.py
"""Evidence-preserving candidate ingress. Reject predicate is evaluated BEFORE any downgrade.

O-1: A.1 is the normative ingress envelope and `additionalProperties: false` means it does
NOT admit a top-level `method`. Recorded deterministic-method evidence is therefore
NORMALIZED into the frozen `invocation_provenance` subshape, and the RAW upstream claim is
preserved verbatim in `original_claim` — nothing upstream is silently discarded.

O-1 also requires runtime conditional validation to AGREE with A.1: a `source_pts` /
`source_frame` candidate needs `time_base_or_rate`, and a `proxy_time` / `timeline_time` /
`rendered_output` candidate needs `mapping_artifact_ref`. A candidate missing either is
DOWNGRADED to `semantic_seconds` (evidence preserved) rather than rejected.
"""
from __future__ import annotations
import hashlib

CANONICAL_DOMAINS = ("semantic_seconds", "technical_window", "matched_offset", "source_pts",
                     "source_frame", "proxy_time", "timeline_time", "rendered_output")
CANONICAL_EVIDENCE_CLASSES = ("MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
                              "EDITORIAL_INFERENCE")
CANONICAL_PRODUCER_KINDS = ("human", "deterministic_tool", "model", "comparison_method")
SOURCE_DOMAINS = ("source_pts", "source_frame")
MAPPED_DOMAINS = ("proxy_time", "timeline_time", "rendered_output")

#: The ONE frozen normalized provenance subshape (mirrored by A.1's `invocation_provenance`).
INVOCATION_PROVENANCE_SHAPE = ("method_kind", "tool", "derivation", "config_digest")

#: Mirrors Appendix A.1 so only ADMITTED properties reach the normalized top-level record (M8).
A1_REQUIRED_FIELDS = (
    "assertion_id", "source_revision_id", "interval_id", "stream_index", "time_domain",
    "origin_description", "start", "end", "endpoint_semantics", "evidence_assertion_refs",
    "producer_attempt_id", "evidence_class", "producer_kind", "invocation_ref", "precision",
    "uncertainty", "assertion_status", "refinement_eligibility", "observation_group_key",
    "binding_eligible",
)
A1_OPTIONAL_FIELDS = (
    "time_base_or_rate", "mapping_artifact_ref", "config_digest", "original_claim",
    "invocation_provenance", "asserts_policy_authorization", "provider_status", "input_coverage",
)

# Single source of truth for the precision vocabulary: import it rather than re-declare it,
# so the schema and the runtime cannot drift.
from gate3.temporal import PRECISION_TOKENS  # noqa: E402


def observation_group_key(producer_kind: str, invocation_ref: str, config_digest: str,
                          input_digests) -> str:
    """Derived, NOT producer-declared. Binds to the canonical attempt idempotency key."""
    payload = "|".join([producer_kind, invocation_ref, config_digest, *sorted(input_digests)])
    return hashlib.sha256(payload.encode()).hexdigest()


def _recorded_provenance(raw: dict) -> dict | None:
    """Normalize a recorded upstream `method` into the frozen provenance subshape.

    An undeclared method kind defaults to `model_scored` (the same conservative default used
    by `gate3.evidence.method_kind_of`), so self-declared determinism is never inferred.
    """
    method = raw.get("method")
    if not isinstance(method, dict):
        return None
    provenance = {
        "method_kind": method.get("method_kind", "model_scored"),
        "tool": method.get("tool"),
        "derivation": method.get("derivation"),
        "config_digest": method.get("config_digest", raw.get("config_digest")),
    }
    if raw.get("rank") is not None:
        provenance["rank"] = raw["rank"]
    if raw.get("score") is not None:
        provenance["score"] = raw["score"]
    return provenance


def _is_recorded_deterministic(raw: dict) -> bool:
    provenance = _recorded_provenance(raw)
    return bool(provenance
                and provenance["method_kind"] == "deterministic"
                and provenance["derivation"])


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
    # Canonical vocabularies are ENFORCED here, not merely preserved (MAT-6).
    if raw.get("evidence_class") == "NOT_OBSERVED":
        reasons.append("NOT_OBSERVED_IS_NOT_A_CLASS")   # availability marker, never a class
    elif raw.get("evidence_class") not in CANONICAL_EVIDENCE_CLASSES:
        reasons.append("EVIDENCE_CLASS_OUTSIDE_CANONICAL_SET")
    if raw.get("producer_kind") and raw.get("producer_kind") not in CANONICAL_PRODUCER_KINDS:
        reasons.append("PRODUCER_KIND_OUTSIDE_CANONICAL_SET")
    if raw.get("provider_status") == "PARTIAL" and not raw.get("input_coverage"):
        reasons.append("COVERAGE_DROPPED_UNDER_PARTIAL")
    # M-8: A.1 constrains these three to CLOSED vocabularies. Checking only that the field was
    # PRESENT let an A.1-invalid value be emitted as ADMITTED. The raw upstream claim is still
    # preserved verbatim in `original_claim`; the canonical field is never rewritten into a
    # DIFFERENT valid claim.
    for _field, _allowed, _code in (
            ("assertion_status", ("ACTIVE", "UNCERTAIN", "NOT_OBSERVED", "SUPERSEDED"),
             "ASSERTION_STATUS_OUTSIDE_CANONICAL_SET"),
            ("refinement_eligibility", ("ELIGIBLE", "NOT_ELIGIBLE", "BLOCKED"),
             "REFINEMENT_ELIGIBILITY_OUTSIDE_CANONICAL_SET"),
            ("provider_status", ("SUCCESS", "PARTIAL", "FAILED", "UNSUPPORTED", "ESCALATED"),
             "PROVIDER_STATUS_OUTSIDE_CANONICAL_SET")):
        _value = raw.get(_field)
        if _value is not None and _value not in _allowed:
            reasons.append(_code)
    if raw.get("asserts_policy_authorization"):
        reasons.append("CANDIDATE_MAY_NOT_ASSERT_POLICY")
    for field, code in (("interval_id", "MISSING_INTERVAL_ID"),
                        ("assertion_id", "MISSING_ASSERTION_ID"),
                        ("assertion_status", "MISSING_ASSERTION_STATUS"),
                        ("refinement_eligibility", "MISSING_REFINEMENT_ELIGIBILITY"),
                        # M3: these are A.1-REQUIRED, so an admitted record missing any of them
                        # would not satisfy the schema the interface claims it carries.
                        ("origin_description", "MISSING_ORIGIN_DESCRIPTION"),
                        ("producer_attempt_id", "MISSING_PRODUCER_ATTEMPT_ID")):
        if raw.get(field) in (None, ""):
            reasons.append(code)
    stream_index = raw.get("stream_index")
    if stream_index is None:
        reasons.append("MISSING_STREAM_INDEX")
    elif not isinstance(stream_index, int) or isinstance(stream_index, bool) or stream_index < 0:
        reasons.append("STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER")
    if not isinstance(raw.get("evidence_assertion_refs"), list):
        # may legitimately be EMPTY, but it must be present and a list
        reasons.append("MISSING_EVIDENCE_ASSERTION_REFS")
    return reasons


def _downgrade_predicate(raw: dict) -> list[str]:
    """Applies ONLY to input that survived the reject predicate."""
    out = []
    if raw.get("time_domain") in SOURCE_DOMAINS:
        if not _is_recorded_deterministic(raw):
            out.append("EXACTNESS_WITHOUT_RECORDED_DETERMINISTIC_PROVENANCE")
        if not raw.get("time_base_or_rate"):
            out.append("SOURCE_DOMAIN_WITHOUT_TIME_BASE")     # A.1 conditional
    if raw.get("time_domain") in MAPPED_DOMAINS and not raw.get("mapping_artifact_ref"):
        out.append("MAPPED_DOMAIN_WITHOUT_MAPPING_ARTIFACT")  # A.1 conditional
    if raw.get("precision") not in PRECISION_TOKENS:
        out.append("UNRECOGNISED_PRECISION")
    if raw.get("rank") is not None or raw.get("score") is not None:
        out.append("RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE")
    if "uncertainty" not in raw or raw.get("uncertainty") is None:
        out.append("OMITTED_UNCERTAINTY_DEFAULTED_TO_UNKNOWN")
    return out


def validate_candidate(raw: dict) -> dict:
    reasons = reject_predicate(raw)
    if reasons:
        return {"disposition": "REJECTED", "reason_codes": reasons, "downgrades": [], "record": None}
    downgrades = _downgrade_predicate(raw)
    # M8: A.1 is `additionalProperties: false`, so arbitrary upstream keys must NOT leak into the
    # normalized top-level record. Build the record from the A.1-admitted property set only and
    # preserve everything else verbatim inside `original_claim`.
    admitted_keys = set(A1_REQUIRED_FIELDS) | set(A1_OPTIONAL_FIELDS)
    record = {k: v for k, v in raw.items() if k in admitted_keys}
    upstream_extras = {k: v for k, v in raw.items() if k not in admitted_keys}
    # O-1: A.1 admits no top-level `method`; normalize it and preserve the raw claim.
    provenance = _recorded_provenance(raw)
    had_method = "method" in record
    record.pop("method", None)
    if provenance is not None:
        record["invocation_provenance"] = provenance
    record.setdefault("uncertainty", "unknown")          # explicit unknown, never 0
    record.setdefault("assertion_status", "ACTIVE")
    record.setdefault("refinement_eligibility", "NOT_ELIGIBLE")
    record["binding_eligible"] = False
    record["observation_group_key"] = observation_group_key(
        raw["producer_kind"], raw["invocation_ref"], raw.get("config_digest", ""),
        raw.get("input_coverage") or [])
    if "RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE" in downgrades:
        record.pop("rank", None)
        record.pop("score", None)
    if "OMITTED_UNCERTAINTY_DEFAULTED_TO_UNKNOWN" in downgrades:
        record["uncertainty"] = "unknown"      # explicit unknown, NEVER default 0
    if downgrades or had_method or upstream_extras:
        # The RAW upstream claim, verbatim — including its original `method`, `rank`, `score` and
        # every key A.1 does not admit at top level.
        record["original_claim"] = dict(raw)
    if downgrades:
        record["time_domain"] = "semantic_seconds"
        record["precision"] = "semantic-window"
        record["assertion_status"] = "UNCERTAIN"
        record["refinement_eligibility"] = "NOT_ELIGIBLE"
        return {"disposition": "DOWNGRADED", "reason_codes": [], "downgrades": downgrades,
                "record": record}
    return {"disposition": "ADMITTED", "reason_codes": [], "downgrades": [], "record": record}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_ingress -v`
Expected: PASS — `OK` (18 tests)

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
from dataclasses import asdict

from gate3.rational import Rational, TimeBase
from gate3.pts import PtsTable
from gate3.temporal import tail_end
from gate3.refinement import refine, is_binding_eligible, TAIL_DERIVATION

#: The measured container bytes every validated tail fixture is bound to.
MEASURED_SHA = "d1"

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}


class TestRefinement(unittest.TestCase):
    def setUp(self):
        self.t = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50))

    def _refine(self, requested, **kw):
        base = dict(attempt_id="att", tool_identity=TOOL, time_domain="source_pts",
                    precision="source-pts", source_revision_id="rev1",
                    source_content_digest="d1", stream_index=0)
        base.update(kw)
        return refine(self.t, requested, **base)

    def test_refinement_records_derivation_and_is_binding_eligible_for_source_pts(self):
        r = self._refine((13, 50), attempt_id="att1")
        self.assertEqual(r["evidence_class"], "MEASURED")
        self.assertEqual(r["method"]["derivation"], "pts_start_tick->pts_end_tick")
        self.assertFalse(r["end_is_stream_tail"])
        self.assertTrue(is_binding_eligible(r))

    def test_source_frame_requires_retained_enumeration(self):
        r = self._refine((0, 50), attempt_id="att2", time_domain="source_frame",
                         precision="source-frame")
        self.assertTrue(is_binding_eligible(r))
        r2 = self._refine((0, 50), attempt_id="att3", time_domain="source_frame",
                          precision="source-frame", retain_enumeration=False)
        self.assertFalse(is_binding_eligible(r2))

    def test_non_source_domain_is_BLOCKED_and_never_emitted_as_C2(self):
        # O-8: C2 is SOURCE-NATIVE ONLY. A.3 admits source_pts/source_frame and nothing
        # else, so an unsupported binding domain is blocked with an explicit reason rather
        # than emitted as a schema-invalid record.
        for domain, precision in (("proxy_time", "semantic-window"),
                                  ("timeline_time", "timeline-rational"),
                                  ("rendered_output", "rendered-output"),
                                  ("semantic_seconds", "semantic-window")):
            r = self._refine((0, 50), time_domain=domain, precision=precision)
            self.assertIn("blocked", r, domain)
            self.assertEqual(r["blocked"], "UNSUPPORTED_BINDING_DOMAIN")
            self.assertNotIn("refinement_id", r)

    def test_an_A3_invalid_record_is_never_emitted_as_binding(self):
        # M1/M3: A.3 requires stream_index >= 0 and method.tool to be an object. Emitting a
        # binding-eligible record that its own schema rejects is not acceptable.
        for bad_index in (-1, "0", None, True):
            r = self._refine((0, 50), stream_index=bad_index)
            self.assertEqual(r.get("blocked"), "STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER", bad_index)
            self.assertNotIn("refinement_id", r)
        for bad_tool in (None, {}, "gate3"):
            r = self._refine((0, 50), tool_identity=bad_tool)
            self.assertEqual(r.get("blocked"), "TOOL_IDENTITY_REQUIRED", bad_tool)
            self.assertNotIn("refinement_id", r)

    def test_unrecognised_precision_is_blocked(self):
        # MAT-6: the runtime enforces the canonical precision vocabulary, not just the schema.
        r = self._refine((0, 50), precision="bogus-precision")
        self.assertEqual(r.get("blocked"), "UNRECOGNISED_PRECISION")

    def test_a_precision_A3_does_not_admit_cannot_bind(self):
        # M2: A.3 admits ONLY source-pts / source-frame. A Gate-3-local token alone is not
        # enough: the domain/precision PAIR must be A.3-admissible, otherwise the record would
        # be binding-eligible while failing its own schema.
        for domain, precision in (("source_pts", "rendered-output"),
                                  ("source_pts", "timeline-rational"),
                                  ("source_pts", "semantic-window"),
                                  ("source_frame", "source-pts")):
            r = self._refine((0, 50), time_domain=domain, precision=precision)
            self.assertEqual(r.get("blocked"), "PRECISION_NOT_ADMITTED_FOR_DOMAIN", precision)
            self.assertNotIn("refinement_id", r)

    def test_refinement_spanning_a_discontinuity_is_blocked(self):
        disc = PtsTable(TimeBase(1, 1000), (0, 40, 80, 120, 620, 660))
        r = refine(disc, (0, 660), attempt_id="att5", tool_identity=TOOL,
                   time_domain="source_pts", precision="source-pts",
                   source_revision_id="rev1", source_content_digest="d1", stream_index=0)
        self.assertEqual(r.get("blocked"), "DISCONTINUITY_SPANNED")

    def test_endpoints_must_be_members_of_the_pts_sequence(self):
        r = self._refine((1, 50), attempt_id="att6")
        self.assertEqual(r.get("blocked"), "ENDPOINT_NOT_A_PTS_MEMBER")

    def test_T7_classification_is_persisted_on_the_C2_record(self):
        # O-4: persist classification/basis/period through the existing A.3
        # validation_results surface -- no new canonical field, and no discarded deviation.
        r = self._refine((0, 50), attempt_id="att7")
        results = r["validation_results"]
        self.assertEqual(len(results), 1)
        entry = results[0]
        self.assertEqual(entry["check"], "T7_vfr_classification")
        self.assertEqual(entry["vfr"], "false")
        self.assertEqual(entry["measured_reference_period"], "25/2")
        self.assertEqual(entry["governing_basis"], "measured_span")
        self.assertIsNone(entry["declared_rate_deviation"])

    def test_declared_rate_inconsistency_is_persisted_not_discarded(self):
        r = self._refine((0, 50), attempt_id="att8", declared_rate=Rational(30, 1))
        deviation = r["validation_results"][0]["declared_rate_deviation"]
        self.assertIsNotNone(deviation)
        self.assertEqual(deviation["kind"], "DECLARED_RATE_INCONSISTENT_WITH_ENUMERATED_SEQUENCE")
        self.assertEqual(deviation["governing_basis"], "measured_span")

    def test_ordinary_pts_member_endpoint_needs_no_measurement(self):
        # A normal endpoint is a PTS boundary; the tail exception is not involved at all.
        r = self._refine((0, 50), attempt_id="attPlain")
        self.assertNotIn("blocked", r)
        self.assertFalse(r["end_is_stream_tail"])
        self.assertTrue(is_binding_eligible(r))

    def test_a_non_member_end_without_a_named_container_has_no_tail_authority(self):
        # B1: without NAMED SOURCE BYTES there is no tail authority at all, and the reason is
        # explicit. This returns BEFORE any container import, which is why Task 17 can assert it:
        # `gate3.container` does not exist until Task 31.
        self.assertEqual(self._refine((0, 63), attempt_id="attA").get("blocked"),
                         "TAIL_REQUIRES_MEASURED_CONTAINER")

    def test_a_caller_created_tail_dict_has_no_authority_at_all(self):
        # B1: the ORIGINAL caller-authored tail dict is gone. It must fail LOUDLY, not bind.
        with self.assertRaises(TypeError):
            self._refine((0, 63), attempt_id="attOld", tail={
                "end_ticks": 63, "end_is_stream_tail": True,
                "extent_state": "DERIVED_NOT_OBSERVED", "binding_eligible": True,
                "derivation": "duration_ts - last_pts", "container_source_digest": "d1"})

    def test_a_caller_created_measurement_dict_has_no_authority_either(self):
        # B1: renaming the channel does NOT confer authority. The `container_measurement` dict
        # introduced by the previous repair is GONE, because a caller-built dict of container
        # facts was exactly the exploit that survived it. Changing a caller dictionary's SHAPE is
        # not a fix, so the shape itself is now unauthorised.
        with self.assertRaises(TypeError):
            self._refine((0, 63), attempt_id="attM", container_measurement={
                "source_bytes_sha256": "d1", "nb_frames": len(self.t.ticks),
                "duration_ts": 63, "duration_consistency": "MATCH"})

    def test_stream_tail_requires_the_recorded_tail_derivation_to_bind(self):
        # O-5: a stream-tail end binds only through the recorded tail derivation.
        r = self._refine((0, 50), attempt_id="attD")
        tampered = dict(r, end_is_stream_tail=True,
                        method=dict(r["method"], derivation="pts_start_tick->pts_end_tick"))
        self.assertFalse(is_binding_eligible(tampered))
        self.assertTrue(is_binding_eligible(r))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_refinement -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.refinement'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/refinement.py
"""Deterministic source-native refinement (C2). The ONLY binding-eligible producer.

O-8: C2 is SOURCE-NATIVE ONLY. A.3 admits `source_pts`/`source_frame` and nothing else, so a
non-source binding domain is BLOCKED with an explicit reason rather than emitted as a
schema-invalid record.

O-5 / T1: a stream-tail end (the container's declared duration) is NOT a presentation PTS
member, yet it can be a validated end boundary. It is admitted ONLY through the tail facts
produced by `tail_end`, which already refuses to bind when the container's declared duration
contradicts the enumerated sequence (MAT-1). A fake frame is never invented at the tail.

O-4 / MAT-3: the T7 classification, measured reference period, governing basis and any
declared-rate deviation are PERSISTED on the record through A.3's existing
`validation_results` surface -- no new canonical field, and the deviation is never discarded.
"""
from __future__ import annotations
import hashlib

from gate3.pts import PtsTable
from gate3.temporal import PRECISION_TOKENS, classify_vfr, detect_discontinuity

BINDING_DOMAINS = ("source_pts", "source_frame")
#: A.3 fixes the admitted precision per source-native domain. Anything else is not C2-admissible.
A3_PRECISION_FOR_DOMAIN = {"source_pts": "source-pts", "source_frame": "source-frame"}
TAIL_DERIVATION = "pts_start_tick->duration_ts_tail_end"
PTS_DERIVATION = "pts_start_tick->pts_end_tick"


TAIL_FACT_KEYS = ("nb_frames", "duration_ts", "duration_consistency")


def recompute_tail(table: PtsTable, end: int, *, source_content_digest: str | None,
                   stream_index: int, container_path: str | None):
    """B1: derive the stream-tail verdict by MEASURING THE NAMED SOURCE BYTES.

    Returns (ok, detail).

    A caller-owned dictionary has NO authority here. That was true of the original `tail={...}`
    and it is equally true of the `container_measurement={...}` that merely replaced it: both are
    dicts the caller writes. There is deliberately no longer ANY parameter able to carry one, so
    the container named by `container_path` is opened and measured by this function itself:

      1. measure the ACTUAL bytes with the Gate-3 container machinery;
      2. require the MEASURED digest to equal the refinement's declared `source_content_digest`;
      3. require the MEASURED stream identity to equal the requested `stream_index` (M-6);
      4. derive the tail from the MEASURED container facts via `tail_end`;
      5. require the derived tail to be binding-eligible;
      6. require the DERIVED end to equal the requested end.

    Step 6 is what defeats the exploit that survived the previous repair: passing the real digest
    together with a fabricated `duration_ts` equal to the requested end is now impossible, because
    the tail is read from the bytes rather than from the caller.

    TRUST BOUNDARY (stated, not overclaimed): this does NOT provide cryptographic
    non-forgeability. A party able to fabricate an entire container AND its evidence chain is
    outside the guarantees of this synthetic structural era. The property enforced here is
    narrower and mandatory: no caller-authored dictionary can become binding tail evidence, and
    the declared source identity must match the bytes that were actually measured.
    """
    if not container_path:
        return False, {"blocked": "TAIL_REQUIRES_MEASURED_CONTAINER"}
    from gate3.container import parse_iso_bmff_timing
    try:
        measured = parse_iso_bmff_timing(container_path)
    except (OSError, ValueError) as exc:
        return False, {"blocked": "TAIL_CONTAINER_UNMEASURABLE", "detail": str(exc)}
    measured_digest = measured.get("source_bytes_sha256")
    if not source_content_digest or measured_digest != source_content_digest:
        return False, {"blocked": "TAIL_MEASUREMENT_SOURCE_DIGEST_MISMATCH",
                       "declared": source_content_digest, "measured": measured_digest}
    if measured.get("stream_index") != stream_index:
        return False, {"blocked": "TAIL_STREAM_INDEX_MISMATCH",
                       "declared": stream_index, "measured": measured.get("stream_index")}
    facts = {k: measured.get(k) for k in TAIL_FACT_KEYS}
    if facts["nb_frames"] is None or facts["duration_ts"] is None:
        return False, {"blocked": "TAIL_MEASUREMENT_MISSING_CONTAINER_FACTS"}
    from gate3.temporal import tail_end
    try:
        computed = tail_end(table, container_facts=facts)
    except ValueError as exc:
        return False, {"blocked": "TAIL_FACTS_INCONSISTENT", "detail": str(exc)}
    if not computed.binding_eligible:
        return False, {"blocked": "TAIL_NOT_BINDING_ELIGIBLE",
                       "extent_state": computed.extent_state}
    if computed.end_ticks != end:
        return False, {"blocked": "TAIL_RECOMPUTED_END_DIFFERS",
                       "requested": end, "recomputed": computed.end_ticks}
    return True, {"derivation": computed.derivation,
                  "extent_state": computed.extent_state,
                  "measured_source_digest": measured_digest}


def refine(table: PtsTable, requested: tuple[int, int], *, attempt_id: str, tool_identity: dict,
           time_domain: str, precision: str, retain_enumeration: bool = True,
           source_revision_id: str, source_content_digest: str, stream_index: int,
           declared_rate=None, container_path: str | None = None) -> dict:
    """Return a C2 record, or {"blocked": <reason>} when the request cannot be emitted."""
    start, end = requested
    # O-8: the runtime enforces the source-native binding domains A.3 admits.
    if time_domain not in BINDING_DOMAINS:
        return {"blocked": "UNSUPPORTED_BINDING_DOMAIN", "time_domain": time_domain}
    # M1/M3: A.3 requires `stream_index` as a non-negative integer and `method.tool` as an
    # object. Emitting a binding-eligible record that its own schema rejects is not acceptable.
    if not isinstance(stream_index, int) or isinstance(stream_index, bool) or stream_index < 0:
        return {"blocked": "STREAM_INDEX_NOT_A_NON_NEGATIVE_INTEGER", "stream_index": stream_index}
    if not isinstance(tool_identity, dict) or not tool_identity:
        return {"blocked": "TOOL_IDENTITY_REQUIRED", "tool_identity": type(tool_identity).__name__}
    # MAT-6: enforce the canonical precision vocabulary at runtime, not only in the schema.
    if precision not in PRECISION_TOKENS:
        return {"blocked": "UNRECOGNISED_PRECISION", "precision": precision}
    # M2: A.3 admits ONLY `source-pts` and `source-frame`. A record carrying any other
    # Gate-3-local precision token (e.g. `rendered-output` on a `source_pts` interval) would be
    # schema-invalid while still binding-eligible, so the domain/precision pair is enforced here.
    if precision != A3_PRECISION_FOR_DOMAIN[time_domain]:
        return {"blocked": "PRECISION_NOT_ADMITTED_FOR_DOMAIN",
                "time_domain": time_domain, "precision": precision}
    if end <= start:
        return {"blocked": "DEGENERATE_INTERVAL"}
    if not table.is_boundary_member(start):
        return {"blocked": "ENDPOINT_NOT_A_PTS_MEMBER"}
    end_is_stream_tail = False
    if not table.is_boundary_member(end):
        # B1: recompute the tail verdict from the NAMED SOURCE BYTES. Neither `tail={...}` nor
        # `container_measurement={...}` exists any more, so a caller-authored dict has no channel
        # through which it could become binding evidence.
        ok, detail = recompute_tail(table, end, source_content_digest=source_content_digest,
                                    stream_index=stream_index, container_path=container_path)
        if not ok:
            return detail
        end_is_stream_tail = True
    if detect_discontinuity(table, start, end):
        return {"blocked": "DISCONTINUITY_SPANNED"}
    vfr, period, basis, deviation = classify_vfr(table, declared_rate)
    digest = hashlib.sha256(
        f"{attempt_id}:{source_revision_id}:{stream_index}:{start}:{end}:{time_domain}".encode()
    ).hexdigest()
    return {
        "refinement_id": f"ref_{digest[:16]}",
        "attempt_id": attempt_id,
        "source_revision_id": source_revision_id,
        "source_content_digest": source_content_digest,
        "stream_index": stream_index,
        "evidence_class": "MEASURED",
        "time_domain": time_domain,
        "precision": precision,
        "start_ticks": start,
        "end_ticks": end,
        "endpoint_semantics": "half_open",
        "end_is_stream_tail": end_is_stream_tail,
        "time_base": {"num": table.time_base.num, "den": table.time_base.den},
        "method": {
            "tool": tool_identity,
            "derivation": TAIL_DERIVATION if end_is_stream_tail else PTS_DERIVATION,
            "retained_enumeration": bool(retain_enumeration),
        },
        # O-4 / MAT-3: T7 is persisted through the existing A.3 surface.
        "validation_results": [{
            "check": "T7_vfr_classification",
            "vfr": vfr,
            "measured_reference_period": (
                f"{period.numerator}/{period.denominator}" if period is not None else None),
            "governing_basis": basis,
            "declared_rate_deviation": deviation,
        }],
        # A.3 REQUIRES these on the emitted C2. They describe the PRODUCING attempt;
        # they are self-declared and are NOT certification evidence -- an independent
        # verifier attestation is still mandatory before any technical PASS.
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "frame_ordinal_basis": ({"ordering": "presentation", "dedupe_policy": "RETENTION"}
                                if time_domain == "source_frame" else None),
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
    # O-5: a stream-tail end binds only through the recorded tail derivation.
    if record.get("end_is_stream_tail"):
        if record.get("method", {}).get("derivation") != TAIL_DERIVATION:
            return False
    if record["time_domain"] == "source_frame" and not record["method"].get("retained_enumeration"):
        return False
    return True
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_refinement -v`
Expected: PASS — `OK` (15 tests)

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
from gate3.evidence import (A10_REQUIRED_FIELDS, A10_REQUIRED_PRESENT, VERIFIER_PROVENANCE_FIELDS,
                            attestation_covers, is_verifier_produced, may_consume_for_binding,
                            may_consume_for_pass, method_kind_of, subject_identity)

REFINED = {"evidence_class": "MEASURED", "time_domain": "source_pts", "produced_by_gate3_refinement_attempt": True}

# The COMPLETE verifier-computed provenance shape (G3-DESIGN-v1 section 11 / Appendix A.10).
# Only `gate3.verify.run_verification` can genuinely produce this; the literal exists so that
# THIS early test can exercise the consumer without depending on a later task. If the frozen
# shape ever drifts, `is_verifier_produced` rejects this literal and the test fails loudly.
VERIFIER_ATT = {
    "attestation_id": "att_fixture",
    "verifier_attempt_id": "vatt_fixture",
    "verifier_entry_point_id": "gate3.verify.run_verification",
    "producing_entry_point_ids": ["gate3.refinement.refine"],
    "named_inputs": ["fixture.mp4"],
    "named_input_digest": "0" * 64,
    "method": "re-derive-pts-membership-from-container",
    "configuration_digest": "cfg-fixture",
    "observations": [{"refinement_id": "r1", "endpoints_are_pts_members": True}],
    "observed_result": [{"refinement_id": "r1", "endpoints_are_pts_members": True}],
    "subject_assertion_refs": ["r1"],
    "NOT_OBSERVED": ["real-media execution"],
    "agreement": "AGREE",
    "independent_of_producer": True,
}

MATCHED_DETERMINISTIC = {"refinement_id": "r1", "evidence_class": "MATCHED",
                         "method_kind": "deterministic", "replay_availability": "replayable"}

class TestEvidence(unittest.TestCase):
    def test_non_canonical_claim_is_not_voided_but_is_unusable(self):
        upstream = {"evidence_class": "MEASURED", "time_domain": "source_pts"}
        self.assertFalse(may_consume_for_binding(upstream))     # record not invalidated

    def test_nondeterministic_matched_may_exist_but_cannot_establish_pass(self):
        m = {"evidence_class": "MATCHED", "method_kind": "model_scored", "replay_availability": "not_replayable"}
        self.assertEqual(method_kind_of(m), "model_scored")
        self.assertFalse(may_consume_for_pass(m, attestation=None))

    def test_caller_supplied_flag_pair_is_not_a_verifier_attestation(self):
        # THE hole this task closes: two hand-written keys must never establish a PASS.
        self.assertFalse(is_verifier_produced({"agreement": "AGREE",
                                               "independent_of_producer": True}))
        for field in ("verifier_attempt_id", "named_input_digest", "producing_entry_point_ids"):
            self.assertIn(field, VERIFIER_PROVENANCE_FIELDS)

    def test_partial_provenance_is_rejected(self):
        partial = dict(VERIFIER_ATT)
        partial.pop("named_input_digest")
        self.assertFalse(is_verifier_produced(partial))
        self.assertFalse(may_consume_for_pass(dict(MATCHED_DETERMINISTIC), attestation=partial))

    def test_verifier_path_must_differ_from_every_producing_path(self):
        alias = dict(VERIFIER_ATT, verifier_entry_point_id="gate3.refinement.refine")
        self.assertFalse(is_verifier_produced(alias))           # no self-certification

    def test_deterministic_matched_still_requires_an_attestation_for_pass(self):
        m = dict(MATCHED_DETERMINISTIC)
        self.assertFalse(may_consume_for_pass(m, attestation=None))
        self.assertTrue(may_consume_for_pass(m, attestation=VERIFIER_ATT,
                                            source_content_digest="0" * 64))

    def test_attestation_must_cover_the_exact_subject(self):
        # O-6: an attestation about r1 must NEVER authorize a different refinement.
        other = dict(MATCHED_DETERMINISTIC, refinement_id="r999")
        self.assertFalse(attestation_covers(VERIFIER_ATT, other, "0" * 64))
        self.assertFalse(may_consume_for_pass(other, attestation=VERIFIER_ATT,
                                              source_content_digest="0" * 64))

    def test_attestation_must_cover_the_actual_measured_source_bytes(self):
        # O-6: the named input the verifier re-derived from must be the REAL source bytes.
        self.assertFalse(attestation_covers(VERIFIER_ATT, dict(MATCHED_DETERMINISTIC), "f" * 64))
        self.assertFalse(may_consume_for_pass(dict(MATCHED_DETERMINISTIC),
                                              attestation=VERIFIER_ATT,
                                              source_content_digest="f" * 64))

    def test_omitting_the_source_digest_is_fail_closed(self):
        self.assertFalse(may_consume_for_pass(dict(MATCHED_DETERMINISTIC),
                                              attestation=VERIFIER_ATT))

    def test_a_record_failing_its_own_A10_schema_cannot_confer_a_pass(self):
        # MAT-5: is_verifier_produced enforces A.10's required set, so a record that would
        # fail the normative schema can never establish a technical PASS.
        for missing in ("subject_assertion_refs", "observed_result", "NOT_OBSERVED",
                        "agreement", "independent_of_producer"):
            att = dict(VERIFIER_ATT)
            att.pop(missing, None)
            self.assertFalse(is_verifier_produced(att), missing)
            self.assertFalse(may_consume_for_pass(dict(MATCHED_DETERMINISTIC), attestation=att,
                                                  source_content_digest="0" * 64), missing)

    def test_self_declared_determinism_alone_is_insufficient(self):
        m = {"evidence_class": "MEASURED", "method_kind": "deterministic", "replay_availability": "replayable"}
        self.assertFalse(may_consume_for_pass(m, attestation=dict(VERIFIER_ATT, agreement="DISAGREE")))
        self.assertFalse(may_consume_for_pass(m, attestation=dict(VERIFIER_ATT,
                                                                  independent_of_producer=False)))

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

#: Fields that ONLY an independent verifier entry point can compute. They are the evidence
#: that a verification actually HAPPENED; a caller cannot honestly supply them.
VERIFIER_PROVENANCE_FIELDS = (
    "attestation_id",
    "verifier_attempt_id",
    "verifier_entry_point_id",
    "producing_entry_point_ids",
    "named_inputs",
    "named_input_digest",
    "method",
    "configuration_digest",
    "observations",
)


def method_kind_of(record: dict) -> str:
    return record.get("method_kind", "model_scored")


#: A.10 requires these IN ADDITION to VERIFIER_PROVENANCE_FIELDS. Enforcing them here means a
#: record cannot confer a technical PASS while failing its own normative schema (MAT-5).
A10_REQUIRED_FIELDS = ("subject_assertion_refs", "observed_result", "NOT_OBSERVED", "agreement")
#: A.10 also requires these, but they may legitimately be falsy, so presence is the test.
A10_REQUIRED_PRESENT = ("independent_of_producer",)


def is_verifier_produced(attestation: dict | None) -> bool:
    """True only for a full verifier-COMPUTED attestation record that also satisfies A.10.

    A caller-authored ``{"agreement": "AGREE", "independent_of_producer": True}`` is NOT
    evidence: every provenance field must be present and non-empty, the verifier entry point
    must be distinct from every producing entry point (no self-certification), and the
    A.10-required ``subject_assertion_refs`` and ``NOT_OBSERVED`` must be present.
    """
    if not isinstance(attestation, dict):
        return False
    for field in (*VERIFIER_PROVENANCE_FIELDS, *A10_REQUIRED_FIELDS):
        if not attestation.get(field):
            return False
    for field in A10_REQUIRED_PRESENT:
        if field not in attestation:
            return False
    subjects = attestation["subject_assertion_refs"]
    if not isinstance(subjects, list) or not all(isinstance(s, str) and s for s in subjects):
        return False
    producers = attestation["producing_entry_point_ids"]
    if not isinstance(producers, list) or not all(isinstance(p, str) and p for p in producers):
        return False
    if attestation["verifier_entry_point_id"] in producers:
        return False
    observations = attestation["observations"]
    return isinstance(observations, list) and bool(observations)


def subject_identity(record: dict) -> str | None:
    """The exact assertion identity an attestation must cover."""
    return record.get("refinement_id") or record.get("assertion_id")


def attestation_covers(attestation: dict | None, record: dict,
                       source_content_digest: str | None) -> bool:
    """O-6: verifier evidence must be SUBJECT-BOUND.

    An attestation about one refinement can never authorize another, and the named input the
    verifier actually re-derived from must be the ACTUAL measured source bytes. Without this,
    a technical PASS could rest on evidence the verifier never examined.
    """
    if not is_verifier_produced(attestation):
        return False
    subject = subject_identity(record)
    if not subject or subject not in attestation["subject_assertion_refs"]:
        return False
    if not source_content_digest:
        return False
    return attestation["named_input_digest"] == source_content_digest


def may_consume_for_binding(record: dict) -> bool:
    """Only a Gate-3 deterministic refinement output may satisfy a binding."""
    return bool(
        record.get("produced_by_gate3_refinement_attempt")
        and record.get("evidence_class") == "MEASURED"
        and record.get("time_domain") in ("source_pts", "source_frame")
    )


def may_consume_for_pass(record: dict, attestation: dict | None, *,
                         source_content_digest: str | None = None) -> bool:
    """A technical PASS requires an independent attestation that COVERS this exact record.

    Fail-closed: omitting ``source_content_digest`` cannot establish a pass.
    """
    if record.get("evidence_class") not in ("MEASURED", "MATCHED"):
        return False
    if method_kind_of(record) != "deterministic":
        return False
    if record.get("replay_availability") != "replayable":
        return False
    if not attestation_covers(attestation, record, source_content_digest):
        return False
    return attestation["agreement"] == "AGREE" and attestation["independent_of_producer"] is True
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_evidence -v`
Expected: PASS — `OK` (11 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/evidence.py tests/gate3/test_evidence.py
git commit -m "feat(gate3): local emission/consumption rules and determinism tokens"
```

---

### Task 19: Fixture attestation representation

**Files:** Create `src/gate3/attestation.py`, `tests/gate3/test_attestation.py`

**Design note (binding).** This task deliberately provides NO verifier-attestation
constructor. An earlier draft offered `build_verifier_attestation(..., agreement="AGREE")`,
which let a caller *assert* agreement and hard-coded `independent_of_producer=True` -- i.e. a
rubber stamp (F6). The ONLY legitimate verifier-attestation constructor is
`gate3.verify.build_verifier_attestation_from_re_derivation` (Task 30), because `agreement`
and `independent_of_producer` must be COMPUTED by re-derivation. Consumption is guarded here
by `gate3.evidence.is_verifier_produced` (Task 18), which requires the full provenance shape.

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_attestation.py
import unittest
from gate3.attestation import build_fixture_attestation
from gate3.evidence import VERIFIER_PROVENANCE_FIELDS, is_verifier_produced

class TestAttestation(unittest.TestCase):
    def test_fixture_attestation_bars_real_authority(self):
        f = build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"])
        self.assertEqual(f["fixture_scope"], "SYNTHETIC_FIXTURE")
        self.assertFalse(f["production_eligible"])
        self.assertFalse(f["real_authority_eligible"])

    def test_fixture_attestation_rejects_real_scope(self):
        with self.assertRaises(ValueError):
            build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"],
                                      fixture_scope="REAL")

    def test_fixture_attestation_rejects_an_unknown_principal(self):
        with self.assertRaises(ValueError):
            build_fixture_attestation("fx1", "REAL_EDITOR", "recipe://fx1", "abc", ["o1"])

    def test_a_fixture_attestation_is_not_a_verifier_attestation(self):
        f = build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"])
        self.assertFalse(is_verifier_produced(f))

    def test_no_module_exposes_a_caller_supplied_agreement_constructor(self):
        # Regression guard for F6: no public builder may accept `agreement=`.
        import inspect
        import gate3.attestation as mod
        for name, fn in vars(mod).items():
            if name.startswith("build_") and callable(fn):
                self.assertNotIn("agreement", inspect.signature(fn).parameters)
        self.assertIn("verifier_attempt_id", VERIFIER_PROVENANCE_FIELDS)
        self.assertIn("named_input_digest", VERIFIER_PROVENANCE_FIELDS)
        self.assertIn("producing_entry_point_ids", VERIFIER_PROVENANCE_FIELDS)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_attestation -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.attestation'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/attestation.py
"""Frozen FIXTURE-attestation representation (G3-DESIGN-v1 sections 11 and 14).

This module intentionally contains no verifier-attestation constructor. Verifier
attestations are produced only by `gate3.verify.build_verifier_attestation_from_re_derivation`
(Task 30), which computes `agreement` and `independent_of_producer` by re-derivation. See
`gate3.evidence.is_verifier_produced` for the consumer-side full-shape check.
"""
from __future__ import annotations


def build_fixture_attestation(fixture_id: str, principal_kind: str, recipe_ref: str,
                              recipe_digest: str, oracle_refs, *,
                              fixture_scope: str = "SYNTHETIC_FIXTURE",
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
Expected: PASS — `OK` (5 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/attestation.py tests/gate3/test_attestation.py
git commit -m "feat(gate3): fixture attestation representation (no caller-supplied verifier agreement)"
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

    def to_record(self) -> dict:
        """M9: exactly the Appendix A.4 editorial-decision representation.

        PROJECTION ONLY. Editorial authority is unchanged: a SYNTHETIC_HUMAN decision stays
        fixture-scoped and never acquires real human editorial authority here.
        """
        record = {
            "decision_id": self.decision_id,
            "principal_kind": self.principal_kind,
            "principal_ref": self.principal_ref,
            "decided_on_refinement": self.decided_on_refinement,
            "decided_on_revision": self.decided_on_revision,
            "decision_class": self.decision_class,
            "rationale": self.rationale,
            "options_considered": list(self.options_considered),
        }
        for key in ("presentation_manifest_ref", "accepted_sub_interval_ref",
                    "requested_modification", "fixture_scope"):
            value = getattr(self, key)
            if value is not None:
                record[key] = value
        return record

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
import json
import unittest
from gate3.plan import EditPlanRevision, new_revision
from gate3.editorial import EditorialDecision

REF = {"refinement_id": "ref_1", "produced_by_gate3_refinement_attempt": True,
       "evidence_class": "MEASURED", "time_domain": "source_pts", "method": {"retained_enumeration": True}}


def real_decision(decision_id="d1"):
    """A REAL eligible human editorial decision (not a bare id string)."""
    return EditorialDecision(decision_id, "human", "editor:ayse", "ref_1", 1,
                             "ACCEPT", "real editorial approval", ["keep"], "pm1")


def fixture_decision(decision_id="d1"):
    return EditorialDecision(decision_id, "SYNTHETIC_HUMAN", "fixture:editor", "ref_1", 1,
                             "ACCEPT", "structural fixture test", ["keep"], "pm1",
                             fixture_scope="SYNTHETIC_FIXTURE")


class TestPlanRevision(unittest.TestCase):
    def test_revision_binds_only_editorially_decided_refinements(self):
        with self.assertRaises(ValueError):
            EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={})   # no live decision -> invalid

    def test_a_bare_decision_id_string_is_NOT_accepted(self):
        # F5: the plan must pin the decision RECORD, never an untyped id string.
        with self.assertRaises(ValueError):
            EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": "d1"})

    def test_revision_pins_source_revisions_and_live_decisions(self):
        r = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": real_decision()},
                             source_revision_ids=["rev1"])
        self.assertEqual(r.plan_revision, 1)
        self.assertTrue(r.digest)
        self.assertTrue(r.real_authority_eligible)

    def test_new_revision_supersedes_and_never_mutates(self):
        r1 = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                              pinned_decisions={"ref_1": real_decision()},
                              source_revision_ids=["rev1"])
        r2 = new_revision(r1, placements=["p1", "p2"], pinned_refinements={"ref_1": REF},
                          pinned_decisions={"ref_1": real_decision()},
                          source_revision_ids=["rev1"])
        self.assertEqual(r2.plan_revision, 2)
        self.assertEqual(r2.supersedes, r1.digest)
        self.assertEqual(r1.plan_revision, 1)          # r1 unchanged
        self.assertEqual(r2.plan_scope, "REAL")        # scope propagates

    def test_revision_is_immutable(self):
        r = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": real_decision()})
        with self.assertRaises(Exception):
            r.plan_revision = 9

    def test_fixture_scoped_plan_may_pin_a_synthetic_decision_and_has_no_real_authority(self):
        r = EditPlanRevision("PLAN_F", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": fixture_decision()},
                             plan_scope="SYNTHETIC_FIXTURE")
        self.assertFalse(r.real_authority_eligible)
        self.assertFalse(r.export_eligible)

    def test_real_plan_rejects_a_synthetic_principal(self):
        with self.assertRaises(ValueError):
            EditPlanRevision("PLAN_R", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": fixture_decision()}, plan_scope="REAL")

    def test_pinned_decisions_project_to_json_without_live_objects(self):
        # M-5: A.6 is a PERSISTED JSON record. Emitting live EditorialDecision objects made
        # json.dumps raise TypeError while the schema validator still passed, because A.6 admits
        # any object shape. Both properties are asserted here.
        d = real_decision()
        r = EditPlanRevision("PLAN_1", 1, placements=["p1"], pinned_refinements={"ref_1": REF},
                             pinned_decisions={"ref_1": d})
        rec = r.to_record()
        text = json.dumps(rec)                      # must NOT raise TypeError
        self.assertIsInstance(rec["pinned_decisions"]["ref_1"], dict)
        self.assertNotIsInstance(rec["pinned_decisions"]["ref_1"], EditorialDecision)
        self.assertEqual(rec["pinned_decisions"]["ref_1"]["decision_id"], d.decision_id)
        round_tripped = json.loads(text)
        self.assertEqual(round_tripped["pinned_decisions"]["ref_1"]["decision_id"],
                         d.decision_id)
        self.assertEqual(round_tripped["plan_id"], "PLAN_1")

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


def _decision_projection(value):
    """M-5: project one pinned editorial decision into its PERSISTED A.4 record.

    A live `EditorialDecision` is a Python object, so emitting it directly made
    `EditPlanRevision.to_record()` non-serialisable: `json.dumps` raised TypeError while the
    schema validator passed, because A.6 admits any object. The pinned decision SEMANTICS are
    unchanged -- only the projection is.
    """
    to_record = getattr(value, "to_record", None)
    return to_record() if callable(to_record) else value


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
    plan_scope: str = "REAL"          # REAL | SYNTHETIC_FIXTURE

    def __post_init__(self) -> None:
        # Defensive copy so the "immutable" revision cannot be mutated in place.
        object.__setattr__(self, "placements", tuple(self.placements))
        object.__setattr__(self, "source_revision_ids", tuple(self.source_revision_ids))
        object.__setattr__(self, "pinned_refinements", dict(self.pinned_refinements))
        object.__setattr__(self, "pinned_decisions", dict(self.pinned_decisions))
        # MAT-12: plan_scope is validated UNCONDITIONALLY, outside the pinned-refinement
        # loop, so an empty collection cannot bypass it. A plan with nothing pinned is not a
        # plan, so it is rejected outright rather than silently passing validation.
        if self.plan_scope not in ("REAL", "SYNTHETIC_FIXTURE"):
            raise ValueError("plan_scope must be REAL or SYNTHETIC_FIXTURE")
        if not self.pinned_refinements:
            raise ValueError("a plan revision must pin at least one refinement")
        if set(self.pinned_decisions) - set(self.pinned_refinements):
            raise ValueError("a plan may not pin a decision with no matching refinement")
        for ref_id, interval in self.pinned_refinements.items():
            if not interval.get("produced_by_gate3_refinement_attempt"):
                raise ValueError(f"{ref_id} is not a Gate-3 refinement output")
            if ref_id not in self.pinned_decisions:
                raise ValueError(f"{ref_id} has no live editorial decision; "
                                 "a human decision is required before plan consumption")
            decision = self.pinned_decisions[ref_id]
            # The decision must be a real EditorialDecision with real editorial authority,
            # not an arbitrary truthy value such as a bare id string.
            from gate3.editorial import EditorialDecision
            if not isinstance(decision, EditorialDecision):
                raise ValueError("a plan must pin an EditorialDecision record, not "
                                 f"{type(decision).__name__}")
            if self.plan_scope == "SYNTHETIC_FIXTURE":
                # Structural synthetic chain testing is permitted, but ONLY with a
                # fixture-scoped synthetic principal, and the plan is then
                # structurally barred from real authority.
                if (decision.principal_kind != "SYNTHETIC_HUMAN"
                        or decision.fixture_scope != "SYNTHETIC_FIXTURE"):
                    raise ValueError("a SYNTHETIC_FIXTURE plan may pin only a "
                                     "fixture-scoped SYNTHETIC_HUMAN decision")
            elif not decision.real_authority_eligible:
                raise ValueError("a REAL plan requires a real eligible human "
                                 "editorial decision; a synthetic principal cannot "
                                 "authorize real plan consumption")

    def to_record(self) -> dict:
        """M9: exactly the Appendix A.6 edit-plan-revision representation.

        PROJECTION ONLY: the existing revision/version semantics, digest, parent refs and pinned
        refinement/decision requirements are unchanged. No new editing capability.
        """
        return {
            "plan_id": self.plan_id,
            "plan_revision": self.plan_revision,
            "digest": self.digest,
            "plan_scope": self.plan_scope,
            "real_authority_eligible": self.real_authority_eligible,
            "export_eligible": self.export_eligible,
            "placements": list(self.placements),
            "pinned_refinements": dict(self.pinned_refinements),
            # M-5: A.6 is a persisted JSON record, so pinned decisions project to their A.4
            # records rather than leaking live Python objects into the document.
            "pinned_decisions": {ref: _decision_projection(d)
                                 for ref, d in self.pinned_decisions.items()},
            "source_revision_ids": list(self.source_revision_ids),
            "derived_from_refs": list(self.derived_from_refs),
            **({"supersedes": self.supersedes} if self.supersedes else {}),
        }

    @property
    def real_authority_eligible(self) -> bool:
        """A fixture-scoped plan is NEVER eligible for real authority, PASS or export."""
        return self.plan_scope == "REAL"

    @property
    def export_eligible(self) -> bool:
        return self.real_authority_eligible

    @property
    def digest(self) -> str:
        payload = json.dumps({
            "plan_id": self.plan_id, "plan_revision": self.plan_revision,
            "placements": list(self.placements),
            # pinned_refinements MUST be included: two revisions pinning different
            # refined intervals must never share a digest.
            "refinements": {k: v.get("refinement_id") for k, v in self.pinned_refinements.items()},
            "decisions": {k: getattr(v, "decision_id", v) for k, v in self.pinned_decisions.items()},
            "sources": list(self.source_revision_ids),
        }, sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()


def new_revision(previous: EditPlanRevision, *, placements, pinned_refinements, pinned_decisions,
                 source_revision_ids=None) -> EditPlanRevision:
    return EditPlanRevision(
        previous.plan_id, previous.plan_revision + 1, placements, pinned_refinements,
        pinned_decisions, source_revision_ids if source_revision_ids is not None else previous.source_revision_ids,
        supersedes=previous.digest, derived_from_refs=[previous.digest],
        # plan_scope MUST propagate: a fixture plan must not become REAL by revision.
        plan_scope=previous.plan_scope,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_plan -v`
Expected: PASS — `OK` (8 tests)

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
                                 mapping_artifact_ref="map1", timeline_domain=DOMAIN)

    def test_placement_requires_a_source_native_refined_interval(self):
        with self.assertRaises(ValueError):
            TimelinePlacement("p1", "PLAN_1", 1, source_interval_ref=None,
                              editorial_decision_ref="d1", track="V1", order_index=1,
                              timeline_start_ticks=0, timeline_end_ticks=100,
                              mapping_artifact_ref="map1", timeline_domain=DOMAIN)

    def test_placement_requires_a_mapping_artifact(self):
        with self.assertRaises(ValueError):
            TimelinePlacement("p1", "PLAN_1", 1, source_interval_ref="ref_1",
                              editorial_decision_ref="d1", track="V1", order_index=1,
                              timeline_start_ticks=0, timeline_end_ticks=100,
                              mapping_artifact_ref=None, timeline_domain=DOMAIN)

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

    def _raw(self, **kw):
        base = dict(placement_id="p1", plan_id="PLAN_1", plan_revision=1,
                    source_interval_ref="ref_1", editorial_decision_ref="d1", track="V1",
                    order_index=1, timeline_start_ticks=0, timeline_end_ticks=100,
                    mapping_artifact_ref="map1", timeline_domain=DOMAIN)
        base.update(kw)
        return TimelinePlacement(**base)

    def test_playback_speed_is_pinned_to_1_0(self):
        # O-2: A.7 pins playback_speed -> "1.0"; the runtime must express the same scope.
        with self.assertRaises(ValueError):
            self._raw(playback_speed="2.0")

    def test_transition_is_pinned_to_hard_cut(self):
        # O-2: A.7 pins transition -> HARD_CUT; "hard cuts only" is enforced in code, not
        # only in the schema.
        with self.assertRaises(ValueError):
            self._raw(transition="CROSSFADE")

    def test_record_uses_the_A7_field_name_timeline_domain(self):
        rec = self._mk("p1", 0, 100, 1).to_record()
        self.assertIn("timeline_domain", rec)
        self.assertNotIn("domain", rec)        # A.7 wins; no compatibility alias retained
        self.assertEqual(rec["timeline_domain"],
                         {"domain_id": "tlA", "time_base": {"num": 1, "den": 1000}})
        self.assertEqual(rec["playback_speed"], "1.0")
        self.assertEqual(rec["transition"], "HARD_CUT")
        self.assertEqual(rec["endpoint_semantics"], "half_open")
        for key in ("placement_id", "plan_id", "plan_revision", "source_interval_ref",
                    "editorial_decision_ref", "track", "order_index", "timeline_start_ticks",
                    "timeline_end_ticks", "mapping_artifact_ref", "timeline_domain",
                    "playback_speed", "transition"):
            self.assertIn(key, rec, f"missing A.7 required field {key}")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_placement -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.placement'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/placement.py
"""L4 timeline placements. Timeline coordinates are NOT source coordinates.

O-2: the normative A.7 field name is `timeline_domain` -- A.7 wins. No compatibility alias is
retained because no implementation has shipped. `playback_speed` and `transition` are
runtime-enforced to the same initial scope A.7 pins, so the runtime record and the schema
cannot disagree. `to_record()` emits the exact A.7 shape.

(`TimelineInterval` in Task 11 keeps its own `domain` field: that is the T11 timeline-domain
interval primitive, not the A.7 placement record.)
"""
from __future__ import annotations
from dataclasses import dataclass
from gate3.timeline import TimelineDomain

INITIAL_PLAYBACK_SPEED = "1.0"
INITIAL_TRANSITION = "HARD_CUT"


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
    timeline_domain: TimelineDomain
    playback_speed: str = INITIAL_PLAYBACK_SPEED
    transition: str = INITIAL_TRANSITION
    endpoint_semantics: str = "half_open"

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
        if self.playback_speed != INITIAL_PLAYBACK_SPEED:
            raise ValueError("initial scope permits playback speed 1.0 only")
        if self.transition != INITIAL_TRANSITION:
            raise ValueError("initial scope permits hard cuts only")
        if self.endpoint_semantics != "half_open":
            raise ValueError("timeline intervals are half-open")

    def to_record(self) -> dict:
        """The persisted Appendix A.7 shape (exact normative field names)."""
        return {
            "placement_id": self.placement_id,
            "plan_id": self.plan_id,
            "plan_revision": self.plan_revision,
            "source_interval_ref": self.source_interval_ref,
            "editorial_decision_ref": self.editorial_decision_ref,
            "track": self.track,
            "order_index": self.order_index,
            "timeline_start_ticks": self.timeline_start_ticks,
            "timeline_end_ticks": self.timeline_end_ticks,
            "mapping_artifact_ref": self.mapping_artifact_ref,
            "timeline_domain": {
                "domain_id": self.timeline_domain.domain_id,
                "time_base": {"num": self.timeline_domain.time_base.num,
                              "den": self.timeline_domain.time_base.den},
            },
            "playback_speed": self.playback_speed,
            "transition": self.transition,
            "endpoint_semantics": self.endpoint_semantics,
        }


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
Expected: PASS — `OK` (8 tests)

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
from gate3.evidence import is_verifier_produced

TECHNICAL_CHECKS = [{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}]

# The full verifier-computed provenance shape (see Task 18). A technical PASS is only
# meaningful when it is backed by a verifier-COMPUTED attestation.
VERIFIER_ATT = {
    "attestation_id": "att_fixture",
    "verifier_attempt_id": "vatt_fixture",
    "verifier_entry_point_id": "gate3.verify.run_verification",
    "producing_entry_point_ids": ["gate3.refinement.refine"],
    "named_inputs": ["fixture.mp4"],
    "named_input_digest": "0" * 64,
    "method": "re-derive-pts-membership-from-container",
    "configuration_digest": "cfg-fixture",
    "observations": [{"refinement_id": "r1", "endpoints_are_pts_members": True}],
    "observed_result": [{"refinement_id": "r1", "endpoints_are_pts_members": True}],
    "subject_assertion_refs": ["r1"],
    "NOT_OBSERVED": ["real-media execution"],
    "agreement": "AGREE",
    "independent_of_producer": True,
}

class TestQC(unittest.TestCase):
    def test_technical_scope_records_only_technical_checks(self):
        # O-6: the report must DECLARE the evidence the attestation covers.
        r = QCReport("q1", artifact_id="art1", qc_scope="technical",
                     checks=list(TECHNICAL_CHECKS), supporting_evidence_refs=["r1"],
                     verifier_attestation=VERIFIER_ATT)
        self.assertEqual(r.status, "PASS")
        self.assertEqual(r.qc_scope, "technical")

    def test_an_attestation_about_other_evidence_cannot_confer_a_pass(self):
        # O-6: a real verifier-produced attestation that does NOT cover this report's
        # declared evidence is still BLOCKED.
        r = QCReport("q1x", artifact_id="art1", qc_scope="technical",
                     checks=list(TECHNICAL_CHECKS), supporting_evidence_refs=["r_unrelated"],
                     verifier_attestation=VERIFIER_ATT)
        self.assertEqual(r.status, "BLOCKED")
        # ...and declaring NO supporting evidence is fail-closed.
        bare = QCReport("q1y", artifact_id="art1", qc_scope="technical",
                        checks=list(TECHNICAL_CHECKS), verifier_attestation=VERIFIER_ATT)
        self.assertEqual(bare.status, "BLOCKED")

    def test_technical_pass_is_blocked_without_a_verifier_attestation(self):
        # F6: neither an absent attestation nor a hand-written flag pair establishes a PASS.
        bare = QCReport("q1a", artifact_id="art1", qc_scope="technical", checks=list(TECHNICAL_CHECKS))
        fabricated = QCReport("q1b", artifact_id="art1", qc_scope="technical",
                              checks=list(TECHNICAL_CHECKS),
                              verifier_attestation={"agreement": "AGREE",
                                                    "independent_of_producer": True})
        self.assertEqual(bare.status, "BLOCKED")
        self.assertEqual(fabricated.status, "BLOCKED")
        self.assertFalse(is_verifier_produced(fabricated.verifier_attestation))

    def test_disagreeing_attestation_blocks_a_pass(self):
        r = QCReport("q1c", artifact_id="art1", qc_scope="technical", checks=list(TECHNICAL_CHECKS),
                     verifier_attestation=dict(VERIFIER_ATT, agreement="DISAGREE"))
        self.assertEqual(r.status, "BLOCKED")

    def test_editorial_scope_is_blocked_and_never_not_observed(self):
        # `NOT_OBSERVED` is an assertion_status availability marker, NEVER an
        # edit_qc_status value (canonical 7-value vocabulary: DRAFT|REFINED|REVIEWED|
        # RENDERED|PASS|REVISE|BLOCKED).
        r = QCReport("q2", artifact_id="art1", qc_scope="editorial", checks=[])
        self.assertEqual(r.status, "BLOCKED")
        self.assertNotEqual(r.status, "NOT_OBSERVED")

    def test_attestation_ref_is_derived_and_must_match(self):
        r = QCReport("q1d", artifact_id="art1", qc_scope="technical", checks=list(TECHNICAL_CHECKS),
                     supporting_evidence_refs=["r1"], verifier_attestation=VERIFIER_ATT)
        self.assertEqual(r.verifier_attestation_ref, "att_fixture")     # derived, not asserted
        with self.assertRaises(ValueError):
            QCReport("q1e", artifact_id="art1", qc_scope="technical", checks=list(TECHNICAL_CHECKS),
                     verifier_attestation=VERIFIER_ATT, verifier_attestation_ref="att_something_else")

    def test_persisted_record_matches_the_appendix_a9_shape(self):
        r = QCReport("q1f", artifact_id="art1", qc_scope="technical", checks=list(TECHNICAL_CHECKS),
                     supporting_evidence_refs=["r1"], verifier_attestation=VERIFIER_ATT)
        rec = r.to_record()
        self.assertEqual(set(rec), {"report_id","artifact_id","qc_scope","edit_qc_status",
                                    "checks","supporting_evidence_refs","verifier_attestation_ref"})
        self.assertEqual(rec["edit_qc_status"], "PASS")
        self.assertEqual(rec["verifier_attestation_ref"], "att_fixture")
        # A BLOCKED report carries no attestation reference at all.
        blocked = QCReport("q1g", artifact_id="art1", qc_scope="technical",
                           checks=list(TECHNICAL_CHECKS))
        self.assertNotIn("verifier_attestation_ref", blocked.to_record())
        self.assertEqual(blocked.to_record()["edit_qc_status"], "BLOCKED")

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

from gate3.evidence import is_verifier_produced

SCOPES = ("technical", "editorial")
CANONICAL_EVIDENCE_CLASSES = ("MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED",
                              "EDITORIAL_INFERENCE")
EDITORIAL_CLASSES = ("VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE")


@dataclass(frozen=True)
class QCReport:
    report_id: str
    artifact_id: str
    qc_scope: str
    checks: list = field(default_factory=list)
    supporting_evidence_refs: list = field(default_factory=list)
    verifier_attestation: dict | None = None
    # A.9 persists a REFERENCE, not an embedded object. The reference is DERIVED from the
    # verifier attestation when one is supplied -- never asserted independently (F10).
    verifier_attestation_ref: str | None = None

    def __post_init__(self) -> None:
        if self.qc_scope not in SCOPES:
            raise ValueError("qc_scope must be technical or editorial")
        for c in self.checks:
            # M10: A.9 constrains every check's result and evidence_class. Validate at the
            # producer so an invalid report cannot be emitted at all.
            if c.get("result") not in ("PASS", "FAIL", "NOT_RUN"):
                raise ValueError(f"check result must be PASS/FAIL/NOT_RUN, got {c.get('result')!r}")
            if c.get("evidence_class") not in CANONICAL_EVIDENCE_CLASSES:
                raise ValueError("check evidence_class is outside the canonical set")
            extra = set(c) - {"check", "result", "evidence_class"}
            if extra:
                raise ValueError(f"A.9 does not admit extra check keys: {sorted(extra)}")
            if self.qc_scope == "technical" and c.get("evidence_class") != "MEASURED":
                raise ValueError("technical QC may only emit MEASURED checks")
        if is_verifier_produced(self.verifier_attestation):
            expected_ref = self.verifier_attestation["attestation_id"]
            if self.verifier_attestation_ref not in (None, expected_ref):
                raise ValueError("verifier_attestation_ref does not match the attestation")
            object.__setattr__(self, "verifier_attestation_ref", expected_ref)

    @property
    def status(self) -> str:
        # Canonical §3 edit_qc_status vocabulary ONLY. NOT_OBSERVED is an availability
        # marker belonging to assertion_status, never an edit_qc_status value.
        if self.qc_scope == "editorial":
            return "BLOCKED"      # editorial QC is definitionally excluded here
        if not self.checks:
            return "DRAFT"
        if not all(c.get("result") == "PASS" for c in self.checks):
            return "REVISE"
        # section 13: a technical PASS is invalid without a verifier-COMPUTED attestation.
        # is_verifier_produced rejects a caller-authored {"agreement": ..., "independent...": ...}
        # AND a record that would fail A.10's required set (MAT-5).
        if not is_verifier_produced(self.verifier_attestation):
            return "BLOCKED"
        # O-6: the attestation must be SUBJECT-BOUND to THIS report's declared evidence; an
        # attestation about some other refinement cannot authorize a PASS here.
        subjects = set(self.verifier_attestation["subject_assertion_refs"])
        if not subjects & set(self.supporting_evidence_refs):
            return "BLOCKED"
        if self.verifier_attestation["agreement"] != "AGREE":
            return "BLOCKED"
        if self.verifier_attestation["independent_of_producer"] is not True:
            return "BLOCKED"
        return "PASS"


    def to_record(self) -> dict:
        """The persisted Appendix A.9 shape (exactly its required + optional keys)."""
        record = {
            "report_id": self.report_id,
            "artifact_id": self.artifact_id,
            "qc_scope": self.qc_scope,
            "edit_qc_status": self.status,
            "checks": [dict(c) for c in self.checks],
            "supporting_evidence_refs": list(self.supporting_evidence_refs),
        }
        if self.verifier_attestation_ref:
            record["verifier_attestation_ref"] = self.verifier_attestation_ref
        return record


def bare_pass_is_insufficient(record: dict) -> bool:
    """A bare edit_qc_status=PASS must never be consumed without scope + supporting evidence."""
    if record.get("edit_qc_status") != "PASS":
        return False
    return not (record.get("qc_scope") and record.get("supporting_evidence_refs"))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_qc -v`
Expected: PASS — `OK` (9 tests)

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
import unittest, tempfile, pathlib, time
from gate3.lease import Lease, WALL_CLOCK_CEILING_SECONDS, DISK_CEILING_MIB, MAX_CONCURRENCY, directory_mib

class TestLease(unittest.TestCase):
    def test_ceilings_are_the_owner_resolved_values(self):
        self.assertEqual(WALL_CLOCK_CEILING_SECONDS, 300)
        self.assertEqual(DISK_CEILING_MIB, 256)
        self.assertEqual(MAX_CONCURRENCY, 1)

    def test_wall_clock_is_measured_from_the_lease_own_timestamps(self):
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d) as lease:
                time.sleep(0.05)
            ev = lease.evidence()
        self.assertIsNotNone(ev["observed_wall_clock_seconds"])
        self.assertGreater(ev["observed_wall_clock_seconds"], 0.0)
        self.assertIsNone(ev["resource_failure"])

    def test_peak_disk_is_measured_from_the_filesystem(self):
        with tempfile.TemporaryDirectory() as d:
            watched = pathlib.Path(d) / "watched"
            watched.mkdir()
            (watched / "blob.bin").write_bytes(b"\x00" * (2 * 1024 * 1024))
            with Lease(evidence_dir=d, watched_dir=str(watched)) as lease:
                lease.sample_disk()
            ev = lease.evidence()
        self.assertGreaterEqual(ev["observed_peak_disk_mib"], 1.9)
        self.assertLess(ev["observed_peak_disk_mib"], 3.0)

    def test_disk_ceiling_breach_is_recorded_as_resource_failure(self):
        import gate3.lease as lease_mod
        original = lease_mod.DISK_CEILING_MIB
        lease_mod.DISK_CEILING_MIB = 0
        try:
            with tempfile.TemporaryDirectory() as d:
                with Lease(evidence_dir=d) as lease:
                    lease._peak_disk_mib = 5.0
                ev = lease.evidence()
        finally:
            lease_mod.DISK_CEILING_MIB = original
        self.assertEqual(ev["resource_failure"], "DISK_EXCEEDED")

    def test_wall_clock_breach_is_recorded_as_resource_failure(self):
        import gate3.lease as lease_mod
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d) as lease:
                lease._acquired_at = time.monotonic() - 301.0
                lease._released_at = time.monotonic()
            ev = lease.evidence()
        self.assertEqual(ev["resource_failure"], "WALL_CLOCK_EXCEEDED")

    def test_second_concurrent_holder_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with Lease(evidence_dir=d):
                with self.assertRaises(RuntimeError):
                    Lease(evidence_dir=d).__enter__()

    def test_lock_lives_outside_the_repository(self):
        import gate3.lease as lease_mod
        self.assertNotIn(str(pathlib.Path.cwd()), str(lease_mod._lock_path()))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_lease -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.lease'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/lease.py
"""Single heavy-execution lease with OBSERVABLE 300 s / 256 MiB ceilings (addendum B).

Wall clock is computed from the lease's OWN acquire/release timestamps, and peak disk
is measured from the filesystem -- caller-supplied constants are not trusted, because
a constant can silently satisfy a ceiling it never exercised.
"""
from __future__ import annotations
import json
import os
import pathlib
import tempfile
import time

WALL_CLOCK_CEILING_SECONDS = 300
DISK_CEILING_MIB = 256
MAX_CONCURRENCY = 1


def _lock_path() -> pathlib.Path:
    """Lock lives in the system temp dir, NOT the repo, so it cannot pollute the tree."""
    return pathlib.Path(tempfile.gettempdir()) / "gate3-heavy-lease.lock"


def directory_mib(path: str) -> float:
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total / (1024 * 1024)


class Lease:
    def __init__(self, *, evidence_dir: str, watched_dir: str | None = None):
        self.evidence_dir = pathlib.Path(evidence_dir)
        self.watched_dir = watched_dir or evidence_dir
        self._acquired_at: float | None = None
        self._released_at: float | None = None
        self._peak_disk_mib = 0.0
        self._resource_failure: str | None = None
        # MAT-7: measured, not asserted. `max_heavy_children` is the OBSERVED peak number of
        # concurrently live heavy children, so the concurrency ceiling is evidenced rather
        # than echoed from a constant.
        self._live_heavy_children = 0
        self._max_heavy_children = 0

    def __enter__(self) -> "Lease":
        lock = _lock_path()
        try:
            fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
        except FileExistsError:
            raise RuntimeError("heavy-execution lease already held (concurrency must be 1)")
        self._acquired_at = time.monotonic()
        return self

    def __exit__(self, *exc) -> None:
        self._released_at = time.monotonic()
        try:
            _lock_path().unlink()
        except FileNotFoundError:
            pass

    def sample_disk(self) -> None:
        """Call during the run so the PEAK is observed, not a final reading."""
        self._peak_disk_mib = max(self._peak_disk_mib, directory_mib(self.watched_dir))

    def heavy_child_enter(self) -> "Lease":
        """Mark the start of a heavy child and RECORD the observed peak concurrency (MAT-7)."""
        self._live_heavy_children += 1
        self._max_heavy_children = max(self._max_heavy_children, self._live_heavy_children)
        return self

    def heavy_child_exit(self) -> None:
        if self._live_heavy_children > 0:
            self._live_heavy_children -= 1

    @property
    def observed_wall_clock_seconds(self) -> float | None:
        """Final wall clock. None until the lease is RELEASED."""
        if self._acquired_at is None or self._released_at is None:
            return None
        return self._released_at - self._acquired_at

    @property
    def elapsed_seconds(self) -> float:
        """Wall clock SO FAR. Valid while the lease is still held, so a caller can
        compute a remaining budget. Use this inside the `with`, never
        `observed_wall_clock_seconds`."""
        if self._acquired_at is None:
            return 0.0
        end = self._released_at if self._released_at is not None else time.monotonic()
        return end - self._acquired_at

    def mark_resource_failure(self, reason: str) -> None:
        """Record a breach even when the run stops early."""
        self._resource_failure = reason

    def evidence(self) -> dict:
        wall = self.observed_wall_clock_seconds
        failure = self._resource_failure          # an explicit early-stop breach wins
        if failure is None:
            if wall is not None and wall > WALL_CLOCK_CEILING_SECONDS:
                failure = "WALL_CLOCK_EXCEEDED"
            elif self._peak_disk_mib > DISK_CEILING_MIB:
                failure = "DISK_EXCEEDED"
        ev = {
            "acquired_monotonic": self._acquired_at, "released_monotonic": self._released_at,
            "observed_wall_clock_seconds": wall,
            "observed_peak_disk_mib": self._peak_disk_mib,
            # MAT-7: OBSERVED peak heavy-child concurrency (None if no heavy child ran),
            # alongside the configured ceiling. The ceiling is never inferred from the
            # constant alone.
            "observed_max_heavy_children": (self._max_heavy_children
                                            if self._max_heavy_children else None),
            "configured_concurrency": MAX_CONCURRENCY,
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
Expected: PASS — `OK` (7 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/lease.py tests/gate3/test_lease.py
git commit -m "feat(gate3): heavy-execution lease and ceiling checks"
```

---

### Task 26: Machine-readable schemas

**Files:** Create `schemas/gate3/*.json` (12 files), `tests/gate3/test_schemas.py`

- [ ] **Step 1: Write the failing test**

Write `tests/gate3/test_schemas.py` **exactly as given in Appendix A.13** — that module is NORMATIVE and
replaces the shorthand below. An earlier draft of this step carried only three parse-only cases
(`exists`, `additionalProperties`, no-placeholder); those pass on *eleven missing schemas* and on any
invented token, so they cannot detect the failures this task exists to prevent. Appendix A.13 pins all
twelve required-key sets, the canonical vocabularies, the A.1/A.9 conditionals, and a closed-world token
registry.

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas -v`
Expected: FAIL — `FileNotFoundError: schemas/gate3/ingress_candidate.json` (no schema file exists yet)

- [ ] **Step 3: Write minimal implementation**

Write each of the twelve files **exactly as stated in Appendix A.1–A.12**. Appendix A is **NORMATIVE and
supersedes any shorthand in this task**: do not paraphrase, do not "follow the same shape", and do not infer
a required-key set from a frozen Python representation. In particular, A.1's required set includes
`stream_index`, and `time_base_or_rate` / `mapping_artifact_ref` are required **conditionally** by
`time_domain` through A.1's `allOf` clauses — copying an earlier draft of this task would silently drop
both.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas -v`
Expected: PASS — all **18** Appendix A.13 cases green.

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
import unittest, tempfile, pathlib, struct, os
from gate3.fixturegen import generate_fixture, RECIPES, build_mp4, scratch_dir

class TestFixtureGen(unittest.TestCase):
    def test_generated_bytes_are_a_real_iso_bmff_container(self):
        with scratch_dir("t27_container") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            raw = pathlib.Path(out["path"]).read_bytes()
        self.assertEqual(raw[4:8], b"ftyp")                 # real container magic
        self.assertIn(b"moov", raw)
        self.assertIn(b"stts", raw)                          # timing table present
        self.assertIn(b"mdhd", raw)                          # media timescale present

    def test_timing_lives_in_the_container_not_a_side_field(self):
        with scratch_dir("t27_sidefield") as d:
            a = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            b = generate_fixture("cfr_30000_1001", d, out_name="b.mp4")
            # Same API call shape, different container timing tables -> different bytes.
            self.assertNotEqual(a["sha256"], b["sha256"])
            self.assertNotEqual(a["container_sha256_of_stts"], b["container_sha256_of_stts"])

    def test_revision_recipe_shares_timing_but_differs_in_bytes(self):
        with scratch_dir("t27_revision") as d:
            a = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            r = generate_fixture("revision_reencode", d, out_name="r.mp4")
            self.assertNotEqual(a["sha256"], r["sha256"])            # re-encode -> new digest
            self.assertEqual(a["container_sha256_of_stts"], r["container_sha256_of_stts"])

    def test_recipes_commit_no_binary_media(self):
        for name, r in RECIPES.items():
            self.assertEqual(r["check_in_method"], "recipe + oracle metadata only")

    def test_unknown_recipe_rejected(self):
        with scratch_dir("t27_unknown") as d:
            with self.assertRaises(KeyError):
                generate_fixture("nope", d, out_name="x.mp4")

    def test_generator_hands_back_byte_identity_not_timing_oracles(self):
        # F13/R-11: the return value must NOT include mdhd/stts VALUES. If it did, a later
        # "measurement" could silently read the recipe's answer instead of the container.
        with scratch_dir("t27_no_oracle") as d:
            out = generate_fixture("origin_nonzero", d, out_name="o.mp4")
        for forbidden in ("media_timescale", "sample_count", "media_time_offset",
                          "pts_ticks", "tail_duration_ticks", "sample_deltas"):
            self.assertNotIn(forbidden, out)
        self.assertEqual(set(out), {"fixture", "path", "sha256",
                                    "container_sha256_of_stts", "byte_count"})

    def test_scratch_dir_honours_the_declared_artifact_root(self):
        # F18: under the Task-38 lease every child must generate INSIDE the single
        # watched GATE3_ARTIFACT_ROOT, otherwise the 256 MiB ceiling is unobservable.
        with tempfile.TemporaryDirectory() as root:
            os.environ["GATE3_ARTIFACT_ROOT"] = root
            try:
                with scratch_dir("probe") as d:
                    self.assertTrue(str(pathlib.Path(d).resolve()).startswith(
                        str(pathlib.Path(root).resolve())))
                    self.assertTrue(pathlib.Path(d).is_dir())
                    pathlib.Path(d, "blob.bin").write_bytes(b"x" * 16)
                    self.assertTrue((pathlib.Path(root) / "probe" / "blob.bin").exists())
            finally:
                os.environ.pop("GATE3_ARTIFACT_ROOT", None)
        # ...and falls back to ephemeral scratch when no root is declared.
        with scratch_dir("fallback") as d:
            self.assertTrue(pathlib.Path(d).is_dir())

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fixturegen -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.fixturegen'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/fixturegen.py
"""Pure in-repo deterministic synthetic media generator.

Emits a REAL ISO-BMFF (MP4) container. Presentation timing is carried by the
container itself -- `mdhd.timescale` plus the `stts` sample-delta table, with an
optional `elst` media-time offset -- and NOT by any authored side-field. That is
what makes the later measurement genuinely source-native against named bytes
(G3-DESIGN-v1 section 20), rather than circular recovery of a value we wrote down.

No container is committed: only the recipe and the oracle metadata are checked in.
"""
from __future__ import annotations
import contextlib
import hashlib
import os
import pathlib
import struct
import tempfile


@contextlib.contextmanager
def scratch_dir(name: str = "gate3"):
    """Yield scratch space for generated media and derived artifacts.

    F18: when ``GATE3_ARTIFACT_ROOT`` is set (Task 38's single lease), EVERY synthetic
    artifact must be written under that one watched root -- otherwise the 256 MiB
    transient-media ceiling observes nothing. Under a declared root the directory is
    deliberately NOT cleaned up, so the lease can measure CUMULATIVE disk. With no root
    declared the helper falls back to ephemeral scratch.
    """
    root = os.environ.get("GATE3_ARTIFACT_ROOT")
    if root:
        d = pathlib.Path(root) / name
        d.mkdir(parents=True, exist_ok=True)
        yield str(d)
    else:
        with tempfile.TemporaryDirectory() as d:
            yield d


# --- ISO-BMFF box writers -------------------------------------------------


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", 8 + len(payload)) + kind + payload


def _full(kind: bytes, version: int, flags: int, payload: bytes) -> bytes:
    return _box(kind, struct.pack(">B", version) + flags.to_bytes(3, "big") + payload)


def _ftyp() -> bytes:
    return _box(b"ftyp", b"isom" + struct.pack(">I", 0x200) + b"isomiso2mp41")


def _mvhd(timescale: int, duration: int) -> bytes:
    p = struct.pack(">II", 0, 0)                       # deterministic zeros, no wall clock
    p += struct.pack(">II", timescale, duration)
    p += struct.pack(">iH", 0x00010000, 0x0100)
    p += b"\x00" * 10
    p += struct.pack(">9i", 0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000)
    p += b"\x00" * 24
    p += struct.pack(">I", 2)
    return _full(b"mvhd", 0, 0, p)


def _tkhd(track_id: int, duration: int) -> bytes:
    p = struct.pack(">II", 0, track_id) + b"\x00" * 4 + struct.pack(">I", duration)
    p += b"\x00" * 8
    p += struct.pack(">hhhh", 0, 0, 0x0100, 0)
    p += struct.pack(">9i", 0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000)
    p += struct.pack(">II", 0, 0)
    return _full(b"tkhd", 0, 3, p)


def _elst(media_time: int) -> bytes:
    return _full(b"elst", 0, 0, struct.pack(">I", 1) + struct.pack(">IiHH", 0, media_time, 1, 0))


def _mdhd(timescale: int, duration: int) -> bytes:
    p = struct.pack(">II", 0, 0) + struct.pack(">II", timescale, duration)
    p += struct.pack(">HH", 0x55C4, 0)
    return _full(b"mdhd", 0, 0, p)


def _hdlr() -> bytes:
    return _full(b"hdlr", 0, 0, b"\x00" * 4 + b"vide" + b"\x00" * 12 + b"Synthetic\x00")


def _stsd() -> bytes:
    entry = struct.pack(">I", 16) + b"synt" + b"\x00" * 6 + struct.pack(">H", 1)
    return _full(b"stsd", 0, 0, struct.pack(">I", 1) + entry)


def _stts(deltas: tuple[int, ...]) -> bytes:
    """Run-length encoded sample-delta table. THIS is where timing is carried."""
    runs: list[list[int]] = []
    for d in deltas:
        if runs and runs[-1][1] == d:
            runs[-1][0] += 1
        else:
            runs.append([1, d])
    p = struct.pack(">I", len(runs))
    for count, delta in runs:
        p += struct.pack(">II", count, delta)
    return _full(b"stts", 0, 0, p)


def _stsc_stsz_stco(sample_count: int) -> bytes:
    stsc = _full(b"stsc", 0, 0, struct.pack(">I", 1) + struct.pack(">III", 1, sample_count, 1))
    stsz = _full(b"stsz", 0, 0, struct.pack(">II", 0, sample_count))
    stco = _full(b"stco", 0, 0, struct.pack(">I", 1) + struct.pack(">I", 0))
    return stsc + stsz + stco


def sample_deltas_from_pts(pts_ticks: tuple[int, ...], tail_duration_ticks: int) -> tuple[int, ...]:
    """Derive the stts sample-duration table from a presentation PTS sequence.

    sample_count == len(pts_ticks). The durations are the consecutive PTS
    differences PLUS one explicit final sample duration. The final duration is the
    LAST SAMPLE's extent, NOT another presentation PTS -- this is what keeps T1/T5
    tail semantics coherent and stops the parser inventing a phantom frame.
    """
    if len(pts_ticks) < 1 or tail_duration_ticks <= 0:
        raise ValueError("need at least one PTS and a positive tail duration")
    diffs = [pts_ticks[i + 1] - pts_ticks[i] for i in range(len(pts_ticks) - 1)]
    if any(d <= 0 for d in diffs):
        raise ValueError("presentation PTS must be strictly increasing")
    return tuple(diffs + [tail_duration_ticks])


def build_mp4(*, media_timescale: int, sample_deltas: tuple[int, ...],
              media_time_offset: int = 0, variant_tag: bytes = b"",
              declared_duration: int | None = None) -> bytes:
    duration = sum(sample_deltas)
    # `declared_duration` lets a test build a container whose mdhd/mvhd duration DISAGREES
    # with the stts-derived span, so the T1/R-10 consistency check can be exercised.
    declared = duration if declared_duration is None else declared_duration
    stbl = _box(b"stbl", _stsd() + _stts(sample_deltas) + _stsc_stsz_stco(len(sample_deltas)))
    minf = _box(b"minf", stbl)
    mdia = _box(b"mdia", _mdhd(media_timescale, declared) + _hdlr() + minf)
    edts = _box(b"edts", _elst(media_time_offset)) if media_time_offset else b""
    trak = _box(b"trak", _tkhd(1, declared) + edts + mdia)
    moov = _box(b"moov", _mvhd(media_timescale, declared) + trak)
    free = _box(b"free", variant_tag) if variant_tag else b""
    return _ftyp() + moov + free + _box(b"mdat", b"\x00" * 8)


# Each recipe declares the PRESENTATION PTS sequence plus one explicit final sample
# duration. The stts table is DERIVED (see sample_deltas_from_pts), so the measured
# presentation sequence is exactly `pts_ticks` -- the approved T7 precedent.
RECIPES = {
    "cfr_4s_shape": {"media_timescale": 25,
                     "pts_ticks": (0, 13, 25, 38, 50, 63, 75, 88), "tail_duration_ticks": 12,
                     "check_in_method": "recipe + oracle metadata only"},
    "cfr_30000_1001": {"media_timescale": 30000,
                       "pts_ticks": (0, 1001, 2002), "tail_duration_ticks": 1001,
                       "check_in_method": "recipe + oracle metadata only"},
    "vfr_nonuniform": {"media_timescale": 1000,
                       "pts_ticks": (0, 40, 80, 160, 280), "tail_duration_ticks": 500,
                       "check_in_method": "recipe + oracle metadata only"},
    # Same intended temporal structure and timing as the control, DIFFERENT bytes.
    "revision_reencode": {"media_timescale": 25,
                          "pts_ticks": (0, 13, 25, 38, 50, 63, 75, 88), "tail_duration_ticks": 12,
                          "variant_tag": b"reencode-v2",
                          "check_in_method": "recipe + oracle metadata only"},
    "origin_nonzero": {"media_timescale": 25,
                       "pts_ticks": (0, 13, 25, 38, 50, 63, 75, 88), "tail_duration_ticks": 12,
                       "media_time_offset": 125,
                       "check_in_method": "recipe + oracle metadata only"},
}


def generate_fixture(recipe_name: str, out_dir: str, *, out_name: str) -> dict:
    """Write deterministic synthetic container bytes.

    Returns byte identity/path metadata only. Technical timing claims MUST be
    obtained by measuring the generated bytes with `gate3.container.parse_iso_bmff_timing`,
    never from these convenience fields.
    """
    r = RECIPES[recipe_name]
    deltas = sample_deltas_from_pts(tuple(r["pts_ticks"]), r["tail_duration_ticks"])
    blob = build_mp4(media_timescale=r["media_timescale"], sample_deltas=deltas,
                     media_time_offset=r.get("media_time_offset", 0),
                     variant_tag=r.get("variant_tag", b""))
    path = pathlib.Path(out_dir) / out_name
    path.write_bytes(blob)
    return {
        "fixture": recipe_name,
        "path": str(path),
        "sha256": hashlib.sha256(blob).hexdigest(),
        # Digest of the timing-carrying structures only, so a revision can share
        # intended timing while differing in bytes.
        "container_sha256_of_stts": hashlib.sha256(
            _stts(deltas) + _mdhd(r["media_timescale"], sum(deltas))).hexdigest(),
        "byte_count": len(blob),
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_fixturegen -v`
Expected: PASS — `OK` (7 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/fixturegen.py tests/gate3/test_fixturegen.py
git commit -m "feat(gate3): in-repo ISO-BMFF synthetic container generator (timing carried by the container)"
```

---

### Task 28: Fixture catalog with recipes and oracles

**Files:** Create `tests/gate3/fixtures/catalog.json`, `tests/gate3/fixtures/__init__.py`, `tests/gate3/test_catalog.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_catalog.py
# NOTE: this module is an M2 module (Task 28) and must stay SELF-CONTAINED. It therefore
# imports NOTHING from `gate3.container` (created by Task 31, an M3 task). The catalog's
# MEASURED oracles are verified in Task 31, where the measurement actually exists.
import unittest, json, pathlib

from gate3.fixturegen import RECIPES      # Task 27 (earlier M2 task) -- backward ref, M2-safe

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

    def test_every_entry_names_a_recipe_the_generator_declares(self):
        # Structural only (M2): the recipe name must be one the generator will accept.
        # Task 31 additionally verifies that each declared oracle value equals the value
        # MEASURED from the generated container bytes.
        doc = json.loads(CATALOG.read_text())
        for f in doc["fixtures"]:
            self.assertIn(f["recipe"], RECIPES, f["id"])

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

Write `tests/gate3/fixtures/catalog.json` (pure JSON — no leading comment line):

```json
{
  "catalog_version": "gate3.v1",
  "check_in_method": "recipe + oracle metadata only",
  "oracle_basis": "Every expected value below is MEASURED from the generated container bytes via gate3.container.parse_iso_bmff_timing; no value is copied from a recipe side-field.",
  "fixtures": [
    {"id": "fx_cfr_control", "recipe": "cfr_4s_shape",
     "expected_properties": {"vfr": "false", "p": "88/7", "basis": "measured_span",
                             "media_timescale": 25, "sample_count": 8,
                             "note": "alternating 13/12 deltas from exact 12.5 ticks"}},
    {"id": "fx_vfr_discriminating", "recipe": "vfr_nonuniform",
     "expected_properties": {"vfr": "true", "media_timescale": 1000,
                             "naive_seconds_times_nominal_fps_wrong": true,
                             "correct_lookup_right": true}},
    {"id": "fx_revision_reencode", "recipe": "revision_reencode",
     "expected_properties": {"content_digest_differs_from_control": true,
                             "timing_digest_matches_control": true}},
    {"id": "fx_origin_nonzero", "recipe": "origin_nonzero",
     "expected_properties": {"media_time_offset": 125, "origin_state": "MEASURED"}},
    {"id": "fx_rational_rate", "recipe": "cfr_30000_1001",
     "expected_properties": {"media_timescale": 30000, "first_sample_delta_ticks": 1001,
                             "period_is_not_1_over_30": true}}
  ]
}
```

```python
# tests/gate3/fixtures/__init__.py
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_catalog -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/fixtures
git add tests/gate3/test_catalog.py
git commit -m "feat(gate3): synthetic fixture catalog (recipes and oracles, no binary media)"
```

---

### Task 29: Gate-3-local contract-compatibility guard

**Files:** Create `src/gate3/gate_guard.py`, `tests/gate3/test_contract_compat.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_contract_compat.py
import unittest, subprocess, pathlib, tempfile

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
        # BLK-5 / B2: ONE shared semantic implementation (gate3.gate_guard). Verifies that the
        # helper itself is semantic by checking it against a module that only MENTIONS the
        # forbidden names in a string.
        from gate3.gate_guard import find_forbidden_gate_imports, scan_gate_sources
        # M-7: the real tree must actually be FOUND. An empty scan is a FAILURE, not a clean scan,
        # so the contract test asserts the scan succeeded before asserting it was clean.
        real_files, problem = scan_gate_sources()
        self.assertIsNone(problem, problem)
        self.assertTrue(real_files)
        self.assertEqual(find_forbidden_gate_imports(real_files), [],
                         "Gate-3 must not import another gate's implementation")
        import tempfile, pathlib as _p
        with tempfile.TemporaryDirectory() as d:
            probe = _p.Path(d) / "mentions_only.py"
            probe.write_text('"""This module never does `import gate0` or `from gate1 import x`."""\n'
                             'X = "import gate2"\n')
            self.assertEqual(find_forbidden_gate_imports([probe]), [],
                             "a string that merely describes a forbidden import is NOT a violation")
            real = _p.Path(d) / "really_imports.py"
            real.write_text("import gate1\n")
            self.assertEqual(len(find_forbidden_gate_imports([real])), 1,
                             "a REAL import must be rejected")

    def test_generated_media_is_ignored_and_not_committed(self):
        # N10: synthetic media is transient. It must never be tracked and must be ignored.
        tracked = subprocess.run(["git", "ls-files", "media"], capture_output=True, text=True).stdout
        self.assertEqual(tracked.strip(), "", "no media path may be tracked")
        self.assertEqual(
            subprocess.run(["git", "check-ignore", "-q", "media/probe.bin"]).returncode, 0,
            "media/ must be gitignored")

    def test_a_nested_forbidden_import_is_detected(self):
        # M-7: the scan is RECURSIVE. A nested subpackage is still Gate-3 source, and the old
        # `src/gate3/*.py` glob could never see it.
        from gate3.gate_guard import find_forbidden_gate_imports, scan_gate_sources
        with tempfile.TemporaryDirectory() as d:
            sub = pathlib.Path(d, "sub")
            sub.mkdir()
            (sub / "evil.py").write_text("import gate1\n", encoding="utf-8")
            (pathlib.Path(d) / "ok.py").write_text("import json\n", encoding="utf-8")
            files, problem = scan_gate_sources(d)
            self.assertIsNone(problem)
            self.assertEqual(len(files), 2)
            offenders = find_forbidden_gate_imports(files)
            self.assertTrue(any("evil.py" in o for o in offenders), offenders)

    def test_a_clean_nested_tree_passes(self):
        from gate3.gate_guard import find_forbidden_gate_imports, scan_gate_sources
        with tempfile.TemporaryDirectory() as d:
            sub = pathlib.Path(d, "sub")
            sub.mkdir()
            (sub / "fine.py").write_text("import json\n", encoding="utf-8")
            (pathlib.Path(d) / "ok.py").write_text("from gate3 import pts\n", encoding="utf-8")
            files, problem = scan_gate_sources(d)
            self.assertIsNone(problem)
            self.assertEqual(find_forbidden_gate_imports(files), [])

    def test_a_missing_source_tree_fails_closed_instead_of_passing_vacuously(self):
        # M-7: an EMPTY scan is not a clean scan. Reporting PASS from zero files was the
        # fail-open half of the finding.
        from gate3.gate_guard import scan_gate_sources
        with tempfile.TemporaryDirectory() as d:
            files, problem = scan_gate_sources(pathlib.Path(d) / "absent")
            self.assertEqual(files, [])
            self.assertIsNotNone(problem)
            self.assertIn("GATE3_SOURCE_ROOT_MISSING", problem)

    def test_the_real_gate3_tree_scans_recursively_and_cleanly(self):
        from gate3.gate_guard import find_forbidden_gate_imports, scan_gate_sources
        files, problem = scan_gate_sources()
        self.assertIsNone(problem)
        self.assertTrue(files)
        self.assertEqual(find_forbidden_gate_imports(files), [])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_contract_compat -v`
Expected: This is an M2 **guard** task, and Step 1 ALREADY writes the module, so there is no
"missing module" failure to observe. Run the command: once every earlier task is complete a GREEN
first execution is the **CORRECT and EXPECTED** outcome. Record what actually happens; do NOT
manufacture a failing assertion (ruling R-7). If it fails, fix the offending earlier task rather
than weakening the guard.

- [ ] **Step 3: Write minimal implementation**

This task also creates `src/gate3/gate_guard.py`, the **single** Gate-3-local Gate-ownership checker, so
that the guard test (here) and the verifier's own self-check (Task 30) share ONE implementation instead of
two subtly different ones.

The check is **import-semantic, not textual** (BLK-5/B2): it parses each `src/gate3/*.py` and inspects real
`ast.Import` / `ast.ImportFrom` nodes. A string literal that merely *describes* a forbidden import is not a
violation — `verify.py` contains exactly such strings in its own call to this helper, and a substring scan
would falsely fail on it. Do not obfuscate those literals to satisfy a textual guard.

```python
# src/gate3/gate_guard.py
"""Gate-3-local Gate-ownership guard. ONE semantic implementation, shared.

Import-semantic (AST), never substring: Gate-3 source legitimately contains the forbidden gate
names in strings and comments that DESCRIBE the prohibition, so a textual scan false-positives on
its own guard. Both the Task-29 contract test and the Task-30 verifier self-check call this.

M-7: the scan is RECURSIVE over the whole Gate-3 source tree -- a nested subpackage is still Gate-3
source -- and it FAILS CLOSED when the expected root is missing or the scan yields no files. A
guard that reports PASS from an empty scan is not a guard.
"""
from __future__ import annotations
import ast
import pathlib

FORBIDDEN_GATES = ("gate0", "gate1", "gate2")


def find_forbidden_gate_imports(paths) -> list[str]:
    """Return '<file>: import <name>' for every REAL import of another gate's implementation."""
    offending: list[str] = []
    for path in sorted(pathlib.Path(p) for p in paths):
        try:
            tree = ast.parse(path.read_text(), filename=str(path))
        except SyntaxError as exc:                  # a module we cannot parse is a hard failure
            offending.append(f"{path.name}: UNPARSEABLE ({exc.msg})")
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in FORBIDDEN_GATES:
                        offending.append(f"{path.name}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                if (node.module or "").split(".")[0] in FORBIDDEN_GATES:
                    offending.append(f"{path.name}: from {node.module} import ...")
    return offending


GATE_SOURCE_ROOT = "src/gate3"


def scan_gate_sources(root=None) -> tuple[list[pathlib.Path], str | None]:
    """M-7: (files, problem). RECURSIVE, and fail-closed rather than vacuously clean.

    `root` is injectable so the guard's own tests can exercise a nested tree and a missing
    tree without leaving the repository.
    """
    base = pathlib.Path(root) if root is not None else pathlib.Path(GATE_SOURCE_ROOT)
    if not base.is_dir():
        return [], f"GATE3_SOURCE_ROOT_MISSING: {base}"
    files = sorted(base.rglob("*.py"))
    if not files:
        return [], f"GATE3_SOURCE_SCAN_EMPTY: {base}"
    return files, None


def gate_source_files(root=None) -> list[pathlib.Path]:
    """Every Gate-3 source file, recursively. Callers that must fail closed use
    `scan_gate_sources` and treat a non-None problem as a mandatory failure."""
    files, _ = scan_gate_sources(root)
    return files
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_contract_compat -v`
Expected: PASS — `OK` (9 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_contract_compat.py
git commit -m "test(gate3): Gate-3-local contract-compatibility guard (M2 exit)"
```

**M2 exit criterion:** every module for Tasks 1–29 passes under stdlib `unittest`, **run from the repository
root**, in one serial pass with no concurrent heavy execution. The explicit module list below is the
normative M2 command; `scripts/run-gate3-suite.sh` (Task 38) is its M3 superset.

```
PYTHONPATH=src python3 -m unittest \
  tests.gate3.test_smoke tests.gate3.test_rational tests.gate3.test_pts \
  tests.gate3.test_temporal_snapping tests.gate3.test_temporal_precision \
  tests.gate3.test_temporal_vfr tests.gate3.test_temporal_tail \
  tests.gate3.test_temporal_duration tests.gate3.test_temporal_discontinuity \
  tests.gate3.test_ordinal tests.gate3.test_timeline tests.gate3.test_mapping \
  tests.gate3.test_prerevision tests.gate3.test_refinement_request \
  tests.gate3.test_ingress tests.gate3.test_relations tests.gate3.test_refinement \
  tests.gate3.test_evidence tests.gate3.test_attestation tests.gate3.test_editorial \
  tests.gate3.test_presentation tests.gate3.test_plan tests.gate3.test_placement \
  tests.gate3.test_qc tests.gate3.test_lease tests.gate3.test_schemas \
  tests.gate3.test_fixturegen tests.gate3.test_catalog \
  tests.gate3.test_contract_compat -q
```

(`test_suite_budget` is M3 and is deliberately **excluded** here: it is the task that runs everything else
and must never discover itself. See Task 38.)

---

### Task 30: Independent Gate-3 verifier entry point

**Files:** Create `src/gate3/verify.py`, `scripts/verify-gate3.py`, `tests/gate3/test_verify.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_verify.py
import unittest, tempfile, json, pathlib
# NOTE: `gate3.container` is created by Task 31, which executes BEFORE this task (ruling R-15).
# The verifier imports it lazily inside `_re_derive`; this module only needs the producers below.
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

class TestVerifier(unittest.TestCase):
    def test_verifier_entry_point_is_distinct_from_producer(self):
        with scratch_dir("t30_1") as d:
            rep = run_verification(evidence_dir=d)
        self.assertEqual(rep["verifier_entry_point_id"], "gate3.verify.run_verification")
        self.assertNotIn(rep["verifier_entry_point_id"], rep["producing_entry_point_ids"])

    def test_verifier_writes_a_report_with_checks(self):
        with scratch_dir("t30_2") as d:
            rep = run_verification(evidence_dir=d)
            self.assertTrue((pathlib.Path(d) / "verification-report.json").exists())
        self.assertTrue(rep["checks"])

    def test_verifier_reports_not_observed_rather_than_guessing(self):
        with scratch_dir("t30_3") as d:
            rep = run_verification(evidence_dir=d)
        self.assertIn("NOT_OBSERVED", rep)

    def test_a_fabricated_tail_subject_cannot_agree(self):
        # B1: the verifier must RE-DERIVE the tail from the measured bytes. A subject claiming a
        # stream tail at an end the container does not have must DISAGREE -- even though its start
        # is a genuine presentation PTS member, which is exactly why PTS membership alone could
        # never have been sufficient.
        from gate3.container import parse_iso_bmff_timing
        from gate3.fixturegen import generate_fixture, scratch_dir
        from gate3.verify import mandatory_checks_passed, run_verification
        with scratch_dir("t30_tail") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            m = parse_iso_bmff_timing(out["path"])
            fake = {"refinement_id": "ref_fake", "start_ticks": 0, "end_ticks": 1000,
                    "end_is_stream_tail": True,
                    "source_content_digest": m["source_bytes_sha256"],
                    "stream_index": 0, "evidence_class": "MEASURED", "time_domain": "source_pts"}
            rep = run_verification(evidence_dir=str(d), subjects=[fake],
                                   container_path=out["path"])
        self.assertEqual(rep["attestation"]["agreement"], "DISAGREE")
        ok, failures = mandatory_checks_passed(rep)
        self.assertFalse(ok)
        self.assertTrue(any("independent_re_derivation" in f for f in failures), failures)
        self.assertTrue(any("source_stream_and_tail_identity" in f for f in failures), failures)
        obs = rep["attestation"]["observations"][0]
        self.assertTrue(obs["endpoints_are_pts_members"])      # the START is legitimate...
        self.assertFalse(obs["tail_matches_measured_tail"])    # ...the TAIL is fabricated
        self.assertEqual(obs["derived_tail_end_ticks"], m["duration_ts"])

    def test_a_subject_naming_a_stream_the_container_lacks_cannot_agree(self):
        # M-6: stream identity is BOUND, so a bogus index must never AGREE.
        from gate3.container import parse_iso_bmff_timing
        from gate3.fixturegen import generate_fixture, scratch_dir
        from gate3.verify import run_verification
        with scratch_dir("t30_stream") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            m = parse_iso_bmff_timing(out["path"])
            subj = {"refinement_id": "ref_s99", "start_ticks": 0, "end_ticks": 50,
                    "end_is_stream_tail": False,
                    "source_content_digest": m["source_bytes_sha256"],
                    "stream_index": 99, "evidence_class": "MEASURED", "time_domain": "source_pts"}
            rep = run_verification(evidence_dir=str(d), subjects=[subj],
                                   container_path=out["path"])
        self.assertEqual(rep["attestation"]["agreement"], "DISAGREE")
        obs = rep["attestation"]["observations"][0]
        self.assertFalse(obs["stream_identity_matches"])
        self.assertEqual(obs["measured_stream_index"], 0)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.verify'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/verify.py
"""Independent Gate-3 verifier: RE-DERIVES from named inputs (sections 11, 19).

The verifier is not a rubber stamp. It takes the subject refinement records and the named input
artifacts, re-derives the answer itself, computes `agreement` from its own observation, and
derives `independent_of_producer` from a computed entry-point-identity comparison -- never from a
caller-supplied string or a hard-coded literal.

B1 -- SOURCE-CONTENT BINDING. PTS equality is NOT source identity: a re-encoded revision can share
an identical presentation sequence while being different bytes. The verifier therefore requires the
subject's declared `source_content_digest` to equal the digest of the container bytes it ACTUALLY
measured, and refuses AGREE otherwise. `parse_iso_bmff_timing` returns `source_bytes_sha256`, so the
byte identity is measured, never asserted. (Revision LABELS are still not emitted; the digest IS
the byte identity, so revision identifiers cannot contradict it.)

B1 -- STREAM AND TAIL BINDING. Byte identity alone is not sufficient either. The measurement also
returns the measured `stream_index`, and a subject claiming `end_is_stream_tail` is checked against
the tail the verifier DERIVES from the measured container facts. PTS membership alone would let a
fabricated tail through, because a fabricated end can be made a legitimate member of some table.

B2 -- LOAD-BEARING SELF-CHECKS. `run_verification` emits every check with an explicit `result`, and
exposes `mandatory_checks_passed`. A report containing any non-PASS mandatory check is NOT
acceptable evidence, and `build_receipt` refuses it.
"""
from __future__ import annotations
import hashlib
import json
import pathlib

from gate3.gate_guard import find_forbidden_gate_imports, scan_gate_sources

VERIFIER_ID = "gate3.verify.run_verification"
PRODUCING_IDS = ("gate3.refinement.refine", "gate3.fixturegen.generate_fixture")

#: Checks that must ALL report PASS before a report is acceptable evidence (B2).
MANDATORY_VERIFIER_CHECKS = (
    "canonical_contract_blob_unchanged",
    "gate3_does_not_import_other_gates",
    "independent_re_derivation",
    # M-6: source/stream identity is mandatory in its own right, so a report can never be
    # acceptable evidence on an attestation whose stream identity was not bound.
    "source_stream_and_tail_identity",
)


def _re_derive(refinement: dict, container_path: str) -> dict:
    """Re-derive from the CONTAINER bytes, independently of the producing attempt.

    B1: endpoint membership, SOURCE-BYTE IDENTITY, STREAM IDENTITY and (when the subject claims a
    stream tail) the DERIVED TAIL are all answered here from the measured bytes. A tail end is
    never accepted on the strength of the subject's own claim: `end_is_stream_tail` used to exempt
    the subject from the endpoint check entirely, which is precisely how a fabricated tail survived
    to a claimable receipt.
    """
    from gate3.container import parse_iso_bmff_timing
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.temporal import tail_end
    m = parse_iso_bmff_timing(container_path)
    pts = m["pts_ticks"]
    start = refinement["start_ticks"]
    end = refinement["end_ticks"]
    declared = refinement.get("source_content_digest")
    measured = m["source_bytes_sha256"]
    claimed_stream = refinement.get("stream_index")
    measured_stream = m.get("stream_index")
    derived_tail_end = None
    tail_matches = None
    if refinement.get("end_is_stream_tail"):
        table = PtsTable(time_base=TimeBase(1, m["media_timescale"]), ticks=tuple(pts))
        facts = {k: m.get(k) for k in ("nb_frames", "duration_ts", "duration_consistency")}
        try:
            derived = tail_end(table, container_facts=facts)
            derived_tail_end = derived.end_ticks if derived.binding_eligible else None
        except ValueError:
            derived_tail_end = None
        tail_matches = derived_tail_end is not None and derived_tail_end == end
        endpoints_are_pts_members = start in pts
    else:
        endpoints_are_pts_members = start in pts and end in pts
    return {
        "endpoints_are_pts_members": endpoints_are_pts_members,
        "declared_source_digest": declared,
        "measured_source_digest": measured,
        "source_bytes_match": bool(declared) and declared == measured,
        "claimed_stream_index": claimed_stream,
        "measured_stream_index": measured_stream,
        "stream_identity_matches": claimed_stream == measured_stream,
        "derived_tail_end_ticks": derived_tail_end,
        "tail_matches_measured_tail": tail_matches,
    }


def build_verifier_attestation_from_re_derivation(*, subjects, container_path: str,
                                                  config_digest: str,
                                                  expected_total_tests: int | None = None) -> dict:
    """Compute the attestation; do NOT accept a caller-supplied agreement flag."""
    observations = []
    agreements = []
    for ref in subjects:
        obs = _re_derive(ref, container_path)
        obs["refinement_id"] = ref["refinement_id"]
        observations.append(obs)
        # B1/M-6: source bytes, STREAM identity and -- when a tail is claimed -- the DERIVED tail
        # must all agree. PTS membership alone is insufficient.
        ok = (obs["endpoints_are_pts_members"] and obs["source_bytes_match"]
              and obs["stream_identity_matches"])
        if ref.get("end_is_stream_tail"):
            ok = ok and bool(obs["tail_matches_measured_tail"])
        agreements.append(ok)
    agreement = "AGREE" if agreements and all(agreements) else "DISAGREE"
    independent = VERIFIER_ID not in PRODUCING_IDS
    measured_digest = hashlib.sha256(pathlib.Path(container_path).read_bytes()).hexdigest()
    att = {
        "attestation_id": "att_" + hashlib.sha256(
            "|".join(r["refinement_id"] for r in subjects).encode()).hexdigest()[:16],
        "subject_assertion_refs": [r["refinement_id"] for r in subjects],
        "verifier_entry_point_id": VERIFIER_ID,
        "verifier_attempt_id": "vatt_" + hashlib.sha256(
            (measured_digest + VERIFIER_ID).encode()).hexdigest()[:16],
        "producing_entry_point_ids": list(PRODUCING_IDS),
        "named_inputs": [container_path],
        "named_input_digest": measured_digest,
        "method": "re-derive-pts-membership-and-source-bytes-from-container",
        "configuration_digest": config_digest,
        "observations": observations,
        # A.10 REQUIRES observed_result. Emit the verifier's OWN re-derivation record so the
        # schema is satisfiable by the only legitimate constructor.
        "observed_result": observations,
        "agreement": agreement,
        "independent_of_producer": bool(independent),
        "expected_total_tests": expected_total_tests,
        "NOT_OBSERVED": ["real-media execution", "provider inference", "model execution",
                         "protected-media processing", "real editorial decisions"],
    }
    return att


def _check_contract_blob() -> dict:
    p = pathlib.Path("docs/architecture/CANONICAL_CONTRACTS.md")
    if not p.exists():
        return {"check": "canonical_contract_blob_unchanged", "status": "NOT_OBSERVED",
                "result": "NOT_OBSERVED"}
    observed = hashlib.sha1(b"blob " + str(p.stat().st_size).encode() + b"\0"
                            + p.read_bytes()).hexdigest()
    expected = "c0b665d70b311dd98b7ff9f4f564b2d5750ed17b"
    return {"check": "canonical_contract_blob_unchanged", "observed": observed,
            "expected_git_blob": expected,
            "result": "PASS" if observed == expected else "FAIL"}


def _check_gate_ownership() -> dict:
    # B2: the verifier's OWN self-check must be the SAME semantic check the contract test uses.
    # A substring scan over src/gate3/*.py also matched this module's own source (which names the
    # forbidden literals in order to check for them), so the check could never pass.
    # M-7: the scan is RECURSIVE and FAILS CLOSED. A missing or empty Gate-3 tree is a mandatory
    # failure, never a vacuous PASS.
    files, problem = scan_gate_sources()
    if problem:
        return {"check": "gate3_does_not_import_other_gates", "result": "FAIL",
                "offenders": [problem], "scanned_files": []}
    offenders = find_forbidden_gate_imports(files)
    return {"check": "gate3_does_not_import_other_gates",
            "result": "PASS" if not offenders else "FAIL", "offenders": offenders,
            "scanned_files": [str(p) for p in files]}


def mandatory_checks_passed(report: dict) -> tuple:
    """(ok, failures) -- every mandatory check must be present and report PASS (B2)."""
    checks = report.get("checks") if isinstance(report, dict) else None
    if not isinstance(checks, list):
        return False, ["REPORT_HAS_NO_CHECKS"]
    by_name = {c.get("check"): c for c in checks if isinstance(c, dict)}
    failures = []
    for name in MANDATORY_VERIFIER_CHECKS:
        entry = by_name.get(name)
        if entry is None:
            failures.append(f"MISSING_MANDATORY_CHECK: {name}")
        elif entry.get("result") != "PASS":
            failures.append(f"MANDATORY_CHECK_NOT_PASS: {name}={entry.get('result')!r}")
    for c in checks:
        if isinstance(c, dict) and c.get("result") == "FAIL":
            failures.append(f"CHECK_FAILED: {c.get('check')}")
    return (not failures), failures


def run_verification(*, evidence_dir: str, subjects=None, container_path: str | None = None,
                     config_digest: str = "gate3-default") -> dict:
    checks = [_check_contract_blob(), _check_gate_ownership()]
    attestation = None
    if subjects and container_path:
        attestation = build_verifier_attestation_from_re_derivation(
            subjects=subjects, container_path=container_path, config_digest=config_digest)
        # Normalize to PASS/FAIL so the mandatory-check rule is uniform, while keeping the
        # computed agreement alongside it for diagnosis.
        checks.append({"check": "independent_re_derivation",
                       "result": "PASS" if attestation["agreement"] == "AGREE" else "FAIL",
                       "agreement": attestation["agreement"],
                       "attestation_id": attestation["attestation_id"]})
        # M-6: source/stream identity as its OWN mandatory check.
        identity_ok = all(
            o.get("source_bytes_match") and o.get("stream_identity_matches")
            and (o.get("tail_matches_measured_tail") is not False)
            for o in attestation["observations"])
        checks.append({"check": "source_stream_and_tail_identity",
                       "result": "PASS" if identity_ok else "FAIL",
                       "subjects": [o["refinement_id"] for o in attestation["observations"]]})
    report = {
        "verifier_entry_point_id": VERIFIER_ID,
        "producing_entry_point_ids": list(PRODUCING_IDS),
        "checks": checks,
        "attestation": attestation,
        "NOT_OBSERVED": ["real-media execution", "provider inference", "model execution",
                         "protected-media processing", "real editorial decisions"],
    }
    ok, failures = mandatory_checks_passed(report)
    report["mandatory_checks_passed"] = ok
    report["mandatory_check_failures"] = failures
    d = pathlib.Path(evidence_dir)
    d.mkdir(parents=True, exist_ok=True)
    (d / "verification-report.json").write_text(json.dumps(report, indent=2, sort_keys=True))
    return report
```

The `Files:` line above declares `scripts/verify-gate3.py`, so a PRODUCING block must exist
(M-1: a declared-and-staged path with no producer is an orphan). The wrapper adds NO verification
logic — it parses arguments, calls the single semantic implementation, prints the machine-readable
report, and exits non-zero when the mandatory checks did not all pass. Keeping the logic in one place
is what makes `independent_of_producer` meaningful.

```python
# scripts/verify-gate3.py
"""Thin CLI wrapper over `src/gate3/verify.py` (mirrors the Gate-0 verifier entry point)."""
from __future__ import annotations
import argparse
import json
import pathlib

from gate3.verify import run_verification


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Independent Gate-3 verifier entry point")
    ap.add_argument("--evidence-dir", required=True)
    ap.add_argument("--container", required=True,
                    help="the NAMED source container the verifier measures itself")
    ap.add_argument("--subjects-json", default=None,
                    help="path to a JSON list of subject refinement records")
    ap.add_argument("--config-digest", default="gate3-default")
    args = ap.parse_args(argv)

    subjects = None
    if args.subjects_json:
        subjects = json.loads(pathlib.Path(args.subjects_json).read_text())
    report = run_verification(evidence_dir=args.evidence_dir, subjects=subjects,
                              container_path=args.container,
                              config_digest=args.config_digest)
    print(json.dumps({
        "verifier_entry_point_id": report["verifier_entry_point_id"],
        "agreement": (report.get("attestation") or {}).get("agreement"),
        "mandatory_checks_passed": report["mandatory_checks_passed"],
        "mandatory_check_failures": report["mandatory_check_failures"],
        "report": str(pathlib.Path(args.evidence_dir) / "verification-report.json"),
    }, indent=2, sort_keys=True))
    return 0 if report["mandatory_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_verify -v`
Expected: PASS — `OK` (5 tests: the three entry-point/report cases, the fabricated-tail case and the
bogus-stream-index case)

The declared wrapper is a REAL deliverable, so exercise it end-to-end rather than leaving it an
orphan path (M-1):

Run: `PYTHONPATH=src python3 scripts/verify-gate3.py --evidence-dir docs/gate3/evidence --container <fixture.mp4>`
Expected: exit 0 and `mandatory_checks_passed: true` when the mandatory checks hold; exit 1 and
`mandatory_checks_passed: false` when they do not. Never "always 0".

- [ ] **Step 5: Commit**

```bash
git add src/gate3/verify.py scripts/verify-gate3.py tests/gate3/test_verify.py
git commit -m "feat(gate3): independent verifier entry point"
```

---

### Task 31: Source-native container timing measurement (M3)

**Files:** Create `src/gate3/container.py`, `tests/gate3/test_container_timing.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_container_timing.py
import unittest, tempfile, pathlib, hashlib
from gate3.fixturegen import generate_fixture, build_mp4, scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.temporal import tail_end

class TestContainerTiming(unittest.TestCase):
    def _write(self, d, name, blob):
        p = pathlib.Path(d) / name
        p.write_bytes(blob)
        return p

    def test_timing_is_measured_from_container_boxes(self):
        with scratch_dir("t31_1") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="a.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["media_timescale"], 25)                 # from mdhd
        self.assertEqual(m["pts_ticks"], (0, 13, 25, 38, 50, 63, 75, 88))   # from stts
        self.assertEqual(m["derivation"], "stts_cumulative_sum/mdhd_timescale")

    def test_measurement_follows_the_bytes_not_a_recipe(self):
        # Two containers with DIFFERENT stts must measure differently, proving the
        # value is read from the container rather than recovered from a recipe dict.
        with scratch_dir("t31_2") as d:
            a = self._write(d, "a.mp4", build_mp4(media_timescale=25,
                                                  sample_deltas=(13, 12, 13, 12, 13, 12, 13)))
            b = self._write(d, "b.mp4", build_mp4(media_timescale=1000,
                                                  sample_deltas=(40, 40, 80, 120, 500)))
            ma, mb = parse_iso_bmff_timing(str(a)), parse_iso_bmff_timing(str(b))
        self.assertNotEqual(ma["pts_ticks"], mb["pts_ticks"])
        self.assertEqual(mb["media_timescale"], 1000)

    def test_nonzero_media_offset_is_read_from_the_edit_list(self):
        with scratch_dir("t31_3") as d:
            out = generate_fixture("origin_nonzero", d, out_name="o.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["media_time_offset"], 125)
        self.assertEqual(m["origin_state"], "MEASURED")

    def test_rational_rate_survives_as_30000_over_1001(self):
        with scratch_dir("t31_4") as d:
            out = generate_fixture("cfr_30000_1001", d, out_name="r.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["media_timescale"], 30000)
        self.assertEqual(m["sample_deltas"][0], 1001)     # 1001/30000 s per frame
        from fractions import Fraction
        period = Fraction(m["sample_deltas"][0], m["media_timescale"])
        self.assertNotEqual(period, Fraction(1, 30))

    def test_declared_duration_is_measured_and_consistent_with_stts(self):
        with scratch_dir("t31_5") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="c.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["nb_frames"], 8)                  # from the stts sample count
        self.assertEqual(m["duration_ts"], 100)              # DECLARED in mdhd
        self.assertEqual(m["derived_duration_ticks"], 100)   # IMPLIED by the stts deltas
        self.assertEqual(m["duration_consistency"], "MATCH")

    def test_inconsistent_declared_duration_is_reported_not_silently_accepted(self):
        # R-10: mdhd duration disagreeing with the stts span must be surfaced.
        with scratch_dir("t31_6") as d:
            p = self._write(d, "short.mp4", build_mp4(media_timescale=25,
                                                      sample_deltas=(13, 12, 13, 12, 13, 12, 13),
                                                      declared_duration=999))
            m = parse_iso_bmff_timing(str(p))
        self.assertEqual(m["declared_duration_ticks"], 999)
        self.assertEqual(m["derived_duration_ticks"], 88)
        self.assertEqual(m["duration_consistency"], "MISMATCH")
        self.assertNotEqual(m["duration_ts"], m["derived_duration_ticks"])

    def test_measured_container_facts_drive_the_t1_tail_derivation(self):
        # R-10/T1: the facts `tail_end` demands must come from the CONTAINER, not a literal.
        with scratch_dir("t31_7") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="t.mp4")
            m = parse_iso_bmff_timing(out["path"])
        te = tail_end(PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"]),
                      container_facts={"nb_frames": m["nb_frames"], "duration_ts": m["duration_ts"],
                                       "duration_consistency": m["duration_consistency"]})
        self.assertTrue(te.end_is_stream_tail)
        self.assertEqual(te.extent_state, "DERIVED_NOT_OBSERVED")
        self.assertTrue(te.binding_eligible)
        self.assertEqual(te.end_ticks, m["duration_ts"])     # half-open end = declared duration
        self.assertEqual(te.derivation, "duration_ts - last_pts")

    def test_catalog_oracles_equal_the_measured_container_values(self):
        # The Task 28 catalog is an ORACLE only if each declared value equals the value
        # MEASURED from the generated bytes. This lives here (not in Task 28) because
        # `gate3.container` is created by this task; Task 28 must stay M2-self-contained.
        import json
        catalog = pathlib.Path("tests/gate3/fixtures/catalog.json")
        by_id = {f["id"]: f for f in json.loads(catalog.read_text())["fixtures"]}
        probes = (("fx_cfr_control", "media_timescale", 25),
                  ("fx_vfr_discriminating", "media_timescale", 1000),
                  ("fx_origin_nonzero", "media_time_offset", 125),
                  ("fx_rational_rate", "media_timescale", 30000))
        with scratch_dir("t31_9") as d:
            for fixture_id, key, expected in probes:
                entry = by_id[fixture_id]
                out = generate_fixture(entry["recipe"], d, out_name=f"{fixture_id}.mp4")
                measured = parse_iso_bmff_timing(out["path"])
                declared = entry["expected_properties"][key]
                self.assertEqual(declared, expected, fixture_id)     # catalog is not drifting
                self.assertEqual(measured[key], declared, fixture_id)  # and matches the bytes

    def test_malformed_container_is_rejected_not_guessed(self):
        with scratch_dir("t31_8") as d:
            p = self._write(d, "bad.mp4", b"not-a-container")
            with self.assertRaises(ValueError):
                parse_iso_bmff_timing(str(p))

    def _fresh_tail_fixture(self, d, name="t.mp4"):
        """Generate a real container and return (path, measurement, table, digest)."""
        out = generate_fixture("cfr_4s_shape", d, out_name=name)
        m = parse_iso_bmff_timing(out["path"])
        table = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        return out["path"], m, table, m["source_bytes_sha256"]

    def _tail_refine(self, table, requested, *, container_path, digest, stream_index=0,
                     attempt_id="attT"):
        from gate3.refinement import refine
        return refine(table, requested, attempt_id=attempt_id,
                      tool_identity={"tool": "rehearsal"}, time_domain="source_pts",
                      precision="source-pts", source_revision_id="revA",
                      source_content_digest=digest, stream_index=stream_index,
                      container_path=container_path)

    def test_stream_identity_is_measured_not_assumed(self):
        # M-6: the measurement records WHICH stream and how many exist, so a bogus index cannot be
        # silently reinterpreted as stream 0.
        with scratch_dir("t31_sid") as d:
            out = generate_fixture("cfr_4s_shape", d, out_name="s.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["stream_index"], 0)
        self.assertEqual(m["stream_count"], 1)
        self.assertEqual(m["stream_identity_derivation"],
                         "first_timing_bearing_trak_in_moov_order")

    def test_B1_A_a_real_measured_tail_binds(self):
        # CASE B1-A: real bytes, real measured duration, matching digest, matching stream, and a
        # requested end equal to the MEASURED tail -> the tail exception applies.
        from gate3.refinement import is_binding_eligible
        with scratch_dir("t31_tailA") as d:
            path, m, table, digest = self._fresh_tail_fixture(d)
            r = self._tail_refine(table, (0, m["duration_ts"]), container_path=path,
                                  digest=digest, attempt_id="attA")
        self.assertNotIn("blocked", r, r)
        self.assertTrue(r["end_is_stream_tail"])
        self.assertEqual(r["end_ticks"], m["duration_ts"])
        self.assertTrue(is_binding_eligible(r))

    def test_B1_B_the_former_exploit_fails_closed(self):
        # CASE B1-B -- THE FORMER EXPLOIT, LITERALLY. The previous repair failed because a caller
        # could pair the REAL source digest with a fabricated duration_ts equal to the requested
        # end, and every downstream component agreed. Under B1 the tail is measured from the named
        # bytes, so declaring the real digest and requesting 1000 must FAIL: the real tail is 100.
        with scratch_dir("t31_tailB") as d:
            path, m, table, digest = self._fresh_tail_fixture(d)
            self.assertEqual(m["duration_ts"], 100)
            r = self._tail_refine(table, (0, 1000), container_path=path, digest=digest,
                                  attempt_id="attB")
        self.assertEqual(r.get("blocked"), "TAIL_RECOMPUTED_END_DIFFERS", r)
        self.assertNotIn("refinement_id", r)

    def test_B1_C_same_pts_different_bytes_is_blocked(self):
        # CASE B1-C: the stale-revision negative survives. A re-encode can share an identical PTS
        # sequence while being different bytes, so a mismatch must block.
        with scratch_dir("t31_tailC") as d:
            path, m, table, digest = self._fresh_tail_fixture(d)
            r = self._tail_refine(table, (0, m["duration_ts"]), container_path=path,
                                  digest="f" * 64, attempt_id="attC")
        self.assertEqual(r.get("blocked"), "TAIL_MEASUREMENT_SOURCE_DIGEST_MISMATCH", r)

    def test_B1_D_a_stream_index_the_container_does_not_have_is_blocked(self):
        # CASE B1-D / M-6: a single-stream container cannot verify stream 99.
        with scratch_dir("t31_tailD") as d:
            path, m, table, digest = self._fresh_tail_fixture(d)
            self.assertEqual(m["stream_count"], 1)
            r = self._tail_refine(table, (0, m["duration_ts"]), container_path=path,
                                  digest=digest, stream_index=99, attempt_id="attD")
        self.assertEqual(r.get("blocked"), "TAIL_STREAM_INDEX_MISMATCH", r)

    def test_B1_E_a_fabricated_measurement_dictionary_has_no_authoritative_path(self):
        # CASE B1-E: the exploit CHANNEL is gone. Neither the original `tail=` nor the
        # `container_measurement=` that replaced it is a parameter any more, so there is no way
        # for a caller dict of container facts to become tail evidence.
        from gate3.refinement import refine
        with scratch_dir("t31_tailE") as d:
            path, m, table, digest = self._fresh_tail_fixture(d)
            forged = {"source_bytes_sha256": digest, "nb_frames": m["nb_frames"],
                      "duration_ts": 1000, "duration_consistency": "MATCH"}
            with self.assertRaises(TypeError):
                refine(table, (0, 1000), attempt_id="attE", tool_identity={"tool": "r"},
                       time_domain="source_pts", precision="source-pts",
                       source_revision_id="revA", source_content_digest=digest,
                       stream_index=0, container_measurement=forged)

    def test_B1_F_an_unmeasurable_container_is_blocked(self):
        # CASE B1-F: a path that cannot be measured is not evidence either.
        r = self._tail_refine(
            PtsTable(TimeBase(25, 1), (0, 13, 25, 38, 50, 63, 75, 88)), (0, 100),
            container_path="/nonexistent/nope.mp4", digest="d1", attempt_id="attF")
        self.assertEqual(r.get("blocked"), "TAIL_CONTAINER_UNMEASURABLE", r)

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_container_timing -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.container'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/container.py
"""Deterministic source-native timing measurement against NAMED container bytes.

Parses the ISO-BMFF boxes that actually carry presentation timing: `mdhd` (media
timescale), `stts` (sample deltas -> cumulative PTS) and `elst` (media-time offset).
The derivation is recorded so the measurement is auditable, per CANONICAL_CONTRACTS
section 2 (`MEASURED` = deterministic measurement against named bytes with derivation).
"""
from __future__ import annotations
import pathlib
import struct

DERIVATION = "stts_cumulative_sum/mdhd_timescale"


def _iter_boxes(buf: bytes, start: int, end: int):
    i = start
    while i + 8 <= end:
        size = struct.unpack_from(">I", buf, i)[0]
        kind = buf[i + 4:i + 8]
        if size < 8 or i + size > end:
            raise ValueError("malformed ISO-BMFF box size")
        yield kind, i + 8, i + size
        i += size


def _count_timing_traks(buf: bytes, start: int, end: int) -> int:
    """M-6: how many `trak` boxes carry their OWN presentation timing.

    Bounds the admissible `stream_index` values, so a bogus index cannot be verified.
    """
    n = 0
    for kind, s, e in _iter_boxes(buf, start, end):
        if kind != b"trak":
            continue
        if (_find(buf, s, e, (b"mdia", b"mdhd")) is not None
                and _find(buf, s, e, (b"mdia", b"minf", b"stbl", b"stts")) is not None):
            n += 1
    return n


def _find(buf: bytes, start: int, end: int, path: tuple[bytes, ...]):
    for kind, s, e in _iter_boxes(buf, start, end):
        if kind == path[0]:
            return (s, e) if len(path) == 1 else _find(buf, s, e, path[1:])
    return None


def parse_iso_bmff_timing(path: str) -> dict:
    raw = pathlib.Path(path).read_bytes()
    if raw[4:8] != b"ftyp":
        raise ValueError("not an ISO-BMFF container")
    moov = _find(raw, 0, len(raw), (b"moov",))
    if moov is None:
        raise ValueError("missing moov")
    mdhd = _find(raw, moov[0], moov[1], (b"trak", b"mdia", b"mdhd"))
    stts = _find(raw, moov[0], moov[1], (b"trak", b"mdia", b"minf", b"stbl", b"stts"))
    if mdhd is None or stts is None:
        raise ValueError("missing mdhd or stts")
    s, e = mdhd
    media_timescale = struct.unpack_from(">I", raw, s + 12)[0]
    declared_duration_ticks = struct.unpack_from(">I", raw, s + 16)[0]
    s, e = stts
    entry_count = struct.unpack_from(">I", raw, s + 4)[0]
    deltas: list[int] = []
    off = s + 8
    for _ in range(entry_count):
        count, delta = struct.unpack_from(">II", raw, off)
        deltas.extend([delta] * count)
        off += 8
    # One PTS per SAMPLE. This loop appends exactly once per sample, so the list
    # ALREADY holds the n sample start times: [0, d0, d0+d1, ...]. The accumulated
    # total is the media duration, and the final sample's duration is its own
    # extent -- NOT a further presentation PTS. Do NOT slice off the last entry.
    pts, acc = [], 0
    for d in deltas:
        pts.append(acc)
        acc += d
    elst = _find(raw, moov[0], moov[1], (b"trak", b"edts", b"elst"))
    media_time_offset = 0
    if elst is not None:
        # elst[0] points at version/flags. Layout: +4 entry_count, +8 segment_duration,
        # +12 media_time. `media_time` (the edit offset) is at +12 -- reading +8 returns
        # the segment duration and silently yields 0 for a non-zero origin.
        media_time_offset = struct.unpack_from(">i", raw, elst[0] + 12)[0]
    derived_duration_ticks = sum(deltas)
    # R-10 / T1: the container DECLARES a duration in mdhd; the stts table IMPLIES one. A
    # disagreement means the enumerated sequence cannot be trusted as the full extent, so it
    # is REPORTED (never silently accepted) and is not usable as T1 container facts.
    consistency = "MATCH" if declared_duration_ticks == derived_duration_ticks else "MISMATCH"
    return {
        "media_timescale": media_timescale,
        "sample_deltas": tuple(deltas),
        "sample_count": len(deltas),
        "pts_ticks": tuple(pts),
        # T1 container facts, measured from the bytes (never authored side-fields).
        "nb_frames": len(deltas),
        "duration_ts": declared_duration_ticks,
        "declared_duration_ticks": declared_duration_ticks,
        "derived_duration_ticks": derived_duration_ticks,
        "duration_consistency": consistency,
        "media_duration_ticks": derived_duration_ticks,
        "tail_duration_ticks": deltas[-1] if deltas else None,
        "media_time_offset": media_time_offset,
        "origin_state": "MEASURED" if media_time_offset else "ZERO",
        # M-6: stream IDENTITY, not merely source bytes. The trak whose timing is measured is the
        # FIRST timing-bearing trak in moov order, so its index is 0 and `stream_count` bounds the
        # admissible values. A single-stream container therefore makes `stream_index=99`
        # impossible to verify instead of silently reinterpreting it as stream 0.
        "stream_index": 0,
        "stream_count": _count_timing_traks(raw, moov[0], moov[1]),
        "stream_identity_derivation": "first_timing_bearing_trak_in_moov_order",
        "derivation": DERIVATION,
        "source_bytes_sha256": __import__("hashlib").sha256(raw).hexdigest(),
    }
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_container_timing -v`
Expected: PASS — `OK` (16 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/container.py tests/gate3/test_container_timing.py
git commit -m "feat(gate3): source-native container timing measurement (M3)"
```

> **Why this replaces the earlier draft.** The first draft wrote `struct.pack("<QQ", ordinal, tick)`
> into a bespoke `.bin` and then read the same authored field back — a circular "measurement" that carried
> no container timing at all, and therefore did **not** meet §20's requirement for real synthetic media
> bytes whose `stts`/edit-list/`start_time`/`r_frame_rate` behaviour is live. Timing now lives in `mdhd`
> + `stts` (+ `elst`) and is measured from those boxes with a recorded derivation.

---

### Task 32: Discriminating VFR fixture (M3)

**Files:** Create `src/gate3/discriminating.py`, `tests/gate3/test_m3_discriminating_vfr.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_discriminating_vfr.py
import json, pathlib, unittest, tempfile
from gate3.rational import Rational, TimeBase
from gate3.pts import PtsTable
from gate3.temporal import classify_vfr
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.container import parse_iso_bmff_timing

class TestDiscriminatingVfr(unittest.TestCase):
    """M3 discriminating evidence: the measured sequence comes from generated
    CONTAINER BYTES, not an in-memory literal."""

    def setUp(self):
        self._scratch = scratch_dir("t32_setup")
        d = self._scratch.__enter__()
        self.addCleanup(lambda: self._scratch.__exit__(None, None, None))
        out = generate_fixture("vfr_nonuniform", d, out_name="vfr.mp4")
        m = parse_iso_bmff_timing(out["path"])
        self.measured = m
        self.t = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
        self.assertEqual(m["media_timescale"], 1000)      # measured from mdhd

    def test_measured_sequence_is_the_declared_vfr_sequence(self):
        self.assertEqual(self.measured["pts_ticks"], (0, 40, 80, 160, 280))
        self.assertEqual(self.measured["tail_duration_ticks"], 500)

    def test_naive_seconds_times_nominal_fps_gives_the_WRONG_ordinal(self):
        # 0.5 s at a nominal 25 fps would be ordinal 12 -- but the measured container
        # has only five presentation samples, so ordinal 12 does not exist at all.
        nominal, target_ms = 25, 500
        naive_ordinal = target_ms * nominal // 1000
        self.assertEqual(naive_ordinal, 12)
        self.assertGreaterEqual(naive_ordinal, len(self.t.ticks))       # WRONG: out of range
        # Which frame is actually on screen at 0.5 s? The one that STARTED at 280,
        # whose extent runs to 780. `first_at_or_after` is None past the last PTS, so
        # a coverage question must use covering_tick.
        self.assertIsNone(self.t.first_at_or_after(target_ms))
        correct_tick = self.t.covering_tick(target_ms)
        self.assertEqual(correct_tick, 280)                             # measured, correct

    def test_correct_method_uses_lookup_on_the_measured_pts(self):
        self.assertEqual(self.t.covering_tick(500), 280)     # measured coverage
        self.assertEqual(self.t.first_at_or_after(40), 40)
        self.assertEqual(self.t.covering_tick(40), 40)

    def test_classification_is_true_and_uses_measured_deltas(self):
        vfr, p, basis, deviation = classify_vfr(self.t, None)
        self.assertEqual(vfr, "true")
        self.assertEqual(basis, "measured_span")

    def test_the_persisted_report_proves_the_MEASURED_contrast(self):
        # B2: the decisive property is measured, not asserted. A caller boolean is not evidence.
        from gate3.discriminating import (EXPECTED_CONTROL_VFR, EXPECTED_FIXTURE_VFR,
                                          build_discriminating_report, REPORT_NAME)
        with scratch_dir("t32_b2a") as d:
            ctrl = generate_fixture("cfr_4s_shape", d, out_name="c.mp4")
            fix = generate_fixture("vfr_nonuniform", d, out_name="v.mp4")
            rep = build_discriminating_report(control_path=ctrl["path"],
                                              fixture_path=fix["path"],
                                              verifier_attempt_id="run-1", out_dir=str(d))
            persisted = pathlib.Path(d, REPORT_NAME)
            # scratch_dir is a TRANSIENT TemporaryDirectory, so the persisted report has to be
            # read WHILE it exists -- asserting after the block would test the filesystem instead.
            self.assertTrue(persisted.is_file())
            self.assertEqual(json.loads(persisted.read_text())["report_id"], rep["report_id"])
        self.assertEqual(rep["control_measurement"]["vfr"], EXPECTED_CONTROL_VFR)
        self.assertEqual(rep["fixture_measurement"]["vfr"], EXPECTED_FIXTURE_VFR)
        self.assertTrue(rep["discriminating_vfr_verified"])
        self.assertTrue(rep["mandatory_checks_passed"])

    def test_report_verification_fails_closed_on_every_tamper(self):
        # B2 probes D-H: missing evidence, wrong classifications, wrong digests, wrong run, and a
        # caller trying to assert the verdict instead of measuring it.
        from gate3.discriminating import (build_discriminating_report,
                                          verify_discriminating_report)
        with scratch_dir("t32_b2b") as d:
            ctrl = generate_fixture("cfr_4s_shape", d, out_name="c.mp4")
            fix = generate_fixture("vfr_nonuniform", d, out_name="v.mp4")
            rep = build_discriminating_report(control_path=ctrl["path"],
                                              fixture_path=fix["path"],
                                              verifier_attempt_id="run-1")
            ok, errs = verify_discriminating_report(rep, expected_run_attempt="run-1",
                                                    control_path=ctrl["path"],
                                                    fixture_path=fix["path"])
            self.assertTrue(ok, errs)
            # D. measurement evidence missing
            self.assertFalse(verify_discriminating_report(
                dict(rep, control_measurement={}))[0])
            # E. the control is not CFR
            self.assertFalse(verify_discriminating_report(
                dict(rep, control_measurement=dict(rep["control_measurement"], vfr="true")))[0])
            # F. the fixture is not VFR (so nothing is discriminated)
            self.assertFalse(verify_discriminating_report(
                dict(rep, fixture_measurement=dict(rep["fixture_measurement"], vfr="false")))[0])
            # G. the evidence on disk does not match the recorded digest
            self.assertFalse(verify_discriminating_report(
                rep, control_path=fix["path"], fixture_path=ctrl["path"])[0])
            # H. the report belongs to another run
            self.assertFalse(verify_discriminating_report(
                rep, expected_run_attempt="a-different-run")[0])
            # and a caller-supplied verdict cannot substitute for the measurement
            self.assertFalse(verify_discriminating_report(
                dict(rep, discriminating_vfr_verified=False))[0])
            # a report whose checks were stripped is not acceptable evidence either
            self.assertFalse(verify_discriminating_report(dict(rep, checks=[]))[0])

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_discriminating_vfr -v`
Expected: Step 1 ALREADY writes the module, so there is no "missing module" failure to observe.
This is a **capability-absence check**, not a fabricated production RED (ruling R-7): the task adds
no production code, so once Task 27 (generator) and Task 31 (measurement) exist a GREEN first
execution is the **CORRECT and EXPECTED** outcome. Record it as green; do not manufacture a failing
production assertion.

- [ ] **Step 3: Write minimal implementation — the PERSISTED discriminating-VFR report**

No change to the fixtures and no new canonical contract. This step adds the Gate-3-local module that
turns the discriminating contrast into PERSISTED, MEASURED evidence, because **B2: a caller boolean is
not evidence**. The decisive property is read from container bytes — the CFR control must measure
`vfr "false"` and the non-uniform fixture `vfr "true"` — and the fixture must be independently the
**mandatory discriminating fixture**: it asserts *both* that the naive `seconds × nominal FPS` method
yields the wrong frame *and* that enumerated-PTS lookup yields the right one. A fixture on which the
two methods agree does **not** satisfy M3.

```python
# src/gate3/discriminating.py
"""Gate-3-local PERSISTED discriminating-VFR verification (B2).

B2: the receipt used to gate on a CALLER-SUPPLIED BOOLEAN. A boolean is not evidence -- it is a
claim about evidence. This module produces and verifies a persisted report whose decisive property
is MEASURED deterministically from container bytes:

    a CFR control container        -> vfr "false"
    the non-uniform fixture        -> vfr "true"

The CONTRAST is what makes the fixture discriminating. A fixture on which the naive
`seconds x nominal FPS` method and enumerated-PTS lookup agree proves nothing, and neither does
`basis == "measured_span"`, which is true for essentially any measured sequence with two ticks.

HONEST SCOPE: this is structural, content-addressed provenance, NOT cryptographic
non-forgeability. A party able to write arbitrary bytes into the evidence directory could forge a
report. That limitation is recorded rather than papered over.
"""
from __future__ import annotations
import hashlib
import json
import pathlib

PRODUCER_ID = "gate3.discriminating.build_discriminating_report"
REPORT_NAME = "discriminating-vfr-report.json"
EXPECTED_CONTROL_VFR = "false"
EXPECTED_FIXTURE_VFR = "true"
REQUIRED_CHECKS = ("control_measured_from_bytes", "fixture_measured_from_bytes",
                   "control_is_cfr", "fixture_is_vfr", "contrast_is_discriminating")


def classify_container(container_path: str) -> dict:
    """MEASURE one container and classify it. Nothing here is taken from a caller."""
    from gate3.container import parse_iso_bmff_timing
    from gate3.pts import PtsTable
    from gate3.rational import TimeBase
    from gate3.temporal import classify_vfr
    m = parse_iso_bmff_timing(container_path)
    table = PtsTable(TimeBase(m["media_timescale"], 1), m["pts_ticks"])
    vfr, period, basis, deviation = classify_vfr(table, None)
    return {
        "source_bytes_sha256": m["source_bytes_sha256"],
        "media_timescale": m["media_timescale"],
        "nb_frames": m["nb_frames"],
        "duration_ts": m["duration_ts"],
        "duration_consistency": m["duration_consistency"],
        "pts_ticks": list(m["pts_ticks"]),
        "stream_index": m["stream_index"],
        "stream_count": m["stream_count"],
        "vfr": vfr,
        "governing_basis": basis,
        "measured_reference_period": (
            f"{period.numerator}/{period.denominator}" if period is not None else None),
        "declared_rate_deviation": deviation,
        "derivation": m["derivation"],
    }


def build_discriminating_report(*, control_path: str, fixture_path: str,
                                verifier_attempt_id: str,
                                config_digest: str = "gate3-default",
                                out_dir: str | None = None) -> dict:
    """MEASURE both containers and persist the contrast. Takes NO caller verdict."""
    control = classify_container(control_path)
    fixture = classify_container(fixture_path)
    control_vfr, fixture_vfr = control["vfr"], fixture["vfr"]
    discriminating = (control_vfr == EXPECTED_CONTROL_VFR
                      and fixture_vfr == EXPECTED_FIXTURE_VFR
                      and control["source_bytes_sha256"] != fixture["source_bytes_sha256"])
    checks = [
        {"check": "control_measured_from_bytes",
         "result": "PASS" if control["source_bytes_sha256"] else "FAIL"},
        {"check": "fixture_measured_from_bytes",
         "result": "PASS" if fixture["source_bytes_sha256"] else "FAIL"},
        {"check": "control_is_cfr",
         "result": "PASS" if control_vfr == EXPECTED_CONTROL_VFR else "FAIL",
         "measured": control_vfr},
        {"check": "fixture_is_vfr",
         "result": "PASS" if fixture_vfr == EXPECTED_FIXTURE_VFR else "FAIL",
         "measured": fixture_vfr},
        {"check": "contrast_is_discriminating",
         "result": "PASS" if discriminating else "FAIL"},
    ]
    report = {
        "report_id": "dvr_" + hashlib.sha256(
            (control["source_bytes_sha256"] + fixture["source_bytes_sha256"]
             + verifier_attempt_id).encode()).hexdigest()[:16],
        "producing_entry_point_id": PRODUCER_ID,
        "verifier_attempt_id": verifier_attempt_id,
        "configuration_digest": config_digest,
        "control_source_sha256": control["source_bytes_sha256"],
        "fixture_source_sha256": fixture["source_bytes_sha256"],
        "control_measurement": control,
        "fixture_measurement": fixture,
        "checks": checks,
        "mandatory_checks_passed": all(c["result"] == "PASS" for c in checks),
        "discriminating_vfr_verified": bool(discriminating),
        "decisive_property": "control vfr=false; discriminating fixture vfr=true",
        "basis_is_not_sufficient": ("governing_basis==measured_span is NOT the test; the MEASURED "
                                    "contrast is"),
        "provenance_scope": "structural-content-addressed (NOT cryptographic non-forgeability)",
        "NOT_OBSERVED": ["real-media execution", "provider/cloud inference", "model execution",
                         "protected-media processing"],
    }
    if out_dir:
        d = pathlib.Path(out_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / REPORT_NAME).write_text(json.dumps(report, indent=2, sort_keys=True))
    return report


def load_discriminating_report(path):
    """Open and parse the persisted report. Returns (report, errors)."""
    if not path:
        return None, ["NO_DISCRIMINATING_VFR"]
    p = pathlib.Path(path)
    if not p.is_file():
        return None, ["NO_DISCRIMINATING_VFR"]
    try:
        return json.loads(p.read_text()), []
    except Exception as exc:
        return None, [f"DISCRIMINATING_REPORT_UNPARSEABLE: {type(exc).__name__}"]


def verify_discriminating_report(report, *, expected_run_attempt: str | None = None,
                                 control_path: str | None = None,
                                 fixture_path: str | None = None):
    """Structural + content-addressed validation of a PERSISTED report. Returns (ok, errors)."""
    if not isinstance(report, dict):
        return False, ["NO_DISCRIMINATING_VFR"]
    checks = report.get("checks")
    if not isinstance(checks, list):
        return False, ["DISCRIMINATING_REPORT_HAS_NO_CHECKS"]
    errors: list[str] = []
    by_name = {c.get("check"): c for c in checks if isinstance(c, dict)}
    for name in REQUIRED_CHECKS:
        entry = by_name.get(name)
        if entry is None:
            errors.append(f"MISSING_DISCRIMINATING_CHECK: {name}")
        elif entry.get("result") != "PASS":
            errors.append(f"DISCRIMINATING_CHECK_NOT_PASS: {name}={entry.get('result')!r}")
    if report.get("discriminating_vfr_verified") is not True:
        errors.append("DISCRIMINATING_VFR_NOT_VERIFIED")
    if report.get("mandatory_checks_passed") is not True:
        errors.append("DISCRIMINATING_REPORT_MANDATORY_CHECKS_FAILED")
    control, fixture = report.get("control_measurement"), report.get("fixture_measurement")
    if not isinstance(control, dict) or not isinstance(fixture, dict):
        errors.append("DISCRIMINATING_MEASUREMENT_EVIDENCE_MISSING")
    else:
        if control.get("vfr") != EXPECTED_CONTROL_VFR:
            errors.append("CONTROL_IS_NOT_CFR")
        if fixture.get("vfr") != EXPECTED_FIXTURE_VFR:
            errors.append("FIXTURE_IS_NOT_VFR")
        if control.get("source_bytes_sha256") != report.get("control_source_sha256"):
            errors.append("CONTROL_DIGEST_DISAGREES_WITH_MEASUREMENT")
        if fixture.get("source_bytes_sha256") != report.get("fixture_source_sha256"):
            errors.append("FIXTURE_DIGEST_DISAGREES_WITH_MEASUREMENT")
        if (control.get("source_bytes_sha256") and
                control.get("source_bytes_sha256") == fixture.get("source_bytes_sha256")):
            errors.append("CONTROL_AND_FIXTURE_ARE_THE_SAME_BYTES")
        for label, meas, path_ in (("CONTROL", control, control_path),
                                   ("FIXTURE", fixture, fixture_path)):
            if not meas.get("source_bytes_sha256"):
                errors.append(f"{label}_MEASUREMENT_WITHOUT_SOURCE_DIGEST")
            if path_:
                p = pathlib.Path(path_)
                if not p.is_file():
                    errors.append(f"{label}_MEASUREMENT_EVIDENCE_ABSENT")
                elif hashlib.sha256(p.read_bytes()).hexdigest() != meas["source_bytes_sha256"]:
                    errors.append(f"{label}_MEASUREMENT_EVIDENCE_DIGEST_MISMATCH")
    if not report.get("verifier_attempt_id"):
        errors.append("DISCRIMINATING_REPORT_WITHOUT_RUN_ATTEMPT")
    elif expected_run_attempt and report["verifier_attempt_id"] != expected_run_attempt:
        errors.append("DISCRIMINATING_REPORT_FROM_ANOTHER_RUN")
    if report.get("producing_entry_point_id") != PRODUCER_ID:
        errors.append("DISCRIMINATING_REPORT_WRONG_PRODUCER")
    return (not errors), errors
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_discriminating_vfr -v`
Expected: PASS — `OK` (6 tests)

- [ ] **Step 5: Commit**

```bash
git add src/gate3/discriminating.py tests/gate3/test_m3_discriminating_vfr.py
git commit -m "feat(gate3): persisted measured discriminating-VFR evidence (B2)"
```

---

### Task 33: Source revision / re-encode fixture (M3)

**Files:** Create `tests/gate3/test_m3_revision.py`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_m3_revision.py
import unittest, tempfile
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine
from gate3.verify import run_verification

class TestRevisionFixture(unittest.TestCase):
    def test_reencode_shares_intended_timing_but_changes_bytes(self):
        # The dedicated revision_reencode recipe must keep the INTENDED temporal
        # structure identical while changing the content digest, so the test isolates
        # stale-revision detection rather than a timing change.
        with scratch_dir("t33_1") as d:
            a = generate_fixture("cfr_4s_shape", d, out_name="v1.mp4")
            b = generate_fixture("revision_reencode", d, out_name="v2.mp4")
            # BLK-4: MEASURE WHILE THE BYTES STILL EXIST. Without a declared
            # GATE3_ARTIFACT_ROOT, scratch_dir is an ephemeral TemporaryDirectory that is
            # deleted on exit, so parsing after the block raises FileNotFoundError. This task
            # must pass on its own, not only inside Task 38's routed root.
            ma = parse_iso_bmff_timing(a["path"])
            mb = parse_iso_bmff_timing(b["path"])
        self.assertNotEqual(a["sha256"], b["sha256"])                    # different bytes
        self.assertEqual(a["container_sha256_of_stts"], b["container_sha256_of_stts"])  # same timing
        self.assertEqual(ma["pts_ticks"], mb["pts_ticks"])
        self.assertEqual(ma["media_timescale"], mb["media_timescale"])

    def test_reuse_of_a_stale_refinement_against_new_bytes_is_blocked(self):
        # B1: this is a REAL end-to-end negative, not a tautology. The two revisions share an
        # IDENTICAL presentation sequence but differ in bytes, so PTS membership alone cannot
        # tell them apart -- only source-content identity can.
        with scratch_dir("t33_2") as d:
            a = generate_fixture("cfr_4s_shape", d, out_name="v1.mp4")
            b = generate_fixture("revision_reencode", d, out_name="v2.mp4")
            ma = parse_iso_bmff_timing(a["path"])
            mb = parse_iso_bmff_timing(b["path"])
            # same enumerated timing, different bytes: the whole point
            self.assertEqual(ma["pts_ticks"], mb["pts_ticks"])
            self.assertNotEqual(a["sha256"], b["sha256"])
            # a refinement of revision A ...
            table = PtsTable(TimeBase(ma["media_timescale"], 1), ma["pts_ticks"])
            ref_a = refine(table, (ma["pts_ticks"][0], ma["pts_ticks"][-1]),
                           attempt_id="stale", tool_identity={"name": "t"},
                           time_domain="source_pts", precision="source-pts",
                           source_revision_id="revA", source_content_digest=a["sha256"],
                           stream_index=0)
            # ... verified against revision B's bytes MUST NOT AGREE
            report = run_verification(evidence_dir=str(d), subjects=[ref_a],
                                      container_path=b["path"])
            self.assertEqual(report["attestation"]["agreement"], "DISAGREE")
            self.assertFalse(report["mandatory_checks_passed"])
            # ... and the symmetric direction holds too
            reverse = run_verification(evidence_dir=str(d), subjects=[
                dict(ref_a, refinement_id="ref_revB",
                     source_content_digest=b["sha256"])], container_path=a["path"])
            self.assertEqual(reverse["attestation"]["agreement"], "DISAGREE")

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_revision -v`
Expected: Step 1 ALREADY writes the module, so there is no "missing module" failure to observe.
Capability-absence check (R-7): the task adds no production code, so a GREEN first execution after
Tasks 27/31 is **expected**. Record the actual result honestly.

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
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.rational import Rational, TimeBase

class TestOriginAndRate(unittest.TestCase):
    def test_nonzero_origin_is_measured_from_container_bytes(self):
        # The origin claim MUST come from the container's edit list, not from a
        # convenience generator field.
        with scratch_dir("t34_1") as d:
            out = generate_fixture("origin_nonzero", d, out_name="o.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["media_time_offset"], 125)
        self.assertEqual(m["origin_state"], "MEASURED")
        self.assertNotIn("presentation_origin_ticks", out)   # no side-channel claim

    def test_30000_1001_rational_rate_is_measured_and_not_collapsed_to_30(self):
        with scratch_dir("t34_2") as d:
            out = generate_fixture("cfr_30000_1001", d, out_name="r.mp4")
            m = parse_iso_bmff_timing(out["path"])
        self.assertEqual(m["media_timescale"], 30000)
        period = Rational(m["sample_deltas"][0], m["media_timescale"])   # 1001/30000
        self.assertEqual(period, Rational(1001, 30000))
        self.assertNotEqual(period, Rational(1, 30))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_origin_and_rate -v`
Expected: Step 1 ALREADY writes the module, so there is no "missing module" failure to observe.
Capability-absence check (R-7): the task adds no production code, so a GREEN first execution after
Tasks 27/31 is **expected**. Record the actual result honestly.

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
import hashlib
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

    def test_render_artifact_is_a_canonical_derived_artifact(self):
        a = SyntheticRenderAdapter()
        out = a.render({"placements": [{"placement_id": "p1", "timeline_start_ticks": 0,
                                        "timeline_end_ticks": 10, "source_interval": (0, 10)}]})
        art = out["artifact"]
        for key in ("artifact_id","artifact_type","digest","parents","producer_attempt_id",
                    "mapping_artifact_ref","retention","availability","coordinate_domain"):
            self.assertIn(key, art, f"render artifact missing {key}")
        self.assertEqual(art["artifact_type"], "rendered_output")
        self.assertEqual(art["coordinate_domain"], "rendered_output")
        self.assertEqual(art["scope"], "SYNTHETIC_FIXTURE")
        self.assertFalse(art["production_eligible"])
        self.assertTrue(art["digest"])
        self.assertGreater(len(art["output_bytes"]), 0)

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
import hashlib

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
            artifact_type="mapping_artifact", digest="d" * 16, parents=["plan_r1"],
            retention="RETAIN", availability="AVAILABLE",
        )
        # The render artifact is a canonical Derived Artifact in its own right: it must
        # carry identity, digest/type, parents, producer attempt and retention, plus the
        # rendered_output coordinate identity and synthetic-only scope.
        payload = repr([(s["placement_id"], s["rendered"]) for s in segments]).encode()
        artifact = {
            "artifact_id": "art_rendered_1",
            "artifact_type": "rendered_output",
            "digest": hashlib.sha256(payload).hexdigest(),
            "digest_algorithm": "sha256",
            "byte_count": len(payload),
            "parents": ["plan_r1"],
            "producer_attempt_id": "render_att_1",
            "mapping_artifact_ref": mapping.mapping_id,
            "coordinate_domain": "rendered_output",
            "output_time_base": {"num": 1, "den": 1000},
            "render_kind": "SYNTHETIC_TEST_HARNESS",
            "scope": "SYNTHETIC_FIXTURE",
            "production_eligible": False,
            "retention": "EPHEMERAL",
            "availability": "AVAILABLE",
            "output_bytes": payload,
        }
        return {"artifact": artifact, "rendered_frame_count": total, "mapping": mapping,
                "segments": segments}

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
Expected: PASS — `OK` (4 tests)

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
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.verify import run_verification
from gate3.attestation import build_fixture_attestation
from gate3.evidence import attestation_covers, is_verifier_produced, may_consume_for_pass

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}

class TestEndToEnd(unittest.TestCase):
    def test_chain_from_generated_bytes_through_real_verifier_to_attested_pass(self):
        with scratch_dir("t36_1") as d:
            # 1. REAL named synthetic container bytes
            out_bytes = generate_fixture("cfr_4s_shape", d, out_name="e2e.mp4")
            # 2. timing MEASURED from the container, not from a recipe side-field
            meas = parse_iso_bmff_timing(out_bytes["path"])
            table = PtsTable(TimeBase(meas["media_timescale"], 1), meas["pts_ticks"])
            # 3. deterministic Gate-3 refinement from the measured enumeration
            ref = refine(table, (0, 50), attempt_id="att1", tool_identity=TOOL,
                         time_domain="source_pts", precision="source-pts",
                         source_revision_id="rev1",
                         source_content_digest=out_bytes["sha256"], stream_index=0)
            decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor",
                                         ref["refinement_id"], 1, "ACCEPT",
                                         "structural fixture chain test", ["keep"], "pm1",
                                         fixture_scope="SYNTHETIC_FIXTURE")
            plan = EditPlanRevision("PLAN_1", 1, placements=["p1"],
                                    pinned_refinements={ref["refinement_id"]: ref},
                                    pinned_decisions={ref["refinement_id"]: decision},
                                    source_revision_ids=["rev1"],
                                    plan_scope="SYNTHETIC_FIXTURE")
            placement = TimelinePlacement("p1", "PLAN_1", 1, ref["refinement_id"], decision.decision_id,
                                          "V1", 1, 0, 50, "map1", TimelineDomain("tlA", TimeBase(1, 1000)))
            # 4. the INDEPENDENT verifier re-derives; agreement is COMPUTED
            rep = run_verification(evidence_dir=d, subjects=[ref], container_path=out_bytes["path"])
            att = rep["attestation"]
            self.assertEqual(att["agreement"], "AGREE")            # computed, not supplied
            self.assertTrue(att["independent_of_producer"])         # computed from entry-point identity
            self.assertEqual(att["verifier_entry_point_id"], "gate3.verify.run_verification")
            self.assertIn(att["verifier_entry_point_id"], ("gate3.verify.run_verification",))
            self.assertNotIn(att["verifier_entry_point_id"], att["producing_entry_point_ids"])
            self.assertTrue(att["verifier_attempt_id"])
            # the REAL verifier output satisfies the frozen full-provenance consumer check
            self.assertTrue(is_verifier_produced(att))
            # 5. render round trip
            art = SyntheticRenderAdapter().render({"placements": [{
                "placement_id": "p1", "timeline_start_ticks": placement.timeline_start_ticks,
                "timeline_end_ticks": placement.timeline_end_ticks, "source_interval": (0, 50)}]})
            # 6. a fixture-scoped plan and synthetic principal carry NO real authority
            fx = build_fixture_attestation("fx1", "SYNTHETIC_HUMAN", "recipe://fx1", "abc", ["o1"])
            self.assertFalse(fx["real_authority_eligible"])
            self.assertFalse(plan.real_authority_eligible)
            self.assertFalse(plan.export_eligible)
            # 7. technical consumption requires the COMPUTED attestation
            record = dict(ref, method_kind="deterministic", replay_availability="replayable")
            # O-6: the attestation must COVER this refinement AND the actual measured bytes.
            self.assertTrue(is_verifier_produced(att))
            self.assertIn(ref["refinement_id"], att["subject_assertion_refs"])
            self.assertEqual(att["named_input_digest"], out_bytes["sha256"])
            self.assertTrue(attestation_covers(att, record, out_bytes["sha256"]))
            self.assertTrue(may_consume_for_pass(record, attestation=att,
                                                 source_content_digest=out_bytes["sha256"]))
            # a fabricated two-key dict can never establish a pass
            self.assertFalse(may_consume_for_pass(record, attestation={"agreement": "AGREE",
                                                                      "independent_of_producer": True},
                                                  source_content_digest=out_bytes["sha256"]))
            # ...nor can the real attestation authorize a DIFFERENT refinement
            other = dict(record, refinement_id="ref_someone_else")
            self.assertFalse(may_consume_for_pass(other, attestation=att,
                                                  source_content_digest=out_bytes["sha256"]))
            self.assertEqual(art["artifact"]["artifact_type"], "rendered_output")
            self.assertTrue(art["artifact"]["digest"])

    def test_real_plan_cannot_pin_a_synthetic_principal(self):
        ref = {"refinement_id": "r1", "produced_by_gate3_refinement_attempt": True,
               "evidence_class": "MEASURED", "time_domain": "source_pts",
               "method": {"retained_enumeration": True}}
        d = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", "r1", 1, "ACCEPT",
                              "structural", [], None, fixture_scope="SYNTHETIC_FIXTURE")
        with self.assertRaises(ValueError):
            EditPlanRevision("PLAN_R", 1, placements=["p1"],
                             pinned_refinements={"r1": ref}, pinned_decisions={"r1": d},
                             plan_scope="REAL")

    def test_synthetic_decision_carries_no_real_authority(self):
        d = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", "ref_1", 1, "ACCEPT",
                              "structural test only", [], None, fixture_scope="SYNTHETIC_FIXTURE")
        self.assertFalse(d.real_authority_eligible)

    def test_caller_supplied_agreement_cannot_establish_a_pass(self):
        # self-asserted determinism is NOT certification evidence
        ref = {"refinement_id": "r9", "produced_by_gate3_refinement_attempt": True,
               "evidence_class": "MEASURED", "time_domain": "source_pts",
               "method": {"retained_enumeration": True}, "method_kind": "deterministic",
               "replay_availability": "replayable"}
        fabricated = {"agreement": "AGREE", "independent_of_producer": True}
        self.assertFalse(may_consume_for_pass(ref, attestation=fabricated))

if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_end_to_end -v`
Expected: Step 1 ALREADY writes the module, so there is no "missing module" failure to observe.
This is a CHAIN/guard task: Step 3 adds no production code, so once Tasks 1–35 are green a GREEN
first execution is the **CORRECT and EXPECTED** outcome. Record what actually happens; do NOT
manufacture a failing assertion (ruling R-7).

- [ ] **Step 3: Write minimal implementation**

No production change. This joins the full chain: candidate → deterministic refinement → human editorial
decision → versioned plan → placement → synthetic render → attested technical consumption.

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_m3_end_to_end -v`
Expected: PASS — `OK` (4 tests)

- [ ] **Step 5: Commit**

```bash
git add tests/gate3/test_m3_end_to_end.py
git commit -m "test(gate3): end-to-end synthetic chain with attested pass (M3)"
```

---

### Task 37: Implementation receipt and non-claims block

**Files:** Create `src/gate3/receipt.py`, `scripts/make-gate3-receipt.py`,
`tests/gate3/test_receipt.py`, `docs/gate3/implementation-receipt.md`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_receipt.py
import json
import pathlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record, verify_verifier_report
from gate3.refinement import refine
from gate3.verify import run_verification

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}


def _write(path: pathlib.Path, payload) -> str:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    return str(path)


class TestReceipt(unittest.TestCase):
    """The receipt consumes PERSISTED evidence. Every positive case below goes through the real
    chain: generated bytes -> measurement -> refinement -> run_verification -> persisted report,
    and every negative case removes, corrupts, mismatches or re-subjects one persisted file."""

    def _chain(self, d):
        """Build the authoritative chain and return (paths, refinement)."""
        d = pathlib.Path(d)
        out = generate_fixture("cfr_4s_shape", d, out_name="receipt.mp4")
        measured = parse_iso_bmff_timing(out["path"])
        table = PtsTable(TimeBase(measured["media_timescale"], 1), measured["pts_ticks"])
        refinement = refine(table, (0, 50), attempt_id="receipt-attempt", tool_identity=TOOL,
                            time_domain="source_pts", precision="source-pts",
                            source_revision_id="receipt-revision",
                            source_content_digest=out["sha256"], stream_index=0)
        run_verification(evidence_dir=str(d), subjects=[refinement],
                         container_path=out["path"])
        paths = {
            "verifier_report_path": str(d / "verification-report.json"),
            "container_measurement_path": _write(d / "container-measurement.json",
                                                 measurement_record(measured)),
            "resource_evidence_path": _write(d / "lease-evidence.json",
                                             {"resource_failure": None,
                                              "observed_max_heavy_children": 1,
                                              "observed_peak_disk_mib": 0.1,
                                              "observed_wall_clock_seconds": 1.0}),
        }
        # B2: the discriminating evidence is a PERSISTED report built by MEASURING a CFR control
        # against the non-uniform fixture. The receipt opens it; no verdict is passed by hand.
        from gate3.discriminating import build_discriminating_report, REPORT_NAME
        vfr = generate_fixture("vfr_nonuniform", d, out_name="vfr.mp4")
        build_discriminating_report(control_path=out["path"], fixture_path=vfr["path"],
                                    verifier_attempt_id="receipt-attempt", out_dir=str(d))
        paths["discriminating_report_path"] = str(d / REPORT_NAME)
        paths["expected_verifier_attempt_id"] = "receipt-attempt"
        return paths, refinement

    def _base(self, d):
        paths, refinement = self._chain(d)
        kwargs = dict(candidate_sha="x", suite_command="bash scripts/run-gate3-suite.sh",
                      passed=41, subject_ref=refinement["refinement_id"], **paths)
        return kwargs, refinement

    def test_receipt_records_non_claims_and_not_observed(self):
        r = build_receipt(candidate_sha="deadbeef", suite_command="x", passed=41)
        self.assertEqual(r["maturity_claimed"], "M1_CONTRACTED")   # NEVER advanced here
        self.assertIn("no real-media execution", r["non_claims"])
        self.assertIn("protected-media processing", r["NOT_OBSERVED"])
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "NO_VERIFIER_REPORT")
        self.assertIn("structural-content-addressed", r["provenance_scope"])

    def test_no_persisted_evidence_at_all_cannot_make_m3_claimable(self):
        r = build_receipt(candidate_sha="x", suite_command="c", passed=99)
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "NO_VERIFIER_REPORT")

    def test_a_nonexistent_evidence_path_is_not_evidence(self):
        # M5: a truthy path string pointing at a file that does not exist must NOT pass.
        r = build_receipt(candidate_sha="x", suite_command="c", passed=99,
                          verifier_report_path="/nonexistent/verification-report.json",
                          container_measurement_path="/nonexistent/container.json",
                          resource_evidence_path="/nonexistent/lease.json",
                          subject_ref="ref_1")
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "NO_VERIFIER_REPORT")
        self.assertIn("VERIFIER_REPORT_FILE_ABSENT", r["evidence_errors"])

    def test_a_corrupt_verifier_report_is_rejected(self):
        with scratch_dir("t37_corrupt") as d:
            kwargs, _ = self._base(d)
            pathlib.Path(kwargs["verifier_report_path"]).write_text("{ not json")
            r = build_receipt(**kwargs)
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "NO_VERIFIER_REPORT")
        self.assertTrue(any("UNPARSEABLE" in e for e in r["evidence_errors"]))

    def test_a_report_for_another_subject_is_rejected(self):
        with scratch_dir("t37_subject") as d:
            kwargs, _ = self._base(d)
            r = build_receipt(**dict(kwargs, subject_ref="ref_someone_else"))
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "VERIFIER_REPORT_INVALID")
        self.assertIn("SUBJECT_NOT_COVERED", r["evidence_errors"])

    def test_a_measurement_with_a_mismatched_source_digest_is_rejected(self):
        with scratch_dir("t37_digest") as d:
            kwargs, _ = self._base(d)
            p = pathlib.Path(kwargs["container_measurement_path"])
            rec = json.loads(p.read_text())
            rec["source_bytes_sha256"] = "f" * 64          # some other bytes
            p.write_text(json.dumps(rec))
            r = build_receipt(**kwargs)
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "VERIFIER_REPORT_INVALID")
        self.assertIn("NAMED_INPUT_DIGEST_MISMATCH", r["evidence_errors"])

    def test_a_recorded_resource_failure_blocks_the_claim(self):
        with scratch_dir("t37_resource") as d:
            kwargs, _ = self._base(d)
            p = pathlib.Path(kwargs["resource_evidence_path"])
            p.write_text(json.dumps({"resource_failure": "WALL_CLOCK_EXCEEDED"}))
            r = build_receipt(**kwargs)
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "RESOURCE_FAILURE")

    def test_a_duration_inconsistent_measurement_blocks_the_claim(self):
        with scratch_dir("t37_mismatch") as d:
            kwargs, _ = self._base(d)
            p = pathlib.Path(kwargs["container_measurement_path"])
            rec = json.loads(p.read_text())
            rec["duration_consistency"] = "MISMATCH"
            p.write_text(json.dumps(rec))
            r = build_receipt(**kwargs)
        self.assertFalse(r["m3_would_be_claimable"])
        self.assertEqual(r["m3_blocked_by"], "NO_CONTAINER_MEASUREMENT")

    def test_m3_claimable_only_from_persisted_evidence_that_is_actually_opened(self):
        with scratch_dir("t37_ok") as d:
            kwargs, refinement = self._base(d)
            r = build_receipt(**kwargs)
            # read the persisted measurement WHILE the scratch directory still exists
            measured = json.loads(pathlib.Path(kwargs["container_measurement_path"]).read_text())
        self.assertTrue(r["m3_would_be_claimable"])
        self.assertIsNone(r["m3_blocked_by"])
        self.assertEqual(r["claimed_subject_ref"], refinement["refinement_id"])
        self.assertIn(refinement["refinement_id"], r["verifier_subject_refs"])
        self.assertTrue(r["verifier_report_digest"])
        self.assertTrue(r["container_measurement_digest"])
        self.assertTrue(r["resource_evidence_digest"])
        self.assertEqual(r["container_source_sha256"], measured["source_bytes_sha256"])

    def test_receipt_writes_json(self):
        with scratch_dir("t37_write") as d:
            kwargs, _ = self._base(d)
            receipt = build_receipt(**kwargs, out_dir=d)
            written = json.loads((pathlib.Path(d) / "receipt.json").read_text())
        self.assertEqual(written["maturity_claimed"], "M1_CONTRACTED")
        self.assertTrue(written["m3_would_be_claimable"])
        self.assertEqual(written["verifier_attestation_id"],
                         receipt["verifier_attestation_id"])

    def test_a_caller_supplied_scalar_summary_is_not_accepted(self):
        # A caller-authored attestation object is NOT authoritative run linkage.
        with self.assertRaises(TypeError):
            build_receipt(candidate_sha="x", suite_command="c", passed=1,
                          verifier_attestation={"agreement": "AGREE"})

    def test_the_structural_validator_alone_does_not_demonstrate_claimability(self):
        # Lane C forged a full-shape attestation at the STRUCTURAL layer and reached
        # may_consume_for_pass=True. The structural validator is therefore necessary but NOT
        # sufficient for claimability: the real receipt path takes PATHS to persisted evidence,
        # so a forged in-memory attestation object cannot be handed to it at all.
        forged_checks = [{"check": n, "result": "PASS"} for n in
                         ("canonical_contract_blob_unchanged", "gate3_does_not_import_other_gates",
                          "independent_re_derivation", "source_stream_and_tail_identity")]
        forged = {
            "attestation_id": "att_forged", "subject_assertion_refs": ["ref_1"],
            "verifier_entry_point_id": "gate3.verify.run_verification",
            "verifier_attempt_id": "vatt_forged",
            "producing_entry_point_ids": ["gate3.refinement.refine"],
            "named_inputs": ["forged.mp4"], "named_input_digest": "a" * 64,
            "method": "re-derive-pts-membership-from-container",
            "configuration_digest": "cfg",
            "observations": [{"refinement_id": "ref_1", "endpoints_are_pts_members": True}],
            "observed_result": [{"refinement_id": "ref_1"}],
            "agreement": "AGREE", "independent_of_producer": True,
            "NOT_OBSERVED": ["real-media execution"],
        }
        report = {"verifier_entry_point_id": "gate3.verify.run_verification",
                  "checks": forged_checks, "attestation": forged}
        _att, errors = verify_verifier_report(report, subject_ref="ref_1",
                                              source_content_digest="a" * 64)
        self.assertEqual(errors, [])          # a COMPLETE forgery passes the structural layer
        with self.assertRaises(TypeError):
            build_receipt(candidate_sha="x", suite_command="c", passed=99,
                          verifier_report=report)

if __name__ == "__main__":
    unittest.main()
```
- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'gate3.receipt'`

- [ ] **Step 3: Write minimal implementation**

```python
# src/gate3/receipt.py
"""Implementation receipt. Maturity is NOT advanced by this run.

OWNER VERIFIER-AUTHORITY MODEL. Shape/provenance validation and authoritative RUN LINKAGE are
SEPARATE concepts. `is_verifier_produced` alone is NOT proof of historical authorship, and a raw
caller-supplied attestation dict is NOT sufficient for a real technical PASS or
`m3_would_be_claimable`.

The authoritative chain consumed here is:

    actual source bytes -> deterministic refinement -> run_verification
    -> PERSISTED verifier report -> content/digest + subject + source identity checks
    -> QC / receipt consumption

`build_receipt` therefore takes PATHS to persisted evidence and OPENS them. A truthy path string
is not evidence: a path to a nonexistent, unparseable, mismatched or wrong-subject file can never
make M3 claimable.

B2: the discriminating-VFR gate obeys the SAME rule. It consumes a PERSISTED report produced by real
deterministic measurement of a CFR control against the non-uniform fixture, and the receipt OPENS and
validates it. A caller-supplied boolean is not a parameter any more, so it cannot satisfy the gate.

HONEST SCOPE: this is structural, content-addressed provenance -- NOT cryptographic
non-forgeability. A party able to write arbitrary bytes into the evidence directory could forge a
report. That limitation is recorded rather than papered over.

`verify_verifier_report` stays a low-level STRUCTURAL validator so unit tests can exercise the
shape rules in isolation; it is deliberately NOT sufficient on its own, and a literal-only
positive fixture must never demonstrate claimability through it.
"""
from __future__ import annotations
import hashlib
import json
import pathlib

from gate3.discriminating import load_discriminating_report, verify_discriminating_report
from gate3.evidence import is_verifier_produced
from gate3.schema_subset import validate as validate_schema

NON_CLAIMS = ["no real-media execution", "no editorial PASS", "no production renderer selection",
              "no AI/model QC claim", "no archive-scale readiness"]
NOT_OBSERVED = ["protected-media processing", "provider/cloud inference", "model download/change",
                "real human editorial decisions", "real-media frame accuracy",
                "OTIO/Premiere round-trip precision"]

#: The persisted evidence the receipt must actually OPEN. None of these is satisfied by a
#: truthy string.
EVIDENCE_KINDS = ("VERIFIER_REPORT", "CONTAINER_MEASUREMENT", "RESOURCE_EVIDENCE",
                  "DISCRIMINATING_REPORT")


def _schema(name: str) -> dict:
    return json.loads((pathlib.Path("schemas/gate3") / f"{name}.json").read_text())


def load_persisted_json(path, *, kind: str):
    """Open and parse a persisted evidence file. Returns (data, errors)."""
    if not path:
        return None, [f"{kind}_PATH_MISSING"]
    p = pathlib.Path(path)
    if not p.is_file():
        return None, [f"{kind}_FILE_ABSENT"]
    try:
        return json.loads(p.read_text()), []
    except Exception as exc:                       # unparseable / corrupt
        return None, [f"{kind}_UNPARSEABLE: {type(exc).__name__}"]


def measurement_record(measurement: dict) -> dict:
    """Project a `parse_iso_bmff_timing` result into a JSON-serialisable digest-bearing record.

    Shared by the production script and the tests so the persisted measurement cannot drift
    between them.
    """
    return {
        "source_bytes_sha256": measurement["source_bytes_sha256"],
        "media_timescale": measurement["media_timescale"],
        "nb_frames": measurement["nb_frames"],
        "duration_ts": measurement["duration_ts"],
        "duration_consistency": measurement["duration_consistency"],
        "pts_ticks": list(measurement["pts_ticks"]),
        # M-6: stream identity travels with the persisted measurement, so a measurement that never
        # bound a stream cannot be consumed as evidence for a stream-level claim.
        "stream_index": measurement["stream_index"],
        "stream_count": measurement["stream_count"],
        "derivation": measurement["derivation"],
    }


def verify_verifier_report(report, *, subject_ref: str, source_content_digest: str | None):
    """STRUCTURAL validator for a parsed verifier report. Returns (attestation, errors).

    Validates the report's identity, its attestation against A.10, the verifier entry point,
    attempt id, named-input digest, SUBJECT refs, observed result, agreement, independence and
    NOT_OBSERVED coverage. This is necessary but NOT sufficient for claimability: the caller must
    also have OPENED the persisted report from disk.
    """
    if not isinstance(report, dict):
        return None, ["REPORT_NOT_A_DICT"]
    attestation = report.get("attestation")
    if not isinstance(attestation, dict):
        return None, ["REPORT_HAS_NO_ATTESTATION"]
    errors: list[str] = []
    if report.get("verifier_entry_point_id") != attestation.get("verifier_entry_point_id"):
        errors.append("REPORT_AND_ATTESTATION_ENTRY_POINT_DISAGREE")
    # B2: a report carrying a FAILED mandatory self-check is NOT acceptable evidence. A
    # substring-based ownership check used to fail on the verifier's own source, and no consumer
    # ever inspected `report["checks"]`, so the failure was invisible end to end.
    from gate3.verify import mandatory_checks_passed
    checks_ok, check_failures = mandatory_checks_passed(report)
    if not checks_ok:
        errors.extend(check_failures)
    for message in validate_schema(attestation, _schema("verifier_attestation")):
        errors.append(f"A10_VIOLATION: {message}")
    if not is_verifier_produced(attestation):
        errors.append("NOT_VERIFIER_PRODUCED")
    if not attestation.get("verifier_attempt_id"):
        errors.append("NO_VERIFIER_ATTEMPT_ID")
    if attestation.get("agreement") != "AGREE":
        errors.append("VERIFIER_DISAGREEMENT")
    if attestation.get("independent_of_producer") is not True:
        errors.append("VERIFIER_NOT_INDEPENDENT")
    if not attestation.get("observed_result"):
        errors.append("NO_OBSERVED_RESULT")
    if not attestation.get("NOT_OBSERVED"):
        errors.append("NO_NOT_OBSERVED_COVERAGE")
    if subject_ref not in (attestation.get("subject_assertion_refs") or []):
        errors.append("SUBJECT_NOT_COVERED")
    if not source_content_digest or attestation.get("named_input_digest") != source_content_digest:
        errors.append("NAMED_INPUT_DIGEST_MISMATCH")
    return attestation, errors


def build_receipt(*, candidate_sha: str, suite_command: str, passed: int,
                  verifier_report_path: str | None = None,
                  container_measurement_path: str | None = None,
                  resource_evidence_path: str | None = None,
                  subject_ref: str | None = None,
                  discriminating_report_path: str | None = None,
                  expected_verifier_attempt_id: str | None = None,
                  control_container_path: str | None = None,
                  fixture_container_path: str | None = None,
                  out_dir: str | None = None,
                  gate0_suite_executed: bool = False) -> dict:
    """Build the receipt from PERSISTED evidence files that are actually opened and checked."""
    report, report_errors = load_persisted_json(verifier_report_path, kind="VERIFIER_REPORT")
    measurement, measurement_errors = load_persisted_json(container_measurement_path,
                                                          kind="CONTAINER_MEASUREMENT")
    resources, resource_errors = load_persisted_json(resource_evidence_path,
                                                     kind="RESOURCE_EVIDENCE")
    measurement_errors = list(measurement_errors)
    measured_sha = measurement.get("source_bytes_sha256") if isinstance(measurement, dict) else None
    if isinstance(measurement, dict) and not measured_sha:
        measurement_errors.append("CONTAINER_MEASUREMENT_WITHOUT_SOURCE_DIGEST")
    if isinstance(measurement, dict) and measurement.get("duration_consistency") == "MISMATCH":
        measurement_errors.append("CONTAINER_MEASUREMENT_DURATION_INCONSISTENT")
    # M-6: a measurement that never bound a stream cannot support a stream-level claim.
    if isinstance(measurement, dict) and measurement.get("stream_index") is None:
        measurement_errors.append("CONTAINER_MEASUREMENT_WITHOUT_STREAM_IDENTITY")

    # The attestation is bound to the SOURCE DIGEST DERIVED FROM THE PERSISTED MEASUREMENT,
    # never to a caller-supplied scalar.
    attestation, attestation_errors = verify_verifier_report(
        report, subject_ref=subject_ref or "", source_content_digest=measured_sha)

    # B2: the discriminating-VFR gate consumes PERSISTED, MEASURED evidence. There is no longer
    # any parameter through which a caller-supplied boolean could satisfy it.
    disc_report, disc_errors = load_discriminating_report(discriminating_report_path)
    if not disc_errors:
        _disc_ok, disc_errors = verify_discriminating_report(
            disc_report, expected_run_attempt=expected_verifier_attempt_id,
            control_path=control_container_path, fixture_path=fixture_container_path)
    disc_verified = bool(disc_report) and not disc_errors

    resource_failure = resources.get("resource_failure") if isinstance(resources, dict) else None

    gates = [
        ("NO_VERIFIER_REPORT", isinstance(report, dict) and not report_errors),
        ("NO_CONTAINER_MEASUREMENT", isinstance(measurement, dict) and not measurement_errors),
        ("NO_RESOURCE_EVIDENCE", isinstance(resources, dict) and not resource_errors),
        ("RESOURCE_FAILURE", resource_failure is None),
        ("NO_TESTS_PASSED", passed > 0),
        ("VERIFIER_REPORT_INVALID", not attestation_errors),
        ("NO_DISCRIMINATING_VFR", disc_verified),
    ]
    blocked_by = next((name for name, ok in gates if not ok), None)
    m3_ok = blocked_by is None
    att = attestation if isinstance(attestation, dict) else None

    def _digest_of(path):
        if not path:
            return None
        p = pathlib.Path(path)
        return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None

    receipt = {
        "candidate_sha": candidate_sha,
        "suite_command": suite_command,
        "tests_passed": passed,
        "verifier_report_ref": verifier_report_path,
        "verifier_report_digest": _digest_of(verifier_report_path),
        "container_measurement_ref": container_measurement_path,
        "container_measurement_digest": _digest_of(container_measurement_path),
        "container_source_sha256": measured_sha,
        "resource_evidence_ref": resource_evidence_path,
        "resource_evidence_digest": _digest_of(resource_evidence_path),
        # DERIVED from the verified persisted report -- never caller-asserted.
        "verifier_attestation_id": att.get("attestation_id") if att else None,
        "verifier_entry_point_id": att.get("verifier_entry_point_id") if att else None,
        "named_input_digest": att.get("named_input_digest") if att else None,
        "verifier_agreement": att.get("agreement") if att else None,
        "verifier_independent": att.get("independent_of_producer") if att else None,
        "verifier_subject_refs": list(att.get("subject_assertion_refs") or []) if att else [],
        "claimed_subject_ref": subject_ref,
        "discriminating_report_ref": discriminating_report_path,
        "discriminating_report_digest": _digest_of(discriminating_report_path),
        "discriminating_vfr_verified": disc_verified,
        "gate0_suite_executed": gate0_suite_executed,
        "gate0_non_regression_basis": "structural: no Gate-0 path created/modified/deleted",
        "maturity_claimed": "M1_CONTRACTED",
        "m3_would_be_claimable": m3_ok,
        "m3_blocked_by": blocked_by,
        "evidence_errors": (report_errors + measurement_errors + resource_errors
                            + attestation_errors + disc_errors),
        "provenance_scope": "structural-content-addressed (NOT cryptographic non-forgeability)",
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
- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt -v`
Expected: PASS — `OK` (12 tests)

- [ ] **Step 5: Wire the REAL verifier run into the receipt (F16 residual)**

Until this step existed, **nothing** connected `run_verification`'s report to `build_receipt`, so
`m3_would_be_claimable` was only ever exercised with hand-written literals. Create
`scripts/make-gate3-receipt.py`, which generates the bytes, MEASURES the timing, refines
deterministically, asks the independent verifier to re-derive, and only then builds the receipt:

```python
# scripts/make-gate3-receipt.py
#!/usr/bin/env python3
"""Produce the Gate-3 implementation receipt from a REAL verifier run and PERSISTED evidence.

BLK-6 / owner verifier-authority model: the receipt consumes PATHS to persisted evidence and
OPENS them. It no longer passes a caller-supplied attestation object, and it no longer
hard-codes `{"resource_failure": None}`: the resource verdict is read from the lease evidence
the authoritative suite actually wrote.

Chain: generated bytes -> measurement -> deterministic refinement -> run_verification
       -> persisted report + persisted measurement + persisted resource evidence -> receipt.

Does NOT modify scripts/verify-gate0.py or any Gate-0/1/2 path.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.temporal import classify_vfr
from gate3.verify import run_verification

TOOL = {"name": "gate3-deterministic", "version": "0.1.0"}
DEFAULT_SUITE = "bash scripts/run-gate3-suite.sh"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate-sha", default="UNBOUND")
    ap.add_argument("--passed", type=int, default=0)
    ap.add_argument("--evidence-dir", default="docs/gate3/evidence")
    ap.add_argument("--suite-command", default=DEFAULT_SUITE)
    args = ap.parse_args()

    evidence = pathlib.Path(args.evidence_dir)
    evidence.mkdir(parents=True, exist_ok=True)
    report_path = evidence / "verification-report.json"
    measurement_path = evidence / "container-measurement.json"
    resource_path = evidence / "lease-evidence.json"

    with scratch_dir("receipt-media") as media:
        out = generate_fixture("cfr_4s_shape", media, out_name="receipt.mp4")
        measured = parse_iso_bmff_timing(out["path"])
        # PERSIST the measurement durably, next to the report it belongs to.
        measurement_path.write_text(
            json.dumps(measurement_record(measured), indent=2, sort_keys=True))
        table = PtsTable(TimeBase(measured["media_timescale"], 1), measured["pts_ticks"])
        refinement = refine(table, (0, 50), attempt_id="receipt-attempt", tool_identity=TOOL,
                            time_domain="source_pts", precision="source-pts",
                            source_revision_id="receipt-revision",
                            source_content_digest=out["sha256"], stream_index=0)
        run_verification(evidence_dir=str(evidence), subjects=[refinement],
                         container_path=out["path"])
        # M6: a DISCRIMINATING VFR gate must compare a genuinely non-uniform fixture against a
        # CFR control. `basis == "measured_span"` is true for essentially every measured sequence
        # with >=2 ticks, so it cannot discriminate anything. The property below is computed from
        # MEASURED PTS of two different fixtures and persisted.
        # B2: persist a MEASURED discriminating-VFR report and hand the receipt its PATH. No
        # caller boolean is passed, because the receipt no longer has a parameter for one.
        from gate3.discriminating import build_discriminating_report, REPORT_NAME
        vfr_out = generate_fixture("vfr_nonuniform", media, out_name="vfr.mp4")
        disc_report = build_discriminating_report(
            control_path=out["path"], fixture_path=vfr_out["path"],
            verifier_attempt_id="receipt-attempt", out_dir=str(evidence))
        disc_report_path = evidence / REPORT_NAME
        receipt = build_receipt(
            candidate_sha=args.candidate_sha, suite_command=args.suite_command,
            passed=args.passed,
            verifier_report_path=str(report_path),
            container_measurement_path=str(measurement_path),
            resource_evidence_path=str(resource_path),
            subject_ref=refinement["refinement_id"],
            discriminating_report_path=str(disc_report_path),
            expected_verifier_attempt_id="receipt-attempt",
            out_dir=str(evidence),
        )
        # M-2: the plan DECLARES and `git add`s docs/gate3/implementation-receipt.md, so a
        # producing operation must exist. It is rendered from the OBSERVED receipt, never authored
        # by hand, and mirrors the Gate-0 receipt's shape.
        def render_receipt_markdown(rc: dict) -> str:
            rows = "\n".join(
                f"| {k} | {rc.get(k)} |" for k in
                ("verifier_agreement", "verifier_independent",
                 "discriminating_vfr_verified", "container_source_sha256", "tests_passed",
                 "m3_would_be_claimable", "m3_blocked_by"))
            not_observed = "\n".join(f"- `{x}`" for x in rc["NOT_OBSERVED"])
            return (
                "# Gate-3 implementation receipt\n\n"
                "## Scope and boundary\n\n"
                "Gate 3 -- EDITING / QC, synthetic substrate only. No protected or archive media\n"
                "was read, edited, rendered or exported. No provider, cloud or model inference ran.\n\n"
                f"Maturity: **{rc['maturity_claimed']}**. Promotion was **not** performed:\n"
                f"{rc['promotion_requires']}.\n\n"
                "## Observed checks\n\n"
                "| check | observed |\n| --- | --- |\n" + rows + "\n\n"
                "## Reproducibility\n\n"
                f"Suite command: `{rc['suite_command']}`\n\n"
                f"Candidate SHA: `{rc['candidate_sha']}`\n\n"
                f"Verifier report: `{rc['verifier_report_ref']}` "
                f"(digest `{rc['verifier_report_digest']}`)\n\n"
                f"Container measurement: `{rc['container_measurement_ref']}` "
                f"(digest `{rc['container_measurement_digest']}`)\n\n"
                f"Discriminating report: `{rc['discriminating_report_ref']}` "
                f"(digest `{rc['discriminating_report_digest']}`)\n\n"
                f"Provenance scope: {rc['provenance_scope']}\n\n"
                "## NOT_OBSERVED\n\n" + not_observed + "\n")
        receipt_md = pathlib.Path("docs/gate3/implementation-receipt.md")
        receipt_md.parent.mkdir(parents=True, exist_ok=True)
        receipt_md.write_text(render_receipt_markdown(receipt), encoding="utf-8")
    print(json.dumps({"m3_would_be_claimable": receipt["m3_would_be_claimable"],
                      "m3_blocked_by": receipt["m3_blocked_by"],
                      "evidence_errors": receipt["evidence_errors"],
                      "verifier_entry_point_id": receipt["verifier_entry_point_id"],
                      "agreement": receipt["verifier_agreement"],
                      "independent_of_producer": receipt["verifier_independent"],
                      "claimed_subject_ref": receipt["claimed_subject_ref"],
                      "discriminating_vfr_verified": receipt["discriminating_vfr_verified"],
                      "control_vfr": disc_report["control_measurement"]["vfr"],
                      "discriminating_fixture_vfr": disc_report["fixture_measurement"]["vfr"],
                      "discriminating_report": str(disc_report_path),
                      "container_sha256": out["sha256"],
                      "verifier_report": str(report_path),
                      "container_measurement": str(measurement_path),
                      "resource_evidence": str(resource_path),
                      "implementation_receipt_md": str(receipt_md)}, indent=2))
    return 0 if receipt["m3_would_be_claimable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
```

Run it (exit code 0 and `"agreement": "AGREE"` are the acceptance evidence):

```bash
PYTHONPATH=src python3 scripts/make-gate3-receipt.py --candidate-sha UNBOUND --passed 41
```

Task 38 **regenerates this receipt with the real suite command** once the serial suite is green — the M3
receipt must record the command that actually ran, not a placeholder.

Create `scripts/run-gate3-suite.sh` here? **No** — it is created by Task 38

Then write `docs/gate3/implementation-receipt.md` from that observed output. The markdown must mirror the
Gate-0 receipt's shape: a **Scope and boundary** section, an **Observed checks** table, a
**Reproducibility** section with the exact commands, and an explicit **`NOT_OBSERVED`** list. It must
state maturity `M1_CONTRACTED` and record that promotion was **not** performed.

- [ ] **Step 6: Commit**

```bash
git add src/gate3/receipt.py scripts/make-gate3-receipt.py tests/gate3/test_receipt.py docs/gate3/implementation-receipt.md
git commit -m "feat(gate3): implementation receipt wired to a real verifier run"
```

---

### Task 38: Full-suite run under the single lease

**Files:** Create `src/gate3/runmanifest.py`, `tests/gate3/test_suite_budget.py`,
`scripts/run-gate3-suite.sh`; write `docs/gate3/run-manifest.json` and `docs/gate3/evidence/`

- [ ] **Step 1: Write the failing test**

```python
# tests/gate3/test_suite_budget.py
"""Budget CONTRACT over the evidence the authoritative runner persisted.

The RUNNER owns the lease, the cumulative deadline and the measurements. This module does NOT
acquire a lease and does NOT re-run the suite: doing so would be a nested-lease collision, and it
is why the earlier design could never observe its own ceilings. Here we assert the runner's
contract and, when the persisted evidence exists, that the OBSERVED numbers actually satisfy the
owner ceilings.
"""
import json
import pathlib
import unittest

from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.schema_subset import validate as validate_schema

EVIDENCE = pathlib.Path("docs/gate3/evidence")
DURABLE_MANIFEST = pathlib.Path("docs/gate3/run-manifest.json")
PHASE_A_MODULE = "test_lease"
PHASE_C_MODULE = "test_suite_budget"


class TestSuiteBudget(unittest.TestCase):
    def test_the_runner_owns_the_lease_deadline_and_root(self):
        # Section 14: the budget path must actually RUN -- it is not enough for a module name to
        # appear in an exclusion expression.
        script = pathlib.Path("scripts/run-gate3-suite.sh").read_text()
        for required in ("phase A", "phase B", "phase C", "Lease(", "GATE3_ARTIFACT_ROOT",
                         "WALL_CLOCK_CEILING_SECONDS", "DISK_CEILING_MIB", "MAX_CONCURRENCY",
                         "complete_wall", "heavy_child_enter", "sample_disk"):
            self.assertIn(required, script, required)
        # The prohibition itself is mentioned in a comment, so assert on the INVOCATION, not the
        # bare phrase -- a substring check here would false-positive on the runner's own docs.
        self.assertNotIn("-m unittest discover", script)
        self.assertNotIn("discover -s", script)

    def test_every_declared_module_is_executed_exactly_once_by_the_runner(self):
        script = pathlib.Path("scripts/run-gate3-suite.sh").read_text()
        discovered = {p.stem for p in pathlib.Path("tests/gate3").glob("test_*.py")}
        not_in_b = {PHASE_A_MODULE, PHASE_C_MODULE}
        self.assertTrue(not_in_b <= discovered, (not_in_b, len(discovered)))
        self.assertIn("NOT_IN_PHASE_B", script)
        # phase A + phase B + phase C must cover every discovered module exactly once
        self.assertTrue(discovered - not_in_b, "phase B must not be empty")
        self.assertGreaterEqual(len(discovered), 38)

    def test_persisted_lease_evidence_satisfies_the_owner_ceilings(self):
        path = EVIDENCE / "lease-evidence.json"
        if not path.is_file():
            self.skipTest("no persisted lease evidence yet; run scripts/run-gate3-suite.sh")
        ev = json.loads(path.read_text())
        self.assertIsNone(ev["resource_failure"])
        self.assertLess(ev["observed_wall_clock_seconds"], WALL_CLOCK_CEILING_SECONDS)
        self.assertLessEqual(ev["observed_peak_disk_mib"], DISK_CEILING_MIB)
        self.assertEqual(ev["configured_concurrency"], MAX_CONCURRENCY)
        self.assertIsNotNone(ev["observed_max_heavy_children"])
        self.assertLessEqual(ev["observed_max_heavy_children"], MAX_CONCURRENCY)
        self.assertGreater(ev["observed_max_heavy_children"], 0)

    def test_persisted_run_manifest_conforms_to_A12_and_names_real_material(self):
        if not DURABLE_MANIFEST.is_file():
            self.skipTest("no persisted run manifest yet; run scripts/run-gate3-suite.sh")
        manifest = json.loads(DURABLE_MANIFEST.read_text())
        a12 = json.loads((pathlib.Path("schemas/gate3") / "run_manifest.json").read_text())
        self.assertEqual(validate_schema(manifest, a12), [])
        self.assertTrue(manifest["output_artifact_digests"])
        self.assertTrue(pathlib.Path(manifest["resource_evidence_ref"]).is_file())


if __name__ == "__main__":
    unittest.main()
```
- [ ] **Step 2: Run test to verify it fails**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_suite_budget -v`
Expected: **FAIL is the honest expectation here**, and it is a real failure, not a manufactured
one. Step 1 already writes the module, but the module reads `scripts/run-gate3-suite.sh`, which is
created by **Step 3** — so at Step 2 the contract tests raise
`FileNotFoundError: 'scripts/run-gate3-suite.sh'`. Record that observed failure, then apply Step 3
and re-run. The two evidence assertions inside the module additionally SKIP until the authoritative
runner has persisted evidence, so a fully green run of this module is only expected in phase C of
the runner itself.

- [ ] **Step 3: Write the A.12 run-manifest producer and the explicit serial suite runner**

`scripts/run-gate3-suite.sh` is the **authoritative** Gate-3 suite command (ruling R-3). It never uses
`unittest discover` (which would discover `test_suite_budget` while it holds its own lease). It runs the
lease self-tests **once, in phase A, outside any lease**, then every other mandatory module **once,
serially, in phase B**, and it reports the **COMPLETE** wall clock across both phases:

```bash
#!/usr/bin/env bash
# scripts/run-gate3-suite.sh -- AUTHORITATIVE Gate-3 suite runner (R-3, F17, section 11).
#
# The runner OWNS the resource budget. It does not merely print a wall clock: it holds the one
# heavy-execution lease, exports the single watched artifact root, enforces ONE cumulative
# deadline across ALL phases, OBSERVES peak disk and peak heavy-child concurrency, PERSISTS the
# observations durably for the receipt to consume, and fails on any breach.
#
# PHASE A  lease self-tests, with NO lease held (they test the Lease itself).
# PHASE B  every other mandatory module, once, serially, under ONE lease.
# PHASE C  the budget-contract module, asserting the evidence phase B just persisted.
#
# It never self-discovers via `unittest discover`.
set -uo pipefail
cd "$(dirname "$0")/.."
exec python3 - <<'PYEOF'
import hashlib
import json
import os
import tempfile
import pathlib
import subprocess
import sys
import time

sys.path.insert(0, "src")
from gate3.lease import (DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS, Lease)
from gate3.runmanifest import build_run_manifest

EVIDENCE = pathlib.Path(os.environ.get("GATE3_EVIDENCE_DIR", "docs/gate3/evidence"))
# M11: ephemeral synthetic bytes must NOT create a directory in the repository root. The default
# watched root lives in the system temp directory; a caller may still override it explicitly.
ARTIFACT_ROOT = pathlib.Path(
    os.environ.get("GATE3_ARTIFACT_ROOT",
                   str(pathlib.Path(tempfile.gettempdir()) / "gate3-synthetic-artifacts"))
).resolve()
DURABLE_MANIFEST = pathlib.Path("docs/gate3/run-manifest.json")
CHILD_ENV_FLAG = "GATE3_SUITE_CHILD"
#: Runs in phase A; excluded from phase B.
PHASE_A_MODULE = "test_lease"
#: Runs in phase C; excluded from phase B.
PHASE_C_MODULE = "test_suite_budget"
NOT_IN_PHASE_B = {PHASE_A_MODULE, PHASE_C_MODULE}


def all_modules():
    return sorted(p.stem for p in pathlib.Path("tests/gate3").glob("test_*.py"))


def run_module(name, env, timeout):
    return subprocess.run(["python3", "-m", "unittest", f"tests.gate3.{name}", "-q"],
                          capture_output=True, text=True, env=env, timeout=timeout)


def main():
    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    child_env = {**os.environ, "PYTHONPATH": "src", CHILD_ENV_FLAG: "1",
                 "GATE3_ARTIFACT_ROOT": str(ARTIFACT_ROOT)}
    complete_start = time.monotonic()
    failures = []
    executed = []

    # ---------------- PHASE A: lease self-tests, NO lease held ----------------
    print("=== phase A: lease self-tests (no lease held)", flush=True)
    a = run_module(PHASE_A_MODULE, {**os.environ, "PYTHONPATH": "src"}, 120)
    executed.append(PHASE_A_MODULE)
    if a.returncode != 0:
        failures.append({"module": PHASE_A_MODULE, "phase": "A", "kind": "FAILED"})
        print(a.stderr[-2000:], file=sys.stderr)

    # ---------------- PHASE B: every other module, serially, ONE lease ----------------
    # `evidence()` is called AFTER the lease is released: `observed_wall_clock_seconds` is None
    # until release by design, so capturing it inside the block would persist a null ceiling.
    lease = Lease(evidence_dir=str(EVIDENCE), watched_dir=str(ARTIFACT_ROOT))
    with lease:
        for name in all_modules():
            if name in NOT_IN_PHASE_B:
                continue
            remaining = WALL_CLOCK_CEILING_SECONDS - (time.monotonic() - complete_start)
            if remaining <= 0:
                lease.mark_resource_failure("WALL_CLOCK_EXCEEDED")
                failures.append({"module": name, "phase": "B", "kind": "WALL_CLOCK_EXCEEDED"})
                break
            print(f"--- phase B: tests.gate3.{name}", flush=True)
            lease.heavy_child_enter()
            try:
                r = run_module(name, child_env, remaining)
            except subprocess.TimeoutExpired:
                lease.mark_resource_failure("WALL_CLOCK_EXCEEDED")
                failures.append({"module": name, "phase": "B", "kind": "WALL_CLOCK_EXCEEDED"})
                break
            finally:
                lease.heavy_child_exit()
            executed.append(name)
            if r.returncode != 0:
                failures.append({"module": name, "phase": "B", "kind": "FAILED"})
                print("FAIL tests.gate3.%s\n%s" % (name, r.stderr[-2000:]), file=sys.stderr)
            lease.sample_disk()
    # released here -> the observed wall clock is now available
    evidence = lease.evidence()          # persists lease-evidence.json into EVIDENCE

    complete_wall = time.monotonic() - complete_start

    # ---------------- ceiling enforcement against the OBSERVED evidence ----------------
    if complete_wall >= WALL_CLOCK_CEILING_SECONDS:
        failures.append({"module": None, "phase": "all", "kind": "WALL_CLOCK_EXCEEDED"})
    if (evidence.get("observed_peak_disk_mib") or 0.0) > DISK_CEILING_MIB:
        failures.append({"module": None, "phase": "all", "kind": "DISK_EXCEEDED"})
    observed_children = evidence.get("observed_max_heavy_children")
    if observed_children is None or observed_children > MAX_CONCURRENCY:
        failures.append({"module": None, "phase": "all", "kind": "CONCURRENCY_EXCEEDED"})

    # ---------------- PHASE C: budget contract over the persisted evidence ----------------
    print("=== phase C: tests.gate3.%s (contract over persisted evidence)" % PHASE_C_MODULE,
          flush=True)
    c = run_module(PHASE_C_MODULE,
                   {**os.environ, "PYTHONPATH": "src",
                    "GATE3_ARTIFACT_ROOT": str(ARTIFACT_ROOT)}, 120)
    executed.append(PHASE_C_MODULE)
    if c.returncode != 0:
        failures.append({"module": PHASE_C_MODULE, "phase": "C", "kind": "FAILED"})
        print(c.stderr[-2000:], file=sys.stderr)

    # ---------------- durable A.12 run manifest: written ONCE, with the FINAL outcome -------
    # B3: it must not be persisted before the ceiling checks and phase C have run, or a run that
    # exits non-zero would leave durable evidence claiming `failures: []`.
    # M7: digest fields carry ACTUAL content digests, not module labels or literals.
    def _sha(p):
        return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

    plan_path = pathlib.Path("docs/superpowers/plans/2026-09-13-gate3-editing-qc-implementation.md")
    source_files = sorted(list(pathlib.Path("src/gate3").glob("*.py"))
                          + list(pathlib.Path("tests/gate3").glob("test_*.py"))
                          + list(pathlib.Path("schemas/gate3").glob("*.json")))
    manifest = build_run_manifest(
        run_id="gate3-synthetic-implementation",
        attempt_id="attempt-" + _sha(plan_path)[:12] if plan_path.is_file() else "attempt-1",
        idempotency_key=_sha(plan_path) if plan_path.is_file() else "no-plan-digest",
        input_revision_refs=[f"plan:{_sha(plan_path)}"] if plan_path.is_file() else [],
        policy_decision_refs=[],
        profile_config_digests=sorted(_sha(p) for p in pathlib.Path("schemas/gate3").glob("*.json")),
        tool_runtime_observations={"python": sys.version.split()[0],
                                   "platform": sys.platform,
                                   "modules_executed": len(set(executed))},
        output_artifact_digests=sorted(f"{p.as_posix()}:{_sha(p)}" for p in source_files),
        failures=failures,
        resource_evidence_ref=str(EVIDENCE / "lease-evidence.json"),
        out_dir=str(EVIDENCE))
    DURABLE_MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    DURABLE_MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True))

    print(json.dumps({
        "complete_suite_wall_clock_seconds": round(complete_wall, 3),
        "observed_wall_clock_seconds": evidence.get("observed_wall_clock_seconds"),
        "observed_peak_disk_mib": evidence.get("observed_peak_disk_mib"),
        "observed_max_heavy_children": observed_children,
        "configured_concurrency": evidence.get("configured_concurrency"),
        "resource_failure": evidence.get("resource_failure"),
        "modules_executed": len(executed),
        "modules_expected": len(all_modules()),
        "lease_evidence": str(EVIDENCE / "lease-evidence.json"),
        "run_manifest": str(DURABLE_MANIFEST),
        "failures": failures,
    }, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
PYEOF
```

```python
# src/gate3/runmanifest.py
"""Gate-3 run manifest (Appendix A.12) producer.

O-10: A.12 is NOT schema-only dead documentation. The final execution/certification path
produces a real manifest naming the actual run/attempt identity, input revision refs, policy
refs, profile/config digests, tool/runtime observations, output artifact digests, failures and
resource evidence.
"""
from __future__ import annotations
import json
import pathlib


def build_run_manifest(*, run_id: str, attempt_id: str, idempotency_key: str,
                       input_revision_refs, policy_decision_refs, profile_config_digests,
                       tool_runtime_observations, output_artifact_digests, failures,
                       resource_evidence_ref: str, out_dir: str | None = None,
                       declared_determinism_scope: str = "deterministic-source-native",
                       not_observed=("real-media execution", "provider inference",
                                     "model execution", "protected-media processing",
                                     "real editorial decisions")) -> dict:
    manifest = {
        "run_id": run_id,
        "attempt_id": attempt_id,
        "idempotency_key": idempotency_key,
        "input_revision_refs": list(input_revision_refs),
        "policy_decision_refs": list(policy_decision_refs),
        "profile_config_digests": list(profile_config_digests),
        "tool_runtime_observations": dict(tool_runtime_observations),
        "output_artifact_digests": list(output_artifact_digests),
        "failures": list(failures),
        "resource_evidence_ref": resource_evidence_ref,
        "declared_determinism_scope": declared_determinism_scope,
        "NOT_OBSERVED": list(not_observed),
    }
    if out_dir:
        d = pathlib.Path(out_dir)
        d.mkdir(parents=True, exist_ok=True)
        (d / "run-manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True))
    return manifest
```

- [ ] **Step 4: Run test to verify it passes**

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_suite_budget -v`
Expected: PASS — `OK` (4 tests: the runner-owns-the-budget contract, the exactly-once module
coverage, the persisted lease evidence against the owner ceilings, and the persisted A.12 run
manifest). The two evidence assertions SKIP when the authoritative runner has not been run yet,
and run for real inside phase C.

- [ ] **Step 5: Regenerate the M3 receipt with the real suite command, then commit**

```bash
bash scripts/run-gate3-suite.sh          # authoritative M2/M3 suite (excludes the two modules)
PYTHONPATH=src python3 scripts/make-gate3-receipt.py \
    --candidate-sha "$(git rev-parse HEAD)" --passed <observed> \
    --suite-command 'bash scripts/run-gate3-suite.sh'
git add tests/gate3/test_suite_budget.py scripts/run-gate3-suite.sh docs/gate3/implementation-receipt.md docs/gate3/evidence
git commit -m "test(gate3): serial suite under the single lease, runner and M3 receipt"
```

**Working-directory precondition (N8).** Every command in this plan is run **from the repository root**.
Add that sentence to §0.1; all paths are repo-root-relative and Task 38's child subprocess inherits the CWD.

**Task 37 receipt command** must therefore also exclude the budget module:

```
PYTHONPATH=src python3 -m unittest tests.gate3.test_receipt -q   # receipt is written separately from the budget run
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

**3. Type consistency.** Verified across tasks: `Rational`/`TimeBase` (Task 2) used unchanged in
Tasks 3–12; `PtsTable` (Task 3) used in Tasks 4, 6–10, 17, 30, 31, 32, 36, 37 (Task 8 consumes
`Interval` and does NOT use `PtsTable`); `Interval` (Task 8) used in
Tasks 8–9; `MappingArtifact` (Task 12) used in Tasks 35–36; `refine` returns `refinement_id` used by
Tasks 22, 23, 30, 36, 37; `EditPlanRevision.digest` used by
`new_revision`; `QCReport.qc_scope` matches `schemas/gate3/qc_report.json`. **Correction applied during
self-review:** an early draft of Task 9 contained a self-contradictory expected value for `parts`
(`((0, 620), (620, 700)) if False else ((0, 620),)`). The `if False` artifact is deleted and the expectation
is the explicit, T9-faithful `((0, 120), (620, 700))` — i.e. the interval is SPLIT at the discontinuity and
no part spans the gap (see Appendix C ruling R-4 and §6.1 finding B1, which supersedes an earlier
self-review note that wrongly recorded `((0, 620),)`). Also corrected: Task 18's `may_consume_for_binding` originally accepted any `MEASURED`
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

## 6. Independent plan-review record and controller adjudication

A fresh separate-context read-only review was performed against this plan (blob
`daf091a44664e896281a9c8bfc35f5befc0971b3`) with a 12-question mandate. Verdict:
**`NOT executable as written and not yet spec-faithful — needs correction first.`** It returned
**6 blocking, 11 material and 10 non-blocking** findings. **Every finding was independently re-verified by
the controller; all were accepted; none was rejected.** Corrections are applied inline and disclosed.

### 6.1 Blocking — all corrected

| # | Finding | Correction applied |
| --- | --- | --- |
| **B1** | Task 9's assertion `((0, 620),) if False else …` could not pass, and its expectation would itself **span the gap** — a T9 violation. The self-review's claim to have "corrected" it was false | Assertion is `((0, 120), (620, 700))`; the `if False` artifact deleted; a follow-up asserts no part spans a gap; §5 item 3 corrected |
| **B2** | Task 38 discovered the suite **containing itself** while holding its own lease, so Step 4 could never pass; the M2/M3 exit commands were unrunnable | Task 38 runs each *other* module in a child process with a `GATE3_SUITE_CHILD` sentinel so the budget module skips itself, adds `timeout=WALL_CLOCK_CEILING_SECONDS`; the M2 exit criterion is an explicit per-module command excluding it |
| **B3** | The M3 "real synthetic media bytes" were the **recipe re-serialized** (`struct.pack` written then read back): no container, no `stts`, no `start_time`. §20 was asserted, not demonstrated | Task 27 writes a **real ISO-BMFF/MP4 container** (`ftyp`/`moov`/`mvhd`/`trak`/`mdhd`/`stts`/`elst`/`mdat`) with timing carried by `mdhd.timescale` + `stts` (+ `elst`); Task 31 is a new **container-timing measurement** module that parses those boxes, records its derivation, and proves measurement follows the *bytes* (different `stts` ⇒ different measurement) |
| **B4** | The verifier re-derived nothing and hard-coded `independent_of_producer: True`, so Task 36 hand-fabricated the independence the gate exists to prove | The verifier takes subject refinements + a named container, performs a real re-derivation, **computes** `agreement`, and derives independence from entry-point identity; Task 36 consumes its output; a `DISAGREE` case is tested |
| **B5** | `m3_would_be_claimable` was `passed > 0 and no resource failure`, so one passing test with no bytes and no attestation reported M3 claimable | `build_receipt` now requires a container/measurement ref, a source byte digest, an `AGREE` attestation with computed independence, and a passing discriminating-VFR result; the test exercises all four negative cases |
| **B6** | Ceilings unenforced: no wall clock from the lease's own timestamps, no disk measurement, constant `0.0` disk, no subprocess timeout | The lease computes wall clock from its **own** monotonic timestamps and measures **peak** disk from the filesystem; the lock moved to the system temp dir; Task 38 times out a breach and records `RESOURCE_FAILURE`; both ceilings have real breach tests |

### 6.2 Material — all corrected

| # | Finding | Correction |
| --- | --- | --- |
| **M1** | Ingress schema omitted `interval_id`, `time_base_or_rate`, `uncertainty`, `assertion_status`, `refinement_eligibility`; two §6 downgrade rules had no code | Schema extended; `_downgrade_predicate` emits `RANK_OR_SCORE_DEMOTED_TO_INVOCATION_PROVENANCE` and `OMITTED_UNCERTAINTY_DEFAULTED_TO_UNKNOWN` with record effects |
| **M2** | §3 contradicted itself on the M2/M3 boundary; phantom/missing diagram nodes | Corrected to **Tasks 1–29 = M2, 30–38 = M3** |
| **M3** | §2's contract contradicted the tasks and omitted most types; `ordinal.py`/`timeline.py` missing from §1 | `SnapResult`, the full `refine(...)` signature and the 4-tuple `classify_vfr` stated; `ordinal.py`, `timeline.py` and `container.py` added. The contract guard lives in Task 29's `tests/gate3/test_contract_compat.py`; **no `src/gate3/contract_guard.py` module exists** |
| **M4** | T7 required an inconsistent declared rate be **recorded as a deviation**; only a 3-tuple returned | Returns `(vfr, p, basis, deviation)` recording declared/measured periods and governing basis; two tests |
| **M5** | T1 accepted a trusted `measured_extent_ticks` integer and recorded no derivation | `tail_end` now requires **container facts** (`nb_frames` consistent with the sequence, `duration_ts` past the last PTS) and records `derivation`; inconsistent facts raise |
| **M6** | The C2 record could not identify what it measured | `refine(...)` requires `source_revision_id`, `source_content_digest`, `stream_index`, all recorded and bound into the digest |
| **M7** | `QCReport.status` returned `NOT_OBSERVED`, not an `edit_qc_status` value; `PASS` could issue with no attestation | Canonical vocabulary only; a technical `PASS` additionally requires an `AGREE`, independently-computed attestation |
| **M8** | `frozen=True` over list/dict still allowed in-place mutation; `digest` **excluded** `pinned_refinements` | Collections defensively copied; `digest` includes pinned refinement ids |
| **M9** | Human-decision enforcement was key-presence only — any string satisfied it | A pinned decision must be an `EditorialDecision` with `real_authority_eligible`, so a synthetic principal cannot authorize plan consumption |
| **M10** | Discontinuity detection was forward-only; `PtsTable` accepted unsorted ticks, making `bisect` silently wrong | `PtsTable` rejects non-decreasing violations at construction; Task 9 asserts parts never span the gap |
| **M11** | Seven tasks had "No production change" RED steps that could not fail | Three tasks now carry a genuine production deliverable: **Task 31 → `src/gate3/container.py`** (source-native ISO-BMFF timing measurement), **Task 38 → `scripts/run-gate3-suite.sh`** (the authoritative explicit serial runner, R-3), and **Task 38 → `src/gate3/runmanifest.py`** (the A.12 run-manifest producer, O-10). Tasks **29** (`test_contract_compat.py`) and **36** (`test_m3_end_to_end.py`) are **guard/chain test modules with no production change**, and are labelled as such. **Task 38 is both**: it creates the production runner *and* a test module — its `Files:` line lists both, and there is no contradiction. Tasks **32/33/34** are **verification tasks**: their Step 2 states that the RED is a *capability-absence check* (the module does not exist yet) and that a GREEN first execution after Tasks 27/31 is the expected outcome (R-7), rather than claiming a production RED that cannot occur |

### 6.3 Non-blocking

N1, N2, N3, N4, N5, N6, N7, N8 and N10 are **fixed** (split branch wired; missing names listed; single
precision vocabulary; `METHOD_KINDS` enforced; blob compared and gate2 covered; JSON comment removed; lock
moved outside the repo; repo-root precondition stated; a `media/` hygiene guard added). N9 is **accepted as
verification tasks** (see M11).

### 6.4 Review-readiness statement

All six blocking and all eleven material findings are corrected inline. **The plan is not claimed to be
defect-free**: the reviewer did not read Task 26's other eleven schema bodies or Task 21's implementation
tail, and **no task's tests have been executed because no implementation exists** — both remain
`NOT_OBSERVED`. The plan is submitted for human **implementation-plan** review on that basis.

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

---

## Appendix A — Task 26 schema bodies (NORMATIVE; supersedes Task 26's shorthand)

This appendix is the exact content Task 26 must produce. Where Task 26's Step 3 shows only
`ingress_candidate.json` and says the others "follow the same shape", **this appendix governs.** Every
schema sets `additionalProperties: false`. Canonical token values are reproduced from
`CANONICAL_CONTRACTS.md` §2/§3/§4 and MUST NOT be extended. Gate-3-local profile tokens are marked
`# G3-LOCAL` in the accompanying comments and are the only non-canonical vocabulary permitted.

Canonical vocabulary (verbatim, do not extend):
`time_domain`: `semantic_seconds | technical_window | matched_offset | source_pts | source_frame | proxy_time | timeline_time | rendered_output`
`evidence_class`: `MEASURED | MATCHED | VISUALLY_OBSERVED | AUDIO_OBSERVED | EDITORIAL_INFERENCE`
`producer`: `human | deterministic_tool | model | comparison_method`
`assertion_status`: `ACTIVE | UNCERTAIN | NOT_OBSERVED | SUPERSEDED`
`provider_status`: `SUCCESS | PARTIAL | FAILED | UNSUPPORTED | ESCALATED`
`edit_qc_status`: `DRAFT | REFINED | REVIEWED | RENDERED | PASS | REVISE | BLOCKED`  (NOT_OBSERVED is **not** a value)
Gate-3-LOCAL `precision`: `semantic-window | source-pts | source-frame | timeline-rational | rendered-output`
Gate-3-LOCAL `method_kind`: `deterministic | model_scored | human_judged`
Gate-3-LOCAL `qc_scope`: `technical | editorial`
Gate-3-LOCAL `fixture_scope`: `SYNTHETIC_FIXTURE`

### A.1 `schemas/gate3/ingress_candidate.json`
Envelope keys follow the IMMUTABLE `CANONICAL_CONTRACTS.md` section 4 typed interval envelope:
`interval_id + source_revision_id + stream_index`, `origin_description + start + end +
endpoint_semantics`, `time_base_or_rate + mapping_artifact_ref`, plus `precision +
evidence_assertion_refs + producer_attempt_id` (M-5: the last three were previously missing
entirely, so a section-4-conforming envelope could not validate). `time_base_or_rate` and
`mapping_artifact_ref` are conditionally required BY `time_domain`, exactly as section 4
requires: source PTS/frame claims identify stream and time base, while proxy/timeline/rendered
coordinates require a retained mapping artifact.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.ingress_candidate",
  "type": "object", "additionalProperties": false,
  "required": ["assertion_id","source_revision_id","interval_id","stream_index","time_domain",
               "origin_description","start","end","endpoint_semantics",
               "evidence_assertion_refs","producer_attempt_id","evidence_class","producer_kind",
               "invocation_ref","precision","uncertainty","assertion_status","refinement_eligibility",
               "observation_group_key","binding_eligible"],
  "properties": {
    "assertion_id": {"type":"string"}, "source_revision_id": {"type":"string"},
    "interval_id": {"type":"string"},
    "stream_index": {"type":"integer"},
    "time_domain": {"enum":["semantic_seconds","technical_window","matched_offset","source_pts","source_frame","proxy_time","timeline_time","rendered_output"]},
    "time_base_or_rate": {"type":"object","additionalProperties":false,
                          "properties":{"num":{"type":"integer"},"den":{"type":"integer"}},"required":["num","den"]},
    "mapping_artifact_ref": {"type":"string"},
    "origin_description": {"type":"string"},
    "evidence_assertion_refs": {"type":"array","items":{"type":"string"}},
    "producer_attempt_id": {"type":"string"},
    "start": {"type":"integer"}, "end": {"type":"integer"},
    "endpoint_semantics": {"const":"half_open"},
    "evidence_class": {"enum":["MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"]},
    "producer_kind": {"enum":["human","deterministic_tool","model","comparison_method"]},
    "invocation_ref": {"type":"string"}, "config_digest": {"type":"string"},
    "precision": {"enum":["semantic-window","source-pts","source-frame","timeline-rational","rendered-output"]},
    "uncertainty": {}, "input_coverage": {"type":"array","items":{"type":"string"}},
    "provider_status": {"enum":["SUCCESS","PARTIAL","FAILED","UNSUPPORTED","ESCALATED"]},
    "assertion_status": {"enum":["ACTIVE","UNCERTAIN","NOT_OBSERVED","SUPERSEDED"]},
    "refinement_eligibility": {"enum":["ELIGIBLE","NOT_ELIGIBLE","BLOCKED"]},
    "observation_group_key": {"type":"string"},
    "binding_eligible": {"const":false},
    "original_claim": {"type":"object"},
    "invocation_provenance": {"type":"object", "additionalProperties": false,
      "required":["method_kind","tool","derivation","config_digest"],
      "properties":{"method_kind":{"enum":["deterministic","model_scored","human_judged"]},
                    "tool":{"type":["string","null"]},
                    "derivation":{"type":["string","null"]},
                    "config_digest":{"type":["string","null"]},
                    "rank":{"type":["integer","null"]},
                    "score":{"type":["number","null"]}}},
    "asserts_policy_authorization": {"const":false}
  },
  "allOf": [
    {"if": {"required":["time_domain"],
            "properties":{"time_domain":{"enum":["source_pts","source_frame"]}}},
     "then": {"required":["time_base_or_rate"]}},
    {"if": {"required":["time_domain"],
            "properties":{"time_domain":{"enum":["proxy_time","timeline_time","rendered_output"]}}},
     "then": {"required":["mapping_artifact_ref"]}}
  ]
}
```

### A.2 `schemas/gate3/prerevision.json`
Pre-revision input carries **no interval** and must never hold a `source_revision_id`.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.prerevision", "type": "object", "additionalProperties": false,
  "required": ["record_id","occurrence_ref","revision_resolution"],
  "properties": {
    "record_id": {"type":"string"}, "occurrence_ref": {"type":"string","minLength":1},
    "revision_resolution": {"const":"PENDING"},
    "interval": {"type":"null"}, "source_revision_id": {"type":"null"},
    "supersedes": {"type":"null"}, "superseded_by": {"type":"string"}
  }
}
```

### A.3 `schemas/gate3/refinement.json`
The C2 record: the **only** binding-eligible producer. Requires Gate-3 refinement provenance.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.refinement", "type": "object", "additionalProperties": false,
  "required": ["refinement_id","attempt_id","source_revision_id","source_content_digest","stream_index",
               "evidence_class","time_domain","precision","start_ticks","end_ticks",
               "endpoint_semantics","time_base","method","method_kind","replay_availability",
               "produced_by_gate3_refinement_attempt"],
  "properties": {
    "refinement_id": {"type":"string"}, "attempt_id": {"type":"string"},
    "source_revision_id": {"type":"string"}, "source_content_digest": {"type":"string"},
    "stream_index": {"type":"integer","minimum":0},
    "evidence_class": {"const":"MEASURED"},
    "time_domain": {"enum":["source_pts","source_frame"]},
    "precision": {"enum":["source-pts","source-frame"]},
    "start_ticks": {"type":"integer"}, "end_ticks": {"type":"integer"},
    "endpoint_semantics": {"const":"half_open"},
    "end_is_stream_tail": {"type":"boolean"},
    "time_base": {"type":"object","additionalProperties":false,
                  "properties":{"num":{"type":"integer"},"den":{"type":"integer"}},"required":["num","den"]},
    "method": {"type":"object","additionalProperties":false,
               "required":["tool","derivation","retained_enumeration"],
               "properties":{"tool":{"type":"object"},"derivation":{"type":"string"},
                             "retained_enumeration":{"type":"boolean"}}},
    "frame_ordinal_basis": {"type":["object","null"], "additionalProperties": false,
      "properties":{"ordering":{"const":"presentation"},"dedupe_policy":{"const":"RETENTION"}}},
    "produced_by_gate3_refinement_attempt": {"const":true},
    "method_kind": {"const":"deterministic"},
    "replay_availability": {"type":"string","minLength":1},
    "uncertainty": {"type":"array"}, "validation_results": {"type":"array"},
    "supersedes": {"type":"string"}, "superseded_by": {"type":"string"}
  }
}
```

### A.4 `schemas/gate3/editorial_decision.json`
A model/tool principal is type-invalid here; a synthetic human is fixture-scoped only.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.editorial_decision", "type": "object", "additionalProperties": false,
  "required": ["decision_id","principal_kind","principal_ref","decided_on_refinement",
               "decided_on_revision","decision_class","rationale","options_considered"],
  "properties": {
    "decision_id": {"type":"string"},
    "principal_kind": {"enum":["human","SYNTHETIC_HUMAN"]},
    "principal_ref": {"type":"string"},
    "decided_on_refinement": {"type":"string"}, "decided_on_revision": {"type":"integer"},
    "decision_class": {"enum":["ACCEPT","REJECT","MODIFY"]},
    "rationale": {"type":"string","minLength":1},
    "options_considered": {"type":"array","items":{"type":"string"}},
    "presentation_manifest_ref": {"type":"string"},
    "accepted_sub_interval_ref": {"type":"string"},
    "requested_modification": {"type":"string"},
    "fixture_scope": {"enum":["SYNTHETIC_FIXTURE"]},
    "decision_wall_clock_utc": {"type":"string"},
    "supersedes": {"type":"string"}, "superseded_by": {"type":"string"}
  }
}
```

### A.5 `schemas/gate3/presentation_manifest.json`
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.presentation_manifest", "type": "object", "additionalProperties": false,
  "required": ["shown","order","visible_scores","ordering_policy","tie_break_policy","scores_authority"],
  "properties": {
    "manifest_id": {"type":"string"},
    "shown": {"type":"array","items":{"type":"string"}},
    "order": {"type":"array","items":{"type":"string"}},
    "visible_scores": {"type":"object"},
    "ordering_policy": {"type":"string","minLength":1},
    "tie_break_policy": {"type":"string","minLength":1},
    "scores_authority": {"const":"NONE"},
    "derived_evidence_class": {"const":"EDITORIAL_INFERENCE"}
  }
}
```

### A.6 `schemas/gate3/edit_plan_revision.json`
Immutable; pins refined intervals **and** live editorial decisions.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.edit_plan_revision", "type": "object", "additionalProperties": false,
  "required": ["plan_id","plan_revision","digest","placements","pinned_refinements",
               "pinned_decisions","source_revision_ids","plan_scope"],
  "properties": {
    "plan_id": {"type":"string"}, "plan_revision": {"type":"integer","minimum":1},
    "digest": {"type":"string"},
    "plan_scope": {"enum":["REAL","SYNTHETIC_FIXTURE"]},
    "real_authority_eligible": {"type":"boolean"},
    "export_eligible": {"type":"boolean"},
    "placements": {"type":"array","items":{"type":"string"}},
    "pinned_refinements": {"type":"object"},
    "pinned_decisions": {"type":"object"},
    "source_revision_ids": {"type":"array","items":{"type":"string"}},
    "supersedes": {"type":"string"}, "derived_from_refs": {"type":"array","items":{"type":"string"}},
    "producer_attempt_ref": {"type":"string"}, "policy_decision_ref": {"type":"string"}
  }
}
```

### A.7 `schemas/gate3/timeline_placement.json`
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.timeline_placement", "type": "object", "additionalProperties": false,
  "required": ["placement_id","plan_id","plan_revision","source_interval_ref","editorial_decision_ref",
               "track","order_index","timeline_start_ticks","timeline_end_ticks",
               "mapping_artifact_ref","timeline_domain","playback_speed","transition"],
  "properties": {
    "placement_id": {"type":"string"}, "plan_id": {"type":"string"},
    "plan_revision": {"type":"integer"},
    "source_interval_ref": {"type":"string","minLength":1},
    "editorial_decision_ref": {"type":"string","minLength":1},
    "track": {"type":"string"}, "order_index": {"type":"integer"},
    "timeline_start_ticks": {"type":"integer"}, "timeline_end_ticks": {"type":"integer"},
    "mapping_artifact_ref": {"type":"string","minLength":1},
    "timeline_domain": {"type":"object","additionalProperties":false,
      "required":["domain_id","time_base"],
      "properties":{"domain_id":{"type":"string"},
                    "time_base":{"type":"object","additionalProperties":false,
                                 "required":["num","den"],
                                 "properties":{"num":{"type":"integer"},"den":{"type":"integer"}}}}},
    "playback_speed": {"const":"1.0"}, "transition": {"const":"HARD_CUT"},
    "endpoint_semantics": {"const":"half_open"}
  }
}
```

### A.8 `schemas/gate3/mapping_artifact.json`
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.mapping_artifact", "type": "object", "additionalProperties": false,
  "required": ["mapping_id","artifact_type","digest","parents","producer_attempt_id","retention",
               "availability","hop","method","mapping_form","validated_sample","residual","reconstruction"],
  "properties": {
    "mapping_id": {"type":"string"},
    "artifact_type": {"const":"mapping_artifact"},
    "digest": {"type":"string","minLength":1},
    "digest_algorithm": {"type":"string"},
    "parents": {"type":"array","items":{"type":"string"},"minItems":1},
    "producer_attempt_id": {"type":"string","minLength":1},
    "retention": {"type":"string","minLength":1},
    "availability": {"type":"string","minLength":1},
    "hop": {"enum":["source_pts_to_frame","frame_to_proxy","proxy_to_timeline","timeline_to_rendered"]},
    "method": {"enum":["identity","affine","frame_list","piecewise"]},
    "mapping_form": {"enum":["affine","piecewise_segments"]},
    "params": {"type":"object"},
    "validated_sample": {"type":"array","items":{"type":"integer"}},
    "residual": {"type":["integer","null"]},
    "exactness": {"enum":["exact","quantized","unverified"]},
    "reconstruction": {"type":"boolean"},
    "parent_artifact_digest": {"type":"string"},
    "from_domain": {"enum":["semantic_seconds","technical_window","matched_offset","source_pts","source_frame","proxy_time","timeline_time","rendered_output"]},
    "to_domain": {"enum":["semantic_seconds","technical_window","matched_offset","source_pts","source_frame","proxy_time","timeline_time","rendered_output"]}
  }
}
```

### A.9 `schemas/gate3/qc_report.json`
`edit_qc_status` uses the canonical vocabulary only. A technical `PASS` requires the attestation ref.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.qc_report", "type": "object", "additionalProperties": false,
  "required": ["report_id","artifact_id","qc_scope","edit_qc_status","checks","supporting_evidence_refs"],
  "properties": {
    "report_id": {"type":"string"}, "artifact_id": {"type":"string"},
    "qc_scope": {"enum":["technical","editorial"]},
    "edit_qc_status": {"enum":["DRAFT","REFINED","REVIEWED","RENDERED","PASS","REVISE","BLOCKED"]},
    "checks": {"type":"array","items":{"type":"object","additionalProperties":false,
               "required":["check","result","evidence_class"],
               "properties":{"check":{"type":"string"},
                             "result":{"enum":["PASS","FAIL","NOT_RUN"]},
                             "evidence_class":{"enum":["MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"]}}}},
    "supporting_evidence_refs": {"type":"array","items":{"type":"string"}},
    "verifier_attestation_ref": {"type":"string"},
    "render_artifact_ref": {"type":"string"}
  },
  "allOf": [
    {"if": {"required":["qc_scope","edit_qc_status"],
            "properties":{"qc_scope":{"const":"technical"},
                          "edit_qc_status":{"const":"PASS"}}},
     "then": {"required":["verifier_attestation_ref"]}}
  ]
}
```

### A.10 `schemas/gate3/verifier_attestation.json`
Independence is **computed** by the verifier, never caller-supplied.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.verifier_attestation", "type": "object", "additionalProperties": false,
  "required": ["attestation_id","subject_assertion_refs","verifier_entry_point_id",
               "verifier_attempt_id","producing_entry_point_ids","named_inputs","named_input_digest",
               "method","configuration_digest","observed_result","agreement",
               "independent_of_producer","NOT_OBSERVED"],
  "properties": {
    "attestation_id": {"type":"string"},
    "subject_assertion_refs": {"type":"array","items":{"type":"string"}},
    "verifier_entry_point_id": {"type":"string"},
    "verifier_attempt_id": {"type":"string","minLength":1},
    "producing_entry_point_ids": {"type":"array","items":{"type":"string"}},
    "named_inputs": {"type":"array","items":{"type":"string"}},
    "named_input_digest": {"type":"string"},
    "method": {"type":"string"}, "configuration_digest": {"type":"string"},
    "observations": {"type":"array","items":{"type":"object"}},
    "observed_result": {},
    "agreement": {"enum":["AGREE","DISAGREE","PARTIAL"]},
    "independent_of_producer": {"type":"boolean"},
    "residual": {"type":["integer","null"]},
    "tool_and_runtime_identity": {"type":"object"},
    "expected_total_tests": {"type":["integer","null"]},
    "NOT_OBSERVED": {"type":"array","items":{"type":"string"}}
  }
}
```

### A.11 `schemas/gate3/fixture_attestation.json`
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.fixture_attestation", "type": "object", "additionalProperties": false,
  "required": ["fixture_id","fixture_scope","principal_kind","production_eligible",
               "real_authority_eligible","generated_from_recipe_ref","recipe_digest","oracle_refs","NOT_OBSERVED"],
  "properties": {
    "fixture_id": {"type":"string"},
    "fixture_scope": {"const":"SYNTHETIC_FIXTURE"},
    "principal_kind": {"enum":["SYNTHETIC_HUMAN","DETERMINISTIC_TOOL"]},
    "production_eligible": {"const":false},
    "real_authority_eligible": {"const":false},
    "generated_from_recipe_ref": {"type":"string"}, "recipe_digest": {"type":"string"},
    "oracle_refs": {"type":"array","items":{"type":"string"}},
    "NOT_OBSERVED": {"type":"array","items":{"type":"string"}}
  }
}
```

### A.12 `schemas/gate3/run_manifest.json`
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "gate3.run_manifest", "type": "object", "additionalProperties": false,
  "required": ["run_id","attempt_id","idempotency_key","input_revision_refs","policy_decision_refs",
               "profile_config_digests","tool_runtime_observations","output_artifact_digests","failures"],
  "properties": {
    "run_id": {"type":"string"}, "attempt_id": {"type":"string"},
    "idempotency_key": {"type":"string"},
    "input_revision_refs": {"type":"array","items":{"type":"string"}},
    "policy_decision_refs": {"type":"array","items":{"type":"string"}},
    "profile_config_digests": {"type":"array","items":{"type":"string"}},
    "tool_runtime_observations": {"type":"object"},
    "output_artifact_digests": {"type":"array","items":{"type":"string"}},
    "failures": {"type":"array","items":{"type":"object"}},
    "resource_evidence_ref": {"type":"string"},
    "declared_determinism_scope": {"type":"string"},
    "NOT_OBSERVED": {"type":"array","items":{"type":"string"}}
  }
}
```

### A.13 Task 26 strengthened test (replaces the parse-only test)

```python
# tests/gate3/test_schemas.py
import unittest, json, pathlib, subprocess

SCHEMAS = pathlib.Path("schemas/gate3")
REQUIRED = ("ingress_candidate","prerevision","refinement","editorial_decision",
            "presentation_manifest","edit_plan_revision","timeline_placement",
            "mapping_artifact","qc_report","verifier_attestation","fixture_attestation","run_manifest")

# The exact required-key set that distinguishes each schema (load-bearing structure).
EXPECTED_REQUIRED = {
 "ingress_candidate": {"assertion_id","source_revision_id","interval_id","stream_index","time_domain",
   "origin_description","start","end","endpoint_semantics","evidence_assertion_refs",
   "producer_attempt_id","evidence_class","producer_kind","invocation_ref","precision","uncertainty",
   "assertion_status","refinement_eligibility","observation_group_key","binding_eligible"},
 "prerevision": {"record_id","occurrence_ref","revision_resolution"},
 "refinement": {"refinement_id","attempt_id","source_revision_id","source_content_digest","stream_index",
   "evidence_class","time_domain","precision","start_ticks","end_ticks","endpoint_semantics","time_base",
   "method","method_kind","replay_availability","produced_by_gate3_refinement_attempt"},
 "editorial_decision": {"decision_id","principal_kind","principal_ref","decided_on_refinement",
   "decided_on_revision","decision_class","rationale","options_considered"},
 "presentation_manifest": {"shown","order","visible_scores","ordering_policy","tie_break_policy","scores_authority"},
 "edit_plan_revision": {"plan_id","plan_revision","digest","placements","pinned_refinements",
   "pinned_decisions","source_revision_ids","plan_scope"},
 "timeline_placement": {"placement_id","plan_id","plan_revision","source_interval_ref",
   "editorial_decision_ref","track","order_index","timeline_start_ticks","timeline_end_ticks",
   "mapping_artifact_ref","timeline_domain","playback_speed","transition"},
 "mapping_artifact": {"mapping_id","artifact_type","digest","parents","producer_attempt_id","retention",
   "availability","hop","method","mapping_form","validated_sample","residual","reconstruction"},
 "qc_report": {"report_id","artifact_id","qc_scope","edit_qc_status","checks","supporting_evidence_refs"},
 "verifier_attestation": {"attestation_id","subject_assertion_refs","verifier_entry_point_id",
   "verifier_attempt_id","producing_entry_point_ids","named_inputs","named_input_digest",
   "method","configuration_digest","observed_result","agreement","independent_of_producer","NOT_OBSERVED"},
 "fixture_attestation": {"fixture_id","fixture_scope","principal_kind","production_eligible",
   "real_authority_eligible","generated_from_recipe_ref","recipe_digest","oracle_refs","NOT_OBSERVED"},
 "run_manifest": {"run_id","attempt_id","idempotency_key","input_revision_refs","policy_decision_refs",
   "profile_config_digests","tool_runtime_observations","output_artifact_digests","failures"},
}

CANONICAL_DOMAINS = {"semantic_seconds","technical_window","matched_offset","source_pts","source_frame",
                     "proxy_time","timeline_time","rendered_output"}
CANONICAL_STATUS = {"DRAFT","REFINED","REVIEWED","RENDERED","PASS","REVISE","BLOCKED"}
# Canonical vocabularies from the IMMUTABLE contract. A schema may USE these; it may never
# add to them. Enforced separately by test_canonical_vocabularies_are_not_extended.
CANONICAL_VOCABULARIES = {
 "time_domain": CANONICAL_DOMAINS,
 "edit_qc_status": CANONICAL_STATUS,
 "evidence_class": {"MEASURED","MATCHED","VISUALLY_OBSERVED","AUDIO_OBSERVED","EDITORIAL_INFERENCE"},
 "producer_kind": {"human","deterministic_tool","model","comparison_method"},
 "assertion_status": {"ACTIVE","UNCERTAIN","NOT_OBSERVED","SUPERSEDED"},
 "provider_status": {"SUCCESS","PARTIAL","FAILED","UNSUPPORTED","ESCALATED"},
 "refinement_eligibility": {"ELIGIBLE","NOT_ELIGIBLE","BLOCKED"},
 "method_kind": {"deterministic","model_scored","human_judged"},
 "precision": {"semantic-window","source-pts","source-frame","timeline-rational","rendered-output"},
 "qc_scope": {"technical","editorial"},
}

# Gate-3-LOCAL closed vocabularies DECLARED by Appendix A. Adding a token here is a deliberate
# decision; that is the point of the closed-world check.
G3_LOCAL_TOKENS = {
 "SYNTHETIC_FIXTURE","SYNTHETIC_HUMAN","DETERMINISTIC_TOOL","REAL","NONE",
 "AGREE","DISAGREE","FAIL","NOT_RUN",                     # QC check / verifier agreement results
 "1.0","HARD_CUT","half_open",                            # timeline placement pins
 "RETENTION","presentation",                              # mapping retention / frame ordering
 "mapping_artifact","exact","affine","piecewise","piecewise_segments","frame_list",
 "quantized","identity","unverified",                     # A.8 mapping form / method
 "source_pts_to_frame","frame_to_proxy","proxy_to_timeline","timeline_to_rendered",  # A.8 hops
}

# Cross-gate tokens accepted verbatim from Gate-0/1/2 decision vocabulary.
CROSS_GATE_TOKENS = {"PENDING","ACCEPT","REJECT","MODIFY","ALLOW","DENY","EFFECTIVE","REVOKED","EXPIRED"}


def _schema_tokens(doc):
    """Every string value a schema pins via `const` or `enum`."""
    out, stack = set(), [doc]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            if isinstance(node.get("const"), str):
                out.add(node["const"])
            if isinstance(node.get("enum"), list):
                out.update(v for v in node["enum"] if isinstance(v, str))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return out


class TestSchemas(unittest.TestCase):
    def test_all_twelve_exist_parse_and_close_unknown_fields(self):
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            self.assertIs(doc.get("additionalProperties"), False, f"{name} must set additionalProperties=false")
            self.assertTrue(doc.get("title","").startswith("gate3."), f"{name} needs a gate3.* title")

    def test_required_key_sets_are_exact(self):
        for name, keys in EXPECTED_REQUIRED.items():
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            self.assertEqual(set(doc["required"]), keys, f"{name} required-key set drifted")

    def test_canonical_domain_enum_is_exact_and_not_extended(self):
        doc = json.loads((SCHEMAS / "ingress_candidate.json").read_text())
        self.assertEqual(set(doc["properties"]["time_domain"]["enum"]), CANONICAL_DOMAINS)

    def test_edit_qc_status_uses_canonical_values_only(self):
        doc = json.loads((SCHEMAS / "qc_report.json").read_text())
        enum = set(doc["properties"]["edit_qc_status"]["enum"])
        self.assertEqual(enum, CANONICAL_STATUS)
        self.assertNotIn("NOT_OBSERVED", enum)   # availability marker, not a status value

    def test_verifier_attestation_requires_computed_independence_fields(self):
        doc = json.loads((SCHEMAS / "verifier_attestation.json").read_text())
        self.assertIn("agreement", doc["required"])
        self.assertIn("independent_of_producer", doc["required"])
        self.assertIn("producing_entry_point_ids", doc["required"])

    def test_fixture_attestation_bars_real_authority(self):
        doc = json.loads((SCHEMAS / "fixture_attestation.json").read_text())
        self.assertEqual(doc["properties"]["fixture_scope"]["const"], "SYNTHETIC_FIXTURE")
        self.assertIs(doc["properties"]["production_eligible"]["const"], False)
        self.assertIs(doc["properties"]["real_authority_eligible"]["const"], False)

    def test_ingress_cannot_be_binding_eligible(self):
        doc = json.loads((SCHEMAS / "ingress_candidate.json").read_text())
        self.assertIs(doc["properties"]["binding_eligible"]["const"], False)

    def test_refinement_is_the_only_binding_eligible_producer_shape(self):
        doc = json.loads((SCHEMAS / "refinement.json").read_text())
        self.assertEqual(doc["properties"]["evidence_class"]["const"], "MEASURED")
        self.assertEqual(set(doc["properties"]["time_domain"]["enum"]), {"source_pts","source_frame"})
        self.assertIs(doc["properties"]["produced_by_gate3_refinement_attempt"]["const"], True)

    def test_timeline_placement_pins_initial_scope(self):
        doc = json.loads((SCHEMAS / "timeline_placement.json").read_text())
        self.assertEqual(doc["properties"]["playback_speed"]["const"], "1.0")
        self.assertEqual(doc["properties"]["transition"]["const"], "HARD_CUT")

    def test_no_placeholder_text_in_any_schema(self):
        for name in REQUIRED:
            text = (SCHEMAS / f"{name}.json").read_text()
            for bad in ("TBD","TODO","FIXME"):
                self.assertNotIn(bad, text)

    def test_editorial_options_considered_is_array_of_strings(self):
        doc = json.loads((SCHEMAS / "editorial_decision.json").read_text())
        self.assertEqual(doc["properties"]["options_considered"]["items"], {"type": "string"})

    def test_qc_technical_pass_conditionally_requires_an_attestation_ref(self):
        doc = json.loads((SCHEMAS / "qc_report.json").read_text())
        # BLK-2: A.9's `required` is a JSON ARRAY (Python list). Compare set to set so the
        # check is order-insensitive but type-consistent; comparing a list to a set can never
        # succeed. The same rule applies to every order-insensitive required-key check below.
        self.assertEqual(set(doc["required"]), set(EXPECTED_REQUIRED["qc_report"]))
        # A real JSON-Schema conditional -- NOT a prose string in a `const`.
        then_required = set()
        for clause in doc.get("allOf", []):
            cond = clause.get("if", {}).get("properties", {}).get("edit_qc_status", {})
            if cond.get("const") == "PASS":
                then_required |= set(clause["then"]["required"])
        self.assertEqual(then_required, {"verifier_attestation_ref"})
        # ...and the runtime consumer agrees.
        from gate3.qc import QCReport
        unverified = QCReport("qa", artifact_id="a", qc_scope="technical",
                              checks=[{"check": "T1", "result": "PASS", "evidence_class": "MEASURED"}])
        self.assertNotEqual(unverified.status, "PASS")

    def test_ingress_conditional_requirements_follow_canonical_contracts_section_4(self):
        doc = json.loads((SCHEMAS / "ingress_candidate.json").read_text())
        self.assertIn("stream_index", doc["required"])
        by_domain = {}
        for clause in doc.get("allOf", []):
            domains = clause.get("if", {}).get("properties", {}).get("time_domain", {}).get("enum")
            if domains:
                by_domain[frozenset(domains)] = set(clause["then"]["required"])
        self.assertEqual(by_domain.get(frozenset({"source_pts", "source_frame"})),
                         {"time_base_or_rate"})
        self.assertEqual(by_domain.get(frozenset({"proxy_time", "timeline_time", "rendered_output"})),
                         {"mapping_artifact_ref"})

    def test_no_gate3_schema_invents_a_token(self):
        allowed = (set().union(*CANONICAL_VOCABULARIES.values())
                   | G3_LOCAL_TOKENS | CROSS_GATE_TOKENS)
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            for token in _schema_tokens(doc):
                self.assertIn(token, allowed, f"{name} invents token {token!r}")

    def test_canonical_vocabularies_are_not_extended_or_contradicted(self):
        for name in REQUIRED:
            doc = json.loads((SCHEMAS / f"{name}.json").read_text())
            for field, canonical in CANONICAL_VOCABULARIES.items():
                node = doc.get("properties", {}).get(field)
                if isinstance(node, dict) and "enum" in node:
                    extra = set(node["enum"]) - canonical
                    self.assertFalse(extra, f"{name}.{field} extends canonical vocabulary: {sorted(extra)}")

    def test_representative_RUNTIME_records_conform_to_their_schemas(self):
        # Section 12F: schema/task agreement is proved with REPRESENTATIVE RUNTIME OUTPUTS,
        # not merely by parsing the schema files. Each producer below is an earlier task.
        from gate3.schema_subset import validate as v
        from gate3.ingress import validate_candidate
        from gate3.refinement import refine
        from gate3.mapping import HOP_TIMELINE_TO_RENDERED, MappingArtifact
        from gate3.placement import TimelinePlacement
        from gate3.qc import QCReport
        from gate3.rational import TimeBase
        from gate3.pts import PtsTable
        from gate3.timeline import TimelineDomain

        def schema(name):
            return json.loads((SCHEMAS / f"{name}.json").read_text())

        admitted = validate_candidate({
            "assertion_id": "a1", "source_revision_id": "rev1", "interval_id": "iv1",
            "stream_index": 0, "time_domain": "source_pts", "start": 0, "end": 50,
            "origin_description": "fixture", "endpoint_semantics": "half_open",
            "evidence_class": "MEASURED", "evidence_assertion_refs": [],
            "producer_attempt_id": "att_up", "producer_kind": "deterministic_tool",
            "invocation_ref": "inv1", "precision": "source-pts", "uncertainty": "unknown",
            "assertion_status": "ACTIVE", "refinement_eligibility": "ELIGIBLE",
            "time_base_or_rate": {"num": 1, "den": 25}})["record"]
        table = PtsTable(TimeBase(1, 25), (0, 13, 25, 38, 50))
        refinement = refine(table, (0, 50), attempt_id="att", tool_identity={"name": "t"},
                            time_domain="source_pts", precision="source-pts",
                            source_revision_id="rev1", source_content_digest="d1",
                            stream_index=0)
        mapping = MappingArtifact(
            mapping_id="m1", artifact_type="mapping_artifact", digest="d", parents=["p1"],
            retention="RETENTION", availability="presentation", hop=HOP_TIMELINE_TO_RENDERED,
            method="identity", params={}, validated_sample=(0,), residual=0,
            producer_attempt_id="att").to_record()
        placement = TimelinePlacement(
            "p1", "PLAN_1", 1, source_interval_ref="ref_1", editorial_decision_ref="d1",
            track="V1", order_index=1, timeline_start_ticks=0, timeline_end_ticks=100,
            mapping_artifact_ref="map1",
            timeline_domain=TimelineDomain("tlA", TimeBase(1, 1000))).to_record()
        qc = QCReport("q1", artifact_id="a1", qc_scope="technical",
                      checks=[{"check": "T1", "result": "PASS",
                               "evidence_class": "MEASURED"}]).to_record()
        # M9: A.2 / A.4 / A.6 now have REAL runtime producers. Validate their actual projections
        # against the real schema files rather than a handwritten stand-in record.
        from gate3.editorial import EditorialDecision
        from gate3.plan import EditPlanRevision
        from gate3.prerevision import PreRevisionRecord
        prerevision = PreRevisionRecord("pr1", occurrence_ref="drive://x").to_record()
        decision = EditorialDecision("d1", "SYNTHETIC_HUMAN", "fixture:editor", "ref_1", 1,
                                     "ACCEPT", "structural conformance", ["keep"],
                                     fixture_scope="SYNTHETIC_FIXTURE")
        editorial = decision.to_record()
        edit_plan = EditPlanRevision(
            "PLAN_1", 1, placements=["p1"],
            pinned_refinements={"ref_1": dict(refinement)},
            pinned_decisions={"ref_1": decision},
            source_revision_ids=["rev1"], plan_scope="SYNTHETIC_FIXTURE").to_record()
        for name, record in (("ingress_candidate", admitted), ("refinement", refinement),
                             ("mapping_artifact", mapping), ("timeline_placement", placement),
                             ("qc_report", qc), ("prerevision", prerevision),
                             ("editorial_decision", editorial), ("edit_plan_revision", edit_plan)):
            with self.subTest(schema=name, record=record):
                self.assertEqual(v(record, schema(name)), [])

    def test_producers_refuse_to_emit_a_record_their_own_schema_rejects(self):
        # M9 section 5.4: where a producer owns a schema-constrained value, enforce it at the
        # producer instead of relying on a later schema test.
        from gate3.prerevision import PreRevisionRecord
        with self.assertRaises(ValueError):
            PreRevisionRecord("pr1", occurrence_ref="x", revision_resolution="RESOLVED").to_record()

    def test_schemas_are_pure_data_no_executable_content(self):
        for name in REQUIRED:
            subprocess.run(["python3","-c","import json,sys;json.load(open(sys.argv[1]))",
                            str(SCHEMAS / f"{name}.json")], check=True)

if __name__ == "__main__":
    unittest.main()
```

Run: `PYTHONPATH=src python3 -m unittest tests.gate3.test_schemas -v`
Expected: PASS — `OK` (18 tests)

---

## Appendix B — §5.2 Task numbering and M2/M3 milestone mapping (NORMATIVE)

**Task count: exactly 38.** Task headings are `### Task 1` … `### Task 38`. There is **no Task 39**, no
missing number and no duplicate. The dependency diagram in §3 and this appendix are the single
authoritative map; where §3's inline text disagreed with the headings it was corrected to the headings.

**M2/M3 classification is by satisfied evidence, NOT by task number.**

| Class | Task set | Meaning |
| --- | --- | --- |
| **M2 prerequisites** | **Tasks 1–29** | Declarative/machine-readable contracts, seams, the standard-library harness, schemas, in-repo container generator and catalog, and the contract guard. |
| **M3 additional set** | **Tasks 30–38** | Container timing measurement, discriminating VFR, revision/re-encode, origin/rate, synthetic round trip, independent verifier, end-to-end chain, receipt, and the serial budget run. |

**M2 certification candidate requires:** all of Tasks 1–29 green, the twelve schemas present and
structure-tested, the contract guard green, and `git`-verifiable absence of Gate-0/1/2 modification and of
canonical-contract drift.

*Final M2 check:* **Task 29** (`tests/gate3/test_contract_compat.py`), run with the explicit per-module
command given in Task 29's own "M2 exit criterion" block. Task 29 is the last M2 task and is the gate that
certifies M2 evidence, not Task 26.

**M3 certification candidate additionally requires:** Tasks 30–38 green **and** the M3 evidence listed in
§11 of the owner authorization — real generated container bytes with timing in `stts`/`mdhd`/`elst`,
deterministic measurement against those named bytes, a discriminating VFR result showing
`seconds × nominal FPS` yields the wrong frame while enumerated source-native PTS yields the right one,
revision identity behaviour, non-zero origin, exact rational rate, mapping round trip, verifier
re-verification with **computed** agreement and independence, technical QC scope, receipt with
non-claims/`NOT_OBSERVED`, and resource evidence — **not** a passed test count alone.

*Final M3 check:* **Task 38** (`tests/gate3/test_suite_budget.py`), which runs every other module serially
under one lease and enforces the 300 s / 256 MiB / concurrency-1 ceilings. Task 38's own module is excluded
from its child run via the `GATE3_SUITE_CHILD` sentinel.

**Execution-order override (binding; see ruling R-15).** Task headings are the dependency map with
**exactly one** exception: `src/gate3/container.py` is created by **Task 31** but is consumed by
**Task 30**'s verifier (which imports `parse_iso_bmff_timing` lazily inside `_re_derive`). The SDD run
therefore executes **Task 31 before Task 30**. Every other task executes in ascending heading order. This
override is recorded here because a fresh zero-context session would otherwise hit an import failure at
Task 30.

**M3 prerequisites vs the M3 milestone.** Tasks 27–28 (generator, catalog) **implement M3 prerequisites**
and sit inside the M2 numbering because they need no real-byte certification to be complete. The **M3
milestone** is reached only when Task 31 measures real container timing AND Task 38 certifies the whole
serial suite inside budget. Chronology alone never confers maturity.

**Distinct SHAs to keep separate (never conflated):** `EXECUTION_BASE_SHA` (commit execution started from),
`G3_PLAN_EXECUTION_SHA` (the remediated plan), `M2_CERTIFIED_CANDIDATE_SHA`, `M3_CERTIFIED_CANDIDATE_SHA`,
and `CLOSEOUT_HEAD_SHA`.

## Appendix C — §5.3 SDD pre-execution scan (NORMATIVE)

Run before Task 1; persist in the SDD progress ledger.

| Scan | Scope | Result |
| --- | --- | --- |
| Internal consistency | all 38 tasks | Each has at least Steps 1–5: Step 1 code, Step 2 exact command + expected failure, Step 3 code, Step 4 command + expected pass, Step 5 bounded commit. **Task 37 has six steps** — its extra step runs `scripts/make-gate3-receipt.py` to wire a real verifier run into the receipt. **PASS** |
| Shared files | tasks writing the same file | No two tasks create the same file. Recomputing the `Files:` lines: `src/gate3/temporal.py` is created by Task 4 and **appended** by Tasks **5, 6, 7, 8 and 9**; `tests/gate3/test_temporal_discontinuity.py` Task 9; `src/gate3/pts.py` Task 3 only (Task 9 does NOT modify `pts.py` — the monotonic-validation rule lives in Task 3, and Task 9's `Files:` line names only `temporal.py`); `ingress.py` Task 15; `plan.py` Task 22. The single same-file pair is therefore `src/gate3/temporal.py` (Tasks 4–9), **RESOLVED: strictly sequential, no overlap in responsibility**. The N10 repository-hygiene guard lives in Task 29's own `test_contract_compat.py`, so Task 38 does not append to another task's file. **PASS** |
| Shared interfaces | producer → consumer (**recomputed mechanically from the final task bodies, F1**) | `Rational`/`TimeBase` (2) → 3–12, 17, 31, 32, 35, 36, 37; `PtsTable` (3) → 4, 6, 7, 9, 10, 17, 30, 31, 32, 33, 36, 37 (**not** 8; and 26 uses it inside the Appendix-A.13 module); `SnapResult` (4) → 4 only (it is DEFINED there and consumed by that task's own snapping tests); `Interval` (8) → 8 only (same); `classify_vfr` (6) → 9, 17, 32, 37; `MappingArtifact` (12) → 35; `refine` (17) → 30, 33, 36, 37; `tail_end` (7) → 17, 31; `DISCONTINUITY_GAP_MULTIPLE` (9) → 9 only; `EditPlanRevision` (22) → 36; `TimelinePlacement` (23) → 36; `Lease` (25) → 38; `RECIPES`/`generate_fixture`/`scratch_dir` (27) → 28, 30–34, 36, 37; `is_verifier_produced` (18) → 19, 24, 36, 37; `run_verification` (30) → 33, 36, 37; `build_receipt` (37) → 37 only (Task 38 regenerates the receipt by RUNNING `scripts/make-gate3-receipt.py`, it never imports it); `build_run_manifest` (38) → 38; `parse_iso_bmff_timing` (31) → 30 (lazy; R-15), 31, 32, 33, 34, 36, 37. **PASS** |
| Producer/consumer signature agreement | every cross-task call | `refine(...)` requires `source_revision_id`, `source_content_digest`, `stream_index` — **all 9 call sites** pass them (6 in Task 17, 1 each in Tasks 30, 36 and the Task 37 script). `classify_vfr` returns a **4-tuple** `(vfr, p, basis, deviation)` — **all 11 unpack sites use 4 targets** (a 3-target unpack raises `ValueError`). `Lease(evidence_dir=, watched_dir=)` with `sample_disk()`, `heavy_child_enter()`, `heavy_child_exit()`, `elapsed_seconds` and `mark_resource_failure`; the removed `record_wall_clock`/`record_peak_disk_mib` are no longer referenced. `build_receipt` takes **PATHS to persisted evidence** (`verifier_report_path`, `container_measurement_path`, `resource_evidence_path`), OPENS them, and derives the verifier fields from the loaded report; it does NOT accept a caller-supplied attestation object or summary scalars. It is exercised end-to-end by `scripts/make-gate3-receipt.py` (Task 37). Every `build_receipt` call site uses only the declared parameters. **PASS** |
| Tests vs. implementation in the same task | all 38 | Tests import only symbols created by that task or an earlier one. **M2 modules are self-contained**: Task 28's `test_catalog.py` imports only `gate3.fixturegen` (Task 27) — it deliberately does NOT import `gate3.container` (Task 31), whose measured-oracle verification moved into Task 31 itself (N-2). **PASS** |
| Task files vs. later references | all 38 | No task references a symbol created later **except the single recorded override below**. Task 30's verifier is M3 but is imported only by Task 36 (later). Task 38 imports `Lease` (25) and `build_receipt` (37). **PASS with one recorded execution-order override (R-15): Task 31 before Task 30.** |
| Placeholder scan | whole plan | No `TBD`/`TODO`/`FIXME`; no "add validation"/"handle edge cases"/"similar to Task N". **PASS** |

**Ruling R-1.** *Task 26 previously shipped only one of twelve schema bodies and deferred the rest by
analogy.* Basis: the approved spec §5 fixes the record set and §6–§18 fix the field semantics; the
`writing-plans` standard forbids "similar to Task N". Ruling: **Appendix A is normative and supersedes
Task 26's shorthand**; all twelve bodies are stated exactly. Cost if wrong: an implementer could define a
field with the wrong name or cardinality, which review would catch but at rework cost.

**Ruling R-2.** *The plan's §3 text once said "Tasks 1–30 are M2, 31–39 are M3" while the headings ran to
Task 38.* Basis: the actual headings. Ruling: **Tasks 1–29 are M2 prerequisites; 30–38 are the M3
additional set**; Appendix B governs. Cost if wrong: mislabelled maturity evidence, caught at M2/M3
certification.

**Ruling R-3.** *The M2 exit criterion used a bare `unittest discover -s tests/gate3`.* Basis: Task 38's
budget test would discover itself while holding its own lease and fail. Ruling: **use the explicit
per-module command given in Task 29's M2 exit criterion**, which excludes `test_suite_budget`. Cost if wrong: M2 could never certify.

**Ruling R-4.** *Task 9's expected `parts` was `((0, 620),)` via an `if False` expression.* Basis: the
approved spec T9 forbids an interval spanning a detected discontinuity. Ruling: **expect
`((0, 120), (620, 700))`** and assert no part spans a gap. Cost if wrong: a T9 violation would ship as
"passing".

**Ruling R-5.** *Task 6's declared-rate conversion omitted the stream time base and its confirmation
fixture was 1 fps, not 25 fps.* Basis: T7 (normative, measured-span primary) and the `cfr_4s` precedent.
Ruling: **`_declared_period_in_ticks` converts seconds→ticks via the time base; the confirmation fixture is
`(0,1,2,3)` at tb 1/25.** Cost if wrong: the very CFR control T7 cites would be misclassified.

**Ruling R-6.** *Task 27 wrote a bespoke `.bin` and Task 31 read the authored field back.* Basis: spec §20
requires real synthetic media bytes whose container timing is live. Ruling: **Task 27 emits ISO-BMFF and
Task 31 measures `mdhd`/`stts`/`elst`.** Cost if wrong: M3's central substrate claim would be circular.

**Ruling R-7.** *Tasks 32/33/34 require no production change.* Basis: they are verification tasks, and the
`writing-plans` standard forbids fabricating a RED. Ruling: **label them verification tasks with a
capability-absence check, executed as their verification contract**; no fake failing test is claimed. Cost
if wrong: a reviewer could mistake a necessarily-green check for a genuine RED.

**Ruling R-15.** *Task 30's verifier imports `gate3.container.parse_iso_bmff_timing`, which Task 31
creates, so ascending heading order would fail at Task 30.* Basis: the verifier's `_re_derive` must
re-derive from **container bytes** (that is what makes its `agreement` computed rather than asserted), and
splitting `parse_iso_bmff_timing` into an earlier task would renumber the M2/M3 boundary that the owner
authorization and Appendix B already fix. Ruling: **Task 31 executes before Task 30**; this is the only
execution-order override in the plan. It must be recorded in the SDD run ledger before Task 1 starts. Cost
if wrong: a fresh zero-context session would hit an import failure at Task 30 and might "fix" it by
weakening the verifier instead of reordering.

---

## Appendix D — F1–F19 adjudication and bounded plan repair (NORMATIVE)

An independent Gate-3 coordinator review returned `NOT EXECUTABLE AS WRITTEN — BOUNDED PLAN REPAIR
REQUIRED`. **Every finding was independently re-verified by the root controller against the current plan
text. All nineteen were VERIFIED TRUE. None was false.** Repairs are applied in-place above; this appendix
is the durable adjudication record.

| # | Finding | Verdict | Severity | Decisive evidence (pre-repair) | Correction applied |
| --- | --- | --- | --- | --- | --- |
| F1 | Task 15 ADMITTED test contradicts its downgrade rule | **VERIFIED TRUE** | BLOCKING | `BASE` had no `method`; `_downgrade_predicate` adds `EXACTNESS_WITHOUT_DETERMINISTIC_METHOD` for `source_pts` without method → disposition DOWNGRADED, test asserted ADMITTED | ADMITTED test now supplies a recorded deterministic `method`; a separate downgrade test retains the rule unweakened |
| F2 | Task 15 output ≠ Appendix A.1 required fields | **VERIFIED TRUE** | BLOCKING | `validate_candidate` produced only `binding_eligible` + `observation_group_key`; A.1 requires 16 fields incl. `interval_id`, `refinement_eligibility`, `uncertainty`, `assertion_status` | Reject predicate now requires `interval_id`/`assertion_id`/`assertion_status`/`refinement_eligibility`; record preserves the full claim and derives exactly two fields; new completeness test; A.1 ↔ Task 15 ↔ Task 26 aligned |
| F3 | `options_considered` type mismatch (object vs `["keep"]`) | **VERIFIED TRUE** | MATERIAL | A.4 said `items: object`; Task 20 used string list | Frozen to `array[string]` in A.4, Task 20, Task 26 check |
| F4 | Task 22 blocks the required M3 synthetic chain | **VERIFIED TRUE** | BLOCKING | Task 22 raised unless `decision.real_authority_eligible`; Task 36 pins a `SYNTHETIC_FIXTURE` decision → unreachable | Two-track rule: REAL plans require a real eligible human decision; `plan_scope="SYNTHETIC_FIXTURE"` may pin only a fixture-scoped `SYNTHETIC_HUMAN`, and is structurally barred via `real_authority_eligible`/`export_eligible` = False; A.6 updated |
| F5 | Task 36 pins `decision.decision_id` not the record | **VERIFIED TRUE** | BLOCKING | `pinned_decisions={...: decision.decision_id}` | Task 36 now pins the `EditorialDecision` object; Task 22 enforcement left intact |
| F6 | Task 36 bypasses the independent verifier | **VERIFIED TRUE** | BLOCKING | `build_verifier_attestation(..., agreement="AGREE")` caller-supplied | Task 36 generates container bytes, measures them, calls `run_verification(...)`, and consumes its COMPUTED attestation. **Generation 2 additionally closed the consumer side:** `gate3.evidence.is_verifier_produced` requires the full verifier-computed provenance shape (so a two-key `{"agreement": ..., "independent_of_producer": ...}` dict is rejected), and Task 19's caller-supplied `build_verifier_attestation` was **retired entirely** — the sole verifier-attestation constructor is `build_verifier_attestation_from_re_derivation` (Task 30) |
| F7 | A.10 missing frozen `verifier_attempt_id` | **VERIFIED TRUE** | MATERIAL | A.10 required list lacked it | `verifier_attempt_id` and `named_input_digest` added to required + properties |
| F8 | A.3 C2 machine-readable shape too weak | **VERIFIED TRUE** | MATERIAL | `method_kind`/`replay_availability` present but optional | Both added to `required`; `method_kind` const `deterministic` for the Gate-3-emitted C2; verification remains separately mandatory |
| F9 | A.8 omits canonical Derived-Artifact provenance | **VERIFIED TRUE** | MATERIAL | required list had no digest/type/parents/producer/retention/availability | A.8 requires `artifact_type`,`digest`,`parents`,`producer_attempt_id`,`retention`,`availability`; Task 12 `MappingArtifact` carries them as required fields; `missing_provenance()` helper added |
| F10 | QC schema does not structurally gate technical PASS | **VERIFIED TRUE** | MATERIAL | `verifier_attestation_ref` optional | **Generation 2 replaced the decorative `g3_pass_requires` prose-const with a real JSON-Schema `allOf`/`if`/`then` conditional** requiring `verifier_attestation_ref` when `qc_scope=technical ∧ edit_qc_status=PASS`, asserted by a test. Runtime and schema were aligned: `QCReport` now carries the A.9 `verifier_attestation_ref` (DERIVED from the attestation, never asserted) and emits the exact A.9 key set via `to_record()`; `status` is `BLOCKED` without a verifier-produced attestation |
| F11 | ISO-BMFF sample-count/PTS model inconsistent | **VERIFIED TRUE** | BLOCKING | `cfr_4s_shape` had 7 `stts` deltas but Task 31 expected 8 PTS | Recipes now declare `pts_ticks` + an explicit `tail_duration_ticks`; `sample_deltas_from_pts` derives the table (n samples); the parser returns one PTS per sample (8 for the control) and reports the tail separately. Verified by direct computation: `pts == (0,13,25,38,50,63,75,88)`, measured span `88/7` |
| F12 | Revision fixture wired to the wrong recipe | **VERIFIED TRUE** | MATERIAL | catalog + Task 33 used `cfr_30000_1001` | Both now use the dedicated `revision_reencode` recipe; the test asserts same intended timing and different bytes |
| F13 | Task 34 reads fields the generator does not produce | **VERIFIED TRUE** | BLOCKING | read `out["presentation_origin_ticks"]`, `out["pts_ticks"]`, `out["time_base"]` | Task 34 uses `generate_fixture` → `parse_iso_bmff_timing` and asserts from measured bytes. **Generation 2 removed the remaining timing values from the generator's return** (`media_timescale`, `sample_count`, `media_time_offset` are gone; the key set is exactly `{fixture, path, sha256, container_sha256_of_stts, byte_count}`), locked by a test, so R-11 is now literally true rather than overstated. The Task 28 catalog oracles were retargeted from the non-existent `presentation_origin_ticks`/`time_base` keys to measured keys and are now checked against the bytes |
| F14 | Discriminating VFR not bound to real bytes | **VERIFIED TRUE** | BLOCKING | hand-built in-memory `PtsTable` | Task 32 now generates the `vfr_nonuniform` container and measures it; the naive ordinal is shown to be out of range against the measured sequence |
| F15 | Synthetic render round trip emits no artifact | **VERIFIED TRUE** | MATERIAL | returned only `rendered_frame_count`, `mapping`, `segments` | A narrow deterministic render artifact is now emitted with id/type/digest/byte_count/parents/producer attempt/mapping ref/`rendered_output` identity/synthetic scope, and asserted by a test |
| F16 | Receipt accepts a fabricated attestation dict | **VERIFIED TRUE** | BLOCKING | test set `m3_would_be_claimable` True from a caller dict | Receipt now requires verifier-linked evidence plus entry-point distinctness; negative tests added.
| F17 | Task 38 nested-lease collision | **VERIFIED TRUE** | BLOCKING | excluded only `test_suite_budget.py`; `test_lease` acquired its own lease inside the parent | Lease self-tests now run BEFORE the parent lease as verification step A; the leased suite (step B) excludes `test_suite_budget.py` **and** `test_lease.py` |
| F18 | Task 38 disk ceiling does not observe generated media | **VERIFIED TRUE** | BLOCKING | `watched_dir=d` (the evidence temp dir), children used their own temp dirs | One explicit `GATE3_ARTIFACT_ROOT` is created and watched; the lease samples that root during the run. **Generation 2 made the variable actually read**: `gate3.fixturegen.scratch_dir()` routes every synthetic-media and evidence scratch directory under the declared root (and deliberately does NOT clean up there, so the lease measures CUMULATIVE disk), and the M3 modules (Tasks 28, 30–34, 36, 37) now use it instead of private temp dirs |
| F19 | Task 38 timeout is not a cumulative budget | **VERIFIED TRUE** | BLOCKING | fresh `timeout=300` per subprocess | Cumulative deadline: `remaining = 300 − elapsed_since_acquire` bounds each child; `TimeoutExpired` is caught, `WALL_CLOCK_EXCEEDED` recorded, and the suite stops without erasing negative evidence |

**Generation 4 (current):** the receipt takes PATHS to PERSISTED evidence and OPENS them; it no
longer accepts a caller-supplied attestation object OR verifier summary scalars, and the resource
verdict is read from the persisted lease evidence rather than hard-coded. See the F16/M-1 rows for
the superseded shapes. `scripts/make-gate3-receipt.py` (Task 37) runs `generate_fixture` → `parse_iso_bmff_timing` → `refine` → `run_verification` → `build_receipt` on real generated bytes. **Generation 3 closed the residual scalar hole (M-1): `build_receipt` no longer ACCEPTS `verifier_agreement`/`verifier_independent`/`verifier_attestation_id`/`verifier_entry_point_id`/`named_input_digest` at all — it takes the verifier-produced `verifier_attestation` RECORD, validates it with `is_verifier_produced`, and DERIVES every persisted verifier field from it.** Passing the old scalars is now a `TypeError`, and a receipt exposes `m3_blocked_by` naming the first failing gate |

**Controller Rulings added by this repair**

- **R-8.** *Task 15's ADMITTED test was unsatisfiable as written.* Basis: the downgrade rule is required by
  the approved spec (exactness without a recorded deterministic method must not be treated as refinement).
  Ruling: fix the **test input**, never the rule. Cost if wrong: weakening the rule would let a
  model-declared `source_pts` enter as if it were deterministic.
- **R-9.** *Two-track plan authority.* Basis: spec §14 permits synthetic human principals for **structural**
  chain testing while barring real authority; Task 22's single rule made the required M3 chain impossible.
  Ruling: add `plan_scope`, keep the real-authority requirement for REAL plans. Cost if wrong: a fixture
  plan could be mistaken for real editorial authority — mitigated by `real_authority_eligible` and
  `export_eligible` both being False and by the fixture attestation.
- **R-10.** *`stts` sample count equals the presentation PTS count, with the final duration as the tail.*
  Basis: approved T1/T5 tail semantics plus the T7 `cfr_4s` precedent (`88/7`). Ruling: derive `stts` from
  consecutive PTS differences plus one explicit tail duration; the parser emits one PTS per sample and
  reports the tail separately. **Generation 2 added the T1 container facts the tail derivation consumes**:
  `parse_iso_bmff_timing` now reports `nb_frames`, `duration_ts` (the DECLARED `mdhd` duration), the
  stts-derived duration, and a `duration_consistency` verdict that is `MISMATCH` — reported, never silently
  accepted — when the two disagree. Cost if wrong: an off-by-one frame at every tail, a phantom PTS, or a
  tail boundary derived from facts that contradict the enumerated sequence.
- **R-11.** *The generator exposes byte identity only; all timing claims are measured.* Basis: spec §20
  requires measurement against named bytes. Ruling: `generate_fixture` returns exactly
  `{fixture, path, sha256, container_sha256_of_stts, byte_count}` and NO timing value; the return key set is
  asserted by a test, and `parse_iso_bmff_timing` is the sole source of timing claims. Cost if wrong:
  circular "measurement" of an authored field, which is exactly what F13/F14 exposed.
- **R-12.** *Verifier independence and receipt authority are computed, never supplied.* Basis: spec §11 and
  the "self-declared determinism is insufficient" invariant. Ruling: `run_verification` computes
  `agreement` and `independent_of_producer`; the receipt consumes verifier-linked evidence only; and
  `gate3.evidence.is_verifier_produced` is the single consumer-side gate requiring the FULL provenance shape
  (every field in `VERIFIER_PROVENANCE_FIELDS`, a non-empty `observations` list, and a verifier entry point
  distinct from every producing entry point). There is deliberately **no** caller-facing verifier-attestation
  constructor. Cost if wrong: the gate's central independence property would be asserted rather than
  evidenced.
- **R-13.** *Lease self-tests are separated from the leased mandatory suite.* Basis: the owner's
  concurrency-1 lease. Ruling: `test_lease` runs before the parent lease; the leased run excludes it and
  the budget module. Cost if wrong: either a nested-lease failure that hides the real suite, or a suite that
  silently excludes coverage. Both are guarded by an explicit exclusion assertion.
- **R-14.** *One explicit synthetic-artifact root, one cumulative budget.* Basis: the owner's 300 s / 256 MiB
  ceilings are for the COMPLETE serial suite. Ruling: children share `GATE3_ARTIFACT_ROOT` through
  `gate3.fixturegen.scratch_dir()`, watched by the lease; each child is bounded by the remaining cumulative
  time. Cost if wrong: the ceiling would measure the wrong footprint or a per-child timeout would mask a
  total overrun.

### Generation 2 — compact independent review of the repaired plan

Per the handoff's §8 review strategy, the repaired plan was NOT re-dispatched in full. A COMPACT review
package (the remediation diff plus the producer→consumer seams) was reviewed ONCE by a fresh, independent,
**read-only** separate-context reviewer. The reviewer returned **`NEEDS_CORRECTION`** with 9 blocking and 7
material findings. All were re-verified by the root controller against the plan text before any edit; none
was accepted on the reviewer's word alone. Three were already fixed by the earlier remediation commits
(Task 37's removed-kwarg call sites; the past-EOF assertion; the `plan_scope` propagation).

**Generation-2 blocking findings and disposition**

| # | Finding | Disposition |
| --- | --- | --- |
| 1, 4, 9 | Already repaired by `117fb18` / `0b81879` / `46dc081` | **CONFIRMED FIXED** before Generation 2 began |
| 2 | Task 37 still passed the removed `verifier_attestation=` kwarg → `TypeError` | Migrated to `verifier_report_ref` / `verifier_attestation_id` / `verifier_entry_point_id` / `named_input_digest` / `verifier_agreement` / `verifier_independent` |
| 3 | `may_consume_for_pass` returned `True` for a two-key self-declared agreement dict, while Task 36 asserted `False` for the same input; Task 19's builder accepted caller `agreement=` and hard-coded independence | **FIXED** — `is_verifier_produced` full-shape gate; Task 18 tests realigned; Task 24 consumes the gate; Task 19's caller-facing builder **retired**; regression guard asserts no public builder takes `agreement=` |
| 5 | Task 32 asserted a past-EOF `first_at_or_after` result | **FIXED** — `PtsTable.covering_tick` added; the assertion now targets `covering_tick(500) == 280` |
| 6 | `300 - lease.observed_wall_clock_seconds` was `300 - None`; early break left `resource_failure=None`; un-run modules were erased | **FIXED** — `Lease.elapsed_seconds` (valid while held), `mark_resource_failure()`, and break-path recording |
| 7 | `GATE3_ARTIFACT_ROOT` was set but read nowhere; M3 tests used private temp dirs | **FIXED** — `scratch_dir()` reads the root; Tasks 28, 30–34, 36, 37 route scratch through it |
| 8 | `refine()` emitted neither `method_kind` nor `replay_availability` although A.3 requires both | **FIXED** — `refine()` now emits both |

**Generation-2 material findings and disposition** (all repaired in the same bounded generation)

`verifier_attestation` dict vs the A.9 `verifier_attestation_ref` string → aligned, with the ref DERIVED;
A.9's prose `g3_pass_requires` const → a real JSON-Schema conditional; the token allowlist in the Task 26
test → a declared canonical/Gate-3-local/cross-gate registry plus a canonical-non-extension test (all 12
bodies verified token-clean by simulation); the receipt→verifier wiring gap → `scripts/make-gate3-receipt.py`;
the generator's residual timing side-fields → removed and locked by a test; the missing `duration_ts`
consistency check and `end_is_stream_tail` wiring → measured `nb_frames`/`duration_ts` plus
`duration_consistency`, and a T1 tail-derivation test; A.1's missing `stream_index` and unconditionally
optional `time_base_or_rate` → `stream_index` required and both conditional requirements expressed per
`CANONICAL_CONTRACTS.md` section 4; Appendix C's stale counts and its unconditional "no forward reference"
claim → corrected, with the single real ordering violation recorded as **R-15**.

**A reader must not conclude that the flow was "reviewer → patch → reviewer" repeated without bound.** It
was: (1) origin plan → F1–F19 adjudication and in-place repair; (2) ONE compact independent review of the
repaired plan; (3) ONE bounded remediation generation, recorded here; (4) ONE scoped re-review.

### Generation 3 — scoped independent re-review and its remediation

The Generation-2 remediation was re-reviewed by a single fresh, independent, strictly read-only reviewer
against the frozen revision `2f2200a857f1bc10182ff26e7333c8b076179d39`, with a scoped mandate: re-verify the
prior blocking and material findings and scan for self-contradiction, stale references, unparseable JSON and
stale test counts.

Verdict: **`NEEDS_CORRECTION`**. All twelve scoped findings were adjudicated **CLOSED** on the reviewer's
evidence (it independently recomputed the token registry — 74 distinct tokens, 0 failures — the twelve
`required` key sets, the T1 tail arithmetic, the `classify_vfr`/`refine` call-site counts, and the twelve
generator return keys). It also found **two defects introduced by the Generation-2 remediation itself**,
two pre-existing defects that had never been reported, and six material issues. Those are the reason this
generation exists; **no finding was dismissed.**

| # | Generation-3 finding | Disposition |
| --- | --- | --- |
| N-1 | The Generation-2 `scratch_dir` interface line landed INSIDE `fixturegen.py`'s body, so Task 27's implementation block was not valid Python (`SyntaxError: expected ':'`) | **FIXED** — stray duplicate signature deleted; the interface line now lives in §2 under `# fixturegen.py` |
| N-2 | Task 28's `test_catalog.py` imported `gate3.container` at module scope, but `container.py` is created by Task 31. Task 28 is M2 and precedes Task 31, and Task 29's M2 exit run includes it — so the documented RED was unreachable and **M2 could never certify** | **FIXED** — Task 28 is now M2-self-contained (imports only `gate3.fixturegen`); the measured-oracle verification MOVED into Task 31, where the measurement exists |
| N-3 | Task 32's `setUp` called `generate_fixture(..., tmp.name, ...)` although the Generation-2 edit binds `d`, not `tmp` (`NameError`) | **FIXED** — `tmp.name` → `d` |
| N-4 | `render_adapter.py` called `hashlib.sha256(...)` without importing `hashlib` (`NameError`), breaking all Task 35 tests and the Task 36 chain | **FIXED** — `import hashlib` added |
| M-1 | `build_receipt` still ACCEPTED caller-supplied verifier summary scalars, so `m3_would_be_claimable` could be `True` from literals alone — the same fabricated-evidence acceptance as F16, surviving at the receipt layer | **FIXED** — `build_receipt` takes the verifier-produced `verifier_attestation` record, validates it with `is_verifier_produced`, derives every persisted verifier field from it, and reports `m3_blocked_by`; the old scalars now raise `TypeError` |
| M-2 | A.10 requires `observed_result`, but the only legitimate constructor never emitted it, so a real attestation could not satisfy its own normative schema | **FIXED** — the re-derivation builder emits `observed_result` |
| M-3 | A.3 typed `frame_ordinal_basis` as a non-nullable object, but `refine()` emits `None` for `source_pts` records — the primary binding case | **FIXED** — the property is `["object","null"]` |
| M-4 | Task 27's own test module wrote five fixtures to private temp dirs, so those bytes bypassed the watched root and the cumulative-disk observation was partial | **FIXED** — routed through `scratch_dir` |
| M-5 | A.1 lacked `origin_description`, `evidence_assertion_refs` and `producer_attempt_id` entirely, so a `CANONICAL_CONTRACTS.md` §4-conforming envelope could not validate | **FIXED** — all three added to `properties` and `required`, with A.13's expected set and Task 15's test updated |
| M-6 | Appendix C's producer→consumer lists and shared-files row were inaccurate | **FIXED** — recomputed and restated |
| S-1 | §6.2's M11 claimed four production deliverables including `contract_guard.py` (never created) | **FIXED** — `contract_guard.py` removed from §1 and M11; M11 now distinguishes the two real deliverables (Tasks 31, 38) from the guard/budget tasks whose deliverable is a test module |
| S-2 | §6.2/R-7 claimed Tasks 32/33/34 Step 2 state a capability-absence RED, while the actual text claimed a production RED that cannot occur | **FIXED** — all three now state the honest capability-absence check |
| S-3 | Appendix D claimed the receipt was exercised "instead of hand-written literals" while Task 37's positive test used only literals | **FIXED** by M-1: the unit test now supplies a full verifier-provenance record and the end-to-end path supplies the real one |
| S-4 | Appendix C asserted "no task references a symbol created later" while Task 28 did | **FIXED** by N-2, and the M2 self-containment rule is now stated in Appendix C |
| S-5 | `src/gate3/contract_guard.py` declared in the §1 file map but never created | **FIXED** — removed from the file map |
| S-6 | Task 37's receipt script recorded `unittest discover -s tests/gate3`, which ruling R-3 forbids | **FIXED** — the suite command is an explicit argument, and Task 38 creates `scripts/run-gate3-suite.sh` as the authoritative runner and regenerates the receipt with it |
| S-7 | Task 38 appended to Task 29's test module while its `Files:` line did not say so | **FIXED** — the N10 hygiene guard moved into Task 29's own module; Task 38 now creates `scripts/run-gate3-suite.sh` instead |
| S-8 | Task 38's unconditional ceiling assertion contradicted its own breach branch | **FIXED** — the breach branch now records the failure and calls `self.fail(...)`; the ceiling assertion is only reached when there was no breach |
| stale refs | Duplicate `build_fixture_attestation` in §2; `MappingArtifact`/`EditPlanRevision` shown under `# lease.py`; `container.py`/`fixturegen.py` symbols shown under `# verify.py`; `Lease` missing `elapsed_seconds`/`mark_resource_failure` in §2 | **FIXED** — §2 rewritten with correct module groupings, the duplicate removed, and the missing members listed |
| counts | Task 38 claimed 5 tests for a 4-test module; Task 29's claim went stale after the N10 guard moved into it | **FIXED** — all per-task counts re-scanned so that claimed ≥ written holds for all 38 tasks |

**Why the flow stopped here rather than continuing.** `AGENTS.md` bounds convergence: the default maximum is
**two remediation generations after the first discovery wave**, and the compact review was the discovery
wave. Generation 2 was the first; **this is the second and final**. A further independent certification pass
is run against the remediated revision; if it still returns blocking findings, the correct terminal state is
`GOAL_NEEDS_WORK` with the residual blockers recorded verbatim — **not** a third silent remediation, and
**not** a waiver of independent review. The bind of `G3_PLAN_EXECUTION_SHA` and the start of SDD are
conditional on that certification passing; they are not unconditional consequences of this remediation.

**No finding required a new architecture or specification decision, so execution is not blocked on
`GOAL_NEEDS_ARCHITECTURE_REVIEW`.**
