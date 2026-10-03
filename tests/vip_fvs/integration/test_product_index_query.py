"""Product indexing/query orchestration contract over the stable B04 seam.

The fake engine records calls and returns deterministic records. These tests do
not decode media, load a model, or touch a provider.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import cli, coordinator
from vip_fvs.local_semantic import fake_runtime


class FakeEngine:
    def __init__(self) -> None:
        self.calls: list[tuple] = []
        self.spec = SimpleNamespace(
            generation_id="generation-0123456789",
            space_id="space-abcdef012345",
        )
        self.hit = SimpleNamespace(
            query="needle", rank=1, score=0.875, row_id=7,
            source_path="fixture.mp4", source_sha256="a" * 64,
            pts=9000, timebase_num=1, timebase_den=90000,
            timestamp_human="00:00:00.100", thumbnail_path=None,
            thumbnail_status="NOT_REQUESTED",
        )

    def build_generation_spec(self, space):
        self.calls.append(("build", space))
        return self.spec

    def index_source(self, source, index_root, spec, image_embedder):
        self.calls.append(("index", Path(source), Path(index_root), spec))
        return SimpleNamespace(generation_id=spec.generation_id, indexed=3,
                               skipped=1, reused=0, failed=0, results=())

    def query(self, index_root, spec, texts, text_embedder, *, top_k):
        self.calls.append(("query", Path(index_root), spec, tuple(texts), top_k))
        return {text: (self.hit,) for text in texts}


def _json_line(capsys) -> dict:
    output = capsys.readouterr().out.strip()
    assert output
    return json.loads(output)


def test_coordinator_indexes_and_queries_are_independent_and_have_provenance(tmp_path: Path) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"synthetic placeholder; fake engine never opens it")
    index_root = tmp_path / "index"
    engine = FakeEngine()
    runtime = fake_runtime()

    indexed = coordinator.index_local_source(
        source, index_root, runtime=runtime, engine=engine,
        invocation_ref="test:index:1",
    )
    assert [call[0] for call in engine.calls] == ["build", "index"]
    assert indexed["generation_id"] == engine.spec.generation_id
    assert indexed["semantic_space_id"] == engine.spec.space_id
    assert indexed["counts"] == {"indexed": 3, "skipped": 1, "reused": 0, "failed": 0}
    assert indexed["fake_mode"] is True
    assert indexed["invocation_ref"] == "test:index:1"

    engine.calls.clear()
    first = coordinator.query_local_index(
        "needle", index_root, runtime=runtime, engine=engine,
        top_k=2, invocation_ref="test:query:1",
    )
    assert [call[0] for call in engine.calls] == ["build", "query"]
    assert first["generation_id"] == engine.spec.generation_id
    assert first["semantic_space_id"] == engine.spec.space_id
    assert first["hits"][0]["source_sha256"] == "a" * 64
    assert first["invocation_ref"] == "test:query:1"


def test_query_repeats_are_read_only_and_do_not_index_or_embed_images(tmp_path: Path) -> None:
    engine = FakeEngine()
    runtime = fake_runtime()
    first = coordinator.query_local_index("needle", tmp_path / "index", runtime=runtime,
                                          engine=engine, top_k=1)
    first_calls = list(engine.calls)
    second = coordinator.query_local_index("needle", tmp_path / "index", runtime=runtime,
                                           engine=engine, top_k=1)
    assert first["generation_id"] == second["generation_id"]
    assert first["semantic_space_id"] == second["semantic_space_id"]
    assert first["hits"] == second["hits"]
    assert [call[0] for call in first_calls] == ["build", "query"]
    assert [call[0] for call in engine.calls] == ["build", "query", "build", "query"]
    assert all(call[0] != "index" for call in engine.calls)


def test_index_local_does_not_enter_refinement_editorial_render_or_qc(tmp_path: Path) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"placeholder")
    engine = FakeEngine()
    result = coordinator.index_local_source(source, tmp_path / "index", runtime=fake_runtime(),
                                             engine=engine)
    assert result["generation_id"] == engine.spec.generation_id
    assert [call[0] for call in engine.calls] == ["build", "index"]
    assert not {"refinement", "editorial", "render", "qc"} & set(result)


def test_real_mode_without_checked_runtime_fails_closed(tmp_path: Path) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"placeholder")
    engine = FakeEngine()
    with pytest.raises((TypeError, ValueError, RuntimeError), match="(?i)(runtime|semantic|embedder|required|checked)"):
        coordinator.index_local_source(source, tmp_path / "index", runtime=None, engine=engine)
    assert engine.calls == []


def test_cli_index_local_and_query_local_use_explicit_fake_mode_and_compact_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"placeholder")
    index_root = tmp_path / "index"
    engine = FakeEngine()
    indexed = {"generation_id": engine.spec.generation_id,
               "semantic_space_id": engine.spec.space_id,
               "counts": {"indexed": 3, "skipped": 1, "reused": 0, "failed": 0},
               "fake_mode": True}
    queried = {"generation_id": engine.spec.generation_id,
               "semantic_space_id": engine.spec.space_id,
               "hits": [{"source_sha256": "a" * 64, "rank": 1}], "fake_mode": True}
    calls: list[tuple] = []
    monkeypatch.setattr(cli, "_index_local", lambda args: calls.append(("index", args)) or indexed,
                        raising=False)
    monkeypatch.setattr(cli, "_query_local", lambda args: calls.append(("query", args)) or queried,
                        raising=False)

    assert cli.main(["index-local", "--source", str(source), "--index-root", str(index_root),
                     "--fake-embedder"]) == 0
    index_output = capsys.readouterr().out.strip()
    assert index_output == json.dumps(indexed, sort_keys=True, separators=(",", ":"))
    assert cli.main(["query-local", "--query", "needle", "--index-root", str(index_root),
                     "--fake-embedder"]) == 0
    query_output = capsys.readouterr().out.strip()
    assert query_output == json.dumps(queried, sort_keys=True, separators=(",", ":"))
    assert [call[0] for call in calls] == ["index", "query"]
    assert "--source" not in cli._parser()._subparsers._group_actions[0].choices["query-local"].format_help()


@pytest.mark.parametrize("command,args", [
    ("index-local", ["--source", "source.mp4", "--index-root", "index"]),
    ("query-local", ["--query", "needle", "--index-root", "index"]),
])
def test_cli_real_mode_without_required_model_runtime_identity_fails_closed(
    command: str, args: list[str], capsys
) -> None:
    assert cli.main([command, *args]) == 1
    result = _json_line(capsys)
    assert result.get("error", "")
    assert "REAL_MODE_EXPLICIT_INPUTS_REQUIRED" in result["error"]


def test_cli_preserves_existing_commands() -> None:
    commands = cli._parser()._subparsers._group_actions[0].choices
    assert {"run", "prepare-real", "resume-real", "preview-real"} <= set(commands)
    assert {"index-local", "query-local"} <= set(commands)
