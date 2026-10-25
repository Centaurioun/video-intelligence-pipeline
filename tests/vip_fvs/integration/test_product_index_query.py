from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import pytest

from vip_fvs import coordinator
from vip_fvs.local_semantic import fake_runtime


@dataclass(frozen=True)
class FakeSourceResult:
    path: str
    source_sha256: str
    disposition: str
    row_start: int
    row_end: int
    error: str | None


@dataclass(frozen=True)
class FakeHit:
    query: str
    rank: int
    score: float
    row_id: int
    source_path: str
    source_sha256: str
    pts: int
    timebase_num: int
    timebase_den: int
    timestamp_human: str
    thumbnail_path: str | None
    thumbnail_status: str


class FakeIndexEngine:
    def __init__(self) -> None:
        self.index_calls: list[tuple[Path, Path, object]] = []
        self.query_calls: list[tuple[Path, tuple[str, ...], object]] = []

    def build_generation_spec(self, space):
        return SimpleNamespace(
            generation_id="generation-synthetic", space_id="space-synthetic", space=space,
        )

    def index_source(self, source: Path, index_root: Path, spec, image_embedder):
        self.index_calls.append((source, index_root, image_embedder))
        return SimpleNamespace(
            indexed=1,
            skipped=0,
            reused=0,
            failed=0,
            results=(FakeSourceResult(
                path=str(source), source_sha256="a" * 64,
                disposition="INDEXED", row_start=0, row_end=1, error=None,
            ),),
        )

    def query(self, index_root: Path, spec, texts, text_embedder, *, top_k: int):
        normalized = tuple(texts)
        self.query_calls.append((index_root, normalized, text_embedder))
        return {
            text: (FakeHit(
                query=text, rank=1, score=0.75, row_id=0, source_path="synthetic.mp4",
                source_sha256="a" * 64, pts=40, timebase_num=1, timebase_den=25,
                timestamp_human="00:00:01.600", thumbnail_path=None,
                thumbnail_status="MISSING",
            ),)
            for text in normalized
        }


