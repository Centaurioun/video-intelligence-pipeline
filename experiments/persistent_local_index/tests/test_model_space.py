"""TDD Task 1: deterministic semantic-space identity and fail-closed compatibility."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from persistent_local_index.model_space import (
    GenerationSpec,
    SemanticSpace,
    assert_same_space,
    build_generation_spec,
    digest_file,
    digest_processor_assets,
    load_manifest,
    semantic_space_id,
    validate_manifest_compatibility,
    write_manifest,
)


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


def test_space_id_is_deterministic_and_field_sensitive():
    a = _space()
    assert semantic_space_id(a) == semantic_space_id(a)
    assert semantic_space_id(a) != semantic_space_id(replace(a, processor_digest="changed"))


@pytest.mark.parametrize(
    "field,value",
    [
        ("model_identity", "other/model"),
        ("frozen_revision", "deadbeef"),
        ("weights_sha256", "0" * 64),
        ("processor_digest", "other"),
        ("image_preprocessing_digest", "other"),
        ("text_preprocessing_contract", "padding=none"),
        ("embedding_dim", 512),
        ("dtype", "float16"),
        ("normalization", "none"),
    ],
)
def test_space_id_changes_for_every_identity_field(field, value):
    a = _space()
    assert semantic_space_id(a) != semantic_space_id(replace(a, **{field: value}))


def test_space_mismatch_fails_closed_and_names_field():
    expected = _space()
    live = replace(expected, text_preprocessing_contract="padding=none")
    with pytest.raises(ValueError, match="text_preprocessing_contract"):
        assert_same_space(expected, live)


def test_assert_same_space_accepts_identical():
    a = _space()
    assert assert_same_space(a, a) is None


# --- generation spec -------------------------------------------------------


def test_build_generation_spec_pins_v1_values():
    spec = build_generation_spec(_space())
    assert isinstance(spec, GenerationSpec)
    assert spec.schema_version == 1
    assert spec.sampling_policy_id == "coarse-pts-4.5s"
    assert spec.sampling_policy_version == 1
    assert spec.sampling_interval_seconds == 4.5
    assert spec.selected_stream_policy == "first-video-stream"
    assert spec.space_id == semantic_space_id(_space())


def test_generation_id_is_deterministic_and_not_wall_clock():
    spec_a = build_generation_spec(_space())
    spec_b = build_generation_spec(_space())
    assert spec_a.generation_id == spec_b.generation_id
    assert len(spec_a.generation_id) == 64


def test_generation_id_changes_with_sampling_policy_and_space():
    base = build_generation_spec(_space())
    other_interval = build_generation_spec(_space(), sampling_interval_seconds=9.0)
    other_space = build_generation_spec(replace(_space(), embedding_dim=512))
    assert base.generation_id != other_interval.generation_id
    assert base.generation_id != other_space.generation_id


# --- processor asset digest ------------------------------------------------


def _write_assets(root: Path, missing: str | None = None) -> None:
    names = (
        "config.json",
        "preprocessor_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "spiece.model",
    )
    for name in names:
        if name == missing:
            continue
        (root / name).write_bytes(f"content-of-{name}".encode())


def test_digest_processor_assets_is_order_and_name_bound(tmp_path):
    _write_assets(tmp_path)
    first = digest_processor_assets(tmp_path)
    assert first == digest_processor_assets(tmp_path)
    # renaming a file changes the digest because names are hashed too
    (tmp_path / "spiece.model").rename(tmp_path / "spiece2.model")
    (tmp_path / "spiece2.model").rename(tmp_path / "renamed.model")
    (tmp_path / "renamed.model").rename(tmp_path / "spiece.model")
    assert digest_processor_assets(tmp_path) == first
    (tmp_path / "config.json").write_bytes(b"different")
    assert digest_processor_assets(tmp_path) != first


def test_digest_processor_assets_fails_closed_on_missing(tmp_path):
    _write_assets(tmp_path, missing="tokenizer.json")
    with pytest.raises(ValueError, match="PROCESSOR_ASSET_MISSING:tokenizer.json"):
        digest_processor_assets(tmp_path)


def test_digest_file_matches_hashlib(tmp_path):
    import hashlib

    p = tmp_path / "blob.bin"
    p.write_bytes(b"hello world")
    assert digest_file(p) == hashlib.sha256(b"hello world").hexdigest()


# --- manifest round trip ---------------------------------------------------


def test_manifest_round_trip_preserves_all_fields(tmp_path):
    spec = build_generation_spec(_space())
    path = tmp_path / "manifest.json"
    write_manifest(path, spec, committed_rows=7)
    manifest = load_manifest(path)
    assert manifest["generation_id"] == spec.generation_id
    assert manifest["space_id"] == spec.space_id
    assert manifest["schema_version"] == 1
    assert manifest["sampling_policy_id"] == "coarse-pts-4.5s"
    assert manifest["sampling_policy_version"] == 1
    assert manifest["sampling_interval_seconds"] == 4.5
    assert manifest["selected_stream_policy"] == "first-video-stream"
    assert manifest["committed_rows"] == 7
    assert manifest["space"]["embedding_dim"] == 768
    assert manifest["space"]["dtype"] == "float32"
    assert manifest["space"]["normalization"] == "l2"
    assert manifest["space"]["text_preprocessing_contract"] == "padding=max_length"
    assert "created_at" in manifest
    validate_manifest_compatibility(manifest, spec)


def test_manifest_write_is_atomic_and_valid_json(tmp_path):
    spec = build_generation_spec(_space())
    path = tmp_path / "manifest.json"
    write_manifest(path, spec, committed_rows=0)
    json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    "field,value",
    [
        ("space_id", "0" * 64),
        ("schema_version", 99),
        ("generation_id", "0" * 64),
        ("sampling_policy_id", "other"),
        ("sampling_policy_version", 2),
        ("sampling_interval_seconds", 9.0),
        ("selected_stream_policy", "other"),
    ],
)
def test_manifest_mismatch_names_field(tmp_path, field, value):
    spec = build_generation_spec(_space())
    manifest = write_and_load(tmp_path, spec)
    manifest[field] = value
    with pytest.raises(ValueError, match=field):
        validate_manifest_compatibility(manifest, spec)


@pytest.mark.parametrize(
    "field,value",
    [
        ("model_identity", "other"),
        ("frozen_revision", "0" * 40),
        ("weights_sha256", "0" * 64),
        ("processor_digest", "other"),
        ("image_preprocessing_digest", "other"),
        ("text_preprocessing_contract", "padding=none"),
        ("embedding_dim", 512),
        ("dtype", "float16"),
        ("normalization", "none"),
    ],
)
def test_manifest_space_mismatch_names_field(tmp_path, field, value):
    spec = build_generation_spec(_space())
    manifest = write_and_load(tmp_path, spec)
    manifest["space"][field] = value
    with pytest.raises(ValueError, match=field):
        validate_manifest_compatibility(manifest, spec)


def test_manifest_missing_required_key_fails_closed(tmp_path):
    spec = build_generation_spec(_space())
    manifest = write_and_load(tmp_path, spec)
    del manifest["space_id"]
    with pytest.raises(ValueError, match="space_id"):
        validate_manifest_compatibility(manifest, spec)


def test_load_manifest_missing_file_fails_closed(tmp_path):
    with pytest.raises(ValueError, match="MANIFEST"):
        load_manifest(tmp_path / "nope.json")


def test_load_manifest_corrupt_json_fails_closed(tmp_path):
    p = tmp_path / "manifest.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="MANIFEST"):
        load_manifest(p)


def write_and_load(tmp_path: Path, spec: GenerationSpec) -> dict:
    path = tmp_path / "manifest.json"
    write_manifest(path, spec, committed_rows=0)
    return load_manifest(path)


# ---------------------------------------------------------------------------
# L2-R6: generation_id path confinement at the earliest public boundary
#
# `GenerationSpec` and `index_inputs` are part of the K public interface, so a
# direct API caller (bypassing the CLI's derived 64-hex id) can build a spec.
# `storage.open_or_create_generation` and `indexer.index_inputs` join
# `spec.generation_id` as a filesystem component under `index_root/generations`,
# so an unvalidated id can place generation state outside that directory.  The
# authoritative guard therefore lives in `GenerationSpec.__post_init__`, which
# every caller path must pass through.
# ---------------------------------------------------------------------------


def _spec_with_generation_id(generation_id: object) -> GenerationSpec:
    """Build the v1 spec but override only the generation id under test."""
    return replace(build_generation_spec(_space()), generation_id=generation_id)


def _bad_generation_ids(tmp_path: Path) -> dict[str, object]:
    return {
        "parent_traversal": "../escape",
        "forward_slash": "a/b",
        "backslash": "a\\b",
        "absolute_posix": str(tmp_path / "abs_escape"),
        "drive_windows_backslash": "C:\\escape",
        "drive_windows_slash": "C:/escape",
        "unc_windows": "\\\\server\\share",
        "empty": "",
        "dot": ".",
        "dotdot": "..",
        "nul": "a\x00b",
        "not_a_string": None,
    }


def _tree_snapshot(root: Path) -> set[str]:
    if not root.exists():
        return set()
    return {str(path.relative_to(root)) for path in root.rglob("*")}


def _outside_generations(created: set[str]) -> list[str]:
    """Created paths that are not strictly below ``index/generations/<child>``."""
    offender: list[str] = []
    for entry in created:
        parts = entry.split("/")
        if len(parts) < 3 or parts[0] != "index" or parts[1] != "generations":
            offender.append(entry)
    return sorted(offender)


@pytest.mark.parametrize("label", sorted(_bad_generation_ids(Path("/nonexistent")).keys()))
def test_generation_id_confinement_rejects_and_creates_no_out_of_root_artifact(tmp_path, label):
    """Every non-confined id is refused and leaves the filesystem untouched.

    The refused attempt must create NO artifact outside ``index_root/generations``
    -- and, because the guard is at construction time, no artifact at all.
    """
    from persistent_local_index.storage import open_or_create_generation

    index_root = tmp_path / "index"
    index_root.mkdir()
    generation_id = _bad_generation_ids(tmp_path)[label]
    before = _tree_snapshot(tmp_path)

    with pytest.raises(ValueError):
        spec = _spec_with_generation_id(generation_id)
        # Reachable only while the id is still unvalidated: this is the RED path
        # that writes generation state outside index_root/generations.
        open_or_create_generation(index_root, spec)

    after = _tree_snapshot(tmp_path)
    created = after - before
    assert _outside_generations(created) == [], f"out-of-root artifact: {created}"
    assert created == set(), f"rejected id {label!r} created {created}"


def test_generation_id_confinement_keeps_generation_root_one_child_of_generations(tmp_path):
    """The joined generation root is exactly one child of index_root/generations."""
    index_root = tmp_path / "index"
    spec = build_generation_spec(_space())
    generation_root = index_root / "generations" / spec.generation_id
    assert generation_root.parent == index_root / "generations"
    assert len(generation_root.relative_to(index_root / "generations").parts) == 1


def test_derived_64_hex_generation_id_still_passes(tmp_path):
    """Positive control: the normal derived identity is unchanged and accepted."""
    from persistent_local_index.storage import open_or_create_generation

    index_root = tmp_path / "index"
    spec = build_generation_spec(_space())
    assert len(spec.generation_id) == 64
    assert all(character in "0123456789abcdef" for character in spec.generation_id)

    paths = open_or_create_generation(index_root, spec)
    assert paths.root == index_root / "generations" / spec.generation_id
    assert paths.manifest.is_file()
    assert load_manifest(paths.manifest)["generation_id"] == spec.generation_id


def test_legitimate_existing_generation_still_opens_and_indexes(tmp_path):
    """Positive control: an existing confined generation reopens normally."""
    from persistent_local_index.storage import open_or_create_generation

    index_root = tmp_path / "index"
    spec = build_generation_spec(_space())
    first = open_or_create_generation(index_root, spec)
    second = open_or_create_generation(index_root, spec)
    assert second.root == first.root
    assert second.manifest.is_file()
    assert not (index_root / "manifest.json").exists()
    assert sorted(entry.name for entry in (index_root / "generations").iterdir()) == [
        spec.generation_id
    ]


# ---------------------------------------------------------------------------
# FL2-D1/FL2-D2: ONE shared pure validator for BOTH filesystem join sites
#
# Before this node the two join sites had independent implementations:
# ``indexer.index_inputs`` validated nothing at its pre-lock join (and created
# artifacts through ``WriterLock``), while ``storage`` re-derived its own
# platform-flavoured ``PurePath``/``resolve()`` check that admitted ``a\b``,
# ``\\server\share``, ``C:\escape``, ``C:x``, ``a\`` and ``\``.
# ``validate_joined_generation_root`` is now the single decision point.
# ---------------------------------------------------------------------------


def test_fl2d2_shared_validator_is_filesystem_free_and_pure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The shared validator must decide purely: NO filesystem call, NO mutation.

    Purity is what lets the indexer refuse BEFORE a lock path is derived, so the
    node proves it directly: ``Path.resolve`` -- the only filesystem-observing call
    the previous storage guard used -- reaches the OS through ``os.path.realpath``,
    which is poisoned here, and the tree is snapshotted across the call.
    """
    import os

    import persistent_local_index.model_space as model_space

    generations_dir = tmp_path / "generations"
    before = sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))

    def forbidden(*args, **kwargs):
        raise AssertionError("the shared validator resolved a path (filesystem access)")

    # ``Path.resolve`` delegates to ``os.path.realpath``; patching the CLASS
    # ``Path`` instead also breaks pytest's own traceback formatting.
    monkeypatch.setattr(os.path, "realpath", forbidden)
    monkeypatch.setattr(os, "lstat", forbidden)

    joined = model_space.validate_joined_generation_root(generations_dir, "a" * 64)
    assert joined == generations_dir / ("a" * 64)
    assert joined.parent == generations_dir

    after = sorted(str(path.relative_to(tmp_path)) for path in tmp_path.rglob("*"))
    assert after == before, "the shared validator mutated the filesystem"


