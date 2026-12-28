from __future__ import annotations

import uuid
import hashlib
import json

import numpy as np
import pytest

from test_eg2_model_loader_ordinary_v2_build import _build_loader_fixture
from test_ordinary_v2_build_authority import NOW, _source_rights


class _SpawnTestSignatureVerifier:
    def verify(self, public_key, message, signature):
        return signature == b"test-signature"


def _reconstruct_test_only_build_authority_in_child(connection, raw, digest):
    import vip_fvs.local_v2_authority as local_authority
    from vip_fvs.ordinary_v2_build import _ordinary_v2_build_child

    local_authority._build_signature_verifier = lambda _runtime: _SpawnTestSignatureVerifier()
    import time
    _ordinary_v2_build_child(connection, raw, digest, time.monotonic() + 15)


def _supervisor_test_child(connection, mode, helper_pid_path=None):
    import base64
    import subprocess
    import sys
    import time
    from gate0.canonical_json import canonical_bytes

    message = {"schema_id": "vip07.ordinary-v2-build-child-result.v1", "kind": "provisional",
               "attempt_id": "attempt-test", "generation_id": "generation-test",
               "revision_id": "revision-test", "completion_evidence_b64": "e30="}
    if mode == "blocking":
        time.sleep(30)
    if mode == "partial-message":
        import os
        import struct
        os.write(connection.fileno(), struct.pack("!i", 64) + b"{")
        time.sleep(2)
        return
    if mode == "malformed":
        connection.send_bytes(b"not-json")
        return
    if mode == "oversized":
        connection.send_bytes(b"x" * (64 * 1024 + 1))
        return
    if mode == "orphan-helper":
        helper = subprocess.Popen([sys.executable, "-c", "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)"])
        if helper_pid_path is not None:
            from pathlib import Path
            Path(helper_pid_path).write_text(str(helper.pid))
        message["completion_evidence_b64"] = base64.b64encode(str(helper.pid).encode("ascii")).decode("ascii")
    connection.send_bytes(canonical_bytes(message))
    if mode == "abnormal-after-result":
        raise RuntimeError("fixture crash after provisional success")


def _spawned_test_only_build_child(connection, workdir):
    import traceback
    from pathlib import Path

    try:
        _spawned_test_only_build_child_impl(connection, workdir)
    except BaseException:
        (Path(workdir) / "child-error.txt").write_text(traceback.format_exc())
        raise


def _spawned_test_only_build_child_impl(connection, workdir):
    """Build a fixed synthetic TEST_ONLY revision entirely inside a fresh child."""
    import base64
    import sys
    from pathlib import Path
    from gate0.canonical_json import canonical_bytes
    from persistent_local_index.video_persistence import video_revision_paths
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    from vip_fvs.ordinary_v2_build import _build_prepared_video_revision_for_test

    class ChildPatch:
        @staticmethod
        def setattr(target, name, value):
            setattr(target, name, value)

        @staticmethod
        def setitem(target, name, value):
            target[name] = value

    root = Path(workdir)
    ChildPatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_a, **_k: EG2ResourceSnapshot(
        elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
        mps_driver_bytes=1, temp_bytes=1,
    ))
    spec, identity, window, fixture = _prepared_fixture(ChildPatch(), root)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture

    class Module:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()
            self.auto_model = object()

    class Model:
        def __init__(self):
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            return Model()

    class Torch:
        bfloat16 = object()

        class mps:
            @staticmethod
            def synchronize():
                pass

            @staticmethod
            def current_allocated_memory():
                return 1

            @staticmethod
            def driver_allocated_memory():
                return 1

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    receipt = _build_prepared_video_revision_for_test(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=scope,
        video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
        torch_module=Torch(), index_root=root / "index",
    )
    evidence_path = video_revision_paths(
        root / "index", receipt.generation_id, receipt.revision_id,
    ).root / "ordinary-build-evidence.json"
    evidence_raw = evidence_path.read_bytes()
    evidence = json.loads(evidence_raw)
    if evidence.get("classification") != "TEST_ONLY_NONQUALIFYING" or evidence.get("terminal_disposition") != "SUCCEEDED":
        raise AssertionError("private spawned build did not remain explicitly TEST_ONLY")
    connection.send_bytes(canonical_bytes({
        "schema_id": "vip07.ordinary-v2-build-child-result.v1", "kind": "provisional",
        "attempt_id": receipt.attempt_id, "generation_id": receipt.generation_id,
        "revision_id": receipt.revision_id,
        "completion_evidence_b64": base64.b64encode(evidence_raw).decode("ascii"),
    }))


def _prepared_fixture(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs.eg2_qualification import prepare_direct_modality_index_identities
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    import sys
    import types

    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape),
    ))

    revision_id = str(uuid.uuid4())
    _record, _model_root, _direct_identity, profiles, window, _old_identity = _fixed_fake_runtime_inputs(tmp_path)
    _point_spec, spec, identity = prepare_direct_modality_index_identities(
        point_profile=profiles[0], video_profile=profiles[1], window=window,
        video_revision_id=revision_id,
    )
    inventory = identity.declared_inventory[0]
    rights = _source_rights(
        monkeypatch, source_revision=inventory["source_revision_id"], source_sha256=inventory["source_sha256"],
    )
    fixture = _build_loader_fixture(
        monkeypatch, tmp_path, source_rights=rights,
        window_fingerprints=(spec.expected_coverage[0]["window_fingerprint"],),
        prepared_frame_ids=tuple(frame.frame_id for frame in window.frames),
        generation_id=identity.video_generation_id, revision_id=identity.video_revision_id,
        output_root=str(tmp_path / "index"),
    )
    return spec, identity, window, fixture


def test_ordinary_v2_build_enforces_process_budget_before_mps_initialization(monkeypatch, tmp_path):
    import sys
    import types
    from types import SimpleNamespace
    from vip_fvs import eg2_model_loader, ordinary_v2_build
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _build_prepared_video_revision_for_test

    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape),
    ))
    spec, _identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    events = []
    monkeypatch.setattr(ordinary_v2_build.resource, "getrusage", lambda *_: SimpleNamespace(
        ru_maxrss=scope.max_rss_bytes + 1 if sys.platform == "darwin"
        else (scope.max_rss_bytes // 1024) + 1,
    ))
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_a, **_k: (
        events.append("initial-telemetry") or EG2ResourceSnapshot(
            elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
            mps_driver_bytes=1, temp_bytes=1,
        )
    ))

    class Torch:
        bfloat16 = object()

        class mps:
            @staticmethod
            def synchronize():
                events.append("sync")

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    events.append("available")
                    return True

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            events.append("constructor")
            raise AssertionError("constructor must not run")

    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_RESOURCE_CEILING_EXCEEDED"):
        _build_prepared_video_revision_for_test(
            model_root=model_root, direct_identity=direct_identity, profiles=profiles,
            release=release, reservation=reservation, binding=binding, expected_scope=scope,
            video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
            torch_module=Torch(), index_root=tmp_path / "index",
        )

    assert events == []
    assert not (tmp_path / "index" / scope.generation_id / scope.revision_id).exists()
    assert not (tmp_path / "loader-reservations" / f"{reservation.reservation_id}.constructor-claim.json").exists()


def test_ordinary_v2_build_refuses_initial_mps_budget_before_constructor(monkeypatch, tmp_path):
    import sys
    import types
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    from vip_fvs.ordinary_v2_build import _build_prepared_video_revision_for_test

    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(
        zeros=lambda shape: np.zeros(shape), ones=lambda shape: np.ones(shape),
    ))
    spec, _identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    events = []
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_a, **_k: (
        events.append("initial-telemetry") or EG2ResourceSnapshot(
            elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
            mps_driver_bytes=scope.max_mps_driver_bytes + 1, temp_bytes=1,
        )
    ))

    class Torch:
        bfloat16 = object()

        class mps:
            @staticmethod
            def synchronize():
                events.append("sync")

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    events.append("available")
                    return True

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            events.append("constructor")
            raise AssertionError("constructor must not run")

    with pytest.raises((ValueError, TypeError), match="EG2_INITIAL_RESOURCE_LIMIT_EXCEEDED"):
        _build_prepared_video_revision_for_test(
            model_root=model_root, direct_identity=direct_identity, profiles=profiles,
            release=release, reservation=reservation, binding=binding, expected_scope=scope,
            video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
            torch_module=Torch(), index_root=tmp_path / "index",
        )

    assert events == ["available", "sync", "initial-telemetry"]
    assert not (tmp_path / "index" / scope.generation_id / scope.revision_id).exists()
    assert not (tmp_path / "loader-reservations" / f"{reservation.reservation_id}.constructor-claim.json").exists()


def test_private_build_composes_shared_loader_one_constructor_and_sealed_unadmitted_output(monkeypatch, tmp_path):
    from persistent_local_index.video_persistence import video_revision_paths
    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    from vip_fvs.ordinary_v2_build import _build_prepared_video_revision_for_test
    from vip_fvs.ordinary_v2_output_evidence import inspect_sealed_ordinary_v2_build_output

    spec, identity, window, (model_root, direct_identity, profiles, release, reservation, binding, scope) = _prepared_fixture(monkeypatch, tmp_path)
    calls = []

    class Module:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()
            self.auto_model = object()

    class Model:
        def __init__(self):
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append("constructor")
            return Model()

    class Torch:
        bfloat16 = object()

        class mps:
            @staticmethod
            def synchronize():
                pass

            @staticmethod
            def current_allocated_memory():
                return 1

            @staticmethod
            def driver_allocated_memory():
                return 1

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    import vip_fvs.ordinary_v2_output_evidence as output_inspector
    original_inspect = output_inspector.inspect_sealed_ordinary_v2_build_output
    evidence_seen = []

    def observe_before_publication(paths, **kwargs):
        evidence_seen.append((paths.root / "ordinary-build-evidence.json").exists())
        return original_inspect(paths, **kwargs)

    monkeypatch.setattr(output_inspector, "inspect_sealed_ordinary_v2_build_output", observe_before_publication)
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_a, **_k: EG2ResourceSnapshot(
        elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
        mps_driver_bytes=1, temp_bytes=1,
    ))

    receipt = _build_prepared_video_revision_for_test(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=scope,
        video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
        torch_module=Torch(), index_root=tmp_path / "index",
    )
    assert calls == ["constructor"]
    assert evidence_seen == [False, False, True]
    assert receipt.generation_id == identity.video_generation_id
    assert receipt.revision_id == identity.video_revision_id
    assert receipt.window_fingerprints == (scope.window_fingerprints[0],)
    assert receipt.test_only is True
    assert receipt.admission_state == "NOT_ADMITTED"
    assert receipt.semantic_quality == "NOT_OBSERVED"
    evidence_path = video_revision_paths(
        tmp_path / "index", receipt.generation_id, receipt.revision_id,
    ).root / "ordinary-build-evidence.json"
    assert __import__("hashlib").sha256(evidence_path.read_bytes()).hexdigest() == receipt.build_evidence_sha256
    import json
    evidence_record = json.loads(evidence_path.read_bytes())
    assert evidence_record["encoded_input_count"] == 1
    assert evidence_record["constructor_count"] == len(calls) == 1
    observed = inspect_sealed_ordinary_v2_build_output(
        video_revision_paths(tmp_path / "index", receipt.generation_id, receipt.revision_id),
        expected_scope=scope, independently_pinned_workload=identity,
        source_rights_proof=release._source_rights, now_utc=NOW,
        expected_build_evidence_sha256=receipt.build_evidence_sha256,
        build_release=release, reservation=reservation, binding_sha256=binding.sha256,
    )
    assert observed.provenance_disposition == "RECONCILED"
    assert observed.test_only is True
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildCompletionEvidence
    from vip_fvs.ordinary_v2_output_evidence import OrdinaryV2OutputInspectionDenied
    tampered = OrdinaryV2BuildCompletionEvidence.from_mapping({
        **evidence_record, "application_commit": "f" * 40,
    })
    absent_evidence_path = tmp_path / "held-evidence-for-negative-test.json"
    evidence_path.rename(absent_evidence_path)
    try:
        with pytest.raises(OrdinaryV2OutputInspectionDenied, match="BUILD_EVIDENCE_RECONCILIATION_FAILED"):
            inspect_sealed_ordinary_v2_build_output(
                video_revision_paths(tmp_path / "index", receipt.generation_id, receipt.revision_id),
                expected_scope=scope, independently_pinned_workload=identity,
                source_rights_proof=release._source_rights, now_utc=NOW,
                expected_build_evidence_sha256=tampered.sha256, build_release=release,
                reservation=reservation, binding_sha256=binding.sha256,
                provisional_build_evidence=tampered,
            )
        assert not evidence_path.exists()
    finally:
        absent_evidence_path.rename(evidence_path)


