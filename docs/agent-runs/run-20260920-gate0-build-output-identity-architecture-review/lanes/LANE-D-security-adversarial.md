# LANE-D — SECURITY / ADVERSARIAL (REVIEW-ONLY)

**Run:** `run-20260920-gate0-build-output-identity-architecture-review`
**Lane:** `LANE-D` — security / adversarial
**Question:** the `N4 → measurement` identity boundary. Attack `OPTION A`…`OPTION D5`; state the minimum
predicate set that closes or detects each of `D1`…`D14`.
**Write mode:** `REVIEW_ONLY`. **Nested delegation:** none used. **Attacks executed:** none.
**Status:** `LANE_D_COMPLETE`

---

## 1. Identity, model, and reasoning declaration

| Item | Value |
|---|---|
| Executor | DeepSeek Harness (DSH), Web GUI session `http://127.0.0.1:3080` |
| Intended provider / model / reasoning | `deepseek-official` / `deepseek-flash` / `high` |
| **VERIFIED EFFECTIVE** provider / model / reasoning | `deepseek-official` / `deepseek-flash` / `high` |
| Verification evidence | `~/.dsh/settings.yaml` → `agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}`; harness `DSH_*` runtime env present (`DSH_SESSION_ID=b7b5f5d8-6125-4edd-8379-5a64b17a1560`, `DSH_HOME=/Users/yusuf/.dsh`) |
| Verification limit | The per-turn *effective* effort is **not** exposed as a first-class runtime value I can read back; the value above is verified from supported runtime config, not from a turn-scoped metadata field. Recorded as a limit, not as an unverified claim. |
| Escalation | `ESCALATION_REQUIRED` not triggered. `high` was sufficient. |
| Repo policy | `AGENTS.md` §21 — security/adversarial work requires `high` for a DeepSeek lane. Satisfied. |

---

## 2. Preflight (verbatim tuple)

```
repository_root   = /Users/yusuf/Repos/video-intelligence-pipeline-gate0
worktree_path     = /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-D
branch            = agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-D-security-adversarial
base_sha          = 59b8bfaeeab9aa74763543755c38ca4384102687
observed head_sha = 59b8bfaeeab9aa74763543755c38ca4384102687
write_mode        = REVIEW_ONLY
allowed_write_paths = /Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-build-output-identity/lanes/LANE-D/docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-D-security-adversarial.md
```

`head_sha == base_sha` ⇒ preflight **PASS**, no `STATUS: BLOCKED`.

**MEASURED** (workdir = lane worktree):

```
$ git rev-parse HEAD
59b8bfaeeab9aa74763543755c38ca4384102687
$ git rev-parse --abbrev-ref HEAD
agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-D-security-adversarial
```

**MEASURED** (canonical worktree, for the read-only bundle inspection):

```
$ git rev-parse HEAD ; git rev-parse --abbrev-ref HEAD
59b8bfaeeab9aa74763543755c38ca4384102687
controller/gate0/portfolio-v1
```

**MEASURED** lane worktree is a distinct worktree (`git worktree list` shows the lane path, plus the
canonical `/Users/yusuf/Repos/video-intelligence-pipeline` at `e551bec [main]`). The canonical worktree
was used **read-only** for `.stage-b-build/`; `git status --porcelain` there showed only the four
pre-existing untracked entries (`.agents/`, `.stage-b-build/`, `docs/gate0/runs/`, `macos/stage_b/.build/`)
before **and** after this lane's work — **no mutation by this lane**.

**Scratch hygiene:** the one write I made outside git was `/tmp/nfdtest/`, created and then
`rm -rf`'d within this session, purely to probe APFS normalization/case behaviour (§7.3). No repository
file, no bundle, no artifact was created, copied, re-hashed-then-mutated, signed, or built.

---

## 3. Read scope and files inspected