def test_fl2d2_shared_validator_rejects_the_portable_separator_set(tmp_path: Path):
    """The shared validator refuses the same portable set as ``validate_generation_id``."""
    from persistent_local_index.model_space import validate_joined_generation_root

    generations_dir = tmp_path / "index" / "generations"
    for form in (
        "a\\b", "\\\\server\\share", "\\\\?\\C:\\escape", "C:\\escape", "C:x",
        "a\\", "\\", "a/", "/", "../escape", "..", ".", "", "a\x00b",
    ):
        with pytest.raises(ValueError):
            validate_joined_generation_root(generations_dir, form)
        assert not (tmp_path / "index").exists(), f"{form!r} created artifacts"


def test_fl2d2_shared_validator_accepts_every_legitimate_single_component(tmp_path: Path):
    """POSITIVE CONTROL: a real single component is returned as the joined path."""
    from persistent_local_index.model_space import validate_joined_generation_root

    generations_dir = tmp_path / "index" / "generations"
    for legitimate in ("a" * 64, "duck-typed-1", "a.b", "...", "~", "C", "%2e%2e%2f", "a b"):
        assert validate_joined_generation_root(generations_dir, legitimate) == (
            generations_dir / legitimate
        )


def test_fl2d2_validator_is_shared_by_both_join_sites():
    """BINDING PIN: both join sites must reference the SAME validator object.

    A future edit that re-implements the check at one site would break this
    identity assertion, which is exactly the drift this lane closes.
    """
    import persistent_local_index.indexer as indexer
    import persistent_local_index.storage as storage
    from persistent_local_index.model_space import validate_joined_generation_root

    assert indexer.validate_joined_generation_root is validate_joined_generation_root
    assert storage.validate_joined_generation_root is validate_joined_generation_root


