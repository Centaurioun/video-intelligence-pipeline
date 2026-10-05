import hashlib
import json
import sys
from pathlib import Path

import pytest

from vip_fvs import media_source, media_tool_input_binding


def _lease(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(b"tool input bytes")
    return media_source.acquire_media_source(
        source_occurrence="occ-1",
        external_locator=source,
        expected_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        attempt_id="attempt-7",
        max_bytes=1024,
        temp_root=tmp_path,
    ), source


def _fake_ffprobe(tmp_path):
    executable = tmp_path / "ffprobe"
    executable.write_text(f"#!{sys.executable}\nimport json\nprint(json.dumps({{'streams': []}}))\n")
    executable.chmod(0o700)
    return executable


def _parser_evidence(invocation):
    parsed_output = json.loads(invocation.stdout)
    canonical = json.dumps(parsed_output, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return {
        "source_occurrence": invocation.source_occurrence,
        "attempt_id": invocation.attempt_id,
        "acquisition_id": invocation.acquisition_id,
        "input_slot": invocation.input_slot,
        "input_role": invocation.input_role,
        "expected_sha256": invocation.expected_sha256,
        "verified_sha256": invocation.verified_sha256,
        "byte_count": invocation.byte_count,
        "actual_invocation_sha256": invocation.actual_invocation_sha256,
        "tool_stdout_sha256": hashlib.sha256(invocation.stdout).hexdigest(),
        "parser_contract": "ffprobe-json-v1",
        "parser_output": parsed_output,
        "parser_output_sha256": hashlib.sha256(canonical).hexdigest(),
        "parser_digest": hashlib.sha256(canonical).hexdigest(),
    }


def test_runner_accepts_only_live_capability_and_binds_private_input_without_shell(tmp_path):
    lease, source = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        evidence = media_tool_input_binding.run_tool(
            capability,
            executable=executable,
            input_slot="media_input",
            input_role="source_media",
        )
        assert evidence.input_role == "source_media"
        assert evidence.input_slot == "media_input"
        assert evidence.source_occurrence == "occ-1"
        assert evidence.attempt_id == "attempt-7"
        assert evidence.expected_sha256 == evidence.verified_sha256
        assert evidence.byte_count == len(b"tool input bytes")
        assert evidence.argv_recipe[-1] == "{media_input}"
        assert evidence.actual_invocation_sha256
        assert str(source) not in repr(evidence)


@pytest.mark.parametrize("invalid", ["locator", "path", "expired"])
def test_runner_rejects_bare_locator_arbitrary_path_or_expired_capability(tmp_path, invalid):
    lease, source = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    if invalid == "locator":
        value = str(source)
        with pytest.raises(media_tool_input_binding.ToolInputError, match="LIVE_CAPABILITY_REQUIRED"):
            media_tool_input_binding.run_tool(value, executable=executable)
    elif invalid == "path":
        value = Path("/arbitrary/media.mp4")
        with pytest.raises(media_tool_input_binding.ToolInputError, match="LIVE_CAPABILITY_REQUIRED"):
            media_tool_input_binding.run_tool(value, executable=executable)
    else:
        with lease as capability:
            pass
        with pytest.raises(media_tool_input_binding.ToolInputError, match="CAPABILITY_EXPIRED"):
            media_tool_input_binding.run_tool(capability, executable=executable)


def test_runner_rejects_uninitialized_capability_object(tmp_path):
    executable = _fake_ffprobe(tmp_path)
    forged = object.__new__(media_source.MediaSourceCapability)
    with pytest.raises(media_tool_input_binding.ToolInputError, match="CAPABILITY_EXPIRED"):
        media_tool_input_binding.run_tool(forged, executable=executable)


def test_runner_rejects_wrong_slot_or_locator_leak_in_recipe(tmp_path):
    lease, source = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        with pytest.raises(media_tool_input_binding.ToolInputError, match="INPUT_SLOT_INVALID"):
            media_tool_input_binding.run_tool(capability, executable=executable, input_slot="other")
        with pytest.raises(media_tool_input_binding.ToolInputError, match="TOOL_CONFIG_INVALID"):
            media_tool_input_binding.run_tool(capability, executable=executable, config={"read_intervals": str(source)})


def test_runner_rejects_symlink_alias_or_second_media_input(tmp_path):
    lease, source = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    alias = tmp_path / "source-alias.bin"
    alias.symlink_to(source)
    with lease as capability:
        with pytest.raises(media_tool_input_binding.ToolInputError, match="TOOL_CONFIG_INVALID"):
            media_tool_input_binding.run_tool(capability, executable=executable, config={"read_intervals": f"0%+{alias}"})
        ffmpeg = tmp_path / "ffmpeg"
        ffmpeg.write_text(f"#!{sys.executable}\npass\n")
        ffmpeg.chmod(0o700)
        with pytest.raises(media_tool_input_binding.ToolInputError, match="TOOL_CONFIG_INVALID"):
            media_tool_input_binding.run_tool(capability, executable=ffmpeg, operation="decode-seek", config={"seek_seconds": 0, "extra_input": str(alias)})


def test_parser_evidence_must_bind_same_acquisition_digest_count_and_invocation(tmp_path):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        invocation = media_tool_input_binding.run_tool(
            capability, executable=executable, input_slot="media_input", input_role="source_media"
        )
        parsed = _parser_evidence(invocation)
        bound = media_tool_input_binding.bind_parser_evidence(invocation, parsed)
        assert bound.parser_evidence["parser_digest"] == parsed["parser_digest"]

        invented = dict(parsed, parser_output={"invented": "not from stdout"},
                        parser_output_sha256=hashlib.sha256(b'{"invented":"not from stdout"}').hexdigest(),
                        parser_digest=hashlib.sha256(b'{"invented":"not from stdout"}').hexdigest())
        with pytest.raises(media_tool_input_binding.ToolInputError, match="PARSER_EVIDENCE_MISMATCH"):
            media_tool_input_binding.bind_parser_evidence(invocation, invented)

        for field, wrong in (
            ("source_occurrence", "wrong-occurrence"),
            ("attempt_id", "wrong-attempt"),
            ("expected_sha256", "a" * 64),
            ("acquisition_id", "wrong-acquisition"),
            ("verified_sha256", "0" * 64),
            ("byte_count", invocation.byte_count + 1),
            ("input_slot", "other"),
            ("actual_invocation_sha256", "f" * 64),
            ("tool_stdout_sha256", "2" * 64),
            ("parser_digest", "1" * 64),
            ("parser_output_sha256", "2" * 64),
        ):
            mismatch = dict(parsed, **{field: wrong})
            with pytest.raises(media_tool_input_binding.ToolInputError, match="PARSER_EVIDENCE_MISMATCH"):
                media_tool_input_binding.bind_parser_evidence(invocation, mismatch)


def test_invocation_evidence_cannot_be_forged_by_ordinary_construction(tmp_path):
    with pytest.raises(TypeError, match="runner-minted"):
        media_tool_input_binding.ToolInvocationEvidence(
            source_occurrence="occ-1",
            attempt_id="attempt-7",
            acquisition_id="fake",
            expected_sha256="a" * 64,
            verified_sha256="a" * 64,
            byte_count=1,
            input_role="source_media",
            input_slot="media_input",
            executable_identity={},
            operation="probe",
            normalized_config={},
            argv_recipe=("{executable}", "{media_input}"),
            configuration_sha256="b" * 64,
            actual_invocation_sha256="c" * 64,
            exit_code=0,
            stdout=b"invented",
            stderr=b"",
        )


def test_parser_binding_requires_runner_minted_success_and_exact_stdout_digest(tmp_path):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        invocation = media_tool_input_binding.run_tool(capability, executable=executable)
        parsed = _parser_evidence(invocation)
        forged = object.__new__(media_tool_input_binding.ToolInvocationEvidence)
        with pytest.raises(media_tool_input_binding.ToolInputError, match="PARSER_EVIDENCE_MISMATCH"):
            media_tool_input_binding.bind_parser_evidence(forged, parsed)

        failing_dir = tmp_path / "failing-tool"
        failing_dir.mkdir()
        failing_tool = failing_dir / "ffprobe"
        failing_tool.write_text(f"#!{sys.executable}\nimport sys\nsys.exit(3)\n")
        failing_tool.chmod(0o700)
        failed = media_tool_input_binding.run_tool(capability, executable=failing_tool)
        with pytest.raises(media_tool_input_binding.ToolInputError, match="PARSER_EVIDENCE_MISMATCH"):
            media_tool_input_binding.bind_parser_evidence(failed, parsed)


def test_minted_evidence_is_recursively_immutable_and_records_are_detached(tmp_path):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        invocation = media_tool_input_binding.run_tool(capability, executable=executable)
        bound = media_tool_input_binding.bind_parser_evidence(invocation, _parser_evidence(invocation))
        assert not hasattr(invocation, "__dict__")
        assert not hasattr(bound, "__dict__")
        with pytest.raises(TypeError):
            bound.parser_evidence["parser_output"]["invented"] = "post-bind mutation"
        with pytest.raises(AttributeError):
            invocation.argv_recipe.append("attacker-added-arg")

        record = bound.to_record()
        record["parser_evidence"]["parser_output"]["streams"].append({"codec_name": "invented"})
        assert bound.to_record()["parser_evidence"]["parser_output"]["streams"] == []


def test_durable_record_is_descriptive_and_cannot_recreate_capability(tmp_path):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        evidence = media_tool_input_binding.run_tool(
            capability, executable=executable, input_slot="media_input", input_role="source_media"
        )
        serialized = json.loads(json.dumps(evidence.to_record()))
        assert "private_path" not in serialized
        assert "tool_input_path" not in serialized
        assert media_source.capability_from_record(serialized) is None


def test_executable_evidence_is_labeled_as_prelaunch_path_observation(tmp_path):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        evidence = media_tool_input_binding.run_tool(capability, executable=executable)
        assert evidence.executable_identity["identity_scope"] == "PRELAUNCH_PATH_OBSERVATION"
        assert evidence.executable_identity["executed_bytes_proven"] is False


def test_tool_execution_uses_argv_with_shell_disabled(tmp_path, monkeypatch):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    real_run = media_tool_input_binding.subprocess.run
    seen = {}

    def inspect_run(argv, **kwargs):
        seen["argv"] = argv
        seen["shell"] = kwargs.get("shell")
        return real_run(argv, **kwargs)

    monkeypatch.setattr(media_tool_input_binding.subprocess, "run", inspect_run)
    with lease as capability:
        evidence = media_tool_input_binding.run_tool(capability, executable=executable)
        assert evidence.exit_code == 0
    assert seen["shell"] is False
    assert isinstance(seen["argv"], list)
    assert len(seen["argv"]) > 1


def test_run_tool_in_flight_blocks_concurrent_lease_close(tmp_path, monkeypatch):
    import threading
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    real_run = media_tool_input_binding.subprocess.run

    in_tool_run = threading.Event()
    allow_tool_finish = threading.Event()
    close_finished = threading.Event()

    def delayed_run(argv, **kwargs):
        in_tool_run.set()
        allow_tool_finish.wait()
        return real_run(argv, **kwargs)

    monkeypatch.setattr(media_tool_input_binding.subprocess, "run", delayed_run)

    tool_result = []

    def tool_worker(cap):
        try:
            ev = media_tool_input_binding.run_tool(cap, executable=executable)
            tool_result.append(ev)
        except Exception as exc:
            tool_result.append(exc)

    def close_worker():
        lease.close()
        close_finished.set()

    with lease as capability:
        snapshot_path = capability._tool_input_path()
        t_tool = threading.Thread(target=tool_worker, args=(capability,))
        t_tool.start()
        assert in_tool_run.wait(timeout=5.0)

        t_close = threading.Thread(target=close_worker)
        t_close.start()

        # Close must not finish while tool is in-flight, snapshot must exist
        assert not close_finished.is_set()
        assert snapshot_path.exists()

        # Release tool run
        allow_tool_finish.set()
        t_tool.join(timeout=5.0)
        assert not t_tool.is_alive()
        assert len(tool_result) == 1
        assert isinstance(tool_result[0], media_tool_input_binding.ToolInvocationEvidence)

        t_close.join(timeout=5.0)
        assert not t_close.is_alive()
        assert close_finished.is_set()
        assert not snapshot_path.exists()


def test_run_tool_subprocess_exception_releases_active_use(tmp_path, monkeypatch):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)

    def crashing_run(argv, **kwargs):
        raise OSError("subprocess crashed")

    monkeypatch.setattr(media_tool_input_binding.subprocess, "run", crashing_run)

    with lease as capability:
        snapshot_path = capability._tool_input_path()
        with pytest.raises(media_tool_input_binding.ToolInputError, match="TOOL_INVOCATION_FAILED"):
            media_tool_input_binding.run_tool(capability, executable=executable)

    # Lease close must succeed cleanly without hanging or leaving dangling uses
    lease.close()
    assert not snapshot_path.exists()



def test_run_tool_rejected_when_lease_closed(tmp_path):
    lease, _ = _lease(tmp_path)
    executable = _fake_ffprobe(tmp_path)
    with lease as capability:
        pass  # exits lease context manager, which calls lease.close()

    with pytest.raises(media_tool_input_binding.ToolInputError, match="CAPABILITY_EXPIRED"):
        media_tool_input_binding.run_tool(capability, executable=executable)
