"""Lane F2 adversarial falsification of the resumable multi-source coordinator.

Target surface: ``vip_fvs.coordinator.run_multi_source`` plus the use-time
policy/binding validation in ``vip_fvs.source_adapter.order_source_bindings``.

The tests below deliberately try to break the seven claims recorded for this
lane.  Each test states the *safe* behaviour it expects; a failure here is the
finding, not a test to be weakened.  Local/synthetic only: no network, no
provider/model call, no torch, no real media.  Media probing/sampling is
monkeypatched exactly like the accepted integration coverage so that these tests
exercise coordinator accounting rather than ffmpeg.

Claims attacked
---------------
C1 per-source failure isolation / no hidden later accounting
C2 honest accounting (complete only for INDEXED/SKIPPED/REUSED, no silent drop)
C3 resume / idempotency (no duplicate rows on a second run)
C4 use-time policy recheck (not a cached boolean; per-use timing)
C5 duplicate revision/location/content refused before any indexing write
C6 hit -> binding provenance mapping (raise, never mis-attribute)
C7 failure messages non-empty and free of raw tracebacks
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import indexer
from persistent_local_index.indexer import IndexSummary
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import WriterLock, connect_db, generation_paths
from vip_fvs import retrieval_adapter
from vip_fvs import source_adapter as source_adapter_module
from vip_fvs.coordinator import MultiSourceRequest, run_multi_source
from vip_fvs.local_semantic import fake_runtime
from vip_fvs.retrieval_adapter import IndexResult
from vip_fvs.source_adapter import inventory_source, order_source_bindings

# --------------------------------------------------------------------------
# local deterministic fixtures (ffmpeg is never used)
# --------------------------------------------------------------------------

_PTS_BY_NAME = {"a.mp4": 45_000, "b.mp4": 91_000, "c.mp4": 137_000}


@pytest.fixture()
def synthetic_media(monkeypatch: pytest.MonkeyPatch):
    """Deterministic probe/sample/thumbnail seam; records real decode attempts."""
    calls: list[Path] = []

    def probe(path: Path) -> StreamInfo:
        return StreamInfo(0, "synthetic", 16, 16, 1, 90_000, 1.0)

    def sample(path: Path, _interval: float, staging: Path):
        calls.append(Path(path))
        staging.mkdir(parents=True, exist_ok=True)
        image = staging / "frame.jpg"
        image.write_bytes(b"synthetic frame")
        pts = _PTS_BY_NAME.get(Path(path).name, 180_000)
        return [SampledFrame(pts, pts / 90_000, 1, 90_000, "candidate-only", image)]

    def thumbnail(_frame: Path, target: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic thumbnail")

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    return calls


class _FrozenClock(datetime):
    """Subclass of ``datetime`` whose ``now()`` is controlled by the test.

    ``vip_fvs.source_adapter`` imports ``datetime`` directly, so patching that
    module attribute is enough to move only the use-time policy clock.
    """

    instant: datetime = datetime(2030, 1, 1, tzinfo=timezone.utc)

    @classmethod
    def now(cls, tz=None):  # noqa: D102 - test seam
        return cls.instant


def _policy(
    revision: str,
    suffix: str,
    *,
    expires_at: str = "2099-01-01T00:00:00Z",
    revocation_ref: str | None = None,
) -> PolicyDecision:
    return PolicyDecision(
        policy_decision_id=f"policy_f2_{suffix}",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at=expires_at,
        revocation_ref=revocation_ref,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )


def _make_binding(
    base: Path,
    name: str,
    revision: str,
    *,
    bytes_: bytes | None = None,
    path: Path | None = None,
    expires_at: str = "2099-01-01T00:00:00Z",
    revocation_ref: str | None = None,
):
    base.mkdir(parents=True, exist_ok=True)
    target = Path(path) if path is not None else base / f"{name}.mp4"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bytes_ if bytes_ is not None else f"synthetic source {name}".encode())
    return inventory_source(
        target,
        base / f"inventory-{name}",
        _policy(revision, name, expires_at=expires_at, revocation_ref=revocation_ref),
        revision_id=revision,
    )


def _request(
    bindings,
    index_root: Path,
    invocation_ref: str,
    *,
    top_k: int = 10,
    run_dir: Path | None = None,
) -> MultiSourceRequest:
    return MultiSourceRequest(
        sources=tuple(bindings),
        query="a synthetic query",
        index_root=Path(index_root),
        invocation_ref=invocation_ref,
        runtime=fake_runtime(),
        top_k=top_k,
        run_dir=run_dir,
    )


def _generation_paths(index_root: Path):
    spec = build_generation_spec(fake_runtime().semantic_space)
    return generation_paths(Path(index_root) / "generations" / spec.generation_id)


def _counts(index_root: Path) -> dict[str, int]:
    """Read-only persisted-state census for a generation."""
    paths = _generation_paths(index_root)
    conn = connect_db(paths, readonly=True)
    try:
        def one(sql: str) -> int:
            return int(conn.execute(sql).fetchone()[0])

        return {
            "samples": one("SELECT COUNT(*) FROM samples"),
            "active_samples": one("SELECT COUNT(*) FROM samples WHERE active=1"),
            "objects": one("SELECT COUNT(*) FROM source_objects"),
            "locations": one("SELECT COUNT(*) FROM source_locations"),
            "committed_rows": one("SELECT committed_row_count FROM generation_state WHERE singleton=1"),
            "committed_bytes": one("SELECT committed_vector_bytes FROM generation_state WHERE singleton=1"),
            "vector_bytes": paths.vectors.stat().st_size,
        }
    finally:
        conn.close()


# --------------------------------------------------------------------------
# C1 / C2 — failure isolation and honest accounting
# --------------------------------------------------------------------------


def test_middle_source_index_failure_keeps_later_sources_accounted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C1: a failure in the MIDDLE of the stable order must not hide later sources.

    The accepted integration coverage only ever fails the LAST source in sorted
    order, so it cannot detect accounting that stops after the first failure.
    """
    bindings = [
        _make_binding(tmp_path, name, f"rev-{name}") for name in ("c", "a", "b")
    ]
    original_probe = indexer.probe_stream

    def fail_b(path: Path):
        if Path(path).name == "b.mp4":
            raise RuntimeError("synthetic probe failure")
        return original_probe(path)

    monkeypatch.setattr(indexer, "probe_stream", fail_b)
    result = run_multi_source(_request(bindings, tmp_path / "index", "f2-c1/attempt-1"))

    assert [source.revision_id for source in result.sources] == ["rev-a", "rev-b", "rev-c"]
    assert {source.revision_id: source.disposition for source in result.sources} == {
        "rev-a": "INDEXED",
        "rev-b": "FAILED",
        "rev-c": "INDEXED",
    }
    assert result.complete is False
    failed = [source for source in result.sources if source.disposition == "FAILED"]
    assert [source.error for source in failed] == ["RuntimeError:synthetic probe failure"]
    assert {hit.source_revision_id for hit in result.hits} == {"rev-a", "rev-c"}