@pytest.mark.parametrize("failure", [
    "authority-expiry", "deadline", "lock-contention", "cancellation", "tampering", "rollback-uncertain",
])
def test_shared_parent_publisher_refuses_invalid_terminal_state_before_completion_publication(
    monkeypatch, tmp_path, failure,
):
    from datetime import datetime, timedelta, timezone
    import fcntl
    import os
    import threading
    import time
    from pathlib import Path
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildCompletionEvidence, OrdinaryV2BuildDenied, _build_prepared_video_revision,
        _publish_parent_owned_build_completion,
    )

    spec, _identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture

    class Module:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()
            self.auto_model = object()

    class Model:
        def __init__(self):
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            return Model()

    from vip_fvs import eg2_model_loader
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    monkeypatch.setattr(eg2_model_loader, "sample_local_mps_resources", lambda *_a, **_k: EG2ResourceSnapshot(
        elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
        mps_driver_bytes=1, temp_bytes=1,
    ))

    class Torch:
        bfloat16 = object()

        class mps:
            @staticmethod
            def synchronize():
                pass

            @staticmethod
            def current_allocated_memory():
                return 1

            @staticmethod
            def driver_allocated_memory():
                return 1

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    result = _build_prepared_video_revision(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=scope,
        video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
        torch_module=Torch(), index_root=tmp_path / "index", test_fixture=True,
    )
    evidence = result.completion_evidence
    authority_expiry = datetime.now(timezone.utc) + timedelta(seconds=60)
    operation_deadline = time.monotonic() + 10
    expected_error = ""
    lock_fd = None
    final_validator = lambda: None
    competing_inspector_acquired = None
    if failure == "authority-expiry":
        authority_expiry = datetime.now(timezone.utc) - timedelta(seconds=1)
        expected_error = "DEADLINE_OR_AUTHORITY_EXPIRED"
    elif failure == "deadline":
        operation_deadline = time.monotonic() - 1
        expected_error = "DEADLINE_OR_AUTHORITY_EXPIRED|OUTPUT_LOCK_DEADLINE_EXCEEDED"
    elif failure == "lock-contention":
        lock_fd = __import__("os").open(result.paths.lock, __import__("os").O_RDWR)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        operation_deadline = time.monotonic() + 0.05
        expected_error = "OUTPUT_LOCK_DEADLINE_EXCEEDED"
    elif failure == "cancellation":
        validation_count = {"value": 0}

        def cancel():
            validation_count["value"] += 1
            if validation_count["value"] == 2:
                raise KeyboardInterrupt("fixture cancellation after publication link")

        final_validator = cancel
        expected_error = "fixture cancellation after publication link"
        evidence_path = result.paths.root / "ordinary-build-evidence.json"
        attempted = threading.Event()
        competing_inspector_acquired = threading.Event()
        original_unlink = Path.unlink

        def cooperating_inspector():
            descriptor = os.open(result.paths.lock, os.O_RDWR)
            attempted.set()
            try:
                fcntl.flock(descriptor, fcntl.LOCK_SH)
                competing_inspector_acquired.set()
            finally:
                os.close(descriptor)

        contender = threading.Thread(target=cooperating_inspector, daemon=True)

        def observe_rollback_lock(path, *args, **kwargs):
            if path == evidence_path:
                contender.start()
                assert attempted.wait(1)
                assert not competing_inspector_acquired.wait(0.05), "inspector entered before rollback"
            return original_unlink(path, *args, **kwargs)

        monkeypatch.setattr(Path, "unlink", observe_rollback_lock)
    elif failure == "rollback-uncertain":
        validation_count = {"value": 0}

        def cancel_after_link():
            validation_count["value"] += 1
            if validation_count["value"] == 2:
                raise KeyboardInterrupt("fixture cancellation after publication link")

        final_validator = cancel_after_link
        expected_error = "BUILD_PUBLICATION_TERMINAL_UNCERTAIN"
        evidence_path = result.paths.root / "ordinary-build-evidence.json"
        original_unlink = Path.unlink

        def fail_owned_rollback(path, *args, **kwargs):
            if path == evidence_path:
                raise OSError("fixture refuses completion rollback")
            return original_unlink(path, *args, **kwargs)

        monkeypatch.setattr(Path, "unlink", fail_owned_rollback)
    else:
        evidence = OrdinaryV2BuildCompletionEvidence.from_mapping({
            **evidence.to_mapping(), "application_commit": "f" * 40,
        })
        expected_error = "BUILD_PARENT_OUTPUT_INVENTORY_MISMATCH|BUILD_EVIDENCE_RECONCILIATION_FAILED"

    context = pytest.raises(Exception if failure == "tampering" else (KeyboardInterrupt, OrdinaryV2BuildDenied),
                             match=expected_error)
    with context:
        try:
            _publish_parent_owned_build_completion(
                paths=result.paths, evidence=evidence, scope=scope,
                workload_identity=result.workload_identity, source_rights=release._source_rights,
                release=release, reservation=reservation, binding_sha256=binding.sha256,
                operation_deadline=operation_deadline, authority_expiry=authority_expiry,
                validate_final_authority=final_validator,
            )
        finally:
            if lock_fd is not None:
                fcntl.flock(lock_fd, fcntl.LOCK_UN)
                __import__("os").close(lock_fd)
    assert not list(result.paths.root.parent.glob(f".{result.paths.root.name}.*.ordinary-build-evidence.pending"))
    if failure == "cancellation":
        contender.join(timeout=1)
        assert competing_inspector_acquired.is_set(), "inspector remained blocked after durable rollback"
        assert not (result.paths.root / "ordinary-build-evidence.json").exists()
    elif failure == "rollback-uncertain":
        assert (result.paths.root / "ordinary-build-evidence.json").exists()
        assert not result.paths.admission_receipt.exists()
    else:
        assert not (result.paths.root / "ordinary-build-evidence.json").exists()


def test_parent_reconciliation_reaches_bounded_lock_before_any_inspector(monkeypatch, tmp_path):
    import base64
    import fcntl
    import hashlib
    import json
    import os
    import time
    from datetime import datetime, timedelta, timezone
    from pathlib import Path
    from types import SimpleNamespace
    from gate0.canonical_json import canonical_bytes
    import persistent_local_index.video_persistence as persistence
    import vip_fvs.ordinary_v2_build as build_module
    import vip_fvs.ordinary_v2_build_authority as authority
    import vip_fvs.eg2_candidate_identity as identity_module
    import vip_fvs.ordinary_v2_output_evidence as output_module
    import vip_fvs.eg2_model_loader as loader_module
    from vip_fvs.eg2_runtime import EG2ResourceSnapshot
    import vip_fvs.local_v2_authority as helper_authority
    from vip_fvs.source_authority.macos_runtime import HelperRuntime, invoke_helper
    from vip_fvs.source_authority.macos_protocol import NativeAuthorityError, NativeErrorCode

    spec, identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    monkeypatch.setattr(loader_module, "sample_local_mps_resources", lambda *_a, **_k: EG2ResourceSnapshot(
        elapsed_seconds=0.01, peak_rss_bytes=1, mps_allocated_bytes=1,
        mps_driver_bytes=1, temp_bytes=1,
    ))

    class Module:
        def __init__(self):
            self.modality_config = {"text": {"enabled": True}, "message": {"enabled": True}}
            self.processor = object()
            self.auto_model = object()

    class Model:
        def __init__(self):
            self.module = Module()

        def __getitem__(self, index):
            assert index == 0
            return self.module

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            return Model()

    class Torch:
        bfloat16 = object()

        class mps:
            @staticmethod
            def synchronize():
                pass

            @staticmethod
            def current_allocated_memory():
                return 1

            @staticmethod
            def driver_allocated_memory():
                return 1

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    result = build_module._build_prepared_video_revision(
        model_root=model_root, direct_identity=direct_identity, profiles=profiles,
        release=release, reservation=reservation, binding=binding, expected_scope=scope,
        video_spec=spec, windows=(window,), sentence_transformer_cls=Constructor,
        torch_module=Torch(), index_root=tmp_path / "index", test_fixture=True,
    )
    record = dict(result.completion_evidence.to_mapping())
    record["classification"] = "OPERATIONAL"
    record["precall_binding_sha256"] = binding.sha256
    claim_path = Path(reservation.record_path).with_name(reservation.reservation_id + ".constructor-claim.json")
    actual_claim = json.loads(claim_path.read_bytes())
    claim = {**actual_claim, "test_only": False}
    claim_raw = canonical_bytes(claim)
    record["constructor_claim_sha256"] = hashlib.sha256(claim_raw).hexdigest()
    evidence = build_module.OrdinaryV2BuildCompletionEvidence.from_mapping(record)
    provisional = {
        "attempt_id": scope.attempt_id, "generation_id": scope.generation_id,
        "revision_id": scope.revision_id,
        "completion_evidence_b64": base64.b64encode(evidence.to_bytes()).decode("ascii"),
    }
    rights = SimpleNamespace(test_only=False, envelope_sha256=release._source_rights.envelope_sha256)
    production_release = SimpleNamespace(
        test_only=False, release_sha256=release.release_sha256,
        payload=SimpleNamespace(scope=scope),
    )
    monkeypatch.setattr(build_module, "_reconstruct_ordinary_v2_build_authority_from_startup",
                        lambda *_args, **_kwargs: (rights, production_release))
    monkeypatch.setattr(authority, "require_production_ordinary_v2_build_release", lambda _release: None)
    monkeypatch.setattr(build_module, "_validate_operational_completion_evidence", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(build_module, "_validated_persisted_reservation", lambda **_kwargs: reservation)
    monkeypatch.setattr(identity_module.OrdinaryV2BuildPrecallBinding, "from_verified_authority",
                        classmethod(lambda _cls, *_args: binding))
    helper_runtime = HelperRuntime(Path("/test/helper"), None, runner=helper_authority._run_build_budgeted_helper)
    helper_timeouts = []

    def observe_parent_validation(*_args, **_kwargs):
        def runner(args, **run_kwargs):
            helper_timeouts.append(run_kwargs["timeout"])
            raise __import__("subprocess").TimeoutExpired(args, run_kwargs["timeout"])

        monkeypatch.setattr(helper_authority.subprocess, "run", runner)
        try:
            invoke_helper(helper_runtime, Path("/test/helper"), b'{"operation":"verify"}')
        except NativeAuthorityError as exc:
            assert exc.code is NativeErrorCode.NATIVE_FAILURE

    monkeypatch.setattr(identity_module, "validate_ordinary_v2_build_binding", observe_parent_validation)
    monkeypatch.setattr(build_module, "_build_authority_expiry",
                        lambda *_args: datetime.now(timezone.utc) + timedelta(minutes=5))
    monkeypatch.setattr(build_module, "load_ordinary_v2_prepared_workload",
                        lambda *_args, **_kwargs: SimpleNamespace(video_build_spec=spec))
    monkeypatch.setattr(persistence, "build_video_identity", lambda _spec: identity)
    monkeypatch.setattr(persistence, "video_revision_paths", lambda *_args, **_kwargs: result.paths)
    original_read = build_module._read_pinned_build_file

    def read_fixture(path, **kwargs):
        path = Path(path)
        if path == Path("/tmp/workload.json"):
            return b"prepared-workload-fixture"
        if path == result.paths.seal_receipt:
            return original_read(path, **kwargs)
        if path == claim_path:
            return claim_raw
        return original_read(path, **kwargs)

    monkeypatch.setattr(build_module, "_read_pinned_build_file", read_fixture)
    original_parse = build_module._parse_canonical_mapping

    def parse_fixture(raw, *, max_bytes, label):
        if label == "BUILD_CONSTRUCTOR_CLAIM":
            return claim
        return original_parse(raw, max_bytes=max_bytes, label=label)

    monkeypatch.setattr(build_module, "_parse_canonical_mapping", parse_fixture)
    inspected = []
    monkeypatch.setattr(output_module, "inspect_sealed_ordinary_v2_build_output",
                        lambda *_args, **_kwargs: inspected.append(True))
    config_raw = canonical_bytes(_build_startup_mapping())
    config = build_module.load_ordinary_v2_build_startup_config(
        config_raw, expected_config_sha256=hashlib.sha256(config_raw).hexdigest(),
    )
    lock_fd = os.open(result.paths.lock, os.O_RDWR)
    fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        with pytest.raises(build_module.OrdinaryV2BuildDenied, match="OUTPUT_LOCK_DEADLINE_EXCEEDED"):
            build_module._parent_reconcile_and_publish_build(
                config=config, provisional=provisional, operation_deadline=time.monotonic() + 0.1,
            )
        assert helper_timeouts and helper_timeouts[0] < 10.0
        assert helper_authority._ORDINARY_V2_BUILD_HELPER_DEADLINE.get() is None
    finally:
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)
    assert inspected == []


