"""Failure recovery while acquiring a verified generation for resume."""

import pytest

from persistent_local_index import indexer as indexer_module


def test_resume_releases_creation_lock_if_path_resolution_fails(tmp_path, monkeypatch):
    from types import SimpleNamespace

    spec = SimpleNamespace(schema_version=2, provenance_contract_version=1, generation_id="test")
    target = tmp_path / "generations" / spec.generation_id
    target.mkdir(parents=True)
    (target / "manifest.json").touch()
    lock_path = target.parent / ".creation.lock"
    lock_path.touch()

    def interrupted(_target):
        raise OSError("path lookup failed")

    monkeypatch.setattr(indexer_module, "generation_paths", interrupted)
    with pytest.raises(OSError, match="path lookup failed"):
        with indexer_module._index_generation_lock(
            tmp_path, spec, session=None, base_attestation_sha256="a" * 64,
        ):
            pytest.fail("resume must fail before opening the index")
    with indexer_module.WriterLock(lock_path):
        pass
