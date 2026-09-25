"""Read-only Root-C observation tests (Task 5).

Positive controls: every test below first proves a real, non-empty observation,
then asserts the read-only property.  A stub that always fails cannot produce a
false RED/GREEN because the positive control fails first.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from persistent_local_index.model_space import build_generation_spec
from vip_fvs import retrieval_adapter
from vip_fvs.local_semantic import fake_runtime

from gate2 import rootc_observe
from persistent_local_index import indexer

# Load the shared Task-5 fixture helper (``tests/gate2/rootc_fixtures.py``) by
# absolute path and register it under its bare name.
#
# WHY NOT a ``tests/gate2/conftest.py`` that puts this directory on ``sys.path``:
# pytest imports a directory's ``conftest.py`` under the TOP-LEVEL module name
# ``conftest``.  The Root-K suites in ``experiments/persistent_local_index/tests/``
# legitimately do ``from conftest import ...`` for their own sibling conftest --
# including lazily inside test bodies -- so a gate2 conftest clobbered
# ``sys.modules["conftest"]`` for the whole session and made any run that
# collected both trees fail (5 collection errors and one order-dependent lazy
# import failure).  Loading the helper this way needs no conftest and shadows
# nothing.
_FIXTURE_HELPER = Path(__file__).resolve().parent.parent / "rootc_fixtures.py"
if "rootc_fixtures" not in sys.modules:
    _spec = importlib.util.spec_from_file_location("rootc_fixtures", _FIXTURE_HELPER)
    if _spec is None or _spec.loader is None:  # pragma: no cover - defensive
        raise ImportError(f"cannot load shared fixture helper from {_FIXTURE_HELPER}")
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["rootc_fixtures"] = _module
    _spec.loader.exec_module(_module)

from rootc_fixtures import (  # noqa: E402
    REVISION_BY_SUFFIX,
    SYNTHETIC_LOCAL,
    bindings,
    changed_paths,
    digest_tree,
    install_media_seams,
    inventory_once,
    live_spec,
    retry_observation,
    run_subject,
    write_sources,
)


@pytest.fixture()
def synthetic_media(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Patch ``probe_stream``/``sample_one_pass``/``make_thumbnail`` only.

    Defined here rather than in a gate2 ``conftest.py`` so that this suite never
    claims the top-level module name ``conftest`` (see the module note above).
    """
    return install_media_seams(monkeypatch)



def _index_for(tmp_path: Path, synthetic_media) -> Path:
    """The mutating subject: index the synthetic sources into tmp_path/index."""
    write_sources(tmp_path)
    index_root = tmp_path / "index"
    result = run_subject(bindings(tmp_path), index_root, "setup/attempt-1")
    assert result.complete is True, [source.error for source in result.sources]
    assert index_root.is_dir()
    return index_root


def test_read_only_observer_does_not_change_temporary_index_state(
    tmp_path: Path, synthetic_media
):
    index_root = _index_for(tmp_path, synthetic_media)
    spec = live_spec()

    before = digest_tree(index_root)
    observed = rootc_observe.observe_generation(index_root, spec)
    after = digest_tree(index_root)

    # positive control: a genuine observation of committed state
    assert observed.committed_rows is not None
    assert observed.committed_rows > 0
    assert observed.committed_bytes == observed.committed_rows * spec.space.embedding_dim * 4
    assert observed.scope == SYNTHETIC_LOCAL
    assert observed.generation_id == spec.generation_id
    assert observed.query_result, "positive control: the reader returned hits"

    # read-only property: not one byte of the subject index changed
    assert before, "positive control: the fixture actually produced index files"
    assert changed_paths(before, after) == set()
    assert digest_tree(index_root) == before


