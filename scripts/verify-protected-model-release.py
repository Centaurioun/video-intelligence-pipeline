#!/usr/bin/env python3
"""Offline verifier for an existing protected model release manifest."""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from persistent_local_index.model_release_manifest import (
    compute_full_release_manifest_digest,
    compute_release_file_set_digest,
    compute_source_file_set_digest,
    load_release_manifest,
)
from persistent_local_index.protected_model_release import (
    FileRecord,
    ReleaseVerificationError,
    stage_and_publish_synthetic_release,
    verify_release_set,
    verify_source_set,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="local manifest JSON")
    parser.add_argument("--source-root", required=True)
    parser.add_argument("--release-root", required=True)
    parser.add_argument("--verify-only", action="store_true", help="verify existing local files without writing")
    parser.add_argument("--publish-synthetic-to", help="explicit local synthetic publication directory")
    parser.add_argument("--generation", default="generation-1")
    args = parser.parse_args(argv)
    if args.verify_only and args.publish_synthetic_to:
        parser.error("--verify-only cannot be combined with --publish-synthetic-to")
    full_digest = source_digest = release_digest = None
    try:
        raw = Path(args.manifest).read_bytes()
        # Complete schema/version dispatch before accessing either model tree.
        manifest = load_release_manifest(raw, enable_v2=True)
        value = manifest.value
        source_values = value["source_file_set"]
        release_values = value["release_file_set"]
        source_records = tuple(FileRecord(x["relative_path"], x["role"], x["byte_size"], x["sha256"]) for x in source_values)
        release_records = tuple(FileRecord(x["relative_path"], x["role"], x["byte_size"], x["sha256"]) for x in release_values)
        full_digest = compute_full_release_manifest_digest(value)
        source_digest = compute_source_file_set_digest(source_values)
        release_digest = compute_release_file_set_digest(release_values)
        if full_digest != value["full_release_manifest_digest"]:
            raise ValueError("FULL_RELEASE_MANIFEST_DIGEST_MISMATCH")
        if source_digest != value["source_file_set_digest"]:
            raise ValueError("SOURCE_FILE_SET_DIGEST_MISMATCH")
        if release_digest != value["release_file_set_digest"]:
            raise ValueError("RELEASE_FILE_SET_DIGEST_MISMATCH")

        if args.publish_synthetic_to:
            if source_values != release_values:
                raise ReleaseVerificationError("TRANSFORM", "SYNTHETIC_PUBLICATION_REQUIRES_IDENTICAL_SOURCE_RELEASE_SET")
            result = stage_and_publish_synthetic_release(
                Path(args.source_root), release_records, Path(args.publish_synthetic_to), args.generation,
                unicode_data_version=unicodedata.unidata_version,
                release_manifest=value,
            )
            output = {
                "status": result.status,
                "full_release_manifest_digest": full_digest,
                "source_file_set_digest": source_digest,
                "release_file_set_digest": release_digest,
                "published_path": str(result.published_path),
            }
        else:
            verify_source_set(Path(args.source_root), source_records, unicode_data_version=unicodedata.unidata_version)
            verify_release_set(Path(args.release_root), release_records, unicode_data_version=unicodedata.unidata_version)
            output = {
                "status": "INTEGRITY_VERIFIED_NOT_ADMITTED",
                "full_release_manifest_digest": full_digest,
                "source_file_set_digest": source_digest,
                "release_file_set_digest": release_digest,
            }
        print(json.dumps(output, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        stage = exc.stage if isinstance(exc, ReleaseVerificationError) else "CLI"
        reason = exc.reason if isinstance(exc, ReleaseVerificationError) else str(exc)
        status = "PUBLISHED_DIAGNOSTIC_FAILURE" if stage == "PUBLISHED_DIAGNOSTIC_FAILURE" else "REFUSED"
        output = {"status": status, "stage": stage, "reason": reason}
        for key, value in (("full_release_manifest_digest", full_digest), ("source_file_set_digest", source_digest), ("release_file_set_digest", release_digest)):
            if value is not None:
                output[key] = value
        print(json.dumps(output, sort_keys=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
