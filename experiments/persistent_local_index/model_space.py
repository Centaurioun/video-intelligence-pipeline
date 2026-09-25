"""Deterministic semantic-space and generation identity for the persistent index.

Authority: `docs/superpowers/specs/2026-09-15-persistent-local-semantic-index-design.md`
(approved design), sections 6 and 19.  A generation is immutable with respect to
its semantic embedding space and sampling policy; any change to either requires a
new generation.  Identity is derived, never wall-clock based, so two independent
builds of the same frozen assets agree.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Mapping

# --------------------------------------------------------------------------
# v1 fixed policy values (approved design section 19 / plan Task 1)
# --------------------------------------------------------------------------

SCHEMA_VERSION = 1
SAMPLING_POLICY_ID = "coarse-pts-4.5s"
SAMPLING_POLICY_VERSION = 1
SAMPLING_INTERVAL_SECONDS = 4.5
SELECTED_STREAM_POLICY = "first-video-stream"

#: Exact SigLIP text-preprocessing contract proven by the preserved spike.
#: `padding="max_length"` is the trained contract; omitting it caused 7/7 MISS.
TEXT_PREPROCESSING_CONTRACT = "padding=max_length"

EMBEDDING_DIM = 768
EMBEDDING_DTYPE = "float32"
VECTOR_NORMALIZATION = "l2"

#: Required local processor/config assets whose identity participates in the
#: processor digest.  Hashed in lexical filename order, name plus content.
PROCESSOR_ASSETS: tuple[str, ...] = (
    "config.json",
    "preprocessor_config.json",
    "tokenizer.json",
    "tokenizer_config.json",
    "special_tokens_map.json",
    "spiece.model",
)

MANIFEST_SCHEMA_PATH = "manifest.json"


@dataclass(frozen=True)
class SemanticSpace:
    """Immutable identity of the embedding space a generation was built in."""

    model_identity: str
    frozen_revision: str
    weights_sha256: str
    processor_digest: str
    image_preprocessing_digest: str
    text_preprocessing_contract: str
    embedding_dim: int
    dtype: str
    normalization: str


@dataclass(frozen=True)
class GenerationSpec:
    """Immutable generation identity: semantic space plus sampling policy.

    ``generation_id`` is validated as a single confined path component in
    ``__post_init__``; see ``validate_generation_id``.
    """

    schema_version: int
    generation_id: str
    space: SemanticSpace
    space_id: str
    sampling_policy_id: str
    sampling_policy_version: int
    sampling_interval_seconds: float
    selected_stream_policy: str

    def __post_init__(self) -> None:
        # Earliest possible boundary: ``storage.open_or_create_generation`` and
        # ``indexer.index_inputs`` join ``generation_id`` as a filesystem
        # component under ``index_root/generations``, so every direct public-API
        # caller -- not just the CLI, which happens to derive a 64-hex id -- must
        # be unable to escape that directory.  Validating here protects callers
        # that never touch storage.py at all.
        validate_generation_id(self.generation_id)


def validate_generation_id(generation_id: object) -> str:
    """Fail closed unless ``generation_id`` is exactly one confined path component.

    Confinement contract (portable across POSIX and Windows-like inputs):

    * a ``str``, non-empty, no NUL;
    * not ``.`` and not ``..``;
    * no ``/`` and no ``\\`` (so no multi-component or UNC-shaped value);
    * not absolute, and not drive-relative, under either POSIX or Windows
      path semantics (``/x``, ``C:\\x``, ``C:/x``, ``C:x``, ``\\\\server\\share``);
    * consequently ``Path(index_root) / "generations" / generation_id`` stays
      exactly one child of ``index_root/generations``.

    This is a pure confinement guard, not a scientific identity format: a
    derived 64-hex generation id passes unchanged.
    """
    if not isinstance(generation_id, str):
        raise ValueError(
            f"GENERATION_ID_NOT_A_STRING:{type(generation_id).__name__}"
        )
    if generation_id == "":
        raise ValueError("GENERATION_ID_EMPTY")
    if "\x00" in generation_id:
        raise ValueError("GENERATION_ID_CONTAINS_NUL")
    if generation_id in (".", ".."):
        raise ValueError(f"GENERATION_ID_NOT_A_PATH_COMPONENT:{generation_id}")
    if "/" in generation_id or "\\" in generation_id:
        raise ValueError(
            f"GENERATION_ID_CONTAINS_PATH_SEPARATOR:{generation_id}"
        )
    if (
        PurePosixPath(generation_id).is_absolute()
        or PureWindowsPath(generation_id).is_absolute()
        or PureWindowsPath(generation_id).drive
    ):
        raise ValueError(f"GENERATION_ID_ABSOLUTE:{generation_id}")
    if PurePosixPath(generation_id).name != generation_id:
        raise ValueError(f"GENERATION_ID_NOT_A_PATH_COMPONENT:{generation_id}")
    return generation_id


def validate_joined_generation_root(
    generations_dir: Path, generation_id: object
) -> Path:
    """Return ``generations_dir / generation_id`` iff that join is EXACTLY one child.

    THE single shared confinement validator.  ``indexer.index_inputs`` (before it
    derives a writer-lock path or acquires any lock) and
    ``storage.open_or_create_generation`` (defense in depth, before any ``mkdir``)
    both call this function, so the two join sites cannot drift apart.

    Pure, dependency-free and filesystem-free: it performs no ``mkdir``, no
    ``stat`` and no ``resolve``, so it can refuse an escaping id before any
    artifact exists, and it cannot be fooled by what is already on disk.  It
    composes the string-level :func:`validate_generation_id` contract -- which is
    what rejects ``.``/``..``, NUL, ``/``, ``\\``, ``C:x``, ``C:\\escape``,
    ``C:/escape``, ``\\\\server\\share``, ``a/`` and a lone ``/`` or ``\\`` -- with
    a PATH-level check that the join added exactly one component and changed the
    parent not at all.  The path-level check is what makes the confinement
    independent of the string rules: it is evaluated with both POSIX and Windows
    path flavours AND with the host's concrete :class:`Path`, so a component that
    is one literal filename on POSIX but a separator, a drive or an absolute root
    on Windows cannot pass.

    Raises ``ValueError`` with the ``GENERATION_ID_*`` token from
    :func:`validate_generation_id` or with
    ``GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:<joined>``.
    """
    validate_generation_id(generation_id)
    base_dir = Path(generations_dir)
    joined = base_dir / generation_id
    if joined.parent != base_dir:
        raise ValueError(f"GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:{joined}")
    for flavour in (PurePosixPath, PureWindowsPath):
        if flavour(str(base_dir), str(generation_id)).parent != flavour(str(base_dir)):
            raise ValueError(f"GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:{joined}")
    if len(joined.parts) != len(base_dir.parts) + 1:
        raise ValueError(f"GENERATION_ROOT_ESCAPES_GENERATIONS_DIR:{joined}")
    return joined


#: Typed refusal token for the filesystem-indirection dimension of confinement.
#: Stable and deterministic so callers, tests and reviews can match on it without
#: parsing a platform errno or a Python-internal message.
SYMLINK_INDIRECTION_REFUSAL = "GENERATION_ROOT_SYMLINK_INDIRECTION"

#: The FIXED managed entry names directly beneath ONE generation directory.
#:
#: These are the names the writer actually joins inside ``generations/<id>``: the
#: ``GenerationPaths`` layout in ``persistent_local_index.storage``
#: (``generation_paths``) maps exactly these six names -- ``manifest.json``,
#: ``index.sqlite``, ``vectors.f32``, ``writer.lock``, ``thumbs``, ``staging``.
#: ``storage`` imports THIS module, so the names cannot be imported from the
#: layout here without an import cycle; they are therefore declared beside the
#: confinement primitive and PINNED to the real ``generation_paths()`` output by
#: ``tests/test_model_space.py::test_fl2r6bd1_descendant_name_list_is_the_real_generation_layout``
#: (and mirrored by a coverage guard in ``tests/test_storage.py``), so adding,
#: renaming or dropping a managed descendant in either place fails a test rather
#: than silently un-guarding a managed path.
GENERATION_DESCENDANT_ENTRY_NAMES: tuple[str, ...] = (
    "manifest.json",
    "index.sqlite",
    "vectors.f32",
    "writer.lock",
    "thumbs",
    "staging",
    # SQLite's OWN sidecars for the generation database.  They are not entries in
    # the path layout -- `connect_db` runs `PRAGMA journal_mode=WAL`, so SQLite
    # creates `index.sqlite-wal` and `index.sqlite-shm` as a side effect of an
    # ordinary open, and a rollback journal `index.sqlite-journal` can exist in
    # journal mode.  They are still MANAGED generation descendants that the writer
    # causes to exist, so a pre-existing symlink at one of these names must be
    # refused by this same rule rather than being left to SQLite.  Independent
    # falsification showed that omitting them left `-journal` and `-wal` symlinks
    # accepted by rule 3 (`-shm` happened to be refused by SQLite instead), which
    # made the guarantee depend on undocumented third-party behaviour.
    "index.sqlite-wal",
    "index.sqlite-shm",
    "index.sqlite-journal",
)


def validate_confined_generation_root(
    generations_dir: Path, generation_id: object
) -> Path:
    """THE single decision primitive for a managed generation join.

    ``SAFE_GENERATION_JOIN`` is frozen as::

        LEXICAL_SINGLE_COMPONENT  AND  FILESYSTEM_INDIRECTION_CONFINED

    :func:`validate_joined_generation_root` carries only the first dimension: it is
    deliberately filesystem-free (so it can refuse an escaping id before any
    artifact exists and cannot be observed by what is on disk).  That purity is
    exactly why it cannot see that an ALREADY-EXISTING symlink redirects the
    managed path -- ``WriterLock.__enter__`` does
    ``parent.mkdir(parents=True, exist_ok=True)`` (Python accepts an existing
    directory symlink) followed by ``os.open(..., O_CREAT)`` (which follows the
    symlinked parent), so an unguarded join wrote ``writer.lock``,
    ``manifest.json``, ``index.sqlite``, ``vectors.f32``, ``thumbs/`` and
    ``staging/`` into the external target.

    This function composes the pure lexical validator with the second dimension and
    is shared by BOTH filesystem join sites -- ``indexer.index_inputs`` (before it
    derives a writer-lock path or acquires any lock) and
    ``storage.open_or_create_generation`` (before any ``mkdir``/identity write) --
    so the two layers cannot drift apart.

    Filesystem rule.  The comparison is made against the RESOLVED operator
    ``index_root`` (never a literal unresolved root), so a symlinked ``/tmp`` or any
    symlinked ANCESTOR of the explicit ``index_root`` is never mistaken for an
    attack -- the operator's root is not redefined, only its managed descendants
    are checked:

    1. the managed ``generations`` directory itself must not be a symlink -- a
       redirected managed subtree is refused even when it still points inside the
       root;
    2. no entry may already exist at ``generations/<generation_id>`` as a symlink
       (``os.path.lexists`` + ``os.path.islink``, so a DANGLING symlink counts).
       Refusing instead of adopting is what stops identity aliasing: the join is
       still the LEXICAL ``generations/<one component>`` that rule 1's directory
       plus the pure lexical validator already fixed, so a symlink AT that final
       component is the only way the selected child can differ from the single
       real component those rules proved;
    3. when that child EXISTS and IS a real directory, no FIXED managed
       DESCENDANT of it (``GENERATION_DESCENDANT_ENTRY_NAMES`` -- the
       ``manifest.json`` / ``index.sqlite`` / ``vectors.f32`` / ``writer.lock`` /
       ``thumbs`` / ``staging`` entries the writer joins) may already exist as a
       symlink (``os.path.lexists`` + ``os.path.islink``, so a DANGLING
       descendant symlink counts).  Rules 1 and 2 both pass when the child is a
       real directory, so without rule 3 a pre-existing descendant symlink still
       redirected ``writer.lock``, ``index.sqlite``, ``vectors.f32`` and the
       thumbnail tree outside ``index_root``.  Like rule 1 this is deliberately
       target-agnostic: a managed descendant that is a symlink at all is refused,
       including one that points back inside the generation tree.

    The explicit operator-supplied ``index_root`` is never redefined here: only
    managed descendants of its ``generations`` directory are checked.  This is a
    pure READ (``lexists``/``islink``): it creates nothing, unlinks nothing and
    never "repairs" a pre-existing symlink.  Refusal, not cleanup.

    Raises ``ValueError`` with the ``GENERATION_ID_*`` /
    ``GENERATION_ROOT_ESCAPES_GENERATIONS_DIR`` token from the lexical validator,
    or with ``GENERATION_ROOT_SYMLINK_INDIRECTION:<reason>:<path>``.
    """
    joined = validate_joined_generation_root(generations_dir, generation_id)
    base_dir = Path(generations_dir)

    def _refuse(reason: str, path: Path) -> "None":
        raise ValueError(f"{SYMLINK_INDIRECTION_REFUSAL}:{reason}:{path}")

    if os.path.islink(str(base_dir)):
        _refuse("MANAGED_GENERATIONS_DIR_IS_SYMLINK", base_dir)

    # ``lexists`` is true for a DANGLING symlink (whose target may be created later
    # with the same name), so a dangling alias is refused exactly like a live one.
    if os.path.lexists(str(joined)) and os.path.islink(str(joined)):
        _refuse("SELECTED_GENERATION_IS_SYMLINK", joined)

    # Rule 3.  The child may now only be ABSENT or a REAL directory: rule 2
    # refused every symlink at ``joined`` (live or dangling), so ``isdir`` cannot
    # be observing an indirection.  A real child directory that already CONTAINS
    # a symlink at a fixed managed descendant name would still be FOLLOWED by
    # every managed write (``WriterLock``'s ``mkdir(exist_ok=True)`` plus
    # ``os.open(..., O_CREAT)``, ``vectors.touch``, ``connect_db``, the manifest
    # write and the thumbnail tree), so each fixed descendant is checked with the
    # same ``lexists`` + ``islink`` refusal that makes a dangling link count.
    # Iteration order is the declared tuple order, so the refusal is deterministic.
    if os.path.isdir(str(joined)):
        for name in GENERATION_DESCENDANT_ENTRY_NAMES:
            descendant = joined / name
            if os.path.lexists(str(descendant)) and os.path.islink(str(descendant)):
                _refuse("MANAGED_GENERATION_DESCENDANT_IS_SYMLINK", descendant)
    return joined


# --------------------------------------------------------------------------
# digests
# --------------------------------------------------------------------------


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_json(payload: object) -> str:
    """Canonical JSON: sorted keys, no insignificant whitespace, UTF-8 safe."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest_file(path: Path) -> str:
    """SHA-256 of the exact bytes of ``path``."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"FILE_NOT_FOUND:{path.name}")
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def digest_processor_assets(model_root: Path) -> str:
    """Digest of the required local processor assets, name- and content-bound.

    Missing required assets fail closed with ``PROCESSOR_ASSET_MISSING:<name>``
    rather than silently producing a weaker identity.
    """
    root = Path(model_root)
    hasher = hashlib.sha256()
    for name in sorted(PROCESSOR_ASSETS):
        asset = root / name
        if not asset.is_file():
            raise ValueError(f"PROCESSOR_ASSET_MISSING:{name}")
        hasher.update(name.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(digest_file(asset).encode("ascii"))
        hasher.update(b"\n")
    return hasher.hexdigest()


def digest_image_preprocessing_assets(model_root: Path) -> str:
    """``image_preprocessing_digest`` is the digest of ``preprocessor_config.json``."""
    asset = Path(model_root) / "preprocessor_config.json"
    if not asset.is_file():
        raise ValueError("PROCESSOR_ASSET_MISSING:preprocessor_config.json")
    return digest_file(asset)


# --------------------------------------------------------------------------
# identity derivation
# --------------------------------------------------------------------------


def semantic_space_id(space: SemanticSpace) -> str:
    """Deterministic 64-hex identity of a semantic space."""
    return _sha256_bytes(canonical_json(asdict(space)).encode("utf-8"))


def generation_id_for(
    *,
    space_id: str,
    schema_version: int,
    sampling_policy_id: str,
    sampling_policy_version: int,
    sampling_interval_seconds: float,
    selected_stream_policy: str,
) -> str:
    """Deterministic generation identity from semantic space + sampling policy."""
    return _sha256_bytes(
        canonical_json(
            {
                "space_id": space_id,
                "schema_version": schema_version,
                "sampling_policy_id": sampling_policy_id,
                "sampling_policy_version": sampling_policy_version,
                "sampling_interval_seconds": sampling_interval_seconds,
                "selected_stream_policy": selected_stream_policy,
            }
        ).encode("utf-8")
    )


def build_generation_spec(
    space: SemanticSpace, *, sampling_interval_seconds: float = SAMPLING_INTERVAL_SECONDS
) -> GenerationSpec:
    """Build the v1 generation spec for ``space`` (fixed sampling policy)."""
    space_id = semantic_space_id(space)
    return GenerationSpec(
        schema_version=SCHEMA_VERSION,
        generation_id=generation_id_for(
            space_id=space_id,
            schema_version=SCHEMA_VERSION,
            sampling_policy_id=SAMPLING_POLICY_ID,
            sampling_policy_version=SAMPLING_POLICY_VERSION,
            sampling_interval_seconds=sampling_interval_seconds,
            selected_stream_policy=SELECTED_STREAM_POLICY,
        ),
        space=space,
        space_id=space_id,
        sampling_policy_id=SAMPLING_POLICY_ID,
        sampling_policy_version=SAMPLING_POLICY_VERSION,
        sampling_interval_seconds=sampling_interval_seconds,
        selected_stream_policy=SELECTED_STREAM_POLICY,
    )


# --------------------------------------------------------------------------
# fail-closed compatibility
# --------------------------------------------------------------------------

_SPACE_FIELDS: tuple[str, ...] = (
    "model_identity",
    "frozen_revision",
    "weights_sha256",
    "processor_digest",
    "image_preprocessing_digest",
    "text_preprocessing_contract",
    "embedding_dim",
    "dtype",
    "normalization",
)


def assert_same_space(expected: SemanticSpace, live: SemanticSpace) -> None:
    """Fail closed naming the *first* mismatched semantic-space field."""
    for field in _SPACE_FIELDS:
        left = getattr(expected, field)
        right = getattr(live, field)
        if left != right:
            raise ValueError(
                f"SEMANTIC_SPACE_MISMATCH:{field}:expected={left!r}:live={right!r}"
            )


# --------------------------------------------------------------------------
# manifest
# --------------------------------------------------------------------------


def _manifest_payload(spec: GenerationSpec, committed_rows: int) -> dict[str, object]:
    return {
        "schema_version": spec.schema_version,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
        "space": asdict(spec.space),
        "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds,
        "selected_stream_policy": spec.selected_stream_policy,
        "embedding_dim": spec.space.embedding_dim,
        "dtype": spec.space.dtype,
        "normalization": spec.space.normalization,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "committed_rows": int(committed_rows),
    }


def write_manifest(path: Path, spec: GenerationSpec, committed_rows: int) -> None:
    """Atomically write the generation manifest.

    Atomicity is via write-to-temp + ``os.replace`` in the same directory, so a
    crash mid-write cannot leave a truncated manifest.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = _manifest_payload(spec, committed_rows)
    if path.is_file():
        # Preserve the original created_at across refreshes; this field is
        # informational and must not appear to move on every commit.
        try:
            prior = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(prior, dict) and prior.get("created_at"):
                payload["created_at"] = prior["created_at"]
        except (OSError, ValueError):
            pass
    encoded = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    handle, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".manifest-", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as fh:
            fh.write(encoded)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def read_manifest_committed_rows(manifest: Mapping[str, object]) -> int:
    """Read the informational committed-row mirror from a loaded manifest."""
    value = manifest.get("committed_rows")
    if not isinstance(value, int):
        raise ValueError("MANIFEST_COMMITTED_ROWS_NOT_INTEGER")
    return value