def test_private_build_rejects_window_substitution_before_model_construction(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _build_prepared_video_revision_for_test

    spec, _identity, window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    model_root, direct_identity, profiles, release, reservation, binding, scope = fixture
    calls = []

    class Constructor:
        def __new__(cls, *_args, **_kwargs):
            calls.append("constructor")
            raise AssertionError("must refuse before constructor")

    class Torch:
        bfloat16 = object()

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return True

    altered = replace(window, sampling_policy_version=window.sampling_policy_version + 1)
    with pytest.raises(OrdinaryV2BuildDenied, match="WINDOW_ORDER_OR_IDENTITY"):
        _build_prepared_video_revision_for_test(
            model_root=model_root, direct_identity=direct_identity, profiles=profiles,
            release=release, reservation=reservation, binding=binding, expected_scope=scope,
            video_spec=spec, windows=(altered,), sentence_transformer_cls=Constructor,
            torch_module=Torch(), index_root=tmp_path / "index",
        )
    assert calls == []


def test_public_build_uses_only_operator_selection_and_loader_issued_startup(monkeypatch):
    import inspect
    from gate0.canonical_json import canonical_bytes
    import vip_fvs.ordinary_v2_build as build_module

    parameters = inspect.signature(build_module.build_ordinary_v2_video_index).parameters
    assert tuple(parameters) == ("selection", "startup_config")
    assert all(parameter.kind is inspect.Parameter.KEYWORD_ONLY for parameter in parameters.values())
    raw = canonical_bytes(_build_startup_mapping())
    startup = build_module.load_ordinary_v2_build_startup_config(
        raw, expected_config_sha256=hashlib.sha256(raw).hexdigest(),
    )

    seen = []

    def child_reject(target, args, *, deadline_seconds):
        seen.append((target, args, deadline_seconds))
        raise build_module.OrdinaryV2BuildDenied(
            "BUILD_CHILD_REJECTED:BUILD_TEST_ONLY_AUTHORITY_REFUSED",
        )

    def reject_test_only(_config, *, now_utc, operation_deadline):
        raise build_module.OrdinaryV2BuildDenied("BUILD_TEST_ONLY_AUTHORITY_REFUSED")

    monkeypatch.setattr(build_module, "_reconstruct_ordinary_v2_build_authority_from_startup", reject_test_only)
    monkeypatch.setattr(build_module._OrdinaryV2BuildSupervisor, "_run_child", child_reject)
    with pytest.raises(build_module.OrdinaryV2BuildDenied, match="BUILD_TEST_ONLY_AUTHORITY_REFUSED"):
        build_module.build_ordinary_v2_video_index(selection=True, startup_config=startup)
    assert seen == []


@pytest.mark.parametrize(("expiry_second", "expected"), [(10, 6.0), (3, "expired")])
def test_public_build_pairs_expiry_with_post_reconstruction_monotonic_clock(monkeypatch, expiry_second, expected):
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from gate0.canonical_json import canonical_bytes
    import vip_fvs.ordinary_v2_build as build_module

    raw = canonical_bytes(_build_startup_mapping())
    startup = build_module.load_ordinary_v2_build_startup_config(
        raw, expected_config_sha256=hashlib.sha256(raw).hexdigest(),
    )
    class ClockDateTime(datetime):
        values = iter((datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
                       datetime(2026, 12, 11, 12, 0, 4, tzinfo=timezone.utc)))

        @classmethod
        def now(cls, _tz):
            value = next(cls.values)
            return cls(value.year, value.month, value.day, value.hour, value.minute,
                       value.second, value.microsecond, tzinfo=value.tzinfo)

    monotonic = {"value": 100.0}
    monkeypatch.setattr(build_module, "datetime", ClockDateTime)
    monkeypatch.setattr(build_module.time, "monotonic", lambda: monotonic["value"])
    def reconstruct(_config, *, now_utc, operation_deadline):
        monotonic["value"] = 104.0
        assert operation_deadline == pytest.approx(160.0)
        return SimpleNamespace(test_only=False), SimpleNamespace(test_only=False)

    monkeypatch.setattr(build_module, "_reconstruct_ordinary_v2_build_authority_from_startup", reconstruct)
    expiry = ClockDateTime(2026, 12, 11, 12, 0, expiry_second, tzinfo=timezone.utc)
    monkeypatch.setattr(build_module, "_build_authority_expiry", lambda _release, _rights: expiry)
    import vip_fvs.ordinary_v2_build_authority as build_authority
    monkeypatch.setattr(build_authority, "require_production_ordinary_v2_build_release", lambda _release: None)
    observed = []

    def child(_target, _args, *, deadline_seconds):
        observed.append(deadline_seconds)
        raise build_module.OrdinaryV2BuildDenied("fixture child stop")

    monkeypatch.setattr(build_module._OrdinaryV2BuildSupervisor, "_run_child", child)
    if expected == "expired":
        with pytest.raises(build_module.OrdinaryV2BuildDenied, match="AUTHORITY_OUTSIDE_VALIDITY_WINDOW"):
            build_module.build_ordinary_v2_video_index(selection=True, startup_config=startup)
        assert observed == []
    else:
        with pytest.raises(build_module.OrdinaryV2BuildDenied, match="fixture child stop"):
            build_module.build_ordinary_v2_video_index(selection=True, startup_config=startup)
        assert observed == [pytest.approx(expected)]


def test_public_build_refuses_missing_selection_or_unissued_startup():
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, build_ordinary_v2_video_index

    with pytest.raises(OrdinaryV2BuildDenied, match="SELECTION_REQUIRED"):
        build_ordinary_v2_video_index(selection=False, startup_config=object())
    with pytest.raises(OrdinaryV2BuildDenied, match="STARTUP_CONFIG_NOT_VERIFIER_ISSUED"):
        build_ordinary_v2_video_index(selection=True, startup_config=object())


def test_build_completion_evidence_has_closed_canonical_schema_and_digest():
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildCompletionEvidence

    record = {
        "schema_id": "vip07.ordinary-v2-build-evidence.v1",
        "classification": "TEST_ONLY_NONQUALIFYING",
        "release_sha256": "a" * 64,
        "source_rights_sha256": "b" * 64,
        "source_rights_trust_config_sha256": "c" * 64,
        "source_rights_trust_status_sha256": "d" * 64,
        "source_id": "source-1",
        "source_revision": "revision-1",
        "build_trust_config_sha256": "e" * 64,
        "build_trust_status_sha256": "f" * 64,
        "attempt_id": "attempt-1",
        "derived_reservation_id": "derived-reservation-1",
        "signed_reservation_id": "signed-reservation-1",
        "reservation_record_sha256": "e" * 64,
        "constructor_claim_sha256": "f" * 64,
        "precall_binding_sha256": "0" * 64,
        "workload_sha256": "1" * 64,
        "window_fingerprints": ["2" * 64],
        "prepared_frame_ids": ["frame-0"],
        "pts_timebase_evidence_sha256": "3" * 64,
        "application_commit": "4" * 40,
        "application_tree": "5" * 40,
        "implementation_digests": {"src/vip_fvs/ordinary_v2_build.py": "6" * 64},
        "model_revision": "model-1",
        "model_inventory_sha256": "7" * 64,
        "weights_sha256": "8" * 64,
        "processor_digest": "9" * 64,
        "runtime_lock_sha256": "a" * 64,
        "package_set_sha256": "b" * 64,
        "effective_modality_config_sha256": "c" * 64,
        "point_profile_fingerprint": "d" * 64,
        "video_profile_fingerprint": "e" * 64,
        "encoded_input_count": 1,
        "constructor_count": 1,
        "resource_observations": {"rss_bytes": 100, "mps_driver_bytes": None, "temp_bytes": 10},
        "resource_ceilings": {"max_model_loads": 1, "max_encoded_inputs": 1,
                               "max_wall_clock_seconds": 60, "max_rss_bytes": 1024,
                               "max_mps_driver_bytes": 2048, "max_temp_bytes": 4096},
        "terminal_disposition": "SUCCEEDED",
        "output_root": "/tmp/index",
        "generation_id": "generation-1",
        "revision_id": "revision-1",
        "output_inventory_sha256": "f" * 64,
        "seal_raw_sha256": "0" * 64,
    }
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(record)
    assert evidence.to_bytes() == canonical_bytes(record)
    assert evidence.sha256 == __import__("hashlib").sha256(evidence.to_bytes()).hexdigest()
    with pytest.raises(ValueError, match="closed"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "unrecognized": True})
    with pytest.raises(ValueError, match="resource observation"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({
            **record, "resource_observations": {"rss_bytes": -1, "mps_driver_bytes": None, "temp_bytes": 10},
        })
    with pytest.raises(ValueError, match="workload lists"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "window_fingerprints": ["not-a-digest"]})
    with pytest.raises(ValueError, match="implementation path"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({
            **record, "implementation_digests": {"src/vip_fvs/../secrets.py": "6" * 64},
        })
    with pytest.raises(ValueError, match="output root"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "output_root": "/tmp/../index"})


