# LANE-B — macOS Bundle Identity / Preservation (REVIEW_ONLY)

**Run / lane / task identity**

| Field | Value |
|---|---|
| `run_id` | `run-20260920-gate0-build-output-identity-architecture-review` |
| `lane_id` | `LANE-B-macos-bundle-identity` |
| Question | What must be preserved for a later independent re-measurement of signed-bundle evidence? |
| Addressed defect | `P-MB-14` / `U-12` — no identity-bearing home for the signed bundle produced at `N4`; `P9` cannot bind `S8`/`S9` to the artifact `N4` produced |
| Write mode | `REVIEW_ONLY` |
| Reviewing | `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (774 lines, sha256 `ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42` in this lane worktree; §7.2, §7.4, §8, §10.4, §12.2 row 3) |
| Nested delegation | none (forbidden) |

---

## 0. Model / reasoning declaration and its evidence basis

**Declared (spawn contract):** provider `deepseek-official`, model `deepseek-flash`, reasoning `high`.

**Effective — `VERIFIED_EFFECTIVE` from supported runtime config, not from a harness identity line.**

`MEASURED` — `cat ~/.dsh/settings.yaml`:

```yaml
agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high
```

`MEASURED` — harness runtime context in this session reported: *"You are an AI agent powered by DeepSeek Harness… powered by the deepseek-flash model."* `MEASURED` — `env` exposes `DSH_SESSION_ID=40e4cb8c-5c85-494e-a640-60833461eba3`, `DSH_HOME=/Users/yusuf/.dsh`, `DSH_SHELL=1`.

**Honest limit (`NOT_OBSERVED`).** No per-child harness identity line naming the effective provider/model/reasoning for *this* child process was observable from inside the child. The evidence is the session-declared runtime context plus the default-model configuration. It is consistent, and I assert no more than that. No `ESCALATION_REQUIRED`: this work is bounded structural/evidence review and did not need materially harder reasoning than `high`; conversely nothing here was performed at `off`/`low`.

---

## 1. Preflight (verbatim)

Commands, `workdir=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-B`:

```
$ git rev-parse HEAD
59b8bfaeeab9aa74763543755c38ca4384102687
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-B-macos-bundle-identity
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-B
$ git status --porcelain
(empty)
```

```yaml
repo_root:       /Users/yusuf/Repos/video-intelligence-pipeline
canonical_root:  /Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path:   /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-B
branch:          agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-B-macos-bundle-identity
base_sha:        59b8bfaeeab9aa74763543755c38ca4384102687
head_sha:        59b8bfaeeab9aa74763543755c38ca4384102687   <-- EQUALS base_sha; preflight PASS
observed_head:   59b8bfaeeab9aa74763543755c38ca4384102687
write_mode:      REVIEW_ONLY
allowed_write_paths:
  - /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-B/docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-B-macos-bundle-identity.md
canonical_HEAD:  59b8bfaeeab9aa74763543755c38ca4384102687 (read-only cross-check)
```

**Canonical-worktree non-interference (`MEASURED`).** After all inspection, `git status --porcelain` in `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` reports only pre-existing untracked entries (`?? .agents/`, `?? .stage-b-build/`, `?? docs/gate0/runs/`, `?? macos/stage_b/.build/`); no tracked path modified. `codesign` was **never executed** (not even read-only forms). No build, sign, network, install, or model download was performed.

---

## 2. Files inspected

| Path (canonical root `.stage-b-build/` = `B/`) | Access |
|---|---|
| `B/StageBSandboxRunner.app/…` (whole bundle, all 7 entries) | read-only `find`, `ls -laR`, `file`, `stat`, `shasum`, `xattr`, `xattr -l`, `ls -le`, `ls -lO`, `readlink`, byte-level parse |
| `B/codesign-entitlements.txt` | read-only |
| `B/designated-requirement.txt` | read-only |
| `B/StageBSandboxRunner.entitlements` | read-only |
| `B/host-discovery.json` | read-only |
| `B/stage-b-v2-run-config.json` | metadata only (`stat`) |
| `scripts/stage-b-build-app.sh` | read-only (whole file, 23 lines) |
| `scripts/stage-b-signed-controller.py` | read-only (`sha256_path` ≈ L89, `app_executable` ≈ L122, `inspect_signature` ≈ L157, `entitlement_inventory`) |
| `macos/stage_b/Info.plist` (via the signed copy `B/…/Contents/Info.plist`) | read-only `plutil -p` |
| spec §3.1, §7.2, §7.3, §7.4, §8, §10.4, §12.2–12.4 | read-only |

`NOT_OBSERVED` / unavailable tools: **`otool` is unusable on this host** — `/usr/bin/otool -l <exe>` exits **69** with *"You have not agreed to the Xcode license agreements. Please run 'sudo xcodebuild -license'…"* (also fails for `-hv` and `/usr/bin/size`). Mach-O claims below are therefore established by **direct read-only byte parsing in Python**, not by `otool`; every such claim is labelled accordingly and the exact field values are quoted so the claim is independently re-checkable.

---

## B1. COMPLETE FILE INVENTORY

`MEASURED` — command (`workdir=B`):

```
find StageBSandboxRunner.app -print | sort | while read p; do
  if [ -L "$p" ]; then t="SYMLINK -> $(readlink "$p")"; elif [ -d "$p" ]; then t="DIRECTORY"; else t="$(file -b "$p")"; fi
  mode=$(stat -f '%Sp' "$p")
  ... sz=$(stat -f '%z') ; sh=$(shasum -a 256)
done
```

Full listing — **7 entries: 4 directories, 3 regular files, 0 symlinks, 0 other types.**

| # | Path (relative to `StageBSandboxRunner.app`) | Type | Mode | Size (bytes) | sha256 |
|---|---|---|---|---|---|
| 1 | `.` | directory | `drwxr-xr-x` | (dir; `st_size` 96) | n/a |
| 2 | `Contents` | directory | `drwxr-xr-x` | (dir; `st_size` 160) | n/a |
| 3 | `Contents/Info.plist` | regular file — `XML 1.0 document text, ASCII text` | `-rw-r--r--` | **514** | `eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318` |
| 4 | `Contents/MacOS` | directory | `drwxr-xr-x` | (dir; `st_size` 96) | n/a |
| 5 | `Contents/MacOS/StageBSandboxRunner` | regular file — `Mach-O 64-bit executable arm64` | `-rwxr-xr-x` | **279856** | `fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef` |
| 6 | `Contents/_CodeSignature` | directory | `drwxr-xr-x` | (dir; `st_size` 96) | n/a |
| 7 | `Contents/_CodeSignature/CodeResources` | regular file — `XML 1.0 document text, ASCII text` | `-rw-r--r--` | **2200** | `6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b` |

`ls -laR` (verbatim, abridged to entries):

```
StageBSandboxRunner.app:
drwxr-xr-x  3 yusuf  staff    96 Sep 14 01:17 .
drwxr-xr-x  5 yusuf  staff   160 Sep 14 01:17 Contents

StageBSandboxRunner.app/Contents:
-rw-r--r--  1 yusuf  staff   514 Sep 15 20:23 Info.plist
drwxr-xr-x  3 yusuf  staff    96 Sep 15 20:23 MacOS
drwxr-xr-x  3 yusuf  staff    96 Sep 14 01:17 _CodeSignature

StageBSandboxRunner.app/Contents/MacOS:
-rwxr-xr-x  1 yusuf  staff 279856 Sep 15 20:23 StageBSandboxRunner

