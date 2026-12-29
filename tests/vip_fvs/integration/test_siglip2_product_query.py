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


@dataclass(frozen=True)
class _QueryAuthorizationOptions:
    revoked: bool = False
    expires_at: str = "2999-01-01T00:00:00+00:00"
    allowed_stages: tuple[str, ...] | None = None
    model_identity: str = "google/siglip2-base-patch16-224"
    index_digest: str | None = None
    semantic_space_id: str = "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3"


def _query_authorization_context(tmp_path: Path) -> _QueryAuthorizationContext:
    source = tmp_path / "source.mp4"
    source.write_bytes(b"source-content-for-auth")
    model_root = tmp_path / "siglip2-model"
    return _QueryAuthorizationContext(
        source=source,
        index_root=tmp_path / "index",
        output_root=tmp_path / "output",
        model_root=model_root,
        weights_sha256=_create_siglip2_dummy_model(model_root),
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
        "semantic_space_id": options.semantic_space_id,
        "model_identity": options.model_identity,
        "index_digest": options.index_digest or hashlib.sha256(
            json.dumps(str(context.index_root.resolve()), sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "local_only": True,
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

    def mock_query(idx_root, query, *, runtime, semantic_space, engine, top_k, authorization=None):
        captured_query["idx_root"] = idx_root
        captured_query["query"] = query
        captured_query["semantic_space"] = semantic_space
        captured_query["top_k"] = top_k
        captured_query["authorization"] = authorization
        return {"generation_id": "gen-siglip2-test", "space_id": "space-test", "query_count": 1, "hits": []}

    monkeypatch.setattr(coordinator, "query_local_index", mock_query)

    # Mock _real_runtime so we don't need real PyTorch model weights loading
    fake_rt = SimpleNamespace(
        fake=False,
        semantic_space=SimpleNamespace(
            model_identity="google/siglip2-base-patch16-224",
            frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256=context.weights_sha256,
            text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        ),
    )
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
    assert captured_query["authorization"] is not None
    assert captured_query["authorization"].authorization_id == "pilot-auth-siglip2-test"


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


def test_real_mode_query_local_and_query_multi_reject_omitted_pilot_authorization_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("real runtime loaded without authorization"))

    base_model_flags = [
        "--model-root", str(context.model_root),
        "--model-identity", "google/siglip2-base-patch16-224",
        "--model-revision", "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "--weights-sha256", context.weights_sha256,
        "--index-root", str(context.index_root),
        "--output-root", str(context.output_root),
        "--device", "cpu",
    ]

    exit_local = cli.main(["query-local", "--query", "harbor", *base_model_flags])
    assert exit_local != 0
    out_local = json.loads(capsys.readouterr().out)
    assert out_local["error_code"] == "REAL_MODE_EXPLICIT_INPUTS_REQUIRED"
    assert out_local["error_detail"] == "--pilot-authorization"

    exit_multi = cli.main(["query-multi", "--manifest", str(manifest), "--query", "harbor", *base_model_flags])
    assert exit_multi != 0
    out_multi = json.loads(capsys.readouterr().out)
    assert out_multi["error_code"] == "REAL_MODE_EXPLICIT_INPUTS_REQUIRED"
    assert out_multi["error_detail"] == "--pilot-authorization"

    # Also verify exact fail-closed error reason at the _product_runtime boundary.
    parser = cli._parser()
    for argv in (
        ["query-local", "--query", "harbor", *base_model_flags],
        ["query-multi", "--manifest", str(manifest), "--query", "harbor", *base_model_flags],
    ):
        parsed = parser.parse_args(argv)
        with pytest.raises(ValueError, match="REAL_MODE_EXPLICIT_INPUTS_REQUIRED:--pilot-authorization"):
            cli._product_runtime(parsed, index_operation=False)


@pytest.mark.parametrize("command", ["query-local", "query-multi"])
def test_real_mode_query_cli_rejects_symlinked_pilot_authorization_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture, command: str
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    real_auth = tmp_path / "real_auth.json"
    _write_siglip2_query_auth(real_auth, context)
    symlink_auth = tmp_path / "symlink_auth.json"
    symlink_auth.symlink_to(real_auth)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("real runtime loaded for symlinked auth"))

    argv = [command, "--query", "harbor", "--pilot-authorization", str(symlink_auth),
            "--index-root", str(context.index_root), "--output-root", str(context.output_root)]
    if command == "query-multi":
        argv[1:1] = ["--manifest", str(manifest)]

    exit_code = cli.main(argv)
    assert exit_code != 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["error_code"] == "INDEX_LOCAL_AUTHORIZATION_INVALID"
    assert payload["error_detail"] == "PILOT_AUTHORIZATION_SYMLINK_REFUSED"


@pytest.mark.parametrize(
    "case",
    [
        (_QueryAuthorizationOptions(revoked=True), [], "PILOT_AUTHORIZATION_REVOKED"),
        (_QueryAuthorizationOptions(expires_at="2020-01-01T00:00:00+00:00"), [], "PILOT_AUTHORIZATION_EXPIRED"),
        (_QueryAuthorizationOptions(allowed_stages=("decode", "embed", "index")), [], "PILOT_AUTHORIZATION_OPERATION_SCOPE_MISMATCH"),
        (_QueryAuthorizationOptions(index_digest="0" * 64), [], "PILOT_AUTHORIZATION_INDEX_DIGEST_MISMATCH"),
        (_QueryAuthorizationOptions(), ["--model-identity", "google/other-model"], "PILOT_AUTHORIZATION_MODEL_IDENTITY_MISMATCH"),
    ],
)
def test_real_mode_query_multi_rejects_invalid_authorization_before_runtime(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
    case: tuple[_QueryAuthorizationOptions, list[str], str],
) -> None:
    from vip_fvs import cli

    options, extra_flags, expected_code = case
    context = _query_authorization_context(tmp_path)
    auth_file = tmp_path / "auth.json"
    _write_siglip2_query_auth(auth_file, context, options)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: pytest.fail("real runtime loaded for invalid auth"))

    exit_code = cli.main([
        "query-multi",
        "--manifest", str(manifest),
        "--query", "harbor",
        "--pilot-authorization", str(auth_file),
        "--index-root", str(context.index_root),
        "--output-root", str(context.output_root),
        *extra_flags,
    ])
    assert exit_code != 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["error_code"] == "INDEX_LOCAL_AUTHORIZATION_INVALID"
    assert payload["error_detail"] == expected_code