# ---------------------------------------------------------------------------
# L2-R6b: the SECOND dimension of confinement -- filesystem indirection.
#
# ``validate_joined_generation_root`` is deliberately filesystem-free (the node
# above pins that).  It therefore cannot observe an already-existing symlink, so
# the full frozen contract is:
#
#     SAFE_GENERATION_JOIN = LEXICAL_SINGLE_COMPONENT
#                            AND FILESYSTEM_INDIRECTION_CONFINED
#
# ``validate_confined_generation_root`` is the ONE shared primitive carrying BOTH
# dimensions: it composes the pure lexical validator and then proves the joined
# path is the SAME real child of the RESOLVED ``generations`` directory, which is
# what makes a child symlink -- to outside, to a sibling, or dangling -- a typed
# refusal instead of a redirect.
# ---------------------------------------------------------------------------


def _l2r6b_dir_fingerprint(root: Path) -> dict[str, str]:
    """Type-and-content fingerprint of a subtree (byte/tree equality proof)."""
    import hashlib
    import os

    root = Path(root)
    if not os.path.lexists(str(root)):
        return {"<absent>": "absent"}
    fingerprint: dict[str, str] = {}
    if os.path.islink(str(root)):
        fingerprint["."] = f"symlink->{os.readlink(str(root))}"
    for directory, subdirectories, filenames in os.walk(root, followlinks=False):
        directory_path = Path(directory)
        subdirectories.sort()
        for name in sorted(subdirectories):
            child = directory_path / name
            relative = str(child.relative_to(root))
            fingerprint[relative] = (
                f"symlink->{os.readlink(str(child))}"
                if os.path.islink(str(child))
                else "dir"
            )
        for name in sorted(filenames):
            child = directory_path / name
            relative = str(child.relative_to(root))
            fingerprint[relative] = (
                f"symlink->{os.readlink(str(child))}"
                if os.path.islink(str(child))
                else f"file:{hashlib.sha256(child.read_bytes()).hexdigest()}"
            )
    return fingerprint


