"""Contract tests for vip_fvs.cli_error.v1, query_result.v2, and thumbnail_status."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Sequence

from jsonschema import Draft202012Validator
import numpy as np
import pytest

from vip_fvs import cli, coordinator, local_semantic
from vip_fvs._cli_error_contract import (
    StructuredRefusalError,
    format_cli_error_envelope,
    sanitize_error_details,
)
from vip_fvs._query_v2_contract import validate_thumbnail_status
from vip_fvs.multi_source_retrieval import retrieve_multi_source
from vip_fvs.semantic_index import LocatedSearchHit, SearchHit, SemanticSpace
from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "schemas/vip_fvs/query_result.v2.json"


def _query_v2_validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="fixture-model", frozen_revision="fixture-r1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=2,
        dtype="float32", normalization="l2",
    )


def _runtime():
    return local_semantic.checked_runtime(
        image_embedder=lambda paths: np.ones((len(paths), 2), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 2), dtype=np.float32),
        semantic_space=_space(), fake=True, runtime_identity="fixture-runtime",
    )


def _hit(*, path: str = "/fixture/a.mp4", thumb_path: str | None = None,
         thumb_status: object = "MISSING") -> SearchHit:
    return SearchHit(
        query="harbor", rank=1, score=0.875, row_id=7,
        source_path=path, source_sha256="a" * 64,
        pts=9000, timebase_num=1, timebase_den=90000,
        timestamp_human="00:00:00.100", thumbnail_path=thumb_path,
        thumbnail_status=thumb_status, stream_index=2,  # type: ignore[arg-type]
    )


class _SingleHitEngine:
    def __init__(self, hit: object) -> None:
        from persistent_local_index.model_space import build_generation_spec

        self.spec = build_generation_spec(_space())
        self.hit = hit

    def build_generation_spec(self, space: SemanticSpace):
        return self.spec

    def query(self, index_root, spec, texts, text_embedder, *, top_k: int):
        return {text: (dataclasses.replace(self.hit, query=text),) for text in texts}

    def query_multi_locations(self, index_root, spec, texts, text_embedder, *, top_k: int):
        return {text: (dataclasses.replace(self.hit, query=text),) for text in texts}


def _manifest(path: Path) -> MultiSourceManifest:
    entry = SourceManifestEntry(
        revision_id="rev-a", content_id="content-a", source_path=path,
        source_sha256="a" * 64, selected_stream_index=2,
        selection_source="explicit", inventory_digest="b" * 64,
        policy_decision_ref="policy-fixture", custody_state="synthetic",
        occurrence_id="occ-a",
    )
    return MultiSourceManifest((entry,), "c" * 64)


@pytest.mark.parametrize("argv,expected_code,expected_flags", [
    (
        ["query-local", "--query", "harbor", "--index-root", "idx"],
        "REAL_MODE_EXPLICIT_INPUTS_REQUIRED",
        ["--model-root", "--model-identity", "--model-revision", "--weights-sha256"],
    ),
    (
        ["index-local", "--source", "src.mp4", "--index-root", "idx"],
        "REAL_MODE_EXPLICIT_INPUTS_REQUIRED",
        ["--model-root", "--model-identity", "--model-revision", "--weights-sha256",
         "--pilot-authorization", "--output-root"],
    ),
    (
        ["query-multi", "--manifest", "m.json", "--query", "harbor", "--index-root", "idx"],
        "REAL_MODE_EXPLICIT_INPUTS_REQUIRED",
        ["--model-root", "--model-identity", "--model-revision", "--weights-sha256"],
    ),
    (
        ["index-multi", "--manifest", "m.json", "--index-root", "idx"],
        "CORPUS_SEPARATION_DECLARATION_INVALID",
        None,
    ),
])
def test_cli_error_v1_preserves_structured_codes_across_product_commands(
    argv: list[str], expected_code: str, expected_flags: list[str] | None, capsys
) -> None:
    rc = cli.main(argv)
    payload = json.loads(capsys.readouterr().out)

    assert rc != 0
    assert payload["schema"] == "vip_fvs.cli_error.v1"
    assert payload["command"] == argv[0]
    assert payload["error_code"] == expected_code
    assert payload["error"] == expected_code
    if expected_flags is not None:
        assert payload["details"]["missing_flags"] == expected_flags


def test_cli_error_v1_sanitizes_paths_queries_and_credentials() -> None:
    exc = StructuredRefusalError(
        "MANIFEST_SYMLINK_REFUSED",
        details={
            "target": "MANIFEST",
            "source_path": "/Users/private/secret.mp4",
            "raw_query": "private family video",
            "api_token": "sk-secret-token-123",
            "nested": {"path": "/etc/passwd", "flag": "--manifest"},
        },
        exit_code=3,
    )
    envelope = format_cli_error_envelope("query-multi", exc)

    assert envelope["schema"] == "vip_fvs.cli_error.v1"
    assert envelope["error_code"] == "MANIFEST_SYMLINK_REFUSED"
    assert envelope["details"] == {"target": "MANIFEST", "nested": {"flag": "--manifest"}}
    serialized = json.dumps(envelope)
    for forbidden in ("/Users/private", "private family", "sk-secret", "/etc/passwd"):
        assert forbidden not in serialized
    assert sanitize_error_details({"note": "/tmp/leaked/path.mp4"}) == {}


def test_cli_error_v1_colon_split_fallback_for_legacy_value_error() -> None:
    legacy = ValueError("INDEX_LOCAL_AUTHORIZATION_INVALID:PILOT_AUTHORIZATION_REVOKED")
    envelope = format_cli_error_envelope("query-local", legacy)

    assert envelope["schema"] == "vip_fvs.cli_error.v1"
    assert envelope["error_code"] == "INDEX_LOCAL_AUTHORIZATION_INVALID"
    assert envelope["details"] == {"subcode": "PILOT_AUTHORIZATION_REVOKED"}

    leaky = ValueError("SOURCE_BAD:/Users/alice/private.mp4")
    safe_envelope = format_cli_error_envelope("index-local", leaky)
    assert safe_envelope["error_code"] == "SOURCE_BAD"
    assert safe_envelope["details"] == {}
    assert "/Users/alice" not in json.dumps(safe_envelope)


def test_query_local_and_query_multi_both_validate_against_query_result_v2_schema(
    monkeypatch, capsys, tmp_path: Path
) -> None:
    validator = _query_v2_validator()
    runtime = _runtime()
    source_path = Path("/fixture/a.mp4")
    engine = _SingleHitEngine(_hit(path=str(source_path), thumb_path="thumbs/1.jpg", thumb_status="PRESENT"))

    monkeypatch.setattr(cli, "_product_runtime", lambda args, *, index_operation: (runtime, None))
    monkeypatch.setattr("vip_fvs.semantic_index.PersistentLocalSemanticIndexEngine", lambda: engine)
    monkeypatch.setattr("vip_fvs.source_adapter.load_multi_source_manifest", lambda _p: _manifest(source_path))

    assert cli.main(["query-local", "--query", "harbor", "--index-root", str(tmp_path / "idx"),
                     "--fake-embedder"]) == 0
    local_out = json.loads(capsys.readouterr().out)
    assert list(validator.iter_errors(local_out)) == []
    assert local_out["schema"] == "vip_fvs.query_result.v2"
    assert local_out["operation"] == "query-local"
    assert local_out["candidates"][0]["source_sample_pts"] == 9000
    assert local_out["candidates"][0]["selected_stream_index"] == 2
    assert local_out["candidates"][0]["thumbnail_status"] == "PRESENT"
    assert local_out["candidates"][0]["thumbnail_path"] == "thumbs/1.jpg"
    assert "hits" not in local_out

    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text("{}", encoding="utf-8")
    assert cli.main(["query-multi", "--manifest", str(manifest_file), "--query", "harbor",
                     "--index-root", str(tmp_path / "idx"), "--fake-embedder"]) == 0
    multi_out = json.loads(capsys.readouterr().out)
    assert list(validator.iter_errors(multi_out)) == []
    assert multi_out["schema"] == "vip_fvs.query_result.v2"
    assert multi_out["operation"] == "query-multi"
    assert multi_out["manifest_digest"] == "c" * 64
    assert multi_out["query_count"] == 1
    assert multi_out["runtime"] == {"fake": True, "runtime_identity": "fixture-runtime"}


@pytest.mark.parametrize("bad_status,bad_path", [
    (None, None),
    ("UNKNOWN", None),
    ("PRESENT", None),
    ("PRESENT", ""),
    ("PRESENT", "   "),
    ("MISSING", "thumbs/1.jpg"),
    ("NOT_OBSERVED", "thumbs/1.jpg"),
    ("NOT_REQUESTED", ""),
])
def test_thumbnail_status_validation_fails_closed_across_coordinator_multi_and_schema(
    bad_status: object, bad_path: str | None, tmp_path: Path
) -> None:
    with pytest.raises(ValueError, match="THUMBNAIL_"):
        validate_thumbnail_status(bad_status, bad_path)

    runtime = _runtime()
    source_path = Path("/fixture/a.mp4")
    bad_hit = _hit(path=str(source_path), thumb_path=bad_path, thumb_status=bad_status)
    engine = _SingleHitEngine(bad_hit)

    with pytest.raises(ValueError, match="THUMBNAIL_"):
        coordinator.query_local_index(
            tmp_path / "idx", "harbor", runtime=runtime,
            semantic_space=runtime.semantic_space, engine=engine, top_k=1,
        )

    with pytest.raises(ValueError, match="THUMBNAIL_"):
        retrieve_multi_source(
            tmp_path / "idx", _manifest(source_path), "harbor",
            runtime=runtime, semantic_space=runtime.semantic_space, engine=engine, top_k=1,
        )

    located_hit = LocatedSearchHit(
        query="harbor", rank=1, score=0.875, row_id=7,
        source_path=str(source_path), registered_locations=(str(source_path),),
        source_sha256="a" * 64, pts=9000, timebase_num=1, timebase_den=90000,
        timestamp_human="00:00:00.100", thumbnail_path=bad_path,
        thumbnail_status=bad_status, stream_index=2,  # type: ignore[arg-type]
    )
    with pytest.raises(ValueError, match="THUMBNAIL_"):
        retrieve_multi_source(
            tmp_path / "idx", _manifest(source_path), "harbor",
            runtime=runtime, semantic_space=runtime.semantic_space,
            engine=_SingleHitEngine(located_hit), top_k=1,
            allow_verified_multi_occurrence_attribution=True,
        )

    validator = _query_v2_validator()
    candidate = {
        "query": "harbor", "rank": 1, "score": 0.5, "source_path": "/fixture/a.mp4",
        "source_sha256": "a" * 64, "source_sample_pts": 0, "source_timebase_num": 1,
        "source_timebase_den": 1000, "timestamp_human": "00:00:00.000",
        "selected_stream_index": 0, "candidate_type": "POINT", "evidence_class": "MATCHED",
        "binding_eligible": False, "thumbnail_path": bad_path, "thumbnail_status": bad_status,
    }
    envelope = {
        "schema": "vip_fvs.query_result.v2", "operation": "query-local",
        "generation_id": "g1", "space_id": "s1", "query_count": 1,
        "runtime": {"fake": True, "runtime_identity": "fixture"},
        "runtime_mode": "fake", "candidates": [candidate],
    }
    assert list(validator.iter_errors(envelope)) != []
