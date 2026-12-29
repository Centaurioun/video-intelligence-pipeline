"""RED integration contract for generated-fixture real-source preparation."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from vip_fvs.local_semantic import checked_runtime
from persistent_local_index.model_space import semantic_space_id
from vip_fvs.pilot_authorization import PilotAuthorization
from vip_fvs.real_source_probe import RealSourceProbeBinding
from vip_fvs.real_source_service import RealSourcePreparationRefusal, RealSourceRequest, prepare_real_source
from vip_fvs.review_bundle import ReviewBundle


def _runtime():
    from vip_fvs.retrieval_adapter import fake_semantic_space

    return checked_runtime(
        image_embedder=lambda paths: np.ones((len(paths), 768), dtype=np.float32),
        text_embedder=lambda texts: np.ones((len(texts), 768), dtype=np.float32),
        semantic_space=fake_semantic_space(),
        fake=False,
        runtime_identity="test-injected-semantic-runtime/v1",
    )


def _injected_stream_runtime():
    runtime = _runtime()
    return replace(
        runtime,
        semantic_space=replace(
            runtime.semantic_space, model_identity="vip-fvs-injected-synthetic-test"
        ),
    )


def _auth(source: Path, index: Path, output: Path, runtime, query: str = "target phrase",
          selected_stream_index: int = 0) -> PilotAuthorization:
    from vip_fvs.pilot_authorization import AUTHORIZATION_V3, index_digest, query_digest, record_digest

    space = runtime.semantic_space
    body = {"schema_version": AUTHORIZATION_V3,
            "source_path": str(source.resolve()), "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "purpose": "generated-test-only", "model_root": str((output.parent / "model").resolve()),
            "model_revision": space.frozen_revision, "weights_sha256": space.weights_sha256,
            "runtime_root": str((output.parent / "runtime").resolve()), "index_root": str(index.resolve()),
            "output_root": str(output.resolve()),
            "allowed_stages": ["decode", "embed", "index", "probe", "retrieve", "refine"],
            "authorization_id": "auth-test", "source_revision_id": "rev-generated-1",
            "query_digest": query_digest(query),
            "model_identity": space.model_identity, "semantic_space_id": semantic_space_id(space),
            "index_digest": index_digest(index),
            "local_only": True, "expires_at": "2099-01-01T00:00:00+00:00", "revoked": False,
            "selected_stream_index": selected_stream_index,
            "policy_digest": "1" * 64, "scope_digest": "2" * 64}
    return PilotAuthorization(
        source_path=Path(body["source_path"]),
        source_sha256=body["source_sha256"],
        purpose=body["purpose"],
        model_root=Path(body["model_root"]),
        model_revision=body["model_revision"],
        weights_sha256=body["weights_sha256"],
        runtime_root=Path(body["runtime_root"]),
        index_root=Path(body["index_root"]),
        output_root=Path(body["output_root"]),
        allowed_stages=tuple(body["allowed_stages"]),
        authorization_id=body["authorization_id"],
        source_revision_id=body["source_revision_id"],
        query_digest=body["query_digest"],
        semantic_space_id=body["semantic_space_id"],
        model_identity=body["model_identity"],
        index_digest=body["index_digest"],
        local_only=body["local_only"],
        expires_at=body["expires_at"],
        revoked=body["revoked"],
        selected_stream_index=body["selected_stream_index"],
        policy_digest=body["policy_digest"],
        scope_digest=body["scope_digest"],
        record_digest=record_digest(body),
        schema_version=AUTHORIZATION_V3,
    )


def _prepare_stubbed_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, config: dict
) -> tuple[ReviewBundle, str, object]:
    from gate3.fixturegen import build_mp4

    source = tmp_path / config["filename"]
    source.write_bytes(build_mp4(media_timescale=1000, sample_deltas=config["sample_deltas"]))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    run_dir = tmp_path / "run"
    probe = RealSourceProbeBinding(
        source_path=source, source_revision_id="rev-generated-1", source_sha256=source_digest,
        source_byte_count=source.stat().st_size, selected_stream_index=0, timebase_num=1, timebase_den=1000,
        ffprobe_json={
            "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
            "stream_index": 0,
            "frames": [{"stream_index": 0, "best_effort_timestamp": str(t)} for t in config["frame_pts"]],
        },
        probe_digest=config["probe_digest"], probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
        canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr(
        "vip_fvs.real_source_service.probe_real_source",
        lambda path, **kw: replace(
            probe, source_path=Path(path),
            source_locator=kw["source_locator"], snapshot_evidence=kw["snapshot_evidence"],
        ),
    )
    request_runtime = _runtime()
    hit_pts = config["hit_pts"]
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        lambda measured, *a, **k: SimpleNamespace(
            space_id=semantic_space_id(request_runtime.semantic_space),
            generation_id="generated-generation-v5",
            hits=(SimpleNamespace(
                source_sha256=source_digest, source_path=str(measured.source_path),
                rank=1, score=0.9, pts=hit_pts, stream_index=0, timebase_num=1, timebase_den=1000,
                timestamp_human=f"00:00:00.{hit_pts:03d}",
            ),),
        ),
    )
    request = RealSourceRequest(
        source_path=source, query="target phrase",
        authorization=_auth(source, tmp_path / "index", tmp_path / "out", request_runtime),
        runtime=request_runtime, index_root=tmp_path / "index", output_root=tmp_path / "out",
        run_dir=run_dir, source_revision_id="rev-generated-1", attempt_id=config["attempt_id"],
        selected_stream_index=0, model_root=tmp_path / "model",
        source_snapshot_root=tmp_path / "snapshot-store",
        max_source_bytes=1_000_000, max_store_bytes=2_000_000,
    )
    result = prepare_real_source(request)
    return (result.bundle if hasattr(result, "bundle") else result), source_digest, request_runtime


def test_prepare_real_source_seals_awaiting_editorial_bundle_without_synthetic_probe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "vip_fvs.source_adapter._synthetic_probe",
        lambda *a, **k: pytest.fail("real preparation used synthetic probe"),
    )
    bundle, source_digest, request_runtime = _prepare_stubbed_source(
        tmp_path,
        monkeypatch,
        {
            "filename": "generated-real-source.mp4",
            "sample_deltas": (40, 40, 40),
            "frame_pts": (40, 80),
            "hit_pts": 40,
            "probe_digest": "b" * 64,
            "attempt_id": "attempt-generated-1",
        },
    )
    assert isinstance(bundle, ReviewBundle)
    payload = bundle.payload
    assert payload["review_status"] == "AWAITING_EDITORIAL_DECISION"
    assert payload["decision"] is None
    assert payload["source"]["source_sha256"] == source_digest
    assert payload["source"]["selected_stream_index"] == 0
    assert payload["candidate"]["evidence_class"] == "MATCHED"
    assert payload["candidate"]["binding_eligible"] is False
    assert payload["refinement"]["status"] == "MEASURED"
    assert payload["refinement"]["evidence_class"] == "MEASURED"
    assert payload["refinement"]["source_pts_interval"]["time_domain"] == "source_pts"
    assert payload["refinement"]["timebase"] == {"num": 1, "den": 1000}
    assert payload["refinement"]["source_pts_interval"]["start"] == 40
    assert payload["refinement"]["source_pts_interval"]["end"] == 80
    assert payload["presentation"] == {"display_only": True, "start_seconds": 0.04, "end_seconds": 0.08}
    assert payload["generation"]["semantic_space_id"] == semantic_space_id(request_runtime.semantic_space)
    assert payload["generation"]["generation_id"] == "generated-generation-v5"


def test_prepare_real_source_projects_zero_offset_bframe_display_seconds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "vip_fvs.source_adapter._synthetic_probe",
        lambda *a, **k: pytest.fail("real preparation used synthetic probe"),
    )
    bundle, _, _ = _prepare_stubbed_source(
        tmp_path,
        monkeypatch,
        {
            "filename": "generated-bframe-source.mp4",
            "sample_deltas": (40, 40, 40),
            "frame_pts": (0, 120, 40, 80),
            "hit_pts": 0,
            "probe_digest": "d" * 64,
            "attempt_id": "attempt-generated-bframe-1",
        },
    )
    payload = bundle.payload
    assert payload["refinement"]["source_pts_interval"]["start"] == 0
    assert payload["refinement"]["source_pts_interval"]["end"] == 40
    assert payload["refinement"]["timebase"] == {"num": 1, "den": 1000}
    assert payload["presentation"] == {
        "display_only": True,
        "start_seconds": float(Fraction(0, 1000)),
        "end_seconds": float(Fraction(40, 1000)),
    }


def test_prepare_real_source_projects_bframe_decode_order_pts_and_display_seconds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle, _, _ = _prepare_stubbed_source(
        tmp_path,
        monkeypatch,
        {
            "filename": "generated-bframe-order.mp4",
            "sample_deltas": (250, 250, 250, 250, 250),
            "frame_pts": (0, 1000, 250, 750, 500),
            "hit_pts": 250,
            "probe_digest": "d" * 64,
            "attempt_id": "attempt-bframe-1",
        },
    )
    payload = bundle.payload
    assert payload["refinement"]["source_pts_interval"] == {
        "start": 250,
        "end": 500,
        "time_domain": "source_pts",
        "endpoint_semantics": "half_open",
    }
    assert payload["presentation"] == {"display_only": True, "start_seconds": 0.25, "end_seconds": 0.5}


def _create_audio_first_video_fixture(tmp_path: Path) -> Path:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None
    source = tmp_path / "audio-first.mp4"
    subprocess.run(
        [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000:d=1",
            "-f", "lavfi", "-i", "color=c=red:s=64x48:r=2:d=1",
            "-map", "0:a:0", "-map", "1:v:0", "-c:a", "aac", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-shortest", str(source),
        ],
        check=True,
    )
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=index,codec_type",
         "-of", "json", str(source)],
        check=True, capture_output=True, text=True,
    )
    streams = json.loads(probe.stdout)["streams"]
    assert [(row["index"], row["codec_type"]) for row in streams] == [
        (0, "audio"), (1, "video")
    ]
    return source


def _first_stream_pts(probe_binding: RealSourceProbeBinding) -> int:
    from vip_fvs.ffprobe_frame_rows import normalized_frame_rows

    return next(
        int(row["best_effort_timestamp"])
        for row in normalized_frame_rows(probe_binding.ffprobe_json)
        if int(row["stream_index"]) == probe_binding.selected_stream_index
        and row.get("best_effort_timestamp") is not None
    )


class _PersistedSyntheticEngine:
    """Persist one measured-stream synthetic row, then use production SQL query."""

    def __init__(self, tmp_path: Path) -> None:
        self._tmp_path = tmp_path
        self.probe_binding: RealSourceProbeBinding | None = None
        self.persisted_sample: dict[str, int] = {}
        self.product_hits: list = []

    def build_generation_spec(self, space):
        from persistent_local_index.model_space import build_generation_spec

        return build_generation_spec(space)

    def index_source(self, input_path, root, spec, image_embedder):
        from persistent_local_index.storage import (
            PersistedSample,
            append_source_segment,
            connect_db,
            open_or_create_generation,
        )

        assert self.probe_binding is not None
        generation = open_or_create_generation(root, spec)
        source_path = Path(input_path)
        digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
        size_bytes = source_path.stat().st_size
        pts = _first_stream_pts(self.probe_binding)
        tb_num, tb_den = self.probe_binding.timebase_num, self.probe_binding.timebase_den
        stream_idx = self.probe_binding.selected_stream_index
        self.persisted_sample.update(
            pts=pts, timebase_num=tb_num, timebase_den=tb_den, stream_index=stream_idx
        )
        vector = np.zeros((1, spec.space.embedding_dim), dtype=np.float32)
        vector[0, 0] = 1.0
        stage = self._tmp_path / "thumbnail.stage"
        stage.write_bytes(b"synthetic thumbnail placeholder")
        pts_time = pts * tb_num / tb_den
        conn = connect_db(generation)
        try:
            append_source_segment(
                generation, conn, source_sha256=digest,
                source_metadata={
                    "source_revision": "rev-generated-1", "size_bytes": size_bytes,
                    "stream_index": stream_idx, "codec": "h264", "width": 64, "height": 48,
                    "timebase_num": tb_num, "timebase_den": tb_den, "duration_seconds": 1.0,
                },
                samples=[PersistedSample(
                    pts=pts, timebase_num=tb_num, timebase_den=tb_den, pts_time=pts_time,
                    timestamp_human=f"00:00:{pts_time:06.3f}", thumbnail_stage_path=stage,
                )],
                normalized_vectors=vector, expected_dim=spec.space.embedding_dim,
                stream_index=stream_idx,
            )
            with conn:
                conn.execute(
                    "INSERT INTO source_locations (path,source_sha256,last_observed_size,"
                    "last_observed_mtime_ns,last_observed_at) VALUES (?,?,?,?,?)",
                    (str(source_path.resolve()), digest, size_bytes, 0, "2026-11-06T00:00:00+00:00"),
                )
        finally:
            conn.close()

    def query(self, root, spec, texts, text_embedder, *, top_k):
        from persistent_local_index.search import query_generation

        return query_generation(root, spec, texts, text_embedder, top_k=top_k)

    def retrieve_from_persisted_index(self, binding, query, root, **kwargs):
        from vip_fvs.retrieval_adapter import retrieve as product_retrieve

        self.probe_binding = binding
        runtime = kwargs["runtime"]
        retrieval = product_retrieve(
            binding, query, root, top_k=kwargs["top_k"], fake_embedder=False,
            image_embedder=runtime.image_embedder, text_embedder=runtime.text_embedder,
            semantic_space=runtime.semantic_space, invocation_ref=kwargs["invocation_ref"],
            engine=self,
        )
        self.product_hits.extend(retrieval.hits)
        return retrieval


@pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None,
    reason="synthetic stream fixture requires ffmpeg and ffprobe",
)
def test_prepare_real_source_carries_persisted_audio_first_video_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exercise persisted SQLite stream identity through default product query and prepare."""
    source = _create_audio_first_video_fixture(tmp_path)
    runtime = _injected_stream_runtime()
    index_root = tmp_path / "index"
    output_root = tmp_path / "output"
    engine = _PersistedSyntheticEngine(tmp_path)
    monkeypatch.setattr(
        "vip_fvs.real_source_service.retrieve_local_semantic",
        engine.retrieve_from_persisted_index,
    )
    result = prepare_real_source(
        RealSourceRequest(
            source_path=source, query="target phrase",
            authorization=_auth(source, index_root, output_root, runtime, selected_stream_index=1),
            runtime=runtime, index_root=index_root, output_root=output_root,
            run_dir=tmp_path / "run", source_revision_id="rev-generated-1",
            attempt_id="attempt-audio-first-1", selected_stream_index=1,
            probe_executable=Path(shutil.which("ffprobe")),
            model_root=tmp_path / "model", source_snapshot_root=tmp_path / "snapshot-store",
            max_source_bytes=1_000_000, max_store_bytes=2_000_000,
        )
    )
    payload = result.bundle.payload
    assert len(engine.product_hits) == 1
    assert engine.product_hits[0].pts == engine.persisted_sample["pts"]
    assert engine.product_hits[0].timebase_num == engine.persisted_sample["timebase_num"]
    assert engine.product_hits[0].timebase_den == engine.persisted_sample["timebase_den"]
    assert engine.product_hits[0].stream_index == engine.persisted_sample["stream_index"] == 1
    assert payload["source"]["selected_stream_index"] == 1
    assert payload["refinement"]["selected_stream_index"] == 1
    assert payload["refinement"]["timebase"]["num"] > 0
    assert payload["refinement"]["timebase"]["den"] > 0
    assert payload["refinement"]["source_pts_interval"]["start"] < payload[
        "refinement"
    ]["source_pts_interval"]["end"]
    tb = payload["refinement"]["timebase"]
    interval = payload["refinement"]["source_pts_interval"]
    assert payload["presentation"] == {
        "display_only": True,
        "start_seconds": float(Fraction(interval["start"] * tb["num"], tb["den"])),
        "end_seconds": float(Fraction(interval["end"] * tb["num"], tb["den"])),
    }


