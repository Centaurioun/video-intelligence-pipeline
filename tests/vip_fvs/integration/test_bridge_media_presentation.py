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
import hashlib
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
        ("bad-number", "media_manifest", {"scope": scope, "limit": 1.0, "offset": 0}),
        ("manifest", "media_manifest", {"scope": scope, "limit": 8, "offset": 0}),
        ("image", "media_image", {"scope": scope, "derivative_id": derivative_id}),
    ]
    responses = []
    for request_id, operation, arguments in requests:
        process.stdin.write((json.dumps({"protocol_version": 1, "request_id": request_id,
            "operation": operation, "arguments": arguments}, separators=(",", ":")) + "\n").encode())
        process.stdin.flush()
        responses.append(json.loads(process.stdout.readline()))
    assert [item["request_id"] for item in responses] == ["bad-number", "manifest", "image"]
    assert [item["status"] for item in responses] == ["ERROR", "OK", "OK"], responses
    import base64, hashlib
    delivered = base64.b64decode(responses[2]["result"]["image_bytes_base64"], validate=True)
    assert delivered == base64.b64decode(setup["expected_bytes"], validate=True)
    assert hashlib.sha256(delivered).hexdigest() == setup["expected_sha256"]
    process.stdin.close()
    process.wait(timeout=10)
    assert process.returncode == 0, process.stderr.read().decode(errors="replace")


