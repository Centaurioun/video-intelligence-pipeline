"""FR-03 RED — tail uncertainty and derivation state (tests only; no production edits).

Authority, base SHA 1ef3d1c81d42cb9a1600b5b77bac6c758be12331:

- ``docs/gates/gate3/SELECTED_CANDIDATE_EXECUTION_CONTRACT.md`` §4 FR-03
  Required result: "explicit tail marker, measured derivation, uncertainty/assertion
  state and measurement references remain distinct from last-frame extent."
  Acceptance: "tail records cannot silently upgrade to binding exactness without
  admissible measured end-boundary evidence."
- ``docs/superpowers/specs/2026-09-13-gate3-editing-qc-approved-design.md`` T1
  (half-open ``[start_pts, end_pts)`` tail rule; a measured extent is admissible only
  when derived deterministically from ``duration_ts``/``nb_frames`` consistent with the
  enumerated PTS sequence and is marked **derived-not-observed**) and T5
  (``duration = end_pts - start_pts``; the last included frame's own display extent is
  recorded separately as ``last_frame_extent`` and is ``UNCERTAIN`` at a stream tail).

At the base SHA ``refine()`` drops ``extent_state``, emits no ``uncertainty`` state and
keeps no measurement reference, while ``is_binding_eligible()`` still admits the derived
tail record.  The FR-03 GREEN lane repairs ``src/gate3/{temporal,refinement}.py``.
"""

import json
import pathlib
import unittest

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4, sample_deltas_from_pts, scratch_dir
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import is_binding_eligible, refine
from gate3.temporal import tail_end

TOOL = {"name": "gate3", "version": "0.1"}
TAIL_DERIVATION = "pts_start_tick->duration_ts_tail_end"
PTS_TICKS = (0, 13, 25, 38)
LAST_FRAME_EXTENT_TICKS = 12
MEDIA_TIMESCALE = 25
NB_FRAMES = len(PTS_TICKS)
DURATION_TS = 50
START_TICK = 13
END_TICK = DURATION_TS
INTERVAL_DURATION_TICKS = END_TICK - START_TICK

DERIVED_STATES = frozenset({"DERIVED_NOT_OBSERVED", "UNCERTAIN", "NOT_OBSERVED", "DERIVED"})
EXACT_STATES = frozenset({"MEASURED", "OBSERVED", "EXACT", "VERIFIED", "MATCHED"})
STATE_KEYS = (
    "state",
    "assertion_state",
    "evidence_state",
    "extent_state",
    "uncertainty_state",
    "status",
    "kind",
)


