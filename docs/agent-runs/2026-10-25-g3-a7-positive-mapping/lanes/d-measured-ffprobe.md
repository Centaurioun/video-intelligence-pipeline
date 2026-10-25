# Lane D — MEASURED ffprobe `stream.id` / `index` vs ISO-BMFF `tkhd.track_ID` / `trak` ordinal

**Lane:** `lane-d-measured` (task-4) · **Mode:** MEASURED synthetic-only experiment · **Write scope:** this file only
**Worktree:** `.g3a7-worktrees/positive-mapping` · **Base SHA:** `7b72e2b35716d4877d937c1eaff57cc160bc9c15`
**Environment:** `/opt/homebrew/bin/ffprobe` 9.0.2 (ffmpeg 9.0.2, Apple clang 21.0.0.3.34.2) · `python3` 3.9.6 (stdlib only; `PYTHONPATH=<worktree>/src`)
**Scratch dir:** `/tmp/a7lane-d/` (`gen_parse.py`, `variants.py`, `variants2.py`, `*/**.mp4`, `*.ffprobe.json`, `summary.json`)
**No** source/test/schema edit, **no** git commit, **no** network, **no** real media. All bytes are synthetic ISO-BMFF written by `src/gate3/fixturegen.py` or by byte-patching those bytes in `/tmp`.

## Evidence-class legend

Only `MEASURED` and `NOT_OBSERVED` are used (task grant). `MEASURED` = the fact is the exact output of a command in `§Reproduction` executed in this lane against `/tmp/a7lane-d/*`, or an exact byte read of those files. `NOT_OBSERVED` = not available/tested in this lane; absence is stated, never guessed.

---

## 1. Generated fixtures (fixturegen output, unmodified)

| # | Recipe / shape | sha256 | bytes | trak layout (box order) | tkhd track_IDs as parsed |
|---|---|---|---|---|---|
| 1 | `cfr_4s_shape` — single video | `56ab06f32f6975e7d2a2776b6fdf8c300377a63deea9fc87f66a336977fef88a` | 538 | `[vide]` | `[0]` |
| 2 | `audio_then_video` — audio then video | `46bd5fa913c0efe0fdc54149053732383d2e05f4dd7b5e5ed89e9691acaebbbd` | 804 | `[soun, vide]` | `[0, 0]` |
| 3 | `multitrack_video_ambiguous` — two video traks | `90da3c39932d7017c1cf1ccf453e8f414e6ed5ff55046599de2cc94a93e3019a` | 804 | `[vide(1000), vide(48000)]` | `[0, 0]` |
| 4 | `ctts_reorder_signed` — single video + `ctts` | `1e2e5d47bd1588eae4b91bb8efba1629f52d07168ad99e1cdb0b818238c9d33a` | 514 | `[vide]` | `[0]` |

### 1.1 Independent byte-parse of `moov/trak/tkhd` (v0 full-box, measured field-by-field)

Example `audio_then_video` trak 0 `tkhd` (offset 152, size 92) hex from `xxd`-equivalent python read:

```
00 00 00 5c 74 6b 68 64  00 00 00 03  00 00 00 00  00 00 00 01
00 00 00 00              00 00 00 78  00 ... (60 more zero bytes)
```

| trak (per fixture) | box size | version | flags | creation_time | modification_time | **track_ID** | reserved | duration |
|---|---|---|---|---|---|---|---|---|
| `cfr_4s_shape`[0] | 92 | 0 | 3 | 0 | **1** | **0** | 100 | 0 |
| `audio_then_video`[0] soun | 92 | 0 | 3 | 0 | **1** | **0** | 120 | 0 |
| `audio_then_video`[1] vide | 92 | 0 | 3 | 0 | **2** | **0** | 150 | 0 |
| `multitrack_video_ambiguous`[0] | 92 | 0 | 3 | 0 | **1** | **0** | 120 | 0 |
| `multitrack_video_ambiguous`[1] | 92 | 0 | 3 | 0 | **2** | **0** | 3003 | 0 |
| `ctts_reorder_signed`[0] | 92 | 0 | 3 | 0 | **1** | **0** | 160 | 0 |

