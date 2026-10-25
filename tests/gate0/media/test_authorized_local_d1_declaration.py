"""D-1 Lane A / S2: authorized-local declaration identity, splits and manifest.

The authorized-local declaration is the only accepted input for the future real
corpus path.  D-1 authorizes software preparation only, so these tests pin:

* lexical validation of declared revision/occurrence/content identity, locators,
  split groups and relations — no declared source is ever opened/stat'ed;
* a *guarded* source-manifest assembly that carries ``NOT_OBSERVED`` until a
  synthetic observation is supplied explicitly (test seam only) and never
  fabricates digests/durations;
* measured window extent from exact rational capture arithmetic, never
  ``seconds * nominal_fps``;
* a non-executable preparation record and the D-2/D-3 blocker identities.

Every test runs against a disposable input root; the "declared source" tree is a
sentinel that raises on any open/stat.
"""
from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pytest

from gate0 import media_experiment
from gate0.media_experiment import (
    AUTHORIZED_CORPUS_KIND,
    AUTHORIZED_CORPUS_SCHEMA_VERSION,
    AUTHORIZED_EXECUTION_BLOCKERS,
    AUTHORIZED_MANIFEST_OBSERVED_FIELDS,
    AuthorizedLocalError,
    build_source_manifest_from_declaration,
    load_authorized_local_declaration,
    validate_authorized_local_declaration,
    validate_measured_window_extent,
)

REVISION_KEYS = (
    "revision_id",
    "occurrence_id",
    "content_id",
    "locator",
    "relation_ids",
    "split",
    "window_count",
    "selected_stream_index",
    "declared_byte_count",
    "declared_content_sha256",
)


def _revision(revision_id: str, *, locator: str | None = None, split: str = "EVALUATION",
              content_id: str | None = None, occurrence_id: str | None = None,
              window_count: int = 2, relation_ids=(), stream_index: int = 0,
              declared_byte_count=None, declared_content_sha256=None) -> dict:
    return {
        "revision_id": revision_id,
        "occurrence_id": occurrence_id or f"occ_{revision_id}",
        "content_id": content_id or f"content_{revision_id}",
        "locator": locator or f"media/{revision_id}.mp4",
        "relation_ids": list(relation_ids),
        "split": split,
        "window_count": window_count,
        "selected_stream_index": stream_index,
        "declared_byte_count": declared_byte_count,
        "declared_content_sha256": declared_content_sha256,
    }


def _declaration(*, revisions=None, relations=(), evaluation_ids=None,
                 development_id="rev_dev_probe", provenance=None, policy=None) -> dict:
    revisions = revisions if revisions is not None else [
        _revision("rev_eval_alpha"),
        _revision("rev_eval_beta"),
        _revision("rev_dev_probe", split="DEVELOPMENT", window_count=1),
    ]
    if evaluation_ids is None:
        evaluation_ids = [row["revision_id"] for row in revisions if row["split"] == "EVALUATION"]
    return {
        "schema_version": AUTHORIZED_CORPUS_SCHEMA_VERSION,
        "corpus_kind": AUTHORIZED_CORPUS_KIND,
        "revisions": revisions,
        "relations": [list(pair) for pair in relations],
        "evaluation_revision_ids": list(evaluation_ids),
        "development_revision_id": development_id,
        "provenance": provenance if provenance is not None else {"declaration_authority": "gate0-owner"},
        "policy": policy if policy is not None else {"local_only": True},
    }


def _write(tmp_path: Path, document) -> Path:
    root = tmp_path / "inputs"
    root.mkdir(parents=True, exist_ok=True)
    path = root / media_experiment.AUTHORIZED_CORPUS_FILE
    if isinstance(document, bytes):
        path.write_bytes(document)
    else:
        path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _install_source_guard(monkeypatch, sentinel: Path) -> None:
    prefix = str(sentinel) + os.sep
    for name in ("stat", "lstat", "open"):
        real = getattr(os, name)

        def guarded(path, *args, __real=real, __prefix=prefix, __name=name, **kwargs):
            if str(path).startswith(__prefix):
                raise AssertionError(f"forbidden source {__name}: {path}")
            return __real(path, *args, **kwargs)

        monkeypatch.setattr(os, name, guarded)
    real_io_open = io.open

    def guarded_io_open(file, *args, **kwargs):
        if str(file).startswith(prefix):
            raise AssertionError(f"forbidden source open: {file}")
        return real_io_open(file, *args, **kwargs)

    monkeypatch.setattr(io, "open", guarded_io_open)


