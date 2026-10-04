# LANE-C — Retention / Repository Fit

**Run:** `run-20260920-gate0-build-output-identity-architecture-review`
**Lane:** `LANE-C-retention-repository-fit`
**Task:** Decide which of Options A / B / C is **repository-policy-viable** for giving the `N4`
signed application bundle an identity-bearing home, with measured evidence. Not the final
architecture recommendation — the coordinator owns that.
**Write mode:** `REVIEW_ONLY`
**Branch:** `agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-C-retention-repository-fit`
**Base SHA:** `59b8bfaeeab9aa74763543755c38ca4384102687`

---

## 0. Preflight tuple (verbatim)

```
repository_root = /Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path   = /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-C
branch          = agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-C-retention-repository-fit
base_sha        = 59b8bfaeeab9aa74763543755c38ca4384102687
write_mode      = REVIEW_ONLY
allowed_write_paths = /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-C/docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-C-retention-repository-fit.md
```

**Preflight command and observed output** — `MEASURED`:

```
$ git rev-parse HEAD
59b8bfaeeab9aa74763543755c38ca4384102687
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-C-retention-repository-fit
$ pwd
/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-C
```

`observed head_sha == base_sha` → **preflight PASS**. All repository reads were performed with the
absolute canonical path `/Users/yusuf/Repos/video-intelligence-pipeline-gate0`; the canonical
worktree was never written. All `.stage-b-build/` reads were read-only (`find`, `stat`, `du`,
`shasum`, `grep`, `gzip -c` to a pipe, `tar -cf -/-czf -` to a pipe). **No scratch or temporary file
was created anywhere**: every size measurement that would normally need an archive was taken by
piping the archive to `wc -c`, so no byte was written to disk.

## 1. Model / reasoning declaration

- **Intended** (per spawn contract): provider `deepseek-official`, model `deepseek-flash`,
  reasoning `high`.
- **Effective — config-supported evidence** (`MEASURED`):

  ```
  $ cat ~/.dsh/settings.yaml
  ...
  agent-default-model:
    provider: deepseek-official
    model: deepseek-flash
    reasoningEffort: high
  ```

- **Runtime identity line: `NOT_OBSERVED`.** No harness runtime identity line naming
  provider/model/reasoning was exposed in this session's context. The observable `DSH_*` environment
  variables are `DSH_HOME`, `DSH_SESSION_ID`, `DSH_SHELL`, `DSH_WEB_URL` — none of which name a
  provider, model, or reasoning effort.
- **Honest statement:** effective model/reasoning is **verified from supported runtime config
  (`~/.dsh/settings.yaml`, which declares `agent-default-model` at `deepseek-flash` / `high`)**, and
  is **not** independently attested by a runtime identity line. I therefore report
  `VERIFIED EFFECTIVE (config-backed): deepseek-flash / high`, with the runtime-attestation gap
  recorded as `NOT_OBSERVED`. The work ran at `high`; it did not require reasoning harder than
  `high`, so **no `ESCALATION_REQUIRED`**.

*Evidence-class note:* this lane contract mandates the labels `MEASURED`, `EDITORIAL_INFERENCE`,
`NOT_OBSERVED`. AGENTS.md rule 6 separately holds that `NOT_OBSERVED` is an availability/status
condition rather than an evidence class. Both are honoured here: `MEASURED` marks command-backed
fact; `EDITORIAL_INFERENCE` marks reasoning; `NOT_OBSERVED` marks absence of availability.

## 2. Assigned read scope, and what was actually inspected

**Instruction file read verbatim:** `.gitignore` (full, 47 lines).

**Inspected** (`MEASURED` — each read with `read`/`grep`/`sed`/`git`):

| Path | What was used |
|---|---|
| `AGENTS.md` | rules 9, 10, 19 read verbatim (plus rules 21–43 for lane/model policy) |
| `.gitignore` | verbatim |
| `docs/agent-runs/README.md` | verbatim |
| `docs/gate0/**` (11 tracked files, 47,583 B) | sizes; receipt contents; target-safety JSON parsed |
| `docs/gate0/runs/**` | enumerated; `git ls-files`; `git check-ignore`; sizes |
| `docs/gates/gate0/COORDINATOR_STATE.md` | retention/state conventions (read-only, unmodified) |
| `docs/audits/2026-09-19-…-reproducibility-recovery-design.md` | `OD-9` block `:1197–1211` verbatim; `R10` `:1031`; `:658–670` |
| `docs/audits/2026-09-20-…-architecture-reset-review.md` | `§8.4` `:514–534`, `§8.5` `:536–557`, `§9` `:569–614` |
| `docs/superpowers/specs/2026-09-20-…-evidence-dag-design.md` (774 lines) | `§7.2` `:323–335`, `§7.3` `:336–339`, `§7.4` `:341–359`, `§10.1–10.4` `:515–578`, `§6` predicates `P7/P8/P9/P18`, `§11` code table, `§13` `V-12`/`V-13`, `§14.2` `:741–752` |
| `.stage-b-build/**` (canonical worktree, READ-ONLY) | measured: bundle bytes, member count, modes, hashes, identity strings, archive sizes |
| `macos/stage_b/Info.plist` | verbatim; byte-compared to bundle member |
| `scripts/stage-b-build-app.sh` | verbatim |

**Not inspected (out of scope / not needed):** the C² spec; the frozen rev-9 plan; runtime code beyond
the two named files; `docs/INDEX.md` (no architecture decision is taken in this lane — none is
authorized).

---

## C1. Measured size of the signed bundle, and of the largest tracked artifacts

### C1.1 Bundle — `MEASURED`

```
$ find .stage-b-build/StageBSandboxRunner.app -type f -exec wc -c {} + | tail -5
    2200 .../Contents/_CodeSignature/CodeResources
  279856 .../Contents/MacOS/StageBSandboxRunner
     514 .../Contents/Info.plist
  282570 total

$ find .stage-b-build/StageBSandboxRunner.app -type f | wc -l
       3
$ find .stage-b-build/StageBSandboxRunner.app -type d | wc -l
       4
$ du -sk .stage-b-build/StageBSandboxRunner.app
284	.stage-b-build/StageBSandboxRunner.app
```

| Quantity | Value |
|---|---|
| **Total bytes (sum of member file bytes)** | **282,570 B** (275.95 KiB; 282.57 KB) |
| **Executable bytes** (`Contents/MacOS/StageBSandboxRunner`) | **279,856 B** (99.04 % of the bundle) |
| **Member count — files** | **3** |
| **Member count — directories** | **4** |
| **Total entries** | **7** |
| On-disk `du -sk` | 284 KiB |
| `Info.plist` | 514 B |
| `_CodeSignature/CodeResources` | 2,200 B |
| Whole `.stage-b-build/` directory | `du -sh` → 304K (8 files; includes entitlements, discovery, codesign dumps, run config) |

Per-file SHA-256 and Git-native blob identity (`MEASURED`):

```
$ shasum -a 256 <each>
514     eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318  Contents/Info.plist
279856  fa016551103e239a5335d8cf45e62f9b558d2b11d3a83ad2c423a1df9a6e63ef  Contents/MacOS/StageBSandboxRunner
2200    6686de10a28a2fe11b36cbb86dcbacc827cfc4ea116b4dabf1845e5aee629e9b  Contents/_CodeSignature/CodeResources

$ git hash-object <each>            # read-only, no -w
blob 3a5de2720ffe8e9cb302a4d14bbc4b728af1c3cf  -rw-r--r--  Contents/Info.plist
blob b6ca8681cd54572de69f2be6f2b37660e3835326  -rwxr-xr-x  Contents/MacOS/StageBSandboxRunner
blob d5d0fd744123ce3cb54eeee80d01fca7838a081b  -rw-r--r--  Contents/_CodeSignature/CodeResources
```

Note the coordinator's `~284 KB` figure is the `du -sk` value (284 KiB); the exact byte sum is
**282,570 B**. Both are correct readings of different quantities; neither is wrong.

### C1.2 Largest tracked artifacts — `MEASURED`

```
$ git ls-files | while read f; do echo "$(stat -f '%z' "$f")  $f"; done | sort -rn | head -5
162597  docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md
143666  docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
125211  docs/agent-runs/run-20260920-…-architecture-reset/lanes/LANE-F-findings-matrix.md
119213  docs/superpowers/specs/2026-09-13-…-hostname-resolver-evidence-design.md
115185  docs/agent-runs/run-20260920-…-architecture-reset/lanes/LANE-D-security-adversarial.md
```

- Largest tracked artifact today: **162,597 B** — a UTF-8 Markdown audit document. `file -b` on the
  top 8 returns `Unicode text, UTF-8 text` for every one.
- Largest tracked `docs/gate0/**` artifact: **19,301 B**
  (`docs/gate0/macos-stage-b-c2-v2-receipt.md`); total tracked `docs/gate0/**` = **47,583 B across 11 files**.

**Consequence (`MEASURED` → `EDITORIAL_INFERENCE`):** the raw bundle (282,570 B) would be
**1.74× larger than the largest tracked artifact in the repository**, and — critically — a scan of all
666 tracked files for non-text content returns **only four 1-byte `.gitkeep` placeholders**. The
repository currently contains **no tracked binary of any kind**. Option A would introduce the first.

*Command for that claim* (`MEASURED`):

