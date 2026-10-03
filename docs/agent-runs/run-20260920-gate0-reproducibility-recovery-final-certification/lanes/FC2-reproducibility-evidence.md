# FC2 — Reproducibility / Evidence — INDEPENDENT FINAL CERTIFICATION

**Lane:** `FC2-reproducibility-evidence` (independent certifier — did not author the design, is not the
prior coordinator, and read **no** memo written by a sibling lane of *this* run)
**Run:** `run-20260920-gate0-reproducibility-recovery-final-certification`
**Verdict:** **`NOT_CERTIFIED`** — 2 blockers (both in material **introduced by the final,
never-certified remediation** at `7be6105d`), plus non-blocking comments.

---

## 0. MANDATORY PREFLIGHT

```
repository_root=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC2-reproducibility-evidence
worktree_path=/Users/yusuf/Repos/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC2-reproducibility-evidence
branch=cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC2-reproducibility-evidence
base_sha=7be6105dd7d89627006805ae371f3178f49a95ec
head_sha=7be6105dd7d89627006805ae371f3178f49a95ec
write_mode=REVIEW_ONLY
allowed_write_paths=docs/agent-runs/run-20260920-gate0-reproducibility-recovery-final-certification/lanes/FC2-reproducibility-evidence.md
```

Gate checks (all pass, so the lane is substantive):

| Check | Observed | Result |
|---|---|---|
| Branch is not `main` | `git rev-parse --abbrev-ref HEAD` → `cert/run-20260920-gate0-reproducibility-recovery-final-certification/FC2-reproducibility-evidence` | PASS |
| Worktree ≠ canonical controller worktree | worktree = `…/video-intelligence-pipeline-lanes/gate0-final-cert-20260920/lanes/FC2-reproducibility-evidence`; canonical = `/Users/yusuf/Repos/video-intelligence-pipeline-gate0` | PASS |
| Worktree path matches assigned lane | basename `FC2-reproducibility-evidence` | PASS |
| `head_sha == base_sha` | both `7be6105dd7d89627006805ae371f3178f49a95ec` | PASS |
| Starting tree clean | `git status --porcelain` empty | PASS |

**Object integrity (measured, invariant under certification):**

| Check | Observed | Design claim | Result |
|---|---|---|---|
| File blob | `git hash-object …design.md` → `de0e1ebabad696593421105972db8c959ec7c1d5` | `de0e1eba…` (§ header) | MATCH |
| sha256 | `6878197dcbd42eed3dc8fddca912cb7276c98a971f88625b38184e4e95557ce0` | `6878197d…` | MATCH |
| Length | `wc -l` → 932 | "932 lines" | MATCH |
| Commit chain | `git rev-list --parents`: `7be6105` ← `44c33c4b` ← `958fc4f6` ← `425d4b10` | §4 / task sequence | MATCH |

**Scope compliance.** `WRITE_MODE=REVIEW_ONLY`; the only file created/committed in this worktree is
the memo at `ALLOWED_WRITE_PATHS`. The canonical controller worktree was used **read-only**
(`codesign -d --entitlements :-`, `shasum`, `xxd`, `python3 -c` reads of `.stage-b-build/`). All
experiments that wrote anything wrote only inside `mktemp -d /tmp/fc2-*`. No build, no signing, no
`stage-b-build-app.sh` invocation, no live probe, no network, no dependency install, no remediation.
Test runs used `PYTHONDONTWRITEBYTECODE=1 … -p no:cacheprovider` and left the tree clean
(`git status --porcelain` empty before the single memo commit).

## 1. Model / reasoning verification (verified as far as the runtime exposes)

| Surface | Observed | Command |
|---|---|---|
| Harness default | `provider: deepseek-official`, `model: deepseek-flash`, `reasoningEffort: high` | `~/.dsh/settings.yaml` → `agent-default-model` |
| This lane's session record | `modelSelection.lastUsed = {provider: deepseek-official, model: deepseek-flash, reasoningEffort: high}` | `~/.dsh/storages/session_projcache/sessions/5e12eb84-4bb9-49a6-b3ac-1f718fe88594.json` (id == `DSH_SESSION_ID`) |
| Parent session record | identical triple | `…/sessions/session-3013e07e-bbf1-4ee4-9485-033905e79812.json` |
| Per-child policy override | `subagentModelSelectionPolicy: null` — **no child-scoped record exists** | same records |

`deepseek-flash` is **VERIFIED** and matches the parent-declared intent; `deepseek-max` appears
nowhere in the config surface. Reasoning `high` is **VERIFIED at session level** and is the only
value the runtime record exposes. An *independently child-scoped* reasoning value is
**`NOT_OBSERVED`** — the harness exposes only a session-level default and `subagentModelSelectionPolicy`
is `null`, so per-child reasoning is not independently observable. Recorded honestly; no verification
was invented.

## 2. Method

Read-only reproduction where local and safe (listed in §3), plus static/source analysis of every
mechanism the design names. Every claim below cites a file+line, a git object, or a command with its
observed output. `NOT_OBSERVED` is used where a claim could not be reproduced. No majority vote was
taken; the prior run's terminal report and the prior-run certifier memos (`R1`/`R2`/`R3`, which are
lanes of `run-20260919-…`, not of this run) were consulted only as *pointers*, never as authority.