def _guard_declared_sources(tmp_path: Path, monkeypatch) -> Path:
    """Declared locators under a sentinel tree that does not exist on disk."""
    sentinel = tmp_path / "declared-sources"
    sentinel.mkdir()
    _install_source_guard(monkeypatch, sentinel)
    return sentinel


# ---------------------------------------------------------------------------
# identity / locator / duplicate validation
# ---------------------------------------------------------------------------

def test_declaration_is_lexical_only_even_when_declared_sources_absent(tmp_path, monkeypatch):
    sentinel = _guard_declared_sources(tmp_path, monkeypatch)
    revision = _revision("rev_eval_alpha", locator="media/does-not-exist.mp4")
    path = _write(tmp_path, _declaration(revisions=[
        revision,
        _revision("rev_eval_beta"),
        _revision("rev_dev_probe", split="DEVELOPMENT", window_count=1),
    ]))
    corpus = load_authorized_local_declaration(path)
    assert corpus.revision("rev_eval_alpha").locator == "media/does-not-exist.mp4"
    assert corpus.revision("rev_eval_alpha").declared_byte_count is None
    assert corpus.revision("rev_eval_alpha").declared_content_sha256 is None
    assert [entry.name for entry in sentinel.iterdir()] == []


@pytest.mark.parametrize("locator", ["/abs/alpha.mp4", "../alpha.mp4", "media/../../alpha.mp4", ""])
def test_invalid_locators_fail_closed(locator, tmp_path):
    document = _declaration()
    document["revisions"][0]["locator"] = locator
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_INVALID_LOCATOR"


def test_duplicate_revision_locator_and_content_identity_fail_closed(tmp_path):
    duplicate_revision = _declaration()
    duplicate_revision["revisions"].append(dict(duplicate_revision["revisions"][0]))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, duplicate_revision))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_DUPLICATE_REVISION"

    duplicate_locator = _declaration()
    duplicate_locator["revisions"][1]["locator"] = duplicate_locator["revisions"][0]["locator"]
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, duplicate_locator))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_DUPLICATE_LOCATOR"

    duplicate_content = _declaration()
    duplicate_content["revisions"][1]["content_id"] = duplicate_content["revisions"][0]["content_id"]
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, duplicate_content))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_DUPLICATE_CONTENT"


def test_malformed_opaque_identities_fail_closed(tmp_path):
    document = _declaration()
    document["revisions"][0]["revision_id"] = "Not A Valid Id!"
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_INVALID_IDENTITY"


# ---------------------------------------------------------------------------
# split-group and window/stream validation
# ---------------------------------------------------------------------------

def test_unknown_split_fails_closed(tmp_path):
    document = _declaration()
    document["revisions"][0]["split"] = "TRAINING"
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SPLIT_VIOLATION"


def test_evaluation_must_reference_evaluation_revisions_only(tmp_path):
    document = _declaration()
    document["evaluation_revision_ids"].append("rev_dev_probe")
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SPLIT_VIOLATION"


def test_development_must_reference_development_revision_only(tmp_path):
    document = _declaration(development_id="rev_eval_alpha")
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SPLIT_VIOLATION"


def test_every_revision_must_belong_to_exactly_one_group(tmp_path):
    document = _declaration()
    document["revisions"].append(_revision("rev_eval_orphan"))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SPLIT_VIOLATION"


def test_unknown_group_references_fail_closed(tmp_path):
    document = _declaration(evaluation_ids=["rev_eval_alpha", "rev_eval_unknown"])
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SPLIT_VIOLATION"


def test_relation_crossing_split_groups_fails_closed(tmp_path):
    document = _declaration(relations=[("rev_eval_alpha", "rev_dev_probe")])
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SPLIT_VIOLATION"


def test_same_group_relation_is_admitted(tmp_path):
    document = _declaration(relations=[("rev_eval_alpha", "rev_eval_beta")])
    corpus = load_authorized_local_declaration(_write(tmp_path, document))
    assert corpus.relations == (("rev_eval_alpha", "rev_eval_beta"),)


def test_unknown_relation_reference_fails_closed(tmp_path):
    document = _declaration(relations=[("rev_eval_alpha", "rev_unknown")])
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_RELATION_UNKNOWN"