**MEASURED fixturegen defect** (`src/gate3/fixturegen.py:21` `_tkhd`): payload is
`struct.pack(">II",0,track)+b"\0"*4+struct.pack(">I",d)+b"\0"*64`, i.e. the v0 field slots map as
`creation_time=0`, `modification_time=track ordinal`, `track_ID=0`, `reserved=duration`, `duration=0`.
Consequences: **every `trak` has `tkhd.track_ID == 0` (non-conformant; must be a unique nonzero value), every real duration field is 0, the intended ordinal is misplaced into `modification_time`, and the intended duration is misplaced into the mandatory-zero `reserved` field.** Box size 92 and the 60 trailing padding bytes *are* spec-conformant — only the four fields above are misplaced. `mdhd` (`:27`) is separately correct.

### 1.2 Measured `ffprobe -show_streams -show_format` output

| # | file | exit | stream `index` | stream `id` | `codec_type` | `codec_name` | `time_base` | `nb_frames` | `duration` |
|---|---|---|---|---|---|---|---|---|---|
| 1 | `cfr_4s_shape` | 0 | 0 | `"0x0"` | video | `null` | `1/25` | `"8"` | `"4.000000"` |
| 2 | `audio_then_video` | 0 | 0 | `"0x0"` | audio | `null` | `1/1000` | `"3"` | `"0.120000"` |
| 2 | `audio_then_video` | 0 | 1 | `"0x0"` | video | `null` | `1/1000` | `"3"` | `"0.150000"` |
| 3 | `multitrack_video_ambiguous` | 0 | 0 | `"0x0"` | video | `null` | `1/1000` | `"3"` | `"0.120000"` |
| 3 | `multitrack_video_ambiguous` | 0 | 1 | `"0x0"` | video | `null` | `1/48000` | `"3"` | `"0.062562"` |
| 4 | `ctts_reorder_signed` | 0 | 0 | `"0x0"` | video | `null` | `1/1000` | `"4"` | `"0.160000"` |

Field/value types (verbatim from JSON): `index` → JSON **number** (int, 0-based); `id` → JSON **string**, lowercase hex with `0x` prefix (`"0x0"`, `"0x1"`, `"0x10"`, `"0x1000"`, `"0xffffffff"`); `codec_name` → JSON `null` for every fixturegen stream; `nb_frames` → JSON **string** (`"3"`); `duration` → JSON **string** (`"0.120000"`, 6-decimal fixed point); `time_base` → JSON string (`"1/1000"`). `format.format_name` = `"mov,mp4,m4a,3gp,3g2,mj2"`.

Verbatim excerpt (`audio_then_video`, stream 0; elided middle fields marked `…`):

```json
{ "index": 0, "codec_type": "audio", "codec_tag_string": "synt", "codec_tag": "0x746e7973",
  "sample_rate": "1000", "channels": 0, "bits_per_sample": 0, "id": "0x0",
  "time_base": "1/1000", "start_pts": 0, "start_time": "0.000000",
  "duration_ts": 120, "duration": "0.120000", "nb_frames": "3", "disposition": { … } }
```

`-v error` stderr for every fixturegen file: `[mov,mp4,m4a,3gp,3g2,mj2 @ 0x…] Sample size 1937007471 is too large`
(`1937007471 == 0x7374636F == ASCII "stco"`: the ffmpeg mov demuxer mis-reads the following `stco` box as a sample entry because the `stsd` sample entry is a bogus 16-byte `synt` entry). At `-v warning` it additionally prints `overread end of atom 'stsd' by 20 bytes` / `by 70 bytes`, `overread end of atom 'stsz' by 12 bytes`, `Could not find codec parameters for stream N (… unknown codec)`, `Unsupported codec with id 0 for input stream N`. None of these change `id`/`index`.

---

## 2. Hand-crafted /tmp variants (tkhd payload and box edits only; base bytes as in §1)