---

## 3. Independently reproduced claims — all CONFIRMED

### §3.1 The decisive artifact-identity pair (§2.4, §3 finding 1, §5.7b)

```
/usr/bin/codesign -d --entitlements :- .stage-b-build/StageBSandboxRunner.app | shasum -a 256
  → c6e5d05824bfd8a6f5d20ba6b24567bd741779d4ad8838d735116b596390a0e4     (design §2.4 :149–151)
shasum -a 256 .stage-b-build/StageBSandboxRunner.entitlements
  → 3a2c93d0a9169fa8f8f11def8dc7c9ef011bdb74290c74bb69345e6b99248aa1     (design §2.4 :162)
```

* **Raw bytes unequal, parsed dicts equal** (§2.4 :162–166, :164): measured `plistlib.loads` of both
  → `parsed dicts equal: True`, `raw bytes equal: False` (768 vs 803 bytes).
* **Key set == the §5.6 permitted set exactly** (design :425–428): the extraction contains exactly
  `com.apple.security.app-sandbox` (`True`),
  `…temporary-exception.files.absolute-path.read-only` (4 absolute paths, sorted),
  `…temporary-exception.files.absolute-path.read-write` (1 path). No `network.*` key of any shape.
  This is the measured basis for `sha256(A3) == c6e5d058…` (B1, §5.7b :498).
* **Provenance object present** in the canonical worktree only: `…/StageBSandboxRunner.app/Contents/MacOS/StageBSandboxRunner`
  (279 856 bytes, `Sep 15 20:23`) — matches the OD-9/R10 note that the bundle "contains a compiled
  binary (~280 KB)" (:771).

### §3.2 The structural serialization impossibility proof (§2.4 :183–187, §11 :841–844) — HOLDS

Measured first bytes:

| Artifact | First bytes |
|---|---|
| `codesign` extraction | `<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "https://www.apple.com/DTDs/P` |
| `plistlib` output | `<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTs/P` |

`codesign` emits a **single-line** header with `https://`; `plistlib` emits a **newline + tab-indented**
header with `http://`. The renderer calls `plistlib.dumps(render(...), sort_keys=True)` with no `fmt`
(`scripts/stage-b-render-entitlements.py:26`) → `FMT_XML`. `plistlib`'s only other format is binary
(`bplist00…`). Therefore **no `plistlib` output of any input can equal `c6e5d058…`**. The design's
upgrade from "no reconstruction was found" to a structural impossibility is sound, and is scoped
correctly to the *unchanged* renderer.

### §3.3 Renderer determinism from retained bytes (§2.3 fact 1, §2.4, §5.4)

Re-rendered read-only into `mktemp -d`, using the unchanged renderer, the retained
`host-discovery.json` (sha256 `1f2bb47064243d58b8739c0ae843c3fea798e3629ee4f1818af2b7f12013a39f`) and its
recorded `--output-root`:

| Render | Condition | sha256 |
|---|---|---|
| #1 | recorded `--output-root` | `3a2c93d0…` |
| #2 | `--output-root` **omitted** | `3a2c93d0…` |
| #3 | relocated copy of A1, CWD `/` | `3a2c93d0…` |
| A2 | retained renderer output | `3a2c93d0…` |

All four byte-identical. **The render is a pure function of (retained discovery bytes, output-root
argument)**; the design's "pure function"/"stall is a retention defect" statements (§2.3 :110–119,
§3 findings 3–4) are CONFIRMED. A rendering caveat the design does not state: `…:24` also reads
`discovery["roots"]["output"]` when `--output-root` is omitted, so `roots.output` is a consumed input
on step 4's path (see N-8).

### §3.4 Effective input surface: 4 read paths + 1 write root, and the 8-entry full form (§2.3, E-1)

* Renderer read surface (`scripts/stage-b-render-entitlements.py:15–18`): `roots.{worktree,
  worktree_src, python, python_runtime, model, synthetic, ffmpeg, ffprobe}`, `tool_dependency_roots`,
  `python_dependency_roots`; plus `roots.output` at `:24`, plus the `--output-root` argument.
* **Governed build path** (`scripts/stage-b-build-app.sh:11` passes only `--worktree` and
  `--output-root`) → the retained discovery has `roots.worktree`, `roots.worktree_src`,
  `tool_dependency_roots = [Cellar/mpg123/1.33.7/lib, Cellar/zstd/1.5.7_1/lib]`,
  `python_dependency_roots = []`, all other roots `null` → render carries **4 read-only entries + 1
  read-write** = `3a2c93d0…`. CONFIRMED (§2.3 :106–108).
* **Full form** (`parent-verification.md` §4 :104–109 argv, reproduced verbatim in `/tmp`): discovery
  `a82078f2…` (matches parent-verification measurement 4 :119) → render
  `6de6d8dc44572b7ebe12df4314851d43662a8745907aa6b1dde294c9c2500089` with **exactly 8** read-only
  entries (`roots.model` is `null` and is filtered at `:18`). **E-1 CONFIRMED: 8, not 9**
  (design :870, :128).
* §2.3's claim that `signing`/`tools` are written but never read by `render()` is CONFIRMED; the
  bundle id / `hosts_digest` part of that sentence is false (see N-2).