def test_index_source_exception_is_isolated_and_every_source_accounted_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C1/C2: an exception escaping ``index_source`` must not drop accounting.

    No existing test exercises the coordinator's ``except Exception`` isolation
    branch at all.
    """
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b", "c")]
    real_index_source = retrieval_adapter.index_source

    def flaky_index_source(binding, index_root, **kwargs):
        if Path(binding.source_path).name == "b.mp4":
            raise RuntimeError("injected index failure")
        return real_index_source(binding, index_root, **kwargs)

    monkeypatch.setattr(retrieval_adapter, "index_source", flaky_index_source)

    result = run_multi_source(_request(bindings, tmp_path / "index", "f2-c1b/attempt-1"))

    assert len(result.sources) == 3
    assert {source.revision_id for source in result.sources} == {"rev-a", "rev-b", "rev-c"}
    assert {source.revision_id: source.disposition for source in result.sources} == {
        "rev-a": "INDEXED",
        "rev-b": "FAILED",
        "rev-c": "INDEXED",
    }
    assert result.complete is False
    assert (
        next(s for s in result.sources if s.revision_id == "rev-b").error
        == "RuntimeError:injected index failure"
    )


def test_prevalidation_failure_is_batch_fatal_and_writes_no_index(
    tmp_path: Path, synthetic_media
):
    """C1 scope probe: digest/unreadable/policy failures are validated batch-first.

    These three categories named by C1 are NOT per-source isolated: the whole
    invocation is refused before any indexing.  That is the fail-closed
    direction, but it means ``result.sources`` never exists for them, so "every
    requested source always appears exactly once" is only true for index-time
    failures.  This test pins the observed (safe) behaviour and the absence of
    partial writes.
    """
    # (a) one bad digest among three bindings
    case_a = tmp_path / "case-digest"
    bindings = [_make_binding(case_a, name, f"rev-{name}") for name in ("a", "b", "c")]
    bindings[1].source_path.write_bytes(b"mutated after inventory")
    index_root = case_a / "index"
    with pytest.raises(ValueError, match="SOURCE_DIGEST_MISMATCH"):
        run_multi_source(_request(bindings, index_root, "f2-c1c/a"))
    assert not (index_root / "generations").exists(), "digest refusal wrote an index"

    # (b) one unreadable source among three bindings
    case_b = tmp_path / "case-unreadable"
    bindings = [_make_binding(case_b, name, f"rev-{name}") for name in ("a", "b", "c")]
    bindings[1].source_path.unlink()
    index_root = case_b / "index"
    with pytest.raises(ValueError, match="SOURCE_UNREADABLE"):
        run_multi_source(_request(bindings, index_root, "f2-c1c/b"))
    assert not (index_root / "generations").exists(), "unreadable refusal wrote an index"

    # (c) one policy/revision mismatch among three bindings
    case_c = tmp_path / "case-policy"
    bindings = [_make_binding(case_c, name, f"rev-{name}") for name in ("a", "b", "c")]
    mismatched = replace(
        bindings[1].inventory, policy_decision=_policy("rev-other", "other")
    )
    bindings[1] = replace(bindings[1], inventory=mismatched)
    index_root = case_c / "index"
    with pytest.raises(ValueError, match="SOURCE_POLICY_REVISION_MISMATCH"):
        run_multi_source(_request(bindings, index_root, "f2-c1c/c"))
    assert not (index_root / "generations").exists(), "policy refusal wrote an index"


def test_concurrent_writer_refusal_is_accounted_per_source_and_never_complete(
    tmp_path: Path, synthetic_media
):
    """C1/C2: a real shared-store refusal (not an injected exception) must still
    produce exactly one honest accounting entry per requested source."""
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b")]
    index_root = tmp_path / "index"
    assert run_multi_source(_request(bindings, index_root, "f2-c1e/attempt-1")).complete

    lock = WriterLock(_generation_paths(index_root).lock)
    with lock:
        blocked = run_multi_source(_request(bindings, index_root, "f2-c1e/attempt-2"))

    assert len(blocked.sources) == 2
    assert {s.revision_id: s.disposition for s in blocked.sources} == {
        "rev-a": "FAILED",
        "rev-b": "FAILED",
    }
    assert all(s.error and "CONCURRENT_WRITER" in s.error for s in blocked.sources)
    assert blocked.complete is False


def test_invalid_multisource_requests_fail_closed_before_any_io(tmp_path: Path):
    """Uncovered-by-existing-suite surface: request validation refuses before I/O."""
    binding = _make_binding(tmp_path, "a", "rev-a")
    index_root = tmp_path / "index"

    def build(**overrides):
        kwargs = dict(
            sources=(binding,),
            query="a synthetic query",
            index_root=index_root,
            invocation_ref="f2-input/attempt-1",
            runtime=fake_runtime(),
            top_k=5,
        )
        kwargs.update(overrides)
        return MultiSourceRequest(**kwargs)

    with pytest.raises(ValueError, match="INVALID_MULTISOURCE_QUERY"):
        run_multi_source(build(query="   "))
    with pytest.raises(ValueError, match="INVALID_INVOCATION_REF"):
        run_multi_source(build(invocation_ref=""))
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        run_multi_source(build(top_k=0))
    with pytest.raises(ValueError, match="INVALID_TOP_K"):
        run_multi_source(build(top_k=True))
    with pytest.raises(ValueError, match="CHECKED_LOCAL_RUNTIME_REQUIRED"):
        run_multi_source(build(runtime=object()))
    with pytest.raises(ValueError, match="INVALID_MULTISOURCE_REQUEST"):
        run_multi_source({"sources": (binding,)})
    assert not (index_root / "generations").exists()


def test_failed_run_receipt_carries_the_same_honest_accounting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C2: the durable receipt must not disagree with the returned accounting."""
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b", "c")]
    real_index_source = retrieval_adapter.index_source

    def flaky_index_source(binding, index_root, **kwargs):
        if Path(binding.source_path).name == "b.mp4":
            raise RuntimeError("injected index failure")
        return real_index_source(binding, index_root, **kwargs)

    monkeypatch.setattr(retrieval_adapter, "index_source", flaky_index_source)
    run_dir = tmp_path / "run"
    result = run_multi_source(
        _request(bindings, tmp_path / "index", "f2-c2b/attempt-1", run_dir=run_dir)
    )

    receipt = json.loads((run_dir / "multisource-result.json").read_text(encoding="utf-8"))
    assert receipt["schema"] == "vip_fvs.multisource_result.v1"
    assert receipt["semantic_timestamps"] == "CANDIDATE_ONLY"
    assert receipt["complete"] is False is result.complete
    assert [(s["revision_id"], s["disposition"]) for s in receipt["sources"]] == [
        (s.revision_id, s.disposition) for s in result.sources
    ]
    assert len(receipt["sources"]) == len(bindings)
    assert [s["revision_id"] for s in receipt["sources"]] == ["rev-a", "rev-b", "rev-c"]


