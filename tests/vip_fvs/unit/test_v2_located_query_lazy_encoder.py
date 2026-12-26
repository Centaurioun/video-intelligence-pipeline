"""Unit tests verifying lazy deferred encoder resolution in v2 located queries."""
from __future__ import annotations

from pathlib import Path

import pytest

from persistent_local_index import generation_provenance
from persistent_local_index.embedding import DeferredEncoder
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index.search import query_generation_with_locations
from persistent_local_index.storage import _V2_WRITE_PERMIT, open_or_create_generation


def _v2_spec():
    space = SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    return build_generation_spec(space, schema_version=2, provenance_contract_version=1)


def test_v2_located_query_empty_texts_and_empty_generation_skip_deferred_encoder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    spec = _v2_spec()
    index_root = tmp_path / "index"
    open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()

    attestations: list[str] = []
    monkeypatch.setattr(
        generation_provenance,
        "verify_generation_attestation",
        lambda _paths, expected: attestations.append(expected),
    )

    loaded: list[bool] = []
    deferred = DeferredEncoder(lambda: loaded.append(True))

    with pytest.raises(ValueError, match="NO_QUERIES"):
        query_generation_with_locations(
            index_root, spec, [], deferred, top_k=1, expected_attestation_sha256="d" * 64,
        )
    assert loaded == []
    assert attestations == ["d" * 64]

    result = query_generation_with_locations(
        index_root, spec, ["missing"], deferred, top_k=1, expected_attestation_sha256="e" * 64,
    )
    assert result == {"missing": ()}
    assert loaded == []
    assert attestations == ["d" * 64, "e" * 64]