### §3.5 Scratch-copy procedure sufficiency for **tracked** evidence (§5.7 :465–467)

Every write target of `stage-b-build-app.sh`: `$DISCOVERY` (:11), `$ENTITLEMENTS` (:12),
`$BUILD_ROOT` (:9, :10, :21, :22) and `$ROOT/macos/stage_b/.build` (:13). **No path in the script
writes to `docs/gate0/runs/**`.** With `STAGE_B_DISCOVERY`/`STAGE_B_ENTITLEMENTS` pointed at scratch
copies, the tracked A1/A2 are genuinely not write targets — the design's claim at :467 is TRUE. The
`:2` claim (`set -euo pipefail` only, no `set -C`) is CONFIRMED, as is the absence of any interposable
step between `:12` (re-render) and `:19` (sign). See N-7 for what the procedure nonetheless does not
relocate.

### §3.6 §5.4 steps 3/4/5 now require byte equality (§5.4 :374–383) — R2-B2 closed

Steps 3, 4 and 5 each read "**Require `bytes(render N) == A2`**". Because C7a additionally requires
`sha256(scratch entitlements) == manifest[A2]` (:477) and the signed file is not touched between `:19`
and the post-check, the chain *signed bytes → A2 → render(A1)* is closed; the proof is not vacuous in
the sense R2 attacked. Step 4 can fail only if `exact(recorded_root) != exact(roots.output)`, which C5
also guards; the design states exactly this and calls it "a confirmation with a real trigger rather
than a tautology" (:378–381) — accurate, though redundant. **Step 5 cannot fail**: measured render #3
equals A2 even from a relocated copy under a different CWD, because the renderer never reads the
discovery file's own path. §14 G-5 claims it was "re-labelled as a confirmation" (:899) — the label is
there, the word "Require" is still present (`:382`), so the relabel is partial (N-6).

### §3.7 §5.4 step 6 non-vacuity control sets — mostly correct; one unsatisfiable as worded (see N-5)

Measured on the retained A1 (`A2 = 3a2c93d0…`):

| Specified control (:387–390) | Perturbation actually applied | Result |
|---|---|---|
| mutated `roots.worktree` | append `/zz` | **DIVERGES** `b4f6e2df…` |
| mutated `roots.worktree` | set equal to `roots.worktree_src` | **DIVERGES** `8b7a786c…` (set collapse does not save it) |
| mutated `tool_dependency_roots` entry | append `/zz` to `[0]` | **DIVERGES** `d58acdba…` |
| mutated `python_dependency_roots` entry | iterate-and-mutate over `[]` (**no-op**) | **IDENTICAL** `3a2c93d0…` |
| same channel, entry **added** | `[] → ["/tmp/fc2-extra"]` | **DIVERGES** `07fb3d5f…` |
| mutated `--output-root` | `…/output` → `…/output-alt` | **DIVERGES** `515106f6…` |
| unread `signing.common_name` | mutate | IDENTICAL ✔ |
| unread `tools.ffmpeg.digest` | mutate | IDENTICAL ✔ |
| unread `schema_version` | mutate | IDENTICAL ✔ |
| unread `status` | mutate | IDENTICAL ✔ |

The design's four "must not diverge" unread-field choices are **correct** — a correct implementation
is **not** mis-fired by the unread half. The `python_dependency_roots` row is unsatisfiable as worded
(list is empty) — see N-5; the channel-level reading diverges, so this is a precision defect, not a
blocker. Also measured: `roots.model` (null → value) **DIVERGES** and `roots.output` with the argument
supplied is inert — neither is in either control list.

### §3.8 §5.2 ↔ §8 two-way correspondence (§5.2 :340–341) — one direction holds, the universality claim does not

| §8 row | Bound to | §5.2 has it? |
|---|---|---|
| `GENERATION_IDENTITY_ALREADY_EXISTS` :622 | C1 | ✔ |
| `BASELINE_INPUT_EXISTS`, `MANIFEST_INCOMPLETE` :623–624 | C2, C4 | ✔ |
| `CAPTURE_DIGEST_MISMATCH` :625 | C3 | ✔ |
| `OUTPUT_ROOT_SOURCE_CONFLICT` :626 | C5 | ✔ |
| `RENDER_INPUT_NOT_FROZEN` :627 | C6 (also C7a at :478) | ✔ |
| `RENDER_DIGEST_MISMATCH` :628 | C7 | ✔ |
| `SIGNING_ENTITLEMENTS_NOT_FROZEN`, `FROZEN_EVIDENCE_MUTATED_BY_BUILD` :629–630 | C7a | ✔ |
| `BASELINE_ENTITLEMENT_IDENTITY_DIVERGENCE` :631 | "C7a / **B1** (§5.7b)" | **✗** B1 is neither a §5.2 step nor a §5.3 artifact |
| `PROVENANCE_INCOMPLETE` :632 | C8 | ✔ |
| `ENTITLEMENT_POLICY_INVARIANT_VIOLATION`, `ENTITLEMENT_ALLOWLIST_VIOLATION`, `SIGNING_IDENTITY_DRIFT` :633–635 | C9 / A9 | ✔ |
| `PINNED_ENTITLEMENT_ROOT_ABSENT` :636 | C9a | ✔ |
| `TARGET_SAFETY_STATE_NOT_VALIDATED` :637 | C9b | ✔ |
| `RENDER_NOT_BYTE_REPRODUCIBLE`, `REPRODUCIBILITY_PROOF_VACUOUS` :638–639 | C10 | ✔ |
| `GENERATION_IDENTITY_COLLISION` / `GENERATION_NAMESPACE_REUSE` :640 | C11 | **✗** `GENERATION_NAMESPACE_REUSE` is not in §5.2's C11 row (:337) |
| `EVIDENCE_NOT_RETAINED` :641 | C12 | **✗** §5.7 :479 binds it to C7a; §5.2's C12 row (:338) omits it |
| `EVIDENCE_PACKAGE_*` :642 | C12 | ✔ |
| `C07_NOT_VERIFIER_DERIVED` / `ENTITLEMENT_DIGEST_BINDING_MISMATCH` :643 | V1 | **✗ declared not step-bound** |
| `BASELINE_SUPERSESSION_WITHOUT_OWNER_DELTA` :644 | V2 | **✗ declared not step-bound** |

