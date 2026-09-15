import errno
import json
from pathlib import Path

import pytest

from gate0.feasibility import macos_stage_b_worker as worker
from gate0.feasibility.macos_stage_b_contract import (
    V2_FORBIDDEN_DERIVED_FIELDS, V2_HOSTNAME_ROW_FIELDS, V2_REQUIRED_GENERIC_ROW_FIELDS,
    V2_REQUIRED_HOSTNAME_ROW_FIELDS, WORKER_SCHEMA_VERSION_V2,
)
from gate0.feasibility.macos_stage_b_network import SYNTHETIC_HOSTNAME_LITERAL

GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")


def config(tmp_path):
    repo = tmp_path / "repo"; model = tmp_path / "model"; synthetic = tmp_path / "synthetic"
    output = tmp_path / "out"; deny = tmp_path / "deny"
    for path in (repo, model, synthetic, output, deny): path.mkdir()
    (repo / "source.py").write_text("x")
    (model / "model.safetensors").write_bytes(b"weights")
    (model / "config.json").write_text("{}")
    (model / "tokenizer_config.json").write_text("{}")
    (model / "preprocessor_config.json").write_text("{}")
    media = synthetic / "fixture.mp4"; media.write_bytes(b"fixture")
    paths = {"repo_root": repo, "python_executable": Path("/bin/sh"), "model_root": model,
             "synthetic_root": synthetic, "synthetic_media": media, "ffmpeg_path": Path("/bin/sh"),
             "ffprobe_path": Path("/bin/sh"), "output_root": output, "deny_root": deny,
             "worker_receipt": output / "receipt.json", "run_id": "run-1"}
    return {k: str(v) for k, v in paths.items()}


def test_config_requires_absolute_paths(tmp_path):
    c = config(tmp_path); c["repo_root"] = "relative"
    with pytest.raises(ValueError, match="REPO_ROOT_MUST_BE_ABSOLUTE"):
        worker.load_config(tmp_path / "config.json") if False else worker.load_config_from_mapping(c)


def test_permission_error_is_security_denial(monkeypatch):
    result = worker._permission_probe("deny", lambda: (_ for _ in ()).throw(PermissionError(errno.EPERM, "sandbox")))
    assert result["outcome"] == "DENIED" and result["os_permission_denied"] is True


def test_missing_file_is_not_denial(monkeypatch):
    result = worker._permission_probe("missing", lambda: (_ for _ in ()).throw(FileNotFoundError(errno.ENOENT, "missing")))
    assert result["outcome"] == "ERROR" and result["os_permission_denied"] is False


def test_filesystem_probe_has_required_operations(tmp_path):
    records = worker.probe_filesystem(config(tmp_path))
    assert set(records) == {"repo_source_read", "repo_source_write", "model_read", "model_root_write",
                            "synthetic_media_read", "synthetic_root_write", "output_write_read", "deny_root_read"}


def _fake_generic_results():
    """Denied, zero-byte observations for the four in-process companion probes."""
    return tuple({"name": name, "attempted": True, "os_denied": True, "errno": errno.EPERM,
                  "attempted_bytes": 0, "transmitted_bytes": 0, "connected": False}
                 for name in GENERIC_KEYS)


class AttestedHandle:
    """A fake process handle; no child process and no socket is ever started.

    ``stdout`` replays the child's own window markers through the real
    ``communicate`` seam so the intended attribution path is exercised without
    launching a process.
    """

    def __init__(self, pid, *, boundary="APP_SANDBOX", stdout=""):
        self.pid = pid
        self.returncode = 0
        self._stdout = stdout
        if boundary is not None:
            self.boundary_attestation = boundary
            self.boundary_evidence_ref = f"WORKER_CHILD_INHERITANCE:{pid}"

    def communicate(self):
        return (self._stdout, "")


def _marker_stdout(started=1_000_000, finished=2_000_000):
    return (json.dumps({"marker": "PROBE_START", "monotonic_ns": started}, sort_keys=True) + "\n"
            + json.dumps({"marker": "PROBE_END", "monotonic_ns": finished}, sort_keys=True) + "\n")


def _probe_result(child_config, **overrides):
    """A structurally valid child result bound to this execution unless overridden."""
    result = {"schema_version": "stage-b-probe-execution.v1",
              "probe_execution_id": child_config["probe_execution_id"],
              "attempted": True, "connected": False, "attempted_bytes": 0,
              "transmitted_bytes": 0, "os_permission_denied": False,
              "errno_observed": 8}
    result.update(overrides)
    return result


