import unittest

from vip_fvs.preview_cache import (
    PreviewCacheEntry,
    PreviewCacheIdentity,
    PreviewDisposition,
    admit_preview,
)


class PreviewCacheContractTests(unittest.TestCase):
    def setUp(self):
        self.identity = PreviewCacheIdentity.for_configuration(
            "revision-a", {"width": 320, "format": "jpeg"}
        )

    def test_same_revision_and_configuration_is_admitted(self):
        entry = PreviewCacheEntry(self.identity, "preview-ref-a")

        result = admit_preview(self.identity, entry)

        self.assertEqual(result.disposition, PreviewDisposition.ADMITTED)
        self.assertEqual(result.preview_ref, "preview-ref-a")

    def test_absolute_path_is_not_a_preview_handle(self):
        with self.assertRaises(ValueError):
            PreviewCacheEntry(self.identity, "/private/source/video.mp4")

    def test_url_is_not_a_preview_handle(self):
        with self.assertRaises(ValueError):
            PreviewCacheEntry(self.identity, "https://example.invalid/preview")

    def test_changed_source_revision_is_explicitly_stale(self):
        expected = PreviewCacheIdentity.for_configuration(
            "revision-b", {"width": 320, "format": "jpeg"}
        )
        entry = PreviewCacheEntry(self.identity, "preview-ref-a")

        result = admit_preview(expected, entry)

        self.assertEqual(result.disposition, PreviewDisposition.STALE)
        self.assertIsNone(result.preview_ref)

    def test_changed_configuration_is_explicitly_stale(self):
        expected = PreviewCacheIdentity.for_configuration(
            "revision-a", {"width": 640, "format": "jpeg"}
        )
        entry = PreviewCacheEntry(self.identity, "preview-ref-a")

        result = admit_preview(expected, entry)

        self.assertEqual(result.disposition, PreviewDisposition.STALE)
        self.assertIsNone(result.preview_ref)

    def test_missing_preview_is_explicit(self):
        result = admit_preview(self.identity, None)

        self.assertEqual(result.disposition, PreviewDisposition.MISSING)
        self.assertIsNone(result.preview_ref)

    def test_malformed_identity_is_refused(self):
        with self.assertRaises(ValueError):
            PreviewCacheIdentity.for_configuration(
                "", {"width": 320, "format": "jpeg"}
            )
        with self.assertRaises(ValueError):
            PreviewCacheIdentity("revision-a", "not-a-digest")

    def test_non_json_configuration_is_refused(self):
        with self.assertRaises(ValueError):
            PreviewCacheIdentity.for_configuration(
                "revision-a", {"nested": {1: "not a JSON object key"}}
            )
        with self.assertRaises(ValueError):
            PreviewCacheIdentity.for_configuration("revision-a", {"scale": float("nan")})

    def test_configuration_key_order_does_not_change_identity(self):
        reordered = PreviewCacheIdentity.for_configuration(
            "revision-a", {"format": "jpeg", "width": 320}
        )

        self.assertEqual(self.identity, reordered)


if __name__ == "__main__":
    unittest.main()