Reverse direction ("every step has at least one code") **holds** for C1–C12/C7a/C9a/C9b. The
universality claim at :340–341 is therefore **false as written** (N-4).

### §3.9 §1 measurements and §13 E-1…E-12

| Claim | Observed | Result |
|---|---|---|
| §1 :61 "`1028 passed, 2 deselected, 0 failed`" | lane worktree: `2 failed, 1026 passed, 2 deselected` (1030 collected) | **CORROBORATED by collection count**: 1026+2+2 = 1030 = 1028+2. The 2 failures are `FileNotFoundError` on `.stage-b-build/stage-b-v2-run-config.json` (`tests/gate0/integration/test_macos_stage_b_v2_sandbox.py:40`), an **untracked scratch file present only in the canonical controller worktree** (`ls -la` → 1139 bytes). The exact `1028/2/0` figure is therefore `NOT_OBSERVED` in this lane worktree but fully explained by mechanism and corroborated by v3 ledger `:59`/`:83`. |
| §1 :61 "v3 falsifier + verdict slice `55 passed`" | `pytest tests/gate0/unit/test_macos_stage_b_v3_falsifiers.py tests/gate0/unit/test_macos_stage_b_v3_verdict.py -q` → `55 passed in 0.13s` | **CONFIRMED exactly** |
| E-1 (8 not 9) :870 | full form = 8 read-only entries | CONFIRMED |
| E-2 (no bundle id / `hosts_digest` in discovery) :871 | discovery top-level keys = `['python_dependency_roots','roots','schema_version','signing','status','tool_dependency_roots','tools']` | CONFIRMED as a correction — **but not propagated to §2.3** (N-2) |
| E-3 (v2 receipt `:75` path row, `:117` digest) :872 | `sed -n '75p;117p'` → `| --entitlement-inventory | .stage-b-build/StageBSandboxRunner.entitlements |`; `| entitlement_inventory_digest | c6e5d058… |` | CONFIRMED |
| E-4 (row drifts `:35`→`:40`) :873 | rev 4 `8ec3d41` → `:35`; rev 5 `:36`, 6 `:37`, 7 `:38`, 8 `:39`, 9 `7de380f` → `:40` | CONFIRMED |
| E-5 (revs 2–3 qualified; rev 1 has no row) :874 | rev 1 blob `1dab3402…` (= `b83479d:…plan.md`) has **0** `c6e5d058` matches; rev 2 `d19ea55d…` `:33` and rev 3 `2aeac7b4…` `:34` carry `(\`.stage-b-build/StageBSandboxRunner.entitlements\`)` | CONFIRMED as a correction — **but §2.4 :178 still says "revisions 1–3"** (N-1) |
| E-6 (baseline commit resolves; prior "does not resolve" claim withdrawn) :875 | `git cat-file -t 9a76dcd443156fa663c80b4b412ac8f4fea02da1` → `commit` | CONFIRMED |
| E-7 (prior "15/15" false; memos now integrated) :876 | `git ls-tree -r 7be6105d -- …/lanes/` → **12** memos; `ledger.md:133` now records `FAILED as written` | CONFIRMED |
| E-9 :878 | see above: `55 passed` reproduced; `1028/2` corroborated | CONFIRMED |
| E-11 / E-12 :880–881 | `git diff 425d4b1 958fc4f -- COORDINATOR_STATE.md` = insertions only (17 added lines); the S8 "both"-vs-three defect is annotated at `:39` as a WORDING NOTE and the clause is **not** rewritten | CONFIRMED in kind (exact bullet count of "5 + 1" `NOT_OBSERVED`; the "9" claim is certainly withdrawn) |
| E-8 :877 | `COMPLETED`/`HISTORICAL_FAILURE`/`NOT_PROMOTED` first appear at `:918/:919/:923` (§15) and at the E-8 row itself (`:877`); §14 (`:885–907`) does not use them | PARTIAL (N-10) |
| E-10 :879 | v3 ledger `:596–622` shows Task 15 `PARTIAL (fail-closed)` and Task 18 `PLANNED`; §15 `:919` reads "implemented and durably evidenced per the v3 ledger" | PARTIAL (N-10) |