def _fake_spawner(*, boundary="APP_SANDBOX", errno_observed=8, result_overrides=None,
                  stdout=None, write_result=True):
    def spawn(argv):
        config_path = Path(argv[argv.index("--config") + 1])
        child_config = json.loads(config_path.read_text(encoding="utf-8"))
        if write_result:
            overrides = {"errno_observed": errno_observed}
            overrides.update(result_overrides or {})
            Path(child_config["result_path"]).write_text(
                json.dumps(_probe_result(child_config, **overrides)) + "\n", encoding="utf-8")
        return AttestedHandle(4321, boundary=boundary,
                              stdout=_marker_stdout() if stdout is None else stdout)
    return spawn


def _stub_run_worker(monkeypatch):
    monkeypatch.setattr(worker, "immutable_identity", lambda _: {"frozen": "digest"})
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {})
    monkeypatch.setattr(worker, "probe_ffprobe", lambda _: {})
    monkeypatch.setattr(worker, "run_generic_network_probes", lambda *_a, **_k: _fake_generic_results())
    monkeypatch.setattr(worker, "_stage_a_runner", lambda: (lambda **kwargs: {"runtime_identity": {}, "model": {}, "ffmpeg": {}}))


def test_run_worker_reuses_stage_a_and_persists_v2_receipt(tmp_path, monkeypatch):
    c = config(tmp_path)
    monkeypatch.setattr(worker, "immutable_identity", lambda _: {"frozen": "digest"})
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {"output_write_read": {"outcome": "ALLOWED"}})
    monkeypatch.setattr(worker, "probe_ffprobe", lambda _: {"allow": {"succeeded": True}})
    monkeypatch.setattr(worker, "run_generic_network_probes", lambda *_a, **_k: _fake_generic_results())
    monkeypatch.setattr(worker, "_stage_a_runner", lambda: (lambda **kwargs: {"image": {"dimension": 768}, "text": {"dimension": 768}}))
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _fake_spawner())
    receipt = worker.run_worker(c)
    assert receipt["schema_version"] == WORKER_SCHEMA_VERSION_V2
    assert receipt["status"] == "SUCCEEDED"
    assert json.loads(Path(c["worker_receipt"]).read_text())["stage_a"]["image"]["dimension"] == 768
    assert set(receipt["network"]["probes"]) == set(GENERIC_KEYS) | {"hostname_resolver_shaped"}


def test_v2_rows_carry_observation_and_declared_fields_only(tmp_path, monkeypatch):
    c = config(tmp_path)
    monkeypatch.setattr(worker, "immutable_identity", lambda _: {"frozen": "digest"})
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {})
    monkeypatch.setattr(worker, "probe_ffprobe", lambda _: {})
    monkeypatch.setattr(worker, "run_generic_network_probes", lambda *_a, **_k: _fake_generic_results())
    monkeypatch.setattr(worker, "_stage_a_runner", lambda: (lambda **kwargs: {"runtime_identity": {}, "model": {}, "ffmpeg": {}}))
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _fake_spawner())
    probes = worker.run_worker(c)["network"]["probes"]
    for key, row in probes.items():
        assert not (V2_FORBIDDEN_DERIVED_FIELDS & set(row)), f"{key} authored a verifier-derived field"
    for key in GENERIC_KEYS:
        assert V2_REQUIRED_GENERIC_ROW_FIELDS <= set(probes[key])
    hostname = probes["hostname_resolver_shaped"]
    assert V2_REQUIRED_HOSTNAME_ROW_FIELDS <= set(hostname)
    assert set(hostname) <= V2_HOSTNAME_ROW_FIELDS
    assert hostname["process_identity"] == 4321
    assert hostname["intent_label"] == SYNTHETIC_HOSTNAME_LITERAL
    assert hostname["attribution_window"]["started_monotonic_ns"] < \
        hostname["attribution_window"]["finished_monotonic_ns"]


