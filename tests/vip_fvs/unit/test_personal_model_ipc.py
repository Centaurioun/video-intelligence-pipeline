from __future__ import annotations

import json
import socket
import struct
import threading
import time
import uuid

import pytest

from vip_fvs.personal_model_ipc import (
    CURRENT_PROTOCOL_VERSION,
    FrameError,
    LifecycleState,
    MAX_FRAME_BYTES,
    MAX_DEADLINE_MONOTONIC_NS,
    MAX_TEXTS_PER_REQUEST,
    MAX_TEXT_BYTES,
    Operation,
    ReleaseIdentity,
    Request,
    Response,
    ResponseStatus,
    decode_frame,
    encode_frame,
    read_frame,
)


def _release() -> ReleaseIdentity:
    return ReleaseIdentity(release_id="eg2-r1", revision="f" * 40, profile_fingerprint="a" * 64)


def test_versioned_typed_request_and_response_round_trip_in_bounded_json_frame():
    capability = "e" * 64
    request = Request(
        request_id=str(uuid.uuid4()), client_id="desktop", release=_release(),
        operation=Operation.EMBED_TEXTS, deadline_monotonic_ns=time.monotonic_ns() + 5_000_000_000,
        texts=("find a turn", "blue costume"), cancellation_capability=capability,
    )
    assert Request.from_wire(request.to_wire()) == request
    assert request.to_wire()["protocol_version"] == CURRENT_PROTOCOL_VERSION
    assert request.to_wire()["cancellation_capability"] == capability
    assert "video_payloads" not in request.to_wire()
    assert capability not in repr(request)

    response = Response(
        request_id=request.request_id, release=_release(), status=ResponseStatus.OK,
        lifecycle=LifecycleState.READY, result={"accepted": True},
    )
    assert Response.from_wire(response.to_wire()) == response
    assert decode_frame(encode_frame(request.to_wire())) == request.to_wire()


def test_generated_video_batch_round_trips_through_same_versioned_request_contract():
    operation = next((item for item in Operation if item.value == "EMBED_VIDEOS"), None)
    assert operation is not None, "shared owner must expose bounded generated video embedding"
    request = Request(
        request_id=str(uuid.uuid4()), client_id="library-index", release=_release(),
        operation=operation, deadline_monotonic_ns=time.monotonic_ns() + 5_000_000_000,
        video_payloads=(("aGVsbG8=", "d29ybGQ="),), cancellation_capability="e" * 64,
    )
    wire = request.to_wire()
    assert wire["protocol_version"] == CURRENT_PROTOCOL_VERSION
    assert Request.from_wire(decode_frame(encode_frame(wire))) == request
    assert "aGVsbG8=" not in repr(request)


def test_generated_video_batch_is_bounded_by_item_and_frame_limits():
    operation = next((item for item in Operation if item.value == "EMBED_VIDEOS"), None)
    assert operation is not None, "shared owner must expose bounded generated video embedding"
    common = dict(request_id=str(uuid.uuid4()), client_id="library-index", release=_release(),
                  operation=operation,
                  deadline_monotonic_ns=time.monotonic_ns() + 5_000_000_000,
                  cancellation_capability="e" * 64)
    with pytest.raises(ValueError, match="video"):
        Request(**common, video_payloads=(("aGVsbG8=",) * 17,))
    with pytest.raises(ValueError, match="video"):
        Request(**common, video_payloads=(("aGVsbG8=",),) * 5)
    with pytest.raises(ValueError, match="video"):
        Request(**common, video_payloads=(("not-base64",),))


def test_frame_decoder_rejects_bad_version_shape_and_invalid_json():
    with pytest.raises(FrameError, match="VERSION"):
        decode_frame(encode_frame({"protocol_version": CURRENT_PROTOCOL_VERSION + 1}))
    with pytest.raises(FrameError, match="JSON"):
        decode_frame(struct.pack("!I", 1) + b"{")
    with pytest.raises(FrameError, match="OBJECT"):
        decode_frame(encode_frame([1, 2, 3]))
    with pytest.raises(FrameError, match="VERSION"):
        encode_frame({"protocol_version": CURRENT_PROTOCOL_VERSION + 1})


def test_frame_reader_handles_partial_stream_chunks_and_eof():
    left, right = socket.socketpair()
    try:
        body = encode_frame({"protocol_version": CURRENT_PROTOCOL_VERSION, "value": "partial"})
        def send_fragments():
            for chunk in (body[:2], body[2:5], body[5:]):
                left.sendall(chunk)
                time.sleep(0.01)

        sender = threading.Thread(target=send_fragments)
        sender.start()
        assert read_frame(right, timeout=0.5)["value"] == "partial"
        sender.join(timeout=1)
        assert not sender.is_alive()
        left.shutdown(socket.SHUT_WR)
        with pytest.raises(FrameError, match="EOF"):
            read_frame(right, timeout=0.5)
    finally:
        left.close()
        right.close()


