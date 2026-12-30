"""Bounded source-attributed overviews of verified cached CARD derivatives."""
import base64
import json
import hashlib
import io

from . import personal_library_publication as pub
from . import portable_previews, portable_snapshot as ps
from ._mcp_tool_schemas import DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES
from .personal_frame_evidence import _serialized_frame_envelope_bytes

_OVERVIEW_LAYOUTS = {
    "library_filmstrip": "FILMSTRIP",
    "library_contact_sheet": "CONTACT_SHEET",
}


def _resolve_response_budget(max_serialized_response_bytes: int | None) -> int:
    if max_serialized_response_bytes is None:
        return DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES
    if type(max_serialized_response_bytes) is not int or max_serialized_response_bytes <= 0:
        raise ValueError("RESPONSE_BUDGET_EXCEEDED")
    return max_serialized_response_bytes


def _load_generation(view, alias, snapshot):
    if snapshot is None:
        manifest, identity = pub.completed_generation(view.index, alias, view.jobs)
        return view.state, alias, manifest, identity
    library = json.loads(ps.read(snapshot, "snapshot.json"))["library"]
    manifest, identity, _ = ps.inspect(snapshot, library)
    return snapshot, library, manifest, identity


def _allowed_source_windows(identity, stream, occurrence):
    allowed = {
        (w["window_fingerprint"], b["source_revision_id"])
        for w in identity.expected_coverage if w["stream_index"] == stream
        for b in w["occurrence_bindings"] if b["occurrence_id"] == occurrence
    }
    if not allowed:
        raise ValueError("SOURCE_NOT_FOUND")
    return allowed


def _collect_card_entries(source_info, args, *, exporting):
    root, library, manifest, identity = source_info
    stream = args["stream_index"]
    allowed = _allowed_source_windows(identity, stream, args["source_ref"])
    entries = {
        entry["derivative_id"]: (entry, data)
        for _, entry, data in ps.preview_entries(root, library, manifest, identity, exporting=exporting)
        if (entry["profile"], entry["stream_index"]) == ("CARD", stream)
        and (entry["window_fingerprint"], entry["source_revision_id"]) in allowed
    }
    if len({entry["source_revision_id"] for entry, _ in entries.values()}) > 1:
        raise ValueError("AMBIGUOUS_SOURCE")
    return entries


def _overview_columns(operation: str, grid: bool, rendered_columns: int) -> int:
    if grid:
        return rendered_columns
    return 4 if operation == "library_contact_sheet" else 1


def _finalize_overview_response(bundle, images, budget: int):
    if _serialized_frame_envelope_bytes(bundle, images) > budget:
        raise ValueError("RESPONSE_BUDGET_EXCEEDED")
    return dict(status="OK", bundle=bundle, images=images)


def _render_frames(entries, selected, offset, grid):
    columns = 1
    frames, images = [], []
    for index, entry in enumerate(selected[offset:offset + (12 if grid else 4)], offset):
        _, data = entries[entry["derivative_id"]]
        ref = f"image_content[{len(images)}]"
        frames.append({key: entry[key] for key in
                       ("pts", "timebase_num", "timebase_den", "sample_id", "window_fingerprint")})
        frames[-1].update(image_ref=ref, index=index)
        images.append(dict(image_ref=ref, artifact_sha256=entry["render_sha256"],
                           mime_type="image/jpeg", data_base64=base64.b64encode(data).decode("ascii")))
    if grid:
        columns = min(4, len(selected))
        jpeg = _compose([entries[e["derivative_id"]][1] for e in selected], columns)
        images = [dict(image_ref="image_content[0]", artifact_sha256=hashlib.sha256(jpeg).hexdigest(),
                       mime_type="image/jpeg", data_base64=base64.b64encode(jpeg).decode("ascii"))]
        for index, frame in enumerate(frames):
            frame.update(image_ref="image_content[0]", row=index // columns, column=index % columns)
    return frames, images, columns


def overview(
    view,
    ids,
    operation,
    args,
    *,
    snapshot=None,
    max_serialized_response_bytes: int | None = None,
):
    """Return a page of cached images. Snapshot must already be verified by the caller."""
    if operation not in _OVERVIEW_LAYOUTS:
        raise ValueError("INVALID_ARGUMENTS")
    alias = args["library_id"]
    if alias not in ids:
        raise ValueError("LIBRARY_SCOPE_DENIED")
    budget = _resolve_response_budget(max_serialized_response_bytes)
    source_info = _load_generation(view, alias, snapshot)
    manifest = source_info[2]
    if args["generation"] != manifest.sha256:
        raise ValueError("STALE_GENERATION")
    entries = _collect_card_entries(source_info, args, exporting=snapshot is None)
    selected = portable_previews.choose([entry for entry, _ in entries.values()], 12)
    offset = args.get("frame_offset", 0)
    if type(offset) is not int or not 0 <= offset < len(selected):
        raise ValueError("INVALID_ARGUMENTS")
    grid = operation == "library_contact_sheet" and "frame_offset" not in args
    frames, images, columns = _render_frames(entries, selected, offset, grid)
    end = offset + len(frames)
    bundle = dict(
        status="OK",
        budget=dict(max_serialized_response_bytes=budget),
        library_id=alias,
        generation=manifest.sha256,
        source_ref=args["source_ref"],
        stream_index=args["stream_index"],
        layout=_OVERVIEW_LAYOUTS[operation],
        columns=_overview_columns(operation, grid, columns),
        frames=frames,
        total=len(selected),
        next_offset=end if end < len(selected) else None,
    )
    return _finalize_overview_response(bundle, images, budget)


def _compose(samples, columns):
    from PIL import Image
    rows = (len(samples) + columns - 1) // columns
    canvas = Image.new("RGB", (columns * 256, rows * 160), "#13161b")
    for i, sample in enumerate(samples):
        with Image.open(io.BytesIO(sample)) as image:
            image.thumbnail((252, 156))
            canvas.paste(image, (i % columns * 256 + (256 - image.width) // 2,
                                 i // columns * 160 + (160 - image.height) // 2))
    output = io.BytesIO()
    canvas.save(output, "JPEG", quality=78, optimize=True)
    return output.getvalue()
