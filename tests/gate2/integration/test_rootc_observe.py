"""Read-only Root-C observation tests (Task 5).

Positive controls: every test below first proves a real, non-empty observation,
then asserts the read-only property.  A stub that always fails cannot produce a
false RED/GREEN because the positive control fails first.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from gate2 import rootc_observe
from persistent_local_index import indexer
from rootc_fixtures import (
    REVISION_BY_SUFFIX,
    SYNTHETIC_LOCAL,
    bindings,
    changed_paths,
    digest_tree,
    inventory_once,
    live_spec,
    retry_observation,
    run_subject,
    write_sources,
)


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
