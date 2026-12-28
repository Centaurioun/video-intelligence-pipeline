"""Crash recovery contract for file-backed multi-source reconciliation."""
from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from vip_fvs.multi_source_lifecycle import plan_multi_source_reconciliation


class Entry:
    def __init__(self, locator: str, digest: str, revision: str):
        self.source_path = Path(locator)
        self.source_sha256 = digest
        self.revision_id = revision


class Manifest:
    def __init__(self, label: str, *entries: Entry):
        self.entries = tuple(entries)
        self.manifest_digest = hashlib.sha256(label.encode()).hexdigest()


def api():
    module = importlib.import_module("vip_fvs.multi_source_recovery")
    assert callable(getattr(module, "start_or_resume", None)), "missing start_or_resume journal behavior"
    return module


def pair():
    old = Manifest("old", Entry("A", "a" * 64, "r1"), Entry("gone", "b" * 64, "r2"))
    new = Manifest("new", Entry("A", "c" * 64, "r3"), Entry("added", "b" * 64, "r4"))
    return old, new


def test_run_journal_operation_ids_and_bytes_are_deterministic(tmp_path):
    recovery = api()
    old, new = pair()
    first_path, second_path = tmp_path / "one.json", tmp_path / "two.json"
    first = recovery.start_or_resume(first_path, old, new, generation_id="g", space_id="s")
    second = recovery.start_or_resume(second_path, old, new, generation_id="g", space_id="s")
    assert [item.operation_id for item in first.operations] == [item.operation_id for item in second.operations]
    assert first_path.read_bytes() == second_path.read_bytes()
    assert first_path.read_bytes() == json.dumps(first.to_dict(), sort_keys=True, separators=(",", ":")).encode()