def test_exact_search_repeats_with_identical_order_and_provenance(
    tmp_path: Path, synthetic_media
):
    index_root = _index_for(tmp_path, synthetic_media)
    spec = live_spec()
    query = "a synthetic query"

    first = rootc_observe.observe_generation(index_root, spec, query_text=query)
    second = rootc_observe.observe_generation(index_root, spec, query_text=query)

    # positive control: the observation is a real non-empty exact search
    hits = first.query_result[query]
    assert len(hits) == 2
    assert {hit.source_revision_id for hit in hits} == {"rev-a", "rev-b"}
    assert [hit.rank for hit in hits] == [1, 2]
    for hit in hits:
        assert hit.source_path is not None
        assert len(hit.source_sha256) == 64
        assert (hit.timebase_num, hit.timebase_den) == (1, 90_000)

    # determinism: identical order and identical provenance, repeat after repeat
    assert second.query_result == first.query_result
    assert second.hits == first.hits
    assert second.committed_rows == first.committed_rows
    assert [hit.row_id for hit in second.query_result[query]] == [
        hit.row_id for hit in first.query_result[query]
    ]


def test_multisource_failure_retains_later_source_and_retry_accounting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    write_sources(tmp_path)
    index_root = tmp_path / "index"
    subject = bindings(tmp_path)
    original_probe = indexer.probe_stream

    def fail_b(path: Path):
        if Path(path).name == "b.mp4":
            raise RuntimeError("synthetic probe failure")
        return original_probe(path)

    monkeypatch.setattr(indexer, "probe_stream", fail_b)
    first_result, first_observed, after_first = retry_observation(
        subject, index_root, "run-5/attempt-1", synthetic_media
    )

    # positive control: the failure is real and the later source is retained
    assert first_result.complete is False
    assert {source.revision_id: source.disposition for source in first_result.sources} == {
        "rev-a": "INDEXED",
        "rev-b": "FAILED",
    }
    assert {outcome.revision_id: outcome.disposition for outcome in first_observed.sources} == {
        "rev-a": "INDEXED",
        "rev-b": "FAILED",
    }
    assert first_observed.complete is False
    assert first_observed.not_observed[REVISION_BY_SUFFIX["b"]]
    assert {hit.source_revision_id for hit in first_result.hits} == {"rev-a"}
    # run 1: a reached the sampler, b failed at the probe seam before sampling
    assert after_first == [tmp_path / "a.mp4"]

    # retry: the failed source recovers, committed sources are not re-decoded
    monkeypatch.setattr(indexer, "probe_stream", original_probe)
    second_result, second_observed, after_second = retry_observation(
        subject, index_root, "run-5/attempt-2", synthetic_media
    )

    assert second_result.complete is True
    assert {source.revision_id: source.disposition for source in second_result.sources} == {
        "rev-a": "SKIPPED_UNCHANGED",
        "rev-b": "INDEXED",
    }
    assert {hit.source_revision_id for hit in second_result.hits} == {"rev-a", "rev-b"}
    assert {outcome.revision_id: outcome.disposition for outcome in second_observed.sources} == {
        "rev-a": "SKIPPED_UNCHANGED",
        "rev-b": "INDEXED",
    }
    assert second_observed.attempts == {"rev-a": 1, "rev-b": 1}
    assert second_observed.attempt_log == {"rev-a": ("run-5/attempt-2",), "rev-b": ("run-5/attempt-2",)}
    assert second_observed.retry_of == {}
    assert second_observed.not_observed == {}

    # run 2: the retry decoded exactly one source, and it was the failed one
    # (the seam list is cumulative, so the delta after run 1 is the retry work)
    assert after_second[len(after_first):] == [tmp_path / "b.mp4"]
    assert after_second[: len(after_first)] == after_first


