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
        "semantic_space_id": "30d4979b100c6aca2251b37bca9e535bb854a1ab1cc586586f73b44f12e81cf3",
        "model_identity": "google/siglip2-base-patch16-224",
        "index_digest": "2" * 64,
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


def test_validate_real_model_space_siglip2_uses_effective_digest_and_rejects_mps(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli
    from persistent_local_index.model_profile import (
        _effective_image_preprocessing_digest,
        profile_semantic_space,
    )
    from persistent_local_index.model_space import digest_image_preprocessing_assets
    from persistent_local_index.siglip2_native import (
        AUTHENTIC_TEXT_CONTRACT,
        DeclaredSiglip2Spec,
        build_declared_siglip2_base_profile,
    )

    model_root = tmp_path / "siglip2-model"
    weights_sha256 = _create_siglip2_dummy_model(model_root)
    revision = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"
    args_cpu = SimpleNamespace(
        model_root=str(model_root),
        model_identity="google/siglip2-base-patch16-224",
        model_revision=revision,
        weights_sha256=weights_sha256,
        device="cpu",
    )
    _spec, space = cli._validate_real_model_space(args_cpu)
    expected_profile = build_declared_siglip2_base_profile(
        DeclaredSiglip2Spec(
            model_root=model_root,
            model_identity="google/siglip2-base-patch16-224",
            frozen_revision=revision,
            weights_sha256=weights_sha256,
            device="cpu",
            text_preprocessing_contract=AUTHENTIC_TEXT_CONTRACT,
        )
    )
    assert space == profile_semantic_space(expected_profile)
    assert space.image_preprocessing_digest == _effective_image_preprocessing_digest(expected_profile)
    assert space.image_preprocessing_digest != digest_image_preprocessing_assets(model_root)

    args_mps = SimpleNamespace(
        model_root=str(model_root),
        model_identity="google/siglip2-base-patch16-224",
        model_revision=revision,
        weights_sha256=weights_sha256,
        device="mps",
    )
    with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
        cli._validate_real_model_space(args_mps)


def test_validate_real_model_space_preserves_v1_raw_digest_and_mps_policy(tmp_path: Path) -> None:
    from types import SimpleNamespace
    from vip_fvs import cli
    from persistent_local_index.model_space import (
        TEXT_PREPROCESSING_CONTRACT,
        V1_PROCESSOR_ASSETS,
        digest_image_preprocessing_assets,
    )

    v1_root = tmp_path / "v1-model"
    v1_root.mkdir()
    weights = b"v1-dummy-weights"
    (v1_root / "model.safetensors").write_bytes(weights)
    weights_sha = hashlib.sha256(weights).hexdigest()
    (v1_root / "revision.txt").write_text(
        "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed\n", encoding="utf-8"
    )
    for name in V1_PROCESSOR_ASSETS:
        (v1_root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")

    args_v1_cpu = SimpleNamespace(
        model_root=str(v1_root),
        model_identity="google/siglip-base-patch16-224",
        model_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256=weights_sha,
        device="cpu",
    )
    _spec, space = cli._validate_real_model_space(args_v1_cpu)
    assert space.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT
    assert space.image_preprocessing_digest == digest_image_preprocessing_assets(v1_root)

    args_v1_mps = SimpleNamespace(
        model_root=str(v1_root),
        model_identity="google/siglip-base-patch16-224",
        model_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256=weights_sha,
        device="mps",
    )
    spec_mps, space_mps = cli._validate_real_model_space(args_v1_mps)
    assert spec_mps.device == "mps"
    assert space_mps.image_preprocessing_digest == digest_image_preprocessing_assets(v1_root)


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
