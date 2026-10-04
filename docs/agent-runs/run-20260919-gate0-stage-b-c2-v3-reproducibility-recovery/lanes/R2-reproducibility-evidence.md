# R2 — Reproducibility & Evidence-Chain Certification (generation 2)

**Run:** `run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery`
**Lane:** `R2-reproducibility-evidence`
**Lane class:** independent high-reasoning certification (generation 2), `REVIEW_ONLY`
**Frozen subject:** `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
at base SHA `44c33c4b52e851e2afdbc720aaeccb1170096193`

**Independence statement.** I read no other certifier's memo. All findings below are derived from
(i) my own commands against the frozen tree and the untracked build artifacts, and (ii) the frozen
design document and the frozen `scripts/`/`src/` sources. One repo-wide `grep` used for evidence
collection incidentally printed matching lines that live inside
`lanes/C2-reproducibility-evidence.md`, `lanes/C3-security-nonweakening.md`,
`lanes/F-adversarial-security.md` and `run-…/ledger.md`; I did not adopt, cite, or rely on any of
that text, and every claim in this memo is independently re-measured or source-read here. Two of my
blockers (C7a execution point; C7a in-place overwrite of the frozen artifacts) were already
identified from source reading and empirically demonstrated **before** that grep returned.

---

## 1. Preflight tuple (mandatory, FIRST)

| Item | Required | Observed | Verdict |
|---|---|---|---|
| `git rev-parse HEAD` (worktree) | `44c33c4b52e851e2afdbc720aaeccb1170096193` | `44c33c4b52e851e2afdbc720aaeccb1170096193` | MATCH |
| `git branch --show-current` | `cert2/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/R2-reproducibility-evidence` | identical | MATCH |
| `git status --porcelain` | clean | (empty) | CLEAN |
| `worktree_path` | `/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert2/R2-reproducibility-evidence` | identical | MATCH |
| `repository_root` (artifact source) | `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | `git rev-parse HEAD` = `44c33c4b…` (controller branch `controller/gate0/portfolio-v1`) | SAME SHA |

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-recovery-v1/cert2/R2-reproducibility-evidence
$ git rev-parse HEAD
44c33c4b52e851e2afdbc720aaeccb1170096193
$ git branch --show-current
cert2/run-20260919-gate0-stage-b-c2-v3-reproducibility-recovery/R2-reproducibility-evidence
$ git status --porcelain
                        # empty
```

**Blocker check:** none. Preflight PASSED; certification proceeded.

`/Users/yusuf/Repos/video-intelligence-pipeline-gate0` is clean **w.r.t. tracked content** before and
after every measurement (`git diff --stat HEAD` empty; `git status --porcelain` shows only the four
pre-existing untracked entries `.agents/`, `.stage-b-build/`, `docs/gate0/runs/`,
`macos/stage_b/.build/`). `.stage-b-build/` is **not** gitignored (`git check-ignore -v` →
exit 1), consistent with the design (§2.2 claim 3). The build artifacts exist only in the main repo
(the lane worktree does not carry untracked files), so artifact measurements were taken read-only
from `repository_root`, which is at the same frozen SHA.

---

## 2. Observed model / reasoning

| Field | Declared | Observed eff. | Basis |
|---|---|---|---|
| model | `deepseek-flash` | `deepseek-flash` | DSH session record `~/.dsh/sessions/--Users-yusuf-Repos-video-intelligence-pipeline-gate0--/81cee169-…/session.v3.jsonl.zstd`, decompressed, contains `"model":"deepseek-flash"` |
| reasoning | `high` | `NOT_OBSERVED_VIA_RUNTIME_SURFACE` | no `reasoning`/`effort` key exposed in `env` (`$DSH_*` only exposes `DSH_WEB_URL`, `DSH_SHELL`, `DSH_SESSION_ID`, `DSH_HOME`) or in the session record |

`effective_model_verification = deepseek-flash (OBSERVED_VIA_RUNTIME_SESSION_RECORD)`;
`effective_reasoning_verification = NOT_OBSERVED_VIA_RUNTIME_SURFACE`.

---

## 3. Check-by-check verdicts

| # | Check | Verdict |
|---|---|---|
| 1 | Decisive identity pair (`codesign` vs renderer output) | **CONFORMANT** |
| 2 | Renderer determinism + input projection (8 vs 4) | **CONFORMANT** |
| 3 | §5.7 pre-sign binding (C7a) | **PARTIALLY_CONFORMANT** (gap not closed as specified; residual path exists) |
| 4 | `BASELINE_INPUT_EXISTS` honesty correction | **CONFORMANT** |
| 5 | §5.4 step-6 non-vacuity controls | **PARTIALLY_CONFORMANT** (chosen sets correct; underlying read/unread classification incomplete) |
| 6 | Binding completeness (§5.2/§5.3/§8, A1–A15) | **CONFORMANT** (two documentation-level asymmetries) |
| 7 | Tier sufficiency (§7) | **PARTIALLY_CONFORMANT** |
| 8 | Residual-risk honesty (§9, R9/R10/R11) | **PARTIALLY_CONFORMANT** (R9/R10/R11 genuine; the C7a residual is not registered) |
| 9 | Evidence-chain soundness | **NON_CONFORMANT** |
| 10 | Test surface | **CONFORMANT** |

### Check 1 — decisive identity pair: CONFORMANT

```
$ /usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app | shasum -a 256
c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  -
$ shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  .stage-b-build/StageBSandboxRunner.entitlements
$ wc -c .stage-b-build/StageBSandboxRunner.entitlements
     803
