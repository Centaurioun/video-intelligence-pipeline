"""Tests for Rank 3 synchronous indexing quick wins in indexer.py.

Covers single-probe reuse, single-pass FFmpeg thumbnail emission without Pillow
re-decoding, configurable batch_size/sync_per_batch forwarding and validation,
and V2 authentic session gate compatibility.
"""
from __future__ import annotations

from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image
import pytest

import persistent_local_index.indexer as indexer_module
from persistent_local_index.indexer import index_inputs, index_one_source
import persistent_local_index.media as media_module
from persistent_local_index.model_profile import PROFILE_PROCESSOR_ASSETS, ModelProfile
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from persistent_local_index import siglip2_native
from persistent_local_index.storage import (
    _V2_WRITE_PERMIT,
    connect_db,
    open_or_create_generation,
)

from conftest import (  # noqa: E402
    make_image_embedder,
    make_spec,
    requires_ffmpeg,
    synth_video,
)

pytestmark = requires_ffmpeg


@pytest.fixture()
def index_root(tmp_path: Path) -> Path:
    return tmp_path / "index-root"


def test_index_one_source_probes_once_and_does_not_call_pillow_make_thumbnail(
    index_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    video = synth_video(tmp_path / "media" / "land.mp4", size="320x180", seconds=6.0)
    small_video = synth_video(tmp_path / "media" / "small.mp4", size="80x40", seconds=6.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    probe_calls: list[Path] = []
    real_probe = media_module.probe_stream

    def spy_probe(path: Path, *, stream_index: int | None = None):
        probe_calls.append(Path(path))
        return real_probe(path, stream_index=stream_index)

    def forbidden_thumb(*_a, **_k):
        raise AssertionError("Pillow make_thumbnail must not be invoked during standard indexing")

    for mod in (media_module, indexer_module):
        monkeypatch.setattr(mod, "probe_stream", spy_probe)
        monkeypatch.setattr(mod, "make_thumbnail", forbidden_thumb)

    land_res = index_one_source(video, generation, spec, make_image_embedder())
    assert land_res.disposition == "INDEXED" and len(probe_calls) == 1
    small_res = index_one_source(small_video, generation, spec, make_image_embedder())
    assert small_res.disposition == "INDEXED" and len(probe_calls) == 2

    conn = connect_db(generation)
    rows = conn.execute("SELECT row_id, thumbnail_relpath FROM samples ORDER BY row_id").fetchall()
    conn.close()
    assert rows
    for row in rows:
        thumb_path = generation.root / row["thumbnail_relpath"]
        assert thumb_path.is_file()
        with Image.open(thumb_path) as im:
            expected = (160, 90) if row["row_id"] < land_res.row_end else (80, 40)
            assert (im.format, im.mode, im.size) == ("JPEG", "RGB", expected)


def test_index_inputs_forwards_batch_size_and_sync_per_batch_and_validates(
    index_root: Path, tmp_path: Path,
):
    media = tmp_path / "media"
    synth_video(media / "a.mp4", seconds=6.0)
    spec = make_spec()
    recorded: list[tuple[int, int, bool]] = []

    def batch_aware_embedder(paths, *, batch_size: int = 8, sync_per_batch: bool = False):
        recorded.append((len(paths), batch_size, sync_per_batch))
        return make_image_embedder()(paths)

    summary = index_inputs(
        media, index_root, spec, batch_aware_embedder, batch_size=16, sync_per_batch=True,
    )
    assert summary.indexed == 1 and len(recorded) == 1 and recorded[0][1:] == (16, True)
    for bad_name, kwargs, pattern in (
        ("bad-bs", {"batch_size": 0}, "INVALID_BATCH_SIZE"),
        ("bool-bs", {"batch_size": True}, "INVALID_BATCH_SIZE"),
        ("bad-sync", {"sync_per_batch": "yes"}, "INVALID_SYNC_PER_BATCH"),
    ):
        with pytest.raises(ValueError, match=pattern):
            index_inputs(media, tmp_path / bad_name, spec, batch_aware_embedder, **kwargs)
        assert not (tmp_path / bad_name).exists()


def _make_v2_authentic_spec_and_profile():
    assets = tuple((n, "a" * 64) for n in sorted(PROFILE_PROCESSOR_ASSETS["vip-v2-siglip2-base-224"]))
    payload = json.dumps(
        {"identity_mapping": "vip-processor-assets-v1", "assets": [{"name": n, "sha256": d} for n, d in assets]},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    profile = ModelProfile(
        profile_id="vip-v2-siglip2-base-224", model_id="google/siglip2-base-patch16-224",
        family="siglip2", frozen_revision="1" * 40, weights_sha256="b" * 64,
        processor_asset_digests=assets, processor_digest=hashlib.sha256(payload.encode()).hexdigest(),
        image_preprocessing_digest="c" * 64, text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        image_size=224, patch_size=16, embedding_dim=768, output_dtype="float32", normalization="l2",
        loader_kind="siglip2-auto", device_backend="pytorch-cpu",
        precision_policy_id="siglip2-fp32-compute-fp32-output", precision_policy_version=1,
    )
    v2_space = SemanticSpace(
        model_identity=profile.model_id, frozen_revision=profile.frozen_revision,
        weights_sha256=profile.weights_sha256, processor_digest=profile.processor_digest,
        image_preprocessing_digest=profile.image_preprocessing_digest,
        text_preprocessing_contract=profile.text_preprocessing_contract,
        embedding_dim=profile.embedding_dim, dtype=profile.output_dtype, normalization=profile.normalization,
    )
    return profile, build_generation_spec(
        v2_space, sampling_interval_seconds=2.0, schema_version=2, provenance_contract_version=1,
    )


def test_v2_authentic_session_embed_images_passes_indexer_gate_with_batch_options(
    index_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
):
    profile, v2_spec = _make_v2_authentic_spec_and_profile()
    batch_sizes_seen: list[int] = []
    sync_calls: list[str] = []

    def _fake_features(**kwargs):
        rows = len(kwargs["images"])
        batch_sizes_seen.append(rows)
        tensor = SimpleNamespace(numpy=lambda: np.ones((rows, 768), dtype=np.float32))
        tensor.detach = tensor.float = lambda: tensor
        tensor.to = lambda _dev: tensor
        return tensor

    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(inference_mode=nullcontext))
    monkeypatch.setattr(siglip2_native, "_synchronize", lambda dev: sync_calls.append(dev))
    monkeypatch.setattr(siglip2_native, "_to_device", lambda inputs, _dev: dict(inputs))
    session = siglip2_native.AuthenticSiglip2Session(
        profile=profile, runtime_identity="test-authentic-v2",
        model=SimpleNamespace(get_image_features=_fake_features),
        processor=lambda images=None, **_k: {"images": images},
        device="mps", model_root=tmp_path, dimension=768,
        _loader_capability=siglip2_native._AUTHENTIC_SESSION_CAPABILITY,
    )
    video = synth_video(tmp_path / "media" / "v2.mp4", seconds=6.0)
    generation = open_or_create_generation(index_root, v2_spec, _v2_write_permit=_V2_WRITE_PERMIT)
    result = index_one_source(
        video, generation, v2_spec, session.embed_images,
        batch_size=2, sync_per_batch=False, _v2_write_permit=_V2_WRITE_PERMIT,
    )
    assert result.disposition == "INDEXED"
    assert batch_sizes_seen and max(batch_sizes_seen) <= 2
    assert sync_calls == ["mps"]
