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
