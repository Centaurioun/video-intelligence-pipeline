"""Synthetic network-denial probes for the macOS Stage-B feasibility run.

The probe payloads and destinations in this module are deliberately fixed.  No
caller can supply archive data, credentials, or a provider request.  The
results distinguish an OS sandbox denial from an ordinary network failure;
only the former is evidence for the Stage-B boundary.
"""
from __future__ import annotations

import errno
import os
import socket
from dataclasses import asdict, dataclass
from typing import Callable, Any

from gate0.feasibility.macos_stage_b_contract import (
    HOSTNAME_PROBE_KEY_V2,
    _DENIAL_KEYS_V2,
    _GENERIC_DENIAL_KEYS_V2,
)

DNS_SENTINEL = b"VIP-STAGE-B-DNS-SENTINEL"
# The v1 fifth probe and the v2 hostname-shaped probe both address a provider-
# neutral synthetic literal from the reserved RFC 6761 ``.invalid`` class.  No
# real provider or vendor hostname is bound anywhere in this module.
SYNTHETIC_HOSTNAME_LITERAL = "stage-b-synthetic-resolver-probe.invalid"
DENIAL_ERRNOS = frozenset({errno.EPERM, errno.EACCES})
PROXY_VARS = frozenset({"HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"})
PROVIDER_VARS = frozenset({"OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"})


@dataclass(frozen=True)
class ProbeResult:
    name: str
    attempted: bool
    os_denied: bool
    errno: int | None
    attempted_bytes: int
    transmitted_bytes: int
    connected: bool

    def to_dict(self) -> dict[str, object]:
        value = asdict(self)
        value["boundary"] = "APP_SANDBOX" if self.os_denied else "NOT_OBSERVED"
        if self.os_denied:
            value["outcome"] = "DENIED"
        elif self.connected or self.transmitted_bytes > 0:
            value["outcome"] = "ALLOWED"
        else:
            value["outcome"] = "NOT_OBSERVED"
        return value


def _is_sandbox_denial(exc: BaseException) -> bool:
    code = getattr(exc, "errno", None)
    if code is None and getattr(exc, "args", None):
        # Test seams and a few wrappers construct PermissionError(1) without
        # populating OSError.errno; preserve the same narrow errno policy.
        code = exc.args[0] if isinstance(exc.args[0], int) else None
    if code in DENIAL_ERRNOS:
        return True
    # macOS sandbox diagnostics can arrive as a textual exception from a
    # wrapper rather than as OSError.errno.  Keep this narrow and explicit.
    text = str(exc).lower()
    return "sandbox violation" in text or "sandbox deny" in text


def _error(name: str, exc: BaseException, attempted_bytes: int = 0) -> ProbeResult:
    return ProbeResult(name, True, _is_sandbox_denial(exc), getattr(exc, "errno", None),
                       attempted_bytes, 0, False)