```
$ git ls-files | while read f; do t=$(file -b "$f"); case "$t" in
    *text*|*UTF-8*|*JSON*|*XML*|*empty*) ;; *) echo "$f";; esac; done
docs/architecture/.gitkeep
docs/benchmarks/.gitkeep
docs/decisions/.gitkeep
docs/research/.gitkeep
```

---

## C2. Repository size and projected growth

### C2.1 Measured repository size — `MEASURED`

```
$ git count-objects -vH
count: 152
size: 1.04 MiB
in-pack: 13152
packs: 4
size-pack: 9.31 MiB
prune-packable: 0
garbage: 1
size-garbage: 64 bytes

$ git ls-files -z | xargs -0 stat -f '%z' | awk '{s+=$1;n++} END {print n, s}'
666 tracked_files  total_bytes=7565418   → 7.21 MiB (7388.1 KiB)
```

| Quantity | Value |
|---|---|
| Pack size | **9.31 MiB** (4 packs, 13,152 in-pack objects) |
| Loose objects | 152 (1.04 MiB) |
| **Total tracked bytes** | **7,565,418 B = 7.21 MiB across 666 files** |
| Mean tracked file | 11,360 B |

The tracked working set (7.21 MiB) and the pack (9.31 MiB) are the same order, confirming this is a
**small, text-dominated documentation repository**. There is no headroom being consumed by large
assets today.

### C2.2 Per-generation cost of Option A — `MEASURED` inputs, arithmetic `MEASURED`

Git stores blob content **zlib-deflated**, so the committed cost is *not* the 282,570 B raw figure.
Measured per-member deflated sizes (`gzip -c` piped to `wc -c`, which is the same deflate family Git
uses; the exact Git repack figure can differ slightly by level and by delta compression, so this is
labelled a **proxy**):

```
$ for f in $(find . -type f); do gzip -c "$f" | wc -c; done
319       Contents/Info.plist
72546     Contents/MacOS/StageBSandboxRunner
535       Contents/_CodeSignature/CodeResources
total_gz_bytes = 73400 B  (71.7 KiB)
```

Archive-container measurements (all by pipe, **no file written**):

```
$ (cd .stage-b-build && tar -czf - StageBSandboxRunner.app | wc -c)
81920
$ (cd .stage-b-build && tar -cf - StageBSandboxRunner.app | wc -c)
296960
```

| Option A container | Bytes/generation | Ratio to raw |
|---|---|---|
| Raw bundle tree in Git (3 blobs + 4 trees) | **≈73,400** (71.7 KiB) | 0.260 |
| Single deterministic `tar.gz` blob in Git | **≈81,920** (80.0 KiB) | 0.290 |

Projected growth against the measured 7,565,418 B tracked base (`MEASURED` arithmetic):

| Generations | Raw tree (+71.7 KiB/gen) | Single tar.gz (+80.0 KiB/gen) |
|---|---|---|
| 1 | +0.97 % of tracked bytes | +1.08 % |
| 5 | +4.85 % | +5.41 % |
| 10 | +9.70 % | +10.83 % |
| 25 | +24.3 % | +27.1 % |
| 50 | +48.5 % | +54.1 % |

### C2.3 Does this violate AGENTS.md rule 19 or rule 9?

> **Rule 19 (`MEASURED`, verbatim):** "Keep the workspace compact enough for limited-duration review.
> Prefer omission with an explicit note over indiscriminate copying."

**`EDITORIAL_INFERENCE` — rule 19 is NOT violated by the byte count, and rule 19 is NOT the binding
constraint on Option A.** The reasoning is deliberately separated from the conclusion:

1. **Bytes alone are affordable.** +71.7 KiB/generation is +0.97 % of tracked bytes. Even 10
   generations is under +10 %. A reviewer's clone grows by well under 1 MiB. On size grounds
   Option A is *practical* — quantitatively, this is a small repository and the bundle is small.
2. **Rule 19's operative clause is "prefer omission with an explicit note over indiscriminate
   copying."** A build product that is fully regenerable from 10 tracked source files
   (`macos/stage_b/`: `Package.swift`, 5 `Sources/*.swift`, 3 `Tests/*.swift`, `Info.plist`) is the
   paradigm case of something rule 19 prefers to *omit with a note*. Committing it is defensible only
   because "regenerable" is not the same as "byte-identical-regenerable" — which is exactly the
   `R7`/byte-invariance question, not a size question.
3. **The real cost is object-count and permanence, not bytes.** Each generation adds ~7 new immutable
   objects (3 blobs + 4 trees) or 1 tar blob, forever, with no dedup across generations (the
   executable changes on every re-sign). Fifty generations is ~350 permanent objects holding ~3.6 MiB
   of never-referenced-again build output in a repo whose entire tracked corpus is 7.2 MiB.

**Verdict on rule 19 for Option A: comfortable, but only on size. Rule 19 does not block Option A.**
The blocking constraint is elsewhere (see C7, C9).

> **Rule 9 (`MEASURED`, verbatim):** "Never commit API keys, credentials, model weights, large media,
> caches, or vector stores. Keep `.env.local` local and use `.env.example` placeholders."

See C7 for the rule 9 analysis; it is satisfied.

---

## C3. Does a local CAS (Option B) recreate the old retention defect?

**Yes — decisively, and the repository already contains the measured precedent of exactly this
failure.**

### C3.1 Can repository evidence independently resolve a machine-local path?

**No.** `MEASURED` — the repository already contains a tracked artifact that does precisely this and
has already rotted:

```
$ python3 -c "...parse docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json..."
check C07_entitlement_inventory:
  recorded observation: SANDBOX_ASSERTED_NO_NETWORK_ENTITLEMENT
  recorded source     : /Users/yusuf/Repos/video-intelligence-pipeline-gate0/.stage-b-build/StageBSandboxRunner.entitlements

$ shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1

$ git ls-files --error-unmatch .stage-b-build/StageBSandboxRunner.entitlements
error: pathspec '.stage-b-build/StageBSandboxRunner.entitlements' did not match any file(s) known to git
exit=1
```

This **independently reproduces** the reset review's `§8.4` `LD-6` finding: a *tracked* artifact
records an absolute machine-local path to an *untracked* file as its `C07` evidence `source`, and the
recorded `entitlement_inventory_digest` (`c6e5d058…`) no longer matches the bytes at that path today
(`3a2c93d0…`). The path is not merely unresolvable on a fresh clone — **it is already unresolvable on
the machine that created it**, and no predicate in the repository detects this. This is the "old
retention defect" in its purest measured form: *a digest whose home is a non-repository path*.

### C3.2 What happens on a fresh clone / different machine / after `git clean` / after rebuild?

`EDITORIAL_INFERENCE`, grounded in the `MEASURED` facts above:

| Event | Option B (local CAS outside tracked Git) outcome |
|---|---|
| **Fresh clone** | The CAS object is absent. Every package record that names a CAS key resolves to nothing. The evidence is unreproducible by any reader — including the owner. |
| **Different machine** | Same, plus the CAS root path itself does not exist. Cross-machine audit is impossible without out-of-band transfer, which is not repository evidence. |
| **`git clean -xdf`** | Repository-integrity tooling treats the CAS root as untracked build scratch. It is deleted, and with it the only copy of the signed bytes. **`git clean` is the canonical "make the repo pristine" operation; a retention mechanism that a pristine-repo operation destroys is not durable retention.** |
| **Machine rebuild / disk loss / OS upgrade** | Total loss. There is no second copy anywhere. Option B's durability is strictly that of one local disk outside version control — i.e. strictly *weaker* than the `.stage-b-build/` scratch it is meant to improve on, because scratch is at least re-creatable from the build script. |
| **`S13` commit created elsewhere** | The package references a CAS key that existed only on the producer's machine; the verifier can read the *string* but not the *object*. |

The decisive asymmetry: **`.stage-b-build/` is regenerable scratch; a CAS object is not regenerable
unless it is byte-identical-regenerable, and byte-identical regenerability is precisely what `R7`/
`OD-9`/`B1` leave `NOT_OBSERVED`.** Option B therefore converts a *locally regenerable* absence into
an *unrecoverable* absence.

### C3.3 Exact spec rules Option B would violate

1. **`P11` — Reference closure and resolution** (`MEASURED`, spec `:288`): *"Every reference any
   artifact declares resolves either to a path in `S13`'s tree, or to an external owner artifact
   (`S5`/`S6`) at the authority reference whose repository identity independently resolves…**No
   reference may resolve to an untracked path, scratch, or a non-`ALLOW` ruling**"* (failure code
   `EVIDENCE_REFERENCE_UNRESOLVED`, `:616`). A CAS key is an untracked path by definition. Option B's
   central reference is unresolvable **by construction** under `P11`. `P11` has exactly two arms;
   a CAS is in neither.
2. **`§7.4` two-branch retention rule** (`MEASURED`, spec `:352–358`): *"Every digest recorded in this
   generation's own artifacts (`S8`…`S12`) must resolve to a retained home, by **one of exactly two**
   branches: **(a)** the artifact is a path **present in `S13`'s tree**; or **(b)** it is a tracked
   repository path that **already existed at `S7`**. … `.stage-b-build/`, the ephemeral scratch
   directory, and the build-products directory are **never an acceptable home**."* A CAS is not
   branch (a) and not branch (b). It is a third branch, and the rule admits **exactly two**. Failure
   code `EVIDENCE_NOT_RETAINED` (`:615`).