| Path | What was taken |
|---|---|
| `docs/superpowers/specs/2026-09-20-gate0-recovery-evidence-dag-design.md` (774 lines) | full read; §3, §4, §5, §6, §7, §8, §9, §10, §11, §12, §13, §14.2 |
| `docs/audits/2026-09-20-gate0-recovery-evidence-architecture-reset-review.md` | §8.4–§8.5, §6 guarantee table |
| `docs/agent-runs/run-20260920-gate0-recovery-evidence-dag-spec-final-review/ledger.md` | `P-MB-14`, `U-12`, `U-10` rows |
| `scripts/stage-b-build-app.sh` (23 lines) | full |
| `scripts/stage-b-signed-controller.py` (33 999 B) | header, `sha256_path`, `absolute`, `app_executable`, `inspect_signature`, `main`, `write_run_evidence`, `build_v2_receipt` |
| `scripts/verify-stage-b-sandbox.py` (26 188 B) | `verify_v2_receipt`, `verify_v3_receipt`, `_verify_legacy`, `_verify_v3_surface`, `main` |
| `scripts/run-stage-b-feasibility.sh`, `scripts/stage-b-render-entitlements.py` | full |
| `scripts/target-safety-validate.py` | C07 validator, `configuration_binding` writer |
| `src/gate0/identity.py` | full |
| `.gitignore` | full |
| `.stage-b-build/StageBSandboxRunner.app/Contents/_CodeSignature/CodeResources` | parsed as a plist |
| `.stage-b-build/StageBSandboxRunner.entitlements`, `codesign-entitlements.txt`, `designated-requirement.txt`, `host-discovery.json` | read / hashed (read-only) |
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json` | C07 row + `configuration_binding` |
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` | C07 row + digest |
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` | C07 row + digest |

Spec identity at base: **MEASURED** `sha256 = ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42`, 774 lines.

---

## 4. Re-verification of the measured basis (do not trust — re-measure)

Every claim handed to this lane was re-measured. Results:

| # | Claim | Result | Evidence |
|---|---|---|---|
| M1 | `verify-stage-b-sandbox.py:438–454` is a hard `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED` stub | **CONFIRMED** | **MEASURED** `grep -n V3_CERTIFICATION_WALK_NOT_YET_WIRED scripts/verify-stage-b-sandbox.py` → `453`. Function `verify_v3_receipt` spans `:438–454`; its only non-error return is `{"status": "NEEDS_WORK", …, "promoting": False}`. |
| M2 | `derive_stage_b_v3_verdict` has no production caller | **CONFIRMED** | **MEASURED** `grep -rn derive_stage_b_v3_verdict --include=*.py .` → definition `src/gate0/feasibility/macos_stage_b_verdict.py:1558`; all other hits are under `tests/gate0/unit/`. Zero hits in `scripts/` or non-test `src/`. |
| M3 | The verifier CLI has no app/bundle argument | **CONFIRMED** | **MEASURED** `scripts/verify-stage-b-sandbox.py:529–542` — args are `receipt`, `--repeat-receipt`, `--allow-real`, `--os-evidence-capture`, `--target-safety-artifact`, `--now`, `--certification-surface`. No `--app`, `--bundle`, or `--entitlement-inventory`. |
| M4 | `ENTITLEMENT_ALLOWLIST_VIOLATION` occurs in no `.py` file | **CONFIRMED** | **MEASURED** `grep -rn ENTITLEMENT_ALLOWLIST_VIOLATION .` → every hit is under `docs/` (spec, audits, lane memos). Zero `.py` hits. **Correction to the handed claim:** the spec *does* now define the code at `:606` in §11.1 and bind it to `P16` at `:293`; the review's `P-MB-10` complaint that it was absent from the vocabulary is **no longer true of this revision**. The code is *defined and unbound to any implementation* — that is the accurate statement. |
| M5 | The only tracked `C07_entitlement_inventory` `PASS` names a source path whose bytes do not hash to the recorded digest (`LD-6`) | **CONFIRMED and NARROWED** | **MEASURED**, see §4.1. |
| M6 | `--app` is a required caller-supplied path (`:544`); `before`/`after = sha256_path(app)` (`:575`, `:615`); `SIGNED_APP_MUTATED` on divergence (`:617`); `sha256_path` (`:89`) hashes relative names + recursive file digests only | **CONFIRMED** | **MEASURED** by line-number grep; semantics confirmed by reading `:89–105`. |
| M7 | `stage-b-build-app.sh` signs with `codesign --force` into `${STAGE_B_BUILD_ROOT:-<root>/.stage-b-build}/StageBSandboxRunner.app` | **CONFIRMED** | **MEASURED** `stage-b-build-app.sh:4,9,10,16,19`. `:10` is `mkdir -p "$BUILD_ROOT"`; `:16` is `mkdir -p "$APP/Contents/MacOS"`; `:19` is `codesign --force`. **No cleanup, no exclusivity, no removal of a prior bundle.** |
| M8 | **New — the app's entitlements and the standalone entitlements file are *semantically* equal but *byte*-unequal** | **NEW FINDING** | **MEASURED**, see §4.2. |
| M9 | **New — the `P8` B1 constant is exactly reproducible at this base from the retained bundle** | **NEW FINDING** | **MEASURED**, see §4.2. |
| M10 | **New — `CodeResources` seals zero individual resource files; `Info.plist` is an explicit omit rule** | **NEW FINDING** | **MEASURED**, see §4.3. |
| M11 | **New — `.stage-b-build/` is not git-ignored** | **NEW FINDING** | **MEASURED** `git check-ignore -v .stage-b-build/host-discovery.json` → exit 1, no output; `git status --porcelain` → `?? .stage-b-build/`. `.gitignore` contains no `.stage-b-build` line. |
| M12 | **New — `app_sha256_before/after` are written to `controller-summary.json` and compared to nothing** | **NEW FINDING** | **MEASURED** `grep -rn "app_sha256_before\|SIGNED_APP_MUTATED" --include=*.py --include=*.sh .` → only `stage-b-signed-controller.py:617,623`. No expected-value constant, no consumer. |
| M13 | **New — the controller never reaches the v3 surface, so no v3 predicate can fire in production today** | **NEW FINDING** | **MEASURED** controller `:557` sets `--verifier-wrapper` default to `run-stage-b-feasibility.sh`; that script (`:16,18`) invokes `verify-stage-b-sandbox.py` with **positional receipts only** and never passes `--certification-surface v3`, whose default is `legacy` (`verify-stage-b-sandbox.py:540`). A v3 envelope therefore lands in `_verify_legacy`, whose `else` raises `INVALID_SCHEMA_VERSION` → exit 20. |
| M14 | **New — `C07`'s validator accepts a caller-supplied inventory path and records a digest with no expected-value comparison** | **CONFIRMED (review claim independently reproduced)** | **MEASURED** `scripts/target-safety-validate.py:123–152`; the digest is computed from whatever path the caller passes and written to `configuration_binding.entitlement_inventory_digest` at `:235`. No reader of that field exists anywhere outside `docs/`. |

### 4.1 `LD-6`, measured precisely

**MEASURED**

```
$ shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
$ git ls-files --error-unmatch .stage-b-build/StageBSandboxRunner.entitlements
error: pathspec ... did not match any file(s) known to git
```

| Record | Path | Tracked? | Recorded digest | Bytes at that path today |
|---|---|---|---|---|
| `docs/gate0/target-safety/stage-b-synthetic-resolver-probe-invalid.target-safety-validation.json` (`C07` = `PASS`) | `<worktree>/.stage-b-build/StageBSandboxRunner.entitlements` | **YES** (in-repo doc) | `c6e5d058…a0e4` | `3a2c93d0…8aa1` — **MISMATCH** |
| `docs/gate0/runs/run-20260915-stage-b-c2-v3-prelive/target-safety-artifact.json` (`C07` = `PASS`) | — (`source` empty) | **NO** (`docs/gate0/runs/` untracked) | `3a2c93d0…8aa1` | matches the *standalone file* |
| `docs/gate0/macos-stage-b-c2-v2-receipt.md` (`C07` = **PASS**, prose) | — | **YES** | `c6e5d058…a0e4` | n/a |

**Narrowing the handed claim (MEASURED, important).** `c6e5d058…a0e4` is **not** a bogus value. It is
exactly the digest of the *verifier-derived extraction* byte stream, and it equals the spec's `P8` B1
constant at `:285`. The mismatch is a **category error**, not a fabrication: a tracked record labelled
with a *file path* carries the digest of the *codesign extraction* of the signed bundle, which is
byte-unequal to the file at that path (M8).

**Consequences (EDITORIAL_INFERENCE).**

1. `LD-6` is **more severe** than "a stale digest nothing can detect": it is a **live, byte-level
   two-representation ambiguity in the same governing check**. `P8` (spec `:285`) binds B1 to the
   extraction; `C07` (target-safety validator) binds the *same* semantic policy to the source file.
   The two constants differ (`c6e5d058…` vs `3a2c93d0…`) for identical policy. Neither node records
   *which* byte stream is authoritative, so a reader cannot say whether a divergence is policy widening
   or a serialization change.
2. `P8`'s B1 is therefore **not a stable baseline**: it is a digest over a `plistlib`-reserialized
   compact XML that `codesign` produces. A `codesign`/`CoreEntitlements` version change that alters
   whitespace or key order changes `sha256(S8)` with **zero** policy change, producing a **false**
   `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE`. Symmetrically, a real widening that happens to
   reserialize to the same bytes is not expressible, so the false-negative direction is closed — but
   the false-positive direction is wide open and will be read as a security event.
3. **This is fixable at Tier-0/1 for a few lines:** the *derivation protocol* (which bytes of which
   output stream) must be a pinned normative constant, exactly as the anchor set is (`I-2`).

### 4.2 `P8`'s B1 constant IS reproducible at this base — and here is the exact derivation

**MEASURED.** Against the retained read-only bundle:

```
sha256(.stage-b-build/StageBSandboxRunner.entitlements)                        = 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1  (803 B)
sha256(.stage-b-build/codesign-entitlements.txt as-is)                         = 93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866  (1861 B)
sha256(codesign-extraction.txt with `warning:` lines stripped)                 = 2eb06ff44789d12eee7f8998…                                        (1773 B)
sha256(bytes from first `<?xml` through `</plist>` inclusive + "\n")            = c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4  (768 B)  <-- B1
```

`plistlib.loads(extraction) == plistlib.loads(standalone_file)` → **True**; byte equality → **False**.

**Interpretation (EDITORIAL_INFERENCE).**

- **Uplift to the review's §8.4:** the `P8` B1 baseline is **not** unrecoverable. It is recoverable at
  the frozen base from the retained local bundle, and it is derivable by a one-line rule. The spec's own
  clause ("`stdout` only", `:98`) is **consistent** with this derivation — the `codesign-entitlements.txt`
  file merely interleaves the stderr warning.
- **This strengthens the case that `P-MB-14` is the *only* architectural blocker here**, and that the
  `LD-6` digest mismatch is a **derivation-protocol** defect, not a missing artifact.
- **But it also means `S8` has two competing byte-stream candidates and the spec names neither
  operationally.** `P8` says "the verifier-derived extraction"; §3.1 says "`codesign -d --entitlements :-`,
  stdout only"; the *recorded* `C07` digest in the tracked receipt hashes the **compact** extraction while
  the tracked PASS's `source` names the **pretty** file. That is the contradiction `U-12`/`P-MB-14`
  needs resolved, and it is invisible until you hash all three byte streams.
- `P8` therefore **does detect** a value-level widening (its whole purpose) **and** will **also** fire on
  a benign reserialization. A fail-closed predicate that fires on honest runs is an `MB-4` violation
  ("a predicate must not be bound to a stage where its condition is false on a correct run") — the exact
  defect class §3.3 claims to have carried forward as a *correction*.

### 4.3 What the signature actually seals, measured

**MEASURED** — parsed `Contents/_CodeSignature/CodeResources`:

```
top keys            : ['files', 'files2', 'rules', 'rules2']
files  entries      : 0
files2 entries      : 0
rules2 (13)         : '^(Frameworks|SharedFrameworks|PlugIns|Plug-ins|XPCServices|Helpers|MacOS|Library/(Automator|Spotlight|LoginItems))/' -> {'nested': True, 'weight': 10.0}
                      '^Info\\.plist$'  -> {'omit': True, 'weight': 20.0}
                      '^PkgInfo$'       -> {'omit': True, 'weight': 20.0}
                      '^Resources/'     -> {'weight': 20.0}
                      '^(.*/)?\\.DS_Store$' -> {'omit': True, 'weight': 2000.0}
                      '^[^/]+$'         -> {'nested': True, 'weight': 10.0}
                      ...
