"""RED persistence/readback contract for ReviewBundle."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from tests.vip_fvs.unit.test_review_bundle import payload
from vip_fvs.review_bundle import ReviewBundle, load_review_bundle, save_review_bundle


def test_atomic_save_and_fresh_process_readback_preserve_digest_and_status(tmp_path: Path):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    path = save_review_bundle(bundle, tmp_path / "review-bundle.json")
    loaded = load_review_bundle(path)
    assert loaded.record_digest == bundle.record_digest
    assert loaded.dependency_digest == bundle.dependency_digest
    assert loaded.to_record()["payload"]["review_status"] == "AWAITING_EDITORIAL_DECISION"
    code = "import json,sys; r=json.load(open(sys.argv[1])); assert set(r)=={'record_id','record_type','record_schema_version','record_digest','payload'}; assert r['payload']['review_status']=='AWAITING_EDITORIAL_DECISION'; print(r['record_digest'])"
    result = subprocess.run([sys.executable, "-c", code, str(path)], check=True, capture_output=True, text=True)
    assert result.stdout.strip() == bundle.record_digest


def test_load_rejects_tampered_record_digest(tmp_path: Path):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    path = save_review_bundle(bundle, tmp_path / "review-bundle.json")
    record = json.loads(path.read_text())
    record["payload"]["query"]["text"] = "tampered"
    path.write_text(json.dumps(record))
    import pytest
    with pytest.raises(ValueError, match="digest"):
        load_review_bundle(path)
