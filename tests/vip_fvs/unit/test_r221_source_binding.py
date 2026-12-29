from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

from vip_fvs.eg2_candidate_identity import (
    B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
    B12SyntheticQualificationPrecallBinding,
    _B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
    b12_synthetic_qualification_loader_scope,
    consume_b12_synthetic_qualification_claim,
    validate_b12_synthetic_qualification_claim_ready,
)
from vip_fvs.eg2_qualification import (
    _validate_candidate_bound_b12_harness,
    _load_trusted_b12_qualification_binding,
    _verify_candidate_source_implementation_digests,
)


def test_candidate_source_digest_binding_accepts_exact_bytes_and_rejects_mutation(tmp_path: Path):
    paths = {
        "local_semantic": "src/vip_fvs/local_semantic.py",
        "model_loader": "src/vip_fvs/eg2_model_loader.py",
        "qualification": "src/vip_fvs/eg2_qualification.py",
        "observer": "scripts/vip-eg2-direct-modality-qualification.py",
    }
    expected = {}
    for name, relative in paths.items():
        source = tmp_path / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        data = f"fixture:{name}\n".encode()
        source.write_bytes(data)
        expected[name] = hashlib.sha256(data).hexdigest()

    from vip_fvs._implementation_sources import INVENTORY, QUALIFICATION

    rows = [(paths["qualification"], expected["qualification"])]
    for relative in (INVENTORY, *QUALIFICATION):
        data = relative.encode()
        (tmp_path / relative).write_bytes(data)
        rows.append((relative, hashlib.sha256(data).hexdigest()))
    payload = json.dumps(rows, separators=(",", ":")).encode("ascii")
    expected["qualification"] = hashlib.sha256(b"vip:eg2-qualification:v2\0" + payload).hexdigest()
    observed = _verify_candidate_source_implementation_digests(tmp_path, expected)
    assert observed == expected

    for relative in QUALIFICATION:
        helper = tmp_path / relative
        helper.write_bytes(b"changed helper")
        with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH"):
            _verify_candidate_source_implementation_digests(tmp_path, expected)
        helper.write_bytes(relative.encode())

    observer = tmp_path / paths["observer"]
    observer.write_bytes(b"changed observer\n")
    with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_DIGEST_MISMATCH"):
        _verify_candidate_source_implementation_digests(tmp_path, expected)
    observer.unlink()
    with pytest.raises(ValueError, match="EG2_CANDIDATE_IMPLEMENTATION_UNAVAILABLE"):
        _verify_candidate_source_implementation_digests(tmp_path, expected)


def test_actual_direct_modality_path_passes_b12_claim_to_exclusive_loader_boundary():
    source = Path(__file__).resolve().parents[3] / "src/vip_fvs/eg2_qualification.py"
    module = ast.parse(source.read_text(encoding="utf-8"))
    direct_attempt = next(
        node for node in module.body
        if isinstance(node, ast.FunctionDef) and node.name == "_run_direct_modality_attempt"
    )
    loader_calls = [
        node for node in ast.walk(direct_attempt)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "load_controlled_local_eg2_runtime"
    ]
    assert len(loader_calls) == 1
    loader_keywords = {item.arg: item.value for item in loader_calls[0].keywords if item.arg is not None}
    assert "precall_binding" not in loader_keywords
    assert isinstance(loader_keywords.get("b12_qualification_binding"), ast.Name)
    assert loader_keywords["b12_qualification_binding"].id == "b12_binding"
    assert any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_load_trusted_b12_qualification_binding"
        for node in ast.walk(direct_attempt)
    )
    assert any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "_validate_candidate_bound_b12_harness"
        for node in ast.walk(direct_attempt)
    )
    qualification_calls = [
        node for node in ast.walk(direct_attempt)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "run_bounded_eg2_qualification"
    ]
    assert len(qualification_calls) == 1
    qualification_keywords = {
        item.arg: item.value for item in qualification_calls[0].keywords if item.arg is not None
    }
    assert isinstance(qualification_keywords.get("precall_binding"), ast.Name)
    assert qualification_keywords["precall_binding"].id == "binding"
    claim_scopes = [
        node for node in ast.walk(direct_attempt)
        if isinstance(node, ast.With)
        and any(
            isinstance(item.context_expr, ast.Call)
            and isinstance(item.context_expr.func, ast.Name)
            and item.context_expr.func.id == "b12_synthetic_qualification_loader_scope"
            for item in node.items
        )
    ]
    assert len(claim_scopes) == 1
    assert qualification_calls[0] in list(ast.walk(claim_scopes[0]))


