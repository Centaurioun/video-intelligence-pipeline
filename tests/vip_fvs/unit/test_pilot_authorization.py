"""RED-first tests for the exact developer-local pilot authorization boundary.

These tests deliberately exercise the contract before its implementation is
present.  Real mode must validate the owner-supplied authorization envelope
before opening a model, decoding media, or mutating a persistent index.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import coordinator, local_semantic, pilot_authorization


def _authorization_payload(tmp_path: Path, *, source: Path | None = None) -> dict[str, object]:
    source = source or (tmp_path / "developer.mp4")
    source.write_bytes(b"synthetic developer-local source")
    model_root = tmp_path / "model"
    index_root = tmp_path / "index"
    output_root = tmp_path / "output"
    return {
        "source_path": str(source.resolve()),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "purpose": "bounded developer-local semantic retrieval pilot",
        "model_root": str(model_root.resolve()),
        "model_revision": "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        "weights_sha256": "2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        "runtime_root": str((tmp_path / "runtime").resolve()),
        "index_root": str(index_root.resolve()),
        "output_root": str(output_root.resolve()),
        "allowed_stages": ["decode", "thumbnail", "embed", "index", "query"],
    }


def _write_authorization(tmp_path: Path, **changes: object) -> tuple[Path, dict[str, object]]:
    payload = _authorization_payload(tmp_path)
    payload.update(changes)
    path = tmp_path / "pilot-authorization.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path, payload


def _model_contract(payload: dict[str, object]) -> SimpleNamespace:
    return SimpleNamespace(
        model_root=Path(str(payload["model_root"])),
        model_revision=str(payload["model_revision"]),
        weights_sha256=str(payload["weights_sha256"]),
    )


def _processing_spies(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    calls: list[str] = []
    monkeypatch.setattr(
        local_semantic,
        "build_local_semantic_runtime",
        lambda *args, **kwargs: calls.append("model")
        or SimpleNamespace(),
    )
    monkeypatch.setattr(
        coordinator,
        "decode_source",
        lambda *args, **kwargs: calls.append("decode"),
        raising=False,
    )
    monkeypatch.setattr(
        coordinator,
        "index_inputs",
        lambda *args, **kwargs: calls.append("index"),
        raising=False,
    )
    return calls


def test_missing_authorization_stops_before_processing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls = _processing_spies(monkeypatch)

    with pytest.raises(ValueError, match="REAL_MEDIA_AUTHORIZATION_REQUIRED"):
        coordinator.run_vertical_slice(
            tmp_path / "developer.mp4",
            "query",
            tmp_path / "index",
            fake_embedder=False,
            local_semantic_config=SimpleNamespace(),
            pilot_authorization=None,
        )

    assert calls == []


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("source_sha256", "0" * 64),
        ("model_root", "/different/absolute/model-root"),
        ("model_revision", "different-frozen-revision"),
        ("weights_sha256", "1" * 64),
        ("index_root", "/different/absolute/index-root"),
        ("output_root", "/different/absolute/output-root"),
    ],
)
def test_mismatched_exact_authorization_field_stops_before_processing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    field: str,
    replacement: object,
) -> None:
    expected = _authorization_payload(tmp_path)
    authorization_path, payload = _write_authorization(tmp_path, **{field: replacement})
    authorization = pilot_authorization.load_pilot_authorization(authorization_path)
    calls = _processing_spies(monkeypatch)

    with pytest.raises(ValueError):
        pilot_authorization.require_pilot_authorization(
            authorization,
            source_path=Path(str(expected["source_path"])),
            model_contract=_model_contract(expected),
            index_root=Path(str(expected["index_root"])),
            output_root=Path(str(expected["output_root"])),
        )

    assert calls == []


def test_valid_but_mismatched_source_path_reaches_requirement_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    expected = _authorization_payload(tmp_path)
    alternate_source = tmp_path / "other-developer-file.mp4"
    alternate_source.write_bytes(b"another synthetic developer-local source")
    authorization_path, _ = _write_authorization(
        tmp_path, source_path=str(alternate_source.resolve())
    )
    calls = _processing_spies(monkeypatch)

    authorization = pilot_authorization.load_pilot_authorization(authorization_path)
    with pytest.raises(ValueError, match="SOURCE_PATH_MISMATCH"):
        pilot_authorization.require_pilot_authorization(
            authorization,
            source_path=Path(str(expected["source_path"])),
            model_contract=_model_contract(expected),
            index_root=Path(str(expected["index_root"])),
            output_root=Path(str(expected["output_root"])),
        )

    assert calls == []


@pytest.mark.parametrize("missing", [
    "source_path",
    "source_sha256",
    "purpose",
    "model_root",
    "model_revision",
    "weights_sha256",
    "runtime_root",
    "index_root",
    "output_root",
    "allowed_stages",
])
def test_missing_exact_authorization_field_is_rejected(tmp_path: Path, missing: str) -> None:
    payload = _authorization_payload(tmp_path)
    payload.pop(missing)
    path = tmp_path / "missing-field.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ValueError, match="AUTHORIZATION"):
        pilot_authorization.load_pilot_authorization(path)


def test_relative_source_path_is_rejected_at_load_before_processing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _processing_spies(monkeypatch)
    authorization_path, _ = _write_authorization(tmp_path, source_path="developer.mp4")

    with pytest.raises(ValueError, match="SOURCE_PATH_MUST_BE_ABSOLUTE"):
        pilot_authorization.load_pilot_authorization(authorization_path)

    assert calls == []


def test_missing_required_stage_is_rejected_at_load_before_processing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _processing_spies(monkeypatch)
    authorization_path, _ = _write_authorization(
        tmp_path, allowed_stages=["decode", "thumbnail", "query"]
    )

    with pytest.raises(ValueError, match="REQUIRED_STAGE_ABSENT"):
        pilot_authorization.load_pilot_authorization(authorization_path)

    assert calls == []


def test_directory_source_artifact_is_rejected_at_load_before_processing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    source_dir = tmp_path / "developer-media"
    source_dir.mkdir()
    authorization_path, _ = _write_authorization(tmp_path, source_path=str(source_dir.resolve()))
    calls = _processing_spies(monkeypatch)

    with pytest.raises(ValueError, match="SOURCE_NOT_REGULAR_FILE"):
        pilot_authorization.load_pilot_authorization(authorization_path)

    assert calls == []