```

**MEASURED** — `codesign-entitlements.txt` self-report:

```
CodeDirectory v=20400 size=892 flags=0x0(none) hashes=16+7 location=embedded
Sealed Resources version=2 rules=13 files=0
CDHash=7620baf7f1883f4778da1f1b4d99d7b54b5e11cc
TeamIdentifier=VF4LJB772J
```

**MEASURED** — bundle member inventory (read-only):

```
DIR                 Contents
file 0644 514 B     Contents/Info.plist
DIR                 Contents/MacOS
file 0755 279856 B  Contents/MacOS/StageBSandboxRunner
DIR                 Contents/_CodeSignature
file 0644 2200 B    Contents/_CodeSignature/CodeResources
(no symlinked members; no empty directories; no xattrs inspected)
```

**Conclusions (EDITORIAL_INFERENCE, grounded in the two measured facts above).**

| Member | Signature-sealed? | Basis |
|---|---|---|
| `Contents/MacOS/StageBSandboxRunner` | **YES** — the CodeDirectory's `hashes=16+7` covers the main executable's page hashes and its `LC_CODE_SIGNATURE` | CodeDirectory exists, `Format=app bundle with Mach-O thin (arm64)`, `hashes=16+7` |
| `Contents/_CodeSignature/CodeResources` | **YES** as part of the code-signature blob; its *contents* seal **zero** files | `files=0` / `files2=0` |
| `Contents/Info.plist` | **NO** as a *resource* (`'^Info.plist$' → omit`) — but its **parsed** keys are bound through the CodeDirectory's signed `Info.plist` slot (`Info.plist entries=5`), and `CFBundleIdentifier` is additionally pinned by the designated requirement | `omit` rule + `Info.plist entries=5` + `identifier "org.…stageb"` in the requirement |
| any **other** member (e.g. an added `Contents/Resources/x`, `Contents/Helper`) | **NO** on the tree-hash evidence — `files=0` and there is no nested code in this bundle | `Sealed Resources … files=0` |

- **Adding a new member to this bundle does not break the tree-hash signature** in the strong sense: no
  `files`/`files2` entry is invalidated. **However, `codesign --verify --strict` *does* walk
  `Contents/Frameworks/`, `Contents/PlugIns/`, `Contents/XPCServices/`, `Contents/Helpers/` and verify
  nested code** (the `'nested': True` rules), so unsigned code added there **would** fail — and
  `--strict` also fails on a bundle whose structure violates layout rules. **MEASURED fact:** `files=0`.
  **EDITORIAL_INFERENCE:** "adding a member breaks the signature" is **false as a general statement** and
  must not be used as the enforcement mechanism. **NOT_OBSERVED:** I did not run `codesign --verify` after
  adding a member (prohibited: that would be an attack execution).
- **The load-bearing consequence for this lane:** the *only* identity over the whole tree that exists
  today is `sha256_path` (`stage-b-signed-controller.py:89`), a **producer-side** digest that is
  **discarded** (M12). The signature seals the executable, not the tree.

---

## 5. Candidate architectures — adversarial assessment (OPTION A … D5)

Definitions used throughout. All three design principles are kept separate, per the lane contract:
**(A) PATH** — a producer-authored path is not identity. **(B) OBJECT IDENTITY** — a verifier-computed
digest is identity only for the bytes actually measured. **(C) RETAINED EVIDENCE** — a later auditor can
re-measure only if the bytes remain durably retained.

| Candidate | What it actually adds | Attacks it **closes** (vs today) | Attacks it **cannot** close | Honest verdict |
|---|---|---|---|---|
| **A** — retained signed-bundle snapshot (generation-scoped immutable archive) | **(C)** retention: bytes survive the generation | `D9` (archive-vs-tree ambiguity, if the tree digest is defined *at capture*, before archiving); gives the later auditor something to re-measure; removes the "no durable home" gap (`R10`/`OD-9`) | `D1`, `D2`, `D4` — the snapshot is taken **after** `N4`, by the same orchestration that could have swapped; it freezes *whatever was there*, not *what `N4` produced* | Necessary for **(C)**; **insufficient for (B)**. **MEASURED** precedent: `scripts/stage-b-signed-controller.py:89` already has a tree digest but writes it nowhere → A alone reproduces today's defect with extra disk. |
| **B** — local CAS outside tracked evidence | **(C)** with content-addressing; package records CAS id + tree digest + provenance + retention policy | `D4` (a CAS id is a function of the bytes, so "manifest from A, extraction from B" becomes a *visible* two-id state rather than an invisible one); `D9` if the CAS id is over the **tree** and the archive id is recorded separately; `D11` partially (a read-only CAS root defeats write-through aliases) | `D1` if the CAS ingest happens after the swap window; `D2` (the producer still chooses *which object* to ingest) | **Best retention option**, but its identity claim is only as good as *when* ingest occurs. Ingest **must** be the last action of `N4` and must be `O_EXCL`. |
| **C** — identity manifest only, no bytes | **(B)** for the *measured* object, at measurement time | Nothing new: it *relocates* the existing `S9` self-reference into a file. `D1`/`D4` remain undetectable after the fact because the bytes are gone. | `D1`, `D2`, `D3`, `D9` (no bytes ⇒ no re-measure ⇒ **(C) violated**), `D6` | **Rejected on its own.** A manifest with no retained bytes cannot satisfy **(C)** and converts "undetectable" into "permanently undetectable". Its one correct insight is the **member tuple** (§6, `EP-2`), which should be stolen and used inside A/B/D5. |
| **D1** — atomic rename/seal into a verifier-owned dir | **(A)**: the identity-bearing path becomes verifier-chosen | `D2` (**structurally**: there is no caller `--app` to subvert); `D5` (a fresh `O_EXCL`/`rename(2)` into a **new** generation directory cannot land on `N-1`'s object); `D7` (no caller-supplied string reaches the comparison) | `D1` (the *content* can still be swapped inside the sealed dir before `N5`), `D11` (a mount over the dir) | **Strongest cheap win.** Converts `D2`/`D5` from *detected* to **impossible by construction**. |
| **D2** — APFS `clonefile` then content identity | **(C)** cheaply (COW, no space) | `D9` (a clone preserves bytes exactly at clone time) | **None of `D1`/`D4`**: a clone is a *snapshot of whatever existed at clone time* — same window as A. Clone has no cryptographic identity of its own; the identity is still `EP-2`. | Acceptable as a *retention mechanism*, never as an *identity* mechanism. |
| **D3** — build directly into a verifier-owned sealed destination | **(A)+(B)**: there is no second path, so no *re-pointing* exists | `D2` **structurally**; `D5` **structurally** (the destination is created for this generation and only this generation); `D7` **structurally**; `D13` partially (the tree is built by this generation only) | `D1` (in-place mutation inside the destination), `D4`, `D10` | **The only candidate that makes `D2`/`D5`/`D7` unrepresentable rather than detected.** Cost: the build script must stop hard-coding `$BUILD_ROOT/StageBSandboxRunner.app` (`stage-b-build-app.sh:9`) and must receive the destination from the verifier. **This is `EP-1`.** |
| **D4** — fd/inode handoff | **(A)** at the object level | `D1` **only if** the identity digest is computed **once** over the fd at `N4` and `N5` reads **the same fd** (not a re-open). Even then: the bytes behind an open fd **are mutable in place**. | `D1` (mutate-through-fd), `D12` | **Weaker than it looks.** An fd pins the *inode*, not the *bytes*; a same-inode write is invisible to an fd-based identity. Useful only combined with `st_ino`+`st_dev`+`EP-2` **and** an exclusivity guarantee. **MEASURED:** no `st_ino`/`st_dev`/`lstat` use exists anywhere in `src/` or `scripts/` today (`grep -rn "st_ino\|st_dev\|os.lstat" --include=*.py src/ scripts/` → no hits). |
| **D5** — deterministic tar + digest | **(C)** with an explicit two-level identity | `D9` **if and only if** both (i) the **tree** identity and (ii) the **archive** identity are recorded and `P` requires `archive ⇒ recorded tree == measured tree`. Otherwise D5 *creates* `D9`. | `D1`, `D2`, `D4` | Only correct when the tree digest is taken **before** archiving and the archive digest is *additive*, never *substitutive*. `tar` round-trip normalizations (mtime, modes, xattrs, hardlink coalescing, `pax`/`gnu` header choice) are real and must be **excluded from the identity subject** by construction. |

**Cross-cutting (EDITORIAL_INFERENCE).** Every candidate listed above is an **orchestration-level**
mechanism. All of them are executable by the same agent that produced the bundle. Therefore **no
candidate in A…D5 can make `D1` impossible by construction**; the strongest achievable claims are
`DETECTED` (via `EP-2` + `EP-5`) or `STRUCTURALLY ABSENT` for the *path/plumbing* attacks
(`D2`, `D5`, `D7`) via `D3`/`D1`.

---

## 6. Minimum predicate set (ordered by cost)

Every predicate is stated as a machine-checkable condition with a named failure code. `IMPOSSIBLE`
below means *no representable state reaches the attack*; `DETECTED` means the state is representable
and a check fires. Costs: **Tier-0** = checkable with tooling that exists today, no new runtime code
beyond the check itself; **Tier-1** = requires new implementation in `scripts/`/`src/` before the check
can fire.

### `EP-1` — Verifier-owned exclusive bundle destination *(Tier-1)*

**Check.** The verifier computes the bundle root itself as
`<sealed_root>/<generation_id>/StageBSandboxRunner.app`, where `<sealed_root>` is a normative constant
outside `$BUILD_ROOT`, `<generation_id>` is the `P12` identity, and the directory is created with
`O_EXCL` / `mkdir`-without-`parents`-and-without-`exist_ok`. `N4` receives the destination as an
**input**; no caller-supplied `--app`, no `${STAGE_B_BUILD_ROOT}` default, and no `mkdir -p`
(`stage-b-build-app.sh:10,16`) may be on the path. Failure: `BUNDLE_DESTINATION_NOT_VERIFIER_OWNED`.

**Binds.** **PATH** + **(A)**.
**Converts to IMPOSSIBLE.** `D2`, `D5`, `D7`.
**Necessity.** Omit it and `D2` stays open **by construction**: `--app` is `required=True`
(`:544`) and `SIGNED_APP_MUTATED` only compares the *same caller path to itself*, so a swapped-but-stable
bundle passes (`summary["status"]="PASS"` at `:623`). `D5` stays open because `mkdir -p` +
`codesign --force` in place is an idempotent overwrite (`stage-b-build-app.sh:10,16,19`), so an
`N-1` bundle at the same derived path is indistinguishable from an `N` bundle.

### `EP-2` — Verifier-computed, self-inclusive member identity over the live tree *(Tier-0 to write, Tier-1 to wire)*

**Check.** A single canonical serialization of the tuple set
`{(rel_path, entry_type, content_sha256)}` for **every** entry under the bundle root, where
`entry_type ∈ {regular, symlink, directory-getting-its-own-record}` and `rel_path` is
**normalization-pinned** (see `EP-2b`). `content_sha256` for a symlink is the digest of the **link
target string**, never the resolved target's bytes. `EP-2` is computed by the verifier and the resulting
digest **is** `S9`. Failure: `SIGNED_APP_IDENTITY_UNMEASURED`.

**`EP-2b` (part of the same predicate, zero extra cost).** Member names are compared after a pinned
Unicode normalization (NFC) and case-folded **only if** the containing volume reports
case-insensitivity; the identity record states which rule was applied. Failure:
`BUNDLE_MEMBER_NAME_AMBIGUOUS`.

**Binds.** **OBJECT IDENTITY** + **(B)**.
**Converts to DETECTED.** `D1`, `D3`, `D6`, `D8`, `D13`, and the extraction half of `D4`.
**Necessity.** Omit it and there is **no** whole-tree identity at all; the signature seals the
executable and zero resource files (M10), so `D3`'s added member and `D6`'s symlinked `MacOS` entry are
invisible.
**Why `EP-2b` is not optional — MEASURED:** on this host the root volume is APFS and **case-insensitive
and normalization-insensitive**. Creating `café.txt` (NFC) and probing the NFD string returns
`exists() == True` with a **real inode** (`st_ino=96404443`); `Path('CAFÉ.TXT').exists()` is also `True`.
Two distinct path *strings* therefore name one object, and directory enumeration can return either
representation. A digest that concatenates raw `str(relative_path)` bytes is **not** a function of the
object alone.

### `EP-3` — The tree identity is the *only* subject; no second read re-derives it *(Tier-0, procedural-but-mechanical)*

**Check.** `S9` is computed **exactly once**, by the verifier, over the sealed object; every other node
that names the bundle (`S8`'s derivation, `S12`, `S10`) **references** `S9`'s digest rather than
recomputing a bundle digest. A recomputation is permitted only if its value is compared to the record
and a mismatch is fatal. Failure: `BUNDLE_IDENTITY_RECOMPUTED_DIVERGENT`.

**Binds.** **(B)**.
**Converts to DETECTED.** `D1`, `D10`.
**Necessity.** This is the **direct repair of `P-MB-14`/`U-12`**. `P9`'s clause "`S9`'s per-file digest
set equals the verifier's own read of that same bundle" (spec `:286`) compares a verifier-derived value
to a verifier-derived value. Without `EP-3`, `S8` and `S9` may be measured from **different reads** of
the filesystem and nothing in the graph notices — which is exactly what `D10` (TOCTOU) exploits
without any attacker at all.

### `EP-4` — Retention branch that is mechanically real, and a frozen destination that names it *(Tier-1)*

**Check.** The package must record, for the bundle object: `(tree_digest, retention_class, retention_home)`
where `retention_class ∈ {IN_PACKAGE, CAS_OBJECT, ARCHIVE_OBJECT}` and the auditor's re-resolution is a
checkable command. If `retention_class = ARCHIVE_OBJECT`, the record carries **both** `tree_digest`
(measured **before** archiving) and `archive_digest`, and `P` requires
`tree_digest == <measured from retention_home>`. If `retention_class = IN_PACKAGE`, `.stage-b-build/` and
any build-products path are **mechanically excluded** (not merely prose-excluded). Failure:
`BUNDLE_EVIDENCE_NOT_RETAINED` / `BUNDLE_ARCHIVE_TREE_MISMATCH`.

**Binds.** **(C) RETAINED EVIDENCE**.
**Converts to DETECTED.** `D9`; gives `D1`/`D4` a *post-hoc* auditor surface where today there is none.
**Necessity.** Omit it and §7.4's "two-branch rule" cannot resolve `S9` at all: `S8`/`S9` are declared to
live under branch (a) (spec `:358`) but `S9` is a **digest of a directory**, not a tracked path, and
`.stage-b-build/` is **not** mechanically excluded (M11: `git check-ignore -v .stage-b-build/…` → exit 1).
**MEASURED** proof that the exclusion is prose-only today: `git add -A .stage-b-build/` would stage the
signed bundle, the raw `host-discovery.json`, and the entitlements file — the exact PII vector §10.3
forbids and the exact retention §7.4 forbids. Nothing in `stage-b-build-build-app.sh`, the package rule,
or `.gitignore` stops that.

### `EP-5` — Verifier re-read of the *signature* at measurement time, bound to the retained `S4` derived values *(Tier-1)*

**Check.** At `N5`, the verifier (i) runs `codesign --verify --strict`, (ii) reads `CDHash`,
`Authority`/team identifier, bundle identifier and designated-requirement form, and (iii) requires them
to equal the values in `S4`/`S10` **and** to be consistent with `EP-2`'s tree. Failure:
`SIGNING_IDENTITY_DRIFT` (exists in `S4`/`S18` today: `inspect_signature` at
`stage-b-signed-controller.py:157–189` already extracts these).

**Binds.** **OBJECT IDENTITY** (as a *second, independent* identity axis) + **(B)**.
**Converts to DETECTED.** `D12`, `D8` (partially).
**Necessity.** `EP-2` is content-only: an attacker who re-signs *the same bytes* with a different
identity produces an **unchanged** `EP-2` digest, so re-signing is invisible to the only tree identity
in the graph. `EP-5` is the only predicate that sees the signing identity axis. **MEASURED:** the
machinery exists (`inspect_signature` reads `Authority=`, team id, designated requirement) but the
extracted `signing`/`bundle` records are passed to `build_v2_receipt` and compared to **supplied
metadata only** (`:594–597`) — never to an independently resolved expected value.

### `EP-6` — Output-root provenance with a single recorded source *(Tier-1)*

**Check.** The effective output root used by the build has **exactly one** recorded source; the value in
`S3` equals it; and the check that establishes this is `OUTPUT_ROOT_AMBIGUOUS`'s evaluator (spec `:600`),
not a producer boolean. Failure: `OUTPUT_ROOT_AMBIGUOUS`.

**Binds.** **PATH** (as a *value*, not as identity).
**Converts to DETECTED.** `D14`.
**Necessity.** `P9` (spec `:286`) derives its measurement target from "`S3`'s recorded output root" and
in the same sentence forbids "a producer-authored … path". `S3` is `owner: producer` (spec `:93`), and
§10.2 says `S3` independently records the effective root **and its source**. So `P9` **as written is a
contradiction**: its only input is the very artifact class its own final clause excludes. `EP-6` is the
minimal repair that does **not** require a new node.

### `EP-7` — Inode/device and (optionally) fd binding across the `N4`→`N5` window *(Tier-0)*

**Check.** Record `(st_dev, st_ino)` for the bundle root and for each member at `N4` completion; require
equality at `N5`. Failure: `BUNDLE_OBJECT_REPLACED`.

**Binds.** **(A)** at the object level.
**Converts to DETECTED.** `D1` (replacement), `D10` (replacement between reads).
**Necessity.** Cheap and it closes the *replacement* form of `D1` cheaply (a rename-over or a fresh
`mkdir -p` + `codesign --force` changes the inode). **It does NOT catch in-place same-inode
modification** — `st_ino` is unchanged by a `write(2)` to an existing file. Recorded honestly as a
partial control. **MEASURED:** no `st_ino`/`st_dev`/`lstat` usage exists today anywhere in `src/` or
`scripts/`.

### `EP-8` — Archive-vs-tree distinction is explicit, never substitutive *(Tier-0)*

**Check.** Two distinct recorded digests with distinct names; a pinned archive format
(`--format=pax`, sorted names, `--mtime` pinned, `--owner=0 --group=0 --numeric-owner`, no xattr
capture, hardlinks forbidden or explicitly recorded); and a predicate that recomputes the tree digest
**from the extraction** and requires equality with `EP-2`'s recorded value. Failure:
`BUNDLE_ARCHIVE_TREE_MISMATCH`.

**Binds.** **(C)** + **(B)**.
**Converts to DETECTED.** `D9`.
**Necessity.** Omit it and an archive digest silently substitutes for a tree digest: `tar`
round-trips normalize `mtime`, permission bits, owner, and xattrs, and coalesce hardlinks. A recorded
digest over the **archive** then does not identify the **tree** an auditor re-extracts.

**Ordering and count.** Eight predicates, ordered by cost:
`EP-2` (Tier-0) → `EP-8` (Tier-0) → `EP-7` (Tier-0) → `EP-3` (Tier-0/mechanical) → `EP-1` (Tier-1) →
`EP-6` (Tier-1) → `EP-5` (Tier-1) → `EP-4` (Tier-1).
**Four are Tier-0** (`EP-2`, `EP-3`, `EP-7`, `EP-8`), **four are Tier-1** (`EP-1`, `EP-4`, `EP-5`, `EP-6`).
**Minimum sufficient core = `{EP-1, EP-2, EP-3, EP-4}`.** `EP-5`, `EP-6`, `EP-7`, `EP-8` are strictly
additive and each closes exactly one attack that the core leaves open (`D12`; `D14`; the replacement
form of `D1`/`D10`; `D9`).
**EDITORIAL_INFERENCE — do not reduce below four.** `EP-1` alone leaves `D1` open; `EP-2` alone is
self-referential (that is `U-12`); `EP-4` alone is retention with nothing to retain *as*; `EP-3` alone
records an unbound value. Each of the four is load-bearing for a different design principle, which is
precisely why the lane contract forbids collapsing (A)/(B)/(C).

---

## 7. Attack table — `D1`…`D14`

Column meanings: **Stops it** = the candidate(s) that reduce the attack; **Exact check** = the
machine-checkable condition; **Exists today?** = `MEASURED` presence in the repository at
`59b8bfae`; **Residual** = what remains open even with the check.

| # | Attack | Candidate that stops it | Exact check | Exists today? (MEASURED) | Residual |
|---|---|---|---|---|---|
| **D1** | **Swap bundle after build**, same path | **D3/`EP-1`** removes the *path* freedom; `EP-2`+`EP-7` **detect**; `A`/`B`/`D5` only **retain whatever was swapped in** | `EP-2` tree digest compared across the `N4`→`N5` window, plus `(st_dev, st_ino)` equality | **N** — **MEASURED** `sha256_path` exists (`:89`) and is computed twice (`:575`,`:615`) but the *values go nowhere*: `grep -rn "app_sha256_before\|SIGNED_APP_MUTATED"` → only `:617,:623`; `controller-summary.json` is written into the caller's output root and read by **no** runtime code (only two integration tests) | **Cannot be prevented by construction with any A…D5 candidate.** The verifier must read bytes at some instant; every instant after `N4` is swappable inside a mutable filesystem. Only **DETECTED**. A *preventive* claim requires the signed bytes to be captured at sign time by `codesign` itself — **NOT_OBSERVED** to exist, and `stage-b-build-app.sh:21,22` captures only the *metadata* streams, never the signed bytes. |
| **D2** | **Point the verifier at a different bundle** via `--app` (`:544`) or the `S3` output root | **`EP-1`** (IMPOSSIBLE — no `--app`, destination verifier-derived) + **`EP-6`** (DETECTED for the `S3` arm) | `EP-1`: destination constructed by the verifier; no `--app` argument exists. `EP-6`: `S3`'s recorded root has one source and it equals the build root | **N** — **MEASURED** `--app` is `required=True` (`:544`) and is the *only* source of the measured object; `absolute()` (`:107–112`) merely requires absoluteness and `.resolve()`s. `S3` (`RUN_CONFIG`) has no evaluator: `OUTPUT_ROOT_AMBIGUOUS` is **defined** (spec `:600`) but `grep` finds the token in **no** `.py` file | `EP-1` makes this impossible; **`EP-6` alone only detects** — a producer who controls both `S3` and the build invocation can make them agree on the *wrong* root, and `EP-6`'s check would pass. Therefore `D2`'s `S3` arm is **DETECTED at best** without `EP-1`. |
| **D3** | **Mutate one file after manifest generation** — which members are sealed? | **`EP-2`** (detects any member change) ; `EP-5` (detects signature-axis change) | `EP-2`: full member tuple set. Signature check: `codesign --verify --strict` | **N** for `EP-2`. Signature check **partially Y** — `inspect_signature` runs `codesign --verify --strict` (`:162`) → `SIGNATURE_NOT_VALID` (`:169`) | **`Info.plist` is NOT sealed as a resource** — **MEASURED** `rules2['^Info\\.plist$'] = {'omit': True}` and `files=0`/`files2=0`. Its *parsed* keys are bound through the CodeDirectory (`Info.plist entries=5`) and its identifier through the designated requirement, so `CFBundleExecutable`-style key substitution is constrained — but the **file bytes** are not in any `files` hash. **Adding a member leaves `files` still 0**, so "the signature catches it" is **FALSE for non-nested locations**. `Contents/Frameworks|PlugIns|XPCServices|Helpers` additions **would** be caught by `--strict`'s nested-code walk (`'nested': True` rules) — **EDITORIAL_INFERENCE from the measured rules**, not executed. |
| **D4** | **Cross-artifact splice**: manifest from bundle A, extraction from bundle B (`S8`←A, `S9`←B or vice versa) | **`EP-3`** is the load-bearing predicate; **`EP-2`** makes the splice *visible*; **`B`** (CAS id) makes it *stateful and checkable* | `S8` is derived from the same sealed object whose `EP-2` digest is `S9`, and the derivation is recorded to be from **that** `S9` value | **N** — **MEASURED** `S8` and `S9` are both ordinal 5 and are **mutually digest-independent by the spec's own rule** (spec `:109–110`, `:206–207`: "Nodes sharing an ordinal are mutually digest-independent"). Nothing binds them to one another. `P9`'s binding clause is self-referential. | **`D4` is the attack `P-MB-14`/`U-12` is *about*.** No candidate makes it **IMPOSSIBLE**: a splice is representable in every architecture that has two separately-derived measurements. The honest best is **DETECTED** — and only by `EP-3`, which requires binding `S8`'s derivation to `S9`'s object identity. **MEASURED** aggravating fact: the tracked `C07` `PASS` record already *is* a low-grade splice in the wild (§4.1: its `source` names a *file*, its digest is of an *extraction*), and nothing detects it. |
| **D5** | **Stale bundle reuse** (`N-1` at the same derived path) | **`EP-1`** (IMPOSSIBLE — fresh generation-scoped destination, no `mkdir -p`, `O_EXCL`) ; `EP-7` detects a stale inode | destination created exclusively; `(st_dev, st_ino)` recorded and compared | **N** — **MEASURED** `stage-b-build-app.sh:10` `mkdir -p "$BUILD_ROOT"`, `:16` `mkdir -p "$APP/Contents/MacOS"`, `:19` `codesign --force` in place. **No cleanup, no removal, no exclusivity.** A residual `N-1` bundle at `${STAGE_B_BUILD_ROOT}/StageBSandboxRunner.app` is reused verbatim if `swift build` fails *after* `mkdir -p` but the script `set -euo pipefail`s out — so more precisely: a stale bundle survives any run that does not reach `:17–19`, and `--force` overwrites in place when it does. | `EP-1` closes it **by construction**. Without `EP-1`, `EP-7` detects only the *replacement* case; an in-place re-sign over the stale bundle with fresh bytes is a legitimate `N` bundle and is undetectable — **and that is correct**, because it *is* the `N` bundle. The defect is the *absence of exclusivity*, not the reuse per se. |
| **D6** | **Symlink substitution** — member symlink, bundle path symlink, symlinked `Contents/MacOS` entry | **`EP-2`** (link-target-string digest + explicit `entry_type`) ; **`EP-1`** removes bundle-path symlink freedom | per-entry `entry_type == symlink` ⇒ digest the **link target**, never the resolved bytes; reject a symlinked `Contents/MacOS/StageBSandboxRunner` outright | **N** — **MEASURED** `sha256_path` (`:89`) selects members with `if p.is_file()`, which **follows symlinks** and then hashes the **target's bytes**. A symlink → `../evil` whose target has the same content hashes **identically** to a regular file. `app_executable` (`:122–126`) uses `is_file()` + `os.access(X_OK)` — also symlink-following. `absolute()` (`:107`) calls `.resolve()`, so a **symlinked bundle path** is silently canonicalized. | A symlink to a **different-content** target is caught by content hash; a symlink to a **same-content** target is invisible (`D13`). Nothing today records `entry_type`. **MEASURED:** the retained bundle has **no** symlinked members, so this is a *design* gap, not a live instance. |
| **D7** | **Path alias / normalization** — `..`, trailing slash, NFD vs NFC, case-insensitivity | **`EP-1`** (IMPOSSIBLE — no caller string participates) ; **`EP-2b`** | `EP-2b`: pinned Unicode normalization + declared case rule on member names | **Partially N** — **MEASURED**: `absolute()` (`:107`) requires absoluteness then `.resolve()`, which **collapses** `..`, trailing slashes, and symlinks *before* any comparison; so alias-vs-alias cannot defeat a comparison **because the comparison is of digests, not strings**. But **MEASURED on this host**: root is APFS, **case-insensitive and normalization-insensitive** — `Path('café.txt')` (NFC) created, `Path('cafe\u0301.txt')` (NFD) `.exists() → True` with a real inode `96404443`, and `Path('CAFÉ.TXT').exists() → True`. | **Two different `rel_path` byte strings can name one object**, and `sha256_path` concatenates exactly `str(relative).encode("utf-8")` — so the recorded identity depends on the **enumeration representation**, not on the object. Two bundles differing only in a member's name representation produce **different digests for the same object**, and `D13`'s flip side (different objects, same digest) is not reachable, but a **false `SIGNED_APP_IDENTITY_UNMEASURED`/drift** is. Only **DETECTED**, and today not even that. |
| **D8** | **Post-sign mutation** — mutate executable / delete member / add member; does `P18`/`S9` detect it? | **`EP-2`** (all three forms) ; `EP-5` (signature axis) | `EP-2` member tuple set; `EP-5` `codesign --verify --strict` + `CDHash` equality | **N** for `EP-2`. **Y-partial** for the signature: `SIGNATURE_NOT_VALID` (`:169`). **N/A distinct** for `P18`: `SIGNING_IDENTITY_DRIFT` is **defined** (spec `:603`) and appears in **no** `.py` file | **Executable mutation: DETECTED** (CodeDirectory `hashes=16+7` covers it; `--strict` fails). **Delete a member: effectively DETECTED for the executable, NOT DETECTED for a resource** (`files=0` — there is no resource to delete in this bundle; in a bundle with resources, `files2` would list them). **Add a member: NOT DETECTED by the signature** in non-nested locations. `S9`'s digest **is** recomputed at measurement time by `sha256_path` (`:615`) — and it binds **only the bytes of the bundle at that path at that instant**; that is exactly the self-reference `U-12` names. `P18` is **unimplemented**, so signing-identity drift is not detected at all today. |
| **D9** | **Archive/re-extraction mismatch** — recorded digest covers the ARCHIVE or the TREE? | **`EP-8`** (mandatory two-digest distinction) ; **`A`/`B`/`D5`** only if they adopt it | `tree_digest` measured **before** archiving and independently recomputable from the extraction; `archive_digest` recorded as a **separate** field | **N** — **MEASURED:** no archiving code exists on the identity path at all. `grep` for `tar`/`archive`/`clonefile` in `scripts/stage-b-signed-controller.py` → none. `sha256_path` (`:89–105`) hashes the **tree**; there is **no** archive digest, no `--format`/`--mtime`/owner pinning, and no xattr or mode capture | **Today the question is unanswerable because neither digest is recorded anywhere.** The residual once `EP-8` lands: `tar` round-trip normalizations are *excluded from the identity subject by construction*, so they cannot cause a mismatch — but any **unpinned** `tar` implementation choice (pax vs gnu, long-name encoding) makes the *archive* digest non-reproducible across hosts. Only **DETECTED**, and the fix is to demote the archive digest to non-identity metadata. |
| **D10** | **TOCTOU** between identity computation and the measurement read | **`EP-3`** (single-read discipline) ; `EP-7` (replacement detection) ; **`D4`-fd handoff only if the *same* fd is used** | `S8` and `S9` derived from one sealed object within one predicate evaluation; any second read must be compared to the first and divergence is fatal | **N** — **MEASURED:** the controller calls `sha256_path(app)` at `:575` and again at `:615`, and between those two calls it **launches the app twice** (`run_attempt`, `:609–613`) via `subprocess`. `inspect_signature` (`:162–165`) performs **four additional** `codesign` reads. That is **six+ independent reads of the same mutable tree** with **no** binding between them. The only comparison (`:617`) is a *coarse after-the-fact* net | **This is a live TOCTOU surface, and it is *not* an attack — it is the normal code path.** `EP-3` reduces it to a single read; `EP-7` catches replacement. **The residual cannot be closed**: even one read is followed by the verifier deriving `S8` from a *different* tool invocation (`codesign -d`), so a read-vs-derivation race remains. Only **DETECTED**. |
| **D11** | **Hardlink / mount tricks** inside or over the sealed destination | **`EP-1`** (verifier-owned root) + **`EP-2`** (content identity, so a hardlink contributes its content) + **`EP-7`** (`st_dev` detects a mounted-over root) | `st_dev` of the sealed root is the expected device; a member with `st_nlink > 1` is recorded and rejected or explicitly bound | **N** — **MEASURED** no `st_dev`/`st_ino`/`st_nlink`/`lstat` use anywhere in `src/` or `scripts/`. Hardlink identity is a non-issue **for content hashing** (a hardlink's bytes are the same bytes) but **is** an issue for two other things: (i) `EP-2` cannot distinguish a hardlinked member from a copied one, and (ii) a hardlink to a file **outside** the bundle means mutating it mutates outside evidence | **Partially benign, partially open.** A mount over the sealed root is detected by `st_dev` **only if** `st_dev` is recorded and compared — and `st_dev` is **not** stable across a re-mount, so the comparison must be *within one evaluation window*, which is exactly the TOCTOU window of `D10`. Only **DETECTED**. |
| **D12** | **Re-sign the same bytes with a different identity** | **`EP-5`** is the **only** predicate that sees this; `EP-2` is blind to it | `CDHash`, team identifier, bundle identifier, designated-requirement form read by the verifier and compared to the retained `S4` derived values | **N** — **MEASURED:** `inspect_signature` (`:157–189`) **does** extract `identity`, `designated_requirement`, `signature_status`; but the values are compared **only** against caller-supplied `--signing-metadata`/`--bundle-metadata` (`:594–597`) and then **embedded in the receipt** (`build_v2_receipt(..., signing=..., bundle=...)`). Nothing compares them to an independent expected value or to a retained `S4`. `SIGNING_IDENTITY_DRIFT` (`P18`, spec `:295,:603`) is absent from all Python | **`P18` catches the honest re-sign** (different identity vs the `S4` derived values). **What `P18` does NOT catch (`EDITORIAL_INFERENCE`):** (i) an attacker who **also controls `S4`** — `S4`'s owner is `producer` (spec `:94`), so the expectation and the observation share an owner and `P18` degrades to a self-consistency check; (ii) a re-sign **with the same identity** (same team, same cert) of **different** bytes — `EP-2` catches that, not `EP-5`; (iii) **certificate revocation/expiry** — not in `EP-5`'s check at all. Only **DETECTED**, and only for the non-colluding producer. |
| **D13** | **Digest-list shape abuse** — what does `sha256_path` (`:89`) NOT cover? | **`EP-2`** (the corrected tuple set) | replace `str(rel_path) + sha256(content)` with `(rel_path, entry_type, content_sha256)` under `EP-2b`'s normalization rule | **The gap is live (MEASURED by reading `:89–105`).** Precisely **not covered**: (1) **permission bits** — mode is never read; `0644` vs `0600` vs `0644`+setuid hash identically. (2) **symlink-ness** — `is_file()` follows links, so a symlink to same-content hashes as a regular file (`D6`). (3) **xattrs** — no `os.listxattr`/`getxattr`; quarantine, provenance, or a stripped signature-relevant attribute is invisible. (4) **empty directories** — `rglob("*")` filtered by `if p.is_file()` **drops** empty dirs entirely; adding or deleting one is invisible. (5) **directory-vs-file type change** — a member changing from directory to file (or vice versa) is only *incidentally* caught, via the resulting content-path change; a directory replaced by a **different directory with the same file set** is invisible. (6) **owner/group, `st_nlink`, `st_dev`/`st_ino`** — none recorded. (7) **member-name representation** — raw UTF-8 of the enumeration string (`D7`). (8) **mtime/`st_size`** — not recorded (correct for a content identity, but means a whole-file rewrite to identical content is invisible, which is *desirable* here). | **Exploitable subset (`EDITORIAL_INFERENCE`, ranked).** **(1) modes** — a setuid bit or a `0755`→`0644` change on the executable is invisible to `sha256_path`, but `codesign --strict` **does** fail on a mode change to the signed executable, so `EP-5` covers it in practice; **not** covered for non-executable members. **(4) empty directories** — **the one clean, fully-uncovered exploit**: an empty directory can be added to or removed from the bundle with `sha256_path` unchanged. Whether that is *harmful* depends on whether anything consumes the bundle's directory structure — **NOT_OBSERVED** to be consumed today. **(2) symlinks** — see `D6`. **(3) xattrs** — a stripped `com.apple.quarantine` or an added `com.apple.cs.*` attribute is invisible to every check in the repo. |
| **D14** | **Producer-authored path as identity** — the exact contradiction | **`EP-6`** (and, for the structural arm, **`EP-1`**) | `EP-6`: the effective output root has exactly one recorded source, `S3` equals it, and `OUTPUT_ROOT_AMBIGUOUS`'s evaluator checks it | **N** — **MEASURED** `OUTPUT_ROOT_AMBIGUOUS` appears in the spec (`:160,:600`) and in **no** `.py` file. `S3`'s owner is `producer` (spec `:93`). `P9` (spec `:286`) says the measurement target is "the bundle at the path **derived from `S3`'s recorded output root** and the `N4` build, **never from a caller-supplied CLI argument**" and then closes with "a **producer-authored** boolean, **path**, or inventory is never sufficient." | **The contradiction, constructed exactly.** Let `R = S3.output_root` and let `B(R) = R + "/StageBSandboxRunner.app"`. `P9`'s *first* clause fixes the measurement subject as `B(R)`. `P9`'s *last* clause forbids a producer-authored **path** as the measurement subject. Since `S3` is `owner: producer` (spec `:93`, `:92` says the output-root **value** is consumed by `S2`), `B(R)` **is** a producer-authored path. Therefore `P9`'s two clauses are **jointly unsatisfiable under the spec's own ownership table**: any input that satisfies clause 1 violates clause 2, and any input that satisfies clause 2 is not `B(R)`. **The minimal fix that removes it without assuming a new node:** replace `P9`'s clause-1 subject with a **verifier-constructed** subject, i.e. `EP-1`'s destination, and demote `R` from *identity* to a **checked value** (`EP-6`). Concretely: `P9' := "`S8`/`S9` are produced by the verifier from the bundle at the verifier-constructed generation-scoped destination `D(generation_id)` (normative constant, `O_EXCL`), and `EP-2b`'s member-identity digest of that object is `S9`; `S3`'s recorded output root is a *checked input value* whose single source is verified (`EP-6`), and no producer-authored boolean, path, or inventory is ever a measurement subject."`— **no new node is required**, because `S9` already has a digest home in `S10` (`ord 5 < 8`, spec `:213`) and `EP-1`'s destination is a normative constant in the same sense the anchor set already is (`I-2`, spec `:254,:311`). |