StageBSandboxRunner.app/Contents/_CodeSignature:
-rw-r--r--  1 yusuf  staff  2200 Sep 15 20:23 CodeResources
```

`MEASURED` — ownership and flags (`stat -f 'flags=0x%Xf uid=%u gid=%g %N'`): every one of the 7 entries is `flags=0x0 uid=501 gid=20`.

`MEASURED` — mtimes (`stat -f '%Sm' -t '%Y-%m-%dT%H:%M:%S'`):

| Entry | mtime |
|---|---|
| `StageBSandboxRunner.app` | `2026-09-14T01:17:44` |
| `Contents` | `2026-09-14T01:17:44` |
| `Contents/_CodeSignature` | `2026-09-14T01:17:44` |
| `Contents/Info.plist` | `2026-09-15T20:23:54` |
| `Contents/MacOS` | `2026-09-15T20:23:54` |
| `Contents/MacOS/StageBSandboxRunner` | `2026-09-15T20:23:54` |
| `Contents/_CodeSignature/CodeResources` | `2026-09-15T20:23:54` |

`MEASURED` — birthtimes differ from mtimes and are **not uniform**: all entries `2026-09-14T01:17:44` **except** the executable, whose birthtime is `2026-09-15T20:23:54`. That is direct physical evidence that the executable was **replaced** at sign time (build-stage copy `cp "$PRODUCT" …`, `stage-b-build-app.sh:18`) while the directories were not.

`MEASURED` — sub-second resolution is present on disk (`os.lstat().st_mtime_ns`), e.g. `Contents/Info.plist mtime_ns=1789493034297967970`. This matters for B7.

`MEASURED` — no sparse files: for each regular file `st_blocks*512 == st_size` (2200/8, 279856/552, 514/8).

---

## B2. WHERE THE CODE SIGNATURE ACTUALLY LIVES

**Answer: embedded in the Mach-O, via `LC_CODE_SIGNATURE`; `Contents/_CodeSignature/CodeResources` exists but seals no bundle member.**

`MEASURED` — Mach-O header (read-only Python parse of `Contents/MacOS/StageBSandboxRunner`):

```
magic: 0xfeedfacf (MH_MAGIC_64)
filetype=2 (MH_EXECUTE)  ncmds=31  sizeofcmds=4168  flags=0x200085
LC_SEGMENT_64  __PAGEZERO    fileoff=0       filesize=0
LC_SEGMENT_64  __TEXT        fileoff=0       filesize=98304
LC_SEGMENT_64  __DATA_CONST  fileoff=98304   filesize=16384
LC_SEGMENT_64  __DATA        fileoff=114688  filesize=16384
LC_SEGMENT_64  __LINKEDIT    fileoff=131072  filesize=148784   (end=279856)
[30] off=4184 size=16 LC_CODE_SIGNATURE dataoff=259392 datasz=20464 (end=279856)
```

`MEASURED` — the structure of the embedded signature (offsets are **absolute file offsets**):

| Region | File range | Bytes |
|---|---|---|
| SuperBlob header + index | `[259392, 259444)` | 52 |
| CodeDirectory (slot `0x00000`) | `[259444, 260336)` | 892 |
| Requirements (slot `0x00002`) | `[260336, 260556)` | 220 |
| Entitlements (slot `0x00005`) | `[260556, 261367)` | 811 |
| DER Entitlements (slot `0x00007`) | `[261367, 261848)` | 481 |
| CMS signature (slot `0x10000`, `CSMAGIC_BLOBWRAPPER 0xfade0b01`) | `[261848, 266640)` | 4792 (8 B header + **4784 B CMS**) |
| zero padding to end of `__LINKEDIT` | `[266640, 279856)` | 13216 (all `00`) |

`MEASURED` — SuperBlob header raw bytes and fields:

```
fa de 0c c0 00 00 1c 50 00 00 00 05  00 00 00 00 00 00 00 34  00 00 00 02 00 00 03 b0
 00 00 00 05 00 00 04 8c  00 00 00 07 00 00 07 b7  00 01 00 00 00 00 09 98
magic=0xfade0cc0 (CSMAGIC_EMBEDDED_SIGNATURE)  length=7248  count=5
idx[0] typ=0x00000 off=52     (CodeDirectory)
idx[1] typ=0x00002 off=944    (Requirements)
idx[2] typ=0x00005 off=1164   (Entitlements)
idx[3] typ=0x00007 off=1975   (DER Entitlements)
idx[4] typ=0x10000 off=2456   (CSSLOT_SIGNATURESLOT — CMS)
```

`MEASURED` — the two signature-bearing facts are **both** true and they are different objects:

1. **Mach-O-resident:** the CMS/PKCS#7 SignedData signature is inside the Mach-O's `LC_CODE_SIGNATURE` blob at file `[261848, 266640)`. This is where the *signing identity* (certificate chain) and the *sealed content hashes* live.
2. **Bundle-side:** `Contents/_CodeSignature/CodeResources` is a **sealing manifest** (rules + per-resource hashes), **not** a signature container. It carries no CMS and no certificate. Here it seals nothing (B3).

`NOT_OBSERVED` — `otool -l` could not be run (Xcode licence, exit 69). The Mach-O claim is instead `MEASURED` by byte parse; every field above is quoted verbatim. Cross-validation comes from the retained producer capture `B/codesign-entitlements.txt`, which reports independently-derived values that match the parse exactly: `Format=app bundle with Mach-O thin (arm64)`, `CodeDirectory v=20400 size=892 flags=0x0(none) hashes=16+7 location=embedded`, `Hash type=sha256 size=32`, `Signature size=4784`.

`MEASURED` — hash-chain self-consistency (this is the identity spine):

```
sha256(CodeDirectory blob, 892 B)              = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
B/codesign-entitlements.txt  CandidateCDHashFull = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
B/codesign-entitlements.txt  CMSDigest          = 7620baf7f1883f4778da1f1b4d99d7b54b5e11ccaf15c3c90102d29ef358b8bc
=> CDHash == sha256(CodeDirectory blob) == CMSDigest : TRUE
```

`MEASURED` — CodeDirectory field dump (v3 `0x20400`):

| Field | Value |
|---|---|
| `magic` | `0xfade0c02` (`CSMAGIC_CODEDIRECTORY`) |
| `length` | 892 |
| `version` | `0x20400` |
| `flags` | `0x0` (none — no `CS_HARD`, no `CS_RESTRICT`, no runtime flag) |
| `hashOffset` | 380 |
| `identOffset` | 88 |
| `nSpecialSlots` | 7 |
| `nCodeSlots` | 16 |
| `codeLimit` | 259392 |
| `hashSize` / `hashType` | 32 / **2 = sha256** |
| `platform` | 0 |
| `pageSize` | `0x0e` ⇒ `2^14 = 16384` (so `ceil(259392/16384) = 16` code slots — consistent) |
| `spare2` | 0 |
| `scatterOffset` | 0 |
| `teamOffset` | 145 ⇒ string `VF4LJB772J` |
| `codeLimit64` | 0 |
| `execSegBase`/`Limit`/`Flags` | 0 / 98304 / `0x1` (`CS_EXECSEG_MAIN_BINARY`) |
| identifier string | `org.centaurioun.video-intelligence-pipeline.gate0.stageb` |

`MEASURED` — **the CodeDirectory contains no time or date field.** Its complete field set is `magic, length, version, flags, hashOffset, identOffset, nSpecialSlots, nCodeSlots, codeLimit, hashSize, hashType, platform, pageSize, spare2, scatterOffset, teamOffset, codeLimit64, execSegBase, execSegLimit, execSegFlags` plus two appended NUL-terminated strings (`identifier`, `teamID`) and the `(16+7)×32` hash slots. **This is the structural reason the CDHash is signing-time-invariant while the whole-file hash is not (B8).**

---

## B3. `Contents/_CodeSignature/CodeResources` STRUCTURE

`MEASURED` — **XML plist, not binary plist.** `file -b` = `XML 1.0 document text, ASCII text`; the file begins `<?xml version="1.0" encoding="UTF-8"?>` / `<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">` / `<plist version="1.0">`.

`MEASURED` — top-level keys, exactly four (no others): **`files`, `files2`, `rules`, `rules2`**.

```
"files"  => { }                     <-- EMPTY
"files2" => { }                     <-- EMPTY
"rules"  => { 5 entries }
"rules2" => { 13 entries }
```

`rules` keys: `^Resources/`, `^Resources/.*\.lproj/`, `^Resources/.*\.lproj/locversion.plist$`, `^Resources/Base\.lproj/`, `^version.plist$`.
`rules2` keys (`plutil -p`, count 13): `.*\.dSYM($|/)`, `^(.*/)?\.DS_Store$`, `^(Frameworks|SharedFrameworks|PlugIns|Plug-ins|XPCServices|Helpers|MacOS|Library/(Automator|Spotlight|LoginItems))/`, `^.*`, `^Info\.plist$`, `^PkgInfo$`, `^Resources/`, `^Resources/.*\.lproj/`, `^Resources/.*\.lproj/locversion.plist$`, `^Resources/Base\.lproj/`, `^[^/]+$`, `^embedded\.provisionprofile$`, `^version\.plist$`.

**Which bundle members it seals: NONE.** `files` and `files2` are both empty dicts, so the resource-envelope hash list is empty. This is consistent with the retained producer capture: `Sealed Resources version=2 rules=13 files=0` (`B/codesign-entitlements.txt`) — the `rules`/`rules2` dictionaries are the *rule table*; `files=0` is the *sealed member count*. `MEASURED`:

```
$ plutil -p Contents/_CodeSignature/CodeResources    # top level
  "files"  => { }
  "files2" => { }
$ grep -c 'Sealed Resources' B/codesign-entitlements.txt
1
$ grep 'Sealed Resources' B/codesign-entitlements.txt
Sealed Resources version=2 rules=13 files=0
```

**Hash algorithm(s) used by `CodeResources`: none observable** — because it stores zero member hashes. (The only candidate algorithm strings would live in per-member `hash`/`hash2` sub-dicts, and there are none.)

**Is `Info.plist` sealed? YES — but not by `CodeResources`.** It is sealed by the CodeDirectory **special slot `-1`** (the `CSSLOT_INFOSLOT`), using **sha256**. `MEASURED`, and this is a verifier-computed cross-check rather than a restatement of the producer's file:

```
sha256(Contents/Info.plist)              = eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318
CodeDirectory special slot -1 (32 B)     = eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318   -> MATCH

sha256(Requirements blob 220 B)          = e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f
CodeDirectory special slot -2            = e2f4b6380241d5e3a64e4dd6ace814a4ab549304571b881bd5cdb3f8714ddd1f   -> MATCH

sha256(CodeResources 2200 B)             = 6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b
CodeDirectory special slot -3            = 6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b   -> MATCH

CodeDirectory special slot -4            = 0000…0000  (Application slot, UNUSED)
sha256(Entitlements blob 811 B)          = 6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a
CodeDirectory special slot -5            = 6938bd9834be809d1122571ddcf4281e84fc8d94c6cdbb7ca2f55480aff1b91a   -> MATCH
CodeDirectory special slot -6            = 0000…0000  (reserved, UNUSED)
sha256(DER Entitlements blob 481 B)      = c24c93f853ae4cc0c58a9f0bffc67e81a16db4bf4c2e0989ed6c5a3ef124db18
CodeDirectory special slot -7            = c24c93f853ae4cc0c58a9f0bffc67e81a16db4bf4c2e0989ed6c5a3ef124db18   -> MATCH
```

`MEASURED` — the executable's own bytes are sealed by the **16 code slots**: `sha256(mach-o[0:16384]) = 87685b62fdb8834b7a379f4dd4701aed9e7f32491e08bf906a840ad11998fa12`, which equals code slot 0 exactly; the slot chain covers `[0, codeLimit=259392)`, i.e. **everything except the `LC_CODE_SIGNATURE` blob itself**. For orientation: `sha256(mach-o[0:259392]) = b74854863b5dc03a580efb1cf1bee7bdfda6f51d6384d73a2b32e25758fd7942`.

**So the signature does not and cannot seal itself.** The sealed set is `{executable bytes [0,259392)} ∪ {Info.plist} ∪ {Requirements} ∪ {CodeResources} ∪ {Entitlements} ∪ {DER Entitlements}`; the CDHash is the digest of the manifest that names all of it.

---

## B4. XATTRS

`MEASURED` — **`MEASURED: none`.** Two independent sweeps over all 7 entries returned no output:

```
$ find StageBSandboxRunner.app -print | sort | while read p; do echo "--- $p"; xattr "$p"; done
--- StageBSandboxRunner.app
--- StageBSandboxRunner.app/Contents
--- StageBSandboxRunner.app/Contents/Info.plist
--- StageBSandboxRunner.app/Contents/MacOS
--- StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner
--- StageBSandboxRunner.app/Contents/_CodeSignature
--- StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources

$ find StageBSandboxRunner.app -print | sort | while read p; do echo "--- $p"; xattr -l "$p"; done
(same seven headers, no attribute lines)
```

Therefore: **no xattr exists at all**, so none is signature-relevant. In particular there is **no** `com.apple.quarantine`, **no** `com.apple.provenance`, **no** `com.apple.cs.CodeDirectory`, **no** `com.apple.FinderInfo`, and **no** resource-fork xattr. `MEASURED` supporting negative evidence: `ls -lO` shows `-` in the flags column for all three files; `stat -f '%Xf'` = `0x0` for all 7 entries.

`MEASURED` — no ACLs either: `ls -le` printed no `0:` / `1:` ACL lines for any entry.

`EDITORIAL_INFERENCE` — none of the tree's members being xattr-bearing is *structural*, not accidental: `stage-b-build-app.sh` (23 lines, quoted in full below) never invokes `xattr`, `ditto`, `SetFile`, or any attribute tool, so the only xattrs that could ever appear are ones the surrounding OS/agent added. That is a hazard for *future* runs, not a property of this artifact.

---

## B5. SYMLINKS

`MEASURED` — command and result:

```
$ find StageBSandboxRunner.app -type l -print
(no output)
$ find StageBSandboxRunner.app -type l | wc -l
0
```

**Zero symlinks exist anywhere in the bundle.** The complete type census (`find … \( -type d -o -type f -o -type l \)`) is exactly the 7 entries in B1: 4 `-type d`, 3 `-type f`, 0 `-type l`. There is therefore no symlink target to report, and notably the bundle has **no `Contents/Resources`, no `Frameworks`, no `Contents/PkgInfo`, no `embedded.provisionprofile`** — a record-low macOS app surface.

`MEASURED` (negative, and relevant to B7/B11): because there are no symlinks and no sub-bundles, the v2 resource-envelope "nested code" branch is never exercised — which is exactly why `files2` is empty and `rules2`'s `nested: true` rules matched nothing.

---

## B6. SIZE (consumed by Lane C)

`MEASURED` — all figures in **bytes**, plus the exact commands.

| Quantity | Bytes | Command / derivation |
|---|---|---|
| **Bundle member-sum (3 regular files)** | **282570** | `find … -type f -exec stat -f%z {} \; \| awk '{s+=$1} END{print s}'` ⇒ `514 + 279856 + 2200` |
| **Executable alone** | **279856** | `stat -f%z Contents/MacOS/StageBSandboxRunner` |
| **`Info.plist`** | **514** | `stat -f%z Contents/Info.plist` |
| **`CodeResources`** | **2200** | `stat -f%z Contents/_CodeSignature/CodeResources` |
| Directory `st_size` sum (4 dirs) | 448 | `96+160+96+96` |
| On-disk allocation | **290816** | `find … -exec stat -f%b {} \; \| awk '{s+=$1} END{print s}'` ⇒ `568 × 512`; `du -sk` ⇒ `284` KiB |
| Embedded signature SuperBlob | 7248 | `struct.unpack('>III', sig[:12])` length field |
| `LC_CODE_SIGNATURE datasz` (incl. padding) | 20464 | Mach-O parse `[30] dataoff=259392 datasz=20464` |
| CMS/PKCS#7 SignedData | 4784 | `4792 − 8` (BLOBWRAPPER header); matches `Signature size=4784` |
| CodeDirectory | 892 | matches `size=892` |
| Requirements / Entitlements / DER Entitlements | 220 / 811 / 481 | SuperBlob parse |
| Zero padding after SuperBlob | 13216 | `279856 − 259392 − 7248` |

`EDITORIAL_INFERENCE` — the two defensible "size of the bundle" figures are **282570** (content bytes; the number that a content-addressed archive would carry) and **290816** (allocated bytes on this APFS volume). They differ only by block rounding, not by content. Lane C should use **282570** as the content measure and treat 290816 as a local filesystem allocation artifact that is *not* preservation-relevant.

Note for Lane C: **the member-sum is 282570 while the executable alone is 279856 — i.e. 99.05% of the bundle is one file, and that one file is 20464 B signature-heavy (7.31% of it) of which 4784 B is the CMS.** A bundle digest therefore is overwhelmingly a digest of "the compiled binary plus its non-deterministic signature", which is precisely the identity problem (B8).

---

## B7. DETERMINISTIC-ARCHIVE FEASIBILITY

**Short answer: YES for this bundle's *content* — a GNU-tar `pax` archive with pinned metadata reproduces every byte that participates in the signature seal and in `sha256_path`'s `S9` definition. NO in the stronger sense that matters — it cannot make the artifact *reproducible*, only *retained* (B8).**

### B7.1 Exact flags a byte-faithful archive would need

`MEASURED` — available tools and their flag surfaces (`/usr/bin/tar` is **bsdtar 3.5.3 / libarchive 3.7.4**; GNU tar **1.35** is present at `/opt/homebrew/bin/gtar`; `bsdtar` is also `/usr/bin/bsdtar`). The `--sort=name`, `--mtime=`, `--owner=`, `--group=`, `--numeric-owner`, `--no-acls`, `--no-selinux`, `--no-xattrs`, `--xattrs`, `--format`, `--pax-option`, `--clamp-mtime` options all exist **only in GNU tar** — `bsdtar`'s `--help` exposes `--format` and `--exclude` only. `MEASURED`:

```
$ /usr/bin/tar --version
bsdtar 3.5.3 - libarchive 3.7.4 …
$ /opt/homebrew/bin/gtar --version | head -1
tar (GNU tar) 1.35
```

The byte-faithful GNU-tar invocation is:

```sh
gtar --create --file=bundle.tar \
     --format=pax \
     --sort=name \
     --mtime='@0' \
     --owner=0 --group=0 --numeric-owner \
     --no-acls --no-selinux --no-xattrs \
     --pax-option='exthdr.name=%d/PaxHeaders/%f,delete=atime,delete=ctime' \
     -C "$PARENT_OF_APP" StageBSandboxRunner.app
```

Per-flag justification (each is load-bearing; dropping any one breaks either determinism or fidelity):