| variant | base | mutation | ffprobe exit | streams emitted | `index`→`id` | notes / warnings |
|---|---|---|---|---|---|---|
| `av_trackid_1_2` | #2 | tkhd track_ID := 1,2 (conformant unique) | 0 | 2 (audio, video) | `0→"0x1"`, `1→"0x2"` | same stderr as base; id == track_ID |
| `av_trackid_reversed_2_1` | #2 | track_ID := 2,1 (reversed) | 0 | 2 (audio, video) | `0→"0x2"`, `1→"0x1"` | **order unchanged ⇒ order-based, not id-sorted** |
| `av_trackid_16_4096` | #2 | track_ID := 16,4096 | 0 | 2 | `0→"0x10"`, `1→"0x1000"` | hex formatting (`0x10` ≠ decimal 10) |
| `av_trackid_max_7` | #2 | track_ID := 4294967295,7 | 0 | 2 | `0→"0xffffffff"`, `1→"0x7"` | legal u32 max; **collides with missing-tkhd sentinel** |
| `mt_trackid_dup_1_1` | #3 | both track_ID := 1 (duplicate) | 0 | 2 (video, video) | `0→"0x1"`, `1→"0x1"` | **no error, no warning**; id non-unique ⇒ not identifying |
| `mt_trackid_1_2` | #3 | track_ID := 1,2 | 0 | 2 (video, video) | `0→"0x1"`, `1→"0x2"` | id == track_ID |
| `av_no_tkhd_trak1` | #2 | remove trak1 `tkhd` box (fix trak/moov sizes) | 0 | 2 (audio, video) | `0→"0x0"`, `1→"0xffffffff"` | stream still emitted; sentinel `0xffffffff` |
| `av_no_tkhd_trak0` | #2 | remove trak0 `tkhd` | 0 | 2 | `0→"0xffffffff"`, `1→"0x0"` | index↔ordinal preserved |
| `av_trak0_bare` | #2 | remove trak0 `tkhd` **and** `mdia` | 0 | 2 (data, video) | `0→"0xffffffff"`, `1→"0x0"` | degenerate trak still yields a stream (codec_type `data`) |
| `av_trak1_tkhd_size8` | #2 | trak1 `tkhd` size shrunk to 8 | 0 | 2 (data, video) | `0→"0xffffffff"`, `1→"0x6d646864"` | `0x6d646864 == ASCII "mdhd"`: malformed tkhd makes ffprobe read the *next box's type bytes* as track_ID; no warning |
| `av_handler_hint` | #2 | trak1 `hdlr` handler_type := `hint` | 0 | 2 (audio, data) | `0→"0x0"`, `1→"0x0"` | stream still emitted; `codec_type:"data"` |
| `av_handler_meta` | #2 | trak0 `hdlr` := `meta` | 0 | 2 (data, video) | `0→"0x0"`, `1→"0x0"` | stream still emitted; `codec_type:"data"` |
| `av_no_mdia_trak0` | #2 | remove trak0 `mdia` | 0 | 2 (data, video) | `0→"0x0"`, `1→"0x0"` | emitted as `data`; index preserved |
| `av_no_stbl_trak1` | #2 | remove trak1 `mdia/minf/stbl` | 0 | 2 (audio, video) | `0→"0x0"`, `1→"0x0"` | `nb_frames:null` for broken trak; index preserved |
| `mt_no_mdia_trak0` | #3 | remove trak0 `mdia` | 0 | 2 (data, video) | `0→"0x0"`, `1→"0x0"` | index preserved |
| `frag_video` (synthetic lavfi, not fixturegen) | — | fragmented MP4, `empty_moov` video-only | 0 | 1 (h264) | `0→"0x1"` | no warnings; `nb_frames:null`; `moov`(trak tkhd id=1) + `moof`+`mdat`+`mfra` |
| `frag_av` (synthetic lavfi, not fixturegen) | — | fragmented MP4, `empty_moov` video+audio | 0 | 2 (h264, aac) | `0→"0x1"`, `1→"0x2"` | no warnings; ids from `moov/trak/tkhd` (1,2); order = moov trak order |

