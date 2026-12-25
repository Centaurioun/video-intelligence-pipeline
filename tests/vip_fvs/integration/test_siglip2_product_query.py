from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import pytest


# --- SigLIP2 Base Model Space & Query-Local Wiring Tests -----------------------


def _create_siglip2_dummy_model(root: Path, *, omit_asset: str | None = None) -> str:
    from persistent_local_index.model_space import SIGLIP2_BASE_PROCESSOR_ASSETS

    root.mkdir(parents=True, exist_ok=True)
    weights = b"siglip2-base-dummy-weights-for-contract-testing"
    (root / "model.safetensors").write_bytes(weights)
    (root / "revision.txt").write_text("75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2\n", encoding="utf-8")
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        if name == omit_asset:
            continue
        (root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")
    return hashlib.sha256(weights).hexdigest()


@dataclass(frozen=True)
class _QueryAuthorizationContext:
    source: Path
    index_root: Path
    output_root: Path
    model_root: Path
    weights_sha256: str
    semantic_space: object
    semantic_space_id: str
    index_digest: str


@dataclass(frozen=True)
class _QueryAuthorizationOptions:
    revoked: bool = False
    expires_at: str = "2999-01-01T00:00:00+00:00"
    allowed_stages: tuple[str, ...] | None = None
    local_only: bool = True
    model_identity: str = "google/siglip2-base-patch16-224"
    index_digest: str | None = None
    semantic_space_id: str | None = None


def _query_authorization_context(tmp_path: Path) -> _QueryAuthorizationContext:
    from types import SimpleNamespace
    from persistent_local_index.model_space import semantic_space_id
    from vip_fvs import cli

    source = tmp_path / "source.mp4"
    source.write_bytes(b"source-content-for-auth")
    index_root = tmp_path / "index"
    model_root = tmp_path / "siglip2-model"
    weights_sha256 = _create_siglip2_dummy_model(model_root)
    _, space = cli._validate_real_model_space(SimpleNamespace(
        model_root=str(model_root),
        model_identity="google/siglip2-base-patch16-224",
        model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256=weights_sha256,
        device="cpu",
    ))
    index_digest = hashlib.sha256(
        json.dumps(str(index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return _QueryAuthorizationContext(
        source=source,
        index_root=index_root,
        output_root=tmp_path / "output",
        model_root=model_root,
        weights_sha256=weights_sha256,
        semantic_space=space,
        semantic_space_id=semantic_space_id(space),
        index_digest=index_digest,
    )


def _write_siglip2_query_auth(
    path: Path,
    context: _QueryAuthorizationContext,
    options: _QueryAuthorizationOptions = _QueryAuthorizationOptions(),
) -> None:
    from vip_fvs.pilot_authorization import _FIELDS, _PREPARE_FIELDS

    allowed_stages = options.allowed_stages
    if allowed_stages is None:
        allowed_stages = ("decode", "embed", "index", "query")
    record = {
        "source_path": str(context.source.resolve()),
        "source_sha256": hashlib.sha256(context.source.read_bytes()).hexdigest(),
        "purpose": "synthetic siglip2 test",
        "model_root": str(context.model_root.resolve()),
        "model_revision": "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "weights_sha256": context.weights_sha256,
        "runtime_root": str((path.parent / "runtime").resolve()),
        "index_root": str(context.index_root.resolve()),
        "output_root": str(context.output_root.resolve()),
        "allowed_stages": allowed_stages,
        "authorization_id": "pilot-auth-siglip2-test",
        "source_revision_id": "fixture-revision",
        "query_digest": "432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d",
        "semantic_space_id": (
            options.semantic_space_id
            if options.semantic_space_id is not None
            else context.semantic_space_id
        ),
        "model_identity": options.model_identity,
        "index_digest": (
            options.index_digest
            if options.index_digest is not None
            else context.index_digest
        ),
        "local_only": options.local_only,
        "expires_at": options.expires_at,
        "revoked": options.revoked,
        "selected_stream_index": 0,
        "policy_digest": "3" * 64,
        "scope_digest": "5" * 64,
    }
    assert set(record) | {"record_digest"} == _FIELDS | _PREPARE_FIELDS
    body = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    record["record_digest"] = hashlib.sha256(body.encode()).hexdigest()
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def test_validate_real_model_space_siglip2_base_accepts_six_asset_package(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli
    from persistent_local_index.model_space import SIGLIP2_BASE_PROCESSOR_ASSETS
    from persistent_local_index.siglip2_native import AUTHENTIC_TEXT_CONTRACT

    model_root = tmp_path / "siglip2-model"
    weights_sha256 = _create_siglip2_dummy_model(model_root)
    args = SimpleNamespace(
        model_root=str(model_root),
        model_identity="google/siglip2-base-patch16-224",
        model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256=weights_sha256,
        device="cpu",
    )
    spec, space = cli._validate_real_model_space(args)
    assert spec.processor_assets == SIGLIP2_BASE_PROCESSOR_ASSETS
    assert space.text_preprocessing_contract == AUTHENTIC_TEXT_CONTRACT
    assert space.embedding_dim == 768


def test_validate_real_model_space_siglip2_base_refuses_missing_tokenizer_model(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli

    model_root = tmp_path / "siglip2-model"
    weights_sha256 = _create_siglip2_dummy_model(model_root, omit_asset="tokenizer.model")
    args = SimpleNamespace(
        model_root=str(model_root),
        model_identity="google/siglip2-base-patch16-224",
        model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256=weights_sha256,
        device="cpu",
    )
    with pytest.raises(ValueError, match="MODEL_PROCESSOR_ASSET_MISSING:tokenizer.model"):
        cli._validate_real_model_space(args)


def test_validate_real_model_space_siglip2_base_never_demands_spiece_model(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli

    model_root = tmp_path / "siglip2-model"
    weights_sha256 = _create_siglip2_dummy_model(model_root)
    assert not (model_root / "spiece.model").is_file(), "spiece.model must not exist in SigLIP2 Base"
    args = SimpleNamespace(
        model_root=str(model_root),
        model_identity="google/siglip2-base-patch16-224",
        model_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        weights_sha256=weights_sha256,
        device="cpu",
    )
    spec, space = cli._validate_real_model_space(args)
    assert spec is not None
    assert space is not None


def test_query_local_cli_accepts_pilot_authorization_and_output_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli, coordinator

    context = _query_authorization_context(tmp_path)
    index_root, output_root = context.index_root, context.output_root
    auth_file = tmp_path / "auth.json"
    _write_siglip2_query_auth(auth_file, context)

    captured_query: dict[str, object] = {}

    def mock_query(idx_root, query, *, runtime, semantic_space, engine, top_k):
        captured_query["idx_root"] = idx_root
        captured_query["query"] = query
        captured_query["semantic_space"] = semantic_space
        captured_query["top_k"] = top_k
        return {"generation_id": "gen-siglip2-test", "space_id": "space-test", "query_count": 1, "hits": []}

    monkeypatch.setattr(coordinator, "query_local_index", mock_query)

    # Mock _real_runtime so we don't need real PyTorch model weights loading
    fake_rt = SimpleNamespace(fake=False, semantic_space=context.semantic_space)
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: fake_rt)

    exit_code = cli.main([
        "query-local",
        "--query", "arbitrary natural language search query",
        "--pilot-authorization", str(auth_file),
        "--output-root", str(output_root),
        "--index-root", str(index_root),
        "--device", "cpu",
    ])
    assert exit_code == 0
    assert captured_query["query"] == "arbitrary natural language search query"
    assert captured_query["idx_root"] == index_root.resolve()


def test_query_local_cli_rejects_revoked_or_expired_pilot_authorization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    index_root, output_root = context.index_root, context.output_root

    # Revoked authorization
    revoked_auth = tmp_path / "revoked_auth.json"
    _write_siglip2_query_auth(
        revoked_auth, context, _QueryAuthorizationOptions(revoked=True)
    )

    exit_code_rev = cli.main([
        "query-local",
        "--query", "any query",
        "--pilot-authorization", str(revoked_auth),
        "--index-root", str(index_root),
        "--output-root", str(output_root),
        "--device", "cpu",
    ])
    assert exit_code_rev != 0
    out_rev = capsys.readouterr().out
    assert "PILOT_AUTHORIZATION_REVOKED" in out_rev or "INDEX_LOCAL_AUTHORIZATION_INVALID" in out_rev

    # Expired authorization
    expired_auth = tmp_path / "expired_auth.json"
    _write_siglip2_query_auth(
        expired_auth, context,
        _QueryAuthorizationOptions(expires_at="2020-01-01T00:00:00+00:00"),
    )

    exit_code_exp = cli.main([
        "query-local",
        "--query", "any query",
        "--pilot-authorization", str(expired_auth),
        "--index-root", str(index_root),
        "--output-root", str(output_root),
        "--device", "cpu",
    ])
    assert exit_code_exp != 0
    out_exp = capsys.readouterr().out
    assert "PILOT_AUTHORIZATION_EXPIRED" in out_exp or "INDEX_LOCAL_AUTHORIZATION_INVALID" in out_exp


def _query_command_argv(
    command: str,
    context: _QueryAuthorizationContext,
    *,
    manifest: Path | None = None,
    auth_file: Path | None = None,
    output_root: Path | None = None,
    extra: list[str] | None = None,
) -> list[str]:
    argv = [command, "--query", "exploratory natural language query", "--index-root", str(context.index_root)]
    if command == "query-multi":
        assert manifest is not None
        argv.extend(["--manifest", str(manifest)])
    if auth_file is not None:
        argv.extend(["--pilot-authorization", str(auth_file)])
    if output_root is not None:
        argv.extend(["--output-root", str(output_root)])
    argv.extend(["--device", "cpu"])
    if extra:
        argv.extend(extra)
    return argv


@pytest.mark.parametrize("command", ["query-local", "query-multi"])
def test_real_mode_query_commands_reject_omitted_pilot_authorization_before_runtime(
    command: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")

    def fail_runtime(_args):
        pytest.fail("_real_runtime must never be called when --pilot-authorization is omitted")

    monkeypatch.setattr(cli, "_real_runtime", fail_runtime)

    exit_code = cli.main(_query_command_argv(
        command,
        context,
        manifest=manifest,
        extra=[
            "--model-root", str(context.model_root),
            "--model-identity", "google/siglip2-base-patch16-224",
            "--model-revision", "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            "--weights-sha256", context.weights_sha256,
        ],
    ))
    assert exit_code != 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["command"] == command
    assert payload["error"].startswith("REAL_MODE_EXPLICIT_INPUTS_REQUIRED:")
    assert "--pilot-authorization" in payload["error"]


def test_query_multi_cli_accepts_valid_pilot_authorization_and_output_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli, multi_source_retrieval, source_adapter

    context = _query_authorization_context(tmp_path)
    context.index_root.mkdir(parents=True, exist_ok=True)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    auth_file = tmp_path / "auth.json"
    _write_siglip2_query_auth(auth_file, context)

    @dataclass(frozen=True)
    class _StubMultiResult:
        manifest_digest: str
        generation_id: str
        space_id: str
        candidates: tuple[dict[str, object], ...]

    captured: dict[str, object] = {}
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: SimpleNamespace(
        fake=False, semantic_space=context.semantic_space
    ))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda path: {"manifest_path": str(path)})

    def mock_retrieve(idx_root, loaded_manifest, query, *, runtime, semantic_space, engine, top_k, **kwargs):
        captured["idx_root"] = idx_root
        captured["query"] = query
        captured["semantic_space"] = semantic_space
        return _StubMultiResult(
            manifest_digest="a" * 64,
            generation_id="gen-multi-test",
            space_id=context.semantic_space_id,
            candidates=({"rank": 1, "query": query},),
        )

    monkeypatch.setattr(multi_source_retrieval, "retrieve_multi_source", mock_retrieve)

    exit_code = cli.main(_query_command_argv(
        "query-multi",
        context,
        manifest=manifest,
        auth_file=auth_file,
        output_root=context.output_root,
    ))
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["operation"] == "query-multi"
    assert payload["runtime_mode"] == "real"
    assert payload["generation_id"] == "gen-multi-test"
    assert captured["idx_root"] == context.index_root
    assert captured["query"] == "exploratory natural language query"


@pytest.mark.parametrize("command", ["query-local", "query-multi"])
@pytest.mark.parametrize("link_kind,expected_error", [
    ("symlink", "PILOT_AUTHORIZATION_SYMLINK_REFUSED"),
    ("hardlink", "PILOT_AUTHORIZATION_HARDLINK_REFUSED"),
])
def test_query_cli_rejects_symlink_and_hardlink_pilot_authorization_before_runtime(
    command: str, link_kind: str, expected_error: str,
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture,
) -> None:
    import os
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    real_auth = tmp_path / "real_auth.json"
    _write_siglip2_query_auth(real_auth, context)
    linked_auth = tmp_path / f"{link_kind}_auth.json"
    if link_kind == "symlink":
        linked_auth.symlink_to(real_auth)
    else:
        os.link(real_auth, linked_auth)

    monkeypatch.setattr(
        cli, "_real_runtime",
        lambda _args: pytest.fail("_real_runtime must not be called for unsafe authorization link"),
    )

    exit_code = cli.main(_query_command_argv(
        command,
        context,
        manifest=manifest,
        auth_file=linked_auth,
        output_root=context.output_root,
    ))
    assert exit_code != 0
    payload = json.loads(capsys.readouterr().out)
    assert expected_error in payload["error"]


@pytest.mark.parametrize("options,expected_error", [
    (_QueryAuthorizationOptions(revoked=True), "PILOT_AUTHORIZATION_REVOKED"),
    (_QueryAuthorizationOptions(expires_at="2020-01-01T00:00:00+00:00"), "PILOT_AUTHORIZATION_EXPIRED"),
    (_QueryAuthorizationOptions(local_only=False), "PILOT_AUTHORIZATION_LOCAL_ONLY_REQUIRED"),
])
def test_query_multi_cli_rejects_revoked_expired_or_non_local_authorization_before_runtime(
    options: _QueryAuthorizationOptions, expected_error: str,
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture,
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    auth_file = tmp_path / "auth.json"
    _write_siglip2_query_auth(auth_file, context, options)

    monkeypatch.setattr(
        cli, "_real_runtime",
        lambda _args: pytest.fail("_real_runtime must not be called for invalid authorization lifecycle"),
    )

    exit_code = cli.main(_query_command_argv(
        "query-multi",
        context,
        manifest=manifest,
        auth_file=auth_file,
        output_root=context.output_root,
    ))
    assert exit_code != 0
    payload = json.loads(capsys.readouterr().out)
    assert expected_error in payload["error"]


@pytest.mark.parametrize("command", ["query-local", "query-multi"])
def test_query_cli_rejects_mismatched_model_identity_index_digest_and_semantic_space_id(
    command: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli, coordinator, multi_source_retrieval

    context = _query_authorization_context(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")

    # 1. Mismatched model_identity fails closed before _real_runtime
    auth_valid = tmp_path / "auth_valid.json"
    _write_siglip2_query_auth(auth_valid, context)
    monkeypatch.setattr(
        cli, "_real_runtime",
        lambda _args: pytest.fail("_real_runtime must not be called on model_identity mismatch"),
    )
    code_model = cli.main(_query_command_argv(
        command,
        context,
        manifest=manifest,
        auth_file=auth_valid,
        output_root=context.output_root,
        extra=["--model-identity", "google/other-model-identity"],
    ))
    assert code_model != 0
    assert "PILOT_AUTHORIZATION_MODEL_IDENTITY_MISMATCH" in json.loads(capsys.readouterr().out)["error"]

    # 2. Mismatched index_digest fails closed before _real_runtime
    auth_bad_digest = tmp_path / "auth_bad_index_digest.json"
    _write_siglip2_query_auth(auth_bad_digest, context, _QueryAuthorizationOptions(index_digest="f" * 64))
    code_digest = cli.main(_query_command_argv(
        command,
        context,
        manifest=manifest,
        auth_file=auth_bad_digest,
        output_root=context.output_root,
    ))
    assert code_digest != 0
    assert "PILOT_AUTHORIZATION_INDEX_DIGEST_MISMATCH" in json.loads(capsys.readouterr().out)["error"]

    # 3. Mismatched semantic_space_id fails closed after runtime identity resolution, before query dispatch
    auth_bad_space = tmp_path / "auth_bad_space.json"
    _write_siglip2_query_auth(auth_bad_space, context, _QueryAuthorizationOptions(semantic_space_id="e" * 64))
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: SimpleNamespace(
        fake=False, semantic_space=context.semantic_space
    ))
    monkeypatch.setattr(
        coordinator, "query_local_index",
        lambda *a, **k: pytest.fail("query_local_index must not be called on semantic_space_id mismatch"),
    )
    monkeypatch.setattr(
        multi_source_retrieval, "retrieve_multi_source",
        lambda *a, **k: pytest.fail("retrieve_multi_source must not be called on semantic_space_id mismatch"),
    )
    code_space = cli.main(_query_command_argv(
        command,
        context,
        manifest=manifest,
        auth_file=auth_bad_space,
        output_root=context.output_root,
    ))
    assert code_space != 0
    assert "PILOT_AUTHORIZATION_SEMANTIC_SPACE_ID_MISMATCH" in json.loads(capsys.readouterr().out)["error"]


@pytest.mark.parametrize("extra_flag", ["--pilot-authorization", "--output-root"])
def test_query_multi_fake_mode_rejects_mixed_real_authorization_inputs(
    extra_flag: str, tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    from vip_fvs import cli

    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    exit_code = cli.main([
        "query-multi",
        "--manifest", str(manifest),
        "--query", "harbor",
        "--index-root", str(tmp_path / "index"),
        "--fake-embedder",
        extra_flag, str(tmp_path / "value"),
    ])
    assert exit_code != 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["error"] == "FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS"

