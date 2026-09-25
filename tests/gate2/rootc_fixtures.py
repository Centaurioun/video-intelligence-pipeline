"""Deterministic, synthetic seams shared by the Task 5 observation tests.

Only three Root-C seams are patched -- ``indexer.probe_stream``,
``indexer.sample_one_pass`` and ``indexer.make_thumbnail`` -- exactly like the
accepted ``synthetic_media`` fixture in
``tests/vip_fvs/integration/test_multisource_operational_path.py``.  No FFmpeg
process is ever invoked and no real media is decoded: every "media" file is a
tiny literal byte string and every frame/thumbnail is written directly by the
fake.

Everything written here lives under a caller-supplied temporary root.  The
helpers never touch Root-C source, and ``observe_generation`` /
``observe_multisource_result`` (in ``gate2.rootc_observe``) are never called from
inside a run: they are separate read-only observations of the resulting state.
"""
from __future__ import annotations

import hashlib
from dataclasses import replace
from pathlib import Path
from typing import Iterable, Mapping, Sequence

import pytest

from gate0.policy import PolicyDecision
from persistent_local_index import indexer
from persistent_local_index.media import SampledFrame, StreamInfo
from persistent_local_index.model_space import GenerationSpec as RootCGenerationSpec
from persistent_local_index.model_space import build_generation_spec
from vip_fvs.coordinator import MultiSourceRequest, run_multi_source
from vip_fvs.local_semantic import fake_runtime
from vip_fvs.source_adapter import inventory_source

#: Byte payloads are deliberately literal and tiny; nothing is decoded.
SOURCE_BYTES: Mapping[str, bytes] = {
    "a": b"synthetic source a",
    "b": b"synthetic source b",
}
REVISION_BY_SUFFIX: Mapping[str, str] = {"a": "rev-a", "b": "rev-b"}
POLICY_SUFFIX_BY_REVISION: Mapping[str, str] = {"rev-a": "a", "rev-b": "b"}

SOURCE_PTS: Mapping[str, int] = {"a.mp4": 45_000, "b.mp4": 91_000}
TIMEBASE_NUM = 1
TIMEBASE_DEN = 90_000

#: Read-only observation scope marker.  Synthetic provenance, never a claim.
SYNTHETIC_LOCAL = "SYNTHETIC_LOCAL"


def policy_for(revision: str, suffix: str) -> PolicyDecision:
    """Effective ALLOW / DISCOVER policy for one synthetic revision."""
    return PolicyDecision(
        policy_decision_id=f"policy_multisource_{suffix}",
        revision_scope=(revision,),
        purpose="DISCOVER",
        sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_manifest", "discovery_authorization"),
        provider_model_boundary="local_only",
        retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None,
        egress_manifest_digest="a" * 64,
        decision="ALLOW",
        effective_at_use=True,
    )


def live_spec() -> RootCGenerationSpec:
    """Root-C's generation spec for the fake runtime semantic space.

    Note the deliberate alias: ``gate2.contracts.GenerationSpec`` is a different
    type and is never accepted in this position.
    """
    return build_generation_spec(fake_runtime().semantic_space)


