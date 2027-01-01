"""Local offline contact sheet and filmstrip for one signed search result."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from . import portable_snapshot as ps
from ._personal_mcp_errors import PersonalMcpDomainError


def instant(entry):
    return Fraction(entry["pts"] * entry["timebase_num"], entry["timebase_den"])


def choose(entries, limit):
    if type(limit) is not int or not 10 <= limit <= 16:
        raise ValueError("INVALID_SAMPLE_LIMIT")
    seen_times, seen_images, unique = set(), set(), []
    for item in sorted(entries, key=lambda e: (instant(e), e["sample_id"])):
        when, digest = instant(item), item["render_sha256"]
        if when in seen_times or digest in seen_images:
            continue
        seen_times.add(when)
        seen_images.add(digest)
        unique.append(item)
    if not unique:
        raise PersonalMcpDomainError("NO_CACHED_PREVIEWS")
    if len(unique) <= limit:
        return unique
    return [unique[round(Fraction(i * (len(unique) - 1), limit - 1))] for i in range(limit)]


def _samples(root, public, occurrence, stream):
    doc = ps.verify(root, public)
    library = doc["library"]
    ps.validate_reader(root, library)
    manifest, identity, _ = ps.inspect(root, library)
    allowed = {(w["window_fingerprint"], b["source_revision_id"])
               for w in identity.expected_coverage if w["stream_index"] == stream
               for b in w["occurrence_bindings"] if b["occurrence_id"] == occurrence}
    entries = {
        e["derivative_id"]: (e, data)
        for _, e, data in ps.preview_entries(
            root, library, manifest, identity, signed_files=doc["files"]
        )
        if e["profile"] == "CARD" and e["stream_index"] == stream
        and (e["window_fingerprint"], e["source_revision_id"]) in allowed
    }
    if len({e["source_revision_id"] for e, _ in entries.values()}) > 1:
        raise ValueError("AMBIGUOUS_SOURCE")
    return library, manifest.sha256, entries


_PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>VIP Discovery · Video overview</title>
<style>
body{background:#141619;color:#f2f2f4;margin:4vw;font:16px system-ui}
h1{font-size:24px} label{cursor:pointer;padding:8px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,250px),1fr));gap:16px;margin-top:24px}
figure{margin:0;background:#21242a;border-radius:10px;overflow:hidden}
img{width:100%;aspect-ratio:16/10;object-fit:contain;background:#08090b}
figcaption{padding:12px;font:13px ui-monospace,monospace;color:#cad2df}
#strip:checked ~ main{display:flex;overflow-x:auto;padding-bottom:20px}
#strip:checked ~ main figure{flex:0 0 280px}
</style><h1>VIP Discovery · Video overview</h1>
<input id="sheet" type="radio" name="layout" checked><label for="sheet">Contact sheet</label>
<input id="strip" type="radio" name="layout"><label for="strip">Filmstrip</label>
<main>"""


def render(root, public, occurrence, stream, destination, limit=12):
    library, generation, entries = _samples(root, public, occurrence, stream)
    selected = choose([entry for entry, _ in entries.values()], limit)
    frames = []
    with ps.publish(destination) as stage:
        stage.mkdir(mode=0o700)
        page = [_PAGE]
        for index, entry in enumerate(selected, 1):
            _, data = entries[entry["derivative_id"]]
            name = f"{index:02d}.jpg"
            (stage / name).write_bytes(data)
            frame = {k: entry[k] for k in ("pts", "timebase_num", "timebase_den", "render_sha256",
                                            "window_fingerprint", "source_revision_id", "sample_id")}
            frames.append(dict(frame, image=name))
            label = f'PTS {int(entry["pts"])} · {int(entry["timebase_num"])}/{int(entry["timebase_den"])}'
            page.append(f'<figure><img src="{name}" alt="Sample {index}"><figcaption>{label}</figcaption></figure>')
        record = dict(library=library, generation=generation, occurrence_id=occurrence,
                      stream_index=stream, requested=limit, frames=frames)
        (stage / "frames.json").write_text(json.dumps(record))
        (stage / "index.html").write_text("".join(page) + "</main></html>")
    return len(frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", required=True, type=Path)
    parser.add_argument("--public", required=True)
    parser.add_argument("--occurrence", required=True)
    parser.add_argument("--stream", required=True, type=int)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--limit", default=12, type=int)
    args = parser.parse_args()
    public = ps.Ed25519PublicKey.from_public_bytes(bytes.fromhex(args.public))
    print(render(args.snapshot, public, args.occurrence, args.stream, args.destination, args.limit))


if __name__ == "__main__":
    main()