@pytest.mark.parametrize("window_count", [0, -1, "2", 2.5, True])
def test_non_positive_or_non_integer_window_count_fails_closed(window_count, tmp_path):
    document = _declaration()
    document["revisions"][0]["window_count"] = window_count
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_INVALID_WINDOW_COUNT"


@pytest.mark.parametrize("stream_index", [-1, "0", None, True])
def test_invalid_stream_index_fails_closed(stream_index, tmp_path):
    document = _declaration()
    document["revisions"][0]["selected_stream_index"] = stream_index
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_INVALID_STREAM_INDEX"


def test_provenance_placeholders_fail_closed(tmp_path):
    document = _declaration(provenance={"declaration_authority": "NOT_OBSERVED"})
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_PROVENANCE_PLACEHOLDER"

    empty = _declaration(provenance={})
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, empty))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_PROVENANCE_PLACEHOLDER"


def test_declared_content_sha256_must_be_lowercase_sha256(tmp_path):
    document = _declaration()
    document["revisions"][0]["declared_content_sha256"] = "A" * 64
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, document))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SCHEMA_MISMATCH"

    negative = _declaration()
    negative["revisions"][0]["declared_byte_count"] = -5
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, negative))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_SCHEMA_MISMATCH"


# ---------------------------------------------------------------------------
# preparation record + blocker identities
# ---------------------------------------------------------------------------

def test_preparation_record_is_non_executable_and_source_free(tmp_path, monkeypatch):
    monkeypatch.setattr(media_experiment, "measure_corpus",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("measure_corpus")))
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    record = corpus.preparation_record()
    assert record == {
        "schema_version": "gate0.authorized-local-preparation.v1",
        "corpus_kind": AUTHORIZED_CORPUS_KIND,
        "evidence_class": "NOT_OBSERVED",
        "execution_authorized": False,
        "declaration_digest": corpus.declaration_digest,
        "source_access_attempted": False,
        "revision_count": 3,
    }
    serialized = json.dumps(record)
    assert "sha256" not in serialized.lower()
    assert "duration" not in serialized.lower()


def test_validate_declaration_reports_missing_evidence_blockers(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    blockers = validate_authorized_local_declaration(corpus)
    for blocker in (*AUTHORIZED_EXECUTION_BLOCKERS,
                    "AUTHORIZED_CORPUS_RIGHTS_ATTESTATION_PENDING",
                    "AUTHORIZED_CORPUS_CONTENT_SHA256_PENDING",
                    "AUTHORIZED_CORPUS_RETENTION_POLICY_PENDING",
                    "AUTHORIZED_CORPUS_MODEL_LICENCE_PENDING",
                    "AUTHORIZED_CORPUS_SANDBOX_BINDING_PENDING"):
        assert blocker in blockers
    assert all(blocker.isupper() or "_" in blocker for blocker in blockers)


def test_revision_lookup_and_unknown_revision(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    assert corpus.revision("rev_dev_probe").split == "DEVELOPMENT"
    with pytest.raises(AuthorizedLocalError) as excinfo:
        corpus.revision("rev_missing")
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_REVISION_UNKNOWN"


def test_digest_is_stable_and_document_sensitive(tmp_path):
    path = _write(tmp_path, _declaration())
    first = load_authorized_local_declaration(path).declaration_digest
    second = load_authorized_local_declaration(path).declaration_digest
    assert first == second
    document = _declaration()
    document["revisions"][0]["window_count"] = 3
    changed = load_authorized_local_declaration(_write(tmp_path / "changed", document)).declaration_digest
    assert changed != first


# ---------------------------------------------------------------------------
# guarded source-manifest assembly
# ---------------------------------------------------------------------------

def test_manifest_is_not_observed_and_fabricates_nothing(tmp_path, monkeypatch):
    _guard_declared_sources(tmp_path, monkeypatch)
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    records = build_source_manifest_from_declaration(corpus=corpus)
    assert [record["revision_id"] for record in records] == [
        "rev_eval_alpha", "rev_eval_beta", "rev_dev_probe"]
    for record in records:
        assert record["evidence_state"] == "NOT_OBSERVED"
        assert record["split"] in ("EVALUATION", "DEVELOPMENT")
        assert record["locator"].startswith("media/")
        assert "content_sha256" not in record or record["content_sha256"] is None
        assert "duration" not in record
        assert "byte_count" not in record or record["byte_count"] is None
    assert records[0]["window_count"] == 2
    assert records[2]["window_count"] == 1


def test_manifest_observed_seam_requires_matching_declared_identity(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    digest = "a" * 64
    document = _declaration()
    document["revisions"][0]["declared_byte_count"] = 10
    document["revisions"][0]["declared_content_sha256"] = digest
    corpus = load_authorized_local_declaration(_write(tmp_path / "decl", document))

    records = build_source_manifest_from_declaration(
        corpus=corpus,
        observed=[{"revision_id": "rev_eval_alpha", "content_id": "content_rev_eval_alpha",
                   "byte_count": 10, "content_sha256": digest,
                   "evidence_state": "NOT_OBSERVED"}],
    )
    first = records[0]
    # A matched observation may only cross-check the declared identity; the
    # manifest remains a declaration projection and is never promoted.
    assert first["evidence_state"] == "NOT_OBSERVED"
    assert first["byte_count"] == 10
    assert first["content_sha256"] == digest
    assert records[1]["evidence_state"] == "NOT_OBSERVED"
    # Identical to the no-observation projection: observation copies nothing.
    assert records == build_source_manifest_from_declaration(corpus=corpus)

    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "content_id": "content_rev_eval_alpha",
                       "byte_count": 10, "content_sha256": "b" * 64}],
        )
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH"


