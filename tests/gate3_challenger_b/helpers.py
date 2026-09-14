from __future__ import annotations
import hashlib
import struct
from pathlib import Path


def box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack('>I4s', 8 + len(payload), kind) + payload


def fullbox(version: int = 0, flags: int = 0) -> bytes:
    return bytes([version]) + flags.to_bytes(3, 'big')


def mdhd(timescale: int, duration: int) -> bytes:
    payload = fullbox() + struct.pack('>IIII', 0, 0, timescale, duration) + struct.pack('>HH', 0, 0)
    return box(b'mdhd', payload)


def stts(sample_deltas: list[int]) -> bytes:
    entries = []
    if sample_deltas:
        run_delta = sample_deltas[0]
        run_count = 1
        for d in sample_deltas[1:]:
            if d == run_delta:
                run_count += 1
            else:
                entries.append((run_count, run_delta))
                run_delta = d
                run_count = 1
        entries.append((run_count, run_delta))
    payload = fullbox() + struct.pack('>I', len(entries))
    payload += b''.join(struct.pack('>II', c, d) for c, d in entries)
    return box(b'stts', payload)


def timing_track(timescale: int, sample_deltas: list[int], duration: int | None = None) -> bytes:
    if duration is None:
        duration = sum(sample_deltas)
    stbl = box(b'stbl', stts(sample_deltas))
    minf = box(b'minf', stbl)
    mdia = box(b'mdia', mdhd(timescale, duration) + minf)
    return box(b'trak', mdia)


def make_mp4(path: str | Path, *, timescale: int, sample_deltas: list[int], duration: int | None = None,
             extra_tracks: list[bytes] | None = None) -> dict:
    tracks = [timing_track(timescale, sample_deltas, duration)] + list(extra_tracks or [])
    blob = box(b'ftyp', b'isom\x00\x00\x00\x00isom') + box(b'moov', b''.join(tracks))
    path = Path(path)
    path.write_bytes(blob)
    pts = []
    t = 0
    for d in sample_deltas:
        pts.append(t)
        t += d
    return {
        'path': str(path),
        'sha256': hashlib.sha256(blob).hexdigest(),
        'pts_ticks': tuple(pts),
        'duration_ts': duration if duration is not None else sum(sample_deltas),
    }