def test_zero_indexed_skipped_reused_and_failed_summary_surfaces_not_accounted_for(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    """C2: an all-zero summary must surface SOURCE_NOT_ACCOUNTED_FOR, never success."""
    binding = _make_binding(tmp_path, "a", "rev-a")

    def empty_summary_index_source(binding, index_root, **kwargs):
        return IndexResult(
            generation_id="generation-unused",
            space_id="space-unused",
            invocation_ref=kwargs.get("invocation_ref", "x"),
            fake_embedder_used=True,
            source_revision_id=binding.revision_id,
            summary=IndexSummary("generation-unused", 0, 0, 0, 0, ()),
        )

    monkeypatch.setattr(retrieval_adapter, "index_source", empty_summary_index_source)

    result = run_multi_source(_request((binding,), tmp_path / "index", "f2-c2/a"))

    assert len(result.sources) == 1
    assert result.sources[0].disposition == "FAILED"
    assert result.sources[0].error == "SOURCE_NOT_ACCOUNTED_FOR"
    assert result.complete is False


# --------------------------------------------------------------------------
# C3 — resume / idempotency at the persisted-state level
# --------------------------------------------------------------------------


def test_repeat_runs_are_idempotent_at_database_level(tmp_path: Path, synthetic_media):
    """C3: second/third runs must not duplicate rows, vectors, or locations."""
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b")]
    index_root = tmp_path / "index"

    first = run_multi_source(_request(bindings, index_root, "f2-c3/attempt-1"))
    assert first.complete is True
    census_after_first = _counts(index_root)
    assert census_after_first["samples"] == 2
    assert census_after_first["committed_rows"] == 2
    assert census_after_first["locations"] == 2

    second = run_multi_source(_request(bindings, index_root, "f2-c3/attempt-2"))
    assert second.complete is True
    assert [source.disposition for source in second.sources] == [
        "SKIPPED_UNCHANGED",
        "SKIPPED_UNCHANGED",
    ]
    assert _counts(index_root) == census_after_first, "second run duplicated persisted state"

    third = run_multi_source(_request(bindings, index_root, "f2-c3/attempt-3"))
    assert third.complete is True
    assert _counts(index_root) == census_after_first, "third run duplicated persisted state"
    assert len(synthetic_media) == 2, "a resumed run re-decoded the source media"
    assert {hit.source_revision_id for hit in third.hits} == {"rev-a", "rev-b"}


def test_second_location_for_identical_content_is_refused_without_partial_write(
    tmp_path: Path, synthetic_media
):
    """C3/C5: a duplicate location for already-persisted content is refused.

    Consequence worth recording: because the coordinator refuses any second
    location for a digest that is already persisted, the
    ``REUSED_DUPLICATE`` disposition advertised by the coordinator is
    unreachable through ``run_multi_source`` — cross-run duplicate content is a
    hard refusal, not a reuse.
    """
    binding = _make_binding(tmp_path, "a", "rev-a")
    index_root = tmp_path / "index"
    assert run_multi_source(_request((binding,), index_root, "f2-c3b/attempt-1")).complete

    copy_path = tmp_path / "copy-of-a.mp4"
    copy_path.write_bytes(binding.source_path.read_bytes())
    duplicate = inventory_source(
        copy_path, tmp_path / "inventory-copy", _policy("rev-a-copy", "copy"),
        revision_id="rev-a-copy",
    )
    before = _counts(index_root)
    with pytest.raises(ValueError, match="AMBIGUOUS_PERSISTED_SOURCE_BINDING"):
        run_multi_source(_request((duplicate,), index_root, "f2-c3b/attempt-2"))
    assert _counts(index_root) == before, "a refused duplicate binding still mutated the index"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DEFECT F2-D3: run_multi_source opens the persisted generation READ-ONLY and "
        "queries source_locations.source_revision_id before any writable connect, so a "
        "generation written before that column existed (the shape connect_db's own "
        "ALTER TABLE migration exists to repair) crashes with "
        "sqlite3.OperationalError: no such column: source_revision_id instead of a stable "
        "LEGACY/SCHEMA error code or a migrated resume.  Pinned, not weakened."
    ),
)
def test_legacy_location_row_without_revision_column_raises_stable_code(
    tmp_path: Path, synthetic_media
):
    """C3/C7: resuming over an index_root written before the revision column.

    ``connect_db``/``ALTER TABLE`` migrates the column on the writer path, but
    ``run_multi_source`` opens the generation READ-ONLY *before* any writer
    connect, so a legacy generation must still be handled or refused with a
    stable error code rather than a raw sqlite3 error.
    """
    binding = _make_binding(tmp_path, "a", "rev-a")
    index_root = tmp_path / "index"
    assert run_multi_source(_request((binding,), index_root, "f2-c3c/attempt-1")).complete

    paths = _generation_paths(index_root)
    conn = sqlite3.connect(str(paths.database))
    try:
        conn.execute("ALTER TABLE source_locations DROP COLUMN source_revision_id")
        conn.commit()
    finally:
        conn.close()

    with pytest.raises(ValueError, match="LEGACY|SCHEMA|MIGRAT"):
        run_multi_source(_request((binding,), index_root, "f2-c3c/attempt-2"))