def test_manifest_observed_seam_rejects_unknown_or_cross_identity(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus, observed=[{"revision_id": "rev_unknown", "content_id": "content_x"}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_UNKNOWN_REVISION"

    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "content_id": "content_rev_eval_beta"}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH"


# ---------------------------------------------------------------------------
# S9 (R2 F-D2): observed byte_count provenance
#
# R2's mutation M4 ("copy the observed byte_count into the record and drop the
# byte mismatch check") survived the earlier suite because only the
# content_sha256 mismatch branch was exercised.  These tests pin the
# byte_count branch and the declaration-only projection so the mutation is
# killed: an observation may cross-check the declared identity, but a record can
# only ever carry the DECLARED byte_count/content_sha256 and stays NOT_OBSERVED.
# ---------------------------------------------------------------------------

MANIFEST_RECORD_FIELDS = frozenset({
    "revision_id", "occurrence_id", "content_id", "locator", "relation_ids",
    "split", "window_count", "selected_stream_index", "byte_count",
    "content_sha256", "evidence_state",
})


def _declaration_with_identity(tmp_path: Path, *, byte_count: int, digest: str):
    document = _declaration()
    document["revisions"][0]["declared_byte_count"] = byte_count
    document["revisions"][0]["declared_content_sha256"] = digest
    return load_authorized_local_declaration(_write(tmp_path / "decl", document))


def test_manifest_refuses_observed_byte_count_mismatch(tmp_path):
    corpus = _declaration_with_identity(tmp_path, byte_count=10, digest="a" * 64)
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "byte_count": 11}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH"
    assert "byte_count" in excinfo.value.detail


def test_manifest_refuses_observed_byte_count_of_inexact_type(tmp_path):
    """An observation must match the declared identity exactly.

    ``True == 1`` and ``10.0 == 10`` in Python, so a plain equality check would
    let a boolean/float observation cross-check an integer declaration.  The
    observed seam is exact: inexact types are an identity mismatch.
    """
    corpus = _declaration_with_identity(tmp_path, byte_count=1, digest="a" * 64)
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "byte_count": True}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH"

    corpus = _declaration_with_identity(tmp_path, byte_count=10, digest="a" * 64)
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "byte_count": 10.0}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH"


def test_manifest_matched_observation_projects_declared_byte_count_only(tmp_path):
    digest = "a" * 64
    corpus = _declaration_with_identity(tmp_path, byte_count=10, digest=digest)
    observed = {"revision_id": "rev_eval_alpha", "content_id": "content_rev_eval_alpha",
                "byte_count": 10, "content_sha256": digest}
    records = build_source_manifest_from_declaration(corpus=corpus, observed=[observed])

    first = records[0]
    assert first["byte_count"] == 10
    assert type(first["byte_count"]) is int
    assert first["content_sha256"] == digest
    assert first["evidence_state"] == "NOT_OBSERVED"
    assert set(first) == MANIFEST_RECORD_FIELDS
    # The observation is a cross-check, never a record source: the projection is
    # byte-identical to the no-observation projection and no observed field is
    # copied into the record.
    assert records == build_source_manifest_from_declaration(corpus=corpus)
    for field, value in observed.items():
        if field == "revision_id":
            continue
        assert first[field] == value  # equal by declaration, not by copy
    serialized = json.dumps(first, sort_keys=True)
    assert '"MEASURED"' not in serialized
    assert str(observed["byte_count"] + 1) not in serialized