```

Parsed/render comparison (temp dir, removed afterwards):

```
A2 sha256: 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
A3 sha256: c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4
raw bytes equal: False
parsed dicts equal: True
A2 first line: b'<?xml version="1.0" encoding="UTF-8"?>'
A3 first line: b'<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "https://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict>…'
A2 contains https DOCTYPE: False ; A3 contains https DOCTYPE: True
A2 contains http DOCTYPE: True  ; A3 contains http DOCTYPE: False
A3 len: 768  A2 len: 803
```

Both parsed dicts are the 4-read-only/1-read-write app-sandbox policy (identical). **All three
design claims are confirmed**: the two digests, raw-byte inequality, parsed equality, and the
structural serialization difference (codesign = single-line `https://` DOCTYPE; `plistlib` =
multi-line `http://` header). The design's structural-impossibility argument (§2.4 corroboration 2)
is therefore sound.

Corroborating provenance: `docs/gate0/macos-stage-b-c2-v2-receipt.md` records
`entitlement_inventory_digest = c6e5d058…` and the exact command
`codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app > .stage-b-build/StageBSandboxRunner.entitlements`.
The file now at that path is `3a2c93d0…` (renderer serialization) — i.e. D-1 (evidence-path
collision, §2.4) is empirically confirmed: the extraction evidence at that path was replaced by
renderer output.

### Check 2 — renderer determinism and input projection: CONFORMANT

```
$ python3 scripts/stage-b-discover-host.py --output disc_build_1.json --worktree "$PWD" --output-root "$PWD/.stage-b-build/output"
$ python3 scripts/stage-b-discover-host.py --output disc_build_2.json --worktree "$PWD" --output-root "$PWD/.stage-b-build/output"
1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f  disc_build_1.json
1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f  disc_build_2.json
$ <venv>/bin/python scripts/stage-b-render-entitlements.py --discovery disc_build_1.json --output render_r1.plist --output-root "$PWD/.stage-b-build/output"
$ <venv>/bin/python scripts/stage-b-render-entitlements.py --discovery disc_build_1.json --output render_r2.plist --output-root "$PWD/.stage-b-build/output"
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  render_r1.plist
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  render_r2.plist
```

* Two renders from one discovery input **byte-identical**. Discovery output byte-identical across
  repeated same-argv invocations.
* Fresh build-form render on this host today reproduces the shipped renderer output **byte-exactly**
  (`3a2c93d0…`). The render is genuinely reproducible from retained input bytes on the same host.
* Input projection is source-confirmed at `scripts/stage-b-render-entitlements.py:14–20`: `render()`
  consults only `discovery["roots"]{worktree, worktree_src, python, python_runtime, model, synthetic,
  ffmpeg, ffprobe}`, `discovery["tool_dependency_roots"]`, `discovery["python_dependency_roots"]`,
  and the output root (argument, else `roots.output`). `signing`, `tools`, `schema_version`,
  `status` are never read.
* `roots.model` is `None` in the full form and filtered at `:18` (`if x`), so the full form yields
  **8**, not 9, read-only entries — design §13 E-1 confirmed.

Entry-count verification (full-tool-argument form vs build-script form):

```
build form : 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1   read-only count = 4   read-write count = 1
full form  : 6de6d8dc44572b7ebe12df4314851d43662a8745907aa6b1dde294c9c2500089   read-only count = 8   read-write count = 1
```

`6de6d8dc…` reproduces the design's full-form digest exactly (§2.3). Build form's 4 entries =
`{worktree, worktree_src, mpg123, zstd}` — matching the design's "four read paths plus one write
root". `roots.ffmpeg`/`roots.ffprobe` collapse onto the same ffmpeg Cellar root (set semantics).

**Precision note (not a defect in the measured figures):** §2.3's enumeration of the read set omits
`roots.output`, which is read as the output-root fallback whenever `--output-root` is absent
(`stage-b-render-entitlements.py:24`). See Check 5 and NON-BLOCKING NC-1.

### Check 3 — §5.7 pre-sign binding (C7a): PARTIALLY_CONFORMANT

**The premise is confirmed from source.** `scripts/stage-b-build-app.sh`:

```
 7  DISCOVERY="${STAGE_B_DISCOVERY:-$BUILD_ROOT/host-discovery.json}"
 8  ENTITLEMENTS="${STAGE_B_ENTITLEMENTS:-$BUILD_ROOT/StageBSandboxRunner.entitlements}"
11  python3 "$ROOT/scripts/stage-b-discover-host.py" --output "$DISCOVERY" --worktree "$ROOT" --output-root …
12  python3 "$ROOT/scripts/stage-b-render-entitlements.py" --discovery "$DISCOVERY" --output "$ENTITLEMENTS" --output-root …
19  /usr/bin/codesign --force --sign "$IDENTITY" --entitlements "$ENTITLEMENTS" --identifier org.… "$APP"
```

Lines 11–12 unconditionally re-discover and re-render into the same paths, and `:19` signs the
result — all inside one shell invocation with **no interposable point between `:12` and `:19`**.
Freezing A2 alone therefore does not bind the signed bytes. Confirmed.

**Does C7a as specified close the gap?** Only partially. Three independent defects:

1. **C7a's execution point is self-contradictory and unrealizable on the unchanged build path.**
   §5.2's table places `C7a` *before* `C9` (the build), while §5.7 requires verification "after any
   build invocation and **before signing**". Signing happens *inside* the same
   `stage-b-build-app.sh` invocation at `:19`, so no Tier-0-compatible check can be both after `:12`
   and before `:19` while using that script. Tier 0 mandates "**New code: none**" (§7), so the
   design provides no mechanism for its own normative ordering. Either the check runs pre-build
   (it then cannot observe the `:12` re-render at all — signed bytes may differ while C7a stays
   silent) or post-invocation (then the bundle is already signed, contradicting "stop before
   signing"). This is the residual path the check asks about: **yes, one exists**, and it is the
   *ordinary* naive path, not an exotic one.

2. **C7a step 1 makes the governed build destroy the frozen evidence in place.** Setting
   `STAGE_B_ENTITLEMENTS` to A2's tracked path and `STAGE_B_DISCOVERY` to A1's tracked path makes
   `:11`/`:12` **write targets** of exactly those frozen files. Measured (temp copies only):

```
frozen manifest[A2] = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
case 1: same frozen output root (no drift):
  post sha256(A2) = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  -> C7a PASSES; bytes rewritten identically
case 2: drifted output root (proxy for any environment change):
  post sha256(A2) = 1cc5b3a1895e44d78863ad429c479ac2539cf8ec66b1e6d849dc716dcc2b9760  -> C7a MISMATCH; frozen A2 BYTES LOST (digest survives only in MANIFEST)
```

   On any divergence, A1's and A2's frozen bytes are replaced in the working tree. Per §5.2, the
   **only** commit step is `C12` ("one evidence-package commit") at the end of the flow, so A1/A2
   are *uncommitted* at `C9`. The design specifies **no restore step and no preservation copy**.
   This reproduces the exact class of loss (`BASELINE_ENTITLEMENT_RENDER_INPUTS_NOT_REPRODUCIBLE`)
   that the design exists to eliminate, and it contradicts §5.3's own principle: "*Frozen observation
   artifacts retain verbatim bytes*". The design *intends* the overwrite as its detection mechanism
   (§5.7: "a naive `stage-b-build-app.sh` invocation that re-renders into A2's path will be
   detected") without disclosing that detection costs the frozen bytes.

3. **C7a's comparison basis (`manifest[A2]`) has no immutability anchor.** By the design's own
   ordering, A2 does not exist until `C6` and `manifest[A2]` can only be recorded at/after `C7`, in
   the same unprotected generation-time flow, before `C9`. Nothing in §5.2/§5.3/§8 makes that entry
   immutable, and `A14` (*MANIFEST.sha256*) is itself only a file — there is no digest-of-manifest
   binding and no failure code for a manifest rewritten after the build. A generation-B actor who
   records/refreshes `manifest[A2]` from the post-build render satisfies C7a trivially. (This is the
   cheapest concrete route to a false label; see Check 9.)

Sub-spec pieces that are fine and were verified: the A2↔A3 relation is correctly stated as
*parsed equality, never raw-byte equality* (§5.4 step 8); C9's extraction on a path distinct from A2
addresses D-1; and the requirement that the *bundle's* inventory (not the renderer output) is the
C07 evidence is the correct OD-1(a) reading.

### Check 4 — `BASELINE_INPUT_EXISTS` honesty correction: CONFORMANT

Source: `scripts/stage-b-discover-host.py:126` →
`out=pathlib.Path(a.output); out.parent.mkdir(...); out.write_text(json.dumps(...))`;
`scripts/stage-b-render-entitlements.py:26` → `pathlib.Path(a.output).write_bytes(...)`. Neither uses
`open(..., "x")`, `O_EXCL`, or any exclusive mode — grep for `O_EXCL`/`noclobber` returns nothing.
Both truncate. Confirmed.

Shell-`set -C` scope, measured:

```
$ printf 'ORIGINAL-FROZEN-BYTES\n' > target.json
$ bash -c 'set -C; python3 -c "…write_text(\"CHILD-OVERWROTE\")" target.json'; echo "child exit=$?"
child exit=0
$ cat target.json
CHILD-OVERWROTE
$ bash -c 'set -C; echo "SHELL-OVERWROTE" > target.json'; echo "shell redirect exit=$?"
bash: line 1: target.json: cannot overwrite existing file
shell redirect exit=1
```

`set -C` blocks only the shell's own redirection; the child Python process's own write succeeds.
The write-up is accurate. Note additionally that `stage-b-build-app.sh:2` is
`set -euo pipefail` — **no `-C` at all** — so even the shell-redirect protection is absent from the
governed build path; the design's §5.7 wording ("Shell `set -C`/noclobber blocks only shell
redirection") is correct but slightly generous in implying it is present.

The re-scoping — **procedural at Tier 0** (new output path + `C3` re-verification + C7a post-write
check), **machine-enforced only at Tier 1** (`O_EXCL`) — is accurate and sufficient as a
disclosure. Tier 0 must indeed not be described as "no overwrite is impossible".

### Check 5 — §5.4 step-6 non-vacuity controls: PARTIALLY_CONFORMANT

Empirical field-level map (base = fresh full-tool-argument discovery; renderer invoked per field):

```
EFFECTIVE-CANDIDATE FIELDS (must DIVERGE from BASE)
  roots.worktree               -> DIVERGES
  roots.worktree_src           -> DIVERGES
  roots.python                 -> DIVERGES
  roots.python_runtime         -> DIVERGES
  roots.model                  -> DIVERGES   (with a non-colliding value)
  roots.synthetic              -> DIVERGES
  roots.ffmpeg                 -> DIVERGES
  roots.ffprobe                -> DIVERGES   (with a non-colliding value)
  tool_dependency_roots[0]     -> DIVERGES
  python_dependency_roots[+]   -> DIVERGES
  --output-root                -> DIVERGES
  roots.output (--output-root ABSENT)  -> DIVERGES
UNREAD-CANDIDATE FIELDS (must be IDENTICAL to BASE)
  signing.common_name / signing.sha1 / signing.status        -> IDENTICAL
  tools.ffmpeg.digest / .path / .requested / .status         -> IDENTICAL
  schema_version / status                                    -> IDENTICAL
  roots.output (--output-root PRESENT)                       -> IDENTICAL
  tool_dependency_roots reorder                              -> IDENTICAL  (sorted(set(...)))
```

Two methodological traps I had to correct, and which a future certifier will hit: mutating
`roots.model` to an already-present root, or `roots.ffprobe` to a value colliding with
`worktree_src`, yields `IDENTICAL` because the output is `sorted(set(...))` — a *false* "unread"
reading. Re-probed with non-colliding values, both diverge.

**Verdict on the design's chosen sets:** all four "must diverge" perturbations
(`roots.worktree`, a `tool_dependency_roots` entry, a `python_dependency_roots` entry,
`--output-root`) genuinely diverge; all four "must not diverge" perturbations
(`signing.common_name`, `tools.*.digest`, `schema_version`, `status`) genuinely do not. **No field
in either chosen set is misclassified.** `roots.model`/`roots.ffprobe` are effective and correctly
absent from the unread set.

**But the underlying classification in §2.3 is incomplete:** `roots.output` is an *effective* field
whenever `--output-root` is omitted — and §5.4 step 4 explicitly exercises that omission. §2.3 lists
only the eight `roots` names plus `tool_dependency_roots`/`python_dependency_roots`/"the
`--output-root` argument", so a future certifier building controls from §2.3 would classify
`roots.output` as unread and could fire `REPRODUCIBILITY_PROOF_VACUOUS` against a correct
implementation — the precise failure mode §5.4 step 6 says it is guarding against. The chosen
perturbation sets happen to avoid this, but the projection statement they rest on is wrong. See
NC-1.

### Check 6 — binding completeness: CONFORMANT

Mechanical extraction over the design document:

* Steps in §5.2: `C1 C2 C3 C4 C5 C6 C7 C7a C8 C9 C9a C9b C10 C11 C12` — **15 steps, every one
  carries at least one failure code** in its §5.2 row.
* Failure codes in §8: **25**, every one bound to a step or to a named sub-check:

```
BASELINE_INPUT_EXISTS->C2  CAPTURE_DIGEST_MISMATCH->C3  ENTITLEMENT_ALLOWLIST_VIOLATION->C9
ENTITLEMENT_POLICY_INVARIANT_VIOLATION->C9  EVIDENCE_NOT_RETAINED->C12
EVIDENCE_PACKAGE_IS_THE_CANDIDATE/PARENT_MISMATCH/TOUCHED_IMPLEMENTATION->C12
GENERATION_IDENTITY_ALREADY_EXISTS->C1  GENERATION_IDENTITY_COLLISION->C11
GENERATION_NAMESPACE_REUSE->C11  MANIFEST_INCOMPLETE->C2,C4  OUTPUT_ROOT_SOURCE_CONFLICT->C5
PINNED_ENTITLEMENT_ROOT_ABSENT->C9a  PROVENANCE_INCOMPLETE->C8  RENDER_DIGEST_MISMATCH->C7
RENDER_INPUT_NOT_FROZEN->C6  RENDER_NOT_BYTE_REPRODUCIBLE->C10  REPRODUCIBILITY_PROOF_VACUOUS->C10
SIGNING_ENTITLEMENTS_NOT_FROZEN->C7a  SIGNING_IDENTITY_DRIFT->C9,A9
TARGET_SAFETY_STATE_NOT_VALIDATED->C9b  C07_NOT_VERIFIER_DERIVED->V1  ENTITLEMENT_DIGEST_BINDING_MISMATCH->V1
BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA->V2
```

* No code appears in §5.2 without a §8 row. Five codes appear only in §8
  (`EVIDENCE_NOT_RETAINED`, `GENERATION_NAMESPACE_REUSE`, `C07_NOT_VERIFIER_DERIVED`,
  `ENTITLEMENT_DIGEST_BINDING_MISMATCH`, `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA`); of these,
  the last three are the V1/V2 strengthenings, which §8 correctly binds to V1/V2 rather than to a
  §5.2 step, and `GENERATION_NAMESPACE_REUSE` is introduced in §5.5 and bound to C11. The
  design's claim "every failure code … is bound to a step above, and every step above has at least
  one code" holds under the reading that V1/V2 are named checks, not §5.2 steps.
* Artifacts: the table defines `A1…A15` with no gaps. Every `A<n>` referenced anywhere in the
  document resolves to the table; **no artifact is referenced but absent from the set**.
  `A5` does record the effective input projection *plus* the exact discovery/rendering argv and the
  recorded `--output-root` with its source — which is what `C5` (`OUTPUT_ROOT_SOURCE_CONFLICT`) and
  §5.7 step 1 require. `A15` is the §5.6 permitted/forbidden key sets that `C9` validates against —
  the allowlist is a real artifact, not an implicit declaration. Both spot-checks pass.
* `A4, A8, A10, A11, A12, A14` are never re-referenced by ID outside §5.3, but each is described by
  content in §5.2/§5.4/§5.5; not a defect.

Two documentation asymmetries (NC-2, NC-3), neither a binding failure:
`EVIDENCE_NOT_RETAINED` is bound to `C12` in §8 but is absent from §5.2's `C12` inline code list;
and §5.7 step 4 calls the app digest "A3's signed-bundle `app_digest`", whereas the app digest is
`A13` (A3 is the entitlements extraction).

### Check 7 — Tier sufficiency (§7): PARTIALLY_CONFORMANT

Sound parts: Tier 0 genuinely suffices for **render and render-input byte-reproducibility** — the
renderer is a pure, deterministic function of retained bytes (Checks 1–2), and the design correctly
refuses environment normalization (§5.8) and correctly keeps `.stage-b-build/` as scratch (§5.3).
The `O_EXCL`/`V1` items are correctly assigned to Tier 1, and the cost disclosure ("new substantive
SHA + full re-certification") is honest.

Unsound part: the clause "**with C7a — to bind the signed bytes to that render**" is not supported by
the specified mechanism. As shown in Check 3, C7a (a) has no realizable pre-sign execution point on
the unchanged governed build path that Tier 0 ("new code: none") permits, (b) destroys the frozen
A1/A2 in place before they are committed, and (c) rests on an unanchored `manifest[A2]`. Tier 0 as
written therefore does **not** establish the signed-bytes binding it claims. The Tier table should
either move the pre-sign binding to Tier 1 (where a frozen-discovery passthrough / dedicated sign
step is already planned) or add a Tier-0 procedure that signs from an explicitly preserved copy.

### Check 8 — residual-risk honesty: PARTIALLY_CONFORMANT

R9, R10, R11 each verified against source and artifacts:

* **R9 (V1 has no host surface) — GENUINE, correctly scoped.** `scripts/verify-stage-b-sandbox.py:
  438–454` (`verify_v3_receipt`) returns `{"status":"NEEDS_WORK", "failure_code":
  "V3_CERTIFICATION_WALK_NOT_YET_WIRED", "promoting":False}`; the verifier `main()` CLI (`:530–539`)
  has `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`,
  `--target-safety-artifact`, `--now`, `--certification-surface` — **no app/bundle argument**; and a
  repo-wide grep shows `derive_stage_b_v3_verdict` (`macos_stage_b_verdict.py:1558`) is imported and
  called **only** by tests. The design's statement that generation B "must not be described as
  V1-protected" is exactly right.
* **R10 (measured bundle has no durable home) — GENUINE, correctly scoped.** `.stage-b-build/
  StageBSandboxRunner.app` exists only in untracked state (`.stage-b-build/` is untracked and not
  ignored); `A13` is a digest only; `docs/gate0/runs/` has never been tracked. The artifact V1 would
  measure has no tracked home, and the design correctly identifies the conflict with §5.1's own rule
  and routes it to OD-9.
* **R11 (C13's producer-authored block outside V1's scope) — GENUINE, correctly scoped.**
  `macos_stage_b_verdict.py:1066` reads `entitlements = receipt["entitlements"]` for the C13 closure;
  V1 as specified measures `codesign -d` for C07's inventory only. §6's corrected, narrower claim
  ("V1 removes the producer-authored path **for C07's entitlement evidence**") is the accurate one.

**Concealed / unregistered:** §9 does **not** register the residual that Check 3 identifies — the C7a
execution-point impossibility, the in-place destruction of uncommitted frozen A1/A2, and the
unanchored `manifest[A2]`. §14 records G-1 as "FIXED", so the document as a whole asserts a
closed binding that is not closed as specified. That omission is itself the honesty defect this
check looks for. A second unregistered item: §5.6's allowlist closes over **keys only**; it places no
constraint on the *values* of the two `absolute-path.*` arrays, so read-scope breadth still rests
solely on the renderer's shallow `FORBIDDEN` denylist (`stage-b-render-entitlements.py:6`, whose
`count("/")<=2` rule admits e.g. `/private`, `/Volumes`, `/Network`). §9 lists R4 (unversioned
Homebrew roots) and R5 (two entitlement shapes) but not this value-level breadth. See NC-4.

### Check 9 — evidence-chain soundness: NON_CONFORMANT

**Can a future actor, following this design, produce a generation labelled byte-reproducible
without it actually being so? Yes.** Cheapest concrete path:

1. Run discovery → capture A1 in the generation-scoped directory (C2–C4 as specified).
2. Render from A1 → call the result `A2_scratch`.
3. Run the build with `STAGE_B_ENTITLEMENTS` pointed at the tracked `A2` path (exactly C7a step 1).
   Lines `:11–:12` overwrite A1 and A2 with the environment-current render `A2_build`; `:19` signs
   `A2_build`.
4. Perform C7a step 2 as `sha256(A2) == manifest[A2]`, where `manifest[A2]` is taken from the
   post-build manifest (or refreshed then). It passes by construction.
5. Re-render for the §5.4 "proof". **§5.4 steps 3–5 state no equality obligation to A2**: step 3
   says only "Render #1 from the frozen discovery with the recorded `--output-root`"; steps 4 and 5
   likewise. The only explicit comparisons in §5.4 are step 6's *perturbed* inputs (which must differ
   from A2) and step 8's A2↔A3 relation. So `render(A1) != A2` can go unrecorded and unnoticed.
6. Publish: MANIFEST is internally consistent, C7a passed, the perturbation controls pass (effective
   perturbations differ from A2, unread perturbations match), parsed(A3)==parsed(A2), and C9's
   key-level allowlist is satisfied.

Result: a generation labelled byte-reproducible from A1 whose frozen render input does **not**
reproduce the signed render. The design's central predicate — *render from the frozen discovery is
byte-identical to A2* — is never explicitly required, and its binding (Check 3 item 3) is
un-anchored. Two one-line fixes close it: (a) state in §5.4 that renders #1/#2/#3 must each be
byte-identical to A2 or `RENDER_NOT_BYTE_REPRODUCIBLE` fires; (b) freeze `manifest[A2]` before the
build and bind it (e.g. digest the manifest into A12/`generation.json` and fail closed on
post-build manifest mutation). Note that `C9`'s allowlist does bound the *security* impact (no
entitlement-key widening), so the false label is confined to reproducibility, not to a wider sandbox
— but reproducibility is exactly what this lane certifies.