**§4 withdrawn citations are accurate** (§4 :303–307): C² §16 header at `:816` and its refusal of
byte comparison for derived fields at `:823`; §27 rule 4 at `:1135–1137` (mode-consistent bindings).
Neither supports the two-generation model. The replacement citations are also exact: §26 header
`:1093` (v1/v2/v3 version model) and §47.2 `:1694` (no retroactive reinterpretation).

### §3.10 D-5 seam and OD-4 (§2.4 :219–222; §10 :777–783)

`scripts/stage-b-signed-controller.py:665,678`: `config_bytes = canonical_bytes(dict(run_config))` then
`"run_config_digest": "sha256:" + hashlib.sha256(config_bytes).hexdigest()`.
`scripts/target-safety-validate.py:178–182`: `raw, _ = _read_bytes(run_config_path)` then
`run_config_digest = digest_bytes(raw)` — the **raw-file** digest.
`src/gate0/feasibility/macos_stage_b_target_safety.py:277` uses the supplied value, falling back to
`sha256(canonical_bytes(...))` only when none is supplied, and `:437–439` compares the artifact
binding against the caller/receipt value — i.e. **C15 binds the raw-file digest** on the CLI path.
No predicate consumes `run-evidence.json`'s field (`grep` finds only the producer `:639` and one
test). So D-5's description, its "non-blocking" classification, and OD-4's recommended resolution are
all accurate; the design correctly routes the choice to an owner decision rather than self-resolving.

### §3.11 Gate-0 state, scratch-path policy, and no-runtime-change

* `git ls-files docs/gate0/runs` → empty (`docs/gate0` has 11 tracked files, none under `runs/`) →
  §2.2 claim 3 CONFIRMED.
* `git check-ignore -v .stage-b-build` → exit 1 → `.stage-b-build/` is untracked and **not**
  gitignored → §2.2 claim 3 CONFIRMED.
* `.gitignore:24,30` contain `models/` and `output/` → R6 CONFIRMED.
* Spec §51 `:1779` (`CERTIFIED_CANDIDATE_SHA` absent), `:1781` (`NEEDS_WORK`, `C12 = NOT_OBSERVED`),
  `:1783` (no promotion); v3 ledger `:944` (`LIVE_V3_PROBE = NOT_EXECUTED`, `C12 = NOT_OBSERVED`),
  `:945` (`Stage B = NEEDS_WORK`); plan blob `f6b89017…`, spec file blob `f0d070f6…`, semantic blob
  `2869bae5…` (plan `:11`), `CANONICAL_CONTRACTS.md` blob `c0b665d7…` — all CONFIRMED.
* Source claims CONFIRMED: `macos_stage_b_verdict.py:80–85` four-key denylist and `:212–213` its
  membership test; `target-safety-validate.py:254–266` has `--entitlement-inventory` and **no**
  app/bundle argument; `macos_stage_b_target_safety.py:445–447` digest-**shape** check only;
  `verify-stage-b-sandbox.py:438–454` returns `NEEDS_WORK` / `V3_CERTIFICATION_WALK_NOT_YET_WIRED`;
  `:531–539` CLI has no app/bundle argument; `derive_stage_b_v3_verdict`
  (`macos_stage_b_verdict.py:1558`) has **test-only** callers. §6 :571–578 / §9 R9 CONFIRMED.
* **The final remediation changed no runtime code.** `git diff --name-status 44c33c4b 7be6105d` =
  `docs/agent-runs/…/lanes/R1|R2|R3*.md` (A), `…/ledger.md`, `…/parent-verification.md`,
  `docs/audits/…-design.md`, `docs/gates/gate0/COORDINATOR_STATE.md` (M). No `scripts/`, `src/`,
  `tests/`, `schemas/` change → no new runtime defect is possible from this revision.

---

## 4. BLOCKERS

Both blockers are in text that is **absent at `44c33c4b` and present only at `7be6105d`** — i.e. the
final, never-certified remediation introduced them. (`grep -c 'EVIDENCE_NOT_RETAINED'` → 1 at
`958fc4f`/`44c33c4b` (the §8 row only), 2 at `7be6105d`; `FROZEN_EVIDENCE_MUTATED_BY_BUILD`, `| A17 |`
and `signer-input-anchors` → 0/0 at both earlier revisions, present at `7be6105d`.)

### BLOCKER 1 — C7a's `EVIDENCE_NOT_RETAINED` acceptance condition cannot be satisfied at the point the design requires it, and does not test the condition §8 names

**Statement.** §5.7's C7a "post-build verification (all must hold, else fail closed)" (:472–479) makes
`git status --porcelain` over the tracked evidence paths being **empty** a pass condition. At C7a the
generation's evidence artifacts exist only as **uncommitted** files in the generation-scoped tracked
path, because §5.2 places the single evidence-package commit at **C12** (:338), *after* C7a, C8, C9,
C9a, C9b, C10 and C11 — and C12 additionally requires exactly **one** package commit whose direct
parent is the frozen substantive candidate. Such a tree is not clean, so the condition fires
`EVIDENCE_NOT_RETAINED` on a correct execution.

**Evidence.**
* Design `:472–479` (the four-row C7a table and "all must hold, else fail closed"); `:468–471`
  (anchors recorded, then build); `:338` (C12 = the one evidence-package commit); `:322–338` (C1→C12
  ordering, with no commit step before C12); `:641` (§8 binds `EVIDENCE_NOT_RETAINED` to C12, gloss
  "an evidence digest cites scratch state").