3. **`I-9` — Evidence minimization** (`MEASURED`, spec `:261`, `§10.1` `:517–526`): a field may enter
   tracked evidence only if consumed by a governing predicate, the render/build/sign boundary,
   required to reproduce a governed output, or required for provenance under frozen authority. A CAS
   *key* is arguably admissible under ground 4 **provided it resolves** — but it does not resolve, so
   it degenerates into a dangling reference, which is ground-1-vacuous. `I-9` is therefore not the
   primary violation; `P11` and `§7.4` are.
4. **`§13` verification rows**: row 5 ("every declared `*_ref` in a fixture package resolves per
   `P11`") and row 7 ("Package-retention checks … every digest resolves") both fail mechanically on
   any fixture with a CAS reference. `V-16` ("External references … independently re-resolvable")
   also fails: the CAS arm is not one of `P11`'s declared external owner artifacts `S5`/`S6`.

### C3.4 Is Option B acceptable before Gate-2 persistence mechanisms exist?

**No — `NOT VIABLE` before Gate-2.** Two independent reasons:

- **Repository-policy reason (this lane):** it violates `P11` and `§7.4` as written, and those rules
  are the *whole* mechanism by which the new architecture avoids the defect class that produced
  `MC-1`…`MC-5`. Option B re-opens the exact hole the reset review was convened to close.
- **Durability reason:** a machine-local store is destroyed by `git clean`, absent on clone, and
  single-copy. Until a Gate-2 durable persistence mechanism exists *and is itself repository-evidence
  resolvable*, Option B provides no independent resolvability and less recoverability than the scratch
  it replaces.

### C3.5 What Option B would need to become acceptable

`EDITORIAL_INFERENCE` — all of the following, jointly:

1. **A resolvable repository-side index.** The CAS key alone is insufficient. The package must also
   carry a retained, tracked, byte-exact **manifest** (deterministic file list + per-file digests +
   modes) — which converges Option B *into* Option C as its reference-closure arm. A bare CAS pointer
   is never enough.
2. **A declared, tested retention policy with a named custodian and a durability claim stronger than
   the local disk** (replica count, medium, integrity check schedule), plus the honest statement that
   the claim is unverifiable from repository evidence.
3. **A `P11`/`§7.4` amendment that adds a third, explicitly named branch** with its own failure code,
   plus a mechanically checkable "CAS-resolvable" predicate. Under the current text this is a
   **spec amendment, not a design choice** — and `§15` forbids adding a node or failure code "without
   naming what it replaces."
4. **An explicit owner ruling** because it changes the meaning of "retained home" — i.e. it is
   `OD-9`-adjacent and would need its own `OD-*` entry.

Absent all four, Option B is not merely inferior — it is **non-conforming**.

**Verdict: Option B — `NOT VIABLE` before Gate-2 (policy). `VIABLE-WITH-CONDITIONS` only after a
spec amendment adds a third retention branch AND a durable, independently-resolvable index exists.**

---

## C4. Is a tracked manifest alone (Option C) "enough"?

### C4.1 What it CAN prove

`EDITORIAL_INFERENCE` grounded in the `MEASURED` bundle structure (3 files, 4 dirs, 2 modes,
SHA-256 per file, Git blob ids per file):

A tracked manifest containing the deterministic file list, relative paths, per-file digests, modes,
executable identity and signature-relevant identity **proves exactly one thing**:

> **"The bytes that were measured at manifest-creation time are the bytes described by this manifest."**

That is: the manifest is a *tamper-evident commitment* to a byte-set. Any later re-measurement of a
bundle — wherever it came from — can be compared against it, and a mismatch is detectable. It also
satisfies `P11` branch (a) and `§7.4` branch (a) perfectly: the manifest is a path in `S13`'s tree,
it is a digest home that resolves, and it is privacy-safe by construction.

### C4.2 What it CANNOT prove

> **"That the measured bytes are the bytes `N4` produced."**

The manifest is authored **after `N4` completes**, from whatever is at the path at that moment. It
proves nothing about the provenance of the object it measured. Concretely, the **swap window**:

```
N4 completes ──────────────────────────────► manifest measurement (N5)
      │                                                    │
      │   SWAP WINDOW: any process with write access to     │
      │   the build/output directory may replace the        │
      │   bundle, or the directory itself, with any other   │
      │   signed bundle — including one signed by the same  │
      │   identity in an earlier generation.                │
      ▼                                                    ▼
   bundle B1 (from N4)                     manifest commits to bytes of B2
```

Within that window, a manifest-only design is **provably blind**: the manifest will faithfully,
correctly and verifiably describe an artifact `N4` did not produce, and every predicate `P9`, `P8`,
`P18` will pass. `P9`'s own text (`MEASURED`, spec `:286`) anticipates exactly this failure mode —
*"A producer-authored boolean, path, or inventory is never sufficient"* — and names *"bundle swap
(A-5)"* as its guard target. A post-hoc manifest is a **verifier-authored inventory of an unbound
object**: it upgrades authorship from producer to verifier but leaves the *binding to `N4`* absent.

**The gap is structural, not evidentiary.** No amount of manifest detail (more fields, finer modes,
xattrs, signature-relevant identity) closes it, because the missing fact is a *causal* fact — "these
bytes came out of that stage" — and a manifest is a *descriptive* artifact. Only (i) retaining the
bytes durably so the `N4`→`N5` identity is re-measurable, or (ii) capturing the bytes at the boundary
into a destination the producer cannot subsequently write, closes it. Option C does neither.

### C4.3 The precise residual

Option C reduces the risk from *"permanently unverifiable"* to *"verifiable except for one bounded
window."* That is a **genuine and substantial improvement** over today (where `A13` is a digest with
no manifest at all), and it is **strictly better than Option B** (which is unresolvable outright).
But it does **not** discharge `P9`, and it cannot be represented as doing so. Stated honestly, Option C
is the **necessary reference-closure half of every other option** — not a standalone answer.

**Verdict: Option C — `VIABLE-WITH-CONDITIONS`. Viable as the mandatory retained, resolvable
reference-closure surface for whichever byte-retention option is chosen, and as a genuine partial
mitigation; NOT sufficient alone to discharge `P9`, because the `N4`→manifest swap window is
unclosable by description.**

---

## C5. `OD-9` quoted verbatim, and its authority

### C5.1 Verbatim quote

`MEASURED` — `docs/audits/2026-09-19-gate0-stage-b-c2-v3-reproducibility-recovery-design.md`
lines 1197–1211 (reproduced exactly, including the `Type` and `Recommend` lines):

```
### OD-9 — Is the signed bundle retained as tracked evidence?

- **Type:** Yes/No. **Recommend: YES (a governed, minimal form).**
- **Question:** may generation B retain the signed bundle — or, minimally, its signed entitlements
  plus the signature/designated-requirement record — as a **tracked** artifact, so that the artifact
  V1 measures has a durable home?
- **Why it is required:** §5.1's own rule forbids citing an artifact whose only home is untracked
  scratch, yet the measured bundle currently lives only in `.stage-b-build/`, and A13 records only
  its digest (certified finding, §9 R10). Without this decision, V1 cannot be made durable even
  after it is implemented.
- **Note:** the bundle contains a compiled binary (~280 KB) produced by this repository, not
  third-party content or media. Retaining it raises no AGENTS.md §9 (credentials/weights/media)
  concern, but it is a new tracked binary and therefore an explicit owner choice.
- **Does not authorize:** committing any third-party binary, model weight, media file, credential or
  key.
```

The companion residual `R10` (`MEASURED`, same file, `:1031`):

```
| **R10** | **The measured bundle has no durable home.** A13 is a digest only, and §5.3 keeps
`.stage-b-build/` as scratch, so the artifact V1 would measure is not itself retained — which
conflicts with §5.1 clause 2 unless the signed bundle is captured as a tracked artifact | Requires an
explicit owner decision on whether to retain the signed bundle (or a governed copy of its signed
entitlements + signature) as tracked evidence |
```

### C5.2 Is `OD-9` (a) owner decision, (b) coordinator architecture choice, or (c) both?

**Answer: (a) — an OWNER decision.** Textual basis, each clause `MEASURED`:

1. **Its type field is `Type: Yes/No` inside an `OD-*` register.** In this repository `OD-*` is the
   owner-decision namespace (`OD-1`…`OD-9`), distinct from the coordinator's design options. The
   register header at `:1197` and the surrounding blocks (`OD-8` at `:1180–1195`) confirm it.
2. **The design states it in owner-choice terms directly** (`:1209`): *"but it is a new tracked binary
   and therefore **an explicit owner choice**."*
3. **`R10` states it as a requirement on the owner** (`:1031`): *"**Requires an explicit owner
   decision** on whether to retain the signed bundle … as tracked evidence."*
4. **The reset review is explicit** (`MEASURED`, `:534`): *"Closing it requires `OD-8` and `OD-9`."*
   And `§9` Option C (`:604`) lists *"`OD-9` (durable home for the measured bundle) **before
   implementation**."*
5. **The current 774-line specification expressly disclaims it** (`MEASURED`, `§1.2`, line 47):
   *"It does **not** take any owner decision. `OD-1`…`OD-9` and Lane B's `OPEN-B1`…`OPEN-B7`
   remain …"* — and `§14.2` (`:746`) lists *"`R10` (the measured bundle's durable home, **pending
   `OD-9`**)"* as a standing residual **out of the specification's reach**.

