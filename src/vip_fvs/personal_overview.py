"""Bounded source-attributed overviews of verified cached CARD derivatives."""
import base64
import json
import hashlib
import io

from . import personal_library_publication as pub
from . import portable_previews, portable_snapshot as ps
from ._mcp_tool_schemas import DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES
from ._personal_mcp_errors import PersonalMcpDomainError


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


def overview(view, ids, operation, args, *, snapshot=None):
    """Return a page of cached images. Snapshot must already be verified by the caller."""
    layouts = {"library_filmstrip": "FILMSTRIP", "library_contact_sheet": "CONTACT_SHEET"}
    if operation not in layouts:
        raise PersonalMcpDomainError("BRIDGE_ARGUMENTS_INVALID")
    alias = args["library_id"]
    if alias not in ids:
        raise PersonalMcpDomainError("LIBRARY_SCOPE_DENIED")
    if snapshot is None:
        library = alias
        root = view.state
        manifest, identity = pub.completed_generation(view.index, library, view.jobs)
    else:
        root = snapshot
        library = json.loads(ps.read(root, "snapshot.json"))["library"]
        manifest, identity, _ = ps.inspect(root, library)
    if args["generation"] != manifest.sha256:
        raise PersonalMcpDomainError("STALE_GENERATION")
    occurrence, stream = args["source_ref"], args["stream_index"]
    allowed = {(w["window_fingerprint"], b["source_revision_id"])
               for w in identity.expected_coverage if w["stream_index"] == stream
               for b in w["occurrence_bindings"] if b["occurrence_id"] == occurrence}
    if not allowed:
        raise PersonalMcpDomainError("SOURCE_NOT_FOUND")
    entries = {}
    for _, entry, data in ps.preview_entries(root, library, manifest, identity, exporting=snapshot is None):
        if (entry["profile"] == "CARD" and entry["stream_index"] == stream
                and (entry["window_fingerprint"], entry["source_revision_id"]) in allowed):
            entries[entry["derivative_id"]] = (entry, data)
    if len({entry["source_revision_id"] for entry, _ in entries.values()}) > 1:
        raise PersonalMcpDomainError("AMBIGUOUS_SOURCE")
    selected = portable_previews.choose([entry for entry, _ in entries.values()], 12)
    offset = args.get("frame_offset", 0)
    if type(offset) is not int or not 0 <= offset < len(selected):
        raise PersonalMcpDomainError("BRIDGE_ARGUMENTS_INVALID")
    grid = operation == "library_contact_sheet" and "frame_offset" not in args
    frames, images, columns = _render_frames(entries, selected, offset, grid)
    end = offset + len(frames)
    bundle = dict(status="OK", budget=dict(max_serialized_response_bytes=DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES),
                  library_id=alias, generation=manifest.sha256, source_ref=occurrence,
                  stream_index=stream, layout=layouts[operation], columns=columns if grid else 4 if operation == "library_contact_sheet" else 1,
                  frames=frames, total=len(selected), next_offset=end if end < len(selected) else None)
    result = dict(status="OK", bundle=bundle, images=images)
    if len(json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode()) > DEFAULT_MAX_SERIALIZED_RESPONSE_BYTES:
        raise PersonalMcpDomainError("RESPONSE_BUDGET_EXCEEDED")
    return result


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
