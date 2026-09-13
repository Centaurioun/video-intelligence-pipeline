from __future__ import annotations

import errno
import socket
from pathlib import Path

import pytest

from gate0.feasibility.macos_stage_b_network import (
    DNS_SENTINEL, ProbeResult, environment_boundary_violations,
    materialize_network_evidence, network_pass_v1,
    run_network_probes,
)

_NETWORK_SOURCE = (Path(__file__).resolve().parents[3]
                   / "src" / "gate0" / "feasibility" / "macos_stage_b_network.py").read_text(encoding="utf-8")


class FakeSocket:
    def __init__(self, action): self.action = action; self.closed = False
    def settimeout(self, _): pass
    def connect(self, _):
        if isinstance(self.action, BaseException): raise self.action
    def sendto(self, *_):
        if isinstance(self.action, BaseException): raise self.action
        return self.action
    def close(self): self.closed = True


def factory_for(actions):
    values = iter(actions)
    return lambda *_: FakeSocket(next(values))


def test_only_eperm_or_eacces_is_os_denied():
    assert ProbeResult("x", True, True, errno.EPERM, 0, 0, False).os_denied
    assert not ProbeResult("x", True, False, errno.ECONNREFUSED, 0, 0, False).os_denied
    assert not ProbeResult("x", True, False, None, 0, 0, False).os_denied


def test_fixed_probes_stop_after_successful_forbidden_route():
    results = run_network_probes(1234, 5678, socket_factory=factory_for([
        PermissionError(errno.EPERM, "sandbox"), PermissionError(errno.EACCES, "sandbox"),
        PermissionError(errno.EPERM, "sandbox"), PermissionError(errno.EPERM, "sandbox"),
        PermissionError(errno.EACCES, "sandbox")]))
    assert [row["name"] for row in results] == ["remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped"]
    assert results[2]["attempted_bytes"] == len(DNS_SENTINEL)
    assert network_pass_v1(results)


def test_v1_fifth_probe_uses_a_provider_neutral_synthetic_literal():
    """The retired vendor hostname binding must not survive in the probe plan."""
    seen = []

    class CapturingSocket(FakeSocket):
        def connect(self, address):
            seen.append(address)
            super().connect(address)

        def sendto(self, data, address):
            seen.append(address)
            return super().sendto(data, address)

    actions = iter([PermissionError(errno.EPERM)] * 5)
    results = run_network_probes(1, 2, socket_factory=lambda *_: CapturingSocket(next(actions)))
    assert "provider_shaped" in {row["name"] for row in results}
    assert "api.openai.com" not in _NETWORK_SOURCE
    assert seen[4] == ("stage-b-synthetic-resolver-probe.invalid", 443)


def test_dns_transmission_is_failure_and_stops_following_probes():
    results = run_network_probes(1, 2, socket_factory=factory_for([
        PermissionError(errno.EPERM, "sandbox"), PermissionError(errno.EPERM, "sandbox"),
        len(DNS_SENTINEL), "unused" ]))
    assert [row["name"] for row in results] == ["remote_tcp", "loopback_tcp", "dns_udp"]
    assert results[-1]["transmitted_bytes"] == len(DNS_SENTINEL)
    assert results[-1]["outcome"] == "ALLOWED"
    assert not network_pass_v1(results)


def test_materialize_network_evidence_is_keyed_and_preserves_positive_bytes():
    evidence = materialize_network_evidence([
        {"name": "dns_udp", "os_denied": False, "connected": False,
         "transmitted_bytes": len(DNS_SENTINEL), "attempted_bytes": len(DNS_SENTINEL)},
        {"name": "remote_tcp", "os_denied": True, "connected": False,
         "transmitted_bytes": 0, "attempted_bytes": 0},
    ])
    assert evidence["dns_udp"]["outcome"] == "ALLOWED"
    assert evidence["dns_udp"]["transmitted_bytes"] == len(DNS_SENTINEL)
    assert evidence["remote_tcp"]["boundary"] == "APP_SANDBOX"


def test_environment_boundary_reports_proxy_and_provider_credentials():
    assert environment_boundary_violations({"HTTP_PROXY": "x", "OPENAI_API_KEY": "x"}) == (
        "HTTP_PROXY", "OPENAI_API_KEY")
    assert environment_boundary_violations({}) == ()


def test_probe_records_are_contract_ready_and_generic_failures_are_not_denials():
    results = run_network_probes(1234, 5678, socket_factory=factory_for([
        ConnectionRefusedError(errno.ECONNREFUSED), PermissionError(errno.EPERM),
        PermissionError(errno.EPERM), PermissionError(errno.EPERM), PermissionError(errno.EPERM)]))
    assert results[0]["boundary"] == "NOT_OBSERVED"
    assert results[0]["outcome"] == "NOT_OBSERVED"
    assert results[1]["boundary"] == "APP_SANDBOX"
    assert results[1]["outcome"] == "DENIED"


def test_prohibited_environment_fails_before_socket_creation(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "https://proxy.invalid")
    called = []
    with pytest.raises(RuntimeError, match="PROHIBITED_ENVIRONMENT_VARIABLES"):
        run_network_probes(1, 2, socket_factory=lambda *_: called.append(True))
    assert called == []