def test_same_file_under_a_non_normalized_path_is_refused_by_textual_identity(
    tmp_path: Path, synthetic_media
):
    """C3: the persisted-binding guard compares path TEXT, not the resolved file.

    Observed: an unchanged source re-inventoried through an equivalent
    non-normalized path (``sub/../a.mp4``) is refused as
    AMBIGUOUS_PERSISTED_SOURCE_BINDING.  Fail-closed, but the same physical
    source cannot be resumed and the error cannot distinguish "alias of the same
    file" from "genuinely ambiguous binding".
    """
    (tmp_path / "sub").mkdir()
    canonical = _make_binding(tmp_path, "a", "rev-a")
    index_root = tmp_path / "index"
    assert run_multi_source(_request((canonical,), index_root, "f2-c3d/attempt-1")).complete

    alias_path = tmp_path / "sub" / ".." / "a.mp4"
    assert alias_path.is_file()
    assert str(alias_path) != str(canonical.source_path)
    alias = inventory_source(
        alias_path, tmp_path / "inventory-alias", _policy("rev-a", "alias"),
        revision_id="rev-a",
    )
    before = _counts(index_root)
    with pytest.raises(ValueError, match="AMBIGUOUS_PERSISTED_SOURCE_BINDING"):
        run_multi_source(_request((alias,), index_root, "f2-c3d/attempt-2"))
    assert _counts(index_root) == before