| Flag | Why it is required here |
|---|---|
| `--format=pax` | `ustar` truncates long names, cannot carry sub-second mtimes, and silently degrades. `pax` gives an open extension mechanism and explicit `mtime` extended headers. `--format=gnu` (the GNU default, `--help` tail shows `--format=gnu -f- -b20`) is *also* deterministic but non-portable. |
| `--sort=name` | **Determinism of the archive's own bytes.** Directory-read order (`readdir`) is filesystem-dependent; `--sort=name` replaces it with a locale-independent ordering. Note this is `C`-collation by name in GNU tar; it must be pinned so the *archive* is reproducible even though tar semantics do not care about order. |
| `--mtime='@0'` | **Determinism.** `MEASURED` mtimes are three distinct wall-clock instants at 1 ns resolution (`1789337864772346062`, `1789493034297967970`, …). Without pinning, the archive encodes sign-time clock state. |
| `--owner=0 --group=0` | Avoids encoding `uid=501 gid=20` — a *local operator identity* — into retained evidence. |
| `--numeric-owner` | Prevents `uname`/`gname` lookup so the archive does not say `yusuf`/`staff`. |
| `--no-acls --no-selinux` | Explicit negative control even though `ls -le` shows no ACLs; keeps a future run from silently acquiring them. |
| `--no-xattrs` | Explicit negative control even though B4 measured **none**; also prevents `com.apple.provenance`/`com.apple.quarantine` from being captured if the OS adds them between build and archive. |
| `--pax-option=…delete=atime,delete=ctime` | GNU-tar pax headers otherwise carry `atime`/`ctime`, both of which are volatile and **not restorable**; they would make the archive non-reproducible for no evidentiary gain. |
| *(not used)* `--clamp-mtime` | Only needed to preserve genuine per-file mtimes while clamping the future; incompatible with the pinning goal above. |
| *(not used)* `--sparse` | `MEASURED` no sparse files (`st_blocks*512 == st_size`). |
| *(not used)* `--hard-dereference` | `MEASURED` all `nlink=1` on every regular file, so hard-link structure is trivial. |

For a **compressed** archive, add: `gzip -n -9` (the `-n` suppresses the original name and the gzip timestamp; without `-n`, gzip is non-deterministic), or `zstd -19 --no-check` (deterministic frame, no timestamp). `xz -9` is deterministic. `bsdtar --options` differs and must not be assumed equivalent.

### B7.2 What is NOT representable in a POSIX tar

| Property of the retained artifact | Representable? | Note |
|---|---|---|
| Regular-file **content bytes** | **Y** | The load-bearing property. |
| Regular-file **mode** (`0644`, `0755`; no setuid/setgid/sticky — `MEASURED` `mode=100644/100755`) | **Y** | tar mode field; restore needs `-p`. |
| Directory entries and the `Contents/{Info.plist,MacOS,_CodeSignature}` shape | **Y** | tar has directory entries. |
| **`uid`/`gid`** | **PARTIAL** | Representable, but must be *pinned* (`--owner=0 --group=0`) for portability; the original `501/20` is only preservable as a local convention, not as portable identity. |
| **`uname`/`gname`** | **PARTIAL** | ustar fields exist; `--numeric-owner` deliberately blanks them. `yusuf`/`staff` are operator-identifying and should not be retained. |
| **mtime to whole seconds** | **Y** | ustar/pax. |
| **mtime to nanoseconds** | **PARTIAL** | Only `pax` (extended `mtime` header); `ustar` **truncates** `MEASURED` ns mtimes (`…297967970` → `…297000000`). |
| **`st_birthtime` (creation time)** | **N** | `MEASURED` birthtimes are informative here — the executable's differs from its directory's (`2026-09-15T20:23:54` vs `2026-09-14T01:17:44`), which is physical proof of replacement at sign time. **GNU/bsdtar do not archive birthtime**; no standard pax keyword carries it. This information is **lost**. |
| **`st_ctime`** | **N (as restorable state)** | Emittable as a pax extension keyword, but extraction cannot restore it — the OS sets it. |
| **inode number / device** | **N** | `MEASURED` inodes `93762404…94842280` are APFS-local and meaningless elsewhere. |
| **xattrs** | **PARTIAL** | `pax` can carry `SCHILY.xattr.*` (GNU) / `LIBARCHIVE.xattr.*` (bsdtar), but only with `--xattrs` on create **and** `--xattrs`/appropriate options on extract, and macOS may refuse or re-add `com.apple.*` ones. **N/A here: `MEASURED: none`.** |
| **ACLs** | **PARTIAL** | `SCHILY.acl.*`; round-trip fidelity is platform-dependent. **N/A here: none.** |
| **BSD `st_flags` (`uchg`, `hidden`, …)** | **PARTIAL/N** | Not a POSIX tar concept; needs `SCHILY.fflags` or `--fflags`. `MEASURED` all `0x0` here. |
| **Sparse layout / allocation** | **N** | Tar carries logical bytes; sparse mapping is not restorable on APFS. **N/A here: not sparse.** |
| **APFS clone / `decmpfs` compression / resource forks** | **N** | Not representable. **N/A here: no forks observed, no `com.apple.ResourceFork` xattr.** |
| **Order of directory entries** | **N (not a semantic property)** | It *is* deterministically settable (`--sort=name`), which is what matters for archive byte-identity, but it restores nothing. |

### B7.3 What a tar round-trip would LOSE or NORMALIZE — bottom line for this bundle

`MEASURED` inputs: 0 xattrs, 0 ACLs, 0 symlinks, 0 hard links, 0 sparse, 0 resource forks, 0 `st_flags`, 3 regular files, 4 directories.

- **LOST:** `st_birthtime` for all 7 entries; `st_ctime`; inode/device; any future xattr/ACL/flag the OS may add. Of these, only `birthtime` carried *evidence* here (it distinguishes the rebuilt executable from its untouched parent directories).
- **NORMALIZED (recoverable only if the flags are pinned deliberately):** `uid 501 → 0`, `gid 20 → 0`, `uname/gname → blank`, all mtimes `→ @0`, sub-second precision `→ 0`.
- **PRESERVED EXACTLY:** the 3 files' content bytes (282570 B total), their permission modes, and the directory shape. **That is exactly the set that participates in the signature seal (B2/B3) and in `sha256_path`'s `S9` content identity.** So a correctly-flagged tar is *sufficient* to re-derive `S9`-shaped content, and *insufficient* to re-derive "the bundle as it was on disk".
- **Consequence:** the retention contract must state **which serialization** is normative. A verifier computing `sha256` over "the bundle" will get a different value from a tar of it, from a tar with different flags, and from the same tar compressed with `gzip` without `-n`. Determinism of the archive is a property the *flags* supply, not a property the artifact has.

---

## B8. IS ANY BIT OF THE BUNDLE NON-DETERMINISTIC ACROSS RE-SIGNING?

**Yes. The CMS signature blob is non-deterministic across re-signing, and it is 4784 of the executable's 279856 bytes.**

### MEASURED

1. **A wall-clock signing instant is inside the signature, as an *authenticated* (signature-covered) attribute.** `MEASURED` by byte parse of the CMS:

```
bytes 4020..4096 of CMS:
60 86 48 01 65 03 04 02 01 05 00 | a0 82 01 d4 | 30 18 06 09 2a 86 48 86 f7 0d 01 09 03 31 0b
06 09 2a 86 48 86 f7 0d 01 07 01 30 1c 06 09 2a 86 48 86 f7 0d 01 09 05 31 0f 17 0d
32 36 30 39 31 35 31 37 32 33 35 34 5a 30 2f 06 09 2a …
```

Decoded: at CMS offset **4031** starts `a0 82 01 d4` = **`[0] IMPLICIT` `signedAttrs`**, and inside it: `contentType` (`1.2.840.113549.1.9.3`), `messageDigest` (`1.2.840.113549.1.9.4`/`…1.7.1`), and **`signingTime` (`1.2.840.113549.1.9.5`) carrying UTCTime `260915172354Z`** at CMS offset 4076.

2. **That instant agrees with the retained producer capture and with the local clock offset.** `MEASURED`: `260915172354Z` = `2026-09-15T17:23:54Z`; `B/codesign-entitlements.txt` says `Signed Time=15 Sep 2026 at 20:23:54`; the host timezone is `+03` (`date` ⇒ `Sun Sep 20 15:26:05 +03 2026` / `Sun Sep 20 12:26:05 UTC 2026`). `17:23:54Z + 03:00 = 20:23:54` local — exact agreement. This is the same instant as the `Info.plist`, executable and `CodeResources` mtimes (`2026-09-15T20:23:54`).

3. **There is NO trusted timestamp.** `MEASURED`: RFC 3161 `timestampToken` OID `1.2.840.113549.1.9.16.2.14` **ABSENT**; Apple secure-timestamp OID `1.2.840.113635.100.9.2` **ABSENT**; zero `GeneralizedTime` values; the only `UTCTime`s are the seven listed below, of which six are certificate validity dates. Consistent with `stage-b-build-app.sh:19`, which signs **without** `--timestamp`.