def _stub_query_multi_manifest(source: Path):
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry

    return MultiSourceManifest(
        (
            SourceManifestEntry(
                revision_id="rev-a",
                content_id="content-a",
                source_path=source,
                source_sha256="a" * 64,
                selected_stream_index=0,
                selection_source="explicit",
                inventory_digest="b" * 64,
                policy_decision_ref="policy-fixture",
                custody_state="synthetic",
            ),
        ),
        "c" * 64,
    )


def test_real_mode_query_multi_forwards_validated_authorization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli, multi_source_retrieval, source_adapter
    from vip_fvs.multi_source_retrieval import MultiSourceRetrievalResult

    context = _query_authorization_context(tmp_path)
    context.index_root.mkdir(parents=True, exist_ok=True)
    auth_file = tmp_path / "auth.json"
    _write_siglip2_query_auth(auth_file, context)
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text("{}", encoding="utf-8")

    captured: dict[str, object] = {}

    def mock_retrieve(index_root, _manifest, query, **kwargs):
        captured["index_root"] = index_root
        captured["query"] = query
        captured["authorization"] = kwargs.get("authorization")
        return MultiSourceRetrievalResult(
            manifest_digest="c" * 64, generation_id="gen-1", space_id="space-1", candidates=()
        )

    fake_rt = SimpleNamespace(
        fake=False,
        runtime_identity="real-siglip2-test",
        semantic_space=SimpleNamespace(
            model_identity="google/siglip2-base-patch16-224",
            frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256=context.weights_sha256,
            text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        ),
    )
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: fake_rt)
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _p: _stub_query_multi_manifest(context.source))
    monkeypatch.setattr(multi_source_retrieval, "retrieve_multi_source", mock_retrieve)

    exit_code = cli.main([
        "query-multi",
        "--manifest", str(manifest_file),
        "--query", "harbor",
        "--pilot-authorization", str(auth_file),
        "--output-root", str(context.output_root),
        "--index-root", str(context.index_root),
    ])
    assert exit_code == 0
    assert captured["authorization"] is not None
    assert captured["authorization"].authorization_id == "pilot-auth-siglip2-test"
    assert json.loads(capsys.readouterr().out)["runtime_mode"] == "real"


def test_query_multi_rejects_fake_embedder_mixed_with_pilot_authorization(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    context.index_root.mkdir(parents=True, exist_ok=True)
    auth_file = tmp_path / "auth.json"
    _write_siglip2_query_auth(auth_file, context)
    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text("{}", encoding="utf-8")

    exit_mixed = cli.main([
        "query-multi",
        "--manifest", str(manifest_file),
        "--query", "harbor",
        "--fake-embedder",
        "--pilot-authorization", str(auth_file),
        "--index-root", str(context.index_root),
    ])
    assert exit_mixed != 0
    assert "FAKE_AND_REAL_MODE_INPUTS_ARE_AMBIGUOUS" in json.loads(capsys.readouterr().out)["error"]