def install_media_seams(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """Patch the three Root-C indexing seams with deterministic fakes.

    Returns the live list of paths the sampler was asked to decode, so a test
    can assert *which* sources were (re-)indexed.
    """
    sampled: list[Path] = []

    def probe(path: Path) -> StreamInfo:
        return StreamInfo(0, "synthetic", 16, 16, TIMEBASE_NUM, TIMEBASE_DEN, 1.0)

    def sample(path: Path, _stream: StreamInfo, staging: Path):
        path = Path(path)
        sampled.append(path)
        staging.mkdir(parents=True, exist_ok=True)
        image = staging / "frame.jpg"
        image.write_bytes(b"synthetic frame")
        pts = SOURCE_PTS[path.name]
        return [
            SampledFrame(
                pts,
                pts / TIMEBASE_DEN,
                TIMEBASE_NUM,
                TIMEBASE_DEN,
                "candidate-only",
                image,
            )
        ]

    def thumbnail(_frame: Path, target: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic thumbnail")

    monkeypatch.setattr(indexer, "probe_stream", probe)
    monkeypatch.setattr(indexer, "sample_one_pass", sample)
    monkeypatch.setattr(indexer, "make_thumbnail", thumbnail)
    return sampled


def write_sources(tmp_path: Path, suffixes: Sequence[str] = ("a", "b")) -> None:
    """Materialize the tiny literal source files under ``tmp_path``."""
    for suffix in suffixes:
        (tmp_path / f"{suffix}.mp4").write_bytes(SOURCE_BYTES[suffix])


def bindings(tmp_path: Path, suffixes: Sequence[str] = ("a", "b")):
    """Build inventory bindings for the literal sources (stable sorted order)."""
    made = []
    for suffix in suffixes:
        revision = REVISION_BY_SUFFIX[suffix]
        made.append(
            inventory_source(
                tmp_path / f"{suffix}.mp4",
                tmp_path / "inventory" / suffix,
                policy_for(revision, POLICY_SUFFIX_BY_REVISION[revision]),
                revision_id=revision,
            )
        )
    return tuple(made)


def request_for(
    bound,
    index_root: Path,
    invocation_ref: str,
    *,
    query: str = "a synthetic query",
    top_k: int = 10,
    run_dir: Path | None = None,
) -> MultiSourceRequest:
    """A multi-source request confined to caller-owned temporary paths."""
    return MultiSourceRequest(
        sources=tuple(bound),
        query=query,
        index_root=index_root,
        invocation_ref=invocation_ref,
        runtime=fake_runtime(),
        top_k=top_k,
        run_dir=run_dir,
    )


def run_subject(bound, index_root: Path, invocation_ref: str, **kwargs):
    """The mutating subject under test: Root-C indexing via the coordinator."""
    return run_multi_source(request_for(bound, index_root, invocation_ref, **kwargs))


def inventory_once(
    source_path: Path,
    inventory_root: Path,
    *,
    revision_id: str,
    policy_suffix: str | None = None,
    declarative_sha256: str | None = None,
):
    """Re-inventory a source, optionally with a deliberately stale declaration."""
    binding = inventory_source(
        source_path,
        inventory_root,
        policy_for(revision_id, policy_suffix or revision_id[-1]),
        revision_id=revision_id,
    )
    if declarative_sha256 is None:
        return binding
    return replace(binding, source_sha256=declarative_sha256)


def retry_observation(bound, index_root: Path, invocation_ref: str, sampler: Iterable[Path]):
    """Run one attempt and observe it, returning ``(result, observation, attempts)``.

    Returns the raw sampler list too so accounting can be asserted from either
    the coordinator result (the subject) or the observer (the read-only view).
    """
    from gate2.rootc_observe import observe_multisource_result

    result = run_subject(bound, index_root, invocation_ref)
    observed = observe_multisource_result(result)
    sampled = list(sampler)
    return result, observed, sampled


def digest_tree(root: Path) -> dict[str, str]:
    """Path -> content digest for every file under ``root``.

    The serialization is a sorted mapping of POSIX-relative path to SHA-256, so
    two equal digests mean the observed file tree, sizes and bytes are
    identical.  ``__pycache__`` is skipped because it is interpreter-owned.
    """
    root = Path(root)
    digests: dict[str, str] = {}
    if not root.exists():
        return digests
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts:
            continue
        digests[path.relative_to(root).as_posix()] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    return digests


def changed_paths(before: Mapping[str, str], after: Mapping[str, str]) -> set[str]:
    """Relative paths whose presence or content changed between two digests."""
    return {
        key
        for key in set(before) | set(after)
        if before.get(key) != after.get(key)
    }