def test_operational_completion_requires_exact_counts_and_in_ceiling_sampled_resources():
    from types import SimpleNamespace
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildCompletionEvidence, OrdinaryV2BuildDenied, _validate_operational_completion_evidence,
    )

    record = {
        "schema_id": "vip07.ordinary-v2-build-evidence.v1", "classification": "OPERATIONAL",
        "release_sha256": "a" * 64, "source_rights_sha256": "b" * 64,
        "source_rights_trust_config_sha256": "c" * 64, "source_rights_trust_status_sha256": "d" * 64,
        "source_id": "source-1", "source_revision": "revision-1",
        "build_trust_config_sha256": "e" * 64, "build_trust_status_sha256": "f" * 64,
        "attempt_id": "attempt-1", "derived_reservation_id": "1" * 64,
        "signed_reservation_id": "signed-reservation-1", "reservation_record_sha256": "2" * 64,
        "constructor_claim_sha256": "3" * 64, "precall_binding_sha256": "4" * 64,
        "workload_sha256": "5" * 64, "window_fingerprints": ["6" * 64],
        "prepared_frame_ids": ["frame-1"], "pts_timebase_evidence_sha256": "7" * 64,
        "application_commit": "8" * 40, "application_tree": "9" * 40,
        "implementation_digests": {"src/vip_fvs/ordinary_v2_build.py": "a" * 64},
        "model_revision": "model-1", "model_inventory_sha256": "b" * 64,
        "weights_sha256": "c" * 64, "processor_digest": "d" * 64,
        "runtime_lock_sha256": "e" * 64, "package_set_sha256": "f" * 64,
        "effective_modality_config_sha256": "0" * 64, "point_profile_fingerprint": "1" * 64,
        "video_profile_fingerprint": "2" * 64, "encoded_input_count": 1, "constructor_count": 1,
        "resource_observations": {"rss_bytes": 100, "mps_driver_bytes": 200, "temp_bytes": 300},
        "resource_ceilings": {"max_model_loads": 1, "max_encoded_inputs": 1, "max_wall_clock_seconds": 60,
                              "max_rss_bytes": 1000, "max_mps_driver_bytes": 2000, "max_temp_bytes": 4000},
        "terminal_disposition": "SUCCEEDED", "output_root": "/tmp/index", "generation_id": "generation-1",
        "revision_id": "revision-1", "output_inventory_sha256": "3" * 64, "seal_raw_sha256": "4" * 64,
    }
    scope = SimpleNamespace(
        window_fingerprints=("6" * 64,), prepared_frame_ids=("frame-1",), max_model_loads=1,
        max_encoded_inputs=1, max_wall_clock_seconds=60, max_rss_bytes=1000,
        max_mps_driver_bytes=2000, max_temp_bytes=4000,
    )
    evidence = OrdinaryV2BuildCompletionEvidence.from_mapping(record)
    _validate_operational_completion_evidence(evidence, scope=scope)
    with pytest.raises(OrdinaryV2BuildDenied, match="RESOURCE_OBSERVATION_INVALID"):
        _validate_operational_completion_evidence(
            OrdinaryV2BuildCompletionEvidence.from_mapping({
                **record, "resource_observations": {"rss_bytes": 100, "mps_driver_bytes": None, "temp_bytes": 300},
            }),
            scope=scope,
        )
    with pytest.raises(OrdinaryV2BuildDenied, match="ACCOUNTING_MISMATCH"):
        _validate_operational_completion_evidence(
            OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "encoded_input_count": 0}), scope=scope,
        )


def _build_startup_mapping():
    from test_ordinary_v2_build_authority import _build_scope
    from vip_fvs.ordinary_v2_build_authority import _RESERVATION_ROOT
    from vip_fvs.ordinary_v2_build import _REQUIRED_BUILD_IMPLEMENTATIONS

    scope = _build_scope("e" * 64, "c" * 64)
    scope_values = scope.to_dict()
    scope_values["implementation_digests"] = {
        path: scope_values["implementation_digests"].get(path, "a" * 64)
        for path in _REQUIRED_BUILD_IMPLEMENTATIONS
    }
    scope_values.update(workload_sha256="2" * 64, pts_timebase_evidence_sha256="3" * 64,
                        output_root="/tmp/index", revision_id="revision-1")
    return {
        "schema_id": "vip07.ordinary-v2-build-startup.v1",
        "build_release": {"path": "/tmp/build-release.json", "sha256": "a" * 64},
        "build_trust": {
            "config_path": "/tmp/build-trust-config.json", "config_sha256": "b" * 64,
            "status_path": "/tmp/build-trust-status.json", "status_sha256": "c" * 64,
            "issuer_id": "build-issuer", "fingerprint": "d" * 64,
        },
        "source_rights": {
            "path": "/tmp/source-rights.json", "sha256": "e" * 64,
            "trust": {
                "config_path": "/tmp/rights-trust-config.json", "config_sha256": "f" * 64,
                "status_path": "/tmp/rights-trust-status.json", "status_sha256": "0" * 64,
                "issuer_id": "rights-issuer", "fingerprint": "1" * 64,
            },
        },
        "expected_authority": scope_values,
        "owner_manifest": {"path": "/tmp/owner-manifest.json", "sha256": "5" * 64,
                            "authorization_ref": "rights-1"},
        "prepared_workload": {"path": "/tmp/workload.json", "sha256": "2" * 64,
                              "artifact_root": "/tmp/prepared"},
        "qualification": {"preflight_path": "/tmp/preflight.json", "preflight_sha256": "7" * 64,
                           "receipt_path": "/tmp/qualification.json", "receipt_sha256": "8" * 64,
                           "binding_path": "/tmp/precall-binding.json", "binding_sha256": "9" * 64,
                           "binding_file_sha256": "0" * 64},
        "application": {"commit": scope_values["application_commit"], "tree": scope_values["application_tree"],
                        "implementation_digests": {
                            path: (scope_values["implementation_digests"].get(path, "a" * 64))
                            for path in _REQUIRED_BUILD_IMPLEMENTATIONS
                        }},
        "runtime": {"model_root": "/tmp/model", **{key: scope_values[key] for key in (
            "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
            "package_set_sha256", "effective_modality_config_sha256", "point_profile_fingerprint", "video_profile_fingerprint",
        )}},
        "output": {"namespace": f"{scope_values['generation_id']}/{scope_values['revision_id']}",
                   "index_root": "/tmp/index", "reservation_root": str(_RESERVATION_ROOT)},
    }


def test_build_startup_config_is_loader_issued_from_canonical_independently_pinned_bytes():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import load_ordinary_v2_build_startup_config

    raw = canonical_bytes(_build_startup_mapping())
    config = load_ordinary_v2_build_startup_config(raw, expected_config_sha256=hashlib.sha256(raw).hexdigest())
    assert config.to_bytes() == raw
    assert config.sha256 == hashlib.sha256(raw).hexdigest()
    assert config.expected_authority["attempt_id"] == "attempt-1"


def test_historical_qualification_receipt_must_match_independent_startup_pin(tmp_path):
    import hashlib
    from types import SimpleNamespace
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied, _verify_pinned_qualification_receipt,
        load_ordinary_v2_build_startup_config,
    )

    receipt_path = tmp_path / "qualification.json"
    receipt_raw = canonical_bytes({"schema_id": "fixture.receipt.v1"})
    receipt_path.write_bytes(receipt_raw)
    mapping = _build_startup_mapping()
    mapping["qualification"] = dict(mapping["qualification"],
        receipt_path=str(receipt_path), receipt_sha256=hashlib.sha256(receipt_raw).hexdigest())
    startup_raw = canonical_bytes(mapping)
    config = load_ordinary_v2_build_startup_config(
        startup_raw, expected_config_sha256=hashlib.sha256(startup_raw).hexdigest())

    _verify_pinned_qualification_receipt(
        config, SimpleNamespace(receipt_raw_sha256=hashlib.sha256(receipt_raw).hexdigest()))
    with pytest.raises(OrdinaryV2BuildDenied, match="RECEIPT_IDENTITY_MISMATCH"):
        _verify_pinned_qualification_receipt(config, SimpleNamespace(receipt_raw_sha256="0" * 64))


def test_spawn_supervisor_accepts_only_bounded_provisional_result_after_clean_reap():
    from vip_fvs.ordinary_v2_build import _OrdinaryV2BuildSupervisor

    result = _OrdinaryV2BuildSupervisor._run_child_for_test(
        _supervisor_test_child, ("success",), deadline_seconds=5.0,
    )
    assert result["kind"] == "provisional"
    assert result["attempt_id"] == "attempt-test"


def test_spawned_private_build_fixture_completes_only_as_test_only_unadmitted(monkeypatch, tmp_path):
    from persistent_local_index.video_persistence import video_revision_paths
    from vip_fvs.ordinary_v2_build import _OrdinaryV2BuildSupervisor

    result = _OrdinaryV2BuildSupervisor._run_child_for_test(
        _spawned_test_only_build_child, (str(tmp_path),), deadline_seconds=20.0,
    )
    raw = result["completion_evidence_bytes"]
    evidence = json.loads(raw)
    paths = video_revision_paths(
        tmp_path / "index", result["generation_id"], result["revision_id"],
    )
    assert evidence["classification"] == "TEST_ONLY_NONQUALIFYING"
    assert evidence["terminal_disposition"] == "SUCCEEDED"
    assert hashlib.sha256(paths.root.joinpath("ordinary-build-evidence.json").read_bytes()).digest() == hashlib.sha256(raw).digest()
    assert not paths.admission_receipt.exists()


@pytest.mark.parametrize("mode", ["malformed", "oversized", "abnormal-after-result", "orphan-helper"])
def test_spawn_supervisor_suppresses_malformed_oversized_or_abnormal_child_result(mode):
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _OrdinaryV2BuildSupervisor

    with pytest.raises(OrdinaryV2BuildDenied):
        _OrdinaryV2BuildSupervisor._run_child_for_test(
            _supervisor_test_child, (mode,), deadline_seconds=5.0,
        )


def test_spawn_supervisor_terminates_and_reaps_blocking_child_without_late_success():
    import time
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _OrdinaryV2BuildSupervisor

    started = time.monotonic()
    with pytest.raises(OrdinaryV2BuildDenied, match="DEADLINE"):
        _OrdinaryV2BuildSupervisor._run_child_for_test(
            _supervisor_test_child, ("blocking",), deadline_seconds=2.0,
        )
    assert time.monotonic() - started < 7.0


def test_spawn_supervisor_kills_sigterm_resistant_group_helper_after_primary_exit(tmp_path):
    import os
    import time
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _OrdinaryV2BuildSupervisor

    pid_path = tmp_path / "helper.pid"
    with pytest.raises(OrdinaryV2BuildDenied):
        _OrdinaryV2BuildSupervisor._run_child_for_test(
            _supervisor_test_child, ("orphan-helper", str(pid_path)), deadline_seconds=5.0,
        )
    helper_pid = int(pid_path.read_text())
    deadline = time.monotonic() + 2.0
    while time.monotonic() < deadline:
        try:
            os.kill(helper_pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.02)
    else:
        pytest.fail("SIGTERM-resistant helper survived supervisor cleanup")


def test_supervisor_kills_worker_if_termination_precedes_process_group_setup():
    import multiprocessing
    import time
    from vip_fvs.ordinary_v2_build import _OrdinaryV2BuildSupervisor

    process = multiprocessing.get_context("spawn").Process(target=time.sleep, args=(30,))
    process.start()
    _OrdinaryV2BuildSupervisor._terminate_and_reap(process)
    assert not process.is_alive()
    assert process.exitcode is not None


def test_spawn_supervisor_deadline_bounds_partial_ipc_message_reads():
    import time
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _OrdinaryV2BuildSupervisor

    started = time.monotonic()
    with pytest.raises(OrdinaryV2BuildDenied, match="IPC|DEADLINE"):
        _OrdinaryV2BuildSupervisor._run_child_for_test(
            _supervisor_test_child, ("partial-message",), deadline_seconds=0.5,
        )
    assert time.monotonic() - started < 1.5