def test_source_binding_rejects_duplicate_or_stale_identity_before_indexing(
    tmp_path: Path, synthetic_media
):
    write_sources(tmp_path)
    subject = bindings(tmp_path)
    index_root = tmp_path / "index"

    # a second, different location claiming an already-bound revision id
    (tmp_path / "c.mp4").write_bytes(b"synthetic source c")
    duplicate = inventory_once(
        tmp_path / "c.mp4",
        tmp_path / "inventory" / "duplicate",
        revision_id="rev-b",
        policy_suffix="b",
    )
    assert duplicate.revision_id == "rev-b"
    assert duplicate.revision_id in {binding.revision_id for binding in subject}
    assert duplicate.source_path != subject[1].source_path
    assert (
        duplicate.source_sha256
        == hashlib.sha256((tmp_path / "c.mp4").read_bytes()).hexdigest()
    )

    # an independent second location for the same already-bound revision id
    (tmp_path / "d.mp4").write_bytes(b"synthetic source d")
    dup_alias = inventory_once(
        tmp_path / "d.mp4",
        tmp_path / "inventory" / "duplicate-alias",
        revision_id="rev-b",
        policy_suffix="b",
    )
    assert dup_alias.source_path != duplicate.source_path

    # two locations carrying the SAME logical revision id must be rejected
    with pytest.raises(ValueError, match="DUPLICATE_SOURCE_REVISION"):
        rootc_observe.observe_source_binding((dup_alias, duplicate), index_root)
    assert not index_root.exists(), "duplicate identity rejected before any indexing"

    stale = inventory_once(
        tmp_path / "a.mp4",
        tmp_path / "inventory" / "stale",
        revision_id="rev-a",
        declarative_sha256="f" * 64,
    )
    assert stale.source_sha256 != hashlib.sha256((tmp_path / "a.mp4").read_bytes()).hexdigest()

    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        rootc_observe.observe_source_binding((stale,), index_root)
    assert not index_root.exists(), "stale identity rejected before any indexing"
    assert synthetic_media == [], "no media seam ran for a rejected binding set"


# ---------------------------------------------------------------------------
# F-5.1: ordinary observation unavailability must be a reasoned NOT_OBSERVED
# availability record, never a raised exception and never a fabricated zero.
#
# Every test below keeps the file's positive-control discipline: it first
# proves a genuine non-empty observation of a persisted generation, so a stub
# that always reports "unavailable" cannot pass.
# ---------------------------------------------------------------------------


def _control_observation(tmp_path: Path, synthetic_media):
    """Positive control: a persisted generation observes real state."""
    index_root = _index_for(tmp_path, synthetic_media)
    control = rootc_observe.observe_generation(index_root, live_spec())
    assert control.committed_rows is not None and control.committed_rows > 0
    assert control.committed_bytes is not None and control.committed_bytes > 0
    assert control.query_result, "positive control: the healthy reader returned hits"
    assert control.hits, "positive control: the healthy reader returned hits"
    return index_root, control


def test_unpersisted_generation_returns_reasoned_not_observed(
    tmp_path: Path, synthetic_media
):
    """Generation never persisted -> availability record, not MANIFEST_MISSING."""
    _control_root, control = _control_observation(tmp_path, synthetic_media)
    sampled_after_control = list(synthetic_media)

    empty_root = tmp_path / "never-persisted"
    empty_root.mkdir()
    observed = rootc_observe.observe_generation(empty_root, live_spec())

    # unavailable state is reported honestly: absent, never zero
    assert observed.generation_id == live_spec().generation_id
    assert observed.committed_rows is None
    assert observed.committed_bytes is None
    assert observed.query_result is None
    assert observed.hits == ()
    assert observed.scope == SYNTHETIC_LOCAL

    # an explicit, stable, reasoned availability condition
    assert observed.not_observed, "unavailability must be reasoned, not silent"
    reasons = tuple(observed.not_observed.values())
    assert any(
        reason.startswith("GENERATION_NOT_PERSISTED") for reason in reasons
    ), reasons

    # NOT_OBSERVED is an availability state, never a measurement or a claim
    assert all(reason != rootc_observe.NOT_OBSERVED for reason in reasons)
    assert observed.committed_rows != 0
    # observation is read-only: it indexed and wrote nothing
    assert synthetic_media == sampled_after_control
    assert not (empty_root / "generations").exists()