def _walk_dicts(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk_dicts(value)
    elif isinstance(node, (list, tuple)):
        for value in node:
            yield from _walk_dicts(value)


def _state_values(node):
    values = set()
    for sub in _walk_dicts(node):
        for key in STATE_KEYS:
            value = sub.get(key)
            if isinstance(value, str):
                values.add(value)
    return values


def _blob(node):
    return json.dumps(node, sort_keys=True, default=str).lower()


def _measurement_references(record, measured_digest):
    """Explicit references linking the named bytes to the admissible container-fact basis."""
    refs = []
    for node in _walk_dicts(record):
        if node is record:
            continue
        links_bytes = any(
            node.get(key) == measured_digest
            for key in ("measured_source_digest", "source_bytes_sha256", "container_sha256", "named_input_digest")
        )
        if not links_bytes:
            continue
        facts = None
        for sub in _walk_dicts(node):
            if (
                sub.get("nb_frames") == NB_FRAMES
                and sub.get("duration_ts") == DURATION_TS
                and sub.get("duration_consistency") == "MATCH"
            ):
                facts = sub
                break
        if facts is None:
            continue
        has_derivation = any(
            isinstance(sub.get("derivation"), str) and "duration_ts" in sub["derivation"]
            for sub in _walk_dicts(node)
        )
        if has_derivation:
            refs.append(node)
    return refs


def _last_frame_extent_state(record):
    value = record.get("last_frame_extent")
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in STATE_KEYS:
            if isinstance(value.get(key), str):
                return value[key]
    for key in (
        "last_frame_extent_state",
        "last_frame_extent_assertion_state",
        "last_frame_extent_evidence_state",
    ):
        if isinstance(record.get(key), str):
            return record[key]
    for node in _walk_dicts(record):
        if node is not record and "last_frame_extent" in _blob(node):
            states = _state_values(node)
            if states:
                return sorted(states)[0]
    return None


def _evidence_free_tail_record(measured_digest):
    """The pre-fix tail surface: marker + derivation string, but no admissible evidence."""
    return {
        "refinement_id": "ref_tail_no_evidence",
        "attempt_id": "a",
        "source_revision_id": "r",
        "source_content_digest": measured_digest,
        "stream_index": 0,
        "evidence_class": "MEASURED",
        "time_domain": "source_pts",
        "precision": "source-pts",
        "start_ticks": START_TICK,
        "end_ticks": END_TICK,
        "endpoint_semantics": "half_open",
        "end_is_stream_tail": True,
        "time_base": {"num": 1, "den": MEDIA_TIMESCALE},
        "method": {"tool": dict(TOOL), "derivation": TAIL_DERIVATION, "retained_enumeration": True},
        "validation_results": [],
        "method_kind": "deterministic",
        "replay_availability": "replayable",
        "produced_by_gate3_refinement_attempt": True,
    }


class TailStateBase(unittest.TestCase):
    def build_source(self, directory, *, name="source.mp4", declared_duration=None):
        deltas = sample_deltas_from_pts(PTS_TICKS, LAST_FRAME_EXTENT_TICKS)
        path = pathlib.Path(directory) / name
        path.write_bytes(
            build_mp4(media_timescale=MEDIA_TIMESCALE, sample_deltas=deltas, declared_duration=declared_duration)
        )
        measured = parse_iso_bmff_timing(str(path))
        table = PtsTable(TimeBase(1, measured["media_timescale"]), measured["pts_ticks"])
        return str(path), measured, table

    def refine_tail(self, directory, *, declared_duration=None):
        path, measured, table = self.build_source(directory, declared_duration=declared_duration)
        record = refine(
            table,
            (START_TICK, END_TICK),
            attempt_id="a",
            tool_identity=TOOL,
            time_domain="source_pts",
            precision="source-pts",
            source_revision_id="r",
            source_content_digest=measured["source_bytes_sha256"],
            stream_index=0,
            container_path=path,
        )
        return path, measured, table, record

    def container_facts(self, measured):
        return {key: measured.get(key) for key in ("nb_frames", "duration_ts", "duration_consistency")}


class DerivedTailState(TailStateBase):
    def test_derived_tail_record_carries_explicit_extent_state(self):
        with scratch_dir("r03_extent") as directory:
            path, measured, table, record = self.refine_tail(directory)
            self.assertNotIn("blocked", record, msg=f"admissible tail refine unexpectedly blocked: {record}")
            self.assertTrue(record.get("end_is_stream_tail"))
            self.assertEqual(
                record.get("extent_state"),
                "DERIVED_NOT_OBSERVED",
                msg=(
                    "FR-03: refined tail record drops the derivation state; the interval end boundary "
                    f"cannot be distinguished from an observed boundary. extent_state={record.get('extent_state')!r} "
                    f"record keys={sorted(record)}"
                ),
            )
            uncertain_facts = dict(self.container_facts(measured), duration_consistency="MISMATCH")
            uncertain = tail_end(table, container_facts=uncertain_facts)
            self.assertEqual(uncertain.extent_state, "UNCERTAIN")
            self.assertNotEqual(
                record.get("extent_state"),
                uncertain.extent_state,
                msg="derived-not-observed and uncertain tail states must remain distinguishable",
            )

    def test_derived_tail_record_carries_explicit_tail_uncertainty_state(self):
        with scratch_dir("r03_uncertainty") as directory:
            path, measured, table, record = self.refine_tail(directory)
            self.assertNotIn("blocked", record, msg=f"admissible tail refine unexpectedly blocked: {record}")
            self.assertIn(
                "uncertainty",
                record,
                msg=(
                    "FR-03: derived tail emits no uncertainty/assertion state, so it reads as a measured "
                    f"end boundary. record keys={sorted(record)}"
                ),
            )
            uncertainty = record.get("uncertainty")
            self.assertIsInstance(uncertainty, list)
            self.assertTrue(uncertainty, msg="tail uncertainty state must not be empty")
            tail_entries = [
                entry
                for entry in uncertainty
                if isinstance(entry, dict) and ((_state_values(entry) & DERIVED_STATES) or "tail" in _blob(entry))
            ]
            self.assertTrue(
                tail_entries,
                msg=f"no tail-scoped uncertainty entry; observed uncertainty={uncertainty!r}",
            )
            states = set()
            for entry in tail_entries:
                states |= _state_values(entry)
            self.assertTrue(
                states & DERIVED_STATES,
                msg=(
                    "tail uncertainty must carry an explicit derived/uncertain assertion state distinct "
                    f"from a measured end boundary; observed states={sorted(states)}"
                ),
            )
            self.assertFalse(
                states & EXACT_STATES,
                msg=f"tail uncertainty must not assert exact measured exactness; observed states={sorted(states)}",
            )

    def test_derived_tail_record_carries_measurement_reference(self):
        with scratch_dir("r03_reference") as directory:
            path, measured, table, record = self.refine_tail(directory)
            self.assertNotIn("blocked", record, msg=f"admissible tail refine unexpectedly blocked: {record}")
            refs = _measurement_references(record, measured["source_bytes_sha256"])
            self.assertTrue(
                refs,
                msg=(
                    "FR-03: derived tail keeps no measurement reference to the admissible measured "
                    "end-boundary evidence it used (named-bytes digest + container-fact basis + derivation); "
                    f"record keys={sorted(record)}"
                ),
            )
            reference = refs[0]
            self.assertIsNot(
                reference,
                record.get("last_frame_extent"),
                msg="the measurement reference must stay distinct from the last-frame extent",
            )
            facts = next(
                sub
                for sub in _walk_dicts(reference)
                if sub.get("nb_frames") == NB_FRAMES
                and sub.get("duration_ts") == DURATION_TS
                and sub.get("duration_consistency") == "MATCH"
            )
            self.assertNotEqual(
                facts["duration_ts"],
                LAST_FRAME_EXTENT_TICKS,
                msg="the measurement reference must name the interval end boundary, not the last-frame extent",
            )

    def test_last_frame_extent_remains_distinct_from_interval_duration(self):
        with scratch_dir("r03_duration") as directory:
            path, measured, table, record = self.refine_tail(directory)
            self.assertNotIn("blocked", record, msg=f"admissible tail refine unexpectedly blocked: {record}")
            self.assertEqual(record["end_ticks"] - record["start_ticks"], INTERVAL_DURATION_TICKS)
            self.assertIn(
                "last_frame_extent",
                record,
                msg=(
                    "T5 requires the last included frame's own display extent to be recorded separately "
                    "as last_frame_extent (UNCERTAIN at a stream tail); it is absent, so the derived tail "
                    f"boundary can be misread as the interval duration. record keys={sorted(record)}"
                ),
            )
            value = record.get("last_frame_extent")
            state = _last_frame_extent_state(record)
            self.assertEqual(
                state,
                "UNCERTAIN",
                msg=(
                    "T1/T5: last_frame_extent is genuinely unobservable at a stream tail and must be "
                    f"explicitly UNCERTAIN; observed value={value!r} state={state!r}"
                ),
            )
            if isinstance(value, int) and not isinstance(value, bool):
                self.assertNotEqual(
                    value,
                    INTERVAL_DURATION_TICKS,
                    msg="last-frame extent must not be reported as the interval duration",
                )
                self.assertNotEqual(
                    value,
                    record["end_ticks"],
                    msg="last-frame extent must not be reported as the tail end boundary",
                )

    def test_tail_record_without_admissible_measured_evidence_cannot_bind(self):
        with scratch_dir("r03_gate") as directory:
            path, measured, table, record = self.refine_tail(directory)
            digest = measured["source_bytes_sha256"]
            evidence_free = _evidence_free_tail_record(digest)
            self.assertNotIn("extent_state", evidence_free)
            self.assertFalse(_measurement_references(evidence_free, digest))
            self.assertFalse(
                is_binding_eligible(evidence_free),
                msg=(
                    "FR-03 acceptance violated: a tail record with no admissible measured end-boundary "
                    "evidence marker (no extent_state, no measurement reference) silently became "
                    f"binding-eligible; derivation={evidence_free['method']['derivation']!r}"
                ),
            )


class TailControls(TailStateBase):
    def test_admissible_derived_tail_stays_binding_eligible_and_satisfies_t1(self):
        with scratch_dir("r03_positive") as directory:
            path, measured, table, record = self.refine_tail(directory)
            self.assertNotIn("blocked", record, msg=f"admissible tail refine unexpectedly blocked: {record}")
            self.assertEqual(measured["duration_consistency"], "MATCH")
            self.assertTrue(record["end_is_stream_tail"])
            self.assertEqual(record["endpoint_semantics"], "half_open")
            self.assertIn(record["start_ticks"], measured["pts_ticks"])
            self.assertNotIn(record["end_ticks"], measured["pts_ticks"])
            self.assertEqual(record["end_ticks"], measured["duration_ts"])
            self.assertEqual(record["end_ticks"] - record["start_ticks"], INTERVAL_DURATION_TICKS)
            self.assertEqual(record["method"]["derivation"], TAIL_DERIVATION)
            self.assertTrue(is_binding_eligible(record))

    def test_absent_tail_measurement_evidence_is_refused(self):
        with scratch_dir("r03_absent") as directory:
            path, measured, table = self.build_source(directory)
            record = refine(
                table,
                (START_TICK, END_TICK),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="r",
                source_content_digest=measured["source_bytes_sha256"],
                stream_index=0,
            )
            self.assertEqual(record.get("blocked"), "TAIL_REQUIRES_MEASURED_CONTAINER")
            self.assertFalse(is_binding_eligible(record))

    def test_uncertain_tail_container_is_refused(self):
        with scratch_dir("r03_uncertain") as directory:
            path, measured, table = self.build_source(directory, name="mismatch.mp4", declared_duration=99)
            self.assertEqual(measured["duration_consistency"], "MISMATCH")
            computed = tail_end(table, container_facts=self.container_facts(measured))
            self.assertEqual(computed.extent_state, "UNCERTAIN")
            self.assertFalse(computed.binding_eligible)
            record = refine(
                table,
                (START_TICK, END_TICK),
                attempt_id="a",
                tool_identity=TOOL,
                time_domain="source_pts",
                precision="source-pts",
                source_revision_id="r",
                source_content_digest=measured["source_bytes_sha256"],
                stream_index=0,
                container_path=path,
            )
            self.assertEqual(record.get("blocked"), "TAIL_NOT_BINDING_ELIGIBLE")
            self.assertFalse(is_binding_eligible(record))


if __name__ == "__main__":
    unittest.main()
