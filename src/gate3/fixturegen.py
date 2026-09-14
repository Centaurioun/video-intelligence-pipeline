"""Pure stdlib deterministic ISO-BMFF synthetic fixture generator."""
from __future__ import annotations
import contextlib,hashlib,os,pathlib,struct,tempfile
@contextlib.contextmanager
def scratch_dir(name="gate3"):
    root=os.environ.get("GATE3_ARTIFACT_ROOT")
    if root:
        d=pathlib.Path(root)/name;d.mkdir(parents=True,exist_ok=True);yield str(d)
    else:
        with tempfile.TemporaryDirectory() as d:yield d
def _box(k,p):return struct.pack(">I",8+len(p))+k+p
def _full(k,v,f,p):return _box(k,struct.pack(">B",v)+f.to_bytes(3,"big")+p)
def _ftyp():return _box(b"ftyp",b"isom"+struct.pack(">I",0x200)+b"isomiso2mp41")
def _mvhd(ts,d):return _full(b"mvhd",0,0,struct.pack(">IIII",0,0,ts,d)+b"\0"*80)
def _tkhd(track,d):return _full(b"tkhd",0,3,struct.pack(">II",0,track)+b"\0"*4+struct.pack(">I",d)+b"\0"*64)
def _elst(mt):return _full(b"elst",0,0,struct.pack(">I",1)+struct.pack(">IiHH",0,mt,1,0))
def _mdhd(ts,d):return _full(b"mdhd",0,0,struct.pack(">IIIIHH",0,0,ts,d,0x55C4,0))
def _hdlr():return _full(b"hdlr",0,0,b"\0"*4+b"vide"+b"\0"*12+b"Synthetic\0")
def _stsd():
    e=struct.pack(">I",16)+b"synt"+b"\0"*6+struct.pack(">H",1);return _full(b"stsd",0,0,struct.pack(">I",1)+e)
def _stts(ds):
    runs=[]
    for d in ds:
        if runs and runs[-1][1]==d:runs[-1][0]+=1
        else:runs.append([1,d])
    p=struct.pack(">I",len(runs))+b"".join(struct.pack(">II",c,d) for c,d in runs)
    return _full(b"stts",0,0,p)
def _tables(n):
    return (_full(b"stsc",0,0,struct.pack(">I",1)+struct.pack(">III",1,n,1))+
            _full(b"stsz",0,0,struct.pack(">II",0,n))+
            _full(b"stco",0,0,struct.pack(">I",1)+struct.pack(">I",0)))
def sample_deltas_from_pts(pts,tail):
    if not pts or tail<=0:raise ValueError("invalid timing")
    ds=[b-a for a,b in zip(pts,pts[1:])]
    if any(x<=0 for x in ds):raise ValueError("PTS must increase")
    return tuple(ds+[tail])
def build_mp4(*,media_timescale,sample_deltas,media_time_offset=0,variant_tag=b"",declared_duration=None):
    duration=sum(sample_deltas);declared=duration if declared_duration is None else declared_duration
    stbl=_box(b"stbl",_stsd()+_stts(sample_deltas)+_tables(len(sample_deltas)))
    mdia=_box(b"mdia",_mdhd(media_timescale,declared)+_hdlr()+_box(b"minf",stbl))
    trak=_box(b"trak",_tkhd(1,declared)+(_box(b"edts",_elst(media_time_offset)) if media_time_offset else b"")+mdia)
    return _ftyp()+_box(b"moov",_mvhd(media_timescale,declared)+trak)+(_box(b"free",variant_tag) if variant_tag else b"")+_box(b"mdat",b"\0"*8)
RECIPES={
 "cfr_4s_shape":{"media_timescale":25,"pts_ticks":(0,13,25,38,50,63,75,88),"tail_duration_ticks":12,"check_in_method":"recipe + oracle metadata only"},
 "cfr_30000_1001":{"media_timescale":30000,"pts_ticks":(0,1001,2002),"tail_duration_ticks":1001,"check_in_method":"recipe + oracle metadata only"},
 "vfr_nonuniform":{"media_timescale":1000,"pts_ticks":(0,40,80,160,280),"tail_duration_ticks":500,"check_in_method":"recipe + oracle metadata only"},
 "revision_reencode":{"media_timescale":25,"pts_ticks":(0,13,25,38,50,63,75,88),"tail_duration_ticks":12,"variant_tag":b"reencode-v2","check_in_method":"recipe + oracle metadata only"},
 "origin_nonzero":{"media_timescale":25,"pts_ticks":(0,13,25,38,50,63,75,88),"tail_duration_ticks":12,"media_time_offset":125,"check_in_method":"recipe + oracle metadata only"}}
def generate_fixture(recipe_name,out_dir,*,out_name):
    r=RECIPES[recipe_name];ds=sample_deltas_from_pts(tuple(r["pts_ticks"]),r["tail_duration_ticks"])
    blob=build_mp4(media_timescale=r["media_timescale"],sample_deltas=ds,media_time_offset=r.get("media_time_offset",0),variant_tag=r.get("variant_tag",b""))
    p=pathlib.Path(out_dir)/out_name;p.write_bytes(blob)
    return {"fixture":recipe_name,"path":str(p),"sha256":hashlib.sha256(blob).hexdigest(),"container_sha256_of_stts":hashlib.sha256(_stts(ds)+_mdhd(r["media_timescale"],sum(ds))).hexdigest(),"byte_count":len(blob)}
