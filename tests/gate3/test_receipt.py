"""Gate-3 receipt end-to-end: a persisted honest chain is claimable; a bool is not authority.

ROOT-AUTHORIZED FIXTURE RE-AUTHORING (gen-2, ledger D2).  Both assertions are UNCHANGED and no
assertion was weakened.  What changed is only the FIXTURE's fidelity to the authoritative shapes,
because the gen-2 BLOCKER-5/6/7 + MAJOR-A repairs made the previously hand-written shorthand fail
closed -- exactly as FR-07/FR-08/FR-09 require:

* the run manifest is now produced by the authoritative producer
  ``gate3.runmanifest.build_run_manifest`` instead of a hand-written dict that omitted
  ``input_revision_refs`` and ``output_artifact_digests``.  ``run_manifest.json`` makes
  ``output_artifact_digests`` REQUIRED (Appendix A.12) and FR-08 requires a complete, recomputed
  load-bearing inventory, so an inventory-less manifest is not an attributable run record.
* the resource evidence now carries the ceilings-vs-observed recomputation basis.  FR-09/MAJOR-A
  requires the recomputation inputs; absence of evidence is not evidence of absence.
"""
import json
import pathlib
import unittest

from gate3.discriminating import REPORT_NAME, build_discriminating_report
from gate3.fixturegen import generate_fixture, scratch_dir
from gate3.container import parse_iso_bmff_timing
from gate3.lease import DISK_CEILING_MIB, MAX_CONCURRENCY, WALL_CLOCK_CEILING_SECONDS
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.receipt import build_receipt, measurement_record
from gate3.refinement import refine
from gate3.runmanifest import build_run_manifest
from gate3.verify import run_verification

TOOL = {'name': 'g3', 'version': '0.1'}
ATTEMPT = 'a'
CANDIDATE = 'x'


def _authoritative_manifest():
    """The run manifest exactly as the authoritative producer emits it (FR-08 appendix A.12).

    ``build_run_manifest`` completes ``output_artifact_digests`` to the full recursive load-bearing
    inventory and recompute-verifies every declared digest, which is what makes the receipt's
    FR-08 inventory re-derivation succeed instead of blocking on ``..._INVENTORY_ABSENT``.
    """
    return build_run_manifest(
        run_id='gate3-receipt-suite',
        attempt_id=ATTEMPT,
        idempotency_key='gate3-synthetic-implementation-suite',
        input_revision_refs=[CANDIDATE],
        policy_decision_refs=[],
        profile_config_digests=[],
        tool_runtime_observations={'modules_executed': 1, 'tests_passed': 1},
        output_artifact_digests=[],
        failures=[],
        resource_evidence_ref='resource.json',
    )


def _substantive_resource_evidence():
    """FR-09 recomputation basis: declared policy limits plus the observed magnitudes."""
    return {
        'ceilings': {
            'wall_clock_seconds': WALL_CLOCK_CEILING_SECONDS,
            'disk_mib': DISK_CEILING_MIB,
            'concurrency': MAX_CONCURRENCY,
        },
        'observed_wall_clock_seconds': 1.0,
        'observed_peak_disk_mib': 1.0,
        'observed_max_heavy_children': 1,
        'configured_concurrency': MAX_CONCURRENCY,
        'resource_failure': None,
    }


class T(unittest.TestCase):
    def test_persisted_chain(self):
        with scratch_dir('receipt') as d:
            d = pathlib.Path(d)
            c = generate_fixture('cfr_4s_shape', d, out_name='c.mp4')
            m = parse_iso_bmff_timing(c['path'])
            t = PtsTable(TimeBase(1, m['media_timescale']), m['pts_ticks'])
            r = refine(t, (0, 50), attempt_id=ATTEMPT, tool_identity=TOOL, time_domain='source_pts',
                       precision='source-pts', source_revision_id='rev',
                       source_content_digest=c['sha256'], stream_index=0, container_path=c['path'])
            run_verification(evidence_dir=str(d), subjects=[r], container_path=c['path'],
                             attempt_id=ATTEMPT)
            (d / 'measurement.json').write_text(json.dumps(measurement_record(m)))
            (d / 'resource.json').write_text(json.dumps(_substantive_resource_evidence()))
            v = generate_fixture('vfr_nonuniform', d, out_name='v.mp4')
            build_discriminating_report(control_path=c['path'], fixture_path=v['path'],
                                        verifier_attempt_id=ATTEMPT, out_dir=str(d))
            (d / 'run-manifest.json').write_text(json.dumps(_authoritative_manifest(),
                                                            indent=2, sort_keys=True))
            rc = build_receipt(candidate_sha=CANDIDATE,
                               run_manifest_path=str(d / 'run-manifest.json'),
                               suite_command='suite', passed=1,
                               verifier_report_path=str(d / 'verification-report.json'),
                               container_measurement_path=str(d / 'measurement.json'),
                               resource_evidence_path=str(d / 'resource.json'),
                               subject_ref=r['refinement_id'],
                               discriminating_report_path=str(d / REPORT_NAME),
                               expected_verifier_attempt_id=ATTEMPT,
                               control_container_path=c['path'],
                               fixture_container_path=v['path'])
            self.assertTrue(rc['m3_would_be_claimable'], rc['evidence_errors'])

    def test_no_boolean_authority(self):
        with self.assertRaises(TypeError):
            build_receipt(candidate_sha='x', suite_command='s', passed=1,
                          discriminating_vfr_passed=True)