def test_corrupted_persisted_generation_discards_computed_accounting(
    tmp_path: Path, synthetic_media
):
    """C1: a post-index read failure returns no accounting at all.

    Both sources are refused by the vector-tail reconciliation inside the
    per-source loop (and therefore HAVE honest dispositions at that point), but
    the later query phase raises and the computed accounting is discarded.  The
    raise is at least a stable code, so this is recorded as an observability
    defect rather than a false success.
    """
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b")]
    index_root = tmp_path / "index"
    assert run_multi_source(_request(bindings, index_root, "f2-c1d/attempt-1")).complete

    paths = _generation_paths(index_root)
    with paths.vectors.open("r+b") as handle:
        handle.truncate(0)

    with pytest.raises(ValueError, match="VECTOR_FILE_SHORTER_THAN_COMMITTED") as excinfo:
        run_multi_source(_request(bindings, index_root, "f2-c1d/attempt-2"))
    assert not hasattr(excinfo.value, "sources"), (
        "no partial accounting is surfaced with the raise"
    )


# --------------------------------------------------------------------------
# C4 — policy recheck timing
# --------------------------------------------------------------------------


def test_policy_recheck_uses_use_time_clock_not_the_construction_time_allow(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C4: the same binding object with a still-cached ALLOW must be refused once
    the use-time clock passes ``expires_at``."""
    monkeypatch.setattr(source_adapter_module, "datetime", _FrozenClock)
    _FrozenClock.instant = datetime(2030, 1, 1, tzinfo=timezone.utc)

    binding = _make_binding(
        tmp_path, "a", "rev-a", expires_at="2030-06-01T00:00:00Z"
    )
    policy = binding.inventory.policy_decision
    assert policy.decision == "ALLOW"
    assert policy.effective_at_use is True
    assert binding.policy_decision_ref == policy.policy_decision_id

    index_root = tmp_path / "index"
    first = run_multi_source(_request((binding,), index_root, "f2-c4/attempt-1"))
    assert first.complete is True and first.sources[0].disposition == "INDEXED"

    # Same frozen binding, same cached ALLOW decision: only the clock advanced.
    _FrozenClock.instant = datetime(2030, 7, 1, tzinfo=timezone.utc)
    assert binding.inventory.policy_decision.decision == "ALLOW"
    with pytest.raises(ValueError, match="SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"):
        run_multi_source(_request((binding,), index_root, "f2-c4/attempt-2"))


def test_revoked_policy_is_refused_even_though_decision_field_says_allow(
    tmp_path: Path, synthetic_media
):
    """C4: revocation is re-evaluated at use time and is not implied by decision=ALLOW.

    ``SourceBinding``/``InventoryPayload``/``PolicyDecision`` are frozen and
    ``inventory_source`` itself refuses a revoked policy at inventory time, so a
    policy change over an already-inventoried binding can only be modelled as a
    structural substitution.  The coordinator must still re-detect it: the
    binding's policy id and custody are unchanged and only ``revocation_ref``
    differs.
    """
    binding = _make_binding(tmp_path, "a", "rev-a")
    policy = binding.inventory.policy_decision
    assert policy.decision == "ALLOW" and policy.effective_at_use is True
    assert policy.revocation_ref is None

    revoked_policy = replace(policy, revocation_ref="revocation:f2")
    revoked_binding = replace(
        binding, inventory=replace(binding.inventory, policy_decision=revoked_policy)
    )
    assert revoked_binding.policy_decision_ref == policy.policy_decision_id

    index_root = tmp_path / "index"
    with pytest.raises(ValueError, match="SOURCE_POLICY_NOT_EFFECTIVE_ALLOW"):
        run_multi_source(_request((revoked_binding,), index_root, "f2-c4b/attempt-1"))
    assert not (index_root / "generations").exists()


def test_policy_expiry_mid_invocation_refuses_remaining_sources(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C4: "re-checked at use time immediately before sources are consumed"."""
    monkeypatch.setattr(source_adapter_module, "datetime", _FrozenClock)
    _FrozenClock.instant = datetime(2030, 1, 1, tzinfo=timezone.utc)

    bindings = [
        _make_binding(tmp_path, name, f"rev-{name}", expires_at="2030-06-01T00:00:00Z")
        for name in ("a", "b")
    ]
    original_probe = indexer.probe_stream

    def probe(path: Path):
        if Path(path).name == "a.mp4":
            # The authorization expires while the first source is being consumed.
            _FrozenClock.instant = datetime(2031, 1, 1, tzinfo=timezone.utc)
        return original_probe(path)

    monkeypatch.setattr(indexer, "probe_stream", probe)

    result = run_multi_source(_request(bindings, tmp_path / "index", "f2-c4c/attempt-1"))

    second = next(s for s in result.sources if s.revision_id == "rev-b")
    assert second.disposition == "FAILED"
    assert "POLICY" in (second.error or "").upper()
    assert result.complete is False


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DEFECT F2-D4: on SKIPPED_UNCHANGED resume, MultiSourceHit provenance is copied "
        "from the CURRENT request binding, so persisted rows embedded under decision P1 "
        "are re-stamped with a re-issued decision P2 (and P2's inventory_digest).  Observed: "
        "hit.policy_decision_ref/inventory_digest equal the resuming invocation's identity, "
        "not the producing decision.  Pinned, not weakened."
    ),
)
def test_resume_does_not_restamp_persisted_hit_provenance_with_a_reissued_policy(
    tmp_path: Path, synthetic_media
):
    """C4/C6: persisted evidence must keep the policy identity that produced it.

    Safe outcomes are (a) the invocation refuses the re-issued decision for an
    already-persisted digest, or (b) returned hits keep the producing decision's
    ``policy_decision_ref``/``inventory_digest``.  The current-use authorization
    is already visible via ``invocation_ref``, so restamping the historical
    evidence is not required to record the new authorization.
    """
    first = _make_binding(tmp_path, "a", "rev-a")
    index_root = tmp_path / "index"
    assert run_multi_source(_request((first,), index_root, "f2-d4/attempt-1")).complete
    producing_policy = first.policy_decision_ref
    producing_inventory = first.inventory.inventory_digest

    # Same path, same logical revision, same bytes; only a NEW decision is issued.
    reissued = inventory_source(
        first.source_path,
        tmp_path / "inventory-reissued",
        _policy("rev-a", "a_reissued"),
        revision_id="rev-a",
    )
    assert reissued.policy_decision_ref != producing_policy
    assert reissued.inventory.inventory_digest != producing_inventory

    try:
        second = run_multi_source(_request((reissued,), index_root, "f2-d4/attempt-2"))
    except ValueError as exc:  # safe outcome (a)
        assert "AMBIGUOUS_PERSISTED_SOURCE_BINDING" in str(exc)
        return

    assert second.sources[0].disposition == "SKIPPED_UNCHANGED"
    assert {hit.policy_decision_ref for hit in second.hits} == {producing_policy}
    assert {hit.inventory_digest for hit in second.hits} == {producing_inventory}


