"""Task 5 worker v3 oracles — lazy Stage-A import and network-only isolation.

Revision-9 plan, Task 5 Step 1 (R3-1, R4-1, R5-1/R5-2/R5-3, R6-5, R9-4/R9-5,
R9-6, R9-7, R9-8).

**Zero live I/O by construction.**  No node here reaches a live network, DNS,
TCP/UDP, a dedicated hostname child, ffmpeg/ffprobe, a model, protected media, a
provider transport, or a signed app.  Every side effect is a synthetic double,
and the low-level fail-closed traps turn an accidental escape into a test
*failure* rather than a silent live operation.

Harness corrections recorded in the run ledger as B2-12/B2-13:

* ``compute_source_identity`` is doubled.  The real implementation shells out to
  ``git``, and the mandatory ``subprocess.Popen`` trap would (correctly) abort it.
  Source-identity behaviour has its own oracles in Task 4.
* the v3 dedicated-attempt seam is ``_run_dedicated_hostname_attempt_v3``, whose
  row shape differs from the v2 function of the same base name.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_v3_schema import (
    SANDBOX_STAGE_A_MODULES,
    STAGE_A_ALLOWED_WHEN_NOT_PERFORMED,
)
from gate0.feasibility.macos_stage_b_worker import run_worker

NETWORK_ONLY = "STAGE_B_NETWORK_EVIDENCE_ONLY"
STAGE_A_MODE = "STAGE_A_AND_STAGE_B"
STAGE_A_ONLY = ("/nonexistent/model", "/nonexistent/media.mp4",
                "/nonexistent/ffmpeg", "/nonexistent/ffprobe")

GENERIC_KEYS = ("remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped")
HOSTNAME = "hostname_resolver_shaped"

SYNTHETIC_GENERIC_PROBES = tuple(
    {"name": key, "attempted": True, "connected": False, "attempted_bytes": 0,
     "transmitted_bytes": 0, "os_denied": True, "errno": 1}
    for key in GENERIC_KEYS)


class SyntheticExecution:
    """Minimal stand-in for ``DedicatedProbeExecution`` (C4 primitives only)."""

    def __init__(self, *, child_pid: int = 200, probe_execution_id: str = "r1:hostname_resolver_shaped"):
        self.child_pid = child_pid
        self.probe_execution_id = probe_execution_id


def _synthetic_source_identity(*, mode: str | None = None, **_kwargs) -> dict:
    """A schema-complete synthetic executed-source identity (no subprocess)."""
    return {"source_schema": "stage-b-execution-source.v1",
            "module_scope_id": "stage-b-gate0-network-only-closure.v1",
            "repo_root": "/repo", "modules": [], "unexpected_modules": [],
            "source_digest": "sha256:" + "0" * 64, "git_commit_sha": "0" * 40,
            "git_dirty_in_scope": False, "python_implementation": "CPython",
            "python_version": "3.11.9", "python_executable": "/repo/.venv/bin/python",
            "sys_path": [], "pythonpath_entries": ["/repo/src"], "pycache_present": False,
            "third_party_in_scope": False,
            "third_party_lock": {"path": "requirements/gate0-macos-stage-a.lock",
                                 "sha256": "0" * 64}}


# ---------------------------------------------------------------------------
# Spies and recorders (all side-effect free).
# ---------------------------------------------------------------------------

class SpawnRecorder:
    def __init__(self):
        self.events: list[str] = []

    def __call__(self, tag):
        self.events.append(tag)

    def last_index(self, tag):
        return max(i for i, e in enumerate(self.events) if e == tag)

    def indices_like(self, tag):
        return [i for i, e in enumerate(self.events) if e == tag]

    def spawn_sequences(self):
        return [i for i, e in enumerate(self.events) if "SPAWN" in e]


class Counter:
    def __init__(self):
        self.calls = 0


class ProbeSpy:
    def __init__(self):
        self.attempts = 0


class PathSpy:
    def __init__(self):
        self.touched: list[str] = []


@pytest.fixture(autouse=True)
def _forbid_live_network(monkeypatch):
    """Fail-closed traps: an accidental live escape is a test FAILURE."""
    def _trap(*_a, **_k):
        raise AssertionError("LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST")

    monkeypatch.setattr("gate0.feasibility.macos_stage_b_network._tcp", _trap, raising=False)
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_network._dns_udp", _trap, raising=False)
    monkeypatch.setattr("subprocess.Popen", _trap)
    monkeypatch.setattr("socket.create_connection", _trap, raising=False)
    monkeypatch.setattr("socket.getaddrinfo", _trap, raising=False)


@pytest.fixture(autouse=True)
def _isolate_stage_a_import_state():
    """Make the Stage-A module-isolation oracle deterministic.

    A prior module in the same session may already have imported the Stage-A
    closure; the oracle is about what *this* worker path loads, so the closure's
    presence in ``sys.modules`` is scoped to each node.
    """
    def is_stage_a_closure(name: str) -> bool:
        return (name.startswith("gate0.feasibility.macos_stage_a")
                or name in SANDBOX_STAGE_A_MODULES
                or name.startswith("gate0.adapters"))

    saved = {k: v for k, v in sys.modules.items() if is_stage_a_closure(k)}
    for key in saved:
        del sys.modules[key]
    yield
    sys.modules.update(saved)


@pytest.fixture
def spawn_log(monkeypatch):
    rec = SpawnRecorder()
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._record_spawn_event", rec)
    return rec


@pytest.fixture
def probe_spy(monkeypatch):
    spy = ProbeSpy()

    def attempt(config, attempt, hostname_literal, asserted_stage):
        spy.attempts += 1
        row = {"probe_execution_id": attempt.probe_execution_id, "attempted": True,
               "connected": False, "attempted_bytes": 0, "transmitted_bytes": 0,
               "os_permission_denied": True, "errno_observed": 1,
               "semantic_role": "HOSTNAME_RESOLVER_SHAPED_APPLICATION_PATH",
               "intent_label": hostname_literal, "process_identity": 200,
               "attribution_window": {"window_state": "OBSERVED",
                                      "started_monotonic_ns": 1, "finished_monotonic_ns": 2,
                                      "started_at": None, "finished_at": None, "boot_id": "b"},
               "os_evidence_ref": "evidence/x.ndjson", "denied_stage": asserted_stage,
               "target_safety_validation_ref": "NOT_OBSERVED"}
        return SyntheticExecution(), row

    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._run_dedicated_hostname_attempt_v3",
                        attempt)
    return spy


@pytest.fixture
def stage_a_spy(monkeypatch):
    spy = Counter()

    def runner(**kwargs):
        spy.calls += 1
        return {"image": {"dimension": 768}, "text": {"dimension": 768}}

    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._stage_a_runner",
                        lambda: runner)
    return spy


@pytest.fixture
def ffprobe_spy(monkeypatch):
    spy = Counter()

    def probe(config):
        spy.calls += 1
        return {"allow": {"succeeded": True}}

    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._run_probe_ffprobe", probe)
    return spy


@pytest.fixture
def path_spy(monkeypatch):
    spy = PathSpy()
    for name in ("exists", "is_file", "is_dir", "read_bytes", "iterdir", "open"):
        original = getattr(Path, name, None)
        if original is None:
            continue

        def wrapper(self, *args, _original=original, **kwargs):
            spy.touched.append(str(self))
            return _original(self, *args, **kwargs)

        monkeypatch.setattr(Path, name, wrapper)
    return spy


@pytest.fixture
def worker_harness(monkeypatch, tmp_path):
    """All side effects synthetic.  Nothing here spawns, connects or reads real inputs."""
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker.run_generic_network_probes",
                        lambda loopback, proxy: list(SYNTHETIC_GENERIC_PROBES))
    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker.compute_source_identity",
                        _synthetic_source_identity)
    return tmp_path


@pytest.fixture
def worker_config(tmp_path):
    def _make(*, mode, asserted_stage="RESOLVER_SUPPORT", spawn_fails=False,
              stage_a_paths=None, **extra):
        cfg = {"run_id": "r1", "repo_root": str(tmp_path / "repo"),
               "python_executable": sys.executable,
               "output_root": str(tmp_path / "out"), "deny_root": str(tmp_path / "deny"),
               "worker_receipt": str(tmp_path / "out" / "worker.json"),
               "runner_attestation": str(tmp_path / "out" / "runner.json"),
               "loopback_port": 1, "proxy_port": 2, "execution_mode": mode}
        # R9-6: asserted_stage=None means OMIT the key entirely (absent-field test).
        if asserted_stage is not None:
            cfg["asserted_stage"] = asserted_stage
        # Stage-A-only paths stay inert; constructing the config must not stat them.
        base = Path(stage_a_paths[0]) if stage_a_paths else tmp_path / "inert"
        cfg.update({"model_root": str(base / "model"), "synthetic_root": str(base / "syn"),
                    "synthetic_media": str(base / "media.mp4"),
                    "ffmpeg_path": str(base / "ffmpeg"), "ffprobe_path": str(base / "ffprobe")})
        cfg.update(extra)
        return cfg
    return _make


# ---------------------------------------------------------------------------
# Asserted-stage closure
# ---------------------------------------------------------------------------

def test_absent_asserted_stage_fails_before_probe_execution(worker_config, probe_spy, worker_harness):
    with pytest.raises(ValueError, match="ASSERTED_STAGE_REQUIRED"):
        run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage=None))
    assert probe_spy.attempts == 0


def test_unknown_asserted_stage_fails_before_probe_execution(worker_config, probe_spy, worker_harness):
    with pytest.raises(ValueError, match="INVALID_ASSERTED_STAGE"):
        run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="MAYBE"))
    assert probe_spy.attempts == 0


def test_asserted_stage_is_copied_verbatim(worker_config, worker_harness, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert r["network"]["probes"][HOSTNAME]["denied_stage"] == "RESOLVER_SUPPORT"


def test_placeholder_row_keeps_fail_closed_default(worker_config, worker_harness, monkeypatch):
    def failing(config, attempt, hostname_literal, asserted_stage):
        raise OSError(1, "spawn failure")

    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._run_dedicated_hostname_attempt_v3",
                        failing)
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert r["network"]["probes"][HOSTNAME]["denied_stage"] == "NOT_OBSERVED"


# ---------------------------------------------------------------------------
# Network-only isolation (R3-1, R4-1)
# ---------------------------------------------------------------------------

def test_network_only_never_touches_stage_a_only_paths(worker_config, worker_harness,
                                                       path_spy, probe_spy):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT",
                             stage_a_paths=STAGE_A_ONLY))
    assert [p for p in path_spy.touched if p in STAGE_A_ONLY] == []


def test_network_only_identity_hashes_no_stage_a_resource(worker_config, worker_harness, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    keys = set(r["immutable_identity_before"])
    assert keys.isdisjoint({"ffmpeg", "ffprobe", "synthetic_media", "model_root"})
    assert not any(k.startswith("model/") for k in keys)


def test_network_only_filesystem_has_no_model_or_synthetic_ops(worker_config, worker_harness, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    ops = {o["operation"] for o in r["filesystem"]["operations"]}
    assert ops.isdisjoint({"model_read", "model_write", "synthetic_media_read",
                           "synthetic_root_write"})
    assert "deny_root_read" in ops


def test_network_only_does_not_import_stage_a_module(worker_config, worker_harness, probe_spy):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert "gate0.feasibility.macos_stage_a" not in sys.modules


def test_network_only_does_not_call_run_stage_a(worker_config, worker_harness,
                                                stage_a_spy, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert stage_a_spy.calls == 0
    assert r["stage_a"]["execution_state"] == "NOT_PERFORMED"


def test_network_only_never_calls_probe_ffprobe(worker_config, worker_harness, ffprobe_spy, probe_spy):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert ffprobe_spy.calls == 0


def test_network_only_stage_a_block_is_allowlisted(worker_config, worker_harness, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert set(r["stage_a"]) <= STAGE_A_ALLOWED_WHEN_NOT_PERFORMED


def test_worker_receipt_has_no_lifecycle_object(worker_config, worker_harness, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert "lifecycle" not in r


def test_worker_records_the_final_descendant_observation_last(worker_config, worker_harness, probe_spy):
    r = run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    assert r["final_descendant_observation"]["observed_after_all_spawns"] is True
    assert isinstance(r["final_descendant_observation"]["descendant_pids"], list)


def test_stage_a_mode_still_performs_stage_a(worker_config, worker_harness,
                                             stage_a_spy, ffprobe_spy, probe_spy, monkeypatch):
    """The Stage-A branch loads the real module but NEVER executes it (R9-8)."""
    def importing_runner():
        # ``importlib.import_module`` is deliberate: a plain
        # ``from gate0.feasibility import macos_stage_a`` can be satisfied from
        # the parent package's cached attribute and would then never re-register
        # the submodule in ``sys.modules``, defeating the isolation oracle.
        import importlib
        importlib.import_module("gate0.feasibility.macos_stage_a")
        return lambda **kwargs: {"image": {"dimension": 768}, "text": {"dimension": 768}}

    monkeypatch.setattr("gate0.feasibility.macos_stage_b_worker._stage_a_runner", importing_runner)
    r = run_worker(worker_config(mode=STAGE_A_MODE, asserted_stage="RESOLVER_SUPPORT"))
    assert r["stage_a"]["execution_state"] == "PERFORMED"
    assert "gate0.feasibility.macos_stage_a" in sys.modules
    assert ffprobe_spy.calls == 1


# ---------------------------------------------------------------------------
# Spawn ordering (R6-5, R9-7)
# ---------------------------------------------------------------------------

def test_network_only_census_follows_every_actual_spawn(worker_config, worker_harness,
                                                        spawn_log, probe_spy):
    run_worker(worker_config(mode=NETWORK_ONLY, asserted_stage="RESOLVER_SUPPORT"))
    census = spawn_log.last_index("FINAL_DESCENDANT_OBSERVATION")
    assert spawn_log.indices_like("HOSTNAME_PROBE_CHILD_SPAWN"), "spawn seam not wired"
    for seq in spawn_log.spawn_sequences():
        assert seq < census


def test_stage_a_mode_census_follows_every_actual_spawn(worker_config, worker_harness,
                                                        spawn_log, stage_a_spy,
                                                        ffprobe_spy, probe_spy):
    run_worker(worker_config(mode=STAGE_A_MODE, asserted_stage="RESOLVER_SUPPORT"))
    census = spawn_log.last_index("FINAL_DESCENDANT_OBSERVATION")
    for tag in ("STAGE_A_SPAWN", "FFPROBE_SPAWN", "HOSTNAME_PROBE_CHILD_SPAWN"):
        assert spawn_log.indices_like(tag), f"missing spawn event {tag}"
        assert spawn_log.last_index(tag) < census
    for seq in spawn_log.spawn_sequences():
        assert seq < census


def test_no_subprocess_launch_is_reachable_after_the_final_census(worker_config, worker_harness,
                                                                  spawn_log, stage_a_spy,
                                                                  ffprobe_spy, probe_spy):
    run_worker(worker_config(mode=STAGE_A_MODE, asserted_stage="RESOLVER_SUPPORT"))
    census = spawn_log.last_index("FINAL_DESCENDANT_OBSERVATION")
    assert all(seq < census for seq in spawn_log.spawn_sequences())


def test_the_live_network_trap_is_active():
    from gate0.feasibility import macos_stage_b_network as net
    with pytest.raises(AssertionError, match="LIVE_NETWORK_FORBIDDEN_IN_UNIT_TEST"):
        net._tcp("stage-b-synthetic-resolver-probe.invalid", 443, 1.0)