* Measured semantics in a throwaway git repo under `/tmp`:
  `git status --porcelain -- docs/gate0/runs/genB` on an untracked new evidence dir →
  `?? docs/gate0/runs/genB/`; after `git add` → `A  docs/gate0/runs/genB/A1.json`; only a commit makes
  it empty. So the row is passable **only** by committing the evidence at or before C7a.
* Committing the evidence before C7a is incompatible with the design's own sequence: A3 (bundle
  extraction, C9), A10 (C9b), A11 (C10), A12 (C11) and A13 do not exist until after C7a, so the
  package cannot be completed pre-C7a, and splitting the package across commits contradicts C12's
  "**One** evidence-package commit".
* Under the alternative narrow reading ("only paths already tracked in git"), the check passes
  trivially on a clean tree and **cannot** detect "an evidence digest cites scratch state" — a
  manifest citing a `.stage-b-build/…` path leaves the tracked evidence directory clean. So the check
  is either unsatisfiable (natural reading) or a misnamed no-op (narrow reading).

**Why material.** C7a is the mechanism the final remediation introduced to close blocker G-1/C7a-B1
(keep the build away from the frozen A2). A fail-closed sub-condition that a correct run cannot
satisfy blocks generation B outright; read narrowly, the design's own §5.1 rule — "no evidence digest
may cite an artifact whose only home is untracked scratch state" (:315–316) — has no working check,
and §5.7/§8 give contradictory step bindings (C7a vs C12) for the same code.

### BLOCKER 2 — the claimed anti-laundering property of the pre-build manifest anchor is asserted, not delivered by the specified mechanism

**Statement.** A14 and §5.7 claim that anchoring the manifest's digest "before the build step" makes a
post-build rewrite unable to launder a clobbered artifact. The design specifies the anchor as a
digest **recorded in "the run ledger"** and nowhere requires that ledger entry to be committed,
signed, timestamped or otherwise fixed before the build. It is mutable text in the same working tree
the anchor is meant to police, and the alternative anchor home (A17) is itself a post-build artifact
of the package whose only commit is C12. The property is therefore not established by the mechanism
the design gives.

**Evidence.**
* §5.3 A14 `:362`: "Its **own** digest is anchored in the run ledger **before** the build step (§5.7),
  so a post-build manifest rewrite cannot launder a clobbered artifact".
* §5.7 `:468–471`: "record the digests of A1, A2, the manifest A14, the entitlements allowlist A15,
  and the tool-source identity A7 **in the run ledger**. The manifest and its digest are therefore
  fixed **before** the build exists, so a post-build manifest rewrite cannot launder a clobbered
  artifact." No commit/immutability requirement appears anywhere: `grep -n "run ledger\|ledger"` over
  the design returns only §5.3 A14, §5.7 and unrelated §1/§2/§10 bibliographic references.
* §5.3 A17 `:365` places the same five anchors in `signer-input-anchors.json`, an artifact of the
  evidence set whose only commit is C12 (`:338`) — i.e. created **after** the build. The design never
  reconciles the two anchor homes, and "the run ledger" is ambiguous (the generation's own run dir
  vs. the coordinator's `docs/agent-runs/<run_id>/ledger.md`).
* §5.4 step 1 `:371–372` and C7a row 1 `:476` both consume the anchor, so the anchor is load-bearing,
  not decorative. Measuring the anchor set's coverage: the C7a table checks only A1, A2, A14 and A15;
  **A7 is anchored but never post-checked**, so part of A17 is inert (N-8).
* The laundering path is therefore live: a build that clobbers the scratch entitlements and then a
  post-build rewrite of A2/A1 + A14 + the ledger anchor yields a self-consistent package that passes
  C7a, §5.4 steps 1/3/4/5 and (because A1 would be rewritten too) step 6's divergence controls —
  i.e. a generation labelled byte-reproducible whose signed bytes were an environment-current render.
  This is exactly the hazard §5.3 A14 claims is impossible.

**Why material.** This is the final remediation's stated closure of R2-B1(c) ("`manifest[A2]` had no
immutability anchor before the build"); the anchor is the only defence against a *rewritten* manifest,
and the design's own claim of impossibility is what a later certifier would rely on. **Nuance, stated
honestly:** the *primary* C7a check — `sha256(scratch entitlements) == manifest[A2]` (:477) — is
anchor-independent and **does** fail closed against an honest clobbering build, so the anchor is a
secondary defence; the unmet burden is specifically the post-build-rewrite case the design asserts is
closed. Correction is cheap (require a pre-build commit of the anchor, or anchor it outside the tree
being policed), but it is a normative change to uncertified material, not a labelling fix.

---

## 5. NON-BLOCKING COMMENTS

* **N-1 (accuracy, non-propagated correction).** §2.4 `:178` still says "Plan revisions **1–3**
  explicitly qualified the baseline row", while §13 E-5 `:874` records that revision 1 (`1dab3402…`)
  has **no** baseline entitlement row. Measured: `git cat-file -p 1dab3402 | grep -c c6e5d058` → 0;
  revs 2–3 carry the qualifier. §2.4 labels this its load-bearing corroboration #1 for OD-1(a); the
  OD-1(a) conclusion survives (revs 2–3 do carry it), but the final remediation corrected §13 without
  correcting §2.4 — and §14 claims the item "FIXED" (`:903`).
* **N-2 (accuracy, non-propagated correction).** §2.3 `:106–108` still says the signing identity,
  **bundle id** and **`hosts_digest`** are written into `host-discovery.json`. Measured top-level keys
  contain neither. §13 E-2 `:871` corrects the same claim when attributed to lane C2; §2.3 was left
  uncorrected.
* **N-3 (internal conflict introduced by the remediation).** §5.5 `:412–413` says generation A's
  baseline digest "may appear in generation B **only** in a field explicitly named for
  non-satisfaction". A16 `baseline-identity.json` (`:364`, added by the remediation) carries the same
  digest under a name about *identity* and, under OD-1(a), carries the **B1 pass-condition result** —
  a satisfaction record. §5.7b `:513` and §14 `:892` rely on A16, so the "only" clause needs
  restating.
* **N-4 (consistency).** §5.2 `:340–341` asserts "**Every** failure code in the §8 table is bound to a
  step above" and calls it a certifier checklist. False against §8 `:631`, `:640`, `:641`, `:643–644`
  (see §3.8). The exceptions are disclosed inside §8 itself, so the defect is consistency, not
  concealment; the checklist sentence should carry the same carve-out.
* **N-5 (control precision).** §5.4 step 6 `:389` specifies "a mutated `python_dependency_roots`
  entry", but on the governed build path that list is **empty** (`stage-b-discover-host.py:64–67,124`
  with no `--python`; measured `[]`), so a literal mutate-in-place is a no-op → identical digest →
  `REPRODUCIBILITY_PROOF_VACUOUS` (`:394–396`). Measured: no-op = `3a2c93d0…` (identical); adding an
  entry = `07fb3d5f…` (diverges). Not a blocker because the channel-level reading (add an entry) is
  the natural one and is what the step's evident intent requires. The heading's claim "**measured,
  not assumed**" (`:384`) is nonetheless not accurate for this entry, and the wording should say
  "an added entry".
