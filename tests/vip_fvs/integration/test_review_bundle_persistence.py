"""RED persistence/readback contract for ReviewBundle."""
from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest

from tests.vip_fvs.unit.test_review_bundle import _legacy_v1_record, payload
from vip_fvs.review_bundle import (ReviewBundle, _dependency_projection,
                                   _sha, load_review_bundle, record_digest,
                                   save_review_bundle)


def test_atomic_save_and_fresh_process_readback_preserve_digest_and_status(tmp_path: Path):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    path = save_review_bundle(bundle, tmp_path / "review-bundle.json")
    loaded = load_review_bundle(path)
    assert loaded.to_record() == bundle.to_record()
    assert loaded.record_digest == bundle.record_digest
    assert loaded.dependency_digest == bundle.dependency_digest
    assert loaded.to_record()["record_schema_version"] == "vip_fvs.review_bundle.v2"
    assert loaded.to_record()["payload"]["review_status"] == "AWAITING_EDITORIAL_DECISION"
    code = "import json,sys; r=json.load(open(sys.argv[1])); assert set(r)=={'record_id','record_type','record_schema_version','record_digest','payload'}; assert r['payload']['review_status']=='AWAITING_EDITORIAL_DECISION'; print(r['record_digest'])"
    result = subprocess.run([sys.executable, "-c", code, str(path)], check=True, capture_output=True, text=True)
    assert result.stdout.strip() == bundle.record_digest


def test_v1_readback_preserves_original_record_and_version(tmp_path: Path):
    record = _legacy_v1_record()
    raw = (json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    path = tmp_path / "legacy-v1.json"
    path.write_bytes(raw)
    loaded = load_review_bundle(path)
    assert loaded.to_record() == record
    assert loaded.to_record()["record_schema_version"] == "vip_fvs.review_bundle.v1"


def test_v1_bundle_cannot_be_republished(tmp_path: Path):
    bundle = ReviewBundle.from_record(_legacy_v1_record())
    target = tmp_path / "not-created" / "review-bundle.json"
    with pytest.raises(ValueError, match="v1|republish|publish"):
        save_review_bundle(bundle, target)
    assert not target.parent.exists()


def test_v1_republish_refusal_does_not_change_an_existing_target(tmp_path: Path):
    bundle = ReviewBundle.from_record(_legacy_v1_record())
    target = tmp_path / "sealed.json"
    original_bytes = b"existing sealed bytes\n"
    target.write_bytes(original_bytes)
    with pytest.raises(ValueError, match="v1|republish|publish"):
        save_review_bundle(bundle, target)
    assert target.read_bytes() == original_bytes


@pytest.mark.parametrize("mutate", [
    lambda record: record.update(record_schema_version="vip_fvs.review_bundle.v3"),
    lambda record: record.pop("record_schema_version"),
    lambda record: record["payload"].update(schema_version="vip_fvs.review_bundle.v2"),
])
def test_from_record_rejects_unknown_partial_or_mixed_version_records(mutate):
    record = _legacy_v1_record()
    mutate(record)
    if set(record) == {"record_id", "record_type", "record_schema_version", "record_digest", "payload"}:
        record["record_digest"] = record_digest(record)
    with pytest.raises(ValueError):
        ReviewBundle.from_record(record)


def test_load_rejects_tampered_record_digest(tmp_path: Path):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    path = save_review_bundle(bundle, tmp_path / "review-bundle.json")
    record = json.loads(path.read_text())
    record["payload"]["query"]["text"] = "tampered"
    path.write_text(json.dumps(record))
    import pytest
    with pytest.raises(ValueError, match="digest"):
        load_review_bundle(path)


@pytest.mark.parametrize("mutate", [
    lambda p: p["source"].update(source_sha256=123),
    lambda p: p["source"].update(source_byte_count="10"),
    lambda p: p["candidate"].update(rank="1"),
    lambda p: p["source"].update(timebase={"num": 1, "den": 0}),
    lambda p: p["candidate"].update(semantic_interval={"start": 1, "end": 2}),
])
def test_from_record_rejects_schema_invalid_payload_even_with_self_consistent_digests(mutate):
    bundle = ReviewBundle.create(payload(), run_id="run-1", bundle_id="bundle-1", created_at="2026-09-21T12:00:00Z")
    record = bundle.to_record()
    mutate(record["payload"])
    record["payload"]["dependency_digest"] = _sha(_dependency_projection(record["payload"]))
    record["record_digest"] = record_digest(record)
    with pytest.raises(ValueError):
        ReviewBundle.from_record(record)


def test_concurrent_different_publishers_cannot_clobber_first_sealed_bundle(tmp_path: Path):
    path = tmp_path / "review-bundle.json"
    bundles = [
        ReviewBundle.create(payload(), run_id="run-1", bundle_id=f"bundle-{i}", created_at="2026-09-21T12:00:00Z")
        for i in (1, 2)
    ]
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda b: _save_capturing(b, path), bundles))
    assert sorted(outcomes) == ["different", "ok"]
    winner = load_review_bundle(path)
    assert winner.record_digest in {bundle.record_digest for bundle in bundles}


def _save_capturing(bundle, path):
    try:
        save_review_bundle(bundle, path)
    except ValueError as exc:
        assert "different digest" in str(exc)
        return "different"
    return "ok"