def test_signed_wall_clock_budget_includes_parent_preflight_time():
    from datetime import datetime, timedelta, timezone
    from vip_fvs.ordinary_v2_build import _tighten_build_operation_deadline

    start = 100.0
    expiry = datetime(2030, 1, 1, tzinfo=timezone.utc)
    now = expiry - timedelta(seconds=100)
    assert _tighten_build_operation_deadline(
        operation_started=start, current_deadline=start + 300, monotonic_now=start + 8,
        max_wall_clock_seconds=10, authority_expiry=expiry, now_utc=now,
    ) == start + 10


@pytest.mark.parametrize("failure", ["deadline", "authority-expiry"])
def test_final_build_publication_window_refuses_expired_or_late_authority(monkeypatch, failure):
    from datetime import datetime, timezone
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _require_build_publication_window

    now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    monotonic = 10.0 if failure == "deadline" else 9.0
    expiry = now if failure == "authority-expiry" else datetime(2026, 12, 11, 12, 1, tzinfo=timezone.utc)
    monkeypatch.setattr("vip_fvs.ordinary_v2_build.time.monotonic", lambda: monotonic)
    with pytest.raises(OrdinaryV2BuildDenied, match="DEADLINE_OR_AUTHORITY_EXPIRED"):
        _require_build_publication_window(
            operation_deadline=10.0, authority_expiry=expiry, now_utc=now,
        )


def test_final_publication_rechecks_deadline_after_slow_authority_validation(monkeypatch):
    from datetime import datetime, timezone
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _revalidate_build_publication_authority

    clock = {"value": 9.0}
    monkeypatch.setattr("vip_fvs.ordinary_v2_build.time.monotonic", lambda: clock["value"])
    now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)
    publication = []

    def slow_validator():
        clock["value"] = 10.0

    with pytest.raises(OrdinaryV2BuildDenied, match="DEADLINE_OR_AUTHORITY_EXPIRED"):
        _revalidate_build_publication_authority(
            slow_validator, operation_deadline=10.0,
            authority_expiry=datetime(2026, 12, 11, 12, 1, tzinfo=timezone.utc),
        )
        publication.append("visible")
    assert publication == []


def test_final_publication_cancellation_during_authority_validation_propagates(monkeypatch):
    from datetime import datetime, timezone
    from vip_fvs.ordinary_v2_build import _revalidate_build_publication_authority

    monkeypatch.setattr("vip_fvs.ordinary_v2_build.time.monotonic", lambda: 1.0)
    publication = []

    def cancelled():
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        _revalidate_build_publication_authority(
            cancelled, operation_deadline=10.0,
            authority_expiry=datetime(2026, 12, 11, 12, 1, tzinfo=timezone.utc),
        )
        publication.append("visible")
    assert publication == []


def test_required_build_implementation_identity_cannot_be_a_caller_selected_subset():
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _REQUIRED_BUILD_IMPLEMENTATIONS
    from vip_fvs.ordinary_v2_build import _require_build_implementation_identities

    supplied = {path: "0" * 64 for path in _REQUIRED_BUILD_IMPLEMENTATIONS}
    _require_build_implementation_identities(supplied)
    supplied.pop("experiments/persistent_local_index/video_persistence.py")
    with pytest.raises(OrdinaryV2BuildDenied, match="REQUIRED_IMPLEMENTATION_IDENTITY_MISSING"):
        _require_build_implementation_identities(supplied)


def test_current_runtime_identity_refuses_historical_record_without_live_interpreter_match():
    from pathlib import Path
    from types import SimpleNamespace
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _verify_current_build_runtime_identity

    with pytest.raises(OrdinaryV2BuildDenied, match="CURRENT_RUNTIME_IDENTITY_MISMATCH"):
        _verify_current_build_runtime_identity(
            {"lexical_interpreter": "/historical/python"}, SimpleNamespace(), Path(__file__).resolve().parents[3],
        )


def test_pinned_model_free_runtime_identity_matches_r233_qualification_digests(tmp_path):
    import json
    import os
    import subprocess
    from pathlib import Path

    repository = Path(__file__).resolve().parents[3]
    preflight_path = repository / "docs/agent-runs/2026-12-09-r193-runtime-readiness/R233_LIVE_IDENTITY_PREFLIGHT.json"
    if not preflight_path.is_file():
        pytest.skip("R233 pinned runtime preflight is not present in this checkout")
    preflight = json.loads(preflight_path.read_text())
    identity = preflight["live_identity"]
    from vip_fvs.eg2_candidate_identity import _PINNED_MODEL

    interpreter = Path(_PINNED_MODEL["lexical_interpreter"])
    if not interpreter.is_file():
        pytest.skip("pinned local runtime is unavailable on this host")
    environment_prefix = str(interpreter.parent.parent)
    record = {
        "lexical_interpreter": str(interpreter), "lexical_interpreter_sha256": identity["interpreter_sha256"],
        "environment_prefix": environment_prefix, "python_version": identity["python_version"],
        "platform": identity["platform"],
    }
    runtime_identity = {
        "runtime_identity": identity["runtime_id"], "runtime_lock_sha256": identity["runtime_lock_sha256"],
        "package_set_sha256": identity["package_set_sha256"],
        "lexical_interpreter_sha256": identity["interpreter_sha256"],
    }
    code = r'''
import json, sys
from pathlib import Path
from types import SimpleNamespace
from vip_fvs.ordinary_v2_build import _verify_current_build_runtime_identity, OrdinaryV2BuildDenied
record=json.loads(sys.argv[1]); identity=SimpleNamespace(**json.loads(sys.argv[2]))
root=Path(sys.argv[3])
_verify_current_build_runtime_identity(record, identity, root)
identity.package_set_sha256="0"*64
try:
    _verify_current_build_runtime_identity(record, identity, root)
except OrdinaryV2BuildDenied as exc:
    assert "IDENTITY_MISMATCH" in str(exc)
else:
    raise AssertionError("substituted current package digest was accepted")
'''
    environment = dict(os.environ, PYTHONPATH=os.pathsep.join((str(repository / "src"), str(repository / "experiments"))))
    completed = subprocess.run(
        [str(interpreter), "-c", code, json.dumps(record), json.dumps(runtime_identity), str(repository)],
        cwd=repository, env=environment, capture_output=True, text=True, timeout=20,
    )
    assert completed.returncode == 0, completed.stderr or completed.stdout


