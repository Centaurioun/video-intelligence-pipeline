from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys


def test_generated_stdio_media_roundtrip_and_offline_cache(tmp_path: Path):
    root = Path(__file__).resolve().parents[3]
    fixture_dir = Path(__file__).resolve().parents[1] / "unit"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(root / "src"), str(root / "experiments"), str(fixture_dir)))
    code = r'''
import json, sys
from pathlib import Path
from vip_fvs.bridge import BridgeServer, run_stdio
from test_media_presentation import _fixture
root = Path(sys.argv[1])
service, _, _, _, payload, *_ = _fixture(root)
service.publish_derivative("frame-0", "CARD", payload)
projection = service.manifest(service.default_scope, 8, 0)
sample = next(item for item in projection["samples"] if item["profile"] == "CARD")
import base64
expected = service.image(service.default_scope, sample["sample_id"], sample["profile"],
                         projection["manifest_commitment_sha256"])["image_bytes"]
print(json.dumps({"scope": service.default_scope.to_dict(), "derivative_id": sample["derivative_id"],
                  "expected_sha256": sample["artifact_sha256"], "expected_bytes": base64.b64encode(expected).decode()}), flush=True)
server = BridgeServer(object(), media_presentation_service=service)
run_stdio(server)
'''
    process = subprocess.Popen([sys.executable, "-c", code, str(tmp_path)], cwd=root, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None and process.stdout is not None
    setup = json.loads(process.stdout.readline())
    scope, derivative_id = setup["scope"], setup["derivative_id"]
    requests = [
        ("catalog", "media_accept_catalog", {"scope": scope}),
        ("bad-number", "media_accept_manifest", {"scope": scope, "limit": 1.0, "offset": 0}),
        ("manifest", "media_accept_manifest", {"scope": scope, "limit": 8, "offset": 0}),
        ("image", "media_accept_image", {"scope": scope, "derivative_id": derivative_id}),
    ]
    responses = []
    for request_id, operation, arguments in requests:
        process.stdin.write((json.dumps({"protocol_version": 1, "request_id": request_id,
            "operation": operation, "arguments": arguments}, separators=(",", ":")) + "\n").encode())
        process.stdin.flush()
        responses.append(json.loads(process.stdout.readline()))
    assert [item["request_id"] for item in responses] == ["catalog", "bad-number", "manifest", "image"]
    assert [item["status"] for item in responses] == ["OK", "ERROR", "OK", "OK"], responses
    import base64, hashlib
    delivered = base64.b64decode(responses[3]["result"]["image_bytes_base64"], validate=True)
    assert delivered == base64.b64decode(setup["expected_bytes"], validate=True)
    assert hashlib.sha256(delivered).hexdigest() == setup["expected_sha256"]
    process.stdin.close()
    process.wait(timeout=10)
    assert process.returncode == 0, process.stderr.read().decode(errors="replace")


def test_stdio_enforces_full_line_boundary_drains_overlong_and_continues(tmp_path: Path):
    root = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(root / "src"), str(root / "experiments")))
    code = r'''
import json, sys
from vip_fvs.bridge import BridgeServer, run_stdio
server = BridgeServer(object(), personal_local_library_search_session=object())
server.calls = 0
def dispatch(operation, arguments):
    server.calls += 1
    query_id = {"z": "Z", "b": "B", "c": "C"}[arguments["query"][0]]
    return {"status": "OK", "query_id": query_id, "query_sha256": "c" * 64,
            "snapshot_sha256": "d" * 64, "compatibility_sha256": "e" * 64, "hits": []}
server._dispatch = dispatch
run_stdio(server)
staged = ",".join(sorted(key[0] for key in server._accepted_media_hits._staged))
print("dispatches=" + str(server.calls) + ";staged=" + staged, file=sys.stderr)
'''
    process = subprocess.Popen([sys.executable, "-c", code], cwd=root, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None and process.stdout is not None

    def line_of_size(request_id: str, total_payload_bytes: int, query_char: str) -> bytes:
        envelope = {"protocol_version": 1, "request_id": request_id,
                    "operation": "search_personal_local_library", "arguments": {"query": ""}}
        prefix = json.dumps(envelope, separators=(",", ":")).encode()
        padding = total_payload_bytes - len(prefix)
        assert padding >= 0
        envelope["arguments"]["query"] = query_char * padding
        payload = json.dumps(envelope, separators=(",", ":")).encode()
        assert len(payload) == total_payload_bytes
        return payload + b"\n"

    accepted = line_of_size("limit", 65_535, "z")
    rejected = line_of_size("over", 65_536, "b")
    valid = json.dumps({"protocol_version": 1, "request_id": "after",
                        "operation": "search_personal_local_library", "arguments": {"query": "c"}},
                       separators=(",", ":")).encode() + b"\n"
    responses = []
    for request in (accepted, rejected, valid):
        process.stdin.write(request)
        process.stdin.flush()
        response_line = process.stdout.readline()
        assert response_line, process.stderr.read().decode(errors="replace")
        responses.append(json.loads(response_line))
    process.stdin.close()
    process.wait(timeout=10)
    stderr = process.stderr.read().decode(errors="replace")
    assert process.returncode == 0, stderr
    assert responses[0]["request_id"] == "limit" and responses[0]["status"] == "OK"
    assert responses[1]["status"] == "ERROR" and responses[1]["error_code"] == "BRIDGE_REQUEST_TOO_LARGE"
    assert responses[2]["request_id"] == "after" and responses[2]["status"] == "OK"
    assert stderr.strip() == "dispatches=2;staged=C,Z"