def test_manifest_refuses_observed_content_sha256_mismatch(tmp_path):
    corpus = _declaration_with_identity(tmp_path, byte_count=10, digest="a" * 64)
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "content_sha256": "b" * 64}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_MISMATCH"


def test_manifest_matched_observation_projects_declared_content_sha256_only(tmp_path):
    digest = "d" * 64
    corpus = _declaration_with_identity(tmp_path, byte_count=4096, digest=digest)
    records = build_source_manifest_from_declaration(
        corpus=corpus,
        observed=[{"revision_id": "rev_eval_alpha", "byte_count": 4096,
                   "content_sha256": digest}])
    first = records[0]
    assert first["byte_count"] == 4096
    assert first["content_sha256"] == digest
    assert first["evidence_state"] == "NOT_OBSERVED"
    assert records == build_source_manifest_from_declaration(corpus=corpus)



# ---------------------------------------------------------------------------
# measured window extent (exact rational arithmetic)
# ---------------------------------------------------------------------------

def test_measured_extent_uses_exact_rational_capture(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    revision = corpus.revision("rev_dev_probe")  # window_count == 1
    # 4000 ticks / 1000 = exactly 4.0 s -> covered.
    validate_measured_window_extent(
        revision=revision,
        captured={"duration_ts": 4000, "time_base_num": 1, "time_base_den": 1000},
    )
    # 3999/1000 is strictly below the 4 s window -> fail closed.
    with pytest.raises(media_experiment.MediaInputError) as excinfo:
        validate_measured_window_extent(
            revision=revision,
            captured={"duration_ts": 3999, "time_base_num": 1, "time_base_den": 1000},
        )
    assert excinfo.value.reason == "INVALID_WINDOW_COVERAGE"


def test_measured_extent_multi_window_and_rational_timebase(tmp_path):
    document = _declaration()
    document["revisions"][0]["window_count"] = 3
    corpus = load_authorized_local_declaration(_write(tmp_path, document))
    revision = corpus.revision("rev_eval_alpha")
    # 1001/300 s per unit: 3603 ticks covers 12.018 s >= 12 s.
    validate_measured_window_extent(
        revision=revision,
        captured={"duration_ts": 3603, "time_base_num": 1, "time_base_den": 300},
    )
    with pytest.raises(media_experiment.MediaInputError) as excinfo:
        validate_measured_window_extent(
            revision=revision,
            captured={"duration_ts": 3599, "time_base_num": 1, "time_base_den": 300},
        )
    assert excinfo.value.reason == "INVALID_WINDOW_COVERAGE"


@pytest.mark.parametrize("captured", [
    {},
    {"duration_ts": 4000.0, "time_base_num": 1, "time_base_den": 1000},
    {"duration_ts": 4000, "time_base_num": 1},
    {"duration_ts": 0, "time_base_num": 1, "time_base_den": 1000},
    {"duration_ts": 4000, "time_base_num": 1, "time_base_den": 0},
])
def test_invalid_capture_fails_closed(captured, tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    revision = corpus.revision("rev_dev_probe")
    with pytest.raises(media_experiment.MediaInputError) as excinfo:
        validate_measured_window_extent(revision=revision, captured=captured)
    assert excinfo.value.reason == "INVALID_WINDOW_COVERAGE"

# ---------------------------------------------------------------------------
# S5: manifest evidence honesty, locator hardening, declaration size quota
# ---------------------------------------------------------------------------

def test_manifest_observed_fields_are_a_closed_vocabulary():
    assert AUTHORIZED_MANIFEST_OBSERVED_FIELDS == frozenset(
        {"revision_id", "content_id", "byte_count", "content_sha256", "evidence_state"})


def test_manifest_refuses_observed_evidence_state_other_than_not_observed(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "evidence_state": "MEASURED"}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_EVIDENCE_CLASS_NOT_OBSERVED"

    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "evidence_state": "VISUALLY_OBSERVED"}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_EVIDENCE_CLASS_NOT_OBSERVED"


def test_manifest_refuses_observed_identity_that_was_not_declared(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "byte_count": 12}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_UNDECLARED"

    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "content_sha256": "a" * 64}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_IDENTITY_UNDECLARED"