def test_model_inventory_commitment_is_recomputed_before_build(monkeypatch):
    import json
    import vip_fvs.eg2_model_loader as loader
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _verify_build_model_inventory

    inventory = {"weights.bin": "a" * 64, "processor.json": "b" * 64}
    expected = hashlib.sha256(json.dumps(
        inventory, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")).hexdigest()
    monkeypatch.setattr(loader, "verify_eg2_artifact_inventory", lambda _root: inventory)
    _verify_build_model_inventory("synthetic-model-root", expected)
    with pytest.raises(OrdinaryV2BuildDenied, match="MODEL_INVENTORY_COMMITMENT_MISMATCH"):
        _verify_build_model_inventory("synthetic-model-root", "0" * 64)


def test_acceptance_implementation_bytes_must_match_the_pinned_git_tree(tmp_path):
    import subprocess
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _verify_build_implementation_git_blob

    repository = tmp_path / "repo"
    path = repository / "src/vip_fvs/runtime_dependency.py"
    path.parent.mkdir(parents=True)
    path.write_bytes(b"pinned implementation\n")
    subprocess.run(["git", "init", "-q", str(repository)], check=True)
    subprocess.run(["git", "-C", str(repository), "config", "user.name", "R264 test"], check=True)
    subprocess.run(["git", "-C", str(repository), "config", "user.email", "r264-test@example.invalid"], check=True)
    subprocess.run(["git", "-C", str(repository), "add", "src/vip_fvs/runtime_dependency.py"], check=True)
    subprocess.run(["git", "-C", str(repository), "commit", "-q", "-m", "fixture"], check=True)
    commit = subprocess.run(
        ["git", "-C", str(repository), "rev-parse", "HEAD"], capture_output=True, text=True, check=True,
    ).stdout.strip()
    _verify_build_implementation_git_blob(
        commit=commit, repository_root=repository, locator="src/vip_fvs/runtime_dependency.py",
        implementation_raw=b"pinned implementation\n",
    )
    with pytest.raises(OrdinaryV2BuildDenied, match="IMPLEMENTATION_TREE_IDENTITY_MISMATCH"):
        _verify_build_implementation_git_blob(
            commit=commit, repository_root=repository, locator="src/vip_fvs/runtime_dependency.py",
            implementation_raw=b"substituted implementation\n",
        )


def test_build_git_verification_helpers_respect_remaining_deadline(monkeypatch, tmp_path):
    import subprocess
    from types import SimpleNamespace
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied, _verify_build_implementation_git_blob,
    )

    clock = {"value": 10.0}
    timeouts = []

    def fake_run(_args, *, timeout, **_kwargs):
        timeouts.append(timeout)
        clock["value"] += 0.05
        return SimpleNamespace(stdout=b"abc123\n")

    monkeypatch.setattr("vip_fvs.ordinary_v2_build.time.monotonic", lambda: clock["value"])
    monkeypatch.setattr(subprocess, "run", fake_run)
    _verify_build_implementation_git_blob(
        commit="1" * 40, repository_root=tmp_path,
        locator="src/vip_fvs/ordinary_v2_build.py", implementation_raw=b"pinned",
        operation_deadline=10.25,
    )
    assert timeouts == [pytest.approx(0.25), pytest.approx(0.20)]
    clock["value"] = 10.26
    with pytest.raises(OrdinaryV2BuildDenied, match="VERIFICATION_BUDGET_EXHAUSTED"):
        _verify_build_implementation_git_blob(
            commit="1" * 40, repository_root=tmp_path,
            locator="src/vip_fvs/ordinary_v2_build.py", implementation_raw=b"pinned",
            operation_deadline=10.25,
        )


def test_workload_occurrences_must_use_the_independently_verified_rights_reference():
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _require_workload_authorization_refs

    manifest = {"declared_inventory": [{"authorization_ref": "rights:verified"}],
                "video_build_spec": {"expected_coverage": [{"occurrence_bindings": [
                    {"authorization_ref": "rights:verified"},
                ]}]}}
    _require_workload_authorization_refs(manifest, "rights:verified")
    manifest["video_build_spec"]["expected_coverage"][0]["occurrence_bindings"][0]["authorization_ref"] = "rights:other"
    with pytest.raises(OrdinaryV2BuildDenied, match="OCCURRENCE_AUTHORIZATION_MISMATCH"):
        _require_workload_authorization_refs(manifest, "rights:verified")


def test_video_persistence_profile_rejects_substituted_space_and_runtime(monkeypatch, tmp_path):
    from dataclasses import replace
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _require_video_spec_profile_matches

    spec, _identity, _window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    video_profile = fixture[2][1]
    _require_video_spec_profile_matches(spec, video_profile)
    with pytest.raises(OrdinaryV2BuildDenied, match="PERSISTENCE_PROFILE_RECONCILIATION_FAILED"):
        _require_video_spec_profile_matches(replace(spec, runtime_identity="substituted"), video_profile)


def test_spawned_worker_reconstructs_test_only_proofs_and_refuses_before_production_reservation(monkeypatch, tmp_path):
    from pathlib import Path
    from gate0.canonical_json import canonical_bytes
    from test_ordinary_v2_build_authority import _trust_bytes

    _spec, _identity, _window, fixture = _prepared_fixture(monkeypatch, tmp_path)
    _model_root, _direct_identity, _profiles, release, reservation, _binding, scope = fixture
    mapping = _build_startup_mapping()
    scope_values = scope.to_dict()
    mapping["expected_authority"] = scope_values
    mapping["source_rights"] = dict(mapping["source_rights"])
    mapping["source_rights"]["sha256"] = scope.source_rights_grant_sha256
    mapping["owner_manifest"] = {
        "path": str(tmp_path / "owner-manifest.json"), "sha256": "5" * 64,
        "authorization_ref": release._source_rights.payload.scope.authorization_ref,
    }
    mapping["prepared_workload"] = dict(mapping["prepared_workload"], sha256=scope.workload_sha256)
    mapping["application"] = {
        "commit": scope.application_commit, "tree": scope.application_tree,
        "implementation_digests": dict(scope.implementation_digests),
    }
    mapping["runtime"] = {"model_root": str(_model_root), **{name: getattr(scope, name) for name in (
        "model_revision", "model_inventory_sha256", "weights_sha256", "processor_digest", "runtime_lock_sha256",
        "package_set_sha256", "effective_modality_config_sha256", "point_profile_fingerprint",
        "video_profile_fingerprint",
    )}}
    mapping["output"] = {
        "namespace": f"{scope.generation_id}/{scope.revision_id}", "index_root": scope.output_root,
        "reservation_root": mapping["output"]["reservation_root"],
    }
    build_trust_config, build_trust_status = _trust_bytes("ORDINARY_V2_BUILD")
    rights_trust_config, rights_trust_status = _trust_bytes("ORDINARY_V2_SOURCE_RIGHTS")
    build_trust_doc = json.loads(build_trust_config)
    rights_trust_doc = json.loads(rights_trust_config)

    def write(name, raw):
        path = tmp_path / name
        path.write_bytes(raw)
        return str(path), hashlib.sha256(raw).hexdigest()

    build_release_path, build_release_sha = write("build-release.json", release.envelope_bytes)
    build_config_path, build_config_sha = write("build-trust-config.json", build_trust_config)
    build_status_path, build_status_sha = write("build-trust-status.json", build_trust_status)
    rights_path, rights_sha = write("source-rights.json", release._source_rights.envelope_bytes)
    rights_config_path, rights_config_sha = write("rights-trust-config.json", rights_trust_config)
    rights_status_path, rights_status_sha = write("rights-trust-status.json", rights_trust_status)
    mapping["build_release"] = {"path": build_release_path, "sha256": build_release_sha}
    mapping["build_trust"] = {
        "config_path": build_config_path, "config_sha256": build_config_sha,
        "status_path": build_status_path, "status_sha256": build_status_sha,
        "issuer_id": build_trust_doc["issuer_ref"], "fingerprint": build_trust_doc["fingerprint_sha256"],
    }
    mapping["source_rights"] = {
        "path": rights_path, "sha256": rights_sha,
        "trust": {
            "config_path": rights_config_path, "config_sha256": rights_config_sha,
            "status_path": rights_status_path, "status_sha256": rights_status_sha,
            "issuer_id": rights_trust_doc["issuer_ref"], "fingerprint": rights_trust_doc["fingerprint_sha256"],
        },
    }
    raw = canonical_bytes(mapping)
    digest = hashlib.sha256(raw).hexdigest()
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _OrdinaryV2BuildSupervisor
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_CHILD_REJECTED:BUILD_TEST_ONLY_AUTHORITY_REFUSED"):
        _OrdinaryV2BuildSupervisor._run_child_for_test(
            _reconstruct_test_only_build_authority_in_child, (raw, digest), deadline_seconds=15,
        )
    assert reservation.test_only is True
    assert not (Path(reservation.record_path).parent / f"{reservation.reservation_id}.constructor-claim.json").exists()


@pytest.mark.parametrize("mutation, message", [
    (lambda value: value.update(extra=True), "FIELDS_ARE_NOT_CLOSED"),
    (lambda value: value["build_trust"].update(extra=True), "FIELDS_ARE_NOT_CLOSED"),
    (lambda value: value["build_release"].update(path="relative.json"), "PATH_IS_UNSAFE"),
    (lambda value: value["application"].update(implementation_digests={"../code.py": "c" * 64}), "CROSS_BINDING_MISMATCH"),
])
def test_build_startup_config_rejects_open_or_unsafe_contract(mutation, message):
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, load_ordinary_v2_build_startup_config

    value = _build_startup_mapping()
    mutation(value)
    raw = canonical_bytes(value)
    with pytest.raises(OrdinaryV2BuildDenied, match=message):
        load_ordinary_v2_build_startup_config(raw, expected_config_sha256=hashlib.sha256(raw).hexdigest())


def test_build_startup_config_rejects_unpinned_or_noncanonical_bytes():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, load_ordinary_v2_build_startup_config

    raw = canonical_bytes(_build_startup_mapping())
    with pytest.raises(OrdinaryV2BuildDenied, match="DIGEST_MISMATCH"):
        load_ordinary_v2_build_startup_config(raw, expected_config_sha256="0" * 64)
    with pytest.raises(OrdinaryV2BuildDenied, match="NONCANONICAL"):
        load_ordinary_v2_build_startup_config(b"{ }", expected_config_sha256=hashlib.sha256(b"{ }").hexdigest())


def _prepared_workload_mapping(*, window_start_pts=0, frame_artifact_bytes=None):
    import hashlib
    import io
    from persistent_local_index.video_persistence import VideoBuildSpec
    from PIL import Image
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint

    spec = VideoBuildSpec.synthetic_fixture(window_start_pts=window_start_pts)
    coverage = dict(spec.expected_coverage[0])
    source_sha256 = coverage["source_sha256"]
    decoded_sha256 = "b" * 64
    artifact = {"artifact_sha256": "b" * 64, "media_type": "image/png", "width": 1, "height": 1, "byte_length": 8}
    if frame_artifact_bytes is not None:
        with Image.open(io.BytesIO(frame_artifact_bytes)) as image:
            rgb = image.convert("RGB")
            artifact = {"artifact_sha256": hashlib.sha256(frame_artifact_bytes).hexdigest(),
                        "media_type": "image/png", "width": rgb.width, "height": rgb.height,
                        "byte_length": len(frame_artifact_bytes)}
            # R250/R254 identity binds the exact prepared artifact bytes.
            decoded_sha256 = artifact["artifact_sha256"]
    window = OrderedVideoWindow(
        source_sha256=source_sha256, stream_index=coverage["stream_index"],
        start_pts=coverage["start_pts"], end_pts_exclusive=coverage["end_pts_exclusive"],
        timebase_num=coverage["timebase_num"], timebase_den=coverage["timebase_den"],
        construction_id=coverage["construction_id"], sampling_policy_id=coverage["sampling_policy_id"],
        sampling_policy_version=coverage["sampling_policy_version"],
        frames=(OrderedVideoFrame("frame-0", coverage["start_pts"], decoded_sha256, None),),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    expected = {**coverage, "window_fingerprint": fingerprint}
    if frame_artifact_bytes is not None:
        from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
        binding = dict(expected["occurrence_bindings"][0])
        binding["temporal_binding_sha256"] = temporal_binding_sha256(
            window_fingerprint=fingerprint, occurrence_id=binding["occurrence_id"],
            source_revision_id=binding["source_revision_id"], source_sha256=source_sha256,
            authorization_ref=binding["authorization_ref"], stream_index=window.stream_index,
            start_pts=window.start_pts, end_pts_exclusive=window.end_pts_exclusive,
            timebase_num=window.timebase_num, timebase_den=window.timebase_den,
        )
        expected["occurrence_bindings"] = [binding]
        spec = VideoBuildSpec(
            space=spec.space, policy=spec.policy, runtime_identity=spec.runtime_identity,
            declared_inventory=spec.declared_inventory, expected_coverage=(expected,), revision_id=spec.revision_id,
            qualification_mode=spec.qualification_mode,
            video_storage_schema_version=spec.video_storage_schema_version,
            processor_receipt_schema_id=spec.processor_receipt_schema_id,
            seal_receipt_schema_id=spec.seal_receipt_schema_id,
            admission_receipt_schema_id=spec.admission_receipt_schema_id,
        )
    binding = dict(expected["occurrence_bindings"][0])
    inventory = dict(spec.declared_inventory[0])
    manifest = {
        "schema_id": "vip07.ordinary-v2-prepared-workload.v1",
        "source_identity": {"source_id": "source-1", "source_revision_id": inventory["source_revision_id"], "source_sha256": source_sha256},
        "declared_inventory": [inventory],
        "video_build_spec": {
            "space": dict(spec.space), "policy": dict(spec.policy), "runtime_identity": spec.runtime_identity,
            "declared_inventory": [inventory], "expected_coverage": [expected], "revision_id": spec.revision_id,
            "qualification_mode": spec.qualification_mode, "video_storage_schema_version": spec.video_storage_schema_version,
            "processor_receipt_schema_id": spec.processor_receipt_schema_id,
            "seal_receipt_schema_id": spec.seal_receipt_schema_id,
            "admission_receipt_schema_id": spec.admission_receipt_schema_id,
        },
        "occurrence_bindings": [binding],
        "windows": [{
            "window": {key: expected[key] for key in ("source_sha256", "stream_index", "start_pts", "end_pts_exclusive",
                       "timebase_num", "timebase_den", "construction_id", "sampling_policy_id", "sampling_policy_version")},
            "window_fingerprint": fingerprint,
            "frames": [{"frame_id": "frame-0", "pts": coverage["start_pts"], "decoded_input_sha256": decoded_sha256,
                        "artifact_locator": "frames/frame-0.png", **artifact}],
        }],
    }
    return manifest


def test_prepared_workload_uses_exact_canonical_bytes_and_separate_pts_timebase_commitment():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256

    value = _prepared_workload_mapping()
    raw = canonical_bytes(value)
    pts_sha256 = ordinary_v2_pts_timebase_sha256(value)
    workload = load_ordinary_v2_prepared_workload(
        raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=pts_sha256,
    )
    assert workload.sha256 == hashlib.sha256(raw).hexdigest()
    assert workload.pts_timebase_evidence_sha256 == pts_sha256
    assert workload.manifest["windows"][0]["frames"][0]["artifact_sha256"] == "b" * 64
    assert workload.manifest["windows"][0]["frames"][0]["decoded_input_sha256"] == "b" * 64


def test_personal_local_preparation_reuses_verified_prepared_workload_seams(tmp_path):
    import hashlib
    import io
    from PIL import Image
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
        prepare_personal_local_video_inputs,
    )

    image = Image.new("RGB", (1, 1), (20, 40, 60))
    encoded = io.BytesIO()
    image.save(encoded, format="PNG")
    artifact_root = tmp_path / "artifacts"
    (artifact_root / "frames").mkdir(parents=True)
    (artifact_root / "frames" / "frame-0.png").write_bytes(encoded.getvalue())
    value = _prepared_workload_mapping(frame_artifact_bytes=encoded.getvalue())
    raw = canonical_bytes(value)
    workload = load_ordinary_v2_prepared_workload(
        raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=ordinary_v2_pts_timebase_sha256(value),
    )
    spec, windows = prepare_personal_local_video_inputs(
        workload, expected_workload_sha256=workload.sha256,
        expected_pts_timebase_evidence_sha256=workload.pts_timebase_evidence_sha256,
        artifact_root=artifact_root,
    )
    assert spec.revision_id == workload.video_build_spec.revision_id
    assert len(windows) == 1 and windows[0].frames[0].payload.size == (1, 1)


def test_prepared_workload_rejects_reordered_pts_and_artifact_escape():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied, load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )

    for mutation, error in (
        (lambda value: value["windows"][0]["frames"][0].update(pts=True), "FRAME_INVALID"),
        (lambda value: value["windows"][0]["frames"][0].update(artifact_locator="../outside.png"), "FRAME_LOCATOR_INVALID"),
    ):
        value = _prepared_workload_mapping()
        mutation(value)
        raw = canonical_bytes(value)
        pts_sha256 = ordinary_v2_pts_timebase_sha256(value)
        with pytest.raises(OrdinaryV2BuildDenied, match=error):
            load_ordinary_v2_prepared_workload(
                raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
                expected_pts_timebase_evidence_sha256=pts_sha256,
            )


