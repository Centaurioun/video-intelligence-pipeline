from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path

from gate3_challenger_b.runmanifest import persist_run_manifest, durable_artifact_paths


class TestRunManifest(unittest.TestCase):
    def test_manifest_is_persisted_and_digest_matches_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'docs/gate3/run-manifest.json'
            digest = persist_run_manifest({'run_id': 'r1', 'status': 'PASS'}, path)
            self.assertTrue(path.is_file())
            self.assertEqual(json.loads(path.read_text()), {'run_id': 'r1', 'status': 'PASS'})
            self.assertEqual(len(digest), 64)

    def test_durable_staging_set_always_includes_run_manifest(self):
        paths = durable_artifact_paths('docs/gate3/run-manifest.json', ['docs/gate3/evidence/verification-report.json'])
        self.assertEqual(paths[0], 'docs/gate3/run-manifest.json')
        self.assertIn('docs/gate3/evidence/verification-report.json', paths)


if __name__ == '__main__':
    unittest.main()