* **N-6 (residual tautology / partial relabel).** §5.4 step 5 `:382` still says "**Require**" while
  §14 G-5 `:899` claims it was re-labelled a confirmation; measured, render #3 cannot differ from
  render #1 on the unchanged renderer (input path is never read), so the step cannot fail. Step 4
  `:376–381` is admitted unable to fail when the recorded and discovered roots agree, and C5 `:328`
  already guards that case — redundant, not vacuous.
* **N-7 (procedure incompleteness; fail-closed).** §5.7's Tier-0 procedure `:465–467` names only
  `STAGE_B_DISCOVERY` and `STAGE_B_ENTITLEMENTS`. Measured from `stage-b-build-app.sh`: `$APP` is
  `$BUILD_ROOT/StageBSandboxRunner.app` (`:9`, no dedicated override) and `:21`/`:22` write
  `$BUILD_ROOT/codesign-entitlements.txt` and `$BUILD_ROOT/designated-requirement.txt`. With
  `STAGE_B_BUILD_ROOT` unset the default is `$ROOT/.stage-b-build`, so the procedure still re-signs and
  replaces the **pre-existing signed bundle** — the provenance object from which `c6e5d058…` is
  derivable (OD-1(a)/B1) — and re-writes the historical scratch discovery/entitlements. `STAGE_B_OUTPUT_ROOT`
  is also unset, so the build's `--output-root` equals the recorded one only if the build runs in the
  canonical worktree; otherwise C7a's scratch check fails closed. R10 `:661` and OD-9 `:761–775`
  disclose that the bundle has no durable home, but not this specific mechanism; the procedure should
  name all four variables (or state explicitly that `.stage-b-build/` loss is intended).
* **N-8 (artifact-chain completeness).** Every artifact A1–A17 is defined (§5.3 `:347–365`), but
  **A4, A5, A8, A9, A15, A16 and A17 have no creating step** in §5.2's capture order. A4
  (`run-config.json` + digest) is load-bearing for C15/§27.4/§41 yet is referenced only by §5.5 `:410`
  and OD-4 — the capture order should name its step. A7's digest is anchored in A17 (`:365`) but never
  post-checked (`:476` checks A1/A2/A14/A15 only). Also, A5's "effective input projection" should
  record `roots.output`, which step 4 consumes via `stage-b-render-entitlements.py:24`.
* **N-9 (value-level scope of the allowlist).** §5.6 `:425–428` annotates the permitted keys with
  value constraints ("must be true", "array of absolute paths"), but §5.3 A15 `:363` defines A15 as
  "the permitted/forbidden **key sets**" and §8 `:634` scopes `ENTITLEMENT_ALLOWLIST_VIOLATION` to key
  membership. A value-level read-scope widening that keeps the three keys is therefore not caught by
  C9; under OD-1(a) B1 `:498` catches it, but under OD-1(b) only V2's presence/no-supersession check
  remains. Either make the value constraints normative or drop the annotations.