def test_manifest_present_database_absent_returns_reasoned_not_observed(
    tmp_path: Path, synthetic_media
):
    """Partial write: manifest persisted, index database absent -> INDEX_MISSING."""
    index_root, control = _control_observation(tmp_path, synthetic_media)
    generation_root = index_root / "generations" / live_spec().generation_id
    database = generation_root / "index.sqlite"
    assert database.is_file(), "positive control: the database was really persisted"

    for suffix in ("", "-wal", "-shm"):
        Path(f"{database}{suffix}").unlink(missing_ok=True)
    assert not database.exists()

    observed = rootc_observe.observe_generation(index_root, live_spec())

    assert observed.committed_rows is None, "no fabricated count"
    assert observed.committed_bytes is None, "no fabricated byte count"
    assert observed.query_result is None
    assert observed.hits == ()
    assert observed.not_observed
    reasons = tuple(observed.not_observed.values())
    assert any("INDEX_MISSING" in reason for reason in reasons), reasons
    assert rootc_observe.NOT_OBSERVED not in reasons

    # read-only: observing an absent database must not recreate it
    assert not database.exists(), "the observer created a database"
    assert control.committed_rows is not None


def test_partial_availability_keeps_observed_counts_and_fails_only_the_query_leg(
    tmp_path: Path, synthetic_media
):
    """Counts observed, then the query leg is unavailable: keep the counts."""
    index_root, control = _control_observation(tmp_path, synthetic_media)
    generation_root = index_root / "generations" / live_spec().generation_id
    vectors = generation_root / "vectors.f32"
    assert vectors.stat().st_size == control.committed_bytes

    vectors.write_bytes(b"")
    observed = rootc_observe.observe_generation(index_root, live_spec())

    # the successfully observed measurement is preserved, not erased
    assert observed.committed_rows == control.committed_rows
    assert observed.committed_bytes == control.committed_bytes
    assert observed.committed_rows > 0

    # only the unavailable leg is reasoned NOT_OBSERVED
    assert observed.query_result is None
    assert observed.hits == ()
    assert set(observed.not_observed) == {"query_result"}, observed.not_observed
    reason = observed.not_observed["query_result"]
    assert reason.startswith("VECTOR_FILE_SHORTER_THAN_COMMITTED"), reason
    assert reason != rootc_observe.NOT_OBSERVED


def test_unreadable_database_returns_reasoned_not_observed(
    tmp_path: Path, synthetic_media
):
    """A present but unreadable database is unavailable state, not a crash."""
    index_root, control = _control_observation(tmp_path, synthetic_media)
    generation_root = index_root / "generations" / live_spec().generation_id
    database = generation_root / "index.sqlite"
    for suffix in ("-wal", "-shm"):
        Path(f"{database}{suffix}").unlink(missing_ok=True)
    database.write_bytes(b"not a sqlite database")

    observed = rootc_observe.observe_generation(index_root, live_spec())

    assert observed.committed_rows is None
    assert observed.committed_bytes is None
    assert observed.query_result is None
    assert observed.hits == ()
    assert observed.not_observed
    reasons = tuple(observed.not_observed.values())
    assert any("INDEX_UNREADABLE" in reason for reason in reasons), reasons
    assert rootc_observe.NOT_OBSERVED not in reasons
    # read-only: the unreadable artifact is left exactly as found
    assert database.read_bytes() == b"not a sqlite database"
    assert control.committed_rows is not None


def test_genuine_generation_identity_mismatch_still_raises(
    tmp_path: Path, synthetic_media
):
    """A real contract mismatch must stay loud; NOT_OBSERVED is not a catch-all."""
    index_root, control = _control_observation(tmp_path, synthetic_media)
    manifest = (
        index_root / "generations" / live_spec().generation_id / "manifest.json"
    )
    payload = json.loads(manifest.read_text())
    payload["generation_id"] = "0" * 64
    manifest.write_text(json.dumps(payload))

    with pytest.raises(ValueError, match="MANIFEST_MISMATCH:generation_id"):
        rootc_observe.observe_generation(index_root, live_spec())
    assert control.committed_rows is not None


