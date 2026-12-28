"""Unit tests for _personal_publication_records validation and classification helpers."""
from __future__ import annotations

import hashlib
import uuid

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import _personal_publication_records as rec
from vip_fvs.personal_library_inventory import (
    SOURCE_REVISION_DERIVATION_ID,
    derive_source_revision_id,
)


_LIB_ID = "lib_" + "a" * 32
_SHA = "1" * 64
_GEN = "2" * 64
_MAN_SHA = "3" * 64


def _valid_v2_record() -> dict:
    return {
        "schema_id": rec._PUBLICATION_RECORD_V2_SCHEMA,
        "source_revision_derivation_id": SOURCE_REVISION_DERIVATION_ID,
        "manifest_sha256": _MAN_SHA,
        "inventory": {"library_id": _LIB_ID, "entries": [], "issues": []},
        "generation": _GEN,
        "revision": "rev-1",
        "job_id": "job-1",
        "manifest": {"library_id": _LIB_ID},
    }


def _valid_entry(reloc: str | None = None) -> dict:
    ns = uuid.uuid5(uuid.NAMESPACE_URL, _LIB_ID)
    occ_id = f"occ_{uuid.uuid5(ns, 'clip.mp4').hex}"
    cnt_id = f"cnt_{uuid.uuid5(ns, 'sha256:' + _SHA).hex}"
    rev_id = derive_source_revision_id(_LIB_ID, occ_id, _SHA, 128, 1_000)
    return {
        "relative_path": "clip.mp4",
        "occurrence_id": occ_id,
        "content_id": cnt_id,
        "source_revision_id": rev_id,
        "size_bytes": 128,
        "modified_ns": 1_000,
        "sha256": _SHA,
        "relocation_candidate_for": reloc,
    }


def test_parse_canonical_record_json_rejects_noncanonical_and_duplicates():
    raw = canonical_bytes({"a": 1, "b": 2})
    assert rec.parse_canonical_record_json(raw) == {"a": 1, "b": 2}
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.parse_canonical_record_json(b'{"a": 1, "a": 2}')
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.parse_canonical_record_json(b'{"b": 2, "a": 1}')
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.parse_canonical_record_json(b'{"x": NaN}')
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.parse_canonical_record_json(b"[1,2]")


def test_validate_v2_record_error_precedence():
    v1 = {k: "x" for k in rec._PUBLICATION_RECORD_V1_FIELDS}
    with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
        rec.validate_v2_record(v1)

    no_schema = {"other": 1}
    with pytest.raises(ValueError, match="GENERATION_RECORD_INCOMPATIBLE_V1"):
        rec.validate_v2_record(no_schema)

    wrong_schema = _valid_v2_record()
    wrong_schema["schema_id"] = "vip.personal-local.library-publication-record.v9"
    wrong_schema["source_revision_derivation_id"] = "bad"
    with pytest.raises(ValueError, match="GENERATION_SCHEMA_UNSUPPORTED"):
        rec.validate_v2_record(wrong_schema)

    wrong_deriv = _valid_v2_record()
    wrong_deriv["source_revision_derivation_id"] = "bad"
    wrong_deriv["manifest_sha256"] = "not-a-digest"
    with pytest.raises(ValueError, match="SOURCE_REVISION_DERIVATION_UNSUPPORTED"):
        rec.validate_v2_record(wrong_deriv)

    bad_gen = _valid_v2_record()
    bad_gen["generation"] = "short"
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.validate_v2_record(bad_gen)

    assert rec.validate_v2_record(_valid_v2_record())["job_id"] == "job-1"


def test_classify_manifest_candidate_v1_and_v2_paths():
    manifest_obj = {"library_id": _LIB_ID}
    man_sha = hashlib.sha256(canonical_bytes(manifest_obj)).hexdigest()
    v1 = {
        "inventory": {},
        "generation": _GEN,
        "revision": "r1",
        "manifest": manifest_obj,
        "job_id": "j1",
    }
    assert rec.classify_manifest_candidate(v1, "f" * 64, man_sha) == "V1_MATCH"
    assert rec.classify_manifest_candidate(v1, "f" * 64, "0" * 64) == "NONE"

    legacy_partial = {"manifest": manifest_obj}
    assert rec.classify_manifest_candidate(legacy_partial, man_sha, man_sha) == "V1_MATCH"
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.classify_manifest_candidate(legacy_partial, "f" * 64, man_sha)

    v2 = _valid_v2_record()
    v2["manifest_sha256"] = man_sha
    assert rec.classify_manifest_candidate(v2, "a" * 64, man_sha) == "V2_MATCH"
    assert rec.classify_manifest_candidate(v2, "a" * 64, "0" * 64) == "NONE"


def test_validate_inventory_payload_and_snapshot_compatibility():
    entry = _valid_entry()
    payload = {
        "library_id": _LIB_ID,
        "entries": [entry],
        "issues": [{"path": "broken.mp4", "code": "UNREADABLE"}],
    }
    snapshot = rec.validate_inventory_payload(_LIB_ID, payload)
    assert len(snapshot.entries) == 1
    assert len(snapshot.issues) == 1
    rec.verify_snapshot_compatibility(_LIB_ID, snapshot, SOURCE_REVISION_DERIVATION_ID)

    bad_bool_size = {**entry, "size_bytes": True}
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.validate_inventory_payload(
            _LIB_ID, {"library_id": _LIB_ID, "entries": [bad_bool_size], "issues": []}
        )

    bad_reloc = {**entry, "relocation_candidate_for": 123}
    with pytest.raises(ValueError, match="GENERATION_RECORD_INVALID"):
        rec.validate_inventory_payload(
            _LIB_ID, {"library_id": _LIB_ID, "entries": [bad_reloc], "issues": []}
        )