def test_index_and_query_are_separate_repeatable_and_provenance_preserving(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    index = getattr(coordinator, "index_local_source", None)
    query = getattr(coordinator, "query_local_index", None)
    assert callable(index), "coordinator must expose index_local_source"
    assert callable(query), "coordinator must expose query_local_index"

    def forbidden_pipeline(*args, **kwargs):
        raise AssertionError("index/query must not enter editorial, render, or QC orchestration")

    monkeypatch.setattr(coordinator, "run_vertical_slice", forbidden_pipeline, raising=False)
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic fixture; injected engine never decodes it")
    index_root = tmp_path / "index"
    runtime = fake_runtime()
    engine = FakeIndexEngine()

    indexed = index(source, index_root, runtime=runtime,
                    semantic_space=runtime.semantic_space, engine=engine)
    first = query(index_root, "harbor", runtime=runtime,
                  semantic_space=runtime.semantic_space, engine=engine, top_k=3)
    second = query(index_root, "harbor", runtime=runtime,
                   semantic_space=runtime.semantic_space, engine=engine, top_k=3)

    assert indexed["operation"] == "index-local"
    assert indexed["generation_id"] == engine.build_generation_spec(runtime.semantic_space).generation_id
    assert indexed["space_id"] == engine.build_generation_spec(runtime.semantic_space).space_id
    assert (indexed["indexed"], indexed["skipped"], indexed["reused"], indexed["failed"]) == (1, 0, 0, 0)
    assert indexed["results"][0]["source_sha256"] == "a" * 64
    assert indexed["runtime"] == {"fake": True, "runtime_identity": runtime.runtime_identity}
    assert first["generation_id"] == second["generation_id"]
    assert first["space_id"] == second["space_id"]
    assert first["hits"][0]["source_sha256"] == "a" * 64
    assert first["hits"][0]["query"] == "harbor"
    assert json.dumps(first, sort_keys=True, separators=(",", ":")) == json.dumps(
        second, sort_keys=True, separators=(",", ":"))
    assert len(engine.index_calls) == 1
    assert engine.index_calls[0][0:2] == (source, index_root)
    assert all(call[0:2] == (index_root, ("harbor",)) for call in engine.query_calls)
    assert engine.index_calls[0][2] is runtime.image_embedder
    assert all(call[2] is runtime.text_embedder for call in engine.query_calls)


def test_query_local_has_no_source_argument_and_never_indexes(tmp_path: Path) -> None:
    from vip_fvs import cli

    args = cli._parser().parse_args([
        "query-local", "--query", "harbor", "--index-root", str(tmp_path / "index"),
        "--fake-embedder",
    ])
    assert not hasattr(args, "source"), "query-local must not require a source path"

    runtime = fake_runtime()

    class ReadOnlyEngine(FakeIndexEngine):
        def index_source(self, *args, **kwargs):
            raise AssertionError("query-local must not index or decode source media")

    result = coordinator.query_local_index(
        args.index_root, args.query, runtime=runtime,
        semantic_space=runtime.semantic_space, engine=ReadOnlyEngine(),
    )
    assert result["operation"] == "query-local"
    assert result["query_count"] == 1


def test_cli_index_and_query_use_explicit_fake_runtime_and_emit_stable_json(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path,
) -> None:
    from vip_fvs import cli, semantic_index

    runtime = fake_runtime()
    engine = FakeIndexEngine()
    monkeypatch.setattr(cli, "_product_runtime", lambda args, *, index_operation: (runtime, None),
                        raising=False)
    monkeypatch.setattr(semantic_index, "PersistentLocalSemanticIndexEngine", lambda: engine)
    source = tmp_path / "synthetic.bin"
    source.write_bytes(b"synthetic fixture only")
    index_root = tmp_path / "index"

    assert cli.main([
        "index-local", "--source", str(source), "--index-root", str(index_root), "--fake-embedder",
    ]) == 0
    indexed = json.loads(capsys.readouterr().out)
    assert indexed["operation"] == "index-local"
    assert indexed["results"][0]["source_sha256"] == "a" * 64

    query_args = ["query-local", "--query", "harbor", "--index-root", str(index_root), "--fake-embedder"]
    assert cli.main(query_args) == 0
    first_text = capsys.readouterr().out
    assert cli.main(query_args) == 0
    second_text = capsys.readouterr().out
    first = json.loads(first_text)
    assert first["generation_id"] == "generation-synthetic"
    assert first["space_id"] == "space-synthetic"
    assert first["hits"][0]["query"] == "harbor"
    assert first_text == second_text
    assert len(engine.index_calls) == 1
    assert len(engine.query_calls) == 2


def test_real_index_cli_requires_explicit_authorization_before_runtime(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path,
) -> None:
    from vip_fvs import cli

    def forbidden_runtime(*args, **kwargs):
        raise AssertionError("real runtime opened without complete authorization inputs")

    monkeypatch.setattr(cli, "_real_runtime", forbidden_runtime)
    assert cli.main([
        "index-local", "--source", str(tmp_path / "source.mp4"),
        "--index-root", str(tmp_path / "index"),
    ]) == 1
    assert "REAL_MODE_EXPLICIT_INPUTS_REQUIRED" in capsys.readouterr().out


def test_real_index_cli_rejects_missing_authorization_file_before_runtime(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path,
) -> None:
    from vip_fvs import cli

    def forbidden_runtime(*args, **kwargs):
        raise AssertionError("real runtime opened before validating source authorization")

    monkeypatch.setattr(cli, "_real_runtime", forbidden_runtime)
    assert cli.main([
        "index-local", "--source", str(tmp_path / "source.mp4"),
        "--index-root", str(tmp_path / "index"),
        "--pilot-authorization", str(tmp_path / "missing-authorization.json"),
        "--output-root", str(tmp_path / "output"),
        "--model-root", str(tmp_path / "model"), "--model-identity", "model",
        "--model-revision", "revision", "--weights-sha256", "a" * 64,
    ]) == 1
    output = capsys.readouterr().out
    assert "INDEX_LOCAL_AUTHORIZATION_INVALID:" in output
    assert "missing-authorization.json" in output


def test_real_index_runtime_uses_same_file_authorization_loader_before_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> None:
    from vip_fvs import cli

    authorization_path = tmp_path / "invalid-authorization.json"
    authorization_path.write_text('{"revoked":"yes"}', encoding="utf-8")
    loaded_paths: list[Path] = []
    runtime_opened: list[bool] = []
    original_loader = coordinator.load_index_local_authorization

    def tracked_loader(path: str | Path):
        loaded_paths.append(Path(path))
        return original_loader(path)

    def forbidden_runtime(*args, **kwargs):
        runtime_opened.append(True)
        raise AssertionError("runtime opened before same-file authorization validation")

    monkeypatch.setattr(coordinator, "load_index_local_authorization", tracked_loader)
    monkeypatch.setattr(cli, "_real_runtime", forbidden_runtime)
    args = SimpleNamespace(
        model_root=str(tmp_path / "model"), model_identity="model",
        model_revision="revision", weights_sha256="a" * 64, device="cpu",
        fake_embedder=False, pilot_authorization=str(authorization_path),
        output_root=str(tmp_path / "output"), source=str(tmp_path / "source.mp4"),
        index_root=str(tmp_path / "index"),
    )

    with pytest.raises(ValueError, match="PILOT_AUTHORIZATION_REVOKED_FLAG_INVALID"):
        cli._product_runtime(args, index_operation=True)

    assert loaded_paths == [authorization_path]
    assert runtime_opened == []
