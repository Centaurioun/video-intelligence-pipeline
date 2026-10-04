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


def _recipe():
    return ["-c", "import pathlib,sys; print(pathlib.Path(sys.argv[1]).read_bytes().hex())", "{media_input}"]


def test_runner_accepts_only_live_capability_and_binds_private_input_without_shell(tmp_path):
    lease, source = _lease(tmp_path)
    with lease as capability:
        evidence = media_tool_input_binding.run_tool(
            capability,
            executable=sys.executable,
            argv_recipe=_recipe(),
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
    if invalid == "locator":
        value = str(source)
        with pytest.raises(media_tool_input_binding.ToolInputError, match="LIVE_CAPABILITY_REQUIRED"):
            media_tool_input_binding.run_tool(value, executable=sys.executable, argv_recipe=_recipe())
    elif invalid == "path":
        value = Path("/arbitrary/media.mp4")
        with pytest.raises(media_tool_input_binding.ToolInputError, match="LIVE_CAPABILITY_REQUIRED"):
            media_tool_input_binding.run_tool(value, executable=sys.executable, argv_recipe=_recipe())
    else:
        with lease as capability:
            pass
        with pytest.raises(media_tool_input_binding.ToolInputError, match="CAPABILITY_EXPIRED"):
            media_tool_input_binding.run_tool(capability, executable=sys.executable, argv_recipe=_recipe())


def test_runner_rejects_wrong_slot_or_locator_leak_in_recipe(tmp_path):
    lease, source = _lease(tmp_path)
    with lease as capability:
        with pytest.raises(media_tool_input_binding.ToolInputError, match="INPUT_SLOT_INVALID"):
            media_tool_input_binding.run_tool(capability, executable=sys.executable, argv_recipe=_recipe(), input_slot="other")
        recipe = _recipe()
        recipe[-1] = str(source)
        with pytest.raises(media_tool_input_binding.ToolInputError, match="SOURCE_LOCATOR_IN_RECIPE"):
            media_tool_input_binding.run_tool(capability, executable=sys.executable, argv_recipe=recipe)


def test_parser_evidence_must_bind_same_acquisition_digest_count_and_invocation(tmp_path):
    lease, _ = _lease(tmp_path)
    with lease as capability:
        invocation = media_tool_input_binding.run_tool(
            capability, executable=sys.executable, argv_recipe=_recipe(), input_slot="media_input", input_role="source_media"
        )
        parsed = {
            "source_occurrence": invocation.source_occurrence,
            "attempt_id": invocation.attempt_id,
            "acquisition_id": invocation.acquisition_id,
            "input_slot": invocation.input_slot,
            "input_role": invocation.input_role,
            "expected_sha256": invocation.expected_sha256,
            "verified_sha256": invocation.verified_sha256,
            "byte_count": invocation.byte_count,
            "actual_invocation_sha256": invocation.actual_invocation_sha256,
            "parser_digest": invocation.verified_sha256,
        }
        bound = media_tool_input_binding.bind_parser_evidence(invocation, parsed)
        assert bound.parser_evidence["parser_digest"] == invocation.verified_sha256

        for field, wrong in (
            ("source_occurrence", "wrong-occurrence"),
            ("attempt_id", "wrong-attempt"),
            ("expected_sha256", "a" * 64),
            ("acquisition_id", "wrong-acquisition"),
            ("verified_sha256", "0" * 64),
            ("byte_count", invocation.byte_count + 1),
            ("input_slot", "other"),
            ("actual_invocation_sha256", "f" * 64),
            ("parser_digest", "1" * 64),
        ):
            mismatch = dict(parsed, **{field: wrong})
            with pytest.raises(media_tool_input_binding.ToolInputError, match="PARSER_EVIDENCE_MISMATCH"):
                media_tool_input_binding.bind_parser_evidence(invocation, mismatch)


def test_durable_record_is_descriptive_and_cannot_recreate_capability(tmp_path):
    lease, _ = _lease(tmp_path)
    with lease as capability:
        evidence = media_tool_input_binding.run_tool(
            capability, executable=sys.executable, argv_recipe=_recipe(), input_slot="media_input", input_role="source_media"
        )
        serialized = json.loads(json.dumps(evidence.to_record()))
        assert "private_path" not in serialized
        assert "tool_input_path" not in serialized
        assert media_source.capability_from_record(serialized) is None