def test_manifest_refuses_unknown_observed_field(tmp_path):
    corpus = load_authorized_local_declaration(_write(tmp_path, _declaration()))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        build_source_manifest_from_declaration(
            corpus=corpus,
            observed=[{"revision_id": "rev_eval_alpha", "duration_seconds": 4.0}])
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_OBSERVED_FIELD_UNKNOWN"


def test_manifest_declared_identity_is_projected_without_observation(tmp_path, monkeypatch):
    _guard_declared_sources(tmp_path, monkeypatch)
    digest = "c" * 64
    document = _declaration()
    document["revisions"][0]["declared_byte_count"] = 4096
    document["revisions"][0]["declared_content_sha256"] = digest
    corpus = load_authorized_local_declaration(_write(tmp_path, document))

    records = build_source_manifest_from_declaration(corpus=corpus)
    assert records[0]["byte_count"] == 4096
    assert records[0]["content_sha256"] == digest
    assert all(record["evidence_state"] == "NOT_OBSERVED" for record in records)
    assert records[1]["byte_count"] is None
    assert records[1]["content_sha256"] is None


@pytest.mark.parametrize("locator", [
    "media\\alpha.mp4",
    "media/alpha.mp4\x00",
    "media/alpha.mp4\n",
    "media/alpha.mp4\t",
    "media/alpha.mp4\r",
])
def test_locator_rejects_backslash_and_control_characters(tmp_path, locator):
    path = _write(tmp_path, _declaration(revisions=[
        _revision("rev_eval_alpha", locator=locator),
        _revision("rev_eval_beta"),
        _revision("rev_dev_probe", split="DEVELOPMENT", window_count=1),
    ]))
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(path)
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_LOCATOR_INVALID"


def test_declaration_size_quota_fails_closed_before_json_parse(tmp_path, monkeypatch):
    path = _write(tmp_path, b"{" + b" " * (media_experiment.AUTHORIZED_DECLARATION_MAX_BYTES + 1))
    size = path.stat().st_size

    def forbidden_loads(*args, **kwargs):
        raise AssertionError("declaration over quota must not be parsed")

    monkeypatch.setattr(media_experiment.json, "loads", forbidden_loads)
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(path)
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_DECLARATION_TOO_LARGE"
    assert excinfo.value.detail == str(size)


# ---------------------------------------------------------------------------
# S10 (R1 LOW-2): declaration policy must be exactly the D-1 local-only shape
# ---------------------------------------------------------------------------

def test_declaration_accepts_the_local_only_policy(tmp_path):
    corpus = load_authorized_local_declaration(
        _write(tmp_path, _declaration(policy={"local_only": True})))
    assert dict(corpus.policy) == {"local_only": True}


@pytest.mark.parametrize("policy", [
    {"local_only": False},
    {"local_only": "true"},
    {"local_only": 1},
    {},
    [],
    "local_only",
])
def test_declaration_refuses_non_local_only_policy(tmp_path, policy):
    if isinstance(policy, dict):
        path = _write(tmp_path, _declaration(policy=policy))
    else:
        document = _declaration()
        document["policy"] = policy
        path = _write(tmp_path, document)
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(path)
    if isinstance(policy, dict):
        assert excinfo.value.reason == "AUTHORIZED_CORPUS_POLICY_NOT_LOCAL_ONLY"
    else:
        assert excinfo.value.reason == "AUTHORIZED_CORPUS_SCHEMA_MISMATCH"


@pytest.mark.parametrize("policy, first_unknown", [
    ({"local_only": True, "cloud": True}, "cloud"),
    ({"local_only": True, "provider": "x", "network": True}, "network"),
    ({"local_only": True, "egress": {"allow": False}}, "egress"),
])
def test_declaration_refuses_unknown_policy_keys(tmp_path, policy, first_unknown):
    with pytest.raises(AuthorizedLocalError) as excinfo:
        load_authorized_local_declaration(_write(tmp_path, _declaration(policy=policy)))
    assert excinfo.value.reason == "AUTHORIZED_CORPUS_POLICY_KEY_UNKNOWN"
    assert excinfo.value.detail == first_unknown