def test_frame_reader_rejects_oversized_frame_before_reading_body():
    left, right = socket.socketpair()
    try:
        left.sendall(struct.pack("!I", 1_048_577))
        with pytest.raises(FrameError, match="OVERSIZED"):
            read_frame(right, timeout=0.5)
    finally:
        left.close()
        right.close()


def test_frame_reader_enforces_deadline_for_stalled_peer():
    left, right = socket.socketpair()
    try:
        left.sendall(struct.pack("!I", 4) + b"{}")
        started = time.monotonic()
        with pytest.raises(FrameError, match="DEADLINE"):
            read_frame(right, timeout=0.03)
        assert time.monotonic() - started < 0.5
    finally:
        left.close()
        right.close()


@pytest.mark.parametrize("mutator", [
    lambda d: d.update(request_id="not-a-uuid"),
    lambda d: d.update(client_id=""),
    lambda d: d.update(deadline_monotonic_ns=True),
    lambda d: d.update(deadline_monotonic_ns=10**5000),
    lambda d: d.update(operation="RUN_ARBITRARY_CODE"),
    lambda d: d.update(texts=["x"] * 4097),
])
def test_request_rejects_malformed_identity_or_unbounded_command(mutator):
    request = Request(
        request_id=str(uuid.uuid4()), client_id="mcp", release=_release(),
        operation=Operation.EMBED_TEXTS, deadline_monotonic_ns=time.monotonic_ns() + 1_000_000_000,
        texts=("query",), cancellation_capability="b" * 64,
    ).to_wire()
    mutator(request)
    with pytest.raises(ValueError):
        Request.from_wire(request)


@pytest.mark.parametrize("capability", [None, "", "a" * 63, "g" * 64, "A" * 64, 123])
def test_request_requires_well_formed_cancellation_capability(capability):
    request = Request(
        request_id=str(uuid.uuid4()), client_id="desktop", release=_release(),
        operation=Operation.EMBED_TEXTS,
        deadline_monotonic_ns=time.monotonic_ns() + 1_000_000_000,
        texts=("query",), cancellation_capability="b" * 64,
    ).to_wire()
    if capability is None:
        request.pop("cancellation_capability")
    else:
        request["cancellation_capability"] = capability
    with pytest.raises(ValueError):
        Request.from_wire(request)


def test_legacy_protocol_version_cannot_submit_without_cancellation_authority():
    request = Request(
        request_id=str(uuid.uuid4()), client_id="desktop", release=_release(),
        operation=Operation.EMBED_TEXTS,
        deadline_monotonic_ns=time.monotonic_ns() + 1_000_000_000,
        texts=("query",), cancellation_capability="b" * 64,
    ).to_wire()
    request["protocol_version"] = 1
    with pytest.raises(ValueError, match="unsupported"):
        Request.from_wire(request)


def test_release_identity_is_validated_and_lifecycle_has_typed_values():
    assert {state.value for state in LifecycleState} == {"STARTING", "READY", "DRAINING", "STOPPED", "FAILED"}
    with pytest.raises(ValueError, match="release_id"):
        ReleaseIdentity.from_wire({"release_id": "", "revision": "r", "profile_fingerprint": "a" * 64})


def test_frame_json_is_compact_utf8_and_deterministic():
    value = {"protocol_version": CURRENT_PROTOCOL_VERSION, "text": "café"}
    framed = encode_frame(value)
    size = struct.unpack("!I", framed[:4])[0]
    assert size == len(framed) - 4
    assert json.loads(framed[4:].decode("utf-8")) == value
    assert encode_frame(value) == framed


def test_maximum_valid_request_fits_frame_even_with_json_escape_expansion():
    request = Request(
        request_id=str(uuid.uuid4()), client_id="\x00" * 128,
        release=ReleaseIdentity("\x00" * 128, "\x00" * 128, "a" * 64),
        operation=Operation.EMBED_TEXTS, deadline_monotonic_ns=MAX_DEADLINE_MONOTONIC_NS,
        texts=("\x00" * MAX_TEXT_BYTES,) * MAX_TEXTS_PER_REQUEST,
        cancellation_capability="c" * 64,
    )
    assert len(encode_frame(request.to_wire())) <= MAX_FRAME_BYTES + 4