| CMS UTCTime offset | Value | Role (`EDITORIAL_INFERENCE` from position/context) |
|---|---|---|
| 204 | `200219181347Z` | intermediate CA `notBefore` |
| 219 | `300220000000Z` | intermediate CA `notAfter` |
| 1298 | `060425214036Z` | leaf cert `notBefore` |
| 1313 | `350209214036Z` | leaf cert `notAfter` |
| 2547 | `260913121952Z` | root/intermediate validity |
| 2562 | `270913121951Z` | root/intermediate validity |
| **4076** | **`260915172354Z`** | **`signingTime` authenticated attribute — the only sign-time-varying field** |

4. **Key/algorithm:** `MEASURED` — leaf key `rsaEncryption` (`1.2.840.113549.1.1.1`) **PRESENT**, `id-ecPublicKey` **ABSENT**; signature algorithm `sha256WithRSAEncryption` **PRESENT**, `ecdsa-with-SHA256` **ABSENT**; digest `sha256` (`2.16.840.1.101.3.4.2.1`) **PRESENT**, `sha384` **ABSENT**. So the signature primitive is **deterministic** PKCS#1 v1.5, and the *only* free variable is the signed byte string.

5. **The signing-time-invariant anchor.** `MEASURED` — the CodeDirectory has **no time field** (B2), and `CDHash = sha256(CodeDirectory blob) = 7620baf7…aef358b8bc = CMSDigest`. `EDITORIAL_INFERENCE`: the CodeDirectory is a pure function of `{version, flags, identifier, teamID, codeLimit, hashType/hashSize, the 16 code slots, the 7 special slots}`, i.e. of the *sealed content* — so for identical sealed bytes and identical entitlements, `CDHash` is re-signing-invariant while `sha256(executable)` is not.

### EDITORIAL_INFERENCE — the consequence, stated precisely

- **A re-signed bundle is NOT expected to hash identically to the original.** Re-signing the same sealed bytes at a different wall-clock instant changes the `signingTime` authenticated attribute ⇒ different `signedAttrs` DER ⇒ different signature (and different CMS length if the length fields change) ⇒ different bytes at executable `[261848, 266640)` ⇒ and, because the signature sits *inside* the file, **the file that carries the signature is the same file whose bytes are being hashed**, so `sha256(executable)` and therefore any whole-bundle byte hash differ. (Only a same-instant re-sign with a byte-identical CMS would match, which is not a governable expectation; and even then `codesign` may re-choose its CD hash set.)
- Conversely the **sealed content is identical**, so `CDHash`, `CMSDigest`, the 16 code slots, the 7 special slots, the entitlements blob, and the DER entitlements blob are all **identical**. `MEASURED` corroboration: `B/codesign-entitlements.txt` records `CDHash=7620baf7…` and `CMSDigest=7620baf7…`, i.e. the same value the parse derives from the retained bytes — the digest survives while `Signature size=4784` (a CMS-shape property) is what varies.
- **Therefore "reproducibility" and "retention" are different security properties, and only one of them is achievable:**
  - **Reproducibility (bit-identical re-issue) is NOT achievable** for a `codesign`-signed bundle, because the signer writes a signature-covered wall-clock value with no way to pin it (`--timestamp` would *add* an external TSA-signed time, making it worse; there is no `SOURCE_DATE_EPOCH` equivalent for `codesign`). Any spec predicate that demands "re-sign and compare bytes" is unsatisfiable by construction.
  - **Retention (the bytes that were signed remain re-measurable) IS achievable**, and is the only sound basis for an audit-time claim. That is the governing design principle (C).
  - **Identity must be anchored on the sealed set, not on the signer's output.** The correct identity-bearing home is the verifier-computed `CDHash`-class value (or equivalently the DER entitlements blob + the sealed-hash set + `codeLimit`), because it is a function of exactly what was signed, and it is the value the verifier can recompute from retained bytes without re-signing.
- **Corollary for the spec's `P9` defect.** `S9` as currently specified ("sorted per-file digests") would *also* differ across a re-sign, because it is a per-file digest set over the same bytes: `sha256(Contents/MacOS/StageBSandboxRunner)` is the value that changes. So `P9` cannot be repaired by re-hashing the bundle; it needs an identity term that is provably insensitive to the CMS — and the only such term available from the artifact is the CDHash class (or the entitlements blob digest, which is *also* stable: `6938bd98…`).

`MEASURED` — the full stable-vs-unstable partition of the executable:

| Region | File range | Stable across re-sign? | Value here |
|---|---|---|---|
| Sealed code bytes | `[0, 259392)` | **stable** (if source+entitlements+identifier unchanged) | code slot 0 = `87685b62…`; `sha256[0:259392] = b7485486…` |
| CodeDirectory | `[259444, 260336)` | **stable** | `sha256 = 7620baf7…aef358b8bc` |
| Requirements | `[260336, 260556)` | **stable** | `sha256 = e2f4b638…714ddd1f` |
| Entitlements blob | `[260556, 261367)` | **stable** | `sha256 = 6938bd98…aff1b91a` |
| DER Entitlements | `[261367, 261848)` | **stable** | `sha256 = c24c93f8…f124db18` |
| **CMS** | `[261848, 266640)` | **UNSTABLE — carries `signingTime`** | `sha256 = edf137da…bcf8b97f` |
| Padding | `[266640, 279856)` | stable (zeros) | — |

---

## B9. WHAT A LATER AUDITOR WOULD NEED TO RE-RUN `codesign -d --entitlements :-`

**The bundle directory is sufficient — and in fact the executable alone is very nearly sufficient — because the entitlements are *inside* the Mach-O, not in a sidecar.** `MEASURED` basis, established without executing `codesign` (which this lane forbids itself):

- The full entitlements come from the Mach-O's embedded SuperBlob: slot `0x00005` `CSMAGIC_EMBEDDED_ENTITLEMENTS` (`0xfade7171`), 811 bytes, at file `[260556, 261367)`. `codesign -d --entitlements :-` reads exactly this blob out of the file it is pointed at. `MEASURED` structure ⇒ `EDITORIAL_INFERENCE` on the tool's behaviour (labelled as such because `codesign` was not run).
- The blob is `8-byte header + 803-byte XML body`, and the XML body is **byte-identical to `B/StageBSandboxRunner.entitlements`**:

```
magic=0xfade7171 (CSMAGIC_EMBEDDED_ENTITLEMENTS) length=811 actual=811
inner XML bytes: 803
sha256(inner embedded XML)  = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
sha256(input .entitlements) = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
IDENTICAL BYTES: True
```

  This is a **strong result in two directions**. (i) It proves the renderer's output was not re-serialized on the way into the signature, so `parsed(S8) == parsed(S2)` in spec §8 is achievable *and* `bytes(embedded) == bytes(S2)` happens to hold here — a stronger-than-required relation on this artifact. (ii) It means `StageBSandboxRunner.entitlements` is a *byte-faithful* stand-in for the embedded XML body — but it is **the producer's render input**, so it is not verifier-derived, and it does **not** carry the 8-byte blob header that slot `-5` hashes (`6938bd98…`); substituting it would silently swap the hash subject.
- The `DER Entitlements` blob (slot `0x00007`, `CSMAGIC_EMBEDDED_DER_ENTITLEMENTS 0xfade7172`, 481 B, body begins `70 82 01 d5 02 01 01 b0 82 01 ce 30 23 0c 1e 63 6f 6d 2e 61 70 70 6c 65` = DER `SEQUENCE { INTEGER 1, [0] { SEQUENCE { UTF8String "com.apple…" } } }`) is a **separate** sealed object with its own hash. A complete re-measurement must read **both** the XML-form (`--entitlements :-`) and the DER-form; the canonical is the DER one on modern macOS.

**Is the bundle directory alone sufficient?** `EDITORIAL_INFERENCE` (from MEASURED structure):

| Query | Needs | Bundle dir alone? |
|---|---|---|
| `codesign -d --entitlements :-` (the `S8` extraction) | the Mach-O bytes containing `LC_CODE_SIGNATURE` | **YES — and the single executable file also suffices**; the `.app` shape is not required for this query, which is why `stage-b-signed-controller.py:app_executable` can legitimately accept either a directory or a file (`executable = app / "Contents" / "MacOS" / … if app.is_dir() else app`) |
| `codesign -dvvv` (Authority chain, TeamIdentifier, CDHash, Signed Time) | the Mach-O CMS embedded certificates | **YES** |
| `codesign -d -r-` (designated requirement) | the internal Requirements blob (slot `0x00002`) | **YES** |
| `codesign --verify --strict` | **the whole bundle**: `Info.plist` (special slot `-1`), `CodeResources` (special slot `-3`), and the exact member set | **YES — and only the whole bundle works.** A bare executable cannot be `--verify --strict`ed *as a bundle*; and the v2 resource envelope is evaluated from `CodeResources` + the on-disk tree. |