# --------------------------------------------------------------------------
# C5 — duplicates refused before any write
# --------------------------------------------------------------------------


def test_duplicate_revision_location_and_content_refused_before_any_write(
    tmp_path: Path, synthetic_media
):
    """C5: all three duplicate classes are refused before an index write exists."""
    # (a) duplicate logical revision
    case_a = tmp_path / "dup-revision"
    first = _make_binding(case_a, "a", "rev-a")
    second = _make_binding(case_a, "b", "rev-a")
    index_root = case_a / "index"
    with pytest.raises(ValueError, match="DUPLICATE_SOURCE_REVISION"):
        run_multi_source(_request((first, second), index_root, "f2-c5/a"))
    assert not (index_root / "generations").exists()

    # (b) duplicate location: same path bound under two logical revisions
    case_b = tmp_path / "dup-location"
    base = _make_binding(case_b, "a", "rev-a")
    alias = inventory_source(
        base.source_path, case_b / "inventory-alias", _policy("rev-b", "b"),
        revision_id="rev-b",
    )
    index_root = case_b / "index"
    with pytest.raises(ValueError, match="DUPLICATE_SOURCE_LOCATION"):
        run_multi_source(_request((base, alias), index_root, "f2-c5/b"))
    assert not (index_root / "generations").exists()

    # (c) ambiguous duplicate content at two locations
    case_c = tmp_path / "dup-content"
    original = _make_binding(case_c, "a", "rev-a")
    clone_path = case_c / "a-clone.mp4"
    clone_path.write_bytes(original.source_path.read_bytes())
    clone = inventory_source(
        clone_path, case_c / "inventory-clone", _policy("rev-c", "c"), revision_id="rev-c"
    )
    index_root = case_c / "index"
    with pytest.raises(ValueError, match="AMBIGUOUS_DUPLICATE_CONTENT"):
        run_multi_source(_request((original, clone), index_root, "f2-c5/c"))
    assert not (index_root / "generations").exists()


# --------------------------------------------------------------------------
# C6 — hit -> binding provenance mapping
# --------------------------------------------------------------------------


