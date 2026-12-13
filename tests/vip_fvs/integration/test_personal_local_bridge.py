import json
import hashlib
from types import SimpleNamespace

from vip_fvs.bridge import BridgeServer


def test_aggregate_library_search_uses_shared_executor_and_closes_session(tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_personal_local_library_session import _authorization
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.personal_local_library_search import (
        PersonalLocalLibrarySearchHit, PersonalLocalLibrarySearchResult,
    )
    from vip_fvs.personal_local_library_session import (
        PersonalLocalLibrarySearchSession, PersonalLocalLibrarySearchSessionAuthorization,
    )

    state_root = tmp_path / "state"
    state_root.mkdir()
    identity_path = tmp_path / "identity.json"
    identity_path.write_bytes(b"fixture")
    auth_value = _authorization(_root=state_root, _direct_path=identity_path)
    raw = canonical_bytes(auth_value)
    auth = PersonalLocalLibrarySearchSessionAuthorization.from_canonical_bytes(
        raw, expected_sha256=hashlib.sha256(raw).hexdigest(),
    )
    session = PersonalLocalLibrarySearchSession(
        authorization=auth, directory=tmp_path / "sessions" / "library", initialize=True,
    )

    class Executor:
        def execute(self, lease):
            lease.construction_gate.claim_constructor()
            lease.construction_gate.record_constructor_completion()
            lease.record_outcome("COMPLETED", constructor_entries=1,
                query_encoding_attempts=1, query_encoding_successes=1)
            return PersonalLocalLibrarySearchResult(
                query_id=lease.query_id, snapshot_sha256=lease.snapshot_sha256,
                query_sha256=hashlib.sha256(lease.query.encode()).hexdigest(),
                compatibility_sha256=auth_value["compatibility_sha256"],
                hits=(PersonalLocalLibrarySearchHit(
                    rank=1, score=.75, generation_id="generation-a", revision_id="revision-a",
                    row_id=1, expected_ordinal=0, window_fingerprint="window-a",
                    occurrence_id="occurrence-a", source_revision_id="source-revision-a",
                    source_sha256="a" * 64, stream_index=0, start_pts=45,
                    end_pts_exclusive=90, timebase_num=1, timebase_den=30,
                    processor_receipt={"processor_id": "synthetic-processor"},
                    policy={"sampling_policy_id": "fixture-policy"},
                ),),
            )

    server = BridgeServer(object(), personal_local_library_search_session=session,
                          personal_local_library_search_executor=Executor())
    request = json.dumps({"protocol_version": 1, "request_id": "aggregate-1",
        "operation": "search_personal_local_library",
        "arguments": {"query": "find it", "top_k": 1}}).encode()
    response = json.loads(server.handle_line(request))
    assert response["status"] == "OK"
    result = response["result"]
    assert result["query_id"] and result["snapshot_sha256"] == auth_value["snapshot_sha256"]
    hit = result["hits"][0]
    assert hit["occurrence_id"] == "occurrence-a"
    assert hit["source_revision_id"] == "source-revision-a"
    assert (hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"]) == (45, 90, 1, 30)
    assert hit["expected_ordinal"] == 0 and hit["window_fingerprint"] == "window-a"
    assert hit["processor_receipt"] == {"processor_id": "synthetic-processor"}
    assert hit["policy"] == {"sampling_policy_id": "fixture-policy"}
    assert hit["evidence_class"] == "MATCHED" and hit["binding_eligible"] is False
    payload = json.dumps(result, allow_nan=False)
    assert json.loads(payload)["hits"][0] == hit
    assert "source_path" not in payload and str(tmp_path) not in payload
    assert "search_personal_local_library" in server.operations
    server.close()
    assert session._closed


def test_personal_local_bridge_keeps_session_refusal_and_no_match_states():
    class AcceptedSession:
        def __init__(self):
            self.calls = []

        def search(self, query, *, top_k):
            self.calls.append((query, top_k))
            if query == "refused":
                raise ValueError("SESSION_QUERY_BUDGET_EXHAUSTED")
            return SimpleNamespace(query=query, hits=()), SimpleNamespace(
                query_attempt_id="attempt-2", generation_id="generation-2",
                revision_id="revision-2", hit_count=0,
            )

    session = AcceptedSession()
    server = BridgeServer(object(), personal_local_session=session)
    def send(request_id, query):
        return json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": request_id,
            "operation": "search_personal_local", "arguments": {"query": query},
        }).encode()))

    no_match = send("personal-2", "nothing")
    refused = send("personal-3", "refused")
    assert no_match["status"] == "NO_MATCH"
    assert no_match["result"]["hits"] == []
    assert no_match["result"]["evidence"]["hit_count"] == 0
    assert refused["status"] == "ERROR"
    assert refused["result"]["error_code"] == "SESSION_QUERY_BUDGET_EXHAUSTED"
    assert refused["result"]["hits"] == []
    assert session.calls == [("nothing", 10), ("refused", 10)]
