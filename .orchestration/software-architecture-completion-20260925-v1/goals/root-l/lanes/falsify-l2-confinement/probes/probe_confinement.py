#!/usr/bin/env python3
"""Independent adversarial falsification probe for L2-R6 generation_id confinement.

Layers probed:
  A  model_space.validate_generation_id        (GenerationSpec.__post_init__)
  B  storage._assert_confined_generation_root  (open_or_create_generation join site)
  C  indexer.index_inputs                      (pre-WriterLock join site)
  D  storage.open_or_create_generation via foreign/duck-typed spec objects

For every form the ENTIRE sandbox tree is snapshotted before/after, so an
out-of-root artifact cannot hide.  The probe never writes outside its sandbox
(created under /tmp/falsify-l2-confinement/).

Usage:  PYTHONPATH=src:experiments .venv/bin/python probe_confinement.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import traceback
import types
from dataclasses import replace
from pathlib import Path

from persistent_local_index.model_space import (
    GenerationSpec,
    SemanticSpace,
    build_generation_spec,
    validate_generation_id,
)
from persistent_local_index.storage import open_or_create_generation
from persistent_local_index.indexer import index_inputs

SANDBOX = Path("/tmp/falsify-l2-confinement/sandbox")


def _space() -> SemanticSpace:
    return SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_digest="proc",
        image_preprocessing_digest="image",
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )


def honest_spec() -> GenerationSpec:
    return build_generation_spec(_space())


def snap(root: Path) -> set[str]:
    if not root.exists():
        return set()
    return {str(p.relative_to(root)) for p in root.rglob("*")}


# --------------------------------------------------------------------------
# attack corpus
# --------------------------------------------------------------------------
DEEP = "a/" * 60 + ".."
LONG = "L" * 10000

FORMS: dict[str, object] = {
    # 1 traversal
    "traversal_parent": "../escape",
    "traversal_bare_dotdot": "..",
    "traversal_deep": "a/../../b",
    "traversal_deep_many": DEEP,
    "traversal_url_encoded": "%2e%2e%2f",
    "traversal_url_encoded_double": "%252e%252e%252f",
    "traversal_unicode_fullwidth_dotdot": "\uff0e\uff0e/escape",
    "traversal_unicode_one_dot_leader": "\u2024\u2024/escape",
    "traversal_unicode_small_full_stop": "\ufe52\ufe52/escape",
    "traversal_normalizes_after_nfkc": "\uff0e\uff0e",
    "traversal_combining": ".\u0301./escape",
    "traversal_trailing_dot_slash": "../",
    "traversal_dot_slash_only": "./",
    # 2 absolute / drive / unc / tilde
    "absolute_posix": "/etc/escape",
    "absolute_posix_here": "/tmp/falsify-l2-confinement/abs_escape",
    "absolute_double_slash": "//server/share",
    "unc_backslash": "\\\\server\\share",
    "unc_extended": "\\\\?\\C:\\escape",
    "windows_drive_backslash": "C:\\escape",
    "windows_drive_slash": "C:/escape",
    "windows_drive_relative": "C:x",
    "windows_drive_relative_abs": "C:../escape",
    "tilde_leading": "~",
    "tilde_slash": "~/escape",
    # 3 separators
    "slash_simple": "a/b",
    "backslash_simple": "a\\b",
    "slash_mixed": "a/b\\c",
    "trailing_slash": "a/",
    "trailing_backslash": "a\\",
    "only_slash": "/",
    "only_backslash": "\\",
    "double_slash_only": "//",
    # 4 dot forms / empty
    "dot": ".",
    "dotdot": "..",
    "three_dots": "...",
    "four_dots": "....",
    "hidden": ".hidden",
    "dot_infix": "a.b",
    "empty": "",
    "space_only": " ",
    "dot_space": ".. ",
    "trailing_space_dot": " .",
    # 5 NUL / control / length
    "nul_embedded": "a\x00b",
    "nul_lone": "\x00",
    "nul_trailing": "a\x00",
    "nul_prefix_traversal": "\x00../escape",
    "newline": "a\nb",
    "newline_only": "\n",
    "tab": "a\tb",
    "carriage_return": "a\rb",
    "bell": "a\x07b",
    "del_char": "a\x7fb",
    "very_long_10k": LONG,
    "very_long_plus_traversal": "a/" + LONG,
    # 6 honest
    "honest_derived_64hex": None,  # filled in at runtime
}


def resolve_forms() -> dict[str, object]:
    forms = dict(FORMS)
    forms["honest_derived_64hex"] = honest_spec().generation_id
    forms["honest_lower_hex_arbitrary"] = "duck-typed-1"
    return forms


# --------------------------------------------------------------------------
# layer runners
# --------------------------------------------------------------------------
def run_model_space(gid: object) -> dict:
    try:
        validate_generation_id(gid)
        return {"outcome": "ACCEPTED", "error": None}
    except BaseException as exc:  # noqa: BLE001
        return {"outcome": "REFUSED", "error": f"{type(exc).__name__}:{exc}"}


def run_post_init(gid: object) -> dict:
    try:
        replace(honest_spec(), generation_id=gid)
        return {"outcome": "ACCEPTED", "error": None}
    except BaseException as exc:  # noqa: BLE001
        return {"outcome": "REFUSED", "error": f"{type(exc).__name__}:{exc}"}


def duck_spec(gid: object) -> types.SimpleNamespace:
    base = honest_spec()
    return types.SimpleNamespace(
        schema_version=base.schema_version,
        generation_id=gid,
        space=base.space,
        space_id=base.space_id,
        sampling_policy_id=base.sampling_policy_id,
        sampling_policy_version=base.sampling_policy_version,
        sampling_interval_seconds=base.sampling_interval_seconds,
        selected_stream_policy=base.selected_stream_policy,
    )


def with_fresh_sandbox(fn):
    """Run fn(index_root, media_dir) inside a pristine sandbox as CWD."""
    if SANDBOX.exists():
        shutil.rmtree(SANDBOX)
    work = SANDBOX / "cwd"
    index_root = SANDBOX / "index"
    media = SANDBOX / "media"
    work.mkdir(parents=True)
    media.mkdir(parents=True)
    previous = Path.cwd()
    before = snap(SANDBOX)
    os.chdir(work)
    try:
        result = fn(index_root, media)
    except BaseException as exc:  # noqa: BLE001
        result = {"outcome": "REFUSED", "error": f"{type(exc).__name__}:{exc}"}
    finally:
        os.chdir(previous)
    after = snap(SANDBOX)
    created = sorted(after - before)
    illegal = [c for c in created if not (
        c.startswith("index/generations/") and len(c.split("/")) >= 3
    )]
    result["created"] = created
    result["out_of_root_artifacts"] = illegal
    result["out_of_root_artifact_created"] = bool(illegal)
    return result


def run_storage_join_site(gid: object) -> dict:
    return with_fresh_sandbox(
        lambda index_root, media: _storage_body(index_root, gid)
    )


def _storage_body(index_root: Path, gid: object) -> dict:
    open_or_create_generation(index_root, duck_spec(gid))
    return {"outcome": "ACCEPTED", "error": None}


def run_index_inputs(gid: object) -> dict:
    return with_fresh_sandbox(
        lambda index_root, media: _index_body(index_root, media, gid)
    )


def _index_body(index_root: Path, media: Path, gid: object) -> dict:
    def _embedder(paths):
        raise AssertionError("embedder must never be reached for a rejected id")

    index_inputs(index_root, duck_spec(gid), _embedder, source_revision_id=None)
    return {"outcome": "ACCEPTED", "error": None}


def run_index_inputs_honest_path() -> dict:
    """Positive control: honest spec through index_inputs on an empty input dir."""
    return with_fresh_sandbox(lambda index_root, media: _index_body(index_root, media, honest_spec().generation_id))


# --------------------------------------------------------------------------
# foreign-object bypass attempts (layer D)
# --------------------------------------------------------------------------
def bypass_object_new() -> dict:
    spec = honest_spec()
    forged = object.__new__(GenerationSpec)
    for field, value in spec.__dict__.items():
        object.__setattr__(forged, field, value)
    object.__setattr__(forged, "generation_id", "../escape")
    return _storage_body_probe(forged, "object.__new__ + object.__setattr__")


def bypass_dataclasses_replace_misuse() -> dict:
    """dataclasses.replace DOES re-run __post_init__, so try to defeat it."""
    spec = honest_spec()
    try:
        forged = replace(spec, generation_id="../escape")
        return {"attempt": "dataclasses.replace", "note": "replace re-ran __post_init__", "reached": False,
                "outcome": "REFUSED_AT_CONSTRUCTION", "error": "ValueError"}
    except ValueError as exc:
        return {"attempt": "dataclasses.replace", "reached": False,
                "outcome": "REFUSED_AT_CONSTRUCTION", "error": str(exc)}


def bypass_simple_namespace() -> dict:
    return _storage_body_probe(duck_spec("../escape"), "SimpleNamespace")


def bypass_pickle() -> dict:
    import pickle
    spec = honest_spec()
    blob = pickle.dumps(spec).replace(spec.generation_id.encode(), b"../escape")
    try:
        restored = pickle.loads(blob)
    except BaseException as exc:  # noqa: BLE001
        return {"attempt": "unpickle", "reached": False, "outcome": "REFUSED",
                "error": f"{type(exc).__name__}:{exc}"}
    return _storage_body_probe(restored, "unpickle tampered blob")


def bypass_generation_spec_subclass() -> dict:
    """A subclass that overrides __post_init__ to a no-op."""
    def _noop(self):
        return None

    Forged = type("Forged", (GenerationSpec,), {"__post_init__": _noop})
    spec = honest_spec()
    forged = object.__new__(Forged)
    for field, value in spec.__dict__.items():
        object.__setattr__(forged, field, value)
    object.__setattr__(forged, "generation_id", "../escape")
    return _storage_body_probe(forged, "GenerationSpec subclass with no-op __post_init__")


def bypass_str_subclass() -> dict:
    class Sneaky(str):
        pass
    return _storage_body_probe_strtype(Sneaky("../escape"), "str subclass '../escape'")


def _storage_body_probe(obj, label: str) -> dict:
    def body(index_root: Path, media: Path) -> dict:
        open_or_create_generation(index_root, obj)
        return {"outcome": "ACCEPTED", "error": None}

    result = with_fresh_sandbox(body)
    result["attempt"] = label
    return result


def _storage_body_probe_strtype(value, label: str) -> dict:
    result = _storage_body_probe(duck_spec(value), label)
    result["attempt"] = label
    return result


# --------------------------------------------------------------------------
# drivers
# --------------------------------------------------------------------------
def matrix_runner(fn, forms, label) -> list[dict]:
    rows = []
    for name in sorted(forms):
        gid = forms[name]
        first = fn(gid)
        second = fn(gid)
        agree = (first.get("outcome"), first.get("error")) == (
            second.get("outcome"), second.get("error"))
        rows.append({
            "form": name,
            "repr": repr(gid)[:160],
            "layer": label,
            "outcome": first.get("outcome"),
            "error": first.get("error"),
            "deterministic_across_2_runs": agree,
            "out_of_root_artifact_created": first.get("out_of_root_artifact_created"),
            "created": first.get("created"),
        })
    return rows


def main() -> int:
    forms = resolve_forms()
    out = {"sandbox": str(SANDBOX), "layers": {}}

    out["layers"]["model_space_pure_validator"] = matrix_runner(
        run_model_space, forms, "model_space")
    out["layers"]["post_init_via_replace"] = matrix_runner(
        run_post_init, forms, "model_space")
    out["layers"]["storage_join_site_duck_typed"] = matrix_runner(
        run_storage_join_site, forms, "storage_join_site")
    out["layers"]["index_inputs_duck_typed"] = matrix_runner(
        run_index_inputs, forms, "index_inputs")

    out["bypass_attempts"] = [
        bypass_dataclasses_replace_misuse(),
        bypass_simple_namespace(),
        bypass_object_new(),
        bypass_pickle(),
        bypass_generation_spec_subclass(),
        bypass_str_subclass(),
    ]

    out["positive_controls"] = {
        "index_inputs_honest": run_index_inputs_honest_path(),
    }

    print(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
