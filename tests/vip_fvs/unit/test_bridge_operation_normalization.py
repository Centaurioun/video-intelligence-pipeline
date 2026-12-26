"""Unit tests for canonical snake-case payload operation normalization at BridgeServer boundary."""
from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from vip_fvs.bridge import BridgeServer, _normalize_bridge_operation


def _make_request(request_id: str, operation: str, arguments: dict) -> bytes:
    return json.dumps({
        "protocol_version": 1,
        "request_id": request_id,
        "operation": operation,
        "arguments": arguments,
    }).encode("utf-8")


class BridgeOperationNormalizationTests(unittest.TestCase):
    def test_helper_normalizes_shallow_copy_without_mutating_source(self) -> None:
        raw = {"status": "HYBRID", "operation": "query-point-hybrid", "candidates": []}
        normalized = _normalize_bridge_operation(raw, "search_hybrid")

        self.assertIsNot(normalized, raw)
        self.assertEqual(normalized["operation"], "search_hybrid")
        self.assertEqual(raw["operation"], "query-point-hybrid")
        self.assertEqual(normalized["status"], "HYBRID")
        self.assertEqual(normalized["candidates"], [])

    def test_helper_does_not_inject_operation_when_absent(self) -> None:
        raw_error = {"status": "ERROR", "error_code": "HANDLER_FAILED"}
        result = _normalize_bridge_operation(raw_error, "search_hybrid")

        self.assertNotIn("operation", result)
        self.assertEqual(result, raw_error)

    def test_bridge_server_normalizes_four_search_operations_without_mutating_handler_dicts(self) -> None:
        server = BridgeServer(object())

        hybrid_raw = {"status": "HYBRID", "operation": "query-point-hybrid", "candidates": []}
        video_raw = {"status": "OK", "operation": "query-video", "hits": []}
        image_raw = {"status": "OK", "operation": "search-by-image", "hits": []}
        similarity_raw = {"status": "OK", "operation": "SIMILARITY", "candidates": []}

        recorded_responses: list[dict] = []

        def fake_record(_history, *, query, response, point_generation_id, point_semantic_space_id):
            recorded_responses.append(response)

        server._search_hybrid = lambda *, query, top_k, per_query_top_k: hybrid_raw
        server._search_video = lambda *, query, top_k: video_raw
        server._search_by_image = lambda *, reference_id, top_k: image_raw
        server._similarity = lambda candidate_ref, mode, top_k: similarity_raw

        with patch("vip_fvs.mcp_tools._record_session_retrieval_hits", side_effect=fake_record):
            hybrid_env = json.loads(server.handle_line(
                _make_request("req-hybrid", "search_hybrid", {"query": "arabesque"})
            ))
            video_env = json.loads(server.handle_line(
                _make_request("req-video", "search_video", {"query": "dancer turns"})
            ))

        image_env = json.loads(server.handle_line(
            _make_request("req-image", "search_by_image", {"reference_id": "ref-1"})
        ))
        similarity_env = json.loads(server.handle_line(
            _make_request("req-sim", "similarity", {"candidate_ref": "cand-1", "mode": "MOMENT"})
        ))

        self.assertEqual(hybrid_env["status"], "OK")
        self.assertEqual(hybrid_env["result"]["operation"], "search_hybrid")
        self.assertEqual(hybrid_raw["operation"], "query-point-hybrid")

        self.assertEqual(video_env["status"], "OK")
        self.assertEqual(video_env["result"]["operation"], "search_video")
        self.assertEqual(video_raw["operation"], "query-video")

        self.assertEqual(image_env["status"], "OK")
        self.assertEqual(image_env["result"]["operation"], "search_by_image")
        self.assertEqual(image_raw["operation"], "search-by-image")

        self.assertEqual(similarity_env["status"], "OK")
        self.assertEqual(similarity_env["result"]["operation"], "similarity")
        self.assertEqual(similarity_raw["operation"], "SIMILARITY")

        # Session hit recording received the original unmutated handler dictionaries.
        self.assertEqual(len(recorded_responses), 2)
        self.assertIs(recorded_responses[0], hybrid_raw)
        self.assertIs(recorded_responses[1], video_raw)
        self.assertEqual(recorded_responses[0]["operation"], "query-point-hybrid")
        self.assertEqual(recorded_responses[1]["operation"], "query-video")

    def test_bridge_server_preserves_error_responses_omitting_operation(self) -> None:
        server = BridgeServer(object())

        hybrid_unconfigured = json.loads(server.handle_line(
            _make_request("req-h-unconf", "search_hybrid", {"query": "arabesque"})
        ))
        video_unconfigured = json.loads(server.handle_line(
            _make_request("req-v-unconf", "search_video", {"query": "dancer turns"})
        ))
        image_unconfigured = json.loads(server.handle_line(
            _make_request("req-i-unconf", "search_by_image", {"reference_id": "ref-1"})
        ))

        for env in (hybrid_unconfigured, video_unconfigured, image_unconfigured):
            self.assertEqual(env["status"], "UNAVAILABLE")
            self.assertNotIn("operation", env["result"])

        # Handler returning an error dict without "operation" must not have one injected.
        server._similarity = lambda candidate_ref, mode, top_k: {
            "status": "ERROR",
            "error_code": "CANDIDATE_NOT_FOUND",
        }
        sim_err_no_op = json.loads(server.handle_line(
            _make_request("req-sim-err-no-op", "similarity", {"candidate_ref": "cand-x", "mode": "MOMENT"})
        ))
        self.assertEqual(sim_err_no_op["status"], "ERROR")
        self.assertNotIn("operation", sim_err_no_op["result"])

        # Handler returning an error dict WITH "operation" normalizes it without in-place mutation.
        sim_err_raw = {
            "status": "ERROR",
            "error_code": "CANDIDATE_NOT_FOUND",
            "operation": "SIMILARITY",
        }
        server._similarity = lambda candidate_ref, mode, top_k: sim_err_raw
        sim_err_with_op = json.loads(server.handle_line(
            _make_request("req-sim-err-op", "similarity", {"candidate_ref": "cand-x", "mode": "MOMENT"})
        ))
        self.assertEqual(sim_err_with_op["status"], "ERROR")
        self.assertEqual(sim_err_with_op["result"]["operation"], "similarity")
        self.assertEqual(sim_err_raw["operation"], "SIMILARITY")

    def test_search_personal_local_library_operation_is_unchanged(self) -> None:
        server = BridgeServer(
            object(),
            personal_local_library_search_session=object(),
            personal_local_library_search_executor=object(),
        )
        denial_payload = {
            "status": "ERROR",
            "operation": "personal-local-library-search",
            "error_code": "PERSONAL_LOCAL_LIBRARY_SEARCH_DENIED",
            "hits": [],
        }
        with patch(
            "vip_fvs.personal_local_search_transport.search_personal_local_library_b22",
            return_value=denial_payload,
        ):
            env = json.loads(server.handle_line(
                _make_request("req-pll", "search_personal_local_library", {"query": "sunset"})
            ))

        self.assertEqual(env["status"], "ERROR")
        self.assertEqual(env["result"]["operation"], "personal-local-library-search")


if __name__ == "__main__":
    unittest.main()
