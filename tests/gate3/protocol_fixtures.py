"""Shared honest-chain construction helpers for the authority-protocol tests.

Single writer (Task 4). Later tasks import; they do not edit.
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import tempfile

from gate3.container import parse_iso_bmff_timing
from gate3.fixturegen import build_mp4, generate_fixture
from gate3.mapping import MappingArtifact
from gate3.pts import PtsTable
from gate3.rational import TimeBase
from gate3.refinement import refine

TOOL = {"name": "g3-authority-protocol", "version": "0.1"}


def reorder_bytes(media_timescale=1000, sample_deltas=(40, 40, 40, 40),
                  ctts_offsets=(0, 0, 0, 40)):
    """Synthetic bytes whose PTS != DTS with has_b_frames > 0 (T8 applies)."""
    return build_mp4(media_timescale=media_timescale, sample_deltas=sample_deltas,
                     ctts_offsets=ctts_offsets)


def write_reorder(path: pathlib.Path, **kwargs) -> str:
    blob = reorder_bytes(**kwargs)
    path.write_bytes(blob)
    return hashlib.sha256(blob).hexdigest()


def measured_reorder_record(path, domain="source_pts", interval=(0, 80), attempt_id="att",
                            revision="rev"):
    """An honest, binding-eligible C2 record over reorder bytes."""
    if domain == "source_pts":
        precision = "source-pts"
    elif domain == "source_frame":
        precision = "source-frame"
    else:
        raise ValueError(domain)
    m = parse_iso_bmff_timing(str(path))
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    return refine(table, interval, attempt_id=attempt_id, tool_identity=TOOL, time_domain=domain,
                  precision=precision, source_revision_id=revision,
                  source_content_digest=m["source_bytes_sha256"], stream_index=0,
                  container_path=str(path))


def _persistent_fixture_dir(name="protocol-fixture"):
    """A fixture directory that OUTLIVES the call, so the returned ``o["path"]`` stays readable.

    ``fixturegen.scratch_dir`` is a context manager: with ``GATE3_ARTIFACT_ROOT`` unset it deletes
    the directory on exit.  ``honest_measured`` returns ``o`` to its caller, and consumers
    (and ``is_binding_eligible`` itself) re-measure the bytes named by ``o["path"]`` after the
    call returns -- an ephemeral directory would make binding eligibility depend on whether the
    env var happens to be set (repo BLK-4: "Do not make correctness depend on the env var").
    Honour the same declared artifact root when it is set; otherwise use a persistent temp dir.
    """
    root = os.environ.get("GATE3_ARTIFACT_ROOT")
    if root:
        d = pathlib.Path(root) / name
        d.mkdir(parents=True, exist_ok=True)
        return str(d)
    return tempfile.mkdtemp(prefix=f"gate3-{name}-")


def honest_measured(recipe="cfr_4s_shape", out_name="honest.mp4", interval=(0, 50),
                    attempt_id="att", revision="rev"):
    """A CFR fixture plus an honest MEASURED source_pts record over it."""
    o = generate_fixture(recipe, _persistent_fixture_dir(), out_name=out_name)
    m = parse_iso_bmff_timing(o["path"])
    table = PtsTable(TimeBase(1, m["media_timescale"]), tuple(m["pts_ticks"]))
    rec = refine(table, interval, attempt_id=attempt_id, tool_identity=TOOL,
                 time_domain="source_pts", precision="source-pts",
                 source_revision_id=revision, source_content_digest=o["sha256"],
                 stream_index=0, container_path=o["path"])
    return o, rec


def honest_mapping_artifact(*, mapping_id="map-1", hop="source_pts_to_frame",
                            from_domain="source_pts", to_domain="source_frame",
                            producer_attempt_id="att"):
    """An honest MappingArtifact with a recomputable exact status and full provenance."""
    art = MappingArtifact(
        mapping_id=mapping_id, artifact_type="mapping_artifact",
        digest=hashlib.sha256(mapping_id.encode()).hexdigest(),
        parents=("ref_parent_0001",), retention="run", availability="available",
        hop=hop, method="identity", params={}, validated_sample=(0, 1, 2), residual=0,
        producer_attempt_id=producer_attempt_id, reconstruction=False,
    )
    rec = art.to_record()
    rec["from_domain"] = from_domain
    rec["to_domain"] = to_domain
    return rec


def match_relation_record(*, mapping_ref, mapping_digest, subject_a, subject_b,
                          relation="DUPLICATE", coordinate_space="source_pts_to_frame"):
    """A minimal attributable match/relation artifact for a MATCHED support item."""
    return {
        "artifact_type": "gate3_match_relation",
        "match_relation_ref": f"match_{subject_a}_{subject_b}",
        "mapping_artifact_ref": mapping_ref,
        "mapping_evidence_digest": mapping_digest,
        "subjects": [subject_a, subject_b],
        "relation": relation,
        "coordinate_space_key": coordinate_space,
    }
