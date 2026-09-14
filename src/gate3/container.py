"""Minimal ISO-BMFF timing measurement against named synthetic container bytes."""
from __future__ import annotations
import hashlib,pathlib,struct
DERIVATION="iso-bmff: mdhd.timescale + stts + elst"
def _boxes(raw,start=0,end=None):
    end=len(raw) if end is None else end;pos=start
    while pos+8<=end:
        size,typ=struct.unpack_from(">I4s",raw,pos)
        if size<8 or pos+size>end:raise ValueError("invalid box")
        yield typ,pos+8,pos+size,pos
        pos+=size
def _find(raw,typ,start=0,end=None):
    for t,a,b,p in _boxes(raw,start,end):
        if t==typ:return a,b,p
    return None
def _find_path(raw,path,start=0,end=None):
    cur=(start,len(raw) if end is None else end,None)
    for typ in path:
        f=_find(raw,typ,cur[0],cur[1])
        if not f:return None
        cur=f
    return cur
def _parse_full_header(raw,a):return a+4
def _parse_mdhd(raw,a):
    p=_parse_full_header(raw,a); _c,_m,ts,d=struct.unpack_from(">IIII",raw,p);return ts,d
def _parse_stts(raw,a):
    p=_parse_full_header(raw,a);n=struct.unpack_from(">I",raw,p)[0];p+=4;out=[]
    for _ in range(n):
        c,d=struct.unpack_from(">II",raw,p);p+=8;out.extend([d]*c)
    return tuple(out)
def _parse_elst(raw,a):
    p=_parse_full_header(raw,a);n=struct.unpack_from(">I",raw,p)[0];p+=4
    if n<1:return 0
    _seg,media_time=struct.unpack_from(">Ii",raw,p);return media_time
def parse_iso_bmff_timing(path):
    raw=pathlib.Path(path).read_bytes();moov=_find(raw,b"moov")
    if not moov:raise ValueError("moov missing")
    traks=[x for x in _boxes(raw,moov[0],moov[1]) if x[0]==b"trak"]
    timing=[]
    for idx,(_t,a,b,_p) in enumerate(traks):
        md=_find_path(raw,[b"mdia",b"mdhd"],a,b);st=_find_path(raw,[b"mdia",b"minf",b"stbl",b"stts"],a,b)
        if md and st:timing.append((idx,a,b,md,st))
    if not timing:raise ValueError("no timing-bearing trak")
    stream_index,a,b,md,st=timing[0];ts,dur=_parse_mdhd(raw,md[0]);deltas=_parse_stts(raw,st[0])
    if not deltas:raise ValueError("empty stts")
    pts=[];cur=0
    for delta in deltas:
        pts.append(cur);cur+=delta
    tail=deltas[-1];computed=pts[-1]+tail
    el=_find_path(raw,[b"edts",b"elst"],a,b);origin=_parse_elst(raw,el[0]) if el else 0
    return {"media_timescale":ts,"duration_ts":dur,"duration_consistency":"MATCH" if dur==computed else "MISMATCH","pts_ticks":tuple(pts),"tail_duration_ticks":tail,"nb_frames":len(pts),"media_time_offset":origin,"presentation_origin_ticks":origin,"stream_index":stream_index,"stream_count":len(timing),"stream_identity_derivation":"first_timing_bearing_trak_in_moov_order","derivation":DERIVATION,"source_bytes_sha256":hashlib.sha256(raw).hexdigest()}
