"""Spawned, session-resident model owner for PERSONAL_LOCAL retrieval."""
from __future__ import annotations

import multiprocessing
from multiprocessing.connection import Connection
import resource
import sys
import time
from typing import Any


class PersonalLocalWorkerError(RuntimeError):
    pass


class _ProcessHandle:
    """Adapt multiprocessing.Process to the qualified wait/terminate protocol."""

    def __init__(self, process: object, connection: Connection) -> None:
        self._process = process
        self._connection = connection

    def is_alive(self) -> bool:
        return self._process.is_alive()

    def terminate(self) -> None:
        self._process.terminate()

    def kill(self) -> None:
        self._process.kill()

    def wait(self, timeout: float | None = None) -> None:
        self._process.join(timeout=timeout)
        if not self._process.is_alive():
            try:
                self._connection.close()
            except OSError:
                pass

    def close(self) -> None:
        try:
            self._connection.send({"kind": "close"})
        except (BrokenPipeError, EOFError, OSError):
            pass


def _load_worker_eg2_runtime(
    config: object,
    direct_identity: object,
    profiles: tuple[object, object] | None,
    binding: object,
):
    from .eg2_model_loader import load_controlled_local_eg2_runtime, verify_eg2_model_bundle

    expected_fingerprints = (
        (profiles[0].profile_fingerprint, profiles[1].profile_fingerprint)
        if profiles is not None else None
    )
    verified_bundle = verify_eg2_model_bundle(config.model_root)
    _point_runtime, runtime = load_controlled_local_eg2_runtime(
        model_root=config.model_root, model_revision=config.model_revision,
        weights_sha256=config.weights_sha256, processor_digest=config.processor_digest,
        processor_observations_out=[], model_entry_observations_out=[],
        verified_model_bundle=verified_bundle,
        artifact_inventory_sha256=config.model_inventory_sha256,
        representation_version=config.representation_version,
        direct_modality_identity=direct_identity,
        expected_profile_fingerprints=expected_fingerprints,
        precall_binding=binding, expected_binding_digest=config.expected_precall_binding_sha256,
    )
    return runtime


def _worker_main(connection: Connection, config_path: str, config_sha256: str) -> None:
    """Construct the qualified runtime in the child and serve text batches."""
    try:
        from .personal_local_retrieval import load_personal_local_retrieval_config
        from .eg2_candidate_identity import EG2CandidatePrecallBinding, LocalV2ServingPrecallBinding
        from .eg2_model_loader import _build_direct_modality_eg2_profiles
        from .local_semantic import DirectModalityEG2Identity
        from .actual_pilot_search_transport import _read_pinned_regular_file
        import hashlib
        import json

        config = load_personal_local_retrieval_config(config_path, config_sha256)
        direct_identity = None
        if config.direct_modality_identity_path is not None:
            raw = _read_pinned_regular_file(str(config.direct_modality_identity_path), max_bytes=1_048_576,
                                            code="PERSONAL_LOCAL_DIRECT_MODALITY_IDENTITY")
            if hashlib.sha256(raw).hexdigest() != config.expected_direct_modality_identity_sha256:
                raise ValueError("PERSONAL_LOCAL_DIRECT_MODALITY_IDENTITY_SHA256_MISMATCH")
            direct_identity = DirectModalityEG2Identity(**json.loads(raw.decode("utf-8", "strict")))
        profiles = None
        binding = None
        if config.representation_version == "direct-modality-v2":
            if direct_identity is None or config.precall_binding_path is None:
                raise ValueError("PERSONAL_LOCAL_RUNTIME_CONFIG_INCOMPLETE")
            profiles = _build_direct_modality_eg2_profiles(direct_identity)
            if profiles[1].profile_fingerprint != config.profile_fingerprint:
                raise ValueError("PERSONAL_LOCAL_RUNTIME_IDENTITY_MISMATCH")
            binding_raw = _read_pinned_regular_file(str(config.precall_binding_path), max_bytes=1_048_576,
                                                    code="PERSONAL_LOCAL_PRECALL_BINDING")
            try:
                binding = LocalV2ServingPrecallBinding.from_json(binding_raw)
            except ValueError:
                binding = EG2CandidatePrecallBinding.from_json(binding_raw)
            if binding.sha256 != config.expected_precall_binding_sha256:
                raise ValueError("PERSONAL_LOCAL_PRECALL_BINDING_SHA256_MISMATCH")
        runtime = _load_worker_eg2_runtime(config, direct_identity, profiles, binding)
        if (runtime.profile.runtime_identity != config.runtime_identity
                or runtime.profile.profile_fingerprint != config.profile_fingerprint):
            raise ValueError("PERSONAL_LOCAL_RUNTIME_IDENTITY_MISMATCH")
        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        rss_bytes = int(usage) if sys.platform == "darwin" else int(usage) * 1024
        mps_bytes = 0
        torch_mod = sys.modules.get("torch")
        mps_mod = getattr(torch_mod, "mps", None) if torch_mod is not None else None
        driver_bytes = getattr(mps_mod, "driver_allocated_memory", None)
        if callable(driver_bytes):
            mps_bytes = int(driver_bytes())
        connection.send({"kind": "ready", "profile_fingerprint": runtime.profile.profile_fingerprint,
                         "telemetry": {"peak_rss_bytes": rss_bytes, "mps_driver_bytes": mps_bytes}})
        while True:
            message = connection.recv()
            if type(message) is not dict or message.get("kind") not in {"embed", "close"}:
                raise ValueError("PERSONAL_LOCAL_WORKER_PROTOCOL_INVALID")
            if message["kind"] == "close":
                return
            queries = message.get("queries")
            if type(queries) is not tuple or not queries or any(type(q) is not str or not q.strip() for q in queries):
                raise ValueError("PERSONAL_LOCAL_QUERY_INVALID")
            result = runtime.embed_texts(queries)
            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            rss_bytes = int(usage) if sys.platform == "darwin" else int(usage) * 1024
            mps_bytes = 0
            torch_mod = sys.modules.get("torch")
            mps_mod = getattr(torch_mod, "mps", None) if torch_mod is not None else None
            driver_bytes = getattr(mps_mod, "driver_allocated_memory", None)
            if callable(driver_bytes):
                mps_bytes = int(driver_bytes())
            connection.send({
                "kind": "vectors", "vectors": result,
                "telemetry": {"peak_rss_bytes": rss_bytes, "mps_driver_bytes": mps_bytes},
            })
    except BaseException as exc:
        try:
            code = str(exc).partition(":")[0]
            if not code or len(code) > 120 or not code.replace("_", "").replace("-", "").isalnum():
                code = "PERSONAL_LOCAL_WORKER_FAILED"
            connection.send({"kind": "error", "code": code})
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        connection.close()