def test_resume_refuses_manifest_generation_or_space_mismatch(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    with pytest.raises(recovery.JournalRefusal):
        recovery.start_or_resume(path, old, new, generation_id="other", space_id="s")
    with pytest.raises(recovery.JournalRefusal):
        recovery.start_or_resume(path, old, new, generation_id="g", space_id="other")
    with pytest.raises(recovery.JournalRefusal):
        recovery.start_or_resume(path, old, Manifest("changed", *new.entries), generation_id="g", space_id="s")


def test_crash_before_action_replays_once(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    calls = []
    def crash_before(entry):
        calls.append(str(entry.source_path))
        if str(entry.source_path) == "added":
            raise SystemExit("simulated abrupt stop before action")
        return "INDEXED"

    with pytest.raises(SystemExit, match="before action"):
        journal.run(crash_before, lambda _: None)
    assert calls == ["A", "added"]
    resumed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    resumed.run(lambda entry: (calls.append(str(entry.source_path)), "INDEXED")[1], lambda _: None)
    assert calls.count("added") == 2


def test_crash_after_side_effect_before_complete_record_converges_idempotently(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    effects = []
    def crash_after(entry):
        effects.append(str(entry.source_path))
        if str(entry.source_path) == "added":
            raise SystemExit("simulated abrupt stop after side effect")
        return "INDEXED"

    with pytest.raises(SystemExit, match="after side effect"):
        journal.run(crash_after, lambda _: None)
    resumed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    assert next(item for item in resumed.operations if item.locator == "added").state == "PENDING"
    resumed.run(lambda entry: (effects.append(str(entry.source_path)), "INDEXED")[1], lambda _: None)
    assert effects.count("added") == 2


def test_interrupted_resume_reuses_completed_and_unchanged_members_and_reports_offline_input(tmp_path):
    """A restart must reuse completed members and keep an unavailable input explicit."""
    from collections import Counter

    recovery = api()
    old = Manifest(
        "old",
        Entry("stable", "a" * 64, "stable-v1"),
        Entry("a-change", "b" * 64, "replace-v1"),
    )
    current = Manifest(
        "current",
        Entry("stable", "a" * 64, "stable-v1"),
        Entry("a-change", "c" * 64, "replace-v2"),
        Entry("offline", "d" * 64, "offline-v1"),
    )
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, current, generation_id="g", space_id="s")
    indexed = []

    def interrupt(entry):
        indexed.append(str(entry.source_path))
        if str(entry.source_path) == "a-change":
            raise SystemExit("interrupted generated build")
        return "INDEXED"

    with pytest.raises(SystemExit, match="interrupted generated build"):
        journal.run(interrupt, lambda _locator: None)

    resumed = recovery.start_or_resume(path, old, current, generation_id="g", space_id="s")

    def resume(entry):
        indexed.append(str(entry.source_path))
        if str(entry.source_path) == "offline":
            raise FileNotFoundError("generated source disconnected")
        return "SKIPPED_UNCHANGED"

    with pytest.raises(FileNotFoundError):
        resumed.run(resume, lambda _locator: None)

    final = recovery.start_or_resume(path, old, current, generation_id="g", space_id="s")
    states = Counter(item.state for item in final.operations)
    assert indexed == ["a-change", "a-change", "offline"]
    assert states == Counter({"COMPLETE": 2, "FAILED": 1})
    assert next(item for item in final.operations if item.locator == "stable").state == "COMPLETE"
    assert next(item for item in final.operations if item.locator == "offline").error == "FileNotFoundError"



def test_completed_operation_is_not_rerun_on_resume(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    calls = []
    journal.run(lambda entry: (calls.append(str(entry.source_path)), "INDEXED")[1], lambda _: None)
    before = list(calls)
    recovery.start_or_resume(path, old, new, generation_id="g", space_id="s").run(
        lambda entry: (calls.append(str(entry.source_path)), "INDEXED")[1], lambda _: None
    )
    assert calls == before


def test_corrupt_or_partial_journal_fails_closed(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    path.write_bytes(b'{"schema_version":')
    with pytest.raises(recovery.JournalRefusal):
        recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")


def test_vector_tail_recovery_remains_sqlite_authoritative_before_resume(tmp_path, monkeypatch):
    api()
    import numpy as np
    import persistent_local_index.indexer as indexer
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import SemanticSpace
    from vip_fvs.multi_source_recovery import MultiSourceRunJournal
    from vip_fvs.real_source_service import resume_multi_source_reconciliation
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    source = tmp_path / "source.bin"
    source.write_bytes(b"generated source bytes")
    source_two = tmp_path / "source-two.bin"
    source_two.write_bytes(b"second generated source bytes")
    entries = tuple(SourceManifestEntry(
        revision_id=revision, content_id=f"content:{revision}", source_path=path,
        source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        selected_stream_index=0, selection_source="generated-fixture",
        inventory_digest="1" * 64, policy_decision_ref="fixture-policy",
        custody_state="PRESERVED",
    ) for revision, path in (("rev", source), ("rev-two", source_two)))
    old = Manifest("empty")
    new = MultiSourceManifest(entries, "e" * 64)
    space = SemanticSpace(
        model_identity="generated-fixture", frozen_revision="fixture-v1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    events = []
    original_tail = indexer.reconcile_vector_tail
    original_persist = MultiSourceRunJournal._persist

    def observe_tail(*args, **kwargs):
        events.append("sqlite_tail_reconciled")
        return original_tail(*args, **kwargs)

    def observe_persist(self):
        if any(item.state == "COMPLETE" for item in self.operations):
            events.append("journal_complete")
        return original_persist(self)

    monkeypatch.setattr(indexer, "reconcile_vector_tail", observe_tail)
    monkeypatch.setattr(MultiSourceRunJournal, "_persist", observe_persist)
    monkeypatch.setattr(indexer, "probe_stream", lambda _path, **_kwargs: StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0))

    def sample(path, _interval, staging_dir, **_kwargs):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(Path(path).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    def thumbnail(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)

    def embed(paths):
        row = np.zeros((len(paths), 768), dtype=np.float32)
        row[:, 0] = 1
        return row

    resume_multi_source_reconciliation(
        tmp_path / "journal.json", old, new, index_root=tmp_path / "index",
        engine=engine, semantic_space=space, image_embedder=embed,
        authorize_source=lambda _entry: True,
    )
    assert "sqlite_tail_reconciled" in events
    assert "journal_complete" in events
    assert events.index("sqlite_tail_reconciled") < events.index("journal_complete")

    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
    from vip_fvs.multi_source_retrieval import retrieve_multi_source
    runtime = CheckedLocalSemanticRuntime(
        image_embedder=embed,
        text_embedder=lambda texts: np.tile(
            np.eye(1, 768, dtype=np.float32), (len(texts), 1)
        ),
        semantic_space=space,
        fake=True,
    )
    retrieved = retrieve_multi_source(
        tmp_path / "index", new, "generated query", runtime=runtime,
        semantic_space=space, engine=engine,
    )
    assert {item.revision_id for item in retrieved.candidates} == {"rev", "rev-two"}


def test_interrupted_changed_revision_recovery_publishes_and_retrieves_successor(tmp_path, monkeypatch):
    """A changed source survives interruption, replaces its old location, and is queryable."""
    import numpy as np
    import persistent_local_index.indexer as indexer
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import SemanticSpace
    from persistent_local_index.storage import connect_db, open_or_create_generation
    from vip_fvs.multi_source_index import index_multi_source_manifest
    from vip_fvs.real_source_service import resume_multi_source_reconciliation
    from vip_fvs.source_adapter import (
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes,
        _manifest_body,
    )
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    source = tmp_path / "replace.mp4"
    old_bytes, new_bytes = b"generated old revision", b"generated replacement revision"
    source.write_bytes(old_bytes)
    old_digest = hashlib.sha256(old_bytes).hexdigest()
    new_digest = hashlib.sha256(new_bytes).hexdigest()

    def entry(revision, digest):
        return SourceManifestEntry(
            revision_id=revision, content_id="content:replace", source_path=source,
            source_sha256=digest, selected_stream_index=0,
            selection_source="generated-fixture", inventory_digest="1" * 64,
            policy_decision_ref="fixture-policy", custody_state="PRESERVED",
        )

    old_entry = entry("replace-v1", old_digest)
    new_entry = entry("replace-v2", new_digest)

    def manifest(label, item):
        digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((item,)))).hexdigest()
        return MultiSourceManifest((item,), digest)

    previous = manifest("old", old_entry)
    current = manifest("new", new_entry)
    space = SemanticSpace(
        model_identity="generated-fixture", frozen_revision="fixture-v1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()

    def sample(path, _interval, staging_dir, **_kwargs):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(Path(path).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    monkeypatch.setattr(indexer, "probe_stream", lambda _path, **_kwargs: StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0))
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", lambda src, dst: (Path(dst).parent.mkdir(parents=True, exist_ok=True), Path(dst).write_bytes(Path(src).read_bytes())))
    embed = lambda paths: np.tile(np.eye(1, 768, dtype=np.float32), (len(paths), 1))

    index_multi_source_manifest(
        previous, index_root=tmp_path / "index", engine=engine,
        semantic_space=space, image_embedder=embed, authorize_source=lambda _entry: True,
    )
    generation = open_or_create_generation(
        tmp_path / "index", engine.build_generation_spec(space)
    )
    conn = connect_db(generation)
    assert conn.execute(
        "SELECT state FROM source_objects WHERE source_sha256=?", (old_digest,)
    ).fetchone()[0] == "COMPLETE"
    conn.close()

    source.write_bytes(new_bytes)
    fail_once = True
    original_sample = sample

    def interrupt_replacement(path, interval, staging_dir, **kwargs):
        nonlocal fail_once
        if fail_once and Path(path).read_bytes() == new_bytes:
            fail_once = False
            raise RuntimeError("controlled replacement interruption")
        return original_sample(path, interval, staging_dir, **kwargs)

    monkeypatch.setattr(indexer, "sample_one_pass", interrupt_replacement)
    journal_path, index_root = tmp_path / "recovery.json", tmp_path / "index"
    with pytest.raises(ValueError, match="SOURCE_INDEX_NOT_COMPLETE"):
        resume_multi_source_reconciliation(
            journal_path, previous, current, index_root=index_root,
            engine=engine, semantic_space=space, image_embedder=embed,
            authorize_source=lambda _entry: True,
        )

    interrupted = json.loads(journal_path.read_text())
    assert any(row["state"] == "FAILED" for row in interrupted["operations"])
    assert all(row["state"] != "COMPLETE" for row in interrupted["operations"])
    conn = connect_db(generation)
    assert conn.execute(
        "SELECT source_sha256 FROM source_locations WHERE path=?", (str(source),)
    ).fetchone()[0] == old_digest
    assert conn.execute(
        "SELECT COUNT(*) FROM source_objects WHERE source_sha256=? AND state='COMPLETE'",
        (new_digest,),
    ).fetchone()[0] == 0
    conn.close()

    monkeypatch.setattr(indexer, "sample_one_pass", original_sample)
    journal = resume_multi_source_reconciliation(
        journal_path, previous, current, index_root=index_root,
        engine=engine, semantic_space=space, image_embedder=embed,
        authorize_source=lambda _entry: True,
    )
    assert all(row.state == "COMPLETE" for row in journal.operations)
    conn = connect_db(generation)
    assert conn.execute(
        "SELECT source_sha256 FROM source_locations WHERE path=?", (str(source),)
    ).fetchone()[0] == new_digest
    assert conn.execute(
        "SELECT state FROM source_objects WHERE source_sha256=?", (new_digest,)
    ).fetchone()[0] == "COMPLETE"
    conn.close()

    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
    runtime = CheckedLocalSemanticRuntime(
        image_embedder=embed,
        text_embedder=lambda texts: np.tile(np.eye(1, 768, dtype=np.float32), (len(texts), 1)),
        semantic_space=space, fake=True,
    )
    from vip_fvs.multi_source_retrieval import retrieve_multi_source
    retrieved = retrieve_multi_source(
        index_root, current, "generated successor query", runtime=runtime,
        semantic_space=space, engine=engine,
    )
    assert [(item.revision_id, item.source_sha256) for item in retrieved.candidates] == [
        ("replace-v2", new_digest)
    ]


def test_failed_and_deferred_operations_remain_explicit_and_resumable(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    with pytest.raises(RuntimeError):
        journal.run(lambda entry: (_ for _ in ()).throw(RuntimeError("/private/archive/secret.mp4")), lambda _: None)
    assert "/private/archive/secret.mp4" not in path.read_text(encoding="utf-8")
    observed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    assert any(item.state == "FAILED" for item in observed.operations)
    assert any(item.state == "DEFERRED" for item in observed.operations)
    observed.run(lambda entry: "INDEXED", lambda _: None)
    assert all(item.state == "COMPLETE" for item in observed.operations)


def test_refused_writer_error_detail_is_not_persisted(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    secret = "/private/archive/secret.mp4"
    outcome = SimpleNamespace(disposition="REFUSED", error=secret)
    with pytest.raises(RuntimeError, match="REFUSED"):
        journal.run(lambda _entry: outcome, lambda _locator: None)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert secret not in path.read_text(encoding="utf-8")
    assert next(row for row in payload["operations"] if row["action"] == "CHANGED")["error"] == "REFUSED"


@pytest.mark.parametrize("unknown", [None, "UNRECOGNIZED", "FUTURE_SUCCESS"])
def test_unknown_index_result_never_completes_replacement_or_removes_old_location(tmp_path, unknown):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    removed = []

    with pytest.raises(RuntimeError, match="UNKNOWN_INDEX_DISPOSITION"):
        journal.run(lambda _entry: unknown, removed.append)

    assert removed == []
    operations = json.loads(path.read_text(encoding="utf-8"))["operations"]
    assert all(row["state"] in {"FAILED", "DEFERRED"} for row in operations)
    assert all(row["error"] != str(unknown) for row in operations)


def test_success_disposition_with_error_never_removes_old_location(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    removed = []
    secret = "/private/archive/secret.mp4"

    with pytest.raises(RuntimeError, match="INDEX_RESULT_ERROR"):
        journal.run(lambda _entry: SimpleNamespace(disposition="INDEXED", error=secret), removed.append)

    assert removed == []
    payload = path.read_text(encoding="utf-8")
    assert secret not in payload
    operations = json.loads(payload)["operations"]
    assert all(row["state"] in {"FAILED", "DEFERRED"} for row in operations)
    assert all(row["error"] != secret for row in operations)


def test_unknown_writer_disposition_blocks_removal_and_manifest_binding(tmp_path, monkeypatch):
    from persistent_local_index import indexer
    from vip_fvs import multi_source_index, real_source_service

    digest = "a" * 64
    previous = _canonical_candidate_manifest(tmp_path / "old.mp4", digest, "old-revision")
    current = _canonical_candidate_manifest(tmp_path / "new.mp4", digest, "new-revision")
    spec = SimpleNamespace(generation_id="generation", space_id="space")
    calls = []

    class Engine:
        def build_generation_spec(self, _space):
            return spec

    def unknown_disposition(one, **_kwargs):
        entry = one.entries[0]
        row = multi_source_index.MultiSourceEntryResult(
            entry.revision_id, entry.source_path, entry.source_sha256,
            "UNRECOGNIZED", 0, 1, None,
        )
        return multi_source_index.MultiSourceIndexResult(
            one.manifest_digest, spec.generation_id, spec.space_id, (row,),
        )

    monkeypatch.setattr(multi_source_index, "index_multi_source_manifest", unknown_disposition)
    monkeypatch.setattr(multi_source_index, "_bind_completed_manifest", lambda *_args: calls.append("BIND"))
    monkeypatch.setattr(indexer, "remove_source_location", lambda *_args: calls.append("REMOVE"))
    journal_path = tmp_path / "journal.json"
    with pytest.raises(ValueError, match="SOURCE_INDEX_NOT_COMPLETE"):
        real_source_service.resume_multi_source_reconciliation(
            journal_path, previous, current, index_root=tmp_path / "index",
            engine=Engine(), semantic_space=object(), image_embedder=object(),
            authorize_source=lambda _entry: True,
        )
    assert calls == []
    operations = json.loads(journal_path.read_text(encoding="utf-8"))["operations"]
    assert [item["state"] for item in operations] == ["FAILED", "DEFERRED"]


def test_service_forwards_trusted_synthetic_preflight_to_recovery_before_journal(tmp_path, monkeypatch):
    from vip_fvs import real_source_service
    from vip_fvs.corpus_admission import CorpusAdmissionError

    source = tmp_path / "candidate.bin"
    source.write_bytes(b"synthetic candidate")
    current = _canonical_candidate_manifest(source, hashlib.sha256(source.read_bytes()).hexdigest(), "candidate-c")
    previous = Manifest("empty")
    attestation, authorization = _admission_fixture_for_digest(current.entries[0].source_sha256)
    spec = SimpleNamespace(generation_id="generation", space_id="space")

    class Engine:
        def build_generation_spec(self, _space):
            return spec

    calls = []
    def should_not_start(*args, **kwargs):
        calls.append((args, kwargs))
        raise CorpusAdmissionError("CORPUS_SEPARATION_DECLARATION_INVALID")

    monkeypatch.setattr("vip_fvs.multi_source_recovery.start_or_resume", should_not_start)
    journal_path = tmp_path / "journal.json"
    with pytest.raises(CorpusAdmissionError, match="CORPUS_SEPARATION_DECLARATION_INVALID"):
        real_source_service.resume_multi_source_reconciliation(
            journal_path, previous, current, index_root=tmp_path / "index",
            engine=Engine(), semantic_space=object(), image_embedder=object(),
            authorize_source=lambda _entry: True,
            synthetic_attestations=(attestation,),
            synthetic_authorizations=(authorization,),
        )

    assert len(calls) == 1
    assert calls[0][1] == {
        "generation_id": "generation", "space_id": "space",
        "synthetic_attestations": (attestation,),
        "synthetic_authorizations": (authorization,),
        "authorize_source": calls[0][1]["authorize_source"],
        "preflight_output_root": tmp_path / "index",
    }
    assert calls[0][1]["authorize_source"](current.entries[0]) is True
    assert not journal_path.exists()
    assert not (tmp_path / "index").exists()


@pytest.mark.parametrize("case", ["missing_authorization", "invalid_authorization", "stale_source"])
def test_service_refuses_invalid_synthetic_preflight_before_journal_or_index(tmp_path, case):
    from vip_fvs import real_source_service

    source = tmp_path / "candidate.bin"
    source.write_bytes(b"synthetic candidate")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    current = _canonical_candidate_manifest(source, digest, "candidate-c")
    previous = Manifest("empty")
    attestation, authorization = _admission_fixture_for_digest(digest)
    attestations = (attestation,)
    authorizations = (authorization,)
    if case == "missing_authorization":
        authorizations = None
    elif case == "invalid_authorization":
        authorizations = ({**authorization, "source_sha256": "f" * 64},)
    elif case == "stale_source":
        source.write_bytes(b"changed after attestation")
    spec = SimpleNamespace(generation_id="generation", space_id="space")

    class Engine:
        def build_generation_spec(self, _space):
            return spec

    callbacks = []
    journal_path, index_root = tmp_path / "journal.json", tmp_path / "index"
    with pytest.raises(ValueError, match="CORPUS_SEPARATION_"):
        real_source_service.resume_multi_source_reconciliation(
            journal_path, previous, current, index_root=index_root,
            engine=Engine(), semantic_space=object(), image_embedder=object(),
            authorize_source=lambda _entry: callbacks.append("authorize") or True,
            synthetic_attestations=attestations,
            synthetic_authorizations=authorizations,
        )
    assert callbacks == (["authorize"] if case == "stale_source" else [])
    assert not journal_path.exists()
    assert not index_root.exists()


def test_service_performs_authorized_synthetic_reconciliation_and_binds_manifest(tmp_path, monkeypatch):
    import numpy as np
    import persistent_local_index.indexer as indexer
    from vip_fvs.multi_source_index import _read_manifest_binding
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import SemanticSpace
    from vip_fvs.real_source_service import resume_multi_source_reconciliation
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    source = tmp_path / "candidate.bin"
    source.write_bytes(b"synthetic candidate bytes")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    entry = SourceManifestEntry(
        revision_id="candidate-c", content_id="content:candidate-c", source_path=source,
        source_sha256=digest, selected_stream_index=0, selection_source="generated-fixture",
        inventory_digest="1" * 64, policy_decision_ref="synthetic-policy",
        custody_state="PRESERVED",
    )
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest()
    current = MultiSourceManifest((entry,), manifest_digest)
    previous = Manifest("empty")
    attestation, authorization = _valid_admission_for_entry(entry)
    space = SemanticSpace(
        model_identity="generated-fixture", frozen_revision="fixture-v1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    monkeypatch.setattr(indexer, "probe_stream", lambda _path, **_kwargs: StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0))

    def sample(path, _interval, staging_dir, **_kwargs):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(Path(path).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    def thumbnail(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    def embed(paths):
        row = np.zeros((len(paths), 768), dtype=np.float32)
        row[:, 0] = 1
        return row

    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    journal_path, index_root = tmp_path / "journal.json", tmp_path / "index"
    journal = resume_multi_source_reconciliation(
        journal_path, previous, current, index_root=index_root,
        engine=engine, semantic_space=space, image_embedder=embed,
        authorize_source=lambda _entry: True,
        synthetic_attestations=(attestation,), synthetic_authorizations=(authorization,),
    )

    assert journal.operations[0].state == "COMPLETE"
    assert _read_manifest_binding(index_root) == {
        "schema_version": "vip_fvs.multi_source_index_binding.v1",
        "manifest_digest": manifest_digest,
        "generation_id": engine.build_generation_spec(space).generation_id,
        "space_id": engine.build_generation_spec(space).space_id,
    }
    assert index_root.exists()
    assert journal_path.exists()


def _admission_fixture():
    unit_path = str(Path(__file__).resolve().parents[1] / "unit")
    inserted = unit_path not in sys.path
    if inserted:
        sys.path.insert(0, unit_path)
    try:
        p2_fixture = importlib.import_module("test_corpus_admission")
        return p2_fixture._valid_synthetic_attestation()
    finally:
        if inserted:
            sys.path.remove(unit_path)


def _admission_fixture_for_digest(digest: str):
    unit_path = str(Path(__file__).resolve().parents[1] / "unit")
    inserted = unit_path not in sys.path
    if inserted:
        sys.path.insert(0, unit_path)
    try:
        p2_fixture = importlib.import_module("test_corpus_admission")
        return p2_fixture._valid_synthetic_attestation(source_sha256=digest)
    finally:
        if inserted:
            sys.path.remove(unit_path)


def _valid_admission_for_entry(entry):
    if importlib.util.find_spec("tests.vip_fvs.fixtures.synthetic_corpus_separation") is None:
        assert entry.revision_id == "candidate-c"
        return _admission_fixture_for_digest(entry.source_sha256)
    from vip_fvs import corpus_separation as cs
    from tests.vip_fvs.fixtures.synthetic_corpus_separation import evidence, reference, trust_policy

    source_evidence = evidence()
    source_evidence["candidate"] = {
        "revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256,
    }
    source_evidence["candidate_relation"]["nodes"] = [
        entry.revision_id if node == "candidate-c" else node
        for node in source_evidence["candidate_relation"]["nodes"]
    ]
    ref = reference()
    authorization = {
        "schema_version": "vip_fvs.pilot_authorization.v2",
        "source_revision_id": entry.revision_id,
        "source_sha256": entry.source_sha256,
        "corpus_separation_ref": ref,
    }
    for key, expected in (
        ("authorization_scope_digest", cs.authorization_scope_digest(authorization)),
        ("inventory_digest", source_evidence["inventory"]["digest"]),
        ("split_digest", hashlib.sha256(cs.canonical_bytes(source_evidence["split"])).hexdigest()),
        ("gate0_relation_digest", source_evidence["relation_inventory"]["digest"]),
    ):
        if source_evidence["candidate_relation"][key] == "0" * 64:
            source_evidence["candidate_relation"][key] = expected
    ref["canonical_content_sha256"] = hashlib.sha256(cs.canonical_bytes(source_evidence)).hexdigest()
    ref["issuer_policy_ref"] = source_evidence["issuer_policy_ref"]
    authorization["corpus_separation_ref"] = ref
    attestation = cs.verify_synthetic(
        source_evidence, ref, authorization=authorization,
        checked_at="2026-01-01T00:00:00Z", trust_policy=trust_policy,
    )
    return attestation, authorization


def _canonical_candidate_manifest(source: Path, digest: str, revision: str):
    from vip_fvs.source_adapter import (
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
    )

    entry = SourceManifestEntry(
        revision_id=revision, content_id=f"content:{revision}", source_path=source,
        source_sha256=digest, selected_stream_index=0, selection_source="generated-fixture",
        inventory_digest="1" * 64, policy_decision_ref="synthetic-policy",
        custody_state="PRESERVED",
    )
    entries = (entry,)
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(entries))).hexdigest()
    return MultiSourceManifest(entries, manifest_digest)


def test_opt_in_resume_refuses_stale_batch_before_journal_creation(tmp_path):
    recovery = api()
    attestation, authorization = _admission_fixture()
    source = tmp_path / "candidate.bin"
    source.write_bytes(b"stale bytes")
    old = Manifest("old", Entry("removed", "a" * 64, "old-revision"))
    current = _canonical_candidate_manifest(source, "d" * 64, "candidate-c")
    journal_path = tmp_path / "journal.json"
    with pytest.raises(ValueError, match="CORPUS_SEPARATION_"):
        recovery.start_or_resume(
            journal_path, old, current, generation_id="g", space_id="s",
            synthetic_attestations=(attestation,), synthetic_authorizations=(authorization,),
            authorize_source=lambda _entry: True, preflight_output_root=tmp_path / "index",
        )
    assert not journal_path.exists()
    assert not (tmp_path / "index").exists()


def test_opt_in_replay_rechecks_digest_before_journal_or_callbacks(tmp_path, monkeypatch):
    recovery = api()
    attestation, authorization = _admission_fixture()
    source = tmp_path / "candidate.bin"
    source.write_bytes(b"fixture")
    old = Manifest("old", Entry("removed", "a" * 64, "old-revision"))
    current = _canonical_candidate_manifest(source, "d" * 64, "candidate-c")
    monkeypatch.setattr("vip_fvs.multi_source_index._digest_file", lambda _path: "d" * 64)
    kwargs = dict(
        generation_id="g", space_id="s", synthetic_attestations=(attestation,),
        synthetic_authorizations=(authorization,), authorize_source=lambda _entry: True,
        preflight_output_root=tmp_path / "index",
    )
    journal = recovery.start_or_resume(tmp_path / "journal.json", old, current, **kwargs)
    before = journal.path.read_bytes()
    monkeypatch.setattr("vip_fvs.multi_source_index._digest_file", lambda _path: "f" * 64)
    calls = []
    with pytest.raises(ValueError, match="CORPUS_SEPARATION_"):
        journal.run(lambda _entry: calls.append("index"), lambda _locator: calls.append("remove"))
    assert calls == []
    assert journal.path.read_bytes() == before


def _scaled_manifest_pair(n_total: int, k_mutated: int):
    old_entries = []
    new_entries = []
    n_changed = k_mutated // 2
    n_added = k_mutated // 4
    n_removed = k_mutated - n_changed - n_added
    n_unchanged = n_total - n_changed - n_added

    for idx in range(n_unchanged):
        digest = hashlib.sha256(f"unchanged-{idx}".encode()).hexdigest()
        entry = Entry(f"vid/unchanged_{idx:04d}.mp4", digest, f"rev-u-{idx}")
        old_entries.append(entry)
        new_entries.append(entry)

    for idx in range(n_changed):
        old_digest = hashlib.sha256(f"changed-old-{idx}".encode()).hexdigest()
        new_digest = hashlib.sha256(f"changed-new-{idx}".encode()).hexdigest()
        old_entries.append(Entry(f"vid/changed_{idx:04d}.mp4", old_digest, f"rev-co-{idx}"))
        new_entries.append(Entry(f"vid/changed_{idx:04d}.mp4", new_digest, f"rev-cn-{idx}"))

    for idx in range(n_added):
        new_digest = hashlib.sha256(f"added-{idx}".encode()).hexdigest()
        new_entries.append(Entry(f"vid/added_{idx:04d}.mp4", new_digest, f"rev-a-{idx}"))

    for idx in range(n_removed):
        old_digest = hashlib.sha256(f"removed-{idx}".encode()).hexdigest()
        old_entries.append(Entry(f"vid/removed_{idx:04d}.mp4", old_digest, f"rev-r-{idx}"))

    return Manifest(f"old-{n_total}-{k_mutated}", *old_entries), Manifest(f"new-{n_total}-{k_mutated}", *new_entries)


class _CountingStream:
    def __init__(self, inner, stats):
        self._inner = inner
        self._stats = stats

    def write(self, data):
        self._stats["bytes"] += len(data)
        return self._inner.write(data)

    def __enter__(self):
        self._inner.__enter__()
        return self

    def __exit__(self, *args):
        return self._inner.__exit__(*args)

    def __getattr__(self, name):
        return getattr(self._inner, name)


def _is_under_root(file, root: Path) -> bool:
    try:
        return Path(file).resolve().is_relative_to(root.resolve())
    except (TypeError, OSError):
        return False


def _instrument_journal_io(monkeypatch, root: Path):
    import builtins
    import os

    stats = {"fsync": 0, "bytes": 0}
    real_fsync = os.fsync
    real_fdopen = os.fdopen
    real_open = builtins.open

    def counted_fsync(fd):
        stats["fsync"] += 1
        return real_fsync(fd)

    def counted_fdopen(fd, *args, **kwargs):
        return _CountingStream(real_fdopen(fd, *args, **kwargs), stats)

    def counted_open(file, mode="r", *args, **kwargs):
        stream = real_open(file, mode, *args, **kwargs)
        if _is_under_root(file, root) and any(flag in mode for flag in ("w", "a", "+")):
            return _CountingStream(stream, stats)
        return stream

    monkeypatch.setattr(os, "fsync", counted_fsync)
    monkeypatch.setattr(os, "fdopen", counted_fdopen)
    monkeypatch.setattr(builtins, "open", counted_open)
    return stats


def test_incremental_noop_reconciliation_scales_linearly_for_1000_sources(tmp_path, monkeypatch):
    recovery = api()
    old, new = _scaled_manifest_pair(n_total=1000, k_mutated=0)
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    snapshot_size = path.stat().st_size

    stats = _instrument_journal_io(monkeypatch, tmp_path)
    calls = []
    journal.run(lambda entry: calls.append(("index", entry)), lambda loc: calls.append(("remove", loc)))

    assert calls == []
    assert all(item.state == "COMPLETE" for item in journal.operations)
    assert not journal.transition_log_path.exists()
    # At most one snapshot write (file fsync + directory fsync), O(N) bytes.
    assert stats["fsync"] <= 2
    assert stats["bytes"] == path.stat().st_size
    assert stats["bytes"] < 2 * snapshot_size
    assert path.read_bytes() == json.dumps(journal.to_dict(), sort_keys=True, separators=(",", ":")).encode("utf-8")


def test_mutated_reconciliation_scales_linearly_for_1000_sources_50_mutations(tmp_path, monkeypatch):
    recovery = api()
    old, new = _scaled_manifest_pair(n_total=1000, k_mutated=50)
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    snapshot_size = path.stat().st_size

    stats = _instrument_journal_io(monkeypatch, tmp_path)
    indexed = []
    removed = []
    journal.run(
        lambda entry: (indexed.append(str(entry.source_path)), "INDEXED")[1],
        lambda loc: removed.append(loc),
    )

    assert len(indexed) + len(removed) == 50
    assert all(item.state == "COMPLETE" for item in journal.operations)
    assert not journal.transition_log_path.exists()
    # O(k) fsyncs: 2*k transitions + O(1) for sidecar creation, unchanged batch, and final compaction.
    assert stats["fsync"] <= 2 * 50 + 10
    # O(N+k) bytes: one batched unchanged record + 2*k tiny transitions + one final compacted snapshot.
    assert stats["bytes"] < 3 * snapshot_size
    assert path.read_bytes() == json.dumps(journal.to_dict(), sort_keys=True, separators=(",", ":")).encode("utf-8")


def test_crash_after_compaction_before_sidecar_unlink_folds_idempotently(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")

    # Simulate crash mid-run so a valid sidecar exists, then finish and keep a copy of the sidecar
    # after compaction to simulate crash between _persist() and sidecar.unlink().
    def crash_on_second(entry):
        if str(entry.source_path) == "added":
            raise SystemExit("crash before added")
        return "INDEXED"

    with pytest.raises(SystemExit):
        journal.run(crash_on_second, lambda _: None)
    assert journal.transition_log_path.exists()

    # Complete the run cleanly, capturing the sidecar right before compaction unlinks it.
    resumed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    captured_sidecar = {}
    original_compact = resumed._compact_and_cleanup

    def capture_and_compact():
        captured_sidecar["bytes"] = resumed.transition_log_path.read_bytes()
        original_compact()

    resumed._compact_and_cleanup = capture_and_compact
    resumed.run(lambda _entry: "INDEXED", lambda _loc: None)
    assert not resumed.transition_log_path.exists()

    # Restore the sidecar to simulate crash after compacted snapshot write but before unlink.
    resumed.transition_log_path.write_bytes(captured_sidecar["bytes"])
    reopened = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    assert all(item.state == "COMPLETE" for item in reopened.operations)

    calls = []
    reopened.run(lambda entry: calls.append(("index", entry)), lambda loc: calls.append(("remove", loc)))
    assert calls == []
    assert not reopened.transition_log_path.exists()


def test_crash_after_compaction_with_conflicting_sidecar_fails_closed(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")

    # Produce a valid sidecar where "added" ended in PENDING (crash mid-run).
    def crash_on_added(entry):
        if str(entry.source_path) == "added":
            raise SystemExit("crash")
        return "INDEXED"

    with pytest.raises(SystemExit):
        journal.run(crash_on_added, lambda _: None)
    stale_sidecar_bytes = journal.transition_log_path.read_bytes()

    # Complete cleanly so base snapshot is compacted (all COMPLETE).
    resumed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
    resumed.run(lambda _entry: "INDEXED", lambda _loc: None)
    assert not resumed.transition_log_path.exists()

    # Plant the stale sidecar next to the compacted snapshot -> must refuse!
    resumed.transition_log_path.write_bytes(stale_sidecar_bytes)
    with pytest.raises(recovery.JournalRefusal):
        recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")


def _create_crashed_sidecar_fixture(tmp_path):
    recovery = api()
    old, new = pair()
    path = tmp_path / "journal.json"
    journal = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")

    def crash_on_added(entry):
        if str(entry.source_path) == "added":
            raise SystemExit("crash")
        return "INDEXED"

    with pytest.raises(SystemExit):
        journal.run(crash_on_added, lambda _: None)
    assert journal.transition_log_path.exists()
    return recovery, old, new, path, journal.transition_log_path


def _write_sidecar_lines(sidecar: Path, lines: list[bytes]) -> None:
    sidecar.write_bytes(b"\n".join(lines) + b"\n")


def _corrupt_last_entry_unsigned(recovery, sidecar: Path, lines: list[bytes], updates: dict[str, object]) -> None:
    entry = json.loads(lines[-1].decode("utf-8"))
    entry.update(updates)
    lines[-1] = recovery._canonical(entry)
    _write_sidecar_lines(sidecar, lines)


def _corrupt_header_field(recovery, sidecar: Path, lines: list[bytes], updates: dict[str, object]) -> None:
    hdr = json.loads(lines[0].decode("utf-8"))
    hdr.pop("checksum")
    hdr.update(updates)
    lines[0] = recovery._signed_line(hdr).rstrip(b"\n")
    _write_sidecar_lines(sidecar, lines)


def _corrupt_foreign_operation_id(recovery, sidecar: Path, lines: list[bytes]) -> None:
    forged_body = {
        "kind": "transition",
        "operation_id": "f" * 64,
        "state": "COMPLETE",
        "error": None,
    }
    lines.append(recovery._signed_line(forged_body).rstrip(b"\n"))
    _write_sidecar_lines(sidecar, lines)


def _corrupt_extra_schema_key(recovery, sidecar: Path, lines: list[bytes]) -> None:
    entry = json.loads(lines[-1].decode("utf-8"))
    entry.pop("checksum")
    entry["unexpected"] = True
    lines[-1] = recovery._signed_line(entry).rstrip(b"\n")
    _write_sidecar_lines(sidecar, lines)


_SIDECAR_CORRUPTORS = {
    "truncated_no_newline": lambda _r, sidecar, lines: sidecar.write_bytes(b"\n".join(lines)),
    "truncated_partial_json": lambda _r, sidecar, lines: sidecar.write_bytes(
        b"\n".join(lines) + b'\n{"kind":"transition","state":'
    ),
    "altered_checksum": lambda r, s, lines: _corrupt_last_entry_unsigned(r, s, lines, {"checksum": "0" * 64}),
    "tampered_state_stale_checksum": lambda r, s, lines: _corrupt_last_entry_unsigned(r, s, lines, {"state": "COMPLETE"}),
    "foreign_operation_id": _corrupt_foreign_operation_id,
    "mismatched_header_generation": lambda r, s, lines: _corrupt_header_field(r, s, lines, {"generation_id": "wrong-gen"}),
    "mismatched_header_space": lambda r, s, lines: _corrupt_header_field(r, s, lines, {"space_id": "wrong-space"}),
    "mismatched_header_manifest": lambda r, s, lines: _corrupt_header_field(r, s, lines, {"current_manifest_digest": "0" * 64}),
    "extra_schema_key": _corrupt_extra_schema_key,
    "empty_sidecar": lambda _r, sidecar, _lines: sidecar.write_bytes(b""),
}


@pytest.mark.parametrize("corruption", list(_SIDECAR_CORRUPTORS))
def test_adversarial_sidecar_corruption_refuses_without_callbacks(tmp_path, corruption):
    recovery, old, new, path, sidecar = _create_crashed_sidecar_fixture(tmp_path)
    lines = sidecar.read_bytes().splitlines()
    _SIDECAR_CORRUPTORS[corruption](recovery, sidecar, lines)

    callbacks = []
    with pytest.raises(recovery.JournalRefusal):
        resumed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
        resumed.run(lambda e: callbacks.append(e), lambda loc: callbacks.append(loc))
    assert callbacks == []


def test_orphan_sidecar_without_base_journal_fails_closed(tmp_path):
    recovery, old, new, path, sidecar = _create_crashed_sidecar_fixture(tmp_path)
    path.unlink()
    assert sidecar.exists()
    callbacks = []
    with pytest.raises(recovery.JournalRefusal):
        resumed = recovery.start_or_resume(path, old, new, generation_id="g", space_id="s")
        resumed.run(lambda e: callbacks.append(e), lambda loc: callbacks.append(loc))
    assert callbacks == []


def test_desktop_startup_recovery_binds_plan_and_dispatches_only_startup_authority(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from vip_fvs.desktop_workspace import DesktopWorkspace, load_synthetic_recovery_startup
    from vip_fvs.source_adapter import (
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
        save_multi_source_manifest,
    )

    source = tmp_path / "desktop-source.bin"
    source.write_bytes(b"desktop synthetic source")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    entry = SourceManifestEntry(
        revision_id="candidate-c", content_id="content:candidate-c", source_path=source,
        source_sha256=digest, selected_stream_index=0, selection_source="generated-fixture",
        inventory_digest="1" * 64, policy_decision_ref="synthetic-policy", custody_state="PRESERVED",
    )
    current = MultiSourceManifest(
        (entry,), hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest(),
    )
    previous = current
    index_root = tmp_path / "index"
    index_root.mkdir()
    current_path, previous_path = tmp_path / "current.json", tmp_path / "previous.json"
    save_multi_source_manifest(current, current_path)
    save_multi_source_manifest(previous, previous_path)
    attestation, authorization = _valid_admission_for_entry(entry)
    attestation_path, binding_path = tmp_path / "attestation.json", tmp_path / "binding.json"
    attestation_path.write_text(json.dumps(attestation), encoding="utf-8")
    binding_path.write_text(json.dumps({
        "revision_id": entry.revision_id, "source_sha256": digest,
        "authorization": authorization, "locator": str(source),
    }), encoding="utf-8")
    config_path = tmp_path / "recovery-config.json"
    journal_path = index_root / "multi-source-recovery.json"
    config_path.write_text(json.dumps({
        "previous_manifest": str(previous_path), "journal_path": str(journal_path),
        "permitted_output_root": str(index_root),
        "attestation_paths": [str(attestation_path)], "binding_paths": [str(binding_path)],
    }), encoding="utf-8")
    context = SimpleNamespace(
        manifest=current, index_root=index_root, engine=object(), semantic_space=object(),
        runtime=SimpleNamespace(image_embedder=object()), preview_cache_root=None,
    )
    startup = load_synthetic_recovery_startup(context, config_path)
    assert startup is not None
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3", startup)
    assert workspace.index_manager()["mutation_capability"] == "AUTHORIZED_SYNTHETIC_RECOVERY"
    calls = []

    def resume(path, old, new, **kwargs):
        calls.append((path, old, new, kwargs))
        return SimpleNamespace(operations=[SimpleNamespace(state="COMPLETE")])

    monkeypatch.setattr("vip_fvs.real_source_service.resume_multi_source_reconciliation", resume)
    result = workspace.reconcile_index()
    assert result == {"status": "OK", "operation_count": 1, "complete_count": 1, "deferred_count": 0}
    assert calls[0][0] == journal_path
    assert calls[0][1].manifest_digest == previous.manifest_digest
    assert calls[0][2].manifest_digest == current.manifest_digest
    assert calls[0][3]["synthetic_attestations"] == (attestation,)
    assert calls[0][3]["synthetic_authorizations"] == (authorization,)
    assert calls[0][3]["authorize_source"](entry) is True
    assert calls[0][3]["index_root"] == index_root
    workspace.close()


def test_desktop_startup_recovery_keeps_changed_source_unavailable_without_journal_mutation(tmp_path):
    from types import SimpleNamespace
    from vip_fvs.desktop_workspace import DesktopWorkspace, load_synthetic_recovery_startup
    from vip_fvs.source_adapter import (
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
        save_multi_source_manifest,
    )

    source = tmp_path / "changed-source.bin"
    source.write_bytes(b"source bytes authorized initially")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    entry = SourceManifestEntry(
        revision_id="candidate-c", content_id="content:candidate-c", source_path=source,
        source_sha256=digest, selected_stream_index=0, selection_source="generated-fixture",
        inventory_digest="1" * 64, policy_decision_ref="synthetic-policy", custody_state="PRESERVED",
    )
    current = MultiSourceManifest(
        (entry,), hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest(),
    )
    previous = current
    index_root = tmp_path / "index"
    index_root.mkdir()
    current_path, previous_path = tmp_path / "current.json", tmp_path / "previous.json"
    save_multi_source_manifest(current, current_path)
    save_multi_source_manifest(previous, previous_path)
    attestation, authorization = _valid_admission_for_entry(entry)
    source.write_bytes(b"source changed after startup authorization")
    attestation_path, binding_path = tmp_path / "attestation.json", tmp_path / "binding.json"
    attestation_path.write_text(json.dumps(attestation), encoding="utf-8")
    binding_path.write_text(json.dumps({
        "revision_id": entry.revision_id, "source_sha256": digest,
        "authorization": authorization, "locator": str(source),
    }), encoding="utf-8")
    journal_path = index_root / "multi-source-recovery.json"
    config_path = tmp_path / "recovery-config.json"
    config_path.write_text(json.dumps({
        "previous_manifest": str(previous_path), "journal_path": str(journal_path),
        "permitted_output_root": str(index_root),
        "attestation_paths": [str(attestation_path)], "binding_paths": [str(binding_path)],
    }), encoding="utf-8")
    context = SimpleNamespace(manifest=current, index_root=index_root, preview_cache_root=None)

    startup = load_synthetic_recovery_startup(context, config_path)
    workspace = DesktopWorkspace(context, tmp_path / "collections.sqlite3", startup)
    assert startup is None
    assert workspace.index_manager()["mutation_capability"] == "UNAVAILABLE_WITHOUT_TRUSTED_SYNTHETIC_AUTHORIZATION"
    assert workspace.reconcile_index()["error_code"] == "SYNTHETIC_RECOVERY_UNAVAILABLE"
    assert not journal_path.exists()
    assert not (index_root / "manifest-binding.json").exists()
    workspace.close()


def test_multi_entry_initial_build_interruption_and_resume_binds_without_reindexing_completed_entry(
    tmp_path, monkeypatch,
):
    """Initial multi-entry build (empty previous_manifest) survives interruption and resumes cleanly."""
    import numpy as np
    import persistent_local_index.indexer as indexer
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import SemanticSpace
    from persistent_local_index.storage import connect_db, open_or_create_generation
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
    from vip_fvs.multi_source_index import _read_manifest_binding
    from vip_fvs.multi_source_retrieval import retrieve_multi_source
    from vip_fvs.real_source_service import resume_multi_source_reconciliation
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import (
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
    )

    sources = []
    entries = []
    for idx in (1, 2, 3):
        src = tmp_path / f"initial-{idx}.bin"
        src.write_bytes(f"synthetic initial entry {idx}".encode("utf-8"))
        digest = hashlib.sha256(src.read_bytes()).hexdigest()
        entry = SourceManifestEntry(
            revision_id=f"initial-rev-{idx}",
            content_id=f"content:initial-{idx}",
            source_path=src,
            source_sha256=digest,
            selected_stream_index=0,
            selection_source="generated-fixture",
            inventory_digest="1" * 64,
            policy_decision_ref="fixture-policy",
            custody_state="PRESERVED",
        )
        sources.append(src)
        entries.append(entry)

    entries_tuple = tuple(entries)
    current = MultiSourceManifest(
        entries_tuple,
        hashlib.sha256(_canonical_manifest_bytes(_manifest_body(entries_tuple))).hexdigest(),
    )
    previous = Manifest("empty")
    assert previous.entries == ()
    assert previous.manifest_digest != current.manifest_digest

    space = SemanticSpace(
        model_identity="generated-fixture", frozen_revision="fixture-v1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    spec = engine.build_generation_spec(space)

    bytes_to_source = {src.read_bytes(): src for src in sources}
    sampled: list[Path] = []
    interrupt_on_second = True

    def sample(path, _interval, staging_dir, **_kwargs):
        resolved = Path(path)
        payload = resolved.read_bytes()
        sampled.append(bytes_to_source[payload])
        if interrupt_on_second and bytes_to_source[payload] == sources[1]:
            raise SystemExit("controlled initial-build interruption")
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(payload)
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    def thumbnail(src, dst):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(Path(src).read_bytes())

    def embed(paths):
        row = np.zeros((len(paths), 768), dtype=np.float32)
        row[:, 0] = 1
        return row

    monkeypatch.setattr(indexer, "probe_stream", lambda _path, **_kwargs: StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0))
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)

    journal_path, index_root = tmp_path / "journal.json", tmp_path / "index"

    with pytest.raises(SystemExit, match="controlled initial-build interruption"):
        resume_multi_source_reconciliation(
            journal_path, previous, current, index_root=index_root,
            engine=engine, semantic_space=space, image_embedder=embed,
            authorize_source=lambda _entry: True,
        )

    assert sampled == [sources[0], sources[1]]
    interrupted = api().start_or_resume(
        journal_path, previous, current, generation_id=spec.generation_id, space_id=spec.space_id,
    )
    assert [op.state for op in interrupted.operations] == ["COMPLETE", "PENDING", "PENDING"]
    assert _read_manifest_binding(index_root) is None

    interrupt_on_second = False
    sampled.clear()

    journal = resume_multi_source_reconciliation(
        journal_path, previous, current, index_root=index_root,
        engine=engine, semantic_space=space, image_embedder=embed,
        authorize_source=lambda _entry: True,
    )

    assert sampled == [sources[1], sources[2]]
    assert [op.state for op in journal.operations] == ["COMPLETE", "COMPLETE", "COMPLETE"]
    assert _read_manifest_binding(index_root) == {
        "schema_version": "vip_fvs.multi_source_index_binding.v1",
        "manifest_digest": current.manifest_digest,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
    }

    generation = open_or_create_generation(index_root, spec)
    conn = connect_db(generation)
    try:
        rows = conn.execute(
            "SELECT path, source_sha256 FROM source_locations ORDER BY path"
        ).fetchall()
        states = conn.execute(
            "SELECT source_sha256, state FROM source_objects"
        ).fetchall()
    finally:
        conn.close()
    assert {Path(r[0]): r[1] for r in rows} == {
        entry.source_path: entry.source_sha256 for entry in entries_tuple
    }
    assert {s[0]: s[1] for s in states} == {
        entry.source_sha256: "COMPLETE" for entry in entries_tuple
    }

    runtime = CheckedLocalSemanticRuntime(
        image_embedder=embed,
        text_embedder=lambda texts: np.tile(np.eye(1, 768, dtype=np.float32), (len(texts), 1)),
        semantic_space=space, fake=True,
    )
    retrieved = retrieve_multi_source(
        index_root, current, "generated initial build query", runtime=runtime,
        semantic_space=space, engine=engine,
    )
    assert {item.revision_id for item in retrieved.candidates} == {
        "initial-rev-1", "initial-rev-2", "initial-rev-3",
    }


def test_f21_full_interruption_and_resume_records_exact_counters_and_blocks_partial_serving(
    tmp_path, monkeypatch,
):
    """F21: Interruption blocks partial successor serving; resume records exact reused/reindexed/skipped counters."""
    import numpy as np
    import persistent_local_index.indexer as indexer
    from persistent_local_index.media import SampledFrame, StreamInfo
    from persistent_local_index.model_space import SemanticSpace
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime
    from vip_fvs.multi_source_index import _read_manifest_binding, index_multi_source_manifest
    from vip_fvs.multi_source_lifecycle import plan_multi_source_reconciliation
    from vip_fvs.multi_source_retrieval import retrieve_multi_source
    from vip_fvs.real_source_service import resume_multi_source_reconciliation
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import (
        MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
        MultiSourceManifest, SourceManifestEntry, _canonical_manifest_bytes, _manifest_body,
    )

    stable = tmp_path / "stable.bin"
    replace_src = tmp_path / "replace.bin"
    dup_stable = tmp_path / "dup_stable.bin"
    offline = tmp_path / "offline.bin"

    stable_bytes = b"f21-stable-content"
    old_replace_bytes = b"f21-replace-v1"
    new_replace_bytes = b"f21-replace-v2"
    offline_bytes = b"f21-offline-content"

    stable.write_bytes(stable_bytes)
    replace_src.write_bytes(old_replace_bytes)
    dup_stable.write_bytes(stable_bytes)
    offline.write_bytes(offline_bytes)

    def make_entry(path: Path, rev: str, occ: str, payload: bytes) -> SourceManifestEntry:
        return SourceManifestEntry(
            revision_id=rev, content_id=f"content:{rev}", source_path=path,
            source_sha256=hashlib.sha256(payload).hexdigest(),
            selected_stream_index=0, selection_source="generated-fixture",
            inventory_digest="1" * 64, policy_decision_ref="fixture-policy",
            custody_state="PRESERVED",
            occurrence_id=occ, occurrence_identity_state="VERIFIED",
        )

    def make_manifest(entries: tuple[SourceManifestEntry, ...]) -> MultiSourceManifest:
        ordered = tuple(sorted(entries, key=lambda e: (e.revision_id.encode(), str(e.source_path).encode())))
        digest = hashlib.sha256(
            _canonical_manifest_bytes(_manifest_body(ordered, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA))
        ).hexdigest()
        return MultiSourceManifest(ordered, digest, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA)

    previous = make_manifest((
        make_entry(stable, "rev-stable", "occ-stable", stable_bytes),
        make_entry(replace_src, "rev-replace-1", "occ-replace-1", old_replace_bytes),
    ))

    space = SemanticSpace(
        model_identity="generated-fixture", frozen_revision="fixture-v1",
        weights_sha256="1" * 64, processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract="padding=max_length", embedding_dim=768,
        dtype="float32", normalization="l2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    spec = engine.build_generation_spec(space)

    def sample(path, _interval, staging_dir, **_kwargs):
        staging_dir = Path(staging_dir)
        staging_dir.mkdir(parents=True, exist_ok=True)
        frame = staging_dir / "frame.png"
        frame.write_bytes(Path(path).read_bytes())
        return [SampledFrame(0, 0.0, 1, 1000, "00:00:00", frame)]

    monkeypatch.setattr(indexer, "probe_stream", lambda _p, **_kw: StreamInfo(0, "synthetic", 16, 16, 1, 1000, 1.0))
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", lambda s, d: (Path(d).parent.mkdir(parents=True, exist_ok=True), Path(d).write_bytes(Path(s).read_bytes())))
    embed = lambda paths: np.tile(np.eye(1, 768, dtype=np.float32), (len(paths), 1))

    index_root = tmp_path / "index"
    index_multi_source_manifest(
        previous, index_root=index_root, engine=engine,
        semantic_space=space, image_embedder=embed, authorize_source=lambda _e: True,
    )
    initial_binding = _read_manifest_binding(index_root)
    assert initial_binding is not None

    # Update replace_src and build current manifest with unchanged + changed + duplicate + offline.
    replace_src.write_bytes(new_replace_bytes)
    current = make_manifest((
        make_entry(stable, "rev-stable", "occ-stable", stable_bytes),
        make_entry(replace_src, "rev-replace-2", "occ-replace-2", new_replace_bytes),
        make_entry(dup_stable, "rev-dup-stable", "occ-dup-stable", stable_bytes),
        make_entry(offline, "rev-offline", "occ-offline", offline_bytes),
    ))
    offline.unlink()  # Disconnected source causes controlled mid-batch failure.

    attempt1_counters = {"reused": 0, "reindexed": 0, "skipped": 0}
    orig_index_source = engine.index_source

    def make_counting_index(target_counters):
        def _counting(path, idx_root, s, img_embed, **kwargs):
            res = orig_index_source(path, idx_root, s, img_embed, **kwargs)
            disp = res.results[0].disposition if getattr(res, "results", None) else res.disposition
            if disp == "REUSED_DUPLICATE":
                target_counters["reused"] += 1
            elif disp == "INDEXED":
                target_counters["reindexed"] += 1
            elif disp == "SKIPPED_UNCHANGED":
                target_counters["skipped"] += 1
            return res
        return _counting

    monkeypatch.setattr(engine, "index_source", make_counting_index(attempt1_counters))
    journal_path = tmp_path / "f21-journal.json"
    with pytest.raises(ValueError, match="SOURCE_INDEX_NOT_COMPLETE"):
        resume_multi_source_reconciliation(
            journal_path, previous, current, index_root=index_root,
            engine=engine, semantic_space=space, image_embedder=embed,
            authorize_source=lambda _e: True,
        )
    assert attempt1_counters == {"reused": 1, "reindexed": 1, "skipped": 0}

    # Partial successor generation MUST NOT be served; previous binding remains authoritative.
    assert _read_manifest_binding(index_root) == initial_binding
    runtime = CheckedLocalSemanticRuntime(
        image_embedder=embed,
        text_embedder=lambda texts: np.tile(np.eye(1, 768, dtype=np.float32), (len(texts), 1)),
        semantic_space=space, fake=True,
    )
    with pytest.raises(ValueError, match="MULTI_SOURCE_MANIFEST_IDENTITY_MISMATCH"):
        retrieve_multi_source(
            index_root, current, "partial check", runtime=runtime,
            semantic_space=space, engine=engine,
        )

    # Reconnect offline source and record exact reused, reindexed, skipped counters on resume.
    offline.write_bytes(offline_bytes)
    resume_counters = {"reused": 0, "reindexed": 0, "skipped": 0}
    plan = plan_multi_source_reconciliation(previous, current)
    resume_counters["skipped"] += sum(1 for op in plan.operations if op.kind == "UNCHANGED")

    monkeypatch.setattr(engine, "index_source", make_counting_index(resume_counters))
    journal = resume_multi_source_reconciliation(
        journal_path, previous, current, index_root=index_root,
        engine=engine, semantic_space=space, image_embedder=embed,
        authorize_source=lambda _e: True,
    )
    assert all(op.state == "COMPLETE" for op in journal.operations)
    assert resume_counters == {"reused": 0, "reindexed": 1, "skipped": 1}
    total_counters = {
        k: attempt1_counters[k] + resume_counters[k] for k in ("reused", "reindexed", "skipped")
    }
    assert total_counters == {"reused": 1, "reindexed": 2, "skipped": 1}

    # Verify full generation is now bound and all 4 v1.1 occurrences are retrievable.
    assert _read_manifest_binding(index_root) == {
        "schema_version": "vip_fvs.multi_source_index_binding.v1",
        "manifest_digest": current.manifest_digest,
        "generation_id": spec.generation_id,
        "space_id": spec.space_id,
    }
    retrieved = retrieve_multi_source(
        index_root, current, "complete check", runtime=runtime,
        semantic_space=space, engine=engine,
        allow_verified_multi_occurrence_attribution=True,
    )
    assert {c.revision_id for c in retrieved.candidates} == {
        "rev-stable", "rev-replace-2", "rev-dup-stable", "rev-offline",
    }
    assert {c.occurrence_id for c in retrieved.candidates} == {
        "occ-stable", "occ-replace-2", "occ-dup-stable", "occ-offline",
    }
