import json
from types import SimpleNamespace

from vip_fvs.bridge import BridgeServer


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