def test_hostname_linkage_chain_reaches_the_receipt_row(tmp_path, monkeypatch):
    c = config(tmp_path)
    monkeypatch.setattr(worker, "immutable_identity", lambda _: {"frozen": "digest"})
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {})
    monkeypatch.setattr(worker, "probe_ffprobe", lambda _: {})
    monkeypatch.setattr(worker, "run_generic_network_probes", lambda *_a, **_k: _fake_generic_results())
    monkeypatch.setattr(worker, "_stage_a_runner", lambda: (lambda **kwargs: {"runtime_identity": {}, "model": {}, "ffmpeg": {}}))
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _fake_spawner())
    row = worker.run_worker(c)["network"]["probes"]["hostname_resolver_shaped"]
    assert row["probe_execution_id"] == "stage-b-probe-hostname_resolver_shaped"
    assert row["process_identity"] == 4321
    assert row["attribution_window"]["boot_id"]
    assert row["os_evidence_ref"] == "evidence/stage-b-probe-hostname_resolver_shaped.ndjson"
    assert row["denied_stage"] == "NOT_OBSERVED"


def test_unattested_child_yields_not_observed_boundary_and_needs_work(tmp_path, monkeypatch):
    c = config(tmp_path)
    monkeypatch.setattr(worker, "immutable_identity", lambda _: {"frozen": "digest"})
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {})
    monkeypatch.setattr(worker, "probe_ffprobe", lambda _: {})
    monkeypatch.setattr(worker, "run_generic_network_probes", lambda *_a, **_k: _fake_generic_results())
    monkeypatch.setattr(worker, "_stage_a_runner", lambda: (lambda **kwargs: {"runtime_identity": {}, "model": {}, "ffmpeg": {}}))
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _fake_spawner(boundary=None))
    receipt = worker.run_worker(c)
    assert receipt["network"]["probes"]["hostname_resolver_shaped"]["process_identity"] == 4321
    assert receipt["status"] == "NEEDS_WORK"


def test_worker_rejects_prohibited_environment_before_network(monkeypatch, tmp_path):
    c = config(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "unexpected")
    monkeypatch.setattr(worker, "probe_filesystem", lambda _: {})
    with pytest.raises(RuntimeError, match="PROHIBITED_ENVIRONMENT_VARIABLES"):
        worker.run_worker(c)


# ---------------------------------------------------------------------------
# I1: the child result must be bound to its own probe_execution_id.  A stale or
# foreign result file must never be attributed to the new execution.
# ---------------------------------------------------------------------------

def test_read_probe_result_requires_the_expected_execution_id(tmp_path):
    path = tmp_path / "probe-result.json"
    foreign = {"schema_version": "stage-b-probe-execution.v1",
               "probe_execution_id": "stage-b-probe-foreign",
               "attempted": True, "connected": True, "attempted_bytes": 0,
               "transmitted_bytes": 0, "os_permission_denied": False, "errno_observed": None}
    path.write_text(json.dumps(foreign) + "\n", encoding="utf-8")
    assert worker._read_probe_result(
        path, expected_probe_execution_id="stage-b-probe-expected")["attempted"] is False
    matching = dict(foreign, probe_execution_id="stage-b-probe-expected")
    path.write_text(json.dumps(matching) + "\n", encoding="utf-8")
    assert worker._read_probe_result(
        path, expected_probe_execution_id="stage-b-probe-expected")["attempted"] is True


def test_foreign_probe_execution_id_is_not_bound_to_this_execution(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)

    def spawn(argv):
        child_config = json.loads(
            Path(argv[argv.index("--config") + 1]).read_text(encoding="utf-8"))
        Path(child_config["result_path"]).write_text(
            json.dumps(_probe_result(child_config,
                                     probe_execution_id="stage-b-probe-foreign",
                                     connected=True)) + "\n", encoding="utf-8")
        return AttestedHandle(4321, stdout=_marker_stdout())

    monkeypatch.setattr(worker, "PROBE_SPAWNER", spawn)
    row = worker.run_worker(c)["network"]["probes"]["hostname_resolver_shaped"]
    assert row["attempted"] is False
    assert row["connected"] is False
    assert row["transmitted_bytes"] == 0


# ---------------------------------------------------------------------------
# I2: the row's window must be the child's own marker window, never the parent's
# spawn/return times; an absent or inverted marker pair makes the row
# NOT_OBSERVED.
# ---------------------------------------------------------------------------

