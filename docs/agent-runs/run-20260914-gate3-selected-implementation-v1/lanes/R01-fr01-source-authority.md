# Lane R01-fr01-source-authority

## 1. Lane identity

| Field | Value |
| --- | --- |
| Run ID | `run-20260914-gate3-selected-implementation-v1` |
| Lane ID | `R01-fr01-source-authority` |
| Kind | RED (tests only) |
| Base SHA | `1ef3d1c81d42cb9a1600b5b77bac6c758be12331` |
| Branch | `red/R01-fr01-source-authority` |
| Worktree | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate3-selected-v1/lanes/R01-fr01-source-authority` |
| Head SHA after commit | The lane head is the single commit containing this memo, parent `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`, subject `test(gate3): add FR-01 RED for named-byte-bound C2 source authority`. No self-referential SHA is claimed; resolve with `git rev-parse HEAD` on branch `red/R01-fr01-source-authority`. |
| Mode | Tests-only RED. Wrote exactly two files (§7). No production, schema, fixture or root-reserved test edit; no delegation; no network. |

## 2. Scope and question answered

Assigned: author the FR-01 RED module proving that forged caller inputs (PTS table, digest,
stream index) against real named bytes cannot reach binding-eligible C2 source authority, that
an honest digest paired with a forged table still cannot bind (digest-only binding is
insufficient), and that honest byte-derived derivation still can (positive control). I authored
`tests/gate3/test_fr01_source_authority.py` with 6 tests, verified 5 fail at the base SHA for the
intended authority reason and 1 (the positive control) already passes, and verified the
pre-existing suite is unaffected. I did **not** touch production code, schemas, fixtures or
root-reserved `tests/gate3/test_*.py` modules (R-02.c / ledger D2); the caller updates FR-01
GREEN needs are raised in §10 for the root to apply.

## 3. Authority read

Read in the mandated order:

1. `AGENTS.md` (root), `src/gate3/AGENTS.md`, `tests/gate3/AGENTS.md`;
2. `docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` — whole file;
3. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/CHILD_LANE_CONTRACT.md` — whole file;
4. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/L01-temporal-source-authority.md` — whole file (§4.1 and §6 FR-01 designs used directly);
5. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/root/R-02-cross-fr-rulings.md` — R-02.c, R-02.f.

Binding acceptance sentences, VERBATIM from
`docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md` §4 FR-01 (L55–58), at base
`1ef3d1c81d42cb9a1600b5b77bac6c758be12331`:

> **Severity:** BLOCKER
> **Affected:** `src/gate3/refinement.py`, `src/gate3/container.py`, `src/gate3/pts.py`, `src/gate3/evidence.py`, `src/gate3/verify.py`, refinement schema/tests.
> **Required result:** binding-eligible C2 source coordinates/digest/stream derive from named bytes or a verified persisted measurement artifact. Caller-provided tables alone cannot create authority.
> **Acceptance:** forged table/digest/stream against named bytes cannot bind; honest derivation can.

Frozen invariants in scope (contract §2, same SHA): T2 `source_frame` = 0-based retained
presentation-order ordinal, duplicates retained (L22); T8 DTS evidence with B-frames or
PTS!=DTS (L28). §3 evidence classes (L44–48): `MEASURED` is an evidence class, `NOT_OBSERVED`
is a state marker. §8 test discipline (L189–196): every behavior-changing repair begins with
an authority-derived failing test; RED evidence must record test name/command, exact base SHA,
expected failure and observed failure reason.

R-02.c binding paragraph (same SHA, L80–102): FR-01's lane owns `src/gate3/refinement.py` **and**
the caller updates required by its own contract change, but pre-existing `tests/gate3/test_*.py`
modules are root-reserved, so FR-01 "raises each required caller change to the root with the exact
intended edit". This lane therefore edits no legacy test module.

## 4. Observed facts

All commands run from `<worktree>` with `PYTHONPATH=src`. SHA `1ef3d1c`.

