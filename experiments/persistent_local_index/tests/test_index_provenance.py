"""Source and source-native timing provenance checks for synthetic indexing."""
from pathlib import Path

import pytest

from persistent_local_index.indexer import index_one_source
from persistent_local_index.media import probe_stream, sample_one_pass, sha256_file
from persistent_local_index.storage import connect_db, open_or_create_generation

from conftest import make_image_embedder, make_spec, requires_ffmpeg, synth_video

pytestmark = requires_ffmpeg


@pytest.fixture()
def index_root(tmp_path: Path) -> Path:
    return tmp_path / "index-root"


def test_index_rows_bind_source_stream_pts_and_timebase(index_root: Path, tmp_path: Path):
    video = synth_video(tmp_path / "media" / "source.mp4", seconds=10.0)
    spec = make_spec()
    generation = open_or_create_generation(index_root, spec)
    result = index_one_source(video, generation, spec, make_image_embedder())
    stream = probe_stream(video)
    samples = sample_one_pass(video, spec.sampling_interval_seconds, tmp_path / "expected")
    conn = connect_db(generation)
    rows = conn.execute(
        "SELECT row_id, source_sha256, stream_index, pts, timebase_num, timebase_den "
        "FROM samples ORDER BY row_id"
    ).fetchall()
    generation_id = conn.execute(
        "SELECT generation_id FROM generation_state WHERE singleton=1"
    ).fetchone()[0]
    conn.close()
    assert result.disposition == "INDEXED"
    assert result.source_sha256 == sha256_file(video)
    assert generation_id == spec.generation_id
    assert [tuple(row) for row in rows] == [
        (result.row_start + offset, result.source_sha256, stream.stream_index,
         frame.pts, frame.timebase_num, frame.timebase_den)
        for offset, frame in enumerate(samples)
    ]