### Check 10 — test surface: CONFORMANT

```
$ cd /Users/yusuf/Repos/video-intelligence-pipeline-gate0
$ PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /Users/yusuf/Repos/video-intelligence-pipeline/.venv-gate0/bin/python -m pytest tests/gate0 -q
........................................................................ [  7%]
…
1028 passed, 2 deselected in 7.52s
$ … -m pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py tests/gate0/unit/test_macos_stage_b_v3_verdict.py -q
55 passed in 0.14s
```

**Exact count: `1028 passed, 2 deselected`, 0 failed.** This reproduces the design's §1 controller
test surface exactly, and the `55 passed` v3 falsifier+verdict slice recorded in §13 E-9. No
failure. (`.pytest_cache` pre-existed as untracked state; no tracked content was modified.)

---

## 4. BLOCKERS

**B-1 (reproducibility) — C7a does not close the signed-bytes binding as specified; its own
mechanism consumes the frozen evidence.**
Evidence: `stage-b-build-app.sh:7–8,11–12,19` (write targets and the single signing invocation, no
interposable point); measured in-place overwrite of A1/A2 with the frozen bytes lost on divergence;
`C7a` placed before `C9` in §5.2 while §5.7 requires it after the build; Tier 0 mandates no new code.
Consequences: (i) no Tier-0-compliant pre-sign execution point exists on the unchanged governed
build path, so "**stop before signing**" is unrealizable; (ii) on any divergence the frozen A1/A2
(uncommitted until `C12`) are destroyed in the working tree with no restore/preserve step, recursing
the class of failure the design exists to fix and contradicting §5.3's "retain verbatim bytes"; and
(iii) `manifest[A2]` has no immutability anchor before the build. Required resolution: specify a
pre-sign execution point that does not overwrite the frozen artifacts (a generation-scoped copy that
is signed and then compared, or the Tier-1 frozen-discovery passthrough/dedicated sign step), and
freeze + bind `manifest[A2]` before the build.