* **N-10 (§13 wording).** E-8 `:877` says the three formal-vocabulary terms are "used explicitly from
  §14 onward"; measured they appear in §15 (`:918/:919/:923`) and in the E-8 row itself, not in §14.
  E-10 `:879` quotes the corrected characterisation as "Tasks 1–19 implemented, with the ledger table's
  per-task states as recorded"; §15 `:919` actually reads "implemented and durably evidenced per the
  v3 ledger", while that ledger's table (`:596–622`) shows Task 15 `PARTIAL (fail-closed)` and Task 18
  `PLANNED` — "durably evidenced" for all of 1–19 is an overstatement, though the row does defer to
  the ledger.
* **N-11 (stale self-citation).** §1 `:55` cites `COORDINATOR_STATE.md` `:13` for maturity
  `M3_SYNTHETIC_READY`. At the design's own HEAD `:13` is the design pointer line; the maturity line is
  now `:22` (`grep -n M3_SYNTHETIC_READY`). It was `:13` at the discovery-wave freeze `425d4b1`. The
  value is correct; the citation is stale — the same line-drift class the design itself flags for the
  plan at E-4.
* **N-12 (identity-code ambiguity).** §5.5 `:408–409` defines `GENERATION_NAMESPACE_REUSE`; §5.2 uses
  `GENERATION_IDENTITY_ALREADY_EXISTS` at C1 (`:324`) and `GENERATION_IDENTITY_COLLISION` at C11
  (`:337`), which §8 `:640` then groups. Three codes, two concepts, and
  `GENERATION_IDENTITY_COLLISION` is never defined; `GENERATION_NAMESPACE_REUSE` is absent from §5.2.
* **N-13 (disclosed self-violation, correctly disclosed).** §5.1 `:315–316` forbids any evidence
  digest citing scratch-only state, yet A13 is a digest of the signed bundle whose only home is
  `.stage-b-build/` (`:361`, `:367`). §9 R10 `:661` and OD-9 `:761–775` disclose this explicitly and
  route it to an owner decision, so it is recorded rather than hidden.

---

## 6. Explicitly NOT found / NOT_OBSERVED

* **No v3-probe, network, provider, model, media or entitlement activity was performed.** No live
  Stage-B probe, no DNS/hostname attempt, no cloud inference, no model download, no dependency
  install, no `stage-b-build-app.sh` run, no build or signing.
* **No overwrite of tracked evidence by `stage-b-build-app.sh`** was found on any path: the script's
  write targets are all env-selected scratch or `$ROOT/macos/stage_b/.build`.
* **No `plistlib` route to `c6e5d058…`** exists (structural proof upheld).
* **No satisfying input that reproduces `c6e5d058…` from the renderer** — consistent with the design;
  and the design does not claim one (it routes the artifact-identity question to OD-1).
* **The exact controller-worktree suite result `1028 passed, 2 deselected, 0 failed`** is
  `NOT_OBSERVED` in this lane worktree; the 2-test delta is mechanistically explained (untracked
  `.stage-b-build/stage-b-v2-run-config.json`, present only in the canonical worktree) and the
  collection total (1030) matches exactly.
* **Child-scoped effective reasoning effort** is `NOT_OBSERVED` (`subagentModelSelectionPolicy: null`;
  only a session-level record exists).
* **The exact count of "5 bullets + 1" annotated clauses in `COORDINATOR_STATE.md`** (E-11) is
  `NOT_OBSERVED` at bullet granularity; the diff is insertions-only and the "9 clauses" claim is
  certainly withdrawn.
* No lane memo of *this* run was read; no prior verdict was adopted. `parent-verification.md`,
  `ledger.md` and the `run-20260919` lane memos were used as citations to check, never as authority.

---

## 7. Verdict and disposition

**`NOT_CERTIFIED`.** The design's *empirical* foundation is unusually solid and every decisive
measurement reproduced: the identity pair, the parsed-equal/raw-distinct relation, the structural
serialization impossibility, the 4-vs-8 projection, determinism, the script's write targets, the
source-level security claims, and the §13 correction set (with the exceptions in N-1/N-2/N-10). The
final remediation also correctly fixed the gen-2 scratch-path defect and added real byte-equality
obligations to §5.4 steps 3/4/5, and it changed no runtime code.

It is nonetheless **not certifiable**, because the two blockers sit in the normative material that
the final remediation introduced and that no certifier has ever reviewed:
`BLOCKER 1` (C7a's `EVIDENCE_NOT_RETAINED` git-cleanliness condition is unsatisfiable at its own
position in the sequence, and cannot detect the condition §8 assigns to it) and `BLOCKER 2` (the
pre-build manifest anchor that is claimed to make post-build laundering impossible has no
immutability mechanism, so the claimed property is asserted rather than achieved). Both are
fail-closed or evidence-integrity defects in the load-bearing C7a step, both are cheap to correct, and
neither requires relaxing any security predicate — but both are substantive changes to uncertified
normative content, so they require an owner-authorized remediation rather than a certifier's
annotation. Per `SUBAGENT_LANE_PROTOCOL.md` §10.4 the two-generation remediation budget is exhausted;
the correct terminal state is the task's `*_NEEDS_WORK` outcome with these blockers preserved, not a
third unbounded generation.

Non-blocking comments N-1…N-13 should be carried into that remediation (N-1, N-2, N-3, N-4 and N-7
first — they are accuracy/consistency defects that a reader could otherwise rely on).