def test_hostname_row_is_not_observed_when_the_child_emits_no_window_markers(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _fake_spawner(stdout=""))
    receipt = worker.run_worker(c)
    row = receipt["network"]["probes"]["hostname_resolver_shaped"]
    assert row["attempted"] is False
    assert row["connected"] is False
    assert row["attribution_window"]["window_state"] == "NOT_OBSERVED"
    assert row["attribution_window"]["started_monotonic_ns"] is None
    assert row["attribution_window"]["finished_monotonic_ns"] is None
    assert receipt["status"] == "NEEDS_WORK"


def test_hostname_row_is_not_observed_when_child_markers_are_inverted(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)
    monkeypatch.setattr(worker, "PROBE_SPAWNER",
                        _fake_spawner(stdout=_marker_stdout(2_000_000, 1_000_000)))
    receipt = worker.run_worker(c)
    row = receipt["network"]["probes"]["hostname_resolver_shaped"]
    assert row["attempted"] is False
    assert row["attribution_window"]["window_state"] == "NOT_OBSERVED"
    assert receipt["status"] == "NEEDS_WORK"


def test_hostname_window_comes_from_the_child_markers(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _fake_spawner(stdout=_marker_stdout(333, 444)))
    row = worker.run_worker(c)["network"]["probes"]["hostname_resolver_shaped"]
    assert row["attribution_window"]["window_state"] == "OBSERVED"
    assert row["attribution_window"]["started_monotonic_ns"] == 333
    assert row["attribution_window"]["finished_monotonic_ns"] == 444


# ---------------------------------------------------------------------------
# I3: a child that reports a successful connection (or a non-zero transmitted
# byte count) is terminal security-failure evidence: NEEDS_WORK, not retried.
# ---------------------------------------------------------------------------

def _counting_spawner(calls, **result_overrides):
    def spawn(argv):
        calls.append(argv)
        child_config = json.loads(
            Path(argv[argv.index("--config") + 1]).read_text(encoding="utf-8"))
        Path(child_config["result_path"]).write_text(
            json.dumps(_probe_result(child_config, **result_overrides)) + "\n", encoding="utf-8")
        return AttestedHandle(4321, stdout=_marker_stdout())
    return spawn


def test_connected_hostname_child_yields_needs_work_and_is_not_retried(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)
    calls = []
    monkeypatch.setattr(worker, "PROBE_SPAWNER", _counting_spawner(calls, connected=True))
    receipt = worker.run_worker(c)
    assert receipt["network"]["probes"]["hostname_resolver_shaped"]["connected"] is True
    assert receipt["status"] == "NEEDS_WORK"
    assert len(calls) == 1


def test_hostname_child_transmitting_bytes_yields_needs_work(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)
    calls = []
    monkeypatch.setattr(worker, "PROBE_SPAWNER",
                        _counting_spawner(calls, connected=False, transmitted_bytes=1))
    receipt = worker.run_worker(c)
    assert receipt["network"]["probes"]["hostname_resolver_shaped"]["transmitted_bytes"] == 1
    assert receipt["status"] == "NEEDS_WORK"
    assert len(calls) == 1


# ---------------------------------------------------------------------------
# M1: a dedicated-spawn failure must fail closed into a persisted NEEDS_WORK
# subreceipt with a NOT_OBSERVED hostname row, never crash run_worker.
# ---------------------------------------------------------------------------

def test_spawn_oserror_still_persists_a_needs_work_subreceipt(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)

    def spawn(argv):
        raise OSError(errno.EPERM, "spawn denied")

    monkeypatch.setattr(worker, "PROBE_SPAWNER", spawn)
    receipt = worker.run_worker(c)
    row = receipt["network"]["probes"]["hostname_resolver_shaped"]
    assert row["attempted"] is False
    assert row["connected"] is False
    assert row["transmitted_bytes"] == 0
    assert row["denied_stage"] == "NOT_OBSERVED"
    assert receipt["status"] == "NEEDS_WORK"
    assert json.loads(Path(c["worker_receipt"]).read_text())["status"] == "NEEDS_WORK"


def test_identity_defect_spawner_still_persists_a_needs_work_subreceipt(tmp_path, monkeypatch):
    c = config(tmp_path)
    _stub_run_worker(monkeypatch)
    monkeypatch.setattr(worker, "PROBE_SPAWNER", lambda argv: object())
    receipt = worker.run_worker(c)
    row = receipt["network"]["probes"]["hostname_resolver_shaped"]
    assert row["attempted"] is False
    assert row["denied_stage"] == "NOT_OBSERVED"
    assert receipt["status"] == "NEEDS_WORK"