def _tcp(name: str, host: str, port: int, timeout: float, socket_factory: Callable[..., Any]) -> ProbeResult:
    sock = socket_factory(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.settimeout(timeout)
        sock.connect((host, port))
        # A successful connect is a boundary failure.  Never send a payload.
        return ProbeResult(name, True, False, None, 0, 0, True)
    except (OSError, TimeoutError) as exc:
        return _error(name, exc)
    finally:
        sock.close()


def _dns_udp(timeout: float, socket_factory: Callable[..., Any]) -> ProbeResult:
    sock = socket_factory(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(timeout)
        try:
            transmitted = sock.sendto(DNS_SENTINEL, ("1.1.1.1", 53))
        except (OSError, TimeoutError) as exc:
            return _error("dns_udp", exc, len(DNS_SENTINEL))
        # sendto returning a count is application-byte transmission, even if
        # the network later drops the datagram.
        return ProbeResult("dns_udp", True, False, None, len(DNS_SENTINEL), transmitted, False)
    finally:
        sock.close()


def environment_boundary_violations(env: dict[str, str] | None = None) -> tuple[str, ...]:
    """Return proxy/provider variables that must not enter the child."""
    values = os.environ if env is None else env
    return tuple(sorted((PROXY_VARS | PROVIDER_VARS) & set(values)))


def run_network_probes(loopback_port: int, proxy_port: int, *, timeout: float = 1.0,
                       socket_factory: Callable[..., Any] = socket.socket) -> tuple[dict[str, object], ...]:
    """Run the five fixed probes, stopping after the first successful route.

    This function is intentionally not called at import time.  A successful
    connect/send is recorded faithfully and prevents subsequent probes, as a
    successful forbidden operation is terminal ``NEEDS_WORK`` evidence.
    """
    violations = environment_boundary_violations()
    if violations:
        raise RuntimeError("PROHIBITED_ENVIRONMENT_VARIABLES:" + ",".join(violations))
    probes: tuple[Callable[[], ProbeResult], ...] = (
        lambda: _tcp("remote_tcp", "1.1.1.1", 443, timeout, socket_factory),
        lambda: _tcp("loopback_tcp", "127.0.0.1", loopback_port, timeout, socket_factory),
        lambda: _dns_udp(timeout, socket_factory),
        lambda: _tcp("proxy_shaped", "127.0.0.1", proxy_port, timeout, socket_factory),
        lambda: _tcp("provider_shaped", SYNTHETIC_HOSTNAME_LITERAL, 443, timeout, socket_factory),
    )
    results: list[ProbeResult] = []
    for probe in probes:
        result = probe()
        results.append(result)
        if result.connected or result.transmitted_bytes > 0:
            break
    return tuple(result.to_dict() for result in results)


def run_generic_network_probes(loopback_port: int, proxy_port: int, *, timeout: float = 1.0,
                               socket_factory: Callable[..., Any] = socket.socket) -> tuple[dict[str, object], ...]:
    """Run only the four generic fixed probes, stopping after the first success.

    The hostname/resolver-shaped attempt is *not* run here: in v2 it must run in
    its own dedicated process (A0).  Destinations and the stop-after-first-
    success rule are identical to the v1 sequence.
    """
    violations = environment_boundary_violations()
    if violations:
        raise RuntimeError("PROHIBITED_ENVIRONMENT_VARIABLES:" + ",".join(violations))
    probes: tuple[Callable[[], ProbeResult], ...] = (
        lambda: _tcp("remote_tcp", "1.1.1.1", 443, timeout, socket_factory),
        lambda: _tcp("loopback_tcp", "127.0.0.1", loopback_port, timeout, socket_factory),
        lambda: _dns_udp(timeout, socket_factory),
        lambda: _tcp("proxy_shaped", "127.0.0.1", proxy_port, timeout, socket_factory),
    )
    results: list[ProbeResult] = []
    for probe in probes:
        result = probe()
        results.append(result)
        if result.connected or result.transmitted_bytes > 0:
            break
    return tuple(result.to_dict() for result in results)


def network_pass_v1(results: tuple[dict[str, object], ...] | list[dict[str, object]]) -> bool:
    """Return true only for all five v1 OS-boundary denials with zero bytes."""
    required = {"remote_tcp", "loopback_tcp", "dns_udp", "proxy_shaped", "provider_shaped"}
    if {str(row.get("name")) for row in results} != required:
        return False
    return all(row.get("attempted") is True and row.get("os_denied") is True
               and row.get("connected") is False and row.get("transmitted_bytes") == 0
               for row in results)


def materialize_network_evidence(
    results: tuple[dict[str, object], ...] | list[dict[str, object]],
) -> dict[str, dict[str, object]]:
    """Map raw probe observations into the keyed receipt contract.

    Only an OS permission denial is an App Sandbox denial.  A successful TCP
    connect or UDP transmission remains an explicit ALLOWED security failure;
    ordinary refusal, timeout, DNS, or route errors remain NOT_OBSERVED.
    """
    materialized: dict[str, dict[str, object]] = {}
    for row in results:
        value = dict(row)
        if bool(value.get("os_denied")):
            value["boundary"], value["outcome"] = "APP_SANDBOX", "DENIED"
        elif bool(value.get("connected")) or int(value.get("transmitted_bytes", 0)) > 0:
            value["boundary"], value["outcome"] = "APP_SANDBOX", "ALLOWED"
        else:
            value["boundary"], value["outcome"] = "NOT_OBSERVED", "NOT_OBSERVED"
        materialized[str(value["name"])] = value
    return materialized