class PersonalLocalModelWorker:
    """Parent-side IPC adapter. The Process handle is registered before start."""

    def __init__(self, session: object, config: object, *, _test_worker_target: object = None) -> None:
        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe(duplex=True)
        process = context.Process(
            target=_test_worker_target or _worker_main,
            args=(child, str(config.config_path), config.config_sha256),
            daemon=False,
            name="vip-personal-local-model-worker",
        )
        self._connection = parent
        self.last_telemetry: dict[str, int] | None = None
        self.process = process
        self.handle = _ProcessHandle(process, parent)
        session.register_worker(self.handle)
        try:
            process.start()
        except BaseException:
            parent.close()
            child.close()
            raise
        child.close()
        ready = self._wait_response("ready", timeout=300.0)
        telemetry = ready.get("telemetry")
        if (type(telemetry) is not dict
                or any(type(telemetry.get(key)) is not int or telemetry[key] < 0
                       for key in ("peak_rss_bytes", "mps_driver_bytes"))):
            raise PersonalLocalWorkerError("PERSONAL_LOCAL_WORKER_TELEMETRY_INVALID")
        self.last_telemetry = telemetry

    def _wait_response(self, expected: str, *, timeout: float = 300.0) -> dict[str, Any]:
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise PersonalLocalWorkerError("PERSONAL_LOCAL_WORKER_DEADLINE_EXCEEDED")
            try:
                if self._connection.poll(min(0.05, remaining)):
                    response = self._connection.recv()
                    break
            except (EOFError, OSError) as exc:
                raise PersonalLocalWorkerError("PERSONAL_LOCAL_WORKER_TERMINATED") from exc
            if not self.process.is_alive():
                raise PersonalLocalWorkerError("PERSONAL_LOCAL_WORKER_TERMINATED")
        if type(response) is not dict or response.get("kind") != expected:
            code = response.get("code") if type(response) is dict else None
            raise PersonalLocalWorkerError(code or "PERSONAL_LOCAL_WORKER_RESPONSE_INVALID")
        return response

    def embed_texts(self, queries: tuple[str, ...]):
        self._connection.send({"kind": "embed", "queries": tuple(queries)})
        response = self._wait_response("vectors")
        telemetry = response.get("telemetry")
        if (type(telemetry) is not dict
                or any(type(telemetry.get(key)) is not int or telemetry[key] < 0
                       for key in ("peak_rss_bytes", "mps_driver_bytes"))):
            raise PersonalLocalWorkerError("PERSONAL_LOCAL_WORKER_TELEMETRY_INVALID")
        self.last_telemetry = telemetry
        return response.get("vectors")

    def close(self) -> None:
        try:
            if self.process.is_alive():
                self._connection.send({"kind": "close"})
        except (BrokenPipeError, EOFError, OSError):
            pass
        self._connection.close()