There is **no** textual basis for (b): the coordinator never claims `OD-9`, and the specification
explicitly places it outside its own authority. `OD-9` is not in the coordinator's unilateral gift.

### C5.3 Does adopting Option A resolve, pre-empt, or require `OD-9` first?

**It requires the owner to decide first — and, as measured in C9, `OD-9`'s literal YES branch is not
implementable without breaching the specification's own privacy floor.** Precisely:

- **Does Option A "resolve" `OD-9`?** Only in the sense of *answering* it. `OD-9` is a Yes/No question
  whose recommended answer is YES; adopting Option A is an answer of YES. But an answer is not a
  resolution if the answer is unimplementable.
- **Does Option A "pre-empt" `OD-9`?** **No.** `OD-9` is an owner decision; a coordinator architecture
  choice cannot pre-empt it. The specification's own `§1.2` line 47 forbids the inference: the spec
  "does not take any owner decision."
- **Does the owner have to decide first?** **Yes**, per `R10` ("requires an explicit owner decision"),
  reset-review `§9` ("before implementation"), and `§14.2` ("pending `OD-9`").
- **Additional measured complication (this lane's finding, see C9):** `OD-9`'s Note addresses only
  **AGENTS.md rule 9** and is silent on the specification's **`§10.4`** privacy floor. Because the
  signed bundle's own bytes carry the signing leaf CN and an email address, the literal YES branch of
  `OD-9` ("retain the signed bundle … as a **tracked** artifact") **collides with `§10.4` and `V-12`**.
  `§10.4` declares itself *"the architectural-policy floor … **It is not an owner decision**"*
  (`MEASURED`, `:576–577`). So the owner cannot simply say YES and have it implemented: the
  coordinator must first reconcile `OD-9` with `§10.4`, or the retained object must be something other
  than the exact signed bundle. **`OD-9` as drafted is under-specified against the current
  specification's privacy floor.**

**Conclusion: Option A is not available to the coordinator unilaterally; it requires `OD-9 = YES`
(owner) *and* a reconciliation of that YES with `§10.4`/`V-12` that the owner decision as drafted does
not supply.**

---

## C6. Is `docs/gate0/runs/**` gitignored? And `.stage-b-build/`, `output/`?

`MEASURED` — exact commands, exit codes and output:

```
$ git check-ignore -v docs/gate0/runs/
(no output)
exit=1

$ git check-ignore -v .stage-b-build/
(no output)
exit=1

$ git check-ignore -v output/
.gitignore:30:output/	output/
exit=0
```

| Path | `git check-ignore -v` | Exit | Ignored? | Tracked? |
|---|---|---|---|---|
| `docs/gate0/runs/` | *(no output)* | **1** | **NO** | **NO** (`git ls-files docs/gate0/runs` → empty) |
| `.stage-b-build/` | *(no output)* | **1** | **NO** | **NO** |
| `output/` | `.gitignore:30:output/` | **0** | **YES** | **NO** |

Supporting `MEASURED` evidence:

```
$ git status --porcelain
?? .agents/
?? .stage-b-build/
?? docs/gate0/runs/
?? macos/stage_b/.build/
```

`docs/gate0/runs/` is therefore **untracked but NOT gitignored** — it appears in `git status` as
untracked and is fully addable. This independently confirms reset-review `§8.5` (`MEASURED`, `:548`):
*"`docs/gate0/runs/**` is **not** gitignored (`git check-ignore -v` → exit 1), so a byte-exact
retention would publish that address into permanent git history."*

Its current contents (4 files, 7,556 B, all untracked):

```
3917  docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/source-identity.json
2207  docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json
1367  docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.json
  65  docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/run-config.sha256
```

### Would a tracked evidence path in the package be publishable?

**Yes — mechanically publishable, and that is precisely the hazard.** `docs/gate0/runs/**` is not
ignored, so a file committed there is **publishable to `origin/main` by an ordinary
`git add`/`commit`/`push`**; nothing in `.gitignore` will stop it. That means:

- Any directory under `docs/gate0/runs/**` chosen as Option A's home would **publish the personal
  value measured in C9 into permanent Git history** on the next canonical sync (AGENTS.md rules
  30/33–36 make integration into `main` then remote durability the normal path).
- Conversely, `.stage-b-build/` being *not* gitignored is itself a latent hazard **independent of
  OD-9**: `.stage-b-build/` currently holds `host-discovery.json`, `codesign-entitlements.txt` and
  `designated-requirement.txt`, all of which carry the personal value (C9). A single indiscriminate
  `git add -A` would commit all three. There is **no `.gitignore` protection** for `.stage-b-build/`.
  (Recording this is within this lane's read-only remit; the fix belongs to the coordinator.)
- `output/` **is** ignored, which is consistent with spec `§14.2`'s `R6` note that *"`models/`/`output/`
  are ignored, so model/synthetic identity cannot be durable evidence."*

---

## C7. AGENTS.md rule 9 compliance

> **Rule 9 (`MEASURED`, verbatim):** "Never commit API keys, credentials, model weights, large media,
> caches, or vector stores. Keep `.env.local` local and use `.env.example` placeholders."

### C7.1 Is a ~284 KB repository-produced signed `.app` any of those? `MEASURED`

| Rule 9 category | Bundle member inspection | Verdict |
|---|---|---|
| API keys | No key material; no `.env`, no provider token. The executable is a 279,856 B Mach-O arm64 sandbox runner | **Not present** |
| Credentials | **No credential or private key.** The bundle carries a *code signature* and the *public* leaf certificate chain — no private key, no password, no secret. A signature is an integrity assertion, not a credential | **Not present** |
| Model weights | No weights. The runner is a sandbox lifecycle binary; `host-discovery.json` shows `roots.model = null`, `tools.*.digest = null` for ffmpeg/ffprobe/python | **Not present** |
| Large media | No media streams; 3 files, all build/sign products | **Not present** |
| Caches | Not a cache; a single authored build output | **Not present** |
| Vector stores | None | **Not present** |

Size check: 282,570 B is **not "large"** by any reasonable reading in a repository whose pack is
9.31 MiB and whose tracked max is 162,597 B. It is 0.97 % of tracked bytes per generation.

### Is committing it a rule 9 violation **as written**?

**No — `EDITORIAL_INFERENCE` from `MEASURED` inspection.** The bundle matches **none** of rule 9's six
enumerated categories. Rule 9 is written as a closed enumeration ("Never commit A, B, C, D, E, or F"),
and the bundle is none of A–F. **Option A does not violate rule 9 as written.**

### C7.2 Evaluation of the historical `OD-9` block's own rule-9 claim

The `OD-9` Note claims (`MEASURED`, `:1207–1209`):

> "**Note:** the bundle contains a compiled binary (~280 KB) produced by this repository, not
> third-party content or media. Retaining it raises no AGENTS.md §9 (credentials/weights/media)
> concern, but it is a new tracked binary and therefore an explicit owner choice."

**Evaluation — accurate as to rule 9, but materially incomplete:**

- **`~/280 KB` — ACCURATE (`MEASURED`).** Byte sum 282,570 B = 282.57 KB; `du -sk` 284 KiB. Both round
  to ~280–284 KB. The claim is correct.
- **"compiled binary … produced by this repository" — ACCURATE (`MEASURED`).** `scripts/stage-b-build-app.sh`
  builds it from `macos/stage_b/` sources via `swift build` and `codesign`; it is first-party, not
  vendored. `MEASURED`: its `Info.plist` is byte-identical to the tracked
  `macos/stage_b/Info.plist` (`eeca4de87622d3415e88a968a1b3faf7df458ca44789c42bda80a9afff154318`,
  `cmp` → IDENTICAL).
- **"not third-party content or media" — ACCURATE.**
- **"raises no AGENTS.md §9 (credentials/weights/media) concern" — ACCURATE as a rule 9 claim**
  (see C7.1), and it correctly maps `§9` to rule 9. **But it is the *only* policy claim the block
  makes, and it is silent on privacy.** The block does not address — and does not disclose — that the
  bundle's own bytes embed the signing leaf CN and an email address (C9). Since `OD-9` predates the
  2026-09-20 specification whose `§10.4` now forbids exactly that, the block's silence is
  understandable historically but is **the decisive omission** for today's decision.
- **"does not authorize: committing any third-party binary, model weight, media file, credential or
  key" — consistent**, and again does not mention personal data.

**Net:** `OD-9`'s rule-9 claim survives scrutiny and should not be treated as an error. The error
would be to read "raises no rule 9 concern" as "raises no policy concern."

---

## C8. Git suitability for a `.app` bundle

### C8.1 Git modes — which exist, and which this bundle needs

`EDITORIAL_INFERENCE` (Git object model; table below is standard Git behaviour, not a repository
measurement), with the bundle's actual modes `MEASURED`:

```
$ find .stage-b-build/StageBSandboxRunner.app -exec stat -f '%HT %Sp %N' {} \;
Regular File -rw-r--r-- .../Contents/Info.plist
Regular File -rw-r--r-- .../Contents/_CodeSignature/CodeResources
Regular File -rwxr-xr-x .../Contents/MacOS/StageBSandboxRunner
Directory    drwxr-xr-x .../StageBSandboxRunner.app
Directory    drwxr-xr-x .../Contents
Directory    drwxr-xr-x .../Contents/MacOS
Directory    drwxr-xr-x .../Contents/_CodeSignature

$ stat -f '%A %Lp %N' Contents/MacOS/StageBSandboxRunner Contents/Info.plist Contents/_CodeSignature/CodeResources
755 755 Contents/MacOS/StageBSandboxRunner
644 644 Contents/Info.plist
644 644 Contents/_CodeSignature/CodeResources

$ find .stage-b-build/StageBSandboxRunner.app -type l | wc -l
       0
```

| Git mode | Meaning | Needed by this bundle? |
|---|---|---|
| `100644` | regular, non-executable | **YES** — `Info.plist`, `CodeResources` |
| `100755` | regular, executable | **YES** — `Contents/MacOS/StageBSandboxRunner` |
| `120000` | symbolic link | **NO** — `find -type l` → 0 symlinks |
| `160000` | gitlink / submodule commit | **NO** |
| `040000` | tree (directory) | **YES** — 4 directories |

**Answer: the bundle needs nothing beyond `100644` / `100755` plus trees.** Git can represent this
bundle's *structure and content* faithfully and completely. There are no symlinks, no device nodes,
no FIFOs, no hardlink multiplicity to preserve.

### C8.2 What Git does NOT preserve — `MEASURED` metadata, `EDITORIAL_INFERENCE` consequence

`MEASURED` — metadata Git cannot store:

```
$ find . -type f -exec stat -f 'mtime=%Sm uid=%u gid=%g %N' {} \;
mtime=Sep 15 20:23:54 2026 uid=501 gid=20  Contents/_CodeSignature/CodeResources
mtime=Sep 15 20:23:54 2026 uid=501 gid=20  Contents/MacOS/StageBSandboxRunner
mtime=Sep 15 20:23:54 2026 uid=501 gid=20  Contents/Info.plist

$ xattr -l Contents/MacOS/StageBSandboxRunner
(no output; exit=0 — no extended attributes present)
```

| Attribute | In this bundle | Git (blob+tree) stores it? | `tar` archive stores it? |
|---|---|---|---|
| Content bytes | yes | **YES** (blob) | YES |
| File mode `100644`/`100755` | yes | **YES** (tree entry mode) | YES |
| Path + directory structure | yes | **YES** (tree) | YES |
| **mtime** | `2026-09-15 20:23:54` | **NO** | **YES** (header mtime, if not zeroed) |
| **uid / gid** | `501 / 20` | **NO** | **YES** (header, if not zeroed) |
| **xattrs / ACLs / Finder flags** | none present | **NO** | **YES** (PAX extended headers) |
| **Hardlink identity / inode** | n/a | **NO** | partly |

**Consequence for the retained evidence (`EDITORIAL_INFERENCE`):**

- Git's `100755` mode **does** capture the one attribute that actually matters for this bundle's
  semantics — executability of `Contents/MacOS/StageBSandboxRunner`. A checkout restores it. So Git
  is **sufficient for functional restoration** of the bundle.
- Git **cannot** restore the original mtime, uid/gid, or xattrs. For *this* bundle that is immaterial
  to `P9`'s question ("did these bytes come from `N4`?"), which is a **content-identity** question,
  not a metadata-identity question. It becomes material only if a future predicate asserts metadata
  invariance — and none in the current specification does (`P9` speaks of *"the verifier's own read of
  that same bundle"* and per-file **digest** sets; `P18` speaks of derived **values**, not metadata).
- Therefore: **a `tar` archive's advantage over a Git tree here is limited to mtime/uid/gid/xattr
  fidelity, which no current predicate consumes.** A tar's *disadvantages* are concrete and
  `MEASURED`: it costs **more** committed bytes (81,920 B vs 73,400 B, +11.6 %) and it makes the
  bundle **opaque to Git** — a reader cannot `git ls-tree` the archive, cannot diff two generations'
  member sets, and cannot blob-compare an individual member against a tracked source file (whereas a
  raw Git tree preserves exactly the property that the bundle's `Info.plist` **is** the tracked
  `macos/stage_b/Info.plist`). **On balance the raw Git tree is the better container** — see C11.

### C8.3 Does Git's own object format already PROVIDE object identity?

**YES — and this is the single most important structural fact for this lane.**

Git's object model is content-addressed by construction:

- A **blob** id is `SHA-1("blob <len>\0" || content)` — identity **is** the digest of the bytes.
- A **tree** id is the hash of the sorted entries *(mode, name, blob-id)* — identity **is** the
  digest of the *whole bundle's structure and content*, transitively.
- `MEASURED` — this bundle's Git-native member identities have already been computed read-only:

  ```
  blob 3a5de2720ffe8e9cb302a4d14bbc4b728af1c3cf  Contents/Info.plist
  blob b6ca8681cd54572de69f2be6f2b37660e3835326  Contents/MacOS/StageBSandboxRunner
  blob d5d0fd744123ce3cb54eeee80d01fca7838a081b  Contents/_CodeSignature/CodeResources
  ```

**So Git supplies, for free and with no new mechanism, exactly the object identity that `S9`
(`SIGNED_APP_IDENTITY`, "signed-byte identity (sorted per-file digests)") and `S13`'s content-addressed
commit `E` are built on.** If the bundle is committed as a raw tree, then:

- `tree(S13:bundle-path)` is a **verifier-recomputable, single-value identity for the whole bundle**,
  derived from the container's own object format rather than from a producer-authored list;
- any later re-measurement — `git cat-file -p <tree>`, or re-hashing a working copy — resolves the same
  identity, and a mismatch is detectable;
- the identity is **stable across clone, machine, and time**, because it depends only on bytes.

**This is a strong argument that the *container* question (Git tree vs tar) is already solved in Git's
favour, and it sharpens the real defect: the architecture has no home for the bundle, but the moment
it has one, Git's object model *already provides* the identity layer. No new digest machinery is
needed to make the retained object identity-bearing — only a policy-viable home.**

*Caveat (`EDITORIAL_INFERENCE`):* this relies on Git's object format remaining the container's. It
also means the identity is a **SHA-1** today; the repository shows no `extensions.objectFormat =
sha256` configuration observed in this lane, and I did not read `.git/config`
(**`NOT_OBSERVED`**). This does not change the conclusion, but the digest algorithm should be named
explicitly wherever the identity is cited.

---

## C9. Privacy impact

> This section is written to satisfy the instruction: **report presence/absence and field name only —
> never the personal value.** Every value below was handled as a shell variable or an intermediate
> pipe and compared by **SHA-256 digest**; no value is reproduced here. This is consistent with the
> specification's own `§10.4` rule, which permits *"a **digest** of the certificate's subject"*
> (`MEASURED`, `:570`).

### C9.1 Method note — a broken tool that produced false negatives

`MEASURED`: `/usr/bin/strings` **fails in this environment**:

```
$ echo test | strings
(no output)
$ echo $?
69
# stderr: "You have not agreed to the Xcode license agreements. Please run 'sudo xcodebuild -license' ..."
```

`strings`-based scans therefore return **0** for every pattern and are **false negatives**. All
presence results below use `grep -a` / `grep -aF` directly on the binary, which works correctly.
**Any prior `strings`-based "no personal data" conclusion about this bundle should be treated as
unreliable.** (My own first pass hit this trap and was corrected by re-measurement.)

### C9.2 Presence/absence — bundle members `MEASURED`

| Field name (as it appears) | Where measured | Present in bundle bytes? | Value digest (first 16) |
|---|---|---|---|
| `Authority` (leaf CN, `Apple Development: …`) | `codesign-entitlements.txt` | — | (see CN row) |
| **`Authority` email substring** | `codesign-entitlements.txt` | **PRESENT in `Contents/MacOS/StageBSandboxRunner`** | `d57712e68aba3138` (first 16 hex only, by policy) |
| **`certificate leaf[subject.CN]`** | `designated-requirement.txt` | **PRESENT in `Contents/MacOS/StageBSandboxRunner`** (count = 2) | `3a553eacda81a0ad` (first 16 hex only, by policy) |
| `Authority=Apple Worldwide Developer Relations Certification Authority` | `codesign-entitlements.txt` | **PRESENT** (count = 3) | — |
| `Authority=Apple Root CA` | `codesign-entitlements.txt` | (chain string) | — |
| `TeamIdentifier` value | `codesign-entitlements.txt`, receipt | **PRESENT** (count = 2) | — |
| `CFBundleIdentifier` | `Info.plist` | present (non-personal, `org.centaurioun.…`) | — |
| `_CodeSignature/CodeResources` | bundle member | **no** personal value (0 email matches, 0 CN matches) | — |
| `Info.plist` (bundle member) | bundle member | **no** personal value (0 matches) | — |

Verbatim proof of equality — **hash-only**, no value printed (`MEASURED`):

```
$ grep -aoE "<email-shape>" codesign-entitlements.txt | head -1 | tr -d '\n' | shasum -a 256 | cut -c1-16
d57712e68aba3138
$ grep -aoE "<email-shape>" StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner | head -1 | tr -d '\n' | shasum -a 256 | cut -c1-16
d57712e68aba3138
```

**Note on digests:** the full 64-hex digests were computed and compared during measurement, but only
their first 16 hex characters are reproduced here. A digest is the representation the specification
itself sanctions for this field class (`MEASURED`, `§10.4` `:570`: *"a **digest** of the certificate's
subject … and **not** as a human-readable common-name string"*), and the truncated prefix is
sufficient to demonstrate equality without publishing a full digest of a low-entropy personal value.

**CN shape, without the value (`MEASURED`):** `byte_length=48`, `contains_@=YES`, `contains_space=YES`,
`token_count=4` — i.e. the classic `Apple Development: <personal-email> (<TEAMID>)` leaf CN. The CN
digest equals the `host-discovery.json` `signing.common_name` digest exactly (`3a553eacda81a0ad`),
confirming a single identity propagating through discovery → entitlements render → signature.

**Answer: YES.** The signed bundle's `Contents/MacOS/StageBSandboxRunner` **contains both the signing
leaf common name (a personal name/identity string) and an email address**, because the Mach-O carries
its embedded CMS code signature (`Signature size=4784`), and a code signature necessarily carries the
leaf certificate. This is not incidental: **you cannot remove the CN/email from the bundle without
destroying the signature — which would destroy the very signed-byte identity `S8`/`S9` are defined
over.**

### C9.3 The decisive finding: §10.4 makes Option A non-viable

The 774-line specification states (`MEASURED`, `§10.4`, `:572–573`):

> "**No human-readable certificate common name, email address, or personal name may appear in any
> tracked artifact**, in any generation, for any reason."

and asserts this is not owner-discretionary (`MEASURED`, `:576–577`):

> "This is the architectural-policy floor for the `OD-C1` question: **track only the governing minimal
> input projection.** It is not an owner decision, and it copies no personal value."

and `§6` (`MEASURED`, `:298–302`) claims `OD-C1` is *"resolved at the architectural policy level"* by
`§10.4`, and the conformance criterion `V-12` (`MEASURED`, `:701`) requires:

> "**Privacy fields** — no personal value, no human-readable common name/email/**team identifier**; …"

**Option A commits the exact signed bundle into a tracked artifact ⇒ it commits the CN and the email
address into a tracked artifact ⇒ direct, mechanical violation of `§10.4` and `V-12`, in every
generation.** Because the CN/email live *inside* the signature, there is no "governed minimal form" of
the signed bundle that both remains the signed bundle and satisfies `§10.4`. **Working around this
requires the owner to change `§10.4` itself — and `§10.4` explicitly declares itself not an owner
decision.** That is a first-class architectural collision, not a detail.

### C9.4 Pre-existing disclosure — the email is ALREADY in tracked Git history

This is a **new, measured finding that materially changes the framing**, and it is *not* the same as
reset-review `§8.5`:

```
$ git ls-files --error-unmatch docs/gate0/macos-stage-b-c2-v2-receipt.md
docs/gate0/macos-stage-b-c2-v2-receipt.md     # TRACKED
$ git rev-parse HEAD:docs/gate0/macos-stage-b-c2-v2-receipt.md
d0022f373d88cec7511295a5ef85c380791d02c8
$ grep -n "Authority\|TeamIdentifier" docs/gate0/macos-stage-b-c2-v2-receipt.md
46:| Authority | `Apple Development: <personal-email> (<TEAMID>)` |     # value withheld by this memo
47:| TeamIdentifier | `<TEAMID>` |
```

`docs/gate0/macos-stage-b-c2-v2-receipt.md` is a **tracked** `docs/gate0/**` receipt (19,301 B,
single commit) that carries, at line 46, the **full `Apple Development: <personal-email> (<TEAMID>)`
string in cleartext**.

Hash-only confirmations (`MEASURED`) — files containing the **exact same** personal email value
(digest `d57712e6…`):

```
MATCH  docs/agent-runs/run-20260915-gate0-stage-b-c2-v3-implementation/ledger.md
MATCH  docs/agent-runs/run-20260919-…-reproducibility-recovery/lanes/C-local-artifact-inventory.md
MATCH  docs/agent-runs/run-20260919-…-reproducibility-recovery/lanes/C2-reproducibility-evidence.md
MATCH  docs/gate0/macos-stage-b-c2-v2-receipt.md
MATCH  docs/superpowers/plans/2026-09-14-gate0-stage-b-c2-v3-implementation-plan.md
MATCH  tests/gate0/conftest.py
MATCH  tests/gate0/integration/test_macos_stage_b_v3_sandbox.py
```

**7 tracked files already contain the exact personal email value.** Of the other email-shaped strings
in the tracked tree, three are non-personal and were characterised without printing them: a
`users.noreply.github.com` address, a `github.com` address, and an `example.invalid` test fixture.

**What this changes:**

1. **`§10.4`'s "in any generation, for any reason" is presently violated by the existing tracked
   corpus.** The floor is forward-looking; the repository has not retroactively complied. `§6`'s claim
   that `OD-C1` is "resolved" and that "no protected or private value appears anywhere in this
   specification" is true **of the specification document**, but does **not** hold of the repository's
   tracked tree.
2. **Option A would not create a novel disclosure class, but it would add a durable, binary, and
   effectively unredactable instance.** A cleartext value in a Markdown receipt can be redacted by a
   later commit (the value remains in history, but the human-readable surface is fixable). A value
   embedded inside a code signature **cannot be redacted without invalidating the artifact**, so
   Option A commits the repository to carrying it in *every* generation's evidence package forever.
3. **Therefore the honest framing of Option A's privacy impact is:** *"it re-commits, per generation
   and inside a signed artifact, a value the repository has already leaked once — and it does so in a
   form that can never be cleaned."* That is a strictly worse place to put the value than where it
   already accidentally is.
4. **A necessary follow-on (outside this lane's authority, flagged for the coordinator):** the
   *already-tracked* leak in `docs/gate0/macos-stage-b-c2-v2-receipt.md` and the other six files is a
   live secret-audit finding under AGENTS.md rule 20. `scripts/verify-workspace.sh` is reported by
   AGENTS.md as the secret audit; whether it detects this value is **`NOT_OBSERVED`** in this lane
   (running it is not authorized for a REVIEW_ONLY lane). This should be raised regardless of which
   option is chosen.

**Answer to "does Option A's archive publish that value into permanent Git history?" — YES,
unconditionally, in every generation, in an unredactable binary form.**

---

## C10. Retention conventions in the existing tracked evidence

### C10.1 What `docs/gate0/**` actually retains `MEASURED`

| Path | Bytes | Class | What it retains |
|---|---|---|---|
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` | 19,301 | tracked `.md` | Prose narrative + **digests and identity values inline** (`Authority` cleartext, `TeamIdentifier`, SHA-1/SHA-256 of identity and executable) |
| `docs/gate0/implementation-receipt.md` | 6,008 | tracked `.md` | Prose + 1 digest line |
| `docs/gate0/macos-stage-a-runtime-receipt.md` | 4,943 | tracked `.md` | Prose + 4 digest lines |
| `docs/gate0/macos-stage-a-py314-runtime-receipt.md` | 3,218 | tracked `.md` | Prose + 5 digest lines |
| `docs/gate0/macos-stage-a-feasibility-receipt.md` | 2,938 | tracked `.md` | Prose + 2 digest lines |
| `docs/gate0/macos-stage-b-evidence-closure-receipt.md` | 2,708 | tracked `.md` | Prose + 8 digest lines (identity SHA-1, certificate SHA-256, team id, executable digest) |
| `docs/gate0/macos-stage-a-py314-feasibility-receipt.md` | 2,533 | tracked `.md` | Prose + 4 digest lines |
| `docs/gate0/target-safety/…-validation.json` | 2,392 | tracked `.json` | **Structured check records**: `check_id`, `status`, and `evidence[]` entries of the form `{observation, source}` |
| `docs/gate0/target-safety/…-validation-attempt.json` | 2,040 | tracked `.json` | Same schema, attempt role |
| `docs/gate0/macos-stage-b-app-sandbox-feasibility-receipt.md` | 1,085 | tracked `.md` | Prose + 3 digest lines |
| `docs/gate0/macos-stage-a-py314-post-remediation-certification-receipt.md` | 417 | tracked `.md` | Prose + 1 digest line |
| **Total** | **47,583** | 11 files | — |

### C10.2 The convention, stated precisely

`EDITORIAL_INFERENCE` from the `MEASURED` inventory above:

The repository's tracked evidence convention is **"retain the derived, verifier-readable assertion —
not the measured object."**

- **Digests only, never object bytes.** `docs/gate0/**` contains 11 tracked files totalling 47,583 B,
  the largest 19,301 B. **Not one tracked byte is a measured artifact.** The largest artifact even
  referenced — a signed app executable — is retained **only as a 64-hex digest**
  (`macos-stage-b-evidence-closure-receipt.md`: *"signed arm64 executable digest `b6d28067…`"*).
- **Verbatim prose outputs ARE retained** where they are small and human-meaningful: receipts record
  terminal disposition tokens, errno values, measured claim strings, and identity digests inline. So
  the convention is not "digest-only" — it is **"small, textual, derived assertions may be retained
  verbatim; measured objects may not."**
- **The one structured exception** is `docs/gate0/target-safety/*.json`: a machine-readable check
  record with a *closed* schema (`check_id` / `rule_version` / `status` / `evidence[].observation` /
  `evidence[].source`). This is the closest precedent to the new evidence package — and it is
  **self-contained, tiny (2,392 B), and schema-closed**.
- **Precedent is a *violation* precedent too.** As `MEASURED` in C3.1, that target-safety JSON's
  `evidence[].source` records an **absolute machine-local untracked path**, and the digest it
  implicitly depends on has drifted. So the tracked-evidence convention *in practice* already contains
  the exact defect `P11`/`§7.4` were written to forbid.

### C10.3 What precedent this sets for the new build-output object

`EDITORIAL_INFERENCE`:

1. **A tracked object that is a *measured artifact* would be unprecedented in this repository.** Every
   one of the 11 tracked `docs/gate0/**` files is a *derived assertion*. Committing the bundle's bytes
   would be the **first tracked measured object** and the **first tracked binary** (C1.2). That is a
   real convention break requiring explicit owner authorization — which is precisely what `OD-9`
   registers.
2. **The convention strongly favours Option C's shape** (a small, schema-closed, self-describing
   record) as the *reference-closure* surface — consistent with the existing target-safety JSON
   pattern, and 2 orders of magnitude smaller than the bundle.
3. **The convention does not by itself forbid byte retention by size** (C2.3), but it *does* mean the
   burden of proof sits on the side wanting to commit bytes, not on the side preferring omission
   (rule 19's "prefer omission with an explicit note").
4. **The convention's own failure mode (C3.1) is the strongest argument against Option B**: the one
   time the repository retained a machine-local `source` path, it rotted on the creating machine
   within days.

---

## C11. If Option A is chosen, where would the tracked bytes live?

### C11.1 Path convention consistent with existing conventions

`MEASURED` existing conventions:

- Run-scoped evidence: `docs/gate0/runs/<run_id>/…` — e.g. the untracked
  `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/{run-config.json, config.sha256, source-identity.json, target-safety-artifact.json}`.
- Run-scoped agent records: `docs/agent-runs/<run_id>/lanes/<lane_id>.md` (rule 24; `docs/agent-runs/README.md`).
- Gate receipts: `docs/gate0/*-receipt.md` (flat).
- Purely derived validation records: `docs/gate0/target-safety/*.json` (flat, schema-closed).

The specification's own retention surface is **`S13`'s tree** — the `EVIDENCE_PACKAGE` commit `E`, a
pure-addition child of `S7` (`MEASURED`, `§7.4` `:341–359`). `§7.4` branch (a) requires the artifact to
be *"a path present in `S13`'s tree"*, and explicitly names `.stage-b-build/`, "the ephemeral scratch
directory", and "the build-products directory" as **never acceptable**. It does **not** name a
concrete path.

**Proposed path shape** (`EDITORIAL_INFERENCE`), generation-scoped and run-scoped so that no
generation can overwrite another and `P11`/`§7.4` resolve deterministically:

```
docs/gate0/runs/<run_id>/signed-bundle/
  Contents/Info.plist
  Contents/MacOS/StageBSandboxRunner
  Contents/_CodeSignature/CodeResources
```

with the identity and reference-closure record beside it:

```
docs/gate0/runs/<run_id>/signed-bundle-manifest.json
```

**Recommended home: `docs/gate0/runs/<run_id>/` — NOT `docs/gate0/` flat, and NOT `.stage-b-build/`.**
Rationale, all `MEASURED`:

- `docs/gate0/runs/<run_id>/` **already exists** as the run-scoped evidence convention and already
  holds a generation's `run-config.json`/`source-identity.json`. Extending it is the smallest
  conventional change.
- It is **not gitignored** (C6, exit 1), so it is *publishable* — which is required for `P11`'s arm (A)
  to resolve. (It is also why it is *dangerous*: see C6/C9.)
- It **is** inside the evidence package commit's tree only if the coordinator deliberately stages it
  into `S13`; `§7.4`'s pure-addition rule is satisfied because `S13` adds and modifies nothing
  pre-build.

**Alternative, if the coordinator prefers to keep generation bytes out of the docs tree:** a dedicated
top-level tracked directory (e.g. `evidence/signed-bundles/<generation_id>/`). This is **less**
consistent with existing conventions (there is no such precedent in this repository) and would need a
`.gitignore`-visible rationale; I do **not** recommend inventing a new top-level tree while
`docs/gate0/runs/**` already exists for exactly this purpose.

### C11.2 One archive file, or the raw bundle tree?

| Criterion | Raw bundle tree (3 blobs + 4 trees) | Single `tar.gz` blob | Winner |
|---|---|---|---|
| Committed bytes/generation | **73,400 B** (`MEASURED` gzip-sum proxy) | 81,920 B (`MEASURED` tar.gz) | **raw tree** (-11.6 %) |
| Git-native object identity | **YES** — `ls-tree`/`cat-file` gives per-member and whole-tree ids (C8.3) | **NO** — opaque single blob; identity only if the tar itself is digested | **raw tree** |
| Diffable across generations | yes (per-member blob compare) | no | **raw tree** |
| Member comparable to tracked source | **YES** — `MEASURED`: bundle `Info.plist` blob is byte-identical to tracked `macos/stage_b/Info.plist` | no | **raw tree** |
| `P11`/`§7.4` resolution granularity | per-path, per-blob (finest) | one path | **raw tree** |
| Executable bit preserved | **YES** (`100755`, `MEASURED`) | yes (tar mode field) | tie |
| mtime / uid / gid / xattr fidelity | lost (irrelevant to every current predicate — C8.2) | preserved | tar (immaterial here) |
| Determinism risk | **low** — Git normalizes; blob ids are pure content hashes | **higher** — `gzip` embeds mtime by default and tar records mtimes/uid/gid; needs `--mtime`/`-n`/sorted order to be reproducible | **raw tree** |
| Redaction/scan surface | **readable** — a scanner can inspect members | **opaque** — the personal value in C9 is hidden inside a compressed blob, defeating the secret audit (rule 20) | **raw tree** |
| Tamper by a later commit | visible as a tree diff | invisible | **raw tree** |

**Recommendation (`EDITORIAL_INFERENCE`): commit the raw bundle tree, not an archive.** It is smaller
in Git, gives object identity for free (C8.3), keeps the evidence diffable and auditable, keeps the
executable bit, and — decisively for rule 20 — **keeps the personal value in C9 *scannable* rather
than compressed into an opaque blob where a secret audit could not find it.** A tar's only real
advantage (mtime/uid/gid/xattr fidelity) is consumed by **no** predicate in the current
specification, so it buys nothing and costs auditability.

**However — this recommendation is conditional and does not rescue Option A.** Both containers
retain the CN/email, both violate `§10.4`/`V-12` (C9.3). The container question is downstream of the
privacy question, and the privacy question is currently **undecided and blocking**.

---

## OPTION VIABILITY TABLE

Legend: **V** = viable · **V-C** = viable-with-conditions · **NV** = not viable.
All rows are `EDITORIAL_INFERENCE` over the `MEASURED` facts cited above, unless marked.

| Criterion | **A** — retained signed-bundle snapshot | **B** — local content-addressed store | **C** — identity manifest only | **D1** — atomic rename/seal into verifier-owned dir | **D2** — FS clone + content identity | **D3** — build directly into verifier-owned sealed dest | **D4** — deterministic tar + digest |
|---|---|---|---|---|---|---|---|
| **Security durability** | Good *if* committed: bytes survive clone/rebuild; but the CN/email become permanent and unredactable | **Poor:** single local copy; destroyed by `git clean`, lost on rebuild; no second copy | Good as a tamper-evident commitment; no byte durability needed | Depends on destination: **good if inside the tracked package**, poor if local (→B) | **Poor:** APFS clone is CoW on the same volume — same durability as B | **Good** if the sealed dest is tracked; the strongest *capture-time* binding | Container-neutral; durability = wherever the tar is retained (→A or →B) |
| **Portability** | High — resolves on any clone | **None** — CAS root is machine-local | High — manifest is portable text | Follows destination | **None** | Follows destination | Follows the tar's home |
| **Restart / recovery** | High — re-measurable from the commit forever | **None** after clean/rebuild | Medium — can verify a *provided* bundle, cannot produce one | Follows destination | **None** | Follows destination | Follows the tar's home |
| **Independent resolvability by repository evidence** | **YES** — `§7.4` branch (a), `P11` arm (A) | **NO** — violates `P11` (only 2 arms) and `§7.4` (only 2 branches); `EVIDENCE_REFERENCE_UNRESOLVED` | **YES** — the manifest itself is a path in `S13`'s tree | Only if the sealed dir is committed | **NO** — same as B | Only if the sealed dest is committed | Depends: tar committed → yes; digest only → **no** |
| **Repository cleanliness** | Cost is small (+71.7 KiB/gen, +0.97 %; C2.3) but it is the **first tracked binary** in a 666-file all-text repo and adds ~7 permanent objects/generation | Clean (nothing tracked) — but that *is* the defect | **Cleanest**; matches the existing 2 KB schema-closed JSON precedent (C10.2) | Neutral | Clean | Neutral | Slightly worse than raw tree (+11.6 % bytes) and opaque to Git/diff/audit |
| **Privacy** | **FAILS** — commits CN + email + team id into tracked evidence every generation, unredactably; violates `§10.4` (`:572–573`) and `V-12` (`:701`) | Clean (nothing tracked) — but privacy-by-absence is not a retention answer | **PASSES** — can carry derived digests only, exactly as `§10.4` permits | FAILS if it commits bundle bytes; passes if it seals only a manifest | Clean | FAILS if committed; passes if only the *sealed destination* is recorded | FAILS if the tar is committed (the tar contains the CN/email); passes if digest-only (→C) |
| **`OD-9` effect** | Implements the literal YES branch — but that branch is **unimplementable** against `§10.4`; requires owner decision **plus** a `§10.4` reconciliation the owner decision does not supply | Does **not** satisfy `OD-9` (not a tracked artifact); adds a new `OD-*` need for a third retention branch | **Answers `OD-9` negatively for bytes**, positively for a retained identity record; does **not** discharge `P9` | Answers `OD-9` YES *only if* the sealed dir is committed (then ≡ A, same conflict) | Does not satisfy `OD-9` | Answers `OD-9` YES *only if* the sealed dest is **tracked** (then ≡ A, same conflict); otherwise ≡ B | Answers `OD-9` YES only if the tar is committed (≡ A, same conflict) |
| **Discharges `P9`?** | **YES**, the only option that can | No — unresolvable at audit time | **No** — cannot prove the bytes came from `N4` (C4.2) | Yes if committed (≡A); yes at capture time only, otherwise | No | Yes if the sealed dest is committed; the strongest at capture time | Yes if the tar is committed |
| **VERDICT** | **`NOT VIABLE` as specified** — direct `§10.4`/`V-12` violation; cannot be cured without amending a clause `§10.4` itself declares non-discretionary | **`NOT VIABLE`** before Gate-2 — violates `P11` and `§7.4`, and is *less* recoverable than the scratch it replaces | **`VIABLE-WITH-CONDITIONS`** — viable as the mandatory resolvable reference-closure surface and a genuine partial mitigation; **not sufficient alone** for `P9` | **`VIABLE-WITH-CONDITIONS`** — only as a *capture-time* mechanism; the policy answer is decided entirely by whether the destination is tracked (→A, fails) or local (→B, fails) | **`NOT VIABLE`** — reduces to B with the same defect | **`VIABLE-WITH-CONDITIONS`** — best *boundary* control (closes the swap window at `N4`); but again viable only if the sealed destination is tracked, which re-imports A's privacy failure | **`VIABLE-WITH-CONDITIONS`** — viable only as a *container* for A (fails) or as the digest-only half of C; as C's container it is inferior to plain Git blobs (C11.2) |

**One-line summary of the table:** *the policy-viable options are C (as reference closure) and the D
variants **only as capture-time mechanisms whose durable home is still unresolved**; A fails on
privacy (`§10.4`/`V-12`), B fails on resolvability (`P11`/`§7.4`), and **no option in the current set
both retains the bytes durably and satisfies `§10.4`** — which is the real subject of the owner
decision.*

---

## Findings summary (this lane)

1. **The bundle is small and Git-representable.** 282,570 B / 3 files / 4 dirs; modes `100644` +
   `100755` only; no symlinks. Git can represent it faithfully and **already provides content-addressed
   object identity for free** (per-member blob ids measured; whole-tree id implied).
2. **Option A's size cost is affordable** (+71.7 KiB/generation = +0.97 % of tracked bytes) — **rule 19
   does not block it**, and **rule 9 is satisfied** (none of its six categories). `OD-9`'s own
   rule-9 claim is accurate.
3. **…but Option A is non-viable on privacy.** The signed bundle's executable embeds the signing leaf
   CN and an email address (proven by digest equality through shell variables). `§10.4` forbids
   *"human-readable certificate common name, email address, or personal name … in any tracked
   artifact, in any generation, for any reason"*, calls itself a non-owner-discretionary floor, and
   `V-12` fails mechanically. **No form of the *signed* bundle can satisfy `§10.4`.**
4. **The email is already in tracked history** — in **7 tracked files**, including the tracked receipt
   `docs/gate0/macos-stage-b-c2-v2-receipt.md:46`. That is a live rule-20 secret-audit finding,
   independent of the architecture choice.
5. **Option B is non-viable and the repository proves it.** `P11` has exactly two arms and `§7.4`
   exactly two branches; a machine-local CAS is a third. A tracked `docs/gate0/**` artifact already
   records an absolute machine-local path and its digest **has already drifted on the creating
   machine** (recorded `c6e5d058…` vs measured `3a2c93d0…`) — `LD-6` independently reproduced.
6. **Option C is viable but insufficient.** It is `P11`-resolvable, privacy-clean, convention-consistent
   (2 KB schema-closed JSON precedent) — and structurally unable to prove `N4` provenance across the
   `N4`→measurement swap window.
7. **`OD-9` is an owner decision** (textual basis: `Type: Yes/No` in the `OD-*` register, "an explicit
   owner choice", `R10`'s "Requires an explicit owner decision", reset-review `§9` "before
   implementation", and `§1.2`/`§14.2` placing it outside the specification). It must be decided
   **first**; and **as drafted it is under-specified**, because its Note addresses only rule 9 and is
   silent on `§10.4`.
8. **`docs/gate0/runs/**` is NOT gitignored** (exit 1) and NOT tracked — so it is *publishable*, which
   is both what `P11` needs and the mechanism by which the personal value would reach permanent Git
   history. **`.stage-b-build/` is also NOT gitignored** (exit 1) and currently holds three files
   containing the personal value — a latent `git add -A` hazard.
9. **A tooling caveat worth propagating:** `/usr/bin/strings` is broken in this environment (exit 69,
   Xcode licence). Any `strings`-based binary privacy scan returns **false negatives**.

## Candidate files changed

**`NONE`.** This lane is `REVIEW_ONLY`. No canonical-worktree file, no spec, no audit, no runtime
code, test, script, schema, or frozen plan was modified, created, or deleted. All `.stage-b-build/`
access was read-only. No archive or scratch file was written anywhere (all archive sizing was done
through pipes). No build, sign, `codesign`, `swift build`, probe, network, provider call, model
download, dependency install, or protected-media touch occurred. The only repository write is the
single lane memo on the lane branch.

## Unresolved blockers and `NOT_OBSERVED` register

| Item | Status |
|---|---|
| Harness runtime identity line naming provider/model/reasoning | **`NOT_OBSERVED`** — effective model/reasoning is config-backed (`~/.dsh/settings.yaml` → `deepseek-flash`/`high`), not runtime-attested |
| `.git/config` object-format (SHA-1 vs SHA-256) | **`NOT_OBSERVED`** — I did not read `.git/config`; the Git-native ids reported in C8.3 are 40-hex (SHA-1) |
| Whether `scripts/verify-workspace.sh` (the rule-20 secret audit) detects the personal value already committed in 7 tracked files | **`NOT_OBSERVED`** — running it is outside this lane's authorization; flagged for the coordinator |
| Whether the email/CN can be removed from the bundle while preserving signature validity | `EDITORIAL_INFERENCE`: **no** (removing bytes from the signed range invalidates the CMS signature) — not empirically tested, as signing/`codesign` mutation is prohibited in this lane |
| Whether an archive is byte-reproducible across machines | **`NOT_OBSERVED`** — I did not run an archive twice (that would require writing files) |
| Exact Git repack cost of the bundle (vs the gzip-sum proxy) | **`NOT_OBSERVED`** — measuring it requires `git gc`/`hash-object -w`, which would mutate the object store |
| Whether `B1`'s baseline `c6e5d058…` bundle can be regenerated byte-identically | **`NOT_OBSERVED`** — requires build+sign, prohibited |
| Owner decision on `OD-9`, and on reconciling `OD-9` with `§10.4` | **OPEN — blocking** for Option A. Not this lane's authority |

## Memo commit

`MEMO_COMMIT: 9ac8f0f393d211faeff4a363b991f08ddfb0eed0`
*(the commit that introduced this memo file; this line was then filled in by a second commit on the
same lane branch. A file cannot contain the SHA of the commit that contains it — doing so would change
that SHA — so the introducing commit is recorded here and the final delivering commit SHA is reported
in the LANE-C handoff envelope and the run ledger.)*

Changed paths in the introducing commit (`MEASURED`, `git show --stat`): exactly one file —
`docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-C-retention-repository-fit.md`
(1 file changed, 1187 insertions). No other path was added, modified, or deleted.

## Verdict

`LANE_C_COMPLETE` — Option A is `NOT VIABLE` (commits the signing leaf CN and an email address into
tracked evidence in every generation, violating the specification's own non-discretionary `§10.4`
privacy floor and `V-12`, in a form that cannot be redacted); Option B is `NOT VIABLE` before Gate-2
(violates `P11`'s exactly-two arms and `§7.4`'s exactly-two branches, and is less recoverable than the
scratch it replaces — a defect the repository has already measured); Option C is
`VIABLE-WITH-CONDITIONS` (privacy-clean, `P11`-resolvable, convention-consistent, and a genuine
partial mitigation, but structurally unable to prove `N4` provenance across the swap window, so not
sufficient alone); all Option D variants are viable only as capture-time mechanisms whose durable home
remains unresolved, and they re-import A's privacy failure if that home is committed — so the real
subject of the owner decision is that **no option in the current set both retains the bundle bytes
durably and satisfies `§10.4`**, and `OD-9` must be decided by the owner first and is currently
under-specified against that floor.