def test_invalid_caller_input_still_raises(tmp_path: Path, synthetic_media):
    """Invalid API use is a caller defect, never an unavailable observation."""
    index_root, _control = _control_observation(tmp_path, synthetic_media)

    for invalid in (object(), "not-a-spec", None, 17):
        with pytest.raises(TypeError, match="ROOT_C_GENERATION_SPEC_REQUIRED"):
            rootc_observe.observe_generation(index_root, invalid)

    # the same root still observes normally with the correct spec type
    assert rootc_observe.observe_generation(index_root, live_spec()).hits


# ---------------------------------------------------------------------------
# F-1/F-2/F-3 (scoped re-review of b14c904a): the availability boundary must
# never SWALLOW a genuine mismatch, and it must not mislabel an unrelated
# FileNotFoundError as a missing index.  These are regression tests: each one
# failed (was masked) before the remediation.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("mutate", "expected"),
    (
        (
            lambda payload: payload.__setitem__("generation_id", "0" * 64),
            "MANIFEST_MISMATCH:generation_id",
        ),
        (
            lambda payload: payload.pop("space_id", None),
            "MANIFEST_FIELD_MISSING:space_id",
        ),
        (
            lambda payload: payload.__setitem__("space", "not-an-object"),
            "MANIFEST_SPACE_NOT_OBJECT",
        ),
    ),
)
def test_absent_database_does_not_mask_a_genuine_manifest_mismatch(
    tmp_path: Path, synthetic_media, mutate, expected: str
):
    """A persisted-identity defect stays loud even when the database is absent."""
    index_root, _control = _control_observation(tmp_path, synthetic_media)
    generation_root = index_root / "generations" / live_spec().generation_id
    manifest = generation_root / "manifest.json"
    payload = json.loads(manifest.read_text())
    mutate(payload)
    manifest.write_text(json.dumps(payload))
    (generation_root / "index.sqlite").unlink(missing_ok=True)

    with pytest.raises(ValueError, match=expected):
        rootc_observe.observe_generation(index_root, live_spec())


def test_absent_requested_generation_does_not_mask_a_conflicting_sibling(
    tmp_path: Path, synthetic_media
):
    """Another space/generation in this root is a mismatch, not absence."""
    index_root, _control = _control_observation(tmp_path, synthetic_media)
    runtime = fake_runtime()

    other_space = build_generation_spec(
        replace(
            runtime.semantic_space,
            embedding_dim=runtime.semantic_space.embedding_dim * 2,
        )
    )
    assert other_space.generation_id != live_spec().generation_id
    with pytest.raises(ValueError, match="SEMANTIC_SPACE_MISMATCH"):
        rootc_observe.observe_generation(index_root, other_space)

    other_sampling = build_generation_spec(
        runtime.semantic_space, sampling_interval_seconds=9.5
    )
    assert other_sampling.generation_id != live_spec().generation_id
    with pytest.raises(ValueError, match="GENERATION_MISMATCH"):
        rootc_observe.observe_generation(index_root, other_sampling)


def test_query_leg_does_not_mislabel_an_embedder_file_error_as_index_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """An embedder's own missing file is not a missing index."""
    index_root, control = _control_observation(tmp_path, synthetic_media)

    def missing_weights(_texts):
        raise FileNotFoundError("/models/siglip/weights.safetensors")

    monkeypatch.setattr(retrieval_adapter, "fake_text_embedder", missing_weights)

    # a genuine embedder failure must stay loud, not become availability state
    with pytest.raises(FileNotFoundError):
        rootc_observe.observe_generation(index_root, live_spec())
    assert control.committed_rows is not None