So there are **two different auditors** and they need different things: the *extraction* auditor needs the executable (⇒ bytes inside an archive are enough **if extracted**); the *envelope* auditor needs the reconstructed bundle shape.

**`codesign-entitlements.txt` as an alternative retained form — what it loses.** `MEASURED` on `B/codesign-entitlements.txt` (1861 B, sha256 `93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866`):

- It is **producer-authored**. `stage-b-build-app.sh:21–22` redirect the producer's own shell: `/usr/bin/codesign -dvvv --entitlements :- "$APP" > "$BUILD_ROOT/codesign-entitlements.txt" 2>&1`. Per spec §12.4 and §7.4, producer-authored truth may never substitute for verifier-derived truth (`SIGNED_BYTES_NOT_VERIFIER_DERIVED`). A producer can write any bytes to this path; nothing binds it to the artifact.
- It is **not `stdout` only.** The spec defines `S8` as "`codesign -d --entitlements :-`, **stdout only**" (§3.1 line 98), but the script's `2>&1` **merges stderr in**. `MEASURED`: the file contains `warning: Specifying ':' in the path is deprecated and will not work in a future release`, which is a stderr diagnostic, and it also contains three `Authority=` lines, which are `-dvvv` **stderr** output — so this file is a conflated `-dvvv` + entitlements transcript, **not** a conforming `S8`. A byte-exact `S8` as specified does not exist in the retained set.
- It **loses the ability to detect tampering**: it cannot show that the recorded entitlements are the ones the signature seals. Re-measuring the bundle can: the verifier recomputes `sha256(entitlements blob) = 6938bd98…` and compares it to CodeDirectory slot `-5`, which is itself bound into the CDHash, which is bound into the CMS.
- It **leaks PII** (B10) that the raw `--entitlements :-` stdout does not.

**What a verifier would need in order to close the loop** (the identity spine, all `MEASURED` here): the bytes `[259392, 266640)` of the executable, OR the whole executable, OR the whole bundle. From those, a verifier can independently recompute `sha256(entitlements blob)`, `sha256(DER entitlements blob)`, all 7 special slots, the 16 code slots, and `CDHash`, and can compare each against the retained claims. From `codesign-entitlements.txt` **none** of that is possible. That asymmetry *is* the "producer-authored vs verifier-derived" distinction, and it is why retention of the artifact (or of a normatively-serialized archive of it) is not optional.

---

## B10. PRIVATE / PERSONAL DATA