def _b12_binding_and_authority(
    tmp_path: Path,
    *,
    harness_sha256: str = "4" * 64,
    model_revision: str = "model-revision",
    weights_sha256: str = "1" * 64,
    processor_digest: str = "2" * 64,
    model_inventory_sha256: str = "3" * 64,
    point_profile_fingerprint: str = "5" * 64,
    video_profile_fingerprint: str = "6" * 64,
):
    authority = {
        "release_id": "test-release",
        "attempt_id": "test-attempt",
        "model_revision": model_revision,
        "weights_sha256": weights_sha256,
        "processor_digest": processor_digest,
        "model_inventory_sha256": model_inventory_sha256,
    }
    authority_raw = json.dumps(authority, sort_keys=True, separators=(",", ":")).encode()
    authority_sha256 = hashlib.sha256(authority_raw).hexdigest()
    authority_path = tmp_path / "authority.json"
    authority_path.write_bytes(authority_raw)
    marker_path = tmp_path / "attempt.marker"
    binding = B12SyntheticQualificationPrecallBinding(
        schema_id=B12_SYNTHETIC_QUALIFICATION_BINDING_SCHEMA,
        release_id="test-release",
        attempt_id="test-attempt",
        authority_binding_sha256=authority_sha256,
        harness_sha256=harness_sha256,
        model_revision=model_revision,
        weights_sha256=weights_sha256,
        processor_digest=processor_digest,
        model_inventory_sha256=model_inventory_sha256,
        representation_version="direct-modality-v2",
        point_profile_fingerprint=point_profile_fingerprint,
        video_profile_fingerprint=video_profile_fingerprint,
        workload_id=_B12_SYNTHETIC_QUALIFICATION_WORKLOAD_ID,
        real_media=False,
        persistent_index=False,
        network_egress=False,
        containment_profile_sha256="7" * 64,
        max_rss_bytes=6 * 1024**3,
        max_mps_bytes=8 * 1024**3,
        max_scratch_bytes=64 * 1024**2,
        deadline_seconds=60,
        attempt_marker_path=str(marker_path),
    )
    expected_runtime = {
        "expected_model_revision": binding.model_revision,
        "expected_weights_sha256": binding.weights_sha256,
        "expected_processor_digest": binding.processor_digest,
        "expected_inventory_sha256": binding.model_inventory_sha256,
        "expected_point_fingerprint": binding.point_profile_fingerprint,
        "expected_video_fingerprint": binding.video_profile_fingerprint,
    }
    return binding, authority_path, authority_sha256, expected_runtime


def test_b12_harness_binding_matches_exact_candidate_observer_bytes(tmp_path: Path):
    observer = Path(__file__).resolve().parents[3] / "scripts/vip-eg2-direct-modality-qualification.py"
    observer_sha256 = hashlib.sha256(observer.read_bytes()).hexdigest()
    binding, _authority_path, _authority_sha256, _runtime = _b12_binding_and_authority(
        tmp_path,
        harness_sha256=observer_sha256,
    )

    _validate_candidate_bound_b12_harness(binding, observer_sha256)
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_HARNESS_MISMATCH"):
        _validate_candidate_bound_b12_harness(binding, "f" * 64)


def test_b12_binding_file_requires_independently_pinned_digest(tmp_path: Path):
    binding, _authority_path, _authority_sha256, _runtime = _b12_binding_and_authority(tmp_path)
    binding_path = tmp_path / "b12-binding.json"
    binding_path.write_text(
        json.dumps(binding.canonical_record(), sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )

    assert _load_trusted_b12_qualification_binding(binding_path, binding.sha256) == binding
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_BINDING_DIGEST_MISMATCH"):
        _load_trusted_b12_qualification_binding(binding_path, "f" * 64)


def test_b12_one_shot_authority_is_consumed_once_and_refuses_restart_replay(tmp_path: Path):
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(tmp_path)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
        release_payload={"release_id": binding.release_id, "attempt_id": binding.attempt_id},
    ):
        assert validate_b12_synthetic_qualification_claim_ready(binding, **runtime) is binding
        assert consume_b12_synthetic_qualification_claim(binding, **runtime) is binding
        assert json.loads(Path(binding.attempt_marker_path).read_text()) == {
            "schema_id": "vip07.b12-synthetic-qualification-claim.v1",
            "release_id": binding.release_id,
            "attempt_id": binding.attempt_id,
            "authority_binding_sha256": binding.authority_binding_sha256,
            "binding_sha256": binding.sha256,
        }
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            consume_b12_synthetic_qualification_claim(binding, **runtime)

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ATTEMPT_ALREADY_CLAIMED"):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)