def test_prepared_workload_rejects_valid_artifact_bytes_with_substituted_decoded_identity():
    import hashlib
    import io
    from PIL import Image
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied, load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )

    image = Image.new("RGB", (2, 2), color=(20, 30, 40))
    encoded = io.BytesIO()
    image.save(encoded, format="PNG")
    value = _prepared_workload_mapping(frame_artifact_bytes=encoded.getvalue())
    frame = value["windows"][0]["frames"][0]
    assert frame["artifact_sha256"] == hashlib.sha256(encoded.getvalue()).hexdigest()
    frame["decoded_input_sha256"] = "f" * 64
    raw = canonical_bytes(value)
    with pytest.raises(OrdinaryV2BuildDenied, match="FRAME_IDENTITY_MISMATCH"):
        load_ordinary_v2_prepared_workload(
            raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
            expected_pts_timebase_evidence_sha256=ordinary_v2_pts_timebase_sha256(value),
        )


def test_prepared_workload_rejects_changed_pts_against_independent_commitment():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied, load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
    )

    original = _prepared_workload_mapping()
    expected_pts_sha256 = ordinary_v2_pts_timebase_sha256(original)
    changed = _prepared_workload_mapping(window_start_pts=1)
    raw = canonical_bytes(changed)
    with pytest.raises(OrdinaryV2BuildDenied, match="PTS_TIMEBASE_COMMITMENT_MISMATCH"):
        load_ordinary_v2_prepared_workload(
            raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
            expected_pts_timebase_evidence_sha256=expected_pts_sha256,
        )


def test_build_startup_config_is_immutable_and_direct_construction_is_refused():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildStartupConfig, load_ordinary_v2_build_startup_config,
    )

    raw = canonical_bytes(_build_startup_mapping())
    config = load_ordinary_v2_build_startup_config(raw, expected_config_sha256=hashlib.sha256(raw).hexdigest())
    with pytest.raises(TypeError, match="loader-issued"):
        OrdinaryV2BuildStartupConfig(raw, config.sha256, config.value, object())
    with pytest.raises(TypeError):
        config.value["expected_authority"]["attempt_id"] = "substituted"


def test_build_startup_config_rejects_incomplete_implementation_identity_set():
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, load_ordinary_v2_build_startup_config

    value = _build_startup_mapping()
    value["application"]["implementation_digests"] = {
        "src/vip_fvs/ordinary_v2_build.py": "a" * 64,
    }
    value["expected_authority"]["implementation_digests"] = dict(
        value["application"]["implementation_digests"],
    )
    raw = canonical_bytes(value)
    with pytest.raises(OrdinaryV2BuildDenied, match="APPLICATION_IDENTITY_INVALID"):
        load_ordinary_v2_build_startup_config(raw, expected_config_sha256=hashlib.sha256(raw).hexdigest())


def test_build_startup_config_file_requires_independent_digest_pin(tmp_path):
    import hashlib
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_build_startup_config_file, OrdinaryV2BuildDenied,
    )

    raw = canonical_bytes(_build_startup_mapping())
    config_path = tmp_path / "startup.json"
    config_path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    config = load_ordinary_v2_build_startup_config_file(config_path, expected_config_sha256=digest)
    assert config.to_bytes() == raw
    with pytest.raises(OrdinaryV2BuildDenied, match="DIGEST_MISMATCH"):
        load_ordinary_v2_build_startup_config_file(config_path, expected_config_sha256="0" * 64)


def test_prepared_workload_preserves_historical_prepared_input_identity_and_fingerprint(tmp_path):
    import hashlib
    import io
    from PIL import Image
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
        reconstruct_ordinary_v2_prepared_windows,
    )

    buffer = io.BytesIO()
    Image.new("RGB", (2, 3), color=(20, 40, 60)).save(buffer, format="PNG")
    artifact = buffer.getvalue()
    manifest = _prepared_workload_mapping(frame_artifact_bytes=artifact)
    raw = canonical_bytes(manifest)
    workload = load_ordinary_v2_prepared_workload(
        raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=ordinary_v2_pts_timebase_sha256(manifest),
    )
    artifact_root = tmp_path / "prepared"
    (artifact_root / "frames").mkdir(parents=True)
    (artifact_root / "frames/frame-0.png").write_bytes(artifact)
    windows = reconstruct_ordinary_v2_prepared_windows(workload, artifact_root=artifact_root)
    frame = windows[0].frames[0]
    assert frame.decoded_input_sha256 == manifest["windows"][0]["frames"][0]["decoded_input_sha256"]
    assert frame.decoded_input_sha256 == manifest["windows"][0]["frames"][0]["artifact_sha256"]
    assert frame.payload.size == (2, 3)
    from vip_fvs.eg2_runtime import ordered_video_window_fingerprint
    assert ordered_video_window_fingerprint(windows[0]) == manifest["windows"][0]["window_fingerprint"]


def test_prepared_workload_reconstruction_rejects_artifact_substitution(tmp_path):
    import hashlib
    import io
    from PIL import Image
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied, load_ordinary_v2_prepared_workload, ordinary_v2_pts_timebase_sha256,
        reconstruct_ordinary_v2_prepared_windows,
    )

    buffer = io.BytesIO()
    Image.new("RGB", (2, 2), color=(1, 2, 3)).save(buffer, format="PNG")
    artifact = buffer.getvalue()
    manifest = _prepared_workload_mapping(frame_artifact_bytes=artifact)
    raw = canonical_bytes(manifest)
    workload = load_ordinary_v2_prepared_workload(
        raw, expected_workload_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pts_timebase_evidence_sha256=ordinary_v2_pts_timebase_sha256(manifest),
    )
    root = tmp_path / "prepared"
    (root / "frames").mkdir(parents=True)
    changed_artifact = bytearray(artifact)
    changed_artifact[-1] ^= 1
    (root / "frames/frame-0.png").write_bytes(changed_artifact)
    with pytest.raises(OrdinaryV2BuildDenied, match="ARTIFACT_DIGEST_MISMATCH"):
        reconstruct_ordinary_v2_prepared_windows(workload, artifact_root=root)


def test_build_pinned_file_reader_rejects_symlink_substitution_and_digest_change(tmp_path):
    import hashlib
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _read_pinned_build_file

    target = tmp_path / "target.json"
    target.write_bytes(b"canonical")
    digest = hashlib.sha256(b"canonical").hexdigest()
    assert _read_pinned_build_file(target, expected_sha256=digest, max_bytes=64) == b"canonical"
    changed = tmp_path / "changed.json"
    changed.write_bytes(b"tamperedd")
    with pytest.raises(OrdinaryV2BuildDenied, match="DIGEST_MISMATCH"):
        _read_pinned_build_file(changed, expected_sha256=digest, max_bytes=64)
    symlink = tmp_path / "alias.json"
    symlink.symlink_to(target)
    with pytest.raises(OrdinaryV2BuildDenied, match="UNAVAILABLE"):
        _read_pinned_build_file(symlink, expected_sha256=digest, max_bytes=64)
    with pytest.raises(OrdinaryV2BuildDenied, match="SIZE_INVALID"):
        _read_pinned_build_file(target, expected_sha256=digest, max_bytes=2)


def test_open_absolute_directory_nofollow_handles_sandbox_eperm_and_refuses_symlinks(
    tmp_path, monkeypatch
):
    import errno
    import hashlib
    import os
    import sys
    import vip_fvs.ordinary_v2_build as ordinary_v2_build
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _read_pinned_build_file

    if sys.platform != "darwin":
        pytest.skip("Darwin-specific App Sandbox ancestor EPERM fallback")

    real_parent = tmp_path / "build_parent"
    real_dir = real_parent / "pinned"
    real_dir.mkdir(parents=True)
    target = real_dir / "target.json"
    target.write_bytes(b"canonical")
    digest = hashlib.sha256(b"canonical").hexdigest()

    real_open = os.open

    def sandbox_eperm_open(path, flags, *args, **kwargs):
        if os.fspath(path) == os.sep and kwargs.get("dir_fd") is None:
            raise PermissionError(errno.EPERM, "Operation not permitted", path)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(ordinary_v2_build.os, "open", sandbox_eperm_open)
    assert _read_pinned_build_file(target, expected_sha256=digest, max_bytes=64) == b"canonical"

    alias_parent = tmp_path / "alias_parent"
    alias_parent.symlink_to(real_parent, target_is_directory=True)
    with pytest.raises(OrdinaryV2BuildDenied, match="UNAVAILABLE"):
        _read_pinned_build_file(
            alias_parent / "pinned" / "target.json", expected_sha256=digest, max_bytes=64
        )


def test_startup_config_validator_preserves_fail_closed_precedence():
    import copy
    import hashlib
    import json
    from gate0.canonical_json import canonical_bytes
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, load_ordinary_v2_build_startup_config

    base = _build_startup_mapping()

    def load_mutated(payload):
        raw = canonical_bytes(payload)
        return load_ordinary_v2_build_startup_config(
            raw, expected_config_sha256=hashlib.sha256(raw).hexdigest(),
        )

    # 1. Digest mismatch fails before JSON decoding or schema validation.
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_DIGEST_MISMATCH"):
        load_ordinary_v2_build_startup_config(b"not-json", expected_config_sha256="0" * 64)

    # 2. Noncanonical JSON fails before field-closure validation.
    noncanonical = json.dumps({"extra": 1}, indent=2).encode("utf-8")
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_NONCANONICAL"):
        load_ordinary_v2_build_startup_config(
            noncanonical, expected_config_sha256=hashlib.sha256(noncanonical).hexdigest(),
        )

    # 3. Section closure fails before unsafe path and cross-binding checks.
    bad = copy.deepcopy(base)
    bad["build_release"]["unexpected"] = True
    bad["build_release"]["path"] = "relative/path"
    bad["output"]["reservation_root"] = "/tmp/wrong-root"
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_FIELDS_ARE_NOT_CLOSED"):
        load_mutated(bad)

    # 4. Unsafe path in build_release fails before digest/text in later sections and cross-binding checks.
    bad = copy.deepcopy(base)
    bad["build_release"]["path"] = "/tmp/../escape"
    bad["build_trust"]["config_sha256"] = "not-hex"
    bad["output"]["reservation_root"] = "/tmp/wrong-root"
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_PATH_IS_UNSAFE"):
        load_mutated(bad)

    # 5. Invalid digest fails before invalid text and cross-binding checks.
    bad = copy.deepcopy(base)
    bad["build_release"]["sha256"] = "not-hex"
    bad["build_trust"]["issuer_id"] = ""
    bad["output"]["reservation_root"] = "/tmp/wrong-root"
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_DIGEST_INVALID"):
        load_mutated(bad)

    # 6. Cross-binding mismatch fails before reservation root and implementation identity checks.
    bad = copy.deepcopy(base)
    bad["output"]["index_root"] = "/tmp/other-index"
    bad["output"]["reservation_root"] = "/tmp/wrong-root"
    bad["application"]["implementation_digests"]["../escape.py"] = "bad"
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_EXPECTATION_CROSS_BINDING_MISMATCH"):
        load_mutated(bad)

    # 7. Reservation root mismatch fails closed once cross-bindings match.
    bad = copy.deepcopy(base)
    bad["output"]["reservation_root"] = "/tmp/wrong-root"
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_STARTUP_CONFIG_RESERVATION_ROOT_MISMATCH"):
        load_mutated(bad)


