import unittest
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from vip_fvs.preview_cache import (
    PreviewCacheEntry,
    PreviewCacheIdentity,
    PreviewDisposition,
    admit_preview,
    resolve_preview_artifact,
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

    def test_existing_synthetic_artifact_resolves_for_exact_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            artifact = root / "preview-ref-a"
            artifact.write_bytes(b"synthetic preview artifact")

            result, resolved = resolve_preview_artifact(
                root, self.identity, PreviewCacheEntry(self.identity, artifact.name)
            )

            self.assertEqual(result.disposition, PreviewDisposition.ADMITTED)
            with resolved as preview_file:
                self.assertEqual(preview_file.read(), b"synthetic preview artifact")

    def test_missing_or_stale_artifact_does_not_resolve_to_a_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            missing, missing_path = resolve_preview_artifact(
                root, self.identity, PreviewCacheEntry(self.identity, "not-present")
            )
            other = PreviewCacheIdentity.for_configuration(
                "revision-b", {"width": 320, "format": "jpeg"}
            )
            stale, stale_path = resolve_preview_artifact(
                root, other, PreviewCacheEntry(self.identity, "preview-ref-a")
            )

        self.assertEqual(missing.disposition, PreviewDisposition.MISSING)
        self.assertIsNone(missing_path)
        self.assertEqual(stale.disposition, PreviewDisposition.STALE)
        self.assertIsNone(stale_path)

    def test_symlinked_preview_artifact_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            outside = Path(temporary) / "outside"
            outside.write_bytes(b"synthetic outside artifact")
            (root / "preview-ref-a").symlink_to(outside)

            with self.assertRaisesRegex(ValueError, "PREVIEW_ARTIFACT_SYMLINK_REFUSED"):
                resolve_preview_artifact(
                    root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
                )

    def test_symlinked_cache_root_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            real_root = base / "real-cache"
            real_root.mkdir()
            (real_root / "preview-ref-a").write_bytes(b"synthetic artifact")
            alias_root = base / "cache-link"
            alias_root.symlink_to(real_root, target_is_directory=True)

            with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
                resolve_preview_artifact(
                    alias_root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
                )

    def test_symlinked_cache_root_ancestor_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            real_parent = base / "real-parent"
            real_parent.mkdir()
            real_root = real_parent / "cache"
            real_root.mkdir()
            (real_root / "preview-ref-a").write_bytes(b"synthetic artifact")
            alias_parent = base / "parent-link"
            alias_parent.symlink_to(real_parent, target_is_directory=True)

            with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
                resolve_preview_artifact(
                    alias_parent / "cache", self.identity,
                    PreviewCacheEntry(self.identity, "preview-ref-a"),
                )

    def test_cache_root_component_swap_to_symlink_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = base / "cache"
            root.mkdir()
            (root / "preview-ref-a").write_bytes(b"synthetic artifact")
            moved_root = base / "moved-cache"
            original_open = os.open
            swapped = False

            def swap_before_root_open(path, flags, *args, **kwargs):
                nonlocal swapped
                if path == "cache" and kwargs.get("dir_fd") is not None and not swapped:
                    root.rename(moved_root)
                    root.symlink_to(moved_root, target_is_directory=True)
                    swapped = True
                return original_open(path, flags, *args, **kwargs)

            with patch("vip_fvs.preview_cache.os.open", new=swap_before_root_open):
                with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
                    resolve_preview_artifact(
                        root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
                    )
            self.assertTrue(swapped)

    def test_cache_root_rejects_nul_and_parent_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_NUL_REFUSED"):
                resolve_preview_artifact(
                    f"{base}/cache\x00suffix", self.identity,
                    PreviewCacheEntry(self.identity, "preview-ref-a"),
                )
            with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_PATH_ESCAPE"):
                resolve_preview_artifact(
                    base / ".." / "cache", self.identity,
                    PreviewCacheEntry(self.identity, "preview-ref-a"),
                )

    def test_hardlinked_preview_artifact_is_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = base / "cache"
            root.mkdir()
            artifact = root / "preview-ref-a"
            artifact.write_bytes(b"synthetic preview artifact")
            os.link(artifact, base / "outside-hardlink")

            with self.assertRaisesRegex(ValueError, "PREVIEW_ARTIFACT_HARDLINK_REFUSED"):
                resolve_preview_artifact(
                    root, self.identity, PreviewCacheEntry(self.identity, artifact.name)
                )

    def test_nonregular_preview_artifacts_are_missing_without_blocking(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            fifo = root / "preview-ref-a"
            os.mkfifo(fifo)

            fifo_result, fifo_stream = resolve_preview_artifact(
                root, self.identity, PreviewCacheEntry(self.identity, fifo.name)
            )
            fifo.unlink()
            directory = root / "preview-ref-a"
            directory.mkdir()
            directory_result, directory_stream = resolve_preview_artifact(
                root, self.identity, PreviewCacheEntry(self.identity, directory.name)
            )

        self.assertEqual(fifo_result.disposition, PreviewDisposition.MISSING)
        self.assertIsNone(fifo_stream)
        self.assertEqual(directory_result.disposition, PreviewDisposition.MISSING)
        self.assertIsNone(directory_stream)

    def test_missing_cache_root_stays_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "missing-cache"
            result, resolved = resolve_preview_artifact(
                root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
            )

        self.assertEqual(result.disposition, PreviewDisposition.MISSING)
        self.assertIsNone(resolved)

    def test_verified_macos_var_alias_opens_cache_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            actual_root = Path(temporary) / "cache"
            actual_root.mkdir()
            (actual_root / "preview-ref-a").write_bytes(b"synthetic preview artifact")
            actual = actual_root.resolve()
            private_var = Path(os.sep, "private", "var")
            if private_var not in actual.parents:
                self.skipTest("temporary directory is not under the verified macOS /private/var root")
            relative = actual.relative_to(private_var)
            alias_root = Path(os.sep, "var", *relative.parts)
            try:
                if not os.path.samefile(actual_root, alias_root):
                    self.skipTest("/var is not the verified /private/var system alias")
            except OSError:
                self.skipTest("verified macOS /var alias is unavailable")

            result, resolved = resolve_preview_artifact(
                alias_root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
            )

            self.assertEqual(result.disposition, PreviewDisposition.ADMITTED)
            with resolved as preview_file:
                self.assertEqual(preview_file.read(), b"synthetic preview artifact")

    def test_relative_cache_root_is_refused(self):
        with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_ABSOLUTE_REQUIRED"):
            resolve_preview_artifact(
                "relative-cache", self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
            )

    def test_disappearing_artifact_returns_missing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            artifact = root / "preview-ref-a"
            artifact.write_bytes(b"synthetic preview artifact")
            original_open = os.open

            def remove_before_open(path, flags, *args, **kwargs):
                if path == artifact.name and kwargs.get("dir_fd") is not None:
                    artifact.unlink()
                return original_open(path, flags, *args, **kwargs)

            with patch("vip_fvs.preview_cache.os.open", new=remove_before_open):
                result, resolved = resolve_preview_artifact(
                    root, self.identity, PreviewCacheEntry(self.identity, artifact.name)
                )

        self.assertEqual(result.disposition, PreviewDisposition.MISSING)
        self.assertIsNone(resolved)

    def test_opened_preview_is_not_redirected_by_later_symlink_swap(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            artifact = root / "preview-ref-a"
            artifact.write_bytes(b"synthetic preview artifact")
            outside = Path(temporary) / "outside"
            outside.write_bytes(b"outside bytes")

            result, resolved = resolve_preview_artifact(
                root, self.identity, PreviewCacheEntry(self.identity, artifact.name)
            )
            artifact.unlink()
            artifact.symlink_to(outside)
            with resolved as preview_file:
                self.assertEqual(preview_file.read(), b"synthetic preview artifact")

        self.assertEqual(result.disposition, PreviewDisposition.ADMITTED)

    def test_d12_corrupt_and_missing_preview_catalog_are_refused(self):
        import hashlib
        import json
        from gate0.canonical_json import canonical_bytes
        from vip_fvs.preview_catalog import preview_configuration, resolve_cached_preview

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "cache"
            root.mkdir()
            valid_bytes = b"synthetic-jpeg-preview-bytes"
            (root / "ref-valid").write_bytes(valid_bytes)
            row = {
                "source_revision_id": "rev-d12",
                "configuration": preview_configuration("CONTACT_SHEET", 0),
                "preview_ref": "ref-valid",
                "preview_kind": "CONTACT_SHEET",
                "stream_index": 0,
                "requested_sample_offsets_seconds": [0, 1, 2, 3, 4, 5],
                "artifact_sha256": hashlib.sha256(valid_bytes).hexdigest(),
            }
            body = {"entries": [row]}
            (root / "catalog.json").write_bytes(canonical_bytes({
                **body,
                "catalog_sha256": hashlib.sha256(canonical_bytes(body)).hexdigest(),
            }))

            # Missing preview kind (FILMSTRIP) -> MISSING / None
            disp_missing, meta_missing, art_missing = resolve_cached_preview(
                root, source_revision_id="rev-d12", stream_index=0, kind="FILMSTRIP",
            )
            self.assertEqual(disp_missing, PreviewDisposition.MISSING)
            self.assertIsNone(meta_missing)
            self.assertIsNone(art_missing)

            # Corrupt preview artifact bytes (sha256 mismatch) -> refused (STALE, None, None)
            (root / "ref-valid").write_bytes(b"corrupted-preview-bytes")
            disp_corrupt, meta_corrupt, art_corrupt = resolve_cached_preview(
                root, source_revision_id="rev-d12", stream_index=0, kind="CONTACT_SHEET",
            )
            self.assertEqual(disp_corrupt, PreviewDisposition.STALE)
            self.assertIsNone(meta_corrupt)
            self.assertIsNone(art_corrupt)

            # Corrupt catalog.json digest -> refused (STALE, None, None)
            (root / "ref-valid").write_bytes(valid_bytes)
            (root / "catalog.json").write_bytes(json.dumps({
                **body,
                "catalog_sha256": "0" * 64,
            }).encode("utf-8"))
            disp_bad_cat, meta_bad_cat, art_bad_cat = resolve_cached_preview(
                root, source_revision_id="rev-d12", stream_index=0, kind="CONTACT_SHEET",
            )
            self.assertEqual(disp_bad_cat, PreviewDisposition.STALE)
            self.assertIsNone(meta_bad_cat)
            self.assertIsNone(art_bad_cat)

    def test_sandbox_eperm_ancestor_opens_cache_root_and_still_refuses_symlinks(self):
        import errno
        import sys
        import vip_fvs.preview_cache as preview_cache

        if sys.platform != "darwin":
            self.skipTest("Darwin-specific App Sandbox ancestor EPERM fallback")

        with tempfile.TemporaryDirectory() as temporary:
            temp_path = Path(temporary)
            root = temp_path / "parent" / "cache"
            root.mkdir(parents=True)
            (root / "preview-ref-a").write_bytes(b"synthetic preview artifact")

            original_open = os.open

            def sandbox_eperm_open(path, flags, *args, **kwargs):
                if os.fspath(path) == os.sep and kwargs.get("dir_fd") is None:
                    raise PermissionError(errno.EPERM, "Operation not permitted", path)
                return original_open(path, flags, *args, **kwargs)

            with patch.object(preview_cache.os, "open", side_effect=sandbox_eperm_open):
                result, resolved = resolve_preview_artifact(
                    root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
                )
                self.assertEqual(result.disposition, PreviewDisposition.ADMITTED)
                with resolved as preview_file:
                    self.assertEqual(preview_file.read(), b"synthetic preview artifact")

                alias_root = temp_path / "alias-root"
                alias_root.symlink_to(root, target_is_directory=True)
                with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
                    resolve_preview_artifact(
                        alias_root, self.identity, PreviewCacheEntry(self.identity, "preview-ref-a")
                    )

                alias_ancestor = temp_path / "alias-ancestor"
                alias_ancestor.symlink_to(temp_path / "parent", target_is_directory=True)
                with self.assertRaisesRegex(ValueError, "PREVIEW_CACHE_ROOT_SYMLINK_REFUSED"):
                    resolve_preview_artifact(
                        alias_ancestor / "cache",
                        self.identity,
                        PreviewCacheEntry(self.identity, "preview-ref-a"),
                    )


if __name__ == "__main__":
    unittest.main()
