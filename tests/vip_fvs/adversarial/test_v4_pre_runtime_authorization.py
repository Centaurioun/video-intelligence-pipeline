"""Artifact-bound V4 authorization must pass Stage A before runtime creation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from gate0.canonical_json import canonical_bytes
from vip_fvs import cli


class RuntimeReached(RuntimeError):
    """Sentinel proving that a valid artifact passed the pre-runtime gate."""


STAGES = ["decode", "embed", "index", "probe", "retrieve", "refine"]


def _dig(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def _seal(values: dict[str, object], args: SimpleNamespace) -> dict[str, object]:
    """Recompute dependent digests so semantic tampering reaches its own check."""
    values["policy_digest"] = _dig({
        "allowed_stages": values["allowed_stages"],
        "authorization_id": values["authorization_id"],
        "excluded_operations": ["human_decision", "real_plan", "preview", "render", "export",
                                "production", "gate_promotion", "sibling_directory_traversal"],
        "local_only": values["local_only"], "model_download_allowed": False,
        "provider_network_allowed": False, "purpose": values["purpose"],
        "revoked": values["revoked"], "terminal_state": "AWAITING_EDITORIAL_DECISION",
    })
    values["scope_digest"] = _dig({
        "device": args.device, "index_root": args.index_root,
        "model_identity": values["model_identity"], "model_revision": values["model_revision"],
        "output_root": args.output_root, "query_digest": values["query_digest"],
        "run_dir": args.run_dir, "selected_stream_index": values["selected_stream_index"],
        "semantic_space_id": values["semantic_space_id"],
        "source_revision_id": values["source_revision_id"],
        "source_sha256": values["source_sha256"], "weights_sha256": values["weights_sha256"],
    })
    values.pop("record_digest", None)
    values["record_digest"] = hashlib.sha256(canonical_bytes(values)).hexdigest()
    return values


def _authorization(tmp_path: Path, args: SimpleNamespace, source: Path) -> dict[str, object]:
    query_digest = hashlib.sha256(json.dumps(args.query, separators=(",", ":")).encode()).hexdigest()
    index_digest = hashlib.sha256(json.dumps(args.index_root, sort_keys=True,
                                              separators=(",", ":")).encode()).hexdigest()
    values: dict[str, object] = {
        "authorization_id": "owner-v4", "source_path": str(source.resolve()),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "source_revision_id": args.source_revision_id,
        "purpose": "REAL_SOURCE_FVS_PREPARE_ACCEPTANCE",
        "model_root": str(Path(args.model_root)), "model_identity": args.model_identity,
        "model_revision": args.model_revision, "weights_sha256": args.weights_sha256,
        "runtime_root": str((tmp_path / "runtime").resolve()),
        "index_root": args.index_root, "index_digest": index_digest,
        "output_root": args.output_root, "allowed_stages": STAGES,
        "query_digest": query_digest, "semantic_space_id": "semantic-space-v4",
        "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00",
        "revoked": False, "selected_stream_index": 0,
        "record_digest": "", "policy_digest": "", "scope_digest": "",
    }
    return _seal(values, args)


def _write_authorization(path: Path, values: dict[str, object]) -> None:
    path.write_text(json.dumps(values, sort_keys=True, separators=(",", ":")), encoding="utf-8")


@pytest.fixture
def auth_boundary(tmp_path: Path):
    source = tmp_path / "synthetic-source.mp4"
    source.write_bytes(b"generated synthetic V4 source")
    args = SimpleNamespace(
        source=str(source.resolve()), query="target phrase", index_root=str((tmp_path / "index").resolve()),
        output_root=str((tmp_path / "out").resolve()), run_dir=str((tmp_path / "run").resolve()),
        source_revision_id="revision-v4", attempt_id="attempt-v4",
        pilot_authorization=str((tmp_path / "owner.json").resolve()),
        model_root=str((tmp_path / "model").resolve()), model_identity="model-v4",
        model_revision="weights-v4", weights_sha256="a" * 64, selected_stream_index=0,
        probe_executable="synthetic-ffprobe", device="cpu",
    )
    _write_authorization(Path(args.pilot_authorization), _authorization(tmp_path, args, source))
    return args, tmp_path, source


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("source_path", "/other/source.mp4", "SOURCE_PATH_MISMATCH"),
        ("source_revision_id", "revision-other", "SOURCE_REVISION_ID_MISMATCH"),
        ("query_digest", "0" * 64, "QUERY_DIGEST_MISMATCH"),
        ("model_identity", "other-model", "MODEL_IDENTITY_MISMATCH"),
        ("model_root", "/other/model", "MODEL_ROOT_MISMATCH"),
        ("model_revision", "revision-other", "MODEL_REVISION_MISMATCH"),
        ("weights_sha256", "e" * 64, "WEIGHTS_DIGEST_MISMATCH"),
        ("index_root", "/other/index", "INDEX_ROOT_MISMATCH"),
        ("output_root", "/other/output", "OUTPUT_ROOT_MISMATCH"),
    ],
)
def test_scope_mismatch_is_rejected_before_real_runtime(auth_boundary, monkeypatch, field, value, reason):
    args, tmp_path, source = auth_boundary
    values = _authorization(tmp_path, args, source)
    values[field] = value
    _write_authorization(Path(args.pilot_authorization), _seal(values, args))
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match=reason):
        cli._prepare_real(args)


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("expires_at", "2000-01-01T00:00:00+00:00", "PREPARE_AUTHORIZATION_EXPIRED"),
        ("revoked", True, "PREPARE_AUTHORIZATION_REVOKED"),
        ("allowed_stages", ["probe"], "PREPARE_AUTHORIZATION_STAGE_MISMATCH"),
        ("purpose", "UNRELATED_PURPOSE", "PREPARE_AUTHORIZATION_PURPOSE_MISMATCH"),
    ],
)
def test_policy_and_expiry_fail_before_real_runtime(auth_boundary, monkeypatch, field, value, reason):
    args, tmp_path, source = auth_boundary
    values = _authorization(tmp_path, args, source)
    values[field] = value
    _write_authorization(Path(args.pilot_authorization), _seal(values, args))
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match=reason):
        cli._prepare_real(args)


@pytest.mark.parametrize(
    ("field", "value", "reason"),
    [
        ("expires_at", "not-a-timestamp", "PREPARE_AUTHORIZATION_EXPIRY_INVALID"),
        ("local_only", False, "PREPARE_AUTHORIZATION_LOCAL_ONLY_REQUIRED"),
        ("selected_stream_index", 2, "PREPARE_AUTHORIZATION_STREAM_SCOPE_MISMATCH"),
    ],
)
def test_malformed_locality_and_stream_scope_fail_before_real_runtime(auth_boundary, monkeypatch,
                                                                       field, value, reason):
    args, tmp_path, source = auth_boundary
    values = _authorization(tmp_path, args, source)
    values[field] = value
    _write_authorization(Path(args.pilot_authorization), _seal(values, args))
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match=reason):
        cli._prepare_real(args)


def test_stale_record_digest_is_rejected_before_real_runtime(auth_boundary, monkeypatch):
    args, _tmp_path, _source = auth_boundary
    values = json.loads(Path(args.pilot_authorization).read_text(encoding="utf-8"))
    values["purpose"] = "TAMPERED_WITHOUT_RESEALING"
    _write_authorization(Path(args.pilot_authorization), values)
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match="PREPARE_AUTHORIZATION_RECORD_DIGEST_MISMATCH"):
        cli._prepare_real(args)


@pytest.mark.parametrize(
    ("field", "reason"),
    [
        ("policy_digest", "PREPARE_AUTHORIZATION_POLICY_DIGEST_MISMATCH"),
        ("scope_digest", "PREPARE_AUTHORIZATION_SCOPE_DIGEST_MISMATCH"),
    ],
)
def test_policy_or_scope_digest_mismatch_is_rejected_before_real_runtime(
    auth_boundary, monkeypatch, field, reason
):
    args, _tmp_path, _source = auth_boundary
    values = json.loads(Path(args.pilot_authorization).read_text(encoding="utf-8"))
    values[field] = "0" * 64
    record_preimage = {key: value for key, value in values.items() if key != "record_digest"}
    values["record_digest"] = hashlib.sha256(canonical_bytes(record_preimage)).hexdigest()
    _write_authorization(Path(args.pilot_authorization), values)
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match=reason):
        cli._prepare_real(args)


@pytest.mark.parametrize(
    ("location", "value"),
    [("artifact", True), ("artifact", -1), ("request", True), ("request", -1)],
)
def test_invalid_artifact_or_request_stream_index_is_rejected_before_real_runtime(
    auth_boundary, monkeypatch, location, value
):
    args, tmp_path, source = auth_boundary
    if location == "artifact":
        values = _authorization(tmp_path, args, source)
        values["selected_stream_index"] = value
        # Reseal all dependent digests so validation reaches the stream field.
        _write_authorization(Path(args.pilot_authorization), _seal(values, args))
    else:
        # The artifact remains correctly sealed for stream 0.
        args.selected_stream_index = value
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match="PREPARE_AUTHORIZATION_INVALID:PREPARE_AUTHORIZATION_STREAM_INVALID"):
        cli._prepare_real(args)


def test_missing_request_stream_index_is_rejected_before_real_runtime(auth_boundary, monkeypatch):
    args, _tmp_path, _source = auth_boundary
    args.selected_stream_index = None
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("_real_runtime reached"))
    with pytest.raises(SystemExit, match="PREPARE_AUTHORIZATION_INVALID:PREPARE_AUTHORIZATION_STREAM_INVALID"):
        cli._prepare_real(args)


def test_valid_artifact_reaches_real_runtime(auth_boundary, monkeypatch):
    args, _tmp_path, _source = auth_boundary
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: (_ for _ in ()).throw(RuntimeReached()))
    with pytest.raises(RuntimeReached):
        cli._prepare_real(args)