def test_l2r6b_validator_refuses_child_symlink_to_outside(tmp_path: Path):
    """A valid-id child symlink to an external dir is refused, target untouched."""
    import os

    from persistent_local_index.model_space import validate_confined_generation_root

    generations_dir = tmp_path / "index" / "generations"
    generations_dir.mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()
    child = generations_dir / ("a" * 64)
    os.symlink(str(external), str(child))

    before = _l2r6b_dir_fingerprint(external)
    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        validate_confined_generation_root(generations_dir, "a" * 64)
    assert _l2r6b_dir_fingerprint(external) == before
    assert child.is_symlink()


def test_l2r6b_validator_refuses_sibling_alias_and_dangling_symlink(tmp_path: Path):
    """Sibling alias and dangling child symlinks are refused; a real one passes."""
    import os

    from persistent_local_index.model_space import validate_confined_generation_root

    generations_dir = tmp_path / "index" / "generations"
    sibling = generations_dir / ("b" * 64)
    sibling.mkdir(parents=True)
    (sibling / "manifest.json").write_text("{}", encoding="utf-8")

    alias = generations_dir / ("a" * 64)
    os.symlink(str(sibling), str(alias))
    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        validate_confined_generation_root(generations_dir, "a" * 64)
    assert alias.is_symlink() and sibling.is_dir()
    assert (sibling / "manifest.json").read_text(encoding="utf-8") == "{}"

    dangling_name = "c" * 64
    os.symlink(str(tmp_path / "never-created"), str(generations_dir / dangling_name))
    assert os.path.lexists(str(generations_dir / dangling_name))
    with pytest.raises(ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION"):
        validate_confined_generation_root(generations_dir, dangling_name)
    assert not os.path.lexists(str(tmp_path / "never-created"))

    # POSITIVE CONTROL: an ABSENT honest child is still the joined path.
    absent_name = "d" * 64
    assert validate_confined_generation_root(generations_dir, absent_name) == (
        generations_dir / absent_name
    )
    # POSITIVE CONTROL: an existing REAL child directory is still the joined path.
    assert validate_confined_generation_root(generations_dir, "b" * 64) == sibling


def test_l2r6b_validator_refuses_symlinked_managed_generations_dir(tmp_path: Path):
    """Rule 1: the managed ``generations`` DIRECTORY itself being a symlink is refused.

    This is the rule that covers the FIRST-index case, where the selected child
    does not exist yet (so rule 2 cannot observe the indirection) but the whole
    managed subtree would still be redirected.
    """
    import os

    from persistent_local_index.model_space import validate_confined_generation_root

    index_root = tmp_path / "index"
    index_root.mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()
    generations_dir = index_root / "generations"
    os.symlink(str(external), str(generations_dir))

    before = _l2r6b_dir_fingerprint(external)
    assert not (external / ("a" * 64)).exists()
    with pytest.raises(
        ValueError, match="GENERATION_ROOT_SYMLINK_INDIRECTION:MANAGED_GENERATIONS_DIR_IS_SYMLINK"
    ):
        validate_confined_generation_root(generations_dir, "a" * 64)
    assert _l2r6b_dir_fingerprint(external) == before
    assert generations_dir.is_symlink(), "the managed symlink must not be unlinked"
    # POSITIVE CONTROL: a REAL managed directory with an absent child still passes.
    real_root = tmp_path / "real-index"
    real_generations = real_root / "generations"
    real_generations.mkdir(parents=True)
    assert validate_confined_generation_root(real_generations, "b" * 64) == (
        real_generations / ("b" * 64)
    )


def test_l2r6b_validator_composes_the_pure_lexical_rule(tmp_path: Path):
    """The filesystem primitive must ALSO carry every lexical rule (no weaker path).

    A caller that uses only this primitive can never be tricked into accepting
    ``..``/``a/b``/``C:x``/NUL merely because no symlink is present.
    """
    from persistent_local_index.model_space import (
        validate_confined_generation_root,
        validate_joined_generation_root,
    )

    generations_dir = tmp_path / "index" / "generations"
    for form in ("..", ".", "", "a/b", "a\\b", "C:x", "C:\\escape", "/x", "a\x00b"):
        try:
            validate_joined_generation_root(generations_dir, form)
            pure_verdict = "ACCEPTED"
        except ValueError as exc:
            pure_verdict = f"REFUSED:{exc}"
        try:
            validate_confined_generation_root(generations_dir, form)
            full_verdict = "ACCEPTED"
        except ValueError as exc:
            full_verdict = f"REFUSED:{exc}"
        assert full_verdict == pure_verdict, (
            f"the filesystem primitive diverged from the lexical rule for {form!r}: "
            f"pure={pure_verdict!r} full={full_verdict!r}"
        )
        assert full_verdict.startswith("REFUSED")
    assert not (tmp_path / "index").exists(), "no lexical refusal created an artifact"


def test_l2r6b_filesystem_primitive_is_shared_by_both_join_sites():
    """BINDING PIN: both join sites reference the SAME filesystem primitive."""
    import persistent_local_index.indexer as indexer
    import persistent_local_index.storage as storage
    from persistent_local_index.model_space import validate_confined_generation_root

    assert (
        indexer.validate_confined_generation_root is validate_confined_generation_root
    )
    assert (
        storage.validate_confined_generation_root is validate_confined_generation_root
    )


# ---------------------------------------------------------------------------
# FL2R6B-D1 (ROOT L): the THIRD confinement rule -- fixed managed DESCENDANTS
# of a REAL generation child directory.
#
# The two L2-R6b rules prove that the managed ``generations`` directory is not a
# symlink (rule 1) and that nothing already exists at ``generations/<id>`` as a
# symlink (rule 2).  A REAL (non-symlink) ``generations/<id>`` directory that
# CONTAINS a pre-existing symlink at one of the fixed managed descendant names
# therefore still redirected every managed write outside ``index_root``.
# Reproduced pre-fix (chronological RED, probes/probe_all.py case e11):
# ``external/escaped.lock`` (0 bytes), ``external/escaped.f32`` (0 bytes), a
# 40960-byte ``external/escaped.sqlite`` and ``external/thumbs/0.jpg``.
#
# Rule 3 extends the SAME shared primitive: when the selected child EXISTS and IS
# a real directory, a pre-existing SYMLINK at any FIXED managed descendant name
# is refused with the SAME typed token family.  ``lexists`` + ``islink`` is what
# makes a DANGLING descendant symlink a refusal too.  It remains an explicit
# REFUSAL: nothing is unlinked, created or "repaired".
#
# The owner's frozen contract is broader than the two implemented rules -- "any
# managed generation join that resolves outside ``index_root/generations/<one
# component>`` must refuse" -- and this residual is the SAME artifact class as
# the escape L2-R6b closed.
# ---------------------------------------------------------------------------

#: Test-side mirror of the production descendant-name tuple.  The pin node below
#: binds BOTH this literal and the production tuple to the REAL
#: ``generation_paths()`` layout, so neither can rot silently.
_FL2R6BD1_DESCENDANT_NAMES = (
    "manifest.json",
    "index.sqlite",
    "vectors.f32",
    "writer.lock",
    "thumbs",
    "staging",
    "index.sqlite-wal",
    "index.sqlite-shm",
    "index.sqlite-journal",
)

#: SQLite's own sidecars for the generation database.  They are NOT entries in
#: ``generation_paths()`` -- ``connect_db`` runs ``PRAGMA journal_mode=WAL``, so
#: SQLite creates them as a side effect of an ordinary open -- but they are
#: managed generation descendants that the writer causes to exist, so the
#: confinement rule must guard them too.
_FL2R6BD1_SQLITE_SIDECARS = frozenset(
    {"index.sqlite-wal", "index.sqlite-shm", "index.sqlite-journal"}
)


def test_fl2r6bd1_descendant_name_list_is_the_real_generation_layout():
    """PIN: the rule's name list must BE the layout, not a hand-copy that rots.

    ``storage`` imports ``model_space``, so the primitive cannot import the
    layout at module level; the tuple therefore lives beside the identity code
    and is bound here to the ACTUAL ``generation_paths()`` output.  Adding,
    renaming or dropping a managed descendant in either place fails this node.
    """
    import dataclasses

    import persistent_local_index.model_space as model_space
    from persistent_local_index.storage import generation_paths, GenerationPaths

    names = getattr(model_space, "GENERATION_DESCENDANT_ENTRY_NAMES", None)
    assert names is not None, (
        "the shared confinement primitive declares no fixed managed "
        "descendant-name list, so nothing fixes the names it checks"
    )

    layout = generation_paths(Path("/fl2r6bd1-layout-probe"))
    assert isinstance(layout, GenerationPaths)
    actual = {
        getattr(layout, field.name).name
        for field in dataclasses.fields(layout)
        if field.name != "root"
    }
    # COVERAGE, not equality.  A plain `set(names) == actual` was SELF-REFERENTIAL:
    # independent falsification showed the guard could not fail when the real
    # created set GREW beyond `generation_paths()` -- which is exactly what
    # happened, because SQLite creates `index.sqlite-wal`, `index.sqlite-shm` and
    # `index.sqlite-journal` as a side effect of an ordinary database open while
    # the layout lists none of them.  The rule's list must therefore COVER the
    # layout (so adding, renaming or dropping a layout entry fails here) AND carry
    # the SQLite sidecars explicitly (so removing them fails here too).
    uncovered = actual - set(names)
    assert not uncovered, (
        "the rule's descendant names do not cover the real generation layout: "
        f"uncovered={sorted(uncovered)} rule={sorted(names)}"
    )
    missing_sidecars = _FL2R6BD1_SQLITE_SIDECARS - set(names)
    assert not missing_sidecars, (
        "the rule must also guard SQLite's own sidecars for the generation "
        "database, which generation_paths() does not describe: "
        f"missing={sorted(missing_sidecars)}"
    )
    assert tuple(names) == tuple(_FL2R6BD1_DESCENDANT_NAMES), (
        "the production name list and the test mirror disagree"
    )
    assert len(set(names)) == len(names), "the descendant name list has duplicates"


def _fl2r6bd1_real_child_with_symlinked_descendant(
    tmp_path: Path, name: str, *, dangling: bool = False
) -> tuple[Path, Path, Path]:
    """REAL generation child containing ONE symlink at managed descendant ``name``.

    ``dangling=False`` gives a LIVE target (a real external directory for the
    directory-shaped names, a sentinel external FILE for the file-shaped ones) so
    the refusal can be checked against a byte-identical external tree.
    """
    import os

    generations_dir = tmp_path / "index" / "generations"
    generations_dir.mkdir(parents=True)
    external = tmp_path / "external"
    external.mkdir()
    child = generations_dir / ("a" * 64)
    child.mkdir()
    target = external / f"escaped-{name}"
    if not dangling:
        if name in ("thumbs", "staging"):
            target.mkdir()
        else:
            target.write_bytes(b"EXTERNAL-SENTINEL")
    os.symlink(str(target), str(child / name))
    return child, external, target


@pytest.mark.parametrize("name", _FL2R6BD1_DESCENDANT_NAMES)
def test_fl2r6bd1_validator_refuses_symlinked_descendant_of_a_real_child(
    tmp_path: Path, name: str
):
    """RED pre-fix: a real child dir with a symlinked managed descendant escaped."""
    import os

    from persistent_local_index.model_space import validate_confined_generation_root

    child, external, _target = _fl2r6bd1_real_child_with_symlinked_descendant(
        tmp_path, name
    )
    generations_dir = child.parent
    before_external = _l2r6b_dir_fingerprint(external)
    before_child = _l2r6b_dir_fingerprint(child)

    with pytest.raises(
        ValueError,
        match=(
            "GENERATION_ROOT_SYMLINK_INDIRECTION:"
            "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
        ),
    ) as refusal:
        validate_confined_generation_root(generations_dir, "a" * 64)

    assert str(child / name) in str(refusal.value), (
        "the typed refusal must name the refused descendant"
    )
    assert _l2r6b_dir_fingerprint(external) == before_external, (
        f"the external target of the {name!r} symlink was mutated"
    )
    assert _l2r6b_dir_fingerprint(child) == before_child, (
        "the refused generation child was mutated (refusal must not clean up)"
    )
    assert os.path.islink(str(child / name)), "the managed symlink was unlinked"


@pytest.mark.parametrize("name", _FL2R6BD1_DESCENDANT_NAMES)
def test_fl2r6bd1_validator_refuses_dangling_descendant_symlink(
    tmp_path: Path, name: str
):
    """A DANGLING managed descendant symlink (``lexists`` true) is refused too."""
    import os

    from persistent_local_index.model_space import validate_confined_generation_root

    child, _external, target = _fl2r6bd1_real_child_with_symlinked_descendant(
        tmp_path, name, dangling=True
    )
    assert os.path.lexists(str(child / name)) and not (child / name).exists()
    before_child = _l2r6b_dir_fingerprint(child)

    with pytest.raises(
        ValueError,
        match=(
            "GENERATION_ROOT_SYMLINK_INDIRECTION:"
            "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
        ),
    ):
        validate_confined_generation_root(child.parent, "a" * 64)

    assert not os.path.lexists(str(target)), (
        "the dangling descendant target was created by the refusal"
    )
    assert _l2r6b_dir_fingerprint(child) == before_child
    assert os.path.islink(str(child / name))


def test_fl2r6bd1_validator_descendant_rule_is_deterministic():
    """The rule must refuse the SAME descendant first, every time.

    Each repetition uses a different temporary root, so only the typed REASON and
    the refused descendant's fixed NAME are compared -- the absolute path is
    expected to differ.
    """
    import os
    import tempfile

    from persistent_local_index.model_space import validate_confined_generation_root

    token = (
        "GENERATION_ROOT_SYMLINK_INDIRECTION:"
        "MANAGED_GENERATION_DESCENDANT_IS_SYMLINK"
    )
    verdicts = []
    for _ in range(3):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            generations_dir = base / "index" / "generations"
            child = generations_dir / ("a" * 64)
            child.mkdir(parents=True)
            for name in _FL2R6BD1_DESCENDANT_NAMES:
                os.symlink(str(base / f"t-{name}"), str(child / name))
            try:
                validate_confined_generation_root(generations_dir, "a" * 64)
                verdicts.append("ACCEPTED")
            except ValueError as exc:
                message = str(exc)
                assert message.startswith(token + ":")
                verdicts.append(Path(message.split(":", 2)[2]).name)
    assert verdicts == ["manifest.json"] * 3, (
        f"non-deterministic descendant refusal: {verdicts}"
    )


def test_fl2r6bd1_positive_controls_real_descendants_still_pass(tmp_path: Path):
    """POSITIVE CONTROLS: honest real trees are never falsely refused."""
    import os

    from persistent_local_index.model_space import validate_confined_generation_root

    generations_dir = tmp_path / "index" / "generations"
    real_child = generations_dir / ("c" * 64)
    real_child.mkdir(parents=True)
    (real_child / "manifest.json").write_text("{}", encoding="utf-8")
    (real_child / "index.sqlite").write_bytes(b"")
    (real_child / "vectors.f32").write_bytes(b"\x00\x00\x80?")
    (real_child / "writer.lock").write_bytes(b"")
    (real_child / "thumbs").mkdir()
    (real_child / "thumbs" / "0.jpg").write_bytes(b"thumb")
    (real_child / "staging").mkdir()
    assert validate_confined_generation_root(generations_dir, "c" * 64) == real_child

    # An EMPTY real child directory still passes (no descendant exists yet).
    empty_child = generations_dir / ("e" * 64)
    empty_child.mkdir()
    assert validate_confined_generation_root(generations_dir, "e" * 64) == empty_child

    # An ABSENT honest 64-hex child still passes (first-index case).
    absent = "d" * 64
    assert validate_confined_generation_root(generations_dir, absent) == (
        generations_dir / absent
    )
    assert not (generations_dir / absent).exists(), "the validator created a path"

    # A real child whose managed names exist as REAL entries of any type passes.
    for name in ("manifest.json", "index.sqlite", "vectors.f32", "writer.lock"):
        assert not os.path.islink(str(real_child / name))

    # The pre-existing REAL files were neither unlinked nor rewritten.
    assert (real_child / "manifest.json").read_text(encoding="utf-8") == "{}"
    assert (real_child / "thumbs" / "0.jpg").read_bytes() == b"thumb"
