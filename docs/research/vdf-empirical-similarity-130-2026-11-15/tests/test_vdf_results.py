import unittest

from tools.vdf_results import build_pair_coverage, sanitize_csv, sanitize_json_groups, to_csv


class VdfResultSanitizerTests(unittest.TestCase):
    def setUp(self):
        self.path_ids = {"/private/a.mp4": "S_A", "/private/b.mp4": "S_B"}

    def test_json_groups_preserve_fields_and_pseudonymize_paths(self):
        groups = [{
            "GroupId": "run-specific-id",
            "Similarity": 97.5,
            "Items": [
                {"Path": "/private/a.mp4", "Size": 10, "Flags": "GrayscaleMatched", "VendorField": "kept"},
                {"Path": "/private/b.mp4", "Size": 11, "Flags": "PHashMatched"},
            ],
        }]
        result = sanitize_json_groups(groups, self.path_ids)
        self.assertEqual(result[0]["Items"][0]["SourceId"], "S_A")
        self.assertEqual(result[0]["Items"][0]["VendorField"], "kept")
        self.assertNotIn("Path", result[0]["Items"][0])

    def test_csv_round_trip_has_no_absolute_path(self):
        rows = sanitize_csv(
            "GroupId,Similarity,Path,Size,Flags\ng1,97.5,/private/a.mp4,10,GrayscaleMatched\n",
            self.path_ids,
        )
        self.assertEqual(rows[0]["SourceId"], "S_A")
        exported = to_csv(rows)
        self.assertIn("SourceId", exported)
        self.assertNotIn("/private/", exported)

    def test_folder_paths_are_pseudonymized(self):
        result = sanitize_json_groups(
            [{"Items": [{"Path": "/private/a.mp4", "Folder": "/private"}, {"Path": "/private/b.mp4", "Folder": "/private"}]}],
            self.path_ids,
        )
        item = result[0]["Items"][0]
        self.assertEqual(item["Folder"], "LOCAL_SOURCE_FOLDER")
        self.assertEqual(item["FolderStatus"], "PATH_PSEUDONYMIZED")
        self.assertNotIn("/private", str(result))

    def test_missing_optional_fields_remain_unreported(self):
        result = sanitize_json_groups(
            [{"Items": [{"Path": "/private/a.mp4"}, {"Path": "/private/b.mp4"}]}],
            self.path_ids,
        )
        self.assertEqual(result[0]["Similarity"], "NOT_REPORTED")
        self.assertEqual(result[0]["Items"][0]["Size"], "NOT_REPORTED")

    def test_explicit_null_similarity_is_not_a_zero_score(self):
        result = sanitize_json_groups(
            [{"GroupId": "g", "Similarity": None, "Items": [{"Path": "/private/a.mp4"}, {"Path": "/private/b.mp4"}]}],
            self.path_ids,
        )
        self.assertIsNone(result[0]["Similarity"])
        self.assertEqual(result[0]["SimilarityStatus"], "NOT_REPORTED")

    def test_rejects_malformed_json_root_and_missing_items(self):
        with self.assertRaises(ValueError):
            sanitize_json_groups({"Groups": []}, self.path_ids)
        with self.assertRaises(ValueError):
            sanitize_json_groups([{"GroupId": "g1"}], self.path_ids)

    def test_rejects_missing_path_and_unmapped_path(self):
        with self.assertRaises(ValueError):
            sanitize_json_groups([{"Items": [{}, {}]}], self.path_ids)
        with self.assertRaises(ValueError):
            sanitize_csv("Path,Flags\n/private/unknown.mp4,GrayscaleMatched\n", self.path_ids)

    def test_rejects_malformed_csv(self):
        with self.assertRaises(ValueError):
            sanitize_csv("Path,Flags\n\"unterminated,flag\n", self.path_ids)

    def test_pair_coverage_preserves_unreported_pairs_and_group_membership(self):
        rows = build_pair_coverage(
            [
                {"source_id": "S_A", "duration_seconds": 60},
                {"source_id": "S_B", "duration_seconds": 120},
                {"source_id": "S_C", "duration_seconds": 61},
            ],
            [{"GroupId": "volatile-guid", "Similarity": 99, "Items": [{"SourceId": "S_A"}, {"SourceId": "S_C"}]}],
            standard_tolerance_percent=20,
        )
        self.assertEqual(len(rows), 3)
        self.assertFalse(rows[0]["standard_duration_eligible"])
        self.assertEqual(rows[0]["pairwise_score"], "NOT_REPORTED")
        ac = next(row for row in rows if row["source_a_id"] == "S_A" and row["source_b_id"] == "S_C")
        self.assertTrue(ac["standard_duration_eligible"])
        self.assertTrue(ac["same_reported_group"])
        self.assertEqual(ac["pairwise_match_status"], "NOT_REPORTED")

    def test_pair_coverage_rejects_malformed_and_missing_duration(self):
        with self.assertRaises(ValueError):
            build_pair_coverage([{"source_id": "S_A"}, {"source_id": "S_B", "duration_seconds": 2}], [])
        with self.assertRaises(ValueError):
            build_pair_coverage("not-a-list", [])

    def test_csv_folder_and_missing_fields_are_explicitly_redacted(self):
        rows = sanitize_csv("GroupId,Path,Folder,Flags\ng1,/private/a.mp4,/private,\n", self.path_ids)
        self.assertEqual(rows[0]["Folder"], "LOCAL_SOURCE_FOLDER")
        self.assertEqual(rows[0]["FolderStatus"], "PATH_PSEUDONYMIZED")
        self.assertEqual(rows[0]["Similarity"], "NOT_REPORTED")
        self.assertEqual(rows[0]["Flags"], "NOT_REPORTED")
        self.assertNotIn("/private", str(rows))

    def test_empty_csv_keeps_sanitized_schema(self):
        rows = sanitize_csv("GroupId,Path,Folder,Flags\n", self.path_ids)
        exported = to_csv(rows)
        self.assertIn("SourceId", exported.splitlines()[0])
        self.assertNotIn("Path", exported.splitlines()[0])
        self.assertIn("FolderStatus", exported.splitlines()[0])

    def test_pair_coverage_deduplicates_repeated_group_membership_signature(self):
        group = {"Items": [{"SourceId": "S_A"}, {"SourceId": "S_B"}]}
        rows = build_pair_coverage(
            [{"source_id": "S_A", "duration_seconds": 10}, {"source_id": "S_B", "duration_seconds": 10}],
            [group, group],
        )
        self.assertEqual(len(rows[0]["shared_reported_group_signatures"]), 1)


if __name__ == "__main__":
    unittest.main()
