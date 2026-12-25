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
    allowed_stages: tuple[str, ...] = ("query",)
    generation_id: str = "gen-siglip2-test"
    semantic_space_id: str = "space-siglip2-test"
    manifest_digest: str | None = None
    index_digest: str | None = None
    model_identity: str = "google/siglip2-base-patch16-224"
    local_only: bool = True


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
    from vip_fvs.retrieval_authorization import (
        RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION,
        compute_index_digest,
        compute_retrieval_record_digest,
    )

    record: dict[str, object] = {
        "schema_version": RETRIEVAL_AUTHORIZATION_SCHEMA_VERSION,
        "authorization_id": "retrieval-auth-siglip2-test",
        "purpose": "synthetic siglip2 retrieval test",
        "index_root": str(context.index_root.resolve()),
        "index_digest": options.index_digest or compute_index_digest(context.index_root),
        "generation_id": options.generation_id,
        "model_root": str(context.model_root.resolve()),
        "model_identity": options.model_identity,
        "model_revision": "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "weights_sha256": context.weights_sha256,
        "semantic_space_id": options.semantic_space_id,
        "allowed_stages": list(options.allowed_stages),
        "local_only": options.local_only,
        "revoked": options.revoked,
        "expires_at": options.expires_at,
        "policy_digest": "3" * 64,
        "scope_digest": "5" * 64,
    }
    if options.manifest_digest is not None:
        record["manifest_digest"] = options.manifest_digest
    record["record_digest"] = compute_retrieval_record_digest(record)
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")


def _write_legacy_build_pilot_auth(path: Path, context: _QueryAuthorizationContext) -> None:
    from vip_fvs.pilot_authorization import _FIELDS, _PREPARE_FIELDS

    record = {
        "source_path": str(context.source.resolve()),
        "source_sha256": hashlib.sha256(context.source.read_bytes()).hexdigest(),
        "purpose": "synthetic siglip2 build pilot",
        "model_root": str(context.model_root.resolve()),
        "model_revision": "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "weights_sha256": context.weights_sha256,
        "runtime_root": str((path.parent / "runtime").resolve()),
        "index_root": str(context.index_root.resolve()),
        "output_root": str(context.output_root.resolve()),
        "allowed_stages": ["decode", "embed", "index", "query"],
        "authorization_id": "pilot-auth-siglip2-build",
        "source_revision_id": "fixture-revision",
        "query_digest": "432c54d25d964e15b80f2c79d93df73d0682530eaaed2986096abd9be7def71d",
        "semantic_space_id": "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3",
        "model_identity": "google/siglip2-base-patch16-224",
        "index_digest": "2" * 64,
        "local_only": True,
        "expires_at": "2999-01-01T00:00:00+00:00",
        "revoked": False,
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


def test_query_local_cli_accepts_retrieval_authorization_and_versioned_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli, coordinator
    from vip_fvs.retrieval_authorization import RetrievalAuthorization

    context = _query_authorization_context(tmp_path)
    index_root, output_root = context.index_root, context.output_root
    auth_file = tmp_path / "retrieval-auth.json"
    _write_siglip2_query_auth(auth_file, context)

    captured_query: dict[str, object] = {}

    def mock_query(idx_root, query, *, runtime, semantic_space, engine, top_k, retrieval_authorization=None):
        captured_query["idx_root"] = idx_root
        captured_query["query"] = query
        captured_query["semantic_space"] = semantic_space
        captured_query["top_k"] = top_k
        captured_query["retrieval_authorization"] = retrieval_authorization
        return {"generation_id": "gen-siglip2-test", "space_id": "space-siglip2-test", "query_count": 1, "hits": []}

    monkeypatch.setattr(coordinator, "query_local_index", mock_query)

    fake_rt = SimpleNamespace(
        fake=False,
        semantic_space=SimpleNamespace(
            model_identity="google/siglip2-base-patch16-224",
            frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256=context.weights_sha256,
            text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
            generation_id="gen-siglip2-test",
            space_id="space-siglip2-test",
        ),
    )
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: fake_rt)

    # Primary --retrieval-authorization flag
    exit_code = cli.main([
        "query-local",
        "--query", "arbitrary natural language search query",
        "--retrieval-authorization", str(auth_file),
        "--index-root", str(index_root),
        "--device", "cpu",
    ])
    assert exit_code == 0
    capsys.readouterr()
    assert captured_query["query"] == "arbitrary natural language search query"
    assert captured_query["idx_root"] == index_root.resolve()
    assert isinstance(captured_query["retrieval_authorization"], RetrievalAuthorization)

    # Versioned --pilot-authorization migration dispatch for vip_fvs.retrieval_authorization.v1
    captured_query.clear()
    exit_code_compat = cli.main([
        "query-local",
        "--query", "arbitrary natural language search query",
        "--pilot-authorization", str(auth_file),
        "--output-root", str(output_root),
        "--index-root", str(index_root),
        "--device", "cpu",
    ])
    assert exit_code_compat == 0
    capsys.readouterr()
    assert isinstance(captured_query["retrieval_authorization"], RetrievalAuthorization)