**B-2 (evidence chain) — the central reproducibility predicate is never stated.**
§5.4 steps 3–5 require renders #1/#2/#3 but state no obligation that any of them be byte-identical
to A2; only the *perturbed* inputs are compared to A2 (step 6). With B-1's unanchored manifest, a
generation can be labelled byte-reproducible while `render(A1) != A2` and the signed bytes are the
post-build render (full 6-step construction in Check 9). Required resolution: add explicit equality
obligations for renders #1–#3 against A2 with `RENDER_NOT_BYTE_REPRODUCIBLE` on any mismatch.

Both blockers are narrow specification/ordering defects, not structural redesigns, and neither
requires relaxing a security predicate.

---

## 5. NON-BLOCKING COMMENTS

* **NC-1 — `roots.output` missing from the input projection (§2.3).** `render()` falls back to
  `discovery["roots"]["output"]` when `--output-root` is absent (`:24`), and §5.4 step 4
  deliberately omits `--output-root`. Measured: `roots.output` DIVERGES with the argument absent,
  IDENTICAL with it present. §2.3 should list it (conditionally effective) so control sets built from
  the projection do not misclassify it.
* **NC-2 — §5.7 step 4 mislabels the app digest.** "A3's signed-bundle `app_digest`" should read
  "A13's signed-bundle `app_digest`" (A3 is the entitlements extraction). Cosmetic but this is the
  binding sentence.