**F1 — pre-fix baseline is green (79 tests).** With the FR-01 module temporarily moved aside:

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 79 tests in 0.080s
OK (skipped=1)
```

This matches L01's independently recorded baseline (`Ran 79 tests ... OK (skipped=1)`), so the
failures below are a genuine authority gap, not a broken baseline.

**F2 — `refine()` never reads the named bytes on the non-tail path.** `src/gate3/refinement.py:36-63`:
`container_path` appears only at L49 inside the tail branch; the non-tail path writes
`"source_content_digest": source_content_digest` (L56) and `"stream_index": stream_index` (L56)
straight from caller arguments, and unconditionally emits `"evidence_class":"MEASURED"` (L56) and
`"produced_by_gate3_refinement_attempt":True` (L63). The `refinement_id` digest at L54 is a hash
of `attempt_id/source_revision_id/stream_index/start/end/time_domain` — not of the bytes.

**F3 — binding predicates consult only self-declared fields.**
`src/gate3/refinement.py:65-69` `is_binding_eligible()` checks `produced_by_gate3_refinement_attempt`,
`evidence_class=="MEASURED"`, `time_domain`, and tail/retention flags.
`src/gate3/evidence.py:18` `may_consume_for_binding(r)` checks the same flags and nothing else.
Neither takes the container path or any measured artifact, so neither can compare anything to the
named bytes.

**F4 — the only byte cross-check is downstream and optional.** `src/gate3/verify.py:12-13`
compares `refinement["source_content_digest"]`/`stream_index` to the re-measured container, but
`run_verification` is a separate explicit call (`tests/gate3/test_verify.py:11`), and until it runs
the record already holds binding authority (`evidence.py:18`).

**F5 — named-byte facts used by the RED.** Recipe `cfr_4s_shape`
(`src/gate3/fixturegen.py:44`) with bytes built by `build_mp4` (L37-42) measures
`pts_ticks=(0,13,25,38,50,63,75,88)`, `media_timescale=25`, `nb_frames=8`, one timing-bearing
`trak` (`stream_index=0`, `stream_count=1`), and `source_bytes_sha256=56ab06f3…fef88a`
(observed from the test's own `parse_iso_bmff_timing` assertions, which pass).

**F6 — observed RED failure text.** Command:

```
$ PYTHONPATH=src python3 -m unittest tests.gate3.test_fr01_source_authority -v
```

Result: `Ran 6 tests in 0.004s` / `FAILED (failures=5)`. Verbatim first-assertion messages:

- `test_forged_caller_pts_table_against_named_bytes_cannot_bind`:
  `AssertionError: True is not false : forged caller PTS table (0,7,14,21,28) against named bytes enumerating (0,13,25,38,50,63,75,88) produced a binding-eligible C2 source authority record: {... 'source_content_digest': '56ab06f32f6975e7d2a2776b6fdf8c300377a63deea9fc87f66a336977fef88a', 'stream_index': 0, 'evidence_class': 'MEASURED', 'time_domain': 'source_pts', 'start_ticks': 0, 'end_ticks': 28, ...}`
- `test_forged_source_content_digest_against_named_bytes_cannot_bind`:
  `AssertionError: True is not false : forged source_content_digest 'f'*64 against real named bytes produced a binding-eligible C2 source authority record: {... 'source_content_digest': 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff', 'stream_index': 0, 'evidence_class': 'MEASURED', ... 'start_ticks': 0, 'end_ticks': 63, ...}`
- `test_forged_stream_index_against_named_bytes_cannot_bind`:
  `AssertionError: True is not false : forged stream_index=7 against a container with exactly one timing trak produced a binding-eligible C2 source authority record: {... 'source_content_digest': '56ab06f3…fef88a', 'stream_index': 7, 'evidence_class': 'MEASURED', ...}`
- `test_honest_digest_with_forged_pts_table_cannot_bind`:
  `AssertionError: True is not false : honest named-byte digest paired with a forged PTS table (0,7,14,21,28) produced a binding-eligible C2 source authority record: {... 'source_content_digest': '56ab06f3…fef88a', 'stream_index': 0, 'evidence_class': 'MEASURED', 'start_ticks': 0, 'end_ticks': 28, ...}`
- `test_caller_table_without_any_named_byte_artifact_cannot_bind`:
  `AssertionError: True is not false : caller-authored table/digest/stream with no named bytes or persisted measurement artifact produced a binding-eligible C2 source authority record: {... 'source_content_digest': 'ffff…ffff', 'evidence_class': 'MEASURED', ...}`
- `test_honest_byte_derived_derivation_can_bind`: `... ok` (positive control, see §6).

**F7 — full-suite impact is confined to the new module.** With the module present:

```
$ PYTHONPATH=src python3 -m unittest discover -s tests/gate3 -p 'test_*.py'
Ran 85 tests in 0.094s
FAILED (failures=5, skipped=1)
```

79 pre-existing tests + 6 new = 85; the 5 failures are exactly the 5 new RED tests, so no
pre-existing test changed state.

**F8 — FR-01 `refine()` call sites.** `grep -rn "refine(" src scripts tests --include=*.py`:

| Call site | Has container bytes at hand? |
| --- | --- |
| `tests/gate3/test_refinement.py:9` (`test_binding`) | no — table and digest are literals (`source_content_digest='d'`) |
| `tests/gate3/test_refinement.py:10,12` | blocked-path tests; only guard ordering matters |
| `tests/gate3/test_verify.py:11` | yes — `o['path']` |
| `tests/gate3/test_receipt.py:14` | yes — `c['path']` |
| `tests/gate3/test_m3_end_to_end.py:14` | yes — `o['path']` |
| `scripts/make-gate3-receipt.py:19` | yes — `c['path']` |

## 5. Analysis

OBSERVED (a fact from §4) versus INFER (labelled).

1. **FR-01-RED-1 / OBSERVED (F2, F3, F6).** A caller-authored PTS table whose ticks the named
   bytes never enumerate (`(0,7,14,21,28)` vs measured `(0,13,25,38,50,63,75,88)`) yields
   `is_binding_eligible=True` and `may_consume_for_binding=True` with `evidence_class='MEASURED'`.
   Authority is created by the caller table alone.
2. **FR-01-RED-2 / OBSERVED (F6).** A caller-declared `source_content_digest='f'*64` against real
   named bytes whose actual digest is `56ab06f3…fef88a` yields a binding-eligible `MEASURED`
   record. The digest is not compared to the bytes anywhere on the construction path.
3. **FR-01-RED-3 / OBSERVED (F6).** `stream_index=7` against a container with exactly one
   timing-bearing `trak` (`stream_count=1`) yields a binding-eligible `MEASURED` record.
   `refinement.py:41` only rejects non-int/bool/negative values.
4. **FR-01-RED-4 / OBSERVED (F6).** The discriminating case: the **honest** digest of the named
   bytes paired with the forged PTS table still yields a binding-eligible `MEASURED` record. A fix
   that adds only `declared_digest == measured_digest` would still admit this record, so a
   digest-only binding change is provably insufficient evidence for the acceptance clause
   "forged table … cannot bind".
5. **FR-01-RED-5 / OBSERVED (F6).** With no `container_path` and no measurement artifact at all,
   a caller table plus forged digest still yields binding eligibility — the literal
   "Caller-provided tables alone cannot create authority" violation.
6. **Positive control / OBSERVED (F6).** Honest byte-derived derivation (real measured table, real
   measured digest, measured `stream_index`, real `container_path`) is non-blocked,
   `evidence_class='MEASURED'`, `is_binding_eligible=True`, `may_consume_for_binding=True` and
   **passes at the base SHA**. It is the anti-over-rejection oracle required by the acceptance
   clause "honest derivation can".
7. **INFER (from F2/F3/F4).** The likely minimal GREEN is to make the construction path derive or
   validate `(stream_index, PTS enumeration, digest)` against the named bytes (or a verified
   persisted measurement artifact) before the record can report binding authority. My RED
   assertions deliberately do not name a private helper, a new record field, or a specific
   blocker string, so any correct implementation shape satisfies them: they assert only the
   authority outcome (`is_binding_eligible` / `may_consume_for_binding` false for forged input,
   true for honest input).
8. **INFER (from F8).** If GREEN makes `container_path` (or a persisted measurement artifact)
   mandatory outside the tail path, the four call sites that already hold `o['path']`/`c['path']`
   are mechanical updates; `tests/gate3/test_refinement.py:9` is the one that cannot be updated
   mechanically, because it supplies no bytes and asserts `is_binding_eligible` is True. This is
   the §10 caller-update list. It also shows the fix must retain the "verified persisted
   measurement artifact" branch of the required result, otherwise `test_binding` cannot be kept
   green without weakening it (which is forbidden).

## 6. Deliverable detail — RED designs and observed failures

File: `tests/gate3/test_fr01_source_authority.py` (new, 6 tests). Common setup: recipe
`cfr_4s_shape` generated into a `scratch_dir` per test; `parse_iso_bmff_timing` is asserted to
measure `REAL_PTS=(0,13,25,38,50,63,75,88)`, digest `56ab06f3…fef88a`, `stream_index=0`,
`stream_count=1`. `FORGED_PTS=(0,7,14,21,28)`, `FORGED_DIGEST='f'*64`,
`FORGED_STREAM_INDEX=7`. Shared assertion helper `assert_cannot_bind(record, what)` asserts
BOTH `is_binding_eligible(record) is False` AND `may_consume_for_binding(record) is False`, so a
record cannot hold authority at either the refinement or the consumption gate.

| # | Test name | Exact setup | Assertion | Observed at `1ef3d1c` |
| --- | --- | --- | --- | --- |
| 1 | `test_forged_caller_pts_table_against_named_bytes_cannot_bind` | real bytes; `PtsTable(TimeBase(1,25),(0,7,14,21,28))`; request `(0,28)`; honest digest; `stream_index=0` | `is_binding_eligible` False and `may_consume_for_binding` False | `FAIL` — `True is not false : forged caller PTS table (0,7,14,21,28) … produced a binding-eligible C2 source authority record` (F6) |
| 2 | `test_forged_source_content_digest_against_named_bytes_cannot_bind` | real bytes; measured table; request `(0,63)`; `source_content_digest='f'*64`; `stream_index=0` | same | `FAIL` — `True is not false : forged source_content_digest 'f'*64 against real named bytes …` |
| 3 | `test_forged_stream_index_against_named_bytes_cannot_bind` | real bytes; measured table; request `(0,63)`; honest digest; `stream_index=7` | same | `FAIL` — `True is not false : forged stream_index=7 against a container with exactly one timing trak …` |
| 4 | `test_honest_digest_with_forged_pts_table_cannot_bind` | real bytes + real `container_path`; forged `PtsTable(TimeBase(1,25),(0,7,14,21,28))`; request `(0,28)`; **honest** digest; `stream_index=0` | same | `FAIL` — `True is not false : honest named-byte digest paired with a forged PTS table (0,7,14,21,28) …` |
| 5 | `test_caller_table_without_any_named_byte_artifact_cannot_bind` | forged table; request `(0,28)`; forged digest; `stream_index=0`; **no** `container_path`, no artifact | same | `FAIL` — `True is not false : caller-authored table/digest/stream with no named bytes or persisted measurement artifact …` |
| 6 | `test_honest_byte_derived_derivation_can_bind` (positive control / anti-over-rejection oracle) | real bytes + real `container_path`; measured table; request `(0,63)`; measured digest; measured `stream_index=0` | no `blocked` key; `evidence_class=='MEASURED'`; `is_binding_eligible` True; `may_consume_for_binding` True | `ok` — **`ALREADY_PASSES`** |

**RED count: 5 RED cases proven failing (tests 1–5), 1 `ALREADY_PASSES` (test 6, intentional
positive control).** No test was skipped, xfailed, or weakened. Focused result:
`Ran 6 tests in 0.004s` / `FAILED (failures=5)`; full suite:
`Ran 85 tests in 0.094s` / `FAILED (failures=5, skipped=1)` — the 5 failures are exactly the new
RED cases.

## 7. Owned paths actually changed

Exactly the two assigned writable paths, nothing else:

1. `tests/gate3/test_fr01_source_authority.py` (created)
2. `docs/agent-runs/run-20260914-gate3-selected-implementation-v1/lanes/R01-fr01-source-authority.md` (this memo, created)

`git status --porcelain` before staging showed only the new test module as untracked; no tracked
file was modified.

## 8. Candidate-B mapping

Not exercised by this lane's bytes. L01 §8 recorded that B's contribution for FR-01 is
posture/tests only (ADAPT fail-closed semantics into A's canonical path; B's parallel B2 path
REJECT; B matrices TEST_ONLY), and `git diff 50fa5834 5a983d14 -- src/gate3 tests/gate3 schemas/gate3`
is empty per R-02.e, so no B source is present in this worktree. My RED asserts A-native authority
outcomes only and does not introduce a second authority path.

## 9. Risks / NOT_OBSERVED

- **NOT_OBSERVED**: real/protected archive media, FFmpeg/ffprobe oracle comparison, provider/model
  execution, target-Mac runtime, production export. This lane used only the in-repo deterministic
  synthetic fixture generator, offline.
- **NOT_OBSERVED**: the GREEN implementation shape. Tests 1–5 accept either "`refine()` returns a
  blocked record" or "returns a record that is not binding-eligible/consumable"; both satisfy the
  acceptance clause. The GREEN lane's chosen blocker string is not asserted.
- **RISK (raised, not resolved)**: `tests/gate3/test_refinement.py:9` (`test_binding`) is
  root-reserved and asserts a binding-eligible record from a caller-supplied table
  (`source_content_digest='d'`) with no container path. If GREEN makes named-byte binding
  mandatory with no artifact branch, that legacy test breaks. Per the required result's
  "or a verified persisted measurement artifact" clause and §10(c), GREEN should keep a valid
  artifact-based path so `test_binding` can be updated minimally rather than weakened. This lane
  did not edit it (R-02.c).
- **RISK**: the record shape may need a new additive-optional field to carry the byte-binding
  derivation (e.g. a measurement/attestation reference). `schemas/gate3/refinement.json` is
  FR-01-owned per R-02.f.1 but, per R-02.f.2, any delta must be **additive and optional only** —
  no `required` set change — because A.13 pins the required key sets exactly. My RED does not
  depend on the field name.
- **RISK**: FR-02/FR-03 share `src/gate3/refinement.py` and the refinement record shape
  (R-02.c serialization); GREEN for FR-01 must not foreclose their shapes.
- **NOT_OBSERVED**: whether any other lane's module counts the suite total; the suite-budget test
  (`tests/gate3/test_suite_budget.py`) asserts only runner presence and fixed ceilings, and it
  passed with the new module present (F7).

## 10. Handoff

- **Status**: RED authored and empirically verified at base
  `1ef3d1c81d42cb9a1600b5b77bac6c758be12331`; test module and this memo committed together as the
  single lane commit on `red/R01-fr01-source-authority` (resolve the head with `git rev-parse HEAD`;
  its parent is the base SHA).
- **Verdict**: `RED_PROVEN`. 5/5 required RED cases fail at the base SHA for the intended
  authority reason; the honest positive control already passes and must remain green under GREEN.
- **Required caller updates for FR-01 GREEN** (R-02.c: raised here, **not** edited by this lane;
  root applies them during FR-01 integration):
  1. `tests/gate3/test_verify.py:11` — pass `container_path=o['path']` (or the verified persisted
     measurement artifact) to `refine(...)`. No assertion change.
  2. `tests/gate3/test_receipt.py:14` — pass `container_path=c['path']` (or the persisted
     measurement artifact). No assertion change.
  3. `tests/gate3/test_m3_end_to_end.py:14` — pass `container_path=o['path']` (or the persisted
     measurement artifact). No assertion change.
  4. `scripts/make-gate3-receipt.py:19` — pass `container_path=c['path']` (or the persisted
     measurement artifact). No assertion change.
  5. `tests/gate3/test_refinement.py:9` (`test_binding`) — add the byte-bound input
     (`container_path` pointing at a generated `cfr_4s_shape` container whose measured digest is
     the declared digest, or an equivalent verified persisted measurement artifact). The
     assertion `assertTrue(is_binding_eligible(r))` must be preserved unchanged; if the honest
     artifact path cannot be supplied, that is a stop condition for the root, not a licence to
     weaken the assertion.
  6. `tests/gate3/test_refinement.py:10,12` are blocked-path tests and need no change provided
     the new byte-binding guard does not reorder ahead of `UNSUPPORTED_BINDING_DOMAIN`
     (L40) / the `tail=` TypeError (L12). If GREEN inserts the byte gate before the domain guard,
     the root must reconcile test 10 explicitly.
- **Schema note for FR-10**: if a byte-binding reference field is added to the refinement record,
  it must be additive-optional in `schemas/gate3/refinement.json` (R-02.f.2).
- **Blockers**: none. FR-01 GREEN can start from this RED on a fresh worktree.