def test_current_runtime_identity_preserves_unavailable_and_record_before_identity_ordering(tmp_path):
    import hashlib
    import importlib.metadata
    import json
    import platform
    import sys
    from pathlib import Path
    from types import SimpleNamespace
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _verify_current_build_runtime_identity

    class _ExplodingIdentity:
        def __getattr__(self, name):
            raise AssertionError(f"identity attribute {name!r} accessed before record validation")

    # Missing runtime config fails closed as UNAVAILABLE.
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_CURRENT_RUNTIME_IDENTITY_UNAVAILABLE"):
        _verify_current_build_runtime_identity({}, _ExplodingIdentity(), tmp_path)

    # Create a valid synthetic runtime config and lock file under tmp_path.
    lock_file = tmp_path / "runtime.lock"
    lock_file.write_bytes(b"pinned-lock-bytes\n")
    lock_sha = hashlib.sha256(lock_file.read_bytes()).hexdigest()
    runtime_cfg = tmp_path / "config/runtime/eg2-mps-py313-darwin-arm64-v2.json"
    runtime_cfg.parent.mkdir(parents=True)
    runtime_cfg.write_text(json.dumps({
        "runtime": {"id": "eg2-test-runtime", "lock_path": "runtime.lock", "lock_sha256": lock_sha},
    }))

    executable = Path(sys.executable).absolute()
    observed_record = {
        "lexical_interpreter": str(executable),
        "environment_prefix": str(Path(sys.prefix).resolve()),
        "python_version": sys.version.split()[0],
        "platform": f"{platform.system().lower()}-{platform.machine().lower()}",
    }

    # Record mismatch must fail before accessing any identity attributes.
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_CURRENT_RUNTIME_IDENTITY_MISMATCH"):
        _verify_current_build_runtime_identity(
            {**observed_record, "platform": "wrong-platform"}, _ExplodingIdentity(), tmp_path,
        )

    interpreter_sha = hashlib.sha256(executable.read_bytes()).hexdigest()
    packages = {
        dist.metadata.get("Name").lower().replace("_", "-"): dist.version
        for dist in importlib.metadata.distributions()
        if dist.metadata.get("Name")
    }
    package_sha = hashlib.sha256(json.dumps(
        packages, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode()).hexdigest()
    matching_identity = SimpleNamespace(
        lexical_interpreter_sha256=interpreter_sha,
        runtime_identity="eg2-test-runtime",
        runtime_lock_sha256=lock_sha,
        package_set_sha256=package_sha,
    )
    _verify_current_build_runtime_identity(observed_record, matching_identity, tmp_path)

    # Identity digest mismatch fails closed once record checks pass.
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_CURRENT_RUNTIME_IDENTITY_MISMATCH"):
        _verify_current_build_runtime_identity(
            observed_record,
            SimpleNamespace(**{**matching_identity.__dict__, "package_set_sha256": "0" * 64}),
            tmp_path,
        )


def test_operational_completion_validation_preserves_accounting_before_resource_ceiling_order():
    from types import SimpleNamespace
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildCompletionEvidence, OrdinaryV2BuildDenied, _validate_operational_completion_evidence,
    )

    record = {
        "schema_id": "vip07.ordinary-v2-build-evidence.v1", "classification": "OPERATIONAL",
        "release_sha256": "a" * 64, "source_rights_sha256": "b" * 64,
        "source_rights_trust_config_sha256": "c" * 64, "source_rights_trust_status_sha256": "d" * 64,
        "source_id": "source-1", "source_revision": "revision-1",
        "build_trust_config_sha256": "e" * 64, "build_trust_status_sha256": "f" * 64,
        "attempt_id": "attempt-1", "derived_reservation_id": "1" * 64,
        "signed_reservation_id": "signed-reservation-1", "reservation_record_sha256": "2" * 64,
        "constructor_claim_sha256": "3" * 64, "precall_binding_sha256": "4" * 64,
        "workload_sha256": "5" * 64, "window_fingerprints": ["6" * 64],
        "prepared_frame_ids": ["frame-1"], "pts_timebase_evidence_sha256": "7" * 64,
        "application_commit": "8" * 40, "application_tree": "9" * 40,
        "implementation_digests": {"src/vip_fvs/ordinary_v2_build.py": "a" * 64},
        "model_revision": "model-1", "model_inventory_sha256": "b" * 64,
        "weights_sha256": "c" * 64, "processor_digest": "d" * 64,
        "runtime_lock_sha256": "e" * 64, "package_set_sha256": "f" * 64,
        "effective_modality_config_sha256": "0" * 64, "point_profile_fingerprint": "1" * 64,
        "video_profile_fingerprint": "2" * 64, "encoded_input_count": 1, "constructor_count": 1,
        "resource_observations": {"rss_bytes": 100, "mps_driver_bytes": 200, "temp_bytes": 300},
        "resource_ceilings": {"max_model_loads": 1, "max_encoded_inputs": 1, "max_wall_clock_seconds": 60,
                              "max_rss_bytes": 1000, "max_mps_driver_bytes": 2000, "max_temp_bytes": 4000},
        "terminal_disposition": "SUCCEEDED", "output_root": "/tmp/index", "generation_id": "generation-1",
        "revision_id": "revision-1", "output_inventory_sha256": "3" * 64, "seal_raw_sha256": "4" * 64,
    }
    scope = SimpleNamespace(
        window_fingerprints=("6" * 64,), prepared_frame_ids=("frame-1",), max_model_loads=1,
        max_encoded_inputs=1, max_wall_clock_seconds=60, max_rss_bytes=1000,
        max_mps_driver_bytes=2000, max_temp_bytes=4000,
    )

    # from_mapping: digest errors fail before text errors, resource observation before ceiling errors.
    with pytest.raises(ValueError, match="digest is invalid: release_sha256"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({**record, "release_sha256": "bad", "source_id": ""})
    with pytest.raises(ValueError, match="resource observation is invalid"):
        OrdinaryV2BuildCompletionEvidence.from_mapping({
            **record,
            "resource_observations": {"rss_bytes": -1, "mps_driver_bytes": 0, "temp_bytes": 0},
            "resource_ceilings": {"max_model_loads": 0},
        })

    # Accounting mismatch must fail before resource ceiling checks.
    both_bad = OrdinaryV2BuildCompletionEvidence.from_mapping({
        **record,
        "encoded_input_count": 2,
        "resource_observations": {"rss_bytes": 9999, "mps_driver_bytes": 200, "temp_bytes": 300},
    })
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_COMPLETION_ACCOUNTING_MISMATCH"):
        _validate_operational_completion_evidence(both_bad, scope=scope)

    # Over-ceiling observations fail closed for each tracked resource dimension.
    for key, value in (("rss_bytes", 1001), ("mps_driver_bytes", 2001), ("temp_bytes", 4001)):
        over_budget = OrdinaryV2BuildCompletionEvidence.from_mapping({
            **record,
            "resource_observations": {**record["resource_observations"], key: value},
        })
        with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_COMPLETION_RESOURCE_OBSERVATION_INVALID"):
            _validate_operational_completion_evidence(over_budget, scope=scope)


def test_build_helper_and_operation_budget_deadlines_clip_and_fail_closed():
    import time
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from vip_fvs.ordinary_v2_build import (
        OrdinaryV2BuildDenied,
        _BuildBudgetTracker,
        _remaining_build_helper_timeout,
        _tighten_build_operation_deadline,
    )

    assert _remaining_build_helper_timeout(None) == 5.0
    assert 0.0 < _remaining_build_helper_timeout(time.monotonic() + 20.0) <= 5.0
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_VERIFICATION_BUDGET_EXHAUSTED"):
        _remaining_build_helper_timeout(time.monotonic() - 0.1)
    now_utc = datetime.now(timezone.utc)
    tightened = _tighten_build_operation_deadline(
        operation_started=100.0, current_deadline=160.0, monotonic_now=110.0,
        max_wall_clock_seconds=60, authority_expiry=now_utc + timedelta(seconds=15), now_utc=now_utc,
    )
    assert tightened == pytest.approx(125.0, abs=0.05)
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_DEADLINE_INPUT_INVALID"):
        _tighten_build_operation_deadline(
            operation_started=100.0, current_deadline=160.0, monotonic_now=110.0,
            max_wall_clock_seconds=60, authority_expiry=datetime.now(), now_utc=now_utc,
        )
    expired_tracker = _BuildBudgetTracker(
        started=time.monotonic() - 10.0,
        expected_scope=SimpleNamespace(
            max_wall_clock_seconds=1, max_rss_bytes=10**12, max_temp_bytes=10**9, max_mps_driver_bytes=10**9,
        ),
        torch_module=None, test_fixture=True, observed={"rss_bytes": 0, "mps_driver_bytes": None, "temp_bytes": 0},
    )
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_DEADLINE_EXCEEDED"):
        expired_tracker.sample()


def test_staging_state_rollback_and_pending_cleanup_enforce_inode_ownership(tmp_path):
    import os
    from vip_fvs.ordinary_v2_build import OrdinaryV2BuildDenied, _StagingState

    output_root = tmp_path / "revision"
    output_root.mkdir()

    # 1. Uncommitted staging file is unlinked and fd closed on cleanup.
    state = _StagingState(
        evidence_path=output_root / "ordinary-build-evidence.json",
        pending_path=tmp_path / ".pending-1",
    )
    state.stage(b'{"ok":true}')
    staged_fd = state.fd
    assert state.pending_path.exists()
    state.cleanup_pending(tmp_path)
    assert not state.pending_path.exists()
    with pytest.raises(OSError):
        os.fstat(staged_fd)

    # 2. Committed staging state preserves pending path and still closes fd.
    committed = _StagingState(
        evidence_path=output_root / "ordinary-build-evidence.json",
        pending_path=tmp_path / ".pending-2",
    )
    committed.stage(b'{"committed":true}')
    committed_fd = committed.fd
    committed.committed = True
    committed.cleanup_pending(tmp_path)
    assert committed.pending_path.exists()
    with pytest.raises(OSError):
        os.fstat(committed_fd)

    # 3. Swapped-inode pending file is NOT unlinked by cleanup, while fd is closed.
    swapped = _StagingState(
        evidence_path=output_root / "ordinary-build-evidence.json",
        pending_path=tmp_path / ".pending-3",
    )
    swapped.stage(b'{"original":true}')
    swapped.pending_path.unlink()
    swapped.pending_path.write_bytes(b'{"replacement":true}')
    swapped.cleanup_pending(tmp_path)
    assert swapped.pending_path.read_bytes() == b'{"replacement":true}'

    # 4. Rollback unlinks only when evidence_path matches staged inode; swapped inode is terminal uncertain.
    rb_ok = _StagingState(
        evidence_path=output_root / "ordinary-build-evidence.json",
        pending_path=tmp_path / ".pending-4",
    )
    rb_ok.stage(b'{"rollback":true}')
    os.link(rb_ok.pending_path, rb_ok.evidence_path)
    rb_ok.publication_link_attempted = True
    rb_ok.rollback_while_locked(output_root)
    assert not rb_ok.evidence_path.exists()
    rb_ok.cleanup_pending(tmp_path)

    rb_swapped = _StagingState(
        evidence_path=output_root / "ordinary-build-evidence.json",
        pending_path=tmp_path / ".pending-5",
    )
    rb_swapped.stage(b'{"mine":true}')
    rb_swapped.evidence_path.write_bytes(b'{"other":true}')
    rb_swapped.publication_link_attempted = True
    with pytest.raises(OrdinaryV2BuildDenied, match="BUILD_PUBLICATION_TERMINAL_UNCERTAIN"):
        rb_swapped.rollback_while_locked(output_root)
    assert rb_swapped.evidence_path.read_bytes() == b'{"other":true}'
    rb_swapped.cleanup_pending(tmp_path)