**Stream-count invariant:** in all 17 probed shapes (4 fixturegen + 13 hand-crafted), `len(streams) == len(moov/trak)` (1→1, 2→2). No trak was skipped, including a `trak` with no `tkhd` *and* no `mdia` (bare trak). No exit code other than 0 was observed for any of the 17 files.

---

## 3. Findings

1. **MEASURED — ffprobe stream `id` *is* the ISO-BMFF `tkhd.track_ID`, rendered as a lowercase `0x`-prefixed hex string.** Cross-check by byte-patching only the 4-byte track_ID slot: track_ID 1,2 → `"0x1"`,`"0x2"`; 16,4096 → `"0x10"`,`"0x1000"`; 4294967295,7 → `"0xffffffff"`,`"0x7"`. This holds for single- and multi-trak, audio/video and video/video layouts, and for fragmented MP4 (`frag_av`: moov tkhd ids 1,2 → `"0x1"`,`"0x2"`). Therefore an ffprobe-side track_ID fact **is available for ISO-BMFF** (format is `...mov,mp4,...`), as a JSON string, not an int.
2. **MEASURED — ffprobe stream array order equals `moov/trak` box order, and `index` is order-based, not id-based.** `av_trackid_reversed_2_1` (trak0 id=2, trak1 id=1) still emits stream 0 = trak0 audio (`id "0x2"`) and stream 1 = trak1 video (`id "0x1"`). `index` = 0-based position in the emitted array. In every probed layout `index == trak ordinal` (0/1; two-video: 0/1 with time_base `1/1000` then `1/48000`), including audio-before-video.
3. **MEASURED — the repo's current fixtures cannot back any track_ID-based mapping.** All 6 traks generated across the 4 recipes have `tkhd.track_ID == 0`, so every ffprobe stream `id` is `"0x0"`; ids are duplicated and non-unique by construction. Cause is the `_tkhd` field displacement in `src/gate3/fixturegen.py:21` (§1.1).
4. **MEASURED — a missing/unreadable `tkhd` yields `id "0xffffffff"`, not an error.** Removing the `tkhd` box from a trak: ffprobe exit 0, stream still emitted, `id` = `"0xffffffff"` (`av_no_tkhd_trak0`, `av_no_tkhd_trak1`, `av_trak0_bare`). That sentinel is also producible by a legal `track_ID == 0xFFFFFFFF` (measured `av_trackid_max_7`), so `0xffffffff` cannot be distinguished from a real max-valued id by the JSON alone.
5. **MEASURED — duplicate `track_ID` is silently tolerated.** `mt_trackid_dup_1_1`: both streams `id "0x1"`, exit 0, no specific warning. `id` alone cannot disambiguate duplicate tracks.
6. **MEASURED — a malformed `tkhd` produces a garbage `id` with no error.** With trak1 `tkhd` box size forced to 8, stream 1 got `id "0x6d646864"` = ASCII `"mdhd"` (ffprobe read the next box's type bytes as track_ID); exit 0, no tkhd-specific warning. A nonzero `id` therefore does **not** prove a valid `tkhd`.
7. **MEASURED — unknown handler does not suppress the stream.** `hint` and `meta` handlers both yield a stream with `codec_type:"data"`, `id` unchanged (`"0x0"` from fixturegen bytes), exit 0. So unknown-handler traks occupy stream positions and `index` still tracks the trak ordinal.
8. **MEASURED — a trak with no `mdia` (and even a bare `trak` with neither `tkhd` nor `mdia`) still emits a stream** (`av_trak0_bare`: stream 0 `codec_type:"data"`, `id:"0xffffffff"`, `nb_frames:null`). The invariant `stream_count == trak_count` held in every case, so the ordinal namespace is not perturbed by degenerate traks — but the corresponding `id` is not meaningful.
9. **MEASURED — fixturegen stream payload warnings are unrelated to identity.** `synt` sample entries cause `Sample size 1937007471 is too large` (0x7374636F `"stco"`), `overread end of atom 'stsd'…`, and `codec_name:null`; exit is 0 and `id`/`index` are unaffected.
10. **MEASURED (container side, cross-lane pointer) — an *independent container-route* track_ID is not currently available.** `src/gate3/container.py:165-170` enumerates `moov/trak` and publishes `traks_index` (all-trak ordinal) as `stream_index`, and never reads `tkhd`. This lane's byte-patch proves the ffprobe route *can* expose track_ID, but the repo's container route exposes only ordinal — see Lane B for the read-only citation map.
11. **NOT_OBSERVED — a single-stream `id` ↔ two independent nonzero track_ID sources agreement on real media.** This lane cannot corroborate with any second independent parser/producer beyond its own byte-patch; both readings derive from the same synthetic bytes.

---

## 4. Conditions: provable positive mapping vs mandatory refusal

**A positive `track_ID`-based mapping (ffprobe `index`/`id` ↔ `moov/trak` ordinal/`track_ID`) is provable only when ALL of:**

- **P1** exactly one ffprobe stream is emitted per direct `moov/trak` (`len(streams) == len(traks)`); the ordinal correspondence is **order-based**, so this count equality is the load-bearing premise (observed in all 17 shapes, but must be checked per file).
- **P2** every `trak` has a parseable `tkhd`, and every `tkhd.track_ID` is **nonzero and unique** across traks (conformant ISO-BMFF).
- **P3** the container-side route independently parses `tkhd.track_ID` from the same bytes and agrees with ffprobe's `id` (currently **false at base**: `container.py` never reads `tkhd`, so only the ffprobe source exists).
- **P4** the ffprobe `id` string is parsed as hex (`int(s, 16)`), never decimal — `"0x10"` is 16, `"0x1000"` is 4096.
- **P5** both readings come from the same digest-bound bytes (ffprobe on the snapshot file; container parse on the same bytes/digest).
- **P6** demuxer family is `mov,mp4,m4a,3gp,3g2,mj2`; other demuxers are `NOT_OBSERVED` (id formatting may differ).

**Mandatory refusal when ANY of:**

- **R1** any stream `id == "0x0"` and/or duplicate ids exist — **the current fixturegen state (all ids `0x0`) is exactly this case** ⇒ refuse; identity is ambiguous.
- **R2** any `id == "0xffffffff"` (missing/unreadable `tkhd`, indistinguishable from legal max id).
- **R3** `tkhd` is malformed/short (measured: garbage `0x6d646864` from the next box type) — nonzero does not imply valid.
- **R4** `len(streams) != len(moov/trak)` (not observed; any mismatch breaks the order-based premise and must refuse rather than guess).
- **R5** the container route cannot corroborate `track_ID` — at base this is always true, so a *positive mapping claim* between the two routes must be refused even though ffprobe-side `id` exists; only "index = all-trak ordinal, order-based" is assertable, and only under P1.
- **R6** fragmented MP4 where `mvex/trex` default track ids could disagree with `moov/trak/tkhd` — this lane did not measure that mismatch (`NOT_OBSERVED`) ⇒ refuse conflicting cases.
- **R7** non-ISO-BMFF container or non-`mov` demuxer (`NOT_OBSERVED`) ⇒ refuse.

**Direct answer:** *For ISO-BMFF, yes — `ffprobe -show_streams` stream `id` **is** the `tkhd.track_ID` (lowercase `0x`-hex string), and the ffprobe `index` ↔ `trak` ordinal correspondence is **order-based (emission/box order), not id-based**.* But with repo-generated fixtures (`track_ID == 0` everywhere) and a container parser that never reads `tkhd`, no **positive** mapping is currently provable.

---

## 5. Exact reproduction commands

```bash
WORKTREE=/Users/yusuf/Repos/video-intelligence-pipeline/.g3a7-worktrees/positive-mapping
mkdir -p /tmp/a7lane-d && cd /tmp/a7lane-d

# (1) generate fixtures + independent tkhd byte-parse (writes parsed.json)
PYTHONPATH="$WORKTREE/src" python3 gen_parse.py     # script body: §5.1

# (2) probe every file; ids/indexes land in *.ffprobe.json
for f in cfr_4s_shape audio_then_video multitrack_video_ambiguous ctts_reorder_signed; do
  /opt/homebrew/bin/ffprobe -v warning -of json -show_streams -show_format "$f.mp4" \
    > "$f.ffprobe.json" 2> "$f.ffprobe.err"
  python3 -c "import json,sys;d=json.load(open('$f.ffprobe.json'));[print(s.get('index'),repr(s.get('id')),s.get('codec_type'),s.get('time_base'),s.get('nb_frames'),s.get('duration')) for s in d['streams']]"
done

# (3) hand-crafted variants (tkhd payload := ids / duplicated / removed / unknown handler / malformed)
python3 variants.py && python3 variants2.py

# (4) fragmented-MP4 shape (synthetic lavfi; no real content)
/opt/homebrew/bin/ffmpeg -hide_banner -loglevel error -y -f lavfi -i "testsrc2=duration=0.4:size=64x64:rate=5" \
  -c:v libx264 -pix_fmt yuv420p -movflags frag_keyframe+empty_moov frag_video.mp4
/opt/homebrew/bin/ffmpeg -hide_banner -loglevel error -y -f lavfi -i "testsrc2=duration=0.4:size=64x64:rate=5" \
  -f lavfi -i "sine=frequency=440:duration=0.4" -c:v libx264 -pix_fmt yuv420p -c:a aac \
  -movflags frag_keyframe+empty_moov frag_av.mp4
/opt/homebrew/bin/ffprobe -v error -of json -show_streams frag_av.mp4
```

### 5.1 Core generator/parser snippet (same logic as `gen_parse.py`)

```python
import sys, struct, json, hashlib, pathlib
sys.path.insert(0, "<worktree>/src")
from gate3 import fixturegen as fg
OUT = pathlib.Path("/tmp/a7lane-d"); OUT.mkdir(exist_ok=True)
def boxes(d, s, e):
    i = s
    while i + 8 <= e:
        n = struct.unpack(">I", d[i:i+4])[0]; t = d[i+4:i+8]
        yield t, i, n
        if n < 8: break
        i += n
def find(d, path, s=0, e=None):
    e = len(d) if e is None else e
    if not path: return (s, e)
    for t, i, n in boxes(d, s, e):
        if t == path[0]:
            return find(d, path[1:], i+8, i+n)
    return None
for name in ["cfr_4s_shape","audio_then_video","multitrack_video_ambiguous","ctts_reorder_signed"]:
    blob = fg.build_recipe(name); (OUT/f"{name}.mp4").write_bytes(blob)
    for k, (ti, tn) in enumerate([(i, n) for t, i, n in boxes(blob, find(blob,[b"moov"])[0]+8, find(blob,[b"moov"])[1]) if t == b"trak"]):
        tk = find(blob, [b"tkhd"], ti+8, ti+tn); i = tk[0]
        c, m, tid, res, dur = struct.unpack(">IIIII", blob[i+12:i+32])
        print(name, k, "track_ID=", tid, "mtime=", m, "reserved=", res, "duration=", dur)
```

---

## 6. NOT_OBSERVED

- A shape where ffprobe emits **fewer** streams than `moov/trak` boxes (skipped trak): never observed; the `R4` refusal is precautionary.
- Real/archive media, real codec sample entries, tkhd **version 1**, 64-bit boxes (`size==1`), `stsd` with recognized codecs (h264/aac fixtures here are ffmpeg-lavfi, not fixturegen).
- Whether ffprobe prefers `mvex/trex` default track_ID over `tkhd.track_ID` when they disagree (fragmented shapes measured here had agreeing ids).
- libavformat source-level proof of the `0x%x` formatting path — only behavioral measurement, no ffmpeg source inspected.
- Behaviour of other demuxers/containers (mkv, ts, etc.) where `id` formatting may be decimal.
- Any consumer in `src/vip_fvs/**` reading `stream.id` (Lane A / Lane C scope), and any real-media evidence for a two-source track_ID agreement (Lane A/B scope).