def test_b12_authority_mismatch_fails_closed_before_claim_marker(tmp_path: Path):
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(tmp_path)
    with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RELEASE_MISMATCH"):
        with b12_synthetic_qualification_loader_scope(
            binding=binding,
            authority_binding_path=authority_path,
            expected_trusted_binding_sha256=authority_sha256,
            release_payload={"release_id": "different-release", "attempt_id": binding.attempt_id},
        ):
            validate_b12_synthetic_qualification_claim_ready(binding, **runtime)
    assert not Path(binding.attempt_marker_path).exists()


def _direct_modality_loader_fixture(tmp_path: Path):
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles
    from vip_fvs.local_semantic import DirectModalityEG2Identity

    modality = {"text": {"enabled": True}, "message": {"enabled": True}}
    prompt = "task: search result | query: "
    (tmp_path / "sentence_bert_config.json").write_text(
        json.dumps({"modality_config": modality}), encoding="utf-8",
    )
    (tmp_path / "config_sentence_transformers.json").write_text(
        json.dumps({"prompts": {"Retrieval-query": prompt}}), encoding="utf-8",
    )
    tokenizer = tmp_path / "tokenizer.json"
    tokenizer.write_bytes(b"generated tokenizer fixture")
    tokenizer_rows = [{"path": "tokenizer.json", "sha256": hashlib.sha256(tokenizer.read_bytes()).hexdigest()}]
    tokenizer_sha256 = hashlib.sha256(json.dumps(
        tokenizer_rows, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    effective_sha256 = hashlib.sha256(json.dumps(
        {"text": modality["text"]}, sort_keys=True, separators=(",", ":"),
        ensure_ascii=True, allow_nan=False,
    ).encode()).hexdigest()
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2",
        representation_version=2,
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        model_inventory_sha256="a" * 64,
        weights_sha256="b" * 64,
        processor_identity="EmbeddingGemma2Processor",
        processor_digest="c" * 64,
        tokenizer_inventory_sha256=tokenizer_sha256,
        effective_modality_config_sha256=effective_sha256,
        runtime_lock_sha256="d" * 64,
        runtime_identity="synthetic-eg2-runtime",
        package_set_sha256="e" * 64,
        lexical_interpreter_sha256="f" * 64,
        encoder_contract_id="synthetic-eg2-direct-v2",
        encoder_implementation_sha256="1" * 64,
        prompt_name="Retrieval-query",
        prompt_task="search result",
        prompt_text=prompt,
        route_contract_id="synthetic-route-v2",
        preprocessing_policy_id="synthetic-preprocessing-v2",
        capability_kind="POINT",
    )
    profiles = _build_direct_modality_eg2_profiles(identity)
    return modality, identity, profiles


def test_actual_direct_modality_loader_consumes_b12_claim_before_stub_constructor_and_refuses_replay(
    tmp_path: Path,
):
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime

    modality, identity, profiles = _direct_modality_loader_fixture(tmp_path)
    observer = Path(__file__).resolve().parents[3] / "scripts/vip-eg2-direct-modality-qualification.py"
    observer_sha256 = hashlib.sha256(observer.read_bytes()).hexdigest()
    binding, authority_path, authority_sha256, runtime = _b12_binding_and_authority(
        tmp_path,
        harness_sha256=observer_sha256,
        model_revision=identity.model_revision,
        weights_sha256=identity.weights_sha256,
        processor_digest=identity.processor_digest,
        model_inventory_sha256=identity.model_inventory_sha256,
        point_profile_fingerprint=profiles[0].profile_fingerprint,
        video_profile_fingerprint=profiles[1].profile_fingerprint,
    )
    _validate_candidate_bound_b12_harness(binding, observer_sha256)
    constructor_entries = []
    model_entry_observations = []

    class Module:
        def __init__(self):
            self.modality_config = dict(modality)
            self.processor = object()
            self.auto_model = object()

    class SentenceTransformerStub:
        def __init__(self, *_args, **_kwargs):
            assert Path(binding.attempt_marker_path).is_file()
            constructor_entries.append(True)
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class TorchStub:
        bfloat16 = object()

    def load(model_revision: str = identity.model_revision):
        return load_controlled_local_eg2_runtime(
            model_root=tmp_path,
            model_revision=model_revision,
            weights_sha256=identity.weights_sha256,
            processor_digest=identity.processor_digest,
            processor_observations_out=[],
            artifact_inventory_sha256=identity.model_inventory_sha256,
            representation_version="direct-modality-v2",
            direct_modality_identity=identity,
            expected_profile_fingerprints=tuple(profile.profile_fingerprint for profile in profiles),
            b12_qualification_binding=binding,
            model_entry_observations_out=model_entry_observations,
            _sentence_transformer_cls=SentenceTransformerStub,
            _torch_module=TorchStub(),
            _offline_override_for_test=True,
        )

    with b12_synthetic_qualification_loader_scope(
        binding=binding,
        authority_binding_path=authority_path,
        expected_trusted_binding_sha256=authority_sha256,
    ):
        load()
        assert constructor_entries == [True]
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_ALREADY_CLAIMED"):
            load()
    assert constructor_entries == [True]
    assert model_entry_observations == []

    replay_root = tmp_path / "mismatch"
    replay_root.mkdir()
    mismatch_modality, mismatch_identity, mismatch_profiles = _direct_modality_loader_fixture(replay_root)
    (replay_root / "sentence_bert_config.json").write_text(
        json.dumps({"modality_config": mismatch_modality}), encoding="utf-8",
    )
    mismatch_binding, mismatch_authority_path, mismatch_authority_sha256, _ = _b12_binding_and_authority(
        replay_root,
        model_revision=mismatch_identity.model_revision,
        weights_sha256=mismatch_identity.weights_sha256,
        processor_digest=mismatch_identity.processor_digest,
        model_inventory_sha256=mismatch_identity.model_inventory_sha256,
        point_profile_fingerprint=mismatch_profiles[0].profile_fingerprint,
        video_profile_fingerprint=mismatch_profiles[1].profile_fingerprint,
    )
    mismatch_entries = []

    class MismatchSentenceTransformerStub:
        def __init__(self, *_args, **_kwargs):
            mismatch_entries.append(True)

    with b12_synthetic_qualification_loader_scope(
        binding=mismatch_binding,
        authority_binding_path=mismatch_authority_path,
        expected_trusted_binding_sha256=mismatch_authority_sha256,
    ):
        with pytest.raises(ValueError, match="EG2_B12_QUALIFICATION_RUNTIME_MISMATCH"):
            load_controlled_local_eg2_runtime(
                model_root=replay_root,
                model_revision="wrong-candidate-model-revision",
                weights_sha256=mismatch_identity.weights_sha256,
                processor_digest=mismatch_identity.processor_digest,
                processor_observations_out=[],
                artifact_inventory_sha256=mismatch_identity.model_inventory_sha256,
                representation_version="direct-modality-v2",
                direct_modality_identity=mismatch_identity,
                expected_profile_fingerprints=tuple(
                    profile.profile_fingerprint for profile in mismatch_profiles
                ),
                b12_qualification_binding=mismatch_binding,
                model_entry_observations_out=[],
                _sentence_transformer_cls=MismatchSentenceTransformerStub,
                _torch_module=TorchStub(),
                _offline_override_for_test=True,
            )
    assert mismatch_entries == []
    assert not Path(mismatch_binding.attempt_marker_path).exists()


@pytest.mark.parametrize("field,limit", [("max_rss_bytes", 6 << 30), ("max_mps_bytes", 8 << 30),
                                         ("max_scratch_bytes", 64 << 20), ("deadline_seconds", 60)])
def test_b12_refuses_limits_above_grant(tmp_path, field, limit):
    from dataclasses import replace
    binding, *_ = _b12_binding_and_authority(tmp_path)
    with pytest.raises(ValueError, match=field.upper()):
        replace(binding, **{field: limit + 1})


def test_timeout_preserves_partial_output_and_reaps_child(tmp_path):
    import sys
    from vip_fvs.eg2_qualification import run_with_process_watchdog
    root = tmp_path / "evidence"
    with pytest.raises(TimeoutError, match="EG2_WATCHDOG_PROCESS_TIMEOUT"):
        run_with_process_watchdog([sys.executable, "-c", "import time; print('ready', flush=True); time.sleep(10)"],
                                  timeout_seconds=0.5, work_root=root, campaign_id="vip-op06-b12")
    assert (root / "stdout.partial.log").read_text().strip() == "ready"


def test_op06_requires_exact_resource_grant_and_authority(tmp_path):
    from dataclasses import replace
    from vip_fvs.eg2_candidate_identity import _verify_b12_authority_binding_file
    binding, authority, digest, _ = _b12_binding_and_authority(tmp_path)
    current = replace(binding, release_id="VIP-OP06-B12", attempt_id="attempt-001")
    with pytest.raises(ValueError, match="RESOURCE"):
        replace(current, deadline_seconds=5)
    payload = {**json.loads(authority.read_text()), "release_id": current.release_id,
               "attempt_id": current.attempt_id, "max_rss_bytes": 128}
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    authority.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    with pytest.raises(ValueError, match="FIELD_MISMATCH"):
        _verify_b12_authority_binding_file(binding=replace(current, authority_binding_sha256=digest),
            authority_binding_path=authority, expected_trusted_binding_sha256=digest)


def test_watchdog_allows_slow_valid_child_and_rejects_invalid_timeouts(tmp_path: Path):
    import sys
    from vip_fvs.eg2_qualification import run_with_process_watchdog

    completed = run_with_process_watchdog(
        [sys.executable, "-c", "import time; time.sleep(0.03); print('ok')"],
        timeout_seconds=0.5,
        work_root=tmp_path / "slow-valid",
        campaign_id="vip-op06-b12",
    )
    assert completed.returncode == 0
    assert completed.stdout.strip() == "ok"

    for bad_timeout in (0, -1.0, True, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="EG2_WATCHDOG_TIMEOUT_INVALID"):
            run_with_process_watchdog(
                [sys.executable, "-c", "print('never')"],
                timeout_seconds=bad_timeout,  # type: ignore[arg-type]
                work_root=tmp_path / f"bad-{bad_timeout}",
                campaign_id="vip-op06-b12",
            )


def test_candidate_git_identity_bounds_subprocesses_and_fails_on_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    import subprocess
    import sys
    from vip_fvs import eg2_qualification as eq

    commit = "a" * 40
    tree = "b" * 40
    release = {"candidate_commit": commit, "candidate_tree": tree}
    record = {"source_commit": commit, "source_tree": tree}
    real_check_output = subprocess.check_output
    real_check_call = subprocess.check_call
    seen_timeouts: list[tuple[str, object]] = []

    def fake_check_output(cmd, *args, **kwargs):
        seen_timeouts.append(("check_output", kwargs.get("timeout")))
        return f"{tree}\n" if "HEAD^{tree}" in cmd else f"{commit}\n"

    def fake_check_call(cmd, *args, **kwargs):
        seen_timeouts.append(("check_call", kwargs.get("timeout")))
        return 0

    monkeypatch.setattr(eq.subprocess, "check_output", fake_check_output)
    monkeypatch.setattr(eq.subprocess, "check_call", fake_check_call)
    assert eq._verify_candidate_git_identity(tmp_path, release, record) == commit
    assert seen_timeouts == [
        ("check_output", 15.0),
        ("check_output", 15.0),
        ("check_call", 15.0),
    ]

    # Slow valid work within small test budget succeeds
    monkeypatch.setattr(
        eq.subprocess,
        "check_output",
        lambda cmd, *a, **k: real_check_output(
            [sys.executable, "-c", f"import time; time.sleep(0.03); print({(tree if 'HEAD^{tree}' in cmd else commit)!r})"],
            text=True,
            timeout=k.get("timeout"),
        ),
    )
    monkeypatch.setattr(
        eq.subprocess,
        "check_call",
        lambda cmd, *a, **k: real_check_call(
            [sys.executable, "-c", "import time; time.sleep(0.03)"],
            timeout=k.get("timeout"),
        ),
    )
    assert eq._verify_candidate_git_identity(tmp_path, release, record, timeout=0.5) == commit

    # Hung check_output fails closed with EG2_CANDIDATE_GIT_TIMEOUT
    monkeypatch.setattr(
        eq.subprocess,
        "check_output",
        lambda cmd, *a, **k: real_check_output(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            text=True,
            timeout=k.get("timeout"),
        ),
    )
    with pytest.raises(ValueError, match="EG2_CANDIDATE_GIT_TIMEOUT"):
        eq._verify_candidate_git_identity(tmp_path, release, record, timeout=0.05)

    # Hung check_call fails closed with EG2_CANDIDATE_GIT_TIMEOUT
    monkeypatch.setattr(eq.subprocess, "check_output", fake_check_output)
    monkeypatch.setattr(
        eq.subprocess,
        "check_call",
        lambda cmd, *a, **k: real_check_call(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            timeout=k.get("timeout"),
        ),
    )
    with pytest.raises(ValueError, match="EG2_CANDIDATE_GIT_TIMEOUT"):
        eq._verify_candidate_git_identity(tmp_path, release, record, timeout=0.05)


def test_split_modules_are_bound_to_build_and_personal_identities():
    from vip_fvs.ordinary_v2_build import _REQUIRED_BUILD_IMPLEMENTATIONS
    from vip_fvs.personal_local_video import _PERSONAL_LOCAL_IMPLEMENTATION_PATHS
    from vip_fvs.personal_local_search import _QUERY_IMPLEMENTATION_MODULES

    root = Path(__file__).resolve().parents[3]
    for prefix in ("src/vip_fvs/_eg2_qualification_", "src/vip_fvs/_ordinary_v2_evidence_",
                   "experiments/persistent_local_index/_video_persistence_"):
        modules = {p.relative_to(root).as_posix() for p in root.glob(prefix + "*.py")}
        assert modules
        assert modules <= _REQUIRED_BUILD_IMPLEMENTATIONS
        assert modules.issubset(_PERSONAL_LOCAL_IMPLEMENTATION_PATHS)
        if "_eg2_" not in prefix:
            assert modules.issubset(_QUERY_IMPLEMENTATION_MODULES)


def test_personal_application_commitment_tracks_split_sources(tmp_path):
    from vip_fvs.personal_local_video import (
        _PERSONAL_LOCAL_IMPLEMENTATION_PATHS,
        current_personal_local_application_implementation_sha256 as digest,
    )
    from vip_fvs._implementation_sources import BUILD_MODULES

    for name in _PERSONAL_LOCAL_IMPLEMENTATION_PATHS:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
    before = digest(tmp_path)
    for name in BUILD_MODULES:
        path = tmp_path / name
        path.write_bytes(b"mutation")
        assert digest(tmp_path) != before, name
        path.write_bytes(name.encode())
    assert digest(tmp_path) == before


def test_split_runtime_and_session_have_complete_identity_coverage():
    from vip_fvs._implementation_sources import QUALIFICATION, READ_MODULES
    from vip_fvs.ordinary_v2_build import _REQUIRED_BUILD_IMPLEMENTATIONS
    from vip_fvs.personal_local_video import _PERSONAL_LOCAL_IMPLEMENTATION_PATHS

    root = Path(__file__).resolve().parents[3]
    for group in ("pilot_runtime", "local_v2_session", "personal_local_video"):
        paths = {p.relative_to(root).as_posix() for p in root.glob(f"src/vip_fvs/_{group}_*.py")}
        assert paths
        paths.add(f"src/vip_fvs/{group}.py")
        assert paths <= _REQUIRED_BUILD_IMPLEMENTATIONS
        assert paths.issubset(_PERSONAL_LOCAL_IMPLEMENTATION_PATHS)
        assert paths.issubset(READ_MODULES if group == "personal_local_video" else QUALIFICATION)


def test_personal_search_identity_covers_authorization_and_gate():
    from vip_fvs.personal_local_search import _QUERY_IMPLEMENTATION_MODULES

    root = Path(__file__).resolve().parents[3]
    helpers = {p.relative_to(root).as_posix() for p in root.glob("src/vip_fvs/_personal_local_search_*.py")}
    assert helpers
    assert helpers.issubset(_QUERY_IMPLEMENTATION_MODULES)