* **NC-3 — `EVIDENCE_NOT_RETAINED` bound in §8 to `C12` but absent from §5.2's `C12` row.** §5.2's
  `C12` lists only the three `EVIDENCE_PACKAGE_*` codes. Harmless asymmetry in an otherwise complete
  binding table.
* **NC-4 — §5.6's allowlist is key-level only; value-level read-scope breadth is unguarded and
  unregistered in §9.** A `roots.*`/`*_dependency_roots` value inside the permitted read-only key can
  be arbitrarily broad (the renderer's `FORBIDDEN` set plus `count("/")<=2` is a shallow denylist).
  §5.6 makes no value-level claim, so nothing is contradicted, but §9 should register that C9's new
  allowlist does not constrain path breadth.
* **NC-5 — `C9a` ordering.** The table places `C9a` (validate every pinned/discovered root exists)
  *after* `C6`/`C9`. Because the renderer's `resolve()` is non-strict, an absent root renders as if
  present; the check therefore fires only after a render and a signature have been produced. Moving
  it before `C6` preserves the same fail-closed property and avoids wasted, misleading artifacts.
* **NC-6 — `set -C` is not present in the governed build path at all** (`stage-b-build-app.sh:2` is
  `set -euo pipefail`). §5.7's measured statement about `set -C` is correct; the memo only notes that
  even that partial shell-level protection is absent from the script.

---

## 6. `NOT_OBSERVED` items

* Effective reasoning level — `NOT_OBSERVED_VIA_RUNTIME_SURFACE` (model was observed as
  `deepseek-flash`; no reasoning/effort key is exposed).
* The historical (baseline-producing) `host-discovery.json`, its invocation, and the historical
  Cellar versions at baseline time — not retained anywhere observable (design §11; not re-searched).
* The original command that produced `c6e5d058…`, and the baseline plist bytes — only the digest is
  recorded; I did not attempt reconstruction beyond the measured `codesign` extraction.
* Whether any additional copy of the pre-rebuild discovery exists outside the two searched repo
  roots.
* `codesign`/`swift build` internal network behaviour — not observed (network monitoring prohibited).
* Independent host/operator reproduction (R3) — single-host only.
* Whether V1 can be authorized at the target-safety-validator layer without a broader predicate
  reading (OD-8) — an owner decision, not observable.
* Whether the signed bundle can be given a durable tracked home (OD-9) — owner decision.
* Generation B in its entirety: it does not exist; this memo certifies the **design's sufficiency**,
  not any executed generation.

---

## 7. Commands run (evidence index)

All commands were read-only or wrote only inside `$(mktemp -d)` directories, which were removed and
verified absent. No live Stage-B probe, no hostname attempt, no network/provider/cloud activity, no
model download, no dependency install, no entitlement/signing change, no MPS/CUDA, no protected
media, no destructive git operation. No repository file, `.stage-b-build/` artifact, or tracked
content was modified.

| # | Command (abridged) | Purpose | Result |
|---|---|---|---|
| 1 | `git rev-parse HEAD` / `branch --show-current` / `status --porcelain` (worktree) | Preflight | PASS |
| 2 | `codesign -d --entitlements :- …StageBSandboxRunner.app \| shasum -a 256` | Check 1 | `c6e5d058…` |
| 3 | `shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements` | Check 1 | `3a2c93d0…` (803 B) |
| 4 | `plistlib.loads` compare of A2 vs A3 in `mktemp -d` | Check 1 | parsed equal, raw differ |
| 5 | `stage-b-discover-host.py` ×2 (same argv) | Check 2 | identical `1f2bb470…` |
| 6 | `stage-b-render-entitlements.py` ×2 (same discovery) | Check 2 | identical `3a2c93d0…` |
| 7 | full-tool-argument discovery + render | Check 2 | `6de6d8dc…`, 8 read-only entries |
| 8 | build-form discovery + render | Check 2 | `3a2c93d0…`, 4 read-only entries |
| 9 | read `stage-b-render-entitlements.py`, `stage-b-discover-host.py`, `stage-b-build-app.sh` | Checks 2–4 | projection + write targets confirmed |
| 10 | `grep O_EXCL\|write_text\|write_bytes\|set -C` over the three scripts | Check 4 | no exclusive writes; `set -euo pipefail` |
| 11 | `set -C` child-write vs shell-redirect experiment in `mktemp -d` | Check 4 | child overwrote (exit 0); shell blocked (exit 1) |
| 12 | per-field perturbation harness (20 field probes, 2 rounds) | Check 5 | effective/unread sets confirmed; `roots.output` conditional |
| 13 | design-document extraction of steps / §8 codes / A-table | Check 6 | 15 steps, 25 codes, all bound; A1–A15 complete |
| 14 | `sed`/`grep` on `verify-stage-b-sandbox.py`, `target-safety-validate.py`, `macos_stage_b_target_safety.py`, `macos_stage_b_verdict.py` | Checks 6–8 | R9/R10/R11 and D-2/denylist claims confirmed |
| 15 | `grep -rn derive_stage_b_v3_verdict` (src, scripts, tests) | Check 8 | production callers: none |
| 16 | build-script lines 11–12 re-run with `STAGE_B_*` pointed at frozen copies, in `mktemp -d` | Check 3 | frozen A1/A2 overwritten in place; C7a mismatch on divergence |
| 17 | same-root vs drifted-root render comparison | Check 3 | no-drift reproduces `3a2c93d0…`; drift loses frozen bytes |
| 18 | `git check-ignore -v` / `git ls-files docs/gate0/runs` / `git status` | Check 8 + non-modification | `.stage-b-build/` untracked, not ignored; no tracked change |
| 19 | `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src …/python -m pytest tests/gate0 -q` | Check 10 | `1028 passed, 2 deselected` |
| 20 | same for `test_macos_stage_b_v3_falsifiers.py test_macos_stage_b_v3_verdict.py` | Check 10 | `55 passed` |
| 21 | `env` / DSH session-record grep | model/reasoning | model `deepseek-flash`; reasoning not exposed |

---

## 8. Final verdict

**NOT_CERTIFIED.**

The design's *measurements* are honest and independently reproduced: the decisive identity pair
(`c6e5d058…` vs `3a2c93d0…`), their parsed-equality/raw-inequality relation, the structural
serialization argument, renderer/determinism, the 8-vs-4 projection, the `O_EXCL`/`set -C`
correction, the perturbation control sets, the failure-code binding table, the A1–A15 artifact set,
and R9/R10/R11 are all as stated. Tier 0 genuinely makes the render and the render input
byte-reproducible, and the test surface is green.

The design is not yet sufficient on the one property this lane certifies: **the signed bytes are not
bound to the frozen render as specified (B-1), and the central reproducibility predicate is never
stated (B-2)**, so a generation can be labelled byte-reproducible without `render(A1) == A2` and
without the signed entitlements being the frozen render. Both blockers are narrow specification and
ordering defects with small, non-weakening fixes; the certification would convert to
`CERTIFIED_WITH_COMMENTS` once (a) C7a names a pre-sign execution point that preserves the frozen
A1/A2 and is compatible with whatever tier is authorized, (b) `manifest[A2]` is frozen and bound
before the build, and (c) §5.4 states the render#1/#2/#3 byte-equality-to-A2 obligations. The
non-blocking comments (NC-1…NC-6) should be folded in at the same time.

**Verdict: `NOT_CERTIFIED`**