def test_prepare_real_source_fails_closed_on_retrieval_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source = tmp_path / "generated-real-source.mp4"
    source.write_bytes(b"generated fixture bytes for retrieval failure")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    run_dir = tmp_path / "run"
    probe = RealSourceProbeBinding(
        source_path=source, source_revision_id="rev-generated-1", source_sha256=digest,
        source_byte_count=source.stat().st_size, selected_stream_index=0, timebase_num=1,
        timebase_den=1000, ffprobe_json={"streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}], "stream_index": 0, "pts_ticks": [40, 80]},
        probe_digest="c" * 64, probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"), canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr("vip_fvs.real_source_service.probe_real_source", lambda path, **kw: __import__("dataclasses").replace(probe, source_path=Path(path), source_locator=kw["source_locator"], snapshot_evidence=kw["snapshot_evidence"]))
    monkeypatch.setattr("vip_fvs.real_source_service.retrieve_local_semantic", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("index failed")))
    request = RealSourceRequest(
        source_path=source, query="target phrase", authorization=_auth(source, tmp_path / "index", tmp_path / "out", _runtime()), runtime=_runtime(),
        index_root=tmp_path / "index", output_root=tmp_path / "out", run_dir=run_dir,
        source_revision_id="rev-generated-1", attempt_id="attempt-generated-1", selected_stream_index=0,
            model_root=tmp_path / "model", source_snapshot_root=tmp_path / "snapshot-store",
            max_source_bytes=1_000_000, max_store_bytes=2_000_000,
    )
    with pytest.raises(RealSourcePreparationRefusal, match="SEMANTIC_RETRIEVAL_FAILED"):
        prepare_real_source(request)


def test_prepare_real_source_content_bound_index_digest_symlink_relative_and_mutation_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from gate3.fixturegen import build_mp4
    from vip_fvs.pilot_authorization import index_digest, query_digest

    source = tmp_path / "generated-real-source.mp4"
    source.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()

    real_index = tmp_path / "real-index"
    gen_dir = real_index / "generations" / "gen-content-1"
    gen_dir.mkdir(parents=True)
    manifest_bytes = b'{"generation_id":"gen-content-1","sealed":true}\n'
    (gen_dir / "manifest.json").write_bytes(manifest_bytes)
    expected_index_digest = hashlib.sha256(manifest_bytes).hexdigest()
    assert index_digest(real_index) == expected_index_digest

    symlink_index = tmp_path / "symlink-index"
    symlink_index.symlink_to(real_index, target_is_directory=True)

    query_raw = "  café kite  "
    expected_query_digest = query_digest(query_raw)
    request_runtime = _runtime()

    def _run_prepare(index_arg: Path, attempt_id: str, run_name: str):
        run_dir = tmp_path / run_name
        probe = RealSourceProbeBinding(
            source_path=source,
            source_revision_id="rev-generated-1",
            source_sha256=source_digest,
            source_byte_count=source.stat().st_size,
            selected_stream_index=0,
            timebase_num=1,
            timebase_den=1000,
            ffprobe_json={
                "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
                "stream_index": 0,
                "frames": [
                    {"stream_index": 0, "best_effort_timestamp": "40"},
                    {"stream_index": 0, "best_effort_timestamp": "80"},
                ],
            },
            probe_digest="d" * 64,
            probe_artifact_ref=str(run_dir / "probe-canonical.json"),
            raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
            canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
            policy_identity="policy-real-source-test",
        )
        monkeypatch.setattr(
            "vip_fvs.real_source_service.probe_real_source",
            lambda path, **kw: __import__("dataclasses").replace(
                probe,
                source_path=Path(path),
                source_locator=kw["source_locator"],
                snapshot_evidence=kw["snapshot_evidence"],
            ),
        )
        monkeypatch.setattr(
            "vip_fvs.real_source_service.retrieve_local_semantic",
            lambda measured, *a, **k: SimpleNamespace(
                space_id=semantic_space_id(request_runtime.semantic_space),
                generation_id="gen-content-1",
                hits=(SimpleNamespace(
                    source_sha256=source_digest,
                    source_path=str(measured.source_path),
                    rank=1,
                    score=0.9,
                    pts=40,
                    stream_index=0,
                    timebase_num=1,
                    timebase_den=1000,
                    timestamp_human="00:00:00.040",
                ),),
            ),
        )
        out_dir = tmp_path / f"out-{run_name}"
        auth = _auth(source, real_index, out_dir, request_runtime, query=query_raw)
        request = RealSourceRequest(
            source_path=source,
            query=query_raw,
            authorization=auth,
            runtime=request_runtime,
            index_root=index_arg,
            output_root=out_dir,
            run_dir=run_dir,
            source_revision_id="rev-generated-1",
            attempt_id=attempt_id,
            selected_stream_index=0,
            model_root=tmp_path / "model",
            source_snapshot_root=tmp_path / "snapshot-store",
            max_source_bytes=1_000_000,
            max_store_bytes=2_000_000,
        )
        return prepare_real_source(request)

    # 1) Symlinked index_root succeeds and records content-bound manifest digest + canonical query digest.
    sym_result = _run_prepare(symlink_index, "attempt-symlink", "run-symlink")
    assert sym_result.bundle.payload["generation"]["index_digest"] == expected_index_digest
    assert sym_result.bundle.payload["query"]["digest"] == expected_query_digest

    # 2) Relative index_root also succeeds and records identical digests.
    monkeypatch.chdir(tmp_path)
    rel_result = _run_prepare(Path("real-index"), "attempt-relative", "run-relative")
    assert rel_result.bundle.payload["generation"]["index_digest"] == expected_index_digest
    assert rel_result.bundle.payload["query"]["digest"] == expected_query_digest

    # 3) Mutating manifest.json bytes at the same index_root path fails closed.
    auth_before_mutation = _auth(source, real_index, tmp_path / "out", request_runtime, query=query_raw)
    (gen_dir / "manifest.json").write_bytes(b'{"generation_id":"gen-content-1","sealed":false,"tampered":true}\n')
    with pytest.raises(RealSourcePreparationRefusal, match="PREPARE_AUTHORIZATION_INDEX_DIGEST_MISMATCH"):
        prepare_real_source(
            RealSourceRequest(
                source_path=source,
                query=query_raw,
                authorization=auth_before_mutation,
                runtime=request_runtime,
                index_root=real_index,
                output_root=tmp_path / "out",
                run_dir=tmp_path / "run-mutated",
                source_revision_id="rev-generated-1",
                attempt_id="attempt-mutated",
                selected_stream_index=0,
                model_root=tmp_path / "model",
                source_snapshot_root=tmp_path / "snapshot-store",
                max_source_bytes=1_000_000,
                max_store_bytes=2_000_000,
            )
        )


def test_prepare_real_source_empty_pre_build_index_transitions_to_sealed_manifest_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from gate3.fixturegen import build_mp4
    from vip_fvs.pilot_authorization import EMPTY_INDEX_DIGEST

    source = tmp_path / "generated-empty-init.mp4"
    source.write_bytes(build_mp4(media_timescale=1000, sample_deltas=(40, 40, 40)))
    source_digest = hashlib.sha256(source.read_bytes()).hexdigest()
    empty_index = tmp_path / "fresh-index"
    run_dir = tmp_path / "run-empty-init"
    request_runtime = _runtime()
    auth = _auth(source, empty_index, tmp_path / "out", request_runtime)
    assert auth.index_digest == EMPTY_INDEX_DIGEST

    probe = RealSourceProbeBinding(
        source_path=source,
        source_revision_id="rev-generated-1",
        source_sha256=source_digest,
        source_byte_count=source.stat().st_size,
        selected_stream_index=0,
        timebase_num=1,
        timebase_den=1000,
        ffprobe_json={
            "streams": [{"index": 0, "codec_type": "video", "time_base": "1/1000"}],
            "stream_index": 0,
            "frames": [
                {"stream_index": 0, "best_effort_timestamp": "40"},
                {"stream_index": 0, "best_effort_timestamp": "80"},
            ],
        },
        probe_digest="e" * 64,
        probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        raw_probe_artifact_ref=str(run_dir / "probe-raw.json"),
        canonical_probe_artifact_ref=str(run_dir / "probe-canonical.json"),
        policy_identity="policy-real-source-test",
    )
    monkeypatch.setattr(
        "vip_fvs.real_source_service.probe_real_source",
        lambda path, **kw: __import__("dataclasses").replace(
            probe,
            source_path=Path(path),
            source_locator=kw["source_locator"],
            snapshot_evidence=kw["snapshot_evidence"],
        ),
    )

    created_manifest = b'{"generation_id":"gen-fresh-1","entries":1}\n'

    def _retrieve_and_build_index(measured, query, root, **kwargs):
        gen_dir = Path(root) / "generations" / "gen-fresh-1"
        gen_dir.mkdir(parents=True, exist_ok=True)
        (gen_dir / "manifest.json").write_bytes(created_manifest)
        return SimpleNamespace(
            space_id=semantic_space_id(request_runtime.semantic_space),
            generation_id="gen-fresh-1",
            hits=(SimpleNamespace(
                source_sha256=source_digest,
                source_path=str(measured.source_path),
                rank=1,
                score=0.95,
                pts=40,
                stream_index=0,
                timebase_num=1,
                timebase_den=1000,
                timestamp_human="00:00:00.040",
            ),),
        )

    monkeypatch.setattr("vip_fvs.real_source_service.retrieve_local_semantic", _retrieve_and_build_index)
    result = prepare_real_source(
        RealSourceRequest(
            source_path=source,
            query="target phrase",
            authorization=auth,
            runtime=request_runtime,
            index_root=empty_index,
            output_root=tmp_path / "out",
            run_dir=run_dir,
            source_revision_id="rev-generated-1",
            attempt_id="attempt-empty-init",
            selected_stream_index=0,
            model_root=tmp_path / "model",
            source_snapshot_root=tmp_path / "snapshot-store",
            max_source_bytes=1_000_000,
            max_store_bytes=2_000_000,
        )
    )
    assert result.bundle.payload["generation"]["index_digest"] == hashlib.sha256(created_manifest).hexdigest()