### 7.1 Attacks that can **only ever be DETECTED**, never prevented

`EDITORIAL_INFERENCE`, and the most important honest output of this lane:

- **`D1` (swap after build)** — the verifier must read bytes at an instant; the filesystem is mutable at
  every instant after `N4`. No filesystem-level candidate in `A`…`D5` reaches *impossible*. The only
  structural fix is to **never re-read** — which is unavailable, because a non-re-read `S9` would be
  **producer-derived** and would violate the spec's own `I-7` (spec `:259`).
- **`D4` (cross-artifact splice)** — two measurements must be combined; combining is checkable but the
  splice state is representable in every architecture that has two measurements.
- **`D10` (TOCTOU)** — same argument as `D1`, and aggravated because `S8` and `S9` come from
  **different tool invocations** (`codesign -d` vs the tree walk).
- **`D12` (re-sign)** — a re-sign with the same identity and the same bytes is **byte-identical to the
  honest artifact**; no content or identity check can distinguish them. Only the *sequence* differs, and
  the sequence is not observable in the artifact.
- **`D9` (archive mismatch)** and **`D11` (mount)** — representable states whose only closure is a
  *retention + re-resolution* discipline, i.e. detection at audit time.
- **`D13`'s xattr and empty-directory channels** — not detectable by any hash over content alone.
- **The universal limit:** an adversary who controls the verifier code controls every predicate. `I-7`'s
  "verifier-derived security truth" is a **role** separation, not a **principal** separation, and the
  spec itself concedes this in §9.3 (spec `:441–442`: "The mechanism cannot distinguish an
  owner-authored commit from a coordinator-authored one by bytes alone"). Therefore the claim limit in
  §8 below applies to *every* predicate in §6, not only to the owner-ruling mechanism.

### 7.2 Candidates: what is IMPOSSIBLE BY CONSTRUCTION vs DETECTED

| Attack | Impossible by construction | Detected | Not addressed |
|---|---|---|---|
| `D1` | — (impossible for **no** candidate) | `A`,`B`,`C`,`D1`,`D2`,`D4`,`D5` (all, if they adopt `EP-2`+`EP-7`) | `D3`'s in-place mutation with no `EP-2` |
| `D2` | **`D3`** (`EP-1`) — no `--app` exists | `EP-6` for the `S3` arm | — |
| `D3` | — | `EP-2` (all members), `EP-5` (executable + nested) | non-nested added members; xattrs |
| `D4` | — | `EP-3` + `EP-2`; **`B`** (CAS id) makes it stateful | — |
| `D5` | **`D3`/`D1`** (`EP-1`, `O_EXCL`, no `mkdir -p`) | `EP-7` for replacement | in-place re-sign over a stale bundle (correctly not an attack) |
| `D6` | `D1`/`D3` for the **bundle-path** symlink | `EP-2` `entry_type` for the **member** symlink | same-content symlink is invisible to any content hash |
| `D7` | **`D1`/`D3`** (`EP-1`) — no caller string participates | `EP-2b` | case/normalization rule must be *stated*, not inferred |
| `D8` | `D3` for the *destination* arm | `EP-2` + `EP-5` | `P18` unimplemented |
| `D9` | — | `EP-8` + `EP-4` | unpinned archive tooling |
| `D10` | — | `EP-3` + `EP-7` | read-vs-derivation race |
| `D11` | `D1`/`D3` for the root | `EP-7` (`st_dev`), `EP-2` (`st_nlink`) | re-mount within one window |
| `D12` | — | `EP-5` (non-colluding) | attacker controls `S4`; cert revocation |
| `D13` | `EP-2` for modes/symlinks/empty dirs **if** adopted | `EP-2` | xattrs |
| `D14` | `EP-1` removes the *structural* arm | `EP-6` for the *value* arm | — |

**Only three attacks reach IMPOSSIBLE BY CONSTRUCTION**, and all three are **plumbing** attacks:
`D2`, `D5`, `D7` — and only via **`EP-1`** (verifier-constructed, exclusively-created destination).
Every *content* attack (`D1`, `D3`, `D4`, `D8`, `D9`, `D10`, `D12`, `D13`) is at best **DETECTED**.
That is the sharpest single sentence this lane can contribute: **`OPTION D3` is the only candidate
that converts a class of attacks from DETECTED to IMPOSSIBLE, and the class it converts is
`{path freedom, stale reuse, alias ambiguity}` — not the identity attacks.**

### 7.3 Measurement notes for the path/normalization row (`D7`)

**MEASURED** (scratch dir under `/tmp`, created and removed in-session; no repo or artifact touched):

```
$ python3 -c "
import unicodedata, pathlib, os
nfc='caf\u00e9.txt'; nfd=unicodedata.normalize('NFD','caf\u00e9.txt')
pathlib.Path(nfc).write_text('x')
print(nfd.encode(), pathlib.Path(nfd).exists(), os.stat(nfd).st_ino)"
b'cafe\xcc\x81.txt' True 96404443
$ # case fold probe
exists CAFE.TXT: True   (against a file created as café.txt, NFD)
$ mount | grep ' / '
/dev/disk3s1s1 on / (apfs, sealed, local, read-only, journaled)
```

**EDITORIAL_INFERENCE.** The identity subject must therefore be the **object** (device+inode+type+content)
plus a **declared** naming rule, never the raw enumeration string. `sha256_path` (`:89`) uses the raw
string. **NOT_OBSERVED:** whether any downstream consumer reads the bundle's *enumeration names*; I did
not find one, so the practical harm of `D7` today is a **false drift**, not a bypass.

---

## 8. The honest residual / claim limit

### 8.1 What cannot be closed without cryptographic attestation

**MEASURED** basis (spec §9.5's own admission, re-verified as a *claim about configuration* — I did not
re-run `git log` verification beyond reading the spec's statement, so this is recorded as
`EDITORIAL_INFERENCE` grounded in a spec-measured value):
`commit.gpgsign = true` while recent commits are unsigned; `gpg.ssh.allowedSignersFile` unconfigured;
the repository's distinct commit identities do not separate owner from coordinator.

Consequences, stated as the **limit of what any predicate set in §6 can claim**:

1. **No `EP-*` predicate can establish *who* acted.** Every one of them is a function of bytes and
   filesystem metadata. None of them can distinguish an owner-authored act from a
   coordinator-authored act when the bytes are identical. `EP-5` reads a *code-signing* identity, which
   is a real cryptographic attestation — but it attests to the **signing certificate**, not to the
   **actor's authority over the generation**, and `S4` (the expected signing values) is
   `owner: producer` (spec `:94`).
2. **No predicate can defeat a colluding producer who controls the verifier code.** `EP-1`…`EP-8` are
   *code*; the producer and the verifier run under one orchestration (`stage-b-signed-controller.py`
   invokes the wrapper at `:619`). A producer who edits the verifier makes every predicate evaluate to
   `PASS` on any bundle. `I-7` is role separation, not principal separation.
3. **`D1`/`D4`/`D10`/`D12` cannot be made impossible by construction.** §7.1 gives the argument:
   a mutable filesystem plus a mandatory re-read is structurally a TOCTOU window, and the alternative
   (no re-read) converts `S9` into producer-derived truth — a `I-7`/`A` violation.
4. **The `LD-6` class is not closable by the package rule alone.** Retention (`EP-4`) makes the bytes
   *available*; it does not make a *tracked, already-committed* record with a wrong digest *correct*.
   `LD-6`'s tracked record (v2 receipt, `c6e5d058…` against a path holding `3a2c93d0…`) remains wrong
   until it is corrected **and** the derivation protocol is pinned (`EP-3` + the §4.2 finding).

### 8.2 The honest claim limit — exactly what may and may not be said

**PERMITTED:**

- **`EXTERNAL_TO_GENERATION`** — the mechanism constrains and records the generation from outside it
  (`EP-1`'s destination, `EP-4`'s retention home, `EP-6`'s single-source rule).
- **`INDEPENDENTLY_RE_RESOLVABLE`** — a later auditor can re-run the checks and reach the same verdict,
  **provided** `EP-4` retains the bytes (or a CAS/archive object that resolves to them).

**FORBIDDEN — must never be said, for any mechanism in this lane:**

- **`TAMPER_PROOF_OWNER_SIGNATURE`** — not made, and not makeable, per §8.1.
- **"verifier-derived and therefore sound"** — §9.7 (spec `:497–502`) correctly refuses this for the
  owner-ruling mechanism; §8.1(2) shows the same refusal is required for **every** predicate here.
- **"the signature protects the bundle"** — **MEASURED false in the strong sense**: `files=0`,
  `files2=0`; the signature seals the executable, not the tree (§4.3).
- **"`P9` binds `S8`/`S9` to the artifact `N4` produced"** — **currently false**, which is the accepted
  `P-MB-14`/`U-12` defect. It becomes **defensible** only after `EP-1` + `EP-2` + `EP-3`, and even then
  the honest verb is **detects/binds**, not **prevents**.
- **"`ENTITLEMENT_ALLOWLIST_VIOLATION` is enforced"** — **MEASURED:** zero `.py` occurrences (M4).
- **"`SIGNING_IDENTITY_DRIFT` is detected"** — **MEASURED:** zero `.py` occurrences.
- **"Generation B is V1-protected / allowlist-protected"** — spec §12.4 already forbids this; this lane
  confirms it independently and adds §4.3's evidence that even the *signature* does not protect the tree.

### 8.3 Residual register (what this lane leaves open)

| ID | Residual | Owner |
|---|---|---|
| `LDR-1` | `D1`/`D4`/`D10` are **detectable only**; no candidate reaches prevention | spec revision + `OD-9` |
| `LDR-2` | `P8`'s B1 byte stream has **two competing representations** and no pinned derivation protocol; §4.2 supplies the derivation, the spec must adopt it | spec revision |
| `LDR-3` | `LD-6`'s tracked `C07` digest/path category error is **live** and detected by nothing | owner / new turn (this lane has no write authority over `docs/gate0/`) |
| `LDR-4` | `.stage-b-build/` is **not mechanically excluded**; §7.4's two-branch rule is prose-only | `.gitignore` + `EP-4` |
| `LDR-5` | A colluding producer controlling the verifier defeats all predicates | out of scope; claim limit only |
| `LDR-6` | `P-MB-10` (`P16`'s permitted-key constant is never declared) is **still open** and `P16` is unimplementable | spec revision |
| `LDR-7` | `D13`'s xattr channel is unaddressed by any identifier in the repo | `EP-2` extension or explicit acceptance |

---

## 9. Deliverables, changed paths, blockers

- **Candidate files changed: `NONE`.** This lane wrote exactly one file (this memo) and no runtime code,
  test, script, schema, spec, audit, plan, or canonical-worktree file. `REVIEW_ONLY` honoured.
- **Nested delegation:** none.
- **Attacks executed:** none. Every command was `read`/`grep`/`ls`/`find`/`shasum`/`git check-ignore`/
  `git status`/`git rev-parse`/`python3 -c` reading bytes. The single filesystem write was a scratch
  directory under `/tmp`, created and removed in-session, solely to probe APFS normalization/case
  behaviour (§7.3). No `codesign`, `swift build`, network, provider call, or model download.

### 9.1 Unresolved blockers / `NOT_OBSERVED`

| # | Item | Status |
|---|---|---|
| 1 | Whether `codesign --verify --strict` fails on an **added non-nested member** | **NOT_OBSERVED** — would require executing a mutation, which this lane is forbidden to do. Reasoned from the measured `rules2` (`'^Info\\.plist$' → omit`, `files=0`) and marked `EDITORIAL_INFERENCE`. |
| 2 | Whether any runtime consumer reads the bundle's **enumeration names** or **empty directories** | **NOT_OBSERVED** — no consumer found; `D13`'s empty-directory channel is therefore a *latent* rather than *demonstrated* exploit. |
| 3 | Whether `xattrs` exist on the retained bundle members | **NOT_OBSERVED** — `xattr -l` was permitted but not run; no claim is made either way. |
| 4 | The per-turn **effective** reasoning effort as a first-class runtime value | **NOT_OBSERVED** — verified from `~/.dsh/settings.yaml`, not from turn-scoped metadata (§1). |
| 5 | `git log --show-signature` state of recent commits | **NOT_OBSERVED** directly; §8.1 records the spec's own measured statement (§9.5) as an `EDITORIAL_INFERENCE` input. |
| 6 | Intent of `controller-summary.json`'s `status: "PASS"` (M12) | **NOT_OBSERVED** — I read only its writer. It is not a verifier verdict, but whether `PASS` here is relied upon anywhere is not observable read-only. **Flagged to the reviewer as a nomenclature hazard.** |

### 9.2 Verdict

`LANE_D_COMPLETE` — the `N4`→measurement identity boundary cannot be closed by any candidate in
`A`…`D5` alone; the minimum sufficient predicate set is `{EP-1, EP-2, EP-3, EP-4}`, of which `EP-1`
(`OPTION D3`) is the only one that converts any attack (`D2`, `D5`, `D7`) from **detected** to
**impossible by construction**; `D1`/`D4`/`D10`/`D12` are **detectable only**; and `P8`'s B1 baseline is
**reproducible at this base** (`c6e5d058…` = the `<?xml`…`</plist>` slice of the `codesign` extraction),
which makes `LD-6` a **derivation-protocol** defect rather than a missing-artifact defect.

---

## 10. Command ledger (observed results)

```
# preflight (workdir = lane worktree)
git rev-parse HEAD                       -> 59b8bfaeeab9aa74763543755c38ca4384102687
git rev-parse --abbrev-ref HEAD          -> agent/run-...-LANE-D-security-adversarial

# model / reasoning
cat ~/.dsh/settings.yaml                 -> agent-default-model: {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}

# M1 stub
grep -n V3_CERTIFICATION_WALK_NOT_YET_WIRED scripts/verify-stage-b-sandbox.py   -> 453
# M2 production caller
grep -rn derive_stage_b_v3_verdict --include=*.py .   -> def at src/gate0/feasibility/macos_stage_b_verdict.py:1558; all others under tests/
# M3 verifier CLI
sed -n '529,542p' scripts/verify-stage-b-sandbox.py   -> receipt, --repeat-receipt, --allow-real, --os-evidence-capture, --target-safety-artifact, --now, --certification-surface ; NO --app/--bundle
# M4 allowlist code
grep -rn ENTITLEMENT_ALLOWLIST_VIOLATION .   -> docs/ only; 0 .py hits
# M5/M8/M9 entitlements byte streams
shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements      -> 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1
shasum -a 256 .stage-b-build/codesign-entitlements.txt             -> 93dfdaa2b8f98f043d7f2572d1dbcea13731cd4e752ff80e9af4054c12ebf866
sha256(xml..</plist>+"\n")                                         -> c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4   <== P8 B1
plistlib.loads(extraction) == plistlib.loads(file)                 -> True  (bytes unequal)
# M6 controller
grep -n 'add_argument("--app"|before = sha256_path|after = sha256_path|SIGNED_APP_MUTATED|def sha256_path|def absolute(' scripts/stage-b-signed-controller.py
  -> 89 def sha256_path / 107 def absolute / 544 --app required=True / 575 before / 615 after / 617 SIGNED_APP_MUTATED
# M7 build script
sed -n '4,23p' scripts/stage-b-build-app.sh  -> 10 mkdir -p "$BUILD_ROOT" ; 16 mkdir -p "$APP/Contents/MacOS" ; 19 codesign --force ; 21,22 metadata capture only
# M10 CodeResources
python3 -c "plistlib.load(...CodeResources)"  -> files=0, files2=0, rules2['^Info\\.plist$']={'omit':True}, nested rules for Frameworks|PlugIns|XPCServices|Helpers
# M11 ignore status
git check-ignore -v .stage-b-build/host-discovery.json   -> exit 1 (NOT ignored)
git status --porcelain                                   -> ?? .stage-b-build/
# M12 digest consumers
grep -rn 'app_sha256_before|SIGNED_APP_MUTATED' --include=*.py --include=*.sh .   -> stage-b-signed-controller.py:617,623 only
# M13 v3 surface unreachable
grep -n 'verifier-wrapper' scripts/stage-b-signed-controller.py   -> 557
cat scripts/run-stage-b-feasibility.sh                            -> invokes verify-stage-b-sandbox.py with positional receipts; no --certification-surface
# M14 C07 validator
sed -n '123,152p;231,236p' scripts/target-safety-validate.py      -> caller-supplied inventory path; digest computed+written; no expected-value comparison
# D7 host FS behaviour
python3 -c "NFC write; NFD exists; st_ino"   -> True, st_ino=96404443 ; Path('CAFÉ.TXT').exists() -> True
mount | grep ' / '                           -> /dev/disk3s1s1 on / (apfs, sealed, local, read-only, journaled)
# no inode binding exists
grep -rn 'st_ino|st_dev|os.lstat|realpath' --include=*.py src/ scripts/  -> only src/gate0/runtime_profile.py:85 (os.path.realpath)
# spec identity
wc -l  .../2026-09-20-gate0-recovery-evidence-dag-design.md   -> 774
shasum -a 256 .../2026-09-20-gate0-recovery-evidence-dag-design.md -> ffdfd8539d4685b49029de4c0fe7f54d2e3e5de389faa638327d8236f08c7b42
```

**Model / reasoning evidence:**
```
$ cat ~/.dsh/settings.yaml
agent-default-model:
  provider: deepseek-official
  model: deepseek-flash
  reasoningEffort: high
$ env | grep DSH
DSH_WEB_URL=http://127.0.0.1:3080
DSH_SESSION_ID=b7b5f5d8-6125-4edd-8379-5a64b17a1560
DSH_HOME=/Users/yusuf/.dsh
```

**Memo commit SHA — stable identification (deliberately not a SHA literal inside its own commit).**
A commit cannot contain its own SHA, so any literal written here is stale by exactly one amend. This
memo therefore records the identification a reviewer can execute, which is stable under amendment:

```
# the memo commit = the unique commit on the lane branch whose diff adds exactly this file
BR=agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-D-security-adversarial
PATH_IN_REPO=docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-D-security-adversarial.md
git rev-parse "$BR"                                   # <- the memo commit SHA (authoritative)
git show --stat --oneline "$BR"                        # -> 1 file changed, N insertions(+), this path only
git status --porcelain                                 # -> empty
```

**MEASURED at handoff:** `git rev-parse "$BR"` on the lane branch, `git show --stat --oneline` →
`1 file changed`, this path only, and `git status --porcelain` → empty. The **actual** 40-hex value at
handoff is reported in the lane handoff envelope; superseded amended SHAs observed during authoring were
`19a53ac5…`, `8097af17…`, `584ffe79…`, `ff89b7bb…`, `81e7a396…`, each reverted by the next amend.

**This is the same fixed-point limit the specification already names** for `S7`: no artifact inside
`S7`'s tree may name `S7`'s commit SHA, because "an artifact would have to contain the hash of the commit
that contains it, which has no fixed point" (spec `:220–222`, `:315–318`). This lane hits the identical
limit on its own memo and **reports it rather than hiding it behind a number that is wrong.**

**Fixed-point disclosure (honest, and unavoidable for this field):** a commit cannot contain its own SHA.
The value above is the lane branch `HEAD` **as of the handoff envelope**; if anyone amends this commit
again, the number printed here lags by exactly one amend. The authoritative, always-correct
identification of this memo is therefore: *"the commit on branch
`agent/run-20260920-gate0-build-output-identity-architecture-review/LANE-D-security-adversarial` whose
diff against its parent is exactly
`docs/agent-runs/run-20260920-gate0-build-output-identity-architecture-review/lanes/LANE-D-security-adversarial.md`,
1 file changed."* That description is stable under amendment; the SHA literal is not. The same
fixed-point argument is why the spec forbids any artifact inside `S7`'s tree from naming `S7`'s SHA
(spec `:315–318`) — this lane inherits the same limit rather than pretending to escape it.

**Verdict:** `LANE_D_COMPLETE`
