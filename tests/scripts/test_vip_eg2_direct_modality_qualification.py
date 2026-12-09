from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import numpy as np


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "vip-eg2-direct-modality-qualification.py"
sys.path.insert(0, str(SCRIPT.parents[1] / "src"))
from vip_fvs.eg2_runtime import EG2QualificationSession, EG2ResourceLimits

SPEC = importlib.util.spec_from_file_location("vip_eg2_direct_modality_qualification", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
QUAL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(QUAL)


class DirectModalityQualificationTests(unittest.TestCase):
    def test_child_launch_preserves_virtual_environment_python_path(self):
        expected = "/runtime/eg2-v2/bin/python"
        original = sys.executable
        try:
            sys.executable = expected
            self.assertEqual(QUAL._child_python_executable(), expected)
        finally:
            sys.executable = original

    def test_instance_config_copy_removes_only_message_without_mutating_checkpoint_config(self):
        canonical = {"text": {}, "image": {}, "audio": {}, "video": {}, "message": {"format": "structured"}}
        module = SimpleNamespace(modality_config={key: dict(value) for key, value in canonical.items()})

        record = QUAL.apply_direct_modality_configuration(module, canonical)

        self.assertNotIn("message", module.modality_config)
        self.assertEqual(set(module.modality_config), {"text", "image", "audio", "video"})
        self.assertEqual(canonical, {"text": {}, "image": {}, "audio": {}, "video": {}, "message": {"format": "structured"}})
        self.assertEqual(record["removed_modality"], "message")
        self.assertEqual(record["effective_modalities"], ["audio", "image", "text", "video"])

    def test_unknown_input_route_is_refused_before_embedding_invocation(self):
        with self.assertRaisesRegex(ValueError, "R212_UNSUPPORTED_MODALITY"):
            QUAL.validate_supported_route("audio")

    def test_retrieval_query_prompt_must_match_the_bound_prompt(self):
        self.assertEqual(QUAL.resolve_retrieval_prompt({"Retrieval-query": "task: search result | query: "}), "task: search result | query: ")
        with self.assertRaisesRegex(ValueError, "R212_RETRIEVAL_QUERY_PROMPT_MISMATCH"):
            QUAL.resolve_retrieval_prompt({"Retrieval-query": "different"})

    def test_embedding_summary_requires_finite_768d_float32_unit_vector(self):
        record = QUAL.summarize_embedding(np.full((1, 768), 1 / np.sqrt(768), dtype=np.float32))
        self.assertEqual(record["shape"], [1, 768])
        self.assertEqual(record["dtype"], "float32")
        self.assertIs(record["finite"], True)
        self.assertIs(record["normalized_l2"], True)
        self.assertLess(abs(record["l2_norms"][0] - 1.0), 1e-6)

        with self.assertRaisesRegex(ValueError, "R212_EMBEDDING_INVALID"):
            QUAL.summarize_embedding(np.ones((1, 767), dtype=np.float32))

    def test_video_retention_uses_per_video_counts_and_preserves_distinct_ordered_frame_rows(self):
        values = np.zeros((4, 3, 2), dtype=np.float32)
        for i in range(4):
            values[i, :, :] = i + 1
        output = {
            "pixel_values_videos": values,
            "video_position_ids": np.zeros((4, 3, 2), dtype=np.int64),
            "num_frames_per_video": np.array([4], dtype=np.int64),
        }

        record = QUAL.summarize_video_retention(output, expected_video_frame_counts=[4])

        self.assertEqual(record["num_frames_per_video_values"], [4])
        self.assertEqual(record["total_retained_frame_rows"], 4)
        self.assertEqual(record["frame_row_sha256"], [QUAL.array_sha256(values[i]) for i in range(4)])
        self.assertEqual(len(set(record["frame_row_sha256"])), 4)

        output["num_frames_per_video"] = np.array([1], dtype=np.int64)
        with self.assertRaisesRegex(ValueError, "R212_VIDEO_GROUPING_INVALID"):
            QUAL.summarize_video_retention(output, expected_video_frame_counts=[4])

    def test_representation_identity_is_separate_and_configuration_bound(self):
        one = QUAL.build_experimental_representation_identity({"message": False, "prompt": "Retrieval-query", "norm": "l2-f32"})
        two = QUAL.build_experimental_representation_identity({"message": True, "prompt": "Retrieval-query", "norm": "l2-f32"})
        self.assertEqual(one["representation_id"], "vip07-eg2-direct-modality-experimental-v1")
        self.assertNotEqual(one["identity_sha256"], two["identity_sha256"])

    def test_route_dispatch_preserves_query_prompt_direct_inputs_and_checkpoint_pooling(self):
        class RecordingModel:
            def __init__(self):
                self.calls = []

            def encode_query(self, inputs, **kwargs):
                self.calls.append(("encode_query", inputs, kwargs))
                return np.full((1, 768), 1 / np.sqrt(768), dtype=np.float32)

            def encode(self, inputs, **kwargs):
                self.calls.append(("encode", inputs, kwargs))
                return np.full((1, 768), 1 / np.sqrt(768), dtype=np.float32)

        model = RecordingModel()
        image_value = object()
        frames = [object(), object(), object(), object()]
        QUAL.encode_route(model, "text", ["pirouette"])
        QUAL.encode_route(model, "image", [{"image": image_value}])
        QUAL.encode_route(model, "video", [{"video": frames}])

        self.assertEqual([call[0] for call in model.calls], ["encode_query", "encode", "encode"])
        self.assertEqual(model.calls[0][2]["prompt_name"], "Retrieval-query")
        self.assertFalse(model.calls[0][2]["normalize_embeddings"])
        self.assertEqual(list(model.calls[1][1][0]), ["image"])
        self.assertIs(model.calls[1][1][0]["image"], image_value)
        self.assertEqual(list(model.calls[2][1][0]), ["video"])
        self.assertIs(model.calls[2][1][0]["video"], frames)
        self.assertEqual(model.calls[2][2]["processing_kwargs"]["video"], QUAL.VIDEO_PROCESSING_KWARGS)
        self.assertTrue(all("pooling" not in call[2] for call in model.calls))

    def test_input_budget_is_reserved_before_route_and_failed_route_is_accounted(self):
        class RecordingModel:
            def __init__(self):
                self.calls = 0

            def encode_query(self, *_args, **_kwargs):
                self.calls += 1
                return np.full((1, 768), 1 / np.sqrt(768), dtype=np.float32)

            def encode(self, *_args, **_kwargs):
                self.calls += 1
                return np.full((1, 768), 1 / np.sqrt(768), dtype=np.float32)

        session = EG2QualificationSession(EG2ResourceLimits(max_encoded_inputs=1), campaign_id="r212-unit")
        model = RecordingModel()
        QUAL.execute_counted_route(session, "text", model, ["pirouette"])
        with self.assertRaisesRegex(ValueError, "EG2_INPUT_BUDGET_EXCEEDED"):
            QUAL.execute_counted_route(session, "image", model, [{"image": object()}])
        self.assertEqual(session.encoded_inputs, 1)
        self.assertEqual(model.calls, 1)
        self.assertEqual([entry.status for entry in session.ledger], ["EXECUTED", "STOPPED_BUDGET"])


if __name__ == "__main__":
    unittest.main()