**Answer: YES, personal data is present — and it is present in the *bundle itself*, not only in the sidecar captures.** I report **presence/absence and field names only**, and deliberately do **not** reproduce any personal value in this memo (spec §10.4; the retainer's instruction).

`MEASURED` — presence scan (substring needles on raw bytes; counts, values masked):

| Location | `Apple Development` | personal-email-domain token | `<local username token>` | `/Users/` | `Apple Root CA` | `TeamIdentifier` | `CN=` |
|---|---|---|---|---|---|---|---|
| `…/MacOS/StageBSandboxRunner` (the signed executable) | **PRESENT (2)** | **PRESENT (2)** | **PRESENT (17)** | **PRESENT (17)** | **PRESENT (3)** | ABSENT | ABSENT |
| `…/Contents/Info.plist` | ABSENT | ABSENT | ABSENT | ABSENT | ABSENT | ABSENT | ABSENT |
| `…/Contents/_CodeSignature/CodeResources` | ABSENT | ABSENT | ABSENT | ABSENT | ABSENT | ABSENT | ABSENT |

`MEASURED` — the specific fields that carry the personal value, and where:

| Ranked evidence file | Field (name only) | Personal value present? |
|---|---|---|
| `…/MacOS/StageBSandboxRunner` | CMS signer **certificate subject CN** (`Authority=` source; `Apple Development: <personal email> (<team>)`) | **PRESENT** — 2 occurrences of the cert-subject string inside the CMS |
| `…/MacOS/StageBSandboxRunner` | embedded **entitlements XML** `com.apple.security.temporary-exception.files.absolute-path.read-only` and `…read-write` — absolute local paths | **PRESENT** — 17 occurrences of the operator's home-directory path segment |
| `B/designated-requirement.txt` | `designated => … certificate leaf[subject.CN] = "…"` | **PRESENT** |
| `B/codesign-entitlements.txt` | `Authority=` (×3) and `TeamIdentifier=` | **PRESENT** |
| `B/host-discovery.json` | `signing.common_name` (and `signing.sha1`) | **PRESENT** |
| `B/StageBSandboxRunner.entitlements` | absolute local paths (same four strings as embedded) | **PRESENT** (local paths, not the email) |
| `…/Contents/Info.plist` | — | **ABSENT** (5 keys only: `CFBundleIdentifier`, `CFBundleExecutable`, `CFBundlePackageType`, `CFBundleName`, `LSBackgroundOnly`) |

`MEASURED` — non-personal identity values that *are* legitimately present (spec §10.4 names the bundle identifier and team identifier as the admitted derived class): `CFBundleIdentifier` / CD identifier string = `org.centaurioun.video-intelligence-pipeline.gate0.stageb`; CodeDirectory `teamID` string = `VF4LJB772J`.

**Three findings the spec must absorb (`MEASURED` + `EDITORIAL_INFERENCE`):**

1. **The signed bundle is not privacy-minimal.** §10.4's rule — "No human-readable certificate common name, email address, or personal name may appear in any tracked artifact" — is satisfiable for the *sidecar* files by deletion, but the **executable carries the signing certificate**, and the certificate's subject CN is the personal identifier. `EDITORIAL_INFERENCE`: any retention scheme that keeps the signed bundle (or an archive of it) as tracked evidence **cannot** be PII-free unless the retained form is a *hash* of the artifact rather than the artifact. This is a genuine tension between principle (C) "retain the bytes" and §10.4 "no personal value in tracked artifacts", and it is decided by *where* the bytes live: a non-tracked, digest-anchored retention home can hold them; a tracked artifact cannot.
2. **`host-discovery.json` already violates §10.4 in the retained tree.** `MEASURED`: its `signing.common_name` key holds the human-readable common name. §10.3 line 558–560 says such fields "are **not** retained merely because a discovery script emits them", yet the retained `host-discovery.json` does exactly that. The spec's rule is sound; the retained evidence predates it. Also note `designated-requirement.txt` — retained as `S8`/`P18` evidence per the script — **cannot** be de-identified in place: the personal CN is *structurally required* by the designated-requirement form (`certificate leaf[subject.CN]`), so §10.4's "digest of the certificate's subject" is the only lawful retention shape for it.
3. **`codesign -dvvv`'s Authority line is reachable from the bundle with no network.** `EDITORIAL_INFERENCE` from `MEASURED` structure: the certificate chain bytes (3 `Apple Root CA` occurrences, leaf + intermediate + root) are embedded in the CMS, so an auditor reading `Authority=` is reading local bytes, not contacting Apple. This makes the PII exposure local and permanent rather than a lookup — which strengthens finding 1.

---

## B11. WOULD A tar/zip OF THE BUNDLE BE RE-MEASURABLE FOR ENTITLEMENTS WITHOUT EXTRACTING IT?

**No. Nothing in the `codesign`/Security.framework surface reads entitlements out of an archive, and there is no in-place mode. Extraction to a real filesystem path is required.**

`MEASURED` (negative) — the `codesign` interface is a path-taking tool; the retained producer capture and the controller both pass filesystem paths, never archive members:

```
$ grep -n 'codesign' scripts/stage-b-build-app.sh
19: /usr/bin/codesign --force --sign … "$APP"
20: /usr/bin/codesign --verify --strict --verbose=4 "$APP"
21: /usr/bin/codesign -dvvv --entitlements :- "$APP" > … 2>&1
22: /usr/bin/codesign -d -r- "$APP" > … 2>&1
$ grep -n 'codesign\|app_executable' scripts/stage-b-signed-controller.py   # inspect_signature
_run((str(codesign), "--verify", "--strict", "--verbose=4", str(app)))
_run((str(codesign), "-dvvv", str(app)), check=False)
_run((str(codesign), "-d", "-r-", str(app)), check=False)
_run((str(codesign), "-d", "--entitlements", ":-", str(app)), check=False)
```

**What is required:** a real filesystem path whose shape is either (a) the whole `StageBSandboxRunner.app` directory (required for `--verify --strict`, because the v2 envelope needs `Info.plist` + `CodeResources` + the exact member set), or (b) at minimum the `Contents/MacOS/StageBSandboxRunner` regular file (sufficient for `-d --entitlements :-`, `-dvvv`, `-d -r-`, because the entire signature SuperBlob is inside those bytes — `MEASURED`). `stage-b-signed-controller.py`'s `app_executable()` already encodes this duality.

**What breaks if the archive is measured in-place:**

1. `codesign` receives a `.tar`/`.zip`/`.tar.zst` path. It is not a Mach-O and not a bundle, so there is no `LC_CODE_SIGNATURE` to read and no `_CodeSignature/CodeResources` to evaluate. Result: the query cannot be answered at all (a "code object is not signed at all" class of failure), **not** a verification failure against the retained digest. `EDITORIAL_INFERENCE` from MEASURED structure.
2. There is no "look inside this archive" flag, so no workaround exists at the tool level. Any helper would have to extract — which is B11's own answer.

**What extraction itself breaks (this is the part that matters for a re-measurement protocol):** `EDITORIAL_INFERENCE`, but very concretely grounded:

| Extracted state | Consequence |
|---|---|
| `uid`/`gid` become the **extracting** user, not `501/20` | `MEASURED` inputs show `501/20`; ownership is **not preserved** unless extracting as root with `--same-owner`. Ownership is not signature-relevant, but it *is* part of "the bundle as it was". |
| `mtime` preserved only with `-p`/`--preserve-permissions`; GNU tar restores with `-p`, bsdtar with `-p`/`--options` | Without it, all mtimes become "now" ⇒ a whole-bundle hash over metadata differs. |
| **macOS can ADD xattrs that were never in the archive** | `MEASURED` input has **none**; extraction by some tools/paths adds `com.apple.quarantine`, and recent macOS adds `com.apple.provenance` to newly created executables. So the extracted tree can have a **superset** of the original's attributes — re-measurement then either has to ignore xattrs by policy or will diverge. |
| `st_birthtime`, `st_ctime`, inodes are **not restorable** (B7.2) | A "bundle identity" that includes them is not re-measurable from any archive. |
| Directory-entry order may differ | Irrelevant to `codesign`, but relevant to any whole-bundle byte hash. |
| Case-insensitive volume + path normalization | macOS default APFS is case-insensitive; a bundle extracted onto a case-sensitive volume keeps names, but a bundle *with a case-colliding member set* could merge. `MEASURED`: no collision risk here (3 files, no case twins). |

**Crucially, though — the entitlements *are* re-measurable after extraction**, because the XML blob (`[260556, 261367)`) and the DER blob (`[261367, 261848)`) travel *inside* the executable's bytes. So:

- **`S8` (entitlements) survives an archive round-trip, provided extraction preserves file *content*.** Content is what an archive preserves best, and it is also the only thing `S8` depends on.
- **A bundle-state identity (`S9` as "sorted per-file digests" *plus* metadata) does not survive cleanly**, because metadata is exactly what extraction normalizes or augments. Restricting `S9` to `{relative path, file content digest}` — which is what `sha256_path` at `stage-b-signed-controller.py:89` actually computes (`p.is_file()`, `relative_to`, `sha256_path(child)`, dirs and metadata ignored) — is therefore not a weakness but the **only** formulation that is archive-round-trip stable. That is a positive finding for the remedy: the archive can be the retention home **only if the identity predicate is content-and-path-scoped**, which is also the only scope the current helper implements.
- **The archive must not be treated as the artifact.** The normative form is the *extracted* bundle; the archive is a transport. Otherwise the identity predicate silently becomes "hash of this tar with these flags", which is a different artifact from the one `N4` produced.

---

## PRESERVATION REQUIREMENT TABLE

Requirement | Why it matters for re-measurement | Representable in a tar archive? | Representable in Git?
---|---|---|---
**1. `Contents/MacOS/StageBSandboxRunner` content bytes (279856 B, sha256 `fa016551…`)** | Carries the **entire** signature SuperBlob. Without it there is no `LC_CODE_SIGNATURE`, hence no `S8`/`S9`/CDHash/designated requirement. This is the single non-negotiable requirement. | **Y** | **Y** (as a 279856-byte blob; large but regular) — **PARTIAL in practice**: committing a signed Mach-O embeds the personal cert CN (B10) and is a binary artifact; §10.4 forbids the PII
**2. `Contents/Info.plist` content bytes (514 B, sha256 `eeca4de8…`)** | Sealed by CodeDirectory special slot `-1` (`MEASURED` MATCH). Required for `--verify --strict` and for slot `-1` to re-check. | **Y** | **Y**
**3. `Contents/_CodeSignature/CodeResources` content bytes (2200 B, sha256 `6686de10…`)** | The v2 resource-envelope manifest; sealed by special slot `-3` (`MEASURED` MATCH); required for `--verify --strict`. (It seals 0 members itself — its evidentiary role is as a *sealed object*, not as a hash list.) | **Y** | **Y**
**4. The executable's `LC_CODE_SIGNATURE` region `[259392, 266640)`** | The only home of the CDHash, the 7 special slots, and the CMS. Sufficient (with the sealed bytes) to re-derive identity without the bundle shape. | **Y (inside req. 1)** | **Y (inside req. 1)**; same PII caveat
**5. Directory shape `Contents/{Info.plist,MacOS,_CodeSignature}`** | `--verify --strict` needs a real bundle; `codesign` will not treat a flat directory as a bundle. Also required for any path-scoped identity (`sha256_path` uses `relative_to`). | **Y** (tar directory entries) | **PARTIAL** — Git stores **no empty directories**; here all three dirs are non-empty, so the shape *is* implied by the 3 file paths. A future layout with an empty dir would be lost.
**6. File permission modes (`0644`, `0644`, `0755`)** | Part of the pre-sign copy state and of `app_executable`'s `os.access(…, os.X_OK)` check (`stage-b-signed-controller.py:122`). A non-executable binary fails the controller outright. | **Y** (tar mode field; needs `-p` on extract) | **PARTIAL** — Git has only `100644` / `100755` / `120000`. Here the needed distinction is exactly `644 vs 755`, so **sufficient for this artifact**; setuid/setgid/sticky bits are **not** representable.
**7. Set of member **relative paths** (exactly 3 files)** | `S9`-shaped identity is a *path→digest* map. Extra or missing members change the identity and can make `--verify --strict` report unsealed contents. | **Y** | **Y**
**8. `uid` / `gid` (`501` / `20`) and `uname`/`gname`** | **Not** needed for signature validity (`MEASURED`: no resource hash depends on ownership; `files2` empty). Retaining them would leak a local operator identity. | **PARTIAL** (representable, but should be **pinned to 0** deliberately) | **N** (Git has no ownership concept)
**9. mtime (**ns** resolution)** | **Not** signature-relevant here (`MEASURED`: `files=0`, so no member mtime participates in the seal). Evidence value only: the three `2026-09-15T20:23:54` mtimes plus the directories' `2026-09-14T01:17:44` corroborate the sign-time rewrite. | **PARTIAL** — `pax` carries ns `mtime`; `ustar` **truncates to seconds**. If pinned (`--mtime=@0`) the evidence is **deliberately lost**; if unpinned, the archive is non-deterministic. The two goals conflict and the conflict must be resolved by policy. | **N** (Git stores no timestamps)
**10. `st_birthtime`** | The only on-disk field that independently proves the executable was **replaced** at sign time while its parent dirs were not (`MEASURED` `2026-09-15T20:23:54` vs `2026-09-14T01:17:44`). Useful provenance colour; not needed for any predicate. | **N** | **N**
**11. xattrs** | `MEASURED: none` — nothing to preserve. But `com.apple.provenance`/`com.apple.quarantine` could be **added** by extraction, so a re-measurement policy must *ignore* xattr presence rather than require absence. | **N/A here** (`--no-xattrs` is a negative control) | **N**
**12. ACLs / BSD `st_flags`** | `MEASURED`: none / `0x0`. | **N/A here** | **N**
**13. Symlinks** | `MEASURED`: **zero**. `EDITORIAL_INFERENCE`: `sha256_path`'s `p.is_file()` **follows** symlinks, so a symlinked member would be hashed as its target's content while a tar stores the link — a latent divergence between the identity function and the archive. **The current artifact cannot exhibit it, but the contract must exclude it.** | **Y** (typeflag 2 — but see note) | **Y** (mode `120000`)
**14. Signing certificate chain / CMS bytes (4784 B)** | The *only* place the signing identity and `Signed Time` live; needed for `P18`-class checks and for `-dvvv`'s `Authority=`. **Unstable across re-signing** (B8) and **PII-bearing** (B10). | **Y** (inside req. 1) | **Y** (inside req. 1) — but §10.4 forbids tracking it
**15. A **normative serialization + pinned flags** for whatever form is retained** | Without this, "the bundle digest" is ambiguous: on-disk tree vs `pax` tar vs `ustar` tar vs `gzip`-wrapped tar all differ, and `gzip` without `-n` is itself non-deterministic. | **N/A** (this *is* the flag set) | **N/A** (Git has its own stable serialization: blob ids)
**16. An identity term **insensitive to the CMS**** (CDHash class: `sha256(CodeDirectory blob) = 7620baf7…`; or the entitlements-blob digest `6938bd98…`) | The **only** term that is stable across re-signing (B8) and therefore the only sound anchor for binding `S8`/`S9` to the `N4` artifact — i.e. the direct repair for `P-MB-14`/`U-12`. | **Y** (recomputable from req. 1/4) | **Y** (a 64-hex-char string)
**17. A **non-tracked, digest-anchored retention home** for the bytes themselves** | §7.4 (`.stage-b-build/` is "never an acceptable home") plus §10.4 (no PII in tracked artifacts) jointly **forbid** the two obvious homes. `MEASURED`: the retained bundle is currently **untracked and not gitignored** (`git check-ignore` → *NOT ignored*; `git ls-files --error-unmatch` → *did not match*), so it has **no retention guarantee at all** today. | **N/A** (policy) | **N/A** (policy)

---

## Findings — the LANE-B answer, compressed

1. `MEASURED` — The signature is **inside the Mach-O** (`LC_CODE_SIGNATURE` at `[259392, 279856)`, SuperBlob 7248 B + 13216 B zero padding); `CodeResources` is a **sealing manifest that seals nothing** (`files`/`files2` both empty; `files=0`). The bundle has **7 entries, 0 symlinks, 0 xattrs, 0 ACLs, 0 flags**, and totals **282570 content bytes** (`279856 + 514 + 2200`).
2. `MEASURED` — The sealed set is fully reconstructable and self-consistent: **all 7 CodeDirectory special slots and code slot 0 verify** against independently recomputed digests, and `CDHash = sha256(CodeDirectory blob) = 7620baf7…aef358b8bc = CMSDigest` = the producer's recorded value.
3. `MEASURED` — **The entitlement bytes are byte-identical to the render output**: `sha256(embedded XML 803 B) = 3a2c93d0… = sha256(StageBSandboxRunner.entitlements)`.
4. `MEASURED`/`EDITORIAL_INFERENCE` — **A re-signed bundle cannot hash identically.** A `signingTime` **authenticated** attribute (`1.2.840.113549.1.9.5` = `260915172354Z`, agreeing with `Signed Time=15 Sep 2026 at 20:23:54` at UTC+03) lives inside the CMS in the very file being hashed, and there is **no RFC 3161 / Apple secure timestamp** to pin. `codesign` offers no `SOURCE_DATE_EPOCH` equivalent, so byte-reproducibility of a signed bundle is **unsatisfiable by construction**. `CDHash` — a pure function of the sealed set, with no time field — is the stable anchor.
5. `MEASURED` — **Retention is the achievable property, reproducibility is not.** "Reproducibility" therefore cannot be the security property the spec leans on at the sign boundary; "retained bytes + verifier recomputation" must be, exactly as governing principle (C) states.
6. `MEASURED` — The retained sidecars are **not** admissible `S8`: `codesign-entitlements.txt` was produced with `2>&1` (it contains a stderr deprecation warning and three `-dvvv` `Authority=` lines), contradicting §3.1's "stdout only"; and it is producer-authored, hence outside `P9`.
7. `MEASURED` — **The bundle is not privacy-clean**: the executable contains the signing cert's subject CN (a personal email, 2 occurrences) and 17 occurrences of the operator's home-directory path segment; `designated-requirement.txt`, `codesign-entitlements.txt` and `host-discovery.json` (`signing.common_name`) each carry the personal value, and `host-discovery.json` already violates §10.4's "no human-readable common name in any tracked artifact".
8. `MEASURED` — The current retention is **non-existent in the governance sense**: the bundle sits in `.stage-b-build/`, which is **untracked and not gitignored**, and §7.4 declares that path "never an acceptable home".
9. `EDITORIAL_INFERENCE` — **Archive feasibility is conditional, not free.** A GNU-tar `pax` archive with `--sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --no-acls --no-selinux --no-xattrs --pax-option='…delete=atime,delete=ctime'` reproduces every byte that matters for `S8`/`S9` content identity — but it **loses `st_birthtime`/`st_ctime`/inodes**, and it can only be deterministic by **deliberately normalizing** uid/gid/mtime, i.e. by *discarding* on-disk state. Deterministic archiving ≠ reproducible signing.
10. `EDITORIAL_INFERENCE` — **`S8` survives extraction; bundle-state identity does not.** Entitlements travel inside the file's bytes (so archive → extract → `codesign -d --entitlements :-` works), whereas extraction re-owns, re-times, and may **add** `com.apple.provenance`/`com.apple.quarantine`. The only archive-round-trip-stable identity formulation is `{relative path → content digest}`, which is precisely what `sha256_path` (`stage-b-signed-controller.py:89`) already computes — a point in favour of keeping `S9` content-and-path-scoped, provided it is **re-anchored on the `N4` artifact and paired with a CMS-insensitive term**.
11. **Coordination note for the parent / other lanes.** `MEASURED`: the executable's `birthtime` differs from its parent directories', which independently corroborates that `N4` **copied a fresh product over** the previous one (`stage-b-build-app.sh:18`) — i.e. the retained `.stage-b-build/` bundle *is* a genuine `N4` output, so it is admissible as physical evidence for this lane's question even though it cannot be an admissible retention home.

---

## Candidate files changed

**`NONE`.** No tracked file was created, modified, deleted, or renamed. No commit other than this memo's single commit. `codesign` was never executed; no build, sign, network, install, or download occurred. The canonical worktree `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` is unmodified (verified by `git status --porcelain` after all inspection; only pre-existing untracked directories remain). Two scratch files were briefly written to `/tmp` for a text `diff` (`/tmp/_embedded_ent.plist`, `/tmp/_emb.plist`) and were deleted; nothing was written under either worktree except this memo.

---

## Unresolved blockers / `NOT_OBSERVED`

| # | `NOT_OBSERVED` / blocker | Effect on this lane | Effect on the remedy |
|---|---|---|---|
| 1 | **`otool` unusable** — `/usr/bin/otool -l` exits 69 (*"You have not agreed to the Xcode license agreements"*), same for `-hv` and `/usr/bin/size` | The Mach-O/`LC_CODE_SIGNATURE` claim is `MEASURED` by direct byte parse instead, with every constant (`dataoff`, `datasz`, blob magic, magic/length/count, all slot offsets) quoted verbatim so it is independently re-checkable. The producer-authored `codesign-entitlements.txt` corroborates (`hashas=16+7`, `size=892`, `Signature size=4784`, `Format=app bundle with Mach-O thin (arm64)`). | none |
| 2 | **`codesign` deliberately not executed** (lane prohibition) | The *behaviour* of `codesign -d --entitlements :-`, `-dvvv`, `-d -r-`, `--verify --strict` on this bundle is `EDITORIAL_INFERENCE` from MEASURED structure, not direct observation. `S8`'s exact stdout bytes are therefore `NOT_OBSERVED` for this artifact. Also, `/usr/bin/codesign --version` was not run. | The end-to-end Tier-1 check (spec §12.2 row 3) must still be run by an authorized lane with a real `codesign` invocation; this memo narrows *what to run* and *what to compare*, and does not substitute for it. |
| 3 | **Why the host-discovery capture contains the human-readable common name** | Root cause not pursued (out of scope; it lives in `scripts/stage-b-discover-host.py`, which this lane did not read). | §10.4's remedy must be applied to the *capture* path, not only to the spec text. |
| 4 | **Zip specifically was not measured** | B11's answer is stated for `tar`/`zip`/`tar.zst` jointly on the structural ground that `codesign` takes a filesystem path. `zip`'s extra metadata surface (`__MACOSX/` AppleDouble entries, which **can** carry xattrs/resource forks as `._*` files) was **not** enumerated; if a zip is ever chosen, that surface needs its own analysis. |
| 5 | **Deterministic-archive flags were not executed** | B7's flag set is derived from the `MEASURED` GNU-tar 1.35 help surface plus the `MEASURED` artifact state. No archive was created, so byte-determinism of the proposed command is `EDITORIAL_INFERENCE`, not `MEASURED`. The remedy lane must **prove** it (create twice, compare digests). |
| 6 | **Effective model/reasoning for this child** | `VERIFIED_EFFECTIVE` only from `~/.dsh/settings.yaml` + session runtime context; no per-child harness identity line was observable. See §0. |

---

## Memo commit

`MEMO_COMMIT:` **not recorded inside this memo — a file cannot contain the SHA of the commit that contains it** (no fixed point; the same rule the spec itself applies to `S7` in §7.1). The value is reported in the LANE-B handoff envelope and is deterministically recoverable by:

```
git log -1 --format=%H -- docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-B-macos-bundle-identity.md
```

Candidate files changed: **`NONE`**.

---

## VERDICT

`LANE_B_COMPLETE`