def test_subset_resume_cannot_mis_attribute_unrequested_persisted_hits(
    tmp_path: Path, synthetic_media
):
    """C6: hits from a persisted source outside the requested set must raise.

    The safe direction holds (raise, never mis-attribute), but the consequence is
    recorded: once a generation contains a source, every later invocation over
    that index_root must re-request the full binding set.  A legitimate partial
    resume is refused with UNKNOWN_PERSISTED_SOURCE_PROVENANCE.
    """
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b")]
    index_root = tmp_path / "index"
    assert run_multi_source(_request(bindings, index_root, "f2-c6/attempt-1")).complete
    before = _counts(index_root)

    subset = (bindings[0],)
    with pytest.raises(ValueError, match="UNKNOWN_PERSISTED_SOURCE_PROVENANCE"):
        run_multi_source(_request(subset, index_root, "f2-c6/attempt-2"))
    assert _counts(index_root) == before


def test_every_returned_hit_maps_to_a_requested_binding(tmp_path: Path, synthetic_media):
    """C6: positive direction — every hit carries the requested binding identity."""
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b")]
    index_root = tmp_path / "index"
    result = run_multi_source(_request(bindings, index_root, "f2-c6b/attempt-1"))

    requested = {
        (b.revision_id, b.source_sha256, str(b.source_path)) for b in bindings
    }
    assert result.hits, "expected hits for a complete two-source run"
    for hit in result.hits:
        assert (hit.source_revision_id, hit.source_sha256, hit.source_path) in requested
        assert hit.invocation_ref == "f2-c6b/attempt-1"
        assert hit.semantic_timestamp_status == "CANDIDATE_ONLY"


# --------------------------------------------------------------------------
# C1/C7 — failure visibility and error hygiene
# --------------------------------------------------------------------------


