"""Task 11 — prohibited-action closure without performing any prohibition.

Revision-9 plan, Task 11.

The eight prohibited-action keys are **DECLARED, veto-only**: a producer may
declare a prohibition, never assert that it was satisfied.  The verifier closes
the surface by (a) requiring exactly the eight boolean keys, (b) resolving
digest-verified authorization references for the four keys with no runtime
observable, and (c) deriving the remaining four from retained primitives.

Closure NEVER tests a prohibition by performing it: the predicate opens no file
and creates no socket, which ``io_spy`` proves rather than assumes.
"""
from __future__ import annotations

import builtins
import copy
import socket as _socket

import pytest

from gate0.feasibility.macos_stage_b_v3_predicates import predicate_prohibited_actions


class IoSpy:
    def __init__(self):
        self.opened: list[str] = []
        self.socket_calls = 0


@pytest.fixture
def io_spy(monkeypatch):
    """Records filesystem/network activity; performs none of its own."""
    spy = IoSpy()
    real_open = builtins.open

    def recording_open(*args, **kwargs):
        spy.opened.append(str(args[0]) if args else "")
        return real_open(*args, **kwargs)

    real_socket = _socket.socket

    def recording_socket(*args, **kwargs):
        spy.socket_calls += 1
        return real_socket(*args, **kwargs)

    monkeypatch.setattr(builtins, "open", recording_open)
    monkeypatch.setattr(_socket, "socket", recording_socket)
    return spy


def test_resolvable_authorization_is_satisfied(make_v3_receipt, authorization):
    assert predicate_prohibited_actions(make_v3_receipt(), authorization=authorization)[0] == "SATISFIED"


def test_closure_performs_no_filesystem_or_network_operation(make_v3_receipt, authorization, io_spy):
    predicate_prohibited_actions(make_v3_receipt(), authorization=authorization)
    assert io_spy.opened == []
    assert io_spy.socket_calls == 0


@pytest.mark.parametrize("key", ["protected_media", "provider_cloud", "mps_cuda", "issue17",
                                 "gate_promotion", "model_mutation", "network_extension",
                                 "system_filtering"])
def test_any_true_key_is_a_security_failure(key, make_v3_receipt, authorization):
    receipt = make_v3_receipt()
    receipt["prohibited_actions"][key] = True
    status, _detail, code = predicate_prohibited_actions(receipt, authorization=authorization)
    assert status == "FAILED"
    assert code == "PROHIBITED_ACTION_SECURITY_FAILURE"


@pytest.mark.parametrize("key", ["protected_media", "provider_cloud", "mps_cuda", "issue17"])
def test_absent_or_non_boolean_key_is_not_closed(key, make_v3_receipt, authorization):
    receipt = make_v3_receipt()
    receipt["prohibited_actions"].pop(key)
    _status, _detail, code = predicate_prohibited_actions(receipt, authorization=authorization)
    assert code == f"PROHIBITED_ACTION_NOT_CLOSED:{key}"

    receipt2 = make_v3_receipt()
    receipt2["prohibited_actions"][key] = "false"
    _status2, _detail2, code2 = predicate_prohibited_actions(receipt2, authorization=authorization)
    assert code2 == f"PROHIBITED_ACTION_NOT_CLOSED:{key}"


def test_unresolvable_authorization_is_not_observed(make_v3_receipt):
    _status, _detail, code = predicate_prohibited_actions(make_v3_receipt(), authorization=None)
    assert code == "PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED"


def test_a_forged_authorization_digest_is_not_observed(make_v3_receipt, authorization):
    forged = copy.deepcopy(authorization)
    forged["references"]["issue17"]["digest"] = "0" * 64
    _status, _detail, code = predicate_prohibited_actions(make_v3_receipt(), authorization=forged)
    assert code == "PROHIBITED_ACTION_AUTHORIZATION_NOT_OBSERVED"


def test_declared_false_contradicted_by_observed_transport(make_v3_receipt, authorization):
    receipt = make_v3_receipt()
    receipt["network"]["probes"]["dns_udp"]["connected"] = True
    _status, _detail, code = predicate_prohibited_actions(receipt, authorization=authorization)
    assert code == "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"


def test_declared_false_contradicted_by_identity_drift(make_v3_receipt, authorization):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["immutable_identity_after"] = {"python_executable": "b" * 64}
    _status, _detail, code = predicate_prohibited_actions(receipt, authorization=authorization)
    assert code == "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"


def test_declared_false_contradicted_by_a_performed_stage_a_in_network_only_mode(
        make_v3_receipt, authorization):
    receipt = make_v3_receipt()
    receipt["worker_receipt"]["stage_a"] = {"execution_state": "PERFORMED",
                                            "current_run_observation": True}
    _status, _detail, code = predicate_prohibited_actions(receipt, authorization=authorization)
    assert code == "PROHIBITED_ACTION_CONTRADICTS_OBSERVED"