def test_query_local_cli_rejects_missing_build_revoked_expired_or_mismatched_authorization(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    index_root, output_root = context.index_root, context.output_root
    monkeypatch.setattr(
        cli, "_real_runtime", lambda _args: pytest.fail("real runtime must not open before authorization succeeds")
    )

    # 1. Omitting authorization in REAL mode fails closed before _real_runtime
    exit_code_missing = cli.main([
        "query-local",
        "--query", "any query",
        "--index-root", str(index_root),
        "--model-root", str(context.model_root),
        "--model-identity", "google/siglip2-base-patch16-224",
        "--model-revision", "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "--weights-sha256", context.weights_sha256,
        "--device", "cpu",
    ])
    assert exit_code_missing != 0
    assert "RETRIEVAL_AUTHORIZATION_REQUIRED" in capsys.readouterr().out

    # 2. Legacy BUILD PilotAuthorization is refused on retrieval endpoint
    build_auth = tmp_path / "build_pilot_auth.json"
    _write_legacy_build_pilot_auth(build_auth, context)
    exit_code_build = cli.main([
        "query-local",
        "--query", "any query",
        "--pilot-authorization", str(build_auth),
        "--index-root", str(index_root),
        "--output-root", str(output_root),
        "--device", "cpu",
    ])
    assert exit_code_build != 0
    assert "RETRIEVAL_AUTHORIZATION_BUILD_TOKEN_FORBIDDEN" in capsys.readouterr().out

    # 3. Revoked RetrievalAuthorization
    revoked_auth = tmp_path / "revoked_auth.json"
    _write_siglip2_query_auth(revoked_auth, context, _QueryAuthorizationOptions(revoked=True))
    exit_code_rev = cli.main([
        "query-local",
        "--query", "any query",
        "--retrieval-authorization", str(revoked_auth),
        "--index-root", str(index_root),
        "--device", "cpu",
    ])
    assert exit_code_rev != 0
    assert "RETRIEVAL_AUTHORIZATION_REVOKED" in capsys.readouterr().out

    # 4. Expired RetrievalAuthorization
    expired_auth = tmp_path / "expired_auth.json"
    _write_siglip2_query_auth(
        expired_auth, context, _QueryAuthorizationOptions(expires_at="2020-01-01T00:00:00+00:00")
    )
    exit_code_exp = cli.main([
        "query-local",
        "--query", "any query",
        "--retrieval-authorization", str(expired_auth),
        "--index-root", str(index_root),
        "--device", "cpu",
    ])
    assert exit_code_exp != 0
    assert "RETRIEVAL_AUTHORIZATION_EXPIRED" in capsys.readouterr().out

    # 5. Non-local, index_digest mismatch, model_identity mismatch, BUILD/refine stage
    for name, opts, extra_args, expected_code in [
        ("nonlocal.json", _QueryAuthorizationOptions(local_only=False), [], "RETRIEVAL_AUTHORIZATION_LOCAL_ONLY_REQUIRED"),
        ("bad_idx.json", _QueryAuthorizationOptions(index_digest="0" * 64), [], "RETRIEVAL_AUTHORIZATION_INDEX_DIGEST_MISMATCH"),
        ("bad_model.json", _QueryAuthorizationOptions(), ["--model-identity", "other/model"], "RETRIEVAL_AUTHORIZATION_MODEL_IDENTITY_MISMATCH"),
        ("refine_stage.json", _QueryAuthorizationOptions(allowed_stages=("query", "refine")), [], "RETRIEVAL_AUTHORIZATION_BUILD_STAGE_FORBIDDEN"),
    ]:
        auth_path = tmp_path / name
        _write_siglip2_query_auth(auth_path, context, opts)
        code = cli.main([
            "query-local",
            "--query", "any query",
            "--retrieval-authorization", str(auth_path),
            "--index-root", str(index_root),
            "--device", "cpu",
            *extra_args,
        ])
        assert code != 0
        assert expected_code in capsys.readouterr().out


def test_real_runtime_rejects_generation_or_space_mismatch_before_model_load(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from persistent_local_index import local_model
    from vip_fvs import cli

    context = _query_authorization_context(tmp_path)
    monkeypatch.setattr(
        local_model, "open_local_model",
        lambda *_a, **_k: pytest.fail("open_local_model must not load weights when generation/space mismatches"),
    )
    auth_path = tmp_path / "wrong-gen-auth.json"
    _write_siglip2_query_auth(
        auth_path,
        context,
        _QueryAuthorizationOptions(generation_id="gen-does-not-match", semantic_space_id="space-does-not-match"),
    )
    code = cli.main([
        "query-local",
        "--query", "any query",
        "--retrieval-authorization", str(auth_path),
        "--index-root", str(context.index_root),
        "--device", "cpu",
    ])
    assert code != 0
    assert "RETRIEVAL_AUTHORIZATION_GENERATION_ID_MISMATCH" in capsys.readouterr().out


def test_query_multi_cli_enforces_retrieval_authorization_before_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli, multi_source_retrieval, source_adapter
    from vip_fvs.retrieval_authorization import RetrievalAuthorization
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry

    context = _query_authorization_context(tmp_path)
    context.index_root.mkdir(parents=True, exist_ok=True)
    manifest_path = tmp_path / "manifest.json"
    entry = SourceManifestEntry(
        revision_id="rev-1", content_id="content-1", source_path=Path("/fixture/a.mp4"),
        source_sha256="a" * 64, selected_stream_index=0, selection_source="explicit",
        inventory_digest="b" * 64, policy_decision_ref="policy-1", custody_state="synthetic",
    )
    manifest = MultiSourceManifest((entry,), "d" * 64)
    manifest_path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _p: manifest)

    # Missing authorization fails closed before _real_runtime
    monkeypatch.setattr(
        cli, "_real_runtime", lambda _args: pytest.fail("real runtime must not open without retrieval authorization")
    )
    code_missing = cli.main([
        "query-multi",
        "--manifest", str(manifest_path),
        "--query", "harbor",
        "--index-root", str(context.index_root),
        "--model-root", str(context.model_root),
        "--model-identity", "google/siglip2-base-patch16-224",
        "--model-revision", "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        "--weights-sha256", context.weights_sha256,
    ])
    assert code_missing != 0
    assert "RETRIEVAL_AUTHORIZATION_REQUIRED" in capsys.readouterr().out

    # Mismatched manifest_digest fails closed before _real_runtime
    wrong_manifest_auth = tmp_path / "wrong-manifest-auth.json"
    _write_siglip2_query_auth(
        wrong_manifest_auth, context, _QueryAuthorizationOptions(manifest_digest="e" * 64)
    )
    code_mismatch = cli.main([
        "query-multi",
        "--manifest", str(manifest_path),
        "--query", "harbor",
        "--index-root", str(context.index_root),
        "--retrieval-authorization", str(wrong_manifest_auth),
    ])
    assert code_mismatch != 0
    assert "RETRIEVAL_AUTHORIZATION_MANIFEST_DIGEST_MISMATCH" in capsys.readouterr().out

    # Valid multi-source RetrievalAuthorization (no source_path/source_sha256 placeholders) succeeds
    valid_auth = tmp_path / "multi-auth.json"
    _write_siglip2_query_auth(
        valid_auth, context, _QueryAuthorizationOptions(manifest_digest="d" * 64)
    )
    fake_rt = SimpleNamespace(
        fake=False,
        semantic_space=SimpleNamespace(
            model_identity="google/siglip2-base-patch16-224",
            frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
            weights_sha256=context.weights_sha256,
            generation_id="gen-siglip2-test",
            space_id="space-siglip2-test",
        ),
    )
    monkeypatch.setattr(cli, "_real_runtime", lambda _args: fake_rt)
    captured: dict[str, object] = {}

    def stub_retrieve(*args, **kwargs):
        captured["retrieval_authorization"] = kwargs.get("retrieval_authorization")
        return multi_source_retrieval.MultiSourceRetrievalResult(
            manifest_digest="d" * 64,
            generation_id="gen-siglip2-test",
            space_id="space-siglip2-test",
            candidates=(),
        )

    monkeypatch.setattr(multi_source_retrieval, "retrieve_multi_source", stub_retrieve)
    code_ok = cli.main([
        "query-multi",
        "--manifest", str(manifest_path),
        "--query", "harbor",
        "--index-root", str(context.index_root),
        "--retrieval-authorization", str(valid_auth),
    ])
    assert code_ok == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["operation"] == "query-multi"
    assert payload["runtime_mode"] == "real"
    assert isinstance(captured["retrieval_authorization"], RetrievalAuthorization)
    assert captured["retrieval_authorization"].manifest_digest == "d" * 64
