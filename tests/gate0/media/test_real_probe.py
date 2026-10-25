"""Real local ``ffprobe`` adapter tests (Wave-2 Gate-0 Objective A).

Every measurement below is taken against media generated at test time from
synthetic lavfi sources; nothing is committed as media. Probes of the malformed
/ ambiguous output paths use tiny generated shell scripts instead of the real
tool so fail-closed parsing is proven without depending on a corrupt file.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
import shlex

import pytest

from gate0.identity import OPAQUE_ID_PATTERN, digest_bytes, opaque_id
from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
from gate0.media.probe import (
    PROBE_COMMAND_OPTIONS,
    FfprobeAdapter,
    ProbeFailure,
)
from gate0.media.proc import run_bounded
from gate0.policy import PolicyDecision
from generated_media import generate_all, tool_available

pytestmark = pytest.mark.skipif(
    not (tool_available("ffprobe") and tool_available("ffmpeg")),
    reason="host ffprobe/ffmpeg are required for real measured-media tests",
)

_OPAQUE = re.compile(OPAQUE_ID_PATTERN, re.ASCII)
_PROBE_REF = re.compile(r"^probe_[0-9a-f]{32}$")


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def media(tmp_path_factory):
    """Generate every fixture once per session (ffmpeg is the slow part)."""
    return generate_all(tmp_path_factory.mktemp("wave2_generated_media"))


@pytest.fixture()
def adapter() -> FfprobeAdapter:
    return FfprobeAdapter(ffprobe_path="ffprobe")


def _fake_adapter(tmp_path: Path, body: str, **kwargs) -> FfprobeAdapter:
    """Adapter pointed at a generated shell script, never at the real tool."""
    script = tmp_path / "fake-ffprobe"
    script.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
    script.chmod(0o755)
    return FfprobeAdapter(ffprobe_path=str(script), **kwargs)


def _json_script(payload: str) -> str:
    return f"printf '%s\\n' {shlex.quote(payload)}"


def _discovery_decision(revision_scope: tuple[str, ...]) -> PolicyDecision:
    """Copy of ``src/gate0/execution.py::_decision`` construction (frozen Lead code)."""
    manifest = {"run_id": "run_wave2_probe"}
    config = {
        "policy": {
            "provider_model_boundary": "local_only",
            "egress_manifest_digest": "0" * 64,
        }
    }
    purpose = "DISCOVER"
    allowed = ("source_manifest", "discovery_authorization")
    retention = "SOURCE_REFERENCE"
    return PolicyDecision(
        policy_decision_id=opaque_id(
            "policy",
            {"run_id": manifest["run_id"], "purpose": purpose, "scope": list(revision_scope)},
        ),
        revision_scope=tuple(revision_scope),
        purpose=purpose,
        sensitivity_consent="INTERNAL",
        allowed_artifact_types=tuple(allowed),
        provider_model_boundary=str(config["policy"]["provider_model_boundary"]),
        retention_class=retention,
        expires_at="2999-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest=str(config["policy"]["egress_manifest_digest"]),
        decision="ALLOW",
        effective_at_use=True,
    )


# ---------------------------------------------------------------------------
# measured real probes
# ---------------------------------------------------------------------------


def test_cfr_25_is_measured_digest_bound_and_reproducible(media, adapter):
    path = media["cfr_25"].path
    raw = path.read_bytes()
    capture = adapter.probe(path, selected_stream_index=0)

    assert capture.exit_code == 0
    assert capture.source_path == str(path.resolve())
    assert capture.source_byte_count == len(raw)
    assert capture.source_digest == digest_bytes(raw) == hashlib.sha256(raw).hexdigest()
    assert capture.tool.role == "ffprobe"
    assert capture.duration_ms >= 0

    assert len(capture.streams) == 1
    video = capture.streams[0]
    assert video.stream_index == 0
    assert video.stream_type == "video"
    assert video.time_base == (1, 12800)
    assert video.nb_frames == "100"
    assert video.codec_name == "h264"

    assert capture.evidence.time_base == (1, 12800)
    assert capture.evidence.failure is None
    streams_json = capture.evidence.ffprobe_json["streams"]
    assert streams_json[0]["index"] == 0
    assert _OPAQUE.fullmatch(capture.evidence.probe_ref) is not None
    assert _PROBE_REF.fullmatch(capture.evidence.probe_ref) is not None

    second = adapter.probe(path, selected_stream_index=0)
    assert second.evidence.probe_ref == capture.evidence.probe_ref
    assert second.raw_output_digest == capture.raw_output_digest
    assert adapter.tool is adapter.tool  # measured lazily once, then cached


def test_cfr_30_proves_measurements_are_not_hard_coded(media, adapter):
    cfr_25 = adapter.probe(media["cfr_25"].path, selected_stream_index=0)
    cfr_30 = adapter.probe(media["cfr_30"].path, selected_stream_index=0)

    assert cfr_30.streams[0].time_base == (1, 15360)
    assert cfr_30.streams[0].nb_frames == "120"
    assert cfr_30.evidence.time_base == (1, 15360)
    assert cfr_25.streams[0].time_base != cfr_30.streams[0].time_base
    assert cfr_25.evidence.probe_ref != cfr_30.evidence.probe_ref


def test_multi_stream_preserves_order_and_requires_explicit_selection(media, adapter):
    path = media["multi_stream"].path
    capture = adapter.probe(path, selected_stream_index=1)

    assert [stream.stream_index for stream in capture.streams] == [0, 1, 2]
    assert [stream.stream_type for stream in capture.streams] == ["video", "video", "audio"]
    assert capture.streams[1].time_base == (1, 12800)
    assert capture.streams[2].time_base == (1, 44100)
    assert capture.evidence.time_base == (1, 12800)

    with pytest.raises(ProbeFailure) as omitted:
        adapter.probe(path)
    assert omitted.value.reason == "AMBIGUOUS_STREAM"

    for index in (2, 9):
        with pytest.raises(ProbeFailure) as rejected:
            adapter.probe(path, selected_stream_index=index)
        assert rejected.value.reason == "SELECTED_STREAM_NOT_ELIGIBLE"


def test_evidence_json_matches_a_direct_bounded_run_byte_for_byte(media, adapter):
    path = media["cfr_25"].path.resolve()
    capture = adapter.probe(path, selected_stream_index=0)
    direct = run_bounded(
        (adapter.tool.executable, *PROBE_COMMAND_OPTIONS, "-i", str(path)),
    )

    assert direct.exit_code == 0
    assert not direct.timed_out
    assert not direct.stdout_truncated
    assert capture.raw_output_digest == digest_bytes(direct.stdout)
    assert capture.evidence.ffprobe_json == json.loads(direct.stdout.decode("utf-8"))
    assert {"streams", "format"} <= set(capture.evidence.ffprobe_json)
    assert capture.evidence.time_base == (1, 12800)


def test_real_probe_does_not_mutate_the_source(media, adapter):
    path = media["cfr_25"].path
    before_stat = path.stat()
    before = path.read_bytes()

    adapter.probe(path, selected_stream_index=0)

    after = path.read_bytes()
    after_stat = path.stat()
    assert after == before
    assert after_stat.st_size == before_stat.st_size
    assert after_stat.st_mtime_ns == before_stat.st_mtime_ns


# ---------------------------------------------------------------------------
# source integrity
# ---------------------------------------------------------------------------


def test_expected_digest_and_byte_count_mismatch_fail_as_source_mutation(media, adapter, tmp_path):
    copy = tmp_path / "copy_of_cfr_25.mp4"
    copy.write_bytes(media["cfr_25"].path.read_bytes())

    with pytest.raises(ProbeFailure) as digest_mismatch:
        adapter.probe(copy, selected_stream_index=0, expected_digest="0" * 64)
    assert digest_mismatch.value.reason == "SOURCE_MUTATED"

    with pytest.raises(ProbeFailure) as size_mismatch:
        adapter.probe(copy, selected_stream_index=0, expected_byte_count=1)
    assert size_mismatch.value.reason == "SOURCE_MUTATED"

    capture = adapter.probe(
        copy,
        selected_stream_index=0,
        expected_digest=digest_bytes(copy.read_bytes()),
        expected_byte_count=copy.stat().st_size,
    )
    assert capture.source_digest == digest_bytes(copy.read_bytes())


def test_missing_directory_and_empty_sources_are_unreadable(tmp_path, adapter):
    with pytest.raises(ProbeFailure) as missing:
        adapter.probe(tmp_path / "missing.mp4")
    assert missing.value.reason == "SOURCE_UNREADABLE"

    with pytest.raises(ProbeFailure) as directory:
        adapter.probe(tmp_path)
    assert directory.value.reason == "SOURCE_UNREADABLE"

    empty = tmp_path / "empty.mp4"
    empty.write_bytes(b"")
    with pytest.raises(ProbeFailure) as empty_source:
        adapter.probe(empty)
    assert empty_source.value.reason == "SOURCE_UNREADABLE"


def test_corrupt_truncated_fails_closed_as_tool_failure(media, adapter):
    path = media["corrupt_truncated"].path
    direct = run_bounded(
        (adapter.tool.executable, *PROBE_COMMAND_OPTIONS, "-i", str(path.resolve())),
    )
    assert direct.exit_code != 0

    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(path)
    assert raised.value.reason == "PROBE_TOOL_FAILED"


def test_corrupt_empty_is_rejected_before_launch(media, adapter):
    # Documented contract conflict (see temp/wave2-design/probe-impl.md): a
    # zero-byte source is rejected as an unreadable source, not by the tool.
    path = media["corrupt_empty"].path
    assert path.stat().st_size == 0

    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(path)
    assert raised.value.reason == "SOURCE_UNREADABLE"


def test_timeout_is_bounded_and_fail_closed(media):
    adapter = FfprobeAdapter(ffprobe_path="ffprobe", timeout_seconds=1e-9)
    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(media["cfr_25"].path, selected_stream_index=0)
    assert raised.value.reason == "PROBE_TOOL_TIMEOUT"
    assert "PROBE_TOOL_TIMEOUT" in str(raised.value)


# ---------------------------------------------------------------------------
# fail-closed output parsing without the real tool
# ---------------------------------------------------------------------------


def test_probe_failure_carries_a_stable_reason_code():
    failure = ProbeFailure("PROBE_TOOL_FAILED", "moov atom not found")
    assert isinstance(failure, ValueError)
    assert failure.reason == "PROBE_TOOL_FAILED"
    assert "PROBE_TOOL_FAILED" in str(failure)


@pytest.mark.parametrize(
    "body,reason",
    [
        (_json_script("not json"), "PROBE_OUTPUT_MALFORMED"),
        (_json_script('{"streams": []}'), "PROBE_OUTPUT_MALFORMED"),
        (
            _json_script(
                '{"streams": [{"index": 0, "codec_type": "video"}, '
                '{"index": 0, "codec_type": "video"}]}'
            ),
            "PROBE_OUTPUT_AMBIGUOUS",
        ),
        (
            _json_script('{"streams": [{"index": 0, "codec_type": "attachment"}]}'),
            "PROBE_OUTPUT_AMBIGUOUS",
        ),
    ],
)
def test_fail_closed_parsing_without_the_real_tool(tmp_path, body, reason):
    source = tmp_path / "clip.bin"
    source.write_bytes(b"non-empty placeholder source")
    adapter = _fake_adapter(tmp_path, body)

    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(source, selected_stream_index=0)
    assert raised.value.reason == reason


@pytest.mark.parametrize(
    "time_base_token",
    ['"0/12800"', '"1/0"', '"12800"', '"1/12800/2"', '""', "null"],
)
def test_invalid_time_bases_fail_closed(tmp_path, time_base_token):
    source = tmp_path / "clip.bin"
    source.write_bytes(b"non-empty placeholder source")
    payload = (
        '{"streams": [{"index": 0, "codec_type": "video", '
        f'"time_base": {time_base_token}}}]}}'
    )
    adapter = _fake_adapter(tmp_path, _json_script(payload))

    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(source, selected_stream_index=0)
    assert raised.value.reason == "TIME_BASE_INVALID"


def test_video_stream_absent_fails_as_ambiguous(tmp_path):
    source = tmp_path / "clip.bin"
    source.write_bytes(b"non-empty placeholder source")
    adapter = _fake_adapter(
        tmp_path,
        _json_script('{"streams": [{"index": 0, "codec_type": "audio", "time_base": "1/44100"}]}'),
    )
    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(source)
    assert raised.value.reason == "AMBIGUOUS_STREAM"


def test_output_truncation_fails_closed(tmp_path):
    source = tmp_path / "clip.bin"
    source.write_bytes(b"non-empty placeholder source")
    adapter = _fake_adapter(
        tmp_path,
        _json_script(
            '{"streams": [{"index": 0, "codec_type": "video", "time_base": "1/12800"}]}'
        ),
        max_stdout_bytes=16,
    )
    with pytest.raises(ProbeFailure) as raised:
        adapter.probe(source, selected_stream_index=0)
    assert raised.value.reason == "PROBE_OUTPUT_TRUNCATED"


def test_child_sees_only_the_pinned_sanitized_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("GATE0_SECRET_LEAK", "ambient-secret-must-not-reach-the-child")
    # The child must not inherit the parent environment; the only variables it
    # can observe are the pinned sanitized set (here LC_ALL=C).
    body = (
        "printf '%s\\n' '{\"streams\": [{\"index\": 0, \"codec_type\": \"video\", "
        "\"time_base\": \"1/12800\"}], \"lc_all\": \"'\"$LC_ALL\"'\", \"secret\": \"'\"${GATE0_SECRET_LEAK:-}\"'\"}'"
    )
    adapter = _fake_adapter(tmp_path, body)
    source = tmp_path / "clip.bin"
    source.write_bytes(b"non-empty placeholder source")

    capture = adapter.probe(source, selected_stream_index=0)

    assert capture.evidence.ffprobe_json["lc_all"] == "C"
    assert capture.evidence.ffprobe_json["secret"] == ""


# ---------------------------------------------------------------------------
# provenance continuity: the adapter is the only probe authority
# ---------------------------------------------------------------------------


def test_real_probe_evidence_feeds_build_inventory_without_translation(media, adapter):
    path = media["multi_stream"].path
    capture = adapter.probe(path, selected_stream_index=1)
    assert isinstance(capture.evidence, ProbeEvidence)

    occurrence = SourceOccurrence("occ_1", "rev_1", "content_1", capture.source_path)
    payload = build_inventory(
        (occurrence,),
        {"rev_1": capture.evidence},
        _discovery_decision(("rev_1",)),
        selected_stream_index=1,
    )

    record = payload.source_records[0]["payload"]
    assert record["content_digest"] == capture.source_digest == digest_bytes(path.read_bytes())
    assert record["byte_count"] == capture.source_byte_count
    assert record["probe_ref"] == capture.evidence.probe_ref
    assert record["source_status"] == "INCLUDED"
    assert record["custody"]["state"] == "PRESERVED"
    assert [(ref["stream_index"], ref["stream_type"]) for ref in record["stream_refs"]] == [
        (0, "video"),
        (1, "video"),
        (2, "audio"),
    ]
    assert payload.revision_refs[0].selected_stream_index == 1
    assert payload.revision_refs[0].selection_source == "config"