def test_generated_stdio_search_ack_window_manifest_and_image_lifecycle(tmp_path: Path):
    root = Path(__file__).resolve().parents[3]
    fixture_dir = Path(__file__).resolve().parents[1] / "unit"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(root / "src"), str(root / "experiments"), str(fixture_dir)))
    code = r'''
import base64, hashlib, json, sys
from pathlib import Path
from vip_fvs.bridge import BridgeServer, run_stdio
from test_media_presentation import _fixture
root = Path(sys.argv[1])
service, _, _, _, payload, *_ = _fixture(root)
service.publish_derivative("frame-0", "CARD", payload)
row = service.authority.workload.manifest["windows"][0]
window = row["window"]
query = "synthetic generated query"
query_sha = hashlib.sha256(query.encode()).hexdigest()
hit = {"rank": 1, "score": 0.9, "generation_id": "synthetic-generation", "revision_id": "synthetic-revision",
       "row_id": 0, "expected_ordinal": 0, "window_fingerprint": row["window_fingerprint"],
       "occurrence_id": service.source_key.occurrence_id, "source_revision_id": service.source_key.source_revision_id,
       "source_sha256": service.source_key.source_sha256, "stream_index": window["stream_index"],
       "start_pts": window["start_pts"], "end_pts_exclusive": window["end_pts_exclusive"],
       "timebase_num": window["timebase_num"], "timebase_den": window["timebase_den"],
       "processor_receipt": {"processor_id": "synthetic-fixture"}, "policy": {"policy_id": "synthetic-fixture"},
       "evidence_class": "MATCHED", "binding_eligible": False}
search_result = {"status": "OK", "operation": "personal-local-library-search", "query_id": "query-1",
                "query_sha256": query_sha, "snapshot_sha256": "b" * 64,
                "compatibility_sha256": "c" * 64, "hits": [hit]}
setup_manifest = service.manifest(service.default_scope, 8, 0)
sample = next(item for item in setup_manifest["samples"] if item["profile"] == "CARD")
import base64
expected = service.image(service.default_scope, sample["sample_id"], sample["profile"],
                         setup_manifest["manifest_commitment_sha256"])["image_bytes"]
print(json.dumps({"derivative_id": sample["derivative_id"], "expected": base64.b64encode(expected).decode(),
                  "artifact_sha256": sample["artifact_sha256"]}), flush=True)
server = BridgeServer(object(), personal_local_library_search_session=object(), media_presentation_service=service)
server.search_calls = 0
dispatch = server._dispatch
def qualified_dispatch(operation, arguments):
    if operation == "search_personal_local_library":
        server.search_calls += 1
        return search_result
    return dispatch(operation, arguments)
server._dispatch = qualified_dispatch
run_stdio(server)
print("search_calls=" + str(server.search_calls), file=sys.stderr)
'''
    process = subprocess.Popen([sys.executable, "-c", code, str(tmp_path)], cwd=root, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None and process.stdout is not None
    setup = json.loads(process.stdout.readline())

    def exchange(request_id, operation, arguments):
        request = json.dumps({"protocol_version": 1, "request_id": request_id,
            "operation": operation, "arguments": arguments}, separators=(",", ":")).encode() + b"\n"
        process.stdin.write(request)
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    search = exchange("search", "search_personal_local_library", {"query": "synthetic generated query"})
    assert search["status"] == "OK"
    result = search["result"]
    hit = result["hits"][0]
    scope = {"kind": "WINDOW", "hit": {
        **{name: result[name] for name in ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")},
        **{name: hit[name] for name in ("generation_id", "revision_id", "row_id", "expected_ordinal",
            "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256", "stream_index",
            "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den")}}}
    ack = exchange("ack", "media_accept_snapshot", {name: result[name] for name in (
        "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")})
    assert ack["status"] == "OK" and ack["result"]["accepted_hit_count"] == 1
    manifest = exchange("manifest", "media_manifest", {"scope": scope, "limit": 8, "offset": 0})
    assert manifest["status"] == "OK" and manifest["result"]["scope"] == scope
    image = exchange("image", "media_image", {"scope": scope, "derivative_id": setup["derivative_id"]})
    assert image["status"] == "OK" and image["result"]["scope"] == scope
    delivered = __import__("base64").b64decode(image["result"]["image_bytes_base64"], validate=True)
    assert delivered == __import__("base64").b64decode(setup["expected"], validate=True)
    import hashlib
    assert hashlib.sha256(delivered).hexdigest() == setup["artifact_sha256"]
    process.stdin.close()
    process.wait(timeout=10)
    stderr = process.stderr.read().decode(errors="replace")
    assert process.returncode == 0, stderr
    assert stderr.strip() == "search_calls=1"


def test_stdio_saves_acknowledged_window_and_lists_without_search(tmp_path: Path):
    root = Path(__file__).resolve().parents[3]
    fixture_dir = Path(__file__).resolve().parents[1] / "unit"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(root / "src"), str(root / "experiments"), str(fixture_dir)))
    code = r'''
import hashlib, json, sys
from pathlib import Path
from vip_fvs.bridge import BridgeServer, run_stdio
from vip_fvs.collections import CollectionStore, VerifiedWindowReference
from test_media_presentation import _fixture

root = Path(sys.argv[1])
service, _, _, _, _, *_ = _fixture(root)
query = "synthetic ballet search"
def result_for(query, query_id):
    row = service.authority.workload.manifest["windows"][0]
    window = row["window"]
    hit = {"rank": 3, "score": 0.8125, "generation_id": "synthetic-generation",
           "revision_id": "synthetic-revision", "row_id": 0, "expected_ordinal": 0,
           "window_fingerprint": row["window_fingerprint"],
           "occurrence_id": service.source_key.occurrence_id,
           "source_revision_id": service.source_key.source_revision_id,
           "source_sha256": service.source_key.source_sha256, "stream_index": window["stream_index"],
           "start_pts": window["start_pts"], "end_pts_exclusive": window["end_pts_exclusive"],
           "timebase_num": window["timebase_num"], "timebase_den": window["timebase_den"],
           "processor_receipt": {"processor_id": "synthetic-fixture"},
           "policy": {"policy_id": "synthetic-fixture"}, "evidence_class": "MATCHED",
           "binding_eligible": False}
    return {"status": "OK", "operation": "personal-local-library-search", "query_id": query_id,
            "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
            "snapshot_sha256": "b" * 64, "compatibility_sha256": "c" * 64, "hits": [hit]}

server = BridgeServer(object(), collections_path=root / "collections.sqlite3",
                      personal_local_library_search_session=object(), media_presentation_service=service)
server.search_calls = 0
server.save_attempts = 0
server.list_calls = 0
dispatch = server._dispatch
class TestScopedVerifier:
    def verify(self, candidate):
        assert candidate.hit_key.query_id.startswith("query-")
        return VerifiedWindowReference(candidate.hit_key, candidate.original_query,
                                       candidate.original_rank, candidate.score,
                                       candidate.evidence_class)

def qualified_dispatch(operation, arguments):
    if operation == "search_personal_local_library":
        server.search_calls += 1
        return result_for(arguments["query"], "query-" + str(server.search_calls))
    if operation == "collection_add_window":
        server.save_attempts += 1
        if server.save_attempts == 2:
            old = server._workspace.collections
            old.close()
            server._workspace.collections = CollectionStore(
                root / "collections.sqlite3", window_reference_verifier=TestScopedVerifier())
    result = dispatch(operation, arguments)
    if operation == "collection_list_references":
        server.list_calls += 1
        assert server.search_calls == 1
    return result

server._dispatch = qualified_dispatch
run_stdio(server)
print("searches=" + str(server.search_calls) + ";lists=" + str(server.list_calls), file=sys.stderr)
'''
    process = subprocess.Popen([sys.executable, "-c", code, str(tmp_path)], cwd=root, env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None and process.stdout is not None

    def exchange(request_id, operation, arguments):
        request = json.dumps({"protocol_version": 1, "request_id": request_id,
            "operation": operation, "arguments": arguments}, separators=(",", ":")).encode() + b"\n"
        process.stdin.write(request)
        process.stdin.flush()
        return json.loads(process.stdout.readline())

    created = exchange("create", "collection_create", {"title": "Synthetic windows"})
    assert created["request_id"] == "create" and created["status"] == "OK", created
    collection_id = created["result"]["collection"]["collection_id"]
    second_collection = exchange("create-2", "collection_create", {"title": "Second list"})
    second_collection_id = second_collection["result"]["collection"]["collection_id"]

    search = exchange("search", "search_personal_local_library", {"query": "synthetic ballet search"})
    assert search["status"] == "OK", search
    result, hit = search["result"], search["result"]["hits"][0]
    identity = {name: result[name] for name in (
        "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")}
    identity.update({name: hit[name] for name in (
        "generation_id", "revision_id", "row_id", "expected_ordinal", "window_fingerprint",
        "occurrence_id", "source_revision_id", "source_sha256", "stream_index", "start_pts",
        "end_pts_exclusive", "timebase_num", "timebase_den")})
    ack_fields = {name: result[name] for name in (
        "query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")}
    ack = exchange("ack", "media_accept_snapshot", ack_fields)
    assert ack["status"] == "OK" and ack["request_id"] == "ack", ack

    denied = exchange("save-no-retention", "collection_add_window",
                      {"collection_id": collection_id, "hit": identity})
    assert denied["status"] == "ERROR"
    denied_code = denied.get("result", {}).get("error_code", denied.get("error_code"))
    assert denied_code == "COLLECTION_WINDOW_VERIFIER_UNAVAILABLE", denied

    saved = exchange("save", "collection_add_window", {"collection_id": collection_id, "hit": identity})
    assert saved["request_id"] == "save" and saved["status"] == "OK", saved
    record = saved["result"]["reference"]
    assert record["original_query"] == "synthetic ballet search"
    assert record["original_rank"] == 3 and record["score"] == 0.8125
    assert record["evidence_class"] == "MATCHED"
    assert record["hit_key"] == identity

    listed = exchange("list", "collection_list_references", {
        "collection_id": collection_id, "limit": 50, "offset": 0})
    assert listed["request_id"] == "list" and listed["status"] == "OK", listed
    assert listed["result"]["references"] == [record]

    # Listing leaves the acknowledged registry live; the same hit can be saved in another list.
    saved_again = exchange("save-again", "collection_add_window", {
        "collection_id": second_collection_id, "hit": identity})
    assert saved_again["status"] == "OK", saved_again

    spoofed = dict(identity, row_id=identity["row_id"] + 100)
    rejected = exchange("spoof", "collection_add_window", {
        "collection_id": collection_id, "hit": spoofed})
    assert rejected["status"] == "ERROR"
    assert rejected["result"]["error_code"] == "COLLECTION_WINDOW_HIT_UNACKNOWLEDGED", rejected

    newer = exchange("search-newer", "search_personal_local_library", {"query": "another query"})
    assert newer["status"] == "OK", newer
    newer_result = newer["result"]
    accepted_newer = exchange("ack-newer", "media_accept_snapshot", {
        name: newer_result[name] for name in ("query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256")})
    assert accepted_newer["status"] == "OK", accepted_newer
    stale = exchange("stale", "collection_add_window", {
        "collection_id": collection_id, "hit": identity})
    assert stale["status"] == "ERROR"
    assert stale["result"]["error_code"] == "COLLECTION_WINDOW_HIT_UNACKNOWLEDGED", stale
    process.stdin.close()
    process.wait(timeout=10)
    stderr = process.stderr.read().decode(errors="replace")
    assert process.returncode == 0, stderr
    assert stderr.strip() == "searches=2;lists=1"


def test_stdio_enforces_full_line_boundary_drains_overlong_and_continues(tmp_path: Path):
    root = Path(__file__).resolve().parents[3]
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(root / "src"), str(root / "experiments")))
    code = r'''
import hashlib, json, sys
from vip_fvs.bridge import BridgeServer, run_stdio
server = BridgeServer(object(), personal_local_library_search_session=object())
server.calls = 0
def dispatch(operation, arguments):
    server.calls += 1
    query_id = {"z": "Z", "b": "B", "c": "C"}[arguments["query"][0]]
    return {"status": "OK", "operation": "personal-local-library-search", "query_id": query_id,
            "query_sha256": hashlib.sha256(arguments["query"].encode()).hexdigest(),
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
    assert stderr.strip() == "dispatches=2;staged=C"
