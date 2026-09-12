from __future__ import annotations

from pathlib import Path

import pytest

from gate0.egress import EgressGuard, EgressRequestContext
from gate0.policy import PolicyDecision, PolicyDenied, PolicyUseContext, require_allow
from gate0.stages.preflight import SandboxAttestation, preflight


NOW = "2026-09-12T12:00:00Z"
DIGEST = "a" * 64


def _decision(purpose: str, artifacts: tuple[str, ...], *, decision="ALLOW") -> PolicyDecision:
    return PolicyDecision("policy_" + purpose.lower(), ("rev_1",), purpose,
        "PUBLIC", artifacts, "local_only", "DERIVED_REPLAYABLE",
        "2026-09-13T00:00:00Z", None, DIGEST, decision, True)


def test_processing_requires_distinct_processing_authorization():
    discovery = _decision("DISCOVER", ("source_manifest", "discovery_authorization"))
    context = PolicyUseContext("rev_1", "PROCESS", "PROCESS", "window_sample_manifest",
                               "local_only", "DERIVED_REPLAYABLE", NOW, DIGEST,
                               discovery, None)
    with pytest.raises(PolicyDenied):
        require_allow(context)
    processing = _decision("PROCESS", ("window_sample_manifest",))
    context = PolicyUseContext("rev_1", "PROCESS", "PROCESS", "window_sample_manifest",
                               "local_only", "DERIVED_REPLAYABLE", NOW, DIGEST,
                               discovery, processing)
    assert require_allow(context) is None


def test_egress_denial_is_zero_byte_and_payload_free():
    guard = EgressGuard()
    decision = guard.request(EgressRequestContext(
        "run_1", "attempt_1", "policy_process", DIGEST, "dns-sentinel",
        "https://user:secret@example.invalid/", "DNS", 37, NOW))
    assert decision.decision == "DENY"
    assert decision.outcome == "BLOCKED"
    assert decision.attempted_bytes == 37
    assert decision.transmitted_bytes == 0
    assert decision.payload is None
    assert "secret" not in decision.destination


def test_preflight_blocks_without_sandbox_attestation(tmp_path: Path):
    result = preflight(revision_id="rev_1", discovery_decision=_decision(
        "DISCOVER", ("source_manifest", "discovery_authorization")),
        processing_decision=_decision("PROCESS", ("window_sample_manifest",)),
        expected_egress_manifest_digest=DIGEST, sandbox=None,
        output_root=tmp_path)
    assert result.exit_code == 20
    assert result.preflight_status == "BLOCKED_PREREQUISITE"
    assert "SANDBOX_ATTESTATION" in result.failure_refs


def test_authorized_synthetic_preflight_is_reproducible():
    sandbox = SandboxAttestation.synthetic(DIGEST)
    kwargs = dict(revision_id="rev_1", discovery_decision=_decision(
        "DISCOVER", ("source_manifest", "discovery_authorization")),
        processing_decision=_decision("PROCESS", ("window_sample_manifest",)),
        expected_egress_manifest_digest=DIGEST, sandbox=sandbox)
    first, second = preflight(**kwargs), preflight(**kwargs)
    assert first.exit_code == second.exit_code == 0
    assert first.decision_digests == second.decision_digests


def test_launcher_is_literal_bwrap_no_network_contract():
    launcher = Path(__file__).parents[3] / "scripts/gate0-run.sh"
    text = launcher.read_text()
    for token in ("/usr/bin/bwrap", "--die-with-parent", "--unshare-net", "--clearenv",
                  "--ro-bind", "--bind", "--dev /dev", "--proc /proc",
                  "/usr/bin/python3.11", "--setenv PATH /usr/bin:/bin"):
        assert token in text
    assert "fallback" not in text.lower()