def test_failure_messages_are_nonempty_and_traceback_free(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C7: no FAILED accounting may carry an empty or traceback-shaped error."""
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b", "c")]
    real_index_source = retrieval_adapter.index_source

    def flaky_index_source(binding, index_root, **kwargs):
        if Path(binding.source_path).name == "b.mp4":
            raise RuntimeError("injected index failure")
        return real_index_source(binding, index_root, **kwargs)

    monkeypatch.setattr(retrieval_adapter, "index_source", flaky_index_source)
    result = run_multi_source(_request(bindings, tmp_path / "index", "f2-c7/attempt-1"))

    failed = [source for source in result.sources if source.disposition == "FAILED"]
    assert failed, "expected the injected source failure to be visible"
    for source in failed:
        assert source.error and source.error.strip()
        assert "Traceback (most recent call last)" not in source.error
        assert 'File "' not in source.error
    indexed = [source for source in result.sources if source.disposition == "INDEXED"]
    assert all(source.error is None for source in indexed)


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DEFECT F2-D2: the post-loop source re-verification loop runs before any result "
        "is returned, so a source that disappears/changes after a sibling source was "
        "successfully indexed makes run_multi_source raise "
        "SOURCE_UNREADABLE_AFTER_INDEX and DISCARD the already-computed sibling "
        "accounting (observed: ValueError instead of a partial MultiSourceResult).  "
        "Pinned, not weakened."
    ),
)
def test_source_disappearing_mid_run_does_not_discard_sibling_accounting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C1: one failed source must not prevent other sources being accounted for."""
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a", "b")]
    real_index_source = retrieval_adapter.index_source

    def delete_b_after_a(binding, index_root, **kwargs):
        outcome = real_index_source(binding, index_root, **kwargs)
        if Path(binding.source_path).name == "a.mp4":
            Path(binding.source_path).parent.joinpath("b.mp4").unlink()
        return outcome

    monkeypatch.setattr(retrieval_adapter, "index_source", delete_b_after_a)

    result = run_multi_source(_request(bindings, tmp_path / "index", "f2-c7b/attempt-1"))

    assert {source.revision_id: source.disposition for source in result.sources} == {
        "rev-a": "INDEXED",
        "rev-b": "FAILED",
    }
    assert result.complete is False


# --------------------------------------------------------------------------
# Anti-vacuity: rejection matrix for codes with no direct existing coverage
# --------------------------------------------------------------------------


def test_order_source_bindings_rejection_matrix_for_previously_untested_codes(
    tmp_path: Path,
):
    """``test_source_adapter.py`` never calls ``order_source_bindings``.

    Only 5 of its documented refusals were covered (indirectly) by the accepted
    integration file.  This pins the remaining stable codes directly.
    """
    base = _make_binding(tmp_path, "a", "rev-a")

    with pytest.raises(ValueError, match="INVALID_SOURCE_BINDINGS"):
        order_source_bindings(())
    with pytest.raises(ValueError, match="INVALID_SOURCE_BINDING"):
        order_source_bindings((base, {"revision_id": "rev-a"}))
    with pytest.raises(ValueError, match="INVALID_LOGICAL_SOURCE_REVISION"):
        order_source_bindings(
            (replace(base, revision_ref=replace(base.revision_ref, revision_id="a" * 64)),)
        )
    with pytest.raises(ValueError, match="INVALID_LOGICAL_SOURCE_REVISION"):
        order_source_bindings(
            (replace(base, revision_ref=replace(base.revision_ref, revision_id="   ")),)
        )
    with pytest.raises(ValueError, match="INVALID_SOURCE_DIGEST"):
        order_source_bindings((replace(base, source_sha256="not-a-digest"),))
    with pytest.raises(ValueError, match="SOURCE_POLICY_REFERENCE_MISMATCH"):
        order_source_bindings((replace(base, policy_decision_ref="policy_other"),))
    with pytest.raises(ValueError, match="SOURCE_CUSTODY_NOT_PRESERVED"):
        order_source_bindings((replace(base, custody_state="QUARANTINED"),))
    with pytest.raises(ValueError, match="SOURCE_INVENTORY_INVALID"):
        order_source_bindings(
            (
                replace(
                    base,
                    inventory=replace(
                        base.inventory, revision_refs=[base.revision_ref]
                    ),
                ),
            )
        )
    with pytest.raises(ValueError, match="SOURCE_REVISION_BINDING_MISMATCH"):
        order_source_bindings(
            (replace(base, inventory=replace(base.inventory, revision_refs=())),)
        )
    with pytest.raises(ValueError, match="SOURCE_INVENTORY_RECORD_MISMATCH"):
        order_source_bindings(
            (replace(base, inventory=replace(base.inventory, source_records=())),)
        )
    tampered = tuple(
        {**record, "payload": {**record["payload"], "content_digest": "b" * 64}}
        for record in base.inventory.source_records
    )
    with pytest.raises(ValueError, match="SOURCE_INVENTORY_IDENTITY_MISMATCH"):
        order_source_bindings(
            (replace(base, inventory=replace(base.inventory, source_records=tampered)),)
        )


# --------------------------------------------------------------------------
# C1/C2 — post-commit failure class named in indexer's own contract
# --------------------------------------------------------------------------


def test_post_commit_thumbnail_defect_must_not_return_hits_for_a_failed_source(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C1/C2: a source accounted FAILED must not also be returned as a hit.

    ``indexer``'s module docstring states the intended semantics: "A thumbnail
    publication failure after commit leaves the source COMPLETE, because a
    missing thumbnail is a regenerable cache defect, not evidence rollback."
    Either the disposition must agree with that persisted truth, or the committed
    rows must be deactivated (and then no hit may be attributed to them).
    """
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a",)]

    def broken_publish(*_args, **_kwargs):
        raise OSError("thumbnail publication failed")

    monkeypatch.setattr(indexer, "_publish_thumbnails", broken_publish)
    index_root = tmp_path / "index"
    result = run_multi_source(_request(bindings, index_root, "f2-c2c/attempt-1"))

    failed = {s.revision_id for s in result.sources if s.disposition == "FAILED"}
    assert failed & {hit.source_revision_id for hit in result.hits} == set(), (
        "a source accounted FAILED is also returned as a hit"
    )


def test_post_commit_thumbnail_defect_is_reported_on_the_indexed_source(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, synthetic_media
):
    """C2: a post-commit thumbnail defect must not masquerade as a failure.

    ``indexer``'s docstring states the intended semantics: "A thumbnail
    publication failure after commit leaves the source COMPLETE, because a
    missing thumbnail is a regenerable cache defect, not evidence rollback."
    The durable rows are already committed, so the honest accounting is an
    INDEXED source carrying the defect as a non-empty ``error`` -- reporting
    FAILED there would contradict the persisted truth and drive wrong
    retry/cleanup decisions.  The committed rows stay searchable.
    """
    bindings = [_make_binding(tmp_path, name, f"rev-{name}") for name in ("a",)]

    def broken_publish(*_args, **_kwargs):
        raise OSError("thumbnail publication failed")

    monkeypatch.setattr(indexer, "_publish_thumbnails", broken_publish)
    index_root = tmp_path / "index"
    first = run_multi_source(_request(bindings, index_root, "f2-c2d/attempt-1"))

    assert first.sources[0].disposition == "INDEXED"
    assert first.sources[0].disposition != "FAILED", (
        "a source whose rows are committed was reported FAILED instead of an "
        "INDEXED cache defect"
    )
    assert first.complete is True
    assert (first.sources[0].error or "").startswith("THUMBNAIL_PUBLICATION_FAILED:"), (
        first.sources[0].error
    )
    assert "OSError" in (first.sources[0].error or "")
    committed = _counts(index_root)
    assert committed["objects"] == 1 and committed["active_samples"] == 1
    # The rows are durable, so the source's own hits ARE returned ...
    assert {hit.source_revision_id for hit in first.hits} == {"rev-a"}
    assert {hit.source_sha256 for hit in first.hits} == {bindings[0].source_sha256}
    # ... and the missing thumbnail is surfaced as a regenerable defect.
    assert {hit.thumbnail_status for hit in first.hits} == {"MISSING"}
    assert first.excluded_unattributed_hits == 0

    monkeypatch.setattr(indexer, "_publish_thumbnails", lambda *a, **k: None)
    second = run_multi_source(_request(bindings, index_root, "f2-c2d/attempt-2"))
    assert second.sources[0].disposition == "SKIPPED_UNCHANGED"
    assert second.complete is True
    assert _counts(index_root) == committed
