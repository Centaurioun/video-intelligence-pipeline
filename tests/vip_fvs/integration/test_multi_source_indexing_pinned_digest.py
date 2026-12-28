"""Integration tests for pinned source digest and snapshot TOCTOU hardening."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import (
    connect_db,
    open_or_create_generation,
    read_committed_counts,
)
from tests.vip_fvs.fixtures.multi_source_indexing import (
    canonical_manifest as _canonical_manifest,
    entry as _entry,
    manifest as _manifest,
)
from tests.vip_fvs.integration.test_multi_source_indexing import (
    _admission_fixture,
    _invoke,
    _persistent_harness,
    _persistent_invoke,
)


def _assert_zero_persisted_artifacts(
    index_root: Path,
    spec,
    *,
    tampered_digest: str | None = None,
) -> None:
    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    try:
        assert read_committed_counts(conn) == (0, 0)
        assert conn.execute("SELECT COUNT(*) FROM source_objects").fetchone()[0] == 0
        if tampered_digest is not None:
            row = conn.execute(
                "SELECT COUNT(*) FROM source_objects WHERE source_sha256=?",
                (tampered_digest,),
            ).fetchone()
            assert row[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM source_locations").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 0
    finally:
        conn.close()
    assert not generation.vectors.exists() or generation.vectors.stat().st_size == 0
    thumbs = list(generation.thumbs.rglob("*")) if generation.thumbs.exists() else []
    assert thumbs == []


def _apply_link_swap(
    source: Path, extra_link: Path, swap_kind: str, payload: bytes
) -> None:
    if swap_kind == "symlink":
        target = source.parent / "symlink_target.mp4"
        target.write_bytes(payload)
        source.unlink()
        source.symlink_to(target)
        return
    os.link(source, extra_link)


def test_standard_path_mutation_before_snapshot_persists_zero_artifacts(
    tmp_path: Path,
    monkeypatch,
):
    from vip_fvs import multi_source_index as module

    source = tmp_path / "source.mp4"
    original = b"authorized-standard-bytes"
    tampered = b"tampered-bytes-after-digest-file"
    source.write_bytes(original)
    tampered_digest = hashlib.sha256(tampered).hexdigest()
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)
    real_digest_file = module._digest_file

    def _mutate_after_digest(path: Path) -> str:
        digest = real_digest_file(path)
        if Path(path) == source:
            source.write_bytes(tampered)
        return digest

    monkeypatch.setattr(module, "_digest_file", _mutate_after_digest)
    result = _persistent_invoke(
        _manifest((_entry(source, "rev-std", original),)), harness, index_root
    )

    assert result.results[0].disposition in {"FAILED", "REFUSED"}
    assert "SOURCE_DIGEST_MISMATCH" in (result.results[0].error or "")
    assert harness[3] == []
    _assert_zero_persisted_artifacts(
        index_root, build_generation_spec(harness[1]), tampered_digest=tampered_digest
    )


def test_opt_in_preflight_mutation_before_snapshot_persists_zero_artifacts(
    tmp_path: Path,
    monkeypatch,
):
    from vip_fvs import multi_source_index as module

    source = tmp_path / "candidate.mp4"
    original = b"authorized-preflight-bytes"
    tampered = b"tampered-bytes-after-preflight"
    source.write_bytes(original)
    original_digest = hashlib.sha256(original).hexdigest()
    tampered_digest = hashlib.sha256(tampered).hexdigest()
    attestation, authorization = _admission_fixture(source_sha256=original_digest)
    entry = _entry(source, "candidate-c", original)
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)
    real_preflight = module._preflight_source_bytes
    calls = {"count": 0}

    def _mutate_after_second_preflight(entries, authorize):
        real_preflight(entries, authorize)
        calls["count"] += 1
        if calls["count"] == 2:
            source.write_bytes(tampered)

    monkeypatch.setattr(
        module, "_preflight_source_bytes", _mutate_after_second_preflight
    )
    engine, space, embed, observed = harness
    result = module.index_multi_source_manifest(
        _canonical_manifest((entry,)),
        index_root=index_root,
        engine=engine,
        semantic_space=space,
        image_embedder=embed,
        authorize_source=lambda _entry: True,
        synthetic_attestations=(attestation,),
        synthetic_authorizations=(authorization,),
    )

    assert result.results[0].disposition in {"FAILED", "REFUSED"}
    assert "SOURCE_DIGEST_MISMATCH" in (result.results[0].error or "")
    assert observed == []
    _assert_zero_persisted_artifacts(
        index_root, build_generation_spec(space), tampered_digest=tampered_digest
    )


@pytest.mark.parametrize(
    ("swap_kind", "expected_code"),
    [
        ("symlink", "SOURCE_SYMLINK_REFUSED"),
        ("hardlink", "SOURCE_HARDLINK_REFUSED"),
    ],
)
def test_symlink_or_hardlink_swap_before_snapshot_refuses_with_zero_rows(
    tmp_path: Path,
    monkeypatch,
    swap_kind: str,
    expected_code: str,
):
    from vip_fvs import multi_source_index as module

    source = tmp_path / "source.mp4"
    payload = b"legitimate-source-bytes"
    source.write_bytes(payload)
    index_root = tmp_path / "index"
    harness = _persistent_harness(monkeypatch, index_root=index_root)
    real_digest_file = module._digest_file
    extra_link = tmp_path / "extra_link.mp4"

    def _swap_after_digest(path: Path) -> str:
        digest = real_digest_file(path)
        if Path(path) == source:
            _apply_link_swap(source, extra_link, swap_kind, payload)
        return digest

    monkeypatch.setattr(module, "_digest_file", _swap_after_digest)
    try:
        result = _persistent_invoke(
            _manifest((_entry(source, "rev-link", payload),)), harness, index_root
        )
    finally:
        extra_link.unlink(missing_ok=True)

    assert result.results[0].disposition in {"FAILED", "REFUSED"}
    assert expected_code in (result.results[0].error or "")
    assert harness[3] == []
    _assert_zero_persisted_artifacts(index_root, build_generation_spec(harness[1]))


def test_engine_without_expected_source_sha256_parameter_fails_closed(tmp_path: Path):
    source = tmp_path / "source.mp4"
    source.write_bytes(b"manifest-bytes")
    entry = _entry(source, "rev-legacy", b"manifest-bytes")
    calls = []

    class _LegacyEngine:
        def build_generation_spec(self, space):
            return SimpleNamespace(generation_id="gen-legacy", space_id="space-legacy")

        def index_source(self, *args):
            calls.append(args[0])
            raise AssertionError("legacy engine must not be invoked")

    with pytest.raises(ValueError, match="ENGINE_SOURCE_DIGEST_UNSUPPORTED"):
        _invoke(
            _manifest((entry,)), _LegacyEngine(), tmp_path / "index", lambda _e: True
        )
    assert calls == []
