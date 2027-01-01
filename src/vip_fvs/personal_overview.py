"""Bounded source-attributed overviews of verified cached CARD derivatives."""
import base64
from dataclasses import dataclass
import hashlib
import io
import json

from . import personal_library_publication as pub
from . import portable_previews, portable_snapshot as ps
from ._personal_mcp_errors import PersonalMcpDomainError
from ._personal_visual_budget import (
    fits_visual_response_budget,
    resolve_visual_response_budget,
)

_LAYOUTS = {
    "library_filmstrip": "FILMSTRIP",
    "library_contact_sheet": "CONTACT_SHEET",
}
_CONTACT_SHEET_RUNGS = (
    ((256, 160), 78),
    ((160, 100), 60),
    ((96, 60), 45),
)


@dataclass(frozen=True)
class _OverviewSpec:
    operation: str
    layout: str
    library_id: str
    generation: str
    source_ref: str
    stream_index: int
    total: int
    max_bytes: int


def _frame_record(entry, image_ref, index):
    frame = {
        key: entry[key]
        for key in ("pts", "timebase_num", "timebase_den", "sample_id", "window_fingerprint")
    }
    frame.update(image_ref=image_ref, index=index)
    return frame


def _image_record(image_ref, artifact_sha256, data):
    return dict(
        image_ref=image_ref,
        artifact_sha256=artifact_sha256,
        mime_type="image/jpeg",
        data_base64=base64.b64encode(data).decode("ascii"),
    )


def _build_bundle(spec, frames, columns, next_offset):
    return dict(
        status="OK",
        budget=dict(max_serialized_response_bytes=spec.max_bytes),
        library_id=spec.library_id,
        generation=spec.generation,
        source_ref=spec.source_ref,
        stream_index=spec.stream_index,
        layout=spec.layout,
        columns=columns,
        frames=frames,
        total=spec.total,
        next_offset=next_offset,
    )


def _fit_filmstrip_page(spec, entries, selected, offset):
    page = selected[offset:offset + 4]
    frames, images = [], []
    for index, entry in enumerate(page, offset):
        _, data = entries[entry["derivative_id"]]
        ref = f"image_content[{len(images)}]"
        frames.append(_frame_record(entry, ref, index))
        images.append(_image_record(ref, entry["render_sha256"], data))
    columns = 4 if spec.operation == "library_contact_sheet" else 1
    for count in range(len(frames), 0, -1):
        cand_frames = frames[:count]
        cand_images = images[:count]
        end = offset + count
        next_offset = end if end < len(selected) else None
        bundle = _build_bundle(spec, cand_frames, columns, next_offset)
        if fits_visual_response_budget(bundle, cand_images, spec.max_bytes):
            return dict(status="OK", bundle=bundle, images=cand_images)
    raise PersonalMcpDomainError("RESPONSE_BUDGET_EXCEEDED")


def _fit_contact_sheet(spec, entries, selected):
    columns = min(4, len(selected))
    samples = [entries[entry["derivative_id"]][1] for entry in selected]
    frames = []
    for index, entry in enumerate(selected):
        frame = _frame_record(entry, "image_content[0]", index)
        frame.update(row=index // columns, column=index % columns)
        frames.append(frame)
    bundle = _build_bundle(spec, frames, columns, None)
    for tile_size, quality in _CONTACT_SHEET_RUNGS:
        jpeg = _compose(samples, columns, tile_size=tile_size, quality=quality)
        images = [_image_record("image_content[0]", hashlib.sha256(jpeg).hexdigest(), jpeg)]
        if fits_visual_response_budget(bundle, images, spec.max_bytes):
            return dict(status="OK", bundle=bundle, images=images)
    raise PersonalMcpDomainError("RESPONSE_BUDGET_EXCEEDED")


def _load_generation(view, alias, snapshot):
    if snapshot is None:
        manifest, identity = pub.completed_generation(view.index, alias, view.jobs)
        return view.state, alias, manifest, identity
    library = json.loads(ps.read(snapshot, "snapshot.json"))["library"]
    manifest, identity, _ = ps.inspect(snapshot, library)
    return snapshot, library, manifest, identity


def _collect_card_entries(source_ctx, stream, occurrence, exporting):
    root, library, manifest, identity = source_ctx
    allowed = {
        (w["window_fingerprint"], b["source_revision_id"])
        for w in identity.expected_coverage if w["stream_index"] == stream
        for b in w["occurrence_bindings"] if b["occurrence_id"] == occurrence
    }
    if not allowed:
        raise PersonalMcpDomainError("SOURCE_NOT_FOUND")
    entries = {}
    for _, entry, data in ps.preview_entries(root, library, manifest, identity, exporting=exporting):
        if (entry["profile"] == "CARD" and entry["stream_index"] == stream
                and (entry["window_fingerprint"], entry["source_revision_id"]) in allowed):
            entries[entry["derivative_id"]] = (entry, data)
    if len({entry["source_revision_id"] for entry, _ in entries.values()}) > 1:
        raise PersonalMcpDomainError("AMBIGUOUS_SOURCE")
    return entries


def overview(view, ids, operation, args, *, snapshot=None, policy=None):
    """Return a page of cached images. Snapshot must already be verified by the caller."""
    if operation not in _LAYOUTS:
        raise PersonalMcpDomainError("BRIDGE_ARGUMENTS_INVALID")
    alias = args["library_id"]
    if alias not in ids:
        raise PersonalMcpDomainError("LIBRARY_SCOPE_DENIED")
    max_bytes = resolve_visual_response_budget(policy)
    source_ctx = _load_generation(view, alias, snapshot)
    manifest = source_ctx[2]
    if args["generation"] != manifest.sha256:
        raise PersonalMcpDomainError("STALE_GENERATION")
    occurrence, stream = args["source_ref"], args["stream_index"]
    entries = _collect_card_entries(source_ctx, stream, occurrence, snapshot is None)
    selected = portable_previews.choose([entry for entry, _ in entries.values()], 12)
    offset = args.get("frame_offset", 0)
    if type(offset) is not int or not 0 <= offset < len(selected):
        raise PersonalMcpDomainError("BRIDGE_ARGUMENTS_INVALID")
    spec = _OverviewSpec(
        operation=operation,
        layout=_LAYOUTS[operation],
        library_id=alias,
        generation=manifest.sha256,
        source_ref=occurrence,
        stream_index=stream,
        total=len(selected),
        max_bytes=max_bytes,
    )
    if operation == "library_contact_sheet" and "frame_offset" not in args:
        return _fit_contact_sheet(spec, entries, selected)
    return _fit_filmstrip_page(spec, entries, selected, offset)


def _compose(samples, columns, *, tile_size=(256, 160), quality=78):
    from PIL import Image

    tile_w, tile_h = tile_size
    thumb_box = (max(1, tile_w - 4), max(1, tile_h - 4))
    rows = (len(samples) + columns - 1) // columns
    canvas = Image.new("RGB", (columns * tile_w, rows * tile_h), "#13161b")
    for i, sample in enumerate(samples):
        with Image.open(io.BytesIO(sample)) as image:
            image.thumbnail(thumb_box)
            canvas.paste(image, (i % columns * tile_w + (tile_w - image.width) // 2,
                                 i // columns * tile_h + (tile_h - image.height) // 2))
    output = io.BytesIO()
    canvas.save(output, "JPEG", quality=quality, optimize=True)
    return output.getvalue()
