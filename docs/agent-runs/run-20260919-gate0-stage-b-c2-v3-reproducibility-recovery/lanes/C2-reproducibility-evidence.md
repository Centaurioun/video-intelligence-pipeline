# Certifier lane memo — C2 reproducibility / evidence-chain correctness

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `C2-reproducibility-evidence`
**Discipline:** independent certification. **No other certifier's memo or work was read.** The only
inputs read are the frozen repository, the candidate design, `parent-verification.md`, and the
`lanes/` directory of this run (which did not yet exist in this lane's worktree at preflight).
**Write mode:** `REVIEW_ONLY` — one file written, plus its parent directory.
**Declared model/reasoning:** `deepseek-flash` / `high`.

---

## 0. Preflight (MANDATORY, run first)

Worktree: `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert/C2-reproducibility-evidence`

```
$ git -C <worktree> rev-parse HEAD
958fc4f6396a48d7d588aab869f20bc5d4ef4ae6
$ git -C <worktree> branch --show-current
cert/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/C2-reproducibility-evidence
$ git -C <worktree> status --porcelain
<empty>
```

| Preflight field | Required | Observed | Status |
|---|---|---|---|
| `run_id` | `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery` | matches contract | OK |
| `lane_id` | `C2-reproducibility-evidence` | matches contract | OK |
| `worktree_path` | `…/cert/C2-reproducibility-evidence` | `pwd` = same | OK |
| `branch` | `cert/…/C2-reproducibility-evidence` | exact match | OK |
| `base_sha` / HEAD | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6` | OK |
| `status --porcelain` | clean | empty | OK |

`git rev-parse HEAD` equals `base_sha`. Branch and status match. **Preflight PASSES; not blocked.**

### 0.1 Observed model / reasoning

```
$ env | grep -i '^DSH_'
DSH_HOME=/Users/yusuf/.dsh
DSH_SESSION_ID=5dc728cb-8d5e-400b-bde1-4c294bd312fe
DSH_SHELL=1
DSH_WEB_URL=http://127.0.0.1:3080
$ env | grep -iE 'model|reasoning|effort'
<no output>
```

No runtime/config/metadata surface in this session exposes the effective model or reasoning level.
`declared_model=deepseek-flash`, `declared_reasoning=high`.
**`effective_model_verification = NOT_OBSERVED_VIA_RUNTIME_SURFACE`.**

### 0.2 Measurement roots and side-effect discipline

The design, `parent-verification.md` and the lane contract all name the repository root as
`/Users/yusuf/Repos/video-intelligence-pipeline-gate0`. The untracked scratch tree
`.stage-b-build/` **exists only there**; this lane's worktree has none:

```
$ ls -la /Users/yusuf/Repos/…/cert/C2-reproducibility-evidence/.stage-b-build/
ls: … No such file or directory
```

So all claim-1/2/6 measurements were taken **read-only against the main repository root**, and all
renderer/discovery outputs were written to `mktemp -d` directories under
`/var/folders/…/T/` that were removed in the same command. Every `mktemp -d` was deleted. Verified
non-mutation of the untracked scratch artifacts (mtimes identical before and after):

```
$ stat -f '%N %m %z' .stage-b-build/StageBSandboxRunner.entitlements .stage-b-build/host-discovery.json .stage-b-build/StageBSandboxRunner.app
.stage-b-build/StageBSandboxRunner.entitlements 1789493034 803
.stage-b-build/host-discovery.json              1789493034 1383
.stage-b-build/StageBSandboxRunner.app          1789337864 96
```
(same values as at session start; the `.app` dir mtime is unchanged at `1789337864`).

**One self-induced side effect, disclosed and reverted.** Importing `gate0.*` modules with the
project interpreter created three bytecode caches
(`src/gate0/__pycache__`, `src/gate0/contracts/__pycache__`, `src/gate0/feasibility/__pycache__`),
each containing only files whose mtime was the moment of my import. All three were removed
(`rm -rf …`), restoring the tree; every later Python measurement used
`PYTHONDONTWRITEBYTECODE=1`. Only the pre-existing `src/gate0/adapters/__pycache__`
(mtime `2026-09-15T21:31:44`) remains. `git status --porcelain` shows no tracked change from this
lane. **No repository file, no `.stage-b-build/` artifact, and no tracked content was modified.**

Prohibitions honoured: no live Stage-B probe, no hostname attempt, no network/provider/cloud
activity, no model download, no dependency install, no entitlement/signing change, no MPS/CUDA, no
protected media, no destructive git operation. `codesign -d` and `security find-identity` (invoked
only indirectly by `stage-b-discover-host.py`) are local, read-only queries.

---

## 1. Claim-by-claim verdict table

| # | Claim (abbreviated) | Verdict | Decisive observation |
|---|---|---|---|
| 1 | `codesign -d --entitlements :-` on the bundle hashes to `c6e5d058…`, reproducibly | **REPRODUCED** | 5/5 identical runs; `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
| 2 | Renderer output file = `3a2c93d0…`; parsed plists equal, raw bytes differ | **REPRODUCED** | `3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1`; `parsed_equal=True`, `raw_bytes_equal=False`; 803 B vs 768 B |
| 3 | Tracked v2 receipt documents codesign as origin and records `entitlement_inventory_digest = c6e5d058…` | **REPRODUCED** (one citation is imprecise — §3.1) | `macos-stage-b-c2-v2-receipt.md:54–59`, `:117`; `:75` names the *path*, not the digest |
| 4 | Renderer is a pure function of discovery JSON + `--output-root`; two renders byte-identical | **REPRODUCED** | two renders → `3a2c93d0…` twice; two discovery runs → `1f2bb470…` twice |
| 5 | Governed build path projection = 4 read-only paths + 1 read-write root; signing/bundle-id/tool digests unread by `render()` | **REPRODUCED** (with a factual correction — §5.1) | `render()` reads only `roots`, `tool_dependency_roots`, `python_dependency_roots`; sentinel mutation of `signing`/`tools` leaves the digest unchanged; 4 read-only entries |
| 6 | Build form → `3a2c93d0…`; fuller tool/resource form → a *different* digest (`6de6d8dc…`) | **PARTIALLY_REPRODUCED** | both digests reproduce **exactly**; the design's **"9 entries"** count is **REFUTED** (measured **8**) |
| 7 | Renderer/discovery/build-app byte-identical (same blob IDs) at `9a76dcd` and at the frozen base | **REPRODUCED** | blobs `77451d26…`, `3ce8c387…`, `09060add…` identical at `9a76dcd`, `958fc4f6`, `425d4b10` |
| 8 | `host-discovery.json` never tracked at any commit; `docs/gate0/runs/` has no tracked file at the frozen SHA | **REPRODUCED** | no object matching `host-discovery` in any ref's history; `git ls-files docs/gate0/runs` empty and never added |
| 9 | Staged generation-A package derives `UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety` and its validity window has expired | **REPRODUCED** | `identity_problems()` → exactly that string; `derive_target_safety_state(now=2026-09-19T21:14:18Z)` → `STALE` |
| 10 | Design correctly characterises the blocker (input irrecoverable / baseline bytes reproducible today) | **REPRODUCED** — no over-claim found; one **under-claim** noted (§10.1) | input genuinely unretained; `c6e5d058` reproduced 5/5 today; structurally *no* renderer output can equal it |
| 11 | §5–§8 mutually consistent and sufficient for a genuinely byte-reproducible new generation | **PARTIALLY_REPRODUCED** — gaps found (§11) | two-way failure-mode ↔ capture-step mismatch; `set -C` ineffective (measured); negative control underspecified; no named failure for the A2↔A3 parity assertion |

No claim is `NOT_OBSERVED`. Exactly one measured quantity is **REFUTED** (the "9 entries" count in
claim 6) and one stated *mechanism* is **REFUTED as stated** (claim 11's `set -C`); neither is
decisive for the design's central finding.

---

## 2. Claim 1 — the identity claim (decisive)

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-gate0
$ for i in 1 2 3 4 5; do /usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app 2>/dev/null | shasum -a 256; done
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -   (run1)
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -   (run2)
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -   (run3)
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -   (run4)
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -   (run5)

$ /usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app | shasum -a 256   # exact lane-contract form
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -
```

`codesign` writes only diagnostics to stderr, so the piped digest is stdout-only:

```
# stderr (NOT part of the piped bytes):
Executable=/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner
warning: Specifying ':' in the path is deprecated and will not work in a future release
# stderr byte count: 226

$ /usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app 2>&1 | shasum -a 256
6bcc75cc2a0336a9ce3c4cd664d2f671249e8965eeda87b1c5e175d11d01dad7  -
```

The plan's Step-D literal (`plan :40`) is `c6e5d058…`; the design's Step-D baseline is the same
(`plan :1908`). **REPRODUCED 5/5, plus the exact contract form, plus a declared-vs-observed
reproduction.** Nothing about the value depends on my invocation being byte-identical to the
historical one — only on the bundle's embedded entitlements, which are signed content.

Bundle integrity and embeddedness (the entitlements live in the signature, not a side file):

```
$ /usr/bin/codesign --verify --strict --verbose=2 .stage-b-build/StageBSandboxRunner.app
.stage-b-build/StageBSandboxRunner.app: valid on disk
.stage-b-build/StageBSandboxRunner.app: satisfies its Designated Requirement        (exit 0)

$ /usr/bin/codesign -dvvv .stage-b-build/StageBSandboxRunner.app 2>&1 | grep -E '^(Identifier|TeamIdentifier|Authority|Format|CodeDirectory)'
Identifier=org.centaurioun.video-intelligence-pipeline.gate0.stageb
Format=app bundle with Mach-O thin (arm64)
CodeDirectory v=20400 size=892 flags=0x0(none) hashes=16+7 location=embedded
Authority=Apple Development: yiseri@gmail.com (67CW4SFWPM)
TeamIdentifier=VF4LJB772J
```

The identifier and authority match `plan :40` (bundle identifier row; approved signing identity
row), and the bundle has exactly three files
(`Contents/Info.plist`, `Contents/MacOS/StageBSandboxRunner`,
`Contents/_CodeSignature/CodeResources`) — there is no embedded standalone entitlements file, so
`codesign -d --entitlements :-` is reading signed state.

---

## 3. Claim 2 — the divergence claim

```
$ shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  .stage-b-build/StageBSandboxRunner.entitlements

$ /usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app 2>/dev/null > $TD/cs.xml
$ shasum -a 256 $TD/cs.xml
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  $TD/cs.xml

$ wc -c .stage-b-build/StageBSandboxRunner.entitlements $TD/cs.xml
     803 .stage-b-build/StageBSandboxRunner.entitlements
     768 $TD/cs.xml
```

Parsed comparison (Python 3.14.7, stdlib `plistlib`):

```
renderer parsed type: dict
codesign parsed type: dict
parsed_equal: True
raw_bytes_equal: False
renderer raw sha256: 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
codesign raw sha256: c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
renderer parsed repr:
{'com.apple.security.app-sandbox': True,
 'com.apple.security.temporary-exception.files.absolute-path.read-only':
   ['/Users/yusuf/Repos/video-intelligence-pipeline-gate0/',
    '/Users/yusuf/Repos/video-intelligence-pipeline-gate0/src/',
    '/opt/homebrew/Cellar/mpg123/1.33.7/lib/',
    '/opt/homebrew/Cellar/zstd/1.5.7_1/lib/'],
 'com.apple.security.temporary-exception.files.absolute-path.read-write':
   ['/Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/']}
codesign parsed repr: <byte-for-byte identical dict>
```

Serialization difference, exactly as the design §2.4 describes:

```
renderer  : multi-line, tab-indented; DOCTYPE "http://www.apple.com/DTDs/PropertyList-1.0.dtd"; 19 lines
codesign  : single line; no newline after the XML declaration; DOCTYPE "https://www.apple.com/…"; 1 line
```

**REPRODUCED**, including the design's precise claim about `https://` vs `http://` and single-line
vs tab-indented output. The measured content is exactly **4 read-only entries + 1 read-write entry
+ `app-sandbox: true`**, with **no `network.client` / `network.server` key**.

### 3.1 Structured extra verification (beyond the claim): the baseline cannot be renderer output

This is a *strengthening* of the design's decisive reframing, measured rather than argued:

```
$ python3 …  # plistlib.dumps over three different dicts, and the live codesign stdout
empty          first64=b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-'   https= False
renderer_real  first64=b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-'   https= False
sentinel       first64=b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-'   https= False
codesign       first64=b'<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-/'    https= True
codesign sha256: c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
```

Every `plistlib` XML plist begins with the fixed header
`<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
"http://www.apple.com/DTDs/PropertyList-1.0.dtd">`; the preimage of `c6e5d058…` contains no newline
after the XML declaration and contains `https://www.apple.com`. **Therefore no renderer output, from
any input, on any host, can ever hash to `c6e5d058…`.** The plan-time literal was never a
`stage-b-render-entitlements.py` output. The design reaches this conclusion by provenance and
measurement; it is additionally a *structural* impossibility, which the design does not state.

---

## 4. Claim 3 — the provenance claim

```
$ ls -la docs/gate0/macos-stage-b-c2-v2-receipt.md
-rw-------  1 yusuf  staff  19301 Sep 14 01:32 docs/gate0/macos-stage-b-c2-v2-receipt.md
$ git ls-files docs/gate0/ | grep v2-receipt
docs/gate0/macos-stage-b-c2-v2-receipt.md          # tracked
```

Lines `:54–59` (read verbatim, offset 40, limit 90):

```
54: The entitlement inventory was extracted as a **parseable plist** with:
56: ```sh
57: /usr/bin/codesign -d --entitlements :- \
58:   .stage-b-build/StageBSandboxRunner.app \
59:   > .stage-b-build/StageBSandboxRunner.entitlements 2>/dev/null
```

Line `:75` (in the §2.2 input table):

```
75: | `--entitlement-inventory` | `.stage-b-build/StageBSandboxRunner.entitlements` |
```

Line `:117` (in the §2.2 identity table):

```
117: | `entitlement_inventory_digest` | `c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4` |
```

**REPRODUCED.** The tracked receipt does document `codesign -d --entitlements :- … > …entitlements`
as the origin of that evidence file (`:54–59`) and records `entitlement_inventory_digest = c6e5d058…`
(`:117`). I also re-ran the receipt's *documented command form* (stdout redirect to a temp file) and
obtained exactly `c6e5d058…`, so the receipt's causal claim is executable, not merely asserted.

**Imprecision (non-blocking):** the design §2.4 sentence "records `entitlement_inventory_digest =
c6e5d058…` (`:117`, `:75`)" cites `:75` for the digest; `:75` records the *path* passed via
`--entitlement-inventory`, not the digest value. `:117` alone carries the digest. Also worth noting
positively for the design: `:75` is the authoritative statement that **that path** is what C07
consumed — which corroborates the D-1 collision finding (the same path was later overwritten by the
renderer output during the v3 build; the working-tree file at that path today is `3a2c93d0…`, per
claim 2).

---

## 5. Claim 4 — the determinism claim

```
$ python3 scripts/stage-b-render-entitlements.py --discovery .stage-b-build/host-discovery.json --output $TD/r1.plist --output-root $ROOT/.stage-b-build/output
$ python3 scripts/stage-b-render-entitlements.py --discovery .stage-b-build/host-discovery.json --output $TD/r2.plist --output-root $ROOT/.stage-b-build/output
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  $TD/r1.plist
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  $TD/r2.plist
cmp: IDENTICAL

$ python3 scripts/stage-b-discover-host.py --output $TD/d1.json --worktree $ROOT --output-root $ROOT/.stage-b-build/output
$ python3 scripts/stage-b-discover-host.py --output $TD/d2.json --worktree $ROOT --output-root $ROOT/.stage-b-build/output
1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f  $TD/d1.json
1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f  $TD/d2.json
cmp: IDENTICAL

$ cmp $TD/d1.json .stage-b-build/host-discovery.json
cmp vs retained: IDENTICAL        # the retained working-tree discovery is byte-identical to a fresh build-form run today
```

**REPRODUCED.** The renderer is a pure function of the discovery bytes plus `--output-root`
(confirmed statically in claim 5 and dynamically here: repeated renders from one input are
byte-identical), and discovery output is byte-identical across repeated invocations with the same
arguments. The retained `.stage-b-build/host-discovery.json` (`1f2bb470…`) is *also* exactly what
the governed build form produces on this host today — so the retained file is a faithful capture of
the build-form input, even though it is not the baseline's input.

---

## 6. Claim 5 — the input-projection claim

Source (`scripts/stage-b-render-entitlements.py:13–20`) reads exactly three top-level keys. Dynamic
trace with a `LoggingDict` passed as `discovery`:

```
TOP-LEVEL KEYS READ BY render(): ['roots', 'tool_dependency_roots', 'python_dependency_roots']
ALL TOP-LEVEL KEYS PRESENT   : ['python_dependency_roots', 'roots', 'schema_version', 'signing', 'status', 'tool_dependency_roots', 'tools']
UNREAD KEYS                  : ['schema_version', 'signing', 'status', 'tools']
```

Sentinel experiment — mutate every value under the unread keys:

```
sentinel(signing,tools,schema_version,status) render digest: 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1 EQUAL
```

Non-vacuity — mutate each read key and the `--output-root` argument; every one changes the digest:

```
mutation roots.worktree             -> 79ba74f5fa8078eeb4e7d64c90821b51439a71fc16dca66b7441452440eda937 DIFFERENT
mutation roots.model                -> 59e1f217b5777caf152366913246cf81a22b90992f4ef67443eab0835a633c6c DIFFERENT
mutation tool_dependency_roots      -> 587a1da911d55c47d18a2b4055de71c1ea420ae10bbadd1b61f5c02c0565b0e5 DIFFERENT
mutation python_dependency_roots    -> 045efaad1967d8cb1be40a554b1bfc5afcf57a728d7a74b85d32e0d7c3f2f71d DIFFERENT
mutation output_root-arg            -> 227f979bc7f344ea0d3051113fa5e987602aa359971166c5a5f10da0a0aa1eff DIFFERENT
```

Governed projection (`stage-b-build-app.sh:11` passes only `--worktree` and `--output-root`; `:12`
passes only `--discovery`, `--output`, `--output-root`):

```
read-only entries (4):
   /Users/yusuf/Repos/video-intelligence-pipeline-gate0/
   /Users/yusuf/Repos/video-intelligence-pipeline-gate0/src/
   /opt/homebrew/Cellar/mpg123/1.33.7/lib/
   /opt/homebrew/Cellar/zstd/1.5.7_1/lib/
read-write entries (1):
   /Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/output/
keys: ['com.apple.security.app-sandbox',
       'com.apple.security.temporary-exception.files.absolute-path.read-only',
       'com.apple.security.temporary-exception.files.absolute-path.read-write']
```

**REPRODUCED.** Four read-only paths plus one read-write root; `root` existence is not consulted
(`exact()` uses non-strict `Path.resolve()`), and the read-only array is `sorted(set(...))`.

### 6.1 Factual correction (non-blocking) to the claim's wording

The design §2.3 says the "signing identity, **bundle id**, tool digests and **`hosts_digest`** are
written into `host-discovery.json` but never read by `render()`". Two of those four are not in that
file at all:

```
$ python3 -c "import json; d=json.load(open('.stage-b-build/host-discovery.json')); print(sorted(d))"
['python_dependency_roots', 'roots', 'schema_version', 'signing', 'status', 'tool_dependency_roots', 'tools']
hosts_digest present: False
bundle id present: False
```

- `hosts_digest` belongs to the **target-safety artifact's `host_state_binding`**
  (`src/gate0/feasibility/macos_stage_b_target_safety.py:72,303,322,334`;
  `scripts/target-safety-validate.py:184,238`), not to the discovery JSON.
- The bundle identifier is a **build-script constant** (`stage-b-build-app.sh:19 --identifier
  org.centaurioun.video-intelligence-pipeline.gate0.stageb`), also present at `plan :40`.

The design's operative conclusion — those fields are never read by `render()` — **holds and is
measured above**; only the file attribution is wrong. This is a documentation defect, not a
correctness defect, but it is the kind of imprecision that (per design risk R5) seeds reconstruction
traps, so it should be corrected.

---

## 7. Claim 6 — the build-path asymmetry claim

Variant 1 — the *exact* `stage-b-build-app.sh` form (no tool flags):

```
$ python3 scripts/stage-b-discover-host.py --output $TD/d1.json --worktree $ROOT --output-root $ROOT/.stage-b-build/output
1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f     # matches parent-verification §4 measurement 1
$ python3 scripts/stage-b-render-entitlements.py --discovery $TD/d1.json --output $TD/d1.plist --output-root $ROOT/.stage-b-build/output
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1     # matches parent-verification §4 measurement 2
```

Variant 2 — discovery **plus** the tool/resource arguments the renderer's input surface can consume
(exact form from `parent-verification.md` §4):

```
$ python3 scripts/stage-b-discover-host.py --output $TD/discA.json --worktree $ROOT \
    --python /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python \
    --ffmpeg /opt/homebrew/bin/ffmpeg --ffprobe /opt/homebrew/bin/ffprobe \
    --synthetic-root $ROOT/.stage-b-build/synthetic --output-root $ROOT/.stage-b-build/output
a82078f228cfe7b4480fb8304ac335f9d4f253026d6436e52984865d221734db     # matches parent-verification measurement 4

$ python3 scripts/stage-b-discover-host.py … (same args, run B)
a82078f228cfe7b4480fb8304ac335f9d4f253026d6436e52984865d221734db
cmp: IDENTICAL

$ python3 scripts/stage-b-render-entitlements.py --discovery $TD/discA.json --output $TD/entA.plist --output-root $ROOT/.stage-b-build/output
$ python3 scripts/stage-b-render-entitlements.py --discovery $TD/discB.json --output $TD/entB.plist --output-root $ROOT/.stage-b-build/output
6de6d8dc44572b7ebe12df4314851d43662a8745907aa6b1dde294c9c2500089  $TD/entA.plist     # matches parent-verification measurement 5
6de6d8dc44572b7ebe12df4314851d43662a8745907aa6b1dde294c9c2500089  $TD/entB.plist
```

Observed variant-2 input set:

```
roots.ffmpeg            = /opt/homebrew/Cellar/ffmpeg/9.0.1_1
roots.ffprobe           = /opt/homebrew/Cellar/ffmpeg/9.0.1_1
roots.python            = /Users/yusuf/Repos/video-intelligence-pipeline/.gate0-bootstrap/python-prefix/Versions/3.11/bin
roots.python_runtime    = /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0
roots.synthetic         = <repo>/.stage-b-build/synthetic
roots.model             = None
tool_dependency_roots   = [/opt/homebrew/Cellar/mpg123/1.33.7/lib, /opt/homebrew/Cellar/zstd/1.5.7_1/lib]
python_dependency_roots = []
```

Key-set / membership comparison:

```
v1 keys: [app-sandbox, …read-only, …read-write]     v2 keys: same three          key sets equal: True
v1 read-only count: 4      v2 read-only count: 8
network.client present in either: False
read-write v1 == read-write v2 == ['<repo>/.stage-b-build/output/']
```

### 7.1 The refuted sub-claim: "9 entries" (non-decisive)

Design §2.3 and `parent-verification.md` §4 both report the full form as **9** read-only entries
("adds ffmpeg prefix, python prefix, python runtime, synthetic, **model=none**"). The measured count
is **8**. `roots.model` is `null` and the renderer filters falsy values before `exact()`:

```
stage-b-render-entitlements.py:18   read=[exact(x) for x in read if x]
```

so a null `model` contributes **no** entry. 4 (v1) + 4 (ffmpeg, python prefix, python runtime,
synthetic) = **8**, not 9. The repeated claim that "the model=none" adds an array entry is wrong at
both citation sites. **REFUTED.**

This does not change any conclusion: the asymmetry is *set membership*, both digests reproduce
exactly, and the design's authoritative governed-form number (4 read-only paths, design §3 finding
28) is correct. It is a documentation-accuracy defect in a load-bearing explanatory paragraph, and
should be corrected wherever the "9" appears.

---

## 8. Claim 7 — the script-identity claim

```
$ git rev-parse 9a76dcd^{commit}
9a76dcd443156fa663c80b4b412ac8f4fea02da1     # 2026-09-14 06:49:14 +0300
$ git merge-base --is-ancestor 9a76dcd HEAD && echo YES
YES
$ git rev-parse --verify --quiet 9a76dcd443156fa663c80b4b412ac8f4fea02da6^{commit}
NO SUCH OBJECT                               # the contract's full SHA has a wrong final character

$ for f in scripts/stage-b-render-entitlements.py scripts/stage-b-discover-host.py scripts/stage-b-build-app.sh; do
    git rev-parse 9a76dcd:$f 958fc4f6:$f 425d4b10:$f ; done
scripts/stage-b-render-entitlements.py   9a76dcd=77451d264f37  958fc4f6=77451d264f37 (SAME)  425d4b10=77451d264f37 (SAME)
scripts/stage-b-discover-host.py         9a76dcd=3ce8c3875ddf  958fc4f6=3ce8c3875ddf (SAME)  425d4b10=3ce8c3875ddf (SAME)
scripts/stage-b-build-app.sh             9a76dcd=09060add4a3a  958fc4f6=09060add4a3a (SAME)  425d4b10=09060add4a3a (SAME)

$ git diff --stat 9a76dcd 958fc4f6 -- <the three scripts>     # empty
$ git diff --stat 9a76dcd 425d4b10 -- <the three scripts>     # empty
$ git status --porcelain -- <the three scripts>               # empty
```

**REPRODUCED.** Same blob IDs at `9a76dcd`, at my frozen base `958fc4f6`, and at the design's base
`425d4b10`; the renderer/discovery blobs also match the blob IDs cited in
`parent-verification.md` §2 (`77451d26…`, `3ce8c387…`). Two contract-hygiene notes: the full SHA in
the lane contract (`…2da6`) does not resolve; the real commit is `…2da1`. The abbreviated
`9a76dcd` resolves unambiguously, so the claim itself stands.

---

## 9. Claim 8 — the retention claim

```
$ git rev-list --all --objects | grep -i host-discovery
(no match)
$ git log --all --full-history --name-only -- '*host-discovery*'
(end)
$ git ls-files | grep -i host-discovery
(no index match)
$ git rev-list --all --objects | grep 'docs/gate0/runs'
(no match in any ref's history)
$ git ls-files docs/gate0/runs
(end)                            # empty
$ git ls-tree -r HEAD -- docs/gate0/runs
(end)
$ git log --all --oneline --diff-filter=A --name-only -- docs/gate0/runs/
(end)
$ git log --all --name-only --pretty=format: | sort -u | grep -i macos-stage-b-c2-v3-receipt
(no such path in any commit)
```

**REPRODUCED in full.** No object named `host-discovery` exists anywhere in reachable history, so the
render input was never tracked at any commit on any ref. `docs/gate0/runs/` contains no tracked file
at the frozen SHA and was never added by any commit. `.stage-b-build/` is untracked and **not**
gitignored (the `.gitignore` patterns are `models/` `:24`, `output/` `:30`, `outputs/` `:31`; note
that `output/` incidentally ignores `.stage-b-build/output/`, but not the scratch root):

```
$ git check-ignore -v .stage-b-build/host-discovery.json
NOT IGNORED (untracked-only)
$ git check-ignore -v docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json
NOT IGNORED (would be tracked if git add'd)
```

The untracked staged package is exactly the four files the design names:

```
docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json
docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.sha256
docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/source-identity.json
docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json
```

---

## 10. Claim 9 — the inadmissibility claim (design §2.4 D-3)

### (a) The `UNEXPECTED_MODULE` derivation

```
$ PYTHONPATH=src .venv-gate0/bin/python - <<'PY'
from gate0.feasibility.macos_stage_b_source_identity import identity_problems, source_identity_digest, required_scope
obs = json.loads(open("docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/source-identity.json").read())
print(identity_problems(obs)); print(source_identity_digest(obs)); print(obs["source_digest"])
PY
identity_problems(recorded) = ['UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety']
recomputed source_identity_digest(recorded) = sha256:b58a4164905439c06804d929a7edf239dad753070386139598d3f38d8e03be67
recorded source_digest                      = sha256:b58a4164905439c06804d929a7edf239dad753070386139598d3f38d8e03be67
digest recomputes exactly: True
recorded module_scope_id: stage-b-gate0-network-only-closure.v1
recorded unexpected_modules: ['gate0.feasibility.macos_stage_b_target_safety']
required_scope has target_safety? False
```

Independent recomputation *today*, importing the target-safety module so it is genuinely in
`sys.modules`, with `PYTHONDONTWRITEBYTECODE=1`:

```
pycache_present: False
unexpected_modules: ['gate0.feasibility.macos_stage_b_target_safety']
identity_problems: ['UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety']
target_safety in SANDBOX_KNOWN_MODULES: False
SANDBOX_KNOWN_MODULES contains: (no target* module)
module sets equal (recorded vs today): True
TODAY git_commit_sha: 958fc4f6396a48d7d588aab869f20bc5d4ef4ae6   dirty_in_scope: False
```

**REPRODUCED.** The recorded artifact derives exactly
`UNEXPECTED_MODULE:gate0.feasibility.macos_stage_b_target_safety` through the project's own
`identity_problems` surface, and the same problem reproduces **today** from a fresh
`compute_source_identity`, because `gate0.feasibility.macos_stage_b_target_safety` is genuinely
outside `SANDBOX_KNOWN_MODULES`. It is a structural §30.4 binding failure, not transient
environmental drift. The recorded `source_digest` also recomputes exactly from the recorded modules,
so the artifact is internally consistent rather than merely copied.

### (b) The expired validity window

```
$ date -u +%Y-%m-%dT%H:%M:%SZ
2026-09-19T21:14:18Z

$ PYTHONPATH=src .venv-gate0/bin/python - <<'PY'
from gate0.feasibility.macos_stage_b_target_safety import derive_target_safety_state
art = json.loads(open("…/target-safety-artifact.json").read())
rc  = open("…/run-config.sha256").read().strip()
for now in ("2026-09-15T17:25:56Z","2026-09-16T17:25:56Z","2026-09-16T17:25:57Z","2026-09-19T21:14:18Z"):
    print(now, derive_target_safety_state(artifact=art,
        receipt_intent_label="stage-b-synthetic-resolver-probe.invalid",
        run_config_digest=rc, receipt_schema_version="stage-b-app-sandbox.v3", now=now))
PY
derive_target_safety_state(now=2026-09-15T17:25:56Z) = STALE
derive_target_safety_state(now=2026-09-16T17:25:56Z) = VALIDATED
derive_target_safety_state(now=2026-09-16T17:25:57Z) = STALE
derive_target_safety_state(now=2026-09-19T21:14:18Z) = STALE
validity.created_at: 2026-09-15T17:25:56.608065+00:00
validity.expires_at: 2026-09-16T17:25:56.608065+00:00   max_window_seconds: 86400
C07 status: ['PASS']
configuration_binding.entitlement_inventory_digest: 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
run_config.sha256 sidecar         = 4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076
sha256(run-config.json raw bytes) = 4be51d783cc795537de9981e18bf337528f6e971616dcf808854547fb1096076
```

**REPRODUCED.** The window closed at `2026-09-16T17:25:56Z` (`VALIDATED`, inclusive) and the state
is `STALE` at the current instant — the design's `STALE`/expired characterisation is exact, and the
boundary behaviour is reproduced on both sides. The artifact is otherwise structurally sound
(digest recomputes, every check PASS), so the design's "structurally valid but now STALE" wording is
precise. The artifact binds `entitlement_inventory_digest = 3a2c93d0…` (the environment-current
renderer output) and `run_config_digest = 4be51d78…`, both exactly as the design states. The
`run-config.sha256` sidecar is the **raw-file** sha256, consistent with the design's D-5/OD-4 seam
observation.

### 10.1 Claim 10 — fresh-versus-statute: no over-claim; one under-claim

**Both halves of the design's characterisation hold.**

- *Render input genuinely irrecoverable.* No tracked `host-discovery` object exists in any ref
  (claim 8); the maximal evidence-supported reconstruction on this host yields `6de6d8dc…`, not the
  baseline (claim 6); no input permutation was searched. Confirmed.
- *Baseline bytes reproducible today.* `c6e5d058…` reproduced 5/5 plus the receipt's documented
  command form (claims 1 and 3), and — beyond the design's own argument — **no renderer output can
  ever equal it** (claim 2, §3.1, structural). Confirmed and strengthened.

**Over-claim check: none found.** The design explicitly refuses to convert the finding into a Step-D
pass (§2.4: "This design does not silently convert that finding into 'Step D passes'"), routes the
ambiguity to an owner decision (OD-1), and keeps the baseline as generation A's record. The one
qualification a reader must supply is that "reproducible today" means *locally, from untracked
scratch state* — `.stage-b-build/StageBSandboxRunner.app` is itself untracked and not durable. The
design does disclose this (§5.3 "`.stage-b-build/` remains scratch and must not become an evidence
home"; risk register). I record it as a residual dependency, not an over-claim.

**Under-claim found (non-blocking).** The design's OD-1(a) case is *stronger than the design
argues*, using tracked evidence the design never cites. The plan's early revisions **explicitly
named the baseline artifact path**:

```
$ P=docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
$ for c in $(git log --format=%h -- "$P"); do git show "$c:$P" | grep -n "Baseline rendered entitlement policy"; done
7de380f :40 | Baseline rendered entitlement policy sha256 | `c6e5d058…` |
60aeab3 :39 | (same)
6ba4ecc :38 | (same)
a01b943 :37 | (same)
5982988 :36 | (same)
8ec3d41 :35 | (same)
9a76dcd :34 | Baseline rendered entitlement policy sha256 (`.stage-b-build/StageBSandboxRunner.entitlements`) | `c6e5d058…` |
d1945ba :34 | (same, with the path in parentheses)
6ccddcb :33 | (same)
511fa90 :33 | (same)
b83479d    | <row absent>
```

The baseline digest is unchanged at **every** revision `8ec3d41`→`7de380f` (**substantive part of
§2.2 row 6 CONFIRMED**), but note two things the design does not say:

1. Revisions 1–3 carried the qualifier **`(.stage-b-build/StageBSandboxRunner.entitlements)`** —
   the *path* that the tracked v2 receipt (`:54–59`, `:75`) proves was populated by
   `codesign -d --entitlements :-`. That is direct tracked corroboration for OD-1(a); the qualifier
   was dropped at revision 4 (`8ec3d41`). The design's OD-1 rests only on the receipt plus
   measurement.
2. The design's citation "plan `:40` unchanged at every revision `8ec3d41`→`7de380f`" is
   line-number-imprecise: the row **drifts** `:35 → :36 → :37 → :38 → :39 → :40`. Only at the
   final revision `7de380f` is it line 40. The *value* is unchanged; the *line* is not. (Minor
   citation defect; the design's other plan citations — `:40`, `:71`, `:648`, `:1908` — are exact.)

Also verified, for the same evidence chain: `plan :40` does carry
`Baseline rendered entitlement policy sha256 | c6e5d058…`; `plan :71` is Global Constraint 2 with the
literal `byte-identical (Task 3 step 7)`; `plan :648` is Task-3 **Step 7: Commit** (so D-4's
"dangling cross-reference" is real — no `entitle` hit in the Task-3 body); `plan :1908` is Step D
with "require the rendered entitlement policy digest to equal the baseline `c6e5d058…`
**byte-for-byte**". Spec citations also check out: §28 `:1153` "byte-identical rendered entitlement
policy, produced by the unchanged renderer, which takes no mode input"; §41 `:1531`
"the entitlement-inventory digest"; §41 `:1538–1542` offline regeneration; §51 `:1779`/`:1781`/`:1783`
no `CERTIFIED_CANDIDATE_SHA`, `NEEDS_WORK`/`C12 = NOT_OBSERVED`, no promotion. Authority blobs at
HEAD match design §1 (`f0d070f6…` spec, `f6b89017…` plan, `c0b665d7…` contracts).

---

## 11. Claim 11 — design-internal consistency of §5–§8 (the central question)

### 11.1 What is consistent and sufficient

The core of the design is sound and internally coherent:

- §5.1's normative rule (no render from un-retained input; no digest citing scratch-only state) is
  the exact inverse of the measured Defect 1. Consistent with claims 4, 6, 8.
- §5.2's C1–C8 order (freeze identity → discover once into a tracked path → verify digest → manifest
  → record output-root source → render from frozen bytes → verify render digest → provenance) is a
  valid discharge of §5.1 and is *sufficient to make the **render**/**render-input pair**
  byte-reproducible*: I reproduced the renderer's purity and determinism (claims 4, 5) and the
  discovery's determinism (claim 4) on the frozen tools (claim 7).
- §5.3's A1/A2/A3 split (frozen discovery, render output, bundle extraction, on distinct paths) is
  the correct remedy for D-1's path collision, which I confirmed is real: the path the v2 receipt
  used for extraction (`:75`) now holds renderer output `3a2c93d0…` (claim 2).
- §5.4 steps 3, 4 and 6 are genuinely discriminating; measured below.
- §5.5's generation separation and §5.6's prohibitions do not contradict §5.1–§5.4.
- §6's non-weakening statement is accurate about V1/V2 being strengthenings; I found no path by
  which §5–§8 relaxes a security or evidence predicate.

### 11.2 §5.4 procedure — measured discrimination

```
step 3  render #1 with recorded --output-root            -> 3a2c93d0…      (discriminating)
step 4  render #2 with --output-root OMITTED             -> 3a2c93d0…      (falls back to discovery roots.output: <repo>/.stage-b-build/output)
step 4' CLI --output-root = <repo>/.stage-b-build/output/task9-live
                                                         -> exit 0 (no conflict error); 72058273f2ed029806e77f3e7a06bedde628d17f41088331eb118672e0d4a5eb
step 5  render #3 from a RELOCATED copy of the discovery -> 3a2c93d0…      (identical; non-discriminating)
step 6  perturb UNREAD field (signing.common_name)       -> 3a2c93d0…      (identical -> control would NOT diverge)
step 6  perturb READ field (tool_dependency_roots)       -> 587a1da911d55c47d18a2b4055de71c1ea420ae10bbadd1b61f5c02c0565b0e5  (diverges)
absent-root probe: roots.model = /nonexistent/pinned/root/that/does/not/exist
                                                         -> exit 0, stderr empty, and the ABSENT path is rendered as if present
```

### 11.3 Gaps (the answer to the lane's central question)

Ordered by severity. All are consistent with "the design is a design that stops at owner approval";
none is a refutation of a measured claim.

**G-1 (highest) — §5 never binds the bytes that get *signed* to the frozen render A2.**
§5.2 C9 says only "Build and sign; extract the bundle's entitlements with `codesign` as distinct
evidence". It does not state which entitlements file `codesign` consumes, and the governed build
path cannot supply the frozen bytes: `stage-b-build-app.sh:11–12` unconditionally re-runs discovery
and **re-renders into `$ENTITLEMENTS`** (default
`.stage-b-build/StageBSandboxRunner.entitlements`) immediately before line 19 signs with
`--entitlements "$ENTITLEMENTS"`. Setting `STAGE_B_ENTITLEMENTS` to A2's own path makes this worse —
the script overwrites A2 before signing it. So under **Tier 0**, which §7 calls "sufficient for a
byte-reproducible generation B", the *signed* policy is derived from a **fresh** host discovery,
while the artifact whose digest is manifest-bound and whose byte-reproducibility was proven is A2.
If host state drifts between C2 and C9 — precisely the drift classes the design itself accepts as
findings 17 (`/opt/homebrew/opt/**` symlink re-resolution), 18 (`sorted(glob)[-1]` lexicographic
newest Cellar), and 19 (non-strict `resolve()`) — the two differ while A2 still renders
reproducibly. Mitigations exist but are not in §5's capture order: §6 V1 (verifier re-extracts
`codesign` and compares) and §5.4 step 8's **parsed** A2↔A3 comparison, which is phrased as
"Record … including that … matches", with **no named failure mode in §8**. Consequently a generation
could satisfy every §5.2 step, carry a byte-reproducible A2, and still have signed a different
(parsed-equal, or — if V1 is not implemented — not even parsed-equal) entitlement object. §7's
"Tier 0 is sufficient" therefore over-states the case for the *signed* generation; §7's own "one
wart" paragraph acknowledges only the two-step invocation, not the signer-input problem, and OD-6
offers Tier 1 without naming this as its justification.
*Minimal fix:* state in C9 that `codesign` must consume A2's frozen bytes (e.g. by a frozen-discovery
passthrough, a dedicated sign step, or an explicit `STAGE_B_ENTITLEMENTS`-with-no-re-render
procedure), and give §5.4 step 8 a named failure mode in §8.

**G-2 — two-way failure-mode ↔ capture-step mismatch.** §8 omits four conditions that §5.2 declares
(`MANIFEST_INCOMPLETE` (C4), `PROVENANCE_INCOMPLETE` (C8), `GENERATION_IDENTITY_ALREADY_EXISTS`
(C1), `EVIDENCE_PACKAGE_TOUCHED_IMPLEMENTATION` / `EVIDENCE_PACKAGE_PARENT_MISMATCH` (C12)), and
§5.2 has **no step** for two conditions §8 declares (`PINNED_ENTITLEMENT_ROOT_ABSENT`,
`TARGET_SAFETY_STATE != VALIDATED`). A5 and A10 only *record* existence status and
`target_safety_state`; nothing in C1–C12 fails on them. Measured consequence: an absent pinned root
renders as if present with exit 0 and no diagnostic (§11.2), so a generation can be created and
labelled byte-reproducible while granting a read-only exception for a path that does not exist —
exactly design finding 19 (ACCEPTED) rendered un-discharged by §5. §5.6 line 361 ("No pinned-but-absent
root rendered as if present") is the only control, and it is a negative statement with no mechanism.

**G-3 — §5.2 C2's stated enforcement mechanism is ineffective.** C2 requires "no overwrite;
`O_EXCL`/`set -C`". Measured:

```
$ bash -c 'set -C; printf "SHELL_REDIR\n" > "$1" || echo "shell > blocked"; python3 -c "import sys; open(sys.argv[1],\"w\").write(\"PYTHON_OVERWROTE\\n\")" "$1"' _ $TD/target.json
_: line 1: …/target.json: cannot overwrite existing file     # shell > correctly blocked
python child write exit=0
final content: PYTHON_OVERWROTE
```

`stage-b-discover-host.py:126` writes with `out.write_text(...)`, i.e. a plain truncating write by a
**child process**; bash `noclobber` governs only the shell's own `>` redirection and cannot stop it.
Tier 0 claims "New code: none", so `O_EXCL` is unavailable without new code and `set -C` does not
work. `BASELINE_INPUT_EXISTS` is still achievable with an operator pre-check (`[[ -e "$DISCOVERY" ]]
&& exit`), but the design's stated mechanism is wrong as written.

**G-4 — §5.4 step 6's negative control is underspecified.** The control is "render from a
deliberately perturbed discovery and require a **different** digest". Measured: perturbing an
*unread* field (`signing.common_name`, `tools[*].digest`, `schema_version`, `status`) leaves the
digest **unchanged** (§11.2 and claim 5), because §5.3 A9/A6 make those fields natural things to
touch. An implementer who perturbs one of them gets `REPRODUCIBILITY_PROOF_VACUOUS` against a
correct implementation. The failure direction is safe (false stop, never false pass), but the control
must be specified to perturb a member of the **effective projection**
(`roots`/`tool_dependency_roots`/`python_dependency_roots`/`--output-root`) to be well-defined.

**G-5 — §5.4 step 5 is structurally non-discriminating.** Relocating the discovery file cannot
change the render, because `render()` never reads the discovery's own path; measured identical digest
from a nested relocated copy. The step cannot fail, so it contributes no evidence; §5.4's claim that
it "proves path-independence of the input handling" is true only vacuously. Harmless, but it inflates
the proof's apparent strength.

**G-6 — failure taxonomy collision between C5 and C10.** §5.2 C5 declares
`OUTPUT_ROOT_SOURCE_CONFLICT`; §5.4 step 4 implements the same check but its failure would surface
under C10's `RENDER_NOT_BYTE_REPRODUCIBLE`. Measured: a CLI `--output-root` that differs from the
discovery's `roots.output` is silently accepted (exit 0) and changes the digest
(`72058273…`). §8 should route that observation to `OUTPUT_ROOT_SOURCE_CONFLICT`, not to a
reproducibility failure.

**G-7 — the re-render interpreter is not pinned by any predicate.** A6 records interpreter identity
"as provenance, not as literals", and neither §5.2, §5.4 nor §8 requires the re-rendering
interpreter/`plistlib` to match the recording one. The bytes depend on `plistlib.dumps(..., sort_keys=True)`
serialization, so a cross-interpreter re-render can differ while every §5.4 step passes on the single
recording host. This is adjacent to R3 but is narrower and closable: a predicate requiring the
recorded interpreter identity to equal the re-render's would close it.

**G-8 (minor) — C12's parent is undefined under Tier 0.** C12 requires the evidence-package commit's
direct parent to be "the frozen substantive candidate", but §7 Tier 0 creates **no** new substantive
SHA, so which existing SHA is B's substantive candidate is not stated. Not a hole by itself; it is an
ambiguity that C12's guard cannot resolve without a definition.

### 11.4 Verdict on claim 11

`PARTIALLY_REPRODUCED`. §5–§8 are internally consistent in their *core* and are sufficient to make
the **render / render-input pair** byte-reproducible from retained bytes — that much I confirmed by
experiment. They are **not** sufficient, as written, to guarantee that a generation labelled
byte-reproducible *actually is so for what was signed*, because of G-1 (signer input unbound, and
§7 Tier 0 asserted sufficient), reinforced by G-2 (recorded-but-not-enforced checks) and G-3
(ineffective stated mechanism). G-4 through G-8 are precision defects.

---

## 12. Independently re-measured adjacent state claims (bonus)

Not among the eleven claims, but part of the frozen state I was asked to certify on its merits
(design §1). Reproduced exactly:

```
$ PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv-gate0/bin/python -m pytest tests -q -p no:cacheprovider
1028 passed, 2 deselected in 6.85s

$ … -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py tests/gate0/unit/test_macos_stage_b_v3_verdict.py -q -p no:cacheprovider
55 passed in 0.13s
```

Design §1 rows "1028 passed, 2 deselected, 0 failed" and "v3 falsifier+verdict slice 55 passed" are
**REPRODUCED**. The two deselections are honest, not silently skipped:
`tests/gate0/conftest.py:975–1008` deselects `--run-signed-app`-marked tests unless the flag is
passed ("otherwise *deselected* — not skipped — so a … silently-satisfied skip" is impossible). No
new bytecode cache or tracked change resulted (`-p no:cacheprovider`,
`PYTHONDONTWRITEBYTECODE=1`).

---

## 13. BLOCKERS

**NONE.** No claim among the eleven failed to reproduce in its decisive content. The design's
load-bearing measured claims (1, 2, 6-digest, 7, 8, 9, and the determinism half of 4/5) are
independently reproduced; no security or evidence predicate is weakened; the artifact under review
is explicitly a design that authorizes nothing and stops at owner approval.

## 14. NON-BLOCKING COMMENTS

1. **[G-1, highest severity — route to the owner before implementation]** §7's "Tier 0 is
   sufficient for a byte-reproducible generation B" is not established for the *signed* generation:
   §5.2 C9 does not bind the entitlement bytes consumed by `codesign` to the frozen render A2, and
   `stage-b-build-app.sh:11–12` re-discovers and re-renders into `$ENTITLEMENTS` before signing.
   Fix by stating C9's signer input explicitly (frozen-discovery passthrough / dedicated sign step /
   no-re-render procedure) and by adding a named §8 failure mode for the §5.4 step-8 A2↔A3 parity
   assertion. This is exactly the "labelled byte-reproducible without actually being so" gap the
   lane asks about; it is closable by editing the design, hence non-blocking for a design-only
   artifact, but it must not survive into implementation.
2. **[G-2]** §8 ↔ §5.2 failure-mode/step mismatch in both directions; `PINNED_ENTITLEMENT_ROOT_ABSENT`
   and `TARGET_SAFETY_STATE != VALIDATED` have no capture step, and A5/A10 only record. Absent roots
   render as if present (measured, exit 0), so design finding 19 is accepted but not discharged.
3. **[G-3]** §5.2 C2's `O_EXCL`/`set -C` mechanism is ineffective against the discovery script's own
   `write_text` (measured). Use an operator pre-existence check or state that Tier 0 cannot
   mechanically enforce `BASELINE_INPUT_EXISTS` without new code — which would contradict Tier 0's
   "New code: none".
4. **[G-4]** §5.4 step 6's negative-control perturbation locus is unspecified; an unread-field
   perturbation does not diverge (measured). Specify a perturbation inside the effective projection.
5. **[G-5]** §5.4 step 5 (relocated discovery) is structurally incapable of failing; it proves
   nothing beyond step 3.
6. **[G-6]** Route §5.4 step 4's two-source failure to `OUTPUT_ROOT_SOURCE_CONFLICT` (C5) rather than
   to C10's `RENDER_NOT_BYTE_REPRODUCIBLE`.
7. **[G-7]** No predicate pins the re-render interpreter / `plistlib` version; add one to A6's
   provenance field.
8. **[G-8]** C12's "frozen substantive candidate" is undefined under Tier 0 (no new substantive SHA).
9. **[Measured error, claim 6]** The "9 entries" figure for the full-form render is wrong; the
   measured count is **8** (`roots.model = null` contributes no entry because
   `stage-b-render-entitlements.py:18` filters falsy values). Appears in design §2.3 and
   `parent-verification.md` §4's table. Correct both.
10. **[Precision, claim 5]** Design §2.3 places `bundle id` and `hosts_digest` "in
    `host-discovery.json`". Neither is in that file (measured): the bundle identifier is a
    build-script constant (`stage-b-build-app.sh:19`, `plan :40`), and `hosts_digest` lives in the
    target-safety artifact's `host_state_binding`. The conclusion (unread by `render()`) is
    unaffected.
11. **[Precision, claim 3]** Design §2.4 cites `:75` for the digest; `:75` records the
    `--entitlement-inventory` *path*; the digest is at `:117` only.
12. **[Precision, claim 10]** "plan `:40` unchanged at every revision `8ec3d41`→`7de380f`": the
    baseline *value* is unchanged at every revision (reproduced), but the *line* drifts `:35 → :40`.
    Cite it as "the row, at `:40` in revision 9".
13. **[Under-claim, claim 10]** Plan revisions 1–3 explicitly qualified the baseline row with
    `(.stage-b-build/StageBSandboxRunner.entitlements)` — the path the tracked v2 receipt proves was
    populated by `codesign -d --entitlements :-`. That is tracked corroboration for OD-1(a) which the
    design does not cite; adding it strengthens the owner's decision.
14. **[Defect disclosure for claim 1's hygiene]** The contract command relies on `codesign` writing
    its entitlements to stdout only. Measured: `/usr/bin/codesign -d --entitlements :-
    …StageBSandboxRunner.app 2>&1 | shasum -a 256` yields
    `6bcc75cc2a0336a9ce3c4cd664d2f671249e8965eeda87b1c5e175d11d01dad7` (the 226 stderr bytes —
    `Executable=…` plus the deprecated-`:` warning — are folded in). The design's and the plan's
    literal are correct only for the stdout-only form; if A3 is captured with `2>&1` the digest will
    differ from `c6e5d058…`. Specify the stream.

## 15. `NOT_OBSERVED` register (this lane)

- **Effective model/reasoning** — no runtime surface exposes it:
  `effective_model_verification = NOT_OBSERVED_VIA_RUNTIME_SURFACE`.
- The historical invocation that produced the baseline `c6e5d058…` at baseline time. I reproduced the
  *command form* documented at `macos-stage-b-c2-v2-receipt.md:57–59`, but the original invocation is
  not recorded.
- The baseline's `host-discovery.json` bytes, and the historical `Cellar` formula versions /
  run-state roots behind them (claims 6, 8).
- Whether the baseline was rendered in *this* worktree path at all.
- The baseline plist as a retained artifact — only its digest is recorded. Under OD-1(a) the digest's
  preimage remains reproducible from the bundle, but its bytes were never tracked.
- Off-host / independent-operator reproduction of any measured value (design risk R3). Every number
  in this memo is single-host, this-machine, this-session.
- `codesign` / `swift build` internal network behaviour (design risk R7). No network monitoring was
  performed (prohibited).
- A machine/host identifier (deliberately unread; hostname prohibition).
- Whether the tracked v2 receipt's `entitlement_inventory_digest` was measured on the *same* bundle
  that is present today. The claim is established *behaviourally* (the command reproduces the value
  now) but not *historically* (no recorded bundle digest from v2 time was located).
- `.stage-b-build/` durability: the scratch tree that makes `c6e5d058…` reproducible today is
  untracked and not gitignored; its future survival is not guaranteed by any tracked predicate.

## 16. Standing

This memo is independent certification evidence for
`run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`, lane `C2-reproducibility-evidence`,
frozen base `958fc4f6396a48d7d588aab869f20bc5d4ef4ae6`. It reproduces the design's decisive measured
claims, refutes one non-decisive count and one stated mechanism, and identifies a concrete
design-completeness gap (G-1) that must be closed before implementation so that a future generation
cannot be labelled byte-reproducible while the bytes actually signed are a different object. It
authorizes nothing: no live probe, no entitlement or signing change, no provider/model/dependency
activity, no promotion.

### Final verdict

**`CERTIFIED_WITH_COMMENTS`**
