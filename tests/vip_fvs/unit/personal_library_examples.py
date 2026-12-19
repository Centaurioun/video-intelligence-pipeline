"""Generated-only video preparation shared by unit and isolated delivery fixtures."""
from dataclasses import replace
import hashlib

from persistent_local_index.video_persistence import VideoBuildSpec, temporal_binding_sha256
from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ordered_video_window_fingerprint
from vip_fvs.personal_model_ipc import ReleaseIdentity

RELEASE = ReleaseIdentity("generated-video-profile", "r1", "a" * 64)


def _generated_video_spec(entry, frame_payload: bytes):
    template = VideoBuildSpec.synthetic_fixture()
    expected = dict(template.expected_coverage[0])
    source_sha = entry.sha256
    frame_sha = hashlib.sha256(frame_payload).hexdigest()
    window = OrderedVideoWindow(
        source_sha, expected["stream_index"], expected["start_pts"], expected["end_pts_exclusive"],
        expected["timebase_num"], expected["timebase_den"], expected["construction_id"],
        expected["sampling_policy_id"], expected["sampling_policy_version"],
        (OrderedVideoFrame("frame-0", expected["start_pts"], frame_sha, frame_payload),),
    )
    fingerprint = ordered_video_window_fingerprint(window)
    authorization_ref = "generated-root-capability"
    binding = {
        "occurrence_id": entry.occurrence_id,
        "source_revision_id": entry.source_revision_id,
        "authorization_ref": authorization_ref,
        "temporal_binding_sha256": temporal_binding_sha256(
            window_fingerprint=fingerprint, occurrence_id=entry.occurrence_id,
            source_revision_id=entry.source_revision_id, source_sha256=source_sha,
            authorization_ref=authorization_ref, stream_index=window.stream_index,
            start_pts=window.start_pts, end_pts_exclusive=window.end_pts_exclusive,
            timebase_num=window.timebase_num, timebase_den=window.timebase_den,
        ),
    }
    expected.update(source_sha256=source_sha, window_fingerprint=fingerprint,
                    occurrence_bindings=(binding,))
    declared = dict(template.declared_inventory[0])
    declared.update(occurrence_id=entry.occurrence_id, source_revision_id=entry.source_revision_id,
                    source_sha256=source_sha, authorization_ref=authorization_ref)
    return replace(template, declared_inventory=(declared,), expected_coverage=(expected,)), window, (binding,)
