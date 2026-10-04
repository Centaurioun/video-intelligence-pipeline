"""Product indexing/query orchestration contract over the stable B04 seam.

The fake engine records calls and returns deterministic records. These tests do
not decode media, load a model, or touch a provider.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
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
                               skipped=1, reused=0, failed=0,
                               results=(SimpleNamespace(
                                   path=str(source), source_sha256="b" * 64,
                                   disposition="INDEXED", row_start=0, row_end=3,
                                   error=None,
                               ),))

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
    assert indexed["results"][0]["source_sha256"] == "b" * 64
    assert indexed["results"][0]["disposition"] == "INDEXED"
    assert indexed["results"][0]["row_start"] == 0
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


def test_query_local_rejects_non_mapping_engine_result(tmp_path: Path) -> None:
    class MalformedResultEngine(FakeEngine):
        def query(self, index_root, spec, texts, text_embedder, *, top_k):
            self.calls.append(("query", Path(index_root), spec, tuple(texts), top_k))
            return [self.hit]

    engine = MalformedResultEngine()
    with pytest.raises(ValueError, match="SEMANTIC_INDEX_QUERY_RESULT_MAPPING_REQUIRED"):
        coordinator.query_local_index("needle", tmp_path / "index", runtime=fake_runtime(),
                                      engine=engine, top_k=1)
    assert [call[0] for call in engine.calls] == ["build", "query"]


@pytest.mark.parametrize("malformed_result", [{}, {"needle": None}, {"needle": []}])
def test_query_local_rejects_malformed_mapping_engine_result(
    tmp_path: Path, malformed_result: dict,
) -> None:
    class MalformedMappingEngine(FakeEngine):
        def query(self, index_root, spec, texts, text_embedder, *, top_k):
            self.calls.append(("query", Path(index_root), spec, tuple(texts), top_k))
            return malformed_result

    engine = MalformedMappingEngine()
    with pytest.raises(ValueError, match="SEMANTIC_INDEX_QUERY_RESULT_INVALID"):
        coordinator.query_local_index("needle", tmp_path / "index", runtime=fake_runtime(),
                                      engine=engine, top_k=1)
    assert [call[0] for call in engine.calls] == ["build", "query"]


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


@pytest.mark.parametrize("command,source_option", [("index-local", True), ("query-local", False)])
def test_cli_real_mode_requires_authorization_before_opening_runtime(
    command: str, source_option: bool, tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch, capsys,
) -> None:
    calls: list[str] = []
    source = tmp_path / "source.mp4"
    source.write_bytes(b"not opened")

    def unexpected_runtime(args):
        calls.append("runtime")
        return fake_runtime()

    monkeypatch.setattr(cli, "_real_runtime", unexpected_runtime)
    monkeypatch.setattr(coordinator, "index_local_source", lambda *a, **k: {"ok": True})
    monkeypatch.setattr(coordinator, "query_local_index", lambda *a, **k: {"ok": True})
    args = [command]
    if source_option:
        args += ["--source", str(source)]
    else:
        args += ["--query", "needle"]
    args += ["--index-root", str(tmp_path / "index"),
             "--model-root", str(tmp_path / "model"),
             "--model-identity", "model", "--model-revision", "r1",
             "--weights-sha256", "a" * 64]

    assert cli.main(args) == 1
    result = _json_line(capsys)
    assert "REAL_MEDIA_AUTHORIZATION_REQUIRED" in result["error"]
    assert calls == []


def test_index_local_rejects_revoked_extended_authorization_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys,
) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"authorized source fixture")
    index_root = tmp_path / "index"
    model_root = tmp_path / "model"
    runtime = fake_runtime()
    from persistent_local_index.model_space import semantic_space_id

    model_identity = runtime.semantic_space.model_identity
    model_revision = runtime.semantic_space.frozen_revision
    weights_sha256 = runtime.semantic_space.weights_sha256
    record = {
        "source_path": str(source.resolve()),
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "purpose": "local indexing",
        "model_root": str(model_root.resolve()),
        "model_revision": model_revision,
        "weights_sha256": weights_sha256,
        "runtime_root": str(model_root.resolve()),
        "index_root": str(index_root.resolve()),
        "output_root": str(index_root.resolve()),
        "allowed_stages": ["decode", "embed", "index"],
        "authorization_id": "auth-revoked-index",
        "source_revision_id": "source-revision-1",
        "model_identity": model_identity,
        "query_digest": "b" * 64,
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "index_digest": "d" * 64,
        "local_only": True,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "revoked": True,
        "selected_stream_index": None,
        "policy_digest": "e" * 64,
        "scope_digest": "f" * 64,
    }
    record["record_digest"] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    authorization_path = tmp_path / "pilot-authorization.json"
    authorization_path.write_text(json.dumps(record), encoding="utf-8")

    calls: list[str] = []

    def unexpected_runtime(args):
        calls.append("runtime")
        return runtime

    monkeypatch.setattr(cli, "_real_runtime", unexpected_runtime)
    monkeypatch.setattr(coordinator, "index_local_source", lambda *args, **kwargs: calls.append("index") or {})
    assert cli.main([
        "index-local", "--source", str(source), "--index-root", str(index_root),
        "--model-root", str(model_root), "--model-identity", model_identity,
        "--model-revision", model_revision, "--weights-sha256", weights_sha256,
        "--pilot-authorization", str(authorization_path),
    ]) == 1
    result = _json_line(capsys)
    assert "PILOT_AUTHORIZATION_REVOKED" in result["error"]
    assert calls == []


def test_query_local_rejects_caller_generated_policy_scope_provenance_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys,
) -> None:
    query = "needle"
    index_root = tmp_path / "index"
    model_root = tmp_path / "model"
    runtime = fake_runtime()
    from persistent_local_index.model_space import semantic_space_id

    record = {
        "authorization_id": "caller-generated-query-authorization",
        "local_only": True,
        "revoked": False,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "index_root": str(index_root),
        "model_root": str(model_root),
        "model_identity": "model-v1",
        "model_revision": "r1",
        "weights_sha256": "a" * 64,
        "query_digest": hashlib.sha256(json.dumps(query, separators=(",", ":")).encode()).hexdigest(),
        "semantic_space_id": semantic_space_id(runtime.semantic_space),
        "index_digest": hashlib.sha256(
            json.dumps(str(index_root.resolve()), separators=(",", ":")).encode()
        ).hexdigest(),
        "policy_digest": "1" * 64,
        "scope_digest": "2" * 64,
        "allowed_stages": ["embed", "retrieve"],
    }
    record["record_digest"] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    authorization_path = tmp_path / "query-authorization.json"
    authorization_path.write_text(json.dumps(record), encoding="utf-8")
    calls: list[str] = []
    monkeypatch.setattr(cli, "_real_runtime", lambda args: calls.append("runtime") or runtime)
    monkeypatch.setattr(coordinator, "query_local_index", lambda *args, **kwargs: calls.append("query") or {})

    assert cli.main([
        "query-local", "--query", query, "--index-root", str(index_root),
        "--model-root", str(model_root), "--model-identity", "model-v1",
        "--model-revision", "r1", "--weights-sha256", "a" * 64,
        "--pilot-authorization", str(authorization_path),
    ]) == 1
    result = _json_line(capsys)
    assert "QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE" in result["error"]
    assert calls == []


def test_cli_assigns_a_stable_invocation_ref_when_omitted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"placeholder")
    observed: list[str | None] = []

    def index_local(source_path, index_root, *, runtime, invocation_ref):
        observed.append(invocation_ref)
        return {"generation_id": "generation", "semantic_space_id": "space"}

    monkeypatch.setattr(cli, "_local_command_runtime", lambda args: fake_runtime())
    monkeypatch.setattr(coordinator, "index_local_source", index_local)
    assert cli.main(["index-local", "--source", str(source),
                     "--index-root", str(tmp_path / "index"), "--fake-embedder"]) == 0
    assert observed == ["vip-fvs:index-local"]


def test_query_authorization_without_provenance_is_rejected(tmp_path: Path) -> None:
    query = "needle"
    index_root = tmp_path / "index"
    model_root = tmp_path / "model"
    query_digest = hashlib.sha256(json.dumps(query, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    index_digest = hashlib.sha256(
        json.dumps(str(index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    record = {
        "authorization_id": "auth-query-1",
        "local_only": True,
        "revoked": False,
        "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
        "index_root": str(index_root),
        "model_root": str(model_root),
        "model_identity": "model-v1",
        "model_revision": "r1",
        "weights_sha256": "a" * 64,
        "query_digest": query_digest,
        "semantic_space_id": "b" * 64,
        "index_digest": index_digest,
        "policy_digest": "c" * 64,
        "scope_digest": "d" * 64,
        "allowed_stages": ["embed", "retrieve"],
    }
    record["record_digest"] = hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    ).hexdigest()
    authorization_path = tmp_path / "query-authorization.json"
    authorization_path.write_text(json.dumps(record), encoding="utf-8")
    args = SimpleNamespace(
        pilot_authorization=str(authorization_path), query=query,
        index_root=str(index_root), model_root=str(model_root),
        model_identity="model-v1", model_revision="r1", weights_sha256="a" * 64,
    )

    with pytest.raises(ValueError, match="QUERY_AUTHORIZATION_POLICY_SCOPE_PROVENANCE_UNAVAILABLE"):
        cli._load_query_authorization(args)


def test_cli_preserves_existing_commands() -> None:
    commands = cli._parser()._subparsers._group_actions[0].choices
    assert {"run", "prepare-real", "resume-real", "preview-real"} <= set(commands)
    assert {"index-local", "query-local"} <= set(commands)