def load_manifest(path: Path) -> dict[str, object]:
    """Load and structurally validate a generation manifest."""
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"MANIFEST_MISSING:{path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"MANIFEST_UNREADABLE:{path.name}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"MANIFEST_NOT_OBJECT:{path.name}")
    if not isinstance(payload.get("space"), dict):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    return payload


def validate_manifest_compatibility(
    manifest: Mapping[str, object], live: GenerationSpec
) -> None:
    """Fail closed naming the first mismatched generation field.

    The manifest is immutable semantic/sampling identity; it is deliberately not
    an authority for crash recovery or the current append boundary.
    """
    scalars: tuple[tuple[str, object], ...] = (
        ("schema_version", live.schema_version),
        ("generation_id", live.generation_id),
        ("space_id", live.space_id),
        ("sampling_policy_id", live.sampling_policy_id),
        ("sampling_policy_version", live.sampling_policy_version),
        ("sampling_interval_seconds", live.sampling_interval_seconds),
        ("selected_stream_policy", live.selected_stream_policy),
    )
    for field, expected in scalars:
        if field not in manifest:
            raise ValueError(f"MANIFEST_FIELD_MISSING:{field}")
        if manifest[field] != expected:
            raise ValueError(
                f"MANIFEST_MISMATCH:{field}:expected={expected!r}:found={manifest[field]!r}"
            )

    space = manifest.get("space")
    if not isinstance(space, Mapping):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    for field in _SPACE_FIELDS:
        if field not in space:
            raise ValueError(f"MANIFEST_FIELD_MISSING:space.{field}")
        expected_value = getattr(live.space, field)
        if space[field] != expected_value:
            raise ValueError(
                f"MANIFEST_MISMATCH:{field}:"
                f"expected={expected_value!r}:found={space[field]!r}"
            )


def generation_spec_from_manifest(manifest: Mapping[str, object]) -> GenerationSpec:
    """Reconstruct the immutable spec pinned by a manifest.

    Used by the writer's mirror refresh so that refreshing ``committed_rows``
    reuses the manifest's exact recorded identity instead of re-deriving it; a
    mirror refresh must never be able to rewrite generation identity.
    """
    space_payload = manifest.get("space")
    if not isinstance(space_payload, Mapping):
        raise ValueError("MANIFEST_SPACE_NOT_OBJECT")
    missing = [field for field in _SPACE_FIELDS if field not in space_payload]
    if missing:
        raise ValueError(f"MANIFEST_FIELD_MISSING:space.{missing[0]}")
    return GenerationSpec(
        schema_version=int(manifest["schema_version"]),
        generation_id=str(manifest["generation_id"]),
        space=SemanticSpace(**{field: space_payload[field] for field in _SPACE_FIELDS}),
        space_id=str(manifest["space_id"]),
        sampling_policy_id=str(manifest["sampling_policy_id"]),
        sampling_policy_version=int(manifest["sampling_policy_version"]),
        sampling_interval_seconds=float(manifest["sampling_interval_seconds"]),
        selected_stream_policy=str(manifest["selected_stream_policy"]),
    )
